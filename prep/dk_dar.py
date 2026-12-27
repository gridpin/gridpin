#!/usr/bin/env python3
"""Denmark: the address register DAR itself -> the sheet's build input (data/dk_norm.parquet), in the layouts of the plan.

Denmark is not read from Overture: its Danish rows are one upload of March 2026. The input is the
weekly full export of Danmarks Adresseregister (DAR) and the municipalities of DAGI from Datafordeleren, seven of the
ten CSV archives downloaded on 2026-12-18 (state of the register 2026-12-11; export no. 842, DAGI no. 292). The service
keeps an export seven days, so the archives in data/dk_dar/<date>/ are the only copy and are pinned here by sha256.

A row of the sheet is an entry in force (DAR_Husnummer, status 3: "current" files also hold closed and preliminary
records): street, number with its letter, postcode, the access point turned from EPSG:25832 into WGS84. Addresses with a
floor and a door are only counted. The commune of the sheet is the postal district ("København NV"), its code "dk" and
the smallest postcode of the name.

Layouts (GRIDPIN_DK_LAYOUT):
  k          -- control: street and district as written, no second names, no extra keys;
  a          -- second names of the district (the town of a lettered part, the island or land of a tail, the bare name
                where nobody else bears it, the municipality where the name is free, its villages), and the second
                spelling of "å" / "aa" of a street as an extra key inside its own postcode;
  b (default)-- as a, but a village is a second row of its houses under a commune of its own (chosen on 2026-12-18:
                255 of 275 traps against 251 for a and 235 for k under one rule pack);
  va, vb     -- a or b, and extra rows under the other written forms of the street: the register's spoken and postal
                names and the short and full first word ("Gl." ~ "Gammel").
An extra key is never written where another street of the same postcode already has it.

    python3 prep/dk_dar.py [--export data/dk_dar/2026-12-18] [--work DIR]
"""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import unicodedata
import zipfile
from collections import defaultdict
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from duck import connect_tuned  # noqa: E402
from overture import NORM, check_paid_workspace  # noqa: E402

EXPORT_DATE = "2026-12-18"            # the day the archives were downloaded
REGISTER_STATE = "2026-12-11"         # the state of the register in them
DAR_EXPORT, DAGI_EXPORT = 842, 292    # the numbers in the CSV names
LAYOUTS = ("k", "a", "b", "va", "vb")
# entity -> (archive, sha256, columns read)
ENTITIES = {
    "postnummer": (
        "DAR_Postnummer_current_CSV.zip", "17194dd2bb7d194c6654689113615994a1bdd2cc3b383815440860bb24c9a216",
        ("id_lokalId", "postnr", "navn")),
    "supplerendebynavn": (
        "DAR_SupplerendeBynavn_current_CSV.zip", "18137ce50a21039c80ac6f332cb72307148a129aa2a871adf1cba82bbf86dc95",
        ("id_lokalId", "navn")),
    "navngivenvej": (
        "DAR_NavngivenVej_current_CSV.zip", "d3bec137464bbb68b3ea8c46974f31ca0d070f788d65355f5e04372b60f53c86",
        ("id_lokalId", "vejnavn", "vejadresseringsnavn", "udtaltVejnavn")),
    "kommuneinddeling": (
        "DAGI_Kommuneinddeling_current_CSV.zip", "5cb79926f7d57c4329343f4cead2ed61304a7381672be0fcd237914602703d32",
        ("id_lokalId", "kommunekode", "navn", "regionLokalid")),
    "adressepunkt": (
        "DAR_Adressepunkt_current_CSV.zip", "0be689518e9d462f8cc36881ed2db70936daa32622709a85ed3201214d49ad63",
        ("id_lokalId", "position", "oprindelse_tekniskStandard")),
    "husnummer": (
        "DAR_Husnummer_current_CSV.zip", "7eefe65f4eec24459670e95313caa71ebdeaad213e94b87fa358f36f89f439ae",
        ("id_lokalId", "status", "husnummertekst", "adgangspunkt", "navngivenVej", "postnummer", "supplerendeBynavn", "kommuneinddeling")),
    "adresse": (
        "DAR_Adresse_current_CSV.zip", "57c477d38cba0096c8170604912124c3f657e7feffd7c759cb12c437f3b927e3",
        ("id_lokalId", "status")),
}
FAR_FROM_POSTCODE_M = 30_000
DIGITS36 = "0123456789abcdefghijklmnopqrstuvwxyz"
MUNICIPALITY_SHARE = 0.05             # a municipality names a district when it holds this share of its houses
MUNICIPALITY_CLASH = 0.02             # and not when more of its houses share street and number across its districts

