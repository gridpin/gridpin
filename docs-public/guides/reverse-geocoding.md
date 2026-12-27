# Reverse geocoding: coordinates to a street address, offline

This guide is also on the site: <https://gridpin.dev/from/github/reverse-geocoding>.

Coordinates in, the nearest address out: street, house number, municipality and how far it is. Offline, from a local country file.

## Python

```
import gridpin
from gridpin_mcp import sheets

g = gridpin.Geocoder(str(sheets.download("rs")))
g.reverse(44.8176, 20.4569, 1)
# -> house, Đure Jakšića 3, Stari Grad, distance_m 24.8
```

```
$ gridpin reverse serbia.bin 44.8176 20.4569
```

Reverse results are approximate: streets are indexed by their centroid, so every answer carries `distance_m`. Check it before you treat the answer as the building at that point.

## As an HTTP API

```
$ gridpin serve serbia.bin --port 8080
$ curl "http://127.0.0.1:8080/v1/reverse?lat=44.8176&lon=20.4569"
{"results":[{"commune":"Stari Grad","confidence":0.9204126000404358,"distance_m":24.8,"housenumber":"3","lat":44.817444,"lon":20.4566759,"match_level":"PointAddress","match_status":"M","postcode":"","precision":"house","region":"Grad Beograd","score":0.0,"street":"Đure Jakšića","weak":false}]}
```

The same server answers Nominatim's `/reverse`, so software that expects Nominatim works unchanged: [fleet trackers](https://gridpin.dev/from/github/fleet-tracking-geocoding), [photo libraries](https://gridpin.dev/from/github/immich-reverse-geocoding), [Home Assistant](https://gridpin.dev/from/github/home-assistant-addresses). There is no key and no rate limit, because the server is yours.

## Coverage

Twenty-one countries: Australia, Austria, Belgium, Brazil, Canada, Czechia, Denmark, Finland, France, Germany, Italy, Mexico, the Netherlands, New Zealand, Norway, Poland, Portugal, Serbia, Spain, Switzerland and the United States. Outside them, a city-level library such as `reverse_geocoder` is the simpler choice.
