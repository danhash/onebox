# Onebox spec

## Goal

A single HTML page with one large input. The user pastes text. Onebox classifies it and returns useful transforms/lookups. Optional tiny Python static server (not Node) for localhost clipboard + METAR proxy.

## Detectors (v1)

| Input | Output | Auto-copy on paste |
| --- | --- | --- |
| Math expression | Result | yes |
| `https://...` with tracking params | Cleaned URL | yes |
| Percent-encoded text | Recursive decode | yes |
| FedEx / UPS / USPS / DHL number | Tracking URL | yes |
| Email | Gravatar URLs | yes |
| HEX / RGB / CMYK | All color spaces | yes (hex) |
| CIDR / dotted mask | Network math | no (too many fields) |
| ICAO / METAR string | Decode + optional live METAR | no |

## Clipboard

1. Secure context required.
2. Paste handler `preventDefault`, set textarea, detect, `clipboard.writeText` in the same turn.
3. Button "Allow clipboard" calls write/read to surface Firefox/Chrome permission UI.
4. `execCommand('copy')` fallback.
5. Chrome, Edge, **especially Firefox**.

## Backend

Default: none. `tools/serve.py` may proxy `GET /api/metar?ids=ICAO` to aviationweather.gov. No Node. Optional future: embed a large JSON blob on the page for offline catalogs.

## Reproducible build

`python tools/build.py` → `dist/` identical to `src/` plus regenerated `params.js`. CI on GitHub Actions (`ubuntu-latest`, Python 3.12).
