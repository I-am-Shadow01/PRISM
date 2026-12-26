'use strict';
/* Language and colour mode in one place. Strings live in dict.js; app.js asks t().
   Switching language re-applies static text here and tells app.js through 'prism:lang'. */
(function () {
  const dict = window.PRISM_DICT;
  const root = document.documentElement;
  let lang = root.lang === 'en' ? 'en' : 'th';
  const store = (k, v) => { try { localStorage.setItem(k, v); } catch { /* private mode */ } };

  function t(key, vars) {
    let s = (dict[lang] && dict[lang][key]) ?? dict.th[key] ?? key;
    if (Array.isArray(s)) s = vars && vars.n === 1 ? s[0] : s[1];
    return vars ? s.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? vars[k] : m)) : s;
  }
  // Text only, never markup: a '\n' becomes a <br>.
  function setText(node, text) {
    const parts = String(text).split('\n'), out = [];
    parts.forEach((p, i) => { if (i) out.push(document.createElement('br')); out.push(document.createTextNode(p)); });
    node.replaceChildren(...out);
  }
  function applyAttrs(node) {
    for (const pair of node.dataset.i18nAttr.split(',')) {
      const [attr, key] = pair.split(':');
      node.setAttribute(attr, t(key));
    }
  }
  function apply() {
    root.lang = lang;
    if (dict[lang] && dict[lang]['doc.title']) document.title = dict[lang]['doc.title'];
    for (const node of document.querySelectorAll('[data-i18n]')) setText(node, t(node.dataset.i18n, node.dataset.n ? { n: node.dataset.n } : undefined));
    for (const node of document.querySelectorAll('[data-i18n-attr]')) applyAttrs(node);
    // The language button names the language it switches to, in that language.
    const button = document.getElementById('lang');
    if (button) {
      const next = lang === 'th' ? 'en' : 'th';
      button.textContent = next === 'en' ? 'English' : 'ไทย';
      button.lang = next;
    }
    markMode();
  }
  function setLang(next) {
    if (next === lang) return;
    lang = next;
    store('prism.lang.v1', lang);
    apply();
    document.dispatchEvent(new CustomEvent('prism:lang'));
  }

  // Colour mode: "system" clears the attribute, "light"/"dark" pin it.
  // prefs.js already applied the saved value before first paint.
  let media = matchMedia('(prefers-color-scheme: dark)');
  function effective() {
    const pinned = root.getAttribute('data-mode');
    if (pinned === 'light' || pinned === 'dark') return pinned;
    return media.matches ? 'dark' : 'light';
  }
  function syncThemeColor() {
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = getComputedStyle(root).getPropertyValue('--paper').trim() || meta.content;
  }
  function markMode() {
    const current = root.getAttribute('data-mode') || 'system';
    for (const button of document.querySelectorAll('[data-mode-set]')) {
      const on = button.dataset.modeSet === current;
      button.classList.toggle('active', on);
      button.setAttribute('aria-pressed', String(on));
    }
    syncThemeColor();
  }
  function setMode(mode) {
    if (mode === 'light' || mode === 'dark') {
      root.setAttribute('data-mode', mode);
      store('prism.mode.v1', mode);
    } else {
      root.removeAttribute('data-mode');
      try { localStorage.removeItem('prism.mode.v1'); } catch { /* private mode */ }
    }
    markMode();
  }
  if (media.addEventListener) media.addEventListener('change', () => { if (!root.getAttribute('data-mode')) markMode(); });

  window.PRISM_I18N = { t, get lang() { return lang; } };
  for (const button of document.querySelectorAll('[data-mode-set]')) button.onclick = () => setMode(button.dataset.modeSet);
  const langButton = document.getElementById('lang');
  if (langButton) langButton.onclick = () => setLang(lang === 'th' ? 'en' : 'th');
  apply();
}());
