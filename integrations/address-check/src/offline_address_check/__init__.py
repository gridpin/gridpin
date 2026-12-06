"""Does a street address exist? Checked offline against one file per country, with no network call and no API key.

    offline-address-check "8 rue de Rivoli, Paris" --country fr
    yes  house_found  8 Rue de Rivoli, 75004 Paris 4e Arrondissement

The verdict is ``yes``, ``maybe`` or ``no`` with a reason, and the spelling the file holds. It says whether the house is
in the country's address data, not whether mail is delivered there, and it knows no flats or floors. Built on the
GridPin engine (https://gridpin.dev): the country file is downloaded once (its size is printed first) and read locally.
"""
from __future__ import annotations

import argparse
import csv
import os
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Optional, Sequence, TextIO, Union

import gridpin

__all__ = ["COLUMNS", "REASONS", "Checker", "check", "names_place", "main"]

__version__ = "0.1.1"

COLUMNS = ("address", "exists", "reason", "street", "housenumber", "place", "postcode", "lat", "lon")

# The engine's reasons (gridpin exists), plus the one this package adds.
REASONS = {
    "house_found": "the house with this number is in the file, in the town the line names",
    "postcode_differs": "the house is there, but under another postcode",
    "number_interpolated": "the number falls between known houses of the street",
    "no_number": "the line has no house number",
    "town_not_on_sheet": "the line names a town the file does not know",
    "weak_answer": "the engine is not sure of its answer",
    "no_place": "the house was found, but the line names no town or postcode: a street of that name may exist elsewhere",
    "street_corrected": "a house was found on a street spelled differently: see the street column for the spelling",
    "street_unknown": "no such street",
    "number_not_on_street": "the street is there, the number is not",
    "wrong_city": "the house is in another town than the one named",
    "empty": "nothing in the file matches the line",
}

# Answer flags that say the line's town or postcode matched the answer (the engine sets them, gridpin.dev/docs).
PLACE_FLAGS = {"commune_exact", "commune_prefix", "pc_exact"}

SheetLike = Union[str, "os.PathLike[str]"]


def _fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def _words(text: str) -> List[str]:
    return [w for w in re.split(r"[^\w]+", _fold(text)) if w]


def names_place(address: str, hit: Optional[Dict[str, Any]]) -> bool:
    """Does the line name the place of the answer: its town (as written or a part of it) or its postcode?

    A house found from "8 rue de Rivoli" alone is not a confirmed address: the same street and number exist in other
    towns, and the line does not say which one is meant.
    """
    if not hit:
        return False
    if PLACE_FLAGS & set(hit.get("flags") or ()):
        return True
    # a word of the answer's town in the line, other than a word of the street itself ("12 Avenue de Paris" names
    # no town); the postcode is the engine's pc_exact flag above
    line = Counter(_words(address))
    line.subtract(Counter(_words(hit.get("street") or "")))
    town = [w for w in _words(hit.get("commune") or "") if len(w) >= 3 and not w.isdigit()]
    return any(line[w] > 0 for w in town)


