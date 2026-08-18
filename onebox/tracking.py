from __future__ import annotations

import re

from onebox.model import Field, Hit

# Common carrier patterns. Checksums are not always public; classify by shape.
_FEDEX = [
    re.compile(r"^\d{12}$"),
    re.compile(r"^\d{15}$"),
    re.compile(r"^\d{20}$"),
    re.compile(r"^96\d{20}$"),
    re.compile(r"^96\d{15}$"),
]
_UPS = re.compile(r"^1Z[0-9A-Z]{16}$", re.I)
_USPS = [
    re.compile(r"^(?:94|93|92|70)\d{20}$"),
    re.compile(r"^\d{20}$"),
    re.compile(r"^\d{22}$"),
    re.compile(r"^[A-Z]{2}\d{9}[A-Z]{2}$", re.I),
]
_DHL = re.compile(r"^\d{10,11}$")
_CLEAN = re.compile(r"[\s-]+")


def normalize(text: str) -> str:
    return _CLEAN.sub("", text.strip()).upper()


def detect_tracking(text: str) -> Hit | None:
    raw = text.strip()
    s = normalize(raw)
    if not s or len(s) < 10 or len(s) > 34:
        return None

    carrier = None
    confidence = 0.7
    if _UPS.match(s):
        carrier = "UPS"
        confidence = 0.97
    elif any(p.match(s) for p in _FEDEX) and not s.startswith(("94", "93", "92", "70")):
        carrier = "FedEx"
        confidence = 0.9 if s.startswith("96") or len(s) in {12, 15} else 0.75
    elif any(p.match(s) for p in _USPS):
        carrier = "USPS"
        confidence = 0.82
    elif _DHL.match(s) and len(s) in {10, 11}:
        carrier = "DHL"
        confidence = 0.65
    else:
        return None

    links = []
    copy = None
    if carrier == "FedEx":
        href = f"https://www.fedex.com/fedextrack/?trknbr={s}"
        links.append({"label": "Track on FedEx", "href": href})
        copy = href
    elif carrier == "UPS":
        href = f"https://www.ups.com/track?tracknum={s}"
        links.append({"label": "Track on UPS", "href": href})
        copy = href
    elif carrier == "USPS":
        href = f"https://tools.usps.com/go/TrackConfirmAction?tLabels={s}"
        links.append({"label": "Track on USPS", "href": href})
        copy = href
    elif carrier == "DHL":
        href = f"https://www.dhl.com/us-en/home/tracking.html?tracking-id={s}"
        links.append({"label": "Track on DHL", "href": href})
        copy = href

    return Hit(
        kind="tracking",
        title=f"{carrier} tracking",
        confidence=confidence,
        copy=copy,
        summary=s,
        fields=[
            Field("Carrier", carrier, copy=False),
            Field("Number", s),
        ],
        links=links,
        extra={"carrier": carrier, "number": s},
    )
