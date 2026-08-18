const ICAO = /^[A-Z]{4}$/i;
const METAR_START = /^(?:METAR|SPECI)\s+[A-Z]{4}\b/i;
const WIND = /\b(\d{3}|VRB)(\d{2,3})(?:G(\d{2,3}))?(KT|MPS|KMH)\b/i;
const TEMP = /\s(M?\d{2})\/(M?\d{2})\s/;
const ALT = /\bA(\d{4})\b|\bQ(\d{4})\b/;

function tempTok(tok) {
  if (tok.startsWith("M")) return `-${Number(tok.slice(1))} C`;
  return `${Number(tok)} C`;
}

export function decodeMetar(text) {
  const s = text.toUpperCase().split(/\s+/).join(" ");
  const out = { raw: s };
  const st = s.match(/\b([A-Z]{4})\b/);
  if (st) out.station = st[1];
  const w = s.match(WIND);
  if (w) {
    const bits = [`${w[1]} at ${Number(w[2])} ${w[4].toLowerCase()}`];
    if (w[3]) bits.push(`gust ${Number(w[3])}`);
    out.wind = bits.join(", ");
  }
  const t = ` ${s} `.match(TEMP);
  if (t) {
    out.temperature = tempTok(t[1]);
    out.dewpoint = tempTok(t[2]);
  }
  const a = s.match(ALT);
  if (a) {
    if (a[1]) out.altimeter = `${(Number(a[1]) / 100).toFixed(2)} inHg`;
    else out.altimeter = `${Number(a[2])} hPa`;
  }
  return out;
}

export function looksLikeIcao(text) {
  return ICAO.test(text.trim());
}

export function looksLikeMetar(text) {
  const s = text.trim();
  if (METAR_START.test(s)) return true;
  if (looksLikeIcao(s)) return true;
  if (s.length > 20 && WIND.test(s) && TEMP.test(` ${s.toUpperCase()} `)) return true;
  return false;
}

export function detectMetar(text) {
  const s = text.trim();
  if (!looksLikeMetar(s)) return null;
  if (looksLikeIcao(s) && !METAR_START.test(s) && !s.includes(" ")) {
    const icao = s.toUpperCase();
    return {
      kind: "metar.lookup",
      title: "METAR station",
      confidence: 0.7,
      copy: icao,
      summary: icao,
      fields: [{ label: "ICAO", value: icao }],
      links: [
        {
          label: "Aviation Weather",
          href: `https://aviationweather.gov/data/metar/?ids=${icao}`,
        },
      ],
      extra: {
        station: icao,
        api: `https://aviationweather.gov/api/data/metar?ids=${icao}&format=json&hours=1`,
        fetch: true,
      },
    };
  }
  const decoded = decodeMetar(s);
  const fields = Object.entries(decoded)
    .filter(([k]) => k !== "raw")
    .map(([k, v]) => ({
      label: k.replaceAll("_", " ").replace(/^\w/, (c) => c.toUpperCase()),
      value: String(v),
    }));
  fields.push({ label: "Raw", value: decoded.raw || s, copy: true });
  return {
    kind: "metar.decode",
    title: "METAR",
    confidence: 0.88,
    copy: decoded.raw || s,
    summary: decoded.station || "METAR",
    fields,
    extra: decoded,
  };
}

export async function fetchMetar(station) {
  const urls = [
    `/api/metar?ids=${encodeURIComponent(station)}`,
    `https://aviationweather.gov/api/data/metar?ids=${encodeURIComponent(station)}&format=json&hours=1`,
  ];
  for (const url of urls) {
    try {
      const res = await fetch(url);
      if (!res.ok) continue;
      const data = await res.json();
      if (Array.isArray(data) && data[0]) return data[0];
      if (data && data.rawOb) return data;
    } catch {
      /* try next */
    }
  }
  return null;
}
