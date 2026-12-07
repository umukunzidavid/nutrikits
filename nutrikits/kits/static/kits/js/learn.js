// Learn section: foods (fruit, vegetables...) and short guides. Pure rendering helpers.
import { esc, ic, acc, KIND_ICON } from "./ui.js";

export const kindIcon = (k) => KIND_ICON[k] ?? "jar";

const reviewTag = (by) => by
  ? `<span class="rev ok">${ic("check", "sm")} Reviewed by ${esc(by)}</span>`
  : `<span class="rev">Draft · pending expert review</span>`;

const art = (f, cls = "") => (f.photo ? `<img src="${esc(f.photo)}" alt="" loading="lazy">` : ic(kindIcon(f.kind), cls));

export function foodCard(f, i = 0) {
  const rich = f.nutrients.slice(0, 2).join(", ");
  return `<article class="fcard pop" tabindex="0" role="button" data-food="${f.id}" style="--i:${Math.min(i, 10)}" aria-label="${esc(f.name)}: read more">
    <div class="fpic tone-${esc(f.kind)}">${art(f)}</div>
    <div class="fbody">
      <h3>${esc(f.name)}</h3>
      ${f.kinyarwanda_name ? `<small class="muted">${esc(f.kinyarwanda_name)}</small>` : ""}
      <p>${esc(f.summary)}</p>
      ${rich ? `<div class="rich">Rich in ${esc(rich)}</div>` : ""}
      <div class="fmeta">
        ${f.n_benefits ? `<span>${ic("check")} ${f.n_benefits} benefits</span>` : ""}
        ${f.n_cautions ? `<span>${ic("warn")} Care points</span>` : ""}
        ${f.in_recipes ? `<span>${ic("bowl")} ${f.in_recipes} meal${f.in_recipes > 1 ? "s" : ""}</span>` : ""}
      </div>
    </div></article>`;
}

export function articleCard(a, i = 0) {
  return `<article class="fcard acard pop" tabindex="0" role="button" data-article="${a.id}" style="--i:${Math.min(i, 10)}" aria-label="${esc(a.title)}: read">
    <div class="fpic tone-other">${ic("book", "art")}</div>
    <div class="fbody"><span class="ad-tag">${esc(a.category)}</span><h3>${esc(a.title)}</h3><p>${esc(a.summary)}</p></div></article>`;
}

/** "Food of the day": the same food all day, a new one tomorrow. */
export function featuredHTML(f) {
  return `<div class="fart">${f.photo ? `<img src="${esc(f.photo)}" alt="" style="width:100%;height:100%;object-fit:cover;border-radius:24px">` : ic(kindIcon(f.kind), "art")}</div>
    <div><span class="flab">Food of the day</span><h3>${esc(f.name)}</h3>
    <p>${esc(f.summary)}</p><button class="btn small primary" data-food="${f.id}">Read more ${ic("arrow", "sm")}</button></div>`;
}

const list = (items, cls) => `<ul class="info-list ${cls}">${items.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>`;

export function foodModalHTML(f, kinds, backRecipe) {
  const kind = kinds.find((k) => k.value === f.kind)?.label ?? "";
  const sections = [
    f.benefits?.length ? acc("good", "check", "Benefits", `${f.benefits.length}`, list(f.benefits, "good"), true) : "",
    f.cautions?.length ? acc("care", "warn", "Cautions: who should be careful", "", list(f.cautions, "warn"), true) : "",
    f.tips?.length ? acc("tips", "bulb", "Tips", "", list(f.tips, "tip"), false) : "",
    f.recipes?.length ? acc("meals", "bowl", "Used in these meals", `${f.recipes.length}`,
      `<div class="mchips">${f.recipes.map((r) => `<button class="pill linkpill" data-recipe="${r.id}">${esc(r.title)}</button>`).join("")}</div>`, false) : "",
  ].join("");
  return `<div class="mhead tone-${esc(f.kind)} food-head">
      ${f.photo ? `<img class="food-photo" src="${esc(f.photo)}" alt="${esc(f.name)}">` : `<span class="big-emoji" aria-hidden="true">${ic(kindIcon(f.kind))}</span>`}
    </div>
    <div class="mbody">
      ${backRecipe ? `<button class="btn small ghost" data-back="${backRecipe}">← Back to the meal</button>` : ""}
      <h2>${esc(f.name)}</h2>
      <p class="muted" style="margin:0">${f.kinyarwanda_name ? `<b>${esc(f.kinyarwanda_name)}</b> · ` : ""}${esc(kind)}</p>
      ${f.untranslated ? `<p class="untr-note">This page isn't translated into Kinyarwanda yet. Showing English.</p>` : ""}
      <p>${esc(f.summary)}</p>
      ${f.nutrients.length ? `<div class="mchips">${f.nutrients.map((n) => `<span class="pill">${esc(n)}</span>`).join("")}</div>` : ""}
      <div class="acc">${sections}</div>
      <p class="safe-line">${ic("shield")} General information, not medical advice. If you have a health condition, allergy or take medicine, ask your doctor, nurse or dietitian what is right for you.</p>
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
  return `<div class="mhead tone-other food-head"><span class="big-emoji" aria-hidden="true">${ic("book")}</span></div>
    <div class="mbody"><span class="ad-tag">${esc(a.category)}</span><h2>${esc(a.title)}</h2>
      ${a.untranslated ? `<p class="untr-note">This page isn't translated into Kinyarwanda yet. Showing English.</p>` : ""}
      <p class="muted" style="margin:0 0 .6rem">${esc(a.summary)}</p>
      ${renderBody(a.body)}
      <p class="safe-line">${ic("shield")} General information, not medical advice. Follow your own clinician's plan.</p>
      <p class="tiny muted" style="margin:0">${reviewTag(a.reviewed_by)}</p></div>`;
}
