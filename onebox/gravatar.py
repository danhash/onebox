from __future__ import annotations

import hashlib
import re

from onebox.model import Field, Hit

_EMAIL = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def normalize_email(text: str) -> str:
    return text.strip().lower()


def gravatar_hashes(email: str) -> tuple[str, str]:
    key = normalize_email(email).encode("utf-8")
    md5 = hashlib.md5(key, usedforsecurity=False).hexdigest()
    sha = hashlib.sha256(key).hexdigest()
    return md5, sha


def gravatar_url(digest: str, size: int = 256) -> str:
    return f"https://www.gravatar.com/avatar/{digest}?s={size}&d=identicon"


def detect_email(text: str) -> Hit | None:
    s = text.strip()
    if not _EMAIL.match(s) or len(s) > 254:
        return None
    md5, sha = gravatar_hashes(s)
    url_sha = gravatar_url(sha)
    url_md5 = gravatar_url(md5)
    return Hit(
        kind="gravatar",
        title="Gravatar",
        confidence=0.9,
        copy=url_sha,
        summary=normalize_email(s),
        fields=[
            Field("Email", normalize_email(s)),
            Field("SHA-256", sha),
            Field("MD5", md5),
            Field("Avatar URL (SHA-256)", url_sha),
            Field("Avatar URL (MD5)", url_md5),
        ],
        links=[
            {"label": "Open avatar", "href": url_sha},
            {"label": "Profile JSON", "href": f"https://www.gravatar.com/{sha}.json"},
        ],
        extra={"sha256": sha, "md5": md5, "avatar": url_sha},
    )
