// Graham Screener dashboard. Talks to the local server in src/web.py.
// Every threshold comes from the server (config.yaml); nothing here decides a PASS or FAIL.

const SVGNS = "http://www.w3.org/2000/svg";
const RUN_HEADER = { "X-Graham-Run": "1" };
const POLL_MS = 1500;
const SERVER_DOWN = "The page cannot connect to the local server. Start the server with `uv run python -m src.web`. Then reload this page.";

// Display names and plain-language explanations only. Rule text and limits come from the server,
// so the explanations name no numbers; the row shows Graham's limit next to them.
const RULES = {
  "C14-1": { short: "Size", long: "Company size", kind: "money",
    explain: "Is the company big? Graham wanted large companies. Small companies are more likely to get into serious trouble when business is bad." },
  "C14-2a": { short: "Current ratio", long: "Current assets compared with current liabilities", kind: "times",
    explain: "Can the company pay the bills that are due this year? This test compares what will turn into cash soon (cash, goods in stock, money that customers owe) with what the company must pay soon. Graham wanted a large cushion." },
  "C14-2b": { short: "Debt to working capital", long: "Long-term debt compared with working capital", kind: "times",
    explain: "Could the company pay off its long-term loans with its spare money? Working capital is what is left after the company pays its short-term bills. Graham did not want long-term debt to be larger than this spare money." },
  "C14-2c": { short: "Utility debt", long: "Utility debt compared with stock equity", kind: "times",
    explain: "For power, gas and water companies only. These companies borrow a lot to build plants and pipes, so Graham used a different test. It compares the total debt with the owners’ share of the company (equity)." },
  "C14-3": { short: "Profit each year", long: "Earnings in each of the last 10 years", kind: "years",
    explain: "Did the company make a profit in every year of the period? A company that never lost money, even in recessions, is more likely to stay safe." },
  "C14-4": { short: "Dividend record", long: "Uninterrupted dividends", kind: "years",
    explain: "Did the company pay a dividend (a cash payment to its shareholders) every year without a break? A long record shows a steady business." },
  "C14-5": { short: "Earnings growth", long: "Growth in earnings for each share over 10 years", kind: "pct",
    explain: "Did the profit for each share grow over the last ten years? So that one good or bad year does not change the result, Graham compared an average of a few years at the start with an average of a few years at the end." },
  "C14-6": { short: "P/E, 3-yr", long: "Price divided by average earnings for the last 3 years", kind: "times",
    explain: "How many dollars do you pay for each dollar of profit? Graham used the average profit of recent years, so one unusual year does not fool you. A lower number means a cheaper stock." },
  "C14-7": { short: "Price to book", long: "Price divided by book value", kind: "times",
    explain: "How does the price compare with the net worth on the company’s books (what is left if it sells everything and pays all its debts)? Graham did not want to pay much more than this. He also accepted a higher price to book when the P/E was low enough." },
  "C5-2a": { short: "Size", long: "Market value", kind: "money",
    explain: "Is the company large? This Chapter 5 test asks for a bigger company than the Chapter 14 size test." },
  "C5-2b": { short: "Rank in industry", long: "Rank by revenue in its industry", kind: "rank",
    explain: "Is the company one of the leaders in its industry? The page ranks it by sales against the stocks in your list from the same industry. Graham himself said not to insist on this test." },
  "C5-2c": { short: "Equity share", long: "Equity as a percentage of total capital", kind: "pct",
    explain: "How much of the company’s money comes from its owners and how much from lenders? A company that borrows less is safer in hard times. Utilities and railroads may borrow more." },
  "C5-3": { short: "Dividend record", long: "Uninterrupted dividends", kind: "years",
    explain: "Did the company pay a dividend (a cash payment to its shareholders) every year without a break? A long record shows a steady business." },
  "C5-4a": { short: "P/E, 7-yr", long: "Price divided by average earnings for the last 7 years", kind: "times",
    explain: "The price compared with the average profit over a long period. This test stops you from paying too much for a company that had only a few lucky years." },
  "C5-4b": { short: "P/E, 12-mo", long: "Price divided by earnings for the last 12 months", kind: "times",
    explain: "The price compared with the profit of the last year. This test stops you from paying too much for what the company earns now." },
  "C8-1": { short: "Price to tangible book", long: "Price divided by tangible book value (for information only)", kind: "times",
    explain: "The price compared with the net worth of the company without brand names, goodwill and other things that you cannot touch or sell easily. Graham liked stocks priced close to this value. This test is for information only. It does not change the result." },
  "C14-7G": { short: "Graham Number", long: "Price divided by the Graham Number (for information only)", kind: "times",
    explain: "The Graham Number is the highest price that passes Graham’s P/E × P/B limit. It uses the average profit for 3 years and the book value for each share. A value below 1× means that the price is below this number. The note shows the number in dollars. This test is for information only. It does not change the result." },
  "C14-P1s": { short: "Earnings yield vs bonds", long: "Earnings yield of this stock divided by the Aaa bond yield (for information only)", kind: "times",
    explain: "The earnings yield is the average profit for 3 years divided by the price. Graham wanted stocks to earn clearly more than the safest bonds pay. This test uses his strictest form of the rule (from a 1976 interview). The row shows the limit. Graham applied the rule to the full list of stocks. This column shows it for each stock. It does not change the result." },
  "C15-1": { short: "Price to net current assets", long: "Price divided by net-current-asset value (for information only)", kind: "times",
    explain: "Net-current-asset value is the current assets minus all debts and preferred stock. Factories, land and brand names count as zero. Graham bought stocks below this value as bargains for the enterprising investor. A value below 1× means that the price is below this value. Few large companies pass. It does not change the result." },
};

const STATUS = {
  PASS: { word: "Pass", glyph: "✓", cls: "PASS", rank: 0 },
  NEAR_MISS: { word: "Near miss", glyph: "~", cls: "NEAR_MISS", rank: 1 },
  INSUFFICIENT_DATA: { word: "Not enough data", glyph: "?", cls: "INSUFFICIENT_DATA", rank: 2 },
  FAIL: { word: "Fail", glyph: "✕", cls: "FAIL", rank: 3 },
  "N/A": { word: "Does not apply", glyph: "–", cls: "NA", rank: 4 },
  INFO: { word: "Answer", glyph: "i", cls: "INFO", rank: 5 },
  MANUAL: { word: "Read yourself", glyph: "✎", cls: "MANUAL", rank: 6 },
};

// Management checks (RULES.md 5B, one-stock check only). Names and one-line questions only;
// the server sends each finding as a one-line summary. `filing` = the EDGAR filing type to link.
const MG_GROUPS = [
  { title: "1. Track record", intro: "Graham’s main test: judge managers by the results in the numbers.",
    items: { "MG-1a": "Profit every year", "MG-1b": "Earnings growth", "MG-1c": "Dividend record",
      "MG-1d": "Return on equity vs. peers", "MG-1e": "Operating margin trend" } },
  { title: "2. Use of shareholders’ money", intro: "Does the money they keep earn its keep?",
    items: { "MG-2a": "$1 kept → $1 of value", "MG-2b": "Share count", "MG-2c": "Goodwill write-downs",
      "MG-2d": "Dividend policy", "MG-2e": "Buyback timing" } },
  { title: "3. Honesty and accounting", intro: "Are the numbers clean and the finances safe?",
    items: { "MG-3a": "Repeated “one-time” charges", "MG-3b": "Cash vs. profit", "MG-3c": "Debt",
      "MG-3d": "Accounting changes and clear reporting" } },
  { title: "4. Incentives", intro: "Are managers paid and invested like owners? Read these yourself.",
    items: { "MG-4a": "Insider ownership and trades", "MG-4b": "Pay", "MG-4c": "Related-party deals" } },
  { title: "5. Graham’s two questions (Ch. 19)", intro: "When to question management.",
    items: { "MG-5a": "Is the price low compared with results and assets?",
      "MG-5b": "Are results poor compared with similar companies?" } },
];
const MG_FILING = { "MG-3d": "10-K", "MG-4a": "4", "MG-4b": "DEF 14A", "MG-4c": "DEF 14A" };

