#!/usr/bin/env python3
"""Build the Finnish place reference from the GeoNames FI and AX dumps.

Same builder as Denmark, Switzerland, the United States and the others (prep/us_geonames_reference.py): populated places
with population >= 1000 plus every capital and administrative seat, with up to ten Latin alternate names, and the ADM1 rows
of the 19 regions (codes of prep/fi_regions.py). Åland has a dump of its own; its three districts are one region here.

Output: eval/reference/fi/geonames-places.json.gz, checked in; `--check` proves it still follows from data/geonames_fi.txt
byte for byte: the two dumps of 2026-12-23 one after the other (download.geonames.org/export/dump/FI.zip, AX.zip).
"""
import argparse
from pathlib import Path

from fi_regions import GEONAMES_ADMIN1_TO_REGION
from us_geonames_reference import build, encode

CODE = Path(__file__).resolve().parent.parent
DUMP = CODE / "data/geonames_fi.txt"
REFERENCE = CODE / "eval/reference/fi/geonames-places.json.gz"
REGIONS = frozenset(GEONAMES_ADMIN1_TO_REGION.values())


def finnish_reference(dump: Path) -> dict:
    reference = build(dump, REGIONS, GEONAMES_ADMIN1_TO_REGION)
    for state in reference["states"]:
        if state["code"] == "AHV":     # the dump names its three districts, not the region
            state["name"] = "Ahvenanmaa"
    return reference


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dump", type=Path, default=DUMP)
    ap.add_argument("--output", type=Path, default=REFERENCE)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    reference = finnish_reference(args.dump)
    raw = encode(reference)
    summary = (f"{reference['source']['places']} places, {len(reference['states'])} regions, "
               f"{len(raw)} bytes gzip")
    if args.check:
        if not args.output.is_file() or args.output.read_bytes() != raw:
            print(f"stale or missing: {args.output}")
            return 1
        print(f"FI place reference current: {summary}")
        return 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(raw)
    print(f"FI place reference written: {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
