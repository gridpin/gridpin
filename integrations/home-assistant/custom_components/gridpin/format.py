"""Pure helpers of the GridPin integration: the server address, the request URL, the point of a tracker and the state text of an answer of
/v1/reverse."""
from math import isfinite
from urllib.parse import urlencode, urlsplit


def server_url(text: str) -> str | None:
    """The address without a trailing slash; None when it is not an http address of a host."""
    text = text.strip().rstrip("/")
    try:
        parts = urlsplit(text)
        parts.port  # noqa: B018 — a port that is not a number is a ValueError
    except ValueError:
        return None
    return text if parts.scheme in ("http", "https") and parts.hostname and not (parts.query or parts.fragment) else None


def reverse_url(server: str, lat: float, lon: float) -> str:
    return f"{server.rstrip('/')}/v1/reverse?{urlencode({'lat': f'{lat:.6f}', 'lon': f'{lon:.6f}', 'k': 1})}"


def point_of(state) -> tuple[float, float] | None:
    """The coordinates of a tracker's state object; None when it has none (a tracker by router, a phone that is off)."""
    if state is None:
        return None
    point = state.attributes.get("latitude"), state.attributes.get("longitude")
    return point if all(isinstance(x, (int, float)) and not isinstance(x, bool) and isfinite(x) for x in point) else None


def state_of(body: dict) -> tuple[str | None, dict]:
    """The sensor's state (the address) and attributes from the server's answer; (None, {}) when there is none."""
    hits = (body or {}).get("results") or []
    if not hits:
        return None, {}
    h = hits[0]
    street = " ".join(x for x in (h.get("housenumber") or "", h.get("street") or "") if x)
    place = " ".join(x for x in (h.get("postcode") or "", h.get("commune") or "") if x)
    state = ", ".join(x for x in (street, place) if x)[:255]
    return state or None, {"distance_m": h.get("distance_m"), "match_level": h.get("match_level"),
                           "commune": h.get("commune"), "latitude": h.get("lat"), "longitude": h.get("lon")}
