'use strict';
const $ = s => document.querySelector(s);
const root = $('#study');
const el = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};
const sequences = [
  [[0,'ranked'],[1,'chrono']], [[0,'chrono'],[1,'ranked']],
  [[1,'ranked'],[0,'chrono']], [[1,'chrono'],[0,'ranked']]
];
const budget = 180000;
let study, sequence, digest, participant, round = 0, timer, deadline, started, results = [];
const str = x => typeof x === 'string' && x.trim().length > 0;
function requireThat(ok, message) { if (!ok) throw Error(message); }
function validate(d) {
  requireThat(d && d.version === 1 && str(d.id) && typeof d.fixture === 'boolean', 'รูปแบบชุดทดลองไม่ถูกต้อง');
  requireThat(Array.isArray(d.packets) && d.packets.length === 2, 'ต้องมีสองชุดข่าว');
  const ids = new Set(), questionIds = new Set(), urls = new Set(), packetIds = new Set();
  let signature;
  for (const p of d.packets) {
    requireThat(str(p.id) && !packetIds.has(p.id), 'รหัสชุดข่าวซ้ำหรือไม่ถูกต้อง');
    packetIds.add(p.id);
    requireThat(Array.isArray(p.cards) && p.cards.length >= 4 && p.cards.length <= 30, 'ต้องมีข่าว 4–30 รายการต่อชุด');
    const local = new Set();
    for (const c of p.cards) {
      requireThat(str(c.id) && !ids.has(c.id) && str(c.title) && str(c.publisher) && str(c.excerpt) && Number.isFinite(c.score) && str(c.group) && str(c.published) && Number.isFinite(Date.parse(c.published)), 'ข้อมูลข่าวไม่ถูกต้องหรือซ้ำ');
      const u = new URL(c.url);
      requireThat(['https:', 'http:'].includes(u.protocol) && !u.username && !u.password && !urls.has(u.href), 'URL ไม่ถูกต้องหรือซ้ำ');
      ids.add(c.id); local.add(c.id); urls.add(u.href);
    }
    requireThat(Array.isArray(p.questions) && p.questions.length >= 4 && p.questions.length <= 12, 'ต้องมีคำถาม 4–12 ข้อต่อชุด');
    const counts = {comprehension:0,evidence:0};
    for (const q of p.questions) {
      requireThat(str(q.id) && !questionIds.has(q.id) && Object.hasOwn(counts,q.kind) && str(q.prompt) && Array.isArray(q.options) && q.options.length === 4 && q.options.every(str) && new Set(q.options).size === 4 && Number.isInteger(q.answer) && q.answer >= 0 && q.answer < 4 && Array.isArray(q.evidence) && q.evidence.length > 0 && q.evidence.every(id=>local.has(id)) && str(q.rationale), 'คำถามหรือหลักฐานไม่ถูกต้อง');
      questionIds.add(q.id); counts[q.kind]++;
    }
    requireThat(counts.comprehension >= 2 && counts.evidence >= 2, 'ต้องมีคำถามแต่ละประเภทอย่างน้อย 2 ข้อ');
    const s = JSON.stringify([p.cards.length, counts]);
    requireThat(!signature || signature === s, 'จำนวนข่าวและคำถามแต่ละประเภทต้องเท่ากัน');
    signature = s;
  }
  return d;
}
function button(text, action) {
  const b = el('button',text); b.type = 'button'; b.onclick = action; return b;
}
function withdraw() {
  clearTimeout(timer); results = []; study = null; participant = null;
  root.replaceChildren(el('h2','ถอนตัวแล้ว'),el('p','ล้างคำตอบในหน้านี้แล้ว หากเคยส่งออกไฟล์ กรุณาลบไฟล์และแจ้งผู้จัด'),button('กลับหน้าเริ่มต้น',()=>location.reload()));
}
function packetNow() { return study.packets[sequences[sequence][round][0]]; }
function modeNow() { return sequences[sequence][round][1]; }
function orderedCards(p,mode) {
  const chrono = (a,b)=>Date.parse(b.published)-Date.parse(a.published)||a.id.localeCompare(b.id);
  if (mode === 'chrono') return [...p.cards].sort(chrono);
  const groups = new Map();
  for (const c of p.cards) {
    if (!groups.has(c.group)) groups.set(c.group,[]);
    groups.get(c.group).push(c);
  }
  return [...groups.values()].sort((a,b)=>Math.max(...b.map(c=>c.score))-Math.max(...a.map(c=>c.score))||a[0].group.localeCompare(b[0].group)).flatMap(g=>g.sort((a,b)=>b.score-a.score||chrono(a,b)));
}
function beginReading() {
  const p = packetNow(), mode = modeNow(), cards = orderedCards(p,mode);
  root.replaceChildren(el('h2','รอบ '+(round+1)+' / 2 · อ่านข่าว'),el('p','อ่านรายการข่าวและหลักฐานที่มีให้ภายใน 3 นาที ไม่ต้องเปิดเว็บไซต์อื่น'));
  const clock = el('p'); clock.id = 'clock';
  root.append(clock,button('อ่านเสร็จแล้ว',()=>beginQuestions(cards)),button('ถอนตัว',withdraw));
  const list = el('div',undefined,'study-list');
  let previous;
  for (const c of cards) {
    const item = el('article',undefined,'study-row');
    if (mode === 'ranked' && previous !== c.group) item.append(el('small','กลุ่มเหตุการณ์'));
    item.append(el('strong',c.title),el('span',c.publisher+' · '+c.published),el('p',c.excerpt));
    // Display provenance without navigating away from the controlled reading environment.
    item.append(el('a',c.url));
    list.append(item); previous = c.group;
  }
  root.append(list);
  started = performance.now(); deadline = started + budget;
  function tick() {
    const remaining = deadline-performance.now();
    if (remaining <= 0) return beginQuestions(cards);
    clock.textContent = 'เหลือ '+Math.ceil(remaining/1000)+' วินาที';
    timer = setTimeout(tick,Math.min(250,remaining));
  }
  tick(); window.scrollTo(0,0);
}
function beginQuestions(cards) {
  clearTimeout(timer);
  const p = packetNow(), mode = modeNow(), readingMs = Math.min(budget,Math.max(0,Math.round(performance.now()-started)));
  root.replaceChildren(el('h2','รอบ '+(round+1)+' / 2 · ตอบคำถาม'),el('p','ตอบจากสิ่งที่อ่าน หากไม่แน่ใจให้เลือก ไม่ทราบ'));
  const form = el('form');
  for (const [i,q] of p.questions.entries()) {
    const label = el('label',(i+1)+'. '+q.prompt);
    const select = el('select'); select.name = q.id; select.required = true;
    const blank = el('option','เลือกคำตอบ'); blank.value = ''; select.append(blank);
    for (const [j,option] of [...q.options,'ไม่ทราบ'].entries()) {
      const o = el('option',option); o.value = String(j); select.append(o);
    }
    label.append(select); form.append(label);
  }
  const submit = el('button','ส่งคำตอบ'); submit.type = 'submit'; form.append(submit);
  const questionStart = performance.now();
  form.onsubmit = event => {
    event.preventDefault();
    const data = new FormData(form);
    const answers = p.questions.map(q=>{
      const selected = Number(data.get(q.id));
      return {id:q.id,kind:q.kind,selected,correct:selected===q.answer};
    });
    results.push({packetId:p.id,mode,readingMs,answerMs:Math.round(performance.now()-questionStart),cardIds:cards.map(c=>c.id),answers});
    round++;
    if (round === 2) finish();
    else root.replaceChildren(el('h2','พักระหว่างรอบ'),el('p','ยังไม่แสดงเฉลยจนกว่าจะจบทั้งสองรอบ'),button('เริ่มรอบถัดไป',beginReading),button('ถอนตัว',withdraw));
  };
  root.append(form,button('ถอนตัว',withdraw)); window.scrollTo(0,0);
}
function finish() {
  root.replaceChildren(el('h2','จบการทดลอง'),el('p','ไม่มีการส่งข้อมูลอัตโนมัติ ผลรายบุคคลยังสรุปประสิทธิภาพของระบบไม่ได้'));
  if (study.fixture) {
    root.append(el('p','ชุดทดสอบซอฟต์แวร์เท่านั้น · ไม่สามารถส่งออกเป็นผลผู้เข้าร่วม'));
  } else {
    root.append(button('ส่งออกผลแบบไม่ระบุชื่อ',()=>{
      const data = {version:1,participantId:participant,studyId:study.id,sha256:digest,sequence:sequence+1,fixture:false,budgetMs:budget,results};
      const url = URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
      const a = el('a'); a.href = url; a.download = 'prism-research-'+participant+'.json'; a.click();
      setTimeout(()=>URL.revokeObjectURL(url),1000);
    }));
  }
  root.append(button('ล้างคำตอบ / ถอนตัว',withdraw));
}
$('#setup').onsubmit = async event => {
  event.preventDefault();
  const status = $('#status'), submit = event.target.querySelector('button');
  submit.disabled = true;
  try {
    requireThat($('#consent').checked,'ต้องยินยอมก่อน');
    const chosen = $('#sequence').value;
    requireThat(/^[1-4]$/.test(chosen),'เลือกลำดับการทดลอง');
    const file = $('#packet').files[0];
    requireThat(file && file.size <= 1000000,'ไฟล์ต้องไม่เกิน 1 MB');
    const bytes = await file.arrayBuffer();
    study = validate(JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes)));
    digest = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),n=>n.toString(16).padStart(2,'0')).join('');
    sequence = Number(chosen)-1; participant = crypto.randomUUID();
    beginReading();
  } catch (err) { status.textContent = 'เริ่มไม่ได้: '+err.message; submit.disabled = false; }
};
