'use strict';
const { $, el, safe, ownerBlock, CONFLICT_LABEL, status, busy, post, loadStatus } = window.PrismTools;

let cfg = { maxChars: 4000, minTopic: 3, snapshot: true };

function article(a) {
  const li = el('li'), href = safe(a.url);
  const link = el('a', a.title); if (href) { link.href = href; link.target = '_blank'; link.rel = 'noopener noreferrer'; }
  const meta = el('span', [a.domain, a.date && a.date.slice(0, 10)].filter(Boolean).join(', '), 'meta');
  if (a.conflict) meta.append(el('span', CONFLICT_LABEL, 'flag'));
  li.append(link, meta);
  if (a.owner) li.append(ownerBlock(a.owner, a.conflict));
  return li;
}

function column(g) {
  const col = el('section', undefined, 'cmp-col'); col.dataset.kind = g.kind;
  const h = el('h3'); h.append(el('span', undefined, 'cmp-mark'), document.createTextNode(g.label));
  col.append(h, el('p', 'ค้นจาก ' + g.outlets.join(', '), 'cmp-outlets'));
  for (const n of g.conflictNotes) { const p = el('p', undefined, 'cmp-conflict'); p.append(el('span', CONFLICT_LABEL, 'flag'), document.createTextNode(' ' + n)); col.append(p); }
  if (!g.covered) { col.append(el('p', 'ไม่พบข่าวหัวข้อนี้ในเว็บของกลุ่มนี้ที่ค้นได้', 'quiet')); return col; }
  if (g.summary) col.append(el('p', g.summary, 'cmp-summary'));
  if (g.emphasis) { const p = el('p', undefined, 'cmp-emph'); p.append(el('strong', 'สิ่งที่เน้น '), document.createTextNode(g.emphasis)); col.append(p); }
  const ul = el('ul', undefined, 'fc-list'); ul.append(...g.articles.map(article)); col.append(ul);
  return col;
}

function points(title, items, id) {
  const box = el('section', undefined, 'cmp-pts'); box.hidden = !items.length;
  const h = el('h3', title); h.id = id;
  const ul = el('ul', undefined, 'cmp-list'); ul.setAttribute('aria-labelledby', id); ul.append(...items.map((t) => el('li', t)));
  box.append(h, ul);
  return box;
}

function show(d) {
  $('#demo-badge').hidden = !d.demo;
  $('#topic').textContent = d.topic || 'ผลเปรียบเทียบ';
  $('#groups').replaceChildren(...d.groups.map(column));
  $('#points').replaceChildren(points('รายงานตรงกัน', d.agree, 'pt-agree'), points('รายงานต่างกัน', d.differ, 'pt-differ'));
  const cav = [...d.caveats, ...d.notes];
  $('#caveats').replaceChildren(...cav.map((t) => el('li', t))); $('#caveats').hidden = !cav.length;
  const r = $('#result'); r.hidden = false;
  r.style.animation = 'none'; void r.offsetWidth; r.style.animation = '';
  $('#topic').focus({ preventScroll: true });
  r.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });
}

async function submit(e) {
  e.preventDefault();
  const ta = $('#text'), text = ta.value.trim();
  if (text.length < cfg.minTopic) { ta.setAttribute('aria-invalid', 'true'); status('ใส่หัวข้ออย่างน้อย ' + cfg.minTopic + ' ตัวอักษร', true); ta.focus(); return; }
  ta.removeAttribute('aria-invalid');
  if (cfg.snapshot) { await window.PrismSnapshot.run(text, true); return; }
  $('#snapshot-results').hidden = true; busy(true, 'กำลังค้นข่าวจากสื่อแต่ละกลุ่มและเปรียบเทียบ… ใช้เวลาราว 15 ถึง 40 วินาที');
  try {
    const d = await post('api/compare', text);
    const n = d.groups.filter((g) => g.covered).length;
    busy(false); status(d.demo ? 'แสดงผลตัวอย่าง' : 'เปรียบเทียบเสร็จแล้ว พบข่าวจาก ' + n + ' กลุ่ม'); show(d);
  } catch (err) { busy(false); status('เปรียบเทียบไม่สำเร็จ: ' + err.message, true); }
}

$('#text').addEventListener('input', (e) => {
  $('#count').textContent = e.target.value.length.toLocaleString('en-US') + ' / ' + cfg.maxChars.toLocaleString('en-US');
  e.target.removeAttribute('aria-invalid');
});
$('#form').addEventListener('submit', submit);
loadStatus('compare').then((c) => { cfg = { ...cfg, ...c }; });
