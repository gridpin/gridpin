#!/usr/bin/env python3
"""Norwegian places and municipalities written without "å", "ø" and "æ", where the table of words does not lead there.

`prep/unfolded_words.py` leaves a form out when it is itself a word of the sheet: "Aas" is a surname in street names, so
"Langbakken 45, Aas" never reached the town Ås, and "Baerum" is no word of any street or place at all, though Bærum is a
municipality. Here the whole name is an alias of the place (rules class 1, commune_alias): it is read only where a place
is read, so "L. T. Aas veg" stays a street (Norway, 24.12.2026).

    python3 prep/no_ascii_aliases.py data/build_no.csv.gz eval/reference/no/ascii_aliases.tsv.gz

A form that two names share is left out, and so is the name of another place: it is a form of its own name. Needs the merged table of words
(`prep/no_rules.py --merge`). Output: gzip TSV `<name as written>\\t<name of the sheet>`, sorted, under a header line.
"""
import argparse
import csv
import gzip
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
WORDS = CODE / "eval/reference/no/unfolded_words.tsv.gz"
HEADER = "# Generated from the sheet (prep/no_ascii_aliases.py): a place written without its letters, then the place.\n"
WAYS = ({"å": "aa", "ø": "oe", "æ": "ae"}, {"å": "aa", "ø": "o", "æ": "ae"}, {"å": "a", "ø": "o", "æ": "ae"})


def norm(value: str) -> str:
    letters = "".join(c for c in unicodedata.normalize("NFD", value.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9æøŋŧđ]+", " ", letters).strip()


def ascii_aliases(names: set[str], words: dict[str, str]) -> dict[str, str]:
    """`names` as shown ("Ås") -> {"aas": "as"}; `words` is the table of words the engine applies first."""
    led = defaultdict(set)
    for name in names:
        lower = unicodedata.normalize("NFC", name.lower())
        for way in WAYS:
            led[norm("".join(way.get(c, c) for c in lower))].add(norm(name))
    return {form: key for form, (key, *more) in sorted((f, sorted(k)) for f, k in led.items())
            if not more and form != key and " ".join(words.get(w, w) for w in form.split()) != key}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("build", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--words", type=Path, default=WORDS)
    args = ap.parse_args(argv)
    with gzip.open(args.build, "rt", encoding="utf-8", newline="") as rows:
        pairs = {(row["nom_commune"], row["provincia_norm"]) for row in csv.DictReader(rows)}
    # the region column joins the municipality's names and older names with "|"
    names = {name for place, regions in pairs for name in (place, *(regions or "").split("|")) if name}
    words = dict(line.split("\t") for line in gzip.decompress(args.words.read_bytes()).decode("utf-8").splitlines())
    table = ascii_aliases(names, words)
    body = HEADER + "".join(f"{form}\t{key}\n" for form, key in table.items())
    args.output.write_bytes(gzip.compress(body.encode("utf-8"), compresslevel=9, mtime=0))
    print(f"Norwegian places without their letters: {len(table)} aliases of {len(names)} names")
    return 0


if __name__ == "__main__":
    sys.exit(main())
