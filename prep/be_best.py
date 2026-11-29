"""Belgium: the Overture rows joined to the BeST files of FPS BOSA, and the three place layouts of the first sheet.

Overture 2026-11-18.0 carries Belgium in three datasets (BeST Address via OpenAddresses), one language column each:
Brussels only in French, no name of the village a municipality is made of ("2660 Hoboken" lies in Antwerpen), German
municipalities under their French names. The BOSA files openaddress-be{vlg,wal,bru}.zip (the same primary source,
same licences) carry the other names, the postal names and the status of every record; they join by the record id,
`sources[1].record_id = region_code || ':' || address_id` (survey 2026-11-27: 99.97 % of the
Overture rows found, number 99.98 %, point within 1 m 99.85 %).

Decisions of the first sheet (survey of 2026-11-27):
the sheet takes the current records only (Overture also carries proposed, retired and rejected ones: Brussels 185 590),
drops the Walloon records parked at the Lambert 2008 origin (44.50415, -3.77998: an address without coordinates;
133 755 in the file, 281 of them in Overture) and the "ZN" (no number) records, keeps one row per house (the row
without a box, else the lowest record id), writes "19_1" as "19/1", strips the code of the former municipality from a
Charleroi street ("Rue Jonet (CH)"), turns a Flemish "Rooseveltlaan (Franklin)" into "Franklin Rooseveltlaan" with the
short form as a second name, and reads "Am Weinberg,Recht" as street "Am Weinberg" in the place Recht.

Layouts (GRIDPIN_BE_LAYOUT): z (default) -- the commune is the municipality, the province of the key is
"pc<postcode>|<names of the zone>" and every name becomes a second name of that commune (the builder splits
provincia_norm on "|"); d -- an extra row per name of the zone with that name as the commune; m -- as Overture, no
other names. Every layout gives a street every other name it has, as a second row of the same house, except m.
"""
import hashlib
import json
import os
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
BEST_DIR = CODE / "data/be_best/20261125"
# sha256 of the BOSA files the sheet is built from (Last-Modified 2026-11-25, fetched 2026-11-27): the files are kept
# only in their latest version upstream, so this date is an input of the sheet next to the Overture release.
BEST_SHA256 = {
    "openaddress-bevlg.zip": "f2c56f7705101bfba60334c4715fe7940d1fa00ef8a8afad1528ad73a8b6aeec",
    "openaddress-bewal.zip": "52a7538a1cab80cbcc70def4dc3edd34ea9ea4c368c3cda4d62718612f8c84b9",
    "openaddress-bebru.zip": "21ef211a86609db217d834b7d8e18153defe5694271afb8ce6b16d17c986ab3d",
}
BEST_DATE = "2026-11-25"
POSTAL = CODE / "data/geonames_be_postal.txt"
# The point of a Walloon record without coordinates: the origin of Lambert 2008 in WGS84.
NO_POINT = (44.50415, -3.77998)
LAYOUTS = ("z", "d", "m")
# Dutch forms of the Brussels postal names GeoNames writes in French only (the 1020/1120/1130 zones of Bruxelles).
BRUSSELS_DUTCH = {"Laeken": "Laken"}
COLUMNS = ("{'EPSG:3812_x':'VARCHAR','EPSG:3812_y':'VARCHAR','EPSG:4326_lat':'DOUBLE','EPSG:4326_lon':'DOUBLE',"
           "'address_id':'VARCHAR','box_number':'VARCHAR','house_number':'VARCHAR','municipality_id':'VARCHAR',"
           "'municipality_name_de':'VARCHAR','municipality_name_fr':'VARCHAR','municipality_name_nl':'VARCHAR',"
           "'postcode':'VARCHAR','postname_fr':'VARCHAR','postname_nl':'VARCHAR','street_id':'VARCHAR',"
           "'streetname_de':'VARCHAR','streetname_fr':'VARCHAR','streetname_nl':'VARCHAR','region_code':'VARCHAR',"
           "'status':'VARCHAR'}")


def layout() -> str:
    value = os.environ.get("GRIDPIN_BE_LAYOUT", "z").strip().lower()
    if value not in LAYOUTS:
        raise SystemExit(f"STOP: GRIDPIN_BE_LAYOUT={value!r}; expected one of {LAYOUTS}")
    return value


def check_best(best_dir: Path = BEST_DIR) -> None:
    """The BOSA files are the ones the sheet names: same bytes, unpacked next to the archives."""
    for name, expected in BEST_SHA256.items():
        archive = best_dir / name
        if not archive.is_file():
            raise SystemExit(f"STOP: {archive} missing; fetch the three openaddress-be*.zip of opendata.bosa.be and unpack them")
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        if digest != expected:
            raise SystemExit(f"STOP: {archive} sha256 {digest} is not the pinned {expected}")
        if not (best_dir / name.replace(".zip", ".csv")).is_file():
            raise SystemExit(f"STOP: {name} is not unpacked in {best_dir}")


def clean_street_sql(col: str, ds: str) -> str:
    """Street name without the former-municipality code and without the village after a comma."""
    base = f"trim(regexp_replace(split_part({col}, ',', 1), ' \\([A-Z]{{2}}\\)$', ''))"
    return f"nullif({base}, '')"


