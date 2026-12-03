(() => {
  'use strict';
  const office = Boolean(document.getElementById('page'));
  const isReflection = () => office ? location.hash === '#reflektieren' : document.body.dataset.page === 'reflektieren.html';
  const data = () => office ? window.BFS_OFFICE_RESULTS?.() : window.GB?.results();
  const numberFormat = new Intl.NumberFormat('de-DE',{maximumFractionDigits:2});
  const statuses = {'passed':'Bestanden','completed':'Abgeschlossen','failed':'Nicht bestanden',
    'incomplete':'In Bearbeitung','not attempted':'Noch nicht begonnen','browsed':'Angesehen'};
  window.BFS_READ_SCORM_STATS = api => {
    const read = key => {
      try {
        const value = api.LMSGetValue(`cmi.core.${key}`);
        if (typeof api.LMSGetLastError === 'function' && String(api.LMSGetLastError()) !== '0') return '';
        return String(value ?? '').trim();
      } catch { return ''; }
    };
    return {status:read('lesson_status'), raw:read('score.raw'), max:read('score.max'), time:read('total_time')};
  };
  function node(tag, content, className) {
    const element = document.createElement(tag);
    if (content) element.textContent = content;
    if (className) element.className = className;
    return element;
  }
  function fraction(n, total) {return `${n} von ${total}`;}
  function bar(label, value) {
    const metric = node('div',null,'bfs-result-metric');
    metric.append(node('dt',label),node('dd',value));
    return metric;
  }
  function moodleStats(stat) {
    const section = node('section',null,'bfs-result-scorm');
    section.append(node('h3','In Moodle erfasst'));
    const metrics = node('dl',null,'bfs-result-grid');
    if (Object.hasOwn(statuses,stat.status)) metrics.append(bar('SCORM-Status',statuses[stat.status]));
    if (stat.raw && Number.isFinite(Number(stat.raw))) {
      const max = stat.max && Number(stat.max)>0 && Number.isFinite(Number(stat.max))
        ? ` / ${numberFormat.format(Number(stat.max))}` : '';
      metrics.append(bar('Gespeicherte Punktzahl',`${numberFormat.format(Number(stat.raw))}${max}`));
    }
    const duration = /^(\d+):([0-5]\d):([0-5]\d)(?:\.\d+)?$/.exec(stat.time);
    if (duration) {
      const [,hours,minutes,seconds] = duration.map(Number);
      if (hours || minutes || seconds) metrics.append(bar('Bisher erfasste Dauer',`${hours} Std. ${minutes} Min. ${seconds} Sek.`));
    }
    if (!metrics.childElementCount) return null;
    section.append(metrics);
    return section;
  }
  function report() {
    if (!isReflection()) return;
    const stat=data();
    if (!stat) return;
    const caseNames=window.BFS_FINAL_LABELS?.caseNames || [];
    const termNames=window.BFS_FINAL_LABELS?.termNames || [];
    const host=office?document.getElementById('page'):document.querySelector('.lesson-content');
    if (!host) return;
    const existing=host.querySelector('#auswertung');
    const result=existing || node('section',null,'bfs-result card');
    result.id='auswertung';
    result.tabIndex=-1;
    const correct=stat.terms.filter(term=>term.answer===term.right).length;
    const corrected=stat.terms.filter(term=>term.answer===term.right && term.first!=null && term.first!==term.right).length;
    const title=stat.complete?'Vielen Dank – du hast die Lernsituation abgeschlossen!':'Dein aktueller Lernstand';
    const status=stat.complete?'Abgeschlossen':'Offen';
    const metrics=node('dl',null,'bfs-result-grid');
    const score = Math.round(stat.score*100)/100;
    metrics.append(bar('Abschlussstatus',status),bar('Punktestand',`${numberFormat.format(score)} / 100 XP`),
      bar('Gewähltes Lernpaket',stat.path?`Lernpaket ${stat.path}`:'Auswahl offen'),
      bar('Pflichtschritte',fraction(stat.work.checked,stat.work.total)),
      bar('Fallfragen richtig',fraction(stat.casesCorrect,stat.casesTotal)),
      bar('Fachbegriffe richtig',fraction(correct,stat.terms.length)));
    const first = Number.isInteger(stat.firstTry) ? `Bei ${fraction(stat.firstTry,stat.casesTotal)} Fallfragen hat die erste geprüfte Antwort gepasst.` : '';
    const strengths = statutoryStrengths(stat, correct, corrected, first);
    const weaknesses = node('section',null,'bfs-result-details');
    weaknesses.append(node('h3',stat.complete?'Das lohnt sich zu wiederholen':'Das ist noch offen'));
    const gaps=stat.terms.flatMap((term,i)=>term.answer!==term.right || (term.first!=null && term.first!==term.right)?[termNames[i]]:[]).filter(Boolean);
    if (gaps.length) weaknesses.append(node('p','Fachbegriffe zum Wiederholen'),list(gaps));
    if (stat.casesCorrect<stat.casesTotal && !stat.complete) weaknesses.append(node('p',`${stat.casesTotal-stat.casesCorrect} Fallfragen stehen noch aus. Blättere zur Handlungssituation zurück und prüfe deine Antworten am Falltext.`));
    if (stat.work.checked<stat.work.total && !stat.complete) weaknesses.append(node('p',`${stat.work.total-stat.work.checked} Pflichtschritte stehen noch aus. Die Phasenübersicht zeigt deinen Fortschritt.`));
    if (stat.pendingTerms) weaknesses.append(node('p','Der Fachbegriffscheck wurde übersprungen. Setze ihn fort und bearbeite alle Pflichtkarten, um das Lernpaket abzuschließen.'));
    else if (!gaps.length && stat.complete) weaknesses.append(node('p','Alle Fachbegriffe sind richtig zugeordnet. Vergleiche bei Bedarf deine Unterlagen noch einmal mit dem Fall.'));
    const revisions=(stat.caseRetries || []).map(index=>caseNames[index]).filter(Boolean);
    if (revisions.length) weaknesses.append(node('p','Fallfragen, die du nach einer Rückmeldung korrigiert hast'),list(revisions));
    const scorm = stat.scorm && moodleStats(stat.scorm);
    result.replaceChildren(node('h2',title),metrics);
    if (scorm) result.append(scorm);
    result.append(strengths,weaknesses);
    if (!stat.complete) {
      const actions=node('div',null,'bfs-result-actions');
      const check=node('a','Zum Fachbegriffscheck','button primary');
      check.href=office?'#fachbegriffscheck':'begriffstraining.html';
      if (correct<stat.terms.length || stat.pendingTerms) actions.append(check);
      const close=node('button','Zurück zu Reflektieren','button');
      close.type='button';close.addEventListener('click',()=>{result.remove();host.querySelector('summary.task-summary')?.focus();});
      actions.prepend(close); result.append(actions);
    }
    if (!existing) host.append(result);
    const back=host.querySelector('.task-accordion[open] .focus-back-actions button');
    if (back) back.click();
    requestAnimationFrame(()=>{result.focus({preventScroll:true});result.scrollIntoView({block:'start'});});
  }
  function list(values) {
    const items=node('ul');for (const value of values) items.append(node('li',value));return items;
  }
  function statutoryStrengths(stat,correct,corrected,first) {
    const section=node('section',null,'bfs-result-details');
    section.append(node('h3','Das hast du schon gut gelöst'));
    const items=[];
    if (first) items.push(first);
    if (correct) items.push(`${fraction(correct,stat.terms.length)} Fachbegriffe sind richtig zugeordnet.`);
    if (corrected) items.push(`${corrected} Fachbegriffe hast du nach einer Rückmeldung korrigiert.`);
    if (stat.work.checked) items.push(`${fraction(stat.work.checked,stat.work.total)} Pflichtschritte sind erledigt.`);
    section.append(items.length?list(items):node('p','Deine Ergebnisse erscheinen hier, sobald du Antworten prüfst oder Aufgaben erledigst.'));
    return section;
  }
  function connect() {
    if (!isReflection()) return;
    const card=document.querySelector('[data-feedback-focus]') || document.querySelector('.form20-office-task');
    const action=document.querySelector('[data-finish],#finish');
    const footer=card?.querySelector('.focus-task-footer');
    if (footer && action && action.parentElement!==footer) {
      const redundant=footer.querySelector('.focus-next');
      if (redundant) redundant.hidden=true;
      action.hidden=false;
      action.classList.add('button','primary','bfs-finish-action');
      footer.append(action);
    }
    const route=document.querySelector('.page-turn [data-form20-end-home]');
    if (route) {route.setAttribute('href','#auswertung');route.textContent='Zur Auswertung →';}
  }
  window.addEventListener('bfs-result',report);
  document.addEventListener('click',event=>{
    if (!isReflection() || !event.target.closest('a[href="#auswertung"], [data-form20-end-home]')) return;
    event.preventDefault();report();
  });
  new MutationObserver(connect).observe(document.querySelector('#page') || document.querySelector('main') || document.body,{childList:true,subtree:true});
  window.addEventListener('hashchange',()=>queueMicrotask(connect));
  connect();
  if (isReflection() && data()?.complete) report();
})();
