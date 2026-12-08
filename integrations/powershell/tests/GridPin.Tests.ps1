# Pester 5. The tests build their own two-house sheet with the program under test: no download.
# GRIDPIN_EXE names the program (the workflow takes it from the release archive).

BeforeAll {
    Import-Module (Join-Path $PSScriptRoot '..' | Join-Path -ChildPath 'GridPin' | Join-Path -ChildPath 'GridPin.psd1') -Force
    $script:program = if ($env:GRIDPIN_EXE) { $env:GRIDPIN_EXE } else { 'gridpin' }
    $source = Join-Path $TestDrive 'tiny.csv'
    $script:sheet = Join-Path $TestDrive 'tiny.bin'
    [System.IO.File]::WriteAllLines($source, [string[]]@(
        'nom_voie_norm,code_insee,nom_commune_norm,code_postal,numero,rep,lon,lat,nom_voie,nom_commune',
        'rue de la paix,75102,paris,75002,5,,2.3311,48.8690,Rue de la Paix,Paris',
        'rue de la paix,75102,paris,75002,7,,2.3308,48.8693,Rue de la Paix,Paris'
    ), (New-Object System.Text.UTF8Encoding($false)))
    & $script:program build $source $script:sheet
    if ($LASTEXITCODE -ne 0) { throw 'the test sheet was not built' }
}

Describe 'Resolve-GridPinAddress' {
    It 'answers one address with a point of the house' {
        $hit = Resolve-GridPinAddress '5 rue de la Paix, Paris' -Sheet $sheet -Program $program
        $hit.gp_precision | Should -Be 'house'
        $hit.gp_lat | Should -BeOfType [double]
        $hit.gp_lat | Should -Be 48.8690
        $hit.gp_lon | Should -Be 2.3311
        $hit.gp_weak | Should -BeFalse
        $hit.address | Should -Be '5 rue de la Paix, Paris'
    }

    It 'keeps the order and the columns of a table from the pipeline' {
        $table = @(
            [pscustomobject]@{ Id = 'b'; Street = '7 rue de la Paix, Paris' },
            [pscustomobject]@{ Id = 'none'; Street = '' },
            [pscustomobject]@{ Id = 'a'; Street = '5 rue de la Paix, Paris' }
        )
        $out = @($table | Resolve-GridPinAddress -Property Street -Sheet $sheet -Program $program)
        $out.Id | Should -Be @('b', 'none', 'a')
        $out[0].gp_housenumber | Should -Be '7'
        $out[2].gp_housenumber | Should -Be '5'
        $out[1].gp_lat | Should -BeNullOrEmpty
        $out[1].gp_match_status | Should -Be 'U'
        $table[0].PSObject.Properties['gp_lat'] | Should -BeNullOrEmpty
    }

    It 'does not pass off a missing house number as a house' {
        $hit = Resolve-GridPinAddress '999 rue de la Paix, Paris' -Sheet $sheet -Program $program
        $hit.gp_precision | Should -Be 'near'
        $hit.gp_housenumber | Should -Be '7'
    }

    It 'survives quotes, commas, a line break and letters outside ASCII in an address' {
        # built from char codes: Windows PowerShell 5.1 reads a script without a byte order mark as ANSI
        $odd = "5 `"rue`" de la Paix,`nParis " + [char]0x00C9 + [char]0x00E0 + [char]0x00E7
        $out = @($odd, '7 rue de la Paix, Paris' | Resolve-GridPinAddress -Sheet $sheet -Program $program)
        $out.Count | Should -Be 2
        $out[0].address | Should -Be $odd
        $out[1].gp_housenumber | Should -Be '7'
    }

    It 'reads decimal points under a culture that writes decimal commas' {
        $before = [System.Threading.Thread]::CurrentThread.CurrentCulture
        try {
            [System.Threading.Thread]::CurrentThread.CurrentCulture = [System.Globalization.CultureInfo]'de-DE'
            $hit = Resolve-GridPinAddress '5 rue de la Paix, Paris' -Sheet $sheet -Program $program
            $hit.gp_lat | Should -Be 48.8690
        }
        finally { [System.Threading.Thread]::CurrentThread.CurrentCulture = $before }
    }

    It 'says what is missing' {
        { Resolve-GridPinAddress 'x' -Sheet (Join-Path $TestDrive 'no.bin') -Program $program } | Should -Throw
        { Resolve-GridPinAddress 'x' -Sheet $sheet -Program 'no-such-program' } | Should -Throw '*was not found*'
        { [pscustomobject]@{ Other = 1 } | Resolve-GridPinAddress -Sheet $sheet -Program $program } | Should -Throw '*no property*'
    }

    It 'reports a file that is not a country file' {
        $broken = Join-Path $TestDrive 'broken.bin'
        Set-Content -LiteralPath $broken -Value 'not a sheet'
        { Resolve-GridPinAddress 'x' -Sheet $broken -Program $program } | Should -Throw '*gridpin batch failed*'
    }
}
