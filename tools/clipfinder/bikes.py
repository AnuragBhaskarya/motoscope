"""Does a video title match the bike that was asked for?"""
import re

BRANDS = set("""aprilia bajaj benelli bimota bmw brixton cfmoto ducati enfield royal harley davidson hero
honda husqvarna indian jawa kawasaki ktm mash moto guzzi morini mv agusta norton suzuki triumph tvs
yamaha yezdi zontes zero energica buell""".split())

# titles of video games and toys, whose footage can pass for a real bike in a small preview
NOT_REAL = re.compile(
    r"(?:^|[|:(\[#-])\s*ride ?[3-6]\s*(?:$|[|:)\]#-]|gameplay|game\b|ps[45]|xbox|pc\b)"
    r"|\bgame ?play\b|\bgta ?(?:5|6|v|vi|online|san)\b|\bforza\b|\bassetto corsa\b|\bsimulator\b|\bmx bikes\b"
    r"|\bbeamng|\bscale model\b|\bdie-?cast\b|\blego\b|\b1[:/](?:4|6|10|12|18) scale\b", re.I)


def is_real(title):
    """False when the title says the video is of a game or a toy."""
    return not NOT_REAL.search(title or "")


def _words(text):
    return re.findall(r"[^\W_]+", text.lower())


def _has(token, title):
    if token.isalpha():
        parts = set(_words(title)) | set(re.findall(r"[^\W\d_]+", title.lower()))
        return token in parts
    joined = "".join(_words(title))
    return bool(re.search(rf"(?<!\d){re.escape(token)}(?!\d)", joined))


def match(bike, title):
    """yes, comparison, unsure (part of the model name is missing) or no."""
    words = [w for w in _words(bike) if not re.fullmatch(r"20\d\d", w)]
    model = [w for w in words if w not in BRANDS] or words
    if not model:
        return "yes"
    hits = [_has(w, title) for w in model]
    if all(hits):
        return "comparison" if re.search(r"\b(vs?|versus)\b", title, re.I) else "yes"
    return "unsure" if any(h for h, w in zip(hits, model) if len(w) > 1) else "no"
