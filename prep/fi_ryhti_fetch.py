#!/usr/bin/env python3
"""Finland: download the addresses and the buildings of the Ryhti register from the web feature service of Syke.

The daily package of the publisher (open_address.csv.gz) was found incomplete on 2026-12-23: it held no row changed after
2026-08-10, 12 % of the register. The service is complete, so the register is taken from it, one answer of gzip-compressed
CSV per municipality, one thread, a pause between requests, a stop on a second refusal. Rows whose municipality is not in
the list are asked last, and the sum of the rows is compared with the count of the whole layer (resultType=hits).

The files stay compressed as they came (the publisher keeps no earlier editions, so they are the only copy) and are listed
with sha256 in fetch_manifest.json. A second run skips the files the manifest already holds.

    python3 prep/fi_ryhti_fetch.py --codes eval/reference/fi/municipalities.tsv --out data/fi_ryhti/2026-12-23 [--only 231]
"""
import argparse
import csv
import gzip
import hashlib
import io
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SERVICE = "https://paikkatiedot.ymparisto.fi/geoserver/ryhti_building/wfs"
AGENT = "address-register-download/1.0"
PAUSE_S = 2.0
RESPONSE_LIMIT = 100_000          # rows of one answer the service gives at most
BUILDINGS_LIMIT_BYTES = 600_000_000
LAYERS = {
    "open_address": ("address_key", ""),
    "open_building": ("building_key", "building_key,main_purpose,life_cycle_state,demolition_date,apartment_count,"
                                      "completion_date,municipality_number,point_location_geometry_data"),
}


class Refused(RuntimeError):
    """The service refused twice in a row."""


def url(layer: str, cql: str, hits: bool) -> str:
    key, columns = LAYERS[layer]
    query = {"service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": f"ryhti_building:{layer}"}
    if cql:
        query["CQL_FILTER"] = cql
    if hits:
        query["resultType"] = "hits"
    else:
        query.update(outputFormat="csv", sortBy=key)
        if columns:
            query["propertyName"] = columns
    return SERVICE + "?" + urllib.parse.urlencode(query)


def ask(address: str, pause: float = PAUSE_S) -> bytes:
    """The compressed body of one answer; one retry after a refusal, then stop."""
    last = None
    for wait in (0, 30):
        time.sleep(wait)
        request = urllib.request.Request(address, headers={"User-Agent": AGENT, "Accept-Encoding": "gzip"})
        try:
            with urllib.request.urlopen(request, timeout=300) as answer:
                body, packed = answer.read(), answer.headers.get("Content-Encoding") == "gzip"
            time.sleep(pause)
            return body if packed else gzip.compress(body, mtime=0)
        except urllib.error.HTTPError as error:
            if error.code < 500 and error.code != 429:
                raise SystemExit(f"STOP: the service answered {error.code}: {address}") from error
            last = error
        except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
            last = error
    raise Refused(f"refused twice: {address} ({last})")


def matched(body: bytes) -> int:
    found = re.search(rb'numberMatched="(\d+)"', gzip.decompress(body))
    if not found:
        raise SystemExit("STOP: the count answer has no numberMatched: " + gzip.decompress(body)[:300].decode("utf-8", "replace"))
    return int(found.group(1))


def rows_of(body: bytes, key: str) -> int:
    """Rows of a CSV answer; an XML exception or a file without the key column is a stop."""
    text = io.TextIOWrapper(io.BytesIO(gzip.decompress(body)), encoding="utf-8", newline="")
    reader = csv.reader(text)
    header = next(reader, [])
    if key not in header:
        raise SystemExit(f"STOP: the answer is not the table asked for: {header[:3]}")
    return sum(1 for _ in reader)


def filters(layer: str, code: str, split: bool) -> list[tuple[str, str]]:
    """(name, filter) of the answers a municipality is asked in: one, or sixteen by the first digit of the key."""
    base = f"municipality_number='{code}'"
    if not split:
        return [(code, base)]
    key = LAYERS[layer][0]
    return [(f"{code}_{digit}", f"{base} AND {key} LIKE '{digit}%'") for digit in "0123456789abcdef"]


