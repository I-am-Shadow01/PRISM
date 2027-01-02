/* Loaded synchronously in <head> (the server's CSP forbids an inline script), so the
   saved colour mode and language are on <html> before first paint: no flash. */
(function () {
  var d = document.documentElement;
  function get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  var mode = get('prism.mode.v1');
  if (mode === 'light' || mode === 'dark') d.setAttribute('data-mode', mode);
  // Only pages that have an English version take the saved language. The study pages stay Thai.
  if (d.hasAttribute('data-i18n-page')) {
    var lang = get('prism.lang.v1');
    if (lang === 'th' || lang === 'en') d.lang = lang;
  }
}());
