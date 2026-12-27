#!/usr/bin/env python3
"""Austria: the official address register -> the sheet's build input (data/at_norm.parquet).

Austria is not read from Overture: its rows there are the same register half a year older. The input is the free edition
of the register ("Adresse Relationale Tabellen - Stichtagsdaten", BEV, CC BY 4.0), published for 1 April and 1 October;
the file of 2026-10-01 was downloaded on 2026-12-23 from data.bev.gv.at and is pinned here by sha256.

A row of the sheet is an address with a house number of one to four digits: the street as the register writes it (a
village without streets stands there itself: "Lengau 1"), the number, its letter or the second number of a span ("12-14"),
the postcode, the postal place under its full name (prep/at_places.py), the point in WGS84. The point is the building
when the address has exactly one and it stands within 150 m, else the point of the address. Coordinates come in three
zones, each row names its own. Numbers of plots ("GNR"), "opposite 8" and addresses without a number are only counted;
stairs ("12/3"), blocks and garden plots are parts of a house and are not rows.

Layouts (GRIDPIN_AT_LAYOUT):
  k -- control: the place as shown, no second names;
  a -- second names that one place alone bears: the short form of the post, "St." and "Sankt", the municipality, the names
       in Slovene, Croatian, Hungarian and other languages (eval/reference/at/place_names.tsv);
  b -- (default) as a, and the localities that lie wholly in one place ("Weidling", "Hietzing").
A name that several places bear is never a second name; the table town_parts (prep/at_town_parts.py) leads to them.

    python3 prep/at_adrreg.py [--source data/at_adrreg/2026-10-01/zip] [--work DIR]
"""
import argparse
import hashlib
import json
import os
import sys
import tempfile
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from at_places import CLASSES, forms, full_name, locality_name, norm, second_names  # noqa: E402
from at_regions import REGION_OF_GKZ  # noqa: E402
from duck import connect_tuned  # noqa: E402
from overture import NORM, check_paid_workspace  # noqa: E402

FILE_DATE = "2026-10-01"
ARCHIVE = "register.zip"
ARCHIVE_SHA256 = "3696f8de70d69847d9f305330500f45836cea3e59884693bdd52fa6220f8f0e1"
LAYOUTS = ("k", "a", "b")
TABLES = {
    "ADRESSE": ("ADRCD", "GKZ", "OKZ", "PLZ", "SKZ", "HAUSNRTEXT", "HAUSNRZAHL1", "HAUSNRBUCHSTABE1", "HAUSNRVERBINDUNG1",
                "HAUSNRZAHL2", "HAUSNRBUCHSTABE2", "GNRADRESSE", "RW", "HW", "EPSG"),
    "GEBAEUDE": ("ADRCD", "RW", "HW", "EPSG"),
    "GEMEINDE": ("GKZ", "GEMEINDENAME"),
    "ORTSCHAFT": ("GKZ", "OKZ", "ORTSNAME"),
    "STRASSE": ("SKZ", "STRASSENNAME", "STRASSENNAMENZUSATZ", "GKZ", "ZUSTELLORT", "ZUSTELLORT_ID"),
}
ZONES = ("31254", "31255", "31256")   # MGI / Austria GK West, Central, East
BOX = (9.4, 17.3, 46.3, 49.1)         # lon, lat of the country with a margin
NEAR = 150                            # metres: a single building farther from its address is not its point
HOUSE_SHARE = 0.97                    # houses among the rows of a sound file; 99.2 % on 2026-10-01
UNEXPLAINED = 60                      # places whose full name is not found; 31 in the file of 2026-10-01
MUNICIPALITY_ALONE = 0.99             # one place holding this share of a municipality bears its name
PLACE_NAMES = CODE / "eval/reference/at/place_names.tsv"
DIGITS36 = "0123456789abcdefghijklmnopqrstuvwxyz"

