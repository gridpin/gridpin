#!/usr/bin/env python3
"""Generate the Finnish rule pack: common rules + the street types, short forms and titles of two languages and the tail
grammar (fi_overlay.json) + the commune_regions table (where each place name lies in each region, from the GeoNames place
reference prep/fi_geonames_reference.py) + the known_houses table (the houses an Overture place stands at,
prep/known_houses.py; a cityless "Satamakatu 9" is the one an office or a museum stands at).

Same mechanism and format as the Danish and Swiss packs; rules are data, the engine gets no per-country branch. Survey of
the Ryhti register, answers of 2026-12-23 (3.88 M rows): the type ends one word ("Hämeentie", "Tavastvägen") and stands apart
only after a name of several words ("Eino Leinon katu"). Short forms carry their dot ("Hämeenk."): they are
written out before the search; without the dot "k", "t" and "kj" end other words too and are read only when the line as
written found no house. The words "as" (flat) and "As" (the tail of an office, "Orivesi As") meet; the flat is read only
with a number after a house. People do not write a region, but the engine reads no tail without the codes.
Freshness: `python3 prep/fi_rules.py --check`.
"""
import argparse
from pathlib import Path

from us_rules import check_pack, expected_pack, generate_pack

CODE = Path(__file__).resolve().parent.parent
MARKER = b"# Generated Finnish additions from fi_overlay.json.\n"
REFERENCE = CODE / "eval/reference/fi/geonames-places.json.gz"  # GeoNames places (prep/fi_geonames_reference.py)
# words shown with "ä", "ö", "å", written with two letters ("haemeentie" -> "hameentie"; unfolded_words.py --shown)
UNFOLDED = CODE / "eval/reference/fi/unfolded_words.tsv.gz"
# the houses an Overture place stands at (prep/known_houses.py): class 28, cityless homonyms
KNOWN = CODE / "eval/reference/fi/known_houses.tsv.gz"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--common", type=Path, default=CODE / "rules")
    ap.add_argument("--overlay", type=Path, default=CODE / "rules/fi_overlay.json")
    ap.add_argument("--output", type=Path, default=CODE / "rules/fi")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--reference", type=Path, default=REFERENCE)
    ap.add_argument("--unfolded", type=Path, default=UNFOLDED)
    ap.add_argument("--known", type=Path, default=KNOWN)
    args = ap.parse_args(argv)
    families = len(expected_pack(args.common, args.overlay, MARKER, args.reference, known=args.known, unfolded=args.unfolded))
    if args.check:
        problems = check_pack(args.common, args.overlay, args.output, MARKER, args.reference, known=args.known, unfolded=args.unfolded)
        if problems:
            print("\n".join(problems))
            return 1
        print(f"Finnish rule pack current: {families} families")
    else:
        size = generate_pack(args.common, args.overlay, args.output, MARKER, args.reference, known=args.known, unfolded=args.unfolded)
        print(f"Finnish rule pack generated: {families} families, {size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
