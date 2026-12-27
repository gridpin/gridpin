#!/usr/bin/env python3
"""Switzerland: the official directory of building addresses -> the sheet's build input (data/ch_norm.parquet).

Switzerland is not read from Overture: its Swiss rows are the same register as of October 2026 with fewer columns. The
input is the live file of swisstopo (data.geo.admin.ch, "Amtliches Verzeichnis der Gebäudeadressen", CSV, EPSG:2056)
downloaded on 2026-12-22 together with the directory of localities (AMTOVZ). The service keeps no past editions, so the
archives in data/ch_gebadr/<date>/ are the only copy and are pinned here by sha256.

A row of the sheet is an entrance with the status "real" and a house number of one to four digits: street as the
register writes it, number, its tail (letter, "bis", the part after a dot: "31.1"), postcode, locality, the point turned
into WGS84. Entrances without a number are only counted. The commune of the sheet is the postal locality as written
("Buchs SG", "Biel/Bienne", "Spiegel b. Bern"); its code is "ch", the smallest postcode of the locality and two base-36
digits, eight bytes in all.

Layouts (GRIDPIN_CH_LAYOUT):
  k          -- control: street and locality as written, no second names, no extra keys;
  a (default)-- second names that one locality alone bears (without the canton, bracket, "b. …" or office tail, "bei" for
                "b.", the halves of a double name, "Sankt" for "St.", names in other languages from
                eval/reference/ch/place_names.tsv), and each half of a double street name as an extra row of the house;
  b          -- as a, and a name several localities share ("Buchs"), or the parent in a bracket ("Chandonne (Liddes)"),
                is a commune of its own that holds only the houses which are single under it;
  va, vb     -- a or b, and the municipality in the same way where a locality does not bear its name ("Glarus Süd").
A name that two localities share is never a second name: the engine would pick one of them and call the town exact.

    python3 prep/ch_gebadr.py [--source data/ch_gebadr/2026-12-22] [--work DIR]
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
from ch_regions import CANTONS  # noqa: E402
from duck import connect_tuned  # noqa: E402
from overture import NORM, check_paid_workspace  # noqa: E402

FILE_DATE = "2026-12-22"              # the day the archives were downloaded; the register is published every day
LAYOUTS = ("k", "a", "b", "va", "vb")
# table -> (archive, sha256, columns read)
ARCHIVES = {
    "adr": (
        "adr_amtliches-gebaeudeadressverzeichnis_ch_2056.csv.zip",
        "2df8c9b04d20df2b48ff685211cedf4a9eb62f15d1934aefdb5b034342f6fd3b",
        ("ADR_EGAID", "STN_LABEL", "ADR_NUMBER", "ZIP_LABEL", "COM_NAME", "COM_CANTON", "ADR_STATUS", "ADR_OFFICIAL",
         "ADR_EASTING", "ADR_NORTHING")),
}
PLACE_NAMES = CODE / "eval/reference/ch/place_names.tsv"
DIGITS36 = "0123456789abcdefghijklmnopqrstuvwxyz"
BOX = (5.9, 10.6, 45.7, 47.9)         # lon, lat of the country with a margin
NOT_REAL_SHARE = 0.03                 # planned and dropped entrances of a sound file (1.5 % on 2026-12-22)
MUNICIPALITY_ALONE = 0.99             # one locality holding this share of a municipality bears its name
SAINTS = (("St. ", "Sankt "), ("St-", "Saint-"), ("Ste-", "Sainte-"), ("S. ", "San "), ("Sta. ", "Santa "))


CREDIT = (
    "Contains data from the Official directory of building addresses (Amtliches Verzeichnis der Gebäudeadressen), "
    "© Federal Office of Topography swisstopo, retrieved December 2026 from data.geo.admin.ch under the terms of use for "
    "free geodata and geoservices (OGD) of swisstopo "
    "(https://www.swisstopo.admin.ch/en/terms-of-use-free-geodata-and-geoservices). Source: "
    "https://www.swisstopo.admin.ch/en/official-directory-of-building-addresses. The data has been reformatted and "
    "indexed by GridPin; it is provided as-is, without warranties. Recipients must keep this source statement.")


def layout() -> str:
    value = os.environ.get("GRIDPIN_CH_LAYOUT", "a").strip().lower()
    if value not in LAYOUTS:
        raise SystemExit(f"STOP: GRIDPIN_CH_LAYOUT={value!r}; expected one of {LAYOUTS}")
    return value


# --- the archives ------------------------------------------------------------------------------------------------

def check_source(source: Path) -> None:
    """The archives are the pinned ones, byte for byte."""
    for archive, expected, _cols in ARCHIVES.values():
        path = source / archive
        if not path.is_file():
            raise SystemExit(f"STOP: {path} missing: the only copy of the Swiss input is data/ch_gebadr/{FILE_DATE}/")
        with path.open("rb") as fh:
            digest = hashlib.file_digest(fh, "sha256").hexdigest()
        if digest != expected:
            raise SystemExit(f"STOP: {path} sha256 {digest} is not the pinned {expected}")


def load_source(con, source: Path, work: Path) -> None:
    """One table per archive, its columns as text."""
    for table, (archive, _sha, cols) in ARCHIVES.items():
        with zipfile.ZipFile(source / archive) as z, tempfile.TemporaryDirectory(dir=work) as tmp:
            [member] = [n for n in z.namelist() if n.endswith(".csv")]
            csv = Path(tmp) / "table.csv"
            with z.open(member) as src, csv.open("wb") as dst:
                while chunk := src.read(1 << 22):
                    dst.write(chunk)
            con.execute(f"CREATE TABLE {table} AS SELECT {', '.join(cols)} FROM read_csv('{csv}', delim = ';', "
                        "header = true, all_varchar = true, quote = '\"')")


# --- names -------------------------------------------------------------------------------------------------------

def norm(text: str) -> str:
    """The key of a name, as NORM of prep/overture.py writes it ("ü" -> "u")."""
    low = unicodedata.normalize("NFD", text.lower())
    low = "".join(c for c in low if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[-'’`./,;()ʻʼ‘]", " ", low).split())


def split_place(name: str) -> tuple[str, str]:
    """The bare name of a place and what stands in its bracket: "Montet (Broye)" -> ("Montet", "Broye"), "Buchs SG" ->
    ("Buchs", ""), "Lausanne 25", "Laax GR 2", "Root D4", "Spiegel b. Bern" -> without the tail."""
    bracket = ""
    if m := re.fullmatch(r"(.+?) \(([^)]+)\)( [A-Z]{2})?", name):
        name, bracket = m.group(1), m.group(2)
    name = re.sub(r" D?\d+$", "", name)
    base, _, tail = name.rpartition(" ")
    if base and tail in CANTONS:
        name = base
    return re.sub(r" b\. .+$", "", name), "" if bracket in CANTONS else bracket


def place_forms(name: str) -> set[str]:
    """Other ways to write a place, as names: bare, with "bei", each half of a double name, the saint in full."""
    base, _bracket = split_place(name)
    forms = {base, name.replace(" b. ", " bei "), *re.split(r"\s*/\s*", base)}
    for short, full in SAINTS:
        forms |= {full + form[len(short):] for form in list(forms) if form.startswith(short)}
    return {f for f in forms if len(f) > 1}


def read_place_names(path: Path = PLACE_NAMES) -> dict[str, list[str]]:
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln and not ln.startswith("#")]
    return {name: others.split("|") for name, others in (ln.split("\t") for ln in lines)}


def second_names(places, foreign) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    """(place -> keys it alone bears, shared key -> places that would bear it). Rule 5: a key that is the own name of
    another place, or that two places claim, is shared; a foreign name that is shared is dropped."""
    own = {norm(p) for p in places}
    claims, written = defaultdict(set), {}
    for place in places:
        written[place] = {norm(f) for f in place_forms(place)} - {norm(place)}
        for key in written[place] | {norm(f) for f in foreign.get(place, ())} - {norm(place)}:
            claims[key].add(place)
    alone, shared = {p: set() for p in places}, defaultdict(set)
    for key, bearers in claims.items():
        if len(bearers) == 1 and key not in own:
            alone[next(iter(bearers))].add(key)
        else:
            shared[key] |= {p for p in bearers if key in written[p]}
    return alone, {k: v for k, v in shared.items() if v}


def parents(places, known) -> dict[str, set[str]]:
    """Key of the place or municipality in a bracket -> the places that carry it: "Chandonne (Liddes)" -> "liddes";
    "Rüthi (Rheintal)" names no place, so it gives nothing."""
    out = defaultdict(set)
    for place in places:
        bracket = norm(split_place(place)[1])
        if bracket and bracket in known and bracket != norm(place):
            out[bracket].add(place)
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


def houses(con) -> None:
    """Table entrance: every real entrance; table house: those with a number, one per (postcode, place, street, number)."""
    con.execute(f"""CREATE TABLE entrance AS
        SELECT CAST(ADR_EGAID AS BIGINT) AS id, STN_LABEL AS street, {NORM.format(col='STN_LABEL')} AS key,
               lower(replace(coalesce(ADR_NUMBER, ''), ' ', '')) AS number_raw,
               TRY_CAST(regexp_extract(number_raw, '^([0-9]{{1,4}})([^0-9].*)?$', 1) AS INTEGER) AS numero,
               regexp_extract(number_raw, '^[0-9]{{1,4}}([^0-9].*)$', 1) AS rep,
               regexp_replace(rep, '[-/.]', '', 'g') AS rep_key,
               left(ZIP_LABEL, 4) AS postcode, substr(ZIP_LABEL, 6) AS town, COM_NAME AS municipality,
               COM_CANTON AS canton, ADR_OFFICIAL = 'true' AS official,
               round(ST_X(g), 6) AS lon, round(ST_Y(g), 6) AS lat
        FROM (SELECT *, ST_Transform(ST_Point(CAST(ADR_EASTING AS DOUBLE), CAST(ADR_NORTHING AS DOUBLE)), 'EPSG:2056',
                                     'EPSG:4326', always_xy := true) AS g
              FROM adr WHERE ADR_STATUS = 'real')""")
    con.execute("""CREATE TABLE house AS SELECT * FROM entrance WHERE numero IS NOT NULL
        QUALIFY row_number() OVER (PARTITION BY postcode, town, key, numero, rep_key ORDER BY id) = 1""")


def check_houses(con) -> None:
    """The stops of the plan: the sheet is not written over a broken file."""
    one = lambda sql: con.execute(sql).fetchone()[0] or 0  # noqa: E731
    problems = []
    total = one("SELECT count(*) FROM adr")
    if n := one("SELECT count(*) FROM adr WHERE ADR_STATUS NOT IN ('real', 'planned', 'outdated')"):
        problems.append(f"{n} rows with an unknown status")
    if (n := one("SELECT count(*) FROM adr WHERE ADR_STATUS <> 'real'")) > NOT_REAL_SHARE * total:
        problems.append(f"{n} of {total} rows are not real")
    if n := one("SELECT count(*) FROM entrance WHERE NOT regexp_full_match(postcode, '[0-9]{4}') OR town = ''"):
        problems.append(f"{n} rows without a postcode or a place")
    if n := one("SELECT count(*) FROM entrance WHERE regexp_matches(town, ', [0-9]{4} ')"):
        problems.append(f"{n} rows with several places")
    if n := one("SELECT count(*) FROM entrance WHERE coalesce(key, '') = ''"):
        problems.append(f"{n} rows without a street")
    if n := one(f"""SELECT count(*) FROM entrance WHERE lon IS NULL
                    OR NOT (lon BETWEEN {BOX[0]} AND {BOX[1]} AND lat BETWEEN {BOX[2]} AND {BOX[3]})"""):
        problems.append(f"{n} points outside Switzerland")
    if problems:
        raise SystemExit("STOP: address register: " + "; ".join(problems))


def street_halves(con, lay: str) -> None:
    """Table half (town, street, key): each half of a double street name, none where the place has another street so named."""
    rows = []
    if lay != "k":
        for town, street, own in con.execute(
                "SELECT DISTINCT town, street, key FROM house WHERE contains(street, '/') ORDER BY ALL").fetchall():
            halves = [norm(h) for h in re.split(r"\s*/\s*", street)]
            rows += [(town, street, h) for h in sorted(set(halves) - {own}) if re.search(r"[a-z]{3}", h)]
    _rows(con, "wanted_half", "town VARCHAR, street VARCHAR, key VARCHAR", rows)
    con.execute("""CREATE TABLE half AS SELECT w.* FROM wanted_half w
        ANTI JOIN (SELECT DISTINCT town, key FROM house) h ON h.town = w.town AND h.key = w.key""")
    con.execute("""CREATE TABLE keyed AS SELECT *, false AS is_half FROM house
        UNION ALL SELECT h.* REPLACE (f.key AS key), true FROM house h JOIN half f ON f.town = h.town AND f.street = h.street""")


def municipality_names(con, borne) -> tuple[dict[str, set[str]], list[tuple[str, str, str]]]:
    """(place -> municipality keys it alone bears, [(key, place, municipality)] for the rest). Layouts va, vb."""
    places_of = defaultdict(list)                  # municipality -> its places, the largest first, whether it bears the name
    for municipality, town, one in con.execute(f"""SELECT municipality, town,
            count(*) >= {MUNICIPALITY_ALONE} * sum(count(*)) OVER (PARTITION BY municipality)
            AND 2 * count(*) > sum(count(*)) OVER (PARTITION BY town)
            FROM house GROUP BY 1, 2 ORDER BY 1, count(*) DESC, 2""").fetchall():
        places_of[municipality].append((town, one))
    claims = defaultdict(set)
    for municipality in places_of:
        for form in place_forms(municipality) | {municipality}:
            claims[norm(form)].add(municipality)
    alone, rest = defaultdict(set), []
    for municipality, found in places_of.items():
        for key in sorted({norm(f) for f in place_forms(municipality) | {municipality}}):
            if found[0][1] and not borne[key] and len(claims[key]) == 1:
                alone[found[0][0]].add(key)
            else:
                rest += [(key, town, municipality) for town, _one in found if town not in borne[key]]
    return alone, rest


def places(con, lay: str, foreign) -> None:
    """Tables district (town -> code, second names) and alias (key, town, municipality or '', code)."""
    towns = dict(con.execute("SELECT town, min(postcode) FROM house GROUP BY 1").fetchall())
    seconds, shared, pairs = {t: set() for t in towns}, {}, []
    if lay != "k":
        if missing := sorted(set(foreign) - set(towns)):
            raise SystemExit(f"STOP: place_names.tsv names places the register does not have: {missing}")
        seconds, shared = second_names(towns, foreign)
    if lay in ("b", "vb"):
        known = {norm(f) for t in towns for f in (t, split_place(t)[0])}
        known |= {norm(split_place(m)[0]) for (m,) in con.execute("SELECT DISTINCT municipality FROM house").fetchall()}
        for source in (shared, parents(towns, known)):
            pairs += [(key, town, "") for key, bearers in source.items() for town in bearers]
    if lay in ("va", "vb"):
        borne = defaultdict(set)
        for town in towns:
            for key in {norm(town)} | seconds[town]:
                borne[key].add(town)
        for key, bearers in shared.items():        # a shared name stays shared
            borne[key] |= bearers if lay == "vb" else set()
        alone, rest = municipality_names(con, borne)
        for town, keys in alone.items():
            seconds[town] |= {k for k in keys if k not in shared}
        pairs += rest
    pairs = [p for p in pairs if p[0] not in seconds[p[1]] and p[0] != norm(p[1])]
    units = defaultdict(set)                       # smallest postcode -> (order, place, key)
    for town, pc in towns.items():
        units[pc].add((0, town, ""))
    for key, town, _municipality in pairs:
        units[towns[town]].add((1, town, key))
    codes = {}
    for pc, members in units.items():
        for i, (_order, town, key) in enumerate(sorted(members)):
            if i >= 36 * 36:
                raise SystemExit(f"STOP: more than {36 * 36} names under postcode {pc}")
            codes[(town, key)] = f"ch{pc}{DIGITS36[i // 36]}{DIGITS36[i % 36]}"
    _rows(con, "district", "town VARCHAR, code VARCHAR, seconds VARCHAR",
          [(t, codes[(t, "")], "|".join(sorted(seconds[t]))) for t in sorted(towns)])
    _rows(con, "alias", "key VARCHAR, town VARCHAR, municipality VARCHAR, code VARCHAR",
          [(k, t, m, codes[(t, k)]) for k, t, m in sorted(set(pairs))])
    _rows(con, "bearer", "key VARCHAR, town VARCHAR", sorted({(k, t) for t in towns for k in {norm(t)} | seconds[t]}))


def aliased(con) -> None:
    """Table alias_row: the houses written a second time under a shared name, only those that are single under it: the
    houses of the places that bear the name themselves are counted too."""
    con.execute("""CREATE TABLE alias_row AS
        WITH c AS (SELECT DISTINCT a.key AS name, a.code, k.* FROM alias a JOIN keyed k ON k.town = a.town
                   AND (a.municipality = '' OR a.municipality = k.municipality)),
        names AS (SELECT DISTINCT key AS name FROM alias),
        every AS (SELECT name, key, numero, rep_key, id FROM c
                  UNION SELECT b.key, k.key, k.numero, k.rep_key, k.id FROM bearer b JOIN names n ON n.name = b.key
                  JOIN keyed k ON k.town = b.town),
        single AS (SELECT name, key, numero, rep_key FROM every GROUP BY ALL HAVING count(*) = 1)
        SELECT c.* FROM c JOIN single s ON s.name = c.name AND s.key = c.key AND s.numero = c.numero AND s.rep_key = c.rep_key""")


def prepare_from_tables(con, lay: str, foreign) -> None:
    """Everything after the reads: the rows of the layout in view sheet_row."""
    houses(con)
    check_houses(con)
    street_halves(con, lay)
    places(con, lay, foreign)
    aliased(con)
    con.execute(f"""CREATE VIEW sheet_row AS
        SELECT numero, rep, street AS nom_voie, key AS nom_voie_norm, CAST(postcode AS INTEGER) AS code_postal,
               postcode AS code_postal_display, d.code AS code_insee, k.town AS nom_commune,
               {NORM.format(col='k.town')} AS nom_commune_norm, d.seconds AS provincia_norm, lon, lat,
               CASE WHEN is_half THEN 'half' ELSE 'own' END AS row_kind
        FROM keyed k JOIN district d USING (town)
        UNION ALL
        SELECT numero, rep, street, key, CAST(postcode AS INTEGER), postcode, code, town, name, '', lon, lat, 'alias'
        FROM alias_row""")


def stats(con, lay: str) -> dict:
    one = lambda sql: int(con.execute(sql).fetchone()[0] or 0)  # noqa: E731
    kinds = dict(con.execute("SELECT row_kind, count(*) FROM sheet_row GROUP BY 1").fetchall())
    return {
        "country": "CH", "ch_layout": lay, "file_date": FILE_DATE,
        "archives_sha256": {archive: sha for archive, sha, _cols in ARCHIVES.values()},
        "rows_source": one("SELECT count(*) FROM adr"),
        "rows_real": one("SELECT count(*) FROM entrance"),
        "rows_planned": one("SELECT count(*) FROM adr WHERE ADR_STATUS = 'planned'"),
        "rows_outdated": one("SELECT count(*) FROM adr WHERE ADR_STATUS = 'outdated'"),
        "rows_official": one("SELECT count(*) FROM entrance WHERE official"),
        "rows_unnumbered": one("SELECT count(*) FROM entrance WHERE number_raw = ''"),
        "rows_number_of_another_form": one("SELECT count(*) FROM entrance WHERE number_raw <> '' AND numero IS NULL"),
        "unnumbered_on_numbered": one("""SELECT count(*) FROM entrance e WHERE numero IS NULL AND EXISTS
            (SELECT 1 FROM house h WHERE h.postcode = e.postcode AND h.town = e.town AND h.key = e.key)"""),
        "houses": one("SELECT count(*) FROM house"),
        "houses_main": one("SELECT count(*) FROM house WHERE NOT contains(rep, '.')"),
        "houses_dot": one("SELECT count(*) FROM house WHERE contains(rep, '.')"),
        "repeated_dropped": one("SELECT count(*) FROM entrance WHERE numero IS NOT NULL")
        - one("SELECT count(*) FROM house"),
        "places": one("SELECT count(*) FROM district"),
        "second_names": one("SELECT sum(len(string_split(seconds, '|'))) FROM district WHERE seconds <> ''"),
        "halves_skipped": one("SELECT count(*) FROM wanted_half") - one("SELECT count(*) FROM half"),
        "half_rows": kinds.get("half", 0),
        "alias_names": one("SELECT count(DISTINCT key) FROM alias"),
        "alias_rows": kinds.get("alias", 0),
        "rows_kept": sum(kinds.values()),
    }


def manifest() -> dict:
    """The provenance of the sheet (SEC_META). The credit names the source as the terms of swisstopo ask ("© swisstopo")
    and repeats the credit line of ATTRIBUTIONS; the terms were read on 2026-12-22: no CC licence is named there."""
    return {
        "country": "ch", "layer": "addresses", "license": "swisstopo OGD terms (attribution required)",
        "sources": "Official directory of building addresses (Amtliches Verzeichnis der Gebäudeadressen), swisstopo, "
                   f"file of {FILE_DATE} from data.geo.admin.ch; place reference: GeoNames (CC BY 4.0)",
        "source_release": FILE_DATE,
        "attribution": CREDIT + " Place reference (c) GeoNames (CC BY 4.0)",
        "metadata": {"file_date": FILE_DATE},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--source", type=Path, default=CODE / "data/ch_gebadr" / FILE_DATE)
    ap.add_argument("--work", type=Path, default=CODE / "data/ch_build")
    args = ap.parse_args(argv)
    lay = layout()
    data = CODE / "data"
    check_paid_workspace(data)
    check_source(args.source)
    args.work.mkdir(parents=True, exist_ok=True)
    con = connect_tuned(temp_directory=args.work, max_temp_directory_size_bytes=10 * 2**30)
    con.execute("SET memory_limit = '4GB'; LOAD spatial")
    load_source(con, args.source, args.work)
    prepare_from_tables(con, lay, read_place_names())
    con.execute(f"COPY (SELECT * EXCLUDE (row_kind) FROM sheet_row) TO '{data / 'ch_norm.parquet'}' "
                "(FORMAT parquet, COMPRESSION zstd)")
    result = stats(con, lay)
    body = json.dumps(result, ensure_ascii=False, indent=2)
    (data / "ch_stats.json").write_text(body, encoding="utf-8")
    (data / "ch_manifest.json").write_text(json.dumps(manifest(), ensure_ascii=False, indent=2), encoding="utf-8")
    print(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