# Parts of one town: the letter after the name is a quarter, so the bare town names all of them (rule 8a, 9).
CITY_PARTS = frozenset({"København", "Frederiksberg", "Odense", "Aarhus", "Aalborg", "Randers", "Esbjerg", "Vejle"})
PART_TAILS = frozenset({"C", "K", "V", "N", "S", "Ø", "M", "NV", "NØ", "SV", "SØ", "Øst"})
# Tails that tell same-named places apart by island or land: the word people write in full (rule 8b).
LAND_TAILS = {"F": "Falster", "M": "Mors", "Sj": "Sjælland", "J": "Jylland", "L": "Lolland", "Midtsj": "Midtsjælland",
              "Vestj": "Vestjylland", "Jyll": "Jylland", "St": "Station"}
# Written by hand from the survey of Danish place names (rule 8d).
HAND_NAMES = {"Kongens Lyngby": ("Kgs Lyngby", "Lyngby")}
# The first word of a street, the other ways to write it (rule 11b). A short form with two full readings gives both.
FIRST_WORDS = {
    "gl": ("gammel",), "gammel": ("gl",), "sct": ("sankt", "skt"), "skt": ("sankt", "sct"), "sankt": ("sct", "skt"),
    "chr": ("christian",), "christian": ("chr",), "ll": ("lille",), "lille": ("ll",), "kgs": ("kongens",),
    "kongens": ("kgs",), "hf": ("haveforeningen",), "haveforeningen": ("hf",), "sdr": ("sønder", "søndre"),
    "sønder": ("sdr",), "søndre": ("sdr",), "ndr": ("nordre",), "nordre": ("ndr",), "nr": ("nørre",), "nørre": ("nr",),
    "st": ("store",), "store": ("st",),
}


def layout() -> str:
    value = os.environ.get("GRIDPIN_DK_LAYOUT", "b").strip().lower()
    if value not in LAYOUTS:
        raise SystemExit(f"STOP: GRIDPIN_DK_LAYOUT={value!r}; expected one of {LAYOUTS}")
    return value


# --- the export --------------------------------------------------------------------------------------------------

def check_export(export: Path) -> None:
    """The archives are the pinned ones, byte for byte."""
    for archive, expected, _cols in ENTITIES.values():
        path = export / archive
        if not path.is_file():
            raise SystemExit(f"STOP: {path} missing: the only copy of the Danish input is data/dk_dar/{EXPORT_DATE}/")
        with path.open("rb") as fh:
            digest = hashlib.file_digest(fh, "sha256").hexdigest()
        if digest != expected:
            raise SystemExit(f"STOP: {path} sha256 {digest} is not the pinned {expected}")


def load_export(con, export: Path, work: Path) -> None:
    """One table per entity (its columns as text), one archive unpacked at a time."""
    for table, (archive, _sha, cols) in ENTITIES.items():
        with zipfile.ZipFile(export / archive) as z, tempfile.TemporaryDirectory(dir=work) as tmp:
            [member] = z.namelist()
            csv = Path(tmp) / "entity.csv"
            with z.open(member) as src, csv.open("wb") as dst:
                while chunk := src.read(1 << 22):
                    dst.write(chunk)
            sel = ", ".join(f'"{c}"' for c in cols)
            con.execute(f"CREATE TABLE {table} AS SELECT {sel} FROM read_csv('{csv}', header = true, all_varchar = true, "
                        "max_line_size = 50000000)")


# --- names -------------------------------------------------------------------------------------------------------

