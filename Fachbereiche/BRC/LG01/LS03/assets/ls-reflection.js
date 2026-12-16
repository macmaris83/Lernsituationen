/* Read-only breakdown in the final phase of the 2.0.8 lessons. */
(() => {
  'use strict';
  const P = window.SOZ_PROGRESS, K = window.SOZ_PROGRESS_CORE, M = window.SOZ_PROGRESS_META;
  const root = document.querySelector('.lesson-content');
  if (!P || !K || !M || !root || document.body.dataset.teacher ||
      document.body.dataset.page !== 'reflektieren.html') return;

  const create = (tag, text) => {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    return node;
  };
  const report = create('section');
  report.className = 'card ls-reflection';
  const title = create('h2', 'Ihre Auswertung');
  title.id = 'ls-reflection-title';
  report.setAttribute('aria-labelledby', title.id);
  const metrics = create('dl');
  report.append(title, metrics);
  const resume = create('a', 'Fachbegriffscheck fortsetzen');
  if (M.flashcard?.fileName) {
    resume.href = M.flashcard.fileName;
    report.append(resume);
  }
  root.after(report);

  function render() {
    const state = P.read();
    const grade = K.grading(state, M);
    const correct = M.quiz.filter(q => state.v === M.quizSignature &&
      state.q[q.id]?.[1] && state.q[q.id][0] === q.correct).length;
    const rows = [
      ['Punktestand', grade.points, 100],
      ['Aufgaben erledigt', grade.tasksDone, grade.tasksTotal],
      ['Fallfragen richtig', correct, M.quiz.length],
    ];
    if (M.flashcard && grade.termsTotal) rows.push(['Begriffe richtig', grade.termsCorrect, grade.termsTotal]);
    metrics.replaceChildren();
    for (const [label, value, total] of rows) {
      const row = create('div');
      const text = label === 'Punktestand'
        ? value.toLocaleString('de-DE', {maximumFractionDigits: 2}) + ' / 100 XP'
        : value + ' von ' + total;
      const number = create('dd', text);
      const bar = create('meter');
      bar.max = total;
      bar.value = value;
      bar.setAttribute('aria-label', label);
      bar.setAttribute('aria-valuetext', text);
      number.append(bar);
      row.append(create('dt', label), number);
      metrics.append(row);
    }
    resume.hidden = !M.flashcard || K.flashcardComplete(state, M);
  }
  window.addEventListener('soz-progress', render);
  window.addEventListener('pageshow', render);
  window.addEventListener('focus', render);
  render();
})();
