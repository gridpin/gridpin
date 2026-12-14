"""Portugal: the Overture rows of INE's Base Nacional de Moradas laid over the parishes of CAOP 2025, and the layouts of
the first sheet.

Overture 2026-11-18.0 carries Portugal in one dataset ("pt/countrywide", the INSPIRE address feed of INE via
OpenAddresses: 5 607 447 rows). Each row has the street as INE writes it (upper case, abbreviated type: "R", "AV", "TV"),
the number as written, the postal locality with a three-letter tail ("PARADELA BCL") and the CP7 postcode ("4750-123").
It carries no municipality and no parish. The parish comes from the point: CAOP 2025 of DGT (four GeoPackages, pinned by
sha256 here), point in polygon, the nearest parish within 200 m for a point on the coast.

The commune of the sheet is the postal locality without its tail ("Paradela"); the province of the key is
"pt<municipality code>" of the locality's main municipality and, split by "|", its second names: the main municipality,
every other municipality and parish (not a "União das freguesias") holding more than 5 % of its rows, and the island.
Same-named localities of different municipalities stay apart; a query naming the municipality or the parish finds the
locality.

Layouts (GRIDPIN_PT_LAYOUT, plan docs/state/pt-plan.md §5.1):
  a (default) -- the particles de / da / do / dos / das / d' leave the street key; the display keeps the most common
                 spelling with them; a street without one numbered house is one street row per (locality, CP7);
  b           -- as a, and a second row of each house under the key with its particles where they differ;
  k           -- control: the key as written (type expanded), the locality with its tail, no province, no street rows;
  n2          -- as a, and every unnumbered address of any street its own street row (a check of E3.1 only).
A street row is a row with the number "0" (the builder's lawful street record).
"""
import hashlib
import json
import os
import re
import unicodedata
import zipfile
from pathlib import Path

import pandas as pd

CODE = Path(__file__).resolve().parent.parent
CAOP_DIR = CODE / "data/pt_caop/2025"
CAOP_YEAR = "2025"
# sha256 of the CAOP 2025 GeoPackage archives (fetched 2026-12-07 from geo2.dgterritorio.gov.pt/caop/): the files are
# replaced upstream once a year, so the bytes are pinned here.
CAOP_SHA256 = {
    "CAOP_Continente_2025-gpkg.zip": "87cd67f4b1fbadf23d9324e6fb231ff05531e4db347af36ccc7c6cbabe3ecd1d",
    "CAOP_RAA_2025-gpkg.zip": "b0e3b4fe5544647eb4593e0222c6430fae7e50c97f953d8ceae10707c4df9dcf",
    "CAOP_RAM_2025-gpkg.zip": "ae568ca2006e91205601309ff46bc8ae0cc73236165f095f8aa99a5b9a17e5d6",
}
# (archive, GeoPackage inside, parish layer, EPSG of the layer)
CAOP_LAYERS = (
    ("CAOP_Continente_2025-gpkg.zip", "Continente_CAOP2025.gpkg", "cont_freguesias", 3763),
    ("CAOP_RAM_2025-gpkg.zip", "ArqMadeira_CAOP2025.gpkg", "ram_freguesias", 5016),
    ("CAOP_RAA_2025-gpkg.zip", "ArqAcores_GCentral_GOriental_CAOP2025.gpkg", "raa_cen_ori_freguesias", 5015),
    ("CAOP_RAA_2025-gpkg.zip", "ArqAcores_GOcidental_CAOP2025.gpkg", "raa_oci_freguesias", 5014),
)
# The INE metadata record of BNM on the national geoportal SNIG (read 2026-12-07; stamp 2025-01-08).
METADATA_ID = "1b772914"
DATA_YEAR = "2017"  # the feed's records are dated 2017-05-17; the OpenAddresses upload of 2026-02-23 brought no new rows
OA_JOB = 946702  # the OpenAddresses build of pt/countrywide behind the release (2026-10-30, Success)
LAYOUTS = ("a", "b", "k", "n2")

