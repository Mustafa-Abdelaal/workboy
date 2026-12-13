// workboy dashboard page. The server sends raw files and JSON; this file renders them.
// Untrusted text (review files hold PR text other people wrote) only ever reaches the page as text nodes, or as
// Markdown rendered by marked with raw HTML escaped and then rebuilt node by node through an allowlist (sanitize).
// The decorations added after that (status pills, table column shapes, the table of contents) only split existing
// text nodes and wrap them in our own elements, built with createElement and textContent.
// Nothing here assigns innerHTML.
"use strict";

// The token reaches the page once, in the link `workboy dashboard` opens (the server writes it into the meta tag).
// It is kept in this tab's sessionStorage (scoped to this exact origin, port included, so a reload still works) and
// taken out of the address bar. It travels only as a header, and as ?token= on the EventSource URLs (no headers there).
// There is no cookie: browsers share cookies across every port of 127.0.0.1.
const TOKEN = (() => {
  let t = document.querySelector('meta[name="wb-token"]').content;
  if (t && t !== "{{TOKEN}}") { try { sessionStorage.setItem("wb-token", t); } catch {} }
  else { try { t = sessionStorage.getItem("wb-token") || ""; } catch { t = ""; } }
  if (location.search) history.replaceState(null, "", "/" + location.hash);
  return t;
})();
const REVIEW_RE = /^reviews\/([A-Za-z0-9][A-Za-z0-9._-]*)\/(REVIEW-\d{4}-\d{2}-\d{2}(?:-\d+)?\.md)$/;
const LABEL_RE = /^\W*([FT]\d+)\b/i;

const S = { mode: "files", file: null, files: [], open: new Set([""]), runs: [], run: null, tail: null, logSize: 0,
            feature: null, drafts: {}, rawView: false, filter: "", tocObs: null, loaded: null, edit: null, tl: null };

// ---------------------------------------------------------------- small helpers

function el(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") e.className = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v === true ? "" : v);
  }
  for (const c of kids.flat()) if (c !== null && c !== undefined && c !== false) e.append(c);   // strings become text nodes
  return e;
}

const SVGNS = "http://www.w3.org/2000/svg";
function icon(name, cls) {   // one of the symbols drawn in index.html
  const s = document.createElementNS(SVGNS, "svg");
  s.setAttribute("class", "ico" + (cls ? " " + cls : ""));
  s.setAttribute("aria-hidden", "true");
  const u = document.createElementNS(SVGNS, "use");
  u.setAttribute("href", "#i-" + name);
  s.append(u);
  return s;
}

function store(key, value) {   // localStorage holds only display preferences
  try { if (value === undefined) return localStorage.getItem(key); localStorage.setItem(key, value); } catch {}
  return null;
}

async function getJSON(url) {
  const r = await fetch(url, { credentials: "omit", headers: { "X-Workboy-Token": TOKEN } });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
}

async function getText(url) {
  const r = await fetch(url, { credentials: "omit", headers: { "X-Workboy-Token": TOKEN } });
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || r.statusText);
  return r.text();
}

async function getFile(path) {   // the text, and the sha256 the server saw: an edit is saved only over that version
  const r = await fetch("/api/file?" + q({ path }), { credentials: "omit", headers: { "X-Workboy-Token": TOKEN } });
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || r.statusText);
  return { text: await r.text(), hash: r.headers.get("X-File-Hash") };
}

