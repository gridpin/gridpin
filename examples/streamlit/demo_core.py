"""The logic of the live demo, kept apart from Streamlit so tests run it without a browser.

What is here: the example of every country, the rows of the answer table, a session that keeps at most a few country
sheets open (the server of Streamlit Community Cloud has 2.7 GB of memory, the United States sheet alone takes 1.5 GB of
it), the CSV of a list of addresses returned as the same file with columns added, the link of a query, and the
address density of a sheet around a point.
"""

from __future__ import annotations

import csv
import io
import math
import re
import threading
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from gridpin_mcp import sheets, tools

EXAMPLES: Dict[str, str] = {
    "us": "1600 Pennsylvania Avenue NW, Washington, DC 20500",
    "ca": "1001 Rue Sherbrooke Ouest, Montréal, QC H3A 1G5",
    "au": "1 Martin Place, Sydney NSW 2000",
    "mx": "Av. Paseo de la Reforma 222, Juárez, Cuauhtémoc, 06600 Ciudad de México",
    "rs": "Knez Mihailova 5, Beograd",
    "nl": "Damrak 1, Amsterdam",
    "es": "Calle de Alcalá 50, Madrid",
    "de": "Römerberg 23, Frankfurt am Main",
    "fr": "8 Boulevard du Port, Amiens",
    "it": "Via del Corso 300, Roma",
    "br": "Avenida Paulista 1578, São Paulo",
    "pl": "Rynek Główny 1, Kraków",
    "nz": "1 Lambton Quay, Wellington",
    "be": "Rue Neuve 1, 1000 Bruxelles",
    "cz": "Václavské náměstí 1, 110 00 Praha",
    "pt": "Rua Augusta 100, 1100-048 Lisboa",
}
# A point for the reverse mode: where each example address resolves.
POINTS: Dict[str, Tuple[float, float]] = {
    "us": (38.8977, -77.0365),
    "ca": (45.5025, -73.5764),
    "au": (-33.8678, 151.2077),
    "mx": (19.4290, -99.1622),
    "rs": (44.8155, 20.4594), "nl": (52.3771, 4.8980), "es": (40.4194, -3.6916), "de": (50.1107, 8.6819),
    "fr": (49.8974, 2.2901), "it": (41.9056, 12.4785), "br": (-23.5620, -46.6557),
    "pl": (50.0614, 19.9365), "nz": (-41.2784, 174.7795), "be": (50.8506, 4.354), "cz": (50.0842, 14.424), "pt": (38.7102, -9.1374),
}
DEFAULT_COUNTRY = "rs"
COLUMNS = ["precision", "street", "housenumber", "commune", "postcode", "lat", "lon", "distance_m"]

# How sure an answer is, in words a visitor reads, and the colour of its pin. A weak answer is drawn hollow.
PRECISION_WORDS: Dict[str, str] = {
    "house": "the house itself",
    "approximate": "the house itself",
    "interp": "between the neighbouring houses",
    "near": "the nearest house of the street (the number asked is not in the file)",
    "intersection": "the crossing of two streets",
    "street": "the street, not a house",
    "city": "the town, not a street",
}
# One verdict for an answer, the same three words everywhere (the card, the pins, the counts of a list): found, check,
# not found. "Check" is every answer a person should look at before trusting it.
VERDICT_WORDS: Dict[str, str] = {"found": "Found", "check": "Check", "none": "Not found"}
EXACT = ("house", "approximate", "interp")
# Where the number stands before the street, and where the town stands before the postal code.
NUMBER_FIRST = frozenset({"us", "ca", "au", "nz", "fr"})
TOWN_FIRST = frozenset({"us", "ca", "au", "nz"})


def verdict(hit: Optional[dict]) -> str:
    if hit is None:
        return "none"
    if hit.get("weak") or "ambiguous_far" in (hit.get("flags") or ()):
        return "check"
    return "found" if hit.get("precision") in EXACT else "check"


