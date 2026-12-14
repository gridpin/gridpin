"""GridPin live demo for Streamlit Community Cloud: geocode an address, a point clicked on the map, or a list.

The app downloads a country sheet once (checked against the signed GridPin release) and geocodes from it on the
server running the app; queries are not sent to any geocoding service. Run locally:

    pip install -r requirements.txt
    streamlit run streamlit_app.py

The logic lives in demo_core.py; this file draws the page.
"""

from __future__ import annotations

import base64
from html import escape
from pathlib import Path
from typing import List, Optional

from demo_core import (  # noqa: F401  (EXAMPLES, POINTS, rows, geocode, reverse are read by the tests)
    ADDED, COLUMNS, DEFAULT_COUNTRY, EXAMPLES, MAX_ROWS, POINTS, VERDICT_WORDS, Answer, CsvError, DemoSession, annotate,
    country_label, density, describe, from_params, geocode, list_rows, look_up, parse_point, pasted_table, queries,
    read_csv, reverse, rows, run_list, summary, to_params, verdict,
)
from gridpin_mcp import sheets, tools

# The colours of gridpin.dev (:root of code/site/index.html, light and dark); a test compares them with the site.
PALETTE = {
    "light": {"bg": "#faf9f7", "raised": "#ffffff", "text": "#1e242b", "muted": "#5c6670", "line": "#e4e0d9",
              "accent": "#b04a0d", "good": "#2e7d4f"},
    "dark": {"bg": "#0e1216", "raised": "#151a20", "text": "#e7e3dc", "muted": "#98a1ab", "line": "#262d35",
             "accent": "#d97a3d", "good": "#5abd88"},
}
VERDICT_COLOUR = {"found": "good", "check": "accent", "none": "muted"}

OSM_TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
OSM_ATTR = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
# CARTO draws raster tiles up to zoom 18 (zoom 19 answers 403), OpenStreetMap up to 19; past that the map enlarges
# the deepest tile instead of asking for one that does not exist. {r} is "@2x" on a sharp screen.
CARTO_TILES = "https://basemaps.cartocdn.com/rastertiles/{style}/{{z}}/{{x}}/{{y}}{{r}}.png?key={key}"
CARTO_NATIVE_ZOOM, OSM_NATIVE_ZOOM, MAX_ZOOM = 18, 19, 20
CARTO_ATTR = OSM_ATTR + ', &copy; <a href="https://carto.com/attributions">CARTO</a>'
MODES = {"address": "Address", "point": "Point on the map", "list": "List"}

# The mark of the site's header (code/site/index.html, .brand). st.html cleans the markup with DOMPurify's HTML-only
# profile, which drops <svg>; an <img> with a data: address passes, so the drawing goes in as one.
MARK_SVG = (
    '<svg viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<line x1="32" y1="6" x2="32" y2="58" stroke="#d97a3d" stroke-width="5" stroke-linecap="round"/>'
    '<line x1="6" y1="32" x2="58" y2="32" stroke="#d97a3d" stroke-width="5" stroke-linecap="round"/>'
    '<circle cx="32" cy="32" r="11" fill="#ff9d5c"/><circle cx="32" cy="32" r="4.5" fill="#fff1e4"/></svg>'
)
MARK = ('<img class="gp-mark" alt="" width="22" height="22" src="data:image/svg+xml;base64,'
        + base64.b64encode(MARK_SVG.encode()).decode() + '">')
TOP = (
    "<div class='gp-top'><a class='gp-brand' href='https://gridpin.dev/from/streamlit-demo' target='_blank' rel='noopener' "
    f"aria-label='GridPin home'>{MARK}<span>Grid<span class='gp-pin'>Pin</span></span></a><span class='gp-tag'>live demo</span>"
    "<nav class='gp-nav'><a href='https://gridpin.dev/from/streamlit-demo/docs' target='_blank' rel='noopener'>Docs</a>"
    "<a class='gp-wide' href='https://gridpin.dev/from/streamlit-demo/guides' target='_blank' rel='noopener'>Guides</a>"
    "<a class='gp-star' href='https://github.com/gridpin/gridpin' target='_blank' rel='noopener' "
    "aria-label='Star on GitHub'><span aria-hidden='true'>★</span> Star</a></nav></div>"
)