SOURCE_LINE = "© Österreichisches Adressregister, Stichtagsdaten vom 01.10.2026"
CREDIT = (
    f"{SOURCE_LINE} (Bundesamt für Eich- und Vermessungswesen, BEV), licensed under CC BY 4.0 "
    "(https://creativecommons.org/licenses/by/4.0/). Source: https://data.bev.gv.at. The data has been reformatted and "
    "indexed by GridPin: full names of places, one point per address, coordinates in WGS84; it is provided as-is, without "
    "warranties. Recipients must keep this source statement.")


def layout() -> str:
    value = os.environ.get("GRIDPIN_AT_LAYOUT", "b").strip().lower()
    if value not in LAYOUTS:
        raise SystemExit(f"STOP: GRIDPIN_AT_LAYOUT={value!r}; expected one of {LAYOUTS}")
    return value


def key_sql(col: str) -> str:
    return NORM.format(col=f"replace(lower({col}), 'ß', 'ss')")


# --- the archive -------------------------------------------------------------------------------------------------

def check_source(source: Path) -> None:
    """The archive is the pinned one, byte for byte."""
    path = source / ARCHIVE
    if not path.is_file():
        raise SystemExit(f"STOP: {path} missing: the Austrian input is data/at_adrreg/{FILE_DATE}/zip/{ARCHIVE}")
    with path.open("rb") as fh:
        digest = hashlib.file_digest(fh, "sha256").hexdigest()
    if digest != ARCHIVE_SHA256:
        raise SystemExit(f"STOP: {path} sha256 {digest} is not the pinned {ARCHIVE_SHA256}")


def load_source(con, source: Path, work: Path) -> None:
    """One table per CSV file of the archive, the columns above as text."""
    with zipfile.ZipFile(source / ARCHIVE) as z, tempfile.TemporaryDirectory(dir=work) as tmp:
        for table, cols in TABLES.items():
            [member] = [n for n in z.namelist() if Path(n).name == f"{table}.csv"]
            csv = Path(tmp) / "table.csv"
            with z.open(member) as src, csv.open("wb") as dst:
                while chunk := src.read(1 << 22):
                    dst.write(chunk)
            con.execute(f"CREATE TABLE {table} AS SELECT {', '.join(cols)} FROM read_csv('{csv}', delim = ';', "
                        "header = true, all_varchar = true, quote = '\"')")


# --- houses ------------------------------------------------------------------------------------------------------

def _wgs84(prefix: str = "") -> str:
    """The point of a row: each zone is its own projection, so the source is a constant in every branch."""
    point = f"ST_Point(TRY_CAST({prefix}RW AS DOUBLE), TRY_CAST({prefix}HW AS DOUBLE))"
    return "CASE " + " ".join(
        f"WHEN {prefix}EPSG = '{z}' THEN ST_Transform({point}, 'EPSG:{z}', 'EPSG:4326', always_xy := true)" for z in ZONES
    ) + " END"


