import { detectCidr } from "./cidr.js";
import { detectColor } from "./color.js";
import {
  detectBase64,
  detectHtmlEntities,
  detectJson,
  detectJwt,
  detectTimestamp,
  detectUuid,
} from "./extra.js";
import { detectEmailSync } from "./gravatar.js";
import { detectMath } from "./math.js";
import { detectMetar } from "./metar.js";
import { detectTracking } from "./tracking.js";
import { detectUrl } from "./url.js";

export function detect(text) {
  const s = text.trim();
  if (!s) return [];
  const hits = [];
  const add = (h) => {
    if (!h) return;
    if (Array.isArray(h)) hits.push(...h);
    else hits.push(h);
  };
  add(detectUrl(s));
  add(detectEmailSync(s));
  add(detectJwt(s));
  add(detectJson(s));
  add(detectColor(s));
  add(detectCidr(s));
  add(detectUuid(s));
  add(detectTimestamp(s));
  add(detectTracking(s));
  add(detectMetar(s));
  add(detectHtmlEntities(s));
  add(detectBase64(s));
  add(detectMath(s));
  hits.sort((a, b) => b.confidence - a.confidence || a.kind.localeCompare(b.kind));
  return hits;
}

export function shouldAutoCopy(hit) {
  return (
    Boolean(hit?.copy) &&
    [
      "url.clean",
      "url.decode",
      "math",
      "color",
      "tracking",
      "gravatar",
      "jwt",
      "json",
      "base64",
      "html",
      "timestamp",
    ].includes(hit.kind)
  );
}
