"""Czechia: the Overture rows joined to the RÚIAN address file of ČÚZK, and the house-number layouts of the first sheet.

Overture 2026-11-18.0 carries Czechia in one dataset ("ČÚZK", RÚIAN directly) and loses three things people write:
the kind of the house number (descriptive "č.p." or registration "č.ev."), the parts of the big towns (Prague districts,
city parts of Brno or Ostrava) and the municipality code (5 344 names for 6 258 municipalities). The ČÚZK file of the
same register carries them; it joins by the record id, `sources[1].record_id = Kód ADM` (survey 2026-12-03: 100 % of
the 3 022 663 Overture rows found, every field equal, point within 0.43 m). The point stays Overture's; the fields
come from the ČÚZK file.

A Czech house has up to three lawful forms, and the sheet writes each as a row:
  U1 -- the street and the house number of the house (descriptive, or registration with the mark "ev": "75ev");
  U2 -- the street and the orientation number with its letter ("14a"), when the house has one;
  P  -- the part of the municipality instead of the street and the house number ("Lhota 12"): every house without a
        street (47.8 %), and a house with a street too unless the part is named like a street of the same municipality
        (Vinohrady, Veveří: two number series would meet under one key).
A part named "Liberec XXX-Vratislavice nad Nisou" also gives a second P row under "Vratislavice nad Nisou".

The commune is the municipality as Overture names it; the province of the key is "ob<municipality code>" and, split by
"|", the other names of the municipality (its parts, city parts, Prague districts), so same-named municipalities stay
apart and every such name finds its municipality (the builder splits provincia_norm on "|").

Layouts (GRIDPIN_CZ_LAYOUT): s (default) -- U1 writes "descriptive/orientation" in full ("1903/14a") when the house has
both; p -- U1 writes the descriptive number alone, in full only where it equals an orientation number of another house
of the same street; k -- as the better of s and p but no P row for a house with a street; m -- as Overture: its number,
the part as the street of a house without one, no U2 row, no other names of the municipality.
"""
import csv
import hashlib
import io
import json
import os
import re
import zipfile
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
RUIAN_DIR = CODE / "data/cz_ruian/20261031"
RUIAN_DATE = "2026-10-31"  # the state date of the file: an input of the sheet next to the Overture release
ADDRESS_ZIP = "20261031_OB_ADR_csv.zip"
# sha256 of the ČÚZK address file the sheet is built from (fetched 2026-12-03 from vdp.cuzk.gov.cz): the monthly files
# are replaced upstream, so the bytes are pinned here.
RUIAN_SHA256 = {ADDRESS_ZIP: "56dc1392033cc6ab21e7f2bafc553c2837d49e62049a60a0f238a0ba83c27877"}
# The metadata record of the dataset (the "metadata datasetu" link of the ČÚZK Atom feed RUIAN-CSV-ADR-ST, read
# 2026-12-03): the ČÚZK terms distribute the data only together with its metadata.
METADATA_ID = "CZ-00025712-CUZK_RUIAN-CSV-ADR-ST_1"
METADATA_URL = ("https://geoportal.cuzk.gov.cz/SDIProCSW/service.svc/get?REQUEST=GetRecordById&SERVICE=CSW"
                "&VERSION=2.0.2&OUTPUTSCHEMA=http://www.isotc211.org/2005/gmd&ELEMENTSETNAME=full&Id=" + METADATA_ID)
LAYOUTS = ("s", "p", "k", "m")
COLUMNS = ["kod_adm", "kod_obce", "nazev_obce", "kod_momc", "nazev_momc", "kod_obvodu_prahy", "nazev_obvodu_prahy",
           "kod_casti_obce", "nazev_casti_obce", "kod_ulice", "nazev_ulice", "typ_so", "cislo_domovni",
           "cislo_orientacni", "znak_cisla_orientacniho", "psc", "souradnice_y", "souradnice_x", "plati_od"]
REGISTRATION = "č.ev."
REGISTRATION_MARK = "ev"  # not "E": 534 orientation numbers carry the letter "e" (survey 2026-12-03)
# A name with a numeral before its hyphen is "<town> <numeral>-<name>": both halves are names of the place.
NUMBERED = re.compile(r"^(.+ (?:[0-9]+|[IVXL]+))-(.+)$")


