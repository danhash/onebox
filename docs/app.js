import { copyText, queryClipboardState, requestClipboardAccess } from "./lib/clipboard.js";
import { detect, shouldAutoCopy } from "./lib/detect.js";
import { enrichGravatar } from "./lib/gravatar.js";
import { fetchMetar, detectMetar } from "./lib/metar.js";

const box = document.querySelector("#q");
const results = document.querySelector("#results");
const hint = document.querySelector("#hint");
const clipBtn = document.querySelector("#clip-btn");
const clipStatus = document.querySelector("#clip-status");
const toast = document.querySelector("#toast");

let lastHits = [];
let autoCopyEnabled = true;

function showToast(msg) {
  toast.textContent = msg;
  toast.dataset.show = "1";
  window.clearTimeout(showToast._t);
  showToast._t = window.setTimeout(() => {
    toast.dataset.show = "0";
  }, 1600);
}

async function refreshClipStatus() {
  const state = await queryClipboardState();
  const bits = [];
  if (!state.secure) bits.push("needs https/localhost");
  else if (state.write === "granted" || state.read === "granted") bits.push("clipboard allowed");
  else if (state.api) bits.push("clipboard ready on paste");
  else bits.push("clipboard limited");
  clipStatus.textContent = bits.join(" · ");
  clipBtn.hidden = false;
}

function renderHits(hits) {
  lastHits = hits;
  results.replaceChildren();
  if (!hits.length) {
    results.hidden = true;
    hint.hidden = false;
    return;
  }
  hint.hidden = true;
  results.hidden = false;
  for (const hit of hits) {
    const card = document.createElement("article");
    card.className = "card";
    card.dataset.kind = hit.kind;
    const head = document.createElement("header");
    const h = document.createElement("h2");
    h.textContent = hit.title;
    const summary = document.createElement("p");
    summary.className = "summary";
    summary.textContent = hit.summary || "";
    head.append(h, summary);
    card.append(head);

    if (hit.kind === "color" && hit.extra?.hex) {
      const swatch = document.createElement("div");
      swatch.className = "swatch";
      swatch.style.background = hit.extra.hex;
      card.append(swatch);
    }
    if (hit.kind === "gravatar" && hit.extra?.avatar) {
      const img = document.createElement("img");
      img.className = "avatar";
      img.alt = "Gravatar";
      img.src = hit.extra.avatar;
      img.width = 96;
      img.height = 96;
      card.append(img);
    }

    if (hit.fields?.length) {
      const dl = document.createElement("dl");
      for (const field of hit.fields) {
        const dt = document.createElement("dt");
        dt.textContent = field.label;
        const dd = document.createElement("dd");
        const val = document.createElement("code");
        val.textContent = field.value;
        dd.append(val);
        if (field.copy !== false) {
          const b = document.createElement("button");
          b.type = "button";
          b.className = "copy-one";
          b.textContent = "Copy";
          b.addEventListener("click", async () => {
            const ok = await copyText(field.value);
            showToast(ok ? `Copied ${field.label}` : "Copy failed");
          });
          dd.append(b);
        }
        dl.append(dt, dd);
      }
      card.append(dl);
    }

    if (hit.links?.length) {
      const nav = document.createElement("p");
      nav.className = "links";
      for (const link of hit.links) {
        const a = document.createElement("a");
        a.href = link.href;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        a.textContent = link.label;
        nav.append(a);
      }
      card.append(nav);
    }

    if (hit.copy) {
      const primary = document.createElement("button");
      primary.type = "button";
      primary.className = "primary-copy";
      primary.textContent = "Copy result";
      primary.addEventListener("click", async () => {
        const ok = await copyText(hit.copy);
        showToast(ok ? "Copied" : "Copy failed");
      });
      card.append(primary);
    }
    results.append(card);
  }
}

async function enrich(hits) {
  const next = [...hits];
  for (let i = 0; i < next.length; i += 1) {
    if (next[i].kind === "gravatar") next[i] = await enrichGravatar(next[i]);
    if (next[i].kind === "metar.lookup" && next[i].extra?.station) {
            const raw = await fetchMetar(next[i].extra.station);
            const report = raw?.rawOb || raw?.raw_text || raw?.metar || (typeof raw === "string" ? raw : null);
            if (report) {
              const decoded = detectMetar(String(report));
              if (decoded) {
                decoded.confidence = 0.93;
                next[i] = decoded;
              }
            } else {
              console.error("METAR fetch failed", next[i].extra.station);
            }
    }
  }
  return next;
}

async function process(text, { fromPaste = false } = {}) {
  const hits = detect(text);
  renderHits(hits);
  const enriched = await enrich(hits);
  if (enriched !== hits) renderHits(enriched);
  const primary = enriched[0];
  if (fromPaste && autoCopyEnabled && shouldAutoCopy(primary)) {
    const ok = await copyText(primary.copy);
    if (ok) showToast("Copied result");
    else console.error("auto-copy failed", primary.kind);
  }
}

box.addEventListener("input", () => {
  process(box.value);
});

box.addEventListener("paste", (event) => {
  const text = event.clipboardData?.getData("text");
  if (text == null) return;
  event.preventDefault();
  box.value = text.trim();
  process(box.value, { fromPaste: true });
});

box.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    box.value = "";
    process("");
  }
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
    event.preventDefault();
    const primary = lastHits[0];
    if (primary?.copy) copyText(primary.copy).then((ok) => showToast(ok ? "Copied" : "Copy failed"));
  }
});

clipBtn.addEventListener("click", async () => {
  try {
    await requestClipboardAccess();
    autoCopyEnabled = true;
    showToast("Clipboard enabled");
  } catch (err) {
    console.error("clipboard permission", err);
    showToast(err.message || "Clipboard blocked");
  }
  refreshClipStatus();
});

document.addEventListener("DOMContentLoaded", () => {
  refreshClipStatus();
  box.focus();
});