function edgarLink(cik, type) {
  return `https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=${encodeURIComponent(cik)}&type=${encodeURIComponent(type)}`;
}

function renderManagement(row) {
  const list = row.management ?? [];
  if (!list.length) return [];
  const byId = Object.fromEntries(list.map((x) => [x.rule_id, x]));
  const tested = list.filter((x) => !["INFO", "MANUAL", "N/A"].includes(x.status));
  const count = (st) => tested.filter((x) => x.status === st).length;
  const manual = list.filter((x) => x.status === "MANUAL").length;
  const out = [
    el("h3", { class: "minor-h" }, "Management"),
    el("p", { class: "how" }, `${count("PASS")} of ${tested.length} automatic checks passed`
      + (count("FAIL") ? `, ${count("FAIL")} failed` : "")
      + (count("INSUFFICIENT_DATA") ? `, ${count("INSUFFICIENT_DATA")} need more data` : "")
      + `. ${manual} items to read yourself. These checks do not change the Chapter 14 or Chapter 5 result.`),
  ];
  for (const g of MG_GROUPS) {
    const items = Object.entries(g.items).filter(([id]) => byId[id]);
    if (!items.length) continue;
    out.push(el("div", { class: "mg-group" },
      el("h4", { class: "mg-h" }, g.title, el("span", { class: "mg-intro" }, ` ${g.intro}`)),
      el("ul", { class: "mg-list" }, items.map(([id, name]) => {
        const x = byId[id];
        const filing = MG_FILING[id];
        return el("li", { class: "mg-item" },
          el("span", { class: "mg-mark", title: (STATUS[x.status] ?? STATUS["N/A"]).word }, mark(x.status)),
          el("div", { class: "mg-text" },
            el("div", { class: "mg-name" }, name, el("span", { class: "note" }, ` ${id} · ${(STATUS[x.status] ?? STATUS["N/A"]).word}`)),
            el("div", { class: "mg-summary" }, x.summary, filing && row.cik ? " " : null,
              filing && row.cik ? el("a", { class: "mg-link", href: edgarLink(row.cik, filing), target: "_blank", rel: "noopener noreferrer" },
                `Open ${filing === "4" ? "Form 4" : filing} filings ↗`) : null)));
      }))));
  }
  return out;
}

const SECTORS = { industrial: "Industrials", utility: "Utilities", financial: "Financials" };
const MARKET_WORDS = {
  HIGH: "The market is high.",
  NORMAL: "The market is in a normal range.",
  LOW: "The market is low.",
  UNKNOWN: "The market level is not known.",
};
const FLAG_TEXT = {
  "no_margin (M-4)": ["Do not borrow money to buy or hold stocks.", "M-4, p. 75"],
  "no_increase_in_stock_pct (M-4)": ["Do not increase the percentage of your money in stocks.", "M-4, p. 75"],
};

const state = {
  config: null,
  jobs: {},
  chapter: "ch14",
  sector: "all",
  result: "all",
  lensRule: "C14-6",
  pollTimer: null,
};

// ---------- small DOM helpers (all text goes in as text nodes) ----------

function el(tag, attrs = {}, ...kids) {
  const node = document.createElement(tag);
  setAttrs(node, attrs);
  for (const k of kids.flat()) if (k != null) node.append(k instanceof Node ? k : String(k));
  return node;
}

function sv(tag, attrs = {}, ...kids) {
  const node = document.createElementNS(SVGNS, tag);
  setAttrs(node, attrs);
  for (const k of kids.flat()) if (k != null) node.append(k instanceof Node ? k : String(k));
  return node;
}

function setAttrs(node, attrs) {
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === "class") node.setAttribute("class", v);
    else if (k === "text") node.textContent = v;
    else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v === true ? "" : v);
  }
}

const $ = (sel) => document.querySelector(sel);

// ---------- formatting ----------

const usd0 = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 });
const dateLong = new Intl.DateTimeFormat("en-US", { year: "numeric", month: "long", day: "numeric", timeZone: "UTC" });
const dateShort = new Intl.DateTimeFormat("en-US", { year: "numeric", month: "short", timeZone: "UTC" });
const timeFmt = new Intl.DateTimeFormat("en-US", { hour: "numeric", minute: "2-digit" });

const isoDate = (s) => new Date(`${s}T00:00:00Z`);

function money(v) {
  const a = Math.abs(v);
  if (a >= 1e12) return `$${(v / 1e12).toFixed(2)}T`;
  if (a >= 1e9) return `$${(v / 1e9).toFixed(1)}B`;
  if (a >= 1e6) return `$${(v / 1e6).toFixed(1)}M`;
  return usd0.format(v);
}

const pct = (v, d = 1) => `${(v * 100).toFixed(d)}%`;

function times(v) {
  const a = Math.abs(v);
  return `${v.toFixed(a >= 100 ? 0 : a >= 10 ? 1 : 2)}×`;
}

function fmtRule(id, v) {
  if (v == null) return "no value";
  switch (RULES[id]?.kind) {
    case "money": return money(v);
    case "times": return times(v);
    case "years": return `${v} years`;
    case "pct": return pct(v, 0);
    case "rank": return `top ${Math.round(v * 100)}%`;
    default: return String(v);
  }
}

function limitPhrase(id, limit) {
  if (!limit) return "";
  return `${limit.direction === "max" ? "at most" : "at least"} ${fmtRule(id, limit.limit)}`;
}

// ---------- tooltip (enhances; every value is also in the detail view or a table) ----------

const tipContent = new WeakMap();

function tip(node, fn) {
  tipContent.set(node, fn);
  node.addEventListener("pointermove", showTip);
  node.addEventListener("pointerleave", hideTip);
  node.addEventListener("focus", showTip);
  node.addEventListener("blur", hideTip);
}

function showTip(ev) {
  const fn = tipContent.get(ev.currentTarget);
  if (!fn) return;
  const t = $("#tooltip");
  const { value, label, note } = fn();
  t.replaceChildren(
    el("div", { class: "tt-value" }, value),
    el("div", { class: "tt-label" }, label),
    note ? el("div", { class: "tt-note" }, note) : null,
  );
  t.hidden = false;
  let x, y;
  if (ev.type === "focus") {
    const r = ev.currentTarget.getBoundingClientRect();
    x = r.right; y = r.bottom;
  } else {
    x = ev.clientX; y = ev.clientY;
  }
  const w = t.offsetWidth, h = t.offsetHeight;
  const left = x + 14 + w > window.innerWidth ? x - w - 14 : x + 14;
  const top = y + 14 + h > window.innerHeight ? y - h - 14 : y + 14;
  t.style.left = `${Math.max(8, left)}px`;
  t.style.top = `${Math.max(8, top)}px`;
}

