from __future__ import annotations

import re
from urllib.parse import parse_qsl, quote, unquote, unquote_plus, urlencode, urlsplit, urlunsplit

from onebox.model import Field, Hit
from onebox.params import tracking_param_names

_MAX_DECODE_ROUNDS = 12


def decode_recursive(text: str, plus_as_space: bool = True) -> tuple[str, int]:
    prev = text
    rounds = 0
    for _ in range(_MAX_DECODE_ROUNDS):
        try:
            nxt = unquote_plus(prev) if plus_as_space else unquote(prev)
        except Exception:
            break
        if nxt == prev:
            break
        prev = nxt
        rounds += 1
    return prev, rounds


def looks_urlencoded(text: str) -> bool:
    s = text.strip()
    if "%" not in s and "+" not in s:
        return False
    if re_percent_search(s):
        return True
    if "+" in s and "%20" not in s and " " not in s and len(s) > 8:
        decoded, n = decode_recursive(s)
        return n > 0 and decoded != s
    return False


def re_percent_search(s: str) -> bool:
    return bool(re.search(r"%[0-9A-Fa-f]{2}", s))


def is_url(text: str) -> bool:
    s = text.strip()
    if " " in s and not s.lower().startswith(("http://", "https://")):
        return False
    try:
        parts = urlsplit(s)
    except ValueError:
        return False
    if parts.scheme in {"http", "https"} and parts.netloc:
        return True
    if parts.scheme == "" and parts.netloc == "" and "." in s and " " not in s:
        # bare domain? leave to other detectors
        return False
    return False


def strip_tracking(url: str) -> tuple[str, list[str]]:
    parts = urlsplit(url.strip())
    names = tracking_param_names()
    removed: list[str] = []
    kept: list[tuple[str, str]] = []
    for key, value in parse_qsl(parts.query, keep_blank_values=True):
        if key.lower() in names:
            removed.append(key)
        else:
            kept.append((key, value))
    fragment = parts.fragment
    frag_removed: list[str] = []
    if fragment and ("=" in fragment or "&" in fragment):
        frag_kept: list[tuple[str, str]] = []
        for key, value in parse_qsl(fragment, keep_blank_values=True):
            if key.lower() in names:
                frag_removed.append(key)
                removed.append(f"#{key}")
            else:
                frag_kept.append((key, value))
        if frag_removed:
            fragment = urlencode(frag_kept, doseq=True)
    query = urlencode(kept, doseq=True)
    cleaned = urlunsplit((parts.scheme, parts.netloc, parts.path, query, fragment))
    return cleaned, removed


def detect_url(text: str) -> list[Hit]:
    s = text.strip()
    hits: list[Hit] = []
    if is_url(s):
        cleaned, removed = strip_tracking(s)
        decoded, rounds = decode_recursive(s)
        fields = [
            Field("Original", s, copy=False),
            Field("Cleaned", cleaned),
        ]
        if removed:
            fields.append(Field("Removed params", ", ".join(removed), copy=False))
        if rounds:
            fields.append(Field("Decoded", decoded))
        hits.append(
            Hit(
                kind="url.clean",
                title="URL",
                confidence=0.95 if removed else 0.8,
                copy=cleaned if cleaned != s or not removed else cleaned,
                summary=cleaned,
                fields=fields,
                links=[{"label": "Open", "href": cleaned}],
                extra={"removed": removed},
            )
        )
        return hits

    if looks_urlencoded(s) or (re_percent_search(s) and len(s) >= 4):
        decoded, rounds = decode_recursive(s)
        if rounds == 0:
            return hits
        hits.append(
            Hit(
                kind="url.decode",
                title="URL decode",
                confidence=0.85,
                copy=decoded,
                summary=decoded,
                fields=[
                    Field("Original", s, copy=False),
                    Field("Decoded", decoded),
                    Field("Rounds", str(rounds), copy=False),
                ],
                extra={"rounds": rounds},
            )
        )
    return hits


def encode_url(text: str) -> str:
    return quote(text, safe="")