async function post(url, body) {
  const r = await fetch(url, { method: "POST", credentials: "omit",
    headers: { "Content-Type": "application/json", "X-Workboy-Token": TOKEN }, body: JSON.stringify(body) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
}

function when(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  return isNaN(d) ? iso : d.toLocaleString();
}

function ago(ms) {   // "3 min ago"; ms is a time in milliseconds
  if (!ms || isNaN(ms)) return "";
  const s = Math.max(0, (Date.now() - ms) / 1000);
  if (s < 45) return "just now";
  if (s < 3600) return Math.round(s / 60) + " min ago";
  if (s < 86400) return Math.round(s / 3600) + " h ago";
  if (s < 86400 * 14) return Math.round(s / 86400) + " d ago";
  return new Date(ms).toLocaleDateString();
}

function q(params) { return new URLSearchParams(params).toString(); }

function decode(s) {   // null when the text is not valid percent-encoding (a bare "%" in a link)
  try { return decodeURIComponent(s); } catch { return null; }
}

// ---------------------------------------------------------------- theme

const THEMES = ["system", "light", "dark"];
function applyTheme(t) {
  if (!THEMES.includes(t)) t = "system";
  const root = document.documentElement;
  if (t === "system") delete root.dataset.theme; else root.dataset.theme = t;
  const b = document.getElementById("theme");
  b.replaceChildren(icon(t === "light" ? "sun" : t === "dark" ? "moon" : "auto"));
  b.title = t === "system" ? "theme: follows the system (click for light)" : `theme: ${t} (click to change)`;
  b.dataset.theme = t;
}
applyTheme(store("wb-theme"));
document.getElementById("theme").addEventListener("click", (ev) => {
  const t = THEMES[(THEMES.indexOf(ev.currentTarget.dataset.theme) + 1) % THEMES.length];
  store("wb-theme", t);
  applyTheme(t);
});

// ---------------------------------------------------------------- Markdown, rendered then sanitised

const md = new marked.Marked({ gfm: true });
md.use({ renderer: { html(token) { return escapeHtml(token.text ?? token.raw ?? ""); } } });   // raw HTML shows as text

function escapeHtml(s) {
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

const TAGS = new Set(["p", "br", "hr", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li", "blockquote", "pre", "code",
  "em", "strong", "del", "s", "a", "table", "thead", "tbody", "tr", "th", "td", "input", "img", "span", "sup", "sub"]);
const DROP = new Set(["script", "style", "iframe", "object", "embed", "template", "svg", "math", "form", "noscript"]);
const ATTRS = { a: ["href", "title"], img: ["src", "alt", "title"], th: ["align"], td: ["align"], ol: ["start"],
  input: ["type", "checked"], code: ["class"] };

function safeUrl(v) {
  if (/^\s*#/.test(v)) return true;
  try { return ["http:", "https:", "mailto:"].includes(new URL(v, location.href).protocol); } catch { return false; }
}

function cleanNode(n) {
  if (n.nodeType === Node.TEXT_NODE) return document.createTextNode(n.nodeValue);
  if (n.nodeType !== Node.ELEMENT_NODE) return null;
  const tag = n.tagName.toLowerCase();
  if (DROP.has(tag)) return null;
  const kids = [...n.childNodes].map(cleanNode).filter(Boolean);
  if (!TAGS.has(tag) || (tag === "input" && n.getAttribute("type") !== "checkbox")) {
    const f = document.createDocumentFragment();
    f.append(...kids);
    return f;
  }
  const e = document.createElement(tag);
  for (const a of ATTRS[tag] || []) {
    const v = n.getAttribute(a);
    if (v === null) continue;
    if ((a === "href" || a === "src") && !safeUrl(v)) continue;
    if (a === "class" && !/^language-[\w+-]+$/.test(v)) continue;
    if (a === "align" && !/^(left|right|center)$/.test(v)) continue;
    e.setAttribute(a, v);
  }
  if (tag === "input") e.disabled = true;
  if (tag === "a") e.setAttribute("rel", "noopener noreferrer");
  e.append(...kids);
  return e;
}

function sanitize(html) {
  const doc = new DOMParser().parseFromString(html, "text/html");   // an inert document: nothing runs or loads
  const f = document.createDocumentFragment();
  for (const n of doc.body.childNodes) {
    try { const c = cleanNode(n); if (c) f.append(c); }
    catch { f.append(document.createTextNode(n.textContent || "")); }   // one odd element never stops the page
  }
  return f;
}

function renderMarkdown(text, baseDir) {
  const box = el("div", { class: "md" });
  box.append(sanitize(md.parse(text)));
  for (const a of box.querySelectorAll("a[href]")) {
    try {
      const href = a.getAttribute("href");
      if (href.trim() === "#") {   // a class-name hover: the title holds the full name; clicking does nothing
        a.classList.add("cls");
        a.addEventListener("click", (ev) => ev.preventDefault());
        continue;
      }
      if (/^[a-z]+:/i.test(href) || href.startsWith("#") || href.startsWith("//")) { a.target = "_blank"; continue; }
      const target = joinPath(baseDir, href.split("#")[0]);   // a link to another file in data/ opens it here
      if (target === undefined) { inert(a); continue; }
      a.addEventListener("click", (ev) => { ev.preventDefault(); if (target) go("file", target); });
    } catch { inert(a); }
  }
  try { decorate(box); } catch { /* decoration is a nicety; the sanitised text is already in place */ }
  return box;
}

function inert(a) {   // a link that can't be followed becomes plain text
  const s = el("span", { class: "bad-link", title: "this link can't be opened" });
  s.append(...a.childNodes);
  a.replaceWith(s);
}

function joinPath(dir, rel) {   // undefined when rel is not valid percent-encoding
  const parts = rel.startsWith("/") ? [] : (dir ? dir.split("/") : []);
  const path = decode(rel);
  if (path === null) return undefined;
  for (const p of path.split("/")) {
    if (!p || p === ".") continue;
    if (p === "..") { if (!parts.length) return null; parts.pop(); } else parts.push(p);
  }
  return parts.join("/");
}

// ---------------------------------------------------------------- decoration of rendered Markdown
// Everything below works on the sanitised tree and only ever creates our own elements with text content.

// Known status words, lower case, and the colour family each gets. Longest first, so "not fixed" wins over "fixed".
const TONE = new Map([
  ["critical", "crit"], ["major", "red"], ["minor", "amber"], ["nit", "gray"],
  ["not fixed", "red"], ["partly fixed", "amber"], ["partially fixed", "amber"], ["fixed", "green"],
  ["disputed", "violet"], ["won't fix", "gray"], ["wont fix", "gray"],
  ["running", "blue"], ["in progress", "blue"], ["active", "blue"], ["open", "blue"],
  ["done", "green"], ["merged", "green"], ["passed", "green"], ["closed", "gray"],
  ["failed", "red"], ["blocked", "red"], ["incomplete", "red"],
  ["parked", "amber"], ["waiting", "amber"], ["paused", "amber"],
  ["approved", "green"], ["approve", "green"], ["rejected", "red"], ["reject", "red"],
  ["pending", "gray"], ["todo", "gray"], ["planned", "gray"], ["next", "violet"],
]);
const PHRASES = [...TONE.keys()].sort((a, b) => b.length - a.length);
const SEVERITY = new Set(["Critical", "Major", "Minor", "Nit"]);   // may lead a sentence: "Major The list…"
const EMOJI_RE = /(✅|✔️|❌|⚠️?|ℹ️?|🟢|🔴|🟡)/u;
const EMOJI_TONE = { "✅": "green", "✔️": "green", "❌": "red", "⚠": "amber", "⚠️": "amber", "ℹ": "blue", "ℹ️": "blue",
                     "🟢": "green", "🔴": "red", "🟡": "amber" };

function pill(text, tone, extra) { return el("span", { class: `pill t-${tone}${extra ? " " + extra : ""}` }, text); }

function firstText(node) {   // the first text node at the start of node, unless it sits in code or a link
  let n = node;
  while (n && n.nodeType === Node.ELEMENT_NODE) {
    if (/^(CODE|PRE|A|INPUT)$/.test(n.tagName) || n.classList.contains("pill")) return null;
    n = n.firstChild;
    while (n && n.nodeType === Node.TEXT_NODE && !n.nodeValue.trim() && n.nextSibling) n = n.nextSibling;
  }
  return n && n.nodeType === Node.TEXT_NODE ? n : null;
}

// Turns the leading words of one text node into pills: "T1 · not fixed · Major The list…" or "done 2026-12-10".
// heading: only a labelled heading (T1, F2, …) gets pills, so a plain "## Next steps" stays a heading.
// A status word counts only when it stands alone or is followed by a separator (· : — , ( or a date); a severity
// word in its usual capitals may also lead a sentence. Returns true when it changed anything.
function leadPills(node, heading) {
  const tn = firstText(node);
  if (!tn) return false;
  let rest = tn.nodeValue;
  const out = [];
  if (heading) {
    const id = rest.match(/^\s*([FT]\d+)\b/);
    if (!id) return false;
    out.push(rest.slice(0, id.index + id[0].length - id[1].length), el("span", { class: "tag" }, id[1]));
    rest = rest.slice(id.index + id[0].length);
    const sep = rest.match(/^\s*·\s*/);
    if (!sep) { tn.replaceWith(...out, rest); return true; }
    out.push(" ", el("span", { class: "sep" }, "·"), " ");
    rest = rest.slice(sep[0].length);
  }
  for (let i = 0; i < 6 && rest; i++) {
    const lead = rest.match(/^\s+/);
    if (lead) { out.push(lead[0]); rest = rest.slice(lead[0].length); }
    const em = rest.match(EMOJI_RE);
    if (em && em.index === 0) {
      out.push(el("span", { class: `emo t-${EMOJI_TONE[em[0]] || "gray"}` }, em[0]));
      rest = rest.slice(em[0].length);
      continue;
    }
    const low = rest.toLowerCase();
    const word = PHRASES.find((p) => low.startsWith(p));
    if (word) {
      const text = rest.slice(0, word.length), after = rest.slice(word.length);
      const ends = /^(\s*([·:—–|,(]|-\s|$)|\s+\d{4}-\d{2}-\d{2})/.test(after);
      const sevLead = SEVERITY.has(text) && /^\s/.test(after);
      if (!ends && !sevLead) break;
      out.push(pill(text, TONE.get(word), word === "running" ? "pulse" : ""));
      rest = after;
    } else {
      const code = heading ? rest.match(/^[A-Z]{1,3}\d{1,3}\b/) : null;   // a rule code such as L14
      if (!code) break;
      out.push(el("span", { class: "tag soft" }, code[0]));
      rest = rest.slice(code[0].length);
    }
    const sep = rest.match(/^\s*·\s*/);
    if (!sep) break;
    out.push(" ", el("span", { class: "sep" }, "·"), " ");
    rest = rest.slice(sep[0].length);
  }
  if (!out.some((o) => typeof o !== "string")) return false;
  if (rest) out.push(rest);
  tn.replaceWith(...out.filter((o) => o !== ""));
  return true;
}

function emojiPills(box) {   // ✅ ❌ ⚠️ ℹ️ anywhere in prose, outside code
  const walker = document.createTreeWalker(box, NodeFilter.SHOW_TEXT, {
    acceptNode: (n) => n.parentElement.closest("code, pre, .emo") ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT });
  const hits = [];
  for (let n = walker.nextNode(); n; n = walker.nextNode()) if (EMOJI_RE.test(n.nodeValue)) hits.push(n);
  for (const n of hits) {
    const parts = n.nodeValue.split(new RegExp(EMOJI_RE.source, "gu"));
    n.replaceWith(...parts.map((p, i) => i % 2 ? el("span", { class: `emo t-${EMOJI_TONE[p] || "gray"}` }, p) : p)
                         .filter((p) => p !== ""));
  }
}

// Each column gets a shape from its own text: short values stay on one line, long prose gets room to breathe,
// long unbroken tokens (paths, ids) may break anywhere instead of pushing the table wide.
function shapeTable(t) {
  const rows = [...t.rows];
  const body = [...t.tBodies].flatMap((b) => [...b.rows]);
  const cols = Math.max(0, ...rows.map((r) => r.cells.length));
  for (let c = 0; c < cols; c++) {
    const texts = body.map((r) => (r.cells[c] ? r.cells[c].textContent.trim() : "")).filter(Boolean);
    const head = t.tHead && t.tHead.rows[0] && t.tHead.rows[0].cells[c] ? t.tHead.rows[0].cells[c].textContent.trim() : "";
    const max = Math.max(0, ...texts.map((s) => s.length));
    const avg = texts.length ? texts.reduce((a, s) => a + s.length, 0) / texts.length : 0;
    const words = texts.length ? texts.reduce((a, s) => a + s.split(/\s+/).length, 0) / texts.length : 0;
    let cls;
    if (texts.length && texts.every((s) => /^[-+]?[$€£]\s?[\d.,]+$|^[-+]?\d[\d,]*\.\d+%?$|^[-+]?\d+%$|^—$/.test(s))) cls = "c-num";
    else if (max <= 24) cls = "c-tight";
    else if (words < 2.5) cls = "c-code";
    else if (avg >= 70) cls = "c-prose";
    else cls = "c-text";
    for (const r of rows) if (r.cells[c]) r.cells[c].classList.add(cls);
    if ((cls === "c-tight" || cls === "c-num") && head.length > 24 && t.tHead) t.tHead.rows[0].cells[c].classList.add("wrap");
  }
}

function softBreaks(cell) {   // a path may break after each slash instead of mid-word
  const walker = document.createTreeWalker(cell, NodeFilter.SHOW_TEXT);
  const hits = [];
  for (let n = walker.nextNode(); n; n = walker.nextNode()) if (/[/\\]|::/.test(n.nodeValue)) hits.push(n);
  for (const n of hits) {
    const parts = n.nodeValue.split(/(?<=[/\\]|::)/);
    n.replaceWith(...parts.flatMap((p, i) => (i < parts.length - 1 ? [p, document.createElement("wbr")] : [p])));
  }
}

function shortDir(d) { return d.length > 30 ? d.slice(0, 6) + "…" + d.slice(-22) : d; }

function slug(i) { return "sec-" + i; }

function decorate(box) {
  for (const t of box.querySelectorAll("table")) {
    shapeTable(t);
    const wrap = el("div", { class: "tbl" });
    const outer = el("div", { class: "tbl-outer" }, wrap);
    t.replaceWith(outer);
    wrap.append(t);
    wrap.addEventListener("scroll", () => edge(wrap), { passive: true });
    for (const td of t.querySelectorAll("td")) { leadPills(td, false); if (td.classList.contains("c-code")) softBreaks(td); }
  }
  box.querySelectorAll("h1, h2, h3, h4").forEach((h, i) => { h.id = slug(i); leadPills(h, true); });
  for (const bq of box.querySelectorAll("blockquote")) {
    const first = bq.querySelector("p > strong:first-child");
    if (first && /read this first/i.test(first.textContent)) bq.classList.add("lead");
  }
  emojiPills(box);
  try { levelPills(box); } catch { /* colour is a nicety */ }
  highlightCode(box);
}

// ---- severity and HTTP-method colour (whole-cell matches only) and code highlighting
const LEVEL_TONE = { critical: "crit", high: "red", major: "red", medium: "amber", minor: "amber", low: "green" };
const METHOD_TONE = { GET: "blue", POST: "green", PUT: "amber", PATCH: "amber", DELETE: "red", CLI: "gray" };

function plainOnly(node) {   // true when node holds only text, bold or italic (a nested list does not count)
  return [...node.childNodes].every((c) => c.nodeType === Node.TEXT_NODE ||
    (c.nodeType === Node.ELEMENT_NODE && /^(STRONG|EM)$/.test(c.tagName) && plainOnly(c)));
}

function levelPills(box) {
  for (const cell of box.querySelectorAll("td, li")) {
    try {
      const isCell = cell.tagName === "TD";
      const kids = [...cell.childNodes].filter((c) => !(isCell === false && /^(UL|OL)$/.test(c.tagName || "")));
      const holder = document.createElement("span");
      holder.append(...kids.map((c) => c.cloneNode(true)));
      if (!plainOnly(holder)) continue;
      const word = holder.textContent.trim();
      const key = word.toLowerCase();
      if (isCell && METHOD_TONE[word.toUpperCase()] && /^(get|post|put|patch|delete|cli)$/i.test(word)) {
        const m = pill(word.toUpperCase(), METHOD_TONE[word.toUpperCase()], "method");
        for (const k of kids) k.remove();
        cell.prepend(m);
      } else if (LEVEL_TONE[key]) {
        for (const k of kids) k.remove();
        cell.prepend(pill(word, LEVEL_TONE[key]));
      }
    } catch { /* leave the cell as it is */ }
  }
  for (const td of box.querySelectorAll("td")) {   // **High** leading a cell
    const f = td.firstElementChild;
    if (f && f.tagName === "STRONG" && f === td.firstChild && LEVEL_TONE[f.textContent.trim().toLowerCase()])
      f.replaceWith(pill(f.textContent.trim(), LEVEL_TONE[f.textContent.trim().toLowerCase()]));
  }
}

const PHP_KW = new Set(("abstract and array as break case catch class clone const continue declare default do echo else elseif " +
  "enum extends final finally fn for foreach function global if implements include include_once instanceof interface " +
  "isset list match namespace new or print private protected public readonly require require_once return static switch " +
  "throw trait try unset use var while yield xor strict_types").split(" "));
const PHP_CONST = new Set(["null", "true", "false", "void", "int", "string", "bool", "float", "mixed", "self", "parent"]);
const PHP_RE = new RegExp([
  "(?<com>\\/\\*[\\s\\S]*?(?:\\*\\/|$)|\\/\\/[^\\n]*|#(?!\\[)[^\\n]*)",
  "(?<tag><\\?php|<\\?=|\\?>)",
  "(?<str>'(?:\\\\.|[^'\\\\])*'?|\"(?:\\\\.|[^\"\\\\])*\"?)",
  "(?<var>\\$[A-Za-z_]\\w*)",
  "(?<mem>(?:->|\\?->|::)[A-Za-z_]\\w*)",
  "(?<num>\\b\\d[\\d_]*(?:\\.\\d+)?\\b)",
  "(?<word>[A-Za-z_\\\\][\\w\\\\]*)",
].join("|"), "y");

function phpTokens(src) {   // [[class or null, text], ...] covering src exactly
  const out = [];
  let i = 0, plain = "";
  const flush = () => { if (plain) { out.push([null, plain]); plain = ""; } };
  while (i < src.length) {
    PHP_RE.lastIndex = i;
    const m = PHP_RE.exec(src);
    if (!m) { plain += src[i++]; continue; }
    const g = m.groups;
    let cls = null;
    if (g.com !== undefined) cls = "tk-com";
    else if (g.tag !== undefined) cls = "tk-tag";
    else if (g.str !== undefined) cls = "tk-str";
    else if (g.var !== undefined) cls = "tk-var";
    else if (g.mem !== undefined) cls = "tk-mem";
    else if (g.num !== undefined) cls = "tk-num";
    else if (g.word !== undefined) {
      const w = m[0], lw = w.toLowerCase();
      if (PHP_KW.has(lw)) cls = "tk-kw";
      else if (PHP_CONST.has(lw)) cls = "tk-const";
      else if (/^\\?[A-Z]/.test(w)) cls = "tk-cls";
    }
    if (cls) { flush(); out.push([cls, m[0]]); } else plain += m[0];
    i += m[0].length || 1;
  }
  flush();
  return out;
}

function highlightCode(box) {
  for (const code of box.querySelectorAll("pre > code")) {
    try {
      const text = code.textContent;
      if (code.classList.contains("language-php")) {
        const frag = document.createDocumentFragment();
        for (const [cls, t] of phpTokens(text)) frag.append(cls ? el("span", { class: cls }, t) : document.createTextNode(t));
        code.replaceChildren(frag);
      } else if (code.classList.contains("language-diff")) {
        const frag = document.createDocumentFragment();
        for (const line of text.split(/(?<=\n)/)) {
          const cls = /^(\+\+\+|---|diff |index )/.test(line) ? "df-meta" : line.startsWith("@@") ? "df-hunk"
            : line.startsWith("+") ? "df-add" : line.startsWith("-") ? "df-del" : null;
          frag.append(cls ? el("span", { class: cls }, line) : document.createTextNode(line));
        }
        code.replaceChildren(frag);
      }
    } catch { /* leave the block as plain text */ }
  }
}

function fitTables(root) {   // a table wider than its column scrolls inside its own box, never the page
  for (const w of (root || document).querySelectorAll(".tbl")) {
    w.classList.remove("scroll");
    const t = w.firstElementChild;
    if (t && t.offsetWidth > w.clientWidth + 1) w.classList.add("scroll");
    edge(w);
  }
}

function edge(w) {   // a soft shadow on the right edge while more of a scrolling table hides there
  const outer = w.parentElement;
  if (outer && outer.classList.contains("tbl-outer"))
    outer.classList.toggle("more", w.classList.contains("scroll") && w.scrollLeft + w.clientWidth < w.scrollWidth - 2);
}
window.addEventListener("resize", () => fitTables());

function buildToc(box) {
  if (S.tocObs) { S.tocObs.disconnect(); S.tocObs = null; }
  const hs = [...box.querySelectorAll("h2, h3")];
  if (hs.length < 4) return null;
  const links = new Map();
  const list = el("ol");
  for (const h of hs) {
    const a = el("a", { href: "#", class: h.tagName === "H3" ? "sub" : null, title: h.textContent.trim(),
                        onclick: (ev) => { ev.preventDefault(); h.scrollIntoView({ behavior: "smooth", block: "start" }); } },
                 h.textContent.trim());
    links.set(h, a);
    list.append(el("li", {}, a));
  }
  const nav = el("nav", { class: "toc", "aria-label": "on this page" },
                 el("div", { class: "toc-title" }, icon("list"), "On this page"), list);
  const view = document.getElementById("view");
  let queued = false;
  const mark = () => {   // the current section: the last heading above the bar's bottom edge
    queued = false;
    const top = view.getBoundingClientRect().top + 90;
    const cur = hs.filter((h) => h.getBoundingClientRect().top < top).pop() || hs[0];
    for (const [h, a] of links) a.classList.toggle("on", h === cur);
  };
  const onScroll = () => { if (!queued) { queued = true; requestAnimationFrame(mark); } };
  view.addEventListener("scroll", onScroll, { passive: true });
  S.tocObs = { disconnect: () => view.removeEventListener("scroll", onScroll) };
  requestAnimationFrame(mark);
  return nav;
}

// ---------------------------------------------------------------- navigation

function go(mode, arg) {
  location.hash = mode === "file" ? "file=" + encodeURIComponent(arg) : mode === "run" ? "run=" + encodeURIComponent(arg)
    : mode === "backlog" ? "backlog=" + encodeURIComponent(arg) : mode;
}

function route() {
  const h = location.hash.slice(1);
  if (S.edit && h !== "file=" + encodeURIComponent(S.edit.path)) {
    if (editDirty() && !confirm("Leave without saving your edit?")) {
      history.replaceState(null, "", "#file=" + encodeURIComponent(S.edit.path));
      return;
    }
    S.edit = null;
  }
  if (h.startsWith("file=")) { S.mode = "files"; S.file = decode(h.slice(5)); S.rawView = false; }
  else if (h.startsWith("run=")) { S.mode = "runs"; S.run = decode(h.slice(4)); }
  else if (h === "runs") { S.mode = "runs"; S.run = null; }
  else if (h === "backlogs") { S.mode = "backlogs"; S.feature = null; }
  else if (h.startsWith("backlog=")) { S.mode = "backlogs"; S.feature = decode(h.slice(8)); }
  else S.mode = "files";
  document.getElementById("tab-files").classList.toggle("on", S.mode === "files");
  document.getElementById("tab-runs").classList.toggle("on", S.mode === "runs");
  document.getElementById("tab-backlogs").classList.toggle("on", S.mode === "backlogs");
  document.getElementById("side").classList.toggle("hidden", S.mode !== "files");
  if (S.mode === "backlogs") { stopTail(); S.tl = null; if (S.tocObs) { S.tocObs.disconnect(); S.tocObs = null; } showBacklogs(); return; }
  if (S.mode === "files") { stopTail(); S.tl = null; if (S.file) for (const d of dirsOf(S.file)) S.open.add(d); drawTree(); showFile(); }
  else { if (S.tocObs) { S.tocObs.disconnect(); S.tocObs = null; } showRuns(); }
}

function dirsOf(path) {
  const parts = path.split("/"), out = [];
  for (let i = 1; i < parts.length; i++) out.push(parts.slice(0, i).join("/"));
  return out;
}

// ---------------------------------------------------------------- file browser

try { for (const p of JSON.parse(store("wb-open") || "[]")) if (typeof p === "string") S.open.add(p); } catch {}
function saveOpen() { store("wb-open", JSON.stringify([...S.open].slice(0, 200))); }

async function loadTree() {
  try { S.files = await getJSON("/api/tree"); } catch (e) { S.files = []; }
  drawTree();
}

function fileIcon(path) {
  if (/\.md$/i.test(path)) return icon("file-text", "f-md");
  if (/\.json$/i.test(path)) return icon("braces", "f-json");
  return icon("file", "f-other");
}

function isBackup(path) { return /\.bak(-[\w-]+)?$/i.test(path); }

function fileLink(path, label, meta) {
  return el("a", { href: "#file=" + encodeURIComponent(path), class: "row file" + (path === S.file ? " on" : "") +
                   (isBackup(path) ? " dim" : ""), title: path },
            fileIcon(path), el("span", { class: "name" }, label), meta ? el("span", { class: "meta" }, meta) : null);
}

function recentFiles(n) {
  return S.files.filter((f) => !isBackup(f.path) && !/(^|\/)\./.test(f.path))
                .sort((a, b) => b.mtime - a.mtime).slice(0, n);
}

function drawTree() {
  const t = document.getElementById("tree");
  const words = S.filter.toLowerCase().split(/\s+/).filter(Boolean);
  if (words.length) {
    const hits = S.files.filter((f) => words.every((w) => f.path.toLowerCase().includes(w)));
    const list = el("div", { class: "flat" }, hits.slice(0, 300).map((f) => {
      const parts = f.path.split("/");
      const a = fileLink(f.path, parts.pop());
      if (parts.length) a.append(el("span", { class: "meta path" }, parts.join("/")));
      return a;
    }));
    t.replaceChildren(el("div", { class: "side-label" }, `${hits.length} matching`),
                      hits.length ? list : el("p", { class: "side-empty" }, "No file matches that filter."));
    return;
  }
  const root = { dirs: new Map(), files: [] };
  for (const f of S.files) {
    const parts = f.path.split("/");
    let node = root;
    for (const p of parts.slice(0, -1)) {
      if (!node.dirs.has(p)) node.dirs.set(p, { dirs: new Map(), files: [], count: 0 });
      node = node.dirs.get(p);
      node.count++;
    }
    node.files.push(f.path);
  }
  const build = (node, prefix) => {
    const box = el("div", { class: prefix ? "kids" : "roots" });
    for (const [name, sub] of [...node.dirs.entries()].sort()) {
      const path = prefix ? prefix + "/" + name : name;
      const open = S.open.has(path);
      const d = el("details", { open },
        el("summary", { class: "row dir" + (S.file && S.file.startsWith(path + "/") ? " has-on" : "") },
           icon("chevron", "chev"), icon(open ? "folder-open" : "folder", "f-dir"),
           el("span", { class: "name" }, name), el("span", { class: "meta count" }, String(sub.count))));
      d.addEventListener("toggle", () => {
        d.open ? S.open.add(path) : S.open.delete(path);
        d.querySelector(":scope > summary .f-dir use").setAttribute("href", d.open ? "#i-folder-open" : "#i-folder");
        saveOpen();
      });
      d.append(build(sub, path));
      box.append(d);
    }
    for (const path of node.files.sort()) box.append(fileLink(path, path.split("/").pop()));
    return box;
  };
  const parts = [];
  const recent = recentFiles(5);
  if (recent.length) {
    parts.push(el("div", { class: "side-label" }, icon("clock"), "Recently changed"),
               el("div", { class: "recent" }, recent.map((f) => {
                 const parts = f.path.split("/");
                 const a = fileLink(f.path, el("span", { class: "two" }, el("span", {}, parts.pop()),
                                               el("span", { class: "dirpart" }, shortDir(parts.join("/")) || "data")),
                                    ago(f.mtime * 1000));
                 a.classList.add("tall");
                 return a;
               })));
  }
  parts.push(el("div", { class: "side-label" }, icon("folder"), "data"));
  parts.push(S.files.length ? build(root, "") : el("p", { class: "side-empty" }, "data/ is empty."));
  t.replaceChildren(...parts);
}

const filterBox = document.getElementById("filter");
filterBox.addEventListener("input", () => { S.filter = filterBox.value; drawTree(); });
filterBox.addEventListener("keydown", (ev) => {
  if (ev.key === "Escape") { filterBox.value = ""; S.filter = ""; drawTree(); filterBox.blur(); }
  if (ev.key === "Enter") { const a = document.querySelector("#tree .flat a"); if (a) a.click(); }
});
document.addEventListener("keydown", (ev) => {
  if (ev.key === "/" && S.mode === "files" && !/^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName)) {
    ev.preventDefault(); filterBox.focus(); filterBox.select();
  }
});

function crumbs(path) {
  const parts = path.split("/");
  const box = el("div", { class: "crumbs" }, icon("folder", "f-dir"));
  parts.forEach((p, i) => {
    if (i) box.append(el("span", { class: "slash" }, "/"));
    box.append(el("span", { class: i === parts.length - 1 ? "here" : null }, p));
  });
  return box;
}

function bar(...kids) { return el("div", { class: "bar" }, ...kids); }

function emptyFiles(view) {
  const recent = recentFiles(8);
  view.replaceChildren(el("div", { class: "page" }, el("div", { class: "empty" },
    icon("brand", "big"),
    el("h1", {}, "Your data folder"),
    el("p", {}, "Pick a file on the left, or press / to filter. Markdown is shown rendered and reloads by itself when the file changes."),
    recent.length ? el("div", { class: "recent-cards" }, recent.map((f) =>
      el("a", { class: "card-link", href: "#file=" + encodeURIComponent(f.path) }, fileIcon(f.path),
         el("span", { class: "name" }, f.path), el("span", { class: "meta" }, ago(f.mtime * 1000))))) : null)));
}

async function showFile(keepScroll) {
  const view = document.getElementById("view");
  if (!S.file) { if (S.tocObs) { S.tocObs.disconnect(); S.tocObs = null; } emptyFiles(view); return; }
  const path = S.file, scroll = view.scrollTop;
  if (S.edit && S.edit.path === path) { showEditor(view); return; }
  let text, hash;
  try { ({ text, hash } = await getFile(path)); }
  catch (e) {
    view.replaceChildren(bar(crumbs(path)), el("div", { class: "page" }, el("p", { class: "err" }, `${path}: ${e.message}`)));
    return;
  }
  if (path !== S.file || S.mode !== "files" || (S.edit && S.edit.path === path)) return;
  S.loaded = { path, text, hash };
  const isMd = /\.md$/i.test(path);
  const info = S.files.find((f) => f.path === path);
  const right = el("div", { class: "bar-right" });
  if (info) right.append(el("span", { class: "meta", title: new Date(info.mtime * 1000).toLocaleString() },
                            "changed " + ago(info.mtime * 1000)));
  if (isMd) right.append(el("button", { class: "btn small", type: "button",
                                        onclick: () => { S.rawView = !S.rawView; showFile(true); } },
                            icon(S.rawView ? "eye" : "code"), S.rawView ? "Rendered" : "Raw"),
                         el("button", { class: "btn small", type: "button", title: "Edit this file here (Ctrl+S saves)",
                                        onclick: () => startEdit() }, icon("file-text"), "Edit"));
  let body;
  if (isMd && !S.rawView) body = renderMarkdown(text, path.split("/").slice(0, -1).join("/"));
  else {
    if (/\.json$/i.test(path)) { try { text = JSON.stringify(JSON.parse(text), null, 2); } catch { /* shown as is */ } }
    body = el("pre", { class: "raw" }, text);
  }
  const article = el("article", { class: "doc-main" });
  const m = path.match(REVIEW_RE);
  if (m && isMd && !S.rawView) article.append(await reviewPanel(m[1], m[2], body));
  article.append(body);
  if (path !== S.file || S.mode !== "files") return;
  if (S.tocObs) { S.tocObs.disconnect(); S.tocObs = null; }
  const toc = isMd && !S.rawView ? buildToc(body) : null;
  const doc = el("div", { class: "doc" + (toc ? " with-toc" : "") }, article, toc);
  view.replaceChildren(bar(crumbs(path), right), el("div", { class: "page" }, doc));
  fitTables(view);
  if (keepScroll) view.scrollTop = scroll; else view.scrollTop = 0;
}

// ---------------------------------------------------------------- editing a Markdown file

function editDirty() { return !!S.edit && S.edit.text !== S.edit.base; }

function startEdit() {
  const view = document.getElementById("view");
  if (!S.loaded || S.loaded.path !== S.file || !S.loaded.hash) return;
  const ratio = view.scrollHeight > view.clientHeight ? view.scrollTop / (view.scrollHeight - view.clientHeight) : 0;
  S.edit = { path: S.file, base: S.loaded.text, text: S.loaded.text, hash: S.loaded.hash, ratio, stale: false, conflict: null };
  showEditor(view, true);
}

function stopEdit() {
  const ratio = S.edit ? S.edit.ratio : 0;
  S.edit = null;
  showFile(false).then(() => {
    const view = document.getElementById("view");
    view.scrollTop = ratio * Math.max(0, view.scrollHeight - view.clientHeight);
  });
}

// The editor is drawn once; a change on disk while it is open only shows a note (the live refresh never replaces it).
function showEditor(view, fresh) {
  const ed = S.edit;
  if (!fresh && view.querySelector(".editor")) { editorNotes(); return; }
  if (S.tocObs) { S.tocObs.disconnect(); S.tocObs = null; }
  const ta = el("textarea", { spellcheck: "false", "aria-label": "Markdown text of " + ed.path });
  ta.value = ed.text;
  const msg = el("span", { class: "msg", role: "status", id: "edit-msg" });
  const save = el("button", { class: "btn primary small", type: "button", onclick: () => saveEdit(ta, msg) }, icon("check"), "Save");
  const cancel = el("button", { class: "btn small", type: "button", onclick: () => {
    if (editDirty() && !confirm("Drop your changes?")) return;
    stopEdit();
  } }, icon("x"), "Cancel");
  ta.addEventListener("input", () => { ed.text = ta.value; });
  ta.addEventListener("keydown", (ev) => {
    if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "s") { ev.preventDefault(); saveEdit(ta, msg); }
    if (ev.key === "Escape" && !editDirty()) stopEdit();
  });
  const right = el("div", { class: "bar-right" }, msg, save, cancel);
  const box = el("div", { class: "editor" }, el("div", { id: "edit-notes" }), ta,
                 el("div", { class: "hint" }, "Ctrl+S saves. Saving is refused if the file changed on disk since you opened it."));
  view.replaceChildren(bar(crumbs(ed.path), right), el("div", { class: "page" }, box));
  editorNotes();
  ta.focus({ preventScroll: true });
  requestAnimationFrame(() => { ta.scrollTop = ed.ratio * Math.max(0, ta.scrollHeight - ta.clientHeight); ta.setSelectionRange(0, 0); });
}

function editorNotes() {
  const box = document.getElementById("edit-notes");
  if (!box || !S.edit) return;
  const reload = el("button", { class: "btn small", type: "button", onclick: () => {
    if (editDirty() && !confirm("Reloading drops your changes. Copy them first if you need them. Reload?")) return;
    S.edit = null; showFile(false);
  } }, "Reload the file (drops your edit)");
  const text = S.edit.conflict || (S.edit.stale ? "This file changed on disk while you were editing. Saving will be refused; copy your text, then reload." : null);
  box.replaceChildren(text ? el("div", { class: "conflict" }, text, " ", reload) : "");
}

async function saveEdit(ta, msg) {
  const ed = S.edit;
  if (!ed) return;
  ed.text = ta.value;
  msg.textContent = "saving…"; msg.className = "msg busy";
  try {
    const r = await fetch("/api/file/save", { method: "POST", credentials: "omit",
      headers: { "Content-Type": "application/json", "X-Workboy-Token": TOKEN },
      body: JSON.stringify({ path: ed.path, text: ed.text, hash: ed.hash }) });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) {
      if (r.status === 409) { ed.conflict = j.error || "the file changed on disk"; editorNotes(); }
      throw new Error(j.error || r.statusText);
    }
    ed.hash = j.hash; ed.base = ed.text; ed.stale = false; ed.conflict = null;
    editorNotes();
    msg.textContent = "saved"; msg.className = "msg ok";
  } catch (e) { msg.textContent = e.message; msg.className = "msg err"; }
}

window.addEventListener("beforeunload", (ev) => { if (editDirty()) { ev.preventDefault(); ev.returnValue = ""; } });

// ---------------------------------------------------------------- review verdicts and posting

const VERDICT_WORDS = { approve: "Approved", reject: "Rejected", pending: "No verdict yet", missing: "No Verdict line",
                        unreadable: "Verdict line unreadable" };
const VERDICT_TONE = { approve: "green", reject: "red", pending: "gray", missing: "gray", unreadable: "amber" };

function verdictPill(v) { return pill(VERDICT_WORDS[v] || v, VERDICT_TONE[v] || "gray", "dot"); }

function branchChecksBox(flags) {   // the review's static branch checks (setup.json), in plain words
  const box = el("div", { class: "note branch-checks" }, el("strong", {}, "Branch checks"));
  if (!flags || !flags.length) { box.append(el("p", { class: "meta" }, "Nothing to flag.")); return box; }
  const ul = el("ul", {});
  for (const f of flags) ul.append(el("li", { class: f.level === "warn" ? "t-amber" : null },
    f.level === "warn" ? el("strong", {}, "Check this: ") : null, f.text,
    (f.details || []).length ? el("ul", {}, f.details.map((d) => el("li", {}, d))) : null));
  box.append(ul);
  return box;
}

async function reviewPanel(key, name, body) {
  let info;
  try { info = await getJSON("/api/review?" + q({ key, name })); }
  catch (e) { return el("div", { class: "panel err" }, `Verdict buttons unavailable: ${e.message}`); }
  const labels = new Map(info.labels.map((l) => [l.label, l]));
  if (info.branch_checks && !/Branch checks/.test(body.textContent)) body.prepend(branchChecksBox(info.branch_checks));
  if (info.can_retry) {
    const rmsg = el("span", { class: "msg", role: "status" });
    body.prepend(el("div", { class: "actions" }, el("button", { class: "btn", type: "button", onclick: async () => {
      if (!confirm(`Retry review ${key}? This repairs it and carries on from the first unfinished stage, the same as workboy retry in a terminal.`)) return;
      rmsg.textContent = "retrying…"; rmsg.className = "msg busy";
      try { rmsg.textContent = (await post("/api/review/retry", { key })).text.trim(); rmsg.className = "msg"; }
      catch (e) { rmsg.textContent = e.message; rmsg.className = "msg err"; }
    } }, "Retry this review"), rmsg));
  }
  for (const h of body.querySelectorAll("h2, h3, h4")) {
    const m = h.textContent.match(LABEL_RE);
    if (m && labels.has(m[1].toUpperCase())) h.after(verdictBox(key, name, labels.get(m[1].toUpperCase())));
  }
  const out = el("pre", { class: "preview", hidden: true });
  const outBox = el("div", { class: "preview-box", hidden: true },
    el("div", { class: "preview-title" }, icon("eye"), "Exactly what would be posted"), out);
  const typed = el("input", { type: "text", placeholder: "yes", autocomplete: "off", spellcheck: "false",
                              "aria-label": "type yes to post" });
  const postBtn = el("button", { class: "btn danger", type: "button", disabled: true }, icon("send"), "Post to the PR");
  const msg = el("span", { class: "msg", role: "status" });
  const confirmBox = el("div", { class: "confirm", hidden: true },
    el("label", {}, icon("shield"), el("span", {}, "This posts to the PR for everyone to see. Type ", el("b", {}, "yes"),
                                       " to confirm."), typed),
    postBtn);
  let hash = null;
  typed.addEventListener("input", () => { postBtn.disabled = typed.value.trim().toLowerCase() !== "yes" || !hash; });
  const previewBtn = el("button", { class: "btn primary", type: "button", onclick: async () => {
    msg.textContent = "asking the PR host for the preview…"; msg.className = "msg busy"; confirmBox.hidden = true; hash = null;
    try {
      const r = await post("/api/review/preview", { key, name });
      outBox.hidden = false; out.hidden = false; out.textContent = r.text + (r.other ? "\n" + r.other : "");
      hash = r.hash; msg.textContent = r.can_post ? "Read every comment below, then type yes." : "Nothing to post.";
      msg.className = "msg";
      confirmBox.hidden = !r.can_post; typed.value = ""; postBtn.disabled = true;
    } catch (e) { msg.textContent = e.message; msg.className = "msg err"; }
  } }, icon("eye"), "Preview what would be posted");
  postBtn.addEventListener("click", async () => {
    postBtn.disabled = true; msg.textContent = "posting…"; msg.className = "msg busy";
    try {
      const r = await post("/api/review/post", { key, name, typed: typed.value, hash });
      out.textContent = r.text + (r.other ? "\n" + r.other : "");
      msg.textContent = r.posted ? "Posted." : "Nothing posted (see above)."; msg.className = "msg";
    } catch (e) { msg.textContent = e.message; msg.className = "msg err"; }
    hash = null; confirmBox.hidden = true; typed.value = "";
  });
  const counts = {};
  for (const l of info.labels) counts[l.verdict] = (counts[l.verdict] || 0) + 1;
  const tally = el("div", { class: "tally" }, Object.entries(counts).map(([v, n]) =>
    pill(`${n} ${(VERDICT_WORDS[v] || v).toLowerCase()}`, VERDICT_TONE[v] || "gray", "dot")));
  return el("section", { class: "panel review-panel" },
    el("div", { class: "panel-head" }, el("h2", {}, "Verdicts"), tally),
    info.summary.length ? el("ul", { class: "summary" }, info.summary.map((s) => el("li", {}, s))) : null,
    el("div", { class: "post-flow" },
       el("h3", {}, icon("send"), "Post to the PR"),
       el("p", { class: "meta" }, "Approved findings and settlements go to the PR. Preview first: nothing is posted until you have read the preview and typed yes."),
       el("div", { class: "actions" }, previewBtn, msg), outBox, confirmBox));
}

function verdictBox(key, name, l) {
  const draftKey = `${key}/${name}/${l.label}`;
  const reason = el("input", { type: "text", placeholder: "Reason",
                               value: S.drafts[draftKey] ?? l.reason ?? "", "aria-label": `reason for ${l.label}` });
  reason.addEventListener("input", () => { S.drafts[draftKey] = reason.value; });
  const msg = el("span", { class: "msg", role: "status" });
  const now = el("span", { class: "now" }, verdictPill(l.verdict));
  const box = el("div", { class: "verdict v-" + l.verdict });
  const send = async (decision) => {
    msg.textContent = "saving…"; msg.className = "msg busy";
    try {
      const r = await post("/api/review/verdict", { key, name, label: l.label, decision, reason: reason.value });
      delete S.drafts[draftKey];
      now.replaceChildren(verdictPill(r.verdict.verdict));
      box.className = "verdict v-" + r.verdict.verdict;
      msg.textContent = "saved"; msg.className = "msg ok";
    } catch (e) { msg.textContent = e.message; msg.className = "msg err"; }
  };
  box.append(now, reason,
    el("button", { class: "btn approve", type: "button", onclick: () => send("approve") }, icon("check"), "Approve"),
    el("button", { class: "btn reject", type: "button", onclick: () => send("reject") }, icon("x"), "Reject"), msg);
  return box;
}

// ---------------------------------------------------------------- runs

const STATE_TONE = { running: "blue", waiting: "amber", parked: "amber", failed: "red", done: "green", stopped: "gray",
                     finished: "gray", unknown: "gray", usage_limit: "amber", stopped_unexpectedly: "red" };

function statePill(r) {
  if (r.error) return pill("unreadable", "red", "dot");
  return pill(r.state_words || r.state, STATE_TONE[r.state] || "gray", "dot" + (r.state === "running" ? " pulse" : ""));
}

async function loadRuns() {
  try { S.runs = await getJSON("/api/runs"); } catch (e) { S.runs = []; }
}

async function showRuns() {
  const want = S.run;
  const [, ov] = await Promise.all([loadRuns(), want ? getJSON("/api/run/overview?" + q({ run: want })).catch((e) => ({ error: e.message, stages: [] })) : null]);
  if (S.mode !== "runs" || S.run !== want) return;
  const view = document.getElementById("view");
  const keep = view.scrollTop;
  const head = ["State", "Ticket or PR", "Stage", "Started", "Updated", "Cost", "Worktree"];
  const rows = S.runs.map((r) => el("tr", { class: r.folder === S.run ? "on" : null, tabindex: "0",
                                            onclick: () => go("run", r.folder),
                                            onkeydown: (ev) => { if (ev.key === "Enter") go("run", r.folder); } },
    el("td", { class: "c-tight" }, statePill(r)),
    el("td", {}, el("div", { class: "run-title" }, r.title || r.folder),
       el("div", { class: "run-sub" }, [r.repo, r.kind, r.id !== r.title ? r.id : null].filter(Boolean).join(" · "))),
    el("td", {}, r.error ? el("span", { class: "err" }, r.error) : (r.stage || "")),
    el("td", { class: "c-tight", title: when(r.started) }, r.started ? ago(Date.parse(r.started)) : ""),
    el("td", { class: "c-tight", title: when(r.updated) }, r.updated ? ago(Date.parse(r.updated)) : ""),
    el("td", { class: "c-num" }, r.cost_usd != null ? "$" + Number(r.cost_usd).toFixed(2) : "—"),
    el("td", { class: "wt", title: r.worktree || "" }, r.worktree ? r.worktree.replace(/^\/home\/[^/]+/, "~") : "")));
  const total = S.runs.reduce((a, r) => a + (Number(r.cost_usd) || 0), 0);
  const live = S.runs.filter((r) => r.state === "running" || r.state === "waiting").length;
  const parts = [bar(el("div", { class: "crumbs" }, icon("activity"), el("span", { class: "here" }, "Runs")),
                     el("div", { class: "bar-right" },
                        el("span", { class: "meta" }, `${S.runs.length} runs · ${live} active · $${total.toFixed(2)} spent`)))];
  const page = el("div", { class: "page" });
  const run = S.runs.find((r) => r.folder === S.run);
  if (run) page.append(runDetail(run, ov || { stages: [] }));
  else stopTail();
  page.append(S.runs.length
    ? el("div", { class: "tbl runs-tbl" }, el("table", { class: "runs" },
        el("thead", {}, el("tr", {}, head.map((h) => el("th", { class: h === "Cost" ? "c-num" : null }, h)))),
        el("tbody", {}, rows)))
    : el("div", { class: "empty" }, icon("activity", "big"), el("h1", {}, "No runs yet"),
         el("p", {}, "Runs started with `workboy run` or `workboy review` show up here, with their live log.")));
  parts.push(page);
  const tlScroll = S.tl && S.tl.list ? S.tl.list.scrollTop : 0;
  view.replaceChildren(...parts);
  if (S.tl && S.tl.list) { if (S.tl.follow) S.tl.list.scrollTop = S.tl.list.scrollHeight; else S.tl.list.scrollTop = tlScroll; }
  view.scrollTop = keep;
  tickClocks();
  fitTables(view);
  if (run) startTail(run);
}

// ---- feature backlogs: the todos and findings dropped while working on a feature (data/plans/<repo>/<feature>/BACKLOG.md)

async function showBacklogs() {
  const want = S.feature;
  const view = document.getElementById("view");
  let list = [], info = null, err = null;
  try {
    list = await getJSON("/api/backlogs");
    if (want) { const [repo, feature] = want.split("/"); info = await getJSON("/api/backlog?" + q({ repo, feature })); }
  } catch (e) { err = e.message; }
  if (S.mode !== "backlogs" || S.feature !== want) return;
  const keep = view.scrollTop;
  const page = el("div", { class: "page" });
  const total = list.reduce((a, f) => a + f.open, 0);
  const parts = [bar(el("div", { class: "crumbs" }, icon("list"),
                       want ? el("a", { href: "#backlogs" }, "Backlogs") : el("span", { class: "here" }, "Backlogs"),
                       want ? el("span", { class: "here" }, want) : null),
                     el("div", { class: "bar-right" }, el("span", { class: "meta" }, `${list.length} features · ${total} open items`)))];
  if (err) page.append(el("p", { class: "err" }, err));
  if (info) page.append(backlogDetail(info));
  const rows = list.map((f) => el("tr", { class: f.repo + "/" + f.feature === want ? "on" : null, tabindex: "0",
                                          onclick: () => go("backlog", f.repo + "/" + f.feature),
                                          onkeydown: (ev) => { if (ev.key === "Enter") go("backlog", f.repo + "/" + f.feature); } },
    el("td", {}, el("div", { class: "run-title" }, f.feature), el("div", { class: "run-sub" }, f.repo)),
    el("td", { class: "c-num" }, f.open ? pill(String(f.open), "amber") : "0"),
    el("td", { class: "c-num" }, String(f.done)),
    el("td", { class: "c-num" }, String(f.moved))));
  page.append(list.length
    ? el("div", { class: "tbl runs-tbl" }, el("table", { class: "runs" },
        el("thead", {}, el("tr", {}, ["Feature", "Open", "Done", "Moved"].map((h) => el("th", { class: h === "Feature" ? null : "c-num" }, h)))),
        el("tbody", {}, rows)))
    : el("div", { class: "empty" }, icon("list", "big"), el("h1", {}, "No features yet"),
         el("p", {}, "A feature is a folder data/plans/<repo>/<feature>/. Its backlog is the BACKLOG.md inside.")));
  view.replaceChildren(...parts, page);
  view.scrollTop = keep;
}

function backlogDetail(info) {
  const box = el("div", { class: "backlog" });
  const msg = el("span", { class: "msg" });
  const say = (t, cls) => { msg.textContent = t; msg.className = "msg" + (cls ? " " + cls : ""); };
  const redraw = (next) => { S.feature = info.repo + "/" + info.feature; showBacklogs(); };
  const call = async (what, body) => {
    say("working…", "busy");
    try { return await post("/api/backlog/" + what, Object.assign({ repo: info.repo, feature: info.feature }, body)); }
    catch (e) { say(e.message, "err"); return null; }
  };
  const open = info.items.filter((i) => i.state === "open");
  const rows = info.items.map((i) => el("li", { class: "bl-item " + i.state },
    i.state === "open"
      ? el("button", { class: "btn small", type: "button", title: "mark done",
                       onclick: async () => { if (await call("done", { id: i.id })) redraw(); } }, icon("check"), "Done")
      : pill(i.state === "moved" ? "moved" : "done", i.state === "moved" ? "gray" : "green"),
    el("span", { class: "bl-text" }, i.text),
    i.size ? pill(i.size, "blue") : null,
    i.source ? el("span", { class: "meta" }, "from " + i.source) : null));
  const text = el("input", { type: "text", placeholder: "A todo or finding for later", "aria-label": "new item", class: "bl-new" });
  const size = el("select", { "aria-label": "size" }, el("option", { value: "" }, "size?"),
                  ...["S", "M", "L", "XL"].map((s) => el("option", { value: s }, s)));
  const add = async () => {
    if (!text.value.trim()) return;
    if (await call("add", { text: text.value, size: size.value || null })) redraw();
  };
  text.addEventListener("keydown", (ev) => { if (ev.key === "Enter") add(); });
  const move = el("button", { class: "btn primary", type: "button", disabled: open.length ? null : "disabled",
    onclick: async () => {
      if (!confirm(`Move ${open.length} open item(s) to the main backlog?`)) return;
      const r = await call("transfer", {});
      if (r) { redraw(); }
    } }, "Transfer to main backlog");
  box.append(el("h2", {}, `${info.repo} / ${info.feature}`),
    el("div", { class: "bl-add" }, text, size, el("button", { class: "btn", type: "button", onclick: add }, "Add")),
    info.items.length ? el("ul", { class: "bl-list" }, rows) : el("p", { class: "meta" }, "Nothing here yet."),
    el("div", { class: "bl-foot" }, move, msg,
       el("a", { class: "meta", href: "#file=" + encodeURIComponent(info.path) }, "open the file")));
  return box;
}

// ---- run overview: the pipeline strip, times, spend, the question

function dur(s) {
  if (s == null || isNaN(s)) return "";
  s = Math.max(0, Math.round(s));
  if (s < 60) return s + "s";
  if (s < 3600) return Math.floor(s / 60) + "m " + String(s % 60).padStart(2, "0") + "s";
  if (s < 86400) return Math.floor(s / 3600) + "h " + String(Math.floor(s % 3600 / 60)).padStart(2, "0") + "m";
  return Math.floor(s / 86400) + "d " + Math.floor(s % 86400 / 3600) + "h";
}

const GOOD_VERDICTS = new Set(["DONE", "PASS", "OK", "APPROVED"]);
const STAGE_WORDS = { done: "done", running: "running now", waiting: "waiting for you", parked: "parked", failed: "failed",
                      todo: "not reached yet", skipped: "skipped" };

function stageStrip(ov) {
  if (!ov.stages || !ov.stages.length) return null;
  const box = el("div", { class: "strip", "aria-label": "pipeline stages" });
  ov.stages.forEach((x, i) => {
    if (i) box.append(el("span", { class: "stg-sep" }, "›"));
    const bad = x.state === "done" && x.last_verdict && !GOOD_VERDICTS.has(String(x.last_verdict).toUpperCase());
    const tip = [`${x.id} (${x.kind}): ${STAGE_WORDS[x.state] || x.state}`, x.last_verdict ? `last verdict ${x.last_verdict}` : null,
                 `visits ${x.visits} of ${x.max_visits}`, x.spend_usd ? `$${Number(x.spend_usd).toFixed(2)}` : null].filter(Boolean).join(" · ");
    box.append(el("span", { class: `stg s-${x.state}${bad ? " v-bad" : ""}`, title: tip },
      x.state === "done" ? (bad ? "!" : "✓") : x.state === "failed" ? "✕" : x.state === "running" ? "●" : null,
      x.id, x.visits > 1 ? el("span", { class: "n" }, "×" + x.visits) : null));
  });
  return box;
}

function runDetail(r, ov) {
  const msg = el("span", { class: "msg", role: "status" });
  const act = async (action, extra) => {
    if (action === "retry" && !confirm(`Retry ${r.id}? This repairs its files and starts it again, the same as running workboy retry in a terminal.`)) return;
    if (action === "stop" && !confirm(`Stop run ${r.id}? The running step may finish first.`)) return;
    msg.textContent = `${action}…`; msg.className = "msg busy";
    try {
      const res = await post("/api/run/" + action, Object.assign({ run: r.folder }, extra || {}));
      msg.textContent = res.text.trim(); msg.className = "msg";
      if (action === "answer") delete S.drafts["answer:" + r.folder];
    } catch (e) { msg.textContent = e.message; msg.className = "msg err"; }
  };
  const box = el("section", { class: "panel run-detail" },
    el("div", { class: "panel-head" }, el("h2", {}, r.title || r.folder), statePill(r)));
  const strip = stageStrip(ov);
  if (strip) box.append(strip);
  const facts = el("dl", { class: "facts" });
  const fact = (k, v, id) => { if (v) facts.append(el("div", {}, el("dt", {}, k), el("dd", id ? { id } : {}, v))); };
  const stageLine = ov.running ? `${ov.running.stage}, visit ${ov.running.visit}, attempt ${ov.running.attempt}` +
                                 (ov.running.stalls ? ` (stalled ${ov.running.stalls} of ${ov.running.max_stalls})` : "")
                               : r.stage;
  fact("Stage now", stageLine);
  if (ov.split) fact("Split", ov.split);
  const t0 = Date.now();
  if (ov.elapsed_seconds != null) fact(r.state === "running" || r.state === "waiting" ? "Running for" : "Started", 
    r.state === "running" || r.state === "waiting" ? dur(ov.elapsed_seconds) : when(r.started), "ov-elapsed");
  else fact("Started", when(r.started));
  if (ov.log_quiet_seconds != null) fact("Log last moved", dur(ov.log_quiet_seconds) + " ago", "ov-quiet");
  const spend = ov.spend_usd != null ? ov.spend_usd : r.cost_usd;
  if (spend != null) {
    const est = ov.running && ov.running.estimated_cost_usd ? ` + about $${ov.running.estimated_cost_usd.toFixed(2)} running` : "";
    const txt = `$${Number(spend).toFixed(2)}${ov.budget_usd ? ` of $${Number(ov.budget_usd).toFixed(2)}` : ""}${est}`;
    const pct = ov.budget_usd ? Math.min(100, 100 * (Number(spend) + (ov.running ? ov.running.estimated_cost_usd || 0 : 0)) / ov.budget_usd) : null;
    fact("Spend", pct == null ? txt : el("span", {}, txt, el("div", { class: "budget" + (pct >= 100 ? " over" : "") },
                                                              el("span", { style: `width:${pct.toFixed(1)}%` }))));
  }
  fact("Repo", r.repo); fact("Run", r.id + (ov.pipeline ? ` · pipeline ${ov.pipeline}` : ""));
  fact("Answers", ov.answers_mode); fact("Updated", when(r.updated));
  fact("Worktree", r.worktree ? el("code", {}, r.worktree) : null);
  box.append(facts);
  if (ov.error) box.append(el("div", { class: "note t-amber" }, ov.error));
  // live clocks: elapsed and quiet tick on their own; a growing log resets "quiet"
  if (S.tl && S.tl.folder === r.folder) S.tl.quiet = { base: ov.log_quiet_seconds, at: t0, flag: ov.quiet_flag_s || 300,
                                                        running: r.state === "running", elapsed: ov.elapsed_seconds,
                                                        ticking: r.state === "running" || r.state === "waiting" };
  else S.pendingQuiet = { base: ov.log_quiet_seconds, at: t0, flag: ov.quiet_flag_s || 300, running: r.state === "running",
                          elapsed: ov.elapsed_seconds, ticking: r.state === "running" || r.state === "waiting" };
  if (r.park_reason) box.append(el("div", { class: "note t-amber" }, el("strong", {}, "Parked because "), r.park_reason));
  const question = ov.question || r.waiting_question;
  if (question) box.append(el("div", { class: "note t-amber" },
    el("strong", {}, ov.waiting_kind === "approve" ? "Waiting for your approval" : "The run asks"),
    el("p", { class: "question" }, question)));
  if (r.state === "usage_limit" || r.state === "stopped_unexpectedly") {
    const words = r.waiting_for || (r.state === "stopped_unexpectedly" ? "Stopped unexpectedly: the process that drives this run is gone." : "");
    if (words) box.append(el("div", { class: "note " + (r.state === "usage_limit" ? "t-amber" : "t-red") }, el("strong", {}, words)));
  }
  if (ov.branch_checks) box.append(branchChecksBox(ov.branch_checks));
  if (r.retry_command && r.can_retry) box.append(el("p", { class: "cli" }, el("span", { class: "meta" }, "Stuck? From the terminal"), el("code", {}, r.retry_command)));
  if (r.resume_command) box.append(el("p", { class: "cli" }, el("span", { class: "meta" }, "From the terminal"), el("code", {}, r.resume_command)));
  const buttons = el("div", { class: "actions" });
  for (const a of r.actions.filter((a) => a !== "answer"))
    buttons.append(el("button", { class: "btn " + (a === "stop" ? "danger" : "primary"), type: "button", onclick: () => act(a) },
                      a.charAt(0).toUpperCase() + a.slice(1)));
  if (r.can_retry) buttons.append(el("button", { class: "btn", type: "button", title: "workboy retry: repairs the run's files first, then gets it going again",
                                                 onclick: () => act("retry") }, "Retry"));
  if (r.actions.includes("answer")) {
    const key = "answer:" + r.folder;
    const ta = el("textarea", { placeholder: "Your answer to the question above" });
    ta.value = S.drafts[key] || "";
    ta.addEventListener("input", () => { S.drafts[key] = ta.value; });
    box.append(ta);
    buttons.append(el("button", { class: "btn primary", type: "button", onclick: () => act("answer", { text: ta.value }) }, icon("send"), "Send answer"));
  }
  if (!r.actions.length && r.kind === "review") buttons.append(el("p", { class: "msg" }, "A review is driven by `workboy review`; its page is under reviews/ in Files."));
  buttons.append(msg);
  box.append(buttons);
  const done = (S.finished || {})[r.folder];
  if (done) box.append(el("div", { class: "note" }, el("strong", {}, "Finished. "), el("pre", { class: "finish-out" }, done)));
  if (r.can_finish) box.append(finishBox(r));
  box.append(logBox(r));
  tickClocks();
  return box;
}

// Finish: shows what `workboy finish` would remove (the same code as the CLI, as a dry run), asks, then does it.
// Never forced from the page: a run with uncommitted changes or unpushed commits is finished from the terminal.
function finishBox(r) {
  const msg = el("span", { class: "msg", role: "status" });
  const area = el("div", { class: "finish-plan" });
  const box = el("div", { class: "finish" }, area);
  const cli = `workboy finish ${r.id} --repo ${r.repo_path}`;
  const showPlan = async (deleteBranch) => {
    msg.textContent = "checking what finishing removes…"; msg.className = "msg busy";
    let plan;
    try { plan = await post("/api/run/finish/plan", { run: r.folder, delete_branch: deleteBranch }); }
    catch (e) { msg.textContent = e.message; msg.className = "msg err"; area.replaceChildren(start, msg); return; }
    msg.textContent = ""; msg.className = "msg";
    const parts = [el("h3", {}, "Finishing this run removes")];
    parts.push(el("ul", {}, plan.removes.map((line) => el("li", {}, line))));
    if (plan.feature_note && !plan.feature_open) parts.push(el("p", { class: "meta" }, "Feature backlog: " + plan.feature_note));
    if (plan.blocked) {
      parts.push(el("div", { class: "note t-amber" }, el("strong", {}, "Not finishing yet:"),
        el("ul", {}, plan.blockers.map((b) => el("li", {}, b.text))),
        plan.dirty && plan.dirty.length ? el("pre", { class: "finish-out" }, plan.dirty.join("\n")) : null,
        plan.running ? null : el("p", {}, "To go ahead anyway, run it from the terminal: ", el("code", {}, cli + " --force"))));
      parts.push(el("div", { class: "actions" }, el("button", { class: "btn", type: "button", onclick: () => area.replaceChildren(start, msg) }, "Close"), msg));
      area.replaceChildren(...parts);
      return;
    }
    const cb = el("input", { type: "checkbox", id: "finish-del-" + r.folder, checked: deleteBranch || null });
    cb.addEventListener("change", () => showPlan(cb.checked));
    if (plan.branch) parts.push(el("label", { class: "check", for: cb.id }, cb, ` Also delete the local branch ${plan.branch}`));
    const go = el("button", { class: "btn danger", type: "button", onclick: async () => {
      if (!confirm(`Finish run ${r.id}? Its containers, volumes, databases, worktree and run folder are removed for good.`)) return;
      go.disabled = true; msg.textContent = "finishing…"; msg.className = "msg busy";
      try {
        const res = await post("/api/run/finish", { run: r.folder, delete_branch: cb.checked });
        (S.finished = S.finished || {})[r.folder] = res.text.trim();
        msg.textContent = res.text.trim(); msg.className = "msg";
        if (S.mode === "runs") showRuns();
      } catch (e) { go.disabled = false; msg.textContent = e.message; msg.className = "msg err"; }
    } }, "Finish now");
    parts.push(el("div", { class: "actions" }, go,
      el("button", { class: "btn", type: "button", onclick: () => area.replaceChildren(start, msg) }, "Cancel"), msg));
    area.replaceChildren(...parts);
  };
  const start = el("button", { class: "btn", type: "button", onclick: () => showPlan(false),
                               title: "Remove the run's containers, databases, worktree and run folder; keep its logs" }, "Finish…");
  area.append(start, msg);
  return box;
}

function tickClocks() {
  const qz = S.tl && S.tl.folder === S.run ? S.tl.quiet : S.pendingQuiet;
  if (!qz) return;
  const gone = (Date.now() - qz.at) / 1000;
  const e = document.getElementById("ov-elapsed");
  if (e && qz.ticking && qz.elapsed != null) e.textContent = dur(qz.elapsed + gone);
  const qe = document.getElementById("ov-quiet");
  if (qe && qz.base != null) {
    const s = qz.base + (qz.ticking ? gone : 0);
    qe.textContent = dur(s) + " ago";
    const warn = qz.running && s >= qz.flag;
    qe.classList.toggle("warn", warn);
    qe.title = warn ? `the log has been quiet for over ${dur(qz.flag)}; the run itself calls a step stalled after a longer quiet spell` : "";
  }
}
setInterval(() => { if (S.mode === "runs") tickClocks(); }, 1000);

// ---- the stage's log: a readable timeline (or the raw text), read a piece at a time

const KIND_ICON = { read: "📄", edit: "✏️", bash: "▶", search: "🔍", agent: "🤖", say: "💬", result: "↳", done: "🏁",
                    error: "⚠️", denied: "⛔", task: "⏱", note: "ℹ️", start: "●", header: "●", out: "·", raw: "{}",
                    web: "🌐", tool: "🔧", prompt: "✉️" };
const MAX_ROWS = 1500;

function logBox(r) {
  if (S.tl && S.tl.folder === r.folder && S.tl.box) {   // the same run: keep the timeline already on screen
    S.tl.live.className = "term-live" + (r.state === "running" ? " on" : "");
    S.tl.live.textContent = r.state === "running" ? "live" : "";
    S.tl.state = r.state;
    if (S.tl.activity && S.tl.data) { S.tl.sum.replaceChildren(summaryCard(S.tl, S.tl.data)); refreshActivity(r.folder, false); }
    if (S.pendingQuiet && !S.tl.quiet) S.tl.quiet = S.pendingQuiet;
    return S.tl.box;
  }
  stopTail();
  const tl = { folder: r.folder, raw: store("wb-rawlog") === "1", state: r.state,
               activity: r.has_activity && (store("wb-actlog") !== "0" || !r.log), opened: new Set(), cache: new Map(), size: null, data: null,
               offset: null, tools: new Map(), follow: true,
               busy: false, again: false, quiet: S.pendingQuiet, rows: 0 };
  S.pendingQuiet = null;
  tl.list = el("div", { class: "timeline", tabindex: "0" });
  tl.pre = el("pre", { class: "log", hidden: true });
  tl.jump = el("button", { class: "jump", type: "button", hidden: true, onclick: () => {
    tl.follow = true; tl.jump.hidden = true; const s = scroller(tl); s.scrollTop = s.scrollHeight; } }, "↓ Jump to latest");
  const onScroll = (ev) => {
    const s = ev.currentTarget;
    tl.follow = s.scrollTop + s.clientHeight >= s.scrollHeight - 30;
    tl.jump.hidden = tl.follow;
  };
  tl.actList = el("div", { class: "timeline", tabindex: "0" });
  tl.sum = el("div", { class: "sum" });
  tl.act = el("div", { class: "activity", hidden: true }, tl.sum, tl.actList);
  tl.actList.addEventListener("scroll", onScroll, { passive: true });
  tl.list.addEventListener("scroll", onScroll, { passive: true });
  tl.pre.addEventListener("scroll", onScroll, { passive: true });
  tl.live = el("span", { class: "term-live" + (r.state === "running" ? " on" : "") }, r.state === "running" ? "live" : "");
  tl.toggle = el("button", { class: "btn small", type: "button", onclick: () => {
    tl.activity = false; store("wb-actlog", "0");
    tl.raw = !tl.raw; store("wb-rawlog", tl.raw ? "1" : "0"); setLogMode(tl); refreshLog(tl.folder, true);
  } });
  tl.actBtn = el("button", { class: "btn small", type: "button", onclick: () => {
    tl.activity = !tl.activity; store("wb-actlog", tl.activity ? "1" : "0"); setLogMode(tl);
    if (tl.activity) refreshActivity(tl.folder, true); else refreshLog(tl.folder, true);
  } });
  tl.title = el("span", {});
  tl.box = el("div", { class: "term" },
    el("div", { class: "term-bar" }, icon("terminal"), tl.title, tl.live, tl.actBtn, tl.toggle),
    el("div", { class: "timeline-wrap" }, tl.list, tl.pre, tl.act, tl.jump));
  if (!r.log) tl.list.append(el("div", { class: "tl-note" }, "no log yet"));
  tl.hasActivity = !!r.has_activity;
  tl.actBtn.hidden = !tl.hasActivity;
  S.tl = tl;
  setLogMode(tl);
  if (tl.activity) refreshActivity(r.folder, true);
  return tl.box;
}

function scroller(tl) { return tl.activity ? tl.actList : tl.raw ? tl.pre : tl.list; }

function setLogMode(tl) {
  tl.list.hidden = tl.raw || tl.activity; tl.pre.hidden = !tl.raw || tl.activity; tl.act.hidden = !tl.activity;
  tl.title.textContent = tl.activity ? "The run, step by step"
                       : tl.raw ? "Raw log of the current stage" : "What the current stage is doing";
  tl.toggle.replaceChildren(icon(tl.raw ? "list" : "code"), tl.raw ? "Timeline" : "Raw log");
  tl.actBtn.replaceChildren(icon("list"), tl.activity ? "Stage log" : "Activity");
  tl.offset = null;
}

const ACT_ICON = { event: "●", note: "ℹ️", cmd: "▶", tool: "🔧", git: "⎇", db: "🗄", container: "🐳", worktree: "🌳", stage: "🏁",
                   model: "🤖", step: "·", cleanup: "🧹", error: "⚠️", raw: "{}" };

// ---- the activity view: the run as steps. A summary on top (built by the script from step_start/step_end rows), then the
// timeline where every agent session is one collapsed step; its prompt, output and commands open on their own.
// A refresh rebuilds the list, so what the owner opened (tl.opened) is opened again and the scroll position is put back.

const STEP_ICON = { done: "✓", failed: "✕", running: "●" };
const LIVE_STATES = new Set(["running", "waiting", "usage_limit"]);

function money(c) { return c == null ? "" : "$" + Number(c).toFixed(2); }
function stepTone(s) { return s.failed ? "failed" : s.running ? "running" : /usage limit/.test(s.status || "") ? "limit" : "done"; }

function lazyText(tl, key, fetcher) {   // the text of one big file, fetched when its details are opened, kept for the next refresh
  const pre = el("pre", {}, tl.cache.has(key) ? tl.cache.get(key) : "loading…");
  if (!tl.cache.has(key)) fetcher().then((t) => { tl.cache.set(key, t || "(empty)"); pre.textContent = tl.cache.get(key); },
                                         (e) => { pre.textContent = e.message; });
  return pre;
}

// One collapsible block. `key` names it for the open/closed memory; `body()` builds the content only while it is open.
function fold(tl, key, summary, body, cls) {
  const d = el("details", { class: cls || null }, el("summary", {}, summary));
  const fill = () => { if (!d.querySelector(":scope > .fold-body")) d.append(el("div", { class: "fold-body" }, body())); };
  if (tl.opened.has(key)) { d.open = true; fill(); }
  d.addEventListener("toggle", () => {
    if (d.open) { tl.opened.add(key); fill(); } else tl.opened.delete(key);
  });
  return d;
}

function rowLine(tl, o) {
  const bad = o.kind === "error" || o.error === true || (o.exit_code != null && o.exit_code !== 0 && o.kind !== "model");
  const line = el("div", { class: `ev k-act-${o.kind}${bad ? " err" : ""}` },
    el("span", { class: "tm", title: o.ts ? when(o.ts) : "" }, clock(o.ts)),
    el("span", { class: "ki", title: o.kind }, ACT_ICON[o.kind] || "·"),
    el("span", { class: "tx" }, inlineCode(o.text || "")));
  if (o.more) line.append(fold(tl, "r:" + o.at, "details", () => [fullRow(tl, o)]));
  return line;
}

function fullRow(tl, o) {   // the whole row (command output, the agent's text), fetched by its place in the file
  return lazyText(tl, "row:" + o.at, async () => {
    const r = (await getJSON("/api/activity/row?" + q({ run: tl.folder, at: o.at }))).row;
    const out = [r.stdout_tail, r.stderr_tail].filter(Boolean).join("\n");
    const facts = Object.keys(r).filter((k) => !["ts", "kind", "text", "stdout_tail", "stderr_tail", "call_dir"].includes(k) && r[k] != null && r[k] !== "")
      .map((k) => `${k}: ${typeof r[k] === "string" ? r[k] : JSON.stringify(r[k])}`).join("\n");
    return facts + (out ? "\n\n" + out : "");
  });
}

function cmdsFold(tl, it) {
  const first = it.rows[0].at;
  const sum = [el("span", { class: "n" }, `${it.count} command${it.count === 1 ? "" : "s"}`),
               it.failed ? el("span", { class: "bad" }, `${it.failed} failed`) : null];
  return fold(tl, "c:" + first, sum, () => it.rows.map((r) => rowLine(tl, r)), "cmds" + (it.failed ? " has-bad" : ""));
}

function itemNode(tl, it) {
  if (it.type === "cmds") return it.count === 1 && !it.failed ? rowLine(tl, it.rows[0]) : cmdsFold(tl, it);
  if (it.type === "row") return rowLine(tl, it.row);
  return stepNode(tl, it);
}

function callParts(tl, s, c) {   // one model call of a step: its prompt, its output and the streamed events, each its own fold
  const base = c.call.split("/").pop();
  const part = (w, label) => fold(tl, `p:${s.id}:${base}:${w}`, label, () => [lazyText(tl, `call:${base}:${w}`,
    async () => (await getJSON("/api/activity/call?" + q({ run: tl.folder, call: base, file: w }))).text)], "part");
  const bits = [c.model, c.effort ? "effort " + c.effort : null, money(c.cost), c.seconds != null ? dur(c.seconds) : null].filter(Boolean).join(" · ");
  return [el("div", { class: "meta" }, bits), part("prompt", "Prompt"), part("response", "Output"), part("stream", "Streamed events")];
}

function stepNode(tl, s) {
  const tone = stepTone(s);
  const head = [el("span", { class: "st-ico" }, STEP_ICON[tone] || "⏳"), el("span", { class: "st-title" }, s.title),
                s.model ? el("span", { class: "st-model" }, s.model) : null,
                el("span", { class: "st-status" }, s.status || ""),
                s.seconds != null ? el("span", { class: "st-time" }, dur(s.seconds)) : null,
                s.cost != null ? el("span", { class: "st-cost" }, money(s.cost)) : null,
                s.running && s.last ? el("span", { class: "st-last" }, s.last) : s.result ? el("span", { class: "st-last" }, s.result) : null];
  return fold(tl, "s:" + s.id, head, () => {
    const out = [];
    for (const c of s.calls) if (c.call) out.push(...callParts(tl, s, c));
    if (s.result) out.push(el("p", { class: "st-result" }, s.result));
    if (!s.calls.length) out.push(el("p", { class: "meta" }, s.running ? "Its prompt and output appear here when the call ends." : "No model call was recorded for this step."));
    out.push(...s.items.map((it) => itemNode(tl, it)));
    return out;
  }, `step t-${tone}`);
}

function summaryCard(tl, data) {
  const r = (S.runs || []).find((x) => x.folder === tl.folder) || {};
  const t = data.totals || {};
  const card = el("div", { class: "sum-card" });
  const head = el("div", { class: "sum-head" }, statePill(r),
    el("span", { class: "sum-n" }, `${t.steps || 0} step${t.steps === 1 ? "" : "s"}${t.failed ? `, ${t.failed} failed` : ""}`),
    t.seconds != null ? el("span", { class: "sum-n" }, "total " + dur(t.seconds)) : null,
    t.cost != null ? el("span", { class: "sum-n" }, "cost " + money(t.cost)) : null);
  card.append(head);
  if (r.waiting_for) card.append(el("div", { class: "sum-wait" }, r.waiting_for));
  if (!(data.steps || []).length) { card.append(el("div", { class: "tl-note" }, "no steps recorded yet")); return card; }
  const tb = el("table", { class: "sum-table" }, el("thead", {}, el("tr", {}, ["Step", "Model", "Status", "Time", "Cost", "Result"].map((h) => el("th", {}, h)))));
  const body = el("tbody", {});
  for (const s of data.steps) {
    const tone = stepTone(s);
    body.append(el("tr", { class: "t-" + tone, tabindex: "0", title: "Show this step below", onclick: () => jumpToStep(tl, s.id) },
      el("td", {}, el("span", { class: "st-ico" }, STEP_ICON[tone] || "⏳"), " ", s.title), el("td", {}, s.model || ""),
      el("td", {}, s.status || ""), el("td", { class: "c-num" }, s.seconds != null ? dur(s.seconds) : ""),
      el("td", { class: "c-num" }, money(s.cost)), el("td", { class: "sum-res" }, s.result || "")));
  }
  tb.append(body);
  card.append(tb);
  return card;
}

function jumpToStep(tl, id) {
  tl.opened.add("s:" + id);
  renderSteps(tl);
  const s = [...tl.actList.querySelectorAll("details.step")].find((d) => tl.opened.has("s:" + id) && d.dataset.id === id);
  if (s) s.scrollIntoView({ block: "start" });
}

function renderSteps(tl) {   // from tl.data; keeps what is open and where the owner is scrolled to
  const data = tl.data;
  if (!data) return;
  const sc = tl.actList;
  const was = sc.scrollTop;
  tl.sum.replaceChildren(summaryCard(tl, data));
  const f = document.createDocumentFragment();
  for (const it of data.timeline) {
    const n = itemNode(tl, it);
    if (it.type === "step") n.dataset.id = it.id;
    f.append(n);
  }
  if (!data.timeline.length) f.append(el("div", { class: "tl-note" }, data.path ? "nothing recorded yet" : "no activity recorded for this run"));
  sc.replaceChildren(f);
  sc.scrollTop = tl.follow ? sc.scrollHeight : was;
}

async function refreshActivity(folder, full) {
  const tl = S.tl;
  if (!tl || tl.folder !== folder || !tl.activity) return;
  if (tl.actBusy) return;
  tl.actBusy = true;
  try {
    const r = await getJSON("/api/run/steps?" + q(full || tl.size == null ? { run: folder } : { run: folder, size: tl.size }));
    if (S.tl !== tl) return;
    if (r.unchanged) return;
    tl.data = r;
    tl.size = r.size;
    renderSteps(tl);
  } catch (e) {
    tl.actList.append(el("div", { class: "tl-note" }, "could not read the activity log: " + e.message));
  } finally { tl.actBusy = false; }
}
setInterval(() => {   // while the run is live, a changed log is read again every two seconds
  const tl = S.tl;
  if (S.mode === "runs" && tl && tl.activity && tl.folder === S.run && LIVE_STATES.has(tl.state)) refreshActivity(tl.folder, false);
}, 2000);

function stopTail() {
  if (S.tail) { S.tail.close(); S.tail = null; S.tailRun = null; }
  if (S.tl && S.tl.folder !== S.run) S.tl = null;
}

function startTail(r) {
  if (S.tailRun === r.folder && S.tail) return;
  stopTail();
  S.tailRun = r.folder;
  S.tail = new EventSource("/events?" + q({ tail: r.folder, token: TOKEN }));
  S.tail.addEventListener("log", () => refreshLog(r.folder, false));   // fires once on connect, then on each growth
}

function inlineCode(text) {   // `x` in a row's line becomes a code element; everything stays text nodes
  return String(text).split(/`([^`]+)`/).map((p, i) => (i % 2 ? el("code", {}, p) : p)).filter((p) => p !== "");
}

function clock(t) {
  if (!t) return "";
  const d = new Date(t);
  return isNaN(d) ? "" : d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false });
}

function firstLines(s, n) { const l = String(s || "").split("\n"); return l.slice(0, n).join("\n"); }

function evRow(ev) {
  const row = el("div", { class: `ev k-${ev.kind}${ev.sub ? " sub" : ""}${ev.error ? " err" : ""}` },
    el("span", { class: "tm", title: ev.t ? when(ev.t) : "" }, clock(ev.t)),
    el("span", { class: "ki", title: ev.kind }, ev.kind === "done" && ev.error ? "✖" : (KIND_ICON[ev.kind] || "·")),
    el("span", { class: "tx" }, inlineCode(ev.text)));
  if (ev.detail) row.append(el("details", {}, el("summary", {}, ev.kind === "say" ? "full message" :
                                 ev.kind === "agent" ? "its brief" : "more"), el("pre", {}, ev.detail)));
  return row;
}

function attachResult(row, ev, tool) {   // a tool's result joins its row: exit code, size, and the output behind a click
  const lines = ev.detail ? ev.detail.split("\n").length : 0;
  let words;
  if (tool === "Bash") words = (ev.exit != null ? `exit ${ev.exit}` : ev.error ? "failed" : "done") + (lines ? ` · ${lines} lines` : "");
  else if (ev.error) words = "error";
  else if (tool === "Read" || tool === "Grep" || tool === "Glob") words = lines ? `${lines} lines` : "nothing";
  else words = "ok";
  const bad = ev.error || (ev.exit != null && ev.exit !== 0);
  row.querySelector(".tx").append(el("span", { class: "res" + (bad ? " bad" : "") }, "→ " + words));
  if (bad) row.classList.add("err");
  if (!ev.detail) return;
  const show = tool === "Bash" || bad;
  if (show && lines <= 3) { row.append(el("pre", { class: "more", style: "grid-column: 3" }, ev.detail)); return; }
  if (show) row.append(el("pre", { class: "more", style: "grid-column: 3" }, firstLines(ev.detail, 3)));
  row.append(el("details", {}, el("summary", {}, show ? `all ${lines} lines` : "output"), el("pre", {}, ev.detail)));
}

function addEvents(tl, events) {
  const f = document.createDocumentFragment();
  for (const ev of events) {
    if (ev.kind === "result" && ev.ref && tl.tools.has(ev.ref)) {
      const [row, tool] = tl.tools.get(ev.ref);
      tl.tools.delete(ev.ref);
      attachResult(row, ev, tool);
      continue;
    }
    const row = evRow(ev);
    if (ev.id) tl.tools.set(ev.id, [row, ev.tool]);
    f.append(row);
    tl.rows++;
  }
  tl.list.append(f);
  while (tl.rows > MAX_ROWS && tl.list.firstChild) {   // only the newest rows stay on the page
    tl.list.firstChild.remove(); tl.rows--;
  }
  if (tl.tools.size > 500) for (const [k, [row]] of tl.tools) if (!row.isConnected) tl.tools.delete(k);
}

async function refreshLog(folder, full) {
  const tl = S.tl;
  if (!tl || tl.folder !== folder || tl.activity) return;
  if (tl.busy) { tl.again = true; return; }
  tl.busy = true;
  try {
    if (full) tl.offset = null;
    const params = { run: folder };
    if (tl.offset != null) params.offset = tl.offset;
    const grew = tl.offset != null;
    const r = await getJSON((tl.raw ? "/api/log?" : "/api/log/events?") + q(params));
    if (S.tl !== tl) return;
    if (!r.path) { tl.list.replaceChildren(el("div", { class: "tl-note" }, "no log yet")); tl.pre.textContent = "no log yet"; tl.offset = null; return; }
    if (grew && r.size > tl.offset && tl.quiet) { tl.quiet.base = 0; tl.quiet.at = Date.now(); tickClocks(); }
    if (tl.raw) {
      if (r.reset || full) tl.pre.textContent = r.text; else tl.pre.append(r.text);
      if (tl.pre.textContent.length > 400000) tl.pre.textContent = tl.pre.textContent.slice(-200000);
    } else {
      if (r.reset) {
        tl.list.replaceChildren(); tl.tools.clear(); tl.rows = 0;
        if (r.offset > 0 || r.dropped) tl.list.append(el("div", { class: "tl-note" },
          "Showing the latest part of the log" + (r.dropped ? ` (${r.dropped} older rows left out)` : "") + ". The raw log has everything."));
      } else if (r.dropped) tl.list.append(el("div", { class: "tl-note" }, `${r.dropped} rows skipped (the log moved fast)`));
      addEvents(tl, r.events);
      if (!tl.list.childElementCount) tl.list.append(el("div", { class: "tl-note" }, "nothing to show yet"));
    }
    tl.offset = r.size;
    const s = tl.raw ? tl.pre : tl.list;
    if (tl.follow) s.scrollTop = s.scrollHeight;
  } catch (e) {
    (tl.raw ? tl.pre : tl.list).append(el("div", { class: "tl-note" }, e.message));
  } finally {
    tl.busy = false;
    if (tl.again) { tl.again = false; refreshLog(folder, false); }
  }
}

// ---------------------------------------------------------------- live updates

async function editStale() {   // the open file changed on disk: a note only, unless it is our own save
  const ed = S.edit;
  try {
    const { hash } = await getFile(ed.path);
    if (S.edit === ed && hash !== ed.hash) { ed.stale = true; editorNotes(); }
  } catch { /* the note waits for the next change */ }
}

function listen() {
  const live = document.getElementById("live");
  const es = new EventSource("/events?" + q({ token: TOKEN }));
  es.onopen = () => { live.textContent = "live"; live.className = "live ok"; };
  es.onerror = () => { live.textContent = "reconnecting…"; live.className = "live down"; };
  es.addEventListener("change", (ev) => {
    const paths = JSON.parse(ev.data).paths;   // null: reload everything
    const touched = (p) => paths === null || paths.includes(p);
    loadTree();   // cheap: one listing of data/, and it keeps sizes and new or deleted files right
    if (S.mode === "files" && S.file && touched(S.file)) {
      if (S.edit && S.edit.path === S.file) editStale(); else showFile(true);
    }
    if (S.mode === "backlogs" && (paths === null || paths.some((p) => p.startsWith("plans/") || p.startsWith("backlog/")))) showBacklogs();
    if (S.mode === "runs" && (paths === null || paths.some((p) => p.startsWith("runs/")))) showRuns();
  });
}

window.addEventListener("hashchange", route);
loadTree().then(route);
listen();
