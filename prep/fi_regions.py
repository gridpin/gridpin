"""Finnish regions (maakunta): the Statistics Finland code -> the three letters the sheet carries.

Nineteen regions, Åland among them. The sheet code is three letters, not the number: the tail grammar reads region codes,
and a number would read as a house. GeoNames numbers the mainland regions as Statistics Finland does (01-19, no 03) and
keeps Åland in a dump of its own (AX, three districts 211-213). Checked on 2026-12-23: the 18 ADM1 rows and the seats of the GeoNames
FI dump of that day against the classification "maakunta 2026", and the municipality -> region table of Statistics
Finland (308 municipalities, 19 regions). People do not write a region in a Finnish address; it serves the
commune_regions table of the rule pack and the municipality table of the adapter (prep/fi_ryhti.py).
"""

STATFI_REGION_TO_REGION = {
    "01": "UUS", "02": "VSU", "04": "SAT", "05": "KHA", "06": "PIR", "07": "PHA", "08": "KYM", "09": "EKA", "10": "ESA",
    "11": "PSA", "12": "PKA", "13": "KSU", "14": "EPO", "15": "PNM", "16": "KPO", "17": "PPO", "18": "KNU", "19": "LPI",
    "21": "AHV"}

GEONAMES_ADMIN1_TO_REGION = {**{k: v for k, v in STATFI_REGION_TO_REGION.items() if k != "21"},
                             "211": "AHV", "212": "AHV", "213": "AHV"}
