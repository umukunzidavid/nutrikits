// Recipe media: stacked photo slider, hover-to-play video previews, sponsored cards.
import { $, $$, esc, reduceMotion, ic, MEAL_ICON } from "./ui.js";
import { adMedia } from "./adrotator.js";
const mealArt = (r) => ic(MEAL_ICON[r.meal_type] ?? "bowl", "art");

const canHover = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
const saveData = !!navigator.connection?.saveData;

/** A pile of photos. The top one slides away to reveal the next; the one that left goes to the back. */
export class Stack {
  constructor(root, onChange) {
    this.root = root;
    this.imgs = $$(".ph", root);
    this.n = this.imgs.length;
    this.i = 0;
    this.busy = false;
    this.onChange = onChange;
    this.render();
  }
  pos(k) { const d = (k - this.i + this.n) % this.n; return d < 3 ? String(d) : "x"; }
  render(skip = null) {
    this.imgs.forEach((im, k) => { if (im !== skip) im.dataset.p = this.pos(k); });
    this.onChange?.(this.i, this.n);
  }
  /** Move to photo k. dir 1 = the top photo flies off to the right, -1 = the wanted photo flies back in from the left. */
  go(k, dir = 1) {
    if (this.n < 2 || this.busy || k === this.i) return;
    if (dir > 0) {
      const old = this.imgs[this.i];
      this.i = k;
      old.dataset.p = "outR";
      this.render(old);
      this.busy = true;
      setTimeout(() => {
        old.classList.add("snap");
        old.dataset.p = this.pos(this.imgs.indexOf(old));
        requestAnimationFrame(() => requestAnimationFrame(() => old.classList.remove("snap")));
        this.busy = false;
      }, reduceMotion ? 0 : 480);
    } else {
      const im = this.imgs[k];
      im.classList.add("snap");
      im.dataset.p = "outL";
      void im.offsetWidth;
      im.classList.remove("snap");
      this.i = k;
      this.render();
    }
  }
  next() { this.go((this.i + 1) % this.n, 1); }
  prev() { this.go((this.i - 1 + this.n) % this.n, -1); }
  reset() { // jump back to the first photo without animating
    if (this.i === 0) return;
    this.imgs.forEach((im) => im.classList.add("snap"));
    this.i = 0; this.busy = false;
    this.render();
    requestAnimationFrame(() => requestAnimationFrame(() => this.imgs.forEach((im) => im.classList.remove("snap"))));
  }
}

const stackImgs = (images, title) => images.slice(0, 8).map((im, k) =>
  `<img class="ph" data-p="${k < 3 ? k : "x"}" src="${esc(im.url)}" alt="${k === 0 ? esc(title) : ""}" loading="lazy" draggable="false">`).join("");

/** Inner HTML of a recipe card's picture area. */
export function cardMedia(r) {
  const n = r.images.length;
  let pic;
  if (n === 0) pic = `<span class="remoji" aria-hidden="true">${mealArt(r)}</span>`;
  else if (n === 1) pic = `<img src="${esc(r.images[0].url)}" alt="" loading="lazy">`;
  else pic = `<div class="stk">${stackImgs(r.images, r.title)}</div>`;
  const badges = [n > 1 ? `<span>${ic("camera", "sm")} ${n}</span>` : "", r.video ? `<span>${ic("play", "sm")} Video</span>` : ""].join("");
  return `${pic}
    ${badges ? `<div class="mbadges">${badges}</div>` : ""}
    ${n > 1 ? `<div class="sdots" aria-hidden="true">${r.images.slice(0, 5).map((_, k) => `<i class="${k === 0 ? "on" : ""}"></i>`).join("")}</div>` : ""}
    ${r.video && canHover ? `<span class="hvid-hint" aria-hidden="true">${ic("play")}</span>` : ""}`;
}
export const cardMediaClass = (r) => (r.images.length > 1 ? "stack" : "");

