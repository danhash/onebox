#!/usr/bin/env python3
"""Copy src/ to dist/ for a static deploy (GitHub Pages, any file host)."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
DIST = ROOT / "dist"
PARAMS = SRC / "data" / "tracking-params.json"
PARAMS_JS = SRC / "lib" / "params.js"


def sync_params_js() -> None:
    data = json.loads(PARAMS.read_text(encoding="utf-8"))
    names = [n.lower() for n in data.get("tracking_params", [])]
    names.extend(n.lower() for n in data.get("hash_params", []))
    lines = ["export const TRACKING_PARAMS = new Set(["]
    for n in names:
        lines.append(f"  {json.dumps(n)},")
    lines.append("]);\n")
    PARAMS_JS.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main() -> int:
    sync_params_js()
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(SRC, DIST)
    print(f"wrote {DIST}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
