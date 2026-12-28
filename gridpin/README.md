# GridPin

[![PyPI](https://img.shields.io/pypi/v/gridpin)](https://pypi.org/project/gridpin/)
[![crates.io](https://img.shields.io/crates/v/gridpin)](https://crates.io/crates/gridpin)
[![npm](https://img.shields.io/npm/v/gridpin)](https://www.npmjs.com/package/gridpin)
[![conda-forge](https://img.shields.io/conda/vn/conda-forge/gridpin)](https://anaconda.org/conda-forge/gridpin)
[![DuckDB community extension](https://img.shields.io/badge/DuckDB-community%20extension-fff000)](https://duckdb.org/community_extensions/extensions/gridpin_ext)
[![QGIS plugin](https://img.shields.io/badge/QGIS-plugin-589632)](https://plugins.qgis.org/plugins/gridpin_geocoder/)
[![MCP server](https://img.shields.io/badge/MCP-server-blue)](https://gridpin.dev/from/pkg-engine/mcp-geocoding)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)](https://github.com/gridpin/gridpin/blob/main/LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.23610378.svg)](https://doi.org/10.5281/zenodo.23610378)
[![CI](https://github.com/gridpin/gridpin/actions/workflows/ci.yml/badge.svg)](https://github.com/gridpin/gridpin/actions/workflows/ci.yml)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/17691/badge)](https://www.bestpractices.dev/projects/17691)
[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/gridpin/gridpin/blob/main/examples/colab_quickstart.ipynb)
[![Live demo](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://gridpin.streamlit.app)

Offline forward and reverse geocoding from a memory-mapped country file.
*Off the grid. On the grid.*

GridPin is a free, open-source geocoder you run yourself — an offline alternative to a geocoding API —
for Python, the command line, SQL and AI agents: it turns street addresses into coordinates and
coordinates into street-level addresses. It also checks that an address exists
([address verification](https://gridpin.dev/from/pkg-engine/address-verification), not mail delivery) and tells whether two lines name
one house ([address matching](https://gridpin.dev/from/pkg-engine/address-matching)).
No API key, no server, no database import, no per-request fees, and every geocoding query
stays on your machine. After you install the package and download a sheet,
GridPin makes no network requests.

```bash
pip install --upgrade gridpin
```

The wheel contains the engine, not the data: **download a country sheet
separately**. Free static sheets for Australia, Austria, Belgium, Brazil, Canada, Czechia, Denmark, Finland, France, Germany, Italy, Mexico, the Netherlands, New Zealand, Norway, Poland, Portugal, Serbia, Spain, Switzerland and the United States
are listed at <https://gridpin.dev/from/pkg-engine/docs#delivery> — no account, no key, no
sign-up.

One command does the download and the check: `pip install gridpin-mcp`, then
`gridpin-fetch fr` puts the France sheet in `~/.cache/gridpin` and verifies it against the
signed release; from Python, `gridpin_mcp.sheets.download("fr")` returns the same path. The
same package is an MCP server for AI agents (`uvx gridpin-mcp`).

With pandas: `pip install "gridpin[pandas]"`, then `gridpin.sheets.fetch("us")`,
`gridpin.geocode_df(df, "address", "us")` (or `df.gridpin.geocode(...)`) and `gridpin.reverse_df(df, "us")`; the
`gp_*` columns are the same as in `gridpin batch` CSV and `gp_geocode_df` in R. `gridpin.sheets.list / path / verify /
fetch` use the same cache and checks as `gridpin sheets`. Extras `[pandas]`, `[geopy]`; without them the wheel still has
no dependencies.

Each country is one sheet. Limits of the sheets: **Germany's Bavaria and New Zealand have no postcodes**; the
United States has point addresses in 35 states and Census address ranges elsewhere. Client update required: use
0.14.0 or newer, because older engines have no rules for Austria, Denmark, Finland, Norway and Switzerland (before
0.13.0, none for Portugal; before 0.12.0, none for Czechia; before 0.11.0, none for Belgium; before 0.10.0, none for
Poland and New Zealand).
Not sure it fits your job? [When GridPin is the wrong tool](https://gridpin.dev/from/pkg-engine/when-gridpin-is-the-wrong-tool).

```python
import gridpin

g = gridpin.Geocoder("france.bin")
g.geocode("8 Boulevard du Port, Amiens", 1)
g.reverse(49.8945, 2.2949, 1)

# optional place names (cascade built in: address index first,
# POI only on weak results, exact addresses never overridden)
g = gridpin.Geocoder("france.bin", poi="fr_poi.bin")
```

## Common tasks

- **Turn a table of addresses into coordinates offline, without an API key.** `gridpin batch usa.bin addresses.csv geocoded.csv`
  adds the `gp_*` columns to every row of a CSV or spreadsheet export; in Python, `gridpin.geocode_df(df, "address", "us")`
  geocodes a pandas DataFrame.
  Guide: <https://gridpin.dev/from/pkg-engine/geocode-csv>
- **A self-hosted alternative to Nominatim that is easy to set up.** There is no database import: `gridpin serve usa.bin`
  answers `/search?q=...&format=json` in the Nominatim format, and the Photon and Google Geocoding API formats, from one
  file, so an existing client changes only its base URL.
  Guides: <https://gridpin.dev/from/pkg-engine/nominatim-alternative>, <https://gridpin.dev/from/pkg-engine/geocoding-server>
- **Geocode addresses inside DuckDB.** `INSTALL gridpin_ext FROM community;` then `gridpin_geocode(address)` in SQL
  (DuckDB 1.5.6 or newer; older DuckDB versions install an older build).
  Guide: <https://gridpin.dev/from/pkg-engine/duckdb-geocoding>
- **A free geocoding API on your own machine.** `gridpin serve usa.bin` answers forward, reverse and batch
  requests over HTTP on localhost: no sign-up, no key, no rate limit. Guide: <https://gridpin.dev/from/pkg-engine/free-geocoding-api>
- **Offline address validation: check that an address exists.** Nothing is sent out. `gridpin exists spain.bin "Calle Gran Via 9999, Madrid"`
  answers `no` with the reason (`number_not_on_street`); `gridpin batch … --with exists` checks a whole list.
  Guide: <https://gridpin.dev/from/pkg-engine/address-validation>
- **Offline reverse geocoding at street level.** `g.reverse(lat, lon, 1)` returns the nearest indexed address with
  `distance_m`. Guide: <https://gridpin.dev/from/pkg-engine/reverse-geocoding>
- **Geocoding for AI agents with no API key.** `uvx gridpin-mcp` is an MCP server for offline geocoding.
  Guide: <https://gridpin.dev/from/pkg-engine/mcp-geocoding>
- **A geocoder built on Overture Maps data.** Overture Maps publishes addresses from national registries; GridPin turns
  each country's addresses into one file. Guide: <https://gridpin.dev/from/pkg-engine/overture-geocoder>

A geocoder written in Rust, both forward (address to coordinates) and reverse: the `gridpin` crate on crates.io is the
engine, and it reads one memory-mapped file per country.

Country guides: [Australia](https://gridpin.dev/from/pkg-engine/geocoding-australia), [Austria](https://gridpin.dev/from/pkg-engine/geocoding-austria), [Belgium](https://gridpin.dev/from/pkg-engine/geocoding-belgium), [Brazil](https://gridpin.dev/from/pkg-engine/geocoding-brazil), [Canada](https://gridpin.dev/from/pkg-engine/geocoding-canada), [Czechia](https://gridpin.dev/from/pkg-engine/geocoding-czechia), [Denmark](https://gridpin.dev/from/pkg-engine/geocoding-denmark), [Finland](https://gridpin.dev/from/pkg-engine/geocoding-finland), [France](https://gridpin.dev/from/pkg-engine/geocoding-france), [Germany](https://gridpin.dev/from/pkg-engine/geocoding-germany), [Italy](https://gridpin.dev/from/pkg-engine/geocoding-italy), [Mexico](https://gridpin.dev/from/pkg-engine/geocoding-mexico), [the Netherlands](https://gridpin.dev/from/pkg-engine/geocoding-netherlands), [New Zealand](https://gridpin.dev/from/pkg-engine/geocoding-new-zealand), [Norway](https://gridpin.dev/from/pkg-engine/geocoding-norway), [Poland](https://gridpin.dev/from/pkg-engine/geocoding-poland), [Portugal](https://gridpin.dev/from/pkg-engine/geocoding-portugal), [Serbia](https://gridpin.dev/from/pkg-engine/geocoding-serbia), [Spain](https://gridpin.dev/from/pkg-engine/geocoding-spain), [Switzerland](https://gridpin.dev/from/pkg-engine/geocoding-switzerland) and [the United States](https://gridpin.dev/from/pkg-engine/geocoding-usa).

If GridPin is useful to you, [a star on GitHub](https://github.com/gridpin/gridpin) helps other people find it.

In your language: [Español](https://github.com/gridpin/gridpin/blob/main/README.es.md) · [Português](https://github.com/gridpin/gridpin/blob/main/README.pt.md) · [Deutsch](https://github.com/gridpin/gridpin/blob/main/README.de.md) (machine translations of the quick start).

Three limits worth knowing before you build on this:

- **Reverse** returns the nearest *indexed* address — or a street-centroid
  approximation — together with `distance_m`. It is not a rooftop fix.
- **Speed:** exact lookups run at ~3,000/s, measured on the France sheet and a
  single arm64 laptop core. Typo-tolerant fuzzy matching is much slower (tens of
  ms/query) — use `geocode_many()` to batch.
- **Place names** (`<cc>_poi.bin`, one per country) are opt-in. Address lookup is the core product;
  the place names are younger and never override an exact address match.

- Country files & docs: <https://gridpin.dev/from/pkg-engine/docs>
- Quality benchmark, including where other geocoders score higher:
  <https://gridpin.dev/from/pkg-engine/bench>
- Source: <https://github.com/gridpin/gridpin>
- Issues: <https://github.com/gridpin/gridpin/issues>
- Engine license: Apache-2.0. Data files carry their own source licenses —
  see <https://github.com/gridpin/gridpin/blob/main/ATTRIBUTIONS.md>