function hideTip() { $("#tooltip").hidden = true; }

// ---------- scales ----------

function linear(d0, d1, r0, r1) {
  const f = (v) => r0 + ((v - d0) / (d1 - d0 || 1)) * (r1 - r0);
  f.ticks = (n = 5) => niceTicks(d0, d1, n);
  return f;
}

function logScale(d0, d1, r0, r1) {
  const l0 = Math.log10(d0), l1 = Math.log10(d1);
  const f = (v) => r0 + ((Math.log10(Math.max(v, d0)) - l0) / (l1 - l0 || 1)) * (r1 - r0);
  f.ticks = () => {
    const out = [];
    for (let p = Math.ceil(l0); p <= Math.floor(l1); p++) out.push(10 ** p);
    return out;
  };
  return f;
}

function niceTicks(a, b, n) {
  const span = b - a;
  if (span <= 0) return [a];
  const step0 = span / n;
  const mag = 10 ** Math.floor(Math.log10(step0));
  const err = step0 / mag;
  const step = mag * (err >= 7.5 ? 10 : err >= 3.5 ? 5 : err >= 1.5 ? 2 : 1);
  const out = [];
  for (let v = Math.ceil(a / step) * step; v <= b + step * 1e-9; v += step) out.push(+v.toFixed(10));
  return out;
}

// Bar with a 4px rounded data end, square at the baseline.
function barPath(x0, x1, y, h, r = 4) {
  const w = x1 - x0;
  if (w <= 0) return "";
  const rr = Math.min(r, w, h / 2);
  return `M${x0},${y}H${x1 - rr}Q${x1},${y} ${x1},${y + rr}V${y + h - rr}Q${x1},${y + h} ${x1 - rr},${y + h}H${x0}Z`;
}

function svgRoot(width, height, label) {
  return sv("svg", { viewBox: `0 0 ${width} ${height}`, height, role: "img", "aria-label": label });
}

function widthOf(node) { return Math.max(280, node.clientWidth || node.parentElement.clientWidth); }

// ---------- market ----------

function renderMarket() {
  const job = state.jobs.market;
  const d = job?.data;
  if (!d) return;
  const cfg = state.config.market;
  const { cape, sp500_earnings_yield: ey, sp500_dividend_yield: dy, aaa_yield: aaa } = d.inputs;

  $("#asof").textContent = `Data from ${dateLong.format(isoDate(d.as_of))}`;
  $("#market-h").textContent = MARKET_WORDS[d.state] ?? d.state;

  const parts = [];
  if (cape.value != null) {
    const rel = cape.value > cfg.cape_high ? `This is above the high limit of ${cfg.cape_high}.`
      : cape.value < cfg.cape_low ? `This is below the low limit of ${cfg.cape_low}.`
      : `This is between the limits of ${cfg.cape_low} and ${cfg.cape_high}.`;
    parts.push(`The S&P 500 sells at ${cape.value.toFixed(1)} times its average earnings for 10 years. ${rel}`);
  }
  if (ey.value != null && aaa.value != null) {
    const cmp = ey.value < aaa.value ? "less than" : "more than";
    parts.push(`Stocks earn ${pct(ey.value)} on their price. Aaa bonds pay ${pct(aaa.value, 2)}. Stocks earn ${cmp} the bonds pay.`);
  }
  $("#market-lede").textContent = parts.join(" ");

  const guide = $("#market-guidance");
  guide.replaceChildren();
  const plan = state.jobs.plan?.data;
  if (d.state === "HIGH") {
    guide.append(el("li", {}, `Keep stocks at ${pct(cfg.high_max_stock, 0)} of your portfolio or less. `,
      el("span", { class: "cite" }, "M-4, p. 75")));
  }
  for (const f of d.flags) {
    const [text, cite] = FLAG_TEXT[f] ?? [f, ""];
    guide.append(el("li", {}, `${text} `, el("span", { class: "cite" }, cite)));
  }
  if (plan?.schedule?.[0]?.status === "deferred") {
    guide.append(el("li", {}, "Do not start a new plan of monthly payments until the market goes down. ",
      el("span", { class: "cite" }, "DCA-5, p. 75")));
  }
  if (d.state !== "HIGH") {
    guide.append(el("li", {}, "Continue with your plan. Invest new money when you get it. Rebalance on the dates in your plan. ",
      el("span", { class: "cite" }, "M-8, pp. 194, 206")));
  }
  guide.append(el("li", {}, "Do not buy just after a large increase in price. Do not sell just after a large decrease. ",
    el("span", { class: "cite" }, "M-10, p. 206")));

  $("#market-reasons").replaceChildren(...d.reasons.map((r) => el("li", {}, r)));
  const src = Object.entries(d.inputs).filter(([, v]) => v.source).map(([k, v]) => `${labelInput(k)}: ${v.source}`);
  $("#market-sources").textContent = `Sources: ${src.join("; ")}.`;

  drawCape(cape.value, d.state);
  drawYields(ey.value, dy.value, aaa.value);
}

function labelInput(k) {
  return { cape: "Shiller P/E", sp500_earnings_yield: "Earnings yield", sp500_dividend_yield: "Dividend yield",
    aaa_yield: "Aaa bond yield" }[k] ?? k;
}

function drawCape(cape, marketState) {
  const box = $("#cape-chart");
  const cfg = state.config.market;
  if (cape == null) { box.replaceChildren(el("p", { class: "lens-foot" }, "The Shiller P/E is not available.")); return; }
  const W = widthOf(box), H = 128;
  const m = { l: 2, r: 2, t: 46, b: 40 };
  const max = Math.max(cfg.cape_high * 2.5, Math.ceil((cape * 1.12) / 10) * 10);
  const x = linear(0, max, m.l, W - m.r);
  const svg = svgRoot(W, H, `Shiller P/E of ${cape.toFixed(1)} on a scale from 0 to ${max}`);
  const bandY = m.t, bandH = 18;
  const bands = [
    { from: 0, to: cfg.cape_low, label: `Low, below ${cfg.cape_low}`, short: "Low", st: "LOW" },
    { from: cfg.cape_low, to: cfg.cape_high, label: "Normal", short: "Normal", st: "NORMAL" },
    { from: cfg.cape_high, to: max, label: `High, above ${cfg.cape_high}`, short: "High", st: "HIGH" },
  ];
  // Fit each band label to its band: full, then short, then none.
  const fits = (t, b) => t.length * 6.6 + 10 < x(b.to) - x(b.from);
  for (const b of bands) b.label = fits(b.label, b) ? b.label : fits(b.short, b) ? b.short : "";
  for (const b of bands) {
    const cur = b.st === marketState;
    svg.append(sv("rect", { x: x(b.from) + (b.from ? 1 : 0), y: bandY, width: x(b.to) - x(b.from) - (b.from ? 1 : 0),
      height: bandH, class: cur ? "band-current" : "zone" }));
    svg.append(sv("text", { x: x(b.from) + 6, y: bandY + bandH + 16, class: cur ? "t-strong" : "" }, b.label));
  }
  for (const t of niceTicks(0, max, 5)) {
    svg.append(sv("text", { x: x(t), y: H - 4, "text-anchor": t === 0 ? "start" : t === max ? "end" : "middle",
      class: "tick t-muted" }, t));
  }
  const cx = Math.min(x(cape), W - m.r - 6);
  svg.append(sv("line", { x1: cx, x2: cx, y1: 30, y2: bandY + bandH, class: "limit" }));
  svg.append(sv("circle", { cx, cy: bandY + bandH / 2, r: 6, class: "dot" }));
  const anchor = cx > W - 80 ? "end" : cx < 80 ? "start" : "middle";
  svg.append(sv("text", { x: cx, y: 26, "text-anchor": anchor, class: "t-big" }, cape.toFixed(1)));
  box.replaceChildren(svg);
}