NEAR_PARISH_M = 200      # a coastal point outside every parish takes the nearest one within this distance
SAME_HOUSE_M = 50        # the points of one house key within this distance are one row
FAR_FROM_POSTCODE_M = 30_000
SECOND_NAME_SHARE = 0.05
TAIL_SHARE = 0.9         # a three-letter tail is stripped when one municipality holds this share of its rows
WIDE_STREET_M = 2_000

PARTICLES = frozenset({"DE", "DA", "DO", "DOS", "DAS"})
# The first word of the street: abbreviations with one expansion in the CTT list and three survey examples that agree
# (E0.3 table 8a; decision 3 of docs/state/pt-plan.md §5.2). EN, EM, ER, CM, IC, IP stay: people write "EN 125".
TYPE_EXPAND = {
    "R": "RUA", "AV": "AVENIDA", "TV": "TRAVESSA", "LG": "LARGO", "PC": "PRAÇA", "PCT": "PRACETA",
    "CC": "CALÇADA", "ESTR": "ESTRADA", "AL": "ALAMEDA", "BC": "BECO", "QTA": "QUINTA", "URB": "URBANIZAÇÃO",
    "BR": "BAIRRO", "CAM": "CAMINHO", "CSL": "CASAL", "LOTEAM": "LOTEAMENTO", "AZ": "AZINHAGA", "PTO": "PÁTIO",
    "VL": "VILA", "ESCNH": "ESCADINHAS", "ZN": "ZONA", "ROT": "ROTUNDA", "ESC": "ESCADAS", "PQ": "PARQUE",
}
# Titles keep the source's form (the rules expand them at query time), except these: one reading each (decision 4).
# "S" stays: its second reading "Santa" holds about 7 % of the rows, over the 2 % bar.
TITLE_EXPAND = {"STO": "SANTO", "STA": "SANTA"}
MONTHS = ("JANEIRO", "FEVEREIRO", "MARÇO", "MARCO", "ABRIL", "MAIO", "JUNHO", "JULHO", "AGOSTO", "SETEMBRO",
          "OUTUBRO", "NOVEMBRO", "DEZEMBRO")
ORDINAL = re.compile(r"^([0-9]{1,2})\.?[ºª°]$")
# Words that make the number a door, a lot or a box rather than a house number (survey 13; decision 9).
DOOR_WORDS = ("LT|LOTE|BL|BLOCO|ED|EDF|EDIF|CASA|ENT|ENTRADA|VV|TR|CCI|CX|CP|ANEXO|PORTA|LJ|LOJA|ARM|FRAC|APT|AP")
LOWER_WORDS = frozenset({"de", "da", "do", "dos", "das", "e", "à"})
KEEP_UPPER = frozenset({"EN", "EM", "ER", "CM", "IC", "IP", "II", "III", "IV", "VI", "VII", "VIII", "IX", "XI", "XII"})


def layout() -> str:
    value = os.environ.get("GRIDPIN_PT_LAYOUT", "a").strip().lower()
    if value not in LAYOUTS:
        raise SystemExit(f"STOP: GRIDPIN_PT_LAYOUT={value!r}; expected one of {LAYOUTS}")
    return value


def check_caop(caop_dir: Path = CAOP_DIR) -> None:
    """The CAOP archives are the ones the sheet names: same bytes."""
    for name, expected in CAOP_SHA256.items():
        archive = caop_dir / name
        if not archive.is_file():
            raise SystemExit(f"STOP: {archive} missing; fetch it from geo2.dgterritorio.gov.pt/caop/")
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        if digest != expected:
            raise SystemExit(f"STOP: {archive} sha256 {digest} is not the pinned {expected}")


# --- names -------------------------------------------------------------------------------------------------------

def _upper(text: str) -> str:
    return " ".join((text or "").upper().replace("’", "'").split())


