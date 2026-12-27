"""Austrian postal places: the full name of a place the register writes short, and the other names it is written by.

The register names the postal place of a street in the short form of the post ("Bruck/Mur", "Hart b.Graz") and gives no
full name beside it. The full one is found by comparing the short form with the name of the municipality and then with
the names of its localities: both are cut into words, link words ("an der", "im", "St.") are left out, the short forms of
the states are written out, and the names fit when each word of one begins the word of the other. What fits nothing, or
several localities, is shown as the register writes it (31 of 3,083 places, 0.2 % of the rows, file of 2026-10-01).
"""
import re
import unicodedata
from collections import defaultdict

LINKS = frozenset("an am der den dem im in bei ob auf a d b o i unter vor zu und u die das vorm beim st sankt heiligen n s "
                  "ober von v nachst nieder hinter land".split())
SHORT = {"stmk": "steiermark", "ktn": "karnten", "noe": "niederosterreich", "no": "niederosterreich",
         "oo": "oberosterreich", "t": "tirol", "sbg": "salzburg", "bgld": "burgenland", "vbg": "vorarlberg",
         "vlbg": "vorarlberg", "wr": "wiener", "gr": "gross", "kl": "klein", "dt": "deutsch"}
CLASSES = ("written", "municipality", "locality", "both", "unexplained")
# how people shorten a full name: the words of the key -> their short form ("bruck an der mur" -> "bruck a d mur")
WRITTEN_SHORT = ((" an der ", " a d "), (" in der ", " i d "), (" ob der ", " o d "), (" am ", " a "), (" im ", " i "),
                 (" bei ", " b "), (" ob ", " o "), ("wiener ", "wr "), ("deutsch ", "dt "))
# keys that are street words first: "Platz 3" is not a house of Gmünd, "Landstraße 5" not one of the third district of Vienna
STREET_WORDS = frozenset("st sankt dorf stadt platz ort landstrasse markt hof".split())
HEAD = re.compile(r"^(.{3,}?) (?:an|am|im|in|bei|ob|auf|unter|vor)(?: |$)")


def norm(text: str) -> str:
    """The key of a name, as NORM of prep/overture.py writes it, with "ß" as "ss"."""
    low = unicodedata.normalize("NFD", text.lower().replace("ß", "ss"))
    low = "".join(c for c in low if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[-'’`./,;()ʻʼ‘]", " ", low).split())


def words(name: str) -> list[str]:
    return [SHORT.get(w, w) for w in re.sub(r"[^a-z0-9]+", " ", norm(name)).split() if w not in LINKS]


def fits(short: str, full: str) -> bool:
    a, b = words(short), words(full)
    return bool(a) and len(a) == len(b) and all(p.startswith(q) or q.startswith(p) for p, q in zip(a, b))


def full_name(short: str, municipality: str, localities) -> tuple[str, str, str]:
    """(name shown, its class, the locality the name ends with or ""). `localities`: the names of the municipality's."""
    if short == municipality or short in localities:
        return short, "written", ""
    if fits(short, municipality):
        return municipality, "municipality", ""
    found = sorted(n for n in localities if fits(short, n))
    if found:
        return (found[0], "locality", "") if len(found) == 1 else (short, "unexplained", "")
    for i, sign in enumerate(short):
        head = norm(short[:i])
        if sign in "-/" and head and (fits(short[:i], municipality) or norm(municipality).startswith(head)):
            tail = sorted(n for n in localities if fits(short[i + 1:], n))
            if len(tail) == 1:
                return f"{municipality}-{tail[0]}", "both", tail[0]
    return short, "unexplained", ""


def locality_name(name: str) -> str:
    """The register prefixes the districts of a town: "Wien,Alsergrund", "Graz,01.Bez.:Innere Stadt"."""
    return re.sub(r"^.+?,\s*(?:\d+\.\s*Bez\.:)?\s*", "", name)


def forms(name: str) -> set[str]:
    """Keys a place is written by: as shown, "St." and "Sankt", the link words shortened, without the bracket, and the
    head before a link word ("krems" of "krems an der donau")."""
    keys = {norm(name), norm(re.sub(r"\([^)]*\)", " ", name))}
    for old, new in WRITTEN_SHORT:
        keys |= {k.replace(old, new, 1) for k in list(keys) if old in k}
    keys |= {m.group(1) for k in list(keys) if (m := HEAD.match(k))}
    keys |= {re.sub(r"\bsankt\b", "st", k) for k in keys} | {re.sub(r"\bst\b", "sankt", k) for k in keys}
    return {k for k in keys if len(k) > 1 and k not in STREET_WORDS}


def second_names(own: dict[int, str], tiers) -> tuple[dict[int, set[str]], dict[str, set[int]]]:
    """(place -> keys it alone bears, shared key -> its bearers). `own`: place -> key of the name shown; `tiers`: dicts
    place -> keys, the stronger first: a key claimed in one tier is not given out again in a weaker one, so a hamlet called
    Krems does not take the name from the town. A key several places claim is given to none: the engine would pick one of
    them and call the town exact."""
    taken = defaultdict(set)
    for place, key in own.items():
        taken[key].add(place)
    alone, shared = {place: set() for place in own}, {k: v for k, v in taken.items() if len(v) > 1}
    for tier in tiers:
        claims = defaultdict(set)
        for place, keys in tier.items():
            for key in keys:
                claims[key].add(place)
        for key, bearers in claims.items():
            if key in taken:
                if len(taken[key] | bearers) > 1 and tier is tiers[0]:
                    shared[key] = taken[key] | bearers
            elif len(bearers) == 1:
                alone[next(iter(bearers))].add(key)
            else:
                shared[key] = bearers
        for key, bearers in claims.items():
            taken.setdefault(key, set(bearers))
    return alone, shared
