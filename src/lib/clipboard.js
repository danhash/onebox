/**
 * Clipboard helpers, Firefox-first.
 *
 * Firefox will not write the clipboard without a user gesture unless the
 * page already has clipboard-write access. Call copyText() from paste/click
 * handlers (same turn). execCommand('copy') is the fallback that still works
 * in Firefox when Clipboard API rejects.
 */

export function isSecure() {
  return window.isSecureContext === true;
}

export async function queryClipboardState() {
  const state = {
    secure: isSecure(),
    api: Boolean(navigator.clipboard && navigator.clipboard.writeText),
    write: "unknown",
    read: "unknown",
  };
  for (const name of ["clipboard-write", "clipboard-read"]) {
    try {
      const status = await navigator.permissions.query({ name });
      if (name === "clipboard-write") state.write = status.state;
      else state.read = status.state;
    } catch {
      /* Firefox often throws for clipboard-write */
    }
  }
  return state;
}

function fallbackCopy(text) {
  const ta = document.createElement("textarea");
  ta.value = text;
  ta.setAttribute("readonly", "");
  ta.setAttribute("aria-hidden", "true");
  ta.style.position = "fixed";
  ta.style.top = "0";
  ta.style.left = "-9999px";
  document.body.appendChild(ta);
  ta.focus();
  ta.select();
  ta.setSelectionRange(0, ta.value.length);
  let ok = false;
  try {
    ok = document.execCommand("copy");
  } catch {
    ok = false;
  }
  ta.remove();
  return ok;
}

export async function copyText(text) {
  if (!text) return false;
  if (navigator.clipboard && navigator.clipboard.writeText && isSecure()) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      /* fall through */
    }
  }
  return fallbackCopy(text);
}

export async function readText() {
  if (navigator.clipboard && navigator.clipboard.readText && isSecure()) {
    return navigator.clipboard.readText();
  }
  throw new Error("clipboard-read unavailable");
}

/**
 * Must run from a click. Firefox: writing then reading is what surfaces the
 * permission door. Chrome/Edge: permissions.query + clipboard-read prompt.
 */
export async function requestClipboardAccess() {
  if (!isSecure()) {
    throw new Error("Clipboard needs http://localhost or https (not file://).");
  }
  if (!navigator.clipboard) {
    throw new Error("This browser has no Clipboard API.");
  }
  try {
    await navigator.clipboard.writeText("");
  } catch {
    fallbackCopy(" ");
  }
  try {
    if (navigator.clipboard.readText) await navigator.clipboard.readText();
  } catch {
    /* user may deny read; write can still work from paste gestures */
  }
  return queryClipboardState();
}
