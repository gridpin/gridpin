#!/usr/bin/env python3
"""Postal place names of Belgium the sheet lacks, each with the commune it lies in.

A Belgian postal code covers several villages ("4020 Jupille-sur-Meuse", "4000 Glain"), and the build input names one
of them, so a line with another village of the code read a place the sheet does not know: silent where the street and
house are on the sheet ("Rue Auguste Ponson 3, 4020 Jupille-Sur-Meuse"). The postal place list of GeoNames (one row per
code and place name, with a point) gives the names; a name the sheet already has, as a commune or a place of a code,
is left out, since an alias replaces the name it keys. The commune is the one of the build address of that code
nearest the GeoNames point; a name that lands in two communes is left out.

    python3 prep/be_village_aliases.py data/build_be.csv.gz eval/reference/be/geonames-postal-BE.zip \\
        eval/reference/be/village_aliases.tsv.gz

Output: gzip TSV `<name>\\t<commune>`, both normalized as the engine normalizes a display name (prep/normalize.NORM
in Python). Source and licence: GeoNames postal codes (download.geonames.org/export/zip/BE.zip), CC BY 4.0.
"""
import argparse
import collections
import csv
import gzip
import io
import math
import pathlib
import re
import unicodedata
import zipfile

SAMPLE = 20  # every 20th build address of a code is enough to find the commune nearest a place point


def normalize(value: str) -> str:
    folded = unicodedata.normalize("NFKD", value.lower())
    folded = "".join(c for c in folded if not unicodedata.combining(c)).replace("đ", "d")
    return " ".join(re.sub(r"[-'’`./,;()]", " ", folded).split())


def sheet_names(build_csv: pathlib.Path):
    """The names the sheet answers to (communes and the places of each code), and sampled points per code."""
    names, points = set(), collections.defaultdict(list)
    with gzip.open(build_csv, "rt", encoding="utf-8", newline="") as handle:
        rows = csv.reader(handle)
        header = next(rows)
        at = {name: header.index(name) for name in ("nom_commune_norm", "code_postal", "lon", "lat", "provincia_norm")}
        for i, row in enumerate(rows):
            commune = row[at["nom_commune_norm"]]
            names.add(commune)
            # "pc4020|liege_|luik|luttich": the code, then the places the build input names for it
            names.update(place.rstrip("_") for place in row[at["provincia_norm"]].split("|")[1:])
            if i % SAMPLE == 0:
                points[row[at["code_postal"]]].append((float(row[at["lat"]]), float(row[at["lon"]]), commune))
    return names, points


def village_aliases(build_csv: pathlib.Path, postal_zip: pathlib.Path) -> tuple[dict[str, str], collections.Counter]:
    names, points = sheet_names(build_csv)
    text = zipfile.ZipFile(postal_zip).read("BE.txt").decode("utf-8")
    aliases, doubtful, stats = {}, set(), collections.Counter()
    for line in io.StringIO(text):
        fields = line.rstrip("\n").split("\t")
        code, name, lat, lon = fields[1], normalize(fields[2]), float(fields[9]), float(fields[10])
        if name in names:
            stats["known to the sheet"] += 1
            continue
        near = points.get(code)
        if not near:
            stats["code not on the sheet"] += 1
            continue
        scale = math.cos(math.radians(lat))
        commune = min(near, key=lambda p: (p[0] - lat) ** 2 + ((p[1] - lon) * scale) ** 2)[2]
        if aliases.get(name, commune) != commune:
            doubtful.add(name)
        aliases[name] = commune
    for name in doubtful:
        del aliases[name]
    stats["in two communes"] = len(doubtful)
    stats["aliases"] = len(aliases)
    return aliases, stats


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("build_csv", type=pathlib.Path)
    ap.add_argument("postal_zip", type=pathlib.Path)
    ap.add_argument("output", type=pathlib.Path)
    args = ap.parse_args(argv)
    aliases, stats = village_aliases(args.build_csv, args.postal_zip)
    body = "".join(f"{name}\t{aliases[name]}\n" for name in sorted(aliases)).encode()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(gzip.compress(body, mtime=0))
    print(f"{args.output}: {dict(stats)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
