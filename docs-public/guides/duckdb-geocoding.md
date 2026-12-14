# Geocode addresses inside DuckDB

This guide is also on the site: <https://gridpin.dev/from/github/duckdb-geocoding>.

Install the extension from the DuckDB community repository, load a country file and geocode a whole table in SQL. No service to call, no keys.

## From install to a geocoded table

```
INSTALL gridpin_ext FROM community;
LOAD gridpin_ext;
SELECT gridpin_load('serbia.bin');   -- the file from: pip install gridpin-mcp && gridpin-fetch rs

SELECT id,
       hit ->> 'precision'       AS precision,
       (hit ->> 'lat')::DOUBLE  AS lat,
       (hit ->> 'lon')::DOUBLE  AS lon
FROM (SELECT id, gridpin_geocode(address)::JSON AS hit FROM orders);

SELECT gridpin_reverse(44.8176, 20.4569);   -- nearest address, with distance_m
```

The community catalog serves the current release on DuckDB 1.5.6 or newer; older DuckDB versions install an older build. Check what you got with `SELECT extension_version FROM duckdb_extensions();`.

Both functions return the standard JSON response as a string; unpack it with `->>` or `json_extract`. Checked on 28 November 2026 with the catalog's extension 0.10.0 on DuckDB 1.5.6 and 2.0.1.

## One country at a time

One file is loaded per session. To switch countries, run `SELECT gridpin_reset();` as its own statement, then load the next file. Details: [documentation](https://gridpin.dev/from/github/docs#duckdb).
