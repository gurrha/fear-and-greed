/* Market Mood – Fear & Greed Index. No build step, no dependencies. */
"use strict";

const MARKETS = ["us", "nordic", "se"];
const BAND_KEYS = ["extreme_fear", "fear", "neutral", "greed", "extreme_greed"];
const BAND_EDGES = [0, 25, 45, 56, 76, 100];
const BAND_VARS = ["--xf", "--f", "--n", "--g", "--xg"];

const T = {
  en: {
    loading: "Loading…",
    tagline: "Fear & Greed Index",
    markets: { us: "USA", nordic: "Nordics", se: "Sweden" },
    rating: { extreme_fear: "Extreme fear", fear: "Fear", neutral: "Neutral", greed: "Greed", extreme_greed: "Extreme greed" },
    heroTitle: m => `${m} Fear & Greed Index`,
    heroSub: d => `How investors feel right now, from seven market indicators. Data as of ${d}.`,
    prev: { close: "Prev. close", week: "1 week ago", month: "1 month ago", year: "1 year ago" },
    demo: "Example data. These are not real market values. Real data appears after the first daily update.",
    outlookTitle: "Next three trading days",
    outlookLead: "Where the index is likely to be in three trading days, based on its own trend, the seven indicators and how they behaved in the past.",
    verdict: { up_continue: "Keeps rising", down_continue: "Keeps falling", up_reverse: "Turns up", down_reverse: "Turns down", hold: "Holds steady", up: "Moves up", down: "Moves down" },
    verdictSub: (exp, lo, hi) => `Expected around ${exp} (80% range ${lo}–${hi})`,
    probs: { continue: "Continues", hold: "Holds", reverse: "Turns" },
    probsAbs: { down: "Toward fear", flat: "Within ±3", up: "Toward greed" },
    confidence: { low: "Low confidence", medium: "Medium confidence", high: "High confidence" },
    driversTitle: "What pushes the forecast",
    drivers: { level: "Index level (extremes tend to revert)", level_sq: "Distance from neutral", d1: "Yesterday's move", d3: "Last 3 days' trend", d5: "Last week's trend", d10: "Last two weeks' trend", comp_d3: "Indicators' 3-day direction", dispersion: "Indicators disagree", ret5: "Market's 5-day return" },
    toFear: "toward fear", toGreed: "toward greed",
    trust: bt => bt ? `Tested on ${bt.n.toLocaleString("en")} past forecasts made without knowing the future: right ${pct(bt.accuracy)} of the time (last two years ${pct(bt.accuracy_recent)}). The best simple rule managed ${pct(Math.max(bt.baseline_flat, bt.baseline_persistence))}. Treat this as a probability, not a promise.` : "Not enough history to test the forecast yet.",
    rising: "Rising", falling: "Falling",
    timelineTitle: "History",
    timelineLead: "The index day by day. Shaded bands mark fear, neutral and greed.",
    ranges: { "1m": "1M", "3m": "3M", "1y": "1Y", "3y": "3Y", all: "All" },
    corrTitle: (b) => `Index vs ${b}`,
    corrLead: (b) => `Does sentiment follow the market? The index (solid) against ${b} (dashed, right scale) over the past year.`,
    corr60: "Last 60 days",
    corr1y: "Last year",
    corrAll: "All history",
    corrNote: "Correlation of daily moves (1 = always move together).",
    rollTitle: "Rolling 60-day correlation",
    analogTitle: "What happened next, before",
    analogLead: (b, h) => `How ${b} moved over the following ${h} trading days, depending on the index reading at the time. Today's band is in bold.`,
    analogRow: a => `${a.positive}% up, avg ${sign(a.mean)}%`,
    analogAll: "All days",
    compTitle: "The seven indicators",
    compLead: "Each indicator is scored 0–100 by comparing today with the past year. The index is their average.",
    unavailable: "Not available today. The index uses the other indicators.",
    weekChange: c => `${sign(c)} points this week`,
    method: "How it works",
    methodText: "Each indicator is turned into a score by measuring how far today's value is from its one-year average, in standard deviations. A normal curve maps that to 0–100. The index is the plain average of the available indicators. The three-day outlook is a regression model that is retrained every day and checked against its own history.",
    disclaimer: "Market Mood is for information only and is not investment advice. Independent project, not affiliated with CNN or any index provider. Market data: Yahoo Finance, FRED (ICE BofA spreads), Sveriges Riksbank.",
    updated: (d) => `Updated ${d}`,
    substitutions: "Adapted for this market",
    dataStatus: "Data status",
    allOk: "All seven indicators available.",
    offline: "Showing saved data — you're offline.",
    loadError: "Couldn't load market data. Check your connection and pull to refresh.",
  },
  sv: {
    loading: "Laddar…",
    tagline: "Rädsla & girighet",
    markets: { us: "USA", nordic: "Norden", se: "Sverige" },
    rating: { extreme_fear: "Extrem rädsla", fear: "Rädsla", neutral: "Neutral", greed: "Girighet", extreme_greed: "Extrem girighet" },
    heroTitle: m => `Rädsla & girighet – ${m}`,
    heroSub: d => `Hur investerarna känner sig just nu, mätt med sju marknadsindikatorer. Data per ${d}.`,
    prev: { close: "Förra dagen", week: "För 1 vecka", month: "För 1 månad", year: "För 1 år" },
    demo: "Exempeldata. Det här är inte riktiga marknadsvärden. Riktig data visas efter första dagliga uppdateringen.",
    outlookTitle: "Kommande tre handelsdagar",
    outlookLead: "Var indexet sannolikt ligger om tre handelsdagar, utifrån dess egen trend, de sju indikatorerna och hur de betett sig tidigare.",
    verdict: { up_continue: "Fortsätter upp", down_continue: "Fortsätter ner", up_reverse: "Vänder upp", down_reverse: "Vänder ner", hold: "Står still", up: "Går upp", down: "Går ner" },
    verdictSub: (exp, lo, hi) => `Väntat runt ${exp} (80 % intervall ${lo}–${hi})`,
    probs: { continue: "Fortsätter", hold: "Står still", reverse: "Vänder" },
    probsAbs: { down: "Mot rädsla", flat: "Inom ±3", up: "Mot girighet" },
    confidence: { low: "Låg säkerhet", medium: "Medelhög säkerhet", high: "Hög säkerhet" },
    driversTitle: "Det som driver prognosen",
    drivers: { level: "Indexnivå (extremer brukar vända)", level_sq: "Avstånd från neutralt", d1: "Gårdagens rörelse", d3: "Trenden senaste 3 dagarna", d5: "Senaste veckans trend", d10: "Senaste två veckornas trend", comp_d3: "Indikatorernas riktning, 3 dagar", dispersion: "Indikatorerna är oense", ret5: "Marknadens avkastning, 5 dagar" },
    toFear: "mot rädsla", toGreed: "mot girighet",
    trust: bt => bt ? `Testad på ${bt.n.toLocaleString("sv")} tidigare prognoser gjorda utan att känna till framtiden: rätt i ${pct(bt.accuracy)} av fallen (senaste två åren ${pct(bt.accuracy_recent)}). Den bästa enkla regeln klarade ${pct(Math.max(bt.baseline_flat, bt.baseline_persistence))}. Se det som en sannolikhet, inte ett löfte.` : "För lite historik för att testa prognosen ännu.",
    rising: "Stiger", falling: "Faller",
    timelineTitle: "Historik",
    timelineLead: "Indexet dag för dag. De skuggade fälten visar rädsla, neutralt och girighet.",
    ranges: { "1m": "1 mån", "3m": "3 mån", "1y": "1 år", "3y": "3 år", all: "Allt" },
    corrTitle: (b) => `Index mot ${b}`,
    corrLead: (b) => `Följer stämningen marknaden? Indexet (heldragen) mot ${b} (streckad, höger skala) senaste året.`,
    corr60: "Senaste 60 dagarna",
    corr1y: "Senaste året",
    corrAll: "Hela historiken",
    corrNote: "Korrelation mellan dagliga rörelser (1 = rör sig alltid tillsammans).",
    rollTitle: "Rullande 60-dagars korrelation",
    analogTitle: "Vad hände sedan, tidigare",
    analogLead: (b, h) => `Hur ${b} rörde sig de följande ${h} handelsdagarna, beroende på indexets nivå då. Dagens nivå är i fetstil.`,
    analogRow: a => `${a.positive} % upp, snitt ${sign(a.mean)} %`,
    analogAll: "Alla dagar",
    compTitle: "De sju indikatorerna",
    compLead: "Varje indikator får 0–100 genom att dagens värde jämförs med det senaste året. Indexet är deras snitt.",
    unavailable: "Inte tillgänglig i dag. Indexet använder de övriga indikatorerna.",
    weekChange: c => `${sign(c)} poäng denna vecka`,
    method: "Så fungerar det",
    methodText: "Varje indikator räknas om till en poäng genom att mäta hur långt dagens värde ligger från ettårssnittet, i standardavvikelser. En normalfördelning omvandlar det till 0–100. Indexet är ett rakt snitt av de tillgängliga indikatorerna. Tredagarsprognosen är en regressionsmodell som tränas om varje dag och kontrolleras mot sin egen historik.",
    disclaimer: "Market Mood är endast information och inte investeringsrådgivning. Fristående projekt utan koppling till CNN eller någon indexleverantör. Marknadsdata: Yahoo Finance, FRED (ICE BofA-spreadar), Sveriges Riksbank.",
    updated: (d) => `Uppdaterad ${d}`,
    substitutions: "Anpassat för den här marknaden",
    dataStatus: "Datastatus",
    allOk: "Alla sju indikatorer tillgängliga.",
    offline: "Visar sparad data – du är offline.",
    loadError: "Kunde inte ladda marknadsdata. Kontrollera anslutningen och ladda om.",
  },
};

