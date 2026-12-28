# GridPin

[![PyPI](https://img.shields.io/pypi/v/gridpin)](https://pypi.org/project/gridpin/)
[![crates.io](https://img.shields.io/crates/v/gridpin)](https://crates.io/crates/gridpin)
[![npm](https://img.shields.io/npm/v/gridpin)](https://www.npmjs.com/package/gridpin)
[![conda-forge](https://img.shields.io/conda/vn/conda-forge/gridpin)](https://anaconda.org/conda-forge/gridpin)
[![DuckDB community extension](https://img.shields.io/badge/DuckDB-community%20extension-fff000)](https://duckdb.org/community_extensions/extensions/gridpin_ext)
[![QGIS plugin](https://img.shields.io/badge/QGIS-plugin-589632)](https://plugins.qgis.org/plugins/gridpin_geocoder/)
[![MCP server](https://img.shields.io/badge/MCP-server-blue)](https://gridpin.dev/from/github/mcp-geocoding)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.23610378.svg)](https://doi.org/10.5281/zenodo.23610378)
[![CI](https://github.com/gridpin/gridpin/actions/workflows/ci.yml/badge.svg)](https://github.com/gridpin/gridpin/actions/workflows/ci.yml)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/17691/badge)](https://www.bestpractices.dev/projects/17691)
[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/gridpin/gridpin/blob/main/examples/colab_quickstart.ipynb)
[![Live demo](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://gridpin.streamlit.app)

**A free, open-source geocoder you run yourself — an offline alternative to a geocoding API. A country in a file, forward and reverse.**

In place of a hosted service: [a free geocoding API on your own machine](https://gridpin.dev/from/github/free-geocoding-api) · [address validation](https://gridpin.dev/from/github/address-validation) · [batch geocoding of a CSV or Excel list](https://gridpin.dev/from/github/geocode-csv) · [geocoding in QGIS without a web service](https://gridpin.dev/from/github/qgis-geocoding). New to the subject: [what geocoding is](https://gridpin.dev/from/github/what-is-geocoding).

![GridPin demo: typo-tolerant forward and reverse geocoding in the terminal](docs-public/demo.gif)

## Quick start

```console
$ pip install gridpin gridpin-mcp
$ gridpin-fetch fr    # France sheet, 365 MB, checked against the signed release; prints its path
```

```python
import gridpin
from gridpin_mcp import sheets

g = gridpin.Geocoder(str(sheets.download("fr")))  # no-op once the sheet is downloaded
g.geocode("1 rue de la Paix, Paris", 1)
```

No install: [try it in Colab](https://colab.research.google.com/github/gridpin/gridpin/blob/main/examples/colab_quickstart.ipynb)
— the Serbia sheet, forward, reverse and batch geocoding in five minutes.

Countries: `us` `ca` `de` `fr` `it` `es` `au` `mx` `nl` `pl` `br` `rs` `nz` `be` `cz` `pt` `dk` `ch` `no` `fi` `at` (`gridpin-fetch --list`). For AI agents there is an
MCP server — `claude mcp add gridpin -- uvx gridpin-mcp`, details in [mcp/README.md](mcp/README.md).
To ask an assistant about this repository itself, point it at `https://gitmcp.io/gridpin/gridpin` (MCP) or
[DeepWiki](https://deepwiki.com/gridpin/gridpin).
Everything after the download runs offline.

If GridPin is useful to you, [a star on GitHub](https://github.com/gridpin/gridpin) helps other people find it.

Task guides you can read here, as Markdown: [docs-public/guides](docs-public/guides/README.md).

In your language: [Español](README.es.md) · [Português](README.pt.md) · [Deutsch](README.de.md) (machine translations of the quick start).

**Ways to use it** — one engine and the same country files behind each:
[CLI](https://gridpin.dev/from/github/docs#get-started) ·
[spreadsheets (CSV)](https://gridpin.dev/from/github/geocode-csv) ·
[local Nominatim-compatible server](https://gridpin.dev/from/github/geocoding-server) ·
[Docker](https://gridpin.dev/from/github/docker-geocoding) ·
[Python](https://gridpin.dev/from/github/offline-geocoding-python) ·
[GeoPandas](https://gridpin.dev/from/github/geopandas-geocoding) ·
[R](https://gridpin.dev/from/github/r-geocoding) ·
[Node.js](https://gridpin.dev/from/github/docs#node) ·
[Flutter (Android, iOS)](https://gridpin.dev/from/github/flutter-geocoding) ·
[DuckDB](https://gridpin.dev/from/github/duckdb-geocoding) ·
[QGIS](https://gridpin.dev/from/github/docs#qgis) ·
[AI agents (MCP)](https://gridpin.dev/from/github/mcp-geocoding) ·
[LangChain](https://gridpin.dev/from/github/docs#langchain) ·
[SQLite and Datasette](https://gridpin.dev/from/github/sqlite-datasette-geocoding) ·
[polars](https://gridpin.dev/from/github/polars-geocoding) ·
[ClickHouse](https://gridpin.dev/from/github/docs#clickhouse) ·
[dbt](https://gridpin.dev/from/github/docs#dbt) ·
[NocoDB, Baserow and Grist](https://gridpin.dev/from/github/docs#tables) ·
[Google Sheets](https://gridpin.dev/from/github/docs#google-sheets) ·
[Benthos and Redpanda Connect](https://gridpin.dev/from/github/docs#streams) ·
[address suggestions in a web form](https://gridpin.dev/from/github/docs#suggest) ·
[search box on a web map (Leaflet, MapLibre)](https://gridpin.dev/from/github/map-search-own-geocoder) ·
[WebAssembly](https://gridpin.dev/from/github/docs#wasm) ·
[Home Assistant](https://gridpin.dev/from/github/docs#home-assistant) ·
[Obsidian](https://gridpin.dev/from/github/obsidian-geocode-notes) ·
[Node-RED](https://gridpin.dev/from/github/node-red-geocoding) ·
[photo captions](https://gridpin.dev/from/github/photo-captions-offline) ·
[Rust](https://gridpin.dev/from/github/docs#rust).
The whole list with what each one needs: [documentation](https://gridpin.dev/from/github/docs#ways).

[GridPin](https://gridpin.dev/from/github) is a free, open-source offline geocoder you run yourself, in place of a geocoding API: a country in a data file, memory-mapped and ready in milliseconds, with no server, no database import, and no network. It resolves addresses to coordinates (forward) and coordinates to the nearest indexed address (reverse — approximate: streets are indexed by centroid, so each result carries its `distance_m`). On a single arm64 laptop core, measured on the France sheet: exact address lookups run at ~3,000/s, reverse geocoding at ~1,800/s, and typo-tolerant fuzzy matching much slower — tens of milliseconds per query, so batch it across cores when you feed it messy input. The engine and every query run fully offline — not a byte of what you geocode leaves your machine; the only network step is you downloading a sheet yourself, and a downloaded sheet carries no query data. Because you compute results locally from openly licensed data, you may store them forever, which hosted geocoding APIs typically forbid. If you have considered self-hosting Nominatim (a beefy server, days of import) or an on-prem geocoder license, the alternative here is: download one file, open it on any laptop.

## Install

**CLI** — prebuilt binaries for Linux x86_64 (`x86_64-unknown-linux-gnu`),
macOS Apple Silicon (`aarch64-apple-darwin`) and Windows x86_64
(`x86_64-pc-windows-msvc`) are attached to every
[GitHub release](https://github.com/gridpin/gridpin/releases). Since v0.9.0 a release also has
static Linux builds that run on any distribution (`x86_64-unknown-linux-musl`,
`aarch64-unknown-linux-musl`) and `.deb` and `.rpm` packages for x86_64 and arm64.
Homebrew: `brew install gridpin/gridpin/gridpin`; Scoop: `scoop bucket add gridpin https://github.com/gridpin/scoop-gridpin`,
then `scoop install gridpin`. Other targets (Intel macOS, Windows arm) build from source:

```console
$ base=https://github.com/gridpin/gridpin/releases/download/v0.14.0
$ curl -fsSLO "$base/gridpin-aarch64-apple-darwin.tar.gz"
$ curl -fsSLO "$base/gridpin-release-signers"
$ curl -fsSLO https://dl.gridpin.dev/v0.14.0/attestation.json
$ curl -fsSLO https://dl.gridpin.dev/v0.14.0/attestation.json.sig
# the trust root comes from the OTHER channel — see "Verifying a release" for why
$ ssh-keygen -Y verify -f gridpin-release-signers -I gridpin-release \
    -n gridpin-g02 -s attestation.json.sig < attestation.json \
    || { echo "signature does not verify — STOP"; exit 1; }
$ want=$(python3 -c 'import json;print([a["sha256"] for a in json.load(open("attestation.json"))["assets"] if a["name"]=="gridpin-aarch64-apple-darwin.tar.gz"][0])')
$ test "$want" = "$(shasum -a 256 gridpin-aarch64-apple-darwin.tar.gz | cut -d' ' -f1)" \
    || { echo "archive does not match the signed attestation — STOP"; exit 1; }
$ tar xzf gridpin-aarch64-apple-darwin.tar.gz && sudo mv gridpin /usr/local/bin/
```

Yes, that is longer than `curl | tar`. Unpacking an archive runs its contents sooner or later, and
a checksum published beside the file it describes proves only that the download was not truncated —
whoever can replace one can replace both. The four extra lines are what makes it a check.

Or build from source with stable Rust: `cargo build --release --manifest-path gridpin/Cargo.toml`.

**Python** — `pip install gridpin`. This one
rests on PyPI's own integrity, not on the signature above: the attestation covers the artifacts we
publish ourselves. If you need the signed chain, take the wheel from the GitHub release and verify
it the same way as the CLI archive.

**DuckDB** — `INSTALL gridpin_ext FROM community;` then `LOAD gridpin_ext;`. The community
catalog builds and signs the extension itself, so that trust root is DuckDB's rather than ours.
It builds the current release for the current DuckDB lines: that takes **DuckDB 1.5.6 or newer**;
older DuckDB versions install an older build. Check what you got with
`SELECT extension_version FROM duckdb_extensions() WHERE extension_name = 'gridpin_ext';`.
When the catalog is unreachable, or for the current release on DuckDB 1.5.5, download
`gridpin_ext-<platform>.zip` from the releases page: it is built for DuckDB 1.5.5 only. It is a loadable
extension, so authenticate it before you load it — same three lines as the CLI archive above,
with `gridpin_ext-<platform>.zip` as the asset name:

```console
$ ssh-keygen -Y verify -f gridpin-release-signers -I gridpin-release \
    -n gridpin-g02 -s attestation.json.sig < attestation.json \
    || { echo "signature does not verify — STOP"; exit 1; }
$ want=$(python3 -c 'import json;print([a["sha256"] for a in json.load(open("attestation.json"))["assets"] if a["name"]=="gridpin_ext-osx_arm64.zip"][0])')
$ test "$want" = "$(shasum -a 256 gridpin_ext-osx_arm64.zip | cut -d' ' -f1)" \
    || { echo "extension does not match the signed attestation — STOP"; exit 1; }
```

Then unzip it and `LOAD` the extracted `gridpin_ext.duckdb_extension` in a `duckdb -unsigned`
session — keep
that basename, DuckDB derives the entry symbol from it.

## Examples

### CLI

```console
# forward: address -> coordinates, top 3 candidates
$ gridpin query france.bin "1 rue de la Paix Paris" -k 3

# reverse: coordinates -> nearest indexed address (approximate; each hit carries distance_m)
$ gridpin reverse france.bin 48.8686 2.3305

# batch: JSONL in ({"q": "..."} per line), JSONL out
$ gridpin batch france.bin queries.jsonl results.jsonl -k 1

# a spreadsheet: CSV or TSV in, the same file with gp_lat, gp_lon, gp_precision, ... out
$ gridpin batch usa.bin addresses.csv geocoded.csv
$ gridpin batch usa.bin orders.csv geocoded.csv --column "street,city,zip" --delimiter ";"

# a local geocoding server: own JSON API plus Nominatim-compatible /search and /reverse,
# and Google's format at /maps/api/geocode/json
$ gridpin serve usa.bin --port 8080

# an address already split into columns; your own place names; a file of coordinates
$ gridpin batch usa.bin clients.csv out.csv --columns street=Street,number=No,city=Town,region=State,postcode=ZIP
$ gridpin batch usa.bin orders.csv out.csv --aliases places.csv
$ gridpin batch usa.bin pings.csv out.csv --reverse

# the sheet as a table: CSV, JSONL, GeoJSON or GPX, the sheet's licence first
$ gridpin list usa.bin --street "Pennsylvania Ave NW" --city Washington
$ gridpin export rs.bin --all -o serbia.csv
$ gridpin sample es.bin --n 1000 --seed 7 -o test_addresses.csv
$ gridpin stats usa.bin -o coverage.geojson

# your own data beside the sheet
$ gridpin nearest clients.csv depots.csv --sheet usa.bin -o out.csv
$ gridpin join orders.csv zones.geojson -o out.csv
```

Every answer carries `match_level` (Esri's scale: `PointAddress`, `StreetAddress`, `StreetName`, `Locality`, ...) and `match_status`
(`M`, `T`, `U`) beside `precision` and `weak`. Details: [the sheet as a table](https://gridpin.dev/from/github/docs#sheet-table),
[your own data](https://gridpin.dev/from/github/docs#own-data), [moving off the Google Geocoding API](https://gridpin.dev/from/github/migrate-from-google-geocoding),
[Spark and Databricks](https://gridpin.dev/from/github/spark-geocoding). New commands and fields are in 0.9.0 and later.

### Python

```console
$ pip install gridpin
```

```python
import gridpin

g = gridpin.Geocoder("france.bin")
g.geocode("1 rue de la Paix Paris", 1)
g.reverse(48.8686, 2.3305, 1)
```

With pandas: `pip install "gridpin[pandas]"`, then `gridpin.sheets.fetch("us")`, `gridpin.geocode_df(df, "address", "us")` (or `df.gridpin.geocode(...)`) and `gridpin.reverse_df(df, "us")`; the `gp_*` columns are the same as in `gridpin batch` CSV and `gp_geocode_df` in R. `gridpin.sheets.list / path / verify / fetch` use the same cache and checks as `gridpin sheets`. Extras: `[pandas]`, `[geopy]`; without them the wheel still has no dependencies.

The wheel wraps the Rust engine directly (pyo3/maturin); on a single core, exact lookups run at ~3,000/s, while typo-heavy input is fuzzy-matched at tens of milliseconds per query — use `geocode_many()` to batch across cores.

### DuckDB

The `gridpin_ext` extension exposes five functions: `gridpin_load`, `gridpin_load_poi` (optional place names), `gridpin_reset`, `gridpin_geocode`, `gridpin_reverse`. One country per session — the loaded path may not change while it is loaded (a different path is an error, so a path column can never swap the index in the middle of a running query); to switch countries run `SELECT gridpin_reset();` (a standalone statement — it refuses to run inside a multi-row query) and load the new sheet. The loaded sheet is shared by every connection to the same database process: coordinate switches externally when several connections query concurrently.

```sql
LOAD gridpin_ext;
SELECT gridpin_load('france.bin');
SELECT gridpin_geocode(address)  FROM orders;
SELECT gridpin_reverse(lat, lon) FROM pings;
```

## Countries & data

A country in a file — most countries are a single file (a few regional datasets add a small companion file, and the optional place names are their own file). We call a country file a *sheet*, the full set an *atlas*, and a monthly data release *fresh sheets*.

All files are free; download only the file of the country your addresses are in (click its name).

| File | What's inside | Data license | Size |
|---|---|---|---|
| [`australia.bin`](https://dl.gridpin.dev/v0.14.0/australia.bin) | **Australia.** 11.92M addresses in all states and territories, including the external territories. Source: Overture / G-NAF (Geoscape Australia). | Open G-NAF EULA | 130&nbsp;MB |
| [`austria.bin`](https://dl.gridpin.dev/v0.14.0/austria.bin) | **Austria.** 2.51M addresses: every address with a house number in the edition of 2026-10-01. Source: Austrian address register (BEV). | CC BY 4.0 | 35&nbsp;MB |
| [`belgium.bin`](https://dl.gridpin.dev/v0.14.0/belgium.bin) | **Belgium.** 4.50M addresses in Flanders, Wallonia and Brussels; street names in Dutch, French and German. Source: Overture / BeST Address (FPS BOSA). | Modellicentie v1.0 · CC BY 4.0 · CC0 1.0 (per region) | 62&nbsp;MB |
| [`brazil.bin`](https://dl.gridpin.dev/v0.14.0/brazil.bin) | **Brazil.** 67.19M addresses in 26 states and the Federal District. Source: Overture / IBGE CNEFE 2022. | CC0 1.0 (IBGE public data) | 677&nbsp;MB |
| [`canada.bin`](https://dl.gridpin.dev/v0.14.0/canada.bin) | **Canada.** 16.94M addresses in all provinces and territories. Source: Overture / Statistics Canada NAR, Adresses Québec, Yukon. | open data (per source) | 183&nbsp;MB |
| [`czechia.bin`](https://dl.gridpin.dev/v0.14.0/czechia.bin) | **Czechia.** 3.02M addresses in all 14 regions; every house with both of its numbers (descriptive and orientation). Source: Overture / RÚIAN (ČÚZK). | CC BY 4.0 (ČÚZK conditions) | 52&nbsp;MB |
| [`denmark.bin`](https://dl.gridpin.dev/v0.14.0/denmark.bin) | **Denmark.** 2.62M addresses: every entrance in force on 2026-12-11. Source: Danish address register (DAR). | CC BY 4.0; sources named | 46&nbsp;MB |
| [`finland.bin`](https://dl.gridpin.dev/v0.14.0/finland.bin) | **Finland.** 1.89M addresses of completed buildings, in Finnish and Swedish, Åland included. Source: Finnish register of buildings (Syke Ryhti). | CC BY 4.0; sources named | 50&nbsp;MB |
| [`france.bin`](https://dl.gridpin.dev/v0.14.0/france.bin) | **France.** 26.1M addresses. Source: BAN, the national registry. | Licence Ouverte | 365&nbsp;MB |
| [`germany.bin`](https://dl.gridpin.dev/v0.14.0/germany.bin) | **Germany.** 22.84M addresses in 16 of 16 Länder; Bavaria without postcodes. Source: Overture / OpenAddresses, 15 Länder; Bavaria: LoD2 building models (LDBV); BNetzA postcode witness. | dl-de/by-2-0 · dl-de/zero-2-0 · CC BY 4.0 (per source) | 256&nbsp;MB |
| [`italy.bin`](https://dl.gridpin.dev/v0.14.0/italy.bin) | **Italy.** 25.9M addresses. Source: Overture / ANNCSU. | CC BY 4.0 | 247&nbsp;MB |
| [`mexico.bin`](https://dl.gridpin.dev/v0.14.0/mexico.bin) | **Mexico.** 14.14M addresses in all 32 states, from an address layer surveyed in 2009–2010. Source: Overture / INEGI address layer, Correos de México postal codes. | open data (per source) | 156&nbsp;MB |
| [`netherlands.bin`](https://dl.gridpin.dev/v0.14.0/netherlands.bin) | **Netherlands.** 9.9M addresses. Source: Overture / NGR (BAG). | Public Domain Mark 1.0 | 103&nbsp;MB |
| [`new-zealand.bin`](https://dl.gridpin.dev/v0.14.0/new-zealand.bin) | **New Zealand.** 2.43M addresses in all 16 regions and the Chatham Islands. Source: Overture / LINZ NZ Addresses. | CC BY 4.0 | 29&nbsp;MB |
| [`norway.bin`](https://dl.gridpin.dev/v0.14.0/norway.bin) | **Norway.** 2.61M addresses: the whole address register of 2026-12-19. Source: Norwegian cadastre address register (Kartverket). | CC BY 4.0 | 35&nbsp;MB |
| [`poland.bin`](https://dl.gridpin.dev/v0.14.0/poland.bin) | **Poland.** 8.63M addresses in all 16 voivodeships. Source: Overture / PRG address points (GUGiK). | no licence issued, free use; source named | 106&nbsp;MB |
| [`portugal.bin`](https://dl.gridpin.dev/v0.14.0/portugal.bin) | **Portugal.** 3.19M residential addresses, as of 2017; the seven-digit postcode answers its streets. Source: Overture / INE. | CC BY 4.0; sources named | 70&nbsp;MB |
| [`serbia.bin`](https://dl.gridpin.dev/v0.14.0/serbia.bin) | **Serbia.** 2.6M addresses. Source: Overture / RGZ. | data.gov.rs Terms | 32&nbsp;MB |
| [`spain.bin`](https://dl.gridpin.dev/v0.14.0/spain.bin) | **Spain.** 15.27M addresses in all 52 postal provinces, including Ceuta and Melilla. Source: Overture / CartoCiudad (IGN/CNIG). | CC BY 4.0 | 185&nbsp;MB |
| [`switzerland.bin`](https://dl.gridpin.dev/v0.14.0/switzerland.bin) | **Switzerland.** 2.47M addresses: every existing numbered building entrance on 2026-12-22, in all four languages. Source: Swiss register of building addresses (swisstopo). | swisstopo OGD terms; source named | 44&nbsp;MB |
| [`usa.bin`](https://dl.gridpin.dev/v0.14.0/usa.bin) | **United States.** 95.33M point addresses plus 34.52M points from address ranges, in 50 states and the District of Columbia. 7 states have address ranges only. Source: Overture / NAD + Census TIGER/Line. | open data (per source) | 1.45&nbsp;GB |
| [`au_poi.bin`](https://dl.gridpin.dev/v0.14.0/au_poi.bin) | **Australia, place names.** Optional add-on to `australia.bin`: places by name. Not needed to geocode addresses. Source: Overture Maps places. | CDLA-Permissive-2.0 · Apache-2.0 · CC0-1.0 (per source) | 149&nbsp;MB |
| [`at_poi.bin`](https://dl.gridpin.dev/v0.14.0/at_poi.bin) | **Austria, place names.** Optional add-on to `austria.bin`: places by name. Not needed to geocode addresses. Source: Overture Maps places. | CDLA-Permissive-2.0 · Apache-2.0 · CC0-1.0 (per source) | 69&nbsp;MB |
| [`be_poi.bin`](https://dl.gridpin.dev/v0.14.0/be_poi.bin) | **Belgium, place names.** Optional add-on to `belgium.bin`: places by name. Not needed to geocode addresses. Source: Overture Maps places. | CDLA-Permissive-2.0 · Apache-2.0 · CC0-1.0 (per source) | 81&nbsp;MB |
| [`br_poi.bin`](https://dl.gridpin.dev/v0.14.0/br_poi.bin) | **Brazil, place names.** Optional add-on to `brazil.bin`: places by name. Not needed to geocode addresses. Source: Overture Maps places. | CDLA-Permissive-2.0 · Apache-2.0 · CC0-1.0 (per source) | 543&nbsp;MB |
| [`ca_poi.bin`](https://dl.gridpin.dev/v0.14.0/ca_poi.bin) | **Canada, place names.** Optional add-on to `canada.bin`: places by name. Not needed to geocode addresses. Source: Overture Maps places. | CDLA-Permissive-2.0 · Apache-2.0 · CC0-1.0 (per source) | 182&nbsp;MB |
| [`cz_poi.bin`](https://dl.gridpin.dev/v0.14.0/cz_poi.bin) | **Czechia, place names.** Optional add-on to `czechia.bin`: places by name. Not needed to geocode addresses. Source: Overture Maps places. | CDLA-Permissive-2.0 · Apache-2.0 · CC0-1.0 (per source) | 43&nbsp;MB |
| [`dk_poi.bin`](https://dl.gridpin.dev/v0.14.0/dk_poi.bin) | **Denmark, place names.** Optional add-on to `denmark.bin`: places by name. Not needed to geocode addresses. Source: Overture Maps places. | CDLA-Permissive-2.0 · Apache-2.0 · CC0-1.0 (per source) | 48&nbsp;MB |
| [`fi_poi.bin`](https://dl.gridpin.dev/v0.14.0/fi_poi.bin) | **Finland, place names.** Optional add-on to `finland.bin`: places by name. Not needed to geocode addresses. Source: Overture Maps places. | CDLA-Permissive-2.0 · Apache-2.0 · CC0-1.0 (per source) | 40&nbsp;MB |
| [`fr_poi.bin`](https://dl.gridpin.dev/v0.14.0/fr_poi.bin) | **France, place names.** Optional add-on to `france.bin`: places by name, such as "Musée du Louvre, Paris". Not needed to geocode addresses. Source: Overture Maps places. | CDLA-Permissive-2.0 · Apache-2.0 · CC0-1.0 (per source) | 438&nbsp;MB |
| [`de_poi.bin`](https://dl.gridpin.dev/v0.14.0/de_poi.bin) | **Germany, place names.** Optional add-on to `germany.bin`: places by name. Not needed to geocode addresses. Source: Overture Maps places. | CDLA-Permissive-2.0 · Apache-2.0 · CC0-1.0 (per source) | 644&nbsp;MB |
| [`it_poi.bin`](https://dl.gridpin.dev/v0.14.0/it_poi.bin) | **Italy, place names.** Optional add-on to `italy.bin`: places by name. Not needed to geocode addresses. Source: Overture Maps places. | CDLA-Permissive-2.0 · Apache-2.0 · CC0-1.0 (per source) | 407&nbsp;MB |
| [`mx_poi.bin`](https://dl.gridpin.dev/v0.14.0/mx_poi.bin) | **Mexico, place names.** Optional add-on to `mexico.bin`: places by name. Not needed to geocode addresses. Source: Overture Maps places. | CDLA-Permissive-2.0 · Apache-2.0 · CC0-1.0 (per source) | 274&nbsp;MB |
| [`nl_poi.bin`](https://dl.gridpin.dev/v0.14.0/nl_poi.bin) | **Netherlands, place names.** Optional add-on to `netherlands.bin`: places by name. Not needed to geocode addresses. Source: Overture Maps places. | CDLA-Permissive-2.0 · Apache-2.0 · CC0-1.0 (per source) | 138&nbsp;MB |
| [`nz_poi.bin`](https://dl.gridpin.dev/v0.14.0/nz_poi.bin) | **New Zealand, place names.** Optional add-on to `new-zealand.bin`: places by name. Not needed to geocode addresses. Source: Overture Maps places. | CDLA-Permissive-2.0 · Apache-2.0 · CC0-1.0 (per source) | 26&nbsp;MB |
| [`no_poi.bin`](https://dl.gridpin.dev/v0.14.0/no_poi.bin) | **Norway, place names.** Optional add-on to `norway.bin`: places by name. Not needed to geocode addresses. Source: Overture Maps places. | CDLA-Permissive-2.0 · Apache-2.0 · CC0-1.0 (per source) | 43&nbsp;MB |
| [`pl_poi.bin`](https://dl.gridpin.dev/v0.14.0/pl_poi.bin) | **Poland, place names.** Optional add-on to `poland.bin`: places by name. Not needed to geocode addresses. Source: Overture Maps places. | CDLA-Permissive-2.0 · Apache-2.0 · CC0-1.0 (per source) | 116&nbsp;MB |
| [`pt_poi.bin`](https://dl.gridpin.dev/v0.14.0/pt_poi.bin) | **Portugal, place names.** Optional add-on to `portugal.bin`: places by name. Not needed to geocode addresses. Source: Overture Maps places. | CDLA-Permissive-2.0 · Apache-2.0 · CC0-1.0 (per source) | 46&nbsp;MB |
| [`rs_poi.bin`](https://dl.gridpin.dev/v0.14.0/rs_poi.bin) | **Serbia, place names.** Optional add-on to `serbia.bin`: places by name. Serbia has fewer places than other countries, as in Overture. Not needed to geocode addresses. Source: Overture Maps places. | CDLA-Permissive-2.0 · Apache-2.0 · CC0-1.0 (per source) | 16&nbsp;MB |
| [`es_poi.bin`](https://dl.gridpin.dev/v0.14.0/es_poi.bin) | **Spain, place names.** Optional add-on to `spain.bin`: places by name. Not needed to geocode addresses. Source: Overture Maps places. | CDLA-Permissive-2.0 · Apache-2.0 · CC0-1.0 (per source) | 268&nbsp;MB |
| [`ch_poi.bin`](https://dl.gridpin.dev/v0.14.0/ch_poi.bin) | **Switzerland, place names.** Optional add-on to `switzerland.bin`: places by name. Not needed to geocode addresses. Source: Overture Maps places. | CDLA-Permissive-2.0 · Apache-2.0 · CC0-1.0 (per source) | 80&nbsp;MB |
| [`us_poi.bin`](https://dl.gridpin.dev/v0.14.0/us_poi.bin) | **United States, place names.** Optional add-on to `usa.bin`: places by name. Not needed to geocode addresses. Source: Overture Maps places. | CDLA-Permissive-2.0 · Apache-2.0 · CC0-1.0 (per source) | 1.9&nbsp;GB |
| [`world_places.bin`](https://dl.gridpin.dev/v0.14.0/world_places.bin) | **Towns of every country.** Optional add-on to any country sheet: 2.88M towns and cities of every country by name, asked with `--also-after` when a row lies abroad. Not needed to geocode addresses. In the signed release set since 0.11.0. Source: Overture Maps divisions, from OpenStreetMap. | ODbL-1.0 | 390&nbsp;MB |

**Bavaria comes from building models and has no postcodes.** Its addresses are read from the 3D building
models (LoD2) of the Bavarian surveying office, which carry no postcode, so Bavarian answers have an empty
`postcode`. Give the town with a Bavarian address: a street and a postcode alone typically return a same-named
street elsewhere with low confidence.
Per-Land providers and licenses are in [ATTRIBUTIONS.md](ATTRIBUTIONS.md).

Since v0.10.0 every country has a file of place names (`<cc>_poi.bin`, see the table). Pass it and
the engine cascades automatically — address index first, POI only on weak results, exact
addresses never overridden: `gridpin query france.bin "Musée du Louvre, Paris" --poi fr_poi.bin`
or `gridpin.Geocoder("france.bin", poi="fr_poi.bin")`.

The cascade precedence, identical for free-form and structured input:

| Address answer | POI answer | Winner |
|---|---|---|
| confident (e.g. exact house match) | — (not consulted) | address |
| weak (city-level / low confidence / weak fuzzy) | more confident | POI, flagged `poi_layer` |
| weak | equal or less confident | address (ties keep the address) |
| empty | any hit | POI, flagged `poi_layer` |
| empty | empty / no layer loaded | empty |

Structured input feeds EVERY provided token to the POI escalation, joined in the canonical
`street number postcode city` order — a number is often part of a place name ("Studio 54"). The
two input styles agree on the winner for address resolution and for POIs whose tokens are in that
canonical order. They can differ only when the fields you supply reorder the words of an
order-sensitive POI *name* (splitting "54 Studio" into `street:"studio", number:"54"` re-forms it as
"Studio 54"); pass such a query as free-form to keep the original word order.

Sizes are for v7 builds (August 2026; Germany repacked 2026-09-10; Spain added 2026-09-28; Brazil added 2026-10-11; the United States added 2026-10-24; Canada added 2026-10-31; Mexico added 2026-11-02; Australia added 2026-11-06; Poland, New Zealand and Bavaria added 2026-11-22; Belgium added 2026-11-29; Czechia added 2026-12-05; Portugal added 2026-12-15; Austria, Denmark, Finland, Norway and Switzerland added 2026-12-27); the exact byte sizes are checked against a pinned source of truth in CI. A sheet is smaller than its own raw source: France's registry download is an 885 MB gzip that unpacks to 4.9 GB of CSV, while the finished sheet — the same 26.1M addresses plus every index (typo automata, spatial cells, ranking) — is 365 MB, ready to query.

The matching `SHA256SUMS` manifest (covering the
engine binary and every sheet) is on the [GitHub release](https://github.com/gridpin/gridpin/releases).
Subscribers fetch fresh monthly builds from a keyed URL instead — see
[gridpin.dev/docs](https://gridpin.dev/from/github/docs).

## Quality

GridPin is built for addresses as people type them — typos, shortened street types, missing
commas, the town written first. Share of queries whose first answer lands within 150 m of an
independent reference coordinate (empty answers count as misses):

| Query set | Rows | GridPin | Photon | Nominatim |
|---|---:|---:|---:|---:|
| Australia · distorted addresses | 2,000 | **74.6%** | 50.6% | 42.2% |
| Australia · radio sites (as recorded) | 1,000 | **65.8%** | 25.2% | 13.0% |
| Austria · distorted addresses | 2,000 | **96.5%** | 86.9% | 68.3% |
| Austria · charging stations, defibrillators, playgrounds (as recorded) | 1,000 | **91.0%** | 80.9% | 45.4% |
| Belgium · distorted addresses | 2,000 | **91.5%** | 79.2% | 53.5% |
| Belgium · antenna sites, car-sharing stations, pickup points (as recorded) | 1,000 | **87.1%** | 80.5% | 72.2% |
| Brazil · distorted addresses | 2,376 | **21.0%** | 19.8% | 9.6% |
| Brazil · health-facility register (as typed) | 1,000 | **36.8%** | 28.2% | 20.7% |
| Canada · distorted addresses | 2,785 | **56.1%** | 45.2% | 32.7% |
| Canada · radio-station sites (as recorded) | 1,000 | **39.5%** | 39.3% | 25.2% |
| Czechia · distorted addresses | 2,000 | **79.5%** | 75.2% | 54.9% |
| Czechia · charging stations and shops (as recorded) | 1,000 | **66.9%** | 65.9% | 61.1% |
| Denmark · distorted addresses | 2,000 | **93.8%** | 83.7% | 59.1% |
| Denmark · fuel stations (as recorded) | 1,000 | **96.6%** | 92.1% | 84.9% |
| Finland · distorted addresses | 2,000 | **76.8%** | 56.1% | 46.5% |
| Finland · sports halls (as recorded) | 1,500 | **91.5%** | 76.2% | 73.5% |
| Germany · distorted addresses | 2,000 | **82.1%** | 46.9% | 15.8% |
| Germany · clean addresses | 2,000 | **82.8%** | 83.2% | 81.2% |
| Mexico · distorted addresses | 2,000 | **24.1%** | 13.8% | 7.7% |
| Mexico · cultural venues (as recorded) | 1,000 | **28.0%** | 17.3% | 10.2% |
| New Zealand · distorted addresses | 2,000 | **84.0%** | 79.4% | 59.5% |
| New Zealand · polling places (as recorded) | 1,000 | **88.8%** | 70.2% | 25.6% |
| Norway · distorted addresses | 2,000 | **94.6%** | 84.5% | 48.0% |
| Norway · defibrillators, shared cars and bikes (as recorded) | 1,000 | **94.4%** | 91.2% | 80.3% |
| Poland · distorted addresses | 3,104 | **44.3%** | 37.0% | 14.7% |
| Poland · base-station sites (as recorded) | 1,000 | **67.5%** | 44.7% | 31.0% |
| Portugal · distorted addresses | 2,000 | **43.6%** | 27.9% | 15.2% |
| Portugal · fuel stations, chargers and parcel lockers (as recorded) | 1,000 | **38.3%** | 36.3% | 25.4% |
| Spain · distorted addresses | 1,590 | **34.7%** | 29.6% | 20.8% |
| Switzerland · distorted addresses | 2,000 | **95.0%** | 92.0% | 83.9% |
| Switzerland · bike stations and public places (as recorded) | 1,000 | **96.5%** | 92.5% | 79.9% |
| United States · distorted addresses | 3,655 | **37.7%** | 28.5% | 24.3% |
| United States · historic-places register (as recorded) | 1,000 | **67.3%** | 38.9% | 52.3% |

*Distorted* means each real address was changed by one fixed mechanical rule, with the reference
coordinate kept byte for byte. On German and Spanish distorted addresses GridPin leads both services;
on Brazilian distorted addresses GridPin and Photon are level, both well ahead of Nominatim; on clean
German addresses GridPin and Photon are level (p=0.6691367 — not proof of parity). We show the sets
where GridPin leads or is level; on clean Spanish addresses (51.0% vs 43.9%) and on the schools of the Canary Islands (39.5% vs 24.5%) Photon leads; on clean Brazilian
addresses Photon leads too; on clean Canadian addresses Photon leads (59.1% vs 57.7%; Nominatim 57.2%); on clean Mexican addresses GridPin leads (29.4% vs Photon 15.9%, Nominatim 10.1%). Counts, paired tests and data fingerprints for every set are in
[docs-public/BENCHMARK.md](docs-public/BENCHMARK.md); the summary lives on the
[test bench page](https://gridpin.dev/from/github/bench).

**Compatibility.** GridPin answers in the Photon API format, forward and reverse (the reverse
endpoint is implemented since 2026-08-06). On the external geocoder-tester suite — a compatibility
fixture set, not an accuracy oracle — the full official Alsace numbered-address file passes
**230/285** (2026-08-07; 0 → 173 → 208 → 230 as the adapter matured).

Two more axes where the comparison is not close: **speed** — ~3,000 exact lookups per second on a
single arm64 core, with no network round-trip — and **cost and privacy**: no per-query fee at any
volume, and not one query leaves your machine.

CI runs `cargo test` on three operating systems, plus a public smoke test that builds a tiny Monaco
sheet from an OSM extract and runs live queries against it.

## Works with

Each of these has a worked example in the docs, run against a published release:

- [GeoPandas](https://gridpin.dev/from/github/geopandas-geocoding) — `geopandas.tools.geocode` and `reverse_geocode` take `gridpin.geopy.GridPin` as the provider (`pip install "gridpin[geopy]"`).
- [geopy](https://github.com/geopy/geopy) — `GridPin` is a geopy-style geocoder: `geocode`, `reverse`, `Location` results.
- [DuckDB](https://gridpin.dev/from/github/duckdb-geocoding) — the `gridpin_ext` extension: geocoding inside a SQL query.
- [QGIS](https://gridpin.dev/from/github/qgis-geocoding) — a plugin that geocodes a layer without a web service.

## How it works

A country sheet is a single self-contained index file designed to be memory-mapped: opening it is effectively instant, there is no import into a database and no daemon to keep warm, and the first query returns in milliseconds from a cold start. Inside the file, sections are laid out for lazy access: an FST over the normalized lexicon for exact and prefix matching, spatial cells for reverse lookup and proximity ranking, typo automata for bounded-edit-distance fuzzy matching, and optional ML sections for query parsing and candidate ranking. The engine touches only the pages a query needs, which is why lookups stay in the millisecond range even on modest hardware.

Country-specific behavior lives in the data, not the binary. Normalization and parsing rule tables ship inside the sheet itself as a dedicated section, so a monthly data release can fix a country's quirks — abbreviations, renamed streets, administrative reshuffles — without an engine upgrade; engine and data are versioned independently. This repository contains the public parts: the Rust engine and CLI, the Python bindings, the DuckDB extension, the data pipeline (DuckDB SQL under `prep/`), and the docs. The rule tables (shipped inside paid data files), the evaluation corpora, and the ML training code are private.

## Verifying a release

Every release is covered by one signed attestation. The signature spans the **asset graph** — the
sheets, the binaries and this checker, each by size and two hashes. It does **not** cover
`SHA256SUMS` itself: that file lists the proofs, so it cannot be inside them. The checksums are
still pinned, because every line in them must match the signed graph — but the authority is the
attestation, not the checksum file. Two properties make the check worth anything, and
both are about **order and source**, not about running more commands.

**The trust root never comes from the channel it checks.** `gridpin-release-signers` (the public
half of the signing key) and `verify_release.py` come from the **GitHub release**; the data files
and the proofs come from `dl.gridpin.dev`. Whoever controls one channel cannot hand you both a
forged file and the key that blesses it.

**Nothing you downloaded runs until it has been authenticated.** `verify_release.py` is an ordinary
Python program: running it first and checking signatures afterwards would mean executing an
untrusted download. Steps 3–5 below use only `ssh-keygen` and `shasum`, which you already trust,
and only step 6 runs our code.

```bash
mkdir gridpin-v0.14.0 && cd gridpin-v0.14.0
mkdir trust data          # two directories on purpose: the checker never sits in what it checks
gh_base=https://github.com/gridpin/gridpin/releases/download/v0.14.0

# 1. TRUST ROOT — from GitHub, never from the download host
curl -fsSL -o trust/gridpin-release-signers "$gh_base/gridpin-release-signers"
curl -fsSL -o trust/verify_release.py       "$gh_base/verify_release.py"

# 2. Data and proofs — from the download host
for f in france.bin italy.bin netherlands.bin serbia.bin germany.bin fr_poi.bin spain.bin \
         brazil.bin usa.bin canada.bin mexico.bin australia.bin poland.bin new-zealand.bin \
         au_poi.bin br_poi.bin ca_poi.bin de_poi.bin es_poi.bin it_poi.bin mx_poi.bin \
         nl_poi.bin nz_poi.bin pl_poi.bin rs_poi.bin us_poi.bin belgium.bin be_poi.bin \
         world_places.bin czechia.bin cz_poi.bin portugal.bin pt_poi.bin denmark.bin switzerland.bin \
         norway.bin finland.bin austria.bin dk_poi.bin ch_poi.bin no_poi.bin fi_poi.bin \
         at_poi.bin \
         SHA256SUMS attestation.json attestation.json.sig; do
  curl -fsSL -o "data/$f" "https://dl.gridpin.dev/v0.14.0/$f"
done

# 3. The key is the one published below — compare by eye, before anything else
ssh-keygen -lf trust/gridpin-release-signers
#    expected: SHA256:Y1Q/c9oMgST5VkyU78Py/XM5QiQP8KXwe0fopZA+YXA

# 4. The attestation really is signed by that key (system ssh-keygen, not our code)
ssh-keygen -Y verify -f trust/gridpin-release-signers -I gridpin-release \
           -n gridpin-g02 -s data/attestation.json.sig < data/attestation.json \
  || { echo "signature does not verify — STOP"; exit 1; }

# 5. The checker you downloaded is the one that signature covers.
#    Its expected hash comes out of the attestation you just authenticated.
want=$(python3 -c 'import json;print([a["sha256"] for a in json.load(open("data/attestation.json"))["assets"] if a["name"]=="verify_release.py"][0])')
test "$want" = "$(shasum -a 256 trust/verify_release.py | cut -d" " -f1)" \
  || { echo "checker does not match the signed attestation — STOP"; exit 1; }

# 6. Only now run it, from outside the directory it judges.
python3 trust/verify_release.py --dir data --channel r2 \
        --allowed-signers trust/gridpin-release-signers \
        --expected-public-sha <commit from release notes>
```

Expected output: `OK: owner signature verified; N assets, checksums and attestation agree`.
Any other exit code means **do not use the files**.

Step 3 is the one thing a machine cannot do for you. The published fingerprint is

```
SHA256:Y1Q/c9oMgST5VkyU78Py/XM5QiQP8KXwe0fopZA+YXA
```

If it ever differs and no signed announcement explains the change, stop and write to
contact@gridpin.dev.

## Data licensing & attribution

The engine is Apache-2.0. Each sheet carries the license of its source data:

- **Australia** — "Incorporates or developed using G-NAF © Geoscape Australia licensed by the Commonwealth of Australia under the Open Geo-coded National Address File (G-NAF) End User Licence Agreement." Adapted by GridPin. That licence does not allow using this data to compile addresses for sending mail unless each address is verified against a second source.
- **Austria** — © Österreichisches Adressregister, Stichtagsdaten vom 01.10.2026, Bundesamt für Eich- und Vermessungswesen ([BEV](https://data.bev.gv.at)), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Adapted by GridPin (reformatted and indexed: full names of places, one point per address, coordinates converted to WGS84); place reference from GeoNames (CC BY 4.0). Provided as is, without warranties; recipients must keep this source statement.
- **Belgium** — Bron: Digitaal Vlaanderen (Adressenregister, Modellicentie voor gratis hergebruik v1.0). Source : Service public de Wallonie (SPW) - ICAR - Points d'adresses (2026-11-25), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Brussels address register, Paradigm, CC0 1.0. Compiled as BeST Address by FPS BOSA, via Overture/OpenAddresses. Adapted by GridPin (normalized, filtered and re-keyed; names of the other national languages added); postal place names from GeoNames (CC BY 4.0).
- **Brazil** — IBGE, CNEFE 2022, via Overture/OpenAddresses; public data, labelled CC0 by Overture. Address normalization applied.
- **Canada** — Statistics Canada National Address Register under the [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/terms-conditions/open-licence) (required notice: "Adapted from Statistics Canada, National Address Register, 2024. This does not constitute an endorsement by Statistics Canada of this product."); Adresses Québec (MRNF) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); Yukon civic addresses under the [Open Government Licence – Yukon](https://yukon.ca/en/your-government/open-government/open-government-licence-yukon) ("Contains information licensed under the Open Government Licence – Yukon"); all via Overture/OpenAddresses; settlement names from GeoNames (CC BY 4.0).
- **Czechia** — © ČÚZK, 2026. RÚIAN address points (state of 2026-10-31), Český úřad zeměměřický a katastrální, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) under the [ČÚZK conditions for the provision of spatial data](https://cuzk.gov.cz/Predpisy/Podminky-poskytovani-prostor-dat-a-sitovych-sluzeb/Podminky-poskytovani-prostorovych-dat-CUZK.aspx), via Overture and the ČÚZK address file. Adapted by GridPin (joined by address code, re-keyed, extra rows per house number form and per part of the municipality); settlement names from GeoNames (CC BY 4.0).
- **Denmark** — Contains data from Danmarks Adresseregister (DAR) and DAGI, DMI, Kort og Grunddata (formerly Klimadatastyrelsen), December 2026, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), via [Datafordeleren](https://datafordeler.dk). Adapted by GridPin (entrances in force selected, normalized, re-keyed, coordinates converted to WGS84, second names and spellings added); place names from GeoNames (CC BY 4.0). Provided as is, no endorsement.
- **Finland** — Contains data from Ryhti, the built environment information system of the Finnish Environment Institute ([Syke](https://www.syke.fi)): addresses of completed buildings, December 2026, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Lähde: Syke Ryhti. Adapted by GridPin (buildings in use selected, one point per address, normalized, re-keyed, coordinates converted to WGS84, Swedish names and second names of places added); municipality names from Statistics Finland (CC BY 4.0), place names from GeoNames (CC BY 4.0). Provided as is, no endorsement; the publisher does not warrant the data.
- **France** — BAN, under [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/).
- **Germany** — the surveying offices of 15 Länder via Overture, each under its own licence (mostly [Datenlizenz Deutschland – Namensnennung 2.0](https://www.govdata.de/dl-de/by-2-0)); the per-Land list with the attribution lines is in [ATTRIBUTIONS.md](ATTRIBUTIONS.md). Bavaria: Bayerische Vermessungsverwaltung – www.geodaten.bayern.de, 3D building models (LoD2), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); no postcodes.
- **Italy** — ANNCSU via Overture/OpenAddresses, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- **Mexico** — "Fuente: INEGI, Vectorial de localidades amanzanadas y números exteriores (actualización 2009-2010), via AddressForAll"; postal codes: Correos de México (Libre Uso MX). GridPin's sheet is a derived work, not an INEGI product, and INEGI does not endorse it.
- **Netherlands** — Nationaal Georegister (BAG) via Overture, under [Public Domain Mark 1.0](https://creativecommons.org/publicdomain/mark/1.0/).
- **New Zealand** — "Contains data sourced from the LINZ Data Service licensed for reuse under CC BY 4.0." Toitū Te Whenua Land Information New Zealand (LINZ), NZ Addresses, via Overture/OpenAddresses, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Adapted by GridPin (normalized, filtered and re-keyed); place reference from GeoNames (CC BY 4.0).
- **Norway** — Contains data from "Matrikkelen – Adresse" (the Norwegian cadastre) and "Sentralt stedsnavnregister", © [Kartverket](https://www.kartverket.no), December 2026, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Modified by GridPin (normalized, re-keyed, second names and spellings added); names of municipalities from Statistics Norway (KLASS); place reference from GeoNames (CC BY 4.0). A private copy provided as is, not the official register; no endorsement.
- **Poland** — "Source: Państwowy Rejestr Granic (PRG), address points, Główny Urząd Geodezji i Kartografii (GUGiK), geoportal.gov.pl." Adapted by GridPin. No licence is issued for this data and it is free to use; the law requires naming the source ([Prawo geodezyjne i kartograficzne](https://isap.sejm.gov.pl/isap.nsf/DocDetails.xsp?id=WDU19890300163), art. 40c(3)). Known houses are derived from Overture places (CDLA-Permissive-2.0, Apache-2.0, CC0-1.0).
- **Portugal** — Fonte: Instituto Nacional de Estatística, IP – Portugal (Base Nacional de Moradas, 2017), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), via OpenAddresses and Overture. Parishes and municipalities: Fonte: Direção-Geral do Território (DGT), CAOP 2025, CC BY 4.0. Adapted by GridPin (normalized, filtered, re-keyed, abbreviations written out, parishes and municipalities added from CAOP); place names from GeoNames (CC BY 4.0). The address data are the residential addresses of 2017.
- **Serbia** — RGZ address register ([data.gov.rs](https://data.gov.rs/sr/datasets/adresni-registar/)) via Overture release 2026-06-17.0, under the [Serbian licence for open data](https://data.gov.rs/sr/terms/); settlement-name aliases from GeoNames (CC BY 4.0).
- **Spain** — "Obra derivada de CartoCiudad CC-BY 4.0 scne.es" (Instituto Geográfico Nacional / CNIG) via Overture/OpenAddresses, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); address normalization applied.
- **Switzerland** — Contains data from the Official directory of building addresses (Amtliches Verzeichnis der Gebäudeadressen), © Federal Office of Topography [swisstopo](https://www.swisstopo.admin.ch/en/official-directory-of-building-addresses), December 2026, under the [terms of use for free geodata](https://www.swisstopo.admin.ch/en/terms-of-use-free-geodata-and-geoservices). Adapted by GridPin (reformatted, re-keyed, coordinates converted to WGS84, second names and spellings added); place names from GeoNames (CC BY 4.0). Provided as is, without warranties; recipients must keep this source statement.
- **United States** — National Address Database (USDOT) and 19 state and county open datasets via Overture/OpenAddresses, each under its own permissive licence (U.S. Government work, CC0, PDDL, CC BY 4.0, open-data terms — listed per source in the sheet manifest); address ranges from U.S. Census Bureau TIGER/Line 2025 (U.S. Government work); postal codes from GeoNames (CC BY 4.0).
- **Place names** — Overture places, mixed permissive: CDLA-Permissive-2.0 (Meta, Microsoft, …), Apache-2.0 (Foursquare), CC0-1.0 (AllThePlaces).

Per the [Overture attribution page](https://docs.overturemaps.org/attribution/), addresses are not one blanket license — each national source carries its own. Consult your own counsel before commercial redistribution.

All of these licenses let you **store geocoding results indefinitely**. This is a real difference from hosted APIs: Google's terms forbid storing results and allow caching coordinates for at most 30 days, and Mapbox charges roughly 7.5× for permanent storage — at list prices of about $3,550 (Google) to $4,500 (Mapbox) per million requests per month before you even ask to keep the output (List prices as of 2026-08, 1M requests/month; see the linked provider terms). With GridPin the computation happens on your hardware, so the results are yours from the start. The grid is ours. The pin is yours.

This also matters for GDPR: the addresses you geocode are often customer data, and with GridPin they never leave your infrastructure.

## Status & roadmap

**v0.14.0: Denmark, Switzerland, Norway, Finland and Austria. Client update required.**

- **Austria** — `austria.bin`, 35 MB, 2.51M addresses from the Austrian address register (BEV). Every address with a house number in the edition of 2026-10-01; the register is published twice a year.
- **Denmark** — `denmark.bin`, 46 MB, 2.62M addresses from the Danish address register (DAR). Every entrance in force on 2026-12-11, taken from the register itself.
- **Finland** — `finland.bin`, 50 MB, 1.89M addresses from the Finnish register of buildings (Syke Ryhti). The addresses of completed buildings on 2026-12-23, in Finnish and Swedish, Åland included.
- **Norway** — `norway.bin`, 35 MB, 2.61M addresses from the address register of the Norwegian cadastre (Kartverket). Every address of the register on 2026-12-19; Bokmål and Nynorsk forms of a street are read alike.
- **Switzerland** — `switzerland.bin`, 44 MB, 2.47M addresses from the Swiss register of building addresses (swisstopo). Every existing numbered building entrance on 2026-12-22, in all four languages.
- **Czechia** — `czechia.bin`, 52 MB, 3.02M addresses from Overture / RÚIAN (ČÚZK). The same addresses; a postcode and a town written first now hold the answer in that town. Download the file again.
- `fr_poi.bin`, `au_poi.bin`, `br_poi.bin`, `ca_poi.bin`, `de_poi.bin`, `es_poi.bin`, `it_poi.bin`, `mx_poi.bin`, `nl_poi.bin`, `nz_poi.bin`, `pl_poi.bin`, `rs_poi.bin`, `us_poi.bin`, `be_poi.bin`, `cz_poi.bin`, `pt_poi.bin` — rebuilt from Overture places 2026-12-16.0 without permanently closed places.
- `dk_poi.bin` — the places of Denmark (Overture places), asked when the address answer is weak (`--poi`).
- `ch_poi.bin` — the places of Switzerland (Overture places), asked when the address answer is weak (`--poi`).
- `no_poi.bin` — the places of Norway (Overture places), asked when the address answer is weak (`--poi`).
- `fi_poi.bin` — the places of Finland (Overture places), asked when the address answer is weak (`--poi`).
- `at_poi.bin` — the places of Austria (Overture places), asked when the address answer is weak (`--poi`).
- **Server:**
  - `POST /v1/geocode` and JSONL lines of `gridpin batch` read the same field names (`state`, `zip`, `town`), and JSONL reads `region` and answers as the server does.
- **Engine and output:**
  - `gridpin batch` reads a plain list of addresses (`.txt`, or `--format list`) and a table without a header (`--no-header`, columns named by number).
  - `--columns "Street,City,State,ZIP"` works as written: `town`, `state`, `province`, `zip` and `postal_code` are read as fields, and a refusal prints the command that works.
  - `exists`: a state or province written in full after the town ("Chicago, Illinois") is no longer taken for another town.
  - `gridpin batch --with exists` writes `no` / `empty` for an address that was not found, instead of blank cells.
  - Every country: a floor or a flat after the house ("2e étage", "3. Stock", "Level 2", "bus 3") is no longer read as the house number, in answers and in `exists`; a postcode and a town may stand first.
  - Denmark: floor and door after the number ("2. tv"), short street types ("Vesterg.", "Granv."), village before the postcode, "å" typed as "aa".
  - Switzerland: canton after the town, entrances after a dot ("31.1"), a street in one word or two, umlauts typed as "ue", "ae", "oe", four languages.
  - Norway: Bokmål and Nynorsk street types as one family, farm numbers ("65/21"), flats ("H0201"), names typed without å, ø, æ.
  - Finland: stairway and flat after the number ("5 A 12"), Finnish and Swedish street and town names, a street in one word or two.
  - Austria: staircase, floor and door ("45/3/12", "Stiege 2 Tür 14"), districts of Vienna, street types in any spelling, lines without a house number.
  - Czechia: a line that starts with the postcode and the town no longer answers with a house in another town.
  - Venice: "San Marco 5217, Venezia" finds the house of the district without the word "Sestiere"; before, a street on the mainland answered.
  - A line without an answer costs up to half the processor time it did on the Norwegian sheet; the answers are the same.
  - Places files leave out permanently closed places and weigh same-named neighbours when a town has several records of one name.
- The other address sheets are byte for byte those of v0.13.0.

**v0.13.0: Portugal, and a Bing Maps compatible route. Client update required.**

- **Portugal** — `portugal.bin`, 70 MB, 3.19M addresses from Overture / INE (addresses of 2017). Residential addresses of 2017; the seven-digit postcode answers its streets.
- `pt_poi.bin` — the places of Portugal (Overture places), asked when the address answer is weak (`--poi`).
- **Server:**
  - `gridpin serve` answers the Bing Maps Locations format (`/REST/v1/Locations`): a client written for Bing Maps points at the server and keeps its code.
  - The Nominatim dialect keeps `place_id` within a signed 32-bit integer: GeoPulse and other clients with an `int` field read the answers.
- **Engine and output:**
  - Portugal: the rules of the sheet — the seven-digit postcode («1100-048», with a space or without the dash), floor and side after the number, «nº», an institution before the street and «Portugal» at the end read away.
  - Portugal: a line with a postcode and no house number answers its street under that postcode.
  - United States: a city repeated after the street («…RD CHARLOTTE NC, CHARLOTTE, NC») and a street of the neighbouring town taken from address ranges no longer move the answer kilometres away.
- **Integrations:**
  - The crate on docs.rs carries guides: quick start, common tasks, answers, country files.
- The other address sheets are byte for byte those of v0.12.0.

**v0.12.0: Czechia, and GridPin inside Flutter apps. Client update required.**

- **Czechia** — `czechia.bin`, 52 MB, 3.02M addresses from Overture / RÚIAN (ČÚZK). Every house with both of its numbers (descriptive and orientation).
- `cz_poi.bin` — the places of Czechia (Overture places), asked when the address answer is weak (`--poi`).
- **Engine and output:**
  - Czechia: the rules of the sheet — a house by either of its two numbers («1224/2»), «Praha 1» answered as the city, the «PSČ» and «č.p.» labels and «Česká republika» at the end read away.
  - `gridpin slice`: a cut-out of a city knows the names the source gives its parts («…, Beograd» inside the Belgrade slice).
  - `gridpin build --places` takes `--rules` and `--meta` (the passport's country, e.g. `world`) and refuses `--model`, `--rank` and `--mark` instead of dropping them.
- **Integrations:**
  - `gridpin` for Flutter on pub.dev: geocode and reverse inside an Android or iOS app, the sheet shipped as an asset.
  - The R package and the Node module build on Windows again (Rust 1.100 links `synchronization`).
  - Raycast extension: a new Sheets Folder takes effect at once.
  - The README in Spanish, Portuguese and German (machine translation; the English one governs).
  - `cargo binstall gridpin` takes the release archive instead of compiling.
- The other address sheets are byte for byte those of v0.11.0.

**v0.11.0: Belgium, and a server that says nothing instead of a doubtful address. Client update required.**

- **Belgium** — `belgium.bin`, 62 MB, 4.50M addresses from Overture / BeST Address (FPS BOSA). Flanders, Wallonia and Brussels; street names in Dutch, French and German.
- `be_poi.bin` — the places of Belgium (Overture places), asked when the address answer is weak (`--poi`).
- `world_places.bin` — the towns of every country (Overture divisions, from OpenStreetMap; ODbL), opened beside a country sheet with `--also-after`: a town the country sheet lacks is answered from it. Now in the signed set.
- **Server:**
  - `gridpin serve --no-weak`: a weak answer or the nearest door is answered as «not found» on every address route.
  - `gridpin serve` stops on SIGTERM and SIGINT: at once when idle, after the requests in flight end otherwise (25 s at most).
  - A TLS handshake sent to the plain-HTTP server is refused at once and logged.
  - The Mapbox v5 route also answers a path with a slash after `.json`, as geopy's `MapBox` asks it.
- **Engine and output:**
  - `same` and `match`: a line that names no town or postcode confirms no house (`no_place`).
  - `same`, `match` and `gridpin-pro dedupe`: one number with another suffix written («14ter» and «14», «6B» and «6») is two doors, not one house.
  - United States: a line left without a house is read again — without the unit, with the ZIP in place of the town, with the street type added.
  - Belgium: the rules of the sheet (postal name after the house, villages under their own names) and town names in English («Brussels», «Antwerp», «Ghent»).
  - `gridpin extract`: the found text starts at the address, not at the word before it.
- **Integrations:**
  - `offline-address-check` on PyPI.
  - `gridpin-orchestrators` on PyPI (Airflow, Dagster, Prefect).
  - `gridpin-photos` on PyPI.
  - Raycast extension «GridPin Offline Geocoder», calling the installed `gridpin`.
  - Node-RED node published under the name `@gridpin/node-red-gridpin`.
  - Helm chart: its version on Artifact Hub follows the engine.
- The other address sheets are byte for byte those of v0.10.0.

**v0.10.0: Poland, New Zealand, Bavaria and places for every country. Client update required.**

- **New Zealand** — `new-zealand.bin`, 29 MB, 2.43M addresses from LINZ NZ Addresses. All 16 regions and the Chatham Islands; the register has no postcodes.
- **Poland** — `poland.bin`, 106 MB, 8.63M addresses from the PRG address points (GUGiK). All 16 voivodeships, village addresses without a street included.
- **Germany: Bavaria added** — `germany.bin`, 256 MB, 22.84M addresses from Overture and the LoD2 building models of the Bavarian surveying office. All 16 Länder; Bavaria has no postcodes.
- `fr_poi.bin` — the places of France, rebuilt; every other country now has its own `<cc>_poi.bin` (Overture places 2026-10-21.0), asked when the address answer is weak (`--poi`).
- `br_cep.tsv.gz` — Brazil CEP layer: an eight-digit CEP answers its street, town and state (`--postcode-layer`).
- **Server:**
  - Photon format: `/photon/api`, `/photon/reverse`.
  - Pelias format: `/pelias/v1/search`, `autocomplete`, `reverse`, `place`.
  - Mapbox Geocoding v5 format: `/geocoding/v5/mapbox.places/<query>.json`.
  - Nominatim `/lookup`.
  - Every address of a postcode, for address pickers: `/v1/addresses`.
  - The ViaCEP shape: `/ws/<cep>/json/`.
  - BAN format: `/ban/search`, `/ban/reverse`.
  - US Census Geocoder format: `/census/geocoder/locations/...`.
  - The Nominatim paths also under `/nominatim/`.
  - One shared key for an open server: `GRIDPIN_SERVE_KEY`, sent as `Authorization: Bearer <key>`.
  - The search boxes of MapLibre, Leaflet, OpenLayers and deck.gl work with these routes (Photon format).
- **Engine and output:**
  - `gridpin format --out parts|fhir` and `gridpin batch --with fhir`: address parts and the HL7 FHIR Address.
  - `--with method` says how the point was obtained.
  - DIGIPIN codes in the query and the answer.
  - Typographic quotes and dashes in a query read as plain ones; `gridpin batch` answers a repeated row once.
  - An answer in a town that is not on the sheet carries the flag `town_not_on_sheet` and is marked weak.
  - A layer of postcodes beside the sheet: `--postcode-layer`.
- **Integrations:**
  - Java (FFM, JDK 22+).
  - A LibreOffice Calc macro.
  - Power BI and Tableau functions.
  - A Node-RED node.
  - A step for Airflow, Dagster and Prefect.
  - Raycast and Alfred commands.
  - Photo captions from the GPS of the picture (`gridpin-photos`).
  - A WooCommerce address module.
  - The address-finder web component.
- The other address sheets are byte for byte those of v0.9.0.

**v0.9.0: new commands, a richer server and new integrations. Client update required for them.** The country sheets are byte for byte those of v0.8.0, under the new `v0.9.0/` path. Commands: `extract` (addresses in free text, confirmed by the sheet), `explain`, `exists`, `format` (the address as the post writes it, and the ISO 20022 `PstlAdr` element), `cluster`, `slice`, `grammar`, `postcodes`. Server: several country sheets in one server (`--sheets`), `/ui` to geocode a dropped CSV, `/v1/suggest`, `/v1/extract`, the Google Geocoding API format and JSONP. Also: SQLite extension files, `.deb` and `.rpm` packages, static Linux builds (musl), WebAssembly, dbt, ClickHouse, Home Assistant and more (see docs). Each command's limits are written in the documentation.

**v0.8.0: Australia added. Client update required.** One nationwide sheet (`australia.bin`, 130 MB): 11.92M addresses from G-NAF, August 2026 edition, including the external territories. Engine rules for Australian addresses (see docs). Also: a long dash in a house range reads like a hyphen, and a place name before an address is read past, in every country.

**v0.7.1: the engine knows the sheets of its own release.** In 0.7.0, `gridpin sheets`, `gridpin.sheets.fetch`, the npm `sheets.fetch` and the Docker images listed the previous release and had no Mexico; in 0.7.1 they list all ten countries, and the Mexico image `ghcr.io/gridpin/gridpin:mx` is published. The sheets are byte-for-byte the same as in 0.7.0; the new `sheets-receipt.json` (with its `.sig`) is the signed list of sheets, signed before the engine is built, and the engine pins it by SHA-256.

**v0.7.0: Mexico added, plus spreadsheets, a local server and Docker. Client update required.** One nationwide sheet (`mexico.bin`, 156 MB): 14.14M point addresses from the INEGI address layer (surveyed 2009–2010) with Correos de México postal codes. Engine rules for Mexican addresses (see docs). Also new: CSV/TSV in `gridpin batch`; `gridpin serve` with its own API and Nominatim-compatible /search and /reverse; Docker images per country; the `weak` field; `gridpin sheets`; `gridpin parse` and `gridpin same`; the npm package; `gridpin[pandas]` and `gridpin[geopy]`.

**v0.6.0: Canada added. Client update required.** One nationwide sheet (`canada.bin`, 183 MB): 16.94M point addresses in all provinces and territories from the Statistics Canada National Address Register, Adresses Québec and the Government of Yukon (via Overture Maps, release 2026-10-21.0); answers carry the Canadian postal code. Older engines have no Canadian rules (place written before the address, Edmonton and Calgary quadrants, French street types in front, "A9A 9A9" postal codes). Use the 0.6.0 client with this release. All nine country sheets and the France place names use the new immutable `v0.6.0/` path and a new attestation; `v0.1.0/` to `v0.5.0/` are unchanged.

**v0.5.0: the United States added. Client update required.** One nationwide sheet (`usa.bin`, 1.45 GB): 95.33M point addresses from sources with an explicit right to redistribute (National Address Database, New York City, Los Angeles, Oakland County, MassGIS, MnGeo, Oregon and other state and county open data) plus 34.52M address-range points from Census TIGER/Line 2025 where no point addresses exist. Point addresses cover 35 states; in CO, FL, HI, MS, NH, NV and SC answers are interpolated from address ranges (tens to hundreds of metres). Older engines have no US rules (trailing street types, directions, ZIP+4, state tails). Use the 0.5.0 client with this release. All eight country sheets and the France place names use the new immutable `v0.5.0/` path and a new attestation; `v0.1.0/` to `v0.4.0/` are unchanged.

**v0.4.0: Brazil added. Client update required.** Brazil is one nationwide sheet covering 26 states and the Federal District; the source counts describe source presence, not address completeness. Spain covers all 52 postal provinces (incl. Ceuta and Melilla). Germany covers 15 of 16 Länder; Bavaria is not covered. Use the 0.4.0 client with this release: older engines do not contain the Brazilian rules. All seven country sheets and the France place names use the new immutable `v0.4.0/` path and a new attestation; `v0.1.0/`, `v0.2.0/` and `v0.3.0/` are unchanged.

For an existing Python installation, use `pip install --upgrade gridpin==0.14.0`, not a plain install that may keep an older version.

Interfaces and file formats may still change before v1.0. Sheets are tied to the engine's format major version — keep the engine build that shipped alongside your sheets; before v1.0 a newer engine may require newer sheets.

Distribution:

- **Free** — static builds of all available countries, with no update schedule. Free builds carry the same curated rules section subscribers get — you trade freshness, not quality; fresh monthly sheets are what subscriptions are for.
- **Starter, $59/mo** — a subscription: one country of your choice, a fresh sheet every month, the data layers of that country (region, county, nearest places), gridpin-pro and a commercial licence.
- **Pro, $149/mo** — a subscription: the full atlas (all available countries), fresh sheets monthly, the data layers of every country, gridpin-pro, a commercial licence; Pro questions are answered first.
- **Snapshot, $199 one-time** — *this month's* fresh build of all available countries (the same sheets subscribers get), without a subscription. No updates afterwards. It costs more than one month of Pro on purpose: it is the no-subscription option — one payment, no card on file, nothing to cancel. If a subscription works for you, a month of Pro is cheaper.
- **OEM / embedding** — from $1,500/yr.

Starter, Pro and Snapshot can be bought in USDC: see [pricing](https://gridpin.dev/from/github#pricing) and [how buying works](https://gridpin.dev/from/github/docs#paid).

## License

The code in this repository is licensed under [Apache-2.0](LICENSE). Data files are licensed separately by source — see [Data licensing & attribution](#data-licensing--attribution).