# Sizes are the site's type scale: 12, 14, 16, 18 px. The top padding clears the 60 px toolbar Streamlit Cloud
# draws over the page (opaque there, transparent when run locally).
CSS = """
<style>
:root{--gp-bg:%(bg)s;--gp-raised:%(raised)s;--gp-text:%(text)s;--gp-muted:%(muted)s;--gp-line:%(line)s;
  --gp-accent:%(accent)s;--gp-good:%(good)s}
.block-container{padding-top:4.75rem;padding-bottom:2rem;max-width:1400px}
.gp-top{display:flex;align-items:center;gap:12px;padding-bottom:12px;border-bottom:1px solid var(--gp-line)}
.gp-brand{display:flex;align-items:center;gap:10px;font-weight:700;font-size:18px;letter-spacing:-.01em;
  color:var(--gp-text)!important;text-decoration:none!important}
.gp-brand .gp-mark{width:22px;height:22px;flex:none}
.gp-pin{color:var(--gp-accent)}
.gp-tag{font-size:12px;color:var(--gp-muted);border:1px solid var(--gp-line);border-radius:999px;padding:1px 9px}
.gp-nav{margin-left:auto;display:flex;gap:22px;align-items:center;font-size:14px}
.gp-nav a{color:var(--gp-muted)!important;text-decoration:none!important}
.gp-nav a:hover{color:var(--gp-text)!important}
.gp-nav a.gp-star{padding:5px 12px;border:1px solid var(--gp-line);border-radius:8px;background:var(--gp-raised);
  color:var(--gp-text)!important;font-weight:600;white-space:nowrap}
.st-key-intro{max-width:72ch}
/* the answer */
.gp-card{border:1px solid var(--gp-line);background:var(--gp-raised);border-radius:8px;padding:14px 16px}
.gp-cardtop{display:flex;justify-content:space-between;align-items:center;gap:12px}
.gp-badge{display:inline-flex;align-items:center;gap:6px;font-size:12px;font-weight:600;line-height:1;
  padding:5px 10px;border-radius:999px;white-space:nowrap}
.gp-badge::before{content:"";width:8px;height:8px;border-radius:50%%;background:currentColor}
.gp-found{color:var(--gp-good);background:color-mix(in srgb,var(--gp-good) 13%%,transparent)}
.gp-check{color:var(--gp-accent);background:color-mix(in srgb,var(--gp-accent) 13%%,transparent)}
.gp-none{color:var(--gp-muted);background:color-mix(in srgb,var(--gp-muted) 13%%,transparent)}
.gp-conf{font-size:12px;color:var(--gp-muted);white-space:nowrap}
.gp-addr{font-size:18px;font-weight:600;line-height:1.35;margin-top:10px;overflow-wrap:anywhere;color:var(--gp-text)}
.gp-row{font-size:14px;line-height:1.5;margin-top:4px;color:var(--gp-muted)}
.gp-why{color:var(--gp-text)}
.gp-coords{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:14px;margin-top:10px;
  color:var(--gp-text)}
.gp-dist{font-family:ui-sans-serif,system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:var(--gp-muted)}
.gp-counts{display:flex;flex-wrap:wrap;gap:8px}
/* the map and what stands under it */
iframe[title="streamlit_folium.st_folium"]{border:1px solid var(--gp-line);border-radius:8px}
.gp-wait{display:flex;align-items:center;justify-content:center;border:1px solid var(--gp-line);border-radius:8px;
  background:var(--gp-raised);color:var(--gp-muted);font-size:14px}
.gp-legend{display:flex;flex-wrap:wrap;gap:4px 18px;align-items:center;font-size:12px;color:var(--gp-muted);
  min-height:2rem}
.gp-legend i{display:inline-block;width:10px;height:10px;border-radius:50%%;margin-right:6px;vertical-align:-1px}
.gp-legend i.gp-ring{background:var(--gp-raised);border:2px solid var(--gp-text)}
.gp-legend i.gp-dash{width:18px;height:0;border-radius:0;border-top:2px dashed var(--gp-accent);vertical-align:3px}
.st-key-maptools [data-testid="stHorizontalBlock"]{align-items:center;flex-wrap:nowrap}
/* the switch takes the width of its words and never cuts them; the legend takes the rest */
.st-key-maptools [data-testid="stColumn"]:last-child{flex:0 0 auto;width:auto;min-width:max-content}
.st-key-maptools [data-testid="stColumn"]:first-child{flex:1 1 0;min-width:0}
.st-key-maptools label p{white-space:nowrap;overflow:visible}
/* the three ways to ask stay on one line on a phone */
.st-key-mode [data-testid="stButtonGroup"]{flex-wrap:nowrap}
@media(max-width:640px){
  .gp-wide{display:none}
  .gp-nav{gap:14px}
  .st-key-mode button{padding-left:.6rem;padding-right:.6rem}
}
/* the footer */
.gp-rule{border-top:1px solid var(--gp-line);margin-top:1.5rem;padding-top:.5rem}
/* a command is a chip one can see on the page's own background, in both themes */
.st-key-foot [data-testid="stCaptionContainer"] code{white-space:nowrap;background:var(--gp-raised);
  border:1px solid var(--gp-line);border-radius:6px;padding:2px 8px;color:var(--gp-text)}
</style>
"""