def prepare(con, s3: str, datasets, best_dir: Path = BEST_DIR, postal: Path = POSTAL) -> None:
    """Tables be_raw (every Overture row with its BOSA record and the reason it stays out, if any) and be_rows (the
    rows of the sheet, one per house and street name, with the names of their zone)."""
    ds_list = ", ".join(f"'{d}'" for d in datasets)
    con.execute(f"""CREATE TABLE be_ov AS
            SELECT id, sources[1].record_id AS rid, split_part(sources[1].dataset, '/', 2) AS ds,
                   address_levels[1].value AS region, address_levels[2].value AS city,
                   street, number, unit, postcode, st_x(geometry) AS lon, st_y(geometry) AS lat
            FROM read_parquet('{s3}')
            WHERE country = 'BE' AND sources[1].dataset IN ({ds_list})""")
    prepare_from_ov(con, best_dir, postal)


def prepare_from_ov(con, best_dir: Path = BEST_DIR, postal: Path = POSTAL) -> None:
    """Everything after the one S3 read: the join to BOSA, one row per house, the names of the zone, the rows."""
    con.execute(f"""CREATE TABLE be_raw AS
        WITH ov AS (SELECT * FROM be_ov),
        bs AS (
            SELECT region_code || ':' || address_id AS rid, TRY_CAST(address_id AS BIGINT) AS aid, status,
                   streetname_nl, streetname_fr, streetname_de, municipality_name_nl, municipality_name_fr,
                   municipality_name_de, postname_nl, postname_fr, "EPSG:4326_lat" AS blat, "EPSG:4326_lon" AS blon
            FROM read_csv('{best_dir}/openaddress-be*.csv', header=true, columns={COLUMNS}, quote='"', escape='"'))
        SELECT ov.*, bs.* EXCLUDE (rid),
               CASE WHEN bs.status IS NULL THEN 'not_in_best'
                    WHEN bs.status <> 'current' THEN 'not_current'
                    WHEN abs(bs.blat - {NO_POINT[0]}) < 0.0005 AND abs(bs.blon - ({NO_POINT[1]})) < 0.0005 THEN 'no_point'
                    WHEN upper(trim(ov.number)) IN ('ZN', 'SN') THEN 'no_number'
                    ELSE NULL END AS drop_reason
        FROM ov LEFT JOIN bs USING (rid)""")
    # One row per house: the row without a box first, then the lowest record id.
    con.execute("""CREATE TABLE be_house AS
        SELECT * FROM be_raw WHERE drop_reason IS NULL
        QUALIFY row_number() OVER (PARTITION BY ds, city, postcode, street, upper(number)
                                   ORDER BY (coalesce(unit, '') <> ''), aid) = 1""")
    con.execute(f"""CREATE TABLE be_postal AS
        SELECT DISTINCT column01 AS postcode, column02 AS name
        FROM read_csv('{postal}', delim='\t', header=false, quote='', all_varchar=true)""")
    dutch = " ".join(f"WHEN '{fr}' THEN '{nl}'" for fr, nl in BRUSSELS_DUTCH.items())
    # The names of a zone: postal names (Flanders: the "/" list; Wallonia: the part of the municipality; Brussels:
    # GeoNames by postcode, with Dutch forms, plus "Bruxelles" and "Brussel"), the municipality in its other
    # languages, and "St" for a leading Sint-/Saint-/Sankt. The commune itself is not repeated.
    con.execute(f"""CREATE TABLE be_names AS
        WITH raw AS (
            SELECT h.id, h.city, trim(n) AS name FROM be_house h,
                   unnest(string_split(coalesce(nullif(h.postname_nl, ''), nullif(h.postname_fr, ''), ''), '/')) AS t(n)
            UNION ALL SELECT id, city, municipality_name_nl FROM be_house
            UNION ALL SELECT id, city, municipality_name_fr FROM be_house
            UNION ALL SELECT id, city, municipality_name_de FROM be_house
            UNION ALL SELECT h.id, h.city, p.name FROM be_house h JOIN be_postal p USING (postcode) WHERE h.ds = 'bru'
            UNION ALL SELECT h.id, h.city, CASE p.name {dutch} ELSE NULL END FROM be_house h JOIN be_postal p USING (postcode)
                      WHERE h.ds = 'bru'
            UNION ALL SELECT id, city, 'Bruxelles' FROM be_house WHERE ds = 'bru'
            UNION ALL SELECT id, city, 'Brussel' FROM be_house WHERE ds = 'bru'),
        titled AS (
            SELECT id, city, CASE WHEN name = upper(name) AND len(name) > 3
                                  THEN upper(name[1]) || lower(name[2:]) ELSE name END AS name
            FROM raw WHERE coalesce(trim(name), '') <> '' AND NOT regexp_full_match(name, '[0-9 ]+')),
        saints AS (
            SELECT id, city, name FROM titled
            UNION ALL
            SELECT id, city, regexp_replace(name, '^(Sint|Saint|Sankt)[- ]', 'St ') FROM titled
            WHERE regexp_matches(name, '^(Sint|Saint|Sankt)[- ]')
            UNION ALL
            SELECT id, city, regexp_replace(name, '^Sainte[- ]', 'Ste ') FROM titled WHERE regexp_matches(name, '^Sainte[- ]'))
        SELECT id, list_sort(list_distinct(list(name))) AS names FROM saints
        WHERE lower(strip_accents(name)) <> lower(strip_accents(city)) GROUP BY id""")
    main = clean_street_sql("h.street", "h.ds")
    # Every name of the street, cleaned the same way; the Flemish "X (Given)" also as "Given X".
    con.execute(f"""CREATE TABLE be_streets AS
        WITH forms AS (
            SELECT h.id, h.ds, {main} AS s, 0 AS alt FROM be_house h
            UNION ALL SELECT h.id, h.ds, {clean_street_sql('h.streetname_nl', 'h.ds')}, 1 FROM be_house h
            UNION ALL SELECT h.id, h.ds, {clean_street_sql('h.streetname_fr', 'h.ds')}, 1 FROM be_house h
            UNION ALL SELECT h.id, h.ds, {clean_street_sql('h.streetname_de', 'h.ds')}, 1 FROM be_house h),
        paren AS (
            SELECT id, CASE WHEN ds = 'vlg' AND regexp_matches(s, '^.+ \\([^)]+\\)$')
                            THEN regexp_extract(s, '\\(([^)]+)\\)$', 1) || ' ' || regexp_extract(s, '^(.+) \\(', 1)
                            ELSE s END AS s, alt FROM forms
            UNION ALL
            SELECT id, regexp_extract(s, '^(.+) \\(', 1), 1 FROM forms WHERE ds = 'vlg' AND regexp_matches(s, '^.+ \\([^)]+\\)$'))
        SELECT id, s AS street, min(alt) AS alt FROM paren WHERE s IS NOT NULL
        GROUP BY ALL""")
    # Names after a comma in the street ("Am Weinberg,Recht") join the names of the zone.
    con.execute("""CREATE TABLE be_comma AS
        SELECT id, trim(split_part(street, ',', 2)) AS name FROM be_house
        WHERE street LIKE '%,%' AND trim(split_part(street, ',', 2)) <> ''""")
    lay = layout()
    zone = ("list_sort(list_distinct(list_concat(coalesce(n.names, []), "
            "coalesce(list_filter([c.name], x -> x IS NOT NULL), []))))")
    if lay == "z":
        province = f"'pc' || h.postcode || CASE WHEN len({zone}) > 0 THEN '|' || array_to_string({zone}, '|') ELSE '' END"
    else:
        province = "h.region"
    con.execute(f"""CREATE TABLE be_rows AS
        SELECT h.id, s.street AS nom_voie, replace(h.number, '_', '/') AS number_raw, h.postcode AS postcode_raw,
               h.city AS nom_commune, {province} AS provincia, h.lon, h.lat, s.alt, {zone} AS zone_names
        FROM be_house h JOIN be_streets s USING (id)
        LEFT JOIN be_names n USING (id) LEFT JOIN be_comma c USING (id)
        WHERE s.alt = 0 OR '{lay}' <> 'm'""")
    if lay == "d":
        con.execute("""INSERT INTO be_rows
            SELECT id, nom_voie, number_raw, postcode_raw, z AS nom_commune, provincia, lon, lat, 2 AS alt, zone_names
            FROM be_rows, unnest(zone_names) AS t(z) WHERE alt IN (0, 1)""")


