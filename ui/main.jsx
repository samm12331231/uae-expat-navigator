import { endpoint } from '../frontend/api.js';
import React, {useEffect, useRef, useState} from 'react';
import {createRoot} from 'react-dom/client';
import {AssistantRuntimeProvider, ThreadPrimitive, useLocalRuntime, useAuiState} from '@assistant-ui/react';
import Markdown from 'react-markdown';
import {Compass, Plus, BookOpen, ArrowUp, ArrowUpRight, CarFront, BriefcaseBusiness, House, AudioLines, CornerDownLeft, X, Square, Copy, ExternalLink, Landmark, LoaderCircle} from 'lucide-react';
import {voice} from '../frontend/voice.js';

const portals = {
  'u.ae':['UAE Government','https://u.ae/'],
  RTA:['Dubai Roads and Transport Authority','https://www.rta.ae/'],
  MOHRE:['Ministry of Human Resources and Emiratisation','https://www.mohre.gov.ae/'],
  ICP:['Identity, Citizenship, Customs and Port Security','https://icp.gov.ae/'],
  GDRFA:['Dubai Residency and Foreigners Affairs','https://www.gdrfad.gov.ae/']
};
const prompts = [
  ['Driving','Fees & steps','How do I convert my Indian licence in Dubai?'],
  ['Residence','Eligibility','Can a UAE graduate get a Golden Visa?'],
  ['Work permits','Documents','What does a Golden Visa holder need for a work permit?'],
  ['Residence','Documents','Which documents do I need for a student visa?'],
  ['Driving','Eligibility','Can I exchange a UK driving licence in Dubai?'],
  ['Driving','Driving test','What if I fail the Golden Chance road test?'],
  ['Work permits','Duration','How long is a temporary work permit valid?'],
  ['Work permits','Eligibility','Can a student work on a training permit?'],
  ['Residence','Income','What salary do I need for virtual work residence?']
];
const icons={Driving:CarFront,Residence:House,'Work permits':BriefcaseBusiness};
const by=id=>document.getElementById(id);
const textOf=m=>m.content.find(p=>p.type==='text')?.text || '';
const adapter={
  async *run({messages,abortSignal}){
    const questions=messages.filter(m=>m.role==='user').map(textOf);
    const previous=messages.findLast(m=>m.metadata?.custom?.data?.topic)?.metadata.custom.data.topic || '';
    const question=questions.pop();
    try{
      const response=await fetch(endpoint('ask/stream'),{
        method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({question,previous,history:questions.slice(-3)}),
        signal:AbortSignal.any([abortSignal,AbortSignal.timeout(95000)])
      });
      if(!response.ok)throw Error(String(response.status));
      const reader=response.body.pipeThrough(new TextDecoderStream()).getReader();
      let buffer='',text='';
      try{
        while(true){
          const chunk=await reader.read();
          if(chunk.done)throw Error('Incomplete answer');
          buffer+=chunk.value;
          const frames=buffer.split('\n\n');
          buffer=frames.pop();
          for(const frame of frames){
            if(!frame.startsWith('data: '))continue;
            const event=JSON.parse(frame.slice(6));
            if(event.type==='error')throw Error('Unavailable');
            if(event.type==='text-delta' && event.delta){
              text+=event.delta;
              yield {content:[{type:'text',text}]};
            }
            if(event.type==='data-result'){
              const data=event.data;
              yield {content:[{type:'text',text:data.answer}],metadata:{custom:{data}}};
              return;
            }
          }
        }
      }finally{reader.cancel().catch(()=>{});}
    }catch(error){
      if(abortSignal.aborted)throw error;
      voice.end();
      if(!by('q').value)by('q').value=question;
      const text=error.message==='429'?'Navigator is busy. Please retry in a minute.':'Connection interrupted. Please try again.';
      yield {content:[{type:'text',text}]};
    }
  }
};

