/* Language (dropdown) and theme (light/dark) switches. Works on every page; state lives in a cookie and localStorage. */
(function () {
  const root = document.documentElement;
  function setCookie(k, v) { document.cookie = k + "=" + v + "; path=/; max-age=31536000; SameSite=Lax"; }
  function applyTheme(t, save) {
    root.setAttribute("data-theme", t);
    if (save) { try { localStorage.setItem("nk_theme", t); } catch (e) {} }
    const m = document.querySelector('meta[name="theme-color"]');
    if (m) m.setAttribute("content", t === "dark" ? "#16211b" : "#14583a");
    document.querySelectorAll("[data-theme-toggle]").forEach(b => b.setAttribute("aria-pressed", t === "dark" ? "true" : "false"));
  }
  applyTheme(root.getAttribute("data-theme") || "light", false);
  document.addEventListener("change", e => {
    const s = e.target.closest("[data-lang-select]");
    if (s && s.value !== root.lang) { setCookie("nk_lang", s.value); location.reload(); }
  });
  document.addEventListener("click", e => {
    if (e.target.closest("[data-theme-toggle]")) applyTheme(root.getAttribute("data-theme") === "dark" ? "light" : "dark", true);
  });
})();
