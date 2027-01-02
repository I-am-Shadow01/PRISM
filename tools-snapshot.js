'use strict';
// Search only the first-party event snapshot. This is a source lookup, not a claim verdict.
(function () {
  const { $, el, safe, busy, status, isStatic } = window.PrismTools;
  const norm = (s) => String(s || '').normalize('NFKC').toLocaleLowerCase().replace(/[^\p{L}\p{M}\p{N}]+/gu, ' ').trim();
  const segmenter = typeof Intl.Segmenter === 'function' ? new Intl.Segmenter('th', { granularity: 'word' }) : null;
  const words = (s) => [...new Set((segmenter ? [...segmenter.segment(s)].filter(x => x.isWordLike).map(x => x.segment) : s.split(' ')).filter(x => x.length >= 3))].slice(0, 30);
  const roleName = { primary: 'ต้นทาง', context: 'ข้อมูลประกอบ', discovery: 'ลิงก์สำหรับตามต่อ' };
  const finite = (x) => Array.isArray(x) ? x : [];
  function match(events, needle) {
    const q = norm(needle), tokens = words(q);
    if (!q) return [];
    return finite(events).map(e => {
      const hay = norm([e.title, ...finite(e.sources).flatMap(s => [s.title, s.publisher])].filter(Boolean).join(' '));
      const n = tokens.filter(w => hay.includes(w)).length;
      const exact = hay.includes(q);
      return { e, score: exact ? 100 + n : tokens.length >= 2 && n >= Math.max(2, Math.ceil(tokens.length * 0.6)) ? n : 0 };
    }).filter(x => x.score).sort((a, b) => b.score - a.score).slice(0, 8).map(x => x.e);
  }
  function renderEvent(e, compare) {
    const box = el('article', undefined, 'snapshot-event');
    box.append(el('h3', e.title || 'ไม่มีหัวเรื่อง'));
    const dossier = compare && window.PrismEventEvidence?.render(e, "th");
    if (dossier) box.append(dossier);
    else if (compare) box.append(el('p', 'ยังไม่มีข้อมูลต้นทางที่เทียบข้อเท็จจริงรายจุดได้ ลิงก์ด้านล่างเป็นเบาะแส ไม่ใช่ผลตรวจ', 'quiet'));
    const note = e.evidence?.noteTh || e.uncertainty;
    if (note) box.append(el('p', note, 'quiet'));
    const origins = Number(e.evidence?.reportedOriginGroups);
    if (compare) {
      const counts = origins > 0 ? ' · ' + origins + ' กลุ่มต้นทางที่ระบบจำแนกได้' : '';
      box.append(el('p', 'รายงานในกลุ่มนี้: ' + finite(e.sources).length + counts + ' (ไม่ใช่จำนวนหลักฐานที่ยืนยันกัน)', 'quiet'));
    }
    const list = el('ul', undefined, 'fc-list');
    const seen = new Set();
    for (const source of finite(e.sources)) {
      const href = safe(source.url);
      if (!href || seen.has(href)) continue;
      seen.add(href);
      const item = el('li');
      const a = el('a', source.title || source.publisher || 'เปิดต้นทาง');
      a.href = href; a.target = '_blank'; a.rel = 'noopener noreferrer';
      item.append(a);
      const label = [source.publisherName || source.publisher, source.publisherName ? source.author : null, roleName[source.evidenceRole], source.sourceFresh === false ? 'ข้อมูลต้นทางอาจเก่า' : null].filter(Boolean).join(' · ');
      if (label) item.append(el('span', label, 'meta'));
      if (source.license) {
        const licenseURL = safe(source.licenseUrl);
        const license = el(licenseURL ? 'a' : 'span', source.license, 'meta');
        if (licenseURL) { license.href = licenseURL; license.target = '_blank'; license.rel = 'noopener noreferrer'; }
        item.append(license);
      }
      list.append(item);
    }
    if (list.childElementCount) box.append(list);
    else box.append(el('p', 'ไม่มีลิงก์ต้นทางให้เปิดในข้อมูลชุดนี้', 'quiet'));
    return box;
  }
  let pending;
  function getSnapshot() {
    if (!pending) {
      pending = fetch(isStatic ? "api/events.json" : "api/events").then(async response => {
        if (!response.ok) throw Error("HTTP " + response.status);
        const data = await response.json();
        if (!Array.isArray(data.events)) throw Error("invalid snapshot");
        return data;
      }).catch(error => { pending = null; throw error; });
    }
    return pending;
  }
  function hasCheck(event) {
    return finite(event.sources).some(s => s.originalCheck?.status === "source-compared") ||
      event.evidence?.status === "primary-record" ||
      (event.evidence?.scope === "earthquake-observation" &&
        event.evidence?.comparison && finite(event.evidence.records).length >= 2);
  }
  async function ready() {
    const tally = $("#evidence-tally");
    if (!tally) return;
    try {
      const data = await getSnapshot();
      const events = data.events.filter(hasCheck);
      // Unchecked stories are counted, including a failed lookup, not hidden from the denominator.
      const unsupported = data.events.length - events.length;
      tally.textContent = "พบหลักฐานให้ตรวจอย่างน้อยหนึ่งจุดใน " + events.length + "/" + data.events.length +
        " เรื่อง · อีก " + unsupported + " เรื่องยังไม่มีผลตรวจแบบนี้ ไม่ได้แปลว่าข่าวไม่จริง";
      const cards = $("#evidence-cards");
      for (const event of events) {
        const details = el("details", undefined, "desk-card snapshot-event");
        details.open = cards.childElementCount === 0;
        details.append(el("summary", event.title));
        const panel = window.PrismEventEvidence?.render(event, "th");
        if (panel) details.append(panel);
        const source = finite(event.sources).find(s => s.originalCheck?.status === "source-compared");
        const key = source ? "claim-" + source.id : "event-" + event.id;
        if (isStatic && /^(?:event-|claim-)[a-z0-9-]{8,48}$/.test(key)) {
          const historyLink = el("a", "ดูประวัติผลตรวจ");
          historyLink.href = "compare.html?case=" + encodeURIComponent(key) + "#evidence-history";
          details.append(historyLink);
        }
        cards.append(details);
      }
    } catch {
      tally.textContent = "โหลดผลตรวจรอบนี้ไม่ได้ ใช้ช่องค้นหาเพื่อลองโหลดอีกครั้ง";
    }
  }
  async function run(text, compare) {
    busy(true, 'กำลังค้นข้อมูลที่ PRISM เผยแพร่');
    const panel = $('#snapshot-results');
    panel.hidden = true;
    try {
      const data = await getSnapshot();
      const hits = match(data.events, text);
      const out = el('div');
      const heading = el('h2', hits.length ? 'พบ ' + hits.length + ' เรื่องที่อาจเกี่ยวข้อง' : 'ไม่พบเรื่องที่ตรงในข้อมูลชุดนี้');
      heading.tabIndex = -1;
      out.append(heading);
      const stamp = new Date(data.updated || NaN);
      if (!Number.isNaN(stamp.getTime())) out.append(el('p', 'ข้อมูล ณ ' + new Intl.DateTimeFormat('th-TH', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Bangkok' }).format(stamp) + ' (เวลาไทย)', 'quiet'));
      out.append(el('p', hits.length ? (compare ? 'เทียบข้อมูลโดยตรงเมื่อมีบันทึกต้นทาง ข่าวที่ยังไม่มีหลักฐานพอจะแสดงเป็นเบาะแสเท่านั้น' : 'ผลค้นเป็นเพียงจุดเริ่มต้นให้เปิดต้นทาง ไม่ยืนยันหรือปฏิเสธข้อความที่กรอก') : 'การไม่พบใน PRISM ไม่ได้แปลว่าข่าวนี้ไม่จริง ลองใช้คำที่จำเพาะขึ้น เช่น สถานที่ คน หรือหน่วยงาน', 'notice'));
      out.append(...hits.map(e => renderEvent(e, compare)));
      panel.replaceChildren(out); panel.hidden = false;
      busy(false); status(hits.length ? 'ค้นข้อมูลเสร็จแล้ว' : 'ยังไม่พบข้อมูลที่ตรงกัน');
      heading.focus({ preventScroll: true });
    } catch {
      busy(false); status('เปิดชุดข้อมูลไม่ได้ ลองใหม่อีกครั้ง', true);
    }
  }
  window.PrismSnapshot = { run };
  ready();
}());
