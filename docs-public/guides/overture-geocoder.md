# A geocoder built on Overture Maps data

This guide is also on the site: <https://gridpin.dev/from/github/overture-geocoder>.

Overture Maps publishes addresses from national registries. GridPin turns each country's addresses into a file you can query offline.

## Where the addresses come from

Overture Maps addresses carry the national registries; the source of each country is in the table under [Getting the files](https://gridpin.dev/from/github/docs#delivery). Every file records the release it was built from: [data freshness](https://gridpin.dev/from/github/freshness); licenses: [attributions](https://github.com/gridpin/gridpin/blob/main/ATTRIBUTIONS.md).

## Build a file yourself

The pipeline that reads Overture with DuckDB and writes a file is open source: [building sheets yourself](https://gridpin.dev/from/github/docs#build). Most people download the published files instead: `gridpin-fetch fr`.