def street_tokens(raw: str) -> list[str]:
    """The street as tokens with the type, two titles and the date written out: "R 25 ABRIL" -> RUA 25 DE ABRIL."""
    tokens = _upper(raw).split()
    if not tokens:
        return []
    if tokens[0] in TYPE_EXPAND and len(tokens) > 1:
        tokens[0] = TYPE_EXPAND[tokens[0]]
    out: list[str] = []
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t == "NSA" and i + 1 < len(tokens) and tokens[i + 1] == "SRA":
            out += ["NOSSA", "SENHORA"]
            i += 2
            continue
        if i > 0 and t in TITLE_EXPAND:
            t = TITLE_EXPAND[t]
        m = ORDINAL.match(t)
        if m and i + 1 < len(tokens) and tokens[i + 1] in ("DE",) + MONTHS:
            t = m.group(1)
        if t == "PRIMEIRO" and i + 2 < len(tokens) and tokens[i + 1] == "DE" and tokens[i + 2] in MONTHS:
            t = "1"
        out.append(t)
        # "25 ABRIL" -> "25 DE ABRIL": the date's particle is written (decision 5)
        if t.isdigit() and len(t) <= 2 and i + 1 < len(tokens) and tokens[i + 1] in MONTHS:
            out.append("DE")
        i += 1
    return out


def _is_particle(token: str) -> bool:
    return token in PARTICLES or (token.startswith("D'") and len(token) > 2)


def key_without_particles(tokens: list[str]) -> list[str]:
    """Layout a: the particles leave the key when neither first nor last; the date's "DE" stays (decision 6)."""
    kept = []
    for i, t in enumerate(tokens):
        inner = 0 < i < len(tokens) - 1
        date_de = t == "DE" and i > 0 and tokens[i - 1].isdigit() and i + 1 < len(tokens) and tokens[i + 1] in MONTHS
        if inner and not date_de and _is_particle(t):
            if t.startswith("D'"):
                kept.append(t[2:])
            continue
        kept.append(t)
    return kept


def display_case(tokens: list[str]) -> str:
    """Words with a capital, particles in lower case: "Rua das Flores", "Avenida 25 de Abril", "EN 125"."""
    out = []
    for i, t in enumerate(tokens):
        low = t.lower()
        if t in KEEP_UPPER or any(ch.isdigit() for ch in t):
            out.append(t)
        elif 0 < i < len(tokens) - 1 and low in LOWER_WORDS:
            out.append(low)
        elif low.startswith("d'") and len(low) > 2:
            out.append("d'" + low[2:3].upper() + low[3:])
        else:
            out.append(low[:1].upper() + low[1:])
    return " ".join(out)


def street_forms(raw: str) -> tuple[str, str, str]:
    """(display, key of layouts a/b, key with particles) of one street as INE writes it."""
    tokens = street_tokens(raw)
    return display_case(tokens), " ".join(key_without_particles(tokens)), " ".join(tokens)


def name_case(name: str) -> str:
    return display_case(_upper(name).split())


def strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


# --- numbers -----------------------------------------------------------------------------------------------------

def parse_number(raw: str | None) -> tuple[str, int | None, str, int | None]:
    """(kind, number, letter, second number). kind: "house", "none" (no number, a door, a lot or a box). A number is the
    leading digits, so "LT 4", "CCI 3", "S/N" are "none" by that alone."""
    s = _upper(raw or "")
    if not s:
        return "none", None, "", None
    m = re.match(r"^(?:N|Nº|N\.º|NO)\s*([0-9]+.*)$", s)
    if m:
        s = m.group(1)
    m = re.match(r"^([0-9]+)\s*[-\s]\s*([0-9]+)$", s)
    if m:
        return "house", int(m.group(1)), "", int(m.group(2))
    m = re.match(r"^([0-9]+)(?:\s?([A-Z]))?(?![A-Z])", s)
    if not m:
        return "none", None, "", None
    return "house", int(m.group(1)), (m.group(2) or "").lower(), None


# --- tables ------------------------------------------------------------------------------------------------------

def prepare(con, s3: str, datasets, work: Path, caop_dir: Path = CAOP_DIR) -> None:
    """Tables pt_ov (the Overture rows), pt_parish (CAOP without the shapes), pt_adm (row -> parish), then the rows."""
    ds_list = ", ".join(f"'{d}'" for d in datasets)
    con.execute(f"""CREATE TABLE pt_ov AS
            SELECT id, sources[1].record_id AS rid, address_levels[1].value AS loc, street, number, unit, postcode,
                   st_x(geometry) AS lon, st_y(geometry) AS lat
            FROM read_parquet('{s3}')
            WHERE country = 'PT' AND sources[1].dataset IN ({ds_list})""")
    load_caop(con, work, caop_dir)
    overlay(con)
    prepare_from_tables(con)