# Inside the map: no line between tiles, and the controls wear the theme of the page. Leaflet adds the colours of two
# tiles where their edges meet (mix-blend-mode: plus-lighter), which draws a light line on a dark map; tiles are laid
# plainly instead, and the colour under them is the colour of the base map, so a hairline gap does not show.
MAP_CSS = """<style>
.leaflet-container img.leaflet-tile{mix-blend-mode:normal!important}
.leaflet-container{background:%(under)s;font-family:ui-sans-serif,system-ui,-apple-system,'Segoe UI',Roboto,sans-serif}
.leaflet-bar{border:1px solid %(line)s!important;box-shadow:none!important;border-radius:8px!important;overflow:hidden}
.leaflet-bar a,.leaflet-bar a:hover{background:%(raised)s;color:%(text)s;border-bottom-color:%(line)s}
.leaflet-control-layers{background:%(raised)s;color:%(text)s;border:1px solid %(line)s!important;box-shadow:none!important}
.leaflet-control-attribution{font-size:12px;white-space:nowrap;background:color-mix(in srgb,%(raised)s 82%%,transparent)!important;
  color:%(muted)s!important;border-top-left-radius:6px}
.leaflet-control-attribution a{color:%(muted)s!important;text-decoration:underline}
.leaflet-control-attribution a[href*="leafletjs"],.leaflet-control-attribution a[href*="leafletjs"]+span{display:none}
.leaflet-control-scale-line{background:color-mix(in srgb,%(raised)s 82%%,transparent);color:%(text)s;
  border-color:%(muted)s;font-size:12px}
.leaflet-control-scale-line:not(:first-child){display:none}
.leaflet-tooltip{background:%(raised)s;color:%(text)s;border:1px solid %(line)s;box-shadow:none;font-size:12px}
.leaflet-tooltip-top:before,.leaflet-tooltip-bottom:before,.leaflet-tooltip-left:before,.leaflet-tooltip-right:before{display:none}
</style>"""


