"""Czech regions (kraje): the GeoNames admin1 code and the RÚIAN region code -> the code the sheet carries.

The sheet code is the three-letter abbreviation of the Czech Statistical Office (PHA Prague ... MSK
Moravian-Silesian), not the ISO 3166-2:CZ number: the tail grammar reads region codes, and a number would read
"Praha 10" as a region. One code differs from ČSÚ: Plzeňský is PLZ, not PLK, because "plk." is the abbreviation of
"plukovníka" in street names (a rule word must not spell a region code).
Overture's Czech addresses carry no region at all (RÚIAN through Overture has only the
municipality); the region serves the commune_regions table of the rule pack, and people do not write these codes.

GeoNames numbers the regions 52 and 78-90. The map was checked on 2026-12-03 against the ADM1 rows and the regional
capitals (PPLC/PPLA) of the CZ dump: 52 Prague, 78 Brno, 79 České Budějovice, 80 Jihlava, 81 Karlovy Vary,
82 Hradec Králové, 83 Liberec, 84 Olomouc, 85 Ostrava, 86 Pardubice, 87 Pilsen, 88 Středočeský (seat in Prague),
89 Ústí nad Labem, 90 Zlín.

RÚIAN numbers them with the VÚSC code of its structure file (`vusc_kod` of vazby-cr). The map was checked on 2026-12-03
by the municipality of each regional capital in the address file of 31.10.2026: 19 Praha, 27 Kladno (Středočeský),
35 České Budějovice, 43 Plzeň, 51 Karlovy Vary, 60 Ústí nad Labem, 78 Liberec, 86 Hradec Králové, 94 Pardubice,
108 Jihlava, 116 Brno, 124 Olomouc, 132 Ostrava, 141 Zlín.
"""

GEONAMES_ADMIN1_TO_REGION = {
    "52": "PHA", "88": "STC", "79": "JHC", "87": "PLZ", "81": "KVK", "89": "ULK", "83": "LBK", "82": "HKK", "86": "PAK",
    "80": "VYS", "78": "JHM", "84": "OLK", "90": "ZLK", "85": "MSK",
}

RUIAN_VUSC_TO_REGION = {
    "19": "PHA", "27": "STC", "35": "JHC", "43": "PLZ", "51": "KVK", "60": "ULK", "78": "LBK", "86": "HKK", "94": "PAK",
    "108": "VYS", "116": "JHM", "124": "OLK", "141": "ZLK", "132": "MSK",
}
