"""The integration inside a real Home Assistant core (pytest-homeassistant-custom-component) against a real
`gridpin serve` on the Monaco smoke sheet: `make test-home-assistant`. The name keeps it out of the ordinary test run,
which has no Home Assistant; tests/test_format.py holds what needs none."""
import asyncio
import os
import re
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

import pytest
from aiohttp import ClientTimeout, web
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed, get_test_config_dir

BIN, SHEET = os.environ["GRIDPIN_TEST_BIN"], os.environ["GRIDPIN_TEST_SHEET"]
MOULINS = {"latitude": 43.7436, "longitude": 7.4285}
CASINO = {"latitude": 43.7392, "longitude": 7.4275}
HOME = "27 Boulevard des Moulins, 98000 Monaco"


INTEGRATION = Path(__file__).resolve().parents[1] / "custom_components"


@pytest.fixture(autouse=True)
def real_things(enable_custom_integrations, socket_enabled):
    """Home Assistant looks for custom_components in its configuration folder; add ours to where it looks."""
    if get_test_config_dir() not in sys.path:
        sys.path.insert(0, get_test_config_dir())
    import custom_components
    if str(INTEGRATION) not in list(custom_components.__path__):
        custom_components.__path__.append(str(INTEGRATION))
    yield


def start(port=0):
    proc = subprocess.Popen([BIN, "serve", SHEET, "--port", str(port)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    return proc, re.search(r"http://127\.0\.0\.1:\d+", proc.stdout.readline()).group()


def stop(proc):
    proc.terminate()
    proc.wait()


@pytest.fixture
def server():
    proc, url = start()
    yield url
    stop(proc)


async def fake(status, text):
    """A server that answers everything with one status and text; returns (url, close)."""
    async def answer(_request):
        return web.Response(status=status, text=text, content_type="application/json")
    app = web.Application()
    app.router.add_route("*", "/{tail:.*}", answer)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    return f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}", runner.cleanup


async def settle(hass):
    for _ in range(40):
        await hass.async_block_till_done(wait_background_tasks=True)
        await asyncio.sleep(0.01)


async def add(hass, url):
    entry = MockConfigEntry(domain="gridpin", data={"server": url}, title=url)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await settle(hass)
    return entry


async def minute(hass, n=1):
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=61 * n))
    await settle(hass)


async def submit(hass, text):
    flow = await hass.config_entries.flow.async_init("gridpin", context={"source": SOURCE_USER})
    assert flow["type"] is FlowResultType.FORM and flow["errors"] == {}
    return await hass.config_entries.flow.async_configure(flow["flow_id"], {"server": text})


async def test_the_form_saves_a_server_that_answers(hass, server):
    done = await submit(hass, f" {server}/ ")
    assert done["type"] is FlowResultType.CREATE_ENTRY
    assert done["data"] == {"server": server} and done["title"] == server.removeprefix("http://")
    again = await hass.config_entries.flow.async_init("gridpin", context={"source": SOURCE_USER})
    assert again["type"] is FlowResultType.ABORT and again["reason"] == "single_instance_allowed"


@pytest.mark.parametrize(("status", "text", "reason"), [
    (401, '{"error":"key"}', "key_required"), (403, "{}", "key_required"), (404, "{}", "not_gridpin"),
    (500, '{"results":[]}', "not_gridpin"), (200, "<html>", "not_gridpin"), (200, "[]", "not_gridpin"),
    (200, '{"results":{}}', "not_gridpin"), (200, '{"status":"ok"}', "not_gridpin")])
async def test_the_form_says_what_is_wrong_with_a_server(hass, status, text, reason):
    url, close = await fake(status, text)
    try:
        shown = await submit(hass, url)
    finally:
        await close()
    assert shown["type"] is FlowResultType.FORM and shown["errors"] == {"base": reason}


async def test_the_form_says_that_nobody_answers_and_keeps_what_was_typed(hass, server):
    shown = await submit(hass, "http://127.0.0.1:1")
    assert shown["errors"] == {"base": "cannot_connect"}
    assert [k.default() for k in shown["data_schema"].schema] == ["http://127.0.0.1:1"]
    shown = await hass.config_entries.flow.async_configure(shown["flow_id"], {"server": "127.0.0.1:8080"})
    assert shown["errors"] == {"server": "invalid_url"}
    done = await hass.config_entries.flow.async_configure(shown["flow_id"], {"server": server})
    assert done["type"] is FlowResultType.CREATE_ENTRY


async def test_a_server_that_never_answers_is_no_answer(hass, monkeypatch):
    from custom_components.gridpin import client
    monkeypatch.setattr(client, "TIMEOUT", ClientTimeout(total=0.3))
    over = asyncio.Event()

    async def silent(_reader, writer):
        await over.wait()
        writer.close()
    server = await asyncio.start_server(silent, "127.0.0.1", 0)
    try:
        shown = await asyncio.wait_for(submit(hass, f"http://127.0.0.1:{server.sockets[0].getsockname()[1]}"), 2)
    finally:
        over.set()
        server.close()
        await settle(hass)
    assert shown["errors"] == {"base": "cannot_connect"}


async def test_every_error_has_its_words():
    import json
    folder = INTEGRATION / "gridpin"
    words = json.loads((folder / "translations" / "en.json").read_text())["config"]["error"]
    used = set(re.findall(r'ServerError\("(\w+)"', (folder / "client.py").read_text())) | {"invalid_url"}
    assert set(words) == used


