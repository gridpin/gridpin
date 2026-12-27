#!/usr/bin/env python3
"""Generate the Austrian rule pack: common rules + the street types, short forms and the tail grammar (at_overlay.json) +
the commune_regions table (where each place name lies in each state, from the GeoNames place reference
prep/at_geonames_reference.py and the register, prep/at_town_parts.py).

Same mechanism and format as the Swiss and Danish packs; rules are data, the engine gets no per-country branch. Survey of
the address register, file of 2026-10-01 (2.51 M houses): a third of the rows writes "ß" ("Mariahilfer Straße"), people
write "Str.", "Strasse" and the glued "Mariahilferstr."; one row in five has a village where the street stands; a slash
after the number is a stair, a floor and a door, never a second house, so `number_fraction` is not set.
Freshness: `python3 prep/at_rules.py --check`.
"""
import argparse
from pathlib import Path

from us_rules import check_pack, expected_pack, generate_pack

CODE = Path(__file__).resolve().parent.parent
MARKER = b"# Generated Austrian additions from at_overlay.json.\n"
REFERENCE = CODE / "eval/reference/at/geonames-places.json.gz"  # GeoNames places (prep/at_geonames_reference.py)
# words shown with an umlaut, written with two letters ("zuerich" -> "zurich"; prep/unfolded_words.py --shown): class 29
UNFOLDED = CODE / "eval/reference/at/unfolded_words.tsv.gz"
# the places of each municipality and of each shared name (prep/at_town_parts.py): class 30
PARTS = CODE / "eval/reference/at/town_parts.tsv.gz"
# the state and the middle of every name of the register, beside the GeoNames places: class 27
TOWNS = CODE / "eval/reference/at/town_regions.tsv.gz"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--common", type=Path, default=CODE / "rules")
    ap.add_argument("--overlay", type=Path, default=CODE / "rules/at_overlay.json")
    ap.add_argument("--output", type=Path, default=CODE / "rules/at")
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
        print(f"Austrian rule pack current: {families} families")
    else:
        size = generate_pack(args.common, args.overlay, args.output, MARKER, args.reference, unfolded=args.unfolded, parts=args.parts,
                             towns=args.towns)
        print(f"Austrian rule pack generated: {families} families, {size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