/* Component texts, by market family */
const COMP = {
  en: {
    momentum: { t: "Market momentum", us: "The S&P 500 against its 125-day average. Far above the average means investors are confident; below it means they are cautious.", nordic: "The Nordic markets against their 125-day average. Far above it signals confidence, below it caution.", se: "OMX Stockholm against its 125-day average. Far above it signals confidence, below it caution." },
    strength: { t: "Stock price strength", all: "How many large stocks trade near their 52-week high versus near their 52-week low. More highs than lows points to greed." },
    breadth: { t: "Stock price breadth", all: "How many large stocks rose versus fell each day, smoothed over about a month. When most stocks rise, the buying is broad, a sign of greed." },
    options: { t: "Options: short vs long-term fear", tfx: "Currency risk appetite", us: "Near-term expected volatility (VIX) divided by three-month expected volatility. Above 1 means investors pay up for short-term protection, a sign of fear.", nordic: "The Swedish and Norwegian krona against the euro. Nordic currencies weaken when investors get nervous and strengthen when they take on risk. Used here because there is no free Nordic options data.", se: "The Swedish krona against the euro. The krona usually weakens when investors get nervous and strengthens when they take on risk. Used here because there is no free Swedish options data." },
    volatility: { t: "Market volatility", us: "The VIX volatility index against its 50-day average. Rising volatility signals fear.", other: "How much the market actually moved over the last 20 days against its 50-day average. There is no free Nordic VIX, so actual movement is used. Rising volatility signals fear." },
    safe_haven: { t: "Safe haven demand", us: "Stock returns minus US Treasury bond returns over 20 days. Investors fleeing to bonds is a sign of fear.", other: "Stock returns minus the return on Swedish 10-year government bonds over 20 days. Investors fleeing to bonds is a sign of fear." },
    junk: { t: "Junk bond demand", etf: "High-yield bonds against investment-grade bonds over 20 days, using bond funds. When risky bonds do better, investors are relaxed about risk.", us: "The extra yield investors demand to hold US high-yield bonds instead of safer ones. A narrow spread means they are relaxed about risk.", other: "The extra yield on European high-yield bonds. A narrow spread means investors are relaxed about risk." },
  },
  sv: {
    momentum: { t: "Marknadsmomentum", us: "S&P 500 mot sitt 125-dagars snitt. Långt över snittet betyder att investerarna är trygga, under betyder att de är försiktiga.", nordic: "De nordiska börserna mot sitt 125-dagars snitt. Långt över signalerar trygghet, under signalerar försiktighet.", se: "Stockholmsbörsen (OMXSPI) mot sitt 125-dagars snitt. Långt över signalerar trygghet, under signalerar försiktighet." },
    strength: { t: "Kursstyrka", all: "Hur många stora aktier som ligger nära sin 52-veckorshögsta jämfört med nära sin 52-veckorslägsta. Fler toppar än bottnar tyder på girighet." },
    breadth: { t: "Kursbredd", all: "Hur många stora aktier som steg jämfört med föll varje dag, utjämnat över ungefär en månad. När de flesta stiger är köpen breda, ett tecken på girighet." },
    options: { t: "Optioner: kort mot lång oro", tfx: "Valutans riskaptit", us: "Förväntad volatilitet på kort sikt (VIX) delat med tremånadersvolatiliteten. Över 1 betyder att investerare betalar för skydd på kort sikt, ett tecken på rädsla.", nordic: "Svenska och norska kronan mot euron. Nordiska valutor försvagas när investerare blir nervösa och stärks när de tar risk. Används eftersom det inte finns fri nordisk optionsdata.", se: "Svenska kronan mot euron. Kronan brukar försvagas när investerare blir nervösa och stärkas när de tar risk. Används eftersom det inte finns fri svensk optionsdata." },
    volatility: { t: "Marknadsvolatilitet", us: "Volatilitetsindexet VIX mot sitt 50-dagars snitt. Stigande volatilitet signalerar rädsla.", other: "Hur mycket marknaden faktiskt rört sig senaste 20 dagarna mot sitt 50-dagars snitt. Det finns ingen fri nordisk VIX, så verklig rörelse används. Stigande volatilitet signalerar rädsla." },
    safe_haven: { t: "Efterfrågan på säkra hamnar", us: "Aktieavkastning minus avkastning på amerikanska statsobligationer, 20 dagar. När investerare flyr till obligationer är det ett tecken på rädsla.", other: "Aktieavkastning minus avkastning på svenska tioåriga statsobligationer, 20 dagar. När investerare flyr till obligationer är det ett tecken på rädsla." },
    junk: { t: "Efterfrågan på skräpobligationer", etf: "Högavkastande obligationer mot obligationer med hög kreditvärdighet, 20 dagar, mätt med obligationsfonder. När de riskfyllda går bättre är investerarna avslappnade inför risk.", us: "Den extra ränta investerare kräver för amerikanska högavkastande obligationer jämfört med säkrare. Smal spread betyder att de är avslappnade inför risk.", other: "Den extra räntan på europeiska högavkastande obligationer. Smal spread betyder att investerarna är avslappnade inför risk." },
  },
};

