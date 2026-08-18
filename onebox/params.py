from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def tracking_param_names() -> frozenset[str]:
    path = Path(__file__).resolve().parent.parent / "src" / "data" / "tracking-params.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    names = set(data.get("tracking_params", []))
    names.update(data.get("hash_params", []))
    return frozenset(n.lower() for n in names)
