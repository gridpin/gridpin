"""One sensor per device tracker: its address, from your own server. A new position is asked at once; a server that
does not answer makes the sensor unavailable and is asked again every minute."""
import logging
from datetime import timedelta

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_state_added_domain, async_track_state_change_event

from .client import ServerError, reverse
from .format import point_of, state_of

_LOGGER = logging.getLogger(__name__)
SCAN_INTERVAL = timedelta(minutes=1)


async def async_setup_entry(hass, entry, async_add_entities):
    known = set()

    @callback
    def add(trackers):
        new = [t for t in trackers if t not in known]
        known.update(new)
        async_add_entities([GridPinAddress(entry.data["server"], t) for t in new])

    @callback
    def appeared(event):
        add([event.data["entity_id"]])

    # trackers come from other integrations: some are there already, the rest appear later (after a restart, all of them)
    entry.async_on_unload(async_track_state_added_domain(hass, "device_tracker", appeared))
    add([s.entity_id for s in hass.states.async_all("device_tracker")])


class GridPinAddress(SensorEntity):
    _attr_icon = "mdi:map-marker"

    def __init__(self, server, tracker):
        self._server, self._tracker = server, tracker
        self._answered = None  # the point the state belongs to
        self._attr_name = f"GridPin {tracker.split('.', 1)[1]}"
        self._attr_unique_id = f"gridpin_{tracker}"

    async def async_added_to_hass(self):
        self.async_on_remove(async_track_state_change_event(self.hass, [self._tracker], self._moved))
        self.async_schedule_update_ha_state(force_refresh=True)

    @callback
    def _moved(self, _event):
        self.async_schedule_update_ha_state(force_refresh=True)

    async def async_update(self):
        point = point_of(self.hass.states.get(self._tracker))
        if point is None:
            self._answered, self._attr_available = None, True
            self._attr_native_value, self._attr_extra_state_attributes = None, {}
            return
        if point == self._answered and self._attr_available:
            return
        try:
            body = await reverse(async_get_clientsession(self.hass), self._server, *point)
        except ServerError as error:
            if self._attr_available:
                _LOGGER.warning("GridPin server at %s: %s; %s is unavailable until it answers", self._server, error, self.entity_id)
            self._attr_available = False
            return
        if not self._attr_available:
            _LOGGER.info("GridPin server at %s answers again", self._server)
        self._answered, self._attr_available = point, True
        self._attr_native_value, self._attr_extra_state_attributes = state_of(body)
