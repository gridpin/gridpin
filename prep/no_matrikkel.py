#!/usr/bin/env python3
"""Norway: the address file of the cadastre (Matrikkelen - Adresse) -> the sheet's build input (data/no_norm.parquet), in
the layouts of the plan.

Norway is not read from Overture: its rows are dwellings (3.59 M of them for 2.6 M addresses) and carry one name of a
place, the municipality. The input is the national CSV file of Kartverket of 2026-12-19 and the yearly file of
2019-12-08, which still names the municipalities and postal places before the reform of 1 January 2020; the number of an
address (`lokalid`) is the same in both. The archives are pinned here by sha256.

A row of the sheet is one address: street, number with its letter, postcode, the point as published (EPSG:4258, taken as
WGS84). The commune of the sheet is the postal place ("Hellvik"), its code "no", the smallest postcode of the place and
"00". The file writes places in capitals: the shown name comes from the mixed-case columns of the file itself.

A cadastral address (1.3 %, "Øvrabø, 124/1": farm number / property number) has no street: the name of the farm is its
street, 124 its number and 1 its suffix. A third number is not kept: a property whose addresses all have one gets a
single row when they lie together. A farm name with a digit ("Hytte Nr 5") is not a name.

Layouts (GRIDPIN_NO_LAYOUT):
  k          -- control: street and place as written, cadastral addresses with a farm name;
  a (default)-- second names of a place (its municipality, the name without its tail, the full form of its last letter,
                the Sami and Kven names, the built-up area, the names of 2019) and an extra row where the register itself
                shortens a word of a street with one reading ("Chr. Dahls gate");
  b          -- as a, and every cadastral address also under the postal place and under the municipality as its street
                ("124/17, 4375 Hellvik");
  v          -- as a, vb -- as b, and extra rows under the other norm of the last street type ("-vegen" ~ "-veien").
An extra key is never written where another street of the same postcode already has it.

    python3 prep/no_matrikkel.py [--export data/no_matrikkel/20261223]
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
from collections import Counter, defaultdict
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from duck import connect_tuned  # noqa: E402
from overture import NORM, check_paid_workspace  # noqa: E402

EXPORT_DATE = "2026-12-23"                # the day the archives were downloaded
REGISTER_STATE, STATE_2019 = "2026-12-19", "2019-12-08"
LAYOUTS = ("k", "a", "b", "v", "vb")
PLACE_NAMES = CODE / "eval/reference/no/place_names.tsv"
# table -> (archive under the export directory, sha256)
ARCHIVES = {
    "address": ("adresse/Basisdata_0000_Norge_4258_MatrikkelenAdresse_CSV.zip", "3ec309583d726c3ab5d90d4b61620d972ff7b9f41209af52726d261de4050fc3"),
    "address_2019": ("adresse2019/Basisdata_0000_Norge_4258_MatrikkelenAdresse2019_CSV.zip", "70664045f7bde3022217f2038e511debc7860721632d652c15b8767cbe7dc62c"),
}
COLUMNS = {
    "address": ("lokalid", "kommunenummer", "kommunenavn", "adressetype", "adressetilleggsnavn", "adressenavn", "nummer",
                "bokstav", "gardsnummer", "bruksnummer", "festenummer", "undernummer", "Nord", "Øst", "postnummer", "poststed",
                "grunnkretsnavn", "soknenavn", "tettstednavn", "valgkretsnavn"),
    "address_2019": ("lokalid", "kommunenavn", "poststed"),
}
SHOWN_COLUMNS = ("tettstednavn", "grunnkretsnavn", "soknenavn", "valgkretsnavn", "adressetilleggsnavn")
SMALL_WORDS = frozenset({"i", "og", "på", "ved", "av", "under", "verk", "stasjon"})
SVALBARD = "2100"

MUNICIPALITY_SHARE, MUNICIPALITY_HOUSES = 0.05, 50   # a municipality names a place holding this share or this many houses
BUILT_UP_SHARE = 0.5                                 # the built-up area that holds half of the houses of a place
FORMER_SHARE = 0.2                                   # a name of 2019 borne by a fifth of the houses of a place
LETTER_TAILS = {"KRISTIANSAND S": "Kristiansand Sør", "KRISTIANSUND N": "Kristiansund Nord"}
TOGETHER_M = 150
# A word the register itself shortens -> its only reading. "Dr.", "St.", "Johs.", "Th.", "v.", "g." and "vn." have several.
FULL_WORDS = {
    "chr": "christian", "prof": "professor", "gml": "gamle", "gl": "gamle", "ing": "ingeniør", "kapt": "kaptein",
    "gen": "general", "kjøpm": "kjøpmann", "borgerm": "borgermester", "ark": "arkitekt", "nedr": "nedre",
    "bjørnstj": "bjørnstjerne", "industriomr": "industriområde",
}
SHORT_WORDS = frozenset({"dr", "st", "johs", "joh", "th", "ths", "thv", "kr", "fr", "wilh", "ludv", "aug", "nic", "kronpr",
                         "adm", "dir", "red", "jac", "gerh", "distr", "cath", "kath", "edv", "g", "v", "vn"})
# The last type of a street -> its other norm and form (layouts v, vb).
TYPE_FORMS = (("veien", ("vegen",)), ("vegen", ("veien",)), ("gaten", ("gate", "gata")), ("gate", ("gata",)),
              ("gata", ("gate",)), ("vei", ("veg",)), ("veg", ("vei",)))


def layout() -> str:
    value = os.environ.get("GRIDPIN_NO_LAYOUT", "a").strip().lower()
    if value not in LAYOUTS:
        raise SystemExit(f"STOP: GRIDPIN_NO_LAYOUT={value!r}; expected one of {LAYOUTS}")
    return value


# --- the export --------------------------------------------------------------------------------------------------

def check_export(export: Path) -> None:
    """The archives are the pinned ones, byte for byte."""
    for name, expected in ARCHIVES.values():
        path = export / name
        if not path.is_file():
            raise SystemExit(f"STOP: {path} missing: the pinned Norwegian input is data/no_matrikkel/{export.name}/")
        with path.open("rb") as fh:
            digest = hashlib.file_digest(fh, "sha256").hexdigest()
        if digest != expected:
            raise SystemExit(f"STOP: {path} sha256 {digest} is not the pinned {expected}")


def read_table(con, table: str, csv: Path) -> None:
    cols = ", ".join(f'"{c}"' for c in COLUMNS[table])
    con.execute(f"CREATE TABLE {table} AS SELECT {cols} FROM read_csv('{csv}', delim = ';', header = true, "
                "all_varchar = true, quote = '')")


def load_export(con, export: Path, work: Path) -> None:
    for table, (name, _sha) in ARCHIVES.items():
        with zipfile.ZipFile(export / name) as z, tempfile.TemporaryDirectory(dir=work) as tmp:
            [member] = [m for m in z.namelist() if m.endswith(".csv")]
            csv = Path(tmp) / "address.csv"
            with z.open(member) as src, csv.open("wb") as dst:
                while chunk := src.read(1 << 22):
                    dst.write(chunk)
            read_table(con, table, csv)


# --- names -------------------------------------------------------------------------------------------------------

def norm(text: str) -> str:
    """The key of a name, as NORM of prep/overture.py writes it ("å" -> "a", "đ" -> "d"; "ø", "æ", "ŋ", "ŧ" stay)."""
    low = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    low = "".join(c for c in low if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[-'’`./,;()ʻʼ‘]", " ", low).split())


def shown(name: str) -> str:
    """"ÅNA-SIRA" -> "Åna-Sira", "BØ I TELEMARK" -> "Bø i Telemark", "KRISTIANSAND S" -> "Kristiansand S"."""
    parts = re.split(r"([ /-])", name.lower())
    return "".join(p if i and p in SMALL_WORDS else p[:1].upper() + p[1:] for i, p in enumerate(parts))


def tailless(town: str) -> str:
    """"BØ I TELEMARK", "NES PÅ HEDMARKEN", "KRISTIANSAND S" -> the name before the tail; "" where there is none."""
    m = re.fullmatch(r"(.+?) (?:(?:I|PÅ) .+|[SN])", town)
    return m[1] if m else ""


def expanded(street: str) -> str:
    """The key of a street with the words the register shortens written in full; "" where nothing is shortened."""
    words = norm(street).split()
    full = [FULL_WORDS.get(w, w) for w in words]
    return " ".join(full) if full != words else ""


def type_forms(key: str) -> list[str]:
    """The key under the other norm of its last type: "kirkevegen" -> "kirkeveien", "gamle strømsvei" -> "… strømsveg"."""
    for ending, others in TYPE_FORMS:
        if key.endswith(ending):
            return [key[: -len(ending)] + other for other in others]
    return []


def read_place_names(path: Path = PLACE_NAMES) -> dict[tuple[str, str], set[str]]:
    """(municipality number, key of the Norwegian name or "" for the municipality itself) -> its other names."""
    out = defaultdict(set)
    for line in path.read_text(encoding="utf-8").splitlines():
        _kind, number, own, name, _language = line.split("\t")
        out[number, norm(own)].add(name)
    return out


def second_names(places, municipalities, other_names) -> dict[str, dict[str, str]]:
    """Second names of every postal place: town -> {key: kind}.

    places: town -> {"houses": n, "municipality": {number: n}, "built_up": {name: n}, "former": {name: n}}, the houses under
    each name; municipalities: number -> name; other_names: read_place_names().

    A municipality always names its places, two of them included: "Kirkegata 1, Åmot" is honestly ambiguous. The other
    kinds are left out where the name is another place's own or belongs to a municipality the place does not lie in; the
    name without its tail is stopped by a place only ("Bø" is "Bø i Telemark" and "Bø i Vesterålen")."""
    own = {norm(town) for town in places}
    municipality_keys = defaultdict(set)
    for number, name in municipalities.items():
        municipality_keys[norm(name)].add(number)
    out = {}
    for town, seen in places.items():
        names, houses, key = {}, seen["houses"], norm(town)
        mine = [m for m, n in seen["municipality"].items() if n >= MUNICIPALITY_SHARE * houses or n >= MUNICIPALITY_HOUSES]

        def add(name: str, kind: str, foreign: bool = True) -> None:
            k = norm(name)
            if not k or k == key or k in names or k in own:  # noqa: B023 -- read inside the loop only
                return
            if foreign and municipality_keys.get(k, set()) - set(seen["municipality"]):  # noqa: B023
                return
            names[k] = kind  # noqa: B023

        for number in sorted(mine):
            if (k := norm(municipalities[number])) != key:
                names[k] = "municipality"
        add(tailless(town), "tailless", foreign=False)
        add(LETTER_TAILS.get(town, ""), "letter")
        for number in sorted(mine):
            for name in sorted(other_names.get((number, ""), ())):
                add(name, "sami_kven")
        for number in sorted(seen["municipality"]):
            for name in sorted(other_names.get((number, key), ())):
                add(name, "sami_kven")
        for name, n in sorted(seen["built_up"].items()):
            if n >= BUILT_UP_SHARE * houses and "/" not in name:      # "Stavanger/Sandnes" is nobody's address
                add(name, "built_up")
        for name, n in sorted(seen["former"].items()):
            if n >= FORMER_SHARE * houses:
                add(name, "former")
        out[town] = names
    return out


# --- tables ------------------------------------------------------------------------------------------------------

def _rows(con, table: str, columns: str, rows) -> None:
    con.execute(f"CREATE OR REPLACE TABLE {table} ({columns})")
    if rows:
        import pandas as pd
        names = [c.split()[0] for c in columns.split(",")]
        con.register("rows_df", pd.DataFrame(rows, columns=names))
        con.execute(f"INSERT INTO {table} SELECT * FROM rows_df")
        con.unregister("rows_df")


def key_sql(col: str) -> str:
    return NORM.format(col=col)


def houses(con) -> None:
    """Tables house (one address each) and parcel (one cadastral property each)."""
    con.execute("""CREATE TABLE house AS
        SELECT TRY_CAST(lokalid AS BIGINT) AS id, adressetype, kommunenummer AS municipality, adressenavn AS street,
               TRY_CAST(nummer AS INTEGER) AS numero, lower(coalesce(bokstav, '')) AS rep,
               TRY_CAST(gardsnummer AS INTEGER) AS farm, TRY_CAST(bruksnummer AS INTEGER) AS property,
               coalesce(TRY_CAST(festenummer AS INTEGER), 0) AS lease, coalesce(TRY_CAST(undernummer AS INTEGER), 0) AS sub,
               CASE WHEN regexp_matches(adressetilleggsnavn, '[0-9_]') THEN NULL ELSE nullif(trim(adressetilleggsnavn), '') END
                   AS farm_name,
               regexp_matches(coalesce(adressetilleggsnavn, ''), '[0-9_]') AS junk_name,
               postnummer AS postcode, poststed AS town, TRY_CAST("Nord" AS DOUBLE) AS lat, TRY_CAST("Øst" AS DOUBLE) AS lon
        FROM address""")
    con.execute(f"""ALTER TABLE house ADD COLUMN key VARCHAR;
                    UPDATE house SET key = {key_sql('street')} WHERE adressetype = 'vegadresse'""")
    # one row per property: its own address, or the lowest third number when all of them lie together
    con.execute(f"""CREATE TABLE parcel AS
        WITH p AS (SELECT *, lease + sub = 0 AS plain FROM house WHERE adressetype = 'matrikkeladresse'),
        g AS (SELECT municipality, farm, property, bool_or(plain) AS has_plain,
                     111320 * sqrt(power(max(lat) - min(lat), 2)
                                   + power((max(lon) - min(lon)) * cos(radians(avg(lat))), 2)) AS spread
              FROM p GROUP BY ALL)
        SELECT p.*, g.has_plain, g.has_plain OR g.spread <= {TOGETHER_M} AS kept FROM p JOIN g USING (municipality, farm, property)
        QUALIFY row_number() OVER (PARTITION BY municipality, farm, property ORDER BY plain DESC, lease, sub, id) = 1""")


def check_houses(con) -> None:
    """The stops of the plan: the sheet is not written over a broken export."""
    one = lambda sql: con.execute(sql).fetchone()[0] or 0  # noqa: E731
    problems = []
    if n := one("SELECT count(*) - count(DISTINCT id) FROM house"):
        problems.append(f"{n} repeated or unreadable lokalid")
    if n := one("SELECT count(*) FROM house WHERE NOT coalesce(regexp_full_match(postcode, '[0-9]{4}'), false) OR town IS NULL"):
        problems.append(f"{n} addresses without a four-digit postcode and a place")
    if n := one("SELECT count(*) FROM (SELECT 1 FROM house GROUP BY postcode HAVING count(DISTINCT town) > 1)"):
        problems.append(f"{n} postcodes with two places")
    if n := one("SELECT count(*) FROM house WHERE adressetype NOT IN ('vegadresse', 'matrikkeladresse')"):
        problems.append(f"{n} addresses of an unknown type")
    if n := one(f"""SELECT count(*) FROM house WHERE NOT coalesce(CASE WHEN municipality = '{SVALBARD}'
                    THEN lat BETWEEN 74 AND 81 AND lon BETWEEN 10 AND 35
                    ELSE lat BETWEEN 57.9 AND 71.3 AND lon BETWEEN 4.4 AND 31.3 END, false)"""):
        problems.append(f"{n} points outside Norway")
    if (n := one("""SELECT count(*) FROM (SELECT 1 FROM house WHERE adressetype = 'vegadresse' GROUP BY town, key, numero, rep
                    HAVING greatest((max(lat) - min(lat)) * 111320,
                                    (max(lon) - min(lon)) * 111320 * cos(radians(avg(lat)))) > 150)""")) > 500:
        problems.append(f"{n} house keys with points more than 150 m apart")
    if problems:
        raise SystemExit("STOP: address file: " + "; ".join(problems))


def shown_names(con, towns) -> tuple[dict[str, str], list[str]]:
    """The shown name of every place: the first column of the file that writes it in mixed case, else the rule."""
    out = {}
    for column in SHOWN_COLUMNS:
        for town, name in con.execute(f"""SELECT upper({column}) AS t, min({column}) FROM address
                WHERE {column} <> upper({column}) AND upper({column}) IN (SELECT DISTINCT poststed FROM address)
                GROUP BY 1""").fetchall():
            out.setdefault(town, name)
    built = sorted(t for t in towns if t not in out)
    return {t: out.get(t) or shown(t) for t in towns}, built


def place_facts(con) -> dict[str, dict]:
    facts = {town: {"houses": n, "municipality": {}, "built_up": {}, "former": {}}
             for town, n in con.execute("SELECT town, count(*) FROM house GROUP BY 1").fetchall()}
    for town, number, n in con.execute("SELECT town, municipality, count(*) FROM house GROUP BY 1, 2").fetchall():
        facts[town]["municipality"][number] = n
    for town, name, n in con.execute("""SELECT poststed, tettstednavn, count(*) FROM address WHERE tettstednavn <> ''
                                        GROUP BY 1, 2""").fetchall():
        facts[town]["built_up"][name] = n
    # the municipality and the place of 2019, where they were other ones, by the number of the address
    for town, name, n in con.execute("""
            SELECT a.poststed, x.name, count(*) FROM address a JOIN address_2019 o USING (lokalid),
                   LATERAL (SELECT unnest([o.kommunenavn, o.poststed]) AS name, unnest([a.kommunenavn, a.poststed]) AS now) x
            WHERE upper(x.name) <> upper(x.now) GROUP BY 1, 2""").fetchall():
        facts[town]["former"][name] = max(n, facts[town]["former"].get(name, 0))
    return facts


def places(con, lay: str, names_path: Path) -> dict:
    """Table place (town -> code, shown name, second names); returns what the stats say about the names."""
    towns = dict(con.execute("SELECT town, min(postcode) FROM house GROUP BY 1").fetchall())
    names, built = shown_names(con, towns)
    second = {t: {} for t in towns}
    if lay != "k":
        municipalities = dict(con.execute("SELECT kommunenummer, min(kommunenavn) FROM address GROUP BY 1").fetchall())
        second = second_names(place_facts(con), municipalities, read_place_names(names_path))
    _rows(con, "place", "town VARCHAR, code VARCHAR, name VARCHAR, seconds VARCHAR",
          [(t, f"no{pc}00", names[t], "|".join(sorted(second[t]))) for t, pc in sorted(towns.items())])
    bearers = Counter((k, kind) for found in second.values() for k, kind in found.items())
    return {
        "places": len(towns), "shown_by_rule": len(built), "second_names": sum(map(len, second.values())),
        "second_names_by_kind": dict(sorted(Counter(kind for found in second.values() for kind in found.values()).items())),
        "shared_second_names": sum(1 for (_k, kind), n in bearers.items() if n > 1 and kind != "municipality"),
        "places_with_sami_or_kven_name": sum(1 for found in second.values() if "sami_kven" in found.values()),
    }


def extra_keys(con, lay: str) -> None:
    """Table extra_key (postcode, street, key, kind): the other keys of a street in its postcode, none where another street
    of the postcode has that key already."""
    rows = []
    if lay != "k":
        for pc, street, key in con.execute("""SELECT DISTINCT postcode, street, key FROM house
                                              WHERE adressetype = 'vegadresse' ORDER BY ALL""").fetchall():
            if full := expanded(street):
                rows.append((pc, street, full, "full"))
            if lay in ("v", "vb"):
                rows += [(pc, street, form, "norm") for form in type_forms(key)]
    _rows(con, "wanted_key", "postcode VARCHAR, street VARCHAR, key VARCHAR, kind VARCHAR", rows)
    con.execute("""CREATE OR REPLACE TABLE extra_key AS
        SELECT w.postcode, w.street, w.key, min(w.kind) AS kind FROM wanted_key w
        ANTI JOIN (SELECT DISTINCT postcode, key FROM house WHERE key IS NOT NULL) h ON h.postcode = w.postcode AND h.key = w.key
        GROUP BY ALL""")


def prepare_from_tables(con, lay: str, names_path: Path = PLACE_NAMES) -> dict:
    """Everything after the reads: the rows of the layout in table sheet_row; returns the counts of the names."""
    houses(con)
    check_houses(con)
    names = places(con, lay, names_path)
    extra_keys(con, lay)
    con.execute("""CREATE TABLE keyed AS
        WITH road AS (SELECT * FROM house WHERE adressetype = 'vegadresse' AND numero IS NOT NULL
                      QUALIFY row_number() OVER (PARTITION BY town, key, numero, rep ORDER BY id) = 1)
        SELECT numero, rep, street, key, postcode, town, lon, lat, 'road' AS kind FROM road
        UNION ALL
        SELECT r.numero, r.rep, r.street, e.key, r.postcode, r.town, r.lon, r.lat, e.kind
        FROM road r JOIN extra_key e ON e.postcode = r.postcode AND e.street = r.street""")
    con.execute(f"""CREATE TABLE parcel_row AS
        SELECT farm AS numero, property::VARCHAR AS rep, farm_name AS street, {key_sql('farm_name')} AS key, postcode, town, lon,
               lat, 'farm' AS kind FROM parcel WHERE kept AND farm_name IS NOT NULL""")
    if lay in ("b", "vb"):
        _rows(con, "municipality_name", "number VARCHAR, name VARCHAR",
              [(n, shown(v)) for n, v in con.execute("SELECT kommunenummer, min(kommunenavn) FROM address GROUP BY 1").fetchall()])
        for street, kind in (("w.name", "parcel_place"), ("m.name", "parcel_municipality")):
            con.execute(f"""INSERT INTO parcel_row
                SELECT p.farm, p.property::VARCHAR, {street}, {key_sql(street)}, p.postcode, p.town, p.lon, p.lat, '{kind}'
                FROM parcel p JOIN place w USING (town) JOIN municipality_name m ON m.number = p.municipality
                WHERE p.kept AND NOT EXISTS (SELECT 1 FROM parcel_row r WHERE r.town = p.town AND r.key = {key_sql(street)}
                      AND r.numero = p.farm AND r.rep = p.property::VARCHAR)""")
    con.execute(f"""CREATE VIEW sheet_row AS
        SELECT numero, rep, street AS nom_voie, key AS nom_voie_norm, CAST(postcode AS INTEGER) AS code_postal,
               postcode AS code_postal_display, w.code AS code_insee, w.name AS nom_commune, {key_sql('w.name')} AS nom_commune_norm,
               w.seconds AS provincia_norm, lon, lat, kind AS row_kind
        FROM (SELECT * FROM keyed UNION ALL SELECT * FROM parcel_row) JOIN place w USING (town) WHERE key <> ''""")
    return names


def stats(con, lay: str, names: dict) -> dict:
    one = lambda sql: int(con.execute(sql).fetchone()[0] or 0)  # noqa: E731
    kinds = dict(con.execute("SELECT row_kind, count(*) FROM sheet_row GROUP BY 1 ORDER BY 1").fetchall())
    parcels = "FROM house WHERE adressetype = 'matrikkeladresse'"
    shortened = [s for (s,) in con.execute("SELECT DISTINCT street FROM house WHERE street IS NOT NULL").fetchall()
                 if SHORT_WORDS & set(norm(s).split())]
    return {
        "country": "NO", "no_layout": lay, "export_date": EXPORT_DATE, "register_state": REGISTER_STATE, "names_state": STATE_2019,
        "archives_sha256": {name: sha for name, sha in ARCHIVES.values()},
        "addresses": one("SELECT count(*) FROM house"),
        "road": one("SELECT count(*) FROM house WHERE adressetype = 'vegadresse'"), "parcel": one(f"SELECT count(*) {parcels}"),
        "svalbard": one(f"SELECT count(*) FROM house WHERE municipality = '{SVALBARD}'"),
        "road_unnumbered": one("SELECT count(*) FROM house WHERE adressetype = 'vegadresse' AND numero IS NULL"),
        "parcel_plain": one("SELECT count(*) FROM parcel WHERE has_plain"),
        "parcel_deep_merged": one("SELECT count(*) FROM parcel WHERE NOT has_plain AND kept"),
        "parcel_deep_dropped": one("SELECT count(*) FROM parcel WHERE NOT kept"),
        "parcel_junk_name": one(f"SELECT count(*) {parcels} AND junk_name"),
        "parcel_four_digits": one("SELECT count(*) FROM parcel WHERE farm > 999 OR property > 999"),
        **names,
        "streets_shortened_two_readings": len(shortened),
        "key_collisions_skipped": one("SELECT count(*) FROM (SELECT DISTINCT postcode, street, key FROM wanted_key)")
        - one("SELECT count(*) FROM extra_key"),
        "rows_by_kind": kinds,
        "rows_kept": sum(kinds.values()),
    }


def manifest() -> dict:
    """The provenance of the sheet (SEC_META); the terms of Kartverket were read on 2026-12-23: CC BY 4.0, "© Kartverket"."""
    return {
        "country": "no", "layer": "addresses", "license": "CC BY 4.0",
        "sources": f"Matrikkelen - Adresse (Kartverket), national CSV file of {REGISTER_STATE} and yearly file of {STATE_2019}; "
                   "Sami and Kven names: Sentralt stedsnavnregister (Kartverket), Statistics Norway KLASS 131, Wikidata (CC0); "
                   "place reference: GeoNames (CC BY 4.0)",
        "source_release": REGISTER_STATE,
        "attribution": "Contains data from \"Matrikkelen – Adresse\" (the Norwegian cadastre) and \"Sentralt stedsnavnregister\", "
                       "© Kartverket (https://www.kartverket.no), December 2026, CC BY 4.0 "
                       "(https://creativecommons.org/licenses/by/4.0/). Modified by GridPin: normalized, re-keyed, second names "
                       "and spellings added. This file is a private copy provided as is, not the official register; no "
                       "endorsement; place reference (c) GeoNames (CC BY 4.0)",
        "metadata": {"register_state": REGISTER_STATE, "names_state": STATE_2019, "export_date": EXPORT_DATE},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--export", type=Path, default=CODE / "data/no_matrikkel" / EXPORT_DATE.replace("-", ""))
    ap.add_argument("--work", type=Path, default=CODE / "data/no_build")
    args = ap.parse_args(argv)
    lay = layout()
    data = CODE / "data"
    check_paid_workspace(data)
    check_export(args.export)
    args.work.mkdir(parents=True, exist_ok=True)
    con = connect_tuned(temp_directory=args.work, max_temp_directory_size_bytes=10 * 2**30)
    con.execute("SET memory_limit = '3GB'")
    load_export(con, args.export, args.work)
    names = prepare_from_tables(con, lay)
    con.execute(f"COPY (SELECT * EXCLUDE (row_kind) FROM sheet_row) TO '{data / 'no_norm.parquet'}' "
                "(FORMAT parquet, COMPRESSION zstd)")
    result = stats(con, lay, names)
    body = json.dumps(result, ensure_ascii=False, indent=2)
    (data / "no_stats.json").write_text(body, encoding="utf-8")
    (data / "no_manifest.json").write_text(json.dumps(manifest(), ensure_ascii=False, indent=2), encoding="utf-8")
    print(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
