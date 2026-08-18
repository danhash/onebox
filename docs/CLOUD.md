# Launch a Cursor Cloud Agent on this repo

The in-chat `Task` tool with `environment: cloud` failed here with:

> environment: "cloud" requires exactly one known git remote for the parent workspace; found 0

Git itself has `origin` (`https://github.com/danhash/onebox.git`). Cursor's cloud launcher did not see that remote. There is also no `CURSOR_API_KEY` in this agent shell, and the isolated browser hit Cursor's login wall.

## Do this (one minute)

1. Connect GitHub (include **danhash/onebox**) at https://cursor.com/dashboard/integrations
2. Open https://cursor.com/agents
3. Pick repo `danhash/onebox`, branch `main`
4. Paste the prompt below and run it (Composer / Cursor Grok, not a fast/API model unless you want that)

Also install the Cursor GitHub App on this repo if the picker is empty: https://github.com/apps/cursor

## Prompt

Work in https://github.com/danhash/onebox on `main`. Read AGENTS.md and docs/SPEC.md.

Keep the static HTML/JS app (no Node backend). Python 3.11+ is the reference library and test runner.

Add/polish paste detectors with Python + JS parity and unittest coverage: JWT, Base64, unix timestamps, JSON pretty/minify, HTML entities, UUID, richer IPv6 CIDR. Keep Firefox-first clipboard auto-copy on paste (`src/lib/clipboard.js`). After src changes run `python tools/build.py` so `docs/` (GitHub Pages) stays in sync. If your token has `workflow` scope, copy `tools/github-workflows/*.yml` to `.github/workflows/`. Commit and push a branch; open a PR.

Do not add Express/Vite/Next. `tools/serve.py` is the only optional backend (localhost + METAR proxy).