def check_reason(hit: dict) -> str:
    """Why an answer needs a look, in words; empty for a found one."""
    if verdict(hit) != "check":
        return ""
    if hit.get("weak"):
        return "a weak answer: the engine does not stand behind it"
    if "ambiguous_far" in (hit.get("flags") or ()):
        return "streets of this name lie far apart: add the town"
    return {
        "near": "the number asked is not in the file: this is the nearest house of the street",
        "intersection": "a crossing of two streets, not a house",
        "street": "only the street was found, not the house",
        "city": "only the town was found",
    }.get(hit.get("precision", ""), "not an exact house")


POINT_METHOD_WORDS: Dict[str, str] = {
    "registry_point": "the point of this house in the address register",
    "range_interpolated": "a point on the street's range of numbers",
    "between_neighbours": "placed between the known numbers around it",
    "nearest_house": "the point of a neighbouring number",
    "crossing_of_streets": "the middle of the closest houses of the two streets",
    "street_centre": "the middle of the street",
    "place_table": "the point of the place in the sheet's table of places",
    "commune_centre": "the centre of the town",
    "postcode_centre": "the centre of the postcode",
    "postcode_layer": "the point of the postcode layer",
    "place_layer": "the point of the place layer",
    "own_place": "a place of your own list",
}

# Memory of the server: open sheets are memory-mapped files, and the pages read count against the app. Two sheets at
# most, and never two of the big ones (over BIG_SHEET bytes: the United States is 1.45 GB).
MAX_OPEN = 2
BIG_SHEET = 600_000_000

MAX_ROWS = tools.MAX_BATCH
# The answer columns, the same names in the same order as `gridpin batch` (GP_COLUMNS in gridpin/src/tabular.rs),
# then two columns for a person that the page, the desktop program and this demo add alike (agreed with the chat of
# the desktop program, 11.12.2026): the verdict and why to check.
GP_COLUMNS = ["gp_lat", "gp_lon", "gp_precision", "gp_confidence", "gp_weak", "gp_street", "gp_housenumber",
              "gp_postcode", "gp_commune", "gp_region", "gp_match_level", "gp_match_status"]
ADDED = GP_COLUMNS + ["gp_verdict", "gp_reason"]


def country_label(code: str) -> str:
    sheet = sheets.SHEETS[code]
    return f"{sheet.name} ({sheet.size / 1e6:,.0f} MB)"


class DemoSession(tools.Session):
    """A `tools.Session` that closes the sheet used longest ago when a new one would pass the memory of the server."""

    def __init__(self, open_sheet: Optional[Callable[[str], object]] = None, sizes: Optional[Dict[str, int]] = None):
        super().__init__(open_sheet=open_sheet or sheets.download)
        self._sizes = sizes if sizes is not None else {c: s.size for c, s in sheets.SHEETS.items()}
        self._lock = threading.Lock()

    def open_codes(self) -> List[str]:
        return list(self._geocoders)

    def geocoder(self, country: str):
        try:
            code = sheets.resolve(country).code
        except sheets.SheetError as exc:
            raise tools.ToolError(str(exc)) from exc
        with self._lock:
            if code in self._geocoders:
                self._geocoders[code] = self._geocoders.pop(code)  # the most recent last
            else:
                big = self._sizes.get(code, 0) > BIG_SHEET
                for old in list(self._geocoders):
                    if len(self._geocoders) < MAX_OPEN and not (big and self._sizes.get(old, 0) > BIG_SHEET):
                        continue
                    del self._geocoders[old]
            return super().geocoder(code)


def rows(hits: List[dict]) -> List[dict]:
    """Engine hits -> flat table rows, rounded coordinates, missing fields as empty strings."""
    out = []
    for hit in hits:
        row = {name: hit.get(name, "") for name in COLUMNS}
        row["lat"], row["lon"] = round(hit["lat"], 6), round(hit["lon"], 6)
        if "distance_m" in hit:
            row["distance_m"] = round(hit["distance_m"], 1)
        out.append(row)
    return out


def geocode(session: tools.Session, query: str, country: str, k: int) -> List[dict]:
    return rows(session.geocode(query, country, k)["results"])


