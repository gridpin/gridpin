# When GridPin is the wrong tool

This guide is also on the site: <https://gridpin.dev/from/github/when-gridpin-is-the-wrong-tool>.

GridPin turns addresses into coordinates from a country file on your own machine. These are the jobs it does not do, and what to look at for each.

## If you need this, take something else

Links read on 2026-12-07.

| If you need | What GridPin does | Look at instead |
|---|---|---|
| **Your addresses are in a country without a file** | There is no file for the rest of the world. An address from elsewhere is looked up in the country you loaded, so it can come back as a far namesake with a low score. | A geocoder with worldwide coverage: [Nominatim](https://nominatim.org/) |
| **You need shops, restaurants or landmarks anywhere in the world** | A country GridPin covers has an optional place names file; outside those countries there is nothing. | A places service: [Google Places API](https://developers.google.com/maps/documentation/places/web-service/overview), [Foursquare Places API](https://foursquare.com/products/places-api/) |
| **You need the door of a building, or a point on its roof** | The point is the one the country's open address data holds, or a place computed between address ranges. The answer does not say whether it is the door, the roof or the middle of the plot. | A service that returns building entrances: [Google Geocoding API, destinations](https://developers.google.com/maps/documentation/geocoding/search-for-destinations) |
| **You need suggestions as people type, for any country, straight from a web page** | The GridPin server suggests addresses from the files it has loaded, and you run that server. | A hosted autocomplete service: [Google Place Autocomplete](https://developers.google.com/maps/documentation/javascript/place-autocomplete-overview), [Mapbox Search Box API](https://docs.mapbox.com/api/search/search-box/) |
| **You need a house built last month, or to know that mail reaches it today** | Country files change with releases, not every day, and an address in a file is not proof of mail delivery. | The register's own service, or a delivery check: [Base Adresse Nationale (France)](https://adresse.data.gouv.fr/), [Smarty delivery point validation (United States)](https://www.smarty.com/product-features/metadata) |
| **You need a contract that guarantees uptime, with support at any hour** | GridPin is software on your machine. The plans we sell include no uptime guarantee and no round-the-clock support. | A hosted service sold with such a contract: [Google Maps Platform service level agreement](https://cloud.google.com/maps-platform/terms/sla) |
| **Your country has no open address register** | Any tool built on open data, GridPin included, has holes there: a street nobody published cannot be found. | A provider with its own surveyed data: [TomTom Geocoding API](https://docs.tomtom.com/geocoding-api/documentation/product-information/introduction) |

Names belong to their projects and owners. Naming a service here is not a rating of it, and each link was read on the date shown at the top of the table.

## What the wrong job looks like

The country files today: Australia, Austria, Belgium, Brazil, Canada, Czechia, Denmark, Finland, France, Germany, Italy, Mexico, Netherlands, New Zealand, Norway, Poland, Portugal, Serbia, Spain, Switzerland and United States. A London address asked of the file of the United States comes back as a house on another continent; `confidence` 0.2 and the flag `ambiguous_far` say how little to trust it:

```
$ gridpin query usa.bin "221B Baker Street, London" -k 1
{"lat":35.0629128,"lon":-85.3002032,"precision":"house","score":-7.3347874,"confidence":0.2,"street":"BAKER Street","housenumber":"221","commune":"Chattanooga","postcode":"37405","flags":["street_exact","ambiguous_far","dropped_suffix"],"weak":false,"match_level":"PointAddress","match_status":"M"}
gridpin: 5 places match; add the city to choose: Chattanooga 37405 | Allentown 18103 | Rock Hill 29730 | Jonesboro 72401 | San Angelo
```

A bakery asked by name of an address file comes back as the city, marked `weak`:

```
$ gridpin query france.bin "Boulangerie Poilâne, Paris" -k 1
{"lat":48.85981560445084,"lon":2.3426802068672825,"precision":"city","score":0.0,"confidence":0.05,"street":"","commune":"paris","postcode":"","flags":["place_prefix_group"],"weak":true,"match_level":"Locality","match_status":"T"}
```

## Four questions before you choose

- Is every country you need in the list of country files?
- Are you looking up postal addresses rather than business names?
- Is the address point of the open data enough, without a door or a roof?
- Can your data be as new as the last release, and can you run the software yourself?

Four times yes: [try it](https://gridpin.dev/from/github/docs#get-started). A single no: the table above names where to look. Gaps inside the covered countries: [where GridPin works and where it does not](https://gridpin.dev/from/github/country-coverage-honest).
