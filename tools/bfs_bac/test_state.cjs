'use strict';

// Exercise the source package's real SCORM session, state migration, phase controls and XP calculation.
// The LMS double implements SCORM 1.2 commit boundaries. No state fixture pre-fills a learner's answers.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const phases = ['index', 'handlungssituation', 'informieren', 'begriffstraining', 'planen',
  'entscheiden', 'durchfuehren', 'bewerten', 'reflektieren'];

function lms() {
  const committed = {};
  let staged = {};
  return {
    committed,
    rejectCommit: false,
    LMSInitialize() { staged = {...committed}; return 'true'; },
    LMSGetLastError() { return '0'; },
    LMSGetValue(key) { return staged[key] ?? ''; },
    LMSSetValue(key, value) { staged[key] = String(value); return 'true'; },
    LMSCommit() {
      if (this.rejectCommit) return 'false';
      Object.assign(committed, staged);
      return 'true';
    },
    LMSFinish() { return 'true'; }
  };
}

function attr(tag, name) {
  return new RegExp('\\b' + name + '="([^"]*)"').exec(tag)?.[1];
}

function control(dataset, value = '') {
  const node = new EventTarget();
  Object.assign(node, {dataset, value, checked: false, disabled: false, hidden: false,
    style: {setProperty() {}, removeProperty() {}}, setAttribute() {}, hasAttribute: name => name === 'data-gb-hidden' && 'gbHidden' in dataset});
  return node;
}

function sourcePackage(folder) {
  const source = name => fs.readFileSync(path.join(folder, name), 'utf8');
  const scripts = {};
  for (const name of ['requirements.js', 'bfs-xp-config.js', 'bfs-resume.js', 'runtime.js', 'bfs-checks-xp.js']) {
    scripts[name] = new vm.Script(source('assets/' + name), {filename: path.join(folder, 'assets', name)});
  }
  return {sources: Object.fromEntries([...phases, 'scorm'].map(p => [p, source(p + '.html')])), scripts};
}

function open(pkg, api, route, parent) {
  const source = pkg.sources[route];
  const inputs = source.match(/<input\b[^>]*>/g) || [];
  const checks = inputs.filter(t => attr(t, 'data-done')).map(t => control({done: attr(t, 'data-done')}));
  const choices = inputs.filter(t => attr(t, 'name') === 'lernweg').map(t => control({}, attr(t, 'value')));
  const panels = Array.from(source.matchAll(/<(?:article|section)\b[^>]*data-path="([ABC])"[^>]*>/g), m => control({path: m[1]}));
  const shell = /<iframe\b[^>]*data-scorm-frame/.test(source) ? control({}) : null;
  const finish = /<button\b[^>]*data-finish\b/.test(source) ? control({}) : null;
  const selectors = {
    '[data-scorm-frame]': shell ? [shell] : [],
    'input[type="checkbox"][data-done]': checks,
    '[name="lernweg"]': choices,
    '[data-path]': panels,
    '[data-finish]': finish ? [finish] : []
  };
  const window = new EventTarget();
  const document = new EventTarget();
  const location = new URL('https://moodle.invalid/sco/' + route + '.html');
  let redirect = '';
  location.replace = url => { redirect = String(url); };
  Object.assign(document, {body: {dataset: {}}, currentScript: {src: new URL('assets/runtime.js', location).href},
    querySelector: selector => selectors[selector]?.[0] || null,
    querySelectorAll: selector => selectors[selector] || [], getElementById: () => null});
  Object.assign(window, {parent: parent ?? window, API: parent ? undefined : api});
  const context = vm.createContext({window, document, location, URL, Event, setTimeout, clearTimeout, URLSearchParams});
  const run = name => pkg.scripts[name].runInContext(context);
  for (const name of ['requirements.js','bfs-xp-config.js','bfs-resume.js','runtime.js']) run(name);
  const grade = () => {
    let result;
    window.SOZ_POINTS_UI = {render: value => { result = value; }};
    run('bfs-checks-xp.js');
    return result;
  };
  return {window, source, choices, checks, finish, panels, shell, redirect, grade,
    close: () => window.dispatchEvent(new Event('pagehide'))};
}

function change(node) {
  assert.ok(node && !node.disabled, 'The package must expose the enabled control');
  node.checked = true;
  node.dispatchEvent(new Event('change'));
}

