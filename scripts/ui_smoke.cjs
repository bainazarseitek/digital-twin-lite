/* Browser smoke test: walks the jury scenario against a running server and saves screenshots.

   Usage (server already running on http://localhost:8000):
     PW=<folder that contains node_modules/playwright> [EXE=<chromium binary>] [SHOTS=docs/screens] [EXTRA=<dir>] \
       node scripts/ui_smoke.cjs
   Assertions look at numbers and DOM state, not at server wording. EXTRA, if set, receives 1024 px and 390 px
   screenshots of every screen for a visual check. Exit code 1 if any step fails.
   It creates one test company and resets the live stream at the end. */
const path = require('path');
const { chromium } = require((process.env.PW || '.') + '/node_modules/playwright');
const BASE = process.env.BASE || 'http://localhost:8000';
const ROOT = path.resolve(__dirname, '..');
const SHOTS = path.resolve(ROOT, process.env.SHOTS || 'docs/screens');
const EXTRA = process.env.EXTRA ? path.resolve(process.env.EXTRA) : null;
const XLSX = path.join(ROOT, 'dataset', 'QazTwin_Lite_DataPack.xlsx');
const VIEWS = ['plant', 'losses', 'whatif', 'live', 'advisor'];

(async () => {
  const b = await chromium.launch({ ...(process.env.EXE ? { executablePath: process.env.EXE } : {}), args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 1360, height: 900 } });
  await p.addInitScript(() => localStorage.setItem('qt-seen', '1'));  // returning user: skip the landing page
  const errs = [], log = [];
  let failed = 0;
  p.on('pageerror', e => errs.push('pageerror: ' + e.message));
  const shot = async (name, fullPage = true) => { await p.evaluate(() => { document.querySelector('#toast').hidden = true; }); await p.screenshot({ path: path.join(SHOTS, name), fullPage }); };
  const step = async (name, fn) => {
    try { await fn(); log.push('PASS ' + name); } catch (e) { failed++; log.push('FAIL ' + name + ': ' + e.message.split('\n')[0]); }
  };
  const text = sel => p.textContent(sel);
  const must = (cond, msg) => { if (!cond) throw new Error(msg); };
  const go = async tab => { await p.click(`#nav a[data-tab=${tab}]`); await p.waitForSelector(`#view-${tab}.active`); };

  await p.request.post(BASE + '/api/company/select', { data: { id: 'astana-beton-prom' } });  // the walk-through is about the data pack plant
  await p.goto(BASE + '/');
  await p.addStyleTag({ content: '.top{position:static!important}' });  // a sticky header repeats in full-page screenshots
  await step('the 3D floor is the first screen and draws every stage', async () => {
    await p.waitForSelector('#view-floor.active .f3-tag', { timeout: 15000 });
    must(await p.$$eval('.f3-tag', t => t.length) >= 3, 'machine labels missing');
    await p.click('[data-f3=bottleneck]'); await p.waitForSelector('.f3-panel:not([hidden])');
    must(/Busy|Alarm/.test(await text('.f3-panel')), 'machine panel has no figures');
    await shot('00-floor-3d.png', false);
  });
  await go('losses');
  await p.waitForSelector('#total');
  await p.request.post(BASE + '/api/live/reset');
  await step('interface is in English, Losses opens from the menu', async () => {
    must(await p.getAttribute('html', 'lang') === 'en', 'lang is not en');
    must(await p.getAttribute('#nav a[data-tab=losses]', 'aria-current') === 'page', 'Losses not current');
    must(!/[А-Яа-яЁё]/.test(await text('#nav')) && !/[А-Яа-яЁё]/.test(await text('footer span')), 'Cyrillic in the chrome');
  });
  await step('total shows 1 013 791 with a non-breaking separator', async () => must(/1 013 791 ₸/.test(await text('#total')), 'total not shown'));
  await step('four more figures, each opens its calculation', async () => {
    must(await p.locator('#kpis .fig').count() === 4, 'expected 4 figures');
    await p.click('#kpis .fig >> nth=0'); await p.waitForSelector('dialog[open] .calc .formula'); await shot('receipt.png', false); await p.click('dialog form button');
  });
  await step('three ranked losses, each with formula, inputs and source', async () => {
    must(await p.locator('.loss').count() === 3, 'expected 3 losses');
    const t = await text('#view-losses'); must(/730\s750/.test(t) && /203\s465/.test(t) && /79\s576/.test(t), 'amounts missing');
    await p.click('.loss >> nth=0 >> summary'); must(await p.locator('.loss >> nth=0 >> .calc tr').count() > 1, 'no inputs table');
  });
  await step('check against the reference sheet is green', async () => {
    must(await p.getAttribute('#refCheck', 'data-ok') === '1', 'reference check not ok'); await p.waitForTimeout(1500); await shot('losses.png');
  });
  await step('the line strip is drawn on Losses', async () => {
    const painted = await p.evaluate(() => { const c = document.querySelector('#line'); const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; for (let i = 3; i < d.length; i += 4) if (d[i]) return true; return false; });
    must(painted, 'canvas is empty'); must(/1\s013\s791/.test(await text('#lineState')), 'line state has no total');
  });
  await step('loss applies to What-if: +203 465', async () => {
    await p.click('[data-act=applyLoss] >> nth=1'); await p.waitForSelector('#view-whatif.active'); await p.waitForTimeout(500);
    must(/\+203\s465/.test(await text('#wiDelta')), 'delta not shown');
  });
  await step('slider changes profit', async () => {
    await p.fill('[data-wi=material_price_pct]', '10'); await p.waitForTimeout(500); must((await text('#wiDelta')).includes('−'), 'profit did not fall');
  });
  await step('best plan found', async () => { await p.click('[data-act=optimize]'); await p.waitForSelector('.plan.best'); must(await p.locator('.plan').count() === 3, 'expected top three'); });
  await step('second press verdict', async () => {
    await p.click('[data-act=capex]'); await p.waitForSelector('#capexOut [data-verdict=no]'); await shot('whatif.png');
  });
  await step('simulated stream raises an alarm in tenge per hour', async () => {
    await go('live'); await p.click('[data-act=simulate]'); await p.waitForSelector('.alarm', { timeout: 9000 });
    await p.waitForTimeout(2500); must(/\d ₸/.test(await text('#alarmCost')), 'no cost per hour');
    must(await p.locator('.alarm .calc .formula').count() === 1, 'no formula'); must(await p.locator('.metrics tr.over').count() >= 1, 'no reading over limit');
    await shot('alarm.png');
  });
  await step('device message is mapped and saved as a profile', async () => {
    await p.click('[data-act=mapDevice]'); await p.waitForSelector('#mapOut table'); await p.fill('#profileName', 'Shop gateway');
    await p.click('[data-act=saveProfile]'); await p.waitForTimeout(500);
    must((await text('#profilesOut')).includes('Shop gateway'), 'profile not listed');
  });
  await step('advisor answers and shows the number check', async () => {
    await go('advisor'); await p.waitForSelector('#morning'); await p.click('[data-act=quick] >> nth=0'); await p.waitForSelector('#answer');
    must(/\d+ of \d+/.test(await text('#guardLine')), 'no number check'); await p.click('.chat-side summary'); await p.click('[data-act=guardCheck]'); await p.waitForSelector('#guardOut li');
    must(await p.locator('#guardOut .st.bad').count() >= 1, 'made-up number not flagged'); await shot('advisor.png');
  });
  await step('chain builder: add a stage, save, remove it', async () => {
    await go('plant'); const before = await p.locator('.chain tr').count();
    await p.click('[data-act=addNode]'); await p.click('[data-act=saveNodes]'); await p.waitForTimeout(600);
    must(await p.locator('.chain tr').count() === before + 1, 'stage not added'); await shot('chain.png');
    await p.click(`[data-act=del] >> nth=${before - 1}`); await p.click('[data-act=saveNodes]'); await p.waitForTimeout(500);
    must(await p.locator('.chain tr').count() === before, 'stage not removed');
  });
  for (const w of [1024, 390]) {
    await step(`no horizontal overflow at ${w} px on every screen`, async () => {
      await p.setViewportSize({ width: w, height: 900 });
      for (const v of VIEWS) {
        await go(v); await p.waitForTimeout(250);
        const over = await p.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
        if (EXTRA) await p.screenshot({ path: path.join(EXTRA, `${v}-${w}.png`), fullPage: true });
        must(over <= 1, `${v} overflows by ${over}px`);
      }
    });
  }
  await p.setViewportSize({ width: 1360, height: 900 });
  await step('new company starts empty, then upload the data pack', async () => {
    await p.click('#newCompanyBtn'); await p.fill('#ncName', 'Test plant'); await p.click('[data-act=createCompany]'); await p.waitForSelector('#view-plant.active'); await p.waitForTimeout(400);
    await go('losses'); must(await p.locator('#noData [data-act=demo]').count() === 1, 'no empty state');
    if (EXTRA) await p.screenshot({ path: path.join(EXTRA, 'empty-1360.png'), fullPage: true });
    await go('plant');
    await p.setInputFiles('#fileInput', XLSX); await p.waitForSelector('#importResult'); await go('losses'); must(/1\s013\s791/.test(await text('#total')), 'losses not computed');
  });
  await step('wrong file gives an error message', async () => {
    await go('plant'); await p.setInputFiles('#fileInput', { name: 'notes.md', mimeType: 'text/plain', buffer: Buffer.from('hi') });
    await p.waitForSelector('#toast.err:not([hidden])'); must((await text('#toast')).trim().length > 5, 'no message');
  });
  await p.selectOption('#companySelect', 'astana-beton-prom');
  await p.request.post(BASE + '/api/live/reset');
  console.log(log.join('\n'));
  console.log(errs.length ? errs.join('\n') : 'no page errors');
  await b.close();
  process.exit(failed || errs.length ? 1 : 0);
})();
