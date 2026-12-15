/* Staff pages for Learn content: foods, guides and "Did you know?" facts.
   The form is built from the description the server sends, so a new field on the server appears here by itself. */
import { api } from "./api.js";
import { $, esc, toast, confirmBox, ic } from "./ui.js";

let kind = "foods", data = null, editing = null, filter = "";
const KIND_TABS = [["foods", "Foods"], ["guides", "Guides"], ["facts", "Did you know?"]];

const input = (f, v, attrs = "") => {
  const id = `c-${f.name}`, req = f.required ? "required" : "";
  if (f.type === "textarea") return `<textarea id="${id}" name="${f.name}" rows="${f.rows || 3}" ${req} ${attrs}>${esc(v ?? "")}</textarea>`;
  if (f.type === "select") return `<select id="${id}" name="${f.name}" ${req}>${f.choices.map(([k, l]) => `<option value="${esc(k)}" ${k === v ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>`;
  return `<input id="${id}" name="${f.name}" value="${esc(v ?? "")}" ${req} ${attrs}>`;
};

function fieldHTML(f, item) {
  const v = item ? item.values[f.name] : f.type === "bool" ? true : "";
  if (f.type === "bool") return `<label class="check"><input type="checkbox" id="c-${f.name}" ${v ? "checked" : ""}> ${esc(f.label)}</label>`;
  if (f.type === "image") {
    return `<label>${esc(f.label)} <span class="tiny muted">(${esc(f.help)})</span><input id="c-${f.name}" type="file" accept="image/jpeg,image/png,image/webp"></label>
      <div class="ad-pic" id="c-photo-box" ${v ? "" : "hidden"}><img class="ad-pic-img" id="c-photo-img" alt="" src="${esc(v)}">
        <div class="stack" style="gap:.3rem"><b class="tiny" id="c-photo-label">Current photo. Choose a file above to replace it.</b>
        <label class="check tiny"><input type="checkbox" id="c-remove-photo"> Remove this photo</label></div></div>`;
  }
  return `<label class="${f.type === "textarea" ? "" : ""}">${esc(f.label)}${f.help ? ` <span class="tiny muted">(${esc(f.help)})</span>` : ""}${input(f, v)}</label>`;
}

function translationsHTML(item) {
  if (!data.languages.length) return "";
  return `<div class="stack" style="gap:.5rem"><h4 style="margin:.4rem 0 0">Translations</h4>
    <p class="tiny muted" style="margin:0">Optional. Anything left empty is shown in English. Machine or draft translations should be checked by a native speaker.</p>
    ${data.languages.map((l) => `<details class="rw-box"><summary>${esc(l.name)}</summary>
      ${data.translatable.map((t) => {
        const val = item?.translations?.[l.code]?.[t.name] || "";
        return `<label>${esc(t.label)} <span class="tiny muted">in ${esc(l.name)}</span>${t.multiline
          ? `<textarea data-tr="${l.code}__${t.name}" rows="3">${esc(val)}</textarea>` : `<input data-tr="${l.code}__${t.name}" value="${esc(val)}">`}</label>`;
      }).join("")}</details>`).join("")}</div>`;
}

function openForm(item) {
  editing = item || null;
  const host = $("#content-form");
  host.hidden = false;
  host.innerHTML = `<form class="card stack" id="cf" novalidate>
    <h3 style="margin:0">${item ? `Editing: ${esc(item.title)}` : `Add ${esc(data.one)}`}</h3>
    ${data.fields.map((f) => fieldHTML(f, item)).join("")}
    ${translationsHTML(item)}
    <div class="row"><button class="btn primary" type="submit">${item ? "Save changes" : `Add ${esc(data.one)}`}</button><button class="btn ghost" type="button" id="cf-cancel">Cancel</button></div>
  </form>`;
  $("#cf-cancel").onclick = closeForm;
  $("#cf").addEventListener("submit", save);
  const file = $("#c-photo");
  file?.addEventListener("change", () => {
    const f = file.files[0];
    $("#c-photo-box").hidden = !f && !item?.values.photo;
    if (f) { $("#c-photo-img").src = URL.createObjectURL(f); $("#c-photo-label").textContent = "New photo (not saved yet). Press Save."; }
    else { $("#c-photo-img").src = item?.values.photo || ""; $("#c-photo-label").textContent = "Current photo. Choose a file above to replace it."; }
  });
  host.scrollIntoView({ behavior: "smooth", block: "start" });
  $("#cf input, #cf textarea")?.focus({ preventScroll: true });
}

function closeForm() { $("#content-form").hidden = true; $("#content-form").innerHTML = ""; editing = null; }

async function save(e) {
  e.preventDefault();
  const form = $("#cf");
  const fd = new FormData();
  if (editing) fd.set("id", editing.id);
  data.fields.forEach((f) => {
    const el = $(`#c-${f.name}`, form);
    if (f.type === "bool") fd.set(f.name, el.checked ? "1" : "0");
    else if (f.type === "image") { if (el.files[0]) fd.set("photo", el.files[0]); if ($("#c-remove-photo")?.checked) fd.set("remove_photo", "1"); }
    else fd.set(f.name, el.value);
  });
  form.querySelectorAll("[data-tr]").forEach((el) => fd.set(`tr__${el.dataset.tr}`, el.value));
  if (fd.get("remove_photo") && !(await confirmBox({ title: "Remove the photo?", message: "The page will be saved without it.", confirmLabel: "Yes, remove" }))) return;
  const btn = form.querySelector("button[type=submit]"); btn.disabled = true;
  try {
    await api.post(`/api/admin/content/${kind}/`, fd);
    toast(editing ? "Changes saved" : `${data.one[0].toUpperCase() + data.one.slice(1)} added`, "ok");
    closeForm(); await load();
  } catch (err) { toast(err.message, "err"); btn.disabled = false; }
}

