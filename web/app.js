'use strict';
let minutes=5,tier='brief',data=null,briefData=[],request=0,focused=null,animate=true;
const $=s=>document.querySelector(s);
const tierNames={A:'มีประโยชน์',B:'ข่าวทั่วไป',C:'ลดความสำคัญ'};
const modeNames={brief:'สรุปสำหรับคุณ',A:'ข้อมูลที่มีประโยชน์',B:'ข่าวทั่วไป',C:'ข่าวที่ลดความสำคัญ',delta:'สิ่งที่เปลี่ยนแปลง',all:'ข่าวทั้งหมด'};
let seen={};
try{seen=JSON.parse(localStorage.getItem('prism.read.v1')||'{}')||{};}catch{}
function el(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;}
function fmt(s,precision){if(!s)return 'ไม่ทราบวันเผยแพร่';const d=new Date(s);if(Number.isNaN(+d))return 'ไม่ทราบวันเผยแพร่';return d.toLocaleString('th-TH',precision==='day'?{dateStyle:'medium',timeZone:'Asia/Bangkok'}:{dateStyle:'medium',timeStyle:'short',timeZone:'Asia/Bangkok'});}
function extLink(url,text){const a=el('a',text);try{const u=new URL(url);if(['http:','https:'].includes(u.protocol)){a.href=u.href;a.target='_blank';a.rel='noopener noreferrer';}}catch{}return a;}
function fingerprint(e){return e.sources.map(s=>[s.id,s.title,s.published,s.alert?.state,s.alert?.messageType,s.alert?.identifier,s.alert?.expires,s.alert?.checked,(s.revisions||[]).map(r=>r.title).join('~')].join(':')).sort().join('|');}
function mark(e){seen[e.id]=fingerprint(e);try{localStorage.setItem('prism.read.v1',JSON.stringify(seen));}catch{}}
// Every dropdown is a disclosure(): the markup lives here, the look lives in dropdown.css.
function disclosure(summary,cls){const d=el('details',undefined,cls);d.append(el('summary',summary));return d;}
function anchor(s){return extLink(s.url,s.publisher+' — '+s.title);}
async function refresh(fresh){
 const current=++request;
 try{
  const get=async url=>{const r=await fetch(url);if(!r.ok)throw Error('HTTP '+r.status);return r.json();};
  let url=window.PRISM_STATIC?'api/feed-'+minutes+'.json':'/api/feed?minutes='+minutes;
  // A poll has to defeat the CDN/cache layer, otherwise a 10-minute max-age
  // hides a build that was already deployed.
  if(fresh)url+=(url.includes('?')?'&':'?')+'t='+Date.now();
  const feed=await get(url);
  if(current!==request)return;
  data=feed;briefData=feed.brief;
  const cat=$('#category'),old=cat.value;cat.replaceChildren(el('option','ทุกหมวด'));cat.firstChild.value='';
  for(const c of [...new Set(data.events.flatMap(e=>e.categories||[]))].sort((a,b)=>a.localeCompare(b,'th'))){const o=el('option',c);o.value=c;cat.append(o);}
  cat.value=old;render();
 }catch(err){
  if(current!==request)return;
  if(!data){$('#feed').replaceChildren(el('p','โหลดข้อมูลไม่สำเร็จ กรุณาลองใหม่'));return;}
  $('#fresh').textContent='อัปเดตไม่สำเร็จ, กำลังแสดงข้อมูลล่าสุด '+fmt(data.updated);
  $('#fresh').classList.add('stale');
 }
}
function cardFor(e){
 const card=el('article',undefined,'event');card.id='event-'+e.id;
 const meta=el('div',undefined,'meta');
 meta.append(el('span',tierNames[e.tier],'tier tier-'+e.tier),el('span',fmt(e.published,e.datePrecision)),el('span',e.sources.length+' รายการต้นทาง'));
 if(!e.fresh)meta.append(el('span','ข้อมูลเก่าหรือเวลาไม่ชัดเจน','stale'));
 if(seen[e.id]!==fingerprint(e))meta.append(el('span',seen[e.id]?'มีข้อมูลใหม่':'ยังไม่อ่าน','new'));
 const active=e.sources.find(s=>s.alert&&s.alert.state==='active');
 if(active){
  const alert=el('div',undefined,'alert');alert.append(el('strong','ประกาศเตือนภัยจากกรมอุตุนิยมวิทยา'),el('span','มีผลตามเวลาที่ต้นทางระบุถึง '+fmt(active.alert.expires)+', ตรวจประกาศล่าสุดก่อนตัดสินใจ'));
  if(active.alert.areas?.length)alert.append(el('span','พื้นที่ตามประกาศ: '+active.alert.areas.join(', ')));
  alert.append(el('span','ตรวจต้นทางล่าสุด '+fmt(active.alert.checked),'quiet'));
  card.append(alert);
 }
 card.append(meta,el('h3',e.title));
 const tags=el('div',undefined,'tags');for(const c of e.categories||[])tags.append(el('span',c));card.append(tags);
 const attribution=el('p','รายงานจาก '+[...new Set(e.sources.map(s=>s.publisher))].join(', '),'attribution');
 const licences=[...new Set(e.sources.map(s=>s.license).filter(Boolean))];
 if(licences.length)attribution.append(el('span',', เนื้อหาต้นฉบับ '+licences.join(', '),'quiet'));
 card.append(attribution);
 const details=disclosure('หลักฐานต้นทางและเหตุผลการจัดอันดับ','evidence');
 details.append(el('p',e.reason),el('p',e.uncertainty,'quiet'));
 const list=el('ol');
 for(const s of e.sources){
  const item=el('li');item.append(anchor(s),el('div',fmt(s.published,s.datePrecision),'quiet'));
  if(s.summary&&s.summary!==s.title)item.append(el('p',s.summary,'summary-text'));
  if(s.citations?.length){
   const refs=el('div',undefined,'citations');refs.append(el('strong','แหล่งอ้างอิงต้นทาง'));
   for(const c of s.citations)refs.append(extLink(c.url,(c.publisher?c.publisher+' — ':'')+c.title));
   item.append(refs);
  }
  if(s.license){
   const licence=el('p',undefined,'licence');
   licence.append(document.createTextNode('สรุปและตัดทอนจาก '+s.publisher+' ภายใต้ '),extLink(s.licenseUrl,s.license),document.createTextNode(', ต้นฉบับคือลิงก์ด้านบน'));
   item.append(licence);
  }
  if(s.alert){
   const states={active:'อยู่ในช่วงประกาศ',expired:'หมดอายุ',unknown:'ยังยืนยันสถานะปัจจุบันไม่ได้',scheduled:'ยังไม่เริ่มมีผล',inactive:'ไม่ใช่ประกาศที่มีผล'};
   item.append(el('p','สถานะประกาศ: '+(states[s.alert.state]||'ไม่ทราบ')+', หมดอายุ '+fmt(s.alert.expires)));
   if(s.alert.areas?.length)item.append(el('p','พื้นที่ตามประกาศ: '+s.alert.areas.join(', ')));
  }
  if(s.revisions?.length){
   const history=disclosure('ประวัติการเปลี่ยนพาดหัว');
   for(const r of s.revisions)history.append(el('p',fmt(r.observed)+' — '+r.title));
   item.append(history);
  }
  list.append(item);
 }
 details.append(list,el('p','จำนวนรายการต้นทางไม่ได้หมายถึงจำนวนหลักฐานที่เป็นอิสระ','quiet'));card.append(details);
 if(e.related?.length){
  const related=disclosure('ประเด็นที่อาจเกี่ยวข้อง ('+e.related.length+')','related');
  for(const r of e.related){const b=el('button',r.title,'related-link');b.onclick=()=>{focused=r.id;tier='all';animate=true;$('#category').value='';$('#search').value='';update();render();document.getElementById('event-'+r.id)?.scrollIntoView({block:'center'});};related.append(b);}
  related.append(el('p','ระบบพบความคล้ายคลึงของพาดหัว ยังไม่ยืนยันว่าเป็นเหตุการณ์เดียวกัน','quiet'));card.append(related);
 }
 const actions=el('div',undefined,'actions');
 const read=el('button',seen[e.id]===fingerprint(e)?'อ่านแล้ว':'ทำเครื่องหมายว่าอ่านแล้ว');
 read.onclick=()=>{mark(e);read.textContent='อ่านแล้ว';const label=meta.querySelector('.new');if(label)label.remove();};
 actions.append(el('span','ประมาณ '+(e.costSeconds||60)+' วินาที','quiet'),read);card.append(actions);
 return card;
}
function render(){
 if(!data)return;
 $('#fresh').textContent='ข้อมูลล่าสุด: '+fmt(data.updated)+', '+data.sourceStatus.filter(s=>s.ok).length+'/'+data.sourceStatus.length+' แหล่งเชื่อมต่อได้';
 const all=data.events,metrics=$('#metrics');metrics.replaceChildren();
 for(const [label,value] of [['พาดหัวในระบบ',all.reduce((n,e)=>n+e.sources.length,0)],['กลุ่มข่าว',data.total],['ข่าวที่ลดความสำคัญ',all.filter(e=>e.tier==='C').length]]){const m=el('div',undefined,'metric');m.append(el('strong',String(value)),el('span',label));metrics.append(m);}
 let events=tier==='brief'?briefData:tier==='delta'?all.filter(e=>e.fresh&&seen[e.id]!==fingerprint(e)):all.filter(e=>tier==='all'||e.tier===tier);
 const q=$('#search').value.trim().toLocaleLowerCase('th'),category=$('#category').value;
 events=events.filter(e=>(!category||(e.categories||[]).includes(category))&&(!q||[e.title,...(e.categories||[]),...e.sources.flatMap(s=>[s.title,s.publisher])].some(s=>s.toLocaleLowerCase('th').includes(q))));
 if(focused){const item=events.find(e=>e.id===focused);if(item)events=[item,...events.filter(e=>e.id!==focused)];focused=null;}
 const feed=$('#feed');feed.replaceChildren();$('#section-title').textContent=modeNames[tier];
 $('#reading-cost').textContent=tier==='brief'?'ประมาณ '+Math.ceil(events.reduce((n,e)=>n+(e.costSeconds||60),0)/60)+' นาที, '+events.length+' กลุ่ม':events.length+' กลุ่มข่าว';
 for(const e of events)feed.append(cardFor(e));
 // Entry motion plays only after a choice the reader made (first load, budget, tier, category), never on typing or background refresh.
 if(animate){feed.querySelectorAll('.event').forEach(c=>c.classList.add('enter'));animate=false;}
 feed.append(el('div',events.length?'อ่านครบแล้ว, '+events.length+' กลุ่มข่าว':'ไม่มีข้อมูลในกลุ่มนี้','end'));
 const src=$('#sources');src.replaceChildren();for(const s of data.sourceStatus){const item=el('div',undefined,'source-row');const labels={recent:'มีข้อมูลภายใน '+(Math.round((s.freshWindowHours||72)/24))+' วัน',stale:'เนื้อหาล่าสุดเกิน '+(Math.round((s.freshWindowHours||72)/24))+' วัน',empty:'เชื่อมต่อได้ แต่ยังไม่มีรายการใหม่',unverified:'ยังไม่ได้ตรวจสอบล่าสุด',unavailable:'ไม่พร้อมใช้งาน'};item.append(el('strong',s.publisher),el('span',s.ok?(s.empty?'เชื่อมต่อได้ แต่ยังไม่มีรายการ':'เชื่อมต่อสำเร็จ '+s.count+' รายการ'):'เชื่อมต่อไม่ได้',s.ok?'quiet':'stale'),el('span',labels[s.freshness]||'ไม่ทราบสถานะ','quiet'),el('span',s.releaseCleared?(s.license||'ข้อมูลเปิด (Open Data Common)'):'รอตรวจสิทธิ์การนำไปใช้',s.releaseCleared?'quiet':'stale'),el('span',s.checkAgeMinutes==null?'ยังไม่มีเวลาตรวจ':'ตรวจล่าสุด '+s.checkAgeMinutes+' นาทีที่แล้ว','quiet'),el('span',typeof s.successRate==='number'?'อัตราสำเร็จ '+Math.round(s.successRate*100)+'%':'ยังไม่มีสถิติอัตราสำเร็จ','quiet'),el('span','เผยแพร่ล่าสุด '+fmt(s.lastPublished),'quiet'));src.append(item);}
}
for(const b of document.querySelectorAll('[data-min]'))b.onclick=()=>{minutes=Number(b.dataset.min);tier='brief';animate=true;update();refresh();};
for(const b of document.querySelectorAll('[data-tier]'))b.onclick=()=>{tier=b.dataset.tier;animate=true;update();render();};
$('#search').addEventListener('input',render);$('#category').addEventListener('change',()=>{animate=true;render();});
function update(){for(const b of document.querySelectorAll('[data-min]')){const active=Number(b.dataset.min)===minutes;b.classList.toggle('active',active);b.setAttribute('aria-pressed',String(active));}for(const b of document.querySelectorAll('[data-tier]')){const active=b.dataset.tier===tier;b.classList.toggle('active',active);b.setAttribute('aria-pressed',String(active));}}
update();refresh();
function renderNote(){if(!window.PRISM_STATIC)return;const n=$('#static-note');if(n){n.hidden=false;n.textContent='สแนปช็อตข้อมูล ณ '+window.PRISM_SNAPSHOT+' น. เวลาไทย, ไม่ใช่ฟีดสด, ระบบสร้างใหม่ทุก 30 นาที';}}
renderNote();
// The page is still a snapshot, but it follows the deploy: when CI publishes a
// new build, an open tab swaps to it without a reload.
let build=window.PRISM_SNAPSHOT||null;
async function followBuild(){
 if(document.hidden||!window.PRISM_STATIC)return;
 try{
  const r=await fetch('static-config.js?t='+Date.now(),{cache:'no-store'});
  if(!r.ok)return;
  const m=(await r.text()).match(/PRISM_SNAPSHOT="([^"]+)"/);
  if(!m||m[1]===build)return;
  build=m[1];window.PRISM_SNAPSHOT=build;renderNote();
  await refresh(true);
 }catch(e){}
}
// Revalidate visible active notices once their cache/expiry limit passes.
setInterval(()=>{if(!data||document.hidden)return;const now=Date.now();if(data.events.some(e=>e.sources.some(s=>s.alert?.state==='active'&&(now>=Date.parse(s.alert.expires)||now-Date.parse(s.alert.checked)>1800000))))refresh();},30000);
// Pick up ordinary updates, scheduled alerts and source status without a manual reload.
setInterval(()=>{if(!document.hidden)refresh();},300000);
setInterval(followBuild,120000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden){refresh();followBuild();}});
