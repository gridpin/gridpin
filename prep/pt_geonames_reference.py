#!/usr/bin/env python3
"""Build the Portuguese place reference from the GeoNames PT dump.

Same builder as Czechia, the United States, Canada and Mexico (prep/us_geonames_reference.py): populated places with
population >= 1000 plus every capital and administrative seat, with up to ten Latin alternate names, and the ADM1 rows of
the 18 districts and the two autonomous regions. The reference carries the regions under the codes of
prep/pt_regions.py; Overture carries no region for Portuguese addresses.

Output: eval/reference/pt/geonames-places.json.gz, checked in; `--check` proves it still follows from
data/geonames_pt.txt byte for byte (dump of 2026-12-07, download.geonames.org/export/dump/PT.zip).
"""
import argparse
from pathlib import Path

from pt_regions import GEONAMES_ADMIN1_TO_REGION as GEONAMES_ADMIN1_TO_STATE
from us_geonames_reference import build, encode

CODE = Path(__file__).resolve().parent.parent
DUMP = CODE / "data/geonames_pt.txt"
REFERENCE = CODE / "eval/reference/pt/geonames-places.json.gz"
REGIONS = frozenset(GEONAMES_ADMIN1_TO_STATE.values())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dump", type=Path, default=DUMP)
    ap.add_argument("--output", type=Path, default=REFERENCE)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    reference = build(args.dump, REGIONS, GEONAMES_ADMIN1_TO_STATE)
    raw = encode(reference)
    summary = (f"{reference['source']['places']} places, {len(reference['states'])} regions, "
               f"{len(raw)} bytes gzip")
    if args.check:
        if not args.output.is_file() or args.output.read_bytes() != raw:
            print(f"stale or missing: {args.output}")
            return 1
        print(f"PT place reference current: {summary}")
        return 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(raw)
    print(f"PT place reference written: {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
