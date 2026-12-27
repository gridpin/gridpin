#!/usr/bin/env python3
"""Finland: the building addresses of the Ryhti system (Syke) -> the sheet's build input (data/fi_norm.parquet).

Finland is not read from Overture: its Finnish rows lack Åland, the Swedish street names and the kind of the building. The
input is two WFS layers of the Finnish Environment Institute, "open_address" (addresses of completed buildings) and
"open_building", fetched municipality by municipality on 2026-12-23 (prep/fi_ryhti_fetch.py). The service keeps no past
editions, so the answers in data/fi_ryhti/<date>/ are the only copy; one digest over all of them is pinned here.

A row of the register is a building at an address, a row of the sheet is an address: the buildings in use, one point for
all of them (a dwelling before a sauna or a shed, the one nearest the middle of its kind), turned from EPSG:3067 into
WGS84. The commune of the sheet is the post office ("Koski Tl"), its code "fi", the smallest postcode of the office and
"0". A second part of the number is either the end of a range ("76-78": the row of 76, and one of 78 if nobody has it) or
a number inside the plot ("108-8": the number 108 with the tail "8").

Layouts (GRIDPIN_FI_LAYOUT):
  k          -- control: the first name of the street and of the office, nothing else;
  a (default)-- a second row of the house under the Swedish name of its street, second names of the office (its Swedish
                name, its municipality in both languages, the name without its tail), the second number of a range;
  b          -- as a, and one row with the number 0 for a named place without any numbered building.
A name is never written over another street of the same postcode.

    python3 prep/fi_ryhti.py [--source data/fi_ryhti/2026-12-23] [--work DIR]
"""
import argparse
import hashlib
import json
import os
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from duck import connect_tuned  # noqa: E402
from fi_regions import STATFI_REGION_TO_REGION  # noqa: E402
from overture import NORM, check_paid_workspace  # noqa: E402

FILE_DATE = "2026-12-23"              # the day the layers were fetched; the register changes every day
SOURCE_SHA256 = "de9516b5fddd1fc5ee9ee2ddf2eddd19d702f444b116e96784480172df09b3c1"                    # digest over the fetched answers (source_digest)
LAYOUTS = ("k", "a", "b")
LAYERS = {
    "open_address": (
        "building_key", "postal_office_fin", "postal_office_swe", "address_name_fin", "address_name_swe",
        "number_part_of_address_number", "subdivision_letter_of_address_number", "number_part_of_address_number2",
        "subdivision_letter_of_address_number2", "municipality_number", "postal_code", "location_geometry_data"),
    "open_building": ("building_key", "main_purpose", "life_cycle_state", "demolition_date"),
}
MUNICIPALITIES = CODE / "eval/reference/fi/municipalities.tsv"
PLACES = CODE / "eval/reference/fi/geonames-places.json.gz"
BOX = (19.0, 31.7, 59.3, 70.2)        # lon, lat of the country with a margin
NOT_IN_USE = ("05", "06", "07")       # life cycle: out of use, demolished, never built
# Which building of an address carries its point: blocks of flats, small houses, public buildings, offices and works,
# summer houses, saunas, outbuildings, unknown.
KIND_RANK = {"06": 1, "05": 2, "07": 3, "02": 4, "01": 5, "04": 6, "03": 7}
RANGE_STEP = 20                       # "76-78" is a range, "466-41" and "108-8" are not
OFFICE_APART_M = 50_000               # two groups of postcodes this far apart are two offices of one name
OFFICE_ROWS = 20                      # fewer rows than this make no office of their own ("33101 Tampere", one row)
MUNICIPALITY_SHARE, MUNICIPALITY_HOUSES = 0.05, 50   # an office bears a municipality that holds this much of it
WIDE_PLACE_M = 2_000                  # a named place without numbers is one point only when it is not wider
BARE_STREET = r"regexp_replace(street, '^(.+?) *[(,].*$', '\1')"   # "Suonteentie (Vapunsaari)" -> "Suonteentie"
# "Saarijärventie 144" with an empty number field: the number stands in the name (994 rows)
NUMBER_INSIDE = "^(.*(?:tie|katu|kuja|polku|raitti|vägen|gatan|gränden|stigen)) ([0-9]{1,5}) ?([a-z]?)$"
TAILS = {"kk": "kirkonkylä", "as": "asema", "tl": ""}   # tails of an office with their full words ("tl": an old county)


