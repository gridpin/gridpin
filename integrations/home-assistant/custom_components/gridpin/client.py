"""One request to the GridPin server and what can go wrong with it, in words the form and the log can use."""
import asyncio

import aiohttp

from .format import reverse_url

TIMEOUT = aiohttp.ClientTimeout(total=10)


class ServerError(Exception):
    """The server did not answer as a GridPin server does. `reason` is a key of the form's error texts."""

    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(detail)
        self.reason = reason


async def reverse(session: aiohttp.ClientSession, server: str, lat: float, lon: float) -> dict:
    """The JSON body of /v1/reverse for a point; ServerError when there is none."""
    try:
        async with session.get(reverse_url(server, lat, lon), timeout=TIMEOUT) as response:
            if response.status in (401, 403):
                raise ServerError("key_required", f"answered {response.status}: a key is needed")
            if response.status != 200:
                raise ServerError("not_gridpin", f"answered {response.status}")
            body = await response.json(content_type=None)
    except (asyncio.TimeoutError, aiohttp.ClientError) as error:
        raise ServerError("cannot_connect", f"no answer ({type(error).__name__})") from error
    except ValueError as error:
        raise ServerError("not_gridpin", "the answer is not JSON") from error
    if not isinstance(body, dict) or not isinstance(body.get("results"), list):
        raise ServerError("not_gridpin", "the answer has no list of results")
    return body
