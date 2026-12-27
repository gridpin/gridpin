#!/usr/bin/env python3
"""Generate the Norwegian rule pack: common rules + Norwegian street types, short forms and titles and the tail grammar
(no_overlay.json) + the commune_regions table (where each place name lies in each county, from the GeoNames place
reference prep/no_geonames_reference.py).

Same mechanism and format as the Danish and Swiss packs; rules are data, the engine gets no per-country branch. Survey of
the address file of 2026-12-19 (2.57 M street addresses): the type usually ends one word ("Kirkeveien", 1.39 M rows end in
"-veien" or "-vegen"), "vei", "gate" and "veg" stand apart. One street type has up to four forms in two written norms
(gate, gata, gaten; vei, veien, veg, vegen), so a short form has one reading here and the engine's definite types reach
the others. Short forms carry their dot: without it "g" and "v" end other words. "Oslo" is a county and a town, so it is
not among the names of the counties; Viken, "Vestfold og Telemark" and "Troms og Finnmark" have come apart again and name none.

The words written without "å", "ø", "æ", "ŋ" and "ŧ" come from four passes of prep/unfolded_words.py (letters the keys keep;
"å", which the keys fold, by the names as shown: alone, and together with "ø" and "æ" for "Maaloey" and "Maaloy") and are
merged here: `--merge A B C D`. A form with two words is left out. The places whose whole name the words do not reach
("Aas", "Baerum") are aliases: prep/no_ascii_aliases.py.
Freshness: `python3 prep/no_rules.py --check`.
"""
import argparse
import gzip
from collections import defaultdict
from pathlib import Path

from us_rules import check_pack, expected_pack, generate_pack

CODE = Path(__file__).resolve().parent.parent
MARKER = b"# Generated Norwegian additions from no_overlay.json.\n"
REFERENCE = CODE / "eval/reference/no/geonames-places.json.gz"  # GeoNames places (prep/no_geonames_reference.py)
UNFOLDED = CODE / "eval/reference/no/unfolded_words.tsv.gz"     # class 29, all passes
ALIASES = CODE / "eval/reference/no/ascii_aliases.tsv.gz"       # class 1 (prep/no_ascii_aliases.py)


def merged(*tables: Path) -> tuple[bytes, int]:
    """The union of word tables, a form that leads to different words left out; the number of such forms."""
    words = defaultdict(set)
    for table in tables:
        for line in gzip.decompress(table.read_bytes()).decode("utf-8").splitlines():
            form, word = line.split("\t")
            words[form].add(word)
    body = "".join(f"{form}\t{next(iter(found))}\n" for form, found in sorted(words.items()) if len(found) == 1)
    return body.encode("utf-8"), sum(len(found) > 1 for found in words.values())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--common", type=Path, default=CODE / "rules")
    ap.add_argument("--overlay", type=Path, default=CODE / "rules/no_overlay.json")
    ap.add_argument("--output", type=Path, default=CODE / "rules/no")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--reference", type=Path, default=REFERENCE)
    ap.add_argument("--unfolded", type=Path, default=UNFOLDED)
    ap.add_argument("--aliases", type=Path, default=ALIASES)
    ap.add_argument("--merge", type=Path, nargs="+", help="merge word tables into --unfolded first")
    args = ap.parse_args(argv)
    if args.merge:
        body, dropped = merged(*args.merge)
        args.unfolded.write_bytes(gzip.compress(body, compresslevel=9, mtime=0))
        print(f"Norwegian words without their letters: {body.count(10)} forms, {dropped} with two words left out")
    families = len(expected_pack(args.common, args.overlay, MARKER, args.reference, unfolded=args.unfolded, aliases=args.aliases))
    if args.check:
        problems = check_pack(args.common, args.overlay, args.output, MARKER, args.reference, unfolded=args.unfolded, aliases=args.aliases)
        if problems:
            print("\n".join(problems))
            return 1
        print(f"Norwegian rule pack current: {families} families")
    else:
        size = generate_pack(args.common, args.overlay, args.output, MARKER, args.reference, unfolded=args.unfolded, aliases=args.aliases)
        print(f"Norwegian rule pack generated: {families} families, {size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
