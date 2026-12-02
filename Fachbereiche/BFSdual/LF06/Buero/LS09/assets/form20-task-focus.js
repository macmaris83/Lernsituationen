/* Reference task presentation. Original timers and learning-state controls stay bound. */
(() => {
  'use strict';
  function el(tag, name, text) {
    const n=document.createElement(tag);
    if (name) n.className=name;
    if (text) n.textContent=text;
    return n;
  }
  const clockSvg='<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/></svg>';
  const peopleSvg='<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="9" cy="7" r="3"/><path d="M3 21v-3a6 6 0 0 1 12 0v3M16 4a3 3 0 0 1 0 6m1 3a5 5 0 0 1 4 5v3"/></svg>';
  const netSvg='<svg class="focus-net" viewBox="0 0 100 100" aria-hidden="true"><polygon points="50,8 90,37 75,85 25,85 10,37" fill="#f1f6fa" stroke="#526e83" stroke-width="2.6"/><polygon points="50,23 76,42 66,73 34,73 24,42" fill="none" stroke="#7e96a7" stroke-width="2"/><path d="M50 51L90 37M50 51L75 85M50 51L25 85M50 51L10 37" stroke="#6e879a" stroke-width="2.4"/><path d="M50 51L50 8" stroke="#0078a8" stroke-width="7" stroke-linecap="round"/><circle cx="50" cy="8" r="5" fill="#0078a8"/></svg>';
  function symbols(strip) {
    const top=strip.querySelector('.focus-symbol-top');
    if (!top.querySelector('img') && document.querySelector('[data-phase-export],[data-form20-workbook],.bfs-phase-export')) {
      const logo=el('img','assignment-goodnotes focus-goodnotes-logo');
      logo.src='assets/goodnotes.png';logo.width=logo.height=20;logo.alt='Goodnotes';
      top.append(logo);
    }
    if (!strip.querySelector('.assignment-social,.focus-phase-form')) {
      const form=el('span','assignment-social');
      form.dataset.socialForm='free';form.innerHTML=peopleSvg;
      form.append(el('span','','Frei wählbar'));strip.append(form);
      form.title='Arbeitsform frei wählbar';
    }
  }
  function timerView(group) {
    if (!group || group.querySelector('.focus-timer-row')) return;
    const time=group.querySelector('[role=timer]'), pause=group.querySelector('button');
    const sound=group.querySelector('input'), note=group.querySelector('[role=status]');
    if (!time || !pause || !sound || !note) return;
    group.classList.add('focus-timer');
    const row=el('div','focus-timer-row'), icon=el('span','focus-clock');
    icon.innerHTML=clockSvg;time.classList.add('focus-countdown');
    const label=sound.closest('label');
    label.className='focus-sound';label.title='Signalton ein- oder ausschalten';
    sound.setAttribute('aria-label','Signalton bei Zeitablauf');
    label.replaceChildren(sound,' 🔔');
    note.classList.add('focus-timer-note');
    row.append(icon,time,pause,label);group.replaceChildren(row,note);
  }
  function cleanCopy(node) {
    const copy=node.cloneNode(true);
    copy.querySelectorAll('input,textarea,select,button,form,fieldset,details,[data-assessment-widget],[data-bfs-xp],.bfs-choice-status,.bfs-link-placeholder').forEach(e=>e.remove());
    for (const element of [copy,...copy.querySelectorAll('*')]) {
      for (const name of element.getAttributeNames()) if (name==='id' || name==='for' || name.startsWith('data-') || name.startsWith('on')) element.removeAttribute(name);
    }
    return copy;
  }
  function officeCard(details, phase, competence) {
    const panel=details.querySelector(':scope > [data-bac-panel]'), content=panel?.querySelector(':scope > section.card');
    if (!content || details.closest('.form20-office-task')) return;
    const title=content.querySelector(':scope > h1,:scope > h2');
    const number=['informieren','planen','entscheiden','durchfuehren','bewerten'].indexOf(phase)+1;
    const frame=el('article','assignment-frame form20-office-task');
    frame.dataset.taskId=details.dataset.taskId;frame.dataset.taskMinutes=details.dataset.taskMinutes;
    frame.dataset.taskNumber=String(number);
    details.before(frame);frame.append(details);details.classList.add('task-accordion');
    const summary=details.querySelector('summary');summary.className='task-summary';
    summary.setAttribute('aria-label','Aufgabe bearbeiten: '+title.textContent);
    const strip=el('span','focus-symbol-strip'),top=el('span','focus-symbol-top');
    top.append(el('span','assignment-number',String(number)));strip.append(top);
    summary.replaceChildren(strip);symbols(strip);
    const preview=el('div','task-original-preview');
    const time=el('span','assignment-time');time.innerHTML=clockSvg;
    time.append(' ca. '+frame.dataset.taskMinutes+' Minuten');
    const writePreview=()=>{
      const blocks=[...content.children].filter(e=>e.matches('p,ol,ul,article.package-task,#chosen-material') && !e.hidden && !e.matches('[data-assessment-widget]'));
      preview.replaceChildren(...blocks.map(cleanCopy).filter(e=>e.textContent.trim()),time);
    };
    writePreview();frame.append(preview);
    // Teacher edits and the selected office product update the read-only preview.
    new MutationObserver(writePreview).observe(content,{subtree:true,characterData:true,childList:true});
    preview.addEventListener('click',event=>{if(!event.target.closest('a,button'))summary.click();});
    panel.classList.add('task-focus-panel');content.classList.add('assignment-body');
    const heading=el('div','focus-task-heading'), skill=el('aside','focus-competence');
    const copy=el('div','focus-competence-copy'), radar=el('span','focus-net-wrap');
    radar.innerHTML=netSvg;copy.append(el('strong','','Fachkompetenz'),el('p','',competence));skill.append(copy,radar);
    const tools=el('div','focus-toolbar'), timer=panel.querySelector(':scope > [data-bac-timer]');
    timerView(timer);tools.append(timer);heading.append(skill,tools);panel.prepend(heading);
    const actions=panel.querySelector('.bac-task-actions'), [back,next]=actions.querySelectorAll('button');
    actions.classList.add('focus-task-footer');
    const backActions=el('div','focus-back-actions');backActions.append(back);next.classList.add('focus-next');
    const label=el('label','task-completion no-print'), done=el('input');done.type='checkbox';
    done.dataset.form20OfficeDone=phase;done.setAttribute('aria-label','Aufgabe '+number+' als erledigt markieren');
    label.append(done,el('span','sr-only','Aufgabe erledigt'));actions.replaceChildren(backActions,label,next);
    const doneMark=el('span','task-done-check','✓');doneMark.setAttribute('aria-label','Aufgabe erledigt');frame.append(doneMark);
    const grade=window.BFS_OFFICE_TASK;
    function doneView() {
      done.checked=grade.get(phase);done.disabled=grade.locked() || (phase==='entscheiden' && !window.BFS_OFFICE_PATH?.());
      next.disabled=done.disabled || !done.checked;frame.classList.toggle('focus-card-complete',done.checked);doneMark.hidden=!done.checked;
    }
    done.addEventListener('change',()=>{grade.set(phase,done.checked);doneView();});
    content.addEventListener('change',doneView);doneView();
  }
  function init() {
    const page=document.getElementById('page');
    if (!page || !window.LESSON?.pages) {
      document.querySelectorAll('.assignment-frame > .task-accordion').forEach(details=>{
        const summary=details.querySelector(':scope > summary'), preview=details.parentElement.querySelector(':scope > .task-original-preview');
        if (!summary || !preview) return;
        symbols(summary.querySelector('.focus-symbol-strip'));
        // The text already starts its bound timer inside the click. Use the same
        // entry point from the number, including keyboard-activated summaries.
        summary.addEventListener('click',event=>{
          if (details.open || event.defaultPrevented) return;
          event.preventDefault();preview.click();
        },true);
      });
      document.querySelectorAll('.task-original-preview').forEach(preview=>{
        // Rendering clones retain real material URLs but no controls or editor bindings.
        preview.querySelectorAll('[data-edit-text],[data-edit-image]').forEach(n=>{
          n.removeAttribute('data-edit-text');n.removeAttribute('data-edit-image');
        });
      });
      document.querySelectorAll('.bac-timer,.bfsdual-zusatzzeit[data-bac-timer]').forEach(timerView);
      return;
    }
    const home=el('template');home.innerHTML=window.LESSON.pages.index;
    const competence=home.content.querySelector('.orientation-priority p')?.textContent || '';
    const pilot=document.querySelector('[data-office-pilot]');
    const marker=pilot && document.createComment('Löppt-Pilot');
    if (pilot) pilot.before(marker);
    function focusView() {
      const active=page.querySelector('.form20-office-task details.task-accordion[open]');
      document.body.classList.toggle('task-focus',Boolean(active));
      if (active && pilot) {
        const actions=active.querySelector('.focus-task-footer');
        if (actions && pilot.nextElementSibling!==actions) actions.before(pilot);
        pilot.classList.add('focus-ai-help');
      } else if (pilot && marker.parentNode) {
        if(pilot.previousSibling!==marker)marker.after(pilot);
        pilot.classList.remove('focus-ai-help');
      }
    }
    function sync() {
      const phase=location.hash.slice(1), details=page.querySelector('details.bac-task[data-task-id="office-'+CSS.escape(phase)+'"]');
      if (details) {
        document.body.setAttribute('data-phase-layout','');
        officeCard(details,phase,competence);
        symbols(details.querySelector('.focus-symbol-strip'));
      }
      page.querySelectorAll('.bac-timer').forEach(timerView);focusView();
    }
    new MutationObserver(sync).observe(page,{childList:true});
    window.addEventListener('bfs-bac-focus',focusView);window.addEventListener('hashchange',sync);
    sync();
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
