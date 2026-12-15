import { api } from "./api.js";
import { $, $$, esc, rwf, qty, toast, initTabs, fillSelect, matchClass, countUp, initAccordions, lockScroll, ic, acc, MEAL_ICON, KIND_ICON, focusIcon, confirmBox } from "./ui.js";
import { initCarousel } from "./carousel.js";
import { foodCard, articleCard, foodModalHTML, articleModalHTML, featuredHTML, kindIcon } from "./learn.js";
import { mountAllRotators, trackCards } from "./adrotator.js";
import { cardMedia, cardMediaClass, bindCardMedia, galleryHTML, bindGallery, adCard, adPlaceholder } from "./media.js";

const state = {
  meta: null,
  ingredients: [],
  profile: null,
  activeFocus: new Set(),
  version: null,
  learnMode: "foods", kind: "", learnQ: "", foodCount: 0,
  lastFocus: null,
  closestCarousel: null,
  f: { q: "", meal: "", max_cost: "", match: "", max_prep: "", max_kcal: "", cat: "", pantry: false, video: false, profile: false, uses: [], sort: "match" },
};

const SAVE_KEY = "nutrikits-filters";
const GROUPS = [
  { key: "max_cost", icon: "coin", title: "Estimated budget (what you still need)", opts: [["", "Any"], ["500", "≤ 500 RWF"], ["1000", "≤ 1,000"], ["2000", "≤ 2,000"], ["3000", "≤ 3,000"]] },
  { key: "match", icon: "basket", title: "How much I already have", opts: [["", "Any"], ["ready", "Nothing to buy"], ["missing2", "Up to 2 items missing"], ["half", "50%+ match"]] },
  { key: "max_prep", icon: "clock", title: "Prep time", opts: [["", "Any"], ["15", "≤ 15 min"], ["30", "≤ 30 min"], ["45", "≤ 45 min"]] },
  { key: "max_kcal", icon: "flame", title: "Calories per serving", opts: [["", "Any"], ["300", "≤ 300"], ["450", "≤ 450"], ["600", "≤ 600"]] },
];
const SORTS = [["match", "Best pantry match"], ["cost", "Lowest cost of what I need"], ["savings", "Biggest pantry savings"], ["total", "Lowest full price"],
  ["prep", "Quickest"], ["calories", "Fewest calories"], ["newest", "Newest"], ["title", "A to Z"]];
const AD_SLOTS = [4, 11]; // a sponsored card after the 4th and 11th meal, never more

const CAT_ICON = { veg: "carrot", fruit: "apple", grain: "wheat", legume: "bean", protein: "fish", dairy: "milk", pantry: "jar" };
const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
const setStat = (sel, n) => countUp($(sel), n);

/* ------------------------------------------------------------------ boot */
async function boot() {
  mountAllRotators();
  state.meta = await api.get("/api/meta/");
  const [ing, profile, pantry, foods] = await Promise.all([
    api.get("/api/ingredients/"), api.get("/api/profile/"), api.get("/api/pantry/"), api.get("/api/foods/"),
  ]);
  state.ingredients = ing.ingredients;
  state.profile = profile;
  state.foodCount = foods.foods.length;

  $("#who").textContent = state.meta.user.username;
  $("#hello").textContent = state.meta.user.username;
  setStat("#st-pantry", pantry.pantry.length);
  setStat("#st-learn", state.foodCount);

  restoreFilters();
  renderFocusChips();
  renderFilterUI();
  fillSelect($("#pantry-ingredient"), state.ingredients.map((i) => ({ value: i.id, label: `${i.name} (${i.unit})` })));
  renderProfileForm();
  syncFilterUI();
  state.closestCarousel = initCarousel($("#closest"));
  bindEvents();

  const show = initTabs((tab) => {
    if (tab === "pantry") loadPantry();
    if (tab === "learn") loadLearn();
    if (tab === "meals") loadRecipes();
  });
  show("meals");
  startLiveSync();

  const bar = $("#topbar");
  const onScroll = () => bar.classList.toggle("scrolled", window.scrollY > 8);
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });
}

/* ------------------------------------------------------------------ live sync
   Django has no push channel by default, so the portal polls a tiny version
   endpoint every 8s and reloads the menu when an admin publishes or edits. */
