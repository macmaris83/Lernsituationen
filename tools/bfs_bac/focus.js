(() => {
  'use strict';

  const schema = document.currentScript.dataset.bacSchema;
  const phases = new Set(['informieren', 'planen', 'entscheiden', 'durchfuehren', 'bewerten', 'reflektieren']);
  const nativeCards = [...document.querySelectorAll('.assignment-frame[data-task-id]')];
  const timers = new WeakMap();
  const overview = new WeakMap();
  let active = null;
  let audio = null;

  function node(tag, name, text) {
    const element = document.createElement(tag);
    if (name) element.className = name;
    if (text) element.textContent = text;
    return element;
  }

  function button(text, use) {
    const control = node('button', '', text);
    control.type = 'button';
    control.addEventListener('click', use);
    return control;
  }

  function showSaveErrors() {
    const quiet = new Set([
      'Fortschritt wird in Moodle gespeichert.', 'Dein Fortschritt wird in diesem Browser gespeichert.',
      'Moodle-Verbindung aktiv.', 'Lokale Vorschau: Fortschritt wird nur in diesem Browser gespeichert.',
      'Mit Moodle verbunden · Lernweg wird gespeichert.', 'Vorschau ohne Moodle · Speicherung nur in diesem Browser.'
    ]);
    for (const status of document.querySelectorAll('[data-runtime-status], #status')) {
      const draw = () => status.toggleAttribute('data-bac-quiet', !status.textContent.trim() || quiet.has(status.textContent.trim()));
      draw();
      new MutationObserver(draw).observe(status, {childList:true, characterData:true, subtree:true});
    }
  }

  function prepareSound() {
    try {
      const Context = window.AudioContext || window.webkitAudioContext;
      if (!Context) return;
      audio ||= new Context();
      if (audio.state === 'suspended') audio.resume().catch(() => {});
    } catch { /* A visual indication is always shown. */ }
  }

  function ring() {
    if (audio?.state !== 'running') return;
    try {
      for (const delay of [0, .38, .76]) {
        [880, 1320].forEach((frequency, i) => {
          const start = audio.currentTime + delay;
          const tone = audio.createOscillator(), gain = audio.createGain();
          tone.frequency.value = frequency;
          gain.gain.setValueAtTime(.001, start);
          gain.gain.linearRampToValueAtTime(i ? .055 : .11, start + .015);
          gain.gain.exponentialRampToValueAtTime(.001, start + .32);
          tone.connect(gain); gain.connect(audio.destination);
          tone.start(start); tone.stop(start + .34);
        });
      }
    } catch { /* A suspended audio context must not interrupt the task. */ }
  }

  function clock(minutes, id) {
    const total = Math.round(Number(minutes) * 60);
    if (!(total > 0)) return null;
    const key = 'bfs-bac-clock:' + location.pathname + ':' + id;
    const group = node('div', 'bac-timer');
    group.dataset.bacTimer = '';
    const time = node('span'), message = node('span');
    time.setAttribute('role', 'timer');
    time.setAttribute('aria-label', 'Verbleibende Orientierungszeit');
    message.setAttribute('role', 'status');
    const sound = node('input'); sound.type = 'checkbox'; sound.checked = true;
    const label = node('label'); label.append(sound, 'Signalton bei Zeitablauf');
    let remaining = total, handle = null, deadline;
    try {
      const saved = JSON.parse(sessionStorage.getItem(key));
      if (saved?.total === total && Number.isInteger(saved.remaining) && saved.remaining >= 0 && saved.remaining <= total) {
        remaining = saved.remaining; sound.checked = saved.sound !== false;
      }
    } catch { /* Storage is optional. */ }
    function save() {
      try { sessionStorage.setItem(key, JSON.stringify({total, remaining, sound:sound.checked})); } catch {}
    }
    function draw() {
      time.textContent = String(Math.floor(remaining / 60)).padStart(2, '0') + ':' + String(remaining % 60).padStart(2, '0');
      time.style.color = remaining === 0 ? '#9c231e' : remaining > total / 2 ? '#436000' : '#1e3040';
      pause.hidden = !remaining;
      pause.textContent = handle !== null ? 'Pause' : 'Fortsetzen';
      message.textContent = remaining ? 'Die Zeit ist eine Orientierung. Du kannst pausieren und nach Ablauf weiterarbeiten.' : 'Orientierungszeit erreicht. Du kannst weiterarbeiten.';
    }
    function update() {
      if (handle === null) return;
      const next = Math.max(0, Math.ceil((deadline - Date.now()) / 1000));
      if (remaining === next) return;
      remaining = next;
      if (!remaining) {
        clearInterval(handle); handle = null;
        if (sound.checked) ring();
      }
      save(); draw();
    }
    function stop() {
      update(); clearInterval(handle); handle = null; save(); draw();
    }
    function start() {
      if (!remaining || handle !== null) return;
      deadline = Date.now() + remaining * 1000; handle = setInterval(update, 200); draw();
    }
    const pause = button('Pause', () => {
      if (sound.checked) prepareSound();
      if (handle !== null) stop(); else start();
    });
    sound.addEventListener('change', () => { if (sound.checked) prepareSound(); save(); });
    group.append(time, pause, label, message);
    draw();
    return {group, start, stop, prepare:() => { if (sound.checked) prepareSound(); }};
  }

  function nativeSetup() {
    const available = () => nativeCards.filter(card => !card.closest('[hidden]'));
    function update() {
      const cards = available();
      cards.forEach((card, i) => {
        const next = card.querySelector('.focus-next');
        if (next) next.textContent = i + 1 < cards.length ? 'Zur nächsten Aufgabe →' : 'Zur Phasenübersicht →';
      });
    }
    for (const card of nativeCards) {
      const details = card.querySelector(':scope > .task-accordion');
      if (!details) continue;
      const summary = details.querySelector(':scope > summary');
      const title = card.querySelector('.assignment-body .assignment-title')?.textContent.trim();
      summary.append(node('span', 'bac-task-title', title || ('Aufgabe ' + card.dataset.taskNumber)));
      // The form master creates a full visual copy. Its inputs must never be
      // active: the editable original lives in the task panel.
      const clone = card.querySelector(':scope > .task-original-preview');
      if (clone) { clone.hidden = true; clone.inert = true; }
      details.addEventListener('toggle', update);
    }
    window.addEventListener('bfs-progress', update);
    update();
  }

  function notifyFocus() { window.dispatchEvent(new Event('bfs-bac-focus')); }

  function clearExtra(focusSummary = true) {
    if (!active) return;
    const previous = active;
    active = null;
    timers.get(previous)?.stop();
    previous.open = false;
    document.querySelectorAll('[data-bac-suppressed]').forEach(el => el.removeAttribute('data-bac-suppressed'));
    document.body.classList.remove('bac-extra-focus');
    notifyFocus();
    if (focusSummary && previous.isConnected) previous.querySelector('summary').focus();
  }

  function focusExtra(details) {
    if (active === details) return;
    clearExtra(false);
    active = details; details.open = true;
    document.body.classList.add('bac-extra-focus');
    for (const other of document.querySelectorAll('details.bac-task')) {
      if (other !== details) other.setAttribute('data-bac-suppressed', '');
    }
    if (schema === 'office' && phases.has(location.hash.slice(1))) {
      for (const sibling of document.querySelector('#page').children) {
        if (!sibling.contains(details) && !sibling.matches('[data-bfs-material-menu], [data-bac-material-menu]')) {
          sibling.setAttribute('data-bac-suppressed', '');
        }
      }
    }
    const panel = details.querySelector(':scope > [data-bac-panel]');
    timers.get(details)?.start();
    panel.focus({preventScroll:true});
    details.scrollIntoView({block:'start', behavior:'auto'});
    notifyFocus();
  }

  function wrap(original, id, title, minutes) {
    const details = node('details', 'bac-task');
    details.dataset.taskId = id;
    const summary = node('summary', '', title);
    const panel = node('div', 'bac-task-panel'); panel.dataset.bacPanel = ''; panel.tabIndex = -1;
    panel.setAttribute('role', 'region'); panel.setAttribute('aria-label', 'Aufgabenfokus');
    const actions = node('div', 'bac-task-actions');
    actions.append(button('Phasenübersicht', () => clearExtra()));
    const next = button('Zur Phasenübersicht →', () => {
      const list = [...document.querySelectorAll('details.bac-task')].filter(item => !item.closest('[hidden]'));
      const following = list[list.indexOf(details) + 1];
      if (following) focusExtra(following);
      else clearExtra();
    });
    actions.append(next);
    overview.set(details, next);
    original.before(details);
    details.append(summary, panel);
    // The original nodes carry the SCORM and editor listeners.
    panel.append(original, actions);
    const existing = original.querySelector('.bfsdual-zusatzzeit');
    if (existing) {
      // Move the independent mute checkbox out of the native answer fieldset.
      panel.prepend(existing);
      const toggle = existing.querySelector('button');
      timers.set(details, {
        start:() => { if (['Start','Fortsetzen'].includes(toggle.textContent)) toggle.click(); },
        stop:() => { if (toggle.textContent === 'Pause') toggle.click(); }
      });
      existing.dataset.bacTimer = '';
    } else {
      const timer = clock(minutes, id);
      if (timer) { panel.prepend(timer.group); timers.set(details, timer); }
    }
    summary.addEventListener('click', event => {
      event.preventDefault();
      if (active !== details) { timers.get(details)?.prepare?.(); focusExtra(details); }
    });
    details.addEventListener('toggle', () => {
      if (details.open) focusExtra(details);
      else if (active === details) clearExtra(false);
    });
    return details;
  }

  function setupExtras() {
    if (active && !active.isConnected) clearExtra(false);
    const host = schema === 'office' ? document.querySelector('#page') : document.querySelector('.lesson-content');
    if (!host) return;
    const route = schema === 'office' ? location.hash.slice(1) : document.body.dataset.page?.replace(/\.html$/, '');
    if (route === 'handlungssituation') {
      const questions = [...host.querySelectorAll('[data-situation-question], [data-bfs-office-case]')];
      questions.forEach((question, i) => {
        if (question.closest('.bac-task')) return;
        const timer = question.querySelector('.assignment-time[data-task-minutes]');
        wrap(question, question.dataset.situationQuestion || question.dataset.bfsOfficeCase,
          'Fallfrage ' + (i + 1), timer?.dataset.taskMinutes);
      });
    }
    if (schema === 'office' && phases.has(route) && route !== 'reflektieren') {
      const card = host.querySelector(':scope > section.card');
      const title = card?.querySelector(':scope > h1,:scope > h2')?.textContent.trim();
      if (card && title) {
        const minutes = title.match(/(\d+(?:[.,]\d+)?)\s*Min/i)?.[1]?.replace(',', '.');
        wrap(card, 'office-' + route, title, minutes);
      }
    }
    const list = [...host.querySelectorAll('details.bac-task')];
    list.forEach((details,i) => {
      const next = overview.get(details);
      if (next) next.textContent = i === list.length-1 ? 'Zur Phasenübersicht →' : 'Zur nächsten Aufgabe →';
    });
  }

  function setup() {
    showSaveErrors();
    nativeSetup();
    setupExtras();
    if (schema === 'office') {
      const host = document.getElementById('page');
      if (host) new MutationObserver(setupExtras).observe(host, {childList:true});
    }
    document.addEventListener('keydown', event => {
      if (active && event.key === 'Escape' && !document.querySelector('dialog[open]')) {
        event.preventDefault(); clearExtra();
      }
    });
    window.addEventListener('pagehide', () => { if (active) timers.get(active)?.stop(); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded',setup,{once:true});
  else setup();
})();