# When CARTO refuses tiles (the free month of a million tiles is spent, or the key is wrong or restricted), the map
# goes over to OpenStreetMap after a few refused tiles instead of staying grey. FALLBACK_AFTER refusals, not one: a
# single lost tile on a bad network is not a refusal.
FALLBACK_AFTER = 3
FALLBACK_JS = """{%% macro script(this, kwargs) %%}
(function () {
  var layer = {{ this.layer }}, refused = 0;
  layer.on("tileerror", function () {
    refused += 1;
    if (refused !== %(after)d || layer._url.indexOf("cartocdn") < 0) return;
    layer.options.maxNativeZoom = %(osm_zoom)d;
    var control = {{ this.map }}.attributionControl;
    if (control) { control.removeAttribution(%(carto_attr)s); control.addAttribution(%(osm_attr)s); }
    {{ this.map }}.getContainer().style.background = %(osm_under)s;
    layer.setUrl(%(osm_url)s);
  });
})();
{%% endmacro %%}"""


def is_phone(st) -> bool:
    agent = str(st.context.headers.get("User-Agent", ""))
    return "Mobi" in agent or "Android" in agent


def scheme(st) -> str:
    return "dark" if getattr(st.context.theme, "type", "light") == "dark" else "light"


def tiles(st):
    """The base map: CARTO light or dark with the theme when a key is set in the app's secrets, else OpenStreetMap."""
    key = ""
    try:
        key = str(st.secrets.get("CARTO_BASEMAPS_KEY", ""))
    except Exception:  # no secrets file: run locally
        key = ""
    if key:
        style = "dark_all" if scheme(st) == "dark" else "light_all"
        return CARTO_TILES.format(style=style, key=key), CARTO_ATTR, CARTO_NATIVE_ZOOM
    return OSM_TILES, OSM_ATTR, OSM_NATIVE_ZOOM


def tile_background(url: str) -> str:
    """The colour under the tiles: the colour of the base map itself, so a gap between two tiles does not show as a
    light line on the dark map (11.12.2026, seen on the dark CARTO tiles)."""
    if "/dark_all/" in url:
        return "#0e0e0e"
    if "/light_all/" in url:
        return "#fafaf8"
    return "#f2efe9"


def badge(kind: str, text: str = "") -> str:
    return f"<span class='gp-badge gp-{kind}'>{escape(text or VERDICT_WORDS[kind])}</span>"


def card_html(hit: Optional[dict], country: str, nothing: str = "") -> str:
    """The answer: the verdict, the address, what the point is and why to check it, the coordinates."""
    if hit is None:
        return (f"<div class='gp-card' role='status'><div class='gp-cardtop'>{badge('none')}</div>"
                f"<div class='gp-row gp-why'>{escape(nothing)}</div></div>")
    d = describe(hit, country)
    what = d["what"][:1].upper() + d["what"][1:]
    how = f" · {escape(d['how'])}" if d["how"] else ""
    why = f"<div class='gp-row gp-why'>Check: {escape(d['reason'])}.</div>" if d["reason"] else ""
    dist = f" · {hit['distance_m']:.0f} m from your point" if "distance_m" in hit else ""
    return (
        f"<div class='gp-card' role='status'><div class='gp-cardtop'>{badge(d['verdict'])}"
        f"<span class='gp-conf'>confidence {d['confidence']}</span></div>"
        f"<div class='gp-addr'>{escape(d['address'])}</div>{why}"
        f"<div class='gp-row'>{escape(what)}{how}</div>"
        f"<div class='gp-coords'>{d['coords']}<span class='gp-dist'>{dist}</span></div></div>"
    )


def legend_html(mode: str) -> str:
    out = ("<span><i style='background:var(--gp-good)'></i>found</span>"
           "<span><i style='background:var(--gp-accent)'></i>check it</span>")
    if mode == "point":
        out += ("<span><i class='gp-ring'></i>your point</span>"
                "<span><i class='gp-dash'></i>distance to the nearest address</span>")
    return f"<div class='gp-legend'>{out}</div>"


