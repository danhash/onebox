#!/usr/bin/env python3
"""Sync params.js, write dist/, and publish the static app into docs/ for GitHub Pages."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
DIST = ROOT / "dist"
DOCS = ROOT / "docs"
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


def _copy_src_into(dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(SRC, dest)


def publish_docs() -> None:
    keep_md = {p.name: p.read_text(encoding="utf-8") for p in DOCS.glob("*.md")} if DOCS.exists() else {}
    for item in list(DOCS.iterdir()) if DOCS.exists() else []:
        if item.suffix.lower() == ".md":
            continue
        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()
    DOCS.mkdir(parents=True, exist_ok=True)
    for item in SRC.iterdir():
        target = DOCS / item.name
        if item.is_dir():
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(item, target)
        else:
            shutil.copy2(item, target)
    for name, text in keep_md.items():
        (DOCS / name).write_text(text, encoding="utf-8", newline="\n")


def main() -> int:
    sync_params_js()
    _copy_src_into(DIST)
    publish_docs()
    print(f"wrote {DIST} and {DOCS}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
