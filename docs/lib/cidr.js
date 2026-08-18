function parseIPv4(s) {
  const p = s.split(".").map((x) => Number(x));
  if (p.length !== 4 || p.some((n) => !Number.isInteger(n) || n < 0 || n > 255)) {
    throw new Error("bad ipv4");
  }
  return ((p[0] << 24) >>> 0) + (p[1] << 16) + (p[2] << 8) + p[3];
}

function fmtIPv4(n) {
  return [(n >>> 24) & 255, (n >>> 16) & 255, (n >>> 8) & 255, n & 255].join(".");
}

function maskFromPrefix(prefix) {
  if (prefix === 0) return 0;
  return (0xffffffff << (32 - prefix)) >>> 0;
}

function prefixFromMask(maskIp) {
  const n = parseIPv4(maskIp);
  const bits = n.toString(2).padStart(32, "0");
  if (!/^1*0*$/.test(bits)) throw new Error("bad mask");
  return bits.split("1").length - 1;
}

function expandIPv6(s) {
  let str = s.toLowerCase();
  if (str.includes("::")) {
    const [left, right] = str.split("::");
    const l = left ? left.split(":") : [];
    const r = right ? right.split(":") : [];
    const fill = 8 - l.length - r.length;
    str = [...l, ...Array(fill).fill("0"), ...r].join(":");
  }
  const parts = str.split(":");
  if (parts.length !== 8) throw new Error("bad ipv6");
  return parts.map((p) => p.padStart(4, "0")).join(":");
}

export function detectCidr(text) {
  const s = text.trim();
  const v4 = s.match(/^((?:\d{1,3}\.){3}\d{1,3})\/(\d{1,2})$/);
  const v4mask = s.match(/^((?:\d{1,3}\.){3}\d{1,3})\s+((?:\d{1,3}\.){3}\d{1,3})$/);
  const v6 = s.match(/^([0-9a-fA-F:]+)\/(\d{1,3})$/);

  if (v4 || v4mask) {
    try {
      const ip = parseIPv4(v4 ? v4[1] : v4mask[1]);
      const prefix = v4 ? Number(v4[2]) : prefixFromMask(v4mask[2]);
      if (prefix < 0 || prefix > 32) return null;
      const mask = maskFromPrefix(prefix);
      const network = (ip & mask) >>> 0;
      const broadcast = (network | (~mask >>> 0)) >>> 0;
      const num = 2 ** (32 - prefix);
      const fields = [
        { label: "Network", value: fmtIPv4(network) },
        { label: "Prefix", value: String(prefix), copy: false },
        { label: "Broadcast", value: fmtIPv4(broadcast) },
        { label: "Netmask", value: fmtIPv4(mask) },
        { label: "Hostmask", value: fmtIPv4((~mask) >>> 0) },
        { label: "Num addresses", value: String(num), copy: false },
      ];
      if (num >= 2) {
        fields.push({ label: "First host", value: fmtIPv4(network + 1) });
        fields.push({ label: "Last host", value: fmtIPv4(broadcast - 1) });
      }
      fields.push({ label: "Wildcard", value: fmtIPv4((~mask) >>> 0) });
      return {
        kind: "cidr",
        title: "CIDR",
        confidence: 0.96,
        copy: `${fmtIPv4(network)}/${prefix}`,
        summary: `${fmtIPv4(network)}/${prefix}`,
        fields,
        extra: { version: 4, prefix, num_addresses: num },
      };
    } catch {
      return null;
    }
  }

  if (v6) {
    try {
      const prefix = Number(v6[2]);
      if (prefix < 0 || prefix > 128) return null;
      const full = expandIPv6(v6[1]);
      return {
        kind: "cidr",
        title: "CIDR",
        confidence: 0.9,
        copy: `${full}/${prefix}`,
        summary: `${full}/${prefix}`,
        fields: [
          { label: "Address", value: full },
          { label: "Prefix", value: String(prefix), copy: false },
        ],
        extra: { version: 6, prefix },
      };
    } catch {
      return null;
    }
  }
  return null;
}
