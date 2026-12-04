/* BFS package adapter for the checkpoint in the supplied 1.8.5 form. */
(() => {
  'use strict';
  const base=new URL('../',document.currentScript.src), options=window.BFS_TERM_OPTIONS;
  const phases=['index','handlungssituation','informieren','planen','entscheiden','durchfuehren','bewerten','reflektieren'];
  const names=new Set(options.files), check='begriffstraining.html', officeCheck='fachbegriffscheck';
  const key='bfs-form20-terms-route:'+base.pathname+(window.BFS_EDITOR?.preview?':preview':'');
  function read(k){try{return JSON.parse(sessionStorage.getItem(key+k))}catch{return null}}
  function store(k,value){try{sessionStorage.setItem(key+k,JSON.stringify(value))}catch{}}
  function relative(url){return url.pathname.slice(base.pathname.length)+url.search+url.hash}
  function local(value){
    if(typeof value!=='string' || !value || /^[a-z][a-z\d+.-]*:|^[/\\]/i.test(value))return null;
    try{
      const u=new URL(value,base), p=decodeURIComponent(u.pathname.slice(base.pathname.length));
      return u.origin===base.origin && u.pathname.startsWith(base.pathname) && names.has(p) ? u : null;
    }catch{return null}
  }
  function allowed(value){
    if(options.office && phases.some(phase=>value===phase+'.html'))return true;
    const u=local(value);
    return Boolean(u && (!options.office || !u.hash || phases.includes(u.hash.slice(1))));
  }
  function phase(){
    if(options.office)return location.hash.slice(1)||'index';
    return location.pathname.slice(base.pathname.length).replace(/\.html$/,'');
  }
  function thisOrigin(){
    if(options.office && phases.includes(phase()) && !location.search)return phase()+'.html';
    return relative(new URL(location.href));
  }
  function origin(){
    const recorded=read(':origin');
    return allowed(recorded)?recorded:'informieren.html';
  }
  function currentCheck(){return options.office?phase()===officeCheck:phase()==='begriffstraining'}
  function navigate(value){
    if(!allowed(value))return false;
    const u=options.office && phases.some(n=>value===n+'.html')?new URL('index.html#'+value.replace(/\.html$/,''),base):local(value);
    if(!u)return false;
    if(new URL(location.href).searchParams.has('bfs-vorschau'))u.searchParams.set('bfs-vorschau','1');
    location.assign(u);return true;
  }
  function enter(){
    if(currentCheck())return;
    if(allowed(thisOrigin()))store(':origin',thisOrigin());
    const next=new URL(options.office?'index.html#'+officeCheck:check,base);
    if(new URL(location.href).searchParams.has('bfs-vorschau'))next.searchParams.set('bfs-vorschau','1');
    location.assign(next);
  }
  window.BFS_TERM_ROUTE={allowed,origin,navigate,enter};
  function shell(){
    try{
      const parentDoc=window.parent.document;
      if(window.parent!==window && parentDoc.querySelector('[data-scorm-frame]')?.contentWindow===window)return parentDoc;
    }catch{}
    return document;
  }
  function snapshot(){
    if(window.GB?.snapshot)return window.GB.snapshot();
    try{return shell().defaultView.GlobalBikeSCORMSession?.read()}catch{return null}
  }
  function stats(){
    let roster=options.terms, answers=[], done=false, blocked=false;
    const state=snapshot();
    if(options.office && window.BFS_OFFICE_TERM_STATUS){
      const o=window.BFS_OFFICE_TERM_STATUS();
      answers=o.answers;roster=o.right.map(answer=>({answer}));
      // A completed six-term legacy attempt remains completed.
      done=o.completed && answers.slice(6).every(a=>a==null);
    }else if(state){
      answers=state.check||[];
      if(options.phases && !state.completed && !window.BFS_EDITOR?.preview && !window.GB?.readOnly){
        const completed=new Set(state.done||[]);
        for(const [name,require] of Object.entries(options.phases)){
          if(name===check)break;
          if([...require.common,...(require[state.path]||[])].some(id=>!completed.has(id))){blocked=true;break}
        }
      }
    }else{
      const cached=read(':status');
      if(cached)return cached;
    }
    const known=done?roster.length:roster.filter((r,i)=>answers[i]!=null && answers[i]===Number(window.BFS_EDITOR?.current?.checks?.[r.key]?.correct??r.answer)).length;
    const count=roster.length, started=answers.some(a=>a!=null)||Boolean(read(':started'));
    const status={count,known,started,complete:known===count,blocked,pending:count-known};
    store(':status',status);return status;
  }
  let observer=null;
  function clean(doc){
    doc.getElementById('bfs-fc-package-reminder')?.remove();
    doc.getElementById('bfs-fc-reminder-backdrop')?.remove();
    delete doc.body.dataset.fcReminderOpen;doc.body.style.removeProperty('--fc-reminder-space');
    observer?.disconnect();observer=null;
  }
  function reminder(doc,s){
    if(s.complete){clean(doc);return}
    if(!doc.head.querySelector('link[data-bfs-fc-style]') && doc!==document){
      const link=doc.createElement('link');link.rel='stylesheet';link.href=new URL('assets/bfs-terms-position.css',base);link.dataset.bfsFcStyle='';doc.head.append(link);
    }
    let pill=doc.getElementById('bfs-fc-package-reminder');
    if(!pill){
      const bg=doc.createElement('div');bg.id='bfs-fc-reminder-backdrop';bg.setAttribute('aria-hidden','true');
      pill=doc.createElement('button');pill.type='button';pill.id='bfs-fc-package-reminder';pill.className='bfs-fc-fixed-pill';
      pill.innerHTML='<span class="bfs-fc-dot" aria-hidden="true"></span><span class="bfs-fc-pill-copy"><strong></strong><small></small></span>';
      doc.body.prepend(bg,pill);
    }
    doc.body.dataset.fcReminderOpen='';
    pill.disabled=s.blocked;
    const title='Fachbegriffscheck offen · '+s.known+'/'+s.count;
    const detail=s.blocked?'Nach Informieren verfügbar':!s.started?'Noch nicht gestartet':s.pending+' Pflichtkarten noch offen';
    if(pill.querySelector('strong').textContent!==title)pill.querySelector('strong').textContent=title;
    if(pill.querySelector('small').textContent!==detail)pill.querySelector('small').textContent=detail;
    pill.setAttribute('aria-label',title+'. '+detail+'.');pill.onclick=enter;
    function space(){if(pill.isConnected)doc.body.style.setProperty('--fc-reminder-space',Math.ceil(pill.getBoundingClientRect().bottom+10)+'px')}
    space();
    if(!observer && window.ResizeObserver){observer=new ResizeObserver(space);observer.observe(pill)}
  }
  function badge(s){
    const link=document.querySelector('.stations [data-learning-page="informieren.html"],.navigation a[href="#informieren"],.navigation a[href="informieren.html"]');
    const li=link?.closest('li');if(!li || !link.querySelector('.station-icon'))return;
    li.classList.add('bfs-fc-badge-parent');
    let button=li.querySelector('.bfs-fc-test-badge');
    if(!button){
      button=document.createElement('button');button.type='button';button.className='bfs-fc-test-badge';
      button.innerHTML='<span aria-hidden="true"></span>';li.append(button);
      button.addEventListener('click',e=>{e.preventDefault();e.stopPropagation();if(!stats().blocked)enter()});
    }
    button.dataset.open=String(!s.complete&&(s.started||phases.indexOf(phase())>=3));
    button.dataset.complete=String(s.complete);
    button.firstChild.textContent=s.complete?'✓':'Aa';
    button.setAttribute('aria-label','Fachbegriffe-Check öffnen: '+(s.complete?'vollständig richtig abgeschlossen':s.known+' von '+s.count+' richtig')+'.');
  }
  function officeNav(){
    if(!options.office || !window.LESSON)return;
    const current=currentCheck(), page=document.getElementById('page');
    if(!page)return;
    document.body.toggleAttribute('data-bfs-office-check',current);
    const prev=document.getElementById('prev'),next=document.getElementById('next');
    if(!prev || !next)return;
    if(phase()==='informieren'){next.textContent='Weiter zum Fachbegriffe-Check →';next.onclick=enter}
    if(phase()==='planen'){prev.textContent='← Fachbegriffe-Check';prev.onclick=enter}
    if(phase()!=='informieren' && next.textContent==='Weiter zum Fachbegriffe-Check →')next.textContent='Weiter';
    if(phase()!=='planen' && prev.textContent==='← Fachbegriffe-Check')prev.textContent='Zurück';
  }
  function refresh(){
    officeNav();
    const host=shell();
    if(!currentCheck() && !allowed(thisOrigin()) || document.body.dataset.teacher || window.SOZ_TEACHER_VIEW?.active){
      clean(host);return;
    }
    const status=stats();
    reminder(host,status);badge(status);
  }
  let pending=false;
  function schedule(){if(!pending){pending=true;requestAnimationFrame(()=>{pending=false;refresh()})}}
  function init(){
    if(options.office && document.getElementById('page')){
      new MutationObserver(schedule).observe(document.getElementById('page'),{childList:true});
    }
    document.addEventListener('click',e=>{
      const a=e.target.closest('a[href]');const action=e.target.closest('[data-action]')?.dataset.action;
      if(action==='start'||action==='answer'||action==='submit')store(':started',true);
      if(action==='reset')store(':started',false);
      if(a && !options.office && a.origin===location.origin && a.pathname===new URL(check,base).pathname && !currentCheck() && allowed(thisOrigin()))store(':origin',thisOrigin());
      if(currentCheck())schedule();
    },true);
    for(const ev of ['bfs-office-progress','bfs-progress','pageshow','hashchange'])window.addEventListener(ev,schedule);
    window.addEventListener('pagehide',()=>{observer?.disconnect();observer=null;});
    refresh();
  }
  if(document.readyState!=='complete')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