const LBL = { sv: { "125d MA": "125 dagars snitt", "50d MA": "50 dagars snitt", "net % near 52w high": "Netto % nära 52v-högsta",
  "net advancing (19d EMA)": "Netto stigande aktier (19 d)", "realised vol 20d": "Verklig volatilitet 20 d", "stocks minus bonds, 20d %": "Aktier minus obligationer, 20 d %",
  "US high yield spread (%)": "Spread, amerikanska högränteobl. (%)", "Euro high yield spread (%)": "Spread, europeiska högränteobl. (%)", "HYG minus IEF, 20d %": "HYG minus IEF, 20 d %", "Nordic composite": "Nordiskt sammanvägt index" },
  en: { "125d MA": "125-day average", "50d MA": "50-day average", "net % near 52w high": "Net % near 52-week high", "net advancing (19d EMA)": "Net advancing stocks (19 days)",
  "realised vol 20d": "Actual volatility, 20 days", "stocks minus bonds, 20d %": "Stocks minus bonds, 20 days %", "Nordic composite": "Nordic composite index" } };
const lbl = x => (LBL[state.lang] && LBL[state.lang][x]) || (state.lang === "sv" ? x.replace(", 20d %", ", 20 d %") : x.replace(", 20d %", ", 20 days %"));

/* ---------- state ---------- */
const store = {
  get(k, d) { try { return localStorage.getItem(k) ?? d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch {} },
};
const params = new URLSearchParams(location.search);
const state = {
  lang: params.get("lang") || store.get("mm.lang", (navigator.language || "en").toLowerCase().startsWith("sv") ? "sv" : "en"),
  theme: store.get("mm.theme", "auto"),
  market: params.get("m") || store.get("mm.market", "us"),
  range: store.get("mm.range", "1y"),
  data: {}, summary: null,
};
if (!MARKETS.includes(state.market)) state.market = "us";

/* ---------- helpers ---------- */
const $ = s => document.querySelector(s);
const el = (tag, attrs = {}, html = "") => { const e = document.createElement(tag); for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v); if (html) e.innerHTML = html; return e; };
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const t = () => T[state.lang];
const fmt = (v, nd = 0) => v == null ? "–" : Number(v).toLocaleString(state.lang === "sv" ? "sv-SE" : "en-US", { minimumFractionDigits: nd, maximumFractionDigits: nd });
function pct(v) { return `${Math.round(v * 100)}${state.lang === "sv" ? " %" : "%"}`; }
function sign(v) { return v == null ? "–" : (v > 0 ? "+" : v < 0 ? "−" : "") + fmt(Math.abs(v), 1); }
const bandIndex = s => s < 25 ? 0 : s < 45 ? 1 : s < 56 ? 2 : s < 76 ? 3 : 4;
const bandColor = s => css(BAND_VARS[bandIndex(s)]);
const ratingOf = s => BAND_KEYS[bandIndex(s)];
const dateFmt = iso => new Date(iso + "T12:00:00").toLocaleDateString(state.lang === "sv" ? "sv-SE" : "en-US", { day: "numeric", month: "short", year: "numeric" });
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const onColor = () => document.documentElement.dataset.theme === "dark" ? "#0d1620" : "#fff";

