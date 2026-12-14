# offline-address-check

Check whether a street address exists, offline. You get `yes`, `maybe` or `no` with a reason, and the spelling of the
address as the country's data holds it. There is no API key, and the address is never sent anywhere: it is checked against one file per country on
your machine.

Built on [GridPin](https://github.com/gridpin/gridpin), an offline geocoder.

```bash
pip install offline-address-check
offline-address-check "8 rue de Rivoli, Paris" --country fr
```

```text
first use: downloading the France file once, 365 MB, from https://dl.gridpin.dev/…
yes	house_found	8 Rue de Rivoli, 75004 Paris 4e Arrondissement
```

The exit code is 0 for `yes` and 1 otherwise, so a script can branch on it.

## What it says, and what it does not

| Verdict | Reasons |
|---|---|
| `yes` | `house_found`: the house with this number is in the data, in the town or postcode the line names |
| `maybe` | `no_place` (found, but the line names no town or postcode), `street_corrected` (found on a street spelled differently), `number_interpolated`, `no_number`, `postcode_differs`, `town_not_on_sheet`, `weak_answer` |
| `no` | `street_unknown`, `number_not_on_street`, `wrong_city`, `empty` |

`offline-address-check --reasons` prints what each reason means.

It checks the address against the country's address data. Some things it does not check:

- **Delivery.** It does not tell you whether the post delivers there.
- **Flats and floors.** It knows houses, not units inside them.
- **Recent addresses.** A house built after the data was published is not there.

Which countries have a file, and what each covers, is on the
[GridPin countries page](https://gridpin.dev/from/address-check/docs#sheets).

A line without a town or postcode is never `yes`. "8 rue de Rivoli" exists in Paris, but a street of the same name may
exist in another town too, and the line does not say which one is meant.

## Many addresses

```bash
offline-address-check --country de --file customers.csv --column address --out checked.csv
```

A plain text file (one address per line) works without `--column`. The output CSV has the columns `address`, `exists`,
`reason`, `street`, `housenumber`, `place`, `postcode`, `lat`, `lon`.

## From Python

```python
from offline_address_check import Checker

checker = Checker("fr")              # downloads the France file once; Checker("fr", download=False) refuses to
row = checker.check("8 rue de Rivoli, Paris")
row["exists"], row["reason"]          # ('yes', 'house_found')
```

`Checker("/path/to/france.bin")` opens a file you already have.

## Files

The country file is downloaded once into the GridPin cache (`~/.cache/gridpin/`). It is checked against its published
SHA-256 and then read locally. The files are tens to hundreds of megabytes, and the size is printed before a download.
`offline-address-check --download fr` fetches one ahead of time. `--no-download` stops instead of downloading.

## Licence

This package is licensed under Apache-2.0. The country files carry the licences of their sources, which are listed in
[ATTRIBUTIONS](https://github.com/gridpin/gridpin/blob/main/ATTRIBUTIONS.md).
