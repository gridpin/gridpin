# GridPin for Home Assistant

A sensor per device tracker whose state is its street address. The address comes from **your own GridPin server**
(`gridpin serve`) on your network, so no cloud service sees where you are.

| Entity | State | Attributes |
|---|---|---|
| `sensor.gridpin_<tracker>` | `20 Rue de Rivoli, 75004 Paris 4e Arrondissement` | `distance_m` to that address, `match_level`, `commune`, `latitude`, `longitude` |

## You need a server

GridPin answers from one file per country. Files exist for Australia, Austria, Belgium, Brazil, Canada, Czechia, Denmark, Finland, France, Germany, Italy, Mexico,
the Netherlands, New Zealand, Norway, Poland, Portugal, Serbia, Spain, Switzerland and the United States.

With Docker, on any machine of your network (the tag is the country: `at au be br ca ch cz de dk es fi fr it mx nl no nz pl pt rs us`; the
image is linux/amd64):

```bash
docker run -d --restart unless-stopped -p 8080:8080 ghcr.io/gridpin/gridpin:us
```

Or with the [GridPin program](https://gridpin.dev/from/hacs/docs#install):

```bash
gridpin serve "$(gridpin sheets fetch us)" --host 0.0.0.0
```

The server answers everyone who can reach its port: keep it inside your network.

## Install

With [HACS](https://hacs.xyz):

1. In HACS, search for *GridPin*.
2. Download *GridPin* and restart Home Assistant.

If the search does not find it yet, add the repository by hand: HACS → three dots → *Custom repositories* →
`https://github.com/gridpin/home-assistant-gridpin`, type *Integration*, then download as above.

Or copy the folder `custom_components/gridpin` into the `custom_components` folder of your configuration and restart.

Then *Settings → Devices & services → Add integration → GridPin*, and give the address of the server, for example
`http://192.168.1.20:8080`. The form asks the server before it saves the address and says what is wrong if it does not
answer.

## What it does and does not do

- Every tracker gets its sensor, also one that appears later. A new position is asked at once; a tracker that stands
  still is not asked again.
- A tracker without coordinates (by router, or a phone that is off) has the state `unknown`; so does a point outside
  the country file.
- When the server does not answer, the sensor is `unavailable`, the log says why once, and the server is asked again
  every minute.
- The nearest stored address can be the neighbour's. Use `distance_m` in your automations, for example only when it is
  under 50.
- The house number is written first in every country.
- A server that asks for a key is not supported.

Positions are sent only to the server you set. The integration has no telemetry and no other network access.

## Checked with

Home Assistant 2026.3.1, 2026.10.4 and 2026.11.3.

This repository is assembled from
[gridpin/gridpin](https://github.com/gridpin/gridpin/tree/main/integrations/home-assistant), where the source and the
tests are. GridPin maintains the integration; its text and code were prepared with an AI assistant. Issues are welcome
here. Licence: Apache-2.0.