def fallback_script() -> str:
    """FALLBACK_JS with the numbers and addresses of OpenStreetMap put in (a Jinja macro: the layer and the map are
    named when the map is drawn)."""
    import json

    return FALLBACK_JS % {
        "after": FALLBACK_AFTER, "osm_zoom": OSM_NATIVE_ZOOM, "osm_url": json.dumps(OSM_TILES),
        "carto_attr": json.dumps(CARTO_ATTR), "osm_attr": json.dumps(OSM_ATTR),
        "osm_under": json.dumps(tile_background(OSM_TILES))}


def fallback(layer, m):
    """The script that swaps a refused CARTO layer for OpenStreetMap (FALLBACK_JS)."""
    from branca.element import MacroElement
    from jinja2 import Template

    element = MacroElement()
    element._template = Template(fallback_script())
    element.layer, element.map = layer.get_name(), m.get_name()
    return element


def build_map(st, folium, plugins, centre, zoom, pins: List[dict], country: str = "", click=None, heat=None,
              fit: bool = False):
    """A folium map of the pins: green is found, orange is to check, a weak answer is a hollow pin."""
    p = PALETTE[scheme(st)]
    url, attr, native = tiles(st)
    m = folium.Map(location=centre, zoom_start=zoom, tiles=None, control_scale=True, max_zoom=MAX_ZOOM)
    layer = folium.TileLayer(url, attr=attr, name="Map", max_zoom=MAX_ZOOM, max_native_zoom=native).add_to(m)
    if "cartocdn" in url:
        m.add_child(fallback(layer, m))
    m.get_root().header.add_child(folium.Element(MAP_CSS % {**p, "under": tile_background(url)}))
    if heat:
        plugins.HeatMap(heat, name="Addresses in the country file", radius=9, blur=12, min_opacity=0.25,
                        max_zoom=17).add_to(m)
    for i, hit in enumerate(pins):
        d = describe(hit, country)
        colour = p[VERDICT_COLOUR[d["verdict"]]]
        folium.CircleMarker(
            [hit["lat"], hit["lon"]], radius=9 if i == 0 else 6, color=colour, weight=3,
            fill=not hit.get("weak"), fill_color=colour, fill_opacity=0.85,
            tooltip=f"{d['address']} — {VERDICT_WORDS[d['verdict']].lower()}",
        ).add_to(m)
    if click is not None:
        if pins:
            first = pins[0]
            folium.PolyLine([click, [first["lat"], first["lon"]]], color=p["accent"], weight=2,
                            dash_array="4 6").add_to(m)
            if first.get("distance_m"):
                folium.Circle(click, radius=float(first["distance_m"]), color=p["accent"], weight=1,
                              fill=False, dash_array="2 6").add_to(m)
        folium.CircleMarker(click, radius=5, color=p["text"], weight=2, fill=True, fill_color=p["raised"],
                            fill_opacity=1, tooltip="Your point").add_to(m)
    if fit and len(pins) > 1:
        lats, lons = [h["lat"] for h in pins], [h["lon"] for h in pins]
        m.fit_bounds([[min(lats), min(lons)], [max(lats), max(lons)]], padding=(30, 30))
    if heat:
        folium.LayerControl(collapsed=True).add_to(m)
    return m


def state_from_link(st) -> None:
    """On the first run of a visit, what the link asks for becomes the state of the page."""
    if st.session_state.get("_linked"):
        return
    st.session_state["_linked"] = True
    asked = from_params(dict(st.query_params))
    country = asked.get("country", DEFAULT_COUNTRY)
    st.session_state["country"] = country
    st.session_state["mode"] = asked.get("mode", "address")
    st.session_state[f"q-{country}"] = asked.get("query", EXAMPLES[country])
    if asked.get("mode") == "point":
        st.session_state["click"] = (asked["lat"], asked["lon"])
        st.session_state["_click_country"] = country