def layout() -> str:
    value = os.environ.get("GRIDPIN_FI_LAYOUT", "a").strip().lower()
    if value not in LAYOUTS:
        raise SystemExit(f"STOP: GRIDPIN_FI_LAYOUT={value!r}; expected one of {LAYOUTS}")
    return value


# --- the answers of the service ----------------------------------------------------------------------------------

def source_digest(source: Path) -> str:
    """One sha256 over the name and the sha256 of every fetched answer."""
    whole = hashlib.sha256()
    for layer in LAYERS:
        for path in sorted((source / layer).glob("*.csv.gz")):
            with path.open("rb") as fh:
                whole.update(f"{layer}/{path.name} {hashlib.file_digest(fh, 'sha256').hexdigest()}\n".encode())
    return whole.hexdigest()


def check_source(source: Path) -> None:
    if not (source / "open_address").is_dir():
        raise SystemExit(f"STOP: {source} missing: the only copy of the Finnish input is data/fi_ryhti/{FILE_DATE}/")
    if (found := source_digest(source)) != SOURCE_SHA256:
        raise SystemExit(f"STOP: {source}: digest {found} is not the pinned {SOURCE_SHA256}")


def load_source(con, source: Path) -> None:
    """One table per layer, its columns as text."""
    for layer, cols in LAYERS.items():
        con.execute(f"CREATE TABLE {layer} AS SELECT {', '.join(cols)} FROM read_csv('{source / layer}/*.csv.gz', "
                    "header = true, all_varchar = true, delim = ',', quote = '\"', escape = '\"')")


# --- names -------------------------------------------------------------------------------------------------------

