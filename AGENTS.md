# Onebox agent notes

Static HTML/JS app plus a Python reference library. **No Node backend. No JavaScript backend.** Python 3.11+ for tests, CLI, `tools/serve.py`, and `tools/build.py`.

## Product

One centered textarea. User types or pastes. Detectors run locally. Primary transform (cleaned URL, decode, math, hex, tracking URL, gravatar URL) auto-copies on **paste** when clipboard is allowed. Firefox is the hard browser: never assume `permissions.query({name:"clipboard-write"})` works; always keep a same-turn paste/click write + `execCommand('copy')` fallback.

## Do not

- Add Express/Fastify/Next/Vite as required runtime
- Call `eval` on user input (Python uses `ast`; JS has a parser in `src/lib/math.js`)
- Scrape FedEx HTML; link to their tracker
- Commit secrets
- Commit personal names, emails, account handles, hostnames, or home-directory paths

## Parity

Python `onebox.pipeline.run` is the reference. JS `src/lib/detect.js` must match fixtures in `tests/test_pipeline.py`. After changing tracking params, run `python tools/build.py` so `src/lib/params.js` regenerates from `src/data/tracking-params.json`.

## Commands

```text
python -m unittest discover -s tests -v
python tools/build.py
python tools/serve.py
python -m onebox "paste text here"
```
