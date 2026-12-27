# Offline geocoding in Python

This guide is also on the site: <https://gridpin.dev/from/github/offline-geocoding-python>.

Address to coordinates and back, from a local file per country. No server, no API key, no rate limit.

## Install and download a country

```
$ pip install gridpin-mcp   # includes the engine
$ gridpin-fetch fr         # France, 365 MB, verified download; prints the path
```

Twenty-one countries, from 29 MB (New Zealand) to 1.45 GB (the United States): `gridpin-fetch --list` shows them all with their codes.

## Forward, reverse and batch

```
import gridpin
from gridpin_mcp import sheets

g = gridpin.Geocoder(str(sheets.download("fr")))   # memory-mapped, opens instantly

g.geocode("1 rue de la Paix, 75002 Paris", 1)
# -> house, Rue de la Paix 1, Paris 2e Arrondissement, 48.868546, 2.33031

g.reverse(48.8686, 2.3305, 1)
# -> house, Rue de la Paix 3, distance_m 10.5

g.geocode_many(["8 Boulevard du Port, Amiens", "1 rue de la Paix, Paris"], 1)   # all cores
```

Every result carries `precision`: `house` is a door-level match, `street` and `city` are approximate. When nothing fits, the answer is empty rather than a guess. Exact lookups run at about 3,000 per second on one laptop core.

## Compared with city-level libraries

Packages such as `reverse_geocoder` return the nearest city from GeoNames, for the whole world. GridPin returns the street and house number, for twenty-one countries: Australia, Austria, Belgium, Brazil, Canada, Czechia, Denmark, Finland, France, Germany, Italy, Mexico, the Netherlands, New Zealand, Norway, Poland, Portugal, Serbia, Spain, Switzerland and the United States. If a city is enough, or you need another country, the city-level packages are the right tool.