def houses(con) -> None:
    """Table address: every row of ADRESSE with its street, number and point; table house: those that go to the sheet, one
    per (place, postcode, street, number)."""
    con.execute(f"""CREATE TABLE building AS
        SELECT ADRCD, count(*) AS buildings, any_value(ST_X(g)) AS lon, any_value(ST_Y(g)) AS lat
        FROM (SELECT ADRCD, {_wgs84()} AS g FROM GEBAEUDE) GROUP BY 1""")
    con.execute(f"""CREATE TABLE address AS
        WITH a AS (SELECT *, {_wgs84()} AS g FROM ADRESSE),
        p AS (SELECT a.*, ST_X(a.g) AS alon, ST_Y(a.g) AS alat, coalesce(b.buildings, 0) AS buildings, b.lon AS blon,
                b.lat AS blat, sqrt(pow((b.lat - alat) * 111195, 2) + pow((b.lon - alon) * 111195 * cos(radians(alat)), 2)) AS away
              FROM a LEFT JOIN building b USING (ADRCD))
        SELECT CAST(p.ADRCD AS BIGINT) AS id, p.GKZ, p.OKZ, p.PLZ AS postcode, s.SKZ, s.ZUSTELLORT_ID AS place,
            s.STRASSENNAME AS street, {key_sql('s.STRASSENNAME')} AS key, coalesce(s.STRASSENNAMENZUSATZ, '') AS addition,
            GNRADRESSE = '1' AS plot, coalesce(HAUSNRTEXT, '') <> '' AS worded,
            CASE WHEN regexp_full_match(HAUSNRZAHL1, '[0-9]{{1,4}}') THEN CAST(HAUSNRZAHL1 AS INTEGER) END AS numero,
            coalesce(HAUSNRZAHL1, '') = '' AS unnumbered,
            coalesce(HAUSNRVERBINDUNG1, '') AS link,
            CASE WHEN HAUSNRVERBINDUNG1 = '-' AND HAUSNRBUCHSTABE1 IS NULL AND HAUSNRBUCHSTABE2 IS NULL
                      AND regexp_full_match(HAUSNRZAHL2, '[0-9]{{1,4}}') THEN HAUSNRZAHL2
                 ELSE lower(coalesce(HAUSNRBUCHSTABE1, '')) END AS rep,
            buildings, away, coalesce(buildings = 1 AND away <= {NEAR}, false) OR alon IS NULL AS at_building,
            round(CASE WHEN at_building THEN blon ELSE alon END, 6) AS lon,
            round(CASE WHEN at_building THEN blat ELSE alat END, 6) AS lat
        FROM p JOIN STRASSE s ON s.SKZ = p.SKZ""")
    umlaut_twins(con)
    con.execute("""CREATE TABLE good AS SELECT * FROM address
        WHERE NOT plot AND NOT worded AND numero IS NOT NULL AND numero > 0 AND lon IS NOT NULL""")
    con.execute("""CREATE TABLE house AS SELECT * FROM good
        QUALIFY row_number() OVER (PARTITION BY place, postcode, key, numero, rep ORDER BY id) = 1""")


def umlaut_twins(con) -> None:
    """Streets of one place that differ by an umlaut alone ("Brünner Straße" and "Brunner Straße" of Vienna) share the key,
    which has no umlauts, and stood in the sheet as one street under one name. The one with the umlaut gets the key of its
    other spelling ("bruenner strasse"); the engine asks for it when the line writes the umlaut (query.rs umlaut_twin)."""
    letters = "regexp_replace(replace(lower(street), 'ß', 'ss'), '[^a-zäöü]', '', 'g')"
    spelled = key_sql("replace(replace(replace(lower(street), 'ä', 'ae'), 'ö', 'oe'), 'ü', 'ue')")
    con.execute(f"""UPDATE address SET key = {spelled} WHERE regexp_matches(lower(street), '[äöü]') AND (place, key) IN
        (SELECT (place, key) FROM address GROUP BY place, key HAVING count(DISTINCT {letters}) > 1)""")


def check_houses(con, unexplained: int) -> None:
    """The stops of the plan: the sheet is not written over a broken file."""
    one = lambda sql: con.execute(sql).fetchone()[0] or 0  # noqa: E731
    problems = []
    total = one("SELECT count(*) FROM ADRESSE")
    if (n := one("SELECT count(*) FROM address")) != total:
        problems.append(f"{n} rows with a street of {total}")
    if n := one("SELECT count(*) - count(DISTINCT ADRCD) FROM ADRESSE"):
        problems.append(f"{n} repeated address codes")
    if n := one(f"SELECT count(*) FROM ADRESSE WHERE EPSG NOT IN {ZONES} OR EPSG IS NULL"):
        problems.append(f"{n} rows of an unknown zone")
    if n := one("SELECT count(*) FROM address WHERE NOT regexp_full_match(postcode, '[1-9][0-9]{3}') OR postcode IS NULL"):
        problems.append(f"{n} rows without a postcode")
    if n := one("SELECT count(*) FROM address WHERE coalesce(key, '') = '' OR coalesce(place, '') = ''"):
        problems.append(f"{n} rows without a street or a place")
    if (n := one("SELECT count(*) FROM good")) < HOUSE_SHARE * total:
        problems.append(f"only {n} of {total} rows are houses")
    if n := one(f"""SELECT count(*) FROM good
                    WHERE NOT (lon BETWEEN {BOX[0]} AND {BOX[1]} AND lat BETWEEN {BOX[2]} AND {BOX[3]})"""):
        problems.append(f"{n} points outside Austria")
    if n := one("SELECT count(*) FROM (SELECT GKZ FROM GEMEINDE GROUP BY 1 HAVING left(GKZ, 1) NOT BETWEEN '1' AND '9')"):
        problems.append(f"{n} municipalities of an unknown state")
    if unexplained > UNEXPLAINED:
        problems.append(f"{unexplained} places without a full name")
    if problems:
        raise SystemExit("STOP: address register: " + "; ".join(problems))


