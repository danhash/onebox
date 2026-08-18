const FUNCS = {
  sqrt: Math.sqrt,
  sin: Math.sin,
  cos: Math.cos,
  tan: Math.tan,
  asin: Math.asin,
  acos: Math.acos,
  atan: Math.atan,
  atan2: Math.atan2,
  abs: Math.abs,
  fabs: Math.abs,
  log: Math.log,
  ln: Math.log,
  log10: Math.log10,
  log2: Math.log2,
  exp: Math.exp,
  floor: Math.floor,
  ceil: Math.ceil,
  round: Math.round,
  min: Math.min,
  max: Math.max,
  pow: Math.pow,
  hypot: Math.hypot,
  degrees: (x) => (x * 180) / Math.PI,
  radians: (x) => (x * Math.PI) / 180,
};
const NAMES = { pi: Math.PI, e: Math.E, tau: Math.PI * 2 };
const PERCENT_OF = /^\s*([+-]?(?:\d+\.?\d*|\.\d+))\s*%\s*(?:of)\s*([+-]?(?:\d+\.?\d*|\.\d+))\s*$/i;
const MATHISH =
  /[\d)]\s*[+\-*/^%×÷]|\b(?:sqrt|sin|cos|tan|log|ln|pi|abs|floor|ceil)\b|[0-9]\s*\(/i;

export function looksLikeMath(text) {
  const s = text.trim();
  if (!s || s.length > 500) return false;
  if (PERCENT_OF.test(s)) return true;
  if (/^[+-]?(?:\d+\.?\d*|\.\d+)$/.test(s)) return false;
  return MATHISH.test(s) && !/https?:\/\/|@/.test(s);
}

function tokenize(src) {
  const s = src
    .trim()
    .replaceAll("×", "*")
    .replaceAll("÷", "/")
    .replaceAll("−", "-")
    .replace(/\^/g, "**");
  const tokens = [];
  const re =
    /\s*([0-9]*\.?[0-9]+(?:e[+-]?[0-9]+)?|[A-Za-z_][A-Za-z0-9_]*|\*\*|==|[+\-*/%(),])\s*/gy;
  let last = 0;
  while (last < s.length) {
    re.lastIndex = last;
    const m = re.exec(s);
    if (!m || m.index !== last) throw new Error("bad token");
    tokens.push(m[1]);
    last = re.lastIndex;
  }
  return tokens;
}

function parse(tokens) {
  let i = 0;
  const peek = () => tokens[i];
  const eat = (t) => {
    if (peek() !== t) throw new Error(`expected ${t}`);
    i += 1;
  };

  function primary() {
    const t = peek();
    if (t === "(") {
      i += 1;
      const v = expr();
      eat(")");
      return v;
    }
    if (t === "-") {
      i += 1;
      return -unary();
    }
    if (t === "+") {
      i += 1;
      return unary();
    }
    if (t && /^[0-9.]/.test(t)) {
      i += 1;
      return Number(t);
    }
    if (t && /^[A-Za-z_]/.test(t)) {
      i += 1;
      const name = t.toLowerCase();
      if (peek() === "(") {
        i += 1;
        const args = [];
        if (peek() !== ")") {
          args.push(expr());
          while (peek() === ",") {
            i += 1;
            args.push(expr());
          }
        }
        eat(")");
        const fn = FUNCS[name];
        if (!fn) throw new Error(`unknown function ${name}`);
        return fn(...args);
      }
      if (!(name in NAMES)) throw new Error(`unknown name ${name}`);
      return NAMES[name];
    }
    throw new Error("expected value");
  }

  function unary() {
    return primary();
  }

  function power() {
    let left = unary();
    if (peek() === "**") {
      i += 1;
      left = left ** power();
    }
    return left;
  }

  function term() {
    let left = power();
    while (peek() === "*" || peek() === "/" || peek() === "%") {
      const op = peek();
      i += 1;
      const right = power();
      if (op === "*") left *= right;
      else if (op === "/") left /= right;
      else left %= right;
    }
    return left;
  }

  function expr() {
    let left = term();
    while (peek() === "+" || peek() === "-") {
      const op = peek();
      i += 1;
      const right = term();
      left = op === "+" ? left + right : left - right;
    }
    return left;
  }

  const value = expr();
  if (i !== tokens.length) throw new Error("trailing input");
  return value;
}

function prepImplicit(text) {
  let s = text.trim();
  s = s.replace(/(\d)\s*%(?!\s*(?:of|\d))/g, "($1/100)");
  s = s.replace(/(\d)\s*\(/g, "$1*(");
  s = s.replace(/\)\s*(\d)/g, ")*$1");
  s = s.replace(/\)\s*\(/g, ")*(");
  s = s.replace(/(\d)\s*(pi|e|tau)\b/gi, "$1*$2");
  return s;
}

export function evalMath(text) {
  const percent = text.trim().match(PERCENT_OF);
  if (percent) return (Number(percent[1]) / 100) * Number(percent[2]);
  return parse(tokenize(prepImplicit(text.replaceAll("^", "**"))));
}

export function formatNumber(value) {
  if (typeof value === "number" && Number.isFinite(value) && Number.isInteger(value)) {
    return String(value);
  }
  if (typeof value === "number" && Number.isFinite(value) && Math.abs(value - Math.round(value)) < 1e-12) {
    return String(Math.round(value));
  }
  return Number(value).toPrecision(12).replace(/\.?0+$/, "");
}

export function detectMath(text) {
  if (!looksLikeMath(text)) return null;
  try {
    const value = evalMath(text);
    if (!Number.isFinite(value)) return null;
    const rendered = formatNumber(value);
    return {
      kind: "math",
      title: "Math",
      confidence: 0.9,
      copy: rendered,
      summary: rendered,
      fields: [
        { label: "Expression", value: text.trim(), copy: false },
        { label: "Result", value: rendered },
      ],
    };
  } catch {
    return null;
  }
}
