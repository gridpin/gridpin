@{
    RootModule           = 'GridPin.psm1'
    ModuleVersion        = '0.1.0'
    GUID                 = 'bf35bc44-94ad-4f3c-b8db-563a268234a9'
    Author               = 'GridPin maintainers'
    CompanyName          = 'GridPin'
    Copyright            = 'Copyright (c) GridPin maintainers. Apache-2.0.'
    Description          = 'Offline geocoding in PowerShell: turn addresses into coordinates with the gridpin program and a local country file, with no API key.'
    PowerShellVersion    = '5.1'
    CompatiblePSEditions = @('Desktop', 'Core')
    FunctionsToExport    = @('Resolve-GridPinAddress')
    CmdletsToExport      = @()
    VariablesToExport    = @()
    AliasesToExport      = @()
    PrivateData          = @{
        PSData = @{
            Tags       = @('geocoding', 'geocoder', 'offline', 'address', 'csv', 'latitude', 'longitude', 'Windows', 'Linux', 'MacOS')
            LicenseUri = 'https://github.com/gridpin/gridpin/blob/main/LICENSE'
            ProjectUri = 'https://gridpin.dev'
        }
    }
}
