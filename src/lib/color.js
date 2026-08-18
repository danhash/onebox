const HEX = /^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$/;
const RGB =
  /^rgba?\(\s*([0-9.]+%?)\s*[, ]\s*([0-9.]+%?)\s*[, ]\s*([0-9.]+%?)(?:\s*[,/]\s*([0-9.]+%?))?\s*\)$/i;
const CMYK =
  /^cmyk\(\s*([0-9.]+%?)\s*[, ]\s*([0-9.]+%?)\s*[, ]\s*([0-9.]+%?)\s*[, ]\s*([0-9.]+%?)\s*\)$/i;
const TRIPLET = /^(?:rgb\s+)?(\d{1,3})\s*[, ]\s*(\d{1,3})\s*[, ]\s*(\d{1,3})$/i;
const CMYK_TRIPLET =
  /^(?:cmyk\s+)?([0-9.]+)\s*[, ]\s*([0-9.]+)\s*[, ]\s*([0-9.]+)\s*[, ]\s*([0-9.]+)$/i;

function chan(text, scale = 255) {
  const t = text.trim();
  if (t.endsWith("%")) return Math.min(scale, Math.max(0, (Number(t.slice(0, -1)) / 100) * scale));
  return Math.min(scale, Math.max(0, Number(t)));
}

export function hexToRgb(h) {
  let s = h.startsWith("#") ? h.slice(1) : h;
  if (s.length === 3 || s.length === 4) s = [...s].map((ch) => ch + ch).join("");
  const r = parseInt(s.slice(0, 2), 16);
  const g = parseInt(s.slice(2, 4), 16);
  const b = parseInt(s.slice(4, 6), 16);
  if (s.length === 6) return [r, g, b, 1];
  return [r, g, b, parseInt(s.slice(6, 8), 16) / 255];
}

export function rgbToHex(r, g, b) {
  return `#${[r, g, b].map((n) => n.toString(16).padStart(2, "0")).join("")}`;
}

export function rgbToCmyk(r, g, b) {
  if (r === 0 && g === 0 && b === 0) return [0, 0, 0, 100];
  const rp = r / 255;
  const gp = g / 255;
  const bp = b / 255;
  const k = 1 - Math.max(rp, gp, bp);
  const c = ((1 - rp - k) / (1 - k)) * 100;
  const m = ((1 - gp - k) / (1 - k)) * 100;
  const y = ((1 - bp - k) / (1 - k)) * 100;
  return [c, m, y, k * 100];
}

export function cmykToRgb(c, m, y, k) {
  const n = (v) => (v > 1 ? v / 100 : v);
  c = n(c);
  m = n(m);
  y = n(y);
  k = n(k);
  const r = Math.round(255 * (1 - c) * (1 - k));
  const g = Math.round(255 * (1 - m) * (1 - k));
  const b = Math.round(255 * (1 - y) * (1 - k));
  return [clamp(r), clamp(g), clamp(b)];
}

function clamp(n) {
  return Math.min(255, Math.max(0, n));
}

export function rgbToHsl(r, g, b) {
  const rp = r / 255;
  const gp = g / 255;
  const bp = b / 255;
  const mx = Math.max(rp, gp, bp);
  const mn = Math.min(rp, gp, bp);
  const l = (mx + mn) / 2;
  if (mx === mn) return [0, 0, l * 100];
  const d = mx - mn;
  const s = l > 0.5 ? d / (2 - mx - mn) : d / (mx + mn);
  let h;
  if (mx === rp) h = (gp - bp) / d + (gp < bp ? 6 : 0);
  else if (mx === gp) h = (bp - rp) / d + 2;
  else h = (rp - gp) / d + 4;
  return [h * 60, s * 100, l * 100];
}

export function parseColor(text) {
  const s = text.trim();
  if (HEX.test(s)) return hexToRgb(s.startsWith("#") ? s : `#${s}`);
  let m = s.match(RGB);
  if (m) {
    const r = Math.round(chan(m[1]));
    const g = Math.round(chan(m[2]));
    const b = Math.round(chan(m[3]));
    let a = 1;
    if (m[4] != null) a = m[4].endsWith("%") ? Number(m[4].slice(0, -1)) / 100 : chan(m[4], 1);
    return [r, g, b, a];
  }
  m = s.match(CMYK);
  if (m) {
    const vals = m.slice(1, 5).map((x) => chan(x, 100));
    const [r, g, b] = cmykToRgb(...vals);
    return [r, g, b, 1];
  }
  m = s.match(TRIPLET);
  if (m) {
    const r = Number(m[1]);
    const g = Number(m[2]);
    const b = Number(m[3]);
    if (Math.max(r, g, b) <= 255) return [r, g, b, 1];
  }
  m = s.match(CMYK_TRIPLET);
  if (m && /cmyk/i.test(s)) {
    const [r, g, b] = cmykToRgb(Number(m[1]), Number(m[2]), Number(m[3]), Number(m[4]));
    return [r, g, b, 1];
  }
  return null;
}

export function detectColor(text) {
  const parsed = parseColor(text);
  if (!parsed) return null;
  const [r, g, b, a] = parsed;
  const [c, m, y, k] = rgbToCmyk(r, g, b);
  const [h, s, l] = rgbToHsl(r, g, b);
  const hx = rgbToHex(r, g, b);
  return {
    kind: "color",
    title: "Color",
    confidence: 0.92,
    copy: hx,
    summary: hx,
    fields: [
      { label: "HEX", value: hx },
      { label: "RGB", value: `rgb(${r}, ${g}, ${b})` },
      { label: "RGBA", value: `rgba(${r}, ${g}, ${b}, ${a})` },
      {
        label: "CMYK",
        value: `cmyk(${c.toFixed(2)}%, ${m.toFixed(2)}%, ${y.toFixed(2)}%, ${k.toFixed(2)}%)`,
      },
      { label: "HSL", value: `hsl(${h.toFixed(1)}, ${s.toFixed(1)}%, ${l.toFixed(1)}%)` },
    ],
    extra: { rgb: [r, g, b], alpha: a, hex: hx },
  };
}
