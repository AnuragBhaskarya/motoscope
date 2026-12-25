"""Finding the moments where the requested thing was talked about."""
import math
import re
import unicodedata
from collections import Counter

STOP = set("a an and are as at be by for from how in is it its of on or that the this to vs was "
           "what when which why with you your do does i we they".split())
# adverts and channel plugs inside a video
PLUGS = re.compile(r"\b(subscribe|sponsor(ed|s)?|giveaway|promo code|discount code|patreon|"
                   r"link in the description|hit the bell)\b", re.I)


def stem(w):
    # keep combining marks (M), which Hindi and similar scripts need
    w = "".join(c for c in w.lower() if unicodedata.category(c)[0] in "LNM")
    for end in ("ing", "ed", "es", "s"):
        if w.endswith(end) and len(w) - len(end) >= 3:
            return w[:-len(end)]
    return w


def split_words(text):
    return re.split(r"[\s\-/–—|,.]+", text)


def terms(text):
    return {stem(w) for w in split_words(text) if w.lower() not in STOP} - {""}


def covers(phrases, text):
    have = terms(text)
    return any(p and p <= have for p in map(terms, phrases))


def rank(videos, phrases, window, per_video):
    """Score caption windows by how much of any one phrase was said, rarer words counting more.
    A moment is strong when a whole phrase was said and the title is clearly the right bike."""
    names = {}
    for x in phrases:
        if terms(x):
            names.setdefault(frozenset(terms(x)), x)
    phrases = list(names)  # the main request comes first
    wanted = set().union(*phrases) if phrases else set()
    seen, total = Counter(), 1
    for v in videos:
        v["stems"] = [(t, stem(x)) for t, w in v["words"] for x in split_words(w)]
        total += len(v["stems"])
        seen.update(x for _, x in v["stems"] if x in wanted)
    weight = {w: math.log(1 + total / (1 + seen[w])) for w in wanted}

    def score(group):
        """(share of the best phrase that was matched, its rarest matched word, the phrase)"""
        best = max(phrases, key=lambda p: sum(weight[w] for w in p & group) / sum(weight[w] for w in p))
        part = best & group
        return (sum(weight[w] for w in part) / sum(weight[w] for w in best),
                max(part, key=lambda w: weight[w]), best)

    moments = []
    for v in videos:
        info, found = v["info"], []
        in_title = phrases and phrases[0] <= terms(info["title"] or "")
        hits = [(t, x) for t, x in v["stems"] if x in wanted]
        for i, (t0, _) in enumerate(hits):
            group = {}
            for t, x in hits[i:]:
                if t - t0 > window:
                    break
                group.setdefault(x, t)
            value, key, phrase = score(set(group))
            found.append((value, group[key], phrase))
        for c in info["chapters"]:
            group = terms(c.get("title") or "") & wanted
            if group:
                end = c.get("end_time") or info["duration"]
                value, _, phrase = score(group)
                found.append((value, c["start_time"] + min(8, (end - c["start_time"]) / 2), phrase))
        kept = []
        for m in sorted(found, key=lambda m: (-m[0], m[2] != phrases[0])):
            if len(kept) < per_video and all(abs(m[1] - k[1]) > 15 for k in kept):
                kept.append(m)
        for nth, (value, at, phrase) in enumerate(kept):
            said = " ".join(w for t, w in v["words"] if at - 4 <= t <= at + 8)
            if PLUGS.search(said):
                continue
            strong = value > 0.95 and v["bike"] == "yes"
            moments.append({"video": info["id"], "title": info["title"], "channel": info["channel"],
                            "bike": v["bike"], "said_at": round(at, 1), "said": said,
                            "score": round(value, 2), "nth": nth,
                            "matched": names[phrase], "main": phrase == phrases[0], "in_title": bool(in_title),
                            "rating": "strong" if strong else "weak"})
    # one moment from each video before a second from any
    return sorted(moments, key=lambda m: (m["rating"] != "strong", m["nth"], not m["in_title"], not m["main"], -m["score"]))
