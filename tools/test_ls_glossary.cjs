/* Run with Playwright and Chromium. Optionally pass the repository root. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const vm = require('node:vm');
const { chromium } = require('playwright');

const root = path.resolve(process.argv[2] || path.join(__dirname, '..'));
const catalog = JSON.parse(fs.readFileSync(path.join(root, 'master-katalog.json'), 'utf8'));
const packages = catalog.packages.filter(item => /^BRC-LG0[15]-LS\d+$/.test(item.id));
const segmenter = new Intl.Segmenter('de', { granularity: 'sentence' });
const assets = ['assets/ls-glossary-data.js', 'assets/ls-glossary.js', 'assets/ls-glossary.css'];
const mimeTypes = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.pdf': 'application/pdf',
};

function readData(folder, file, name) {
  const context = { window: {} };
  vm.runInNewContext(fs.readFileSync(path.join(folder, file), 'utf8'), context, { filename: file });
  return JSON.parse(JSON.stringify(context.window[name]));
}

function checkData(item) {
  const folder = path.join(root, item.master);
  const entries = readData(folder, assets[0], 'LS_GLOSSARY');
  assert.ok(Array.isArray(entries) && entries.length > 0, `${item.id}: Glossar ist leer`);
  const terms = new Map();
  for (const entry of entries) {
    const key = entry.term.trim().toLocaleLowerCase('de');
    const label = `${item.id} · ${entry.term}`;
    assert.ok(key && !terms.has(key), `${label}: Begriff fehlt oder ist doppelt`);
    const sentences = Array.from(segmenter.segment(entry.definition), part => part.segment.trim());
    const completeSentences = sentences.filter(sentence => /\p{L}.*[.!?]$/u.test(sentence));
    assert.ok(completeSentences.length >= 3, `${label}: weniger als drei vollständige Erläuterungssätze`);
    terms.set(key, entry);
  }
  if (item.id.startsWith('BRC-LG05-')) {
    const config = readData(folder, 'assets/fachbegriffscheck-config.js', 'RENO_FLASHCARD_CONFIG');
    for (const original of config.terms) {
      const entry = terms.get(original.term.trim().toLocaleLowerCase('de'));
      assert.ok(entry, `${item.id}: Fachbegriffscheck-Begriff fehlt im Glossar: ${original.term}`);
      if (original.context?.trim()) {
        assert.ok(entry.context?.trim(), `${item.id}: Fallkontext fehlt bei ${original.term}`);
      }
    }
  }
  const manifest = fs.readFileSync(path.join(folder, 'imsmanifest.xml'), 'utf8');
  for (const asset of assets) assert.ok(manifest.includes(`href="${asset}"`), `${item.id}: ${asset} fehlt im Manifest`);
  return entries;
}

async function checkPreview(page, item, entries, base) {
  for (const name of ['handlungssituation.html','index.html','m1.html']) {
    await page.goto(base + name);
    assert.equal(await page.locator('.ls-glossary-launch,.ls-glossary-modal,#ls-glossary-search').count(), 0, item.id);
    const word = page.locator('.ls-glossary-inline:visible').first();
    if (!await word.count() && name !== 'index.html') continue;
    await word.scrollIntoViewIfNeeded();
    await page.waitForTimeout(250);
    await word.click();
    const fly = page.locator('.ls-term-preview');
    const term = await word.getAttribute('data-term');
    assert.ok(entries.some(entry => entry.term === term));
    assert.deepEqual(await page.locator('.ls-term-preview > strong').allTextContents(), [term]);
    const box = fly.locator('.ls-glossary-example');
    assert.equal(await box.locator('strong').innerText(), 'Beispiel');
    assert.equal(await box.locator('img').count(), 1);
    assert.ok(await box.evaluate(node => getComputedStyle(node).backgroundColor === 'rgb(243, 248, 231)' &&
      parseFloat(getComputedStyle(node).marginLeft) > 0));
    await page.keyboard.press('Escape');
    assert.equal(await fly.isVisible(), false);
  }
}

async function checkTaskFocus(page, base) {
  await page.goto(`${base}handlungssituation.html`);
  await page.waitForFunction(() => window.SOZ_READY === true);
  await page.evaluate(() => {
    const core = SOZ_PROGRESS_CORE;
    const meta = SOZ_PROGRESS_META;
    const state = core.initial(meta, 1);
    state.o = true;
    for (const id of Object.keys(meta.tasks)) core.setTask(state, meta, id, true);
    for (const quiz of meta.quiz) {
      state.q[quiz.id] = [quiz.correct, true];
      state.qf ||= {};
      state.qf[quiz.id] = true;
    }
    if (!SOZ_PROGRESS.write(state)) throw Error('Testfortschritt konnte nicht gespeichert werden');
  });
  await page.goto(`${base}informieren.html`);
  await page.waitForFunction(() => window.SOZ_READY === true);
  const card = page.locator('[data-mode-panel="1"] .assignment-frame').filter({
    has: page.locator('.task-focus-panel .assignment-body .ls-glossary-inline')
  }).first();
  const preview = card.locator('.task-original-preview');
  assert.equal(await preview.locator('.ls-glossary-inline').count(), 0);
  assert.equal(await preview.textContent(), await card.locator('.task-focus-panel .assignment-body').textContent());
  await card.locator('.task-original-preview').click();
  const focus = card.locator('.task-focus-panel');
  const lookup = focus.locator('.assignment-body .ls-glossary-inline').first();
  const term = await lookup.getAttribute('data-term');
  assert.ok(term && (await lookup.textContent()).trim(), 'Das ganze Wort muss anklickbar sein');
  const before = await page.evaluate(() => JSON.stringify(SOZ_PROGRESS.read()));
  await lookup.scrollIntoViewIfNeeded();
  await page.waitForTimeout(500);
  await lookup.press('Enter');
  const dialog = page.locator('.ls-term-preview');
  assert.deepEqual(await page.locator('.ls-term-preview > strong').allTextContents(), [term]);
  await page.keyboard.press('Escape');
  assert.equal(await dialog.isVisible(), false);
  assert.equal(await focus.isVisible(), true);
  assert.equal(await lookup.evaluate(element => element === document.activeElement), true);
  assert.equal(await page.evaluate(() => JSON.stringify(SOZ_PROGRESS.read())), before);
}

const server = http.createServer((request, response) => {
  const pathname = new URL(request.url, 'http://localhost').pathname;
  const file = path.resolve(root, `.${decodeURIComponent(pathname)}`);
  if (!file.startsWith(`${root}${path.sep}`) || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
    response.writeHead(404).end();
    return;
  }
  response.setHeader('content-type', mimeTypes[path.extname(file)] || 'application/octet-stream');
  fs.createReadStream(file).pipe(response);
});

async function main() {
  assert.ok(packages.some(item => item.id.startsWith('BRC-LG01-')) && packages.some(item => item.id.startsWith('BRC-LG05-')));
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const origin = `http://127.0.0.1:${server.address().port}/`;
  let browser;
  try {
    browser = await chromium.launch({
      headless: true,
      args: ['--no-sandbox'],
      executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE || undefined,
    });
    for (const item of packages) {
      const entries = checkData(item);
      const base = `${origin}${item.master}/`;
      const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
      const errors = [];
      page.on('pageerror', error => {
        if ((error.stack || '').includes('ls-glossary')) errors.push(error.message);
      });
      await page.route('**/*', route => route.request().url().startsWith(origin) ? route.continue() : route.abort());
      await checkPreview(page, item, entries, base);
      await checkTaskFocus(page, base);
      assert.deepEqual(errors, [], item.id);
      await page.close();
      console.log(`${item.id} · ${entries.length} Glossareinträge und Browserbedienung geprüft`);
    }
  } finally {
    if (browser) await browser.close();
    await new Promise(resolve => server.close(resolve));
  }
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