def _say(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


def _open_sheet(sheet: SheetLike, download: bool) -> Path:
    """A path to a .bin file as is; a country code or name to its file, downloaded once when allowed."""
    text = os.fspath(sheet)
    candidate = Path(text).expanduser()
    if candidate.suffix == ".bin" or os.sep in text or (os.altsep and os.altsep in text):
        if not candidate.is_file():
            raise FileNotFoundError(f"no such country file: {candidate}")
        return candidate
    found = gridpin.sheets.resolve(text)
    if found.downloaded:
        return found.path
    if not download:
        raise FileNotFoundError(
            f"the {found.name} file is not downloaded ({found.size / 1e6:.0f} MB): run "
            f"`offline-address-check --download {found.code}` once, or pass the path of a .bin file")
    _say(f"first use: downloading the {found.name} file once, {found.size / 1e6:.0f} MB, from {found.url}")
    return gridpin.sheets.fetch(found.code)


class Checker:
    """One country file, opened once; ``check`` answers many lines."""

    def __init__(self, sheet: SheetLike, *, download: bool = True) -> None:
        self.path = _open_sheet(sheet, download)
        self._g = gridpin.Geocoder(str(self.path))

    def check(self, address: str) -> Dict[str, Any]:
        """The verdict on one line: a dict with the keys of COLUMNS (empty cells when nothing was found)."""
        row: Dict[str, Any] = {k: "" for k in COLUMNS}
        row["address"] = address
        if not address or not address.strip():
            row.update(exists="no", reason="empty")
            return row
        verdict = self._g.exists(address)
        hits = self._g.geocode(address, 1)
        hit = hits[0] if hits else None
        exists, reason = verdict["exists"], verdict["reason"]
        if exists == "yes" and hit and "street_fuzzy" in (hit.get("flags") or ()):
            # the engine counts a street found with a fix as found ("Avenue 3, Monaco" -> Avenue des Spélugues 3);
            # a check of existence does not: the spelling is shown, the user decides
            exists, reason = "maybe", "street_corrected"
        if exists == "yes" and not names_place(address, hit):
            exists, reason = "maybe", "no_place"
        row.update(exists=exists, reason=reason)
        if hit and reason not in ("street_unknown", "empty"):
            row.update(street=hit.get("street") or "", housenumber=hit.get("housenumber") or "",
                       place=hit.get("commune") or "", postcode=hit.get("postcode") or "",
                       lat=hit.get("lat", ""), lon=hit.get("lon", ""))
        return row

    def check_many(self, addresses: Iterable[str]) -> Iterator[Dict[str, Any]]:
        for a in addresses:
            yield self.check(a)


def check(address: str, sheet: SheetLike, *, download: bool = True) -> Dict[str, Any]:
    """``Checker(sheet).check(address)``: for one line; open a Checker for many."""
    return Checker(sheet, download=download).check(address)


def _lines(f: TextIO, column: Optional[str]) -> Iterator[str]:
    if column is None:
        for line in f:
            line = line.rstrip("\r\n")
            if line.strip():
                yield line
        return
    reader = csv.DictReader(f)
    if column not in (reader.fieldnames or ()):
        raise SystemExit(f"no column {column!r} in the file; columns: {', '.join(reader.fieldnames or ())}")
    for rec in reader:
        yield rec.get(column) or ""


def _label(row: Dict[str, Any]) -> str:
    house = " ".join(p for p in (row["housenumber"], row["street"]) if p)
    town = " ".join(p for p in (row["postcode"], row["place"]) if p)
    return ", ".join(p for p in (house, town) if p)


def main(argv: Optional[Sequence[str]] = None) -> int:
    p = argparse.ArgumentParser(
        prog="offline-address-check",
        description="Does a street address exist? yes, maybe or no with a reason, checked offline against one file per "
                    "country (GridPin engine). Not a postal deliverability check; flats and floors are not known.")
    p.add_argument("address", nargs="?", help="one address line (or use --file)")
    p.add_argument("--country", "--sheet", dest="sheet",
                   help='a country code ("fr"; its file is downloaded once) or the path of a .bin file')
    p.add_argument("--file", type=Path, help="a file of addresses: one per line, or a CSV with --column")
    p.add_argument("--column", help="the address column of a CSV --file")
    p.add_argument("--out", type=Path, help="write the CSV here instead of standard output")
    p.add_argument("--no-download", action="store_true", help="stop instead of downloading a missing country file")
    p.add_argument("--download", metavar="COUNTRY", help="download the country file and exit")
    p.add_argument("--reasons", action="store_true", help="print what each reason means and exit")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__} (gridpin engine)")
    a = p.parse_args(argv)
    if a.reasons:
        for k, v in REASONS.items():
            print(f"{k:21} {v}")
        return 0
    if a.download:
        print(_open_sheet(a.download, True))
        return 0
    if not a.sheet:
        p.error("--country is required (a country code such as fr, or the path of a .bin file)")
    if (a.address is None) == (a.file is None):
        p.error("give one address, or --file")
    try:
        checker = Checker(a.sheet, download=not a.no_download)
    except (FileNotFoundError, ValueError, KeyError) as e:
        _say(f"offline-address-check: {e}")
        return 2
    if a.address is not None:
        row = checker.check(a.address)
        print(f"{row['exists']}\t{row['reason']}\t{_label(row)}")
        return 0 if row["exists"] == "yes" else 1
    out = a.out.open("w", newline="", encoding="utf-8") if a.out else sys.stdout
    try:
        with a.file.open(newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(out, fieldnames=COLUMNS)
            w.writeheader()
            for row in checker.check_many(_lines(f, a.column)):
                w.writerow(row)
    finally:
        if a.out:
            out.close()
    return 0


def _entry() -> None:  # console script
    raise SystemExit(main())
