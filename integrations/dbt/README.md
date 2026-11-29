# GridPin for dbt

Macros `gridpin_geocode(column)`, `gridpin_lat`, `gridpin_lon`, `gridpin_level` for dbt-duckdb (through the DuckDB
community extension `gridpin_ext`, DuckDB 1.5.6+; older DuckDB versions install an older build) and Postgres (through `integrations/postgres/gridpin.sql`).

```yaml
# packages.yml
packages:
  - git: "https://github.com/gridpin/gridpin.git"
    subdirectory: "integrations/dbt"
# dbt_project.yml (dbt-duckdb)
on-run-start:
  - "INSTALL gridpin_ext FROM community; LOAD gridpin_ext; SELECT gridpin_load('/data/fr.bin')"
```

`examples/example_geocoded.sql` shows a model to copy into your project (the package itself builds no model).

With dbt-duckdb, materialize the geocoded model as a table (`{{ config(materialized='table') }}`): the extension and the
sheet are loaded by `on-run-start`, which runs for `dbt run`, `build`, `seed` and `test`, so a view would need them again
in every session that reads it, and `dbt show` (no hook) cannot call `gridpin_geocode`.

Checked 27.11.2026 with dbt-core 1.12.7 and dbt-duckdb 1.11.1, installed from this repository with
`subdirectory`. Licence: Apache-2.0.
