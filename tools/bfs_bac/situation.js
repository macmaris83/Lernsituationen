// Büro-Lernsituation: Die vier Leseantworten nutzen denselben Speicher wie der Arbeitsplan.
function bindOfficeCaseQuestions() {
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
