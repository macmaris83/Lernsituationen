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
  const command = /(^|[.!?;:]\s+|,\s+|\bund\s+|\boder\s+)(abgeben|abgleichen|ableiten|antworten|ausfüllen|auswählen|auswerten|baut|bearbeit(?:e|en|et)|beantwort(?:e|en|et)|begründe[n]?|begründet|benenn(?:e|en|t)|beleg(?:e|en|t)|berechn(?:e|en|et)|beschreib(?:e|en|t)|beschrift(?:e|en|et)|bestimm(?:e|en|t)|beurteil(?:e|en|t)|bewert(?:e|en|et)|dokumentier(?:e|en|t)|entscheid(?:e|en|et)|entnimm|entnehmt|entnehmen|entwirf|entwerf(?:en|t)|entwickl(?:e|et)|entwickel(?:n|t)|ergänz(?:e|en|t)|erklär(?:e|en|t)|erläuter(?:e|n|t)|ermittl(?:e|et)|ermitteln|erprob(?:e|en|t)|erschließ(?:e|en|t)|erstell(?:e|en|t)|fass(?:e|en|t)|find(?:e|en|et)|formulier(?:e|en|t)|füll(?:e|en|t)|führ(?:e|en|t)|geb(?:en|t)|gestalt(?:e|en|et)|gib|halt(?:e|en|et)|helf(?:en|t)|hört|identifizier(?:e|en|t)|klärt|klär(?:e|en)|kombinier(?:e|en|t)|kontrollier(?:e|en|t)|lad(?:e|en|et)|leg(?:e|en|t)|leit(?:e|en|et)|les(?:en|t)|lies|list(?:e|en|et)|lös(?:e|en|t)|markier(?:e|en|t)|nennt|nenn(?:e|en)|notier(?:e|en|t)|nutz(?:e|en|t)|öffn(?:e|en|et)|ordn(?:e|en|et)|pitcht|plan(?:e|en|t)|präsentier(?:e|en|t)|prüf(?:e|en|t)|rechn(?:e|en|et)|reflektier(?:e|en|t)|reich(?:e|en|t)|recherchier(?:e|en|t)|sammel(?:e|n|t)|schätz(?:e|en|t)|schau(?:e|en|t)|schreib(?:e|en|t)|sicht(?:e|en|et)|sieh|sieht|skizzier(?:e|en|t)|sortier(?:e|en|t)|stell(?:e|en|t)|stimm(?:e|en|t)|streich(?:e|en|t)|such(?:e|en|t)|test(?:e|en|et)|trag(?:e|en|t)|tragt|trenn(?:e|en|t)|üb(?:e|en|t)|überarbeit(?:e|en|et)|überleg(?:e|en|t)|überprüf(?:e|en|t)|übertrag(?:e|en|t)|untersuch(?:e|en|t)|verbind(?:e|en|et)|verbesser(?:e|n|t)|verdicht(?:e|en|et)|vergleich(?:e|en|t)|verfass(?:e|en|t)|verwend(?:e|en|et)|vervollständig(?:e|en|t)|vollzieh(?:e|en|t)|wähl(?:e|en|t)|wert(?:e|en|et)|zeichn(?:e|en|et)|zeig(?:e|en|t)|zieh(?:e|en|t)|ändert|änder(?:e|n))(?=$|[\s,.;:!?()])/gi;
  function operators(scope) {
    const blocks=scope.querySelectorAll(':is(.assignment-body,.task-original-preview,.pdf-task,.situation-prose,[data-bfs-work-phase]) :is(p,li)');
    for (const block of blocks) {
      if (block.closest('table,.assignment-note,.pdf-notes,.bfs-link-placeholder,[data-assessment-widget]') || block.querySelector('p,li')) continue;
      const walker=document.createTreeWalker(block,NodeFilter.SHOW_TEXT);
      const nodes=[];while (walker.nextNode()) nodes.push(walker.currentNode);
      const instruction=nodes.map(node=>node.data).join('');
      const marks=[];
      const particles={füll:'aus',führ:'durch',lad:'hoch',reich:'ein',stell:'dar',fass:'zusammen',ordn:'zu',leg:'fest',trag:'ein',leit:'ab',geh:'ein'};
      const matches=[...instruction.matchAll(command)];
      for (const [i, match] of matches.entries()) {
        const start=match.index+match[1].length;
        const end=start+match[2].length;
        marks.push({start,end});
        const root=Object.keys(particles).find(verb=>match[2].toLowerCase().startsWith(verb));
        if (!root) continue;
        const remainder=instruction.slice(end,matches[i+1]?.index ?? instruction.length).split(/[.!?;:]/,1)[0].trimEnd();
        const particle=particles[root];
        if (remainder.toLowerCase().endsWith(' '+particle)) marks.push({start:end+remainder.length-particle.length,end:end+remainder.length});
      }
      let offset=0;
      for (const node of nodes) {
        const value=node.data, start=offset;
        offset+=value.length;
        if (node.parentElement.closest('.bfs-operator,button,label,[data-quiz-submit]')) continue;
        const local=marks.filter(mark=>mark.start<offset && mark.end>start);
        if (!local.length) continue;
        let last=0;
        const fragment=document.createDocumentFragment();
        for (const mark of local) {
          const index=Math.max(0,mark.start-start), end=Math.min(value.length,mark.end-start);
          fragment.append(value.slice(last,index),el('strong','bfs-operator',value.slice(index,end)));
          last=end;
        }
        fragment.append(value.slice(last));node.replaceWith(fragment);
      }
    }
  }
  function paragraphs(scope) {
    const blocks=scope.querySelectorAll(':is(.assignment-body,.task-original-preview,.pdf-task) p');
    for (const paragraph of blocks) {
      if (paragraph.closest('.assignment-note,.pdf-notes,[data-assessment-widget],table')) continue;
      for (const command of [...paragraph.querySelectorAll('.bfs-operator')].reverse()) {
        if (!/^[A-ZÄÖÜ]/.test(command.textContent) || !paragraph.contains(command)) continue;
        const preceding=document.createRange();
        preceding.selectNodeContents(paragraph);preceding.setEndBefore(command);
        if (!/[.!?;]\s*$/.test(preceding.toString())) continue;
        const rest=document.createRange();
        rest.selectNodeContents(paragraph);rest.setStartBefore(command);
        const next=paragraph.cloneNode(false);
        for (const attr of next.getAttributeNames()) if (attr==='id' || attr.startsWith('data-edit')) next.removeAttribute(attr);
        next.append(rest.extractContents());paragraph.after(next);
      }
    }
  }
  function numberSubtasks(scope) {
    const bodies=scope.querySelectorAll('.assignment-frame > .task-original-preview, .task-focus-panel > .assignment-body, .pdf-task');
    for (const body of bodies) {
      const task=body.closest('.assignment-frame');
      const raw=task?.dataset.taskNumber || body.querySelector('.pdf-task-meta')?.textContent.match(/Aufgabe\s+(\d+[A-Z]?)/)?.[1];
      if (!raw) continue;
      const number=raw.replace(/^0+(?=\d)/,'');
      const blocks=[...body.querySelectorAll('p,li')].filter(block=>{
        if (block.closest('.assignment-note,.pdf-notes,.bfs-path-guide,[data-assessment-widget],table,fieldset') || block.querySelector('p,li')) return false;
        const operator=block.querySelector('.bfs-operator');
        if (!operator) return false;
        const prefix=document.createRange();prefix.selectNodeContents(block);prefix.setEndBefore(operator);
        return !prefix.toString().trim() || Boolean(block.querySelector(':scope > .bfs-subtask-number'));
      });
      if (blocks.length<2) continue;
      blocks.forEach((block,index)=>{
        const value=`${number}.${index+1}`;
        let label=block.querySelector(':scope > .bfs-subtask-number');
        if (!label) {
          label=el('span','bfs-subtask-number');
          block.prepend(label,' ');
        }
        if (label.textContent!==value) label.textContent=value;
        block.classList.add('bfs-subtask');
      });
    }
  }
  function officeCard(details, phase, competence) {
    const panel=details.querySelector(':scope > [data-bac-panel]'), content=panel?.querySelector(':scope > section.card');
    if (!content || details.closest('.form20-office-task')) return;
    const title=content.querySelector(':scope > h1,:scope > h2');
    const number=['informieren','planen','entscheiden','durchfuehren','bewerten','reflektieren'].indexOf(phase)+1;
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
      next.disabled=!done.checked || (phase!=='entscheiden' && done.disabled);frame.classList.toggle('focus-card-complete',done.checked);doneMark.hidden=!done.checked;
      if (phase==='entscheiden') done.disabled=true;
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
      operators(document);
      paragraphs(document);
      numberSubtasks(document);
      window.addEventListener('bfs-progress',()=>window.SOZ_TASK_FOCUS?.refresh());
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
      operators(page);
      paragraphs(page);
      numberSubtasks(page);
      page.querySelectorAll('.bac-timer').forEach(timerView);focusView();
    }
    new MutationObserver(sync).observe(page,{childList:true});
    window.addEventListener('bfs-bac-focus',focusView);window.addEventListener('hashchange',sync);
    sync();
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
