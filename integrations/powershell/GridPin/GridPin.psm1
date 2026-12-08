# Offline geocoding with the gridpin program: `gridpin batch` does the work, this module feeds it a pipeline.
Set-StrictMode -Version 2.0

function Resolve-GridPinAddress {
    <#
    .SYNOPSIS
    Turns addresses into coordinates with a local GridPin country file. Nothing is sent anywhere.

    .DESCRIPTION
    Takes address strings or objects (for example rows of Import-Csv) from the pipeline, runs the gridpin program once
    for all of them and returns each input with the gp_* columns of `gridpin batch`: gp_lat, gp_lon, gp_precision,
    gp_confidence, gp_weak, gp_match_status and the matched address. A row the file cannot place has empty coordinates
    and gp_match_status U. Check gp_precision and gp_weak before you use an answer: a house number that is not on the
    street can give a neighbouring house (gp_precision near) that is not flagged weak.

    .PARAMETER InputObject
    An address string, or an object that has the address in the property named by -Property.

    .PARAMETER Sheet
    The country file (.bin). Default: the environment variable GRIDPIN_SHEET.

    .PARAMETER Property
    The property of an input object that holds the address. Default: address.

    .PARAMETER Program
    The gridpin program. Default: the environment variable GRIDPIN_EXE, else gridpin on the PATH.

    .EXAMPLE
    Resolve-GridPinAddress '5 rue de la Paix, Paris' -Sheet france.bin

    .EXAMPLE
    Import-Csv customers.csv | Resolve-GridPinAddress -Sheet france.bin -Property Address | Export-Csv geocoded.csv -NoTypeInformation
    #>
    [CmdletBinding()]
    param(
        [Parameter(Mandatory = $true, Position = 0, ValueFromPipeline = $true)]
        [AllowNull()]
        [AllowEmptyString()]
        [Alias('Address')]
        [object[]] $InputObject,

        [string] $Sheet = $env:GRIDPIN_SHEET,

        [string] $Property = 'address',

        [string] $Program = $env:GRIDPIN_EXE
    )

    begin {
        if (-not $Sheet) { throw 'No country file: pass -Sheet or set GRIDPIN_SHEET.' }
        $sheetPath = (Resolve-Path -LiteralPath $Sheet -ErrorAction Stop).ProviderPath
        if (-not $Program) { $Program = 'gridpin' }
        $found = Get-Command -Name $Program -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if (-not $found) {
            throw "The gridpin program was not found ($Program). Install it (https://gridpin.dev/docs#install) or pass -Program."
        }
        $programPath = $found.Source
        $rows = New-Object System.Collections.Generic.List[object]
        $addresses = New-Object System.Collections.Generic.List[string]
    }

    process {
        foreach ($item in $InputObject) {
            if ($null -eq $item -or $item -is [string]) {
                $row = New-Object psobject -Property @{ $Property = [string]$item }
                $address = [string]$item
            }
            else {
                $member = $item.PSObject.Properties[$Property]
                if ($null -eq $member) {
                    throw "The input has no property '$Property'. Name the address column with -Property."
                }
                $row = $item
                $address = [string]$member.Value
            }
            $rows.Add($row)
            $addresses.Add($address)
        }
    }

    end {
        if ($rows.Count -eq 0) { return }
        $work = Join-Path ([System.IO.Path]::GetTempPath()) ('gridpin-' + [System.Guid]::NewGuid().ToString('N'))
        $null = New-Item -ItemType Directory -Path $work
        try {
            $inFile = Join-Path $work 'in.csv'
            $outFile = Join-Path $work 'out.csv'
            # The row number keeps every line non-empty and lets the answers be matched back one to one.
            $lines = New-Object System.Collections.Generic.List[string]
            $lines.Add('row,address')
            for ($i = 0; $i -lt $addresses.Count; $i++) {
                $lines.Add(('{0},"{1}"' -f $i, $addresses[$i].Replace('"', '""')))
            }
            # UTF-8 without a byte order mark in both Windows PowerShell 5.1 and PowerShell 7.
            [System.IO.File]::WriteAllLines($inFile, $lines, (New-Object System.Text.UTF8Encoding($false)))

            $previous = $ErrorActionPreference
            $ErrorActionPreference = 'Continue'   # in 5.1 a line on stderr would otherwise stop the script
            try { $said = & $programPath batch $sheetPath $inFile $outFile --column address --quiet 2>&1 }
            finally { $ErrorActionPreference = $previous }
            if ($LASTEXITCODE -ne 0) { throw "gridpin batch failed (exit $LASTEXITCODE): $($said -join [Environment]::NewLine)" }

            $answers = @(Import-Csv -LiteralPath $outFile -Encoding UTF8)
            if ($answers.Count -ne $rows.Count) {
                throw "gridpin returned $($answers.Count) rows for $($rows.Count) addresses."
            }
            $invariant = [System.Globalization.CultureInfo]::InvariantCulture
            for ($i = 0; $i -lt $rows.Count; $i++) {
                $answer = $answers[$i]
                if ([int]$answer.row -ne $i) { throw "gridpin returned the rows out of order at row $i." }
                $result = $rows[$i] | Select-Object -Property *
                foreach ($column in $answer.PSObject.Properties) {
                    if (-not $column.Name.StartsWith('gp_')) { continue }
                    $value = $column.Value
                    if ($value -eq '') { $value = $null }
                    elseif ('gp_lat', 'gp_lon', 'gp_confidence' -contains $column.Name) { $value = [double]::Parse($value, $invariant) }
                    elseif ($column.Name -eq 'gp_weak') { $value = ($value -eq 'true') }
                    $result | Add-Member -NotePropertyName $column.Name -NotePropertyValue $value -Force
                }
                $result
            }
        }
        finally {
            Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue
        }
    }
}

Export-ModuleMember -Function Resolve-GridPinAddress
