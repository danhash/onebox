from __future__ import annotations

import re

from onebox.model import Field, Hit

_HEX = re.compile(
    r"^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$"
)
_RGB = re.compile(
    r"^rgba?\(\s*([0-9.]+%?)\s*[, ]\s*([0-9.]+%?)\s*[, ]\s*([0-9.]+%?)(?:\s*[,/]\s*([0-9.]+%?))?\s*\)$",
    re.I,
)
_CMYK = re.compile(
    r"^cmyk\(\s*([0-9.]+%?)\s*[, ]\s*([0-9.]+%?)\s*[, ]\s*([0-9.]+%?)\s*[, ]\s*([0-9.]+%?)\s*\)$",
    re.I,
)
_TRIPLET = re.compile(
    r"^(?:rgb\s+)?(\d{1,3})\s*[, ]\s*(\d{1,3})\s*[, ]\s*(\d{1,3})$",
    re.I,
)
_CMYK_TRIPLET = re.compile(
    r"^(?:cmyk\s+)?([0-9.]+)\s*[, ]\s*([0-9.]+)\s*[, ]\s*([0-9.]+)\s*[, ]\s*([0-9.]+)$",
    re.I,
)


def _chan(text: str, scale: float = 255.0) -> float:
    t = text.strip()
    if t.endswith("%"):
        return max(0.0, min(scale, float(t[:-1]) / 100.0 * scale))
    return max(0.0, min(scale, float(t)))


def hex_to_rgb(h: str) -> tuple[int, int, int, float]:
    s = h[1:] if h.startswith("#") else h
    if len(s) in {3, 4}:
        s = "".join(ch * 2 for ch in s)
    if len(s) == 6:
        r, g, b = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
        return r, g, b, 1.0
    r, g, b, a = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), int(s[6:8], 16)
    return r, g, b, a / 255.0


def rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{r:02x}{g:02x}{b:02x}"


def rgb_to_cmyk(r: int, g: int, b: int) -> tuple[float, float, float, float]:
    if r == 0 and g == 0 and b == 0:
        return 0.0, 0.0, 0.0, 100.0
    rp, gp, bp = r / 255.0, g / 255.0, b / 255.0
    k = 1.0 - max(rp, gp, bp)
    c = (1.0 - rp - k) / (1.0 - k) * 100.0
    m = (1.0 - gp - k) / (1.0 - k) * 100.0
    y = (1.0 - bp - k) / (1.0 - k) * 100.0
    return c, m, y, k * 100.0


def cmyk_to_rgb(c: float, m: float, y: float, k: float) -> tuple[int, int, int]:
    def n(v: float) -> float:
        return v / 100.0 if v > 1.0 else v

    c, m, y, k = n(c), n(m), n(y), n(k)
    r = round(255.0 * (1.0 - c) * (1.0 - k))
    g = round(255.0 * (1.0 - m) * (1.0 - k))
    b = round(255.0 * (1.0 - y) * (1.0 - k))
    return max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b))


def rgb_to_hsl(r: int, g: int, b: int) -> tuple[float, float, float]:
    rp, gp, bp = r / 255.0, g / 255.0, b / 255.0
    mx, mn = max(rp, gp, bp), min(rp, gp, bp)
    l = (mx + mn) / 2.0
    if mx == mn:
        return 0.0, 0.0, l * 100.0
    d = mx - mn
    s = d / (2.0 - mx - mn) if l > 0.5 else d / (mx + mn)
    if mx == rp:
        h = (gp - bp) / d + (6.0 if gp < bp else 0.0)
    elif mx == gp:
        h = (bp - rp) / d + 2.0
    else:
        h = (rp - gp) / d + 4.0
    return h * 60.0, s * 100.0, l * 100.0


def parse_color(text: str) -> tuple[int, int, int, float] | None:
    s = text.strip()
    if _HEX.match(s):
        return hex_to_rgb(s if s.startswith("#") else f"#{s}")
    m = _RGB.match(s)
    if m:
        r = round(_chan(m.group(1)))
        g = round(_chan(m.group(2)))
        b = round(_chan(m.group(3)))
        a = 1.0 if m.group(4) is None else _chan(m.group(4), 1.0)
        if m.group(4) and m.group(4).endswith("%"):
            a = float(m.group(4)[:-1]) / 100.0
        return r, g, b, a
    m = _CMYK.match(s)
    if m:
        vals = [_chan(x, 100.0) for x in m.groups()]
        r, g, b = cmyk_to_rgb(*vals)
        return r, g, b, 1.0
    m = _TRIPLET.match(s)
    if m:
        r, g, b = (int(m.group(1)), int(m.group(2)), int(m.group(3)))
        if max(r, g, b) <= 255:
            return r, g, b, 1.0
    m = _CMYK_TRIPLET.match(s)
    if m and re.search(r"cmyk", s, re.I):
        vals = [float(m.group(i)) for i in range(1, 5)]
        r, g, b = cmyk_to_rgb(*vals)
        return r, g, b, 1.0
    return None


def detect_color(text: str) -> Hit | None:
    parsed = parse_color(text)
    if parsed is None:
        return None
    r, g, b, a = parsed
    c, m, y, k = rgb_to_cmyk(r, g, b)
    h, s, l = rgb_to_hsl(r, g, b)
    hx = rgb_to_hex(r, g, b)
    return Hit(
        kind="color",
        title="Color",
        confidence=0.92,
        copy=hx,
        summary=hx,
        fields=[
            Field("HEX", hx),
            Field("RGB", f"rgb({r}, {g}, {b})"),
            Field("RGBA", f"rgba({r}, {g}, {b}, {a:g})"),
            Field("CMYK", f"cmyk({c:.2f}%, {m:.2f}%, {y:.2f}%, {k:.2f}%)"),
            Field("HSL", f"hsl({h:.1f}, {s:.1f}%, {l:.1f}%)"),
        ],
        extra={"rgb": [r, g, b], "alpha": a, "hex": hx},
    )