/* ---------- theme & language ---------- */
function applyTheme() {
  const dark = state.theme === "dark" || (state.theme === "auto" && matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  const icon = {
    auto: '<path d="M12 3a9 9 0 1 0 0 18z" fill="currentColor"/><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2"/>',
    light: '<circle cx="12" cy="12" r="4.5" fill="currentColor"/><g stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"/></g>',
    dark: '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z" fill="currentColor"/>' }[state.theme];
  $("#theme").innerHTML = `<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" style="display:block">${icon}</svg>`;
  $("#theme").setAttribute("aria-label", state.lang === "sv" ? `Tema: ${ { auto: "automatiskt", light: "ljust", dark: "mörkt" }[state.theme]}` : `Theme: ${state.theme}`);
}
matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change", () => { if (state.theme === "auto") { applyTheme(); render(); } });
$("#theme").onclick = () => { state.theme = { auto: "light", light: "dark", dark: "auto" }[state.theme]; store.set("mm.theme", state.theme); applyTheme(); render(); };
$("#lang").onclick = () => { state.lang = state.lang === "en" ? "sv" : "en"; store.set("mm.lang", state.lang); render(); };

/* ---------- data ---------- */
async function getJSON(url) {
  const r = await fetch(url, { cache: "no-cache" });
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  return r.json();
}
async function load() {
  try { state.summary = await getJSON("data/summary.json"); } catch (e) { state.summary = null; }
  await ensureMarket(state.market);
  render();
  MARKETS.filter(m => m !== state.market).forEach(m => ensureMarket(m).catch(() => {}));
}
async function ensureMarket(m) {
  if (state.data[m]) return state.data[m];
  state.data[m] = await getJSON(`data/${m}.json`);
  return state.data[m];
}

/* ---------- SVG helpers ---------- */
const NS = "http://www.w3.org/2000/svg";
function svg(w, h, cls = "") { const s = document.createElementNS(NS, "svg"); s.setAttribute("viewBox", `0 0 ${w} ${h}`); if (cls) s.setAttribute("class", cls); return s; }
function add(parent, tag, attrs = {}, text) { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v); if (text != null) e.textContent = text; parent.appendChild(e); return e; }
const polar = (cx, cy, r, deg) => [cx + r * Math.cos(deg * Math.PI / 180), cy - r * Math.sin(deg * Math.PI / 180)];
function arcPath(cx, cy, r, a0, a1) {
  const [x0, y0] = polar(cx, cy, r, a0), [x1, y1] = polar(cx, cy, r, a1);
  return `M${x0},${y0} A${r},${r} 0 0 1 ${x1},${y1}`;
}

/* ---------- dial ---------- */
function dial(score, rating) {
  const W = 400, H = 240, cx = 200, cy = 200, R = 158, SW = 34;
  const s = svg(W, H, "dial");
  s.setAttribute("role", "img");
  s.setAttribute("aria-label", `${fmt(score)} – ${t().rating[rating]}`);
  const toDeg = v => 180 - v * 1.8;
  BAND_KEYS.forEach((k, i) => {
    const a0 = toDeg(BAND_EDGES[i]) - (i ? 0.8 : 0), a1 = toDeg(BAND_EDGES[i + 1]) + (i < 4 ? 0.8 : 0);
    add(s, "path", { d: arcPath(cx, cy, R, a0, a1), stroke: css(BAND_VARS[i]), "stroke-width": SW, fill: "none", opacity: i === bandIndex(score) ? 1 : 0.42 });
  });
  for (let v = 0; v <= 100; v += 25) {
    const [x0, y0] = polar(cx, cy, R - SW / 2 - 4, toDeg(v)), [x1, y1] = polar(cx, cy, R - SW / 2 - 11, toDeg(v));
    add(s, "line", { x1: x0, y1: y0, x2: x1, y2: y1, stroke: css("--ink-3"), "stroke-width": 1.5 });
    const [tx, ty] = polar(cx, cy, R - SW / 2 - 24, toDeg(v));
    add(s, "text", { x: tx, y: ty + 4, "text-anchor": "middle", class: "tick" }, v);
  }
  // pointer on the arc, so the number stays clear
  const ang = toDeg(score);
  const [ix, iy] = polar(cx, cy, R - SW / 2 - 8, ang), [ox, oy] = polar(cx, cy, R + SW / 2 + 8, ang);
  const g = add(s, "g");
  add(g, "line", { x1: ix, y1: iy, x2: ox, y2: oy, stroke: css("--surface"), "stroke-width": 11, "stroke-linecap": "round" });
  add(g, "line", { x1: ix, y1: iy, x2: ox, y2: oy, stroke: css("--needle"), "stroke-width": 5, "stroke-linecap": "round" });
  add(s, "text", { x: cx, y: cy - 22, "text-anchor": "middle", class: "score" }, fmt(score));
  add(s, "text", { x: cx, y: cy + 10, "text-anchor": "middle", class: "rate" }, t().rating[rating]);
  // end labels
  add(s, "text", { x: cx - R - SW / 2, y: cy + 26, "text-anchor": "start", class: "tick" }, t().rating.extreme_fear);
  add(s, "text", { x: cx + R + SW / 2, y: cy + 26, "text-anchor": "end", class: "tick" }, t().rating.extreme_greed);
  s.setAttribute("viewBox", `0 0 ${W} ${H + 10}`);
  if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
    g.style.transformOrigin = `${cx}px ${cy}px`; g.style.transformBox = "view-box";
    g.animate([{ transform: `rotate(${-(score * 1.8)}deg)` }, { transform: "rotate(0deg)" }], { duration: 900, easing: "cubic-bezier(.2,.8,.2,1)" });
  }
  return s;
}