function startLiveSync() {
  const tick = async () => {
    try {
      const v = await api.get("/api/version/");
      const stamp = `${v.recipes}|${v.recipe_count}`;
      if (state.version && state.version !== stamp) {
        toast("The menu was just updated", "ok");
        if (!$("#tab-meals").hidden) loadRecipes();
      }
      state.version = stamp;
    } catch (_) { /* offline: try again next tick */ }
  };
  tick();
  setInterval(tick, 8000);
}

/* ------------------------------------------------------------------ filters (search, categories, budget, pantry) */
const DEFAULT_F = { ...state.f, uses: [] };

function saveFilters() {
  try { localStorage.setItem(SAVE_KEY, JSON.stringify({ f: state.f, focus: [...state.activeFocus] })); } catch (_) { /* private mode: fine */ }
}
function restoreFilters() {
  let saved = null;
  try { saved = JSON.parse(localStorage.getItem(SAVE_KEY) || "null"); } catch (_) { /* ignore */ }
  if (saved?.f) {
    for (const k of Object.keys(DEFAULT_F)) if (typeof saved.f[k] === typeof DEFAULT_F[k]) state.f[k] = saved.f[k];
    state.f.uses = (Array.isArray(saved.f.uses) ? saved.f.uses : []).filter((id) => state.ingredients.some((i) => i.id === id));
    if (!SORTS.some(([v]) => v === state.f.sort)) state.f.sort = "match";
    (saved.focus || []).filter((slug) => state.meta.focuses.some((f) => f.slug === slug)).forEach((slug) => state.activeFocus.add(slug));
  } else {
    state.f.profile = state.profile.focuses.length > 0; // first visit: start from the saved health profile
  }
}

function renderFilterUI() {
  fillSelect($("#sort"), SORTS.map(([value, label]) => ({ value, label })));
  $("#meal-pills").innerHTML = [
    `<button class="chip" data-meal="">All meals</button>`,
    ...state.meta.meal_types.map((m) => `<button class="chip" data-meal="${esc(m.value)}">${ic(MEAL_ICON[m.value] ?? "bowl")} ${esc(m.label)}</button>`),
    `<span class="sep" aria-hidden="true"></span>`,
    `<button class="chip" id="pantry-chip" aria-pressed="false" title="Only meals that use something you already have">${ic("basket")} Uses my pantry</button>`,
  ].join("");
  $("#f-groups").innerHTML = GROUPS.map((g) => `
    <div class="fgroup" data-key="${g.key}"><h4>${ic(g.icon)} ${esc(g.title)}</h4>
      <div class="seg">${g.opts.map(([v, l]) => `<button type="button" data-v="${esc(v)}">${esc(l)}</button>`).join("")}</div></div>`).join("");
  fillSelect($("#f-ing"), state.ingredients.map((i) => ({ value: i.id, label: i.kinyarwanda_name ? `${i.name} · ${i.kinyarwanda_name}` : i.name })), { placeholder: "Add an ingredient…" });
  fillSelect($("#f-cat"), state.meta.categories, { placeholder: "Any type" });
}

const ingName = (id) => state.ingredients.find((i) => i.id === id)?.name ?? "?";
const optLabel = (key, v) => GROUPS.find((g) => g.key === key).opts.find(([x]) => x === v)?.[1] ?? v;

/** Filters that live in the panel (plus the pantry chip): drives the badge and the removable chips. */
function panelFilters() {
  const f = state.f, out = [];
  GROUPS.forEach((g) => f[g.key] && out.push({ label: `${g.title.split(" (")[0]}: ${optLabel(g.key, f[g.key])}`, clear: () => (f[g.key] = "") }));
  if (f.cat) out.push({ label: `${state.meta.categories.find((c) => c.value === f.cat)?.label ?? f.cat}`, clear: () => (f.cat = "") });
  f.uses.forEach((id) => out.push({ label: `With ${ingName(id)}`, clear: () => (f.uses = f.uses.filter((x) => x !== id)) }));
  if (f.video) out.push({ label: "Has video", clear: () => (f.video = false) });
  if (f.profile) out.push({ label: "My health profile", clear: () => (f.profile = false) });
  if (f.pantry) out.push({ key: "pantry", label: "Uses my pantry", clear: () => (f.pantry = false) });
  return out;
}
const activeCount = () => panelFilters().length + (state.f.q.trim() ? 1 : 0) + (state.f.meal ? 1 : 0) + state.activeFocus.size;

