# gridpin for Node.js

Offline geocoder: an address to coordinates and back, from one local file per country (a "sheet"). No API
key, no rate limit, no query leaves the machine. The same engine as the `gridpin` CLI, Python package, R
package and DuckDB extension, through its C interface.

```js
const { Geocoder, sheets } = require('gridpin');

const sheet = await sheets.fetch('us');          // once: download, check size and SHA-256 against the signed release
const g = new Geocoder(sheet);
g.geocode('1600 Pennsylvania Ave NW, Washington, DC', { k: 1 });
// [{ lat: 38.8976751, lon: -77.036547, precision: 'house', street: 'PENNSYLVANIA Avenue Northwest',
//    housenumber: '1600', commune: 'Washington', postcode: '20500', confidence: 0.95, weak: false, ... }]
g.geocodeMany(['10 Downing St', null, '350 5th Ave, New York']);   // one list per row, input order kept
g.reverse(38.8977, -77.0365);
g.close();
```

- `weak: true` marks an answer the engine itself says needs a check before use (city level, low confidence,
  or a fuzzy street with middling confidence). An exact house on an exact street is never weak.
- Sheets live where the CLI and gridpin-mcp keep them: `GRIDPIN_HOME`, else `$XDG_CACHE_HOME/gridpin`, else
  `~/.cache/gridpin`. `sheets.list()`, `sheets.where('us')`, `sheets.verify('us')`; `GRIDPIN_OFFLINE=1` forbids
  downloads.
- `geocodeMany` runs on the calling thread: for large batches, use a worker thread.

## Common tasks

- **Geocode a list or a CSV of addresses in Node.js without an API key.** `g.geocodeMany(rows)` returns one list per
  row, in input order; nothing is sent anywhere. Guide: <https://gridpin.dev/from/npm-node/node-geocoding>
- **Offline reverse geocoding: coordinates to the nearest street address.** `g.reverse(lat, lon)` reads the same local
  file. Guide: <https://gridpin.dev/from/npm-node/reverse-geocoding>
- **Geocode addresses that must not leave the machine.** The engine makes no network request per address, and
  `GRIDPIN_OFFLINE=1` forbids even the one-time download of a country file.
  Guide: <https://gridpin.dev/from/npm-node/geocoding-privacy>

Countries, data sources and licenses: https://gridpin.dev/from/npm-node. Engine: Apache-2.0. Country sheet data:
Overture Maps and national open address sources; the optional world sheet of towns also carries place names from OpenStreetMap contributors (ODbL).
