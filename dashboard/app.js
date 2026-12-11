// workboy dashboard page. The server sends raw files and JSON; this file renders them.
// Untrusted text (review files hold PR text other people wrote) only ever reaches the page as text nodes, or as
// Markdown rendered by marked with raw HTML escaped and then rebuilt node by node through an allowlist (sanitize).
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
            drafts: {}, rawView: false };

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

function q(params) { return new URLSearchParams(params).toString(); }

function decode(s) {   // null when the text is not valid percent-encoding (a bare "%" in a link)
  try { return decodeURIComponent(s); } catch { return null; }
}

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
      if (/^[a-z]+:/i.test(href) || href.startsWith("#") || href.startsWith("//")) { a.target = "_blank"; continue; }
      const target = joinPath(baseDir, href.split("#")[0]);   // a link to another file in data/ opens it here
      if (target === undefined) { inert(a); continue; }
      a.addEventListener("click", (ev) => { ev.preventDefault(); if (target) go("file", target); });
    } catch { inert(a); }
  }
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

// ---------------------------------------------------------------- navigation

function go(mode, arg) {
  location.hash = mode === "file" ? "file=" + encodeURIComponent(arg) : mode === "run" ? "run=" + encodeURIComponent(arg) : mode;
}

function route() {
  const h = location.hash.slice(1);
  if (h.startsWith("file=")) { S.mode = "files"; S.file = decode(h.slice(5)); S.rawView = false; }
  else if (h.startsWith("run=")) { S.mode = "runs"; S.run = decode(h.slice(4)); }
  else if (h === "runs") { S.mode = "runs"; S.run = null; }
  else S.mode = "files";
  document.getElementById("tab-files").classList.toggle("on", S.mode === "files");
  document.getElementById("tab-runs").classList.toggle("on", S.mode === "runs");
  document.getElementById("tree").classList.toggle("hidden", S.mode !== "files");
  if (S.mode === "files") { if (S.file) for (const d of dirsOf(S.file)) S.open.add(d); drawTree(); showFile(); }
  else showRuns();
}

function dirsOf(path) {
  const parts = path.split("/"), out = [];
  for (let i = 1; i < parts.length; i++) out.push(parts.slice(0, i).join("/"));
  return out;
}

// ---------------------------------------------------------------- file browser

async function loadTree() {
  try { S.files = await getJSON("/api/tree"); } catch (e) { S.files = []; }
  drawTree();
}

function drawTree() {
  const root = { dirs: new Map(), files: [] };
  for (const f of S.files) {
    const parts = f.path.split("/");
    let node = root;
    for (const p of parts.slice(0, -1)) {
      if (!node.dirs.has(p)) node.dirs.set(p, { dirs: new Map(), files: [] });
      node = node.dirs.get(p);
    }
    node.files.push(f.path);
  }
  const build = (node, prefix) => {
    const box = el("div");
    for (const [name, sub] of [...node.dirs.entries()].sort()) {
      const path = prefix ? prefix + "/" + name : name;
      const d = el("details", { open: S.open.has(path) }, el("summary", {}, name + "/"));
      d.addEventListener("toggle", () => { d.open ? S.open.add(path) : S.open.delete(path); });
      d.append(build(sub, path));
      box.append(d);
    }
    for (const path of node.files.sort()) {
      box.append(el("a", { href: "#file=" + encodeURIComponent(path), class: path === S.file ? "on" : null, title: path },
                    path.split("/").pop()));
    }
    return box;
  };
  const t = document.getElementById("tree");
  t.replaceChildren(build(root, ""));
}

async function showFile(keepScroll) {
  const view = document.getElementById("view");
  if (!S.file) {
    view.replaceChildren(el("p", {}, "Pick a file on the left. Markdown is shown rendered; it reloads when it changes."));
    return;
  }
  const path = S.file, scroll = view.scrollTop;
  let text;
  try { text = await getText("/api/file?" + q({ path })); }
  catch (e) { view.replaceChildren(el("p", { class: "err" }, `${path}: ${e.message}`)); return; }
  if (path !== S.file || S.mode !== "files") return;
  const isMd = /\.md$/i.test(path);
  const crumbs = el("div", { class: "crumbs" }, el("span", {}, path));
  if (isMd) crumbs.append(el("button", { onclick: () => { S.rawView = !S.rawView; showFile(true); } },
                             S.rawView ? "show rendered" : "show raw"));
  let body;
  if (isMd && !S.rawView) body = renderMarkdown(text, path.split("/").slice(0, -1).join("/"));
  else {
    if (/\.json$/i.test(path)) { try { text = JSON.stringify(JSON.parse(text), null, 2); } catch { /* shown as is */ } }
    body = el("pre", { class: "raw" }, text);
  }
  const parts = [crumbs];
  const m = path.match(REVIEW_RE);
  if (m && isMd && !S.rawView) parts.push(await reviewPanel(m[1], m[2], body));
  parts.push(body);
  if (path !== S.file || S.mode !== "files") return;
  view.replaceChildren(...parts);
  if (keepScroll) view.scrollTop = scroll;
}