def reverse(session: tools.Session, lat: float, lon: float, country: str, k: int) -> List[dict]:
    return rows(session.reverse(lat, lon, country, k)["results"])


@dataclass
class Answer:
    """One looked-up answer, as the panel shows it: the hits and, for an unclear place, the places to choose from."""

    hits: List[dict]
    clarify: List[str] = field(default_factory=list)
    reason: str = ""


def look_up(session: tools.Session, query: str, country: str, k: int) -> Answer:
    out = session.geocode(query, country, k, extras="method")
    options = []
    for option in (out.get("clarify") or {}).get("options", []):
        name = option.get("label") or ", ".join(str(option[f]) for f in ("commune", "region") if option.get(f))
        if name and name not in options:
            options.append(name)
    return Answer(hits=out["results"], clarify=options, reason=str(out.get("reason") or ""))


def address_line(hit: dict, country: str = "") -> str:
    """The address the way the country writes it: «100 Main Street, Annapolis 21401», «Kneza Mihaila 5, 11000 Beograd»."""
    street = [hit.get("street", ""), hit.get("housenumber", "")]
    place = [hit.get("postcode", ""), hit.get("commune", "")]
    if country in NUMBER_FIRST:
        street.reverse()
    if country in TOWN_FIRST:
        place.reverse()
    return ", ".join(p for p in (" ".join(x for x in street if x), " ".join(x for x in place if x)) if p) or "—"


def describe(hit: dict, country: str = "") -> Dict[str, str]:
    """The words of the answer card: the address, the verdict, what the point is, how it was set, how sure."""
    method = (hit.get("extras") or {}).get("point_method", "")
    precision = hit.get("precision", "")
    return {
        "address": address_line(hit, country),
        "precision": precision,
        "verdict": verdict(hit),
        "reason": check_reason(hit),
        "what": PRECISION_WORDS.get(precision, precision),
        "how": POINT_METHOD_WORDS.get(method, ""),
        "confidence": f"{float(hit.get('confidence', 0)):.2f}",
        "weak": "yes" if hit.get("weak") else "no",
        "coords": f"{hit['lat']:.6f}, {hit['lon']:.6f}",
    }


def parse_point(text: str) -> Optional[Tuple[float, float]]:
    """«44.823179, 20.463818» as people paste it from a map: two numbers, latitude first; a decimal comma is read
    too. Anything else, or a point off the globe, is None."""
    parts = re.findall(r"-?\d+(?:[.,]\d+)?", text)
    if len(parts) != 2:
        return None
    lat, lon = (float(p.replace(",", ".")) for p in parts)
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    return lat, lon


# ---------------------------------------------------------------------------------------------------------------
# A list of addresses: a pasted list, or a CSV returned as the same file with the columns of the answer added.


@dataclass
class Table:
    """A CSV split into records with their bytes kept: the body of each record and its line ending."""

    records: List[Tuple[str, str]]
    delimiter: str
    encoding: str
    bom: bool

    def cells(self, i: int) -> List[str]:
        return next(csv.reader([self.records[i][0]], delimiter=self.delimiter), [])

    def width(self) -> int:
        return max((len(self.cells(i)) for i in range(len(self.records))), default=0)


class CsvError(ValueError):
    pass


def decode(data: bytes) -> Tuple[str, str, bool]:
    """The text of a file, its encoding (UTF-8, or Windows-1252 when it is not UTF-8) and whether it starts with a BOM."""
    bom = data.startswith(b"\xef\xbb\xbf")
    if b"\x00" in data[:4096]:
        raise CsvError("this does not look like a text file (it holds zero bytes); save it as CSV")
    try:
        return data.decode("utf-8-sig"), "utf-8", bom
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace"), "cp1252", False


def split_records(text: str) -> List[Tuple[str, str]]:
    """Records of a CSV text with their line endings: a line break inside quotes stays inside its record."""
    out: List[Tuple[str, str]] = []
    start, quoted, i, n = 0, False, 0, len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            quoted = not quoted
        elif not quoted and ch in "\r\n":
            end = i + 2 if text.startswith("\r\n", i) else i + 1
            out.append((text[start:i], text[i:end]))
            start = i = end
            continue
        i += 1
    if start < n:
        out.append((text[start:], ""))
    return out


