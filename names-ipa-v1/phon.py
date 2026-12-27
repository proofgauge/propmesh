"""English respelling, broad IPA and US Misaki from one vowel-stress representation."""

import re

vowels = "AIOWYiuæɑɔəɛɜɪʊʌᵊᵻ"
stress = "ˈˌ"
cons = "bdfhjklmnpstvwzðŋɡɹɾʃʒʤʧθʔ"
symbols = set(vowels + stress + cons + " ")
onsets = (
    set(cons)
    | set(
        "pl pɹ bl bɹ tɹ tw dɹ dw kl kɹ kw ɡl ɡɹ ɡw fl fɹ θɹ ʃɹ sl sm sn sp sk st sw sf sʧ spl spɹ skɹ skw stɹ ʃl ʃt ʃm ʃp".split()
    )
    | {c + "j" for c in "pbtdkfvhmlnɡ"}
)
ipa = dict(A="eɪ", I="aɪ", O="oʊ", W="aʊ", Y="ɔɪ", ᵻ="ɪ", ʧ="tʃ", ʤ="dʒ")
ipa["ᵊ"] = "ə"
spell = dict(zip(vowels, "ay eye oh ow oy ee oo a ah aw uh eh ur ih uu uh uh ih".split()))
spell.update(dict(zip(cons, "b d f h y k l m n p s t v w z dh ng g r d sh zh j ch th ' ".split())))


def syllables(m):
    """Split at the largest plausible onset. This is a reading aid, not morphology."""
    if not set(m) <= symbols:
        raise ValueError((m, set(m) - symbols))
    clean = m.replace("ˈ", "").replace("ˌ", "")
    accents = [m[i - 1] if i and m[i - 1] in stress else "" for i, c in enumerate(m) if c in vowels]
    peaks = [i for i, c in enumerate(clean) if c in vowels]
    if not peaks or len(accents) != sum(c in stress for c in m) + accents.count(""):
        raise ValueError(m)
    stops = [0]
    for a, b in zip(peaks, peaks[1:]):
        stops.append(next((i for i in range(a + 1, b) if clean[i:b] in onsets), b))
    stops.append(len(clean))
    return [(accent, clean[i:j]) for accent, i, j in zip(accents, stops, stops[1:])]


def to_ipa(m):
    return " ".join(
        "".join(t + "".join(ipa.get(c, c) for c in chunk) for t, chunk in syllables(w)) for w in m.split()
    )


def respell(q):
    s = "".join(spell[c] for c in q).replace("urr", "ur").replace("uhr", "er")
    if "I" in q and not q.startswith("I"):
        s = s.replace("eye", "ye" if q.endswith("I") else "y")
    if s.endswith("eez") or s.endswith("ay"):
        return s
    return s


def describe(m):
    a = []
    n = []
    j = 0
    for w in m.split():
        portions = []
        for level, s in syllables(w):
            j += 1
            text = respell(s)
            if level == "ˈ":
                n.append(str(j))
                text = text.upper()
            portions.append(text)
        a.append("-".join(portions))
    return " ".join(a), to_ipa(m), ",".join(n)
