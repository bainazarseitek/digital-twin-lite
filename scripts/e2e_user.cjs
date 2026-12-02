/* End-to-end as a new user: register a plant, upload files, a photo and a video, then use every screen.
   Usage (server running): PW=<playwright dir> EXE=<chromium> BASE=http://localhost:8000 node scripts/e2e_user.cjs
   MEDIA=<dir with shop.jpg and line.mp4> (optional; make them with ffmpeg testsrc). */
const path = require('path');
const { chromium } = require((process.env.PW || '.') + '/node_modules/playwright');
const BASE = process.env.BASE || 'http://localhost:8000';
const DATA = path.join(__dirname, '..', 'dataset');
const MEDIA = process.env.MEDIA || '/tmp/e2e';
const SHOTS = process.env.SHOTS || '/tmp/e2e';

(async () => {
  const b = await chromium.launch({ ...(process.env.EXE ? { executablePath: process.env.EXE } : {}),
    args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  await p.addInitScript(() => localStorage.setItem('qt-seen', '1'));  // returning user: skip the landing page
  const errs = [], log = [];
  p.on('pageerror', e => errs.push('pageerror: ' + e.message));
  p.on('console', m => { if (m.type() === 'error' && !/status of 400/.test(m.text())) errs.push('console: ' + m.text()); });  // 400s are the deliberate bad-input steps
  p.on('response', r => { if (r.status() >= 500) errs.push(`HTTP ${r.status()} ${r.url()}`); });
  let failed = 0;
  const step = async (name, fn) => {
    try { await fn(); log.push('PASS ' + name); }
    catch (e) { failed++; log.push('FAIL ' + name + ': ' + e.message.split('\n')[0]); await p.screenshot({ path: `${SHOTS}/fail-${failed}.png` }).catch(() => {}); }
  };
  const must = (c, m) => { if (!c) throw new Error(m); };
  const go = async t => { await p.click(`#nav a[data-tab=${t}]`); await p.waitForSelector(`#view-${t}.active`); };
  const name = 'E2E Plant ' + Date.now() % 100000;

  await p.goto(BASE + '/'); await p.waitForSelector('#companySelect option', { state: 'attached' });

  await step('register a new company (bakery)', async () => {
    await p.click('#newCompanyBtn'); await p.fill('#ncName', name);
    await p.selectOption('#ncInd', 'bakery'); await p.click('[data-act=createCompany]');
    await p.waitForFunction(n => [...document.querySelectorAll('#companySelect option')].some(o => o.selected && o.textContent === n), name);
  });
  await step('empty company shows its industry chain on the 3D floor', async () => {
    await go('floor'); await p.waitForSelector('.f3-tag', { timeout: 15000 });
    const tags = await p.$$eval('.f3-tag b', t => t.map(x => x.textContent));
    must(tags.some(t => /oven|Dough/i.test(t)), 'bakery chain not drawn: ' + tags.join(', '));
  });
  await step('upload the data pack Excel and both passports', async () => {
    await go('plant');
    await p.setInputFiles('#fileInput', [path.join(DATA, 'QazTwin_Lite_DataPack.xlsx'),
      ...require('fs').readdirSync(DATA).filter(f => f.endsWith('.pdf')).map(f => path.join(DATA, f))]);
    await p.waitForSelector('#importResult', { timeout: 30000 });
    must(/passports/.test(await p.textContent('#importResult')), 'no import summary');
  });
  await step('losses match the reference after upload', async () => {
    await go('losses'); await p.waitForSelector('#total');
    must((await p.textContent('#total')).replace(/\s/g, '') === '1013791₸', 'total is ' + await p.textContent('#total'));
  });
  await step('floor shows the uploaded plant, the bottleneck and a machine panel', async () => {
    await go('floor'); await p.waitForTimeout(1500);
    await p.click('[data-f3=bottleneck]'); await p.waitForSelector('.f3-panel:not([hidden])');
    const t = await p.textContent('.f3-panel');
    must(/Vibropress/.test(t) && /Maintenance forecast/.test(t) && /line balance/i.test(t), 'panel incomplete');
    await p.screenshot({ path: `${SHOTS}/e2e-floor.png` });
  });
  await step('speed slider changes the line rate', async () => {
    await p.locator('[data-speed]').first().fill('130'); await p.waitForTimeout(700);
    must(/156/.test(await p.textContent('.f3-line')), 'line rate did not change');
  });
  await step('trend card opens a history', async () => {
    await p.click('[data-f3=trend][data-id=defect_rate]'); await p.waitForSelector('.f3-hist tr');
  });
  await step('maintenance plan lists tasks', async () => {
    await p.click('[data-f3=plan]'); must((await p.$$('.f3-panel .f3-tasks tr')).length >= 3, 'no tasks');
  });
  await step('typed change: add a packaging line, apply', async () => {
    const before = (await p.$$('.f3-tag')).length;
    await p.fill('#f3Cmd', 'add a cutter after the press'); await p.click('.f3-cmd button[type=submit]');
    await p.waitForSelector('[data-cmd=apply]'); await p.click('[data-cmd=apply]'); await p.waitForTimeout(2000);
    must((await p.$$('.f3-tag')).length === before + 1, 'stage not added');
  });
  await step('typed scenario: work 3 shifts is priced', async () => {
    await p.fill('#f3Cmd', 'work 3 shifts'); await p.click('.f3-cmd button[type=submit]');
    await p.waitForSelector('.f3-cmd-out td.num'); must(/₸/.test(await p.textContent('.f3-cmd-out')), 'no price');
    await p.click('[data-cmd=cancel]');
  });
  await step('upload a photo of the shop on Live', async () => {
    await go('live'); await p.setInputFiles('#photoInput', path.join(MEDIA, 'shop.jpg'));
    await p.waitForSelector('#photo img', { timeout: 90000 });
  });
  await step('upload a video of the line (first frame becomes the picture)', async () => {
    await p.setInputFiles('#photoInput', path.join(MEDIA, 'line.mp4'));
    await p.waitForSelector('#photo img', { timeout: 90000 }); await p.waitForTimeout(500);
    await p.screenshot({ path: `${SHOTS}/e2e-live-photo.png` });
  });
  await step('simulate the sensor stream: alarm on Live and on the floor', async () => {
    await p.click('[data-act=simulate]').catch(async () => { await p.request.post(BASE + '/api/live/simulate'); });
    await p.waitForSelector('.alarm', { timeout: 20000 });
    await go('floor'); await p.waitForSelector('.f3-tag.f3-alarm', { timeout: 15000 });
  });
  await step('messy Excel in a second new company is recovered', async () => {
    await p.click('#newCompanyBtn'); await p.fill('#ncName', name + ' messy'); await p.click('[data-act=createCompany]');
    await p.waitForTimeout(800); await go('plant');
    await p.setInputFiles('#fileInput', path.join(DATA, 'messy_examples', 'messy_log.xlsx'));
    await p.waitForSelector('#importResult', { timeout: 30000 });
  });
  await step('a wrong file gives a readable error, not a crash', async () => {
    await p.setInputFiles('#fileInput', { name: 'notes.txt', mimeType: 'text/plain', buffer: Buffer.from('hello') });
    await p.waitForSelector('#toast:not([hidden])', { timeout: 10000 });
  });
  await step('connector rejects a non-https link with a message', async () => {
    await p.fill('#srcUrl', 'http://example.com/a.xlsx'); await p.click('[data-act=srcAdd]');
    await p.waitForFunction(() => /https/.test(document.querySelector('#toast').textContent), null, { timeout: 10000 });
  });
  await step('advisor conversation with a follow-up', async () => {
    await p.selectOption('#companySelect', 'astana-beton-prom'); await p.waitForTimeout(1500);
    await go('advisor'); await p.click('text=Which machine needs service first?'); await p.waitForSelector('#answer');
    await p.click('.chips [data-act=quick] >> nth=0'); await p.waitForFunction(() => document.querySelectorAll('.bub.me').length === 2);
    await p.waitForSelector('#answer');
  });
  await step('every demo plant opens on the floor without errors', async () => {
    await go('floor');
    const ids = await p.$$eval('#companySelect option', o => o.map(x => x.value).filter(v => v.startsWith('demo-')));
    for (const id of ids) { await p.selectOption('#companySelect', id); await p.waitForTimeout(1200); must((await p.$$('.f3-tag')).length >= 3, id + ': no machines'); }
  });

  console.log(log.join('\n'));
  console.log(errs.length ? 'ERRORS:\n' + [...new Set(errs)].join('\n') : 'no page errors');
  await b.close();
  process.exit(failed || errs.length ? 1 : 0);
})();