/* ---------- line chart ---------- */
function lineChart({ series, height = 220, yMin, yMax, bands = false, refline = null, y2 = null, fmtY = v => fmt(v), fmtY2 = null, readoutFmt }) {
  const wrap = el("div", { class: "chart" });
  const W = chartWidth(), H = height, L = 36, Rr = y2 ? 44 : 10, Tp = 10, B = 24;
  const s = svg(W, H);
  wrap.appendChild(s);
  const all = series[0].points;
  if (!all.length) return wrap;
  const t0 = +new Date(all[0][0]), t1 = +new Date(all[all.length - 1][0]);
  const xs = d => L + (W - L - Rr) * ((+new Date(d) - t0) / Math.max(1, t1 - t0));
  const lo = yMin ?? Math.min(...series.flatMap(sr => sr.axis === 2 ? [] : sr.points.map(p => p[1])).filter(v => v != null));
  const hi = yMax ?? Math.max(...series.flatMap(sr => sr.axis === 2 ? [] : sr.points.map(p => p[1])).filter(v => v != null));
  const pad = (yMin == null) ? (hi - lo) * 0.08 || 1 : 0;
  const y0 = lo - pad, y1 = hi + pad;
  const ys = v => Tp + (H - Tp - B) * (1 - (v - y0) / (y1 - y0));
  let ys2 = null;
  if (y2) {
    const v2 = y2.points.map(p => p[1]).filter(v => v != null);
    const a = Math.min(...v2), b = Math.max(...v2), p2 = (b - a) * 0.08 || 1;
    ys2 = v => Tp + (H - Tp - B) * (1 - (v - (a - p2)) / ((b + p2) - (a - p2)));
    ys2.range = [a - p2, b + p2];
  }
  if (bands) {
    BAND_KEYS.forEach((k, i) => {
      const top = ys(BAND_EDGES[i + 1]), bot = ys(BAND_EDGES[i]);
      add(s, "rect", { x: L, y: top, width: W - L - Rr, height: bot - top, fill: css(BAND_VARS[i]), opacity: 0.11 });
    });
  }
  // grid
  const ticks = bands ? [0, 25, 50, 75, 100] : niceTicks(y0, y1, 4);
  ticks.forEach(v => {
    add(s, "line", { x1: L, x2: W - Rr, y1: ys(v), y2: ys(v), stroke: css("--grid"), "stroke-width": 1 });
    add(s, "text", { x: L - 6, y: ys(v) + 4, "text-anchor": "end", class: "axis" }, fmtY(v));
  });
  if (ys2) niceTicks(ys2.range[0], ys2.range[1], 4).forEach(v => {
    add(s, "text", { x: W - Rr + 6, y: ys2(v) + 4, "text-anchor": "start", class: "axis" }, (fmtY2 || fmtY)(v));
  });
  if (refline != null && refline > y0 && refline < y1) add(s, "line", { x1: L, x2: W - Rr, y1: ys(refline), y2: ys(refline), stroke: css("--ink-3"), "stroke-dasharray": "2 4", "stroke-width": 1.5 });
  // x labels
  const span = (t1 - t0) / 864e5;
  const xt = W < 420 ? 3 : 4;
  for (let i = 0; i <= xt; i++) {
    const tt = t0 + (t1 - t0) * i / xt;
    const d = new Date(tt);
    const lbl = span > 800 ? d.getFullYear() : d.toLocaleDateString(state.lang === "sv" ? "sv-SE" : "en-US", { month: "short", day: span < 120 ? "numeric" : undefined, year: span >= 120 && span <= 800 ? "2-digit" : undefined });
    add(s, "text", { x: L + (W - L - Rr) * i / xt, y: H - 6, "text-anchor": i === 0 ? "start" : i === xt ? "end" : "middle", class: "axis" }, lbl);
  }
  const all2 = y2 ? [...series, { ...y2, axis: 2 }] : series;
  all2.forEach(sr => {
    const f = sr.axis === 2 ? ys2 : ys;
    let d = "", pen = false;
    sr.points.forEach(([dt, v]) => { if (v == null) { pen = false; return; } d += (pen ? "L" : "M") + xs(dt).toFixed(1) + "," + f(v).toFixed(1); pen = true; });
    add(s, "path", { d, fill: "none", stroke: sr.color, "stroke-width": sr.width || 2.2, "stroke-dasharray": sr.dash || "", "stroke-linejoin": "round", "stroke-linecap": "round" });
  });
  // interactive readout
  const cursor = add(s, "line", { y1: Tp, y2: H - B, stroke: css("--ink-3"), "stroke-width": 1, opacity: 0 });
  const dot = add(s, "circle", { r: 4.5, fill: series[0].color, stroke: css("--surface"), "stroke-width": 2, opacity: 0 });
  const ro = el("div", { class: "readout", "aria-live": "polite" });
  wrap.appendChild(ro);
  const pts = series[0].points;
  const showLast = () => { const p = pts[pts.length - 1]; ro.innerHTML = readoutFmt ? readoutFmt(pts.length - 1) : `${dateFmt(p[0])}: <b>${fmtY(p[1])}</b>`; };
  showLast();
  const move = ev => {
    const r = s.getBoundingClientRect();
    const x = (ev.clientX - r.left) / r.width * W;
    const frac = Math.min(1, Math.max(0, (x - L) / (W - L - Rr)));
    const target = t0 + frac * (t1 - t0);
    let lo2 = 0, hi2 = pts.length - 1;
    while (hi2 - lo2 > 1) { const m = (lo2 + hi2) >> 1; (+new Date(pts[m][0]) < target ? lo2 = m : hi2 = m); }
    const i = Math.abs(+new Date(pts[lo2][0]) - target) < Math.abs(+new Date(pts[hi2][0]) - target) ? lo2 : hi2;
    const p = pts[i];
    if (p[1] == null) return;
    cursor.setAttribute("x1", xs(p[0])); cursor.setAttribute("x2", xs(p[0])); cursor.setAttribute("opacity", 1);
    dot.setAttribute("cx", xs(p[0])); dot.setAttribute("cy", ys(p[1])); dot.setAttribute("opacity", 1);
    ro.innerHTML = readoutFmt ? readoutFmt(i) : `${dateFmt(p[0])}: <b>${fmtY(p[1])}</b>`;
  };
  s.addEventListener("pointermove", move);
  s.addEventListener("pointerdown", move);
  s.addEventListener("pointerleave", () => { cursor.setAttribute("opacity", 0); dot.setAttribute("opacity", 0); showLast(); });
  return wrap;
}
function chartWidth() { const m = document.getElementById("main"); const w = (m && m.clientWidth) || 700; return Math.max(280, Math.round(w - (innerWidth >= 700 ? 60 : 36))); }
function niceTicks(a, b, n) {
  const span = b - a; if (!(span > 0)) return [a];
  const step0 = span / n, mag = Math.pow(10, Math.floor(Math.log10(step0)));
  const step = [1, 2, 2.5, 5, 10].map(m => m * mag).find(s => s >= step0);
  const out = []; for (let v = Math.ceil(a / step) * step; v <= b + 1e-9; v += step) out.push(+v.toFixed(10));
  return out;
}
function sliceRange(points, range) {
  if (range === "all" || !points.length) return points;
  const days = { "1m": 31, "3m": 92, "1y": 366, "3y": 1096 }[range];
  const end = +new Date(points[points.length - 1][0]);
  return points.filter(p => +new Date(p[0]) >= end - days * 864e5);
}

