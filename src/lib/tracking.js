const FEDEX = [/^\d{12}$/, /^\d{15}$/, /^\d{20}$/, /^96\d{20}$/, /^96\d{15}$/];
const UPS = /^1Z[0-9A-Z]{16}$/i;
const USPS = [/^(?:94|93|92|70)\d{20}$/, /^\d{20}$/, /^\d{22}$/, /^[A-Z]{2}\d{9}[A-Z]{2}$/i];
const DHL = /^\d{10,11}$/;

export function normalizeTracking(text) {
  return text.trim().replace(/[\s-]+/g, "").toUpperCase();
}

export function detectTracking(text) {
  const raw = text.trim();
  const s = normalizeTracking(raw);
  if (!s || s.length < 10 || s.length > 34) return null;

  let carrier = null;
  let confidence = 0.7;
  if (UPS.test(s)) {
    carrier = "UPS";
    confidence = 0.97;
  } else if (FEDEX.some((p) => p.test(s)) && !/^(94|93|92|70)/.test(s)) {
    carrier = "FedEx";
    confidence = s.startsWith("96") || s.length === 12 || s.length === 15 ? 0.9 : 0.75;
  } else if (USPS.some((p) => p.test(s))) {
    carrier = "USPS";
    confidence = 0.82;
  } else if (DHL.test(s) && (s.length === 10 || s.length === 11)) {
    carrier = "DHL";
    confidence = 0.65;
  } else {
    return null;
  }

  const links = [];
  let copy = null;
  if (carrier === "FedEx") {
    copy = `https://www.fedex.com/fedextrack/?trknbr=${s}`;
    links.push({ label: "Track on FedEx", href: copy });
  } else if (carrier === "UPS") {
    copy = `https://www.ups.com/track?tracknum=${s}`;
    links.push({ label: "Track on UPS", href: copy });
  } else if (carrier === "USPS") {
    copy = `https://tools.usps.com/go/TrackConfirmAction?tLabels=${s}`;
    links.push({ label: "Track on USPS", href: copy });
  } else if (carrier === "DHL") {
    copy = `https://www.dhl.com/us-en/home/tracking.html?tracking-id=${s}`;
    links.push({ label: "Track on DHL", href: copy });
  }

  return {
    kind: "tracking",
    title: `${carrier} tracking`,
    confidence,
    copy,
    summary: s,
    fields: [
      { label: "Carrier", value: carrier, copy: false },
      { label: "Number", value: s },
    ],
    links,
    extra: { carrier, number: s },
  };
}