def load_caop(con, work: Path, caop_dir: Path = CAOP_DIR) -> None:
    """Table pt_freg: the 3 259 parishes of CAOP with their shapes in WGS84 (the layers carry their own systems)."""
    unpacked = work / "caop"
    unpacked.mkdir(parents=True, exist_ok=True)
    parts = []
    for archive, gpkg, layer, epsg in CAOP_LAYERS:
        target = unpacked / gpkg
        if not target.is_file():
            with zipfile.ZipFile(caop_dir / archive) as z:
                z.extract(gpkg, unpacked)
        parts.append(f"""SELECT dtmnfr, freguesia, municipio, distrito_ilha,
            ST_Transform(geom, 'EPSG:{epsg}', 'EPSG:4326', always_xy := true) AS g
            FROM st_read('{target}', layer='{layer}')""")
    con.execute("CREATE TABLE pt_freg AS " + " UNION ALL ".join(parts))
    con.execute("CREATE TABLE pt_parish AS SELECT dtmnfr, freguesia, municipio, distrito_ilha FROM pt_freg")


def overlay(con) -> None:
    """Table pt_adm (id, dtmnfr, how): the parish of each row's point."""
    con.execute("CREATE TABLE pt_pts AS SELECT DISTINCT lon, lat FROM pt_ov")
    con.execute("""CREATE TABLE pt_in AS SELECT p.lon, p.lat, min(f.dtmnfr) AS dtmnfr
        FROM pt_pts p JOIN pt_freg f ON ST_Contains(f.g, ST_Point(p.lon, p.lat)) GROUP BY 1, 2""")
    con.execute("CREATE TABLE pt_out AS SELECT * FROM pt_pts ANTI JOIN pt_in USING (lon, lat)")
    con.execute("""CREATE TABLE pt_near AS SELECT lon, lat, arg_min(dtmnfr, m) AS dtmnfr, min(m) AS m FROM (
        SELECT o.lon, o.lat, f.dtmnfr, ST_Distance_Sphere(ST_Point(o.lon, o.lat),
               ST_EndPoint(ST_ShortestLine(ST_Point(o.lon, o.lat), f.g))) AS m
        FROM pt_out o JOIN pt_freg f
          ON ST_Intersects(f.g, ST_MakeEnvelope(o.lon - 0.003, o.lat - 0.003, o.lon + 0.003, o.lat + 0.003)))
        GROUP BY 1, 2""")
    con.execute(f"""CREATE TABLE pt_adm AS SELECT o.id,
            coalesce(i.dtmnfr, CASE WHEN n.m <= {NEAR_PARISH_M} THEN n.dtmnfr END) AS dtmnfr,
            CASE WHEN i.dtmnfr IS NOT NULL THEN 'inside' WHEN n.m <= {NEAR_PARISH_M} THEN 'near' ELSE 'none' END AS how
        FROM pt_ov o LEFT JOIN pt_in i USING (lon, lat) LEFT JOIN pt_near n USING (lon, lat)""")
    con.execute("DROP TABLE pt_pts; DROP TABLE pt_in; DROP TABLE pt_out; DROP TABLE pt_near; DROP TABLE pt_freg")


def _register(con, name: str, frame: pd.DataFrame) -> None:
    con.register(f"{name}_df", frame)
    con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM {name}_df")
    con.unregister(f"{name}_df")


def _dist(a: str, b: str) -> str:
    """Metres between two points (equirectangular; enough for 50 m and 30 km)."""
    return (f"(6371000 * sqrt(power(radians({a}.lat - {b}.lat), 2) + "
            f"power(radians({a}.lon - {b}.lon) * cos(radians({a}.lat)), 2)))")