# --- places ------------------------------------------------------------------------------------------------------

def _rows(con, table: str, columns: str, rows) -> None:
    con.execute(f"CREATE OR REPLACE TABLE {table} ({columns})")
    if rows:
        import pandas as pd
        names = [c.split()[0] for c in columns.split(",")]
        con.register("rows_df", pd.DataFrame(rows, columns=names))
        con.execute(f"INSERT INTO {table} SELECT * FROM rows_df")
        con.unregister("rows_df")


def read_place_names(path: Path = PLACE_NAMES) -> dict[str, list[str]]:
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln and not ln.startswith("#")]
    return {name: others.split("|") for name, others in (ln.split("\t") for ln in lines)}


def place_table(con) -> dict[str, dict]:
    """Place id -> short, full, class, the locality in its name, municipality. A place belongs to one municipality."""
    localities, out = defaultdict(set), {}
    for gkz, name in con.execute("SELECT GKZ, ORTSNAME FROM ORTSCHAFT").fetchall():
        localities[gkz].add(name)
    for place, short, gkz, municipality in con.execute("""SELECT DISTINCT s.ZUSTELLORT_ID, s.ZUSTELLORT, s.GKZ, g.GEMEINDENAME
            FROM STRASSE s JOIN GEMEINDE g USING (GKZ) WHERE s.SKZ IN (SELECT SKZ FROM ADRESSE) ORDER BY ALL""").fetchall():
        if place in out:
            raise SystemExit(f"STOP: place {place} has two names or municipalities")
        full, kind, tail = full_name(short, municipality, localities[gkz])
        out[place] = {"short": short, "full": full, "class": kind, "tail": tail, "gkz": gkz, "municipality": municipality}
    return out


def name_tiers(con, table, foreign, lay: str) -> list[dict[str, set[str]]]:
    """The names each place is written by, the stronger tier first (at_places.second_names)."""
    if lay == "k":
        return []
    written = {p: forms(t["full"]) | forms(t["short"]) | (forms(t["tail"]) if t["tail"] else set()) for p, t in table.items()}
    for place in alone_in_municipality(con):
        written[place] |= forms(table[place]["municipality"])
    inside = localities_inside(con)
    by_name = defaultdict(set)                     # a name of a place or of a locality -> the places it means
    for place, t in table.items():
        by_name[t["full"]].add(place)
    known = set(by_name) | {name for (name,) in con.execute("SELECT DISTINCT ORTSNAME FROM ORTSCHAFT").fetchall()}
    if missing := sorted(set(foreign) - known):
        raise SystemExit(f"STOP: place_names.tsv names places the register does not have: {missing}")
    other = defaultdict(set)
    for name, names in foreign.items():
        bearers = by_name.get(name) or inside.get(name, set())
        if len(bearers) == 1:                      # "Bach" is a dozen hamlets: its Slovene name leads to none of them
            other[next(iter(bearers))] |= {k for n in names for k in forms(n)}
    tiers = [written, dict(other)]
    if lay == "b":
        near = defaultdict(set)
        for name, places in inside.items():
            for place in places:
                district = locality_name(name)
                near[place] |= forms(district)
                if district != name:               # "Wien,Hietzing": people write "Wien-Hietzing" as well
                    near[place].add(norm(f"{table[place]['full']} {district}"))
        tiers.append(dict(near))
    return tiers


