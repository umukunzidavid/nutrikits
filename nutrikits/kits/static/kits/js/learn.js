// Learn section: foods (fruits, vegetables...) and short guides. Pure rendering helpers.
import { esc } from "./ui.js";

const KIND_EMOJI = { fruit: "🍎", vegetable: "🥬", grain: "🌾", legume: "🫘", protein: "🍗", dairy: "🥛", other: "🍯" };
export const kindEmoji = (k) => KIND_EMOJI[k] ?? "🥗";

const reviewTag = (by) => by
  ? `<span class="rev ok">✔ Reviewed by ${esc(by)}</span>`
  : `<span class="rev">Draft · pending expert review</span>`;

export function foodCard(f, i = 0) {
  return `<article class="fcard pop recipe-like" tabindex="0" role="button" data-food="${f.id}" style="--i:${Math.min(i, 10)}" aria-label="${esc(f.name)}: read more">
    <div class="fpic tone-${esc(f.kind)}">${f.photo ? `<img src="${esc(f.photo)}" alt="" loading="lazy">` : `<span aria-hidden="true">${esc(f.emoji)}</span>`}</div>
    <div class="fbody">
      <h3>${esc(f.name)}</h3>
      ${f.kinyarwanda_name ? `<small class="muted">${esc(f.kinyarwanda_name)}</small>` : ""}
      <p>${esc(f.summary)}</p>
      <div class="fchips">${f.nutrients.slice(0, 3).map((n) => `<span class="pill">${esc(n)}</span>`).join("")}</div>
      ${f.in_recipes ? `<small class="muted">🍲 Used in ${f.in_recipes} meal${f.in_recipes > 1 ? "s" : ""}</small>` : ""}
    </div></article>`;
}

export function articleCard(a, i = 0) {
  return `<article class="fcard acard pop" tabindex="0" role="button" data-article="${a.id}" style="--i:${Math.min(i, 10)}" aria-label="${esc(a.title)}: read">
    <div class="fpic tone-other"><span aria-hidden="true">${esc(a.emoji)}</span></div>
    <div class="fbody"><span class="ad-tag">${esc(a.category)}</span><h3>${esc(a.title)}</h3><p>${esc(a.summary)}</p></div></article>`;
}

const list = (items, cls) => `<ul class="info-list ${cls}">${items.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>`;

export function foodModalHTML(f, kinds, backRecipe) {
  const kind = kinds.find((k) => k.value === f.kind)?.label ?? "";
  return `<div class="mhead tone-${esc(f.kind)} food-head">
      ${f.photo ? `<img class="food-photo" src="${esc(f.photo)}" alt="${esc(f.name)}">` : `<span class="big-emoji" aria-hidden="true">${esc(f.emoji)}</span>`}
    </div>
    <div class="mbody">
      ${backRecipe ? `<button class="btn small ghost" data-back="${backRecipe}">← Back to the meal</button>` : ""}
      <h2>${esc(f.emoji)} ${esc(f.name)}</h2>
      <p class="muted" style="margin:0">${f.kinyarwanda_name ? `<b>${esc(f.kinyarwanda_name)}</b> · ` : ""}${esc(kind)}</p>
      ${f.untranslated ? `<p class="untr-note">This page isn't translated into Kinyarwanda yet. Showing English.</p>` : ""}
      <p>${esc(f.summary)}</p>
      ${f.nutrients.length ? `<div class="mchips">${f.nutrients.map((n) => `<span class="pill">${esc(n)}</span>`).join("")}</div>` : ""}
      ${f.benefits?.length ? `<h3 class="sech">✅ Benefits</h3>${list(f.benefits, "good")}` : ""}
      ${f.cautions?.length ? `<h3 class="sech">⚠️ Cautions and who should be careful</h3>${list(f.cautions, "warn")}` : ""}
      ${f.tips?.length ? `<h3 class="sech">💡 Tips</h3>${list(f.tips, "tip")}` : ""}
      ${f.recipes?.length ? `<h3 class="sech">🍲 Used in these meals</h3><div class="mchips">${f.recipes.map((r) => `<button class="pill linkpill" data-recipe="${r.id}">${esc(r.emoji)} ${esc(r.title)}</button>`).join("")}</div>` : ""}
      <p class="notice" style="margin:1rem 0 .4rem">⚕️ General information, not medical advice. If you have a health condition, allergy or take medicine, ask your doctor, nurse or dietitian what is right for you.</p>
      <p class="tiny muted" style="margin:0">${reviewTag(f.reviewed_by)}</p>
    </div>`;
}

/** Plain text body: one paragraph per line, "- " lines become bullets. */
export function renderBody(text) {
  const out = []; let ul = null;
  for (const raw of text.split("\n")) {
    const line = raw.trim();
    if (!line) continue;
    if (line.startsWith("- ")) { (ul ??= []).push(line.slice(2)); continue; }
    if (ul) { out.push(`<ul class="info-list good">${ul.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>`); ul = null; }
    out.push(`<p>${esc(line)}</p>`);
  }
  if (ul) out.push(`<ul class="info-list good">${ul.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>`);
  return out.join("");
}

export function articleModalHTML(a) {
  return `<div class="mhead tone-other food-head"><span class="big-emoji" aria-hidden="true">${esc(a.emoji)}</span></div>
    <div class="mbody"><span class="ad-tag">${esc(a.category)}</span><h2>${esc(a.title)}</h2>
      ${a.untranslated ? `<p class="untr-note">This page isn't translated into Kinyarwanda yet. Showing English.</p>` : ""}
      <p class="muted" style="margin:0 0 .6rem">${esc(a.summary)}</p>
      ${renderBody(a.body)}
      <p class="notice" style="margin:1rem 0 .4rem">⚕️ General information, not medical advice. Follow your own clinician's plan.</p>
      <p class="tiny muted" style="margin:0">${reviewTag(a.reviewed_by)}</p></div>`;
}
