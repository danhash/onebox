import { TRACKING_PARAMS } from "./params.js";

const MAX_ROUNDS = 12;

export function decodeRecursive(text, plusAsSpace = true) {
  let prev = text;
  let rounds = 0;
  for (let i = 0; i < MAX_ROUNDS; i += 1) {
    let next = prev;
    try {
      next = plusAsSpace ? decodeURIComponent(prev.replaceAll("+", " ")) : decodeURIComponent(prev);
    } catch {
      try {
        next = plusAsSpace
          ? decodeURIComponent(prev.replace(/\+/g, "%20"))
          : decodeURIComponent(prev);
      } catch {
        break;
      }
    }
    if (next === prev) break;
    prev = next;
    rounds += 1;
  }
  return { value: prev, rounds };
}

export function hasPercentEncoding(s) {
  return /%[0-9A-Fa-f]{2}/.test(s);
}

export function looksUrlencoded(text) {
  const s = text.trim();
  if (!s.includes("%") && !s.includes("+")) return false;
  if (hasPercentEncoding(s)) return true;
  if (s.includes("+") && !s.includes("%20") && !s.includes(" ") && s.length > 8) {
    const { rounds, value } = decodeRecursive(s);
    return rounds > 0 && value !== s;
  }
  return false;
}

export function isUrl(text) {
  const s = text.trim();
  try {
    const u = new URL(s);
    return u.protocol === "http:" || u.protocol === "https:";
  } catch {
    return false;
  }
}

export function stripTracking(url) {
  const u = new URL(url.trim());
  const removed = [];
  const kept = [];
  u.searchParams.forEach((value, key) => {
    if (TRACKING_PARAMS.has(key.toLowerCase())) removed.push(key);
    else kept.push([key, value]);
  });
  const next = new URL(u.href);
  next.search = "";
  for (const [key, value] of kept) next.searchParams.append(key, value);

  if (u.hash && (u.hash.includes("=") || u.hash.includes("&"))) {
    const fragment = u.hash.slice(1);
    const fp = new URLSearchParams(fragment);
    const fragKept = [];
    for (const [key, value] of fp.entries()) {
      if (TRACKING_PARAMS.has(key.toLowerCase())) removed.push(`#${key}`);
      else fragKept.push([key, value]);
    }
    if (fragKept.length) {
      next.hash = new URLSearchParams(fragKept).toString();
    } else {
      next.hash = "";
    }
  }
  return { cleaned: next.toString(), removed };
}

export function detectUrl(text) {
  const s = text.trim();
  const hits = [];
  if (isUrl(s)) {
    const { cleaned, removed } = stripTracking(s);
    const { value: decoded, rounds } = decodeRecursive(s);
    const fields = [
      { label: "Original", value: s, copy: false },
      { label: "Cleaned", value: cleaned },
    ];
    if (removed.length) fields.push({ label: "Removed params", value: removed.join(", "), copy: false });
    if (rounds) fields.push({ label: "Decoded", value: decoded });
    hits.push({
      kind: "url.clean",
      title: "URL",
      confidence: removed.length ? 0.95 : 0.8,
      copy: cleaned,
      summary: cleaned,
      fields,
      links: [{ label: "Open", href: cleaned }],
      extra: { removed },
    });
    return hits;
  }
  if (looksUrlencoded(s) || (hasPercentEncoding(s) && s.length >= 4)) {
    const { value: decoded, rounds } = decodeRecursive(s);
    if (!rounds) return hits;
    hits.push({
      kind: "url.decode",
      title: "URL decode",
      confidence: 0.85,
      copy: decoded,
      summary: decoded,
      fields: [
        { label: "Original", value: s, copy: false },
        { label: "Decoded", value: decoded },
        { label: "Rounds", value: String(rounds), copy: false },
      ],
      extra: { rounds },
    });
  }
  return hits;
}