// ---------------------------------------------------------------- review verdicts and posting

async function reviewPanel(key, name, body) {
  let info;
  try { info = await getJSON("/api/review?" + q({ key, name })); }
  catch (e) { return el("div", { class: "panel err" }, `verdict buttons unavailable: ${e.message}`); }
  const labels = new Map(info.labels.map((l) => [l.label, l]));
  for (const h of body.querySelectorAll("h2, h3, h4")) {
    const m = h.textContent.match(LABEL_RE);
    if (m && labels.has(m[1].toUpperCase())) h.after(verdictBox(key, name, labels.get(m[1].toUpperCase())));
  }
  const panel = el("div", { class: "panel" },
    el("strong", {}, "Verdicts"), el("ul", {}, info.summary.map((s) => el("li", {}, s))));
  const out = el("pre", { class: "raw", hidden: true });
  const confirmBox = el("div", { hidden: true });
  const typed = el("input", { type: "text", placeholder: "type yes to post", autocomplete: "off" });
  const postBtn = el("button", { disabled: true }, "Post to the PR");
  const msg = el("span", { class: "msg" });
  let hash = null;
  typed.addEventListener("input", () => { postBtn.disabled = typed.value.trim().toLowerCase() !== "yes" || !hash; });
  const previewBtn = el("button", { onclick: async () => {
    msg.textContent = "asking the PR host for the preview…"; confirmBox.hidden = true; hash = null;
    try {
      const r = await post("/api/review/preview", { key, name });
      out.hidden = false; out.textContent = r.text + (r.other ? "\n" + r.other : "");
      hash = r.hash; msg.textContent = r.can_post ? "read every comment above, then type yes" : "nothing to post";
      confirmBox.hidden = !r.can_post; typed.value = ""; postBtn.disabled = true;
    } catch (e) { msg.textContent = e.message; }
  } }, "Preview what would be posted");
  postBtn.addEventListener("click", async () => {
    postBtn.disabled = true; msg.textContent = "posting…";
    try {
      const r = await post("/api/review/post", { key, name, typed: typed.value, hash });
      out.textContent = r.text + (r.other ? "\n" + r.other : "");
      msg.textContent = r.posted ? "posted" : "nothing posted (see above)";
    } catch (e) { msg.textContent = e.message; }
    hash = null; confirmBox.hidden = true; typed.value = "";
  });
  confirmBox.append(typed, " ", postBtn);
  panel.append(el("div", {}, previewBtn, msg), out, confirmBox);
  return panel;
}

function verdictBox(key, name, l) {
  const draftKey = `${key}/${name}/${l.label}`;
  const reason = el("input", { type: "text", placeholder: "reason", value: S.drafts[draftKey] ?? l.reason ?? "" });
  reason.addEventListener("input", () => { S.drafts[draftKey] = reason.value; });
  const msg = el("span", { class: "msg" });
  const send = async (decision) => {
    msg.textContent = "saving…";
    try {
      const r = await post("/api/review/verdict", { key, name, label: l.label, decision, reason: reason.value });
      delete S.drafts[draftKey];
      msg.textContent = `saved: ${r.verdict.verdict}`;
    } catch (e) { msg.textContent = e.message; }
  };
  const words = { approve: "approved", reject: "rejected", pending: "no verdict yet", missing: "no Verdict line",
                  unreadable: "Verdict line unreadable" };
  return el("div", { class: "verdict" },
    el("span", { class: "now v-" + l.verdict }, `${l.label}: ${words[l.verdict] || l.verdict}`),
    reason, " ",
    el("button", { onclick: () => send("approve") }, "Approve"), " ",
    el("button", { onclick: () => send("reject") }, "Reject"), msg);
}

// ---------------------------------------------------------------- runs

async function loadRuns() {
  try { S.runs = await getJSON("/api/runs"); } catch (e) { S.runs = []; }
}