function Sources(){
  return <dialog id="sources" aria-labelledby="sourceTitle">
    <div className="flex items-center justify-between"><h2 id="sourceTitle">Official sources</h2>
      <button aria-label="Close sources" onClick={()=>by('sources').close()}><X/></button></div>
    <p>Navigator is an independent guide. Check current requirements with the issuing authority.</p>
    {Object.entries(portals).map(([id,[title,url]])=><a key={id} href={url} target="_blank" rel="noreferrer" className="portal">
      <strong>{id}</strong><span>{title}</span><ExternalLink/></a>)}
    <p>Answers use saved documents, reviewed guides and government searches. Individual providers may supply example prices.</p>
  </dialog>
}

function Ideas({ask,ready}){
  const [filter,setFilter]=useState('All');
  const choices=filter==='All'?prompts.slice(0,4):prompts.filter(p=>p[0]===filter);
  return <section className="ideas">
    <nav aria-label="Filter questions" className="flex">
      {['All',...Object.keys(icons)].map(name=><button key={name} aria-pressed={filter===name} onClick={()=>setFilter(name)}>{name}</button>)}
    </nav>
    <div className="grid gap-3 sm:grid-cols-2">
      {choices.map(([category,tag,title])=>{
        const Icon=icons[category];
        return <button className="prompt" key={title} onClick={()=>{if(ready)ask(title);else{by('q').value=title;by('q').focus()}}}>
          <span className="flex items-center gap-2"><Icon/>{tag}<ArrowUpRight className="ml-auto"/></span>{title}
        </button>
      })}
    </div>
  </section>
}

function citation(source,index){
  const file=source.source;
  let href, label;
  if(source.url){
    try{
      const url=new URL(source.url);
      const hosts=['rta.ae','excellencedriving.com','icp.gov.ae','gdrfad.gov.ae','mohre.gov.ae','u.ae','dubai.ae','moi.gov.ae','tamm.abudhabi','abudhabimobility.gov.ae','admobility.gov.ae'];
      const host=hosts.find(h=>url.hostname===h||url.hostname.endsWith('.'+h));
      if(url.protocol!=='https:'||!host)return null;
      href=url.href;
      label=({'rta.ae':'RTA Dubai','excellencedriving.com':'Excellence Driving','u.ae':'u.ae','gdrfad.gov.ae':'GDRFA'})[host]||host.split('.')[0].toUpperCase();
    }catch{return null}
  }else if(/^[a-z0-9_-]+\.pdf$/i.test(file)){
    href=endpoint('documents/'+file+'#page='+Number(source.page||1));
    label=file.includes('renewal_residency')?'ICP':file.includes('visa_status_change')?'GDRFA':file.split('_')[0];
  }else return null;
  return {label,href,title:file,index:index+1,excerpt:source.excerpt};
}

function formatGuidance(raw){
  const checklist=raw.match(/^For Dubai (student residence|status adjustment), (?:prepare|gather) ([^.]+)\. (.*)$/s);
  if(checklist){
    const items=checklist[2].split(/, | and /).map(item=>'- '+item[0].toUpperCase()+item.slice(1));
    return ['### Required documents',...items,'',checklist[3]].join('\n');
  }
  return raw.replace(/^(The Dubai residence checklist lists AED)/,'### Fees (AED)\n\n$1')
    .replace(/^(Confirm applicable charges at checkout\.)/m,'> $1');
}

