#!/usr/bin/env python3
"""Generate the Danish rule pack: common rules + Danish street types, short forms and titles and the tail grammar
(dk_overlay.json) + the commune_regions table (where each place name lies in each region, from the GeoNames place
reference prep/dk_geonames_reference.py).

Same mechanism and format as the Portuguese, Czech and Belgian packs; rules are data, the engine gets no per-country
branch. Survey of the Danish address register DAR, export no. 842 of 2026-12-11 (2.62 M entries): the type is usually the end of one word ("Nørregade"), a word of its own in some 8 % of the
rows; the register itself holds "Gl.", "Gl" and "Gammel" as names of different streets, so the titles carry one
expansion each, and the two-way readings ("Sdr." is Sønder and Søndre) are left out. The postal code is four digits
before the town. The region codes are never written by people, but the engine reads no tail without them.
The short floor words "st", "kl", "th", "tv", "mf" are not junk words: "St." also stands in the names of streets and towns.
Freshness: `python3 prep/dk_rules.py --check`.
"""
import argparse
from pathlib import Path

from us_rules import check_pack, expected_pack, generate_pack

CODE = Path(__file__).resolve().parent.parent
MARKER = b"# Generated Danish additions from dk_overlay.json.\n"
REFERENCE = CODE / "eval/reference/dk/geonames-places.json.gz"  # GeoNames places (prep/dk_geonames_reference.py)
# words of the sheet keys with "ø" and "æ" by the forms written without them (prep/unfolded_words.py): class 29
UNFOLDED = CODE / "eval/reference/dk/unfolded_words.tsv.gz"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--common", type=Path, default=CODE / "rules")
    ap.add_argument("--overlay", type=Path, default=CODE / "rules/dk_overlay.json")
    ap.add_argument("--output", type=Path, default=CODE / "rules/dk")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--reference", type=Path, default=REFERENCE)
    ap.add_argument("--unfolded", type=Path, default=UNFOLDED)
    args = ap.parse_args(argv)
    families = len(expected_pack(args.common, args.overlay, MARKER, args.reference, unfolded=args.unfolded))
    if args.check:
        problems = check_pack(args.common, args.overlay, args.output, MARKER, args.reference, unfolded=args.unfolded)
        if problems:
            print("\n".join(problems))
            return 1
        print(f"Danish rule pack current: {families} families")
    else:
        size = generate_pack(args.common, args.overlay, args.output, MARKER, args.reference, unfolded=args.unfolded)
        print(f"Danish rule pack generated: {families} families, {size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
