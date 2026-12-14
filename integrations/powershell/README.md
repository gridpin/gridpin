# GridPin for PowerShell

Offline geocoding on Windows, Linux and macOS: the module feeds your pipeline to the `gridpin` program, which reads a
country file on your own machine. No API key, and no address leaves the computer.

```powershell
Import-Module ./GridPin/GridPin.psd1
$env:GRIDPIN_SHEET = 'C:\gridpin\france.bin'

Resolve-GridPinAddress '5 rue de la Paix, Paris'

Import-Csv customers.csv |
    Resolve-GridPinAddress -Property Address |
    Export-Csv geocoded.csv -NoTypeInformation -Encoding UTF8
```

You need the [`gridpin` program](https://gridpin.dev/from/powershell/docs#install) on the `PATH` (or `-Program`) and a country file
(`gridpin sheets fetch fr`). Every input keeps its columns and gets the `gp_*` columns of `gridpin batch`. Check
`gp_precision` and `gp_weak` before you use a point: a house number that is not on the street can give a neighbouring
house (`gp_precision` `near`) that is not flagged weak. A row the file cannot place has empty coordinates and `gp_match_status` `U`.

`Export-Csv` writes numbers in the format of your system, so where the decimal sign is a comma the coordinates come
out as `48,86`. For a dot, run this line before the export:

```powershell
[System.Threading.Thread]::CurrentThread.CurrentCulture = [System.Globalization.CultureInfo]::InvariantCulture
```

Works with Windows PowerShell 5.1 and PowerShell 7. The module collects the whole input before it answers.
