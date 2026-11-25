// "Copy email" buttons (works on every page, no modules needed).
document.addEventListener("click", async (e) => {
  const b = e.target.closest("[data-copy]");
  if (!b) return;
  const text = b.dataset.copy, old = b.textContent;
  try {
    await navigator.clipboard.writeText(text);
  } catch (_) { // older browsers or non-secure pages
    const t = document.createElement("textarea");
    t.value = text; t.style.position = "fixed"; t.style.opacity = "0";
    document.body.append(t); t.select();
    try { document.execCommand("copy"); } catch (__) { /* nothing more to try */ }
    t.remove();
  }
  b.textContent = "Copied ✓";
  setTimeout(() => { b.textContent = old; }, 2000);
});