def _localities(con) -> None:
    """pt_loc (loc -> commune display, main municipality, province), from the rows that reached a parish."""
    # The locality of a row without one: the most common locality of its CP7, else its municipality (decision 7).
    con.execute("""CREATE TABLE pt_cp7loc AS SELECT postcode, arg_max(loc, (n, loc)) AS loc FROM (
        SELECT postcode, loc, count(*) n FROM pt_ov WHERE coalesce(loc, '') <> '' GROUP BY 1, 2) GROUP BY 1""")
    con.execute("""CREATE TABLE pt_r AS SELECT o.*, a.dtmnfr, left(a.dtmnfr, 4) AS mun, p.freguesia, p.municipio,
            p.distrito_ilha,
            CASE WHEN coalesce(o.loc, '') <> '' THEN o.loc
                 ELSE coalesce(c.loc, upper(p.municipio)) END AS locality,
            coalesce(o.loc, '') = '' AS loc_filled
        FROM pt_ov o LEFT JOIN pt_adm a USING (id) LEFT JOIN pt_parish p USING (dtmnfr)
        LEFT JOIN pt_cp7loc c USING (postcode)""")
    con.execute("""CREATE TABLE pt_lm AS SELECT locality, mun, any_value(municipio) AS municipio, count(*) n
        FROM pt_r WHERE mun IS NOT NULL GROUP BY 1, 2""")
    con.execute("""CREATE TABLE pt_lmain AS SELECT locality, arg_max(mun, (n, mun)) AS main, arg_max(municipio, (n, mun)) AS main_name,
        sum(n) AS total FROM pt_lm GROUP BY 1""")
    # Tails: a final three-letter word whose rows lie in one municipality at TAIL_SHARE; stripped only when no particle
    # stands before it ("FIGUEIRA DA FOZ" keeps its last word).
    con.execute(f"""CREATE TABLE pt_tail AS SELECT suf FROM (
        SELECT regexp_extract(locality, ' ([A-Z]{{3}})$', 1) AS suf, mun, count(*) n FROM pt_r
        WHERE mun IS NOT NULL AND regexp_matches(locality, ' [A-Z]{{3}}$')
        GROUP BY 1, 2) GROUP BY suf HAVING max(n) >= {TAIL_SHARE} * sum(n)""")
    con.execute("""CREATE TABLE pt_loc0 AS SELECT l.locality, l.main, l.main_name,
            CASE WHEN t.suf IS NOT NULL AND NOT regexp_matches(l.locality, ' (DE|DA|DO|DOS|DAS) [A-Z]{3}$')
                 THEN regexp_replace(l.locality, ' [A-Z]{3}$', '') ELSE l.locality END AS base
        FROM pt_lmain l LEFT JOIN pt_tail t ON t.suf = regexp_extract(l.locality, ' ([A-Z]{3})$', 1)""")
    # Second names: municipalities and parishes (not unions) with more than 5 % of the locality's rows, the island of
    # the main municipality.
    con.execute(f"""CREATE TABLE pt_second AS
        SELECT locality, municipio AS name FROM pt_lm l JOIN pt_lmain m USING (locality)
            WHERE l.mun = m.main OR l.n > {SECOND_NAME_SHARE} * m.total
        UNION
        SELECT r.locality, r.freguesia FROM pt_r r JOIN pt_lmain m USING (locality)
            WHERE r.freguesia IS NOT NULL AND NOT starts_with(lower(r.freguesia), 'união das freguesias')
            GROUP BY r.locality, r.freguesia, m.total HAVING count(*) > {SECOND_NAME_SHARE} * m.total
        UNION
        SELECT DISTINCT r.locality, regexp_replace(r.distrito_ilha, '^Ilha (de |da |do |das |dos )?', '')
            FROM pt_r r JOIN pt_lmain m ON m.locality = r.locality AND r.mun = m.main
            WHERE starts_with(coalesce(r.distrito_ilha, ''), 'Ilha ')""")
    rows = con.execute("SELECT locality, main, base FROM pt_loc0").fetchall()
    seconds: dict[str, list[str]] = {}
    for locality, name in con.execute("SELECT locality, name FROM pt_second").fetchall():
        if name:  # "Ponta Delgada (São José)" -> "Ponta Delgada São José": no bracket, no stray space in the key
            seconds.setdefault(locality, []).append(" ".join(name.replace("(", " ").replace(")", " ").split()))
    lay = layout()
    frame = []
    for locality, main, base in rows:
        display = name_case(base) if lay != "k" else name_case(locality)
        own = strip_accents(display).lower()
        names = sorted({n for n in seconds.get(locality, []) if n and not n.strip().isdigit()
                        and strip_accents(n).lower() != own})
        province = "" if lay == "k" else "pt" + main + "".join("|" + n for n in names)
        frame.append((locality, display, province))
    _register(con, "pt_loc", pd.DataFrame(frame, columns=["locality", "nom_commune", "provincia"]))


