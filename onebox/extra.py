from __future__ import annotations

import base64
import json
import re
from datetime import datetime, timezone
from html import unescape
from uuid import UUID

from onebox.model import Field, Hit

_B64 = re.compile(r"^[A-Za-z0-9+/_-]+={0,2}$")
_JWT = re.compile(r"^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]*$")
_EPOCH10 = re.compile(r"^\d{10}$")
_EPOCH13 = re.compile(r"^\d{13}$")
_UUID = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[1-8][0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}$"
)


def _b64url_pad(s: str) -> str:
    return s + "=" * ((4 - len(s) % 4) % 4)


def _b64_decode(s: str) -> bytes | None:
    t = s.strip()
    if len(t) < 8 or not _B64.match(t) or len(t) % 4 == 1:
        return None
    try:
        return base64.urlsafe_b64decode(_b64url_pad(t.replace("+", "-").replace("/", "_")))
    except Exception:
        return None


def _try_json(text: str) -> object | None:
    try:
        return json.loads(text)
    except Exception:
        return None


def detect_jwt(text: str) -> Hit | None:
    s = text.strip()
    if not _JWT.match(s) or s.count(".") != 2:
        return None
    header_b, payload_b, _sig = s.split(".", 2)
    header_raw = _b64_decode(header_b)
    payload_raw = _b64_decode(payload_b)
    if header_raw is None or payload_raw is None:
        return None
    try:
        header = json.loads(header_raw)
        payload = json.loads(payload_raw)
    except Exception:
        return None
    pretty = json.dumps(payload, indent=2, ensure_ascii=False)
    return Hit(
        kind="jwt",
        title="JWT",
        confidence=0.97,
        copy=pretty,
        summary=str(payload.get("sub") or payload.get("iss") or "JWT payload"),
        fields=[
            Field("Header", json.dumps(header, indent=2)),
            Field("Payload", pretty),
        ],
        extra={"header": header, "payload": payload},
    )


def detect_json(text: str) -> Hit | None:
    s = text.strip()
    if not s or s[0] not in "{[":
        return None
    data = _try_json(s)
    if data is None:
        return None
    pretty = json.dumps(data, indent=2, ensure_ascii=False)
    mini = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
    return Hit(
        kind="json",
        title="JSON",
        confidence=0.93,
        copy=pretty,
        summary="pretty JSON",
        fields=[
            Field("Pretty", pretty),
            Field("Minified", mini),
        ],
    )


def detect_base64(text: str) -> Hit | None:
    s = text.strip().replace("\n", "")
    if " " in s or len(s) < 12 or not re.search(r"[A-Za-z]", s):
        return None
    if _JWT.match(s):
        return None
    raw = _b64_decode(s)
    if raw is None:
        return None
    try:
        decoded = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if decoded.strip() == s or not any(ch.isprintable() or ch in "\n\r\t" for ch in decoded):
        return None
    pretty = decoded
    data = _try_json(decoded)
    if data is not None:
        pretty = json.dumps(data, indent=2, ensure_ascii=False)
    return Hit(
        kind="base64",
        title="Base64",
        confidence=0.72,
        copy=pretty,
        summary=pretty[:80],
        fields=[Field("Decoded", pretty)],
    )


def detect_timestamp(text: str) -> Hit | None:
    s = text.strip()
    if _EPOCH13.match(s):
        ms = int(s)
        dt = datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc)
    elif _EPOCH10.match(s):
        dt = datetime.fromtimestamp(int(s), tz=timezone.utc)
    else:
        return None
    iso = dt.isoformat().replace("+00:00", "Z")
    return Hit(
        kind="timestamp",
        title="Unix time",
        confidence=0.84,
        copy=iso,
        summary=iso,
        fields=[
            Field("UTC", iso),
            Field("Epoch", s, copy=False),
        ],
    )


def detect_uuid(text: str) -> Hit | None:
    s = text.strip()
    if not _UUID.match(s):
        return None
    u = UUID(s)
    return Hit(
        kind="uuid",
        title="UUID",
        confidence=0.9,
        copy=str(u),
        summary=f"version {u.version}",
        fields=[
            Field("UUID", str(u)),
            Field("Version", str(u.version), copy=False),
            Field("Variant", str(u.variant), copy=False),
        ],
    )


def detect_html_entities(text: str) -> Hit | None:
    s = text.strip()
    if "&" not in s or ";" not in s:
        return None
    if not re.search(r"&(?:#\d+|#x[0-9a-fA-F]+|[a-zA-Z][a-zA-Z0-9]+);", s):
        return None
    decoded = unescape(s)
    if decoded == s:
        return None
    return Hit(
        kind="html",
        title="HTML entities",
        confidence=0.8,
        copy=decoded,
        summary=decoded,
        fields=[Field("Decoded", decoded)],
    )
