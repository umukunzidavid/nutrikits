// "Did you know?": Avoka the avocado shares a food fact. Prev/next, swipe, tap Avoka, and a new fact every 5 minutes.
// The current fact is kept in localStorage so every screen shows the same fact and the 5-minute clock keeps running between pages.
import { esc, ic } from "./ui.js";

const KEY = "nk_dyk";
const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Avoka: an avocado half with glasses, a leaf and a waving arm. Also saved as static/kits/avoka.svg. */
export const AVATAR = `<svg class="av" viewBox="0 0 120 120" role="img" aria-label="Avoka the avocado">
  <ellipse cx="60" cy="113" rx="28" ry="4" class="av-shadow"/>
  <g class="av-body">
    <path d="M60 14c23 0 37 27 37 56 0 24-16 40-37 40S23 94 23 70c0-29 14-56 37-56z" class="av-skin"/>
    <path d="M60 24c17 0 27 22 27 46 0 20-12 31-27 31S33 90 33 70c0-24 10-46 27-46z" class="av-flesh"/>
    <circle cx="60" cy="82" r="14" class="av-pit"/><path d="M52 77c2-3 5-4 8-4" class="av-shine"/>
    <path d="M60 14c-2-9 4-13 13-12 1 9-4 14-13 12z" class="av-leaf"/><path d="M60 14v6"/>
    <g class="av-eyes"><ellipse cx="49" cy="55" rx="3.6" ry="5" class="av-eye"/><ellipse cx="71" cy="55" rx="3.6" ry="5" class="av-eye"/></g>
    <circle cx="49" cy="55" r="9" class="av-glass"/><circle cx="71" cy="55" r="9" class="av-glass"/><path d="M58 55h4"/>
    <ellipse cx="40" cy="66" rx="4.5" ry="3" class="av-cheek"/><ellipse cx="80" cy="66" rx="4.5" ry="3" class="av-cheek"/>
    <path d="M53 65q7 7 14 0" class="av-smile"/>
    <ellipse cx="60" cy="68" rx="5" ry="4" class="av-mouth"/>
    <path d="M24 78q-11-1-14-10" class="av-arm"/><circle cx="9.500" cy="65.500" r="4.200" class="av-hand"/>
    <g class="av-wave"><path d="M96 76q12-3 15-17" class="av-arm"/><circle cx="111.500" cy="56" r="4.200" class="av-hand"/></g>
  </g></svg>`;

const mix = (id) => { let x = (id * 2654435761) >>> 0; x ^= x >>> 15; return x; };  // stable, shuffled-looking order

let facts = [], state = null, timer = null, interval = 300000;
const hosts = new Set();

const load = () => { try { return JSON.parse(localStorage.getItem(KEY)); } catch { return null; } };
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch {} };

function sync() {
  const n = facts.length, now = Date.now();
  state = load();
  if (!state || typeof state.i !== "number" || !state.at || state.at > now) state = { i: Math.floor(Math.random() * n), at: now };
  const steps = Math.floor((now - state.at) / interval);
  if (steps > 0) { state.i += steps; state.at += steps * interval; }
  state.i = ((state.i % n) + n) % n;
  save();
}

function go(delta, manual) {
  const n = facts.length;
  state.i = (((state.i + delta) % n) + n) % n;
  state.at = Date.now();
  save();
  hosts.forEach((h) => paint(h, true));
  schedule();
}

function schedule() {
  clearTimeout(timer);
  timer = setTimeout(() => go(1), Math.max(1000, state.at + interval - Date.now()));
}

function paint(h, animate) {
  const f = facts[state.i];
  const text = h.querySelector(".dyk-text");
  h.querySelector(".dyk-cat").textContent = f.label;
  h.querySelector(".dyk-count").textContent = `${state.i + 1} / ${facts.length}`;
  const bar = h.querySelector(".dyk-bar i");
  bar.style.animation = "none"; void bar.offsetWidth;
  if (!reduce) bar.style.animation = `dykbar ${interval}ms linear ${-(Date.now() - state.at)}ms forwards`;
  text.textContent = f.text;
  if (animate && !reduce) {
    h.classList.remove("talking", "swap"); void h.offsetWidth;
    h.classList.add("talking", "swap");
    clearTimeout(h._t); h._t = setTimeout(() => h.classList.remove("talking"), 1600);
  }
}

function build(h) {
  h.classList.add("dyk");
  h.setAttribute("role", "group"); h.setAttribute("aria-roledescription", "carousel"); h.setAttribute("aria-label", "Did you know?");
  h.innerHTML = `
    <button type="button" class="dyk-av" data-dyk-next title="Tap Avoka for another fact" aria-label="Next fact">${AVATAR}</button>
    <div class="dyk-bubble" tabindex="0">
      <div class="dyk-top"><span class="dyk-tag">${ic("bulb")} Did you know?</span><span class="dyk-cat"></span></div>
      <p class="dyk-text" aria-live="polite"></p>
      <div class="dyk-foot"><span class="dyk-count"></span><span class="dyk-bar" aria-hidden="true"><i></i></span>
        <span class="dyk-ctl"><button type="button" class="car-btn" data-dyk-prev aria-label="Previous fact">${ic("chev", "left")}</button><button type="button" class="car-btn" data-dyk-next aria-label="Next fact">${ic("chev", "right")}</button></span></div>
    </div>`;
  h.addEventListener("click", (e) => {
    if (e.target.closest("[data-dyk-prev]")) go(-1, true);
    else if (e.target.closest("[data-dyk-next]")) go(1, true);
  });
  h.addEventListener("keydown", (e) => { if (e.key === "ArrowRight") go(1, true); else if (e.key === "ArrowLeft") go(-1, true); });
  let x0 = null;
  h.addEventListener("touchstart", (e) => { x0 = e.touches[0].clientX; }, { passive: true });
  h.addEventListener("touchend", (e) => { if (x0 === null) return; const dx = e.changedTouches[0].clientX - x0; x0 = null; if (Math.abs(dx) > 45) go(dx < 0 ? 1 : -1, true); });
  hosts.add(h);
}

async function init() {
  const els = [...document.querySelectorAll("[data-dyk]")];
  if (!els.length) return;
  try {
    const r = await fetch("/api/facts/", { credentials: "same-origin" });
    const d = await r.json();
    interval = d.interval_ms || interval;
    facts = d.facts.sort((a, b) => mix(a.id) - mix(b.id));
  } catch { facts = []; }
  if (!facts.length) { els.forEach((e) => e.remove()); return; }
  sync();
  els.forEach((h) => { build(h); paint(h, false); });
  schedule();
  document.addEventListener("visibilitychange", () => { if (!document.hidden) { sync(); hosts.forEach((h) => paint(h, false)); schedule(); } });
  addEventListener("storage", (e) => { if (e.key === KEY) { sync(); hosts.forEach((h) => paint(h, true)); schedule(); } });
}
if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