function exercise(pkg, code) {
  const api = lms();
  let shell = open(pkg, api, 'scorm');
  assert.ok(shell.shell.src.endsWith('/index.html'));
  const initial = open(pkg, api, 'reflektieren', shell.window);
  if (initial.redirect) {
    assert.ok(!initial.window.GB, 'The LF06 phase gate redirects before exposing the final action');
  } else {
    assert.ok(!initial.finish.disabled, 'The learner can open an incomplete results screen');
    initial.finish.dispatchEvent(new Event('click'));
    assert.notEqual(api.committed['cmi.core.lesson_status'], 'completed');
  }
  initial.close();

  for (const route of phases) {
    const page = open(pkg, api, route, shell.window);
    assert.equal(page.redirect, '', code + ' must reach ' + route);
    const gb = page.window.GB;
    const requirements = page.window.GB_REQUIREMENTS;
    if (route === 'handlungssituation') {
      const questions = Array.from(page.source.matchAll(/<fieldset\b[^>]*data-situation-question="[^"]+"[^>]*>/g), m => m[0]);
      assert.equal(questions.length, requirements.responses.length);
      for (const question of questions) {
        const id = attr(question, 'data-situation-question');
        const correct = Number(attr(question, 'data-right'));
        assert.ok(Number.isInteger(correct));
        assert.equal(gb.answerSituation(id, correct, correct), true);
      }
    }
    if (route === 'begriffstraining') {
      assert.equal(gb.saveCheck(page.window.BFS_XP.terms.map(term => term.answer)), true);
      assert.equal(gb.setTermSkip(true), true);
    }
    if (route === 'entscheiden') {
      assert.deepEqual(page.choices.map(node => node.value).sort(), ['A','B','C']);
      const chooser = page.checks.find(node => node.dataset.done === requirements.choice);
      assert.ok(chooser?.disabled, 'An explicit package choice is required');
      change(page.choices.find(node => node.value === code));
      assert.equal(gb.getPath(), code);
      assert.ok(gb.snapshot().done.includes(requirements.choice), 'Choosing the BFS-dual package completes the selection task');
    }
    const required = new Set([...requirements.common, ...requirements[code]]);
    for (const box of page.checks) {
      if (required.has(box.dataset.done) && !gb.snapshot().done.includes(box.dataset.done)) change(box);
    }
    if (route === 'durchfuehren') {
      assert.ok(page.panels.length >= 3, route + ' must expose the three authored work paths');
      assert.ok(page.panels.every(panel => panel.hidden === (panel.dataset.path !== code)));
    }
    if (route === 'bewerten') {
      assert.match(page.source, /<article\b[^>]*class="bfs-peer-card"[^>]*>[\s\S]*?data-edit-moodle="peer"/,
        'The assessment phase must link to the Moodle peer activity');
      assert.doesNotMatch(page.source, /\bdata-bac-review(?:-path)?\s*=/,
        'The additional self-review block must stay removed');
    }
    if (route === 'reflektieren') {
      assert.equal(page.checks.length, 0, 'Separate Moodle feedback cannot require a SCORM checkbox');
      const completed = gb.snapshot().done;
      assert.ok([...required].every(id => completed.includes(id)), 'Every native requirement has a learner entry point');
      for (const other of 'ABC') if (other !== code) {
        assert.ok(requirements[other].filter(id => !required.has(id)).every(id => !completed.includes(id)));
      }
      assert.ok(!page.finish.disabled);
      assert.equal(page.grade().points, 100, 'All correct first attempts earn 100 XP');
      page.finish.dispatchEvent(new Event('click'));
      assert.notEqual(api.committed['cmi.core.lesson_status'], 'completed', 'A skipped checkpoint cannot complete the SCO');
      assert.equal(gb.setTermSkip(false), true);
      api.rejectCommit = true;
      page.finish.dispatchEvent(new Event('click'));
      assert.ok(!gb.snapshot().completed);
      assert.notEqual(api.committed['cmi.core.lesson_status'], 'completed');
      api.rejectCommit = false;
      page.finish.dispatchEvent(new Event('click'));
      assert.equal(api.committed['cmi.core.lesson_status'], 'completed');
      assert.equal(JSON.parse(api.committed['cmi.suspend_data']).completed, true);
      assert.ok(page.finish.disabled);
    }
    page.close();
    if (route === 'entscheiden') {
      shell.close();
      shell = open(pkg, api, 'scorm');
      assert.ok(shell.shell.src.endsWith('/entscheiden.html'), 'Reopen at the committed bookmark');
      const restored = shell.window.GlobalBikeSCORMSession.read();
      assert.equal(restored.path, code);
      assert.ok(restored.done.includes(requirements.choice));
    }
  }

  shell.close();
  shell = open(pkg, api, 'scorm');
  assert.ok(shell.shell.src.endsWith('/reflektieren.html'));
  const reopened = open(pkg, api, 'reflektieren', shell.window);
  assert.ok(reopened.window.GB.readOnly && reopened.finish.disabled);
  assert.equal(reopened.window.GB.getPath(), code);
  assert.equal(reopened.grade().points, 100, 'Completed attempts retain their grade');
  reopened.close();
  shell.close();
}

function test(folder) {
  const pkg = sourcePackage(folder);
  for (const path of 'ABC') exercise(pkg, path);
}

module.exports = test;
if (require.main === module) test(path.resolve(process.argv[2]));
