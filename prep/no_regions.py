"""Norwegian counties: the GeoNames admin1 code and the first two digits of the municipality number -> the code of the sheet.

Fifteen counties (fylke) since 1 January 2024. The sheet code is three letters: a number (the official "03", "46")
would read as a house or a region of its own in the tail of a query. People seldom write a county in a Norwegian address;
the codes serve the commune_regions table of the rule pack and the names of the counties ("..., Telemark").

Checked on 2026-12-23: the fifteen ADM1 rows of the GeoNames NO dump and the municipality numbers of the address file of
2026-12-19. Svalbard (municipality number 2100, country SJ in GeoNames) has no county.
"""

# code of the sheet: (GeoNames admin1, first two digits of kommunenummer)
COUNTIES = {
    "OSL": ("12", "03"), "ROG": ("14", "11"), "MRO": ("08", "15"), "NLD": ("09", "18"), "OFD": ("13", "31"),
    "AKH": ("01", "32"), "BSK": ("04", "33"), "INL": ("34", "34"), "VFD": ("20", "39"), "TMK": ("17", "40"),
    "AGD": ("42", "42"), "VLD": ("46", "46"), "TDL": ("21", "50"), "TMS": ("18", "55"), "FMK": ("05", "56"),
}
GEONAMES_ADMIN1_TO_REGION = {geonames: code for code, (geonames, _digits) in COUNTIES.items()}
MUNICIPALITY_TO_REGION = {digits: code for code, (_geonames, digits) in COUNTIES.items()}
