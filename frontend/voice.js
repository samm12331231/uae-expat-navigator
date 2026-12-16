import { endpoint } from './api.js';
'use strict';
export const voice=(()=>{
 const by=id=>document.getElementById(id);
 const Recognition=window.SpeechRecognition||window.webkitSpeechRecognition;
 const audio=new Audio();
 let enabled=false, mic=null, button=null, seq=0, timer, url, request;
 const notice=text=>{by('notice').textContent=text;by('notice').hidden=!text};
 function pause(){
  seq++;clearTimeout(timer);
  if(mic){mic.onend=mic.onerror=mic.onresult=null;mic.abort();mic=null}
  request?.abort();audio.onended=audio.onerror=null;audio.pause();
  window.speechSynthesis?.cancel();
  if(url)URL.revokeObjectURL(url);
  if(button)button.textContent='▷ Listen';
  button=null;notice('');
 }
 function end(){
  enabled=false;pause();
  by('talk').setAttribute('aria-pressed','false');by('talkLabel').textContent='Voice chat';
 }
 function fail(text){end();notice(text)}
 function listen(){
  if(!enabled)return;
  const rec=mic=new Recognition();
  rec.lang='en-US';rec.continuous=false;rec.interimResults=true;
  let final=false;
  notice('Listening… Pause when you finish.');
  rec.onresult=e=>{
   if(mic!==rec)return;
   const text=Array.from(e.results,r=>r[0].transcript).join(' ').trim();
   by('q').value=text.slice(0,380);
   if(text.length>380)return fail('Question too long. Please shorten it before asking.');
   final=e.results[e.results.length-1].isFinal;
  };
  rec.onerror=e=>{if(rec===mic)fail(e.error==='not-allowed'?'Allow microphone access to talk.':'No clear speech detected. Try Chrome, or type your question.')};
  rec.onend=()=>{
   if(rec!==mic||!enabled)return;
   mic=null;
   if(final&&by('q').value.trim())by('composer').requestSubmit();
   else fail('Voice chat paused. Try again when ready.');
  };
  try{rec.start()}catch{fail('Microphone unavailable. You can still type.')}
 }
 async function play(data,b){
  if(button===b){end();return}
  pause();const id=seq;button=b;b.textContent='■ Stop';
  notice('Preparing audio…');
  const done=()=>{if(id!==seq)return;pause();if(enabled)timer=setTimeout(listen,420)};
  const fallback=()=>{
   if(id!==seq)return;
   audio.onerror=null;
   if(!window.speechSynthesis)return fail('Playback unavailable. Try Listen again.');
   const line=new SpeechSynthesisUtterance(data.answer.replace(/\[\d+\]/g,''));
   line.lang=/[\u0600-\u06ff]/.test(data.answer)?'ar-AE':'en-US';line.onend=done;
   line.onerror=()=>{if(seq===id)fail('Tap Listen to retry playback.')};
   notice('Speaking · Device voice');speechSynthesis.speak(line);
  };
  try{
   if(data.device_voice)return fallback();
   request=new AbortController();
   const response=await fetch(endpoint('speech/'+encodeURIComponent(data.audio_id)),{method:'POST',body:'{}',signal:request.signal});
   if(!response.ok)throw Error();
   const blob=await response.blob();
   if(seq!==id)return;
   audio.src=url=URL.createObjectURL(blob);audio.onended=done;
   notice('Speaking · '+response.headers.get('X-Voice'));
   await audio.play();
   if(id===seq)audio.onerror=fallback;
  }catch{fallback()}
 }
 function bind(){
  by('talk').onclick=()=>{
   if(enabled)return end();
   if(!Recognition)return notice('Use Chrome or Safari for voice chat. Listen is still available.');
   if(by('send').ariaLabel==='Stop')return notice('Wait for the current answer first.');
   by('consent').showModal();
  };
  by('cancelVoice').onclick=()=>by('consent').close();
  by('begin').onclick=()=>{
   by('consent').close();pause();enabled=true;
   by('talkLabel').textContent='End voice';by('talk').setAttribute('aria-pressed','true');
   listen();
  };
 }
  document.addEventListener('visibilitychange',()=>{if(document.hidden)end()});
  window.addEventListener('pagehide',end);
 return {bind,pause,end,play,get enabled(){return enabled}};
})();