def sniff_delimiter(records: Sequence[Tuple[str, str]]) -> str:
    sample = "\n".join(body for body, _ in records[:50])
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        return ","


def read_csv(data: bytes) -> Table:
    if not data.strip():
        raise CsvError("the file is empty")
    text, encoding, bom = decode(data)
    records = split_records(text)
    if not records:
        raise CsvError("the file is empty")
    return Table(records=records, delimiter=sniff_delimiter(records), encoding=encoding, bom=bom)


def queries(table: Table, columns: Sequence[int], header: bool) -> List[str]:
    """The address of each data record: the chosen columns joined by commas; an empty record gives an empty query."""
    out = []
    for i in range(1 if header else 0, len(table.records)):
        cells = table.cells(i)
        out.append(", ".join(cells[c].strip() for c in columns if c < len(cells) and cells[c].strip()))
    return out


def _f32(x: float) -> str:
    """A number the way Rust prints an f32: the shortest digits that read back to the same f32 (0.94, not
    0.9399999976158142)."""
    import struct
    want = struct.unpack("f", struct.pack("f", x))[0]
    for digits in range(1, 10):
        text = f"{x:.{digits}g}"
        if struct.unpack("f", struct.pack("f", float(text)))[0] == want:
            return text
    return repr(x)


def added_cells(hit: Optional[dict]) -> List[str]:
    """The answer cells of one row, as `gridpin batch` writes them; a row without an answer has every cell empty but
    gp_match_status «U» and gp_verdict «none»."""
    if not hit:
        return [""] * (len(GP_COLUMNS) - 1) + ["U", "none", ""]
    return [
        repr(float(hit["lat"])), repr(float(hit["lon"])), str(hit.get("precision", "")),
        _f32(float(hit.get("confidence", 0))), "true" if hit.get("weak") else "false",
        str(hit.get("street", "")), str(hit.get("housenumber") or ""), str(hit.get("postcode", "")),
        str(hit.get("commune", "")), str(hit.get("region") or ""), str(hit.get("match_level", "")),
        str(hit.get("match_status", "")), verdict(hit), check_reason(hit),
    ]


def _field(value: str, delimiter: str) -> str:
    buf = io.StringIO()
    csv.writer(buf, delimiter=delimiter, lineterminator="").writerow([value])
    return buf.getvalue()


def annotate(table: Table, header: bool, hits: Sequence[Optional[dict]]) -> bytes:
    """The same file with the columns of the answer added at the right of every record; the rest is byte for byte."""
    d = table.delimiter
    width = table.width()
    first = 1 if header else 0
    if len(hits) != len(table.records) - first:
        raise ValueError("one answer per data record")
    out = []
    for i, (body, eol) in enumerate(table.records):
        if not body.strip() and i >= first:
            out.append(body + eol)  # an empty line stays empty
            continue
        pad = d * max(0, width - len(table.cells(i)))
        extra = ADDED if (header and i == 0) else added_cells(hits[i - first])
        out.append(body + pad + d + d.join(_field(v, d) for v in extra) + eol)
    text = "".join(out)
    data = text.encode(table.encoding, errors="replace")
    return (b"\xef\xbb\xbf" + data) if table.bom else data


def pasted_table(text: str) -> Tuple[Table, bool]:
    """A pasted list, one address per line, as a one-column CSV with a header."""
    lines = [line.strip() for line in text.splitlines()]
    while lines and not lines[-1]:
        lines.pop()
    body = ["address"] + [_field(line, ",") if line else "" for line in lines]
    return Table(records=[(b, "\n") for b in body], delimiter=",", encoding="utf-8", bom=False), True


