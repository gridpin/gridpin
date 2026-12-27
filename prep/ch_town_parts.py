#!/usr/bin/env python3
"""Municipality -> the places it holds, for a line that names the municipality instead of the postal place.

The sheet of Switzerland is keyed by the postal place ("Ballmoos", "Vella"), as the post writes it; 971 thousand of the
3.2 million houses stand in a place that does not bear the name of its municipality ("Jegenstorf", "Lumnezia"), and
people write the municipality as well (2 to 4 % of real addresses, 2026-12-22). The engine asks such a line again with
each place of the municipality (rules class 30, `town_parts`; query.rs town_parts_retry). A place that belongs to several
municipalities stands under each where it holds a house. A name several places bear once their canton is left off ("Wil",
"Buchs") leads to those places, the largest first: read by its first letters it was "Wilen" or "Büchslen".

The second table says in which canton every name lies and where. GeoNames, the reference of the other sheets
(`commune_regions`), knows no place for 41 % of the houses, "Genève", "St. Gallen" and "Sion" among them: the engine could
not tell that "1204 Genève, GE" names the canton of the town, and the right house had the confidence of a dropped town.

    python3 prep/ch_town_parts.py [--source data/ch_gebadr/2026-12-22] [--check]

Output: town_parts.tsv.gz, `<municipality>\\t<place>|<place>…`, the place with most houses first; town_regions.tsv.gz,
`<name>\\t<CANTON lat lon>;…`, the middle of its houses in each canton that holds at least 1 % of them.
"""
import argparse
import gzip
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ch_gebadr import FILE_DATE, check_source, load_source, norm, place_forms, read_place_names  # noqa: E402
from duck import connect_tuned  # noqa: E402

OUTPUT = CODE / "eval/reference/ch"
BORDER = "~"                           # marks a place at the border (query.rs town_holds_part)
PART_SHARE = 0.05                      # a place belongs to a municipality that holds this share of its houses
CANTON_SHARE = 0.01                   # a name lies in a canton that holds this share of its houses there


def parts_table(rows) -> dict[str, list[str]]:
    """rows: (municipality, place, houses). A name several places bear ("Buchs", "Wil") leads to them; a municipality
    leads to its places. A name of one place that has nothing else under it is left out."""
    inside, size = defaultdict(set), defaultdict(int)
    for municipality, place, houses in rows:
        inside[municipality].add(place)
        size[place] += houses
    here = {(m, p): h for m, p, h in rows}
    bearers = defaultdict(set)
    for place in size:
        for form in {place} | place_forms(place):
            bearers[norm(form)].add(place)
    claims = defaultdict(set)
    for municipality in inside:
        for form in {municipality} | place_forms(municipality):
            claims[norm(form)].add(municipality)
    table = {}
    for key in bearers.keys() | claims.keys():
        found = sorted(bearers.get(key, ()), key=lambda p: (-size[p], p)) if len(bearers.get(key, ())) > 1 else []
        # "Thurnen" and "Thürnen" meet in one key; of names told apart by a bracket ("Buchs (AG)") the places of none
        whole = claims.get(key, set())
        for municipality in sorted(whole if len(whole) == 1 else {m for m in whole if norm(m) == key}):
            more = sorted(inside[municipality] - set(found), key=lambda p: (-here[municipality, p], p))
            # five houses of Wittenbach stand in St. Gallen: "Dorfstrasse 5, St. Gallen" is not Wittenbach's
            found += [p if here[municipality, p] >= PART_SHARE * size[p] else BORDER + p for p in more]
        if set(found) - (bearers.get(key, set()) if len(bearers.get(key, ())) == 1 else set()):
            table[key] = found
    return table


def wgs84(east: float, north: float) -> tuple[float, float]:
    """LV95 metres -> latitude, longitude: the approximate formulas of swisstopo, good to a metre."""
    y, x = (east - 2_600_000) / 1e6, (north - 1_200_000) / 1e6
    lon = 2.6779094 + 4.728982 * y + 0.791484 * y * x + 0.1306 * y * x * x - 0.0436 * y ** 3
    lat = 16.9023892 + 3.238272 * x - 0.270978 * y * y - 0.002528 * x * x - 0.0447 * y * y * x - 0.0140 * x ** 3
    return lat * 100 / 36, lon * 100 / 36


def regions_of(rows, foreign) -> dict[str, list[str]]:
    """rows: (municipality, place, canton, houses, mean east, mean north) -> name -> ["GE 46.2048 6.1430", …]."""
    held = defaultdict(lambda: [0, 0.0, 0.0])
    for municipality, place, canton, houses, east, north in rows:
        for name in {municipality} | place_forms(municipality) | {place} | place_forms(place) | set(foreign.get(place, ())):
            here = held[norm(name), canton]
            here[0] += houses
            here[1] += houses * east
            here[2] += houses * north
    most = defaultdict(int)
    for (name, _canton), (houses, _e, _n) in held.items():
        most[name] = max(most[name], houses)
    table = defaultdict(list)
    for (name, canton), (houses, east, north) in sorted(held.items()):
        if houses >= CANTON_SHARE * most[name]:
            lat, lon = wgs84(east / houses, north / houses)
            table[name].append(f"{canton} {lat:.4f} {lon:.4f}")
    return dict(table)


def dump(table, between="|") -> bytes:
    text = "".join(f"{key}\t{between.join(table[key])}\n" for key in sorted(table))
    return gzip.compress(text.encode("utf-8"), mtime=0)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--source", type=Path, default=CODE / "data/ch_gebadr" / FILE_DATE)
    ap.add_argument("--output", type=Path, default=OUTPUT)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    check_source(args.source)
    with tempfile.TemporaryDirectory() as tmp:
        con = connect_tuned()
        load_source(con, args.source, Path(tmp))
        rows = con.execute("""SELECT COM_NAME, substr(ZIP_LABEL, 6), COM_CANTON, count(*),
                avg(CAST(ADR_EASTING AS DOUBLE)), avg(CAST(ADR_NORTHING AS DOUBLE)) FROM adr
            WHERE ADR_STATUS = 'real' AND regexp_matches(coalesce(ADR_NUMBER, ''), '^[0-9]') GROUP BY ALL
            ORDER BY ALL""").fetchall()
    parts = parts_table([(r[0], r[1], r[3]) for r in rows])
    regions = regions_of(rows, read_place_names())
    stale = []
    for name, raw in (("town_parts.tsv.gz", dump(parts)), ("town_regions.tsv.gz", dump(regions, ";"))):
        path = args.output / name
        if args.check:
            if not path.is_file() or gzip.decompress(path.read_bytes()) != gzip.decompress(raw):
                stale.append(f"stale: {path}")
        else:
            path.write_bytes(raw)
            lines = gzip.decompress(raw).decode().splitlines()
            print(f"{name}: names {len(lines)}, longest {max(ln.count('|') + ln.count(';') + 1 for ln in lines)}, "
                  f"{len(raw)} bytes")
    if args.check:
        print("\n".join(stale) or "town tables current")
    return 1 if stale else 0


if __name__ == "__main__":
    raise SystemExit(main())
