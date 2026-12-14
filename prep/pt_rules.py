#!/usr/bin/env python3
"""Generate the Portuguese rule pack: common rules + Portuguese street types, their postal abbreviations, the particle at
the joint of type and name, the titles and the tail grammar (pt_overlay.json) + the commune_regions table (where each
place name lies in each region, from the GeoNames place reference prep/pt_geonames_reference.py).

Same mechanism and format as the Czech, Belgian and Polish packs; rules are data, the engine gets no per-country branch.
Survey of the INE address base through Overture 2026-11-18.0 (5.61 M dwellings, 2026-12-07/08, plan docs/state/pt-plan.md
§5.4): the sheet writes the type word in full (the adapter expands "R" -> "Rua"), so the pack teaches the engine the
postal and handwritten short forms people use ("Av.", "R.", "Tv.", "Estr.") and the particle at the joint
("Rua das Flores" ~ "Rua Flores", abbrev2 pairs as in Brazil). Titles stay as the source writes them ("Dr", "Prof",
"S"): the aliases carry the one expansion each has; the female forms (doutora, professora, dona) are a quality class.
The postal code is seven digits written "1000-001" before the town (`forms comma postal_city`, split 4). No region names
and no region codes in queries: every district is named after its capital town. "ap" is no postbox word here: it is
also the apartment ("Ap. 183") and the type "AP" nobody writes; "apartado" stays.
Freshness: `python3 prep/pt_rules.py --check`.
"""
import argparse
from pathlib import Path

from us_rules import check_pack, expected_pack, generate_pack

CODE = Path(__file__).resolve().parent.parent
MARKER = b"# Generated Portuguese additions from pt_overlay.json.\n"
REFERENCE = CODE / "eval/reference/pt/geonames-places.json.gz"  # GeoNames places (prep/pt_geonames_reference.py)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--common", type=Path, default=CODE / "rules")
    ap.add_argument("--overlay", type=Path, default=CODE / "rules/pt_overlay.json")
    ap.add_argument("--output", type=Path, default=CODE / "rules/pt")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--reference", type=Path, default=REFERENCE)
    args = ap.parse_args(argv)
    families = len(expected_pack(args.common, args.overlay, MARKER, args.reference))
    if args.check:
        problems = check_pack(args.common, args.overlay, args.output, MARKER, args.reference)
        if problems:
            print("\n".join(problems))
            return 1
        print(f"Portuguese rule pack current: {families} families")
    else:
        size = generate_pack(args.common, args.overlay, args.output, MARKER, args.reference)
        print(f"Portuguese rule pack generated: {families} families, {size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