/* ---------- sections ---------- */
function renderMarkets() {
  const nav = $("#markets"); nav.innerHTML = "";
  MARKETS.forEach(m => {
    const sm = state.summary?.markets?.[m] || (state.data[m] && { score: state.data[m].score, rating: state.data[m].rating });
    const b = el("button", { class: "mk", "aria-pressed": String(m === state.market) });
    const score = sm?.score;
    b.innerHTML = `<span class="nm">${t().markets[m]}</span><span class="vl">${score == null ? "–" : fmt(score)}<small>${sm ? esc(t().rating[sm.rating]) : ""}</small></span><span class="bar"><i style="width:${score ?? 0}%;background:${score == null ? "transparent" : bandColor(score)}"></i></span>`;
    b.onclick = async () => { state.market = m; store.set("mm.market", m); history.replaceState(null, "", `?m=${m}`); try { await ensureMarket(m); } catch {} render(); window.scrollTo({ top: 0 }); };
    nav.appendChild(b);
  });
}

function renderHero(d, main) {
  const sec = el("section", { class: "hero" });
  sec.appendChild(el("h1", {}, esc(t().heroTitle(t().markets[d.market]))));
  sec.appendChild(el("p", { class: "sub" }, esc(t().heroSub(dateFmt(d.asof)))));
  sec.appendChild(dial(d.score, d.rating));
  const prev = el("div", { class: "prev" });
  for (const k of ["close", "week", "month", "year"]) {
    const v = d.previous[k];
    prev.appendChild(el("div", { style: v == null ? "" : `border-top-color:${bandColor(v)}` }, `<span>${t().prev[k]}</span><b>${fmt(v)}</b><em>${v == null ? "" : esc(t().rating[ratingOf(v)])}</em>`));
  }
  sec.appendChild(prev);
  main.appendChild(sec);
}

function arrowIcon(dir) {
  const s = svg(64, 64);
  const col = dir > 0 ? css("--g") : dir < 0 ? css("--f") : css("--n");
  add(s, "circle", { cx: 32, cy: 32, r: 30, fill: col, opacity: 0.16 });
  if (dir === 0) {
    add(s, "path", { d: "M16 32h32M40 24l8 8-8 8", stroke: col, "stroke-width": 5, fill: "none", "stroke-linecap": "round", "stroke-linejoin": "round" });
  } else {
    const d = dir > 0 ? "M18 42 30 30l6 6 12-14M38 22h10v10" : "M18 22l12 12 6-6 12 14M38 42h10V32";
    add(s, "path", { d, stroke: col, "stroke-width": 5, fill: "none", "stroke-linecap": "round", "stroke-linejoin": "round" });
  }
  return s;
}

function renderOutlook(d, main) {
  const f = d.forecast, L = t();
  const sec = el("section", { class: "card" });
  sec.appendChild(el("h2", {}, L.outlookTitle));
  sec.appendChild(el("p", { class: "lead" }, L.outlookLead));
  let dir = 0, key = "hold";
  if (f.call !== "hold") {
    if (f.trend === 0) { dir = f.probs_abs.up >= f.probs_abs.down ? 1 : -1; key = dir > 0 ? "up" : "down"; }
    else { dir = (f.call === "continue" ? f.trend : -f.trend); key = `${dir > 0 ? "up" : "down"}_${f.call}`; }
  }
  const v = el("div", { class: "verdict" });
  v.appendChild(arrowIcon(dir));
  v.appendChild(el("div", {}, `<div class="big">${esc(L.verdict[key])}</div><div class="small">${esc(L.verdictSub(fmt(f.expected), fmt(f.range80[0]), fmt(f.range80[1])))}. ${esc(L.confidence[f.confidence])}.</div>`));
  sec.appendChild(v);

  // absolute probability bar: fear | flat | greed
  const pa = f.probs_abs;
  const bar = el("div", { class: "probs", role: "img", "aria-label": `${L.probsAbs.down} ${pct(pa.down)}, ${L.probsAbs.flat} ${pct(pa.flat)}, ${L.probsAbs.up} ${pct(pa.up)}` });
  [["down", css("--f")], ["flat", css("--surface-2")], ["up", css("--g")]].forEach(([k, c]) => {
    bar.appendChild(el("div", { style: `width:${pa[k] * 100}%;background:${c};color:${k === "flat" ? css("--ink") : onColor()}` }, pa[k] > 0.12 ? pct(pa[k]) : ""));
  });
  sec.appendChild(bar);
  sec.appendChild(el("div", { class: "legend3" }, `<span>${L.probsAbs.down}</span><span>${L.probsAbs.flat}</span><span>${L.probsAbs.up}</span>`));

  // drivers
  sec.appendChild(el("h3", {}, L.driversTitle));
  const ul = el("ul", { class: "drivers" });
  const entries = Object.entries(f.drivers).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1])).slice(0, 4);
  const maxAbs = Math.max(1, ...entries.map(e => Math.abs(e[1])));
  entries.forEach(([k, val]) => {
    const w = Math.abs(val) / maxAbs * 50;
    const c = val >= 0 ? css("--g") : css("--f");
    const li = el("li", {}, `<span>${esc(L.drivers[k] || k)} <span style="color:var(--ink-3)">${sign(val)} ${val >= 0 ? L.toGreed : L.toFear}</span></span><span class="dbar"><i style="${val >= 0 ? `left:50%;width:${w}%` : `right:50%;width:${w}%`};background:${c}"></i></span>`);
    ul.appendChild(li);
  });
  sec.appendChild(ul);

  // indicator directions
  const tr = Object.entries(d.component_trend_3d || {}).filter(([, v]) => v != null && Math.abs(v) >= 2);
  const up = tr.filter(([, v]) => v > 0).map(([k]) => compText(k, d.market).title);
  const dn = tr.filter(([, v]) => v < 0).map(([k]) => compText(k, d.market).title);
  const chips = el("div", { class: "chips" });
  if (up.length) chips.appendChild(el("span", { class: "chip" }, `<b>${L.rising}:</b> ${esc(up.join(", "))}`));
  if (dn.length) chips.appendChild(el("span", { class: "chip" }, `<b>${L.falling}:</b> ${esc(dn.join(", "))}`));
  if (up.length || dn.length) sec.appendChild(chips);
  sec.appendChild(el("div", { class: "trust" }, esc(L.trust(f.backtest))));
  main.appendChild(sec);
}

