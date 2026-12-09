/* Client-side interface translation. Loaded when the page language has a dictionary in lang/<code>.js.
   Server content (recipes, foods, guides) is already localised by the API. This file translates the interface text. */
(function () {
  const D = window.NK_LANGS && window.NK_LANGS[document.documentElement.lang]; if (!D) return;
  const words = D.words, patterns = D.patterns, parts = D.parts;
  // UI text no longer carries emoji, so also register every entry without its leading emoji/symbols.
  const lead = /^[^\p{L}\p{N}"']+\s*/u;
  for (const k of Object.keys(words)) { const a = k.replace(lead, ""), b = String(words[k]).replace(lead, ""); if (a && a !== k && !(a in words)) words[a] = b; }
  const SKIP = new Set(["SCRIPT", "STYLE", "NOSCRIPT", "TEXTAREA", "CODE"]);
  const ATTRS = ["placeholder", "aria-label", "title", "alt"];
  const cache = new Map();

  function tr(s) {
    const key = s.replace(/\s+/g, " ").trim();
    if (!key) return null;
    if (cache.has(key)) return cache.get(key);
    let out = words[key] || undefined; // an empty entry means "not translated yet"
    if (out === undefined) for (const [re, rep] of patterns) { if (re.test(key)) { out = key.replace(re, rep); break; } }
    if (out === undefined && /\d/.test(key) && parts) { const t = parts.reduce((a, [re, r]) => a.replace(re, r), key); if (t !== key) out = t; }
    if (out === undefined) { // leading emoji/symbol: translate the rest
      const m = key.match(/^([^\p{L}\p{N}"']+)\s+(.+)$/u);
      if (m && words[m[2]]) out = m[1] + " " + words[m[2]];
    }
    cache.set(key, out === undefined ? null : out);
    return out === undefined ? null : out;
  }
  function text(node) {
    const raw = node.nodeValue, t = tr(raw);
    if (t && t !== raw.trim()) node.nodeValue = raw.replace(raw.trim(), t);
  }
  function attrs(el) {
    for (const a of ATTRS) {
      const v = el.getAttribute && el.getAttribute(a); if (!v) continue;
      const t = tr(v); if (t) el.setAttribute(a, t);
    }
  }
  function walk(root) {
    if (root.nodeType === 3) { if (!SKIP.has(root.parentElement && root.parentElement.tagName)) text(root); return; }
    if (root.nodeType !== 1 || SKIP.has(root.tagName) || root.closest("[data-notr]")) return;
    attrs(root);
    const w = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
    let n; const nodes = [];
    while ((n = w.nextNode())) nodes.push(n);
    for (const x of nodes) {
      if (x.nodeType === 3) { const p = x.parentElement; if (p && !SKIP.has(p.tagName) && !p.closest("[data-notr]")) text(x); }
      else if (!SKIP.has(x.tagName)) attrs(x);
    }
  }
  let busy = false;
  function start() {
    walk(document.body);
    if (document.title) { const t = tr(document.title); if (t) document.title = t; }
    new MutationObserver(muts => {
      if (busy) return; busy = true;
      try {
        for (const m of muts) {
          if (m.type === "characterData") walk(m.target);
          else if (m.type === "attributes") attrs(m.target);
          else m.addedNodes.forEach(walk);
        }
      } finally { busy = false; }
    }).observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS });
  }
  window.NK_tr = tr;
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