def _street_table(con) -> None:
    streets = [r[0] for r in con.execute("SELECT DISTINCT street FROM pt_ov WHERE coalesce(street, '') <> ''").fetchall()]
    frame = [(s, *street_forms(s)) for s in streets]
    _register(con, "pt_street", pd.DataFrame(frame, columns=["street", "display", "key_a", "key_p"]))
    numbers = [r[0] for r in con.execute("SELECT DISTINCT number FROM pt_ov WHERE number IS NOT NULL").fetchall()]
    nframe = [(n, *parse_number(n)) for n in numbers]
    _register(con, "pt_number", pd.DataFrame(nframe, columns=["number", "kind", "num", "letter", "num2"]).astype(
        {"num": "Int64", "num2": "Int64"}))


def prepare_from_tables(con) -> None:
    """Everything after the reads (pt_ov, pt_parish, pt_adm): localities, streets, numbers, the rows of the layout."""
    lay = layout()
    _localities(con)
    _street_table(con)
    key = "s.key_p" if lay == "k" else "s.key_a"
    # A point farther than 30 km from the middle of its CP4 stays out (decision 14).
    con.execute("""CREATE TABLE pt_cp4 AS SELECT left(postcode, 4) AS cp4, median(lon) AS lon, median(lat) AS lat
        FROM pt_ov GROUP BY 1""")
    con.execute(f"""CREATE TABLE pt_raw AS
        SELECT r.id, r.postcode, r.lon, r.lat, r.loc_filled, l.nom_commune, l.provincia, r.locality,
               s.display, {key} AS voie_key, s.key_p, n.kind, n.num, n.letter, n.num2,
               CASE WHEN coalesce(r.street, '') = '' THEN 'no_street'
                    WHEN {_dist('r', 'c')} > {FAR_FROM_POSTCODE_M} THEN 'far_from_postcode'
                    WHEN l.locality IS NULL THEN 'no_locality'
                    ELSE NULL END AS drop_reason
        FROM pt_r r LEFT JOIN pt_loc l USING (locality) LEFT JOIN pt_street s USING (street)
        LEFT JOIN pt_number n USING (number) LEFT JOIN pt_cp4 c ON c.cp4 = left(r.postcode, 4)""")
    con.execute("""CREATE TABLE pt_k AS SELECT * EXCLUDE (kind), coalesce(kind, 'none') AS kind FROM pt_raw
        WHERE drop_reason IS NULL AND voie_key <> ''""")
    # Houses: one row per (locality, CP7, key, number, letter) at the point of the majority; a point farther than 50 m
    # from it is a row of its own (same_key_points).
    con.execute("""CREATE TABLE pt_hp AS SELECT locality, postcode, voie_key, num, letter, lon, lat,
            count(*) AS n, min(id) AS id, min(key_p) AS key_p
        FROM pt_k WHERE kind = 'house' GROUP BY ALL""")
    con.execute("""CREATE TABLE pt_hmaj AS SELECT locality, postcode, voie_key, num, letter,
            arg_max({'lon': lon, 'lat': lat}, (n, id)) AS pt FROM pt_hp GROUP BY ALL""")
    con.execute("CREATE TABLE pt_hmaj2 AS SELECT * EXCLUDE (pt), pt.lon AS lon, pt.lat AS lat FROM pt_hmaj")
    con.execute(f"""CREATE TABLE pt_houses AS
        SELECT p.* FROM pt_hp p JOIN pt_hmaj2 m USING (locality, postcode, voie_key, num, letter)
        WHERE (p.lon = m.lon AND p.lat = m.lat) OR {_dist('p', 'm')} > {SAME_HOUSE_M}""")
    # The second number of "9 9" / "9-9": its own row when the street has no house of that number (decision 2).
    con.execute("""CREATE TABLE pt_second_no AS
        SELECT k.locality, k.postcode, k.voie_key, k.num2 AS num, '' AS letter, k.lon, k.lat, 1 AS n,
               min(k.id) || ':2' AS id
        FROM pt_k k WHERE k.kind = 'house' AND k.num2 IS NOT NULL
          AND NOT EXISTS (SELECT 1 FROM pt_k h WHERE h.locality = k.locality AND h.voie_key = k.voie_key
                          AND h.kind = 'house' AND h.num = k.num2)
        GROUP BY k.locality, k.postcode, k.voie_key, k.num2, k.lon, k.lat""")
    # The display of a street: the most common spelling of its (locality, key) group, the longer one on a tie.
    con.execute("""CREATE TABLE pt_disp AS SELECT locality, voie_key, arg_max(display, (n, len(display), display)) AS display
        FROM (SELECT locality, voie_key, display, count(*) n FROM pt_k GROUP BY ALL) GROUP BY 1, 2""")
    con.execute("CREATE TABLE pt_numbered AS SELECT DISTINCT locality, voie_key FROM pt_k WHERE kind = 'house'")
    if lay == "k":
        street_rows = "SELECT NULL::VARCHAR id, NULL::VARCHAR locality, NULL::VARCHAR postcode, NULL::VARCHAR voie_key, " \
                      "NULL::DOUBLE lon, NULL::DOUBLE lat WHERE FALSE"
    else:
        # One street row per (locality, CP7, key) of a street without one numbered house, at the point nearest to
        # the middle of the group (decision 10).
        streetless = ("SELECT k.* FROM pt_k k WHERE k.kind = 'none' AND NOT EXISTS (SELECT 1 FROM pt_numbered h "
                      "WHERE h.locality = k.locality AND h.voie_key = k.voie_key)")
        if lay == "n2":
            streetless = "SELECT * FROM pt_k WHERE kind = 'none'"
            group = "locality, postcode, voie_key, lon, lat"
        else:
            group = "locality, postcode, voie_key"
        street_rows = f"""WITH g AS ({streetless}),
            mid AS (SELECT {group}, avg(lon) AS mlon, avg(lat) AS mlat FROM g GROUP BY ALL)
            SELECT g.locality, g.postcode, g.voie_key,
                   arg_min({{'id': g.id, 'lon': g.lon, 'lat': g.lat}},
                           (power(g.lon - mid.mlon, 2) + power(g.lat - mid.mlat, 2), g.id)) AS pt
            FROM g JOIN mid USING ({group}) GROUP BY {", ".join("g." + c.strip() for c in group.split(","))}"""
    if lay != "k":
        street_rows = f"SELECT pt.id AS id, locality, postcode, voie_key, pt.lon AS lon, pt.lat AS lat FROM ({street_rows})"
    con.execute("CREATE TABLE pt_streets AS " + street_rows)
    second_key = ""
    if lay == "b":
        # A second row of each house under the key with its particles, where that key differs (layout b).
        second_key = """UNION ALL
        SELECT h.id || ':p', d.display, h.key_p, CAST(h.num AS VARCHAR) || h.letter, h.postcode, l.nom_commune,
               l.provincia, h.lon, h.lat, 3 FROM pt_houses h JOIN pt_disp d USING (locality, voie_key)
               JOIN pt_loc l USING (locality) WHERE h.key_p <> h.voie_key"""
    # alt: 0 house, 1 second number, 2 street row, 3 key with particles
    con.execute(f"""CREATE TABLE pt_rows AS
        SELECT h.id, d.display AS nom_voie, h.voie_key, CAST(h.num AS VARCHAR) || h.letter AS number_raw,
               h.postcode AS postcode_raw, l.nom_commune, l.provincia, h.lon, h.lat, 0 AS alt
        FROM pt_houses h JOIN pt_disp d USING (locality, voie_key) JOIN pt_loc l USING (locality)
        UNION ALL
        SELECT h.id, d.display, h.voie_key, CAST(h.num AS VARCHAR), h.postcode, l.nom_commune, l.provincia, h.lon,
               h.lat, 1 FROM pt_second_no h JOIN pt_disp d USING (locality, voie_key) JOIN pt_loc l USING (locality)
        UNION ALL
        SELECT s.id || ':s', d.display, s.voie_key, '0', s.postcode, l.nom_commune, l.provincia, s.lon, s.lat, 2
        FROM pt_streets s JOIN pt_disp d USING (locality, voie_key) JOIN pt_loc l USING (locality)
        {second_key}""")


