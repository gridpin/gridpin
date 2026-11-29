"""Belgian regions: the GeoNames admin1 code is already the region code Overture carries (BRU, VLG, WAL).

Overture's Belgian addresses (BeST Address via OpenAddresses, three datasets) carry two levels: the region code and the
municipality. The map is the identity, checked on 2026-11-27 against the ADM1 rows of the BE dump (BRU
Bruxelles-Capitale, VLG Flanders, WAL Wallonia); it exists so the reference builder reads Belgium like every other
country. The region codes serve the commune_regions table of the rule pack; people do not write them.
"""

GEONAMES_ADMIN1_TO_REGION = {"BRU": "BRU", "VLG": "VLG", "WAL": "WAL"}
