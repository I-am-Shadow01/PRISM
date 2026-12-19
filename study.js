'use strict';
const $=s=>document.querySelector(s);
const create=(tag,text)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;return e;};
const root=$('#study');
const id=crypto.randomUUID();
let packets=[],order=[],round=0,results=[],startTime=0,snapshot=null;
$('#consent').onchange=e=>$('#start').disabled=!e.target.checked;
$('#start').onclick=async()=>{
 $('#start').disabled=true;
 try{
  const res=await fetch(window.PRISM_STATIC?'api/events.json':'/api/events');if(!res.ok)throw Error('HTTP '+res.status);
  const data=await res.json();snapshot=data.updated;
  const candidates=data.events.filter(e=>e.fresh&&e.sources.length&&e.tier!=='C');
  const chosen=candidates.filter(e=>e.tier==='A');
  if(chosen.length<4||candidates.length<20)throw Error('ยังมีข่าวสดไม่พอสำหรับการทดลอง');
  const target=[chosen[0],chosen[1],chosen[2],chosen[3]];
  const rest=candidates.filter(e=>!target.includes(e));
  packets=[0,1].map(i=>({targets:target.slice(i*2,i*2+2),events:[...target.slice(i*2,i*2+2),...rest.slice(i*10,i*10+10)]}));
  const random=new Uint32Array(1);crypto.getRandomValues(random);
  order=(random[0]&1)?['ranked','chrono']:['chrono','ranked'];
  if(random[0]&2)packets.reverse();
  show();
 }catch(e){root.append(create('p','เริ่มไม่ได้: '+e.message));$('#start').disabled=false;}
};
function show(){
 root.replaceChildren();
 const packet=packets[round],mode=order[round];
 root.append(create('h2','รอบ '+(round+1)+' / 2'),create('p','ค้นหาแหล่งข่าวที่ลงพาดหัวด้านล่างจากรายการข่าว แล้วเลือกคำตอบทั้งสองข้อ สามารถย้อนดูรายการได้'));
 const form=create('form');
 const publishers=[...new Set(packets.flatMap(p=>p.events.flatMap(e=>e.sources.map(s=>s.publisher))))];
 const questions=[];
 for(const [i,e] of packet.targets.entries()){
  const source=e.sources[0],label=create('label','ข้อ '+(i+1)+' · '+source.title),select=create('select');
  select.name='q'+i;select.required=true;const blank=create('option','เลือกแหล่งข่าว');blank.value='';select.append(blank);
  for(const p of [...new Set([source.publisher,...publishers])].sort((a,b)=>a.localeCompare(b,'th'))){const o=create('option',p);o.value=p;select.append(o);}
  label.append(select);form.append(label);questions.push({id:source.id,answer:source.publisher,select});
 }
 const rows=mode==='ranked'?[...packet.events].sort((a,b)=>b.score-a.score).flatMap(e=>e.sources.map(s=>({s,group:e.id}))):packet.events.flatMap(e=>e.sources.map(s=>({s,group:null}))).sort((a,b)=>(b.s.published||'').localeCompare(a.s.published||''));
 const list=create('div');list.className='study-list';let previous=null;
 for(const {s,group} of rows){const item=create('div');item.className='study-row';if(group&&group!==previous)item.append(create('small','กลุ่มเหตุการณ์'));item.append(create('strong',s.title),create('span',s.publisher));list.append(item);previous=group;}
 const submit=create('button','ส่งคำตอบ');submit.type='submit';form.append(submit);
 form.onsubmit=e=>{e.preventDefault();const seconds=(performance.now()-startTime)/1000;const answers=questions.map(q=>({articleId:q.id,correct:q.select.value===q.answer}));results.push({mode,seconds:Math.round(seconds*1000)/1000,answers,correct:answers.filter(a=>a.correct).length,questionCount:answers.length,articleIds:rows.map(r=>r.s.id)});round++;if(round<2)show();else done();};
 root.append(form,list);startTime=performance.now();window.scrollTo(0,0);
}
function done(){
 root.replaceChildren(create('h2','จบการทดลอง'),create('p','ผลนี้เป็นข้อมูลรายบุคคล ไม่สามารถสรุปประสิทธิภาพของระบบจากผู้ทดลองคนเดียวได้'));
 for(const r of results)root.append(create('p',(r.mode==='ranked'?'PRISM จัดอันดับและจัดกลุ่ม':'เรียงตามเวลา')+': '+r.correct+'/'+r.questionCount+' ถูก · '+r.seconds.toFixed(1)+' วินาที'));
 const save=create('button','ส่งออกผลแบบไม่ระบุตัวตน');save.onclick=()=>{const blob=new Blob([JSON.stringify({version:1,participantId:id,snapshot,results},null,2)],{type:'application/json'});const url=URL.createObjectURL(blob);const a=create('a');a.href=url;a.download='prism-study-'+id+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};root.append(save);
}