function syncFilterUI() {
  const f = state.f;
  if ($("#search").value !== f.q) $("#search").value = f.q;
  $("#sort").value = f.sort;
  $$("#meal-pills [data-meal]").forEach((b) => { const on = b.dataset.meal === f.meal; b.classList.toggle("on", on); b.setAttribute("aria-pressed", String(on)); });
  $("#pantry-chip").classList.toggle("pantry-on", f.pantry);
  $("#pantry-chip").setAttribute("aria-pressed", String(f.pantry));
  $$("#f-groups .fgroup").forEach((g) => $$("button", g).forEach((b) => b.classList.toggle("on", b.dataset.v === f[g.dataset.key])));
  $("#f-cat").value = f.cat;
  $("#f-video").checked = f.video;
  $("#use-profile").checked = f.profile;
  $("#f-picked").innerHTML = f.uses.map((id) => `<span class="af">${esc(ingName(id))}<button type="button" data-unuse="${id}" aria-label="Remove ${esc(ingName(id))}">×</button></span>`).join("");
  $$("#focus-chips .chip").forEach((c) => { const on = state.activeFocus.has(c.dataset.slug); c.classList.toggle("on", on); c.setAttribute("aria-pressed", String(on)); });
  const n = panelFilters().filter((x) => x.key !== "pantry").length;
  $("#f-count").textContent = n; $("#f-count").hidden = n === 0;
}

function renderActiveFilters() {
  const list = panelFilters();
  const total = activeCount();
  $("#active-filters").innerHTML = total
    ? list.map((x, i) => `<span class="af">${esc(x.label)}<button type="button" data-clear="${i}" aria-label="Remove filter">×</button></span>`).join("") +
      `<span class="af clear"><button type="button" data-clear-all>Clear all</button></span>`
    : "";
}

function resetAllFilters() {
  Object.assign(state.f, { ...DEFAULT_F, uses: [], sort: state.f.sort });
  state.activeFocus.clear();
  changed();
}
function changed() { saveFilters(); syncFilterUI(); loadRecipes(); }

/* ------------------------------------------------------------------ meals */
function renderFocusChips() {
  $("#focus-chips").innerHTML = state.meta.focuses
    .map((f) => `<button class="chip ${state.activeFocus.has(f.slug) ? "on" : ""}" data-slug="${esc(f.slug)}" aria-pressed="${state.activeFocus.has(f.slug)}" title="${esc(f.description)}">${ic(focusIcon(f))} ${esc(f.name)}</button>`)
    .join("");
}

function queryString() {
  const f = state.f, p = new URLSearchParams();
  let focuses = [...state.activeFocus];
  if (f.profile) focuses = [...new Set([...focuses, ...state.profile.focuses])];
  if (focuses.length) p.set("focus", focuses.join(","));
  if (f.meal) p.set("meal", f.meal);
  if (f.q.trim()) p.set("q", f.q.trim());
  ["max_cost", "max_prep", "max_kcal", "cat"].forEach((k) => f[k] && p.set(k, f[k]));
  if (f.match === "ready") p.set("max_missing", "0");
  if (f.match === "missing2") p.set("max_missing", "2");
  if (f.match === "half") p.set("min_match", "50");
  if (f.pantry) p.set("pantry", "1");
  if (f.video) p.set("video", "1");
  if (f.uses.length) p.set("uses", f.uses.join(","));
  p.set("sort", f.sort);
  return p;
}

/** Pick up to n ads at random, favouring ads with a bigger weight. */
function weightedSample(ads, n) {
  const pool = [...ads], out = [];
  while (pool.length && out.length < n) {
    let r = Math.random() * pool.reduce((t, a) => t + (a.weight || 1), 0), k = 0;
    for (; k < pool.length - 1; k++) { r -= pool[k].weight || 1; if (r <= 0) break; }
    out.push(pool.splice(k, 1)[0]);
  }
  return out;
}

