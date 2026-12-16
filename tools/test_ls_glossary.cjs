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

async function checkDialog(page, item, entries, base) {
  await page.goto(`${base}handlungssituation.html`);
  const launch = page.getByRole('button', { name: 'Glossar öffnen' });
  const dialog = page.getByRole('dialog', { name: 'Glossar' });
  const search = dialog.getByRole('searchbox', { name: 'Fachbegriff suchen' });
  await launch.click();
  assert.equal(await dialog.locator('dt').count(), entries.length, item.id);
  const displayed = await dialog.locator('dt').evaluateAll(nodes => nodes.map(node => ({
    term: node.textContent,
    definition: node.nextElementSibling.firstChild.nodeValue,
    example: node.nextElementSibling.querySelector('.ls-glossary-example p')?.textContent || '',
    aliases: node.nextElementSibling.querySelector('.ls-glossary-aliases')?.textContent || '',
  })));
  const definitions = new Map(entries.map(entry => [entry.term, entry]));
  for (const term of displayed) {
    const { aliases = [], definition, context } = definitions.get(term.term);
    assert.equal(term.aliases, aliases.join(' · '), item.id);
    assert.ok(term.example, item.id + ' · ' + term.term + ': Anwendungsbezug fehlt');
    assert.equal(context ? term.definition : term.definition + ' ' + term.example, definition, item.id);
    if (context) assert.equal(term.example, context, item.id);
  }

  await search.fill(entries[0].term);
  assert.ok((await dialog.locator('dt').allTextContents()).includes(entries[0].term), item.id);
  const aliasEntry = entries.find(entry => entry.aliases?.length);
  if (aliasEntry) {
    await search.fill(aliasEntry.aliases[0]);
    assert.ok((await dialog.locator('dt').allTextContents()).includes(aliasEntry.term), item.id);
  }
  await search.fill(entries[0].definition.slice(0, 40));
  assert.ok((await dialog.locator('dt').allTextContents()).includes(entries[0].term), item.id);
  await dialog.getByRole('button', { name: 'Alle Begriffe' }).click();
  assert.equal(await dialog.locator('dt').count(), entries.length, item.id);
  await search.fill('qqqqgibtesnicht');
  assert.equal(await dialog.locator('dt').count(), 0, item.id);
  assert.equal(await dialog.getByRole('status').isVisible(), true, item.id);
  await page.keyboard.press('Escape');
  assert.equal(await dialog.isVisible(), false, item.id);
  assert.equal(await launch.evaluate(element => element === document.activeElement), true, item.id);

  const inline = page.locator('.ls-glossary-inline:visible').first();
  if (await inline.count()) {
    const term = await inline.getAttribute('data-term');
    await inline.click();
    assert.deepEqual(await dialog.locator('dt').allTextContents(), [term], item.id);
    await dialog.getByRole('button', { name: 'Schließen' }).click();
    assert.equal(await inline.evaluate(element => element === document.activeElement), true, item.id);
  }

  for (const learnerPage of ['index.html', 'm1.html']) {
    await page.goto(`${base}${learnerPage}`);
    assert.equal(await launch.isVisible(), true, `${item.id} · ${learnerPage}`);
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
  await lookup.press('Enter');
  const dialog = page.getByRole('dialog', { name: 'Glossar' });
  assert.deepEqual(await dialog.locator('dt').allTextContents(), [term]);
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
      await checkDialog(page, item, entries, base);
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