function drawYields(ey, dy, aaa) {
  const box = $("#yield-chart");
  const ratio = state.config.market.div_to_bond_buy_ratio;
  const rows = [
    { label: "S&P 500 earnings yield", v: ey },
    { label: "S&P 500 dividend yield", v: dy },
  ].filter((r) => r.v != null);
  if (!rows.length) { box.replaceChildren(); return; }
  const W = widthOf(box);
  const m = { l: 164, r: 56, t: 30, b: 26 };
  const rowH = 46, barH = 18;
  const H = m.t + rows.length * rowH + m.b;
  const max = Math.max(...rows.map((r) => r.v), aaa ?? 0) * 1.15;
  const x = linear(0, max, m.l, W - m.r);
  const svg = svgRoot(W, H, "Stock yields compared with the Aaa bond yield");
  for (const t of niceTicks(0, max, 4)) {
    svg.append(sv("line", { x1: x(t), x2: x(t), y1: m.t - 4, y2: H - m.b, class: "grid" }));
    svg.append(sv("text", { x: x(t), y: H - 6, "text-anchor": "middle", class: "tick t-muted" }, pct(t, 0)));
  }
  rows.forEach((r, i) => {
    const y = m.t + i * rowH + (rowH - barH) / 2;
    svg.append(sv("text", { x: m.l - 12, y: y + barH / 2 + 4, "text-anchor": "end" }, r.label));
    svg.append(sv("path", { d: barPath(x(0), x(r.v), y, barH), class: "bar-1" }));
    svg.append(sv("text", { x: x(r.v) + 6, y: y + barH / 2 + 4, class: "t-strong" }, pct(r.v)));
    if (i === 1 && aaa != null) {
      const tx = x(aaa * ratio);
      svg.append(sv("line", { x1: tx, x2: tx, y1: y - 4, y2: y + barH + 4, class: "limit" }));
      svg.append(sv("text", { x: tx + 5, y: y - 2, class: "t-muted" }, "⅔ of Aaa"));
    }
    const hit = sv("rect", { x: 0, y: m.t + i * rowH, width: W, height: rowH, class: "hit", tabindex: 0 });
    tip(hit, () => ({ value: pct(r.v, 2), label: r.label,
      note: aaa != null ? `${(r.v / aaa).toFixed(2)} times the Aaa yield` : "" }));
    svg.append(hit);
  });
  if (aaa != null) {
    svg.append(sv("line", { x1: x(aaa), x2: x(aaa), y1: m.t - 8, y2: H - m.b, class: "limit" }));
    svg.append(sv("text", { x: x(aaa), y: m.t - 14, "text-anchor": "middle", class: "t-strong" },
      `Aaa bonds ${pct(aaa, 2)}`));
  }
  box.replaceChildren(svg);
}

// ---------- screen ----------

function chapterRuleIds(rows) {
  const ids = rows[0]?.results.map((r) => r.rule_id) ?? [];
  return ids.filter((id) => (state.chapter === "ch14" ? id.startsWith("C14") : id.startsWith("C5")));
}

const overallKey = () => (state.chapter === "ch14" ? "overall" : "ch5_overall");

function visibleRows() {
  const rows = state.jobs.screen?.data?.rows ?? [];
  return rows.filter((r) => (state.sector === "all" || r.sector === state.sector)
    && (state.result === "all" || r[overallKey()] === state.result));
}

function resultFor(row, id) {
  return row.results.find((r) => r.rule_id === id) ?? row.info.find((r) => r.rule_id === id);
}

function mark(status) {
  const s = STATUS[status] ?? STATUS["N/A"];
  return el("span", { class: `mark mark-${s.cls}`, "aria-hidden": "true" }, s.glyph);
}

function chip(status) {
  const s = STATUS[status] ?? STATUS["N/A"];
  return el("span", { class: "chip" }, mark(status), s.word);
}

function renderScreen() {
  const d = state.jobs.screen?.data;
  if (!d) return;
  const all = d.rows;
  const key = overallKey();
  const count = (s) => all.filter((r) => r[key] === s).length;
  const chap = state.chapter === "ch14" ? "Chapter 14" : "Chapter 5";
  const pass = count("PASS"), near = count("NEAR_MISS"), missing = count("INSUFFICIENT_DATA");
  let lede = `${pass} of ${all.length} stocks pass all ${chap} tests.`;
  if (near) lede += ` ${near} more ${near === 1 ? "stock fails" : "stocks fail"} by less than ${pct(state.config.near_miss_tolerance, 0)}.`;
  if (missing) lede += ` ${missing} ${missing === 1 ? "stock does" : "stocks do"} not have enough data for all tests.`;
  $("#screen-lede").textContent = lede;

  const p = state.config.portfolio;
  const checks = $("#portfolio-checks");
  checks.replaceChildren();
  for (const c of d.portfolio) {
    let text;
    if (c.rule_id === "P-1") {
      text = `Graham wants ${p.warn_below} to ${p.warn_above} stocks, with a target of ${p.target_issues}. The Chapter 14 tests give ${c.value ?? 0}.`;
    } else if (c.rule_id === "C14-P1") {
      text = c.value != null
        ? `The stocks that pass earn ${pct(c.value)} on average. Graham wants this to be equal to or more than the Aaa bond yield.`
        : `The page cannot compare the stocks that pass with Aaa bonds: ${c.note}.`;
    } else {
      text = `${c.rule_id}: ${c.note}`;
    }
    checks.append(el("li", {}, chip(c.status), el("span", {}, `${text} (${c.rule_id})`)));
  }

  $("#chapter-help").textContent = (state.chapter === "ch14"
    ? "Chapter 14 tests: the seven tests from “Stock Selection for the Defensive Investor”."
    : "Chapter 5 tests: the tests from “The Defensive Investor and Common Stocks”.")
    + ` The last columns (${all[0]?.info.map((r) => r.rule_id).join(", ") ?? ""}) are for information only. They do not change the result.`;

  renderLegend();
  renderMatrix();
  renderLensOptions();
  renderLens();
}

function renderLegend() {
  const order = ["PASS", "NEAR_MISS", "FAIL", "INSUFFICIENT_DATA", "N/A"];
  $("#status-legend").replaceChildren(...order.map((s) => el("span", { class: "legend-item" }, mark(s), STATUS[s].word)));
}

