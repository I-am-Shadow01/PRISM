'use strict';
let minutes=5,tier='brief',data=null,briefData=[],request=0,focused=null,animate=true,stale=false,loadFailed=false;
const $=s=>document.querySelector(s);
// All wording goes through t(): the strings live in dict.js, the language in i18n.js.
const t=(k,v)=>window.PRISM_I18N.t(k,v);
const locale=()=>window.PRISM_I18N.lang==='en'?'en-GB':'th-TH';
let seen={};
try{seen=JSON.parse(localStorage.getItem('prism.read.v1')||'{}')||{};}catch{}
function el(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;}
function fmt(s,precision){if(!s)return t('date.unknown');const d=new Date(s);if(Number.isNaN(+d))return t('date.unknown');return d.toLocaleString(locale(),precision==='day'?{dateStyle:'medium',timeZone:'Asia/Bangkok'}:{dateStyle:'medium',timeStyle:'short',timeZone:'Asia/Bangkok'});}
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
  data=feed;briefData=feed.brief;stale=false;loadFailed=false;
  const cat=$('#category'),old=cat.value;cat.replaceChildren(el('option',t('category.all')));cat.firstChild.value='';
  for(const c of [...new Set(data.events.flatMap(e=>e.categories||[]))].sort((a,b)=>a.localeCompare(b,'th'))){const o=el('option',c);o.value=c;cat.append(o);}
  cat.value=old;render();
 }catch(err){
  if(current!==request)return;
  if(!data){loadFailed=true;$('#feed').replaceChildren(el('p',t('load.failed')));return;}
  stale=true;render();
 }
}
function cardFor(e){
 const card=el('article',undefined,'event');card.id='event-'+e.id;
 const meta=el('div',undefined,'meta');
 meta.append(el('span',t('tier.'+e.tier),'tier tier-'+e.tier),el('span',fmt(e.published,e.datePrecision)),el('span',t('card.sources',{n:e.sources.length})));
 if(!e.fresh)meta.append(el('span',t('card.stale'),'stale'));
 if(seen[e.id]!==fingerprint(e))meta.append(el('span',seen[e.id]?t('card.updated'):t('card.unread'),'new'));
 const active=e.sources.find(s=>s.alert&&s.alert.state==='active');
 if(active){
  const alert=el('div',undefined,'alert');alert.append(el('strong',t('alert.title')),el('span',t('alert.valid',{t:fmt(active.alert.expires)})));
  if(active.alert.areas?.length)alert.append(el('span',t('alert.areas',{a:active.alert.areas.join(', ')})));
  alert.append(el('span',t('alert.checked',{t:fmt(active.alert.checked)}),'quiet'));
  card.append(alert);
 }
 card.append(meta,el('h3',e.title));
 const tags=el('div',undefined,'tags');for(const c of e.categories||[])tags.append(el('span',c));card.append(tags);
 const attribution=el('p',t('card.reportedBy',{p:[...new Set(e.sources.map(s=>s.publisher))].join(', ')}),'attribution');
 const licences=[...new Set(e.sources.map(s=>s.license).filter(Boolean))];
 if(licences.length)attribution.append(el('span',t('card.licence',{l:licences.join(', ')}),'quiet'));
 card.append(attribution);
 const details=disclosure(t('card.evidence'),'evidence');
 details.append(el('p',e.reason),el('p',e.uncertainty,'quiet'));
 const list=el('ol');
 for(const s of e.sources){
  const item=el('li');item.append(anchor(s),el('div',fmt(s.published,s.datePrecision),'quiet'));
  if(s.summary&&s.summary!==s.title)item.append(el('p',s.summary,'summary-text'));
  if(s.citations?.length){
   const refs=el('div',undefined,'citations');refs.append(el('strong',t('cite.title')));
   for(const c of s.citations)refs.append(extLink(c.url,(c.publisher?c.publisher+' — ':'')+c.title));
   item.append(refs);
  }
  if(s.license){
   const licence=el('p',undefined,'licence');
   licence.append(document.createTextNode(t('licence.a',{p:s.publisher})),extLink(s.licenseUrl,s.license),document.createTextNode(t('licence.b')));
   item.append(licence);
  }
  if(s.alert){
   const known=['active','expired','unknown','scheduled','inactive'].includes(s.alert.state);
   item.append(el('p',t('alert.status',{s:t(known?'alert.'+s.alert.state:'alert.other'),t:fmt(s.alert.expires)})));
   if(s.alert.areas?.length)item.append(el('p',t('alert.areas',{a:s.alert.areas.join(', ')})));
  }
  if(s.revisions?.length){
   const history=disclosure(t('card.history'));
   for(const r of s.revisions)history.append(el('p',fmt(r.observed)+' — '+r.title));
   item.append(history);
  }
  list.append(item);
 }
 details.append(list,el('p',t('card.evidenceNote'),'quiet'));card.append(details);
 if(e.related?.length){
  const related=disclosure(t('card.related',{n:e.related.length}),'related');
  for(const r of e.related){const b=el('button',r.title,'related-link');b.onclick=()=>{focused=r.id;tier='all';animate=true;$('#category').value='';$('#search').value='';update();render();document.getElementById('event-'+r.id)?.scrollIntoView({block:'center'});};related.append(b);}
  related.append(el('p',t('card.relatedNote'),'quiet'));card.append(related);
 }
 const actions=el('div',undefined,'actions');
 const read=el('button',seen[e.id]===fingerprint(e)?t('card.read'):t('card.markRead'));
 read.onclick=()=>{mark(e);read.textContent=t('card.read');const label=meta.querySelector('.new');if(label)label.remove();};
 actions.append(el('span',t('card.cost',{n:e.costSeconds||60}),'quiet'),read);card.append(actions);
 return card;
}
function render(){
 if(!data)return;
 $('#fresh').textContent=stale?t('fresh.stale',{t:fmt(data.updated)}):t('fresh',{t:fmt(data.updated),ok:data.sourceStatus.filter(s=>s.ok).length,all:data.sourceStatus.length});
 $('#fresh').classList.toggle('stale',stale);
 const all=data.events,metrics=$('#metrics');metrics.replaceChildren();
 for(const [label,value] of [[t('metric.headlines'),all.reduce((n,e)=>n+e.sources.length,0)],[t('metric.groups'),data.total],[t('metric.low'),all.filter(e=>e.tier==='C').length]]){const m=el('div',undefined,'metric');m.append(el('strong',String(value)),el('span',label));metrics.append(m);}
 let events=tier==='brief'?briefData:tier==='delta'?all.filter(e=>e.fresh&&seen[e.id]!==fingerprint(e)):all.filter(e=>tier==='all'||e.tier===tier);
 const q=$('#search').value.trim().toLocaleLowerCase('th'),category=$('#category').value;
 events=events.filter(e=>(!category||(e.categories||[]).includes(category))&&(!q||[e.title,...(e.categories||[]),...e.sources.flatMap(s=>[s.title,s.publisher])].some(s=>s.toLocaleLowerCase('th').includes(q))));
 if(focused){const item=events.find(e=>e.id===focused);if(item)events=[item,...events.filter(e=>e.id!==focused)];focused=null;}
 const feed=$('#feed');feed.replaceChildren();$('#section-title').textContent=t('mode.'+tier);
 $('#reading-cost').textContent=tier==='brief'?t('cost.brief',{m:Math.ceil(events.reduce((n,e)=>n+(e.costSeconds||60),0)/60),n:events.length}):t('cost.other',{n:events.length});
 for(const e of events)feed.append(cardFor(e));
 // Entry motion plays only after a choice the reader made (first load, budget, tier, category), never on typing or background refresh.
 if(animate){feed.querySelectorAll('.event').forEach(c=>c.classList.add('enter'));animate=false;}
 feed.append(el('div',events.length?t('end.done',{n:events.length}):t('end.empty'),'end'));
 const src=$('#sources');src.replaceChildren();for(const s of data.sourceStatus){const item=el('div',undefined,'source-row');const d=Math.round((s.freshWindowHours||72)/24);const labels={recent:t('src.recent',{d}),stale:t('src.stale',{d}),empty:t('src.empty'),unverified:t('src.unverified'),unavailable:t('src.unavailable')};item.append(el('strong',s.publisher),el('span',s.ok?(s.empty?t('src.okEmpty'):t('src.ok',{n:s.count})):t('src.fail'),s.ok?'quiet':'stale'),el('span',labels[s.freshness]||t('src.unknown'),'quiet'),el('span',s.releaseCleared?(s.license||t('src.openData')):t('src.pending'),s.releaseCleared?'quiet':'stale'),el('span',s.checkAgeMinutes==null?t('src.noCheck'):t('src.age',{n:s.checkAgeMinutes}),'quiet'),el('span',typeof s.successRate==='number'?t('src.rate',{n:Math.round(s.successRate*100)}):t('src.noRate'),'quiet'),el('span',t('src.published',{t:fmt(s.lastPublished)}),'quiet'));src.append(item);}
}
for(const b of document.querySelectorAll('[data-min]'))b.onclick=()=>{minutes=Number(b.dataset.min);tier='brief';animate=true;update();refresh();};
for(const b of document.querySelectorAll('[data-tier]'))b.onclick=()=>{tier=b.dataset.tier;animate=true;update();render();};
$('#search').addEventListener('input',render);$('#category').addEventListener('change',()=>{animate=true;render();});
function update(){for(const b of document.querySelectorAll('[data-min]')){const active=Number(b.dataset.min)===minutes;b.classList.toggle('active',active);b.setAttribute('aria-pressed',String(active));}for(const b of document.querySelectorAll('[data-tier]')){const active=b.dataset.tier===tier;b.classList.toggle('active',active);b.setAttribute('aria-pressed',String(active));}}
update();refresh();
function renderNote(){if(!window.PRISM_STATIC)return;const n=$('#static-note');if(n){n.hidden=false;n.textContent=t('static.note',{t:window.PRISM_SNAPSHOT});}}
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
// A language switch rebuilds everything app.js wrote itself; i18n.js has already re-applied the static text.
document.addEventListener('prism:lang',()=>{const all=$('#category').options[0];if(all)all.textContent=t('category.all');renderNote();if(data)render();else if(loadFailed)$('#feed').replaceChildren(el('p',t('load.failed')));});
// Revalidate visible active notices once their cache/expiry limit passes.
setInterval(()=>{if(!data||document.hidden)return;const now=Date.now();if(data.events.some(e=>e.sources.some(s=>s.alert?.state==='active'&&(now>=Date.parse(s.alert.expires)||now-Date.parse(s.alert.checked)>1800000))))refresh();},30000);
// Pick up ordinary updates, scheduled alerts and source status without a manual reload.
setInterval(()=>{if(!document.hidden)refresh();},300000);
setInterval(followBuild,120000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden){refresh();followBuild();}});
