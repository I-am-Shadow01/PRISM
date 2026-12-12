'use strict';
// Shared by the fact-check and source-compare pages: small DOM helpers, the owner button, status line, and the server call.
(function () {
  const $ = (s) => document.querySelector(s);
  const el = (tag, text, cls) => { const n = document.createElement(tag); if (text !== undefined) n.textContent = text; if (cls) n.className = cls; return n; };
  const safe = (u) => { try { const x = new URL(u); return ['http:', 'https:'].includes(x.protocol) ? x.href : null; } catch { return null; } };
  // the name shown on a source from an outlet the news is itself about; change it here only
  const CONFLICT_LABEL = 'มีส่วนได้เสีย';

  let ownN = 0;
  function ownerBlock(o, conflict) {
    // a button named after the outlet opens a short panel saying who owns it
    const id = 'own-' + (++ownN), wrap = el('div', undefined, 'owner'), href = safe(o.basisUrl);
    const btn = el('button', undefined, 'owner-btn'); btn.type = 'button'; btn.setAttribute('aria-expanded', 'false'); btn.setAttribute('aria-controls', id);
    btn.append(el('span', o.name, 'owner-name'), el('span', 'ดูเจ้าของ', 'owner-hint'));
    const panel = el('div', undefined, 'owner-panel'); panel.id = id; panel.hidden = true;
    const head = el('p', undefined, 'owner-line'); head.append(el('span', 'เจ้าของ '), el('strong', o.label, 'owner-v ' + o.kind));
    panel.append(head);
    if (conflict) panel.append(el('p', 'ข่าวนี้เกี่ยวข้องกับ ' + o.name + ' เอง แหล่งนี้จึง' + CONFLICT_LABEL + ' ควรเทียบกับแหล่งอื่น', 'owner-flag'));
    if (o.note) panel.append(el('p', o.note, 'owner-note'));
    if (href) { const a = el('a', 'ที่มาของข้อมูลนี้'); a.href = href; a.target = '_blank'; a.rel = 'noopener noreferrer'; panel.append(a); }
    btn.addEventListener('click', () => { const open = btn.getAttribute('aria-expanded') !== 'true'; btn.setAttribute('aria-expanded', String(open)); panel.hidden = !open; });
    wrap.append(btn, panel);
    return wrap;
  }

  let timer = null;
  function status(text, isError) { const s = $('#status'); s.textContent = text; s.classList.toggle('error', !!isError); }
  function busy(on, what) {
    $('#go').disabled = on; clearInterval(timer);
    if (!on) return;
    const t0 = Date.now();
    const tick = () => status(what + ' (ผ่านไป ' + Math.floor((Date.now() - t0) / 1000) + ' วินาที)');
    tick(); timer = setInterval(tick, 1000);
  }

  // The deployed demo is static: there is no server to hold the API keys, so these pages cannot run there.
  const isStatic = !!window.PRISM_STATIC;
  async function post(path, text, extra) {
    const r = await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text, ...extra }) });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw Error(d.error || 'HTTP ' + r.status);
    return d;
  }
  async function loadStatus(page) {
    const cfg = { live: false, compare: false, maxChars: 4000, minChars: 3, minTopic: 3, snapshot: true };
    if (isStatic) return cfg;
    try {
      const response = await fetch('api/status', { cache: 'no-store' });
      if (!response.ok) return cfg;
      const p = await response.json();
      const active = page === 'compare' ? p.compare : p.live;
      if (!active) return cfg;
      $('#note').textContent = "โหมด AI บนเซิร์ฟเวอร์ส่วนตัว: ข้อความจะถูกส่งไปยังผู้ให้บริการที่ตั้งค่าไว้ อย่าใส่ข้อมูลส่วนตัว ผลวิเคราะห์ไม่ใช่การยืนยันข้อเท็จจริง";
      $('#mode').textContent = '(' + (p.label || 'AI') + ')';
      return { ...cfg, ...p, snapshot: false };
    } catch { return cfg; }
  }

  window.PrismTools = { $, el, safe, ownerBlock, CONFLICT_LABEL, status, busy, post, loadStatus, isStatic };
}());
