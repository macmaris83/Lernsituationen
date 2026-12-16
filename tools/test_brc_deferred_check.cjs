/* Exercise the actual LG05 player, including the shared SCORM preview and persisted drafts. */
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const root = path.resolve(__dirname, '..', 'Fachbereiche/BRC/LG05');
const server = http.createServer((request, response) => {
  const file = path.resolve(root, '.' + decodeURIComponent(request.url.split('?')[0]));
  if (!file.startsWith(root + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
    response.writeHead(404).end();
    return;
  }
  response.setHeader('content-type', ({
    '.html': 'text/html;charset=utf-8', '.js': 'text/javascript;charset=utf-8',
    '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png'
  })[path.extname(file)] || 'application/octet-stream');
  fs.createReadStream(file).pipe(response);
});

async function test(browser, lesson) {
  const page = await browser.newPage({reducedMotion:'reduce'});
  page.setDefaultTimeout(12000);
  const errors = [];
  page.on('pageerror', err => {console.error(err.message); errors.push(err.message);});
  const base = 'http://127.0.0.1:' + server.address().port + '/' + lesson + '/';
  await page.route('**/*', route => route.request().url().startsWith(base) ? route.continue() : route.abort());
  // Simulate the SCORM 1.2 API, retaining suspend_data across player reloads.
  await page.addInitScript(() => {
    if (window !== window.top) return;
    window.API = {
      LMSInitialize: () => 'true', LMSGetLastError: () => '0',
      LMSGetValue: key => sessionStorage.getItem(key) || '',
      LMSSetValue(key, value) {sessionStorage.setItem(key, value); return 'true';},
      LMSCommit: () => 'true', LMSFinish: () => 'true'
    };
  });
  await page.goto(base + 'scorm.html');
  const app = page.frameLocator('[data-scorm-frame]');
  const check = () => app.locator('[data-action="skip-check"]');
  const plan = () => app.locator('body[data-page="planen.html"] .lesson-content');
  const resume = () => page.locator('#reno-fc-package-reminder').click();
  await app.locator('body[data-page="index.html"]').waitFor();
  // Seed the prerequisites, leaving the last Informieren task open.
  await page.evaluate(() => {
    const m = SOZ_PROGRESS_META, s = SOZ_SCORM.read();
    s.o = true;
    for (const q of m.quiz) s.q[q.id] = [q.correct, true];
    const tasks = Object.entries(m.tasks).filter(([,t]) => t.phase === 'informieren');
    for (const [id,t] of tasks.slice(0,-1)) s.t[id] = t.signature;
    if (!SOZ_SCORM.update(s)) throw Error('Cannot save prerequisites');
    document.querySelector('[data-scorm-frame]').src = m.flashcard.fileName;
  });
  await app.locator('[data-phase-gate]').waitFor();
  assert.equal(await page.evaluate(() => SOZ_PROGRESS_CORE.blockedBy(SOZ_SCORM.read(), SOZ_PROGRESS_META, 'planen.html')), 'informieren');
  const score = await page.evaluate(() => {
    const m = SOZ_PROGRESS_META, s = SOZ_SCORM.read();
    for (const [id,t] of Object.entries(m.tasks)) if (t.phase === 'informieren') s.t[id] = t.signature;
    if (!SOZ_SCORM.update(s)) throw Error('Cannot complete Informieren');
    return SOZ_PROGRESS_CORE.grading(s,m).points;
  });
  await app.locator('[data-action="start"]').click();
  await app.locator('.b-option').first().click();
  await app.locator('.b-confidence-option').last().click();
  const term = await app.locator('.b-term').innerText();
  const selected = await app.locator('[name="b-answer"]:checked').inputValue();
  const frame = page.frames().find(frame => frame.url() === base + 'wissenscheck.html');
  await frame.evaluate(() => {
    window.realSave = RENO_FLASHCARD_PACKAGE.save;
    RENO_FLASHCARD_PACKAGE.save = () => false;
  });
  await check().click();
  await app.locator('[data-pause-error]').waitFor();
  assert.equal(await page.evaluate(() => SOZ_PROGRESS_CORE.blockedBy(SOZ_SCORM.read(), SOZ_PROGRESS_META,'planen.html')), 'wissenscheck');
  await frame.evaluate(() => {RENO_FLASHCARD_PACKAGE.save = window.realSave;});
  await check().click();
  await plan().waitFor();
  await page.reload();
  await plan().waitFor();
  assert.deepEqual(await page.evaluate(() => {
    const m = SOZ_PROGRESS_META, k = SOZ_PROGRESS_CORE, s = SOZ_SCORM.read();
    const points = k.grading(s,m).points;
    for (const [id,t] of Object.entries(m.tasks)) s.t[id] = t.signature;
    return [points,s.fc.data.state.deferred,k.flashcardComplete(s,m),k.allComplete(s,m)];
  }), [score,true,false,false]);
  await resume();
  assert.equal(await app.locator('.b-term').innerText(), term);
  assert.equal(await app.locator('[name="b-answer"]:checked').inputValue(), selected);
  assert.equal(await app.locator('[name="b-certainty"]:checked').inputValue(), 'unsure');
  assert.equal(await app.locator('[data-phase="4"]').isDisabled(), true);
  await app.locator('[data-action="check"]').click();
  const feedback = await app.locator('.b-feedback-title').innerText();
  await app.locator('[data-action="pause"]').click();
  await plan().waitFor();
  await resume();
  assert.equal(await app.locator('.b-feedback-title').innerText(), feedback);
  assert.equal(await app.locator('.b-term').innerText(), term);
  await app.locator('[data-action="next"]').click();
  assert.notEqual(await app.locator('.b-term').innerText(), term);
  assert.deepEqual(errors, []);
  await page.close();
  console.log('PASS', lesson, 'gates, failed save, deferred draft, XP, resume, return, feedback');
}

(async () => {
  await new Promise(resolve => server.listen(0,'127.0.0.1',resolve));
  const browser = await chromium.launch({headless:true, args:['--no-sandbox']});
  try {
    for (const lesson of fs.readdirSync(root).filter(name=>/^LS\d+$/.test(name))) await test(browser, lesson);
  } finally {await browser.close();}
})().catch(err => {console.error(err); process.exitCode = 1;}).finally(() => server.close());