let loadSeq = 0;
async function loadRecipes() {
  const seq = ++loadSeq;
  const [{ recipes }, { ads, contact }] = await Promise.all([
    api.get(`/api/recipes/?${queryString()}`),
    api.get("/api/ads/?placement=portal").catch(() => ({ ads: [], contact: {} })),
    loadClosest(),
  ]);
  if (seq !== loadSeq) return; // a newer search already replaced this one
  $("#result-count").innerHTML = `<b>${recipes.length}</b> meal${recipes.length === 1 ? "" : "s"}${activeCount() ? " match your filters" : ""}`;
  renderActiveFilters();

  if (!recipes.length) {
    const needPantry = state.f.pantry || state.f.match;
    $("#recipes").innerHTML = `<div class="empty"><span class="big-e">${ic("search", "xl")}</span>No meals match these filters.<br>
      ${needPantry ? "You may need to add what you have to your pantry first.<br>" : "Try a bigger budget, or remove a health focus."}
      <p style="margin:.8rem 0 0"><button class="btn small primary" data-clear-all>Clear all filters</button></p></div>`;
    return;
  }
  // Sponsored cards sit inside the grid like meals do. With no sponsor, one quiet "Advertise here" card shows instead.
  const cards = recipes.map(recipeCard);
  const slots = weightedSample(ads, 2).map(adCard); // the banner at the top already shows "Advertise here" when there are no sponsors
  const at = AD_SLOTS.filter((n) => recipes.length >= Math.min(n, 3));
  slots.slice(0, at.length).forEach((html, k) => cards.splice(Math.min(at[k], cards.length) + k, 0, html));
  $("#recipes").innerHTML = cards.join("");
  bindCardMedia($("#recipes"), recipes);
  trackCards($("#recipes"));
}

/** The sliding row: meals needing the fewest extra ingredients. Always uses the whole menu, not the filters. */
async function loadClosest() {
  const { recipes } = await api.get("/api/recipes/?sort=match");
  const ready = recipes.filter((r) => r.missing_count === 0).length;
  setStat("#st-ready", ready);
  const near = recipes.filter((r) => r.missing_count <= 3).slice(0, 8);
  const box = $("#closest");
  box.hidden = near.length === 0;
  if (!near.length) return;
  $("#closest-title").textContent = ready ? "Ready to cook now" : "Closest to ready";
  $("#closest-track").innerHTML = near.map(recipeCard).join("");
  bindCardMedia($("#closest-track"), near);
  $("#closest-track").scrollLeft = 0;
  state.closestCarousel?.update();
}

function recipeCard(r, i = 0) {
  const tags = r.focuses.slice(0, 2).map((f) => `<span class="tag">${ic(focusIcon(f))} ${esc(f.name)}</span>`).join("");
  return `
  <article class="rcard recipe pop" style="--i:${Math.min(i, 12)}" data-id="${r.id}" tabindex="0" role="button" aria-label="Open ${esc(r.title)}">
    <div class="rmedia tone-${esc(r.meal_type)} ${cardMediaClass(r)}">
      ${cardMedia(r)}
      <span class="rtime">${ic("clock")} ${r.prep_minutes} min</span>
      ${r.missing_count === 0 ? `<span class="ready">${ic("check")} Ready to cook</span>` : ""}
    </div>
    <div class="rbody">
      <h3>${esc(r.title)}</h3>
      <div class="meta">${esc(cap(r.meal_type))} · ${r.calories_per_serving} kcal/serving</div>
      <div class="tags">${tags}</div>
      <div>
        <div class="match"><span>Pantry match</span><span>${r.match_percent}%</span></div>
        <div class="bar ${matchClass(r.match_percent)}"><span style="width:${r.match_percent}%"></span></div>
      </div>
      <div class="price">${r.missing_count === 0 ? "Nothing to buy" : `Need ${r.missing_count} item${r.missing_count > 1 ? "s" : ""} · about ${rwf(r.missing_cost_rwf)}`}
        ${r.savings_rwf > 0 ? `<s>${rwf(r.full_cost_rwf)}</s>` : ""}</div>
    </div>
  </article>`;
}

/* ------------------------------------------------------------------ gallery + video */
function videoHTML(r) {
  const player = r.video.type === "file"
    ? `<video controls preload="metadata" playsinline src="${esc(r.video.url)}">Your browser can't play this video.</video>`
    : `<iframe src="${esc(r.video.url)}" title="How to cook ${esc(r.title)}" loading="lazy" allowfullscreen
         allow="accelerometer; encrypted-media; gyroscope; picture-in-picture" referrerpolicy="strict-origin-when-cross-origin"></iframe>`;
  return `<div class="video-wrap">${player}</div>`;
}

const accItem = (key, icon, title, sub, inner, open) => acc(key, icon, title, sub, inner, open);

