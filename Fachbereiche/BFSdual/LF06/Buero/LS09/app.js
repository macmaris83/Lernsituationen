
'use strict';
const checkRoute='fachbegriffscheck';
const D=window.LESSON, ids=['index','handlungssituation','informieren','planen','entscheiden','durchfuehren','bewerten','reflektieren'];
const $=s=>document.querySelector(s);
const editor=window.BFS_EDITOR?.current;
if(editor)D.quiz0.forEach((q,i)=>{
 const key='index.html#handlungssituation::office-check-'+(i+1);
 q.q=editor.texts[key+'-q'] ?? q.q;
 q.o=q.o.map((value,n)=>editor.texts[key+'-a'+n] ?? value);
 const cfg=editor.checks[key];
 if(cfg){q.k=[Number(cfg.correct)];q.f=cfg.feedback;}
});
let api=null,active=false,readonly=false,state={v:{},seen:[],q0:{},q8:{},done:false},page='index';
let practiceMessage='';
const officeId='BFS_GLOBAL_BIKE_BUERO_SCORM12';
state.id=officeId;state.version=1;
const storage='global-bike-buero-v1'+(window.BFS_EDITOR?.preview?':editor-preview':'');
function find(w){for(let i=0;w&&i<50;i++){try{if(w.API&&w.API.LMSInitialize)return w.API;if(w.parent===w)break;w=w.parent}catch(e){break}}return null}
function set(k,v){return api.LMSSetValue(k,String(v))==='true'}
try {
  api=window.BFS_EDITOR?.preview ? null : (find(window)||find(window.opener));
  if(api){
    active=String(api.LMSInitialize('')).toLowerCase()==='true';
    if(!active) throw Error('Moodle-Verbindung nicht verfügbar.');
    const get=key=>{
      const value=api.LMSGetValue(key);
      if(typeof api.LMSGetLastError==='function' && String(api.LMSGetLastError())!=='0') throw Error('Lernstand nicht verfügbar.');
      return String(value ?? '');
    };
    readonly=['browse','review'].includes(get('cmi.core.lesson_mode'));
    state=window.BFS_RESUME.office(get('cmi.suspend_data'),state,officeId,ids);
    if(['completed','passed'].includes(get('cmi.core.lesson_status')))state.done=true;
    if(!readonly&&!state.done)set('cmi.core.lesson_status','incomplete');
  }else{
    state=window.BFS_RESUME.office(localStorage.getItem(storage),state,officeId,ids);
  }
}catch(cause){
  if(cause instanceof window.BFS_RESUME.StateIssue)practiceMessage=window.BFS_RESUME.practiceNotice(cause,Boolean(api));
  else {readonly=true;practiceMessage='Der gespeicherte Lernstand ist nicht verfügbar. Öffne die Moodle-Aktivität erneut.';}
}
function save(){return saveOfficeProgress()}
function saveOfficeProgress(){
  window.dispatchEvent(new Event('bfs-office-progress'));
  if(readonly || practiceMessage) return false;
  try {
    const raw=JSON.stringify(state);
    if(!active){localStorage.setItem(storage,raw);return true;}
    if(raw.length>4096) throw Error('SCORM-Speichergrenze erreicht. Bitte kürzen Sie Freitextantworten.');
    const values=[['cmi.suspend_data',raw],['cmi.core.lesson_location',page]];
    if(state.done) values.push(['cmi.core.score.min','0'],['cmi.core.score.max','100'],
       ['cmi.core.score.raw',String(BFS_OFFICE_XP().points)],['cmi.core.lesson_status','completed']);
    if(!values.every(([key,value])=>set(key,value)) || api.LMSCommit('')!=='true') throw Error('Moodle hat den Speicherstand nicht bestätigt.');
    return true;
  } catch(error) {$('#status').textContent=error.message;return false;}
}
function esc(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function bind(){document.querySelectorAll('[data-save]').forEach(el=>{let k=el.dataset.save;if(el.type==='checkbox')el.checked=!!state.v[k];else el.value=state.v[k]||'';if(el.tagName==='TEXTAREA')el.maxLength=450;el.disabled=readonly||state.done;el.addEventListener('change',()=>{state.v[k]=el.type==='checkbox'?el.checked:el.value;save()})})}
function quiz(n){let box=$('#quiz'+n);if(!box)return;let qs=D['quiz'+n],st=state['q'+n],form=document.createElement('form');box.replaceChildren(form);
if(n===8&&!st.start&&!st.submitted){form.innerHTML='<button type="button" class="primary">Wissens-Check starten</button>';form.firstChild.disabled=readonly||state.done;form.firstChild.onclick=()=>{st.start=Date.now();save();quiz(n)};return}
if(n===8&&!st.submitted){let clock=document.createElement('p');clock.id='clock';form.append(clock)}
qs.forEach((q,i)=>{let f=document.createElement('fieldset');f.innerHTML='<legend>'+ (i+1)+'. '+esc(q.q)+'</legend><p>'+ (q.k.length===1?'Eine Antwort ist richtig.':'Mehrere Antworten sind richtig.')+'</p>';let order=q.o.map((_,j)=>j);if(n===8)order.sort((a,b)=>((a*5+i*3)%7)-((b*5+i*3)%7));order.forEach(j=>{let l=document.createElement('label');l.className='option';let inp=document.createElement('input');inp.type=q.k.length===1?'radio':'checkbox';inp.name='q'+i;inp.value=j;inp.checked=(st.a?.[i]||[]).includes(j);inp.disabled=readonly||state.done||!!st.submitted;l.append(inp,document.createTextNode(q.o[j]));f.append(l);inp.onchange=()=>{st.a=st.a||{};st.a[i]=Array.from(f.querySelectorAll('input:checked')).map(x=>Number(x.value));save();if(n===0){let fb=f.querySelector('.quiz-feedback');fb.textContent=(st.a[i][0]===q.k[0]?'Richtig. ':'Noch nicht richtig. ')+q.f;}}});if(n===0||st.submitted){let fb=document.createElement('p');fb.className='quiz-feedback';if(n===0&&st.a?.[i]?.length)fb.textContent=(st.a[i][0]===q.k[0]?'Richtig. ':'Noch nicht richtig. ')+q.f;if(st.submitted)fb.textContent='Lösung: '+q.k.map(j=>q.o[j]).join(' / ')+'. '+q.f;f.append(fb)}if(n===0 && q.glossary){
  f.id='bac-office-term-'+(i+1);
  f.tabIndex=-1;
  const link=document.createElement('a');
  link.className='office-term-glossar';
  link.textContent='Begriff nachschlagen';
  const from='index.html?glossarStelle='+f.id+'#fachbegriffscheck';
  link.href='ls-glossar.html?from='+encodeURIComponent(from)+'#'+q.glossary;
  f.append(link);
}form.append(f)});
if(n===0){let b=document.createElement('button');b.type='button';b.textContent='Check neu beginnen';b.disabled=readonly||state.done;b.onclick=()=>{state.q0={};save();quiz(0)};form.append(b)}
else if(st.submitted){let r=document.createElement('h3');r.textContent='Ergebnis: '+st.score.toFixed(2).replace('.',',')+' von 40 Punkten';form.prepend(r)}
else{let b=document.createElement('button');b.type='button';b.className='primary';b.textContent='Wissens-Check abgeben';b.disabled=readonly||state.done;b.onclick=()=>{if(confirm('Wissens-Check verbindlich abgeben?'))submitQuiz()};form.append(b)}
}
function submitQuiz(){let st=state.q8;if(st.submitted||readonly)return;st.score=D.quiz8.reduce((sum,q,i)=>{let a=st.a?.[i]||[];return sum+2*Math.max(0,a.reduce((s,j)=>s+(q.k.includes(j)?1/q.k.length:q.k.length===1?0:-1/q.k.length),0))},0);st.submitted=true;save();if(page==='bewerten')quiz(8)}
window.BFS_OFFICE_TERM_STATUS=()=>({
  completed:state.done, answers:D.quiz0.map((q,i)=>state.q0.a?.[i]?.[0] ?? null),
  right:D.quiz0.map(q=>q.k[0])
});
window.BFS_OFFICE_SET_TERM_SKIP=skipped=>{
 if (readonly || state.done) return false;
 if (skipped) state.v.termSkipped=true; else delete state.v.termSkipped;
 return save();
};
window.BFS_OFFICE_RESULTS=()=>{
 const defaults=BFS_OFFICE_CHROME_STATE(), phases=['handlungssituation','informieren','planen','entscheiden','durchfuehren','bewerten'];
 const done=phases.filter(phase=>defaults[phase] || state.v['task_'+phase]).length;
 const right=[...D.pages.handlungssituation.matchAll(/data-right="(\d+)"/g)];
 const casesCorrect=right.filter((item,i)=>state.v['case'+(i+1)]===item[1]).length;
 return {complete:state.done,path:state.v.paket,work:{checked:done,total:phases.length},casesCorrect,casesTotal:right.length,
  terms:D.quiz0.map((q,i)=>({answer:state.q0.a?.[i]?.[0],right:q.k[0]})),pendingTerms:Boolean(state.v.termSkipped),score:BFS_OFFICE_XP().points,
  scorm:active && !practiceMessage ? window.BFS_READ_SCORM_STATS?.(api) : null,
  saved:$('#status').textContent};
};
function render(){page=(location.hash.slice(1)===checkRoute || ids.includes(location.hash.slice(1)))?location.hash.slice(1):'index';if(ids.includes(page)&&!state.seen.includes(page)&&!readonly)state.seen.push(page);$('#page').innerHTML=D.pages[page];window.BFS_EDITOR?.apply($('#page'));document.querySelectorAll('nav.navigation a[href^="#"]').forEach(a=>{let id=a.getAttribute('href').slice(1);if(id===page)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');let c=a.querySelector('.station-check');if(c)c.hidden=!state.seen.includes(id)});$('#bar').style.width=state.seen.length/8*100+'%';$('#progress').textContent=state.seen.length+' von 8 Stationen besucht'+(state.done?' · abgeschlossen':'');$('#prev').disabled=page===ids[0];$('#next').disabled=page===ids[7];$('#prev').onclick=()=>location.hash=page==='planen'?checkRoute:page===checkRoute?'informieren':ids[ids.indexOf(page)-1];$('#next').onclick=()=>location.hash=page==='informieren'?checkRoute:page===checkRoute?'planen':ids[ids.indexOf(page)+1];if(page==='bewerten'){document.querySelectorAll('[data-bac-review-path]').forEach(panel=>{panel.hidden=panel.dataset.bacReviewPath!==state.v.paket;});}if(page==='durchfuehren'){let k=state.v.paket;$('#chosen').textContent=k?'Gewähltes Lernpaket: '+k:'Bitte wählen Sie in der Phase Entscheiden ein Lernpaket.';if(k)$('#chosen-material').innerHTML=D.materials[k]||''}bind();bindOfficeCaseQuestions();quiz(0);quiz(8);if($('#finish')){$('#finish').disabled=readonly||state.done;$('#finish').onclick=()=>{let missing=[];if(!state.v.paket)missing.push('Lernpaket');if(!state.v.abgabe)missing.push('Abgabebestätigung');if(state.v.termSkipped||!D.quiz0.every((q,i)=>state.q0.a?.[i]?.[0]===q.k[0]))missing.push('Fachbegriffs-Check');if(missing.length){$('#finish-msg').textContent='Noch offen: '+missing.join(', ');window.dispatchEvent(new Event('bfs-result'));return}state.done=true;if(!save()){state.done=false;$('#finish-msg').textContent=$('#status').textContent;window.dispatchEvent(new Event('bfs-result'));return}render();$('#finish-msg').textContent='Lernpaket abgeschlossen.';window.dispatchEvent(new Event('bfs-result'))}}save()}
$('#status').textContent=practiceMessage || (active?'Moodle-Verbindung aktiv.':'Lokale Vorschau: Fortschritt wird nur in diesem Browser gespeichert.');
function returnToGlossarySource() {
  const target=new URLSearchParams(location.search).get('glossarStelle');
  const anchor=target && document.getElementById(target);
  if (!anchor) return;
  const material=anchor.closest('details');
  if (material) material.open=true;
  requestAnimationFrame(()=>{anchor.focus({preventScroll:true});anchor.scrollIntoView({block:'center'});});
}
// Task acknowledgements use the normal suspend-data transaction.
window.BFS_OFFICE_TASK={
  get: phase => Boolean(state.done || (phase==='entscheiden' ? ['A','B','C'].includes(state.v.paket) : state.v['task_'+phase])),
  locked: () => readonly || state.done,
  set: (phase, checked) => {
    if (readonly || state.done || !['informieren','planen','entscheiden','durchfuehren','bewerten'].includes(phase)) return;
    if (checked) state.v['task_'+phase]=true; else delete state.v['task_'+phase];
    save();
  }
};
window.BFS_OFFICE_PATH=()=>state.v.paket;
window.BFS_OFFICE_XP=()=>{
 const completedOldCheck=state.done && D.quiz0.length>6 &&
    !Object.keys(state.q0.a || {}).some(key=>Number(key)>=6);
  const scoredCards=completedOldCheck ? D.quiz0.slice(0,6) : D.quiz0;
  const correct=scoredCards.map((q,i)=>Boolean(state.q0.a?.[i] && q.k.every(k=>state.q0.a[i].includes(k)) && q.k.length===state.q0.a[i].length));
 const qOK=correct.filter(Boolean).length;
 const done=['paket','grund','check0','check1','check2','check3','check4','check5','abgabe'].filter(k=>state.v[k]).length;
 return {points:Math.round((60*qOK/Math.max(1,correct.length)+(38.08*(done-Number(Boolean(state.v.paket)))/8 + (state.v.paket?1.92:0)))*100)/100,maxPoints:100,correct};
};
if(active&&!practiceMessage&&!location.hash){let loc=api.LMSGetValue('cmi.core.lesson_location');if(loc===checkRoute || ids.includes(loc))location.hash=loc}
window.addEventListener('hashchange',()=>{render();window.scrollTo(0,0)});window.addEventListener('pagehide',()=>{save();if(active){api.LMSFinish('');active=false}});setInterval(()=>{let st=state.q8;if(st.start&&!st.submitted){let sec=Math.max(0,2700-Math.floor((Date.now()-st.start)/1000));if($('#clock'))$('#clock').textContent='Restzeit: '+Math.floor(sec/60)+':'+String(sec%60).padStart(2,'0');if(sec===0)submitQuiz()}},1000);render();returnToGlossarySource();

// Büro-Lernsituation: Die vier Leseantworten nutzen denselben Speicher wie der Arbeitsplan.
function bindOfficeCaseQuestions() {
  window.BAC_OFFICE_CASE = {
    read: key => state.v[key] || '',
    locked: () => readonly || state.done,
    stage(key, value) {
      if (readonly || state.done || !/^case[1-4]$/.test(key)) return;
      state.v[key] = 'draft:' + value;
      save();
    }
  };
  for (const group of document.querySelectorAll('fieldset[data-bfs-office-case]')) {
    const key = group.dataset.bfsOfficeCase;
    const feedback = group.querySelector('[data-situation-feedback]');
    function showFeedback(value) {
      const matched = value === group.dataset.right;
      feedback.textContent = (matched ? 'Richtig. ' : 'Noch einmal nachlesen. ') + group.dataset.explain;
    }
    for (const choice of group.querySelectorAll('input[type="radio"]')) {
      choice.checked = state.v[key] === choice.value;
      choice.disabled = readonly || state.done;
      if (choice.checked) showFeedback(choice.value);
      choice.addEventListener('change', () => {
        if (!choice.checked || choice.disabled) return;
        state.v[key] = choice.value;
        showFeedback(choice.value);
        save();
      });
    }
  }
}

// Completion colors reflect evidence already recorded by the office SCORM.
window.BFS_OFFICE_CHROME_STATE = () => ({
  index: Boolean(state.v.orientationRead),
  handlungssituation: ['case1','case2','case3','case4'].every((key,index) => {
    const right = Array.from(D.pages.handlungssituation.matchAll(/data-right="(\d+)"/g))[index]?.[1];
    return right !== undefined && String(state.v[key]) === right;
  }),
  informieren: Boolean(state.done),
  planen: Boolean(state.v.plan?.trim()),
  entscheiden: ['A','B','C'].includes(state.v.paket),
  durchfuehren: Boolean(state.v.abgabe),
  bewerten: Boolean(state.v.abgabe && ['check0','check1','check2','check3','check4','check5'].every(key => state.v[key])),
  reflektieren: Boolean(state.done)
});
