"""Portuguese regions: the 18 districts of the mainland and the two autonomous regions (Azores, Madeira).

The sheet code is three letters starting with "D" for a district ("DLI" Lisboa ... "DVI" Viseu) and AZR / MDE for the
autonomous regions. Not the ISO 3166-2:PT number (the tail grammar reads region codes, and "Lisboa 11" would read as a
region), and not the CTT abbreviations: the post office tells same-named localities apart with a three-letter tail that
abbreviates the municipality ("PARADELA BCL"), and 245 such tails exist (survey 2026-12-07) -- STR, PRT, MAD, GRD, VRL
among them, so a district code spelled like one would collide. Overture's Portuguese addresses carry no region; the region
serves the commune_regions table of the rule pack, and people do not write these codes.

GeoNames numbers the districts by its own admin1 codes (02 Aveiro ... 22 Viseu, 10 Madeira, 23 Azores). CAOP 2025 (DGT)
numbers them by the first two digits of the DTMN code (01 Aveiro ... 18 Viseu; 31-32 the Madeira islands, 41-49 the
Azores islands). Both maps were checked on 2026-12-08 against the ADM1 rows and the district capitals (PPLA/PPLC) of the
GeoNames PT dump of 2026-12-07 and against the district name of each DTMN code in CAOP 2025.
"""

GEONAMES_ADMIN1_TO_REGION = {
    "02": "DAV", "03": "DBJ", "04": "DBR", "05": "DBG", "06": "DCB", "07": "DCO", "08": "DEV", "09": "DFA",
    "11": "DGU", "13": "DLE", "14": "DLI", "16": "DPG", "17": "DPO", "18": "DSA", "19": "DST", "20": "DVC",
    "21": "DVR", "22": "DVI", "10": "MDE", "23": "AZR",
}

CAOP_DISTRICT_TO_REGION = {
    "01": "DAV", "02": "DBJ", "03": "DBR", "04": "DBG", "05": "DCB", "06": "DCO", "07": "DEV", "08": "DFA",
    "09": "DGU", "10": "DLE", "11": "DLI", "12": "DPG", "13": "DPO", "14": "DSA", "15": "DST", "16": "DVC",
    "17": "DVR", "18": "DVI", "31": "MDE", "32": "MDE", "41": "AZR", "42": "AZR", "43": "AZR", "44": "AZR",
    "45": "AZR", "46": "AZR", "47": "AZR", "48": "AZR", "49": "AZR",
}


def region_of(dtmn: str) -> str:
    """The region code of a CAOP municipality or parish code (DTMN or DTMNFR)."""
    return CAOP_DISTRICT_TO_REGION[dtmn[:2]]