function Answer({message}){
  const last=useAuiState(s=>s.thread.messages.at(-1)?.id===message.id);
  const data=message.metadata?.custom?.data;
  const listen=useRef(null);
  const [vote,setVote]=useState('');
  async function rate(v){
    setVote('saving');
    try{
      const resp=await fetch(endpoint('feedback?event='+v),{method:'POST',body:'{}',signal:AbortSignal.timeout(5000)});
      if(!resp.ok || !(await resp.json()).ok)throw Error();
      setVote('saved');
    }catch{setVote('failed')}
  }
  const track=event=>navigator.sendBeacon?.(endpoint('feedback?event='+event),'{}');
  const [copy,setCopy]=useState('Copy');
  useEffect(()=>{
    if(data?.audio_id && voice.enabled)voice.play(data,listen.current);
    if(data && !data.audio_id)voice.end();
  },[data?.audio_id]);
  const raw=textOf(message);
  if(!raw)return <p className="flex items-center gap-2 py-5" role="status">{message.status?.type==='running'?<><LoaderCircle className="animate-spin"/>Checking sources…</>:'Stopped'}</p>;
  const refs=(data?.sources||[]).map(citation);
  const formatted=formatGuidance(raw).replace(/^(Required Documents|Fees \(AED\)|Step-by-Step Process):?$/gim,'### $1')
    .replace(/^(Warning|Important|Deadline):/gim,'> **$1** ')
    .replace(/^(1\. )/m,'\n$1')
    .replace(/\n\n(?=1\. )/,'\n\n### Step-by-step process\n\n')
    .replace(/\n\n(?=Excellence Driving lists AED)/,'\n\n### Fees (AED)\n\n')
    .replace(/\[(\d+)\](?!\()/g,'[$1](#source-$1)');
  function Link({href,children}){
    const ref=refs[Number(href?.match(/^#source-(\d+)$/)?.[1])-1];
    return ref?<a className="inlineRef" onClick={()=>track('citation')} href={ref.href} target="_blank" rel="noreferrer" aria-label={ref.label+' source '+ref.index}>{children}</a>:children;
  }
  return <section className="response">
    <div className="prose" dir="auto"><Markdown skipHtml components={{a:Link,img:()=>null}}>{formatted}</Markdown></div>
    <div className="flex flex-wrap gap-2">{refs.filter(Boolean).map(ref=><a className="ref" key={ref.index} title={ref.title} onClick={()=>track('citation')} href={ref.href} rel="noreferrer" target="_blank">{ref.index} · {ref.label}<ExternalLink/></a>)}</div>
    {refs.some(r=>r?.excerpt)&&<details><summary>View source excerpts</summary>{refs.map(r=>r?.excerpt&&<p key={r.index}><strong>{r.index} · {r.title}</strong><br/>{r.excerpt}</p>)}</details>}
    {data?.actions?.map(a=><a className="portal" key={a.url} href={a.url} target="_blank" rel="noreferrer" onClick={()=>track('action')}><strong>{a.title} ↗</strong><span>{a.hint}</span></a>)}
    {data?.audio_id&&<div className="flex gap-4 items-center actions">
      <button ref={listen} onClick={()=>voice.play(data,listen.current)}>▷ Listen</button>
      <button onClick={async()=>{try{await navigator.clipboard.writeText(raw);setCopy('Copied')}catch{setCopy('Select text to copy')}}}><Copy/>{copy}</button>
    </div>}
    {data&&<div className="actions flex items-center gap-3 text-sm" aria-live="polite">{vote==='saved'?'Thanks for your feedback.':vote==='saving'?'Saving…':<>{vote==='failed'?'Feedback not saved. Try again?':'Was this helpful?'}{['up','down'].map(v=><button key={v} onClick={()=>rate(v)}>{v==='up'?'Yes':'No'}</button>)}</>}</div>}
    {last && refs.length>0 && <div className="follow flex flex-wrap gap-2">
      {(data.topic?.startsWith('driving ') && raw.includes('Golden Chance')
        ? ['What documents should I bring?', 'What if I fail the road test?']
        : ['Which documents do I need?', 'How much does it cost?']).map(prompt=>
        <button key={prompt} onClick={()=>{by('q').value=prompt;by('q').focus()}}>{prompt}</button>)}
    </div>}
  </section>
}

function Message(){
  const message=useAuiState(s=>s.message);
  return message.role==='user'?<h2 className="question" dir="auto">{textOf(message)}</h2>:<Answer message={message}/>;
}

function Chat({runtime}){
  const busy=useAuiState(s=>s.thread.isRunning);
  const count=useAuiState(s=>s.thread.messages.length);
  const [connection,setConnection]=useState(navigator.onLine?'starting':'offline');
  useEffect(()=>{
    voice.bind();
    let stopped=false, timer, active;
    const down=()=>{
      clearTimeout(timer);
      active?.abort();
      setConnection('offline');
    };
    async function connect(){
      clearTimeout(timer);
      active?.abort();
      if(!navigator.onLine){down();return}
      setConnection('starting');
      const controller=new AbortController();
      active=controller;
      const signal=AbortSignal.any([controller.signal,AbortSignal.timeout(10000)]);
      try{
        const r=await fetch(endpoint('health'),{cache:'no-store',signal});
        if(r.ok && (await r.json()).status==='ok'){
          if(!stopped && !controller.signal.aborted)setConnection('ready');
          return;
        }
      }catch{}
      if(!stopped && !controller.signal.aborted)timer=setTimeout(connect,3000);
    }
    window.addEventListener('offline',down);
    window.addEventListener('online',connect);
    connect();
    return ()=>{
      stopped=true;
      active?.abort();
      clearTimeout(timer);
      window.removeEventListener('offline',down);
      window.removeEventListener('online',connect);
    };
  },[]);
  useEffect(()=>{if(busy)document.querySelectorAll('.question')[Math.ceil(count/2)-1]?.scrollIntoView({block:'start'})},[busy,count]);
  function ask(value){
    const question=value.trim();
    if(!question||busy||connection!=='ready')return;
    voice.pause();
    by('q').value='';
    runtime.thread.append(question);
  }
  return <>
    <header className="flex items-center justify-between">
      <div className="brand"><span><Compass/></span>UAE Expat Navigator</div>
      <div className="flex items-center gap-2">
        <button aria-label="New chat" onClick={()=>{voice.end();runtime.thread.cancelRun();runtime.thread.reset();by('q').value='';by('q').focus();window.scrollTo(0,0)}}><Plus/><span>New chat</span></button>
        <button onClick={()=>by('sources').showModal()}><BookOpen/>Sources</button>
      </div>
    </header>
    <Sources/>
    <main className={count?'conversation':'home'}>
      {!count&&<div className="intro"><h1>Official UAE procedures,<br/><em>answered with sources.</em></h1>
        <p>Instant answers on visas, RTA driving licences, and MOHRE work permits—grounded directly in government portals.</p></div>}
      <ThreadPrimitive.Root><ThreadPrimitive.Messages components={{UserMessage:Message,AssistantMessage:Message}}/></ThreadPrimitive.Root>
      <div className="dock">
        <form id="composer" onSubmit={e=>{e.preventDefault();if(busy){voice.end();runtime.thread.cancelRun()}else ask(by('q').value)}}>
          <textarea id="q" aria-label="Ask Navigator" dir="auto" rows="2" maxLength="380" placeholder={count?'Ask a follow-up…':'Ask about Dubai license exchange, Golden Visa rules, or work permit fees...'}
            onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();ask(e.currentTarget.value)}}}/>
          <div className="controls flex items-center gap-2">
            <span className="hint"><CornerDownLeft/> Enter to send</span>
            <button type="button" id="talk" disabled={connection!=='ready'} aria-pressed="false"><AudioLines/><span id="talkLabel">Voice chat</span></button>
            <button id="send" disabled={!busy&&connection!=='ready'} aria-label={busy?'Stop':'Send question'}>{busy?<Square/>:<ArrowUp/>}</button>
          </div>
          <div id="notice" role="status" hidden/>
          {connection==='starting'&&<div className="startup" role="status"><LoaderCircle aria-hidden="true"/><div><strong>Starting Navigator…</strong><span>You can start typing while we connect.</span></div></div>}
          {connection==='offline'&&<p role="alert">Navigator is offline. Check your connection.</p>}
        </form>
      </div>
      {!count&&<>
        <div className="trust"><Landmark/>Grounded in: {Object.keys(portals).map(id=><a href={portals[id][1]} key={id} target="_blank" rel="noreferrer">{id}</a>)}</div>
        <Ideas ask={ask} ready={connection==='ready'}/>
      </>}
      <footer>Independent guide · Check current rules with the issuing authority.<br/>Optional providers include OpenAI, Groq and Cohere for questions or excerpts. Playback may use ElevenLabs. Avoid personal details.</footer>
    </main>
  </>
}
function App(){
  const runtime=useLocalRuntime(adapter);
  return <AssistantRuntimeProvider runtime={runtime}><Chat runtime={runtime}/></AssistantRuntimeProvider>
}
createRoot(by('root')).render(<App/>);