def alone_in_municipality(con) -> list[str]:
    """Places that hold (nearly) all houses of their municipality."""
    return [p for (p,) in con.execute(f"""SELECT place FROM (SELECT GKZ, place, count(*) AS n,
        sum(count(*)) OVER (PARTITION BY GKZ) AS whole FROM house GROUP BY 1, 2)
        WHERE n >= {MUNICIPALITY_ALONE} * whole ORDER BY 1""").fetchall()]


def localities_inside(con) -> dict[str, set[str]]:
    """Name of a locality -> the places of the localities so named; a locality spread over several places is left out."""
    out, spread = defaultdict(set), set()
    for name, places in con.execute("""SELECT o.ORTSNAME, list(DISTINCT h.place ORDER BY h.place) FROM house h
            JOIN ORTSCHAFT o USING (GKZ, OKZ) GROUP BY h.GKZ, h.OKZ, o.ORTSNAME ORDER BY ALL""").fetchall():
        if len(places) == 1:
            out[name].add(places[0])
        else:
            spread.add(name)
    return {name: places for name, places in out.items() if name not in spread}


def places(con, lay: str, foreign) -> dict[str, dict]:
    """Table district (place -> code, name shown, its key, second names)."""
    table = place_table(con)
    smallest = dict(con.execute("SELECT place, min(postcode) FROM house GROUP BY 1").fetchall())
    table = {p: t for p, t in table.items() if p in smallest}
    alone, _shared = second_names({p: norm(t["full"]) for p, t in table.items()}, name_tiers(con, table, foreign, lay))
    under, rows = Counter(), []
    for place in sorted(table, key=lambda p: (smallest[p], table[p]["full"], p)):
        pc, t = smallest[place], table[place]
        i = under[pc]
        under[pc] += 1
        if i >= 36 * 36:
            raise SystemExit(f"STOP: more than {36 * 36} places under postcode {pc}")
        t.update(code=f"at{pc}{DIGITS36[i // 36]}{DIGITS36[i % 36]}", seconds=sorted(alone[place]))
        rows.append((place, t["code"], t["full"], norm(t["full"]), "|".join(t["seconds"])))
    _rows(con, "district", "place VARCHAR, code VARCHAR, town VARCHAR, town_key VARCHAR, seconds VARCHAR", rows)
    return table


# --- rows of the sheet ---------------------------------------------------------------------------------------------

def prepare_from_tables(con, lay: str, foreign) -> dict[str, dict]:
    """Everything after the reads: the rows of the layout in view sheet_row."""
    houses(con)
    table = places(con, lay, foreign)
    check_houses(con, sum(t["class"] == "unexplained" for t in table.values()))
    # two streets of one name in one place are told apart by the addition the register gives them: a row more, not in the count
    con.execute(f"""CREATE TABLE added AS
        SELECT g.* REPLACE (street || ', ' || addition AS street, key || ' ' || {key_sql('addition')} AS key)
        FROM good g JOIN (SELECT place, key FROM good GROUP BY ALL HAVING count(DISTINCT SKZ) > 1) t USING (place, key)
        WHERE addition <> '' AND NOT starts_with({key_sql('addition')}, key)
        QUALIFY row_number() OVER (PARTITION BY place, postcode, g.key, addition, numero, rep ORDER BY id) = 1""")
    con.execute("""CREATE VIEW sheet_row AS
        SELECT numero, rep, street AS nom_voie, key AS nom_voie_norm, CAST(postcode AS INTEGER) AS code_postal,
               postcode AS code_postal_display, d.code AS code_insee, d.town AS nom_commune, d.town_key AS nom_commune_norm,
               d.seconds AS provincia_norm, lon, lat, row_kind
        FROM (SELECT *, 'own' AS row_kind FROM house UNION ALL SELECT *, 'added' FROM added) JOIN district d USING (place)""")
    return table


