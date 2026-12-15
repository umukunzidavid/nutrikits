/* Rotating sponsor banner.
   - Each ad gets a share of the time set by its weight (smooth weighted round-robin: a 60% ad shows about 6 turns in 10, evenly spread).
   - It is a calm banner, never a popup: it slides gently, pauses on hover or focus, has a pause button, and respects "reduce motion".
   - A view is counted only when the ad is really on screen. */
import { esc, ic } from "./ui.js";

const SLIDE_MS = 7000;
const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;

/* ---- report that an ad was seen (shared by the banner and the cards inside lists) ---- */
export function reportSeen(id) {
  const url = `/ad/${id}/seen/`;
  try { if (navigator.sendBeacon && navigator.sendBeacon(url)) return; } catch (_) {}
  fetch(url, { method: "POST", keepalive: true }).catch(() => {});
}

/** Count list cards (data-ad-id) once when at least half is visible. */
export function trackCards(root = document) {
  watchClips(root);
  if (!("IntersectionObserver" in window)) return;
  const io = new IntersectionObserver((entries) => {
    entries.forEach((en) => {
      if (en.isIntersecting && en.intersectionRatio >= 0.5) { reportSeen(en.target.dataset.adId); io.unobserve(en.target); }
    });
  }, { threshold: 0.5 });
  root.querySelectorAll("[data-ad-id]:not([data-ad-tracked])").forEach((el) => { el.dataset.adTracked = "1"; io.observe(el); });
}

/* A broken picture must never leave a blank hole: swap in the megaphone mark. */
document.addEventListener("error", (e) => {
  const t = e.target;
  if (t && t.tagName === "IMG" && t.hasAttribute("data-ad-img")) {
    const s = document.createElement("span");
    s.className = t.className + " ad-mark"; s.setAttribute("aria-hidden", "true"); s.innerHTML = ic("megaphone", "art");
    t.replaceWith(s);
  }
}, true);

/** Smooth weighted round-robin: returns a function giving the index of the next ad to show. */
export function picker(weights) {
  const total = weights.reduce((a, b) => a + b, 0) || 1;
  const cur = weights.map(() => 0);
  return () => {
    let best = 0;
    cur.forEach((_, i) => { cur[i] += weights[i]; if (cur[i] > cur[best]) best = i; });
    cur[best] -= total;
    return best;
  };
}

/** The picture, or a silent looping clip (with the picture as its poster) when the ad has a video. */
export function adMedia(ad, cls) {
  if (ad.video) {
    return `<video class="${cls} ad-vid" data-ad-vid src="${esc(ad.video)}" ${ad.image ? `poster="${esc(ad.image)}"` : ""} muted loop playsinline preload="metadata" aria-hidden="true"></video>`;
  }
  return ad.image
    ? `<img class="${cls}" data-ad-img src="${esc(ad.image)}" alt="" loading="lazy">`
    : `<span class="${cls} ad-mark" aria-hidden="true">${ic("megaphone", "art")}</span>`;
}

/** Play clips only while they are on screen (saves data and battery); never when the visitor prefers reduced motion. */
export function watchClips(root = document) {
  if (reduce || !("IntersectionObserver" in window)) return;
  const io = new IntersectionObserver((entries) => {
    entries.forEach((en) => {
      const v = en.target;
      if (en.isIntersecting && !v.closest(".adrot-slide:not(.on)")) v.play().catch(() => {}); else v.pause();
    });
  }, { threshold: 0.4 });
  root.querySelectorAll("video[data-ad-vid]:not([data-ad-watched])").forEach((v) => { v.dataset.adWatched = "1"; io.observe(v); });
}

function contactHTML(c) {
  const out = [];
  if (c.email) out.push(`<a class="contact-btn primary" href="mailto:${esc(c.email)}?subject=Advertising%20on%20NutriKits">${ic("mail")} Email us</a>`);
  if (c.whatsapp) out.push(`<a class="contact-btn" href="https://wa.me/${esc(c.whatsapp)}?text=Hello%2C%20I%20would%20like%20to%20advertise%20on%20NutriKits." target="_blank" rel="noopener">${ic("chat")} WhatsApp</a>`);
  if (!out.length) out.push(`<a class="contact-btn primary" href="/advertise/">Advertise here</a>`);
  return out.join("");
}

function slideHTML(ad) {
  const pic = adMedia(ad, ad.video ? "adrot-img adrot-vid" : "adrot-img");
  return `<a class="adrot-slide" href="${esc(ad.go)}" target="_blank" rel="sponsored noopener" data-i aria-label="Sponsored: ${esc(ad.headline)}">
    ${pic}
    <span class="adrot-copy"><span class="ad-tag">Sponsored · ${esc(ad.sponsor)}</span><b>${esc(ad.headline)}</b>${ad.text ? `<span>${esc(ad.text)}</span>` : ""}</span>
    <span class="adrot-cta">${esc(ad.cta_label)} ${ic("arrow", "sm")}</span></a>`;
}