function previewVideo(video) {
  const wrap = document.createElement("div");
  wrap.className = "hvid";
  wrap.setAttribute("aria-hidden", "true");
  if (video.type === "file") {
    const v = document.createElement("video");
    v.muted = true; v.loop = true; v.playsInline = true; v.preload = "auto"; v.src = video.url;
    v.addEventListener("playing", () => wrap.classList.add("on"), { once: true });
    wrap.append(v);
    v.play().catch(() => wrap.remove());
  } else {
    const id = video.url.split("/").pop().split("?")[0];
    const q = video.url.includes("vimeo")
      ? "autoplay=1&muted=1&background=1&loop=1"
      : `autoplay=1&mute=1&controls=0&loop=1&playlist=${encodeURIComponent(id)}&playsinline=1&modestbranding=1&rel=0&disablekb=1`;
    const f = document.createElement("iframe");
    f.tabIndex = -1; f.allow = "autoplay; encrypted-media"; f.referrerPolicy = "strict-origin-when-cross-origin";
    f.addEventListener("load", () => setTimeout(() => wrap.classList.add("on"), 600), { once: true });
    f.src = `${video.url}${video.url.includes("?") ? "&" : "?"}${q}`;
    wrap.append(f);
  }
  return wrap;
}

/**
 * Hover behaviour for a list of recipe cards (mouse only; touch screens keep it quiet and cheap).
 * Photos: the pile slides every ~1.3 s while the pointer is over the card.
 * Video: after a short pause (so quick passes don't download anything) a muted loop fades in.
 */
export function bindCardMedia(root, recipes) {
  const byId = new Map(recipes.map((r) => [String(r.id), r]));
  $$(".recipe", root).forEach((card) => {
    const r = byId.get(card.dataset.id);
    const media = $(".rmedia", card);
    const stk = $(".stk", media);
    const dots = $$(".sdots i", media);
    const stack = stk ? new Stack(stk, (i) => dots.forEach((d, k) => d.classList.toggle("on", k === i % dots.length))) : null;
    if (r?.video) card.classList.add("has-video");
    if (!canHover || reduceMotion || !r) return;

    let tick = null, wait = null, vid = null;
    const stop = () => {
      clearTimeout(wait); clearInterval(tick); vid?.remove(); vid = null; stack?.reset();
    };
    card.addEventListener("mouseenter", () => {
      stop();
      if (r.video && !saveData) {
        wait = setTimeout(() => { vid = previewVideo(r.video); media.append(vid); }, 450);
      } else if (stack) {
        wait = setTimeout(() => { stack.next(); tick = setInterval(() => stack.next(), 1300); }, 350);
      }
    });
    card.addEventListener("mouseleave", stop);
    card.addEventListener("focusout", stop);
  });
}

/* ------------------------------------------------------------ modal gallery */
export function galleryHTML(r) {
  if (!r.images.length) return `<div class="mhead tone-${esc(r.meal_type)}"><span class="big-emoji" aria-hidden="true">${mealArt(r)}</span></div>`;
  const many = r.images.length > 1;
  const thumbs = many
    ? `<div class="thumbs">${r.images.map((i, n) =>
        `<img src="${esc(i.url)}" alt="Show photo ${n + 1}" data-k="${n}" class="${n === 0 ? "on" : ""}" loading="lazy">`).join("")}</div>` : "";
  return `<div class="gallery">
    <div class="gal-stage ${many ? "" : "single"}" aria-roledescription="carousel" aria-label="Photos of ${esc(r.title)}">
      <div class="stk">${stackImgs(r.images, r.title)}</div>
      ${many ? `<button class="gal-nav prev" aria-label="Previous photo">${ic("chev", "left")}</button><button class="gal-nav next" aria-label="Next photo">${ic("chev", "right")}</button>
      <span class="gal-count" aria-live="polite">1 / ${r.images.length}</span>` : ""}
    </div>${thumbs}</div>`;
}