def select_sql() -> str:
    return """
        SELECT id || CASE WHEN alt = 0 THEN '' ELSE ':' || row_number() OVER (PARTITION BY id ORDER BY alt, nom_voie, nom_commune) END AS id,
               nom_voie, number_raw, postcode_raw, nom_commune, provincia, lon, lat
        FROM be_rows"""


def stats(con) -> dict:
    """The counts of be_stats.json: why rows stay out, and how many second names the sheet carries."""
    reasons = dict(con.execute("SELECT coalesce(drop_reason, 'kept'), count(*) FROM be_raw GROUP BY 1").fetchall())
    alt = dict(con.execute("SELECT alt, count(*) FROM be_rows GROUP BY 1").fetchall())
    return {
        "be_layout": layout(),
        "be_best_date": BEST_DATE,
        "be_best_sha256": BEST_SHA256,
        "rows_overture": sum(reasons.values()),
        "rows_not_in_best": reasons.get("not_in_best", 0),
        "rows_not_current": reasons.get("not_current", 0),
        "rows_no_point": reasons.get("no_point", 0),
        "rows_no_number": reasons.get("no_number", 0),
        "rows_current": reasons.get("kept", 0),
        "houses": con.execute("SELECT count(*) FROM be_house").fetchone()[0],
        "rows_street_alias": alt.get(1, 0),
        "rows_zone_alias": alt.get(2, 0),
    }


def manifest_note() -> str:
    return json.dumps({"best_date": BEST_DATE, "best_sha256": BEST_SHA256}, sort_keys=True)
