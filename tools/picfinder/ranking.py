"""Deciding which pictures are of the right bike, real and worth showing."""
import re
import unicodedata
from collections import Counter

BRANDS = set("""aprilia bajaj benelli bimota bmw brixton cfmoto ducati enfield royal harley davidson hero
honda husqvarna indian jawa kawasaki ktm mash moto guzzi morini mv agusta norton suzuki triumph tvs
yamaha yezdi zontes zero energica buell""".split())
# brand names that are also ordinary words say nothing about which bike a picture shows
PLAIN = {"royal", "hero", "mash", "moto", "indian", "zero"}
# ways to picture a thing. Titles rarely mention them, so they guide the search but are not required
VIEW = set("side front rear back top view angle closeup close up shot studio white black plain background png "
           "transparent isolated cutout official photo picture full hd 4k".split())
STOP = set("a an and at by for from in is it of on or the to with".split())

# games, toys, drawings, concepts and clothes that turn up in bike searches
NOT_REAL = re.compile(
    r"\b(?:ai|midjourney|leonardo ai)[ -]?(?:generated|art|image|render)|\bmidjourney\b|\bstable diffusion\b"
    r"|\bhyper ?-?realistic\b|\bfuturist\w*|\bcyberpunk\b|\bconcept (?:art|bike|design|motorcycle)\b"
    r"|\b(?:3d|digital) (?:model|render|art|illustration)\b|\billustration\b|\bvector\b|\bclip ?art\b|\bdrawing\b"
    r"|\bsketch\b|\bcolou?ring\b|\bcartoon\b|\banime\b|\bsvg\b|\bscale model\b|\bdie-?cast\b|\blego\b|\btoys?\b"
    r"|\b1[:/](?:4|6|10|12|18)\b|\bt-?shirts?\b|\bhoodie\b|\bstickers?\b|\bkeychain\b|\bgame ?play\b|\bgta\b"
    r"|\bride ?[345]\s*(?:$|[|:-]|game|ps[45])", re.I)
GRAPHIC = re.compile(r"\b(?:posters?|wallpapers?|infographic|banner|thumbnail|edit|template|specs? sheet|quotes?|branding"
                     r"|graphics?|typography|blueprint|brochure|social media)\b", re.I)
# these sites put watermarks on their previews
MARKED = re.compile(r"shutterstock|alamy|dreamstime|istock|gettyimages|depositphotos|123rf|stock\.adobe|vecteezy"
                    r"|pngtree|freepik|bigstock", re.I)


def words(text):
    return re.findall(r"[^\W_]+", text.lower())


def has(token, text):
    if token.isalpha():
        return token in set(words(text)) | set(re.findall(r"[^\W\d_]+", text.lower()))
    return bool(re.search(rf"(?<!\d){re.escape(token)}(?!\d)", "".join(words(text))))


def model_numbers(text):
    """Numbers that name a model, leaving out years and measurements."""
    found = re.findall(r"(?<![\d.,$€₹])(\d{3,4})(?!\d|[.,]\d|\s?(?:cc|hp|bhp|ps|kg|km|mm|nm|rpm|px|x\d))", text.lower())
    return {n for n in found if not re.fullmatch(r"19\d\d|20[0-3]\d", n)}


def model_words(bike):
    """The words of a bike's name without its brand and year."""
    named = [w for w in words(bike) if not re.fullmatch(r"20\d\d", w)]
    return [w for w in named if w not in BRANDS] or named


def match(bike, text):
    """yes, unsure or no: is the picture described as this bike?"""
    wanted = [w for w in words(bike) if not re.fullmatch(r"20\d\d", w)]
    model = model_words(bike)
    hits = [has(w, text) for w in model]
    if all(hits) or len(model) > 1 and has("".join(model), text):  # also written as one word, tesih2
        return "yes"
    others = BRANDS - PLAIN - set(wanted)
    if any(w in others for w in words(text)) and not any(has(w, text) for w in set(wanted) & BRANDS):
        return "no"
    # "390 Duke" was asked for and this says "Duke 125"
    numbers = [w for w in model if re.search(r"\d", w)]
    if numbers and not any(has(w, text) for w in numbers) and model_numbers(text):
        return "no"
    return "unsure"


