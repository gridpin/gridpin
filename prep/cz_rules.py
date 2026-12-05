#!/usr/bin/env python3
"""Generate the Czech rule pack: common rules + Czech street types, their abbreviations as street titles and the tail
grammar (cz_overlay.json) + the commune_regions table (where each place name lies in each region, from the GeoNames
place reference prep/cz_geonames_reference.py).

Same mechanism and format as the Belgian and Polish packs (prep/be_rules.py, prep/pl_rules.py); rules are data, the
engine gets no per-country branch. Survey of the RÚIAN address file of 31.10.2026 (3.02 M addresses, survey
2026-12-03): the type stands first ("náměstí" 557 streets, "nám." written short in the file itself 343,
"sídliště" 123, "nábřeží" 81, "třída" 54; "náves" 45 and the rest are under 50 and left out). The postal code is five
digits written "110 00" before the town (`forms comma postal_city`). No region names: the region is a number nobody
writes and its name repeats a town (Praha, Plzeň, Olomouc, Zlín). Titles with one expansion only; "sv" (svatého,
svaté, svatých) and "čs"/"čsl" are left for a quality cycle. The words of the registration number ("č.ev.") are not
number words: dropping one would turn a registration number into the descriptive number with the same digits.
Single-letter prepositions (U, K, V) and "Na", "Pod", "Za" are part of the name, not noise and not a type.
Freshness: `python3 prep/cz_rules.py --check`.
"""
import argparse
from pathlib import Path

from us_rules import check_pack, expected_pack, generate_pack

CODE = Path(__file__).resolve().parent.parent
MARKER = b"# Generated Czech additions from cz_overlay.json.\n"
REFERENCE = CODE / "eval/reference/cz/geonames-places.json.gz"  # GeoNames places (prep/cz_geonames_reference.py)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--common", type=Path, default=CODE / "rules")
    ap.add_argument("--overlay", type=Path, default=CODE / "rules/cz_overlay.json")
    ap.add_argument("--output", type=Path, default=CODE / "rules/cz")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--reference", type=Path, default=REFERENCE)
    args = ap.parse_args(argv)
    families = len(expected_pack(args.common, args.overlay, MARKER, args.reference))
    if args.check:
        problems = check_pack(args.common, args.overlay, args.output, MARKER, args.reference)
        if problems:
            print("\n".join(problems))
            return 1
        print(f"Czech rule pack current: {families} families")
    else:
        size = generate_pack(args.common, args.overlay, args.output, MARKER, args.reference)
        print(f"Czech rule pack generated: {families} families, {size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
