# A local geocoding server

This guide is also on the site: <https://gridpin.dev/from/github/geocoding-server>.

One command turns a country file into an HTTP geocoder on your machine: its own JSON API and the Nominatim paths that existing clients already call. No database, no import, and no address leaves the machine.

## Start

```
$ gridpin-fetch us                          # United States, 1.45 GB, checked; prints the path
$ gridpin serve "$(gridpin-fetch us)" --port 8080
listening on http://127.0.0.1:8080
ready: sheet read and fallback tables built in 3.6 s
```

`gridpin` is the command-line program from the [release archive](https://gridpin.dev/from/github/docs#install) (0.7.0 or newer); `gridpin-fetch` comes with `pip install gridpin-mcp` and prints the path of the checked file. The server listens on `127.0.0.1` unless you pass `--host`; `--port 0` picks a free port and prints it on the first line. `GET /health` names the sheet and says `ok` once the start-up tables are built: a few seconds when the file is in the disk cache, up to about 20 seconds for the United States file on a cold start.

## Its own API

```
$ curl "http://127.0.0.1:8080/v1/geocode?q=1600+Pennsylvania+Ave+NW,+Washington,+DC+20500"
{"results":[{"commune":"Washington","confidence":0.949999988079071,"flags":["street_exact","commune_exact","house_rep","pc_exact"],"housenumber":"1600","lat":38.8976751,"lon":-77.036547,"match_level":"PointAddress","match_status":"M","postcode":"20500","precision":"house","score":7.2687788009643555,"street":"PENNSYLVANIA Avenue Northwest","weak":false}]}
```

```
$ curl -X POST http://127.0.0.1:8080/v1/geocode -H "Content-Type: application/json" \
    -d '{"queries": ["233 S Wacker Dr, Chicago, IL 60606", "Nowhere Street 99999, Atlantis"]}'
{"results":[[{"commune":"Chicago","confidence":0.949999988079071,"flags":["street_exact","commune_exact","house_rep","pc_exact"],"housenumber":"233","lat":41.878658,"lon":-87.6358684,"match_level":"PointAddress","match_status":"M","postcode":"60606","precision":"house","score":7.2687788009643555,"street":"South WACKER Drive","weak":false}],[]]}
```

`GET /v1/geocode?q=…` answers `{"results": [...]}`, the same JSON as one line of `gridpin batch`; `k` asks for more candidates. `POST /v1/geocode` takes up to 10,000 queries and answers one list per query, in order; an address the file cannot place gets an empty list, not a guess. `GET /v1/reverse?lat=…&lon=…` gives the nearest address with `distance_m`. Output from `gridpin serve` 0.7.0 on the United States file.

## Clients written for Nominatim

```
from geopy.geocoders import Nominatim

g = Nominatim(user_agent="my-app", domain="127.0.0.1:8080", scheme="http")

loc = g.geocode("233 S Wacker Dr, Chicago, IL 60606")
print(loc.address, loc.latitude, loc.longitude)
# 233 South WACKER Drive, Chicago, 60606 41.878658 -87.6358684

print(g.reverse((41.8787, -87.6359)).address)
# 231 South WACKER Drive, Chicago, 60606
```

`/search`, `/reverse` and `/status` answer in the Nominatim formats `json`, `jsonv2` and `geojson`, with `limit` and `addressdetails=1`, so a client written for Nominatim works once its base URL points at the server. Output from geopy 2.5.0.

## A client that insists on https

The server speaks http. A program that lets you set only the domain usually goes to `https` and reports a TLS error. In your own geopy script, ask for http:

```
import geopy.geocoders
from geopy.geocoders import Nominatim

geopy.geocoders.options.default_scheme = "http"     # for code that builds the geocoder itself
g = Nominatim(user_agent="my-app", domain="127.0.0.1:8080", scheme="http")   # or here
```

A program you cannot change needs a TLS proxy in front. For one machine, a self-signed certificate and this file are enough; for a server on the internet take [the setup with Caddy](https://gridpin.dev/from/github/geocoding-server-internet):

```
$ openssl req -x509 -newkey rsa:2048 -nodes -days 365 -keyout key.pem -out cert.pem \
    -subj /CN=localhost -addext subjectAltName=DNS:localhost,IP:127.0.0.1
```

```
import http.client, http.server, ssl

class Front(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        up = http.client.HTTPConnection("127.0.0.1", 8080, timeout=60)
        up.request("GET", self.path)
        answer = up.getresponse()
        body = answer.read()
        self.send_response(answer.status)
        self.send_header("Content-Type", answer.headers["Content-Type"])
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

server = http.server.ThreadingHTTPServer(("127.0.0.1", 8443), Front)
tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
tls.load_cert_chain("cert.pem", "key.pem")
server.socket = tls.wrap_socket(server.socket, server_side=True)
server.serve_forever()
```

Run `gridpin serve sheet.bin`, then `python https_front.py`, and point the client at `localhost:8443` with `SSL_CERT_FILE=/path/to/cert.pem` set (for programs built on `requests`: `REQUESTS_CA_BUNDLE`). The variable replaces the program's whole list of trusted roots. Run with geopy 2.5.0 on 24 November 2026; the program passes GET requests only.

## A client that takes any answer

A program that reads no confidence takes a neighbour's door for the house. Start the server with `--no-weak` (from 0.11.0) and a doubtful answer is “not found”: [a geocoder that says nothing instead of a wrong address](https://gridpin.dev/from/github/geocoder-without-wrong-answers).

## What is not the same

- No `osm_type` or `osm_id`: the addresses come from Overture Maps and national registries, not from OpenStreetMap.
- No polygons. `/reverse` without `format` answers jsonv2, where Nominatim answers XML; ask `format=xml` for XML.
- Several countries in one process take `--sheets`; a query is asked of the sheet its country names.
- Addresses only: no search for shops or landmarks by name.

In a container: [offline geocoding in Docker](https://gridpin.dev/from/github/docker-geocoding). All paths and fields: [documentation](https://gridpin.dev/from/github/docs#server).
