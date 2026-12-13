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
    const response = saved;
    const result = response.submitted ? response.value === field.dataset.right ? 'correct' : 'wrong' : '';
    for (const radio of view.inputs) {
      radio.checked = radio.value === response.value;
      radio.disabled = saved.locked || savedRight;
    }
    view.check.disabled = saved.locked || saved.submitted;
    const message = field.querySelector('[data-situation-feedback]');
    const note = result ? (result === 'correct' ? 'Richtig. ' : 'Die Antwort passt noch nicht. ') + (field.dataset.explain || '') : view.hint;
    if (message.textContent !== note) message.textContent = note;
    message.dataset.result = result;
    message.hidden = !note;
    view.row.classList.toggle('quiz-is-complete', result === 'correct');
    view.summary.setAttribute('aria-label', view.summary.textContent + (savedRight ? ' · Richtig gelöst' : ' · Noch nicht gelöst'));
    const group = view.row.parentElement;
    const correct = group.querySelectorAll(':scope > .quiz-is-complete').length;
    const total = group.querySelectorAll(':scope > details').length;
    group.querySelector('.quiz-progress').textContent = `${correct} von ${total} Prüffragen richtig.`;
  }

  function install(field) {
    if (views.has(field)) { update(field); return; }
    const row = field.closest('details.case-check-row');
    const actions = document.createElement('div');
    actions.className = 'quiz-actions';
    const check = document.createElement('button');
    check.type = 'button'; check.textContent = 'Antwort prüfen'; check.setAttribute('data-quiz-submit','');
    actions.append(check);
    field.querySelector('[data-situation-feedback]').before(actions);
    const view = {row, summary:row.querySelector('summary'), check, inputs:[...field.querySelectorAll('input[type=radio]')], hint:''};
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
      saved.stage(input.value);
      update(field);
    },true);
    check.addEventListener('click', () => {
      const input = view.inputs.find(radio => radio.checked);
      if (!input) { view.hint = 'Wähle zuerst eine Antwort aus.'; update(field); view.inputs[0]?.focus(); return; }
      if (record(field).locked) return;
      view.hint = '';
      submitting = true;
      try { input.dispatchEvent(new Event('change', {bubbles:true})); }
      finally { submitting = false; }
      update(field);
    });
    update(field);
  }

  function refresh() {
    const fields = [...document.querySelectorAll(selector)];
    if (!fields.length) return;
    if (!fields[0].closest('.quiz-check')) {
      const group = document.createElement('section');
      group.className = 'quiz-check';
      group.setAttribute('aria-label','Prüffragen zur Handlungssituation');
      const heading = document.createElement('h2');
      heading.textContent = 'Prüffragen zur Handlungssituation';
      const progress = document.createElement('p');
      progress.className = 'quiz-progress';
      progress.setAttribute('aria-live','polite');
      group.append(heading,progress);
      const oldHeading = fields[0].previousElementSibling;
      if (oldHeading?.matches('h2') && /^Kurz prüfen/.test(oldHeading.textContent)) oldHeading.remove();
      fields[0].before(group);
      fields.forEach((field, index) => {
        const row = document.createElement('details');
        row.className = 'case-check-row';
        const summary = document.createElement('summary');
        const legend = field.querySelector('legend').cloneNode(true);
        legend.querySelectorAll('[data-bfs-xp],.task-point-value,.point-badge').forEach(badge => badge.remove());
        summary.textContent = `${index+1}. ${legend.textContent.trim().replace(/^Aufgabe\s+\d+\s*·\s*/, '')}`;
        const panel = document.createElement('div');
        panel.className = 'quiz-panel';
        field.querySelectorAll('label').forEach(answer => answer.classList.add('quiz-answer'));
        field.querySelector('[data-situation-feedback]').classList.add('quiz-feedback');
        panel.append(field);row.append(summary,panel);progress.before(row);
      });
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
