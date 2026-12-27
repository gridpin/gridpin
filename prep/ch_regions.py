"""Swiss cantons: the code of the register (COM_CANTON), of GeoNames (admin1) and of the sheet is one and the same.

The sheet code is the official two-letter abbreviation, the one people write after a place ("Buchs SG", "Lausanne VD"),
so the map from GeoNames is the identity: checked on 2026-12-22 against the 26 ADM1 rows of the GeoNames CH dump and the
26 values of COM_CANTON in the address register of swisstopo.
NAMES holds the canton in the four languages of the country and in English (Federal recommendations on the names of
municipalities, 2010, appendix; Wikidata labels); the keys go to `region_names` of the rule pack.
"""

NAMES = {
    "ZH": ("Zürich", "Zurich", "Zurigo", "Turitg"),
    "BE": ("Bern", "Berne", "Berna"),
    "LU": ("Luzern", "Lucerne", "Lucerna"),
    "UR": ("Uri",),
    "SZ": ("Schwyz", "Schwytz", "Svitto", "Sviz"),
    "OW": ("Obwalden", "Obwald", "Obvaldo", "Sursilvania"),
    "NW": ("Nidwalden", "Nidwald", "Nidvaldo", "Sutsilvania"),
    "GL": ("Glarus", "Glaris", "Glarona", "Glaruna"),
    "ZG": ("Zug", "Zoug", "Zugo"),
    "FR": ("Freiburg", "Fribourg", "Friburgo", "Friburg"),
    "SO": ("Solothurn", "Soleure", "Soletta", "Soloturn"),
    "BS": ("Basel-Stadt", "Bâle-Ville", "Basilea Città", "Basilea-Citad"),
    "BL": ("Basel-Landschaft", "Bâle-Campagne", "Basilea Campagna", "Baselland"),
    "SH": ("Schaffhausen", "Schaffhouse", "Sciaffusa", "Schaffusa"),
    "AR": ("Appenzell Ausserrhoden", "Appenzell Rhodes-Extérieures", "Appenzello Esterno"),
    "AI": ("Appenzell Innerrhoden", "Appenzell Rhodes-Intérieures", "Appenzello Interno"),
    "SG": ("St. Gallen", "Sankt Gallen", "Saint-Gall", "San Gallo", "Son Gagl"),
    "GR": ("Graubünden", "Grisons", "Grigioni", "Grischun"),
    "AG": ("Aargau", "Argovie", "Argovia"),
    "TG": ("Thurgau", "Thurgovie", "Turgovia"),
    "TI": ("Tessin", "Ticino"),
    "VD": ("Waadt", "Vaud", "Vad"),
    "VS": ("Wallis", "Valais", "Vallese", "Vallais"),
    "NE": ("Neuenburg", "Neuchâtel"),
    "GE": ("Genf", "Genève", "Ginevra", "Geneva"),
    "JU": ("Jura", "Giura"),
}

CANTONS = frozenset(NAMES)
GEONAMES_ADMIN1_TO_REGION = {code: code for code in NAMES}