def entry(body: bytes, rows: int, cql: str) -> dict:
    return {"rows": rows, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(), "filter": cql,
            "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}


def fetch(layer: str, codes: list[str], out: Path, manifest: dict, save) -> None:
    folder = out / layer
    folder.mkdir(parents=True, exist_ok=True)
    done = manifest["files"]
    total = 0

    def one(name: str, cql: str) -> bool:
        """Take one answer; False when it is cut at the limit of the service."""
        nonlocal total
        label = f"{layer}/{name}.csv.gz"
        if label not in done:
            body = ask(url(layer, cql, False))
            got = rows_of(body, LAYERS[layer][0])
            if got >= RESPONSE_LIMIT:
                return False
            part = (out / label).with_suffix(".part")
            part.write_bytes(body)
            part.rename(out / label)
            done[label] = entry(body, got, cql)
            save()
        total += done[label]["bytes"]
        return True

    for number, code in enumerate(codes, 1):
        split = f"{layer}/{code}_0.csv.gz" in done or not one(*filters(layer, code, False)[0])
        if split and not all([one(*item) for item in filters(layer, code, True)]):
            raise SystemExit(f"STOP: {layer} {code}: a sixteenth of the municipality is still over the limit of one answer")
        if layer == "open_building" and total / number * len(codes) > BUILDINGS_LIMIT_BYTES and number >= 20:
            raise SystemExit(f"STOP: buildings are heading for {total / number * len(codes) / 1e6:.0f} MB, over the agreed 600 MB")
        if number % 10 == 0 or number == len(codes):
            print(f"{datetime.now():%H:%M:%S} {layer}: {number}/{len(codes)} municipalities, {total / 1e6:.1f} MB", flush=True)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--codes", type=Path, required=True, help="tab-separated list whose first column is the municipality code")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--layer", choices=sorted(LAYERS), action="append")
    parser.add_argument("--only", action="append", help="municipality code; for a trial")
    args = parser.parse_args(argv)
    codes = [line.split("\t")[0] for line in args.codes.read_text(encoding="utf-8").splitlines()[1:] if line.strip()]
    if len(codes) != 308 or not all(re.fullmatch(r"\d{3}", code) for code in codes):
        raise SystemExit(f"STOP: {len(codes)} municipality codes, 308 expected")
    trial = bool(args.only)
    codes = [code for code in codes if not trial or code in args.only]
    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / "fetch_manifest.json"
    manifest = json.loads(path.read_text()) if path.is_file() else {"service": SERVICE, "files": {}, "layers": {}}

    def save() -> None:
        path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1, sort_keys=True) + "\n")

    for layer in args.layer or sorted(LAYERS):
        before = matched(ask(url(layer, "", True)))
        fetch(layer, codes, args.out, manifest, save)
        if trial:
            continue
        listed = ",".join(f"'{code}'" for code in codes)
        rest = f"municipality_number NOT IN ({listed}) OR municipality_number IS NULL"
        label = f"{layer}/rest.csv.gz"
        if label not in manifest["files"]:
            body = ask(url(layer, rest, False))
            (args.out / label).write_bytes(body)
            manifest["files"][label] = entry(body, rows_of(body, LAYERS[layer][0]), "municipality not in the list")
        after = matched(ask(url(layer, "", True)))
        got = sum(one["rows"] for name, one in manifest["files"].items() if name.startswith(layer + "/"))
        manifest["layers"][layer] = {"rows_service_before": before, "rows_service_after": after, "rows_files": got}
        save()
        print(f"{layer}: files {got} rows, service {before} before and {after} after", flush=True)
        if abs(got - after) > after * 0.001:
            raise SystemExit(f"STOP: {layer}: the files and the service differ by {got - after} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
