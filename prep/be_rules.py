#!/usr/bin/env python3
"""Generate the Belgian rule pack: common rules + French and Dutch street types, their abbreviations and street titles
(be_overlay.json) + the commune_regions table (where each place name lies in each region, from the GeoNames place
reference prep/be_geonames_reference.py).

Same mechanism and format as the Polish and New Zealand packs (prep/pl_rules.py, prep/nz_rules.py); rules are data, the
engine gets no per-country branch. Survey of the 7.0 M Belgian addresses of Overture 2026-11-18.0 (survey 2026-11-27): the French type stands first ("rue" 1.81 M, "chaussee"
130 k, "clos", "dreve", "thier"), the Dutch type is glued to the end of the name ("Kerkstraat"; a separate type word
only 25 k "steenweg", 16 k "baan") and is not a type word of the pack: a glued and a separate form meet in a quality cycle. The postal code is four digits before the town ("Leiestraat 30, 8500 Kortrijk"):
`forms comma postal_city`, no region names (the province and the town share a name: Antwerpen, Liege, Namur). A box
follows the house ("12 bus 3", "12 bte 3": `flat_marks`); "b" alone is left out, it is also the letter of a house.
Titles with one expansion in both languages only ("burg" -> burgemeester); "st", "dr", "gen" read Sint/Saint,
Dokter/Docteur and are left for a quality cycle (a later quality cycle).
+ the known_houses table (the houses an Overture place stands at, prep/known_houses.py; a cityless "Kerkstraat 12"
goes to the house of the church) + the postal place names the sheet lacks, as commune aliases ("4020 Jupille-sur-Meuse"
-> Liège, prep/be_village_aliases.py). Freshness: `python3 prep/be_rules.py --check`.
"""
import argparse
from pathlib import Path

from us_rules import check_pack, expected_pack, generate_pack

CODE = Path(__file__).resolve().parent.parent
MARKER = b"# Generated Belgian additions from be_overlay.json.\n"
REFERENCE = CODE / "eval/reference/be/geonames-places.json.gz"  # GeoNames places (prep/be_geonames_reference.py)
# the houses an Overture place stands at (prep/known_houses.py): class 28, cityless homonyms
KNOWN = CODE / "eval/reference/be/known_houses.tsv.gz"
# postal place names the sheet lacks -> their commune (prep/be_village_aliases.py): class 1, commune_alias
ALIASES = CODE / "eval/reference/be/village_aliases.tsv.gz"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--common", type=Path, default=CODE / "rules")
    ap.add_argument("--overlay", type=Path, default=CODE / "rules/be_overlay.json")
    ap.add_argument("--output", type=Path, default=CODE / "rules/be")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--reference", type=Path, default=REFERENCE)
    ap.add_argument("--known", type=Path, default=KNOWN)
    ap.add_argument("--aliases", type=Path, default=ALIASES)
    args = ap.parse_args(argv)
    families = len(expected_pack(args.common, args.overlay, MARKER, args.reference, known=args.known, aliases=args.aliases))
    if args.check:
        problems = check_pack(args.common, args.overlay, args.output, MARKER, args.reference, known=args.known, aliases=args.aliases)
        if problems:
            print("\n".join(problems))
            return 1
        print(f"Belgian rule pack current: {families} families")
    else:
        size = generate_pack(args.common, args.overlay, args.output, MARKER, args.reference, known=args.known, aliases=args.aliases)
        print(f"Belgian rule pack generated: {families} families, {size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