export function bindGallery(root) {
  const stage = $(".gal-stage", root);
  if (!stage || stage.classList.contains("single")) return;
  const thumbs = $$(".thumbs img", root), count = $(".gal-count", root);
  const stack = new Stack($(".stk", stage), (i, n) => {
    thumbs.forEach((t, k) => t.classList.toggle("on", k === i));
    if (count) count.textContent = `${i + 1} / ${n}`;
    thumbs[i]?.scrollIntoView({ block: "nearest", inline: "nearest", behavior: reduceMotion ? "auto" : "smooth" });
  });
  $(".next", stage).addEventListener("click", () => stack.next());
  $(".prev", stage).addEventListener("click", () => stack.prev());
  thumbs.forEach((t) => t.addEventListener("click", () => { const k = Number(t.dataset.k); stack.go(k, k > stack.i ? 1 : -1); }));
  // swipe, and tap the top photo to flip to the next one
  let x0 = null;
  stage.addEventListener("pointerdown", (e) => { if (!e.target.closest(".gal-nav")) x0 = e.clientX; });
  stage.addEventListener("pointerup", (e) => {
    if (x0 === null) return;
    const dx = e.clientX - x0; x0 = null;
    if (Math.abs(dx) > 40) dx < 0 ? stack.next() : stack.prev();
    else if (e.target.classList.contains("ph")) stack.next();
  });
  stage.addEventListener("pointercancel", () => { x0 = null; });
  stage.tabIndex = 0;
  stage.addEventListener("keydown", (e) => {
    if (e.key === "ArrowRight") { e.preventDefault(); stack.next(); }
    if (e.key === "ArrowLeft") { e.preventDefault(); stack.prev(); }
  });
}

/* ------------------------------------------------------------ sponsored cards */
const trackClick = 'target="_blank" rel="sponsored noopener"';

export function adCard(ad) {
  return `<a class="rcard adcard pop" data-ad-id="${ad.id}" href="${esc(ad.go)}" ${trackClick} aria-label="Sponsored: ${esc(ad.headline)}">
    <div class="rmedia">${ad.video ? adMedia(ad, "ad-vid-fill") : ad.image ? `<img data-ad-img src="${esc(ad.image)}" alt="" loading="lazy">` : `<span class="remoji ad-mark-big" aria-hidden="true">${ic("megaphone", "art")}</span>`}</div>
    <div class="rbody">
      <span class="ad-tag">Sponsored · ${esc(ad.sponsor)}</span>
      <h3>${esc(ad.headline)}</h3>
      ${ad.text ? `<div class="meta">${esc(ad.text)}</div>` : ""}
      <p class="tiny muted">Not medical advice or a doctor's recommendation.</p>
      <span class="btn small primary">${esc(ad.cta_label)} ${ic("arrow", "sm")}</span>
    </div></a>`;
}

export function adPlaceholder(contact) {
  const links = [
    contact.email ? `<a class="contact-btn primary" href="mailto:${esc(contact.email)}?subject=Advertising%20on%20NutriKits">${ic("mail")} Email us</a>
      <span class="contact-addr">${esc(contact.email)}</span><button type="button" class="contact-btn" data-copy="${esc(contact.email)}">Copy email</button>` : "",
    contact.whatsapp ? `<a class="contact-btn" href="https://wa.me/${esc(contact.whatsapp)}?text=Hello%2C%20I%20would%20like%20to%20advertise%20on%20NutriKits." target="_blank" rel="noopener">${ic("chat")} WhatsApp</a>` : "",
    contact.phone ? `<a class="contact-btn" href="tel:${esc(contact.phone)}">${ic("phone")} ${esc(contact.phone)}</a>` : "",
  ].join("");
  return `<div class="rcard adcard ad-empty pop">
    <div class="rmedia"><span class="remoji ad-mark-big" aria-hidden="true">${ic("megaphone", "art")}</span></div>
    <div class="rbody">
      <span class="ad-tag">Advertise here</span>
      <h3>Reach Rwandan home cooks</h3>
      <div class="meta">Put your shop, farm or health service in front of people planning their meals.</div>
      <span class="contact-links">${links}</span>
    </div></div>`;
}
