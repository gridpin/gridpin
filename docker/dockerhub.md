# GridPin: an offline geocoder in a container

GridPin turns addresses into coordinates and coordinates into addresses on your own machine. Each image holds the
`gridpin serve` server and one country file; queries never leave the container, there is no API key and no account.
The server speaks its own JSON API and Nominatim-compatible paths, so an app that already talks to Nominatim can
point at it.

```sh
docker run --rm -p 127.0.0.1:8080:8080 gridpin/gridpin:us
curl 'http://127.0.0.1:8080/search?q=1600+Pennsylvania+Ave+NW,+Washington,+DC&format=json'
```

## Tags

- `<country>` — the newest release for that country, for example `us`; `<country>-<version>` pins a release.
  The countries are listed at https://gridpin.dev/from/dockerhub/countries.
- `engine` — the server without a country file: mount your own sheet at `/data/sheet.bin`.

The images run as a non-root user and need no network at runtime.

## Where the images come from

These are the same images as `ghcr.io/gridpin/gridpin`, copied byte for byte by the release workflow, so the digest
is the same on both registries. GitHub Container Registry is the main address: Docker Hub limits pulls without a
login, so CI pipelines are better served by `ghcr.io/gridpin/gridpin`.

- Guide: https://gridpin.dev/from/dockerhub/docker-geocoding
- Source and releases: https://github.com/gridpin/gridpin
- License: Apache-2.0; the country files carry the attributions of their sources (`/usr/share/doc/gridpin/ATTRIBUTIONS.md` in the image)
