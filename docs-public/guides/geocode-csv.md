# Batch geocode a CSV: addresses to latitude and longitude

This guide is also on the site: <https://gridpin.dev/geocode-csv>.

A spreadsheet of addresses in, latitude and longitude out, on your own machine. No sign-up, no quota, no per-row bill.

## From the command line

```
$ cat addresses.csv
id,address
1,"Knez Mihailova 5, Beograd"
2,"Bulevar oslobođenja 100, Novi Sad"
3,"Nepostojeća ulica 99999, Atlantis"
$ gridpin batch serbia.bin addresses.csv geocoded.csv
$ cat geocoded.csv
id,address,gp_lat,gp_lon,gp_precision,gp_confidence,gp_weak,gp_street,gp_housenumber,gp_postcode,gp_commune,gp_region,gp_match_level,gp_match_status
1,"Knez Mihailova 5, Beograd",44.8154522,20.4593897,house,0.94,false,Kneza Mihaila,5,,Stari Grad,Grad Beograd,PointAddress,M
2,"Bulevar oslobođenja 100, Novi Sad",45.2451908,19.8402224,house,0.94,false,Bulevar Oslobođenja,100,,Novi Sad Ii,Južnobački upravni okrug,PointAddress,M
3,"Nepostojeća ulica 99999, Atlantis",,,,,,,,,,,,U
```

One command, no script: the output is your file with the coordinates and the precision of each row added. A row the file cannot place gets empty coordinates, not a guess.

## In Python

```
import csv
import gridpin
from gridpin_mcp import sheets

g = gridpin.Geocoder(str(sheets.download("rs")))   # pick the country of your addresses

with open("addresses.csv", newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))                 # needs a column named "address"

hits = g.geocode_many([r["address"] for r in rows], 1)   # spreads the list across all cores

with open("geocoded.csv", "w", newline="", encoding="utf-8") as f:
    out = csv.DictWriter(f, fieldnames=[*rows[0], "lat", "lon", "precision"])
    out.writeheader()
    for row, found in zip(rows, hits):
        best = found[0] if found else {}
        out.writerow({**row, "lat": best.get("lat", ""), "lon": best.get("lon", ""),
                      "precision": best.get("precision", "")})
```

An address the file cannot place gets empty `lat` and `lon`, not a guess. Filter on `precision`: `house` is a door-level match.

## In DuckDB

```
INSTALL gridpin_ext FROM community;
LOAD gridpin_ext;
SELECT gridpin_load('serbia.bin');

CREATE TABLE orders AS SELECT * FROM read_csv('addresses.csv');

COPY (
  SELECT id, address,
         (hit ->> 'lat')::DOUBLE AS lat,
         (hit ->> 'lon')::DOUBLE AS lon,
         hit ->> 'precision'      AS precision
  FROM (SELECT *, gridpin_geocode(address)::JSON AS hit FROM orders)
) TO 'geocoded.csv';
```

The community catalog serves the current release on DuckDB 1.5.6 or newer; older DuckDB versions install an older build. Check what you got with `SELECT extension_version FROM duckdb_extensions();`.

Use the path that `gridpin-fetch rs` printed. More on the extension: [geocode inside DuckDB](https://gridpin.dev/duckdb-geocoding).

## From Excel

Save the sheet as **CSV UTF-8** (File → Save As), geocode that file, and open the result in Excel. The input must be UTF-8: a file in another encoding stops with a message instead of guessing at the letters.
