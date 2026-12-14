# Batch geocode a CSV: addresses to latitude and longitude

This guide is also on the site: <https://gridpin.dev/from/github/geocode-csv>.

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

Use the path that `gridpin-fetch rs` printed. More on the extension: [geocode inside DuckDB](https://gridpin.dev/from/github/duckdb-geocoding).

## From Excel

Excel does not call GridPin itself: you save the sheet as a CSV file, run one command on it and open the result back in Excel. You need the `gridpin` program ([install](https://gridpin.dev/from/github/docs#install)) and the file of your country ([countries](https://gridpin.dev/from/github/countries)).

1. Name the column with the addresses **address**. If the address is split over several columns (street, city), keep them and name them in the command in step 3.

2. File → Save As, format **CSV UTF-8 (Comma delimited) (.csv)**, for example `addresses.csv`. Only the active sheet is saved. Plain “CSV” is not UTF-8, and the command stops with a message rather than guessing at the letters.

3. Run the command in a terminal, in the folder of the file:

```
$ gridpin batch serbia.bin addresses.csv geocoded.csv
# the address in two columns, Street and City:
$ gridpin batch serbia.bin addresses.csv geocoded.csv --column "Street,City"
# Excel wrote ; between the columns:
$ gridpin batch serbia.bin addresses.csv geocoded.csv --delimiter ";"
```

In regions where a comma is the decimal separator (most of Europe) Excel puts `;` between columns even in “Comma delimited”; the command then answers “no address column”, and `--delimiter ";"` fixes it.

4. Open `geocoded.csv` in Excel with Data → From Text/CSV, file origin **65001: Unicode (UTF-8)**, delimiter **comma**. A double-click may show accented letters wrongly or put every row into one column. The result is your sheet with the columns `gp_lat`, `gp_lon` and `gp_precision` added; a row with empty coordinates is an address the file could not place.
