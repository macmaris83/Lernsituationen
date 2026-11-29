window.BAC_CASE_TOPICS = ["Lieferzusage an HOLZER", "Abweichende Belegdaten", "Auftrag von Fahrrad Glocke", "Beschaffung und Vertrieb"];
(() => {
  'use strict';
  const selector = 'fieldset[data-situation-question],fieldset[data-bfs-office-case]';
  const views = new WeakMap();

  function record(field) {
    const office = field.dataset.bfsOfficeCase;
    if (office) {
      const api = window.BAC_OFFICE_CASE;
      const value = String(api?.read(office) || '');
      return {locked: !!api?.locked(), submitted: /^\d+$/.test(value),
        value: value.replace(/^draft:/, ''), stage: number => api?.stage(office, number)};
    }
    const api = window.GB;
    const value = String(api?.snapshot().responses[field.dataset.situationQuestion] || '').split(':');
    return {locked: !!api?.readOnly, submitted: value[0] === 'mc',
      value: value[2] ?? '', stage: number => api?.stageSituation(field.dataset.situationQuestion, Number(number))};
  }

  function update(field) {
    const view = views.get(field);
    if (!view) return;
    const saved = record(field);
    const savedRight = saved.submitted && saved.value === field.dataset.right;
    const response = !saved.locked && view.practice ? view.practice : saved;
    const result = response.submitted ? response.value === field.dataset.right ? 'correct' : 'wrong' : '';
    for (const radio of view.inputs) {
      radio.checked = radio.value === response.value;
      radio.disabled = saved.locked || (savedRight && !view.practice);
    }
    view.check.disabled = saved.locked || (savedRight && !view.practice);
    view.retry.disabled = saved.locked;
    const message = field.querySelector('[data-situation-feedback]');
    const note = result ? (result === 'correct' ? 'Richtig. ' : 'Die Antwort passt noch nicht. ') + (field.dataset.explain || '') : view.hint;
    if (message.textContent !== note) message.textContent = note;
    message.dataset.result = result;
    const details = field.closest('details.bac-task');
    const summary = details?.querySelector(':scope > summary');
    if (!summary) return;
    if (!view.status) {
      const topic = window.BAC_CASE_TOPICS?.[view.index];
      if (topic && summary.firstChild?.nodeType === Node.TEXT_NODE) summary.firstChild.nodeValue = (view.index + 1) + '. ' + topic;
      view.status = document.createElement('span');
      view.status.setAttribute('data-bac-case-status','');
      summary.append(view.status);
    }
    const marker = result === 'correct' ? '✓ Richtig gelöst' : result === 'wrong' ? '↻ Erneut prüfen' : '';
    if (view.status.textContent !== marker) view.status.textContent = marker;
    view.status.dataset.result = result;
  }

  function install(field, index) {
    if (views.has(field)) { update(field); return; }
    const actions = document.createElement('div');
    actions.className = 'bac-case-actions';
    const check = document.createElement('button');
    check.type = 'button'; check.textContent = 'Antwort prüfen'; check.setAttribute('data-quiz-submit','');
    const retry = document.createElement('button');
    retry.type = 'button'; retry.textContent = 'Noch einmal'; retry.setAttribute('data-quiz-reset','');
    actions.append(check, retry);
    field.querySelector('[data-situation-feedback]').before(actions);
    const view = {index, check, retry, inputs:[...field.querySelectorAll('input[type=radio]')], hint:'', practice:null};
    views.set(field,view);
    // Native change handlers remain the sole writers of submitted answers and points.
    let submitting = false;
    field.addEventListener('change', event => {
      const input = event.target;
      if (submitting || !view.inputs.includes(input)) return;
      event.stopImmediatePropagation();
      const saved = record(field);
      if (saved.locked) return;
      view.hint = '';
      if (view.practice) view.practice = {submitted:false,value:input.value};
      else saved.stage(input.value);
      update(field);
    },true);
    check.addEventListener('click', () => {
      const input = view.inputs.find(radio => radio.checked);
      if (!input) { view.hint = 'Wähle zuerst eine Antwort aus.'; update(field); view.inputs[0]?.focus(); return; }
      if (record(field).locked) return;
      view.hint = '';
      if (view.practice) view.practice = {submitted:true,value:input.value};
      else {
        submitting = true;
        try { input.dispatchEvent(new Event('change', {bubbles:true})); }
        finally { submitting = false; }
      }
      update(field);
    });
    retry.addEventListener('click', () => {
      const saved = record(field);
      if (saved.locked) return;
      view.hint = '';
      if (saved.submitted && saved.value === field.dataset.right) view.practice = {submitted:false,value:''};
      else saved.stage(-1);
      update(field);
      view.inputs[0]?.focus();
    });
    update(field);
  }

  function refresh() {
    const fields = [...document.querySelectorAll(selector)];
    if (!fields.length) return;
    const first = fields[0].closest('details.bac-task') || fields[0];
    const group = first.parentElement;
    if (![...group.querySelectorAll(':scope > h2')].some(h => /Kurz prüfen\s*·\s*Handlungssituation/i.test(h.textContent))) {
      const heading = document.createElement('h2');
      heading.textContent = 'Kurz prüfen · Handlungssituation'; first.before(heading);
    }
    fields.forEach(install);
  }
  function init() {
    refresh();
    const host = document.querySelector('#page') || document.querySelector('.lesson-content');
    if (host) new MutationObserver(changes => {
      if (changes.some(change => [...change.addedNodes].some(node => node.nodeType === 1 &&
        (node.matches(selector+',details.bac-task') || node.querySelector(selector))))) refresh();
    }).observe(host,{childList:true,subtree:true});
    for (const event of ['bfs-progress','bfs-office-progress']) window.addEventListener(event, () => queueMicrotask(refresh));
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded',init,{once:true});
  else init();
})();