/* ------------------------------------------------------------------ recipe modal / shopping list */
async function openRecipe(id, servings, keepOpen) {
  const wasHidden = $("#modal").hidden;
  if (wasHidden) state.lastFocus = document.activeElement;
  const r = await api.get(`/api/recipes/${id}/${servings ? `?servings=${servings}` : ""}`);
  const open = new Set(keepOpen ?? ["list"]);

  const lines = r.lines.map((l) => `
    <div class="ing-line">
      <span>${esc(l.name)} ${l.kinyarwanda_name ? `<span class="muted tiny">(${esc(l.kinyarwanda_name)})</span>` : ""}
        ${l.food_id ? `<button class="info-btn" data-food="${l.food_id}" data-from="${id}" aria-label="About ${esc(l.name)}: benefits and cautions" title="Benefits and cautions">${ic("info")}</button>` : ""}</span>
      <span>${l.in_pantry ? `<span class="ok">${ic("check", "sm")} in pantry</span>`
        : `<span class="need">need ${qty(l.missing, l.unit)}</span> <span class="muted tiny">· ${rwf(l.cost_rwf)}</span>`}
        <span class="muted tiny"> / ${qty(l.needed, l.unit)} total</span></span>
    </div>`).join("");

  const shopping = `
    ${lines}
    <div class="summary">
      <div class="line"><span>Still needed (${r.missing_count})</span><span>~${rwf(r.missing_cost_rwf)}</span></div>
      <div class="line"><span>Saved by using your pantry</span><span>~${rwf(r.savings_rwf)}</span></div>
    </div>
    <p class="muted tiny" style="margin:.4rem 0 0">Estimated market prices. Real prices change by market and season.</p>
    ${r.missing_count ? `
    <div class="row" style="margin-top:.8rem">
      <button id="copy-list" class="btn grow">${ic("copy")} Copy list</button>
      <a id="wa-list" class="btn grow" target="_blank" rel="noopener">${ic("chat")} Send on WhatsApp</a>
      <button id="print-list" class="btn">${ic("print")} Print</button>
    </div>`
      : `<div class="alert" style="background:var(--mint);color:var(--green-dark)">You have everything. Time to cook!</div>`}`;

  const steps = `<ol class="steps">${r.instructions.map((s) => `<li><span>${esc(s)}</span></li>`).join("")}</ol>`;
  const untr = r.untranslated ? `<p class="untr-note">This recipe isn't translated yet. Showing English.</p>` : "";
  const note = `${untr}<div class="note"><b>Nutrition note:</b> ${esc(r.doctor_note)}</div>
    <p class="muted tiny" style="margin:.6rem 0 0">General guidance only. It does not replace your doctor's or dietitian's advice.</p>`;

  $("#modal-body").innerHTML = `
    ${galleryHTML(r)}
    <div class="mbody">
      <h2>${esc(r.title)}</h2>
      <p class="muted" style="margin:0">${esc(r.description)}</p>
      <div class="mchips">
        <span class="pill">${ic("clock")} ${r.prep_minutes} min</span><span class="pill">${ic("flame")} ${r.calories_per_serving} kcal/serving</span>
        ${r.focuses.map((f) => `<span class="pill blue">${ic(focusIcon(f))} ${esc(f.name)}</span>`).join("")}
      </div>
      <div style="display:flex;align-items:center;gap:.8rem;flex-wrap:wrap">
        <div class="stepper"><span><b>Servings</b></span>
          <button data-step="-1" aria-label="Fewer servings">−</button><b id="serv">${r.servings}</b><button data-step="1" aria-label="More servings">+</button></div>
        <span class="pill ${r.match_percent >= 70 ? "" : "warn"}">Pantry match ${r.match_percent}%</span>
      </div>
      <p class="safe-line">${ic("shield")} General guidance only. Follow your own doctor's or dietitian's plan, and check labels if you have allergies. Calories and quantities are estimates.</p>
      <div class="acc">
        ${accItem("list", "cart", "Your shopping list", r.missing_count ? `${r.missing_count} to buy` : "all in your pantry", shopping, open.has("list"))}
        ${r.video ? accItem("video", "play", "Watch how to cook it", "", videoHTML(r), open.has("video")) : ""}
        ${accItem("steps", "chef", "How to cook", `${r.instructions.length} steps`, steps, open.has("steps"))}
        ${accItem("note", "heart", "Nutrition note", "", note, open.has("note"))}
      </div>
    </div>`;
  $("#modal").hidden = false;
  lockScroll(true);
  initAccordions($("#modal-body"));
  if (wasHidden) $("#modal-close").focus({ preventScroll: true });

  bindGallery($("#modal-body"));

  $$("[data-step]", $("#modal-body")).forEach((b) =>
    b.addEventListener("click", () => {
      const next = Math.max(1, Math.min(20, r.servings + Number(b.dataset.step)));
      const keep = $$(".acc-item.open", $("#modal-body")).map((i) => i.dataset.key);
      openRecipe(id, next, keep);
    }));

  // Shopping list: you buy the ingredients yourself, wherever you like.
  const text = [`Shopping list: ${r.title} (${r.servings} serving${r.servings > 1 ? "s" : ""})`,
    ...r.lines.filter((l) => !l.in_pantry).map((l) => `- ${qty(l.missing, l.unit)} ${l.name}`),
    `Estimated cost: ${rwf(r.missing_cost_rwf)}`].join("\n");
  const wa = $("#wa-list");
  if (wa) wa.href = `https://wa.me/?text=${encodeURIComponent(text)}`;
  $("#copy-list")?.addEventListener("click", async () => {
    try { await navigator.clipboard.writeText(text); toast("List copied", "ok"); }
    catch (_) { toast("Couldn't copy. Use WhatsApp or Print instead", "err"); }
  });
  $("#print-list")?.addEventListener("click", () => window.print());
  $$("[data-food]", $("#modal-body")).forEach((b) => b.addEventListener("click", () => openFood(b.dataset.food, Number(b.dataset.from))));
}

