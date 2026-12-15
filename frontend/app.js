'use strict';
const el=id=>document.getElementById(id);
const chat=el('chat'),input=el('q'),form=el('composer');
function node(tag,value,cls){
 const n=document.createElement(tag);
 if(value)n.textContent=value;
 if(cls)n.className=cls;
 return n;
}
let previous='', recent=[], active;
function source(parent,item,i){
 const name=item.source;
 const web=/^https:\/\/(?:[a-z0-9-]+\.)*(?:rta\.ae|excellencedriving\.com|icp\.gov\.ae|gdrfad\.gov\.ae|mohre\.gov\.ae|u\.ae|dubai\.ae|moi\.gov\.ae|tamm\.abudhabi|abudhabimobility\.gov\.ae)\//i.test(item.url);
 if(!web&&!/^[a-z0-9_-]+\.pdf$/i.test(name))return;
 const title=web?name:name.replace('GDRFA_renewal_residency','ICP_residence_renewal')
   .replace('ICP_visa_status_change','GDRFA_visa_status_change')
   .replace('GDRFA_residence_permit_student','GDRFA_Student_residence_permit')
   .replace(/\.pdf$/,'').replaceAll('_',' ');
 const d=node('details');
 const page=item.page?' · p. '+item.page:'';
 d.append(node('summary','['+(i+1)+'] '+title+page));
 if(item.excerpt)d.append(node('p',item.excerpt));
 const a=node('a',web?'Open guide ↗':'Open source PDF ↗');
 a.href=web?item.url:'documents/'+encodeURIComponent(name)+(item.page?'#page='+item.page:'');
 a.target='_blank';a.rel='noopener';
 d.append(a);parent.append(d);
}
function setBusy(on){
 el('send').textContent=on?'Stop':'Ask ↑';
 input.required=!on;
}
async function ask(){
 if(active){voice.end();active.abort();return}
 const question=input.value.trim();
 if(!question)return;
 el('intro').hidden=el('ideas').hidden=true;
 voice.pause();
 const card=node('article'), answer=node('p','Checking the source documents…','answer');
 card.append(node('div',question,'question'),node('small','NAVIGATOR'),answer);
 const topic=/licen[cs]e|driv/i.test(question)?'drive':/visa|residen|passport/i.test(question)?'visa':/work|job/i.test(question)?'work':'guide';
 answer.textContent=({drive:'Checking driving licence guides',visa:'Checking residence and visa guides',work:'Checking work permit guides',guide:'Checking service guides'})[topic]+'…';
 answer.classList.add('thinking',topic);
 chat.append(card);input.value='';input.placeholder='Ask a follow-up…';
 setBusy(true);form.scrollIntoView({block:'end'});
 const ctrl=active=new AbortController();
 const timer=setTimeout(()=>ctrl.abort('timeout'),95000);
 try{
  const res=await fetch('ask',{method:'POST',signal:ctrl.signal,headers:{'Content-Type':'application/json'},body:JSON.stringify({question,previous,history:recent})});
  if(!res.ok)throw Error(String(res.status));
  const data=await res.json();
  if(ctrl!==active)return;
  answer.replaceChildren();
  for(const part of data.answer.split(/(\[\d+\])/)){
   const i=Number(part.slice(1,-1))-1;
   if(!/^\[\d+\]$/.test(part)||!data.sources[i]){answer.append(part);continue;}
   const cite=node('button',part,'cite');
   cite.onclick=()=>{const detail=card.querySelectorAll('details')[i];if(detail){detail.open=true;detail.scrollIntoView({block:'center'})}};
   answer.append(cite);
  }
  if(data.sources.length){
   card.append(node('small','SOURCES'));
   data.sources.forEach((s,i)=>source(card,s,i));
  }
  const listen=node('button','▷ Listen','listen');
  if(data.audio_id) answer.after(listen);
  listen.onclick=()=>voice.play(data,listen);
  if(data.audio_id){ previous=data.topic||'';recent=[...recent,question].slice(-3); }
  if(voice.enabled && data.audio_id)voice.play(data,listen);
  else if(voice.enabled)voice.end();

 }catch(error){
  if(active===ctrl)voice.end();
  if(active!==ctrl)return;
  answer.textContent=ctrl.signal.aborted&&ctrl.signal.reason!=='timeout'?'Stopped.':error.message==='429'?'The demo is busy. Please try again shortly.':'I couldn’t reach the assistant. Check the server connection and try again.';
  if(!input.value)input.value=question;
 }finally{
  clearTimeout(timer);answer.classList.remove('thinking');
  if(active===ctrl){
   active=null;setBusy(false);
   card.scrollIntoView({block:'start'});
  }
 }
}
form.onsubmit=e=>{e.preventDefault();ask()};
input.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();if(!active)ask()}};
el('new').onclick=()=>{
 voice.end();active?.abort();active=null;previous='';recent=[];setBusy(false);
 chat.replaceChildren();input.value='';input.placeholder='Ask a question about life in the UAE…';
 el('intro').hidden=el('ideas').hidden=false;window.scrollTo(0,0);
};
document.querySelectorAll('#ideas button').forEach(b=>b.onclick=()=>{input.value=b.textContent;ask()});
fetch('health').then(r=>r.json()).then(d=>{
 el('status').textContent='Ready';
}).catch(()=>{el('status').textContent='Offline · Start the API'});
