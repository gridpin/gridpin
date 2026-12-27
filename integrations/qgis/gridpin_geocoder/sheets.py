"""Country sheets: pins, local paths and verification, with no QGIS import.

The pins are a copy of ``gridpin_mcp.sheets`` for the same release (a test in the
GridPin repository keeps the two equal). The plugin does not depend on gridpin-mcp:
that package brings an MCP stack QGIS does not need.
"""

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path

RELEASE = "v0.14.0"
BASE_URL = "https://dl.gridpin.dev"
CHUNK = 1 << 20
DISK_MARGIN = 512 << 20


@dataclass(frozen=True)
class Sheet:
    code: str
    name: str
    file: str
    size: int
    sha256: str

    @property
    def url(self):
        return f"{BASE_URL}/{RELEASE}/{self.file}"


SHEETS = {
    s.code: s
    for s in (
        Sheet("us", "United States", "usa.bin", 1451500169,
              "4f3422f4d95939aefbcf454ceebc9a8dd16f78f2a13c5e6660028ddfad712cc0"),  # pragma: allowlist secret (sha256 of a public file)
        Sheet("ca", "Canada", "canada.bin", 182551507,
              "234515843c54b6c4feb93ab83c7b023a3e14beec8357c6d570eeed0f66f35400"),  # pragma: allowlist secret (sha256 of a public file)
        Sheet("br", "Brazil", "brazil.bin", 676851417,
              "016e102debb05aafad0ae409c3a2acec478b60bb48b74d03210b80dc52d42a6d"),  # pragma: allowlist secret (sha256 of a public file)
        Sheet("de", "Germany", "germany.bin", 255661278,
              "b48640c112ec83c77c3a514ec5fb2d28fe965fcf9c44de96982acfa532ee27eb"),  # pragma: allowlist secret (sha256 of a public file)
        Sheet("es", "Spain", "spain.bin", 185426996,
              "c671b9a46089e32580189ee3c5a65e024779691a50ab26e77f5639023994819b"),  # pragma: allowlist secret (sha256 of a public file)
        Sheet("mx", "Mexico", "mexico.bin", 155577589,
              "6cc9e627bf84cf1126a5d31b71c14504cbbbf56eb5b1835731d85fc2a2ef454c"),  # pragma: allowlist secret (sha256 of a public file)
        Sheet("fr", "France", "france.bin", 364964425,
              "f7278398c1a63308ea3dc69e5cda2f779250716fc231b2122d6ee890da237839"),  # pragma: allowlist secret (sha256 of a public file)
        Sheet("it", "Italy", "italy.bin", 246502930,
              "37346d884e551189e91f0453d4aad7aafe211430e62b1e9054141081488b021c"),  # pragma: allowlist secret (sha256 of a public file)
        Sheet("nl", "Netherlands", "netherlands.bin", 103234504,
              "d5205f8e323eeda309f3d411a3efcd45c259005d2da25fef33998bf9ca9d28e7"),  # pragma: allowlist secret (sha256 of a public file)
        Sheet("rs", "Serbia", "serbia.bin", 31998043,
              "9e358bd6a940b290e01cd52081e476e2799513f16dd934dc6a5bc89ba4fb5388"),  # pragma: allowlist secret (sha256 of a public file)
        Sheet("au", "Australia", "australia.bin", 130385568,
              "6f19f33536894ff5b0d3444cee6d47ccc57a77a5170a3bcb01244114e68b3867"),  # pragma: allowlist secret (sha256 of a public file)
        Sheet("pl", "Poland", "poland.bin", 106180784,
              "c9e1f914ea2f627257ede5b221eb106b3173e12f6a549ce2312ecf40d74c76f7"),  # pragma: allowlist secret (sha256 of a public file)
        Sheet("nz", "New Zealand", "new-zealand.bin", 28970578,
              "d1918f73bba4d6f365d25e0abef7c9f3e7efba848d38c14a52c32696f1a1e2af"),  # pragma: allowlist secret (sha256 of a public file)
        Sheet("be", "Belgium", "belgium.bin", 62069503,
              "5457fa289ee9d0918ba7786ca635db3123e0be2290d1f83aa35cdf57d3e7bab5"),  # pragma: allowlist secret (sha256 of a public file)
        Sheet("cz", "Czechia", "czechia.bin", 51774905,
              "ca38e157a3ef9cc5a7886170f4ed0e577f1d2fb8f225c01f41537ef857ba56e8"),  # pragma: allowlist secret (sha256 of a public file)
        Sheet("pt", "Portugal", "portugal.bin", 69848417,
              "7ee5d8e52c8fc70e66dc166fcfea503769e1abe3d31906f59e1cf568bffb4412"),  # pragma: allowlist secret (sha256 of a public file)
        Sheet("dk", "Denmark", "denmark.bin", 46147772,
              "5292c322b738702a26b3d9cdac4342dd3eae3dc853cc813afd2c6cbdd17da2bf"),  # pragma: allowlist secret (sha256 of a public file)
        Sheet("ch", "Switzerland", "switzerland.bin", 44096543,
              "6c4e826a341d575ea38e092a3d71cc2074133b5d755c008c2ea568cc56932295"),  # pragma: allowlist secret (sha256 of a public file)
        Sheet("no", "Norway", "norway.bin", 35434739,
              "268c75d499cc672fbc36cd839cd9befb24110dd3bffc8eee01dabf3fdf038f99"),  # pragma: allowlist secret (sha256 of a public file)
        Sheet("fi", "Finland", "finland.bin", 49665691,
              "9f995217533b1846f8f8ef4f26c6a0ef9dc7932b1c404a4c1676b17ec0c03c1d"),  # pragma: allowlist secret (sha256 of a public file)
        Sheet("at", "Austria", "austria.bin", 34940472,
              "ccdc14900097f31a464c016beca8584bd8de76250c7abcb1e3b273fba5c41a54"),  # pragma: allowlist secret (sha256 of a public file)
    )
}
CODES = list(SHEETS)


