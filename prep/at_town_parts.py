#!/usr/bin/env python3
"""Austrian names that lead to several postal places, and the state every name lies in.

The sheet is keyed by the postal place under its full name. People also write the municipality ("Klosterneuburg" for its
six places) and names that several places bear ("St. Georgen", "Krems"); the engine asks such a line again with each of
them, the largest first (rules class 30, `town_parts`; query.rs town_parts_retry). Names of hamlets that repeat all over
the country ("Au", "Berg") are left out: the postcode tells them apart, a list of forty places does not.

The second table says in which state every name lies and where (`commune_regions` beside GeoNames; class 27).

    python3 prep/at_town_parts.py [--source data/at_adrreg/2026-10-01/zip] [--check]

Output: town_parts.tsv.gz, `<name>\\t<place>|<place>…`; town_regions.tsv.gz, `<name>\\t<STATE lat lon>;…`, the middle of its
houses in each state that holds at least 1 % of them.
"""
import argparse
import gzip
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from at_adrreg import FILE_DATE, check_source, houses, load_source, place_table, read_place_names  # noqa: E402
from at_places import forms, norm  # noqa: E402
from at_regions import REGION_OF_GKZ  # noqa: E402
from ch_town_parts import dump  # noqa: E402
from duck import connect_tuned  # noqa: E402

OUTPUT = CODE / "eval/reference/at"
# Villages the register keeps under their municipality alone, though people, the post and the signs write them: the
# Kleinwalsertal is one postal place, Mittelberg (three codes, 6991-6993).
VILLAGES = {"hirschegg": "Mittelberg", "riezlern": "Mittelberg", "kleinwalsertal": "Mittelberg"}
STATE_SHARE = 0.01                    # a name lies in a state that holds this share of its houses


def parts_table(rows) -> dict[str, list[str]]:
    """rows: (municipality number, municipality, place shown, short form, houses). A name that several places bear leads to
    them; a municipality of several places leads to those; a name of one place alone is left to the sheet itself."""
    size, inside, bearers, called = defaultdict(int), defaultdict(set), defaultdict(set), defaultdict(set)
    for gkz, municipality, place, short, houses_here in rows:
        size[place] += houses_here
        inside[gkz].add(place)
        for key in forms(place) | forms(short):
            bearers[key].add(place)
        for key in forms(municipality):
            called[key].add((gkz, municipality))
    table = {}
    for key in bearers.keys() | called.keys():
        borne = bearers.get(key, set())
        found = sorted(borne, key=lambda p: (-size[p], p))
        whole = called.get(key, set())
        # a head two municipalities share ("krems") opens neither: only one written so in full does
        for gkz, _name in sorted(whole if len(whole) == 1 else {(g, n) for g, n in whole if norm(n) == key}):
            found += sorted(inside[gkz] - set(found), key=lambda p: (-size[p], p))
        if len(found) > 1 or found and not borne:
            table[key] = found
    for name, place in VILLAGES.items():
        if place in size:
            known = sorted(bearers.get(name, ()), key=lambda p: (-size[p], p))
            table[name] = [*table.get(name, known), place]
    return table


def regions_of(rows, foreign) -> dict[str, list[str]]:
    """rows: (state, municipality, place shown, short form, houses, mean lat, mean lon) -> name -> ["TIR 47.26 11.39", …]."""
    held = defaultdict(lambda: [0, 0.0, 0.0])
    for state, municipality, place, short, n, lat, lon in rows:
        names = forms(municipality) | forms(place) | forms(short) | {k for f in foreign.get(place, ()) for k in forms(f)}
        for name in names:
            here = held[name, state]
            here[0] += n
            here[1] += n * lat
            here[2] += n * lon
    most = defaultdict(int)
    for (name, _state), (n, _lat, _lon) in held.items():
        most[name] = max(most[name], n)
    table = defaultdict(list)
    for (name, state), (n, lat, lon) in sorted(held.items()):
        if n >= STATE_SHARE * most[name]:
            table[name].append(f"{state} {lat / n:.4f} {lon / n:.4f}")
    return dict(table)


def tables(con, foreign) -> dict[str, bytes]:
    """The two files from the tables of the register (`house` of prep/at_adrreg.py)."""
    named = place_table(con)
    rows = [(gkz, named[place], n, lat, lon) for gkz, place, n, lat, lon in con.execute(
        "SELECT GKZ, place, count(*), avg(lat), avg(lon) FROM house GROUP BY ALL ORDER BY ALL").fetchall()]
    parts = parts_table([(g, t["municipality"], t["full"], t["short"], n) for g, t, n, _lat, _lon in rows])
    regions = regions_of([(REGION_OF_GKZ[g[0]], t["municipality"], t["full"], t["short"], n, lat, lon)
                          for g, t, n, lat, lon in rows], foreign)
    return {"town_parts.tsv.gz": dump(parts), "town_regions.tsv.gz": dump(regions, ";")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--source", type=Path, default=CODE / "data/at_adrreg" / FILE_DATE / "zip")
    ap.add_argument("--output", type=Path, default=OUTPUT)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    check_source(args.source)
    with tempfile.TemporaryDirectory() as tmp:
        con = connect_tuned(temp_directory=tmp)
        con.execute("LOAD spatial")
        load_source(con, args.source, Path(tmp))
        houses(con)
        made = tables(con, read_place_names())
    stale = []
    for name, raw in made.items():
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
