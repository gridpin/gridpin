"""Austrian federal states: the first digit of the municipality number (GKZ), the admin1 code of GeoNames and the code of
the sheet.

People write a state in words after the place ("Neustift, Tirol"), never by a two-letter code, so the codes of the sheet
are its own and long enough not to be a word of an address. NAMES holds the state in German, its short form and its name
in other languages (GeoNames alternate names with a language tag, read on 2026-12-23, CC BY 4.0). A state that is also a
town ("Wien", "Salzburg") has no name here: the word reads as the town.
"""

REGION_OF_GKZ = {"1": "BGL", "2": "KTN", "3": "NOE", "4": "OOE", "5": "SBG", "6": "STK", "7": "TIR", "8": "VBG", "9": "WIE"}
NAMES = {
    "BGL": ("Burgenland", "Bgld.", "Gradišće", "Gradiščanska"),
    "KTN": ("Kärnten", "Ktn.", "Carinthia", "Koroška", "Carinzia", "Carinthie"),
    "NOE": ("Niederösterreich", "NÖ", "Lower Austria", "Basse-Autriche", "Bassa Austria"),
    "OOE": ("Oberösterreich", "OÖ", "Upper Austria", "Haute-Autriche", "Alta Austria"),
    "SBG": ("Land Salzburg", "Salzburger Land", "Sbg."),
    "STK": ("Steiermark", "Stmk.", "Styria", "Štajerska", "Stiria", "Styrie"),
    "TIR": ("Tirol", "Tyrol", "Tirolo", "Tirolska"),
    "VBG": ("Vorarlberg", "Vbg.", "Vlbg."),
    "WIE": (),
}
GEONAMES_ADMIN1_TO_REGION = {f"0{digit}": code for digit, code in REGION_OF_GKZ.items()}
