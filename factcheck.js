'use strict';
const { $, el, safe, ownerBlock, CONFLICT_LABEL, status, busy, post, loadStatus } = window.PrismTools;

const VERDICT = {
  likely_true: 'ค่อนข้างน่าเชื่อถือ',
  mixed: 'ปะปน มีทั้งส่วนที่ยืนยันและส่วนที่ขัดแย้ง',
  likely_false: 'ค่อนข้างไม่น่าเชื่อถือ',
  unverifiable: 'ตรวจสอบไม่ได้ในตอนนี้',
  not_checkable: 'ไม่ใช่ข้อเท็จจริงที่ตรวจสอบได้',
};
const TONE = { likely_true: 'high', mixed: 'mid', likely_false: 'low' };
const STANCE = { supports: 'สนับสนุน', contradicts: 'ขัดแย้ง', context: 'ให้บริบท' };
const CLAIM = { supported: 'ยืนยันได้', contradicted: 'ขัดแย้งกับหลักฐาน', unclear: 'ยังไม่ชัด' };
const band = (n) => (n >= 75 ? 'สูง' : n >= 50 ? 'ปานกลาง' : n >= 25 ? 'ต่ำ' : 'ต่ำมาก');

let cfg = { live: false, maxChars: 4000, minChars: 3, snapshot: true };

function setMeter(id, value) {
  const root = $(id), track = root.querySelector('.meter-track'), fill = root.querySelector('.meter-fill'), val = root.querySelector('.meter-val');
  if (value === null) {
    val.textContent = 'ประเมินไม่ได้';
    track.removeAttribute('aria-valuenow'); track.setAttribute('aria-valuetext', 'ประเมินไม่ได้');
    fill.style.setProperty('--v', '0');
    return;
  }
  val.textContent = value + '% (' + band(value) + ')';
  track.setAttribute('aria-valuenow', String(value)); track.setAttribute('aria-valuetext', value + ' เปอร์เซ็นต์, ' + band(value));
  fill.style.setProperty('--v', '0');
  requestAnimationFrame(() => requestAnimationFrame(() => fill.style.setProperty('--v', String(value / 100))));
}

function sourceItem(s) {
  const li = el('li', undefined, s.stance), href = safe(s.url);
  const tag = el('span', STANCE[s.stance] || STANCE.context, 'tag');
  if (s.conflict) tag.append(el('span', CONFLICT_LABEL, 'flag'));
  li.append(tag);
  const a = el('a', s.title); if (href) { a.href = href; a.target = '_blank'; a.rel = 'noopener noreferrer'; }
  li.append(a, el('span', [s.domain, s.age].filter(Boolean).join(', '), 'meta'));
  if (s.owner) li.append(ownerBlock(s.owner, s.conflict));
  if (s.note) li.append(el('span', s.note, 'note'));
  return li;
}
function claimItem(c) {
  const li = el('li', undefined, c.status);
  li.append(el('span', CLAIM[c.status] || CLAIM.unclear, 'tag'), el('span', c.claim));
  if (c.note) li.append(el('span', c.note, 'note'));
  return li;
}

function show(d) {
  $('#demo-badge').hidden = !d.demo;
  $('#verdict').textContent = VERDICT[d.verdict] || VERDICT.unverifiable;
  $('#snapshot-results').hidden = true;
  $('#result').dataset.tone = TONE[d.verdict] || 'none';
  setMeter('#m-cred', d.credibility);
  setMeter('#m-conf', d.confidence);
  $('#summary').textContent = d.summary || '';
  $('#claims').replaceChildren(...d.claims.map(claimItem)); $('#claims-wrap').hidden = !d.claims.length; $('#claims-wrap').open = false;
  $('#claims-n').textContent = '(' + d.claims.length + ')';
  const cav = [...d.caveats, ...d.notes];
  $('#caveats').replaceChildren(...cav.map((t) => el('li', t))); $('#caveats').hidden = !cav.length;
  $('#sources').replaceChildren(...d.sources.map(sourceItem));
  $('#src-h').textContent = 'แหล่งอ้างอิง (' + d.sources.length + ')';
  $('#no-src').hidden = d.sources.length > 0;
  // the news is about the government: say which state outlets were left out, and let the reader bring them back (or drop them again)
  const ex = d.excluded || [], box = $('#excluded');
  if (ex.length) setStateNote('ข่าวนี้เกี่ยวกับรัฐบาล จึงไม่ใช้แหล่งของรัฐ: ' + ex.map((e) => e.name).join(', '), 'ใช้แหล่งของรัฐด้วย', true);
  else if (d.stateIncluded) setStateNote('ข่าวนี้เกี่ยวกับรัฐบาล ผลนี้รวมแหล่งของรัฐตามที่คุณเลือก และติดป้าย' + CONFLICT_LABEL + 'ไว้', 'ตัดแหล่งของรัฐออก', false);
  else box.replaceChildren();
  box.hidden = !ex.length && !d.stateIncluded;
  const r = $('#result'); r.hidden = false;
  r.style.animation = 'none'; void r.offsetWidth; r.style.animation = '';
  $('#verdict').focus({ preventScroll: true });
  r.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });
}

function setStateNote(text, label, include) {
  const btn = el('button', label, 'excluded-btn'); btn.type = 'button';
  btn.addEventListener('click', () => run(lastText, include));
  $('#excluded').replaceChildren(el('span', text), btn);
}

let lastText = '';
async function run(text, includeState) {
  lastText = text; $('#text').value = text; $('#text').dispatchEvent(new Event('input'));
  busy(true, 'กำลังค้นหาเว็บและวิเคราะห์… ใช้เวลาราว 20 ถึง 60 วินาที');
  try {
    const d = await post('api/check', text, includeState ? { includeState: true } : undefined);
    busy(false); status(d.demo ? 'แสดงผลตัวอย่าง' : 'วิเคราะห์เสร็จแล้ว ค้นพบหน้าเว็บ ' + d.searched + ' หน้า'); show(d);
  } catch (err) { busy(false); status('วิเคราะห์ไม่สำเร็จ: ' + err.message, true); }
}

async function submit(e) {
  e.preventDefault();
  const ta = $('#text'), text = ta.value.trim();
  if (text.length < cfg.minChars) { ta.setAttribute('aria-invalid', 'true'); status('ข้อความสั้นเกินไป ใส่อย่างน้อย ' + cfg.minChars + ' ตัวอักษร', true); ta.focus(); return; }
  ta.removeAttribute('aria-invalid');
  if (cfg.snapshot) await window.PrismSnapshot.run(text, false);
  else await run(text, false);
}

$('#text').addEventListener('input', (e) => {
  $('#count').textContent = e.target.value.length.toLocaleString('en-US') + ' / ' + cfg.maxChars.toLocaleString('en-US');
  e.target.removeAttribute('aria-invalid');
});
$('#form').addEventListener('submit', submit);

loadStatus('check').then((c) => { cfg = { ...cfg, ...c }; });