def layout() -> str:
    value = os.environ.get("GRIDPIN_CZ_LAYOUT", "s").strip().lower()
    if value not in LAYOUTS:
        raise SystemExit(f"STOP: GRIDPIN_CZ_LAYOUT={value!r}; expected one of {LAYOUTS}")
    return value


def check_ruian(ruian_dir: Path = RUIAN_DIR) -> None:
    """The ČÚZK file is the one the sheet names: same bytes."""
    for name, expected in RUIAN_SHA256.items():
        archive = ruian_dir / name
        if not archive.is_file():
            raise SystemExit(f"STOP: {archive} missing; fetch it from vdp.cuzk.gov.cz/vymenny_format/csv/")
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        if digest != expected:
            raise SystemExit(f"STOP: {archive} sha256 {digest} is not the pinned {expected}")


def address_rows(archive: Path):
    """Every row of the ČÚZK address file (one CSV per municipality, Windows-1250, ';')."""
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            with z.open(info) as raw:
                reader = csv.reader(io.TextIOWrapper(raw, encoding="cp1250", newline=""), delimiter=";")
                head = next(reader)
                if len(head) != len(COLUMNS) or head[0] != "Kód ADM":
                    raise SystemExit(f"STOP: {info.filename}: unexpected header {head[:3]}")
                for row in reader:
                    if row:
                        if len(row) != len(COLUMNS):
                            raise SystemExit(f"STOP: {info.filename}: row of {len(row)} fields")
                        yield row


