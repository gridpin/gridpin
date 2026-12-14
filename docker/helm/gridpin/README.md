# GridPin Helm chart

GridPin is an offline geocoder: it turns an address into a point and a point into the nearest addresses from a country
file on local disk. This chart runs `gridpin serve` in Kubernetes, one Deployment and one Service per country. Each
image carries its country file, so the server needs no network, no API key and no database.

## Install

```bash
helm install gridpin oci://ghcr.io/gridpin/charts/gridpin --set 'countries={fr,de}'
```

Then, from inside the cluster (or after `kubectl port-forward svc/gridpin-fr 8080`):

```bash
curl "http://gridpin-fr:8080/search?q=1+rue+de+la+Paix,+Paris&format=json"
```

The server answers its own API (`/v1/…`, listed at `/`) and the paths of Nominatim (`/search`, `/reverse`) and
Photon (`/photon/api`). The country codes are those of the release's images: `gridpin sheets list` prints them, and
the [sheets page](https://gridpin.dev/from/helm/layers) names each file and its sources.

## Values

| Value | Default | What it does |
|---|---|---|
| `countries` | `[fr]` | One Deployment and Service `gridpin-<code>` per country code |
| `image.repository` | `ghcr.io/gridpin/gridpin` | Set it to a mirror inside your network for a cluster without internet access |
| `image.tag` | the chart's `appVersion` | The release; the image used is `<repository>:<code>-<tag>` |
| `image.pullPolicy` | `IfNotPresent` | |
| `port` | `8080` | The port the server listens on, its readiness probe and its Service |
| `replicas` | `1` | Replicas of each country |
| `resources` | 512 Mi requested, 2 Gi limit | The largest country file is about 1.5 GB |
| `nodeSelector` | `kubernetes.io/arch: amd64` | The images are built for linux/amd64 only; `{}` in a values file, or `--set nodeSelector=null`, schedules anywhere |

## Limits

- Images are linux/amd64 only. On arm64 nodes they run only under emulation, slowly.
- The readiness probe asks `/health`, which answers while the server is still warming up after a start: the first
  queries of a new pod are correct but slower (seconds on the largest files).
- Images of 0.11.0 and later stop on SIGTERM: at once when idle, after the requests in flight end otherwise (25 s at
  most, inside the 30 s grace period). Images of 0.10.0 do not hear SIGTERM, and stopping a pod waits the 30 s. Nothing
  is lost, the server keeps no state.
- One country per pod. Several countries in one server, keys per client and metrics are in the
  [documentation](https://gridpin.dev/from/helm/docs#multi-sheet).
- The country files come from Overture Maps and national open data under their own licenses; the
  [attributions](https://gridpin.dev/from/helm/layers) are inside each image at `/usr/share/doc/gridpin/ATTRIBUTIONS.md`.

The chart is Apache-2.0. Source and issues: <https://github.com/gridpin/gridpin>.
