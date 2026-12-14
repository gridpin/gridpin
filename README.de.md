# GridPin — Geokodierung ohne Internet

*Maschinelle Übersetzung; im Zweifel gilt die [englische README](README.md).*

GridPin wandelt Adressen in Koordinaten und Koordinaten in Adressen um — **auf Ihrem eigenen Rechner oder Server**. Jedes Land
ist eine einzige Datendatei („Sheet“): Sie laden sie einmal herunter, danach verlässt keine Abfrage mehr Ihren Rechner. Kein
API-Schlüssel, kein Anfragenlimit, kein Datenbankimport. Die Engine ist in Rust geschrieben und steht unter Apache-2.0.

## Schnellstart

```console
$ pip install gridpin gridpin-mcp
$ gridpin-fetch de    # Sheet für Deutschland; wird gegen das signierte Release geprüft, gibt den Pfad aus
```

```python
import gridpin
from gridpin_mcp import sheets

g = gridpin.Geocoder(str(sheets.download("de")))
g.geocode("Königsallee 1, 40212 Düsseldorf", 1)    # Adresse → Koordinaten
g.reverse(51.2260, 6.7784, 1)                      # Koordinaten → nächste Adresse, mit distance_m
```

Auf der Kommandozeile:

```console
$ gridpin query "$(gridpin-fetch de)" "Königsallee 1, 40212 Düsseldorf" -k 1
```

Jede Antwort sagt, wie genau sie ist (`precision`: Haus, Straße, Ort …), liefert `confidence` und ein Feld `weak`; es ist wahr,
wenn die Antwort vor der Verwendung geprüft werden sollte.

## Mehr

- Lokaler Nominatim-kompatibler Server: [gridpin serve](https://gridpin.dev/from/github/geocoding-server)
- CSV-Dateien: [eine Tabelle ohne API-Schlüssel geokodieren](https://gridpin.dev/from/github/geocode-csv)
- Die Seite zu Deutschland: <https://gridpin.dev/from/github/geocoding-germany>; die Liste der Länder: <https://gridpin.dev/from/github/countries>
- Vollständige Dokumentation (englisch): <https://gridpin.dev/from/github/docs>

Weitere Sprachen: [Español](README.es.md) · [Português](README.pt.md) · [English](README.md)

Lizenz: Apache-2.0, siehe [LICENSE](LICENSE). Daten und Quellenangaben: [ATTRIBUTIONS.md](ATTRIBUTIONS.md).