function renderTimeline(d, main) {
  const L = t();
  const sec = el("section", { class: "card" });
  sec.appendChild(el("h2", {}, L.timelineTitle));
  sec.appendChild(el("p", { class: "lead" }, L.timelineLead));
  const rr = el("div", { class: "ranges", role: "group" });
  const holder = el("div");
  const draw = () => {
    holder.innerHTML = "";
    const pts = sliceRange(d.history, state.range);
    holder.appendChild(lineChart({
      series: [{ points: pts, color: css("--ink"), width: 2.4 }], yMin: 0, yMax: 100, bands: true, height: 240,
      readoutFmt: i => `${dateFmt(pts[i][0])}: <b>${fmt(pts[i][1])}</b> ${esc(L.rating[ratingOf(pts[i][1])])}`,
    }));
    [...rr.children].forEach(b => b.setAttribute("aria-pressed", String(b.dataset.r === state.range)));
  };
  Object.entries(L.ranges).forEach(([k, lbl]) => {
    const b = el("button", { "data-r": k }, lbl);
    b.onclick = () => { state.range = k; store.set("mm.range", k); draw(); };
    rr.appendChild(b);
  });
  sec.appendChild(rr); sec.appendChild(holder); draw();

  // correlation vs benchmark
  const bname = lbl(d.benchmark.name);
  sec.appendChild(el("h3", {}, esc(L.corrTitle(bname))));
  sec.appendChild(el("p", { class: "lead" }, esc(L.corrLead(bname))));
  const c = d.correlation;
  sec.appendChild(el("div", { class: "corrstats" },
    `<div><b>${c.current60 == null ? "–" : fmt(c.current60, 2)}</b><span>${L.corr60}</span></div><div><b>${c.one_year == null ? "–" : fmt(c.one_year, 2)}</b><span>${L.corr1y}</span></div><div><b>${c.all_history == null ? "–" : fmt(c.all_history, 2)}</b><span>${L.corrAll}</span></div>`));
  sec.appendChild(el("p", { class: "fine", style: "margin:0 0 10px" }, esc(L.corrNote)));
  sec.appendChild(el("div", { class: "keyrow" }, `<span><i style="border-color:var(--ink)"></i>${state.lang === "sv" ? "Index" : "Index"}</span><span><i class="dash" style="border-color:var(--bench)"></i>${esc(bname)}</span>`));
  const hist = d.history.slice(-252);
  const bmap = new Map(d.benchmark.history);
  const bpts = hist.map(([dt]) => [dt, bmap.get(dt) ?? null]);
  sec.appendChild(lineChart({
    series: [{ points: hist, color: css("--ink"), width: 2 }], yMin: 0, yMax: 100, height: 170,
    y2: { points: bpts, color: css("--bench"), dash: "5 4", width: 2 }, fmtY2: v => fmt(v),
    readoutFmt: i => `${dateFmt(hist[i][0])}: <b>${fmt(hist[i][1])}</b> / ${esc(bname)} <b>${fmt(bpts[i][1], 0)}</b>`,
  }));
  if (c.rolling60?.length) {
    sec.appendChild(el("h3", {}, L.rollTitle));
    sec.appendChild(lineChart({ series: [{ points: c.rolling60, color: css("--g"), width: 2 }], yMin: -1, yMax: 1, refline: 0, height: 120, fmtY: v => fmt(v, 1),
      readoutFmt: i => `${dateFmt(c.rolling60[i][0])}: <b>${fmt(c.rolling60[i][1], 2)}</b>` }));
  }
  main.appendChild(sec);
}

function renderAnalogs(d, main) {
  const L = t(), a = d.analogs;
  if (!a) return;
  const sec = el("section", { class: "card" });
  sec.appendChild(el("h2", {}, L.analogTitle));
  sec.appendChild(el("p", { class: "lead" }, esc(L.analogLead(lbl(d.benchmark.name), a.horizon_days))));
  const box = el("div", { class: "analog" });
  [...BAND_KEYS, "all"].forEach((k, i) => {
    const r = a[k]; if (!r) return;
    const col = k === "all" ? css("--ink-3") : css(BAND_VARS[i]);
    const row = el("div", { class: "arow" + (k === d.rating ? " now" : "") },
      `<span>${esc(k === "all" ? L.analogAll : L.rating[k])}</span><span class="t" title="${esc(L.analogRow(r))}"><i style="width:${r.positive}%;background:${col}"></i></span><span class="v">${sign(r.mean)}${state.lang === "sv" ? " %" : "%"}</span>`);
    box.appendChild(row);
    row.appendChild(el("span", { style: "grid-column:2/4;font-size:13px;color:var(--ink-2);margin-top:-6px" }, esc(L.analogRow(r)) + ` (n=${fmt(r.n)})`));
  });
  sec.appendChild(box);
  main.appendChild(sec);
}