function renderMatrix() {
  const rows = visibleRows();
  const all = state.jobs.screen.data.rows;
  const ids = chapterRuleIds(all);
  const infoIds = all[0]?.info.map((r) => r.rule_id) ?? [];
  const key = overallKey();
  const table = $("#matrix");
  const caption = table.querySelector("caption");

  const colBtn = (id) => {
    const btn = el("button", { type: "button", class: `col-btn${id === state.lensRule ? " is-selected" : ""}`,
      "aria-pressed": id === state.lensRule ? "true" : "false", title: RULES[id]?.explain ? `${RULES[id].long}. ${RULES[id].explain}` : (RULES[id]?.long ?? id),
      onclick: () => { state.lensRule = id; renderMatrix(); renderLensOptions(); renderLens();
        $("#lens-title").scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "nearest" }); } },
      RULES[id]?.short ?? id, el("span", { class: "rid" }, id));
    return btn;
  };

  const head = el("thead", {}, el("tr", {},
    el("th", { class: "col-stock", scope: "col" }, "Stock"),
    el("th", { class: "col-overall", scope: "col" }, `${state.chapter === "ch14" ? "Chapter 14" : "Chapter 5"} result`),
    el("th", { class: "col-count", scope: "col" }, "Tests passed"),
    ...ids.map((id) => el("th", { class: "col-rule", scope: "col" }, colBtn(id))),
    ...infoIds.map((id) => el("th", { class: "col-rule col-info", scope: "col" }, colBtn(id))),
  ));

  const body = el("tbody");
  const groups = Object.keys(SECTORS).map((s) => [s, rows.filter((r) => r.sector === s)]).filter(([, rs]) => rs.length);
  const span = 3 + ids.length + infoIds.length;
  for (const [sector, rs] of groups) {
    body.append(el("tr", { class: "group" }, el("th", { colspan: span, scope: "colgroup" }, `${SECTORS[sector]} (${rs.length})`)));
    const scored = rs.map((r) => {
      const res = ids.map((id) => resultFor(r, id));
      const applicable = res.filter((x) => x.status !== "N/A");
      return { r, res, passed: applicable.filter((x) => x.status === "PASS").length, applicable: applicable.length };
    }).sort((a, b) => STATUS[a.r[key]].rank - STATUS[b.r[key]].rank
      || b.passed / (b.applicable || 1) - a.passed / (a.applicable || 1) || a.r.ticker.localeCompare(b.r.ticker));
    for (const { r, res, passed, applicable } of scored) {
      const tr = el("tr", {},
        el("th", { class: "col-stock", scope: "row" },
          el("button", { type: "button", class: "stock-btn", onclick: () => openDetail(r),
            "aria-label": `${r.ticker}, ${r.name}: show all figures` },
            el("span", { class: "tkr" }, r.ticker), el("span", { class: "nm" }, titleCase(r.name)))),
        el("td", { class: "col-overall" }, chip(r[key])),
        el("td", { class: "col-count" }, `${passed} of ${applicable}`),
        ...res.map((x) => ruleCell(r, x)),
        ...infoIds.map((id) => ruleCell(r, resultFor(r, id), "col-info")),
      );
      body.append(tr);
    }
  }
  if (!rows.length) {
    body.append(el("tr", {}, el("td", { colspan: span }, "No stocks match these filters. Select “All sectors” or “All results” to see more stocks.")));
  }
  table.replaceChildren(caption, head, body);
}

function ruleCell(row, x, extra = "") {
  const s = STATUS[x.status] ?? STATUS["N/A"];
  const td = el("td", { class: `col-rule ${extra}` }, mark(x.status), el("span", { class: "visually-hidden" }, s.word));
  tip(td, () => ({
    value: x.status === "N/A" ? s.word : `${fmtRule(x.rule_id, x.value)}, ${s.word.toLowerCase()}`,
    label: `${row.ticker}: ${RULES[x.rule_id]?.long ?? x.rule_id}${x.threshold ? `. Limit: ${x.threshold}` : ""}`,
    note: x.note,
  }));
  return td;
}

// EDGAR names are often all caps with a state suffix ("BANK OF AMERICA CORP /DE/").
function titleCase(s) {
  const name = s.replace(/\s*[/\\][A-Za-z]{2}[/\\]?\s*$/, "");
  return name.split(/(\s+)/).map((w) => (w !== w.toUpperCase() || /\d/.test(w) || (w.length <= 4 && !/[AEIOU]/.test(w))
    ? w : w.charAt(0) + w.slice(1).toLowerCase())).join("");
}

function renderLensOptions() {
  const rows = state.jobs.screen?.data?.rows ?? [];
  const ids = [...chapterRuleIds(rows), ...(rows[0]?.info.map((r) => r.rule_id) ?? [])]
    .filter((id) => rows.some((r) => resultFor(r, id)?.limit));
  if (!ids.includes(state.lensRule)) state.lensRule = state.chapter === "ch14" ? "C14-6" : "C5-4a";
  const sel = $("#lens-rule");
  sel.replaceChildren(...ids.map((id) => el("option", { value: id, selected: id === state.lensRule },
    `${RULES[id]?.short ?? id} (${id})`)));
}