function closeModal() {
  $("#modal").hidden = true;
  $("#modal-body").innerHTML = ""; // also stops any playing video
  lockScroll(false);
  state.lastFocus?.focus?.({ preventScroll: true });
}

/* ------------------------------------------------------------------ pantry */
async function loadPantry() {
  const { pantry } = await api.get("/api/pantry/");
  $("#st-pantry").textContent = pantry.length;
  if (!pantry.length) {
    $("#pantry-list").innerHTML = `<div class="empty"><span class="big-e">${ic("basket", "xl")}</span>Your pantry is empty.<br>Add what you have at home to see how much you can save.</div>`;
    return;
  }
  const groups = new Map();
  pantry.forEach((p) => {
    const key = p.ingredient.category_label;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(p);
  });
  let n = 0;
  $("#pantry-list").innerHTML = [...groups].map(([label, items]) => `
    <h3 style="font-size:1rem;margin:1.1rem 0 .5rem;color:var(--muted)">${esc(label)}</h3>
    <div class="pantry-grid">${items.map((p) => `
      <div class="ptile pop" style="--i:${Math.min(n++, 12)}" data-id="${p.ingredient.id}" data-qty="${p.quantity}" tabindex="0" role="button" aria-label="Edit ${esc(p.ingredient.name)}">
        <span class="pe c-${esc(p.ingredient.category)}" aria-hidden="true">${ic(CAT_ICON[p.ingredient.category] ?? "bowl")}</span>
        <div><b>${esc(p.ingredient.name)}</b><small>${esc(p.ingredient.kinyarwanda_name)}</small><br><span class="pill">${qty(p.quantity, p.ingredient.unit)}</span></div>
        <button class="rm" data-remove="${p.ingredient.id}" aria-label="Remove ${esc(p.ingredient.name)}">×</button>
      </div>`).join("")}</div>`).join("");
}

/* ------------------------------------------------------------------ learn */
function showModal(html) {
  if ($("#modal").hidden) state.lastFocus = document.activeElement;
  $("#modal-body").innerHTML = html;
  $("#modal").hidden = false;
  lockScroll(true);
  $("#modal").scrollTop = 0;
  $("#modal-close").focus({ preventScroll: true });
}

async function openFood(id, backRecipe) {
  const { food } = await api.get(`/api/foods/${id}/`);
  showModal(foodModalHTML(food, state.meta.food_kinds, backRecipe));
  const body = $("#modal-body");
  initAccordions(body);
  $("[data-back]", body)?.addEventListener("click", (e) => openRecipe(Number(e.currentTarget.dataset.back)));
  $$("[data-recipe]", body).forEach((b) => b.addEventListener("click", () => openRecipe(Number(b.dataset.recipe))));
}

async function openArticle(id) {
  const { article } = await api.get(`/api/articles/${id}/`);
  showModal(articleModalHTML(article));
}

