from __future__ import annotations

import json
from typing import Any

from onebox.cidr import detect_cidr
from onebox.color import detect_color
from onebox.extra import (
    detect_base64,
    detect_html_entities,
    detect_json,
    detect_jwt,
    detect_timestamp,
    detect_uuid,
)
from onebox.gravatar import detect_email
from onebox.math_eval import detect_math
from onebox.metar import detect_metar
from onebox.model import Hit
from onebox.tracking import detect_tracking
from onebox.urltools import detect_url


def run(text: str) -> list[Hit]:
    s = text.strip()
    if not s:
        return []
    hits: list[Hit] = []

    def add(h: Hit | list[Hit] | None) -> None:
        if h is None:
            return
        if isinstance(h, list):
            hits.extend(h)
        else:
            hits.append(h)

    add(detect_url(s))
    add(detect_email(s))
    add(detect_jwt(s))
    add(detect_json(s))
    add(detect_color(s))
    add(detect_cidr(s))
    add(detect_uuid(s))
    add(detect_timestamp(s))
    add(detect_tracking(s))
    add(detect_metar(s))
    add(detect_html_entities(s))
    add(detect_base64(s))
    add(detect_math(s))
    hits.sort(key=lambda h: (-h.confidence, h.kind))
    return hits


def run_json(text: str) -> list[dict[str, Any]]:
    return [h.to_dict() for h in run(text)]


def dumps(text: str) -> str:
    return json.dumps(run_json(text), indent=2, ensure_ascii=False)
