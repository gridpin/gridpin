# GridPin guides

Offline geocoding and reverse geocoding from one local file per country, with no API key. These are the task guides of [gridpin.dev](https://gridpin.dev/from/github/guides) as Markdown; the site has the full set.

## A list of addresses

- [Batch geocode a CSV: addresses to latitude and longitude](geocode-csv.md) — A spreadsheet of addresses in, latitude and longitude out, on your own machine. No sign-up, no quota, no per-row bill.
- [Address validation on your own machine](address-validation.md) — Address validation asks one question: does this address exist as written? GridPin answers it from the open address data of the country, without sending the address anywhere. It does not tell you whether mail is delivered there.
- [Reverse geocoding: coordinates to a street address, offline](reverse-geocoding.md) — Coordinates in, the nearest address out: street, house number, municipality and how far it is. Offline, from a local country file.

## In your tools

- [Offline geocoding in Python](offline-geocoding-python.md) — Address to coordinates and back, from a local file per country. No server, no API key, no rate limit.
- [Offline geocoding in GeoPandas](geopandas-geocoding.md) — geopandas.tools.geocode takes any geopy-style geocoder. Give it GridPin and the addresses are geocoded on your machine: no API key, no rate limit, no request leaves it.
- [Offline geocoding in R](r-geocoding.md) — The R package <code>gridpin</code> geocodes a vector or data frame of addresses on your machine; the duckdb package with the GridPin extension does the same in one SQL query. No API key, no service, and no address leaves your computer.
- [Geocode addresses inside DuckDB](duckdb-geocoding.md) — Install the extension from the DuckDB community repository, load a country file and geocode a whole table in SQL. No service to call, no keys.
- [Geocoding for AI agents, with no API key](mcp-geocoding.md) — gridpin-mcp is an MCP server: your agent gets geocode, reverse and batch tools that run on your machine. Nothing to sign up for.

## On your own server

- [A local geocoding server](geocoding-server.md) — One command turns a country file into an HTTP geocoder on your machine: its own JSON API and the Nominatim paths that existing clients already call. No database, no import, and no address leaves the machine.
- [A free geocoding API you run yourself](free-geocoding-api.md) — The free tier of a hosted geocoding API ends at a daily or monthly cap, and most need a key. This one has neither, because it runs on your machine: one program, one file per country (places come in a separate, optional file), and an HTTP API on localhost.
- [Offline geocoding in Docker](docker-geocoding.md) — One image per country, with the address file inside and checked when the image was built. It serves the same HTTP API as gridpin serve and never connects out.

## Before you choose

- [What leaves your machine: nothing](geocoding-privacy.md) — An address is personal data, and in a hospital or a social service it is health data. A cloud geocoder receives every address you send it. GridPin reads a file on your disk and opens no connection.
- [A geocoder built on Overture Maps data](overture-geocoder.md) — Overture Maps publishes addresses from national registries. GridPin turns each country's addresses into a file you can query offline.
- [When GridPin is the wrong tool](when-gridpin-is-the-wrong-tool.md) — GridPin turns addresses into coordinates from a country file on your own machine. These are the jobs it does not do, and what to look at for each.
