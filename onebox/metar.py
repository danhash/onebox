from __future__ import annotations

import re

from onebox.model import Field, Hit

_ICAO = re.compile(r"^[A-Z]{4}$", re.I)
_METAR_START = re.compile(r"^(?:METAR|SPECI)\s+[A-Z]{4}\b", re.I)
_WIND = re.compile(r"\b(\d{3}|VRB)(\d{2,3})(?:G(\d{2,3}))?(KT|MPS|KMH)\b", re.I)
_TEMP = re.compile(r"\s(M?\d{2})/(M?\d{2})\s")
_ALT = re.compile(r"\bA(\d{4})\b|\bQ(\d{4})\b")
_VIS = re.compile(r"\b(\d{4})\b|\b(\d{1,2}(?:\s+\d/\d)?SM)\b")


def _temp(tok: str) -> str:
    if tok.startswith("M"):
        return f"-{int(tok[1:])} C"
    return f"{int(tok)} C"


def decode_metar(text: str) -> dict[str, str]:
    s = " ".join(text.upper().split())
    out: dict[str, str] = {"raw": s}
    m = re.search(r"\b([A-Z]{4})\b", s)
    if m:
        out["station"] = m.group(1)
    m = _WIND.search(s)
    if m:
        direc, spd, gust, unit = m.groups()
        bits = [f"{direc} at {int(spd)} {unit.lower()}"]
        if gust:
            bits.append(f"gust {int(gust)}")
        out["wind"] = ", ".join(bits)
    m = _TEMP.search(f" {s} ")
    if m:
        out["temperature"] = _temp(m.group(1))
        out["dewpoint"] = _temp(m.group(2))
    m = _ALT.search(s)
    if m:
        if m.group(1):
            inches = int(m.group(1)) / 100.0
            out["altimeter"] = f"{inches:.2f} inHg"
        else:
            out["altimeter"] = f"{int(m.group(2))} hPa"
    return out


def looks_like_icao(text: str) -> bool:
    return bool(_ICAO.match(text.strip()))


def looks_like_metar(text: str) -> bool:
    s = text.strip()
    if _METAR_START.match(s):
        return True
    if looks_like_icao(s):
        return True
    if len(s) > 20 and _WIND.search(s) and _TEMP.search(f" {s.upper()} "):
        return True
    return False


def detect_metar(text: str) -> Hit | None:
    s = text.strip()
    if not looks_like_metar(s):
        return None
    if looks_like_icao(s) and not _METAR_START.match(s) and " " not in s:
        icao = s.upper()
        href = f"https://aviationweather.gov/api/data/metar?ids={icao}&format=json&hours=1"
        return Hit(
            kind="metar.lookup",
            title="METAR station",
            confidence=0.7,
            copy=icao,
            summary=icao,
            fields=[Field("ICAO", icao)],
            links=[
                {
                    "label": "Aviation Weather",
                    "href": f"https://aviationweather.gov/data/metar/?ids={icao}",
                }
            ],
            extra={"station": icao, "api": href, "fetch": True},
        )
    decoded = decode_metar(s)
    fields = [Field(k.replace("_", " ").title(), v) for k, v in decoded.items() if k != "raw"]
    fields.append(Field("Raw", decoded.get("raw", s), copy=True))
    return Hit(
        kind="metar.decode",
        title="METAR",
        confidence=0.88,
        copy=decoded.get("raw", s),
        summary=decoded.get("station", "METAR"),
        fields=fields,
        extra=decoded,
    )