async def test_the_address_of_a_tracker_and_a_new_position(hass, server):
    hass.states.async_set("device_tracker.phone", "home", MOULINS)
    await add(hass, server)
    state = hass.states.get("sensor.gridpin_phone")
    assert state.state == HOME
    assert state.attributes["commune"] == "Monaco" and state.attributes["distance_m"] < 20
    hass.states.async_set("device_tracker.phone", "not_home", CASINO)
    await settle(hass)
    moved = hass.states.get("sensor.gridpin_phone")
    assert moved.state not in (HOME, STATE_UNKNOWN, STATE_UNAVAILABLE)
    assert abs(moved.attributes["latitude"] - CASINO["latitude"]) < 0.002


async def test_a_tracker_that_appears_later_gets_its_sensor_once(hass, server, caplog):
    await add(hass, server)
    assert hass.states.get("sensor.gridpin_car") is None
    hass.states.async_set("device_tracker.car", "home", MOULINS)
    await settle(hass)
    assert hass.states.get("sensor.gridpin_car").state == HOME
    hass.states.async_remove("device_tracker.car")
    hass.states.async_set("device_tracker.car", "home", MOULINS)
    await settle(hass)
    assert [s.entity_id for s in hass.states.async_all("sensor")] == ["sensor.gridpin_car"]
    assert "unique" not in caplog.text


async def test_no_coordinates_is_unknown_and_not_the_last_address(hass, server):
    hass.states.async_set("device_tracker.phone", "home", MOULINS)
    await add(hass, server)
    assert hass.states.get("sensor.gridpin_phone").state == HOME
    hass.states.async_set("device_tracker.phone", STATE_UNAVAILABLE, {})
    await settle(hass)
    state = hass.states.get("sensor.gridpin_phone")
    assert state.state == STATE_UNKNOWN and "commune" not in state.attributes
    hass.states.async_set("device_tracker.phone", "home", MOULINS)
    await settle(hass)
    assert hass.states.get("sensor.gridpin_phone").state == HOME


async def test_a_point_outside_the_sheet_is_unknown(hass, server):
    hass.states.async_set("device_tracker.phone", "home", {"latitude": 0.0, "longitude": 0.0})
    await add(hass, server)
    assert hass.states.get("sensor.gridpin_phone").state == STATE_UNKNOWN


async def test_a_stopped_server_is_unavailable_said_once_and_comes_back(hass, caplog):
    proc, url = start()
    hass.states.async_set("device_tracker.phone", "home", MOULINS)
    await add(hass, url)
    assert hass.states.get("sensor.gridpin_phone").state == HOME
    stop(proc)
    hass.states.async_set("device_tracker.phone", "not_home", CASINO)
    await settle(hass)
    assert hass.states.get("sensor.gridpin_phone").state == STATE_UNAVAILABLE
    await minute(hass)
    said = [r for r in caplog.records if r.levelname == "WARNING" and "GridPin server at" in r.message]
    assert len(said) == 1 and url in said[0].message and "no answer" in said[0].message
    assert "Traceback" not in caplog.text
    proc, _ = start(int(url.rsplit(":", 1)[1]))
    try:
        await minute(hass, 2)
        state = hass.states.get("sensor.gridpin_phone")
        assert state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN, HOME)
    finally:
        stop(proc)


async def test_a_tracker_back_where_it_was_is_asked_again_after_a_stop(hass):
    proc, url = start()
    hass.states.async_set("device_tracker.phone", "home", MOULINS)
    await add(hass, url)
    stop(proc)
    for point in (CASINO, MOULINS):
        hass.states.async_set("device_tracker.phone", "home", point)
        await settle(hass)
    assert hass.states.get("sensor.gridpin_phone").state == STATE_UNAVAILABLE
    proc, _ = start(int(url.rsplit(":", 1)[1]))
    try:
        await minute(hass)
        assert hass.states.get("sensor.gridpin_phone").state == HOME
    finally:
        stop(proc)


@pytest.mark.parametrize(("status", "text"), [(500, "boom"), (200, "<html>"), (200, "[]"), (200, '{"results":"no"}'), (401, "{}")])
async def test_an_error_or_rubbish_is_unavailable_without_a_traceback(hass, caplog, status, text):
    url, close = await fake(status, text)
    try:
        hass.states.async_set("device_tracker.phone", "home", MOULINS)
        await add(hass, url)
    finally:
        await close()
    assert hass.states.get("sensor.gridpin_phone").state == STATE_UNAVAILABLE
    assert "Traceback" not in caplog.text


async def test_a_still_tracker_is_not_asked_again(hass):
    asked = []

    async def answer(request):
        asked.append(request.path_qs)
        return web.json_response({"results": [{"street": "Rue", "commune": "Monaco"}]})
    app = web.Application()
    app.router.add_get("/v1/reverse", answer)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    url = f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}"
    try:
        hass.states.async_set("device_tracker.phone", "home", MOULINS)
        await add(hass, url)
        hass.states.async_set("device_tracker.phone", "home", {**MOULINS, "battery": 7})
        await settle(hass)
        await minute(hass)
        assert asked == ["/v1/reverse?lat=43.743600&lon=7.428500&k=1"]
    finally:
        await runner.cleanup()


async def test_unload_removes_the_sensors_and_stops_following(hass, server):
    hass.states.async_set("device_tracker.phone", "home", MOULINS)
    entry = await add(hass, server)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await settle(hass)
    assert hass.states.get("sensor.gridpin_phone").state == STATE_UNAVAILABLE
    hass.states.async_set("device_tracker.car", "home", MOULINS)
    await settle(hass)
    assert hass.states.get("sensor.gridpin_car") is None
