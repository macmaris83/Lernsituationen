/* A single shared material menu follows the active task. */
(() => {
  'use strict';
  const phases = new Set(['handlungssituation','informieren','planen','entscheiden','durchfuehren','bewerten','reflektieren']);
  const route = () => location.hash.slice(1);
  const regularPanel = '.assignment-frame > .task-accordion[open] > .task-focus-panel';
  const officePanel = 'details.bac-task[open] > [data-bac-panel]';

  function regular() {
    const host = document.querySelector('.lesson-content');
    const menu = host?.querySelector('details[data-bfs-material-menu]');
    if (!menu) return;
    let requested = new URL(location.href).searchParams.get('bfsTask');
    function returnToCaseQuestion() {
      if(!requested)return;
      const task=[...host.querySelectorAll('details.bac-task[data-task-id]')].find(el=>el.dataset.taskId===requested);
      if(!task)return;
      requested=null;
      if(!task.open)task.querySelector(':scope > summary')?.click();
      const u=new URL(location.href);u.searchParams.delete('bfsTask');
      try{history.replaceState(history.state,'',u);}catch{}
    }
    const marker = document.createComment('Materialzugriff der Phase');
    menu.before(marker);
    function relocate() {
      const panel = host.querySelector(officePanel) || (document.body.classList.contains('task-focus') && host.querySelector(regularPanel));
      if (panel && menu.parentNode !== panel) panel.prepend(menu);
      else if (!panel && menu.previousSibling !== marker) marker.after(menu);
    }
    new MutationObserver(returnToCaseQuestion).observe(host,{childList:true,subtree:true});
    returnToCaseQuestion();
    new MutationObserver(relocate).observe(document.body,{attributes:true,attributeFilter:['class']});
    host.addEventListener('toggle',relocate,true);
    window.addEventListener('bfs-bac-focus',relocate);
    relocate();
  }

  function office(page) {
    const parsed = document.createElement('template');
    parsed.innerHTML = window.LESSON?.pages?.informieren || '';
    const codeOf = element => element.querySelector(':scope > summary')?.textContent.trim().match(/^(M\d+)\s*[·–-]/)?.[1];
    const materials = [...parsed.content.querySelectorAll('details')].map(el => ({
      code:codeOf(el), title:el.querySelector(':scope > summary')?.textContent.trim()
    })).filter(item=>item.code);
    if (!materials.length) return;
    const menu = document.createElement('details');
    menu.className = 'card phase-materials material-access bfs-material-access';
    menu.dataset.bfsMaterialMenu = '';
    menu.open = true;
    const summary = document.createElement('summary');
    summary.textContent = 'Materialzugriff';
    const nav = document.createElement('nav');
    nav.className = 'material-grid';
    nav.setAttribute('aria-label','Materialien');
    menu.append(summary,nav);
    for (const item of materials) {
      const a = document.createElement('a');
      a.className = 'material-link';
      a.dataset.bacMaterial = item.code;
      const b = document.createElement('b');
      const title = document.createElement('span');
      b.textContent=item.code;
      title.textContent=' · '+item.title.replace(/^M\d+\s*[·–-]\s*/,'');
      a.append(b,title); nav.append(a);
    }
    const clean = () => {
      const u=new URL(location.href);
      for (const key of ['bfsMaterial','bfsPhase','bfsTask','glossarStelle']) u.searchParams.delete(key);
      return u;
    };
    // An actual URL also supports new tabs, reload, keyboard and the browser Back button.
    function destination(a) {
      const current=route(), u=clean();
      u.hash='informieren';
      u.searchParams.set('bfsMaterial',a.dataset.bacMaterial);
      u.searchParams.set('bfsPhase',current);
      const task=page.querySelector(officePanel)?.closest('[data-task-id]')?.dataset.taskId;
      if(task)u.searchParams.set('bfsTask',task);
      a.href=u;
    }
    function relocate() {
      if (!phases.has(route())) {
        if(menu.isConnected)menu.remove();
        return;
      }
      const target=page.querySelector(officePanel) || page;
      if(menu.parentNode!==target || target.firstElementChild!==menu)target.prepend(menu);
      for(const a of nav.children)destination(a);
    }
    let restored=null;
    function restorePlace() {
      const url=new URL(location.href), current=route();
      if(!phases.has(current))return;
      const code=url.searchParams.get('bfsMaterial');
      const task=url.searchParams.get('bfsTask');
      if(code && current==='informieren') {
        const doc=[...page.querySelectorAll('details')].find(el=>codeOf(el)===code);
        if(!doc || restored===doc)return;
        restored=doc;
        const container=doc.closest('details.bac-task');
        if(container)container.open=true;
        doc.open=true;
        const backTo=url.searchParams.get('bfsPhase');
        if(phases.has(backTo)) {
          const back=document.createElement('a'), ret=clean();
          ret.hash=backTo;
          if(task)ret.searchParams.set('bfsTask',task);
          back.href=ret;back.className='bfs-material-return';back.dataset.bfsMaterialReturn='';
          back.textContent=task?'Zurück zur Aufgabe':'Zurück zur Phase';
          doc.querySelector('summary').after(back);
        }
        requestAnimationFrame(()=>{doc.querySelector('summary')?.focus({preventScroll:true});doc.scrollIntoView({block:'start'});});
      } else if(!code && task) {
        const frame=[...page.querySelectorAll('details.bac-task[data-task-id]')].find(item=>item.dataset.taskId===task);
        if(!frame || restored===frame)return;
        restored=frame;frame.open=true;
        const cleaned=clean();cleaned.hash=current;
        try{history.replaceState(history.state,'',cleaned)}catch{}
        requestAnimationFrame(()=>{frame.querySelector('summary')?.focus({preventScroll:true});frame.scrollIntoView({block:'start'});});
      }
    }
    function sync(){relocate();restorePlace()}
    // Material and focus are constructed independently of the office route renderer.
    // Observe replacements of the page itself, not our menu's href or focus updates.
    new MutationObserver(sync).observe(page,{childList:true});
    page.addEventListener('toggle',sync,true);
    window.addEventListener('bfs-bac-focus',sync);
    window.addEventListener('hashchange',sync);
    for(const event of ['pointerdown','focusin','contextmenu','click']) nav.addEventListener(event,e=>{
      const a=e.target.closest('a[data-bac-material]');if(a)destination(a);
    });
    sync();
  }
  function init() {
    const officeMount=document.getElementById('page');
    if(officeMount && window.LESSON?.pages)office(officeMount);else regular();
  }
  if(document.readyState!=='complete')document.addEventListener('DOMContentLoaded',init,{once:true});
  else init();
})();