def run_list(session: tools.Session, table: Table, columns: Sequence[int], header: bool,
             country: str) -> List[Optional[dict]]:
    """One answer (or None) per data record; at most MAX_ROWS addresses, empty records are not sent."""
    asked = queries(table, columns, header)
    filled = [q for q in asked if q]
    if not filled:
        raise CsvError("no address in the chosen columns")
    if len(filled) > MAX_ROWS:
        raise CsvError(f"{len(filled):,} addresses; the demo takes at most {MAX_ROWS:,}. For larger files install "
                       "the package (pip install gridpin) and run gridpin batch on your machine")
    answers = session.batch(filled, country, 1)["results"]
    it = iter(answers)
    out: List[Optional[dict]] = []
    for q in asked:
        if not q:
            out.append(None)
            continue
        found = next(it)["results"]
        out.append(found[0] if found else None)
    return out


def list_rows(asked: Sequence[str], hits: Sequence[Optional[dict]], country: str = "") -> List[dict]:
    """The table under the map: every address asked with its verdict, the not found ones too."""
    out = []
    for q, hit in zip(asked, hits):
        if not q:
            continue
        d = describe(hit, country) if hit else {}
        out.append({
            "asked": q,
            "result": VERDICT_WORDS[verdict(hit)],
            "address found": d.get("address", ""),
            "note": d.get("reason") or d.get("what", ""),
            "lat": round(hit["lat"], 6) if hit else None,
            "lon": round(hit["lon"], 6) if hit else None,
        })
    return out


def summary(hits: Sequence[Optional[dict]], asked: Sequence[str]) -> Dict[str, int]:
    """Counts of the three verdicts; a record with no address (an empty line) is not counted as not found."""
    out = {"found": 0, "check": 0, "not found": 0}
    for hit, q in zip(hits, asked):
        if not q:
            continue
        if hit is None:
            out["not found"] += 1
        else:
            out[verdict(hit)] += 1
    return out


# ---------------------------------------------------------------------------------------------------------------
# The link of a query: the country and the address or the point in the address of the page.


def to_params(country: str, mode: str, query: str = "", lat: Optional[float] = None,
              lon: Optional[float] = None) -> Dict[str, str]:
    out = {"c": country}
    if mode == "point" and lat is not None and lon is not None:
        out.update(lat=f"{lat:.6f}", lon=f"{lon:.6f}")
    elif mode == "address" and query.strip():
        out["q"] = query.strip()
    return out


def from_params(params: Dict[str, str]) -> Dict[str, object]:
    """What a link asks for, checked: an unknown country, an address longer than 300 characters or a point outside
    the globe are dropped, not trusted."""
    out: Dict[str, object] = {}
    country = str(params.get("c", "")).lower()
    if country in sheets.SHEETS:
        out["country"] = country
    try:
        lat, lon = float(params["lat"]), float(params["lon"])
        if -90 <= lat <= 90 and -180 <= lon <= 180:
            out.update(mode="point", lat=lat, lon=lon)
    except (KeyError, ValueError):
        q = str(params.get("q", "")).strip()
        if q and len(q) <= 300:
            out.update(mode="address", query=q)
    return out


# ---------------------------------------------------------------------------------------------------------------
# Where the sheet has addresses: a sample of its addresses in a box around a point.

DENSITY_POINTS = 4000
DENSITY_HALF_M = 1500
M_PER_DEG = 111_320.0


def box_around(lat: float, lon: float, half_m: float = DENSITY_HALF_M) -> Tuple[float, float, float, float]:
    d_lat = half_m / M_PER_DEG
    d_lon = half_m / (M_PER_DEG * max(0.01, math.cos(math.radians(lat))))
    return (lon - d_lon, lat - d_lat, lon + d_lon, lat + d_lat)


def density(session: tools.Session, country: str, lat: float, lon: float) -> List[List[float]]:
    """Up to DENSITY_POINTS addresses of the sheet around the point, as [lat, lon] pairs for a heat layer."""
    _, geo = session.geocoder(country)
    if not hasattr(geo, "sample"):
        return []
    found = geo.sample(DENSITY_POINTS, seed=1, bbox=box_around(lat, lon))
    return [[round(p["lat"], 6), round(p["lon"], 6)] for p in found]