async function showRuns() {
  await loadRuns();
  if (S.mode !== "runs") return;
  const view = document.getElementById("view");
  const head = ["Repo", "Kind", "Ticket or PR", "Stage", "State", "Started", "Updated", "Cost", "Worktree"];
  const rows = S.runs.map((r) => el("tr", { class: r.folder === S.run ? "on" : null, onclick: () => go("run", r.folder) },
    el("td", {}, r.repo || ""), el("td", {}, r.kind || ""), el("td", {}, r.title || ""), el("td", {}, r.stage || ""),
    el("td", { class: "state-" + r.state }, r.error ? `unreadable: ${r.error}` : r.state_words),
    el("td", {}, when(r.started)), el("td", {}, when(r.updated)),
    el("td", {}, r.cost_usd != null ? "$" + Number(r.cost_usd).toFixed(2) : ""), el("td", {}, r.worktree || "")));
  const parts = [el("h2", {}, "Runs"),
    S.runs.length ? el("table", { class: "runs" }, el("thead", {}, el("tr", {}, head.map((h) => el("th", {}, h)))),
                       el("tbody", {}, rows))
                  : el("p", {}, "No runs in data/runs/ yet.")];
  const run = S.runs.find((r) => r.folder === S.run);
  if (run) parts.push(runDetail(run));
  else stopTail();
  view.replaceChildren(...parts);
  if (run) startTail(run);
}

function runDetail(r) {
  const msg = el("span", { class: "msg" });
  const act = async (action, extra) => {
    if (action === "stop" && !confirm(`Stop run ${r.id}? The running step may finish first.`)) return;
    msg.textContent = `${action}…`;
    try { const res = await post("/api/run/" + action, Object.assign({ run: r.folder }, extra || {})); msg.textContent = res.text.trim(); }
    catch (e) { msg.textContent = e.message; }
  };
  const box = el("div", { class: "panel" }, el("h3", {}, `${r.title} (${r.repo || "?"}, ${r.id})`));
  if (r.park_reason) box.append(el("p", {}, el("strong", {}, "Parked because: "), r.park_reason));
  if (r.waiting_question) box.append(el("p", {}, el("strong", {}, "Waiting for: "), r.waiting_question));
  if (r.resume_command) box.append(el("p", {}, "CLI: ", el("code", {}, r.resume_command)));
  const buttons = el("div");
  for (const a of r.actions.filter((a) => a !== "answer")) buttons.append(el("button", { onclick: () => act(a) }, a), " ");
  if (r.actions.includes("answer")) {
    const ta = el("textarea", { placeholder: "your answer to the question above" });
    buttons.append(ta, el("button", { onclick: () => act("answer", { text: ta.value }) }, "Send answer"));
  }
  if (!r.actions.length && r.kind === "review") buttons.append(el("p", { class: "msg" }, "A review run is driven by `workboy review`; its page is under reviews/ in Files."));
  box.append(buttons, msg, el("h4", {}, "Log of the current stage"),
             el("pre", { class: "log", id: "log" }, r.log ? "" : "no log yet"));
  return box;
}

function stopTail() {
  if (S.tail) { S.tail.close(); S.tail = null; S.tailRun = null; }
}

function startTail(r) {
  if (S.tailRun === r.folder && S.tail) { refreshLog(r.folder, true); return; }
  stopTail();
  S.logSize = null;
  S.tailRun = r.folder;
  S.tail = new EventSource("/events?" + q({ tail: r.folder, token: TOKEN }));
  S.tail.addEventListener("log", () => refreshLog(r.folder, false));
}

async function refreshLog(folder, full) {
  const pre = document.getElementById("log");
  if (!pre) return;
  try {
    const params = { run: folder };
    if (!full && S.logSize != null) params.offset = S.logSize;
    const r = await getJSON("/api/log?" + q(params));
    if (!r.path) { pre.textContent = "no log yet"; S.logSize = null; return; }
    const stick = pre.scrollTop + pre.clientHeight >= pre.scrollHeight - 20;
    if (r.reset || full) pre.textContent = r.text; else pre.append(r.text);
    if (pre.textContent.length > 400000) pre.textContent = pre.textContent.slice(-200000);
    S.logSize = r.size;
    if (stick) pre.scrollTop = pre.scrollHeight;
  } catch (e) { pre.textContent = e.message; }
}

// ---------------------------------------------------------------- live updates

function listen() {
  const live = document.getElementById("live");
  const es = new EventSource("/events?" + q({ token: TOKEN }));
  es.onopen = () => { live.textContent = "live"; live.className = "ok"; };
  es.onerror = () => { live.textContent = "reconnecting…"; live.className = "down"; };
  es.addEventListener("change", (ev) => {
    const paths = JSON.parse(ev.data).paths;   // null: reload everything
    const touched = (p) => paths === null || paths.includes(p);
    loadTree();   // cheap: one listing of data/, and it keeps sizes and new or deleted files right
    if (S.mode === "files" && S.file && touched(S.file)) showFile(true);
    if (S.mode === "runs" && (paths === null || paths.some((p) => p.startsWith("runs/")))) showRuns();
  });
}

window.addEventListener("hashchange", route);
loadTree().then(route);
listen();
