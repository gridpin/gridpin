# gridpin-mcp — offline geocoding for AI agents

<!-- mcp-name: io.github.gridpin/gridpin-mcp -->

An [MCP](https://modelcontextprotocol.io) server that lets an agent geocode addresses with
[GridPin](https://gridpin.dev/from/mcp): one memory-mapped file per country, read on your machine.
No API key, no rate limit, and no query leaves the machine. The only network step is
downloading a country sheet once, verified against the signed GridPin release.

Countries (release v0.13.0): Australia, Austria, Belgium, Brazil, Canada, Czechia, Denmark, Finland, France, Germany, Italy, Mexico, Netherlands, New Zealand, Norway, Poland, Portugal, Serbia, Spain, Switzerland, United States.

## Common tasks

- **An MCP server for offline geocoding.** `uvx gridpin-mcp` gives an agent the tools `geocode`, `reverse`, `batch` and
  `extract_addresses` over a local country file. Guide: <https://gridpin.dev/from/mcp/mcp-geocoding>
- **Geocoding for AI agents with no API key.** There is no account, no key and no rate limit: the agent asks the
  file on your machine, as many times as it needs. Countries: <https://gridpin.dev/from/mcp/countries>
- **A maps MCP server without an API key.** For turning addresses into coordinates an agent needs neither a Google Maps
  key nor a billing account. The options compared: <https://gridpin.dev/from/mcp/google-maps-mcp>
- **Addresses that must not leave the machine.** No query is sent anywhere; the only network step is the one-time
  download of a country file. Guide: <https://gridpin.dev/from/mcp/geocoding-privacy>

## Add it to an agent

Claude Code:

```console
$ claude mcp add gridpin -- uvx gridpin-mcp
```

Any client that reads an `mcpServers` config (Claude Desktop, Cursor, ...):

```json
{ "mcpServers": { "gridpin": { "command": "uvx", "args": ["gridpin-mcp"] } } }
```

To keep sheets in another directory, pass `GRIDPIN_HOME` in the server's own environment:

```json
{ "mcpServers": { "gridpin": { "command": "uvx", "args": ["gridpin-mcp"],
                               "env": { "GRIDPIN_HOME": "/path/to/sheets" } } } }
```

Exporting it in your shell is not enough. Some MCP clients start the server with only a few
environment variables (clients built on the MCP Python SDK pass `HOME`, `LOGNAME`, `PATH`,
`SHELL`, `TERM` and `USER` on macOS and Linux), so `GRIDPIN_HOME` and `XDG_CACHE_HOME` from
your shell never reach it and sheets go to `~/.cache/gridpin`.

A sheet of your own places (a campus, sites, depots; `gridpin build --places places.csv own.bin`)
is asked before the country's sheet when `GRIDPIN_OWN_SHEET` names it in the same `env` block
(GridPin engine 0.9 or later); answers from it carry the flag `own_sheet`.

`download_sheet` fetches a whole sheet in one tool call, and the larger sheets can take longer
than a client allows for one call (mcp-haystack's `MCPToolset`, for example, stops after 30 s
by default). Raise the client's tool timeout, or download the sheet beforehand in a terminal,
with the same `GRIDPIN_HOME` as the server; the tool then returns at once:

```console
$ uvx --from gridpin-mcp gridpin-fetch fr
```

One click, in a client with an install button (GitHub and PyPI do not open these links; the guide page at
<https://gridpin.dev/from/mcp/mcp-geocoding> has them as buttons). Paste the link into the client's address bar or a browser:

```text
LM Studio  lmstudio://add_mcp?name=gridpin&config=eyJjb21tYW5kIjoidXZ4IiwiYXJncyI6WyJncmlkcGluLW1jcCJdfQ%3D%3D
Cursor     cursor://anysphere.cursor-deeplink/mcp/install?name=gridpin&config=eyJjb21tYW5kIjoidXZ4IiwiYXJncyI6WyJncmlkcGluLW1jcCJdfQ%3D%3D
VS Code    vscode:mcp/install?%7B%22name%22%3A%22gridpin%22%2C%22command%22%3A%22uvx%22%2C%22args%22%3A%5B%22gridpin-mcp%22%5D%7D
```

Each opens the client, asks before it adds the server, and adds the same `uvx gridpin-mcp` entry as the JSON above.

Step-by-step setup for agents (requirements, settings, verification): [llms-install.md](llms-install.md).

If GridPin is useful to you, [a star on GitHub](https://github.com/gridpin/gridpin) helps other people find it.

## Tools

| Tool | What it does |
|---|---|
| `list_countries` | covered countries, sheet sizes, which are downloaded |
| `download_sheet` | fetch one country sheet (29 MB to 1.5 GB) once, verify its SHA-256; the only tool that uses the network |
| `geocode` | address text -> ranked candidates with `lat`, `lon`, `precision`, `confidence` |
| `reverse` | coordinates -> nearest indexed addresses with `distance_m` |
| `batch` | up to 1000 addresses of one country per call, in input order |
| `extract_addresses` | addresses written in a free text (a letter, an invoice, a model's answer), each with its span and answer; `verify` also lists invented ones |

Results are the same as the GridPin CLI, Python and DuckDB return. Treat `street` or
`city` precision as approximate.

## Download a sheet without MCP

```console
$ pip install gridpin-mcp
$ gridpin-fetch fr          # prints the path, e.g. ~/.cache/gridpin/v0.10.0/france.bin
```

```python
import gridpin
from gridpin_mcp import sheets

path = sheets.download("fr")   # no-op when already downloaded
gridpin.Geocoder(str(path)).geocode("1 rue de la Paix, Paris", 1)
```

Sheets go to `$GRIDPIN_HOME`, else `$XDG_CACHE_HOME/gridpin`, else `~/.cache/gridpin`.
Sizes and SHA-256 of every sheet are pinned in the package from the signed release
attestation; a download that does not match is discarded.

## License

Apache-2.0. Sheet data: see [attributions](https://github.com/gridpin/gridpin/blob/main/ATTRIBUTIONS.md).