function renderLearnControls() {
  const foods = state.learnMode === "foods";
  $$("#learn-mode button").forEach((b) => b.classList.toggle("on", b.dataset.mode === state.learnMode));
  $("#food-kinds").hidden = !foods;
  $(".learn-controls .searchbox").hidden = !foods;
  const all = state.allFoods ?? [];
  const tile = (value, label, icon, n) => `<button type="button" class="ktile tone-${value || "other"} ${state.kind === value ? "on" : ""}" data-kind="${value}" aria-pressed="${state.kind === value}">${ic(icon)}<b>${esc(label)}</b><small>${n}</small></button>`;
  $("#food-kinds").innerHTML = tile("", "All", "sparkle", all.length) +
    state.meta.food_kinds.map((k) => tile(k.value, k.label, kindIcon(k.value), all.filter((f) => f.kind === k.value).length)).join("");
}

async function loadLearn() {
  const [f, a, ads] = await Promise.all([
    api.get("/api/foods/"), api.get("/api/articles/"),
    api.get("/api/ads/?placement=learn").catch(() => ({ ads: [], contact: {} })),
  ]);
  state.allFoods = f.foods; state.allArticles = a.articles; state.learnAds = ads.ads;
  renderLearn();
}

function renderLearn() {
  renderLearnControls();
  const foods = state.learnMode === "foods";
  $("#foods").hidden = !foods;
  $("#guides").hidden = foods;
  const q = state.learnQ.trim().toLowerCase();
  const feat = $("#featured");
  const all = state.allFoods ?? [];
  const showFeat = foods && !q && !state.kind && all.length > 0;
  feat.hidden = !showFeat;
  if (showFeat) {
    const f = all[Math.floor(Date.now() / 864e5) % all.length];
    feat.className = `featured tone-${f.kind}`;
    feat.innerHTML = featuredHTML(f);
  }
  const items = foods
    ? all.filter((x) => (!state.kind || x.kind === state.kind) && (!q || `${x.name} ${x.kinyarwanda_name} ${x.summary} ${x.nutrients.join(" ")}`.toLowerCase().includes(q)))
    : state.allArticles ?? [];
  const cards = items.map((x, i) => (foods ? foodCard(x, i) : articleCard(x, i)));
  const target = $(foods ? "#foods" : "#guides");
  if (!cards.length) {
    target.innerHTML = `<div class="empty"><span class="big-e">${ic("search", "xl")}</span>Nothing found. Try another word, such as the Kinyarwanda name.</div>`;
    return;
  }
  const picked = weightedSample(state.learnAds ?? [], 1)[0];
  if (picked && cards.length >= 4) cards.splice(Math.min(6, cards.length), 0, adCard(picked));
  target.innerHTML = cards.join("");
  trackCards(target);
}

/* ------------------------------------------------------------------ profile */
function renderProfileForm() {
  $("#profile-focuses").innerHTML = state.meta.focuses.map((f) => `
    <label class="check"><input type="checkbox" value="${esc(f.slug)}" ${state.profile.focuses.includes(f.slug) ? "checked" : ""}> ${ic(focusIcon(f))} ${esc(f.name)}</label>`).join("");
  $("#p-allergies").value = state.profile.allergies;
}