function renderLens() {
  const box = $("#lens-chart");
  const id = state.lensRule;
  const meta = RULES[id] ?? { long: id, kind: "" };
  const rows = visibleRows();
  const items = rows.map((r) => ({ r, x: resultFor(r, id) })).filter((p) => p.x && p.x.status !== "N/A");
  const plotted = items.filter((p) => p.x.value != null && p.x.limit);
  const skipped = items.filter((p) => !(p.x.value != null && p.x.limit));

  $("#lens-title").textContent = meta.long;
  $("#lens-explain").textContent = meta.explain ?? "";
  const limits = [...new Set(plotted.map((p) => p.x.limit.limit))];
  const dir = plotted[0]?.x.limit.direction;
  $("#lens-sub").textContent = plotted.length
    ? `Graham’s limit: ${limits.length === 1 ? limitPhrase(id, plotted[0].x.limit) : "the limit is different for each sector"}. `
      + "The black line shows the limit. Stocks in the green area pass. "
      + `Stocks in the yellow band are a near miss: they fail by less than ${pct(state.config.near_miss_tolerance, 0)}.`
    : "";
  if (!plotted.length) {
    box.replaceChildren(el("p", { class: "lens-foot" }, "No stock in this view has a value for this test."));
    $("#lens-foot").textContent = "";
    return;
  }

  plotted.sort((a, b) => (dir === "max" ? a.x.value - b.x.value : b.x.value - a.x.value));
  const W = widthOf(box);
  const m = { l: 64, r: 28, t: 12, b: 30 };
  const rowH = 24;
  const tol = state.config.near_miss_tolerance;
  const H = m.t + plotted.length * rowH + m.b;
  const vals = plotted.map((p) => p.x.value).concat(limits);
  const useLog = meta.kind === "money";
  let x;
  if (useLog) {
    const lo = Math.min(...vals) / 2, hi = Math.max(...vals) * 1.5;
    x = logScale(lo, hi, m.l, W - m.r);
  } else {
    // Keep the limit readable: a few extreme values are clipped at the right edge and labelled.
    const sorted = plotted.map((p) => p.x.value).sort((a, b) => a - b);
    const q = sorted[Math.floor((sorted.length - 1) * 0.85)];
    const hi = Math.min(Math.max(...vals) * 1.08, Math.max(q * 1.25, Math.max(...limits) * (1 + tol) * 1.6));
    const lo = Math.min(0, ...vals);
    x = linear(lo, hi, m.l, W - m.r);
    x.max = hi;
  }
  const [x0, x1] = [m.l, W - m.r];
  const svg = svgRoot(W, H, `${meta.long} for ${plotted.length} stocks against Graham’s limit`);

  // pass zone + near-miss band, per row so sector-specific limits stay honest
  plotted.forEach((p, i) => {
    const y = m.t + i * rowH;
    const L = p.x.limit.limit;
    const near = p.x.limit.direction === "max" ? L * (1 + tol) : L * (1 - tol);
    const [pa, pb] = p.x.limit.direction === "max" ? [x0, x(L)] : [x(L), x1];
    const [na, nb] = p.x.limit.direction === "max" ? [x(L), x(near)] : [x(near), x(L)];
    svg.append(sv("rect", { x: pa, y, width: Math.max(0, pb - pa), height: rowH, class: "zone" }));
    svg.append(sv("rect", { x: na, y, width: Math.max(0, nb - na), height: rowH, class: "zone-near" }));
  });

  for (const t of x.ticks(5)) {
    if (t < (useLog ? 0 : -Infinity)) continue;
    const tx = x(t);
    if (tx < x0 - 1 || tx > x1 + 1) continue;
    svg.append(sv("line", { x1: tx, x2: tx, y1: m.t, y2: H - m.b, class: "grid" }));
    svg.append(sv("text", { x: tx, y: H - 10, "text-anchor": "middle", class: "tick t-muted" }, fmtRule(id, t)));
  }
  svg.append(sv("line", { x1: x0, x2: x1, y1: H - m.b, y2: H - m.b, class: "axis" }));

  if (limits.length === 1) {
    const lx = x(limits[0]);
    svg.append(sv("line", { x1: lx, x2: lx, y1: m.t - 4, y2: H - m.b, class: "limit" }));
  } else {
    plotted.forEach((p, i) => {
      const lx = x(p.x.limit.limit), y = m.t + i * rowH;
      svg.append(sv("line", { x1: lx, x2: lx, y1: y + 3, y2: y + rowH - 3, class: "limit" }));
    });
  }

  plotted.forEach((p, i) => {
    const y = m.t + i * rowH + rowH / 2;
    svg.append(sv("text", { x: m.l - 10, y: y + 4, "text-anchor": "end", class: "t-strong" }, p.r.ticker));
    const clipped = x.max != null && p.x.value > x.max;
    svg.append(sv("circle", { cx: Math.min(Math.max(x(p.x.value), x0), x1), cy: y, r: 5, class: "dot" }));
    if (clipped) {
      svg.append(sv("text", { x: x1 - 10, y: y + 4, "text-anchor": "end", class: "t-strong" }, `${fmtRule(id, p.x.value)} →`));
    }
    const hit = sv("rect", { x: 0, y: y - rowH / 2, width: W, height: rowH, class: "hit", tabindex: 0,
      "aria-label": `${p.r.ticker}: ${fmtRule(id, p.x.value)}, ${STATUS[p.x.status].word}` });
    hit.addEventListener("click", () => openDetail(p.r));
    hit.addEventListener("keydown", (e) => { if (e.key === "Enter") openDetail(p.r); });
    tip(hit, () => ({ value: fmtRule(id, p.x.value),
      label: `${p.r.ticker}, ${STATUS[p.x.status].word.toLowerCase()} (${limitPhrase(id, p.x.limit)})`, note: p.x.note }));
    svg.append(hit);
  });
  box.replaceChildren(svg);

  $("#lens-foot").textContent = skipped.length
    ? `Not in the chart: ${skipped.map((p) => `${p.r.ticker} (${p.x.note || STATUS[p.x.status].word.toLowerCase()})`).join("; ")}.`
    : "";
}

// ---------- detail dialog ----------

let explainSeq = 0;

function detailBody(row) {
  const section = (title, list) => [
    el("h3", { class: "minor-h" }, title),
    el("table", { class: "data-table" },
      el("thead", {}, el("tr", {}, el("th", {}, "Test"), el("th", {}, "Graham’s limit"), el("th", { class: "num" }, "Value"), el("th", {}, "Result"))),
      el("tbody", {}, list.flatMap((x) => {
        const rule = RULES[x.rule_id];
        const id = `explain-${++explainSeq}`;
        const explainRow = el("tr", { class: "explain-row", id, hidden: "" },
          el("td", { colspan: 4 }, el("p", {}, rule?.explain ?? "No explanation for this test yet."),
            x.threshold ? el("p", { class: "note" }, `Graham’s limit: ${x.threshold}`) : null));
        const info = rule?.explain ? el("button", { type: "button", class: "info-btn", "aria-expanded": "false",
          "aria-controls": id, "aria-label": `What does the ${rule.short} test mean?`, title: "What does this test mean?",
          onclick: (e) => {
            const open = explainRow.hidden;
            explainRow.hidden = !open;
            e.currentTarget.setAttribute("aria-expanded", String(open));
          } }, "i") : null;
        return [el("tr", {},
          el("td", {}, el("div", { class: "test-name" }, rule?.short ?? x.rule_id, info), el("div", { class: "note" }, x.rule_id)),
          el("td", {}, el("div", {}, x.threshold || "—"), x.note ? el("div", { class: "note" }, x.note) : null),
          el("td", { class: "num" }, x.status === "N/A" ? "—" : fmtRule(x.rule_id, x.value)),
          el("td", {}, chip(x.status)),
        ), explainRow];
      }))),
  ];
  const body = [
    ...section("Chapter 14 tests", row.results.filter((x) => x.rule_id.startsWith("C14"))),
    ...section("Chapter 5 tests", row.results.filter((x) => x.rule_id.startsWith("C5"))),
    ...section("For information only", row.info),
  ];
  if (row.stability_index != null) {
    body.push(el("p", { class: "detail-sub" }, `Earnings stability index: ${row.stability_index.toFixed(2)}.`));
  }
  if (row.notes.length) {
    body.push(el("h3", { class: "minor-h" }, "Notes about the data"), el("ul", { class: "notes" }, row.notes.map((n) => el("li", {}, n))));
  }
  return body;
}

function detailSub(row) {
  return [`${SECTORS[row.sector] ?? row.sector}. Chapter 14 result: `, chip(row.overall), ". Chapter 5 result: ", chip(row.ch5_overall), "."];
}

function openDetail(row) {
  const dlg = $("#detail");
  $("#detail-h").textContent = `${row.ticker}, ${titleCase(row.name)}`;
  $("#detail-sub").replaceChildren(...detailSub(row));
  $("#detail-body").replaceChildren(...detailBody(row));
  hideTip();
  dlg.showModal();
}

// ---------- one stock ----------

function passCount(row, prefix) {
  const res = row.results.filter((x) => x.rule_id.startsWith(prefix) && x.status !== "N/A");
  return `${res.filter((x) => x.status === "PASS").length} of ${res.length}`;
}