def select_sql() -> str:
    return """
        SELECT id, nom_voie, voie_key, number_raw, postcode_raw, nom_commune, provincia, lon, lat
        FROM pt_rows"""


def stats(con) -> dict:
    """The counts of pt_stats.json: rows kept, rows of each form, rows left out by the rules."""
    reasons = dict(con.execute("SELECT coalesce(drop_reason, 'kept'), count(*) FROM pt_raw GROUP BY 1").fetchall())
    alt = dict(con.execute("SELECT alt, count(*) FROM pt_rows GROUP BY 1").fetchall())
    one = lambda sql: int(con.execute(sql).fetchone()[0] or 0)  # noqa: E731
    lay = layout()
    unnumbered = one("SELECT count(*) FROM pt_k WHERE kind = 'none'")
    on_numbered = one("""SELECT count(*) FROM pt_k k WHERE kind = 'none' AND EXISTS (SELECT 1 FROM pt_numbered h
        WHERE h.locality = k.locality AND h.voie_key = k.voie_key)""")
    return {
        "pt_layout": lay,
        "pt_caop_year": CAOP_YEAR,
        "pt_caop_sha256": CAOP_SHA256,
        "pt_metadata_id": METADATA_ID,
        "rows_overture": sum(reasons.values()),
        "rows_no_street": reasons.get("no_street", 0),
        "far_from_postcode": reasons.get("far_from_postcode", 0),
        "rows_no_locality": reasons.get("no_locality", 0),
        "addresses": reasons.get("kept", 0),
        "parish_by_method": dict(con.execute("SELECT how, count(*) FROM pt_adm GROUP BY 1").fetchall()),
        "locality_from_postcode": one("SELECT count(*) FROM pt_r WHERE loc_filled"),
        "localities": one("SELECT count(*) FROM pt_loc"),
        "tails": one("SELECT count(*) FROM pt_tail"),
        "union_parishes": one("""SELECT count(DISTINCT freguesia) FROM pt_parish
            WHERE starts_with(lower(freguesia), 'união das freguesias')"""),
        "rows_house": alt.get(0, 0),
        "rows_second_number": alt.get(1, 0),
        "rows_street": alt.get(2, 0),
        "rows_particle_key": alt.get(3, 0),
        "same_key_points": one("""SELECT count(*) - count(DISTINCT (locality, postcode, voie_key, num, letter))
            FROM pt_houses"""),
        "number_pairs": one("SELECT count(*) FROM pt_k WHERE num2 IS NOT NULL"),
        "unnumbered": unnumbered,
        "unnumbered_dropped": on_numbered if lay != "n2" else 0,
        "door_word_rows": one("SELECT count(*) FROM pt_k k JOIN pt_ov o USING (id) "
                              f"WHERE k.kind = 'none' AND regexp_matches(upper(o.number), '^({DOOR_WORDS})\\b')"),
        "type_as_written": one("""SELECT count(*) FROM pt_k k JOIN pt_ov o USING (id)
            WHERE split_part(upper(o.street), ' ', 1) NOT IN (SELECT unnest(?))""".replace(
            "?", "[" + ", ".join(f"'{t}'" for t in [*TYPE_EXPAND, *TYPE_EXPAND.values()]) + "]")),
        "wide_street_rows": one(f"""SELECT count(*) FROM (SELECT locality, postcode, voie_key FROM pt_k
            WHERE kind = 'none' GROUP BY ALL HAVING greatest((max(lat) - min(lat)) * 111000,
            (max(lon) - min(lon)) * 85000) > {WIDE_STREET_M})""") if lay != "k" else 0,
    }


def manifest_note() -> str:
    return json.dumps({"caop_year": CAOP_YEAR, "caop_sha256": CAOP_SHA256, "metadata_id": METADATA_ID,
                       "data_year": DATA_YEAR, "oa_job": OA_JOB}, sort_keys=True)
