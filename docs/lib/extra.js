function b64urlPad(s) {
  return s + "=".repeat((4 - (s.length % 4)) % 4);
}

function b64Decode(s) {
  const t = s.trim();
  if (t.length < 8 || t.length % 4 === 1 || !/^[A-Za-z0-9+/_-]+={0,2}$/.test(t)) return null;
  try {
    const normalized = b64urlPad(t.replaceAll("+", "-").replaceAll("/", "_"));
    const bin = atob(normalized.replaceAll("-", "+").replaceAll("_", "/"));
    const bytes = Uint8Array.from(bin, (c) => c.charCodeAt(0));
    return new TextDecoder().decode(bytes);
  } catch {
    return null;
  }
}

function tryJson(text) {
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

export function detectJwt(text) {
  const s = text.trim();
  if (s.split(".").length !== 3 || !/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]*$/.test(s)) {
    return null;
  }
  const [h, p] = s.split(".");
  const headerRaw = b64Decode(h);
  const payloadRaw = b64Decode(p);
  if (!headerRaw || !payloadRaw) return null;
  const header = tryJson(headerRaw);
  const payload = tryJson(payloadRaw);
  if (!header || !payload) return null;
  const pretty = JSON.stringify(payload, null, 2);
  return {
    kind: "jwt",
    title: "JWT",
    confidence: 0.97,
    copy: pretty,
    summary: String(payload.sub || payload.iss || "JWT payload"),
    fields: [
      { label: "Header", value: JSON.stringify(header, null, 2) },
      { label: "Payload", value: pretty },
    ],
    extra: { header, payload },
  };
}

export function detectJson(text) {
  const s = text.trim();
  if (!s || (s[0] !== "{" && s[0] !== "[")) return null;
  const data = tryJson(s);
  if (data == null) return null;
  const pretty = JSON.stringify(data, null, 2);
  const mini = JSON.stringify(data);
  return {
    kind: "json",
    title: "JSON",
    confidence: 0.93,
    copy: pretty,
    summary: "pretty JSON",
    fields: [
      { label: "Pretty", value: pretty },
      { label: "Minified", value: mini },
    ],
  };
}

export function detectBase64(text) {
  const s = text.trim().replaceAll("\n", "");
  if (s.includes(" ") || s.length < 12 || !/[A-Za-z]/.test(s)) return null;
  if (/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]*$/.test(s)) return null;
  const decoded = b64Decode(s);
  if (!decoded) return null;
  const data = tryJson(decoded);
  const pretty = data != null ? JSON.stringify(data, null, 2) : decoded;
  return {
    kind: "base64",
    title: "Base64",
    confidence: 0.72,
    copy: pretty,
    summary: pretty.slice(0, 80),
    fields: [{ label: "Decoded", value: pretty }],
  };
}

export function detectTimestamp(text) {
  const s = text.trim();
  let ms;
  if (/^\d{13}$/.test(s)) ms = Number(s);
  else if (/^\d{10}$/.test(s)) ms = Number(s) * 1000;
  else return null;
  const iso = new Date(ms).toISOString();
  return {
    kind: "timestamp",
    title: "Unix time",
    confidence: 0.84,
    copy: iso,
    summary: iso,
    fields: [
      { label: "UTC", value: iso },
      { label: "Epoch", value: s, copy: false },
    ],
  };
}

export function detectUuid(text) {
  const s = text.trim();
  const m = s.match(
    /^[0-9a-f]{8}-[0-9a-f]{4}-([1-8][0-9a-f]{3})-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i
  );
  if (!m) return null;
  const version = Number.parseInt(m[1][0], 10);
  return {
    kind: "uuid",
    title: "UUID",
    confidence: 0.9,
    copy: s.toLowerCase(),
    summary: `version ${version}`,
    fields: [
      { label: "UUID", value: s.toLowerCase() },
      { label: "Version", value: String(version), copy: false },
    ],
  };
}

export function detectHtmlEntities(text) {
  const s = text.trim();
  if (!s.includes("&") || !s.includes(";")) return null;
  if (!/&(?:#\d+|#x[0-9a-fA-F]+|[a-zA-Z][a-zA-Z0-9]+);/.test(s)) return null;
  const ta = document.createElement("textarea");
  ta.innerHTML = s;
  const decoded = ta.value;
  if (decoded === s) return null;
  return {
    kind: "html",
    title: "HTML entities",
    confidence: 0.8,
    copy: decoded,
    summary: decoded,
    fields: [{ label: "Decoded", value: decoded }],
  };
}
