"""The form: the address of the GridPin server, checked by asking it before it is saved."""
from urllib.parse import urlsplit

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from . import DOMAIN
from .client import ServerError, reverse
from .format import server_url

DEFAULT = "http://127.0.0.1:8080"


class GridPinFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        typed = DEFAULT
        if user_input is not None:
            typed = user_input["server"]
            server = server_url(typed)
            if server is None:
                errors["server"] = "invalid_url"
            else:
                try:
                    await reverse(async_get_clientsession(self.hass), server, 0.0, 0.0)
                except ServerError as error:
                    errors["base"] = error.reason
                else:
                    return self.async_create_entry(title=urlsplit(server).netloc, data={"server": server})
        schema = vol.Schema({vol.Required("server", default=typed): str})
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)