def norm(text: str) -> str:
    """The key of a name, as NORM of prep/overture.py writes it ("ä" -> "a")."""
    low = unicodedata.normalize("NFD", text.lower())
    low = "".join(c for c in low if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[-'’`./,;()ʻʼ‘]", " ", low).split())


def shown(office: str, known: dict[str, str]) -> str:
    """The office as people write it: the register has capitals only ("KOSKI TL" -> "Koski Tl")."""
    if (name := known.get(office.lower())):
        return name
    words = ["-".join(part[:1].upper() + part[1:] for part in word.split("-")) for word in office.lower().split()]
    return " ".join([words[0]] + [w.lower() if TAILS.get(w.lower()) else w for w in words[1:]]) if words else ""


def office_groups(centres) -> dict[tuple[str, str], str]:
    """(office, postcode) -> the postcode that names its group: the smallest one with OFFICE_ROWS rows. centres: (office,
    postcode, east, north, rows); postcodes of one name nearer than OFFICE_APART_M to a member of a group belong to it, a
    group of fewer rows joins the largest one of its name."""
    out = {}
    by_office = defaultdict(list)
    for office, *centre in centres:
        by_office[office].append(tuple(centre))
    for office, codes in by_office.items():
        left, groups = sorted(codes), []
        while left:
            group, queue = [], [left.pop(0)]
            while queue:
                here = queue.pop()
                group.append(here)
                near = [c for c in left if (c[1] - here[1]) ** 2 + (c[2] - here[2]) ** 2 <= OFFICE_APART_M ** 2]
                left = [c for c in left if c not in near]
                queue += near
            groups.append(group)
        groups.sort(key=lambda g: (-sum(c[3] for c in g), min(g)))
        kept = [g for g in groups if sum(c[3] for c in g) >= OFFICE_ROWS] or groups[:1]
        kept[0] = kept[0] + [c for g in groups if g not in kept and g[0] not in kept[0] for c in g]
        for group in kept:
            first = min([c[0] for c in group if c[3] >= OFFICE_ROWS] or [c[0] for c in group])
            out.update({(office, c[0]): first for c in group})
    return out


def tail_forms(name: str) -> set[str]:
    """Other names of an office with a tail: "Orivesi As" -> "Orivesi", "Orivesi asema"."""
    base, _, tail = name.rpartition(" ")
    if not base or tail.lower() not in TAILS:
        return set()
    full = TAILS.get(tail.lower())
    return {norm(base)} | ({norm(f"{base} {full}")} if full else set())


def second_names(offices, swedish, municipalities) -> dict[str, set[str]]:
    """commune code -> second names (keys). offices: code -> shown name; swedish: code -> its Swedish names;
    municipalities: code -> names of the municipalities it bears. The Swedish name and the name without the tail are
    given only where no other office has them; the municipality is given even where another office has its name."""
    wanted = {code: {norm(s) for s in swedish.get(code, ())} | tail_forms(name) for code, name in offices.items()}
    bearers = defaultdict(set)
    for code, name in offices.items():
        for key in wanted[code] | {norm(name)}:
            bearers[key].add(code)
    out = {}
    for code, name in offices.items():
        free = {key for key in wanted[code] if bearers[key] == {code}}
        out[code] = (free | {norm(m) for m in municipalities.get(code, ())}) - {norm(name), ""}
    return out


# --- the tables --------------------------------------------------------------------------------------------------

def _rows(con, table: str, columns: str, rows) -> None:
    con.execute(f"CREATE OR REPLACE TABLE {table} ({columns})")
    if rows:
        import pandas as pd
        con.register("rows_df", pd.DataFrame(rows, columns=[c.split()[0] for c in columns.split(",")]))
        con.execute(f"INSERT INTO {table} SELECT * FROM rows_df")
        con.unregister("rows_df")


def register_rows(con) -> None:
    """Table entry: the rows of buildings in use with a named street, their number read (rules 1, 3, 7 of the plan)."""
    bare = lambda col: f"CASE WHEN inside THEN regexp_replace({col}, '{NUMBER_INSIDE}', '\\1') ELSE {col} END"  # noqa: E731
    rank = " ".join(f"WHEN '{kind}' THEN {n}" for kind, n in KIND_RANK.items())
    con.execute(f"""CREATE TABLE paired AS
        SELECT a.*, b.building_key IS NOT NULL AS has_building, right(b.main_purpose, 2) AS kind,
               coalesce(right(b.life_cycle_state, 2), '') IN {NOT_IN_USE} AS out_of_use,
               coalesce(b.demolition_date, '') <> '' AS demolished
        FROM open_address a LEFT JOIN open_building b USING (building_key)""")
    con.execute(f"""CREATE TABLE entry AS
        WITH named AS (SELECT * REPLACE ({bare('address_name_fin')} AS address_name_fin,
                       {bare('address_name_swe')} AS address_name_swe,
                       CASE WHEN inside THEN regexp_extract(address_name_fin, '{NUMBER_INSIDE}', 2)
                            ELSE number_part_of_address_number END AS number_part_of_address_number,
                       CASE WHEN inside THEN regexp_extract(address_name_fin, '{NUMBER_INSIDE}', 3)
                            ELSE subdivision_letter_of_address_number END AS subdivision_letter_of_address_number)
            FROM (SELECT *, coalesce(number_part_of_address_number, '') = ''
                         AND regexp_matches(coalesce(address_name_fin, ''), '{NUMBER_INSIDE}') AS inside FROM paired)),
        r AS (SELECT building_key, coalesce(address_name_fin, '') AS fin, coalesce(address_name_swe, '') AS swe, inside,
                   coalesce(nullif(postal_office_fin, ''), postal_office_swe, '') AS office,
                   coalesce(postal_office_swe, '') AS office_swe, municipality_number AS mun,
                   CASE WHEN regexp_full_match(coalesce(postal_code, ''), '[0-9]{{5}}') AND postal_code <> '00000'
                        THEN postal_code ELSE '' END AS postcode,
                   TRY_CAST(number_part_of_address_number AS INTEGER) AS n1,
                   lower(coalesce(subdivision_letter_of_address_number, '')) AS l1,
                   TRY_CAST(number_part_of_address_number2 AS INTEGER) AS n2,
                   lower(coalesce(subdivision_letter_of_address_number2, '')) AS l2,
                   CASE kind {rank} ELSE 8 END AS rank, ST_GeomFromText(location_geometry_data) AS g
            FROM named WHERE NOT out_of_use AND NOT demolished)
        SELECT * EXCLUDE (g), CASE WHEN fin <> '' THEN fin ELSE swe END AS street, ST_X(g) AS east, ST_Y(g) AS north,
               coalesce(n2 > n1 AND (n2 - n1) % 2 = 0 AND n2 - n1 <= {RANGE_STEP} AND l1 = '' AND l2 = '', false) AS is_range
        FROM r WHERE fin <> '' OR swe <> ''""")


def communes(con, municipalities, known) -> None:
    """Table commune (code, name) and office_commune (office, postcode, mun -> code): rule 4 of the plan. A row without
    a postcode or an office goes to the commune of its municipality."""
    groups = office_groups(con.execute("""SELECT office, postcode, median(east), median(north), count(*) FROM entry
        WHERE office <> '' AND postcode <> '' GROUP BY 1, 2 ORDER BY 1, 2""").fetchall())
    rows = [(office, postcode, "", f"fi{first}0") for (office, postcode), first in sorted(groups.items())]
    names = {f"fi{first}0": shown(office, known) for (office, _), first in groups.items()}
    by_name = defaultdict(set)
    for code, name in names.items():
        by_name[norm(name)].add(code)
    for mun, in con.execute("SELECT DISTINCT mun FROM entry WHERE office = '' OR postcode = '' ORDER BY 1").fetchall():
        name = municipalities[mun][0]
        code = min(by_name[norm(name)]) if by_name[norm(name)] else f"fim{mun}00"
        names.setdefault(code, name)
        rows.append(("", "", mun, code))
    _rows(con, "office_commune", "office VARCHAR, postcode VARCHAR, mun VARCHAR, code VARCHAR", rows)
    _rows(con, "commune_name", "code VARCHAR, name VARCHAR", sorted(names.items()))


def addresses(con) -> None:
    """Table house: one row per address with the point of its main building nearest the middle of its kind (rule 2)."""
    con.execute("""CREATE TABLE placed AS
        SELECT e.* EXCLUDE (postcode), CASE WHEN e.office = '' THEN '' ELSE e.postcode END AS postcode, c.code AS commune,
               lower(e.street) AS street_id
        FROM entry e JOIN office_commune c ON CASE WHEN e.office = '' OR e.postcode = '' THEN c.mun = e.mun
             ELSE c.office = e.office AND c.postcode = e.postcode END""")
    # in steps, not one statement: DuckDB 1.5.3 fails on the two windows of it together
    same = "PARTITION BY commune, postcode, street_id, n1, l1, n2, l2"
    con.execute(f"CREATE TABLE main_kind AS SELECT * FROM placed QUALIFY rank = min(rank) OVER ({same})")
    con.execute(f"""CREATE TABLE mid AS SELECT *, avg(east) OVER ({same}) AS e0, avg(north) OVER ({same}) AS n0,
        max(east) OVER ({same}) - min(east) OVER ({same}) AS de, max(north) OVER ({same}) - min(north) OVER ({same}) AS dn
        FROM main_kind""")
    con.execute(f"""CREATE TABLE house AS SELECT * EXCLUDE (e0, n0, de, dn, rank), sqrt(de * de + dn * dn) AS spread FROM mid
        QUALIFY row_number() OVER ({same}
                ORDER BY round(power(east - e0, 2) + power(north - n0, 2), 3), building_key, street, swe) = 1""")
    con.execute("DROP TABLE mid; DROP TABLE main_kind")
    con.execute(f"""ALTER TABLE house ADD COLUMN key VARCHAR;
        UPDATE house SET key = {NORM.format(col=BARE_STREET)};
        ALTER TABLE house ADD COLUMN lon DOUBLE; ALTER TABLE house ADD COLUMN lat DOUBLE;
        UPDATE house SET lon = round(ST_X(p), 6), lat = round(ST_Y(p), 6) FROM (SELECT rowid AS r,
            ST_Transform(ST_Point(east, north), 'EPSG:3067', 'EPSG:4326', always_xy := true) AS p FROM house) t
        WHERE t.r = house.rowid""")


def check_houses(con) -> None:
    """The stops of the plan: the sheet is not written over a broken answer of the service."""
    one = lambda sql: con.execute(sql).fetchone()[0] or 0  # noqa: E731
    west, east, south, north = BOX
    problems = []
    if (lost := one("SELECT count(*) FROM entry") - one("SELECT count(*) FROM placed")):
        problems.append(f"{lost} rows without a commune")
    total = one("SELECT count(*) FROM paired")
    if (n := one("SELECT count(*) FROM paired WHERE NOT has_building")) > 0.01 * total:
        problems.append(f"{n} addresses of buildings the other layer does not have")
    if n := one(f"SELECT count(*) FROM house WHERE NOT (lon BETWEEN {west} AND {east} AND lat BETWEEN {south} AND {north})"):
        problems.append(f"{n} points outside Finland")
    if (n := one("SELECT count(*) FROM placed WHERE postcode = ''")) > 15_000:
        problems.append(f"{n} rows without a post office")
    if problems:
        raise SystemExit("STOP: Ryhti: " + "; ".join(problems))


def borne_municipalities(offices, parts, municipalities):
    """Commune code -> the names of the municipalities it bears; parts: (commune, municipality, houses, share of it).

    A part under MUNICIPALITY_SHARE bears the name from MUNICIPALITY_HOUSES houses on, but not when an office of that name
    exists: 1.4 % of Klaukkala lies in Vantaa, and "Kielotie 13, 01300 Vantaa" was its house 19 km away."""
    own = {norm(name) for name in offices.values()}
    held = defaultdict(set)
    for code, mun, n, share in parts:
        if share >= MUNICIPALITY_SHARE or (n >= MUNICIPALITY_HOUSES and norm(municipalities[mun][0]) not in own):
            held[code] |= set(municipalities[mun][:2])
    return held


def places(con, lay: str, municipalities) -> None:
    """Table district: commune code -> name and second names (rule 5)."""
    offices = dict(con.execute("SELECT code, name FROM commune_name").fetchall())
    names = {code: set() for code in offices}
    if lay != "k":
        swedish = defaultdict(set)
        for code, name in con.execute("SELECT DISTINCT commune, office_swe FROM house WHERE office_swe <> ''").fetchall():
            swedish[code].add(name)
        parts = con.execute("""SELECT commune, mun, count(*) AS n, n / sum(n) OVER (PARTITION BY commune) FROM house
            GROUP BY 1, 2 ORDER BY 1, 2""").fetchall()
        names = second_names(offices, swedish, borne_municipalities(offices, parts, municipalities))
    _rows(con, "district", "code VARCHAR, name VARCHAR, key VARCHAR, seconds VARCHAR",
          [(code, name, norm(name), "|".join(sorted(names[code]))) for code, name in sorted(offices.items())])


def numbered(con, lay: str) -> None:
    """Table keyed: the rows of the sheet before their names -- the house itself, then the extra rows of the layout."""
    tail = "CASE WHEN n2 IS NULL THEN l1 WHEN is_range THEN '' ELSE CAST(n2 AS VARCHAR) || l2 END"
    con.execute(f"""CREATE TABLE own AS SELECT commune, postcode, street, swe, fin, key, n1 AS numero, {tail} AS rep, lon,
            lat, n2, is_range FROM house WHERE n1 IS NOT NULL
        QUALIFY row_number() OVER (PARTITION BY commune, postcode, key, n1, {tail} ORDER BY n2 NULLS FIRST, street, lon, lat) = 1""")
    parts = ["SELECT commune, postcode, street, key, numero, rep, lon, lat, 0 AS kind FROM own"]
    if lay != "k":
        con.execute("""CREATE TABLE house_row AS SELECT commune, postcode, street, swe, fin, key, numero, rep, lon, lat, 0 AS kind
            FROM own UNION ALL
            SELECT o.commune, o.postcode, o.street, o.swe, o.fin, o.key, o.n2, '', o.lon, o.lat, 1 FROM own o
            WHERE o.is_range AND NOT EXISTS (SELECT 1 FROM own p WHERE p.commune = o.commune AND p.postcode = o.postcode
                AND p.key = o.key AND p.numero = o.n2)""")
        swe_key = NORM.format(col="swe")
        con.execute(f"""CREATE TABLE swedish_key AS
            SELECT DISTINCT commune, postcode, {swe_key} AS key FROM house WHERE fin <> '' AND swe <> '' AND {swe_key} <> key""")
        con.execute("""CREATE TABLE swedish_free AS SELECT * FROM swedish_key s
            ANTI JOIN (SELECT DISTINCT commune, postcode, key FROM house) h USING (commune, postcode, key)""")
        parts = ["SELECT commune, postcode, street, key, numero, rep, lon, lat, kind FROM house_row",
                 f"""SELECT h.commune, h.postcode, h.swe, s.key, h.numero, h.rep, h.lon, h.lat, 2 FROM house_row h
                 JOIN swedish_free s ON s.commune = h.commune AND s.postcode = h.postcode AND h.fin <> ''
                 AND s.key = {NORM.format(col='h.swe')}"""]
    if lay == "b":
        parts.append(f"""SELECT commune, postcode, street, key, 0, '', lon, lat, 3 FROM (
            SELECT *, row_number() OVER (PARTITION BY commune, postcode, key
                       ORDER BY round(power(east - e0, 2) + power(north - n0, 2), 3), building_key) AS nth FROM (
                SELECT *, avg(east) OVER w AS e0, avg(north) OVER w AS n0, count(n1) OVER w AS numbers,
                       sqrt(power(max(east) OVER w - min(east) OVER w, 2) + power(max(north) OVER w - min(north) OVER w, 2))
                       + max(spread) OVER w AS width
                FROM house WINDOW w AS (PARTITION BY commune, postcode, key)))
            WHERE nth = 1 AND numbers = 0 AND width <= {WIDE_PLACE_M}""")
    con.execute(f"""CREATE TABLE keyed AS SELECT * FROM ({' UNION ALL '.join(parts)})
        QUALIFY row_number() OVER (PARTITION BY commune, postcode, key, numero, rep ORDER BY kind, street, lon, lat) = 1""")


def prepare_from_tables(con, lay: str, municipalities, known=None) -> None:
    """Everything after the reads: the rows of the layout in view sheet_row."""
    names = {n.lower(): n for m in municipalities.values() for n in m[:2]}
    register_rows(con)
    communes(con, municipalities, {**(known or {}), **names})
    addresses(con)
    check_houses(con)
    places(con, lay, municipalities)
    numbered(con, lay)
    con.execute("""CREATE VIEW sheet_row AS
        SELECT k.numero, k.rep, CASE WHEN k.street = upper(k.street) AND length(k.street) > 3
                   THEN upper(k.street[1]) || lower(k.street[2:]) ELSE k.street END AS nom_voie, k.key AS nom_voie_norm,
               TRY_CAST(nullif(k.postcode, '') AS INTEGER) AS code_postal, k.postcode AS code_postal_display,
               d.code AS code_insee, d.name AS nom_commune, d.key AS nom_commune_norm, d.seconds AS provincia_norm,
               k.lon, k.lat, k.kind
        FROM keyed k JOIN district d ON d.code = k.commune WHERE k.key <> ''""")


# --- what the sheet says about itself ----------------------------------------------------------------------------

def stats(con, lay: str, municipalities) -> dict:
    one = lambda sql: int(con.execute(sql).fetchone()[0] or 0)  # noqa: E731
    kinds = dict(con.execute("SELECT kind, count(*) FROM sheet_row GROUP BY 1").fetchall())
    aland = tuple(m for m, row in municipalities.items() if row[2] == "21") + ("",)
    return {
        "country": "FI", "fi_layout": lay, "file_date": FILE_DATE, "source_sha256": SOURCE_SHA256,
        "rows_register": one("SELECT count(*) FROM paired"),
        "buildings": one("SELECT count(*) FROM open_building"),
        "no_building": one("SELECT count(*) FROM paired WHERE NOT has_building"),
        "not_in_use": one("SELECT count(*) FROM paired WHERE out_of_use"),
        "demolished": one("SELECT count(*) FROM paired WHERE demolished AND NOT out_of_use"),
        "addresses": one("SELECT count(*) FROM house WHERE n1 IS NOT NULL"),
        "aland": one(f"SELECT count(*) FROM house WHERE n1 IS NOT NULL AND mun IN {aland}"),
        "unnumbered": one("SELECT count(*) FROM placed WHERE n1 IS NULL"),
        "no_post_office": one("SELECT count(*) FROM placed WHERE postcode = ''"),
        "spread_over_150": one("SELECT count(*) FROM house WHERE n1 IS NOT NULL AND spread > 150"),
        "ranges": one("SELECT count(*) FROM house WHERE is_range"),
        "divisions": one("SELECT count(*) FROM house WHERE n2 IS NOT NULL AND NOT is_range"),
        "first_letter_dropped": one("SELECT count(*) FROM house WHERE n2 IS NOT NULL AND l1 <> ''"),
        "number_in_the_name": one("SELECT count(*) FROM placed WHERE inside"),
        "odd_names": one("SELECT count(DISTINCT street) FROM house WHERE regexp_matches(street, '[0-9(,]')"),
        "offices": one("SELECT count(*) FROM district"),
        "offices_of_one_name": one("SELECT count(*) - count(DISTINCT key) FROM district"),
        "second_names": one("SELECT sum(len(string_split(seconds, '|'))) FROM district WHERE seconds <> ''"),
        "swe_key_taken": 0 if lay == "k" else one("SELECT count(*) FROM swedish_key") - one("SELECT count(*) FROM swedish_free"),
        "range_rows": kinds.get(1, 0), "swedish_rows": kinds.get(2, 0), "named_place_rows": kinds.get(3, 0),
        "regions": {STATFI_REGION_TO_REGION[region]: n for region, n in con.execute("""SELECT m.region, count(*) FROM house h
            JOIN mun_region m ON m.mun = h.mun WHERE n1 IS NOT NULL GROUP BY 1 ORDER BY 1""").fetchall()},
        "rows_kept": sum(kinds.values()),
    }


def manifest() -> dict:
    """The provenance of the sheet (SEC_META); the terms were read on 2026-12-23: CC BY 4.0, "Lähde: Syke Ryhti"."""
    return {
        "country": "fi", "layer": "addresses", "license": "CC BY 4.0",
        "sources": f"Finnish Environment Institute (Syke), Ryhti: addresses of completed buildings and completed buildings, "
                   f"fetched {FILE_DATE}; municipality names: Statistics Finland (CC BY 4.0); place reference: GeoNames "
                   "(CC BY 4.0)",
        "source_release": FILE_DATE,
        "attribution": "Lähde: Syke Ryhti. Source: Finnish Environment Institute (Syke), Ryhti -- addresses of completed "
                       "buildings, December 2026, CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Modified by "
                       "GridPin: buildings in use selected, one point per address, normalized, re-keyed, coordinates "
                       "converted to WGS84, second names added. Provided as is, no endorsement; municipality names "
                       "(c) Statistics Finland (CC BY 4.0); place reference (c) GeoNames (CC BY 4.0); known houses derived from Overture places (c) Overture Maps Foundation and per-source contributors "
                       "(CDLA-Permissive-2.0, Apache-2.0, CC0-1.0)",
        "metadata": {"file_date": FILE_DATE, "source_sha256": SOURCE_SHA256},
    }


def read_municipalities(path: Path = MUNICIPALITIES) -> dict[str, tuple[str, str, str]]:
    """Municipality number -> (Finnish name, Swedish name, region number of Statistics Finland)."""
    lines = path.read_text(encoding="utf-8").splitlines()
    head = lines[0].split("\t")
    at = [head.index(c) for c in ("code", "name_fi", "name_sv", "region")]
    return {row[at[0]]: (row[at[1]], row[at[2]], row[at[3]]) for row in (line.split("\t") for line in lines[1:])}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--source", type=Path, default=CODE / "data/fi_ryhti" / FILE_DATE)
    ap.add_argument("--work", type=Path, default=CODE / "data/fi_build")
    args = ap.parse_args(argv)
    lay = layout()
    data = CODE / "data"
    check_paid_workspace(data)
    check_source(args.source)
    args.work.mkdir(parents=True, exist_ok=True)
    con = connect_tuned(temp_directory=args.work, max_temp_directory_size_bytes=8 * 2**30)
    con.execute("SET memory_limit = '3GB'; LOAD spatial")
    municipalities = read_municipalities()
    _rows(con, "mun_region", "mun VARCHAR, region VARCHAR", [(m, row[2]) for m, row in municipalities.items()])
    from us_geonames_reference import load
    known = {p["name"].lower(): p["name"] for p in load(PLACES)["places"]}
    load_source(con, args.source)
    prepare_from_tables(con, lay, municipalities, known)
    con.execute(f"COPY (SELECT * EXCLUDE (kind) FROM sheet_row) TO '{data / 'fi_norm.parquet'}' "
                "(FORMAT parquet, COMPRESSION zstd)")
    body = json.dumps(stats(con, lay, municipalities), ensure_ascii=False, indent=2)
    (data / "fi_stats.json").write_text(body, encoding="utf-8")
    (data / "fi_manifest.json").write_text(json.dumps(manifest(), ensure_ascii=False, indent=2), encoding="utf-8")
    print(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
