#!/usr/bin/env python3
"""Words of a sheet's keys that keep a letter the normalization does not fold ("ł"), by the form people write without it.

A query written "Pilsudskiego 19, Krakow" or "Piotrkowska 100, Lodz" carries no "ł", and the keys "piłsudskiego" and
"łodz" are not reached. The engine rewrites such a query word to the sheet's word before it reads the query (rules class
29, `unfolded_words`; query.rs restore_unfolded_words). A folded form that is itself a word of the sheet keys is left
out: there the written word may be meant as it stands.

    python3 prep/unfolded_words.py data/build_pl.csv.gz eval/reference/pl/unfolded_words.tsv.gz
    python3 prep/unfolded_words.py data/build_dk.csv.gz eval/reference/dk/unfolded_words.tsv.gz \
        --letters ø=oe,æ=ae --letters ø=o,æ=ae

Each `--letters` is one way to write the letters; a form that two words of the sheet share under any of them is left out
(Denmark, 18.12.2026: "Noerregade", "Norregade" -> "nørregade").

`--shown ü=ue,ä=ae,ö=oe` is for letters the normalization does fold ("ü" -> "u"): the word is taken from the names as
shown, and its other written form leads to the word of the key ("Zuerich" -> "zurich"; Switzerland, 22.12.2026),
and a key that begins with the two letters is reached from the letter ("Überlandstrasse" -> "ueberlandstrasse").

Output: gzip TSV `<folded word>\\t<word of the sheet>`, sorted.
"""
import argparse
import gzip
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from duck import connect_tuned  # noqa: E402

LETTERS = {"ł": "l"}


def shown_words(con, build_csv: pathlib.Path, way: dict[str, str]) -> list[tuple[str, str]]:
    """The same table for letters the keys no longer hold: a word of the names as shown ("Zürich") written the other way
    ("zuerich") -> the word of the key ("zurich"). A key that itself begins with the other way ("ueberlandstrasse") is
    reached from the letter ("uberlandstrasse"). A compound written apart ("Zuercher Strasse") needs no line of its own: the
    engine looks the two words up as one."""
    plain = "word"
    for letter, form in way.items():
        plain = f"replace({plain}, '{letter}', '{form}')"
    marked = " OR ".join(f"contains(word, '{letter}')" for letter in sorted(way))
    build = f"read_csv('{build_csv}', header = true, all_varchar = true)"
    keys = {word for word, in con.execute(
        f"SELECT DISTINCT unnest(string_split(nom_voie_norm || ' ' || nom_commune_norm, ' ')) AS word FROM {build}").fetchall()}
    pairs = con.execute(f"""
        WITH w AS (SELECT DISTINCT unnest(regexp_split_to_array(lower(nom_voie || ' ' || nom_commune), '[^\\p{{L}}\\p{{M}}]+')) AS word
                   FROM (SELECT DISTINCT nom_voie, nom_commune FROM {build}))
        SELECT DISTINCT strip_accents({plain}) AS plain, strip_accents(word) AS key FROM w WHERE {marked}
    """).fetchall()
    pairs = {(form, key) for form, key in pairs if key in keys}
    for letter, form in way.items():
        bare = con.execute("SELECT strip_accents(?)", [letter]).fetchone()[0]
        pairs |= {(bare + key[len(form):], key) for key in keys if key.startswith(form)}
    led = {}
    for form, key in pairs:
        led.setdefault(form, set()).add(key)
    return sorted((form, *key) for form, key in led.items() if len(key) == 1 and form not in keys and len(form) > 2)


def unfolded_words(con, build_csv: pathlib.Path, ways: list[dict[str, str]] | None = None) -> list[tuple[str, str]]:
    ways = ways or [LETTERS]
    forms = []
    for way in ways:
        folded = "word"
        for letter, plain in way.items():
            folded = f"replace({folded}, '{letter}', '{plain}')"
        forms.append(folded)
    marked = " OR ".join(f"contains(word, '{letter}')" for letter in sorted({x for way in ways for x in way}))
    return con.execute(f"""
        WITH w AS (
            SELECT DISTINCT unnest(string_split(nom_voie_norm || ' ' || nom_commune_norm, ' ')) AS word
            FROM read_csv('{build_csv}', header = true, all_varchar = true)
        ),
        m AS (SELECT unnest([{", ".join(forms)}]) AS plain, word FROM w WHERE {marked})
        SELECT plain, min(word) FROM m
        WHERE plain NOT IN (SELECT word FROM w) AND length(plain) > 2
        GROUP BY plain HAVING count(DISTINCT word) = 1
        ORDER BY plain
    """).fetchall()


def parse_letters(text: str) -> dict[str, str]:
    """"ø=oe,æ=ae" -> {"ø": "oe", "æ": "ae"}; anything that is not letters is refused (it goes into the query)."""
    way = dict(pair.split("=", 1) for pair in text.split(","))
    if not all(a.isalpha() and b.isalpha() for a, b in way.items()):
        raise argparse.ArgumentTypeError(f"expected letter=form pairs, got {text!r}")
    return way


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("build_csv", type=pathlib.Path)
    ap.add_argument("out", type=pathlib.Path)
    ap.add_argument("--letters", type=parse_letters, action="append", help="letter=form pairs, one way of writing")
    ap.add_argument("--shown", type=parse_letters, help="letter=form pairs of letters the names show and the keys fold")
    args = ap.parse_args(argv)
    if args.shown and args.letters:
        ap.error("--shown and --letters are two different tables")
    con = connect_tuned()
    rows = shown_words(con, args.build_csv, args.shown) if args.shown else unfolded_words(con, args.build_csv, args.letters)
    body = "".join(f"{plain}\t{word}\n" for plain, word in rows).encode("utf-8")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(gzip.compress(body, mtime=0))
    print(f"{args.out}: {len(rows)} words")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
