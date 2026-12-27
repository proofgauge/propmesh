"""Offline speech and optical readers. Neither gets any expected words."""

import ctypes as C, ctypes.util, os, json, subprocess as sp, unicodedata, re
import numpy as np


def normalized(s):
    return unicodedata.normalize("NFC", s).strip()


def spoken(s):
    return " ".join(re.findall(r"[^\W_]+", normalized(s).casefold()))


def wc(s):
    if re.search("[ぁ-ヿ一-鿿]", s):
        return max(1, len(re.findall(r"[ぁ-ヿ一-鿿]|[a-zA-Z0-9]+", s)))
    return max(1, len(s.split()))


P, I, B = C.c_void_p, C.c_int, C.c_char_p


class OCR:
    """Keep one native engine per language. No CLI calls per frame."""

    def __init__(self, language):
        path = ctypes.util.find_library("tesseract")
        if path is None:
            raise RuntimeError("libtesseract not installed")
        t = self.t = C.CDLL(path)
        for name, out, types in [
            ("BaseAPICreate", P, []),
            ("BaseAPIInit3", I, [P, B, B]),
            ("BaseAPISetPageSegMode", None, [P, I]),
            ("BaseAPISetImage", None, [P, P, I, I, I, I]),
            ("BaseAPISetSourceResolution", None, [P, I]),
            ("BaseAPIGetUTF8Text", P, [P]),
            ("BaseAPIGetTsvText", P, [P, I]),
            ("BaseAPIMeanTextConf", I, [P]),
            ("DeleteText", None, [P]),
            ("BaseAPIDelete", None, [P]),
            ("BaseAPIClearAdaptiveClassifier", None, [P]),
        ]:
            fn = getattr(t, "Tess" + name)
            fn.restype = out
            fn.argtypes = types
        self.p = t.TessBaseAPICreate()
        if t.TessBaseAPIInit3(self.p, None, language.encode()) != 0:
            self.close()
            raise RuntimeError("language data unavailable")
        self.language = language

    def close(self):
        if self.p:
            self.t.TessBaseAPIDelete(self.p)
        self.p = None

    def read(self, pixels, psm=7):
        v = np.ascontiguousarray(pixels, dtype="u1")
        t = self.t
        p = self.p
        t.TessBaseAPIClearAdaptiveClassifier(p)
        t.TessBaseAPISetPageSegMode(p, psm)
        t.TessBaseAPISetImage(p, v.ctypes.data, v.shape[1], v.shape[0], 1, v.strides[0])
        t.TessBaseAPISetSourceResolution(p, 170)

        def string(result):
            if not result:
                return ""
            try:
                return C.string_at(result).decode("utf8", errors="replace")
            finally:
                t.TessDeleteText(result)

        text = normalized(string(t.TessBaseAPIGetUTF8Text(p)))
        words = []
        for line in string(t.TessBaseAPIGetTsvText(p, 0)).splitlines():
            arr = line.split("\t")
            if len(arr) < 12 or arr[0] != "5" or not arr[11].strip():
                continue
            x, y, w, h = map(int, arr[6:10])
            words.append((arr[11], float(arr[10]), [x, y, x + w, y + h]))
        if self.language == "jpn":
            text = re.sub(r"(?<=[ぁ-ヿ一-鿿]) +(?=[ぁ-ヿ一-鿿])", "", text)
        return text, t.TessBaseAPIMeanTextConf(p), words


def listen(path, cues, model):
    wanted = [c for c in cues if c.get("spoken")]
    if not wanted:
        return {}
    if not model or not os.path.isdir(model):
        return {}
    from vosk import Model, KaldiRecognizer, SetLogLevel

    SetLogLevel(-1)
    engine = Model(str(model))
    # Use stream timestamps, including a possible late audio start.
    p = sp.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-i",
            str(path.resolve()),
            "-map",
            "0:a:0",
            "-af",
            "aresample=16000:async=1:first_pts=0",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-f",
            "s16le",
            "-",
        ],
        stdout=sp.PIPE,
        stderr=sp.PIPE,
    )
    if p.returncode != 0:
        return {}
    out = {}
    for c in wanted:
        r = KaldiRecognizer(engine, 16000)
        r.SetWords(True)
        a, b = [round(c[t] * 16000) * 2 for t in ("start", "end")]
        clip = p.stdout[a:b]
        words = []
        for pos in range(0, len(clip), 8000):
            if r.AcceptWaveform(clip[pos : pos + 8000]):
                words.extend(json.loads(r.Result()).get("result", []))
        words.extend(json.loads(r.FinalResult()).get("result", []))
        out[c["id"]] = {
            "text": " ".join(x["word"] for x in words),
            "confidence": round(min((x["conf"] for x in words), default=0), 4),
        }
    return out
