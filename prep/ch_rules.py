#!/usr/bin/env python3
"""Generate the Swiss rule pack: common rules + the street types, short forms and titles of four languages and the tail
grammar (ch_overlay.json) + the commune_regions table (where each place name lies in each canton, from the GeoNames place
reference prep/ch_geonames_reference.py).

Same mechanism and format as the Danish, Portuguese and Czech packs; rules are data, the engine gets no per-country
branch. Survey of the official address register, file of 2026-12-22 (3.26 M entrances): "-strasse" ends the word in 1.18 M
rows, Chemin, Route and Rue open the French names, Via the Italian ones. "St." is both Sankt and Saint, so it stands among
the words with several readings (street_directions), not among the titles. A canton whose name is also a town ("Zürich",
"Genève") is read by its code or with the word for a canton before it ("Kanton Zürich", "canton de Genève").
Freshness: `python3 prep/ch_rules.py --check`.
"""
import argparse
from pathlib import Path

from us_rules import check_pack, expected_pack, generate_pack

CODE = Path(__file__).resolve().parent.parent
MARKER = b"# Generated Swiss additions from ch_overlay.json.\n"
REFERENCE = CODE / "eval/reference/ch/geonames-places.json.gz"  # GeoNames places (prep/ch_geonames_reference.py)
# words shown with an umlaut, written with two letters ("zuerich" -> "zurich"; prep/unfolded_words.py --shown): class 29
UNFOLDED = CODE / "eval/reference/ch/unfolded_words.tsv.gz"
# the places of each municipality (prep/ch_town_parts.py): class 30
PARTS = CODE / "eval/reference/ch/town_parts.tsv.gz"
# the canton and the middle of every name of the register, beside the GeoNames places: class 27
TOWNS = CODE / "eval/reference/ch/town_regions.tsv.gz"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--common", type=Path, default=CODE / "rules")
    ap.add_argument("--overlay", type=Path, default=CODE / "rules/ch_overlay.json")
    ap.add_argument("--output", type=Path, default=CODE / "rules/ch")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--reference", type=Path, default=REFERENCE)
    ap.add_argument("--unfolded", type=Path, default=UNFOLDED)
    ap.add_argument("--parts", type=Path, default=PARTS)
    ap.add_argument("--towns", type=Path, default=TOWNS)
    args = ap.parse_args(argv)
    families = len(expected_pack(args.common, args.overlay, MARKER, args.reference, unfolded=args.unfolded, parts=args.parts,
                             towns=args.towns))
    if args.check:
        problems = check_pack(args.common, args.overlay, args.output, MARKER, args.reference, unfolded=args.unfolded, parts=args.parts,
                             towns=args.towns)
        if problems:
            print("\n".join(problems))
            return 1
        print(f"Swiss rule pack current: {families} families")
    else:
        size = generate_pack(args.common, args.overlay, args.output, MARKER, args.reference, unfolded=args.unfolded, parts=args.parts,
                             towns=args.towns)
        print(f"Swiss rule pack generated: {families} families, {size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
