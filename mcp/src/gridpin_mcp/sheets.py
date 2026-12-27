"""Country sheets: where they live, how to fetch one, how a download is verified.

A sheet is a single memory-mapped file per country. This module is the only place in
gridpin-mcp that touches the network, and only when you ask for a download. Geocoding
itself never does.

Every sheet of a release is pinned below by size and SHA-256. The values are copied from
the signed release attestation (``https://dl.gridpin.dev/<release>/attestation.json``,
SSH signature ``attestation.json.sig``, signer key ``gridpin-release-signers`` in the
GridPin repository). A download that does not match is discarded, never opened.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import tempfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

RELEASE = "v0.14.0"
BASE_URL = "https://dl.gridpin.dev"
# SHA-256 of sheets-receipt.json for RELEASE; the pins below are taken from that file.
RECEIPT_SHA256 = "7784f86dbfa489669fda32155359f719269683482dd90ca685202b8425a91e6a"

CHUNK = 1 << 20
# Free space required beyond the sheet itself, so a download never fills the disk.
DISK_MARGIN = 512 << 20


@dataclass(frozen=True)
class Sheet:
    code: str
    name: str
    file: str
    size: int
    sha256: str

    @property
    def url(self) -> str:
        return f"{BASE_URL}/{RELEASE}/{self.file}"


SHEETS = {
    s.code: s
    for s in (
        Sheet("us", "United States", "usa.bin", 1451500169,
              "4f3422f4d95939aefbcf454ceebc9a8dd16f78f2a13c5e6660028ddfad712cc0"),
        Sheet("ca", "Canada", "canada.bin", 182551507,
              "234515843c54b6c4feb93ab83c7b023a3e14beec8357c6d570eeed0f66f35400"),
        Sheet("br", "Brazil", "brazil.bin", 676851417,
              "016e102debb05aafad0ae409c3a2acec478b60bb48b74d03210b80dc52d42a6d"),
        Sheet("de", "Germany", "germany.bin", 255661278,
              "b48640c112ec83c77c3a514ec5fb2d28fe965fcf9c44de96982acfa532ee27eb"),
        Sheet("es", "Spain", "spain.bin", 185426996,
              "c671b9a46089e32580189ee3c5a65e024779691a50ab26e77f5639023994819b"),
        Sheet("mx", "Mexico", "mexico.bin", 155577589,
              "6cc9e627bf84cf1126a5d31b71c14504cbbbf56eb5b1835731d85fc2a2ef454c"),
        Sheet("fr", "France", "france.bin", 364964425,
              "f7278398c1a63308ea3dc69e5cda2f779250716fc231b2122d6ee890da237839"),
        Sheet("it", "Italy", "italy.bin", 246502930,
              "37346d884e551189e91f0453d4aad7aafe211430e62b1e9054141081488b021c"),
        Sheet("nl", "Netherlands", "netherlands.bin", 103234504,
              "d5205f8e323eeda309f3d411a3efcd45c259005d2da25fef33998bf9ca9d28e7"),
        Sheet("rs", "Serbia", "serbia.bin", 31998043,
              "9e358bd6a940b290e01cd52081e476e2799513f16dd934dc6a5bc89ba4fb5388"),
        Sheet("au", "Australia", "australia.bin", 130385568,
              "6f19f33536894ff5b0d3444cee6d47ccc57a77a5170a3bcb01244114e68b3867"),
        Sheet("pl", "Poland", "poland.bin", 106180784,
              "c9e1f914ea2f627257ede5b221eb106b3173e12f6a549ce2312ecf40d74c76f7"),
        Sheet("nz", "New Zealand", "new-zealand.bin", 28970578,
              "d1918f73bba4d6f365d25e0abef7c9f3e7efba848d38c14a52c32696f1a1e2af"),
        Sheet("be", "Belgium", "belgium.bin", 62069503,
              "5457fa289ee9d0918ba7786ca635db3123e0be2290d1f83aa35cdf57d3e7bab5"),
        Sheet("cz", "Czechia", "czechia.bin", 51774905,
              "ca38e157a3ef9cc5a7886170f4ed0e577f1d2fb8f225c01f41537ef857ba56e8"),
        Sheet("pt", "Portugal", "portugal.bin", 69848417,
              "7ee5d8e52c8fc70e66dc166fcfea503769e1abe3d31906f59e1cf568bffb4412"),
        Sheet("dk", "Denmark", "denmark.bin", 46147772,
              "5292c322b738702a26b3d9cdac4342dd3eae3dc853cc813afd2c6cbdd17da2bf"),
        Sheet("ch", "Switzerland", "switzerland.bin", 44096543,
              "6c4e826a341d575ea38e092a3d71cc2074133b5d755c008c2ea568cc56932295"),
        Sheet("no", "Norway", "norway.bin", 35434739,
              "268c75d499cc672fbc36cd839cd9befb24110dd3bffc8eee01dabf3fdf038f99"),
        Sheet("fi", "Finland", "finland.bin", 49665691,
              "9f995217533b1846f8f8ef4f26c6a0ef9dc7932b1c404a4c1676b17ec0c03c1d"),
        Sheet("at", "Austria", "austria.bin", 34940472,
              "ccdc14900097f31a464c016beca8584bd8de76250c7abcb1e3b273fba5c41a54"),
    )
}


class SheetError(Exception):
    """A problem the caller can act on; the message says what to do next."""


def resolve(country: str) -> Sheet:
    """Map a country code or English name ("fr", "FR", "France") to its sheet."""
    key = (country or "").strip().lower()
    for sheet in SHEETS.values():
        if key in (sheet.code, sheet.name.lower()):
            return sheet
    known = ", ".join(f"{s.code} ({s.name})" for s in SHEETS.values())
    raise SheetError(f"unknown country {country!r}; available: {known}")


def home() -> Path:
    """Directory that holds downloaded sheets.

    ``GRIDPIN_HOME`` wins; otherwise ``$XDG_CACHE_HOME/gridpin`` or ``~/.cache/gridpin``.
    Sheets of different releases live in separate subdirectories.
    """
    explicit = os.environ.get("GRIDPIN_HOME")
    if explicit:
        return Path(explicit).expanduser()
    cache = os.environ.get("XDG_CACHE_HOME")
    base = Path(cache).expanduser() if cache else Path.home() / ".cache"
    return base / "gridpin"


def local_path(sheet: Sheet) -> Path:
    return home() / RELEASE / sheet.file


def is_downloaded(sheet: Sheet) -> bool:
    path = local_path(sheet)
    return path.is_file() and path.stat().st_size == sheet.size


def sheet_path(country: str) -> Path:
    """Path of a downloaded sheet, or an error that names the command to fetch it."""
    sheet = resolve(country)
    if not is_downloaded(sheet):
        raise SheetError(
            f"the {sheet.name} sheet is not downloaded ({sheet.size / 1e6:.0f} MB); run "
            f"`gridpin-fetch {sheet.code}` or call the download_sheet tool"
        )
    return local_path(sheet)


Opener = Callable[[str], "urllib.response.addinfourl"]
Progress = Callable[[int, int], None]


def _open(url: str):
    request = urllib.request.Request(url, headers={"User-Agent": f"gridpin-mcp ({RELEASE})"})
    return urllib.request.urlopen(request, timeout=60)


def download(country: str, opener: Opener = _open, progress: Optional[Progress] = None) -> Path:
    """Fetch one sheet into ``home()``, verify size and SHA-256, then move it into place.

    Already present with the pinned size: returned as is, nothing is fetched. The partial
    file is removed on any failure, so a broken download is never mistaken for a sheet.
    """
    sheet = resolve(country)
    target = local_path(sheet)
    if is_downloaded(sheet):
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(target.parent).free
    if free < sheet.size + DISK_MARGIN:
        raise SheetError(
            f"not enough disk space in {target.parent}: the {sheet.name} sheet needs "
            f"{(sheet.size + DISK_MARGIN) / 1e9:.1f} GB, {free / 1e9:.1f} GB free; "
            f"set GRIDPIN_HOME to another directory"
        )
    digest = hashlib.sha256()
    received = 0
    fd, tmp = tempfile.mkstemp(prefix=sheet.file + ".", suffix=".part", dir=target.parent)
    try:
        with os.fdopen(fd, "wb") as out, opener(sheet.url) as response:
            while True:
                block = response.read(CHUNK)
                if not block:
                    break
                received += len(block)
                if received > sheet.size:
                    raise SheetError(f"{sheet.url}: server sent more than {sheet.size} bytes")
                digest.update(block)
                out.write(block)
                if progress:
                    progress(received, sheet.size)
        if received != sheet.size:
            raise SheetError(f"{sheet.url}: got {received} bytes, expected {sheet.size}; retry")
        if digest.hexdigest() != sheet.sha256:
            raise SheetError(f"{sheet.url}: SHA-256 does not match the signed release; not used")
        os.replace(tmp, target)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return target
