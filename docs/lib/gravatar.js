import { md5 } from "./md5.js";

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function normalizeEmail(text) {
  return text.trim().toLowerCase();
}

export function gravatarMd5(email) {
  return md5(normalizeEmail(email));
}

export async function gravatarSha256(email) {
  const key = new TextEncoder().encode(normalizeEmail(email));
  const buf = await crypto.subtle.digest("SHA-256", key);
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

export function gravatarUrl(digest, size = 256) {
  return `https://www.gravatar.com/avatar/${digest}?s=${size}&d=identicon`;
}

export function detectEmailSync(text) {
  const s = text.trim();
  if (!EMAIL.test(s) || s.length > 254) return null;
  const digest = gravatarMd5(s);
  const url = gravatarUrl(digest);
  return {
    kind: "gravatar",
    title: "Gravatar",
    confidence: 0.9,
    copy: url,
    summary: normalizeEmail(s),
    fields: [
      { label: "Email", value: normalizeEmail(s) },
      { label: "MD5", value: digest },
      { label: "Avatar URL (MD5)", value: url },
    ],
    links: [
      { label: "Open avatar", href: url },
      { label: "Profile", href: `https://www.gravatar.com/${digest}.json` },
    ],
    extra: { md5: digest, avatar: url },
  };
}

export async function enrichGravatar(hit) {
  if (!hit || hit.kind !== "gravatar") return hit;
  try {
    const sha = await gravatarSha256(hit.summary);
    const url = gravatarUrl(sha);
    hit.copy = url;
    hit.fields.splice(1, 0, { label: "SHA-256", value: sha });
    hit.fields.push({ label: "Avatar URL (SHA-256)", value: url });
    hit.links = [
      { label: "Open avatar", href: url },
      { label: "Profile JSON", href: `https://www.gravatar.com/${sha}.json` },
    ];
    hit.extra.sha256 = sha;
    hit.extra.avatar = url;
  } catch {
    /* SubtleCrypto unavailable */
  }
  return hit;
}
