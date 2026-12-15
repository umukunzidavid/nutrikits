// Small shared UI helpers: DOM, formatting, toasts, tabs, accordions, count-up.
export const $ = (sel, root = document) => root.querySelector(sel);
export const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
export const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

export function esc(value) {
  const d = document.createElement("div");
  d.textContent = value ?? "";
  return d.innerHTML;
}

export const rwf = (n) => `${Math.round(n).toLocaleString("en-RW")} RWF`;
export const qty = (n, unit) => (unit === "pc" ? `${+n.toFixed(2)} pc` : `${+n.toFixed(1)} ${unit}`);

export function toast(message, kind = "") {
  const el = document.createElement("div");
  el.className = `toast ${kind}`;
  el.textContent = message;
  $("#toasts").append(el);
  setTimeout(() => el.remove(), 3500);
}

export function initTabs(onChange) {
  const buttons = $$("#tabs button");
  const show = (name) => {
    buttons.forEach((b) => b.classList.toggle("active", b.dataset.tab === name));
    $$(".tab").forEach((t) => {
      const on = t.id === `tab-${name}`;
      t.hidden = !on;
      if (on && !reduceMotion) { t.classList.remove("swap"); void t.offsetWidth; t.classList.add("swap"); }
    });
    onChange?.(name);
  };
  buttons.forEach((b) => b.addEventListener("click", () => { show(b.dataset.tab); window.scrollTo({ top: 0, behavior: "smooth" }); }));
  return show;
}

export function fillSelect(select, options, { placeholder } = {}) {
  select.innerHTML = (placeholder ? `<option value="">${esc(placeholder)}</option>` : "") +
    options.map((o) => `<option value="${esc(String(o.value))}">${esc(o.label)}</option>`).join("");
}

export const matchClass = (p) => (p >= 70 ? "" : p >= 40 ? "mid" : "low");

/** Animate a number from 0 to `target`. `format` turns the number into display text. */
export function countUp(el, target, format = (n) => String(n)) {
  if (!Number.isFinite(target)) return;
  if (reduceMotion || target === 0) { el.textContent = format(target); return; }
  const t0 = performance.now(), dur = 1000;
  const tick = (t) => {
    const p = Math.min((t - t0) / dur, 1);
    el.textContent = format(Math.round(target * (1 - Math.pow(1 - p, 3))));
    if (p < 1) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}

/** Expandable sections. Markup: .acc-item[data-key] > button.acc-q + .acc-a > .acc-in */
export function initAccordions(root, { single = false } = {}) {
  $$(".acc-q", root).forEach((btn) => btn.addEventListener("click", () => {
    const item = btn.closest(".acc-item");
    const open = !item.classList.contains("open");
    if (single) $$(".acc-item.open", root).forEach((i) => { i.classList.remove("open"); $(".acc-q", i).setAttribute("aria-expanded", "false"); });
    item.classList.toggle("open", open);
    btn.setAttribute("aria-expanded", String(open));
  }));
}

/** Prevent the page behind a modal from scrolling. */
export const lockScroll = (on) => document.body.classList.toggle("no-scroll", on);

/** Illustrated icon from the sprite in _icons.html. */
export const ic = (name, cls = "") => `<svg class="ic ${cls}" aria-hidden="true"><use href="#i-${name}"/></svg>`;
export const KIND_ICON = { fruit: "apple", vegetable: "carrot", grain: "wheat", legume: "bean", protein: "fish", dairy: "milk", other: "jar" };
export const MEAL_ICON = { breakfast: "sunrise", lunch: "bowl", dinner: "moon", snack: "apple" };
/** Pick a friendly icon for a health focus from its name. */
export function focusIcon(f) {
  if (f.icon_name) return f.icon_name;
  const n = `${f.slug || ""} ${f.name || ""}`.toLowerCase();
  const map = [["diabet|sugar", "drop"], ["pressure|hyper|heart|cardio|salt", "heart"], ["weight|loss", "scale"], ["muscle|protein|athlet", "muscle"], ["pregnan|mother|baby|child", "baby"], ["anaem|anemi|iron|blood", "drop"], ["gluten|allerg|vegan|vegetarian", "sprout"]];
  for (const [rx, icon] of map) if (new RegExp(rx).test(n)) return icon;
  return "leaf";
}

/** One expander: <button.acc-q> + panel. Wire up with initAccordions(root). */
export const acc = (key, icon, title, sub, inner, open = false) => `
  <div class="acc-item ${open ? "open" : ""}" data-key="${key}">
    <button class="acc-q" aria-expanded="${open}"><span>${icon ? ic(icon) : ""}${esc(title)}${sub ? ` <span class="muted tiny">· ${esc(sub)}</span>` : ""}</span><i class="plus" aria-hidden="true">+</i></button>
    <div class="acc-a"><div class="acc-in">${inner}</div></div>
  </div>`;

/** A calm "are you sure?" box for anything that deletes or cannot be undone. Resolves true only on an explicit confirm.
 *  Cancel is focused first, so pressing Enter by accident never deletes. Esc, the backdrop and Cancel all say no. */
export function confirmBox({ title = "Are you sure?", message = "", confirmLabel = "Delete", cancelLabel = "Keep it", danger = true } = {}) {
  return new Promise((resolve) => {
    const prev = document.activeElement;
    const wrap = document.createElement("div");
    wrap.className = "modal confirm-modal";
    wrap.innerHTML = `<div class="modal-card confirm-card" role="alertdialog" aria-modal="true" aria-labelledby="cf-t" aria-describedby="cf-m">
      <span class="cf-ico ${danger ? "danger" : ""}">${ic(danger ? "warn" : "shield")}</span>
      <h3 id="cf-t">${esc(title)}</h3>
      <p id="cf-m">${esc(message)}</p>
      <div class="cf-actions">
        <button type="button" class="btn" data-cf="no">${esc(cancelLabel)}</button>
        <button type="button" class="btn ${danger ? "danger" : "primary"}" data-cf="yes">${esc(confirmLabel)}</button>
      </div></div>`;
    document.body.appendChild(wrap);
    lockScroll(true);
    const done = (v) => {
      document.removeEventListener("keydown", onKey, true);
      wrap.remove(); lockScroll(false);
      prev && prev.focus && prev.focus();
      resolve(v);
    };
    const onKey = (e) => {
      if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); done(false); }
      if (e.key === "Tab") {   // keep focus inside the box
        const b = [...wrap.querySelectorAll("button")];
        const i = b.indexOf(document.activeElement);
        e.preventDefault(); b[(i + (e.shiftKey ? b.length - 1 : 1)) % b.length].focus();
      }
    };
    document.addEventListener("keydown", onKey, true);
    wrap.addEventListener("click", (e) => {
      if (e.target === wrap) return done(false);
      const b = e.target.closest("[data-cf]");
      if (b) done(b.dataset.cf === "yes");
    });
    wrap.querySelector('[data-cf="no"]').focus();
  });
}