function emptyHTML(contact) {
  return `<div class="adrot-slide adrot-empty" data-i>
    <span class="adrot-img ad-mark" aria-hidden="true">${ic("megaphone", "art")}</span>
    <span class="adrot-copy"><span class="ad-tag">Advertise here</span><b>Reach Rwandan home cooks</b><span>Put your shop, farm or health service in front of people planning their meals.</span></span>
    <span class="adrot-contact">${contactHTML(contact || {})}</span></div>`;
}

export async function mountRotator(host) {
  const placement = host.dataset.placement || "portal";
  let data = { ads: [], contact: {} };
  try { data = await (await fetch(`/api/ads/?placement=${placement}`)).json(); } catch (_) { return; }
  const ads = data.ads || [];
  host.innerHTML = `<section class="adrot" aria-label="Sponsored" aria-roledescription="carousel">
      <div class="adrot-stage">${ads.length ? ads.map(slideHTML).join("") : emptyHTML(data.contact)}</div>
      <div class="adrot-foot">
        <span class="adrot-dots">${ads.length > 1 ? ads.map((_, i) => `<button type="button" data-dot="${i}" aria-label="Show sponsor ${i + 1} of ${ads.length}"></button>`).join("") : ""}</span>
        ${ads.length > 1 ? `<button type="button" class="adrot-pause" aria-label="Pause rotation"><i class="pp pause"></i></button>` : ""}
        <span class="adrot-note">Not medical advice or a doctor's recommendation. <a href="/advertise/">Advertise here</a></span>
      </div>
      <i class="adrot-bar" aria-hidden="true"></i></section>`;
  const root = host.querySelector(".adrot");
  watchClips(root);
  const slides = [...root.querySelectorAll("[data-i]")];
  const dots = [...root.querySelectorAll("[data-dot]")];
  const bar = root.querySelector(".adrot-bar");
  const pause = root.querySelector(".adrot-pause");
  if (!ads.length) { root.classList.add("is-empty"); return; }

  const next = picker(ads.map((a) => Math.max(1, a.weight || 1)));
  let cur = -1, timer = null, held = false, userPaused = false, onScreen = false, counted = -1;
  let remaining = SLIDE_MS, startedAt = 0;   // time left on the current ad, so pausing and resuming carries on instead of restarting

  const countIfVisible = () => {
    if (cur >= 0 && onScreen && !document.hidden && counted !== cur + "@" + root.dataset.turn) {
      counted = cur + "@" + root.dataset.turn; reportSeen(ads[cur].id);
    }
  };
  const playClip = (i) => slides.forEach((s, k) => {
    const v = s.querySelector("video[data-ad-vid]");
    if (!v) return;
    if (k === i && onScreen && !reduce) v.play().catch(() => {}); else v.pause();
  });
  function show(i) {
    cur = i; remaining = SLIDE_MS; root.dataset.turn = String((+root.dataset.turn || 0) + 1);
    slides.forEach((s, k) => { s.classList.toggle("on", k === i); s.setAttribute("aria-hidden", k === i ? "false" : "true"); s.tabIndex = k === i ? 0 : -1; });
    dots.forEach((d, k) => d.classList.toggle("on", k === i));
    bar.style.animation = "none"; void bar.offsetWidth;
    if (!reduce && ads.length > 1) bar.style.animation = `adrot-fill ${SLIDE_MS}ms linear forwards`;
    playClip(i);
    countIfVisible();
  }
  /** Stop the clock and remember how much of this ad's time is left. */
  function freeze() {
    if (timer) { clearTimeout(timer); timer = null; remaining = Math.max(400, remaining - (performance.now() - startedAt)); }
    bar.style.animationPlayState = "paused";
  }
  /** Start (or carry on) the clock. Safe to call again while it is already running. */
  function schedule() {
    if (ads.length < 2 || held || userPaused || document.hidden || !onScreen) { freeze(); return; }
    if (timer) return;
    bar.style.animationPlayState = "running";
    startedAt = performance.now();
    timer = setTimeout(() => { timer = null; show(next()); schedule(); }, remaining);
  }
  const hold = (v) => { held = v; if (v) freeze(); else schedule(); };
  root.addEventListener("mouseenter", () => hold(true)); root.addEventListener("mouseleave", () => hold(false));
  root.addEventListener("focusin", () => hold(true)); root.addEventListener("focusout", () => hold(false));
  dots.forEach((d) => d.addEventListener("click", () => { freeze(); show(+d.dataset.dot); freeze(); schedule(); }));
  pause?.addEventListener("click", () => {
    userPaused = !userPaused; pause.classList.toggle("paused", userPaused); pause.setAttribute("aria-label", userPaused ? "Resume rotation" : "Pause rotation");
    if (userPaused) freeze(); else schedule();
  });
  document.addEventListener("visibilitychange", () => { if (document.hidden) { freeze(); playClip(-1); } else { countIfVisible(); playClip(cur); schedule(); } });
  new IntersectionObserver((en) => { onScreen = en[0].isIntersecting; if (onScreen) { countIfVisible(); playClip(cur); schedule(); } else { freeze(); playClip(-1); } }, { threshold: 0.4 }).observe(root);

  show(next());
}

export function mountAllRotators() { document.querySelectorAll("[data-ad-rotator]").forEach(mountRotator); }