class SheetError(Exception):
    """A problem the user can act on; the message says what to do next."""


def resolve(country):
    key = (country or "").strip().lower()
    for sheet in SHEETS.values():
        if key in (sheet.code, sheet.name.lower()):
            return sheet
    known = ", ".join(f"{s.code} ({s.name})" for s in SHEETS.values())
    raise SheetError(f"unknown country {country!r}; available: {known}")


def home():
    """Same directory as gridpin-mcp uses, so a sheet is downloaded once per machine."""
    explicit = os.environ.get("GRIDPIN_HOME")
    if explicit:
        return Path(explicit).expanduser()
    cache = os.environ.get("XDG_CACHE_HOME")
    base = Path(cache).expanduser() if cache else Path.home() / ".cache"
    return base / "gridpin"


def local_path(sheet):
    return home() / RELEASE / sheet.file


def is_downloaded(sheet):
    path = local_path(sheet)
    return path.is_file() and path.stat().st_size == sheet.size


def sheet_path(country):
    sheet = resolve(country)
    if not is_downloaded(sheet):
        raise SheetError(
            f"the {sheet.name} sheet is not downloaded ({sheet.size / 1e6:.0f} MB); run "
            f"Processing > GridPin > Download country sheet"
        )
    return local_path(sheet)


def verify(sheet, path):
    """Raise unless ``path`` has the pinned size and SHA-256."""
    size = Path(path).stat().st_size
    if size != sheet.size:
        raise SheetError(f"{sheet.url}: got {size} bytes, expected {sheet.size}; retry")
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            digest.update(block)
    if digest.hexdigest() != sheet.sha256:
        raise SheetError(f"{sheet.url}: SHA-256 does not match the signed release; not used")


def download(country, fetch, progress=None):
    """Fetch one sheet with ``fetch(url, part_path, progress)``, verify, move into place.

    ``fetch`` writes the body to ``part_path``; the partial file is removed on any failure.
    """
    import shutil
    import tempfile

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
    fd, tmp = tempfile.mkstemp(prefix=sheet.file + ".", suffix=".part", dir=target.parent)
    os.close(fd)
    try:
        fetch(sheet.url, tmp, progress)
        verify(sheet, tmp)
        os.replace(tmp, target)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return target