# words after a model name that make it a different bike, not just a colour or trim
VARIANTS = set("""tera rally adventure adv scrambler touring tourer sport sports pro super street supermoto enduro trail
cross x xc xr sx r rr rs c gt gs 4v speciale superleggera hybrid four""".split())


def variant(bike, text):
    """The extra word that makes this a sister model: tera in Tesi H2 Tera, r in CB350R."""
    named = set(words(bike))
    model = model_words(bike)
    if not model:
        return None
    last, found = model[-1], words(text)
    for i, w in enumerate(found):
        after = w[len(last):] if w.startswith(last) and re.search(r"\d$", last) else ""
        if after and not re.fullmatch(r"v\d|cc|bs\d|s", after):  # cb350k3, h2r, but not mt15v2
            return after
        if w == last and i + 1 < len(found) and found[i + 1] in VARIANTS - named:
            return found[i + 1]
    return None


def stem(w):
    w = "".join(c for c in w if unicodedata.category(c)[0] in "LNM")  # keeps Hindi vowel signs
    return next((w[:-len(e)] for e in ("ing", "es", "s") if w.endswith(e) and len(w) - len(e) >= 3), w)


def split(text):
    return re.split(r"[\s\-/_|,.:()]+", text.lower())


def terms(text):
    return {stem(w) for w in split(text) if w not in STOP} - {""}


def shown(phrases, text):
    """How much of the best phrase the text mentions, 0 to 1."""
    have = terms(text)
    wanted = [{stem(w) for w in split(p) if w not in STOP | VIEW} - {""} for p in phrases]
    if not wanted:
        return 0
    if not all(wanted):  # only a view was asked for
        return 1
    return max(len(p & have) / len(p) for p in wanted)


def usable(x, wanted):
    """Leave out fakes and watermarks, unless that kind of picture was asked for."""
    said = f"{x['title']} {x['text']}"
    return not (x["ai"] or MARKED.search(f"{x['domain']} {x['url']} {x['page']}")
                or NOT_REAL.search(said) and not NOT_REAL.search(wanted)
                or 0 < min(x["width"], x["height"]) < 400)


def rank(found, bike, phrases):
    """Best first. Adds bike (yes or unsure) and strong to each picture."""
    out = []
    brand = next((w for w in words(bike or "") if w in BRANDS - PLAIN), None)
    for place, x in enumerate(found):
        said = f"{x['title']} | {x['text']}"
        x["bike"] = match(bike, said) if bike else "yes"
        if x["bike"] == "no":
            continue
        # a page about this bike vouches for its pictures, except ones described as something else
        astray = x.get("about") and words(said) and not any(has(w, said) for w in model_words(bike))
        if x["bike"] == "unsure" and x.get("about") and not astray:
            x["bike"] = x["about"]
        if bike and (other := variant(bike, said)):
            x["bike"], x["variant"] = "unsure", other
        part = shown(phrases, x["text"]) if phrases else 1
        x["strong"] = x["bike"] == "yes" and part == 1
        pixels = x["width"] * x["height"] / 1e6
        x["score"] = ((3 if x["bike"] == "yes" else 0) + 2 * part + min(1, pixels / 1.5)
                      + (0.5 if brand and brand in x["domain"].lower() else 0)
                      - (1.5 if GRAPHIC.search(x["title"]) else 0)
                      - (0.7 if re.search(r"\bvs?\b\.?|\bversus\b", x["title"], re.I) and bike else 0)
                      + {"official": 1.2, "site": 0.6}.get(x["source"], 0)
                      + (0.3 if x.get("background") == "transparent" else 0)
                      - (0.8 if x["width"] > 2.4 * x["height"] > 0 else 0) - (1 if x.get("variant") else 0)
                      - (2 if bike and astray else 0)
                      - (0 if x.get("about") else place / 100))
        out.append(x)
    # take turns, so one website does not fill the whole grid
    out.sort(key=lambda x: -x["score"])
    before = Counter()
    for x in out:
        if x.get("about"):
            x["score"] -= 0.4 * before[x["domain"]]
            before[x["domain"]] += 1
    return sorted(out, key=lambda x: -x["score"])