def load_ruian(con, work: Path, ruian_dir: Path = RUIAN_DIR) -> int:
    """Table cz_adr: the ČÚZK address file as text columns."""
    work.mkdir(parents=True, exist_ok=True)
    tmp = work / "cz_adr.csv"
    n = 0
    with open(tmp, "w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(COLUMNS)
        for row in address_rows(ruian_dir / ADDRESS_ZIP):
            writer.writerow(row)
            n += 1
    con.execute(f"CREATE TABLE cz_adr AS SELECT * FROM read_csv('{tmp}', header=true, all_varchar=true, quote='\"')")
    loaded = con.execute("SELECT count(*) FROM cz_adr").fetchone()[0]
    tmp.unlink()
    if loaded != n:
        raise SystemExit(f"STOP: ČÚZK file: {n} rows read, {loaded} loaded")
    return n


def other_names(municipality: str, parts, city_parts, districts) -> list[str]:
    """The other names of one municipality, sorted: its parts, city parts and Prague districts; a "<town> <numeral>-X"
    name also by its halves; a city part not starting with the town also as "<town>-X" (Ostrava "Poruba"). Not written:
    the municipality itself, a name of digits only, the unsplit remainder of a town ("nečleněná část města")."""
    names = set()
    for name in [*parts, *city_parts, *districts]:
        name = (name or "").strip()
        if not name or "nečleněn" in name:
            continue
        names.add(name)
        m = NUMBERED.match(name)
        if m:
            names.update({m.group(1).strip(), m.group(2).strip()})
    for name in city_parts:
        name = (name or "").strip()
        if name and "nečleněn" not in name and not name.startswith(municipality):
            names.add(f"{municipality}-{name}")
    return sorted(n for n in names if n != municipality and not n.isdigit() and n)


def short_part(part: str) -> str | None:
    """The second row name of a part "Liberec XXX-Vratislavice nad Nisou" (the half after the hyphen)."""
    m = NUMBERED.match(part or "")
    return m.group(2).strip() if m else None


def number_mark(kind: str, number: str) -> str:
    """The house number of a house: descriptive as is, registration with its mark ("75ev")."""
    return f"{number}{REGISTRATION_MARK}" if kind == REGISTRATION else number


def prepare(con, s3: str, datasets, work: Path, ruian_dir: Path = RUIAN_DIR) -> None:
    """Tables cz_raw (every Overture row with its ČÚZK record and the reason it stays out, if any) and cz_rows."""
    ds_list = ", ".join(f"'{d}'" for d in datasets)
    con.execute(f"""CREATE TABLE cz_ov AS
            SELECT id, sources[1].record_id AS rid, street AS ov_street, number AS ov_number,
                   postal_city AS ov_part, address_levels[1].value AS ov_city, postcode AS ov_postcode,
                   st_x(geometry) AS lon, st_y(geometry) AS lat
            FROM read_parquet('{s3}')
            WHERE country = 'CZ' AND sources[1].dataset IN ({ds_list})""")
    load_ruian(con, work, ruian_dir)
    prepare_from_tables(con)


def prepare_from_tables(con) -> None:
    """Everything after the reads (cz_ov, cz_adr): the join, the names of each municipality, the rows of the layout."""
    con.execute("""CREATE TABLE cz_raw AS
        SELECT o.*, a.* EXCLUDE (kod_adm),
               CASE WHEN a.kod_adm IS NULL THEN 'not_in_ruian' ELSE NULL END AS drop_reason
        FROM cz_ov o LEFT JOIN cz_adr a ON a.kod_adm = o.rid""")
    groups = con.execute("""
        SELECT kod_obce, any_value(ov_city), list(DISTINCT nazev_casti_obce), list(DISTINCT nazev_momc),
               list(DISTINCT nazev_obvodu_prahy)
        FROM cz_raw WHERE drop_reason IS NULL GROUP BY kod_obce""").fetchall()
    con.execute("CREATE TABLE cz_names (kod_obce VARCHAR, names VARCHAR[])")
    con.executemany("INSERT INTO cz_names VALUES (?, ?)",
                    [(k, other_names(city, parts, momc, obvod)) for k, city, parts, momc, obvod in groups])
    lay = layout()
    # A part named like a street of its municipality writes no P row for a house with a street (part_row_skipped).
    con.execute("""CREATE TABLE cz_street_names AS
        SELECT DISTINCT kod_obce, lower(nazev_ulice) AS s FROM cz_raw WHERE coalesce(nazev_ulice, '') <> ''""")
    # The orientation numbers of each street, for layout p.
    con.execute("""CREATE TABLE cz_orient AS
        SELECT DISTINCT kod_ulice, cislo_orientacni || lower(coalesce(znak_cisla_orientacniho, '')) AS o
        FROM cz_raw WHERE coalesce(kod_ulice, '') <> '' AND coalesce(cislo_orientacni, '') <> ''""")
    mark = (f"CASE WHEN h.typ_so = '{REGISTRATION}' THEN h.cislo_domovni || '{REGISTRATION_MARK}' "
            "ELSE h.cislo_domovni END")
    orient = "h.cislo_orientacni || lower(coalesce(h.znak_cisla_orientacniho, ''))"
    has_orient = "coalesce(h.cislo_orientacni, '') <> ''"
    has_street = "coalesce(h.nazev_ulice, '') <> ''"
    if lay == "p":
        u1 = (f"CASE WHEN {has_orient} AND EXISTS (SELECT 1 FROM cz_orient c WHERE c.kod_ulice = h.kod_ulice "
              f"AND c.o = h.cislo_domovni AND h.typ_so <> '{REGISTRATION}') "
              f"THEN {mark} || '/' || {orient} ELSE {mark} END")
    else:  # s, k
        u1 = f"CASE WHEN {has_orient} THEN {mark} || '/' || {orient} ELSE {mark} END"
    province = "'ob' || h.kod_obce || CASE WHEN len(n.names) > 0 THEN '|' || array_to_string(n.names, '|') ELSE '' END"
    skip = "EXISTS (SELECT 1 FROM cz_street_names t WHERE t.kod_obce = h.kod_obce AND t.s = lower(h.nazev_casti_obce))"
    if lay == "m":
        con.execute("""CREATE TABLE cz_rows AS
            SELECT h.id, coalesce(nullif(h.ov_street, ''), h.ov_part) AS nom_voie, h.ov_number AS number_raw,
                   h.psc AS postcode_raw, h.ov_city AS nom_commune, '' AS provincia, h.lon, h.lat, 0 AS alt
            FROM cz_raw h WHERE h.drop_reason IS NULL""")
        return
    part_with_street = "FALSE" if lay == "k" else f"NOT {skip}"
    short = f"regexp_extract(h.nazev_casti_obce, '{NUMBERED.pattern}', 2)"
    short_free = ("NOT EXISTS (SELECT 1 FROM cz_street_names t WHERE t.kod_obce = h.kod_obce "
                  f"AND t.s = lower({short}))")
    # alt: 0 U1, 1 U2, 2 P, 3 P under the short name of the part
    con.execute(f"""CREATE TABLE cz_rows AS
        WITH h AS (SELECT h.*, {province} AS provincia FROM cz_raw h JOIN cz_names n USING (kod_obce)
                   WHERE h.drop_reason IS NULL),
        p AS (SELECT * FROM h WHERE NOT {has_street} OR {part_with_street})
        SELECT id, nazev_ulice AS nom_voie, {u1} AS number_raw, psc AS postcode_raw, ov_city AS nom_commune,
               provincia, lon, lat, 0 AS alt FROM h WHERE {has_street}
        UNION ALL
        SELECT id, nazev_ulice, {orient}, psc, ov_city, provincia, lon, lat, 1 FROM h
        WHERE {has_street} AND {has_orient}
        UNION ALL
        SELECT id, nazev_casti_obce, {mark}, psc, ov_city, provincia, lon, lat, 2 FROM p h
        UNION ALL
        SELECT id, {short}, {mark}, psc, ov_city, provincia, lon, lat, 3 FROM p h
        WHERE {short} <> '' AND {short_free}""")


def select_sql() -> str:
    return """
        SELECT id || CASE WHEN alt = 0 THEN '' ELSE ':' || alt END AS id,
               nom_voie, number_raw, postcode_raw, nom_commune, provincia, lon, lat
        FROM cz_rows"""


def stats(con) -> dict:
    """The counts of cz_stats.json: rows kept, rows of each form, rows left out by the rules."""
    reasons = dict(con.execute("SELECT coalesce(drop_reason, 'kept'), count(*) FROM cz_raw GROUP BY 1").fetchall())
    alt = dict(con.execute("SELECT alt, count(*) FROM cz_rows GROUP BY 1").fetchall())
    lay = layout()
    skipped = 0
    if lay in ("s", "p"):
        skipped = con.execute("""SELECT count(*) FROM cz_raw h WHERE h.drop_reason IS NULL
            AND coalesce(h.nazev_ulice, '') <> '' AND EXISTS (SELECT 1 FROM cz_street_names t
                WHERE t.kod_obce = h.kod_obce AND t.s = lower(h.nazev_casti_obce))""").fetchone()[0]
    same_key = con.execute("""SELECT coalesce(sum(n - 1), 0) FROM (SELECT count(*) n FROM cz_rows
        GROUP BY nom_commune, provincia, lower(nom_voie), lower(number_raw) HAVING count(*) > 1)""").fetchone()[0]
    return {
        "cz_layout": lay,
        "cz_ruian_date": RUIAN_DATE,
        "cz_ruian_sha256": RUIAN_SHA256,
        "cz_metadata_id": METADATA_ID,
        "rows_overture": sum(reasons.values()),
        "rows_not_in_ruian": reasons.get("not_in_ruian", 0),
        "houses": reasons.get("kept", 0),
        "rows_registration": con.execute(
            f"SELECT count(*) FROM cz_raw WHERE typ_so = '{REGISTRATION}'").fetchone()[0],
        "rows_street": alt.get(0, 0),
        "rows_orientation": alt.get(1, 0),
        "rows_part": alt.get(2, 0),
        "rows_part_short": alt.get(3, 0),
        "part_row_skipped": skipped,
        "same_key_points": int(same_key),
    }


def manifest_note() -> str:
    return json.dumps({"ruian_date": RUIAN_DATE, "ruian_sha256": RUIAN_SHA256, "metadata_id": METADATA_ID,
                       "metadata_url": METADATA_URL}, sort_keys=True)
