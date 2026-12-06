'use strict';
// One place for language and colour mode. Strings live in dict.js; app.js asks t().
// Switching language re-applies the static text here and tells app.js through 'prism:lang'.
(function () {
  const dict = window.PRISM_DICT, root = document.documentElement;
  let lang = root.lang === 'en' ? 'en' : 'th';
  const store = (k, v) => { try { localStorage.setItem(k, v); } catch { /* private mode */ } };

  function t(key, vars) {
    let s = (dict[lang] && dict[lang][key]) ?? dict.th[key] ?? key;
    if (Array.isArray(s)) s = vars && vars.n === 1 ? s[0] : s[1];
    return vars ? s.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? vars[k] : m)) : s;
  }
  // Text only, never markup: a '\n' becomes a <br>.
  function setText(node, text) {
    const parts = text.split('\n'), out = [];
    parts.forEach((p, i) => { if (i) out.push(document.createElement('br')); out.push(document.createTextNode(p)); });
    node.replaceChildren(...out);
  }
  function apply() {
    root.lang = lang;
    for (const n of document.querySelectorAll('[data-i18n]')) setText(n, t(n.dataset.i18n, n.dataset.n ? { n: n.dataset.n } : undefined));
    for (const n of document.querySelectorAll('[data-i18n-attr]'))
      for (const pair of n.dataset.i18nAttr.split(',')) { const [attr, key] = pair.split(':'); n.setAttribute(attr, t(key)); }
    // The language button names the language it switches to, in that language.
    const b = document.getElementById('lang');
    if (b) { const next = lang === 'th' ? 'en' : 'th'; b.textContent = next === 'en' ? 'English' : 'ไทย'; b.lang = next; }
    markMode();
  }
  function setLang(next) {
    if (next === lang) return;
    lang = next; store('prism.lang.v1', lang); apply();
    document.dispatchEvent(new CustomEvent('prism:lang'));
  }

  function setMode(mode) {
    if (mode === 'light' || mode === 'dark') { root.setAttribute('data-mode', mode); store('prism.mode.v1', mode); }
    else { root.removeAttribute('data-mode'); try { localStorage.removeItem('prism.mode.v1'); } catch { /* private mode */ } }
    markMode();
  }
  function markMode() {
    const current = root.getAttribute('data-mode') || 'system';
    for (const b of document.querySelectorAll('[data-mode-set]')) {
      const on = b.dataset.modeSet === current;
      b.classList.toggle('active', on); b.setAttribute('aria-pressed', String(on));
    }
    // Narrow screens show one button that steps through the three modes; its name says where it is now.
    const c = document.getElementById('mode-cycle');
    if (c) { c.dataset.cur = current; c.setAttribute('aria-label', t('prefs.theme') + ': ' + t('theme.' + current)); c.title = c.getAttribute('aria-label'); }
  }

  window.PRISM_I18N = { t, get lang() { return lang; } };
  for (const b of document.querySelectorAll('[data-mode-set]')) b.onclick = () => setMode(b.dataset.modeSet);
  const cy = document.getElementById('mode-cycle');
  if (cy) cy.onclick = () => setMode({ system: 'light', light: 'dark', dark: 'system' }[cy.dataset.cur]);
  const lb = document.getElementById('lang'); if (lb) lb.onclick = () => setLang(lang === 'th' ? 'en' : 'th');
  apply(); markMode();
}());
