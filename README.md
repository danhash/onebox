# Onebox

Paste anything into one box. Onebox classifies it and does the useful thing:

- **Math** — `2^10`, `sqrt(9)`, `50% of 80`
- **URLs** — strip `utm_*` / `fbclid` / `gclid` and friends; recursive URL-decode
- **Tracking** — FedEx, UPS, USPS, DHL → carrier tracking link
- **Gravatar** — email → avatar URL (MD5 + SHA-256)
- **Color** — HEX, RGB, CMYK, HSL
- **CIDR** — IPv4 networks, mask form (`10.0.0.1 255.255.255.0`)
- **METAR** — ICAO lookup + decode (live fetch through the tiny Python server or CORS)
- **JWT / Base64 / JSON / UUID / HTML entities / Unix time**

If you allow clipboard access, a **paste** can write the result straight back to the clipboard (cleaned URL, decoded string, hex color, math result). Firefox is a first-class target: use `http://127.0.0.1:8765/` rather than `file://`.

## Run

Python 3.11+ only. No Node. No JavaScript server.

```text
python tools/serve.py
```

Open http://127.0.0.1:8765/

CLI (same detectors as the page):

```text
python -m onebox "https://example.com/?utm_source=x&q=1"
python -m onebox -q "2^8"
```

## Test / dist

```text
python -m unittest discover -s tests -v
python tools/build.py
```

`tools/build.py` copies `src/` to `dist/` and publishes the same files into `docs/` for GitHub Pages (`/docs` on `main`). GitHub Actions YAML lives in `tools/github-workflows/` until a token with the `workflow` scope can copy it to `.github/workflows/`.

Live site (after Pages is enabled): https://danhash.github.io/onebox/

## Layout

| Path | Role |
| --- | --- |
| `onebox/` | Python reference implementation (tests + CLI) |
| `src/` | Static app (HTML/CSS/JS modules) |
| `src/data/tracking-params.json` | Canonical denylist for URL cleaning |
| `tools/serve.py` | Localhost static server + `/api/metar` proxy |
| `tools/build.py` | Reproducible `dist/` |

The page can also ship later with a large embedded JSON blob (`window.ONEBOX_DATA`) for fully static catalogs. Live METAR is the only default network lookup besides Gravatar images.

## Clipboard (Firefox / Chrome / Edge)

- Needs a [secure context](https://developer.mozilla.org/en-US/docs/Web/Security/Secure_Contexts): `https://` or `http://localhost`.
- Click **Allow clipboard**, then paste into the box. Onebox copies the primary result in the same paste turn (Firefox will reject `clipboard.writeText` without a user gesture).
- Fallback: `document.execCommand('copy')` from a hidden textarea.
- `Ctrl+Enter` copies the top result on demand.