def norm(text: str) -> str:
    """The key of a name, as NORM of prep/overture.py writes it ("å" -> "a", "æ" and "ø" stay)."""
    low = unicodedata.normalize("NFD", text.lower())
    low = "".join(c for c in low if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[-'’`./,;()ʻʼ‘]", " ", low).split())


def aa_forms(text: str) -> set[str]:
    """The other spelling of one sound: "Århus" -> the key with "aa", "Aarhus" -> the key with "å" (that is, "a")."""
    low = text.lower()
    return {norm(form) for form in (low.replace("å", "aa"), low.replace("aa", "å"))} - {norm(text)}


def split_tail(town: str) -> tuple[str, str]:
    base, _, tail = town.rpartition(" ")
    return (base, tail) if base and (tail in PART_TAILS or tail in LAND_TAILS) else (town, "")


def district_names(towns, villages_of, free_municipalities) -> dict[str, list[str]]:
    """Second names (keys) of each postal district, without its villages. villages_of: town -> its village names;
    free_municipalities: town -> municipality names it may bear."""
    bases = defaultdict(set)              # bare name -> districts that bear it or start with it
    for town in towns:
        base, _tail = split_tail(town)
        bases[norm(base)].add(town)
        words = norm(town).split()
        bases[words[0]].add(town)
    villages = defaultdict(set)           # village key -> districts it lies in
    for town, names in villages_of.items():
        for name in names:
            villages[norm(name)].add(town)
    out = {}
    for town in towns:
        base, tail = split_tail(town)
        names = set()
        if tail and base in CITY_PARTS:
            names.add(norm(base))
            if base == "København":
                names.add(norm(f"Kbh {tail}"))
        elif tail:
            if tail in LAND_TAILS:
                names.add(norm(f"{base} {LAND_TAILS[tail]}"))
            if bases[norm(base)] == {town} and not villages[norm(base)] - {town}:
                names.add(norm(base))
        names |= {norm(n) for n in HAND_NAMES.get(town, ())}
        names |= {norm(n) for n in free_municipalities.get(town, ())}
        for form in [town, *([base] if norm(base) in names else [])]:
            names |= aa_forms(form)
        out[town] = sorted(names - {norm(town)})
    return out


def street_forms(street: str, spoken: str, postal: str) -> set[str]:
    """Other written keys of a street (layouts va, vb): the spoken and postal names of the register, the first word."""
    own = norm(street)
    keys = {norm(n) for n in (spoken, postal) if n}
    first, _, rest = own.partition(" ")
    if rest:
        keys |= {f"{word} {rest}" for word in FIRST_WORDS.get(first, ())}
    return keys - {own, ""}


# --- tables ------------------------------------------------------------------------------------------------------

def _rows(con, table: str, columns: str, rows) -> None:
    con.execute(f"CREATE OR REPLACE TABLE {table} ({columns})")
    if rows:
        import pandas as pd
        names = [c.split()[0] for c in columns.split(",")]
        con.register("rows_df", pd.DataFrame(rows, columns=names))
        con.execute(f"INSERT INTO {table} SELECT * FROM rows_df")
        con.unregister("rows_df")


def houses(con) -> None:
    """Table house: the entries in force with street, district, village, municipality and point."""
    con.execute("""CREATE TABLE house AS
        SELECT h.id_lokalId AS id, v.id_lokalId AS street_id, v.vejnavn AS street, coalesce(v.udtaltVejnavn, '') AS spoken,
               coalesce(v.vejadresseringsnavn, '') AS postal, h.husnummertekst AS number_raw,
               TRY_CAST(regexp_extract(h.husnummertekst, '^([0-9]{1,3})[A-ZÆØÅ]?$', 1) AS INTEGER) AS numero,
               lower(regexp_extract(h.husnummertekst, '^[0-9]{1,3}([A-ZÆØÅ]?)$', 1)) AS rep,
               p.postnr AS postcode, p.navn AS town, nullif(s.navn, '') AS village, k.navn AS municipality,
               k.regionLokalid AS region_id, a.oprindelse_tekniskStandard AS standard,
               round(ST_X(g), 7) AS lon, round(ST_Y(g), 7) AS lat
        FROM husnummer h
        JOIN navngivenvej v ON v.id_lokalId = h.navngivenVej
        JOIN postnummer p ON p.id_lokalId = h.postnummer
        LEFT JOIN supplerendebynavn s ON s.id_lokalId = h.supplerendeBynavn
        LEFT JOIN kommuneinddeling k ON k.id_lokalId = h.kommuneinddeling
        JOIN (SELECT *, ST_Transform(ST_GeomFromText(position), 'EPSG:25832', 'EPSG:4326', always_xy := true) AS g
              FROM adressepunkt) a ON a.id_lokalId = h.adgangspunkt
        WHERE h.status = '3'""")
    con.execute(f"ALTER TABLE house ADD COLUMN key VARCHAR; UPDATE house SET key = {NORM.format(col='street')}")


def check_houses(con) -> None:
    """The stops of rules 1, 2, 4, 7 of the plan: the sheet is not written over a broken export."""
    one = lambda sql: con.execute(sql).fetchone()[0] or 0  # noqa: E731
    in_force = one("SELECT count(*) FROM husnummer WHERE status = '3'")
    joined = one("SELECT count(*) FROM house")
    problems = []
    if joined < in_force * 0.999 or joined > in_force:
        problems.append(f"{in_force} entries in force, {joined} joined")
    if (n := one("SELECT count(*) FROM house WHERE numero IS NULL")) > 100:
        problems.append(f"{n} house numbers of another form")
    if n := one("SELECT count(*) FROM house WHERE NOT regexp_full_match(postcode, '[0-9]{4}')"):
        problems.append(f"{n} postcodes that are not four digits")
    if (n := one("""SELECT count(*) FROM (SELECT 1 FROM house GROUP BY postcode, street, number_raw
                    HAVING count(*) > 1)""")) > 100:
        problems.append(f"{n} repeated (postcode, street, number)")
    if n := one("SELECT count(*) FROM house WHERE NOT (lon BETWEEN 7.5 AND 15.6 AND lat BETWEEN 54.4 AND 58)"):
        problems.append(f"{n} points outside Denmark")
    if problems:
        raise SystemExit("STOP: DAR export: " + "; ".join(problems))


def free_municipalities(con, towns) -> dict[str, list[str]]:
    """Rule 8e: a municipality whose name no district bears names the districts it holds at least 5 % of, unless more
    than 2 % of those houses share street and number across them."""
    taken = {norm(t) for t in towns} | {norm(split_tail(t)[0]) for t in towns}
    _rows(con, "free_mun", "name VARCHAR", [(m,) for (m,) in con.execute(
        "SELECT DISTINCT municipality FROM house WHERE municipality IS NOT NULL").fetchall() if norm(m) not in taken])
    con.execute(f"""CREATE OR REPLACE TABLE mun_town AS
        WITH t AS (SELECT town, count(*) AS n FROM house GROUP BY 1)
        SELECT h.municipality AS name, h.town FROM house h JOIN free_mun f ON f.name = h.municipality JOIN t ON t.town = h.town
        GROUP BY ALL HAVING count(*) >= {MUNICIPALITY_SHARE} * any_value(t.n)""")
    rows = con.execute(f"""
        WITH z AS (SELECT m.name, h.town, h.key, h.number_raw FROM mun_town m JOIN house h USING (town)),
        g AS (SELECT name, sum(n) AS s FROM (SELECT name, count(*) AS n FROM z GROUP BY name, key, number_raw
              HAVING count(DISTINCT town) > 1) GROUP BY name),
        ok AS (SELECT z.name FROM z LEFT JOIN g USING (name) GROUP BY z.name, g.s
               HAVING coalesce(g.s, 0) <= {MUNICIPALITY_CLASH} * count(*))
        SELECT town, name FROM mun_town JOIN ok USING (name) ORDER BY 1, 2""").fetchall()
    out = defaultdict(list)
    for town, name in rows:
        out[town].append(name)
    return out


def places(con, lay: str) -> None:
    """Tables district (town -> code, second names) and, in layout b, village rows (postcode, village -> code)."""
    towns = dict(con.execute("SELECT town, min(postcode) FROM house GROUP BY 1").fetchall())
    villages_of = defaultdict(set)
    for town, village in con.execute("SELECT DISTINCT town, village FROM house WHERE village IS NOT NULL").fetchall():
        if norm(village) != norm(town):   # rule 10
            villages_of[town].add(village)
    second = {t: [] for t in towns}
    if lay != "k":
        second = district_names(towns, villages_of, free_municipalities(con, towns))
    rows = []
    for town, pc in sorted(towns.items()):
        names = list(second[town])
        if lay in ("a", "va"):
            for village in villages_of[town]:
                names += [norm(village), *aa_forms(village)]
        rows.append((town, "dk" + pc, "|".join(sorted(set(names) - {norm(town)}))))
    _rows(con, "district", "town VARCHAR, code VARCHAR, seconds VARCHAR", rows)
    pairs = []
    if lay in ("b", "vb"):
        for town, names in sorted(villages_of.items()):
            for i, village in enumerate(sorted(names)):
                # the sheet stores eight bytes of a commune code: the village is a two-digit base-36 number of its district
                code = f"dk{towns[town]}{DIGITS36[i // 36]}{DIGITS36[i % 36]}"
                pairs.append((town, village, code, norm(village), "|".join(sorted(aa_forms(village)))))
    _rows(con, "village_unit", "town VARCHAR, village VARCHAR, code VARCHAR, key VARCHAR, seconds VARCHAR", pairs)


def extra_keys(con, lay: str) -> None:
    """Table extra_key (postcode, street, key): the other keys of a street in its postcode, none where another street of
    the postcode has that key already."""
    rows = []
    if lay != "k":
        for pc, street, spoken, postal in con.execute(
                "SELECT DISTINCT postcode, street, spoken, postal FROM house ORDER BY ALL").fetchall():
            forms = {(f, "aa") for f in aa_forms(street)}
            if lay in ("va", "vb"):
                forms |= {(f, "form") for f in street_forms(street, spoken, postal)}
            rows += [(pc, street, form, kind) for form, kind in sorted(forms)]
    _rows(con, "wanted_key", "postcode VARCHAR, street VARCHAR, key VARCHAR, kind VARCHAR", rows)
    con.execute("""CREATE OR REPLACE TABLE extra_key AS
        SELECT w.postcode, w.street, w.key, min(w.kind) AS kind FROM wanted_key w
        ANTI JOIN (SELECT DISTINCT postcode, key FROM house) h ON h.postcode = w.postcode AND h.key = w.key
        GROUP BY ALL""")


def prepare_from_tables(con, lay: str) -> None:
    """Everything after the reads: the rows of the layout in table sheet_row."""
    houses(con)
    check_houses(con)
    places(con, lay)
    extra_keys(con, lay)
    con.execute("""CREATE TABLE keyed AS
        SELECT h.*, h.key AS row_key, 'own' AS kind FROM house h
        UNION ALL
        SELECT h.*, e.key, e.kind FROM house h JOIN extra_key e ON e.postcode = h.postcode AND e.street = h.street""")
    con.execute(f"""CREATE VIEW sheet_row AS
        SELECT numero, rep, street AS nom_voie, row_key AS nom_voie_norm, CAST(postcode AS INTEGER) AS code_postal,
               postcode AS code_postal_display, d.code AS code_insee, k.town AS nom_commune,
               {NORM.format(col='k.town')} AS nom_commune_norm, d.seconds AS provincia_norm, lon, lat, k.kind AS row_kind
        FROM keyed k JOIN district d USING (town) WHERE numero IS NOT NULL
        UNION ALL
        SELECT numero, rep, street, row_key, CAST(postcode AS INTEGER), postcode, u.code, k.town, u.key, u.seconds, lon, lat,
               'village' FROM keyed k JOIN village_unit u ON u.town = k.town AND u.village = k.village
        WHERE numero IS NOT NULL""")


def stats(con, lay: str) -> dict:
    one = lambda sql: int(con.execute(sql).fetchone()[0] or 0)  # noqa: E731
    kinds = dict(con.execute("SELECT row_kind, count(*) FROM sheet_row GROUP BY 1").fetchall())
    return {
        "country": "DK", "dk_layout": lay, "export_date": EXPORT_DATE, "register_state": REGISTER_STATE,
        "dar_export": DAR_EXPORT, "dagi_export": DAGI_EXPORT,
        "archives_sha256": {archive: sha for archive, sha, _cols in ENTITIES.values()},
        "houses": one("SELECT count(*) FROM house WHERE numero IS NOT NULL"),
        "houses_with_letter": one("SELECT count(*) FROM house WHERE rep <> ''"),
        "addresses": one("SELECT count(*) FROM adresse WHERE status = '3'"),
        "preliminary_skipped": one("SELECT count(*) FROM husnummer WHERE status = '2'"),
        "houses_in_a_village": one("SELECT count(*) FROM house WHERE village IS NOT NULL"),
        "villages": one("SELECT count(DISTINCT (town, village)) FROM house WHERE village IS NOT NULL"),
        "districts": one("SELECT count(*) FROM district"),
        "second_names": one("SELECT sum(len(string_split(seconds, '|'))) FROM district WHERE seconds <> ''"),
        "village_rows": kinds.get("village", 0),
        "aa_key_rows": kinds.get("aa", 0),
        "form_key_rows": kinds.get("form", 0),
        "key_collisions_skipped": one("SELECT count(*) FROM (SELECT DISTINCT postcode, street, key FROM wanted_key)")
        - one("SELECT count(*) FROM extra_key"),
        "far_from_postcode": one(f"""WITH m AS (SELECT postcode, median(lat) AS y, median(lon) AS x FROM house GROUP BY 1)
            SELECT count(*) FROM house JOIN m USING (postcode)
            WHERE 6371000 * sqrt(power(radians(lat - y), 2) + power(radians(lon - x) * cos(radians(y)), 2))
                  > {FAR_FROM_POSTCODE_M}"""),
        "points_by_standard": dict(con.execute("SELECT standard, count(*) FROM house GROUP BY 1 ORDER BY 1").fetchall()),
        "rows_kept": sum(kinds.values()),
    }


def manifest() -> dict:
    """The provenance of the sheet (SEC_META). The credit names the agency by its present and former name; the terms were
    read on 2026-12-18: CC BY 4.0, credit "på et passende sted"."""
    return {
        "country": "dk", "layer": "addresses", "license": "CC BY 4.0",
        "sources": f"Danmarks Adresseregister (DAR), full export no. {DAR_EXPORT}, and DAGI municipalities, export no. "
                   f"{DAGI_EXPORT}, from Datafordeleren; place reference: GeoNames (CC BY 4.0)",
        "source_release": REGISTER_STATE,
        "attribution": "Contains data from Danmarks Adresseregister (DAR) and DAGI, DMI, Kort og Grunddata (formerly "
                       f"Klimadatastyrelsen), December 2026, CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/), "
                       "via Datafordeleren (https://datafordeler.dk). Modified by GridPin: entries in force selected, "
                       "normalized, re-keyed, coordinates converted to WGS84, second names and spellings added. Provided "
                       "as is, no endorsement; place reference (c) GeoNames (CC BY 4.0)",
        "metadata": {"dar_export": DAR_EXPORT, "dagi_export": DAGI_EXPORT, "register_state": REGISTER_STATE,
                     "export_date": EXPORT_DATE},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--export", type=Path, default=CODE / "data/dk_dar" / EXPORT_DATE)
    ap.add_argument("--work", type=Path, default=CODE / "data/dk_build")
    args = ap.parse_args(argv)
    lay = layout()
    data = CODE / "data"
    check_paid_workspace(data)
    check_export(args.export)
    args.work.mkdir(parents=True, exist_ok=True)
    con = connect_tuned(temp_directory=args.work, max_temp_directory_size_bytes=10 * 2**30)
    con.execute("SET memory_limit = '3GB'; LOAD spatial")
    load_export(con, args.export, args.work)
    prepare_from_tables(con, lay)
    con.execute(f"COPY (SELECT * EXCLUDE (row_kind) FROM sheet_row) TO '{data / 'dk_norm.parquet'}' "
                "(FORMAT parquet, COMPRESSION zstd)")
    result = stats(con, lay)
    body = json.dumps(result, ensure_ascii=False, indent=2)
    (data / "dk_stats.json").write_text(body, encoding="utf-8")
    (data / "dk_manifest.json").write_text(json.dumps(manifest(), ensure_ascii=False, indent=2), encoding="utf-8")
    print(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