# The tab icon of gridpin.dev (site/favicon.svg), as a file beside the app: a local run asks no other server for it.
FAVICON = Path(__file__).with_name("favicon.svg")


def main() -> None:
    import folium
    from folium import plugins
    import streamlit as st
    from streamlit_folium import st_folium

    st.set_page_config(page_title="GridPin — offline geocoding, live demo", page_icon=str(FAVICON), layout="wide",
                       initial_sidebar_state="collapsed")
    st.html(CSS % PALETTE[scheme(st)])
    session = st.cache_resource(DemoSession)()
    state_from_link(st)
    # values a click asked for on the last run: a widget's own state may change only before the widget is drawn
    for name, value in st.session_state.pop("_pending", {}).items():
        st.session_state[name] = value
    phone = is_phone(st)

    st.html(TOP)
    st.container(key="intro").caption(
        "Offline geocoding from one file per country: no API key, no rate limit. Here your query goes to "
        "Streamlit's server; installed on your machine, nothing leaves it."
    )

    # Wide screen: what you ask and the answer on the left, the map on the right. Phone: one column, and where the
    # map is how you ask (a point), it stands before the answer.
    if phone:
        ask = st.container()
    else:
        left, map_area = st.columns([2, 3], gap="large")
        ask = left.container()
    with ask:
        mode = st.segmented_control("What to look up", list(MODES), key="mode", format_func=MODES.get,
                                    required=True, label_visibility="collapsed")
        country = st.selectbox("Country", list(sheets.SHEETS), key="country", format_func=country_label,
                               help="The first query for a country downloads its file once: 32 MB to 1.45 GB.")
    if phone:
        one, two = st.container(), st.container()
        answer, map_area = (two, one) if mode == "point" else (one, two)
    else:
        answer = left.container()

    # the map's place is held from the start: while the first query for a country downloads its file, the right half
    # of the page is a frame of the map's size, not a hole
    height = 420 if phone else 600
    map_slot = map_area.empty()
    map_slot.html(f"<div class='gp-wait' style='height:{height}px'>The map appears with the answer.</div>")

    pins: List[dict] = []
    click: Optional[tuple] = None
    lat0, lon0 = POINTS[country]
    zoom, fit = 16, False
    table: List[dict] = []

    try:
        if mode == "address":
            key = f"q-{country}"
            if key not in st.session_state:
                st.session_state[key] = EXAMPLES[country]
            query = ask.text_input("Address", key=key, placeholder=EXAMPLES[country])
            result = answer.container()
            more = answer.expander("More candidates")
            k = more.slider("How many answers to show, best first", 1, 10, 1, key="k")
            if query.strip():
                with result, st.spinner("Looking up (the first query for a country downloads its file)…"):
                    found: Answer = look_up(session, query, country, k)
                pins, fit = found.hits, k > 1
                nothing = "No match in this country's file. GridPin returns nothing rather than a guess."
                result.html(card_html(pins[0] if pins else None, country,
                                      nothing + (f" ({found.reason})" if found.reason else "")))
                if found.clarify:
                    town = result.pills("The street is in several towns. Which one?", found.clarify,
                                        key=f"town-{country}-{query}")
                    if town:
                        st.session_state["_pending"] = {key: f"{query.strip()}, {town}"}
                        st.rerun()
                if len(pins) > 1:
                    more.dataframe(rows(pins), width="stretch", hide_index=True)
                st.query_params.from_dict(to_params(country, "address", query=query))
        elif mode == "point":
            # a point belongs to the country it was chosen in: on another country the page starts from that
            # country's example point instead of asking the new file about a place outside it
            if st.session_state.get("_click_country") != country:
                st.session_state["click"] = POINTS[country]
                st.session_state["_click_country"] = country
            click = st.session_state.get("click") or POINTS[country]
            typed = ask.text_input("Latitude, longitude", value=f"{click[0]:.6f}, {click[1]:.6f}",
                                   key=f"pt-{country}-{click[0]}-{click[1]}",
                                   help="Click anywhere on the map, or paste the coordinates of a point.")
            point = parse_point(typed)
            if point is None:
                ask.error("Two numbers, latitude first: 44.815452, 20.459390")
            else:
                click = point
                st.session_state["click"] = click
            ask.caption("Click anywhere on the map to get the address of that point.")
            with answer, st.spinner("Looking up…"):
                hits = session.reverse(click[0], click[1], country, 1, extras="method")["results"]
            pins = hits
            answer.html(card_html(hits[0] if hits else None, country,
                                  "Nothing indexed near this point in this country's file. "
                                  "Is the point in another country?"))
            lat0, lon0 = click
            st.query_params.from_dict(to_params(country, "point", lat=click[0], lon=click[1]))
        else:
            pins, table = list_mode(st, ask, answer, session, country)
            fit = True
            st.query_params.from_dict(to_params(country, "list"))
    except tools.ToolError as exc:
        answer.error(str(exc))
    except CsvError as exc:
        answer.error(str(exc))

    if pins:
        lat0, lon0 = pins[0]["lat"], pins[0]["lon"]
    if click is not None:
        lat0, lon0 = click
    with map_area:
        with st.container(key="maptools"):
            if phone:
                legend, switch = st.container(), st.container()
            else:
                legend, switch = st.columns([4, 1.3])
            legend.html(legend_html(mode))
            show_density = switch.toggle("Address density", key="density",
                                         help="Where this country's file has addresses: a heat layer of the "
                                              "file's own addresses around the answer.")
        heat = None
        if show_density:
            @st.cache_data(show_spinner="Reading the file…", max_entries=64)
            def addresses_around(code: str, lat: float, lon: float):
                return density(session, code, lat, lon)

            try:
                heat = addresses_around(country, round(lat0, 3), round(lon0, 3))
            except tools.ToolError as exc:
                st.error(str(exc))
        with map_slot.container():
            m = build_map(st, folium, plugins, [lat0, lon0], zoom, pins[:MAX_ROWS], country, click=click,
                          heat=heat, fit=fit)
            out = st_folium(m, key=f"map-{country}-{mode}", height=height,
                            use_container_width=True, returned_objects=["last_clicked"])
    clicked = (out or {}).get("last_clicked")
    if clicked:
        point = (round(clicked["lat"], 6), round(clicked["lng"], 6))
        if point != st.session_state.get("_last_map_click"):
            st.session_state["_last_map_click"] = point
            st.session_state["click"] = point
            st.session_state["_click_country"] = st.session_state.get("country")
            st.session_state["_pending"] = {"mode": "point"}
            st.rerun()

    if table:
        st.dataframe(table, width="stretch", hide_index=True, height="auto" if len(table) <= 10 else 420,
                     column_config={"lat": st.column_config.NumberColumn(format="%.6f"),
                                    "lon": st.column_config.NumberColumn(format="%.6f")})

    foot = st.container(key="foot")
    foot.html("<div class='gp-rule' aria-hidden='true'></div>")
    foot.caption("Install: `pip install gridpin gridpin-mcp`")
    foot.caption(
        "[Docs](https://gridpin.dev/from/streamlit-demo/docs) · [Source](https://github.com/gridpin/gridpin) · "
        "[Data: Overture Maps and national registries](https://github.com/gridpin/gridpin/blob/main/ATTRIBUTIONS.md)"
    )
    foot.caption(
        "If GridPin is useful to you, [a star on GitHub](https://github.com/gridpin/gridpin) "
        "helps other people find it."
    )