function renderCheck() {
  const row = state.jobs.check?.data;
  const box = $("#check-result");
  if (!row) { box.replaceChildren(); return; }
  if (row.notes.includes("ticker not found in EDGAR")) {
    box.replaceChildren(el("p", { class: "lede" }, `The page cannot find ${row.ticker} in SEC EDGAR. Check the ticker symbol. Use a dot or a dash for share classes, for example BRK-B.`));
    return;
  }
  box.replaceChildren(
    el("h3", { class: "check-h" }, el("span", { class: "tkr" }, row.ticker), ` ${titleCase(row.name)}`),
    el("p", { class: "detail-sub" }, ...detailSub(row)),
    el("p", { class: "how" }, `Chapter 14: ${passCount(row, "C14")} tests passed. Chapter 5: ${passCount(row, "C5")} tests passed. `
      + "The rank in industry test (C5-2b) compares the stock with the stocks in your list that are in the same industry."),
    ...detailBody(row),
    ...renderManagement(row),
  );
}

// ---------- plan ----------

function renderPlan() {
  const d = state.jobs.plan?.data;
  if (!d) return;
  const cfg = state.config;
  const first = d.schedule[0];
  const bondPct = 1 - d.stock_pct;
  let lede = `Keep ${pct(d.stock_pct, 0)} of your ${usd0.format(d.size)} in stocks. Keep ${pct(bondPct, 0)} in bonds.`;
  if (first?.status === "deferred") lede += " Do not start the monthly payments until the market is no longer high.";
  else if (first?.status === "suspended") lede += " The monthly payments stop while the market is high.";
  else lede += ` Invest ${usd0.format(first?.amount ?? cfg.dca.amount)} each month with the same split.`;
  $("#plan-lede").textContent = lede;

  $("#alloc-legend").replaceChildren(
    el("span", { class: "legend-item" }, el("span", { class: "swatch swatch-1" }), "Stocks"),
    el("span", { class: "legend-item" }, el("span", { class: "swatch swatch-2" }), "Bonds"));
  drawAllocation(d);

  const kpi = (label, value, note) => el("div", {}, el("dt", {}, label), el("dd", {}, value, el("span", { class: "kpi-note" }, note)));
  $("#plan-kpis").replaceChildren(
    kpi("Portfolio", usd0.format(d.size), `${usd0.format(d.stock_dollars)} stocks, ${usd0.format(d.bond_dollars)} bonds`),
    kpi("For each stock", usd0.format(d.per_holding), `Divided across ${cfg.portfolio.target_issues} stocks (P-1)`),
    kpi("Next rebalance", dateLong.format(isoDate(d.next_rebalance)), "Rebalance every six months (A-3)"),
  );
  drawDca(d.schedule);
}

function drawAllocation(d) {
  const box = $("#alloc-chart");
  const a = state.config.allocation;
  const W = widthOf(box), H = 82;
  const x = linear(0, 1, 0, W);
  const y = 4, h = 30, gap = 2;
  const svg = svgRoot(W, H, `${pct(d.stock_pct, 0)} stocks, ${pct(1 - d.stock_pct, 0)} bonds`);
  const sx = x(d.stock_pct);
  const segs = [
    { x0: 0, x1: sx - gap / 2, cls: "bar-1", label: `Stocks ${pct(d.stock_pct, 0)}`, v: d.stock_dollars },
    { x0: sx + gap / 2, x1: W, cls: "bar-2", label: `Bonds ${pct(1 - d.stock_pct, 0)}`, v: d.bond_dollars },
  ];
  for (const s of segs) {
    if (s.x1 - s.x0 <= 0) continue;
    const r = sv("rect", { x: s.x0, y, width: s.x1 - s.x0, height: h, rx: 4, class: s.cls, tabindex: 0 });
    tip(r, () => ({ value: usd0.format(s.v), label: s.label }));
    svg.append(r);
    const text = `${s.label}, ${usd0.format(s.v)}`;
    if (s.x1 - s.x0 > text.length * 7.6 + 20) {
      svg.append(sv("text", { x: s.x0 + 10, y: y + h / 2 + 4.5, class: "t-inside", "pointer-events": "none" }, text));
    }
  }
  // Graham's permitted range for stocks (A-1)
  const by = y + h + 16, lx0 = x(a.min_stock), lx1 = x(a.max_stock);
  svg.append(sv("line", { x1: lx0, x2: lx1, y1: by, y2: by, class: "limit" }));
  svg.append(sv("line", { x1: lx0, x2: lx0, y1: by - 5, y2: by + 5, class: "limit" }));
  svg.append(sv("line", { x1: lx1, x2: lx1, y1: by - 5, y2: by + 5, class: "limit" }));
  svg.append(sv("text", { x: (lx0 + lx1) / 2, y: by + 22, "text-anchor": "middle" },
    `Graham’s limits for stocks: ${pct(a.min_stock, 0)} to ${pct(a.max_stock, 0)} (A-1)`));
  box.replaceChildren(svg);
}

function drawDca(schedule) {
  const box = $("#dca-chart");
  if (!schedule.length) { box.replaceChildren(); return; }
  const first = schedule[0];
  const years = [...new Set(schedule.map((r) => r.date.slice(0, 4)))];
  const counts = schedule.reduce((acc, r) => ({ ...acc, [r.status]: (acc[r.status] ?? 0) + 1 }), {});
  const total = schedule.reduce((s, r) => s + r.amount, 0);
  const yrs = Math.round(schedule.length / 12);
  let sub = `The plan has ${schedule.length} monthly payments of ${usd0.format(first.amount)} for ${yrs} years. `
    + `Each month, ${usd0.format(first.stock_amount)} goes to stocks and ${usd0.format(first.bond_amount)} goes to bonds. `
    + `The total is ${usd0.format(total)}.`;
  if (counts.deferred === schedule.length) sub += " All payments are on hold. Graham tells you not to start a new plan while the market is high (DCA-5, p. 75).";
  else if (counts.suspended) sub += ` ${counts.suspended} payments stop while the market is high (DCA-4, p. 75).`;
  $("#dca-sub").textContent = sub;

  const legendDefs = { scheduled: ["swatch swatch-1", "Planned"], deferred: ["swatch swatch-deferred", "On hold"],
    suspended: ["swatch swatch-suspended", "Paused"] };
  $("#dca-legend").replaceChildren(...Object.keys(counts).map((k) =>
    el("span", { class: "legend-item" }, el("span", { class: legendDefs[k]?.[0] ?? "swatch" }), legendDefs[k]?.[1] ?? k)));

  const W = widthOf(box);
  const m = { l: 44, t: 20 };
  const cell = Math.max(10, Math.min(22, Math.floor((Math.min(W, 560) - m.l) / 12) - 3));
  const step = cell + 3;
  const H = m.t + years.length * step + 4;
  const svg = svgRoot(W, H, `Calendar of monthly payments, ${years[0]} to ${years[years.length - 1]}`);
  "JFMAMJJASOND".split("").forEach((c, i) => {
    svg.append(sv("text", { x: m.l + i * step + cell / 2, y: 12, "text-anchor": "middle", class: "t-muted" }, c));
  });
  years.forEach((yr, j) => {
    const showLabel = j === 0 || j === years.length - 1 || Number(yr) % 5 === 0;
    if (showLabel) svg.append(sv("text", { x: m.l - 8, y: m.t + j * step + cell - 2, "text-anchor": "end", class: "tick t-muted" }, yr));
  });
  for (const r of schedule) {
    const dt = isoDate(r.date);
    const j = years.indexOf(r.date.slice(0, 4)), i = dt.getUTCMonth();
    const c = sv("rect", { x: m.l + i * step, y: m.t + j * step, width: cell, height: cell, rx: 3, class: `cell-${r.status}` });
    tip(c, () => ({ value: usd0.format(r.amount), label: `${dateShort.format(dt)}: ${legendDefs[r.status]?.[1] ?? r.status}`,
      note: `${usd0.format(r.stock_amount)} stocks, ${usd0.format(r.bond_amount)} bonds` }));
    svg.append(c);
  }
  box.replaceChildren(svg);

  $("#dca-table").replaceChildren(
    el("thead", {}, el("tr", {}, ["Month", "Amount", "Stocks", "Bonds", "Status"].map((h) => el("th", {}, h)))),
    el("tbody", {}, schedule.slice(0, 12).map((r) => el("tr", {},
      el("td", {}, dateShort.format(isoDate(r.date))), el("td", {}, usd0.format(r.amount)),
      el("td", {}, usd0.format(r.stock_amount)), el("td", {}, usd0.format(r.bond_amount)),
      el("td", {}, legendDefs[r.status]?.[1] ?? r.status)))));
}