function compText(id, market, subs = []) {
  const c = COMP[state.lang][id];
  if (id === "junk" && subs.includes("junk->etf")) return { title: c.t, body: c.etf };
  const fam = market === "us" ? "us" : "other";
  const title = (id === "options" && market !== "us") ? c.tfx : c.t;
  const body = c[market] || c[fam] || c.all;
  return { title, body };
}

function renderComponents(d, main) {
  const L = t();
  const sec = el("section", { class: "card" });
  sec.appendChild(el("h2", {}, L.compTitle));
  sec.appendChild(el("p", { class: "lead" }, L.compLead));
  d.components.forEach(c => {
    const { title, body } = compText(c.id, d.market, d.quality.substitutions);
    const box = el("div", { class: "comp" });
    if (!c.available) {
      box.innerHTML = `<div class="comphead"><h3>${esc(title)}</h3></div><p>${esc(body)}</p><p class="meta">${L.unavailable}</p>`;
      sec.appendChild(box); return;
    }
    box.innerHTML = `<div class="comphead"><h3>${esc(title)}</h3><span class="pill" style="background:${bandColor(c.score)};color:${onColor()}">${esc(L.rating[c.rating])}</span></div>
      <p>${esc(body)}</p>
      <div class="scorebar"><span class="track"><b style="left:${c.score}%"></b></span><span><b style="color:var(--ink)">${fmt(c.score)}</b>/100${c.change_week != null ? `, ${esc(L.weekChange(c.change_week))}` : ""}</span></div>`;
    const nd = ["ratio"].includes(c.unit) ? 2 : (c.unit === "fx" ? 3 : 1);
    const keyrow = el("div", { class: "keyrow" }, `<span><i style="border-color:var(--ink)"></i>${esc(lbl(c.labels.main))}</span>${c.lines.ref ? `<span><i class="dash" style="border-color:var(--bench)"></i>${esc(lbl(c.labels.ref))}</span>` : ""}`);
    box.appendChild(keyrow);
    const series = [{ points: c.lines.main, color: css("--ink"), width: 2 }];
    if (c.lines.ref) series.push({ points: c.lines.ref, color: css("--bench"), width: 2, dash: "5 4" });
    const refMap = c.lines.ref ? new Map(c.lines.ref) : null;
    box.appendChild(lineChart({ series, height: 150, refline: c.refline ?? (["pct", "osc"].includes(c.unit) ? 0 : null), fmtY: v => fmt(v, nd > 1 && Math.abs(v) < 10 ? nd - 1 : 0),
      readoutFmt: i => { const p = c.lines.main[i]; const r = refMap?.get(p[0]); return `${dateFmt(p[0])}: <b>${fmt(p[1], nd)}</b>${r != null ? ` / ${esc(lbl(c.labels.ref))} ${fmt(r, nd)}` : ""}`; } }));
    sec.appendChild(box);
  });
  main.appendChild(sec);
}

function renderFooter(d) {
  const L = t();
  const q = d.quality;
  const subs = q.substitutions.length ? `<p>${L.substitutions}: ${esc(q.substitutions.map(s => s.split("->")[0]).map(k => COMP[state.lang][k]?.t || k).join(", "))}.</p>` : "";
  $("#footer").innerHTML = `
    <details><summary>${L.method}</summary><p class="fine">${esc(L.methodText)}</p>${subs}</details>
    <details><summary>${L.dataStatus}</summary><p class="fine">${q.components_available === 7 ? L.allOk : `${q.components_available}/7`}${d.benchmark.parts?.length ? ` ${esc(d.benchmark.name)}: ${esc(d.benchmark.parts.join(", "))}.` : ""}</p><p class="fine">${esc(L.updated(new Date(d.generated).toLocaleString(state.lang === "sv" ? "sv-SE" : "en-US")))}</p></details>
    <p>${esc(L.disclaimer)}</p>`;
}

function render() {
  const L = t();
  document.documentElement.lang = state.lang;
  $("#lang").textContent = state.lang === "en" ? "SV" : "EN";
  $("#lang").setAttribute("aria-label", state.lang === "en" ? "Byt till svenska" : "Switch to English");
  $("#appname").textContent = state.lang === "sv" ? "Marknadshumör" : "Market Mood";
  document.title = `${state.lang === "sv" ? "Marknadshumör" : "Market Mood"} – ${L.tagline}`;
  renderMarkets();
  const main = $("#main");
  const d = state.data[state.market];
  main.innerHTML = "";
  if (!d) { main.appendChild(el("div", { class: "loading" }, esc(L.loadError))); return; }
  if (d.demo) main.appendChild(el("div", { class: "demo", role: "note" }, esc(L.demo)));
  if (!navigator.onLine) main.appendChild(el("div", { class: "demo", role: "note" }, esc(L.offline)));
  renderHero(d, main);
  renderOutlook(d, main);
  renderTimeline(d, main);
  renderComponents(d, main);
  renderAnalogs(d, main);
  renderFooter(d);
}

let rz; addEventListener("resize", () => { clearTimeout(rz); rz = setTimeout(() => { if (state.data[state.market]) render(); }, 200); });
applyTheme();
$("#loading").textContent = t().loading;
load().catch(() => { render(); });
if ("serviceWorker" in navigator && location.protocol === "https:" && !params.has("nosw")) {
  navigator.serviceWorker.register("sw.js").catch(() => {});
}