/* ------------------------------------------------------------------ events */
function bindEvents() {
  $("#focus-chips").addEventListener("click", (e) => {
    const chip = e.target.closest(".chip");
    if (!chip) return;
    const slug = chip.dataset.slug;
    state.activeFocus.has(slug) ? state.activeFocus.delete(slug) : state.activeFocus.add(slug);
    changed();
  });
  $("#learn-mode").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) { state.learnMode = b.dataset.mode; renderLearn(); } });
  $("#food-kinds").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) { state.kind = state.kind === b.dataset.kind ? "" : b.dataset.kind; renderLearn(); } });
  let lt;
  $("#learn-search").addEventListener("input", () => { clearTimeout(lt); lt = setTimeout(() => { state.learnQ = $("#learn-search").value; renderLearn(); }, 200); });
  const openLearn = (e) => {
    const f = e.target.closest("[data-food]"), a = e.target.closest("[data-article]");
    if (f) openFood(f.dataset.food); else if (a) openArticle(a.dataset.article);
  };
  $("#tab-learn").addEventListener("click", openLearn);
  $("#tab-learn").addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { if (e.target.closest("[data-food],[data-article]")) { e.preventDefault(); openLearn(e); } } });
  let t;
  $("#search").addEventListener("input", () => { clearTimeout(t); t = setTimeout(() => { state.f.q = $("#search").value; changed(); }, 250); });
  $("#sort").addEventListener("change", () => { state.f.sort = $("#sort").value; changed(); });
  $("#meal-pills").addEventListener("click", (e) => {
    const b = e.target.closest(".chip");
    if (!b) return;
    if (b.id === "pantry-chip") state.f.pantry = !state.f.pantry;
    else state.f.meal = b.dataset.meal;
    changed();
  });
  $("#filters-toggle").addEventListener("click", () => {
    const panel = $("#filters-panel"), open = panel.hidden;
    panel.hidden = !open;
    $("#filters-toggle").setAttribute("aria-expanded", String(open));
  });
  $("#f-groups").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-v]");
    if (!b) return;
    state.f[b.closest(".fgroup").dataset.key] = b.dataset.v;
    changed();
  });
  $("#f-ing").addEventListener("change", () => {
    const id = Number($("#f-ing").value);
    if (id && !state.f.uses.includes(id)) state.f.uses = [...state.f.uses, id];
    $("#f-ing").value = "";
    changed();
  });
  $("#f-picked").addEventListener("click", (e) => {
    const b = e.target.closest("[data-unuse]");
    if (b) { state.f.uses = state.f.uses.filter((id) => id !== Number(b.dataset.unuse)); changed(); }
  });
  $("#f-cat").addEventListener("change", () => { state.f.cat = $("#f-cat").value; changed(); });
  $("#f-video").addEventListener("change", () => { state.f.video = $("#f-video").checked; changed(); });
  $("#use-profile").addEventListener("change", () => { state.f.profile = $("#use-profile").checked; changed(); });
  $("#active-filters").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.hasAttribute("data-clear-all")) return resetAllFilters();
    panelFilters()[Number(b.dataset.clear)]?.clear();
    changed();
  });
  document.addEventListener("click", (e) => { if (e.target.closest("#recipes [data-clear-all], #f-clear")) resetAllFilters(); });

  // One delegated handler for both the main grid and the sliding row
  const openFrom = (e) => { const c = e.target.closest(".recipe"); if (c) openRecipe(c.dataset.id); };
  ["#recipes", "#closest-track"].forEach((sel) => {
    $(sel).addEventListener("click", openFrom);
    $(sel).addEventListener("keydown", (e) => { if ((e.key === "Enter" || e.key === " ") && e.target.closest(".recipe")) { e.preventDefault(); openFrom(e); } });
  });

  $("#modal-close").addEventListener("click", closeModal);
  $("#modal").addEventListener("click", (e) => { if (e.target.id === "modal") closeModal(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("#modal").hidden) closeModal(); });

  const syncUnit = () => {
    const ing = state.ingredients.find((i) => i.id === Number($("#pantry-ingredient").value));
    $("#pantry-unit").textContent = ing ? ing.unit : "";
  };
  $("#pantry-ingredient").addEventListener("change", syncUnit);
  syncUnit();
  $("#pantry-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api.post("/api/pantry/", { ingredient_id: Number($("#pantry-ingredient").value), quantity: $("#pantry-qty").value });
      $("#pantry-qty").value = "";
      toast("Pantry updated", "ok");
      loadPantry();
    } catch (err) { toast(err.message, "err"); }
  });
  $("#pantry-list").addEventListener("click", async (e) => {
    const rm = e.target.closest("[data-remove]");
    if (rm) {
      e.stopPropagation();
      const name = (rm.getAttribute("aria-label") || "this item").replace(/^Remove /, "");
      if (!(await confirmBox({ title: "Remove from your pantry?", message: `${name} will be taken off your pantry list. You can add it back any time.`, confirmLabel: "Remove" }))) return;
      await api.del(`/api/pantry/${rm.dataset.remove}/`);
      toast("Removed from pantry");
      loadPantry();
      return;
    }
    const tile = e.target.closest(".ptile"); // tap a tile to edit it in the form
    if (tile) {
      $("#pantry-ingredient").value = tile.dataset.id;
      $("#pantry-qty").value = tile.dataset.qty;
      syncUnit();
      $("#pantry-qty").focus();
      $("#pantry-form").scrollIntoView({ behavior: "smooth", block: "center" });
    }
  });
  $("#pantry-list").addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target.classList.contains("ptile")) e.target.click(); });

  $("#profile-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      state.profile = await api.post("/api/profile/", {
        focuses: $$("#profile-focuses input:checked").map((i) => i.value),
        allergies: $("#p-allergies").value,
      });
      state.f.profile = state.profile.focuses.length > 0;
      saveFilters(); syncFilterUI();
      toast("Health profile saved", "ok");
    } catch (err) { toast(err.message, "err"); }
  });
}

boot().catch((e) => toast(e.message, "err"));