def stats(con, lay: str, table) -> dict:
    one = lambda sql: int(con.execute(sql).fetchone()[0] or 0)  # noqa: E731
    kinds = dict(con.execute("SELECT row_kind, count(*) FROM sheet_row GROUP BY 1").fetchall())
    classes = Counter(t["class"] for t in table.values())
    return {
        "country": "AT", "at_layout": lay, "file_date": FILE_DATE, "archive_sha256": ARCHIVE_SHA256,
        "rows_source": one("SELECT count(*) FROM ADRESSE"),
        "rows_plot": one("SELECT count(*) FROM address WHERE plot"),
        "rows_worded": one("SELECT count(*) FROM address WHERE NOT plot AND worded"),
        "rows_unnumbered": one("SELECT count(*) FROM address WHERE NOT plot AND NOT worded AND unnumbered"),
        "rows_number_too_long": one("SELECT count(*) FROM address WHERE NOT plot AND NOT worded AND NOT unnumbered AND numero IS NULL"),
        "rows_number_zero": one("SELECT count(*) FROM address WHERE NOT plot AND NOT worded AND numero = 0"),
        "rows_without_point": one("SELECT count(*) FROM address WHERE NOT plot AND NOT worded AND numero > 0 AND lon IS NULL"),
        "spans": one("SELECT count(*) FROM house WHERE regexp_full_match(rep, '[0-9]+')"),
        "links_dropped": one("SELECT count(*) FROM house WHERE link <> '' AND NOT regexp_full_match(rep, '[0-9]+')"),
        "repeated_dropped": one("SELECT count(*) FROM good") - one("SELECT count(*) FROM house"),
        "houses_main": one("SELECT count(*) FROM house"),
        "at_building": one("SELECT count(*) FROM house WHERE at_building"),
        "building_too_far": one(f"SELECT count(*) FROM house WHERE buildings = 1 AND away > {NEAR}"),
        "places": len(table), "place_classes": {c: classes[c] for c in CLASSES},
        "second_names": sum(len(t["seconds"]) for t in table.values()),
        "added_rows": kinds.get("added", 0), "rows_kept": sum(kinds.values()),
        "houses_by_state": {REGION_OF_GKZ[d]: n for d, n in con.execute(
            "SELECT left(GKZ, 1), count(*) FROM house GROUP BY 1 ORDER BY 1").fetchall()},
    }


def manifest() -> dict:
    """The provenance of the sheet (SEC_META). The credit names the date of the data the licence asks for: the terms inside
    the archive still name the edition before it (01.04.2026), its status file and the catalogue name 01.10.2026."""
    return {
        "country": "at", "layer": "addresses", "license": "CC-BY-4.0",
        "sources": f"Austrian address register (Adresse Relationale Tabellen - Stichtagsdaten), BEV, edition of {FILE_DATE}; "
                   "place reference: GeoNames (CC BY 4.0)",
        "source_release": FILE_DATE,
        "attribution": CREDIT + " Place reference (c) GeoNames (CC BY 4.0)",
        "metadata": {"file_date": FILE_DATE},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--source", type=Path, default=CODE / "data/at_adrreg" / FILE_DATE / "zip")
    ap.add_argument("--work", type=Path, default=CODE / "data/at_build")
    args = ap.parse_args(argv)
    lay = layout()
    data = CODE / "data"
    check_paid_workspace(data)
    check_source(args.source)
    args.work.mkdir(parents=True, exist_ok=True)
    con = connect_tuned(temp_directory=args.work, max_temp_directory_size_bytes=10 * 2**30)
    con.execute("SET memory_limit = '4GB'; LOAD spatial")
    load_source(con, args.source, args.work)
    table = prepare_from_tables(con, lay, {} if lay == "k" else read_place_names())
    con.execute(f"COPY (SELECT * EXCLUDE (row_kind) FROM sheet_row) TO '{data / 'at_norm.parquet'}' "
                "(FORMAT parquet, COMPRESSION zstd)")
    result = stats(con, lay, table)
    body = json.dumps(result, ensure_ascii=False, indent=2)
    (data / "at_stats.json").write_text(body, encoding="utf-8")
    (data / "at_manifest.json").write_text(json.dumps(manifest(), ensure_ascii=False, indent=2), encoding="utf-8")
    print(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
