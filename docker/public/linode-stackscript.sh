#!/bin/bash
# <UDF name="GRIDPIN_COUNTRY" label="Country of the address file (GridPin answers only for this country)" oneOf="at,au,be,br,ca,ch,cz,de,dk,es,fi,fr,it,mx,nl,no,nz,pl,pt,rs,us" default="rs" />
# <UDF name="GRIDPIN_PORT" label="Port on 127.0.0.1 (the server is not reachable from the internet)" default="8080" />
#
# GridPin offline geocoder: one country's address file and the GridPin server in Docker, listening on 127.0.0.1 only.
# Countries: Australia, Austria, Belgium, Brazil, Canada, Czechia, Denmark, Finland, France, Germany, Italy, Mexico, Netherlands, New Zealand, Norway,
# Poland, Portugal, Serbia, Spain, Switzerland, United States. For addresses in other countries there are no answers.
# Tested image: Ubuntu 24.04 LTS (also Debian 12+ and Ubuntu 22.04+ with apt). Runs as root on the first boot.
# Nothing is sent anywhere but the image download from ghcr.io; the server has no telemetry and no account.
# Source and help: https://github.com/gridpin/gridpin/tree/main/docker/public  ·  contact@gridpin.dev
set -euo pipefail
exec > >(tee -a /var/log/gridpin-stackscript.log) 2>&1

VERSION=0.14.0
COUNTRY=${GRIDPIN_COUNTRY:-rs}
PORT=${GRIDPIN_PORT:-8080}
IMAGE="ghcr.io/gridpin/gridpin:$COUNTRY-$VERSION"
# Memory the server wants for each country's file, in MB (the file stays in memory).
MEMORY='at 168
au 278
be 200
br 903
ca 337
ch 179
cz 188
de 421
dk 181
es 341
fi 185
fr 546
it 411
mx 307
nl 247
no 169
nz 162
pl 250
pt 208
rs 165
us 1790'

fail() { echo "gridpin: $*" >&2; exit 1; }
# The country images are built for x86_64 only (every Linode plan is x86_64).
[ "$(uname -m)" = x86_64 ] || fail "the GridPin images are built for x86_64; this machine is $(uname -m)"
need=$(awk -v c="$COUNTRY" '$1 == c {print $2}' <<<"$MEMORY")
[ -n "$need" ] || fail "unknown country '$COUNTRY'; one of: $(awk '{printf "%s ", $1}' <<<"$MEMORY")"
case "$PORT" in '' | *[!0-9]*) fail "the port is a number" ;; esac
[ "$PORT" -ge 1 ] && [ "$PORT" -le 65535 ] || fail "the port is between 1 and 65535"
have=$(awk '/MemTotal/ {print int($2 / 1024)}' /proc/meminfo)
[ "$have" -ge "$need" ] || fail "the $COUNTRY file wants about $need MB of memory, this machine has $have MB: choose a larger plan"

if ! command -v docker >/dev/null 2>&1; then
	export DEBIAN_FRONTEND=noninteractive
	apt-get update -q
	apt-get install -y -q docker.io curl ca-certificates
fi
systemctl enable --now docker

# The tag names a release and does not move: an image already here is that image.
docker image inspect "$IMAGE" >/dev/null 2>&1 || docker pull "$IMAGE"
docker rm -f gridpin >/dev/null 2>&1 || true
# Published on 127.0.0.1 only: Docker's own port rules bypass ufw, so a public port would be open whatever the firewall says.
docker run -d --name gridpin --restart unless-stopped -p "127.0.0.1:$PORT:8080" "$IMAGE"

for _ in $(seq 1 60); do
	curl -fsS "http://127.0.0.1:$PORT/health" >/dev/null 2>&1 && break
	sleep 2
done
curl -fsS "http://127.0.0.1:$PORT/health" >/dev/null || fail "the server did not answer on 127.0.0.1:$PORT; see: docker logs gridpin"

cat > /root/GRIDPIN.txt <<EOF
GridPin $VERSION, country $COUNTRY, listening on 127.0.0.1:$PORT only (not reachable from the internet).

Ask it on this machine:
  curl -G "http://127.0.0.1:$PORT/v1/geocode" --data-urlencode "q=<an address in this country>"
  curl "http://127.0.0.1:$PORT/v1/reverse?lat=<latitude>&lon=<longitude>"
Answers carry precision (house, interp, street, city) and weak: true when they need a check.

Use it from your own computer without opening anything (recommended):
  ssh -N -L $PORT:127.0.0.1:$PORT root@<this machine's IP>     then ask http://127.0.0.1:$PORT on your computer

Open it to the internet behind a key and HTTPS (needs a domain that points at this machine):
  docker rm -f gridpin
  curl -fsSL https://raw.githubusercontent.com/gridpin/gridpin/v$VERSION/docker/public/install.sh | sh -s -- $COUNTRY <your domain>
  (a random key is made; only Caddy listens on ports 80 and 443; every request needs the key)

Close it again (back to 127.0.0.1 only):
  cd /opt/gridpin && docker compose down
  docker run -d --name gridpin --restart unless-stopped -p 127.0.0.1:$PORT:8080 $IMAGE

Do not publish port 8080 with -p 8080:8080: the server would answer anyone, without a key.
Stop and remove:  docker rm -f gridpin && docker rmi $IMAGE
Log of this setup: /var/log/gridpin-stackscript.log
EOF
cp /root/GRIDPIN.txt /etc/motd
cat /root/GRIDPIN.txt