// ---------- jobs: run, poll, status ----------

const RUN_LABEL = { market: "Update market data", screen: "Update stock tests", plan: "Update plan", check: "Test this stock" };
const JOB_NOUN = { market: "market data", screen: "stock tests", plan: "plan", check: "stock test" };
const RUNNING_TEXT = {
  market: "The page reads the Shiller data and the Aaa bond yield. Please wait.",
  screen: "The page tests your stocks. The first test can take some minutes because it downloads the dividend histories. Later tests use saved data.",
  plan: "The page makes your plan. Please wait.",
  check: "The page tests the stock. The first test of a stock can take a minute because it downloads the dividend history.",
};

async function startJob(name, body) {
  const opts = { method: "POST", headers: RUN_HEADER };
  if (body) {
    opts.headers = { ...RUN_HEADER, "Content-Type": "application/json" };
    opts.body = JSON.stringify(body);
  }
  const res = await fetch(`/api/run/${name}`, opts);
  if (res.status === 400 && name === "check") throw new Error("Type a valid ticker symbol, for example KO or BRK-B.");
  if (res.status === 409 && name === "check") throw new Error("The page is still testing a stock. Wait for that test to finish.");
  if (!res.ok && res.status !== 409) throw new Error(`The page cannot start the update of the ${JOB_NOUN[name]} (HTTP ${res.status}).`);
  state.jobs[name] = { ...(state.jobs[name] ?? {}), status: "running" };
  renderStatus();
  schedulePoll();
}

async function poll() {
  state.pollTimer = null;
  let next;
  try {
    next = await (await fetch("/api/state")).json();
  } catch {
    for (const n of Object.keys(RUN_LABEL)) {
      const box = document.querySelector(`[data-status="${n}"]`);
      box.textContent = SERVER_DOWN;
      box.classList.add("is-error");
    }
    return;
  }
  const prev = state.jobs;
  state.jobs = next;
  for (const n of Object.keys(next)) {
    if (next[n].finished !== prev[n]?.finished && next[n].data) rerender(n);
  }
  renderStatus();
  if (Object.values(next).some((j) => j.status === "running")) schedulePoll();
}

function schedulePoll() {
  if (!state.pollTimer) state.pollTimer = setTimeout(poll, POLL_MS);
}

function rerender(name) {
  if (name === "market") renderMarket();
  if (name === "screen") renderScreen();
  if (name === "plan") { renderPlan(); renderMarket(); }
  if (name === "check") renderCheck();
}

function renderStatus() {
  for (const [n, label] of Object.entries(RUN_LABEL)) {
    const j = state.jobs[n] ?? {};
    const sec = document.querySelector(`[data-job="${n}"]`);
    const btn = document.querySelector(`[data-run="${n}"]`);
    const box = document.querySelector(`[data-status="${n}"]`);
    const running = j.status === "running";
    sec.classList.toggle("is-loading", running);
    btn.disabled = running;
    btn.textContent = running ? "Please wait" : label;
    box.classList.toggle("is-error", j.status === "error");
    if (running) box.textContent = n === "check" && j.arg ? `${j.arg}: ${RUNNING_TEXT[n]}` : RUNNING_TEXT[n];
    else if (j.status === "error") {
      box.textContent = `The last update of the ${JOB_NOUN[n]} stopped: ${j.error}. Check the keys in your .env file. `
        + `Check your network connection. Then select “${label}” again.`
        + (j.data ? " The values below are from the previous update." : "");
    } else if (j.finished) box.textContent = `Last update: ${timeFmt.format(new Date(j.finished * 1000))}.`;
    else box.textContent = "";
  }
}

// ---------- wiring ----------

function wire() {
  $("#check-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const ticker = $("#check-ticker").value.trim().toUpperCase();
    const box = document.querySelector('[data-status="check"]');
    if (!ticker) { box.textContent = "Type a ticker symbol first."; box.classList.add("is-error"); return; }
    startJob("check", { ticker }).catch((err) => { box.textContent = err.message; box.classList.add("is-error"); });
  });
  for (const btn of document.querySelectorAll("[data-run]")) {
    if (btn.dataset.run === "check") continue;
    btn.addEventListener("click", () => startJob(btn.dataset.run).catch((e) => {
      const box = document.querySelector(`[data-status="${btn.dataset.run}"]`);
      box.textContent = e.message;
      box.classList.add("is-error");
    }));
  }
  for (const r of document.querySelectorAll('input[name="chapter"]')) {
    r.addEventListener("change", () => { state.chapter = r.value; renderScreen(); });
  }
  $("#filter-sector").addEventListener("change", (e) => { state.sector = e.target.value; renderScreen(); });
  $("#filter-result").addEventListener("change", (e) => { state.result = e.target.value; renderScreen(); });
  $("#lens-rule").addEventListener("change", (e) => { state.lensRule = e.target.value; renderMatrix(); renderLens(); });
  $("#detail-close").addEventListener("click", () => $("#detail").close());
  $("#detail").addEventListener("click", (e) => { if (e.target === e.currentTarget) e.currentTarget.close(); });

  let raf = 0, lastW = window.innerWidth;
  window.addEventListener("resize", () => {
    if (window.innerWidth === lastW) return;
    lastW = window.innerWidth;
    cancelAnimationFrame(raf);
    raf = requestAnimationFrame(() => { renderMarket(); renderScreen(); renderPlan(); });
  });
  window.addEventListener("scroll", hideTip, { passive: true });
}

async function init() {
  wire();
  try {
    state.config = await (await fetch("/api/config")).json();
    for (const n of document.querySelectorAll("[data-near-miss]")) n.textContent = pct(state.config.near_miss_tolerance, 0);
    state.jobs = await (await fetch("/api/state")).json();
  } catch {
    $("#market-lede").textContent = SERVER_DOWN;
    return;
  }
  for (const n of Object.keys(state.jobs)) if (state.jobs[n].data) rerender(n);
  renderStatus();
  // First visit: build everything. Plan includes the market run, but market is quick and fills the hero first.
  for (const n of ["market", "plan", "screen"]) {
    const j = state.jobs[n];
    if (j.status === "idle" && !j.data) await startJob(n).catch(() => {});
  }
  if (Object.values(state.jobs).some((j) => j.status === "running")) schedulePoll();
}

init();
