/* Adapt the reference school's page furniture to the native BFS/Moodle state. */
(() => {
  'use strict';
  const office = document.body.hasAttribute('data-form20-office');
  const nav = document.querySelector('.main > .navigation');
  if (!nav) return;
  const school = document.querySelector('.shell > .page-footer');
  const officePage = document.querySelector('#page');
  const workbook = document.querySelector('[data-form20-workbook]');
  const names = {index:'Orientierung', handlungssituation:'Handlungssituation', informieren:'Informieren',
    planen:'Planen', entscheiden:'Entscheiden', durchfuehren:'Durchführen', bewerten:'Bewerten', reflektieren:'Reflektieren'};
  const stage = () => office ? (location.hash.slice(1) || 'index') : document.body.dataset.page?.replace(/\.html$/,'');
  const tasks = window.BFS_FORM20_PHASE_TASKS || {};

  function syncProgress() {
    const current = stage();
    const snapshot = window.GB?.snapshot?.();
    const officeState = window.BFS_OFFICE_CHROME_STATE?.();
    const selected = snapshot?.path;
    const requirements = window.GB_REQUIREMENTS || {};
    const allPaths = ['A','B','C'].flatMap(code=>requirements[code] || []);
    for (const link of nav.querySelectorAll('.stations [data-learning-page]')) {
      const phase = link.dataset.learningPage.replace(/\.html$/,'');
      const marker = link.querySelector('.station-check');
      const locked = link.getAttribute('aria-disabled') === 'true' || link.classList.contains('bfs-progress-locked') ||
                     link.classList.contains('bfs-path-locked');
      link.classList.toggle('phase-locked',locked);
      let complete = false;
      if (snapshot) {
        const ids = (tasks[phase]?.tasks || []).filter(id=>!allPaths.includes(id) || requirements[selected]?.includes(id));
        if (phase === 'reflektieren') complete = snapshot.completed;
        else complete = ids.length > 0 && ids.every(id=>snapshot.done.includes(id));
      } else if (officeState) {
        complete = Boolean(officeState[phase]);
      } else continue;
      link.parentElement.classList.toggle('visited',complete);
      if (marker && marker.hidden===complete) marker.hidden=!complete;
    }
    const progress = document.querySelector('[data-form20-orientation-status]');
    if (progress) {
      const read = Boolean(document.querySelector('[data-orientation-complete]')?.checked);
      const status = read ? '1 von 1 Orientierungsschritten erledigt.' : '0 von 1 Orientierungsschritten erledigt.';
      if (progress.textContent !== status) progress.textContent = status;
    }
    for (const a of school?.querySelectorAll('.page-turn a') || []) {
      a.classList.toggle('phase-locked',a.getAttribute('aria-disabled')==='true' ||
                         a.classList.contains('bfs-progress-locked') || a.classList.contains('bfs-path-locked'));
    }
    if (!office) return;
    if (names[current]) {
      document.body.dataset.page = current + '.html';
      if (['informieren','planen','entscheiden','durchfuehren','bewerten','reflektieren'].includes(current)) {
        document.body.dataset.phaseLayout = current;
      } else delete document.body.dataset.phaseLayout;
    }
    const prev = school?.querySelector('#prev'), next = school?.querySelector('#next');
    const home = school?.querySelector('[data-form20-end-home]');
    const previousLabel = current === 'handlungssituation' ? '← Orientierung' :
      current === 'planen' && window.LESSON?.pages?.fachbegriffscheck ? '← Fachbegriffe-Check' : '← Zurück';
    const subsequent = Object.keys(names)[Object.keys(names).indexOf(current)+1];
    const nextLabel = current==='index' ? 'Weiter zur Handlungssituation →' :
      current === 'informieren' && window.LESSON?.pages?.fachbegriffscheck ? 'Weiter zum Fachbegriffe-Check →' :
      subsequent ? 'Weiter zu '+names[subsequent]+' →' : 'Weiter';
    if (prev) {
      prev.hidden = current === 'index';
      if (names[current] && prev.textContent !== previousLabel) prev.textContent=previousLabel;
    }
    if (next) {
      next.hidden = current === 'reflektieren';
      if (names[current] && next.textContent !== nextLabel) next.textContent=nextLabel;
    }
    if (home) home.hidden = current !== 'reflektieren';
  }

  function placeWorkbook() {
    if (!workbook || document.body.classList.contains('task-focus') || document.body.classList.contains('bac-extra-focus')) return;
    const target = office ? officePage : document.querySelector('.lesson-content');
    if (!target || office && !names[stage()]) return;
    const anchor = target.querySelector(':scope > [data-bfs-material-menu],:scope > .phase-materials,:scope > .material-access') ||
      target.querySelector(':scope > .hero,:scope > header.gb-intro,:scope > .card');
    if (anchor && anchor !== workbook && anchor.nextElementSibling !== workbook) anchor.after(workbook);
  }
  function refresh() {
    if (office && stage()==='index') {
      officePage?.querySelector(':scope > section.card')?.classList.add('hero');
      const relevance = [...(officePage?.querySelectorAll(':scope > section.card') || [])]
        .find(node=>node.querySelector(':scope > h2')?.textContent.includes('Warum lernen'));
      relevance?.classList.add('relevance');
    }
    placeWorkbook();
    syncProgress();
  }
  window.BFS_FORM20_CHROME = {refresh};
  // Learner choices and successfully stored answers have already been adjudicated by the native SCORM runtime.
  for (const event of ['bfs-progress','bfs-office-progress','hashchange','pageshow','bfs-bac-focus']) {
    window.addEventListener(event,refresh);
  }
  if (officePage) {
    // When the SPA replaces its page, reattach the very same export node with its existing iPad sharing listener.
    new MutationObserver(refresh).observe(officePage,{childList:true});
    document.querySelector('[data-form20-skip]')?.addEventListener('click',event=>{
      event.preventDefault();
      officePage.tabIndex=-1;
      officePage.focus();
    });
  }
  new MutationObserver(syncProgress).observe(nav,{subtree:true,attributes:true,attributeFilter:['aria-disabled']});
  if (document.readyState==='loading') document.addEventListener('DOMContentLoaded',refresh,{once:true});
  refresh();
})();
