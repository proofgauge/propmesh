"""Optional offline synthesis of the original listening tests. No recorded speech."""

import json
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile

# intent / focus / paragraph / kind / text
CASES = {
    "shore": [
        ("静かな導入", "tide", 1, "line", "The tide was still low when we reached the beach."),
        ("観察", "", 1, "line", "A line of small stones ran across the sand."),
        ("問い", "stones", 1, "question", "Who put those stones there?"),
        ("転換", "", 2, "line", "We walked a little farther."),
        ("緊張", "line", 2, "line", "Then the line began to move."),
        ("急いで", "", 2, "line", "One by one the stones slipped into the water."),
        ("発見", "crabs", 2, "line", "They were tiny crabs."),
        ("余韻", "", 3, "line", "We stood very still and watched them go."),
    ],
    "glass": [
        ("説明", "", 1, "line", "Put a glass of cold water on the table."),
        ("手順", "", 1, "line", "Wait a minute."),
        ("問い", "drop", 1, "question", "Can you see a drop of water on the outside?"),
        ("問い", "glass", 1, "question", "Did it come through the glass?"),
        ("転換", "air", 2, "line", "The answer is in the air."),
        ("説明", "", 2, "line", "Water in the air cools down when it touches the cold surface."),
        ("発見", "drops", 2, "line", "Soon you can see hundreds of little drops."),
        ("結び", "", 3, "line", "Try the same thing with a warm glass of water."),
    ],
    "window": [
        ("静かな導入", "", 1, "line", "There was a small note on the kitchen table."),
        ("説明", "", 1, "line", "It was written in blue ink."),
        ("引用", "light", 1, "quote", "Leave the light on by the window."),
        ("問い", "", 2, "question", "How long should I wait?"),
        ("緊張", "", 2, "line", "The last bus had already gone."),
        ("転換", "bell", 2, "line", "Then I heard a bicycle bell."),
        ("急いで", "", 2, "line", "I ran to the door."),
        ("余韻", "light", 3, "line", "The light stayed on until morning."),
    ],
}


def synth(model, voices):
    import onnxruntime as rt
    from kokoro_onnx import Kokoro

    so = rt.SessionOptions()
    so.intra_op_num_threads = 4
    so.inter_op_num_threads = 1
    session = rt.InferenceSession(model, so, providers=["CPUExecutionProvider"])
    speaker = Kokoro.from_session(session, voices)
    for key, lines in CASES.items():
        root = Path("samples") / key
        root.mkdir(parents=True, exist_ok=True)
        rows = []
        for i, (intent, word, paragraph, kind, text) in enumerate(lines, 1):
            path = f"{i:02d}.wav"
            a, sr = speaker.create(text, voice="af_heart", speed=1.0, lang="en-us", trim=False)
            if np.abs(a).max() >= 1:
                raise ValueError("input above full scale")
            wavfile.write(root / path, sr, np.rint(a * 32767).astype("<i2"))
            print(key, i, sr, round(len(a) / sr, 3), np.abs(a).max(), flush=True)
            rows.append(
                dict(
                    text=text,
                    aim=intent,
                    important=[word] if word else [],
                    paragraph=paragraph,
                    kind=kind,
                    wav=path,
                )
            )
        (root / "lines.json").write_text(
            json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
        )


if __name__ == "__main__":
    synth(*sys.argv[1:])
