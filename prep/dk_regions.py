"""Danish regions: the GeoNames admin1 code and the DAGI region id -> the code the sheet carries.

Five regions. The sheet code is three letters starting with "R" (RHO Hovedstaden, RMI Midtjylland, RNO Nordjylland,
RSJ Sjælland, RSY Syddanmark). Not the ISO 3166-2:DK number (81-85): the tail grammar reads region codes, and a number
would read as a house. Not "SYD", "NOR" or "SJ" either: "Syd" is a word of street names and "Sj" the tail of a postal
district ("Nykøbing Sj"). People do not write a region in a Danish address; the region serves the commune_regions table
of the rule pack and the municipality table of the adapter (prep/dk_dar.py).

GeoNames numbers the regions 17-21. DAGI names a municipality's region by `regionLokalid`. Both maps were checked on
2026-12-18: the ADM1 rows and the seats (PPLC/PPLA) of the GeoNames DK dump of that day, and the 99 rows of the DAGI
export no. 292 (17 municipalities in Sjælland, 22 in Syddanmark, 19 in Midtjylland, 11 in Nordjylland, 30 in Hovedstaden
with Christiansø, which lies outside the municipal division).
"""

GEONAMES_ADMIN1_TO_REGION = {"17": "RHO", "18": "RMI", "19": "RNO", "20": "RSJ", "21": "RSY"}

DAGI_REGION_TO_REGION = {"389099": "RHO", "389101": "RMI", "389098": "RNO", "389100": "RSJ", "389102": "RSY"}
