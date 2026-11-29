/* Run with Playwright and a Chromium browser; no network or Moodle needed. */
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const root = path.resolve(__dirname, '..');
const packages = JSON.parse(fs.readFileSync(path.join(root, 'master-katalog.json'))).packages.filter(p => p.formVersion);
const types = {'.html':'text/html; charset=utf-8','.js':'application/javascript; charset=utf-8','.css':'text/css; charset=utf-8'};
const server = http.createServer((req,res)=>{
  const file=path.resolve(root,'.'+decodeURIComponent(req.url.split('?')[0]));
  if (!file.startsWith(root+path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) return res.writeHead(404).end();
  res.setHeader('Content-Type',types[path.extname(file)] || 'application/octet-stream');
  fs.createReadStream(file).pipe(res);
});
(async () => {
  await new Promise(resolve => server.listen(0,'127.0.0.1',resolve));
  let browser;
  try {
    browser = await chromium.launch({headless:true,args:['--no-sandbox'],executablePath:process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE || undefined});
    for (const pack of packages) {
      const page = await browser.newPage({viewport:{width:390,height:844}});
      const errors=[];
      page.on('pageerror', e => { if (e.stack.includes('ls-glossary')) errors.push(e.message); });
      await page.route('**/*',route => route.request().url().startsWith('http://127.0.0.1:') ? route.continue() : route.abort());
      await page.goto('http://127.0.0.1:'+server.address().port+'/'+pack.master+'/handlungssituation.html');
      const launch = page.getByRole('button',{name:'Glossar öffnen'});
      await launch.click();
      const dialog = page.getByRole('dialog',{name:'Glossar'});
      const search = dialog.getByRole('searchbox',{name:'Fachbegriff suchen'});
      assert.ok(await dialog.locator('dt').count() >= 5,pack.id);
      const terms=await dialog.locator('dt').allTextContents();
      await search.fill(terms[0]);
      assert.ok((await dialog.locator('dt').allTextContents()).includes(terms[0]),pack.id);
      await search.fill('qqqqgibtesnicht');
      assert.equal(await dialog.locator('dt').count(),0,pack.id);
      await page.keyboard.press('Escape');
      assert.equal(await dialog.isVisible(),false,pack.id);
      assert.equal(await launch.evaluate(e => e===document.activeElement),true,pack.id);
      const inline = page.locator('.ls-glossary-inline:visible').first();
      if (await inline.count()) {
        const named = await inline.getAttribute('data-term');
        await inline.click();
        assert.deepEqual(await dialog.locator('dt').allTextContents(),[named],pack.id);
        await dialog.getByRole('button',{name:'Schließen'}).click();
        assert.equal(await inline.evaluate(e=>e===document.activeElement),true,pack.id);
      }
      if (pack.id === 'BRC-LG01-LS01') {
        await page.waitForFunction(() => window.SOZ_READY === true);
        await page.evaluate(() => {
          const K=SOZ_PROGRESS_CORE, M=SOZ_PROGRESS_META, p=K.initial(M,1);
          p.o=true;
          for (const id of Object.keys(M.tasks)) K.setTask(p,M,id,true);
          for (const q of M.quiz) { p.q[q.id]=[q.correct,true]; p.qf||={}; p.qf[q.id]=true; }
          if (M.orientationVideo) p.ov={signature:M.orientationVideo.signature,duration:100,ranges:[[0,100]],answers:Object.fromEntries(M.orientationVideo.questions.map(q=>[q.id,q.correct])),attempts:{},ended:true,complete:true};
          if (!SOZ_PROGRESS.write(p)) throw Error('Testfortschritt nicht gespeichert');
        });
        await page.goto('http://127.0.0.1:'+server.address().port+'/'+pack.master+'/informieren.html');
        await page.waitForFunction(() => window.SOZ_READY === true);
        const card=page.locator('[data-mode-panel="1"] .assignment-frame').filter({hasText:'hinsichtlich der Betriebsart'}).first();
        await card.locator('.task-original-preview').click();
        const focus=card.locator('.task-focus-panel');
        const lookup=focus.getByRole('button',{name:'Betriebsart im Glossar nachschlagen'});
        await lookup.click();
        assert.deepEqual(await dialog.locator('dt').allTextContents(),['Betriebsart']);
        await page.keyboard.press('Escape');
        assert.equal(await dialog.isVisible(),false);
        assert.equal(await focus.isVisible(),true);
        assert.equal(await lookup.evaluate(e=>e===document.activeElement),true);
      }
      assert.deepEqual(errors,[],pack.id);
      await page.close();
      console.log(pack.id+' · Glossar, Suche, Schließen und Fokusrückgabe geprüft');
    }
  } finally {
    if (browser) await browser.close();
    server.close();
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