function listHTML() {
  const q = filter.trim().toLowerCase();
  const items = data.items.filter((i) => !q || `${i.title} ${i.sub}`.toLowerCase().includes(q));
  if (!items.length) return `<div class="empty">${q ? "Nothing matches that search." : `No ${esc(data.label.toLowerCase())} yet.`}</div>`;
  return items.map((i) => `<div class="card item-ad"><div class="item" style="border:0;padding:0" data-id="${i.id}">
      <div class="grow-1"><strong>${esc(i.title)}</strong><span class="muted tiny">${esc(i.sub)} · ${i.reviewed_by ? `Checked by ${esc(i.reviewed_by)}` : "Draft, not yet checked"}</span></div>
      <span class="pill ${i.is_published ? "" : "warn"}">${i.is_published ? "Visible" : "Hidden"}</span>
      <button class="btn small" data-c="edit">Edit</button>
      <button class="btn small" data-c="toggle">${i.is_published ? "Hide" : "Show"}</button>
      <button class="btn small ghost" data-c="del">Delete</button></div></div>`).join("");
}

async function load() {
  data = await api.get(`/api/admin/content/${kind}/`);
  $("#content-count").textContent = `${data.items.length} ${data.label.toLowerCase()}`;
  $("#content-list").innerHTML = listHTML();
}

async function onList(e) {
  const b = e.target.closest("[data-c]");
  if (!b) return;
  const item = data.items.find((i) => String(i.id) === b.closest("[data-id]").dataset.id);
  try {
    if (b.dataset.c === "edit") openForm(item);
    if (b.dataset.c === "toggle") {
      await api.patch(`/api/admin/content/${kind}/${item.id}/`, { is_published: !item.is_published });
      toast(item.is_published ? "Hidden from visitors" : "Now visible to visitors"); await load();
    }
    if (b.dataset.c === "del") {
      if (!(await confirmBox({ title: `Delete this ${data.one}?`, message: `"${item.title}" and its translations will be removed for good. To keep it but hide it from visitors, use Hide instead.`, confirmLabel: "Yes, delete it" }))) return;
      await api.del(`/api/admin/content/${kind}/${item.id}/`);
      if (editing?.id === item.id) closeForm();
      toast("Deleted"); await load();
    }
  } catch (err) { toast(err.message, "err"); }
}

export function mountContent() {
  const root = $("#content-root");
  root.innerHTML = `<div class="seg" id="content-kinds" role="tablist">${KIND_TABS.map(([k, l]) => `<button type="button" role="tab" data-k="${k}" class="${k === kind ? "on" : ""}">${l}</button>`).join("")}</div>
    <div class="row" style="align-items:center;margin:.8rem 0"><input id="content-q" type="search" placeholder="Search…" aria-label="Search" style="max-width:320px"><span class="muted tiny grow-1" id="content-count"></span>
      <button class="btn primary" type="button" id="content-add">${ic("plus", "sm")} Add new</button></div>
    <div id="content-form" hidden></div><div id="content-list" class="list"></div>`;
  $("#content-kinds").addEventListener("click", async (e) => {
    const b = e.target.closest("[data-k]"); if (!b || b.dataset.k === kind) return;
    if (!$("#content-form").hidden && !(await confirmBox({ title: "Leave this form?", message: "What you typed has not been saved.", confirmLabel: "Leave without saving", cancelLabel: "Keep editing" }))) return;
    kind = b.dataset.k; filter = ""; $("#content-q").value = "";
    root.querySelectorAll("[data-k]").forEach((x) => x.classList.toggle("on", x === b)); closeForm(); load();
  });
  $("#content-q").addEventListener("input", (e) => { filter = e.target.value; $("#content-list").innerHTML = listHTML(); });
  $("#content-add").addEventListener("click", () => openForm(null));
  $("#content-list").addEventListener("click", onList);
  return load;
}