def list_mode(st, ask, answer, session, country: str):
    """A pasted list or a CSV: the same file comes back with the columns of the answer, the pins go on the map and
    every address with its verdict goes into the table under the map."""
    source = ask.segmented_control("Addresses from", ["Paste a list", "Upload a CSV"], key="list-source",
                                   default="Paste a list", required=True, label_visibility="collapsed")
    table, header, name = None, True, "addresses.csv"
    if source == "Paste a list":
        text = ask.text_area("One address per line", height=150, key=f"paste-{country}",
                             value="\n".join([EXAMPLES[country], POINTS_HINT.get(country, "")]).strip())
        if text.strip():
            table, header = pasted_table(text)
        columns = [0]
    else:
        upload = ask.file_uploader("CSV file", type=["csv", "txt", "tsv"], key="upload",
                                   help=f"Up to {MAX_ROWS:,} addresses and 5 MB; UTF-8 or Windows-1252.")
        ask.caption("The file goes to Streamlit's server for this demo. Installed, the package reads it on your "
                    "machine.")
        columns = []
        if upload is not None:
            name = upload.name
            table = read_csv(upload.getvalue())
            header = ask.checkbox("The first row is a header", value=True, key="header")
            names = table.cells(0) if header else [f"column {i + 1}" for i in range(table.width())]
            guess = [i for i, n in enumerate(names) if any(w in n.lower() for w in ("address", "adres", "street",
                                                                                    "city", "zip", "postcode"))]
            columns = ask.multiselect("Columns that hold the address (joined in this order)", range(len(names)),
                                      default=guess[:3] or [0], format_func=lambda i: names[i], key="columns")
    if table is None or not columns:
        return [], []
    if ask.button("Geocode the list", type="primary", key="run-list"):
        with answer, st.spinner("Geocoding…"):
            hits = run_list(session, table, columns, header, country)
        st.session_state["list-result"] = (country, name, annotate(table, header, hits), hits,
                                           queries(table, columns, header))
    stored = st.session_state.get("list-result")
    if not stored or stored[0] != country:
        return [], []
    _, name, data, hits, asked = stored
    counts = summary(hits, asked)
    chips = "".join(badge(kind, f"{counts[word]} {word}") for kind, word in
                    (("found", "found"), ("check", "check"), ("none", "not found")))
    answer.html(f"<div class='gp-card' role='status'><div class='gp-counts'>{chips}</div>"
                "<div class='gp-row'>The download is your own file with the answer added at the right of every row: "
                "coordinates, match level, confidence, the address found, and found, check or not found with the reason.</div></div>")
    stem = name.rsplit(".", 1)[0]
    answer.download_button("Download the CSV with answers", data=data, file_name=f"{stem}-gridpin.csv",
                           mime="text/csv", type="primary", key="download", help="Columns added: " + ", ".join(ADDED))
    return [h for h in hits if h], list_rows(asked, hits, country)


# A second line for the pasted-list example: the same town, another address.
POINTS_HINT = {
    "rs": "Bulevar kralja Aleksandra 73, Beograd",
    "us": "350 Fifth Avenue, New York, NY 10118",
    "fr": "1 Rue de Rivoli, Paris",
    "de": "Unter den Linden 77, Berlin",
    "es": "Plaza Mayor 1, Madrid",
    "it": "Piazza del Duomo 1, Milano",
    "nl": "Dam 1, Amsterdam",
    "br": "Rua Augusta 1500, São Paulo",
    "pl": "Plac Zamkowy 4, Warszawa",
    "be": "Grand-Place 1, 1000 Bruxelles",
    "cz": "Staroměstské náměstí 1, Praha",
    "pt": "Rua Augusta 100, 1100-048 Lisboa",
    "au": "1 Macquarie Street, Sydney NSW 2000",
    "ca": "100 Queen Street West, Toronto, ON M5H 2N2",
    "mx": "Av. Juárez 1, Centro, 06000 Ciudad de México",
    "nz": "2 Queen Street, Auckland",
}


if __name__ == "__main__":
    main()
