'use strict';
/* QazTwin Lite UI. No build step, no external scripts. Every number comes from the server (engine.py);
   this file only formats and draws. All text that originates in uploaded files or the server goes through esc(). */

const $ = (s, r = document) => r.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const NB = ' ';
const nf = (x, d = 0) => (x == null || !isFinite(x)) ? '—'
  : Number(x).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }).replace(/,/g, NB).replace(/^-/, '−');
const tg = x => x == null ? '—' : nf(Math.round(x)) + NB + '₸';
const pct = (x, d = 1) => x == null ? '—' : nf(x * 100, d) + '%';
const val = v => typeof v === 'number' ? nf(v, Number.isInteger(v) ? 0 : 2) : v;
const lim = v => nf(v, v % 1 ? 1 : 0);
// keep numbers and their units on one line inside server text
const nb = s => esc(s).replace(/(\d) (?=\d{3}(\D|$))/g, '$1' + NB).replace(/ (₸|%|°C|мм\/с|mm\/s|м²|m²|kWh|кВт|ч\b|h\b)/g, NB + '$1');
const signedTg = x => (x > 0.5 ? '+' : x < -0.5 ? '−' : '') + nf(Math.abs(Math.round(x))) + NB + '₸';

const S = { companies: null, state: null, live: null, tab: 'losses', wi: {}, wiRes: null, draft: null, draftDirty: false,
  opt: null, capex: null, advice: null, morning: null, map: null, lastAlarm: null, guardRes: null, importRes: null,
  guardText: 'Monthly losses are 1 013 791 ₸, of which defects are 730 750 ₸. Moving one cycle to the night tariff saves 350 000 ₸ per month.' };

// the 3D floor (floor3d.js, an ES module) reads state through this object; it never computes figures
window.QT = { S, esc, fmt: { tg, pct, lim, nf, signedTg }, setTab: t => setTab(t), api: (p, o) => api(p, o), reload: () => load(), toast: (m, e) => toast(m, e) };
const TABS = ['welcome', 'floor', 'plant', 'losses', 'whatif', 'live', 'advisor'];
const TWIN_ON = { losses: true, whatif: true, live: true };
const SHEET_KINDS = { params: 'Plant parameters', concrete_log: 'Shift log', metal_log: 'Metal shop log',
  mill_log: 'Flour mill log', reference: 'Reference losses', unknown: 'Not recognised' };
const STATUS = { ok: 'On target', warn: 'Watch', bad: 'Problem' };
const LIMIT_OF = { temperature_c: ['max_temp_c', '>'], vibration_mm_s: ['max_vib_mm_s', '>'], throughput_per_hour: ['min_throughput', '<'] };

async function api(path, opts = {}) {
  const o = { method: opts.method || 'GET', headers: {} };
  if (opts.body instanceof FormData) o.body = opts.body;
  else if (opts.body !== undefined) { o.headers['Content-Type'] = 'application/json'; o.body = JSON.stringify(opts.body); }
  const r = await fetch(path, o);
  let data = null;
  try { data = await r.json(); } catch (e) { /* empty body */ }
  if (!r.ok) {
    const d = data && data.detail;
    throw new Error(typeof d === 'string' ? d : d ? JSON.stringify(d) : `Server error (${r.status})`);
  }
  return data;
}

let toastTimer = null;
function toast(msg, err = false) {
  const t = $('#toast');
  t.textContent = msg; t.className = err ? 'err' : ''; t.hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { t.hidden = true; }, err ? 6000 : 3200);
}
const guard = fn => async (...a) => { try { await fn(...a); } catch (e) { toast(e.message, true); } };

function dialog(html) { $('#dlgBody').innerHTML = html; const d = $('#dlg'); if (!d.open) d.showModal(); }

/* The calculation behind a figure: formula, inputs with their source cells, and where the figure comes from. */
function calc(formula, inputs, source) {
  return `<div class="calc"><dl><dt>Formula</dt><dd class="formula">${esc(formula || '—')}</dd></dl>
    ${inputs && inputs.length ? `<div class="scroll"><table><tr><th>Input</th><th class="r">Value</th><th>Source</th></tr>${inputs.map(r =>
      `<tr><td>${esc(r.name)}</td><td class="r num">${esc(val(r.value))}</td><td class="brk">${esc(r.source)}</td></tr>`).join('')}</table></div>` : ''}
    ${source ? `<dl><dt>Source</dt><dd>${esc(source)}</dd></dl>` : ''}</div>`;
}

function receipt(title, value, formula, rows, source) {
  dialog(`<p class="muted small">How this was calculated</p><h2 id="dlgTitle">${esc(title)}</h2><p class="answer-fig num">${esc(value)}</p>${calc(formula, rows, source)}`);
}

const origOf = id => { const n = S.state && S.state.twin.nodes.find(x => x.id === id); return n && n.name_original; };
const stage = (name, orig) => orig && orig !== name ? `<span title="${esc(orig)}">${esc(name)}</span>` : esc(name);

/* ---------------------------------------------------------------- loading */

async function load(keepDraft = false) {
  const [companies, state] = await Promise.all([api('/api/company'), api('/api/state')]);
  S.companies = companies; S.state = state;
  if (!keepDraft || !S.draftDirty) { S.draft = JSON.parse(JSON.stringify(state.twin.nodes)); S.draftDirty = false; }
  initWhatIf();
  renderAll();
  await refreshWhatIf();
}

function renderAll() {
  if (window.QT.floor) window.QT.floor.update();
  renderHeader(); renderPlant(); renderLosses(); renderWhatIf(); renderLiveView(); renderAdvisor(); syncLine();
}

function renderHeader() {
  const sel = $('#companySelect');
  const isDemo = c => c.id === 'astana-beton-prom' || c.id.startsWith('demo-');
  const opt = c => `<option value="${esc(c.id)}"${c.id === S.companies.active ? ' selected' : ''}>${esc(c.name)}${isDemo(c) ? ' · ' + esc(c.industry_name || '') : ''}</option>`;
  const demos = S.companies.companies.filter(isDemo), mine = S.companies.companies.filter(c => !isDemo(c));
  sel.innerHTML = `<optgroup label="Example plants — explore freely">${demos.map(opt).join('')}</optgroup>` +
    (mine.length ? `<optgroup label="Your companies">${mine.map(opt).join('')}</optgroup>` : '');
  sel.title = 'Switch between the example plants and your own companies';
  $('#aiMode').textContent = 'Advisor: ' + S.state.ai.label;
}

function fmtKpi(k) {
  if (k.fmt === 'tg') return tg(k.value);
  if (k.fmt === 'pct') return pct(k.value);
  if (k.fmt === 'num2') return nf(k.value, 2);
  if (k.fmt === 'num1') return nf(k.value, 1);
  return nf(k.value);
}

function emptyState(a) {
  return `<section><h1>No data yet</h1><p>${esc(a.message)}</p>
    <div class="row"><a class="btn" href="#plant">Upload files</a><button class="btn primary" data-act="demo">Load demo data</button></div></section>`;
}

// rate units follow the language of the plant's own data
const rateUnits = () => /[а-яё]/i.test((S.state && S.state.twin.product.unit) || '') ? ['м²/ч', 'м³/ч', 'т/ч', 'шт/ч'] : ['m²/h', 'm³/h', 't/h', 'pcs/h'];

/* ---------------------------------------------------------------- Plant: company, files, chain, parameters */

function srcHtml() {
  const list = S.sources || [];
  if (!list.length) return '';
  const label = { google_sheets: 'Google Sheets', file_link: 'File link' }, every = { manual: 'by hand', '15min': 'every 15 min', hourly: 'every hour', daily: 'every day' };
  return `<table class="src-tab">${list.map(x => `<tr><td><span class="st ${x.status === 'ok' ? 'ok' : x.status === 'error' ? 'bad' : 'off'}">${esc(label[x.kind] || x.kind)}</span><br>
    <small class="brk">${esc(x.url)}</small><br><small>${esc(x.message || '')}</small></td>
    <td class="small">Sync ${esc(every[x.every] || x.every)}<br>${x.last_sync ? 'Last: ' + esc(x.last_sync.replace('T', ' ')) : 'Never'}</td>
    <td><button class="btn" data-act="srcSync" data-id="${esc(x.id)}">Sync now</button> <button class="btn" data-act="srcDel" data-id="${esc(x.id)}">Remove</button></td></tr>`).join('')}</table>`;
}
const loadSources = guard(async () => { S.sources = (await api('/api/connectors')).connectors; const el = $('#srcList'); if (el) el.innerHTML = srcHtml(); });

function renderWelcome() {
  const el = $('#view-welcome'); if (!S.companies) return;
  const demos = S.companies.companies.filter(c => c.id === 'astana-beton-prom' || c.id.startsWith('demo-'));
  el.innerHTML = `<div class="wel">
    <div class="wel-hero"><p class="wel-k">Digital twin for small and mid-size plants</p>
      <h1>See your plant. Find the money it loses. Fix it.</h1>
      <p class="wel-sub">QazTwin Lite turns the files a plant already has (Excel shift logs, PDF machine passports, a phone photo) into a live 3D model in about a minute. Every tenge comes with its formula and source cell.</p>
      <div class="row"><button class="btn primary big" data-act="welExplore" data-id="${esc((demos[0] || {}).id || '')}">Explore an example plant</button>
        <button class="btn big" data-act="welCreate">Create your company</button></div></div>
    <div class="wel-steps">
      <div><b>1. Upload or connect</b><p>Excel, CSV, PDF passports, a Google Sheet. Messy files are understood, not rejected.</p></div>
      <div><b>2. See the shop floor</b><p>Bottleneck, losses in tenge, maintenance due, trends and forecasts, in 3D.</p></div>
      <div><b>3. Decide</b><p>Price a change before you make it: shifts, a new machine, speed, prices. Ask the assistant.</p></div>
      <div><b>4. Go live (Pro)</b><p>Sensors stream in; an alarm says what it costs per hour and quotes the passport.</p></div></div>
    <h2>Example plants: open any of them</h2>
    <div class="wel-demos">${demos.map(c => `<button class="wel-card" data-act="welExplore" data-id="${esc(c.id)}"><b>${esc(c.name)}</b><span>${esc(c.industry_name || '')}</span><span class="small muted">${nf(c.stages)} stages · ${nf(c.log_rows)} shifts</span><span class="wel-go">Open the floor →</span></button>`).join('')}</div>
    <div class="wel-why"><b>Built from the plant floor.</b> Designed by a former plant engineer at Mercedes-Benz (US) who integrated AI automation at Efes Kazakhstan: trust in the numbers, messy data and plant IT decide whether a twin is used, so every figure here has a source and the AI never computes money.</div>
    <p class="small muted">All example companies are fictional. Nothing leaves your computer; Claude is optional.</p></div>`;
}

function renderPlant() {
  const c = S.state.company, tw = S.state.twin, kinds = S.state.node_kinds, r = S.importRes;
  const sheets = (c.sheets || []).length ? `<div class="scroll"><table><tr><th>Sheet</th><th>Recognised as</th></tr>${c.sheets.map(s =>
    `<tr><td class="brk">${esc(s.sheet)}<br><small>${esc(s.file)}</small></td><td>${s.kind === 'unknown' ? '<span class="st warn">Not recognised</span>' : esc(SHEET_KINDS[s.kind] || s.kind)}</td></tr>`).join('')}</table></div>` : '';
  const passports = (c.passports || []).map(p => `<details><summary>${esc(p.model || p.file)}</summary>
      <p class="small muted">${esc(p.title || '')}${p.method ? ' · ' + esc(p.method) : ''} · ${p.applied_to ? 'applied to ' + esc((tw.nodes.find(n => n.id === p.applied_to) || {}).name || 'a stage') : '<span class="st warn">no matching stage</span>'}</p>
      <div class="scroll"><table><tr><th>Parameter</th><th class="r">Value</th><th>Line in the passport</th><th>Check</th></tr>${Object.values(p.fields || {}).map(f =>
        `<tr><td>${esc(f.label)}</td><td class="r num">${val(f.value)}${NB}${esc(f.unit)}</td><td><blockquote>${esc(f.quote)}</blockquote></td>
         <td>${f.verified === true ? '<span class="st ok">Found in PDF</span>' : f.verified === false ? '<span class="st bad">Not found</span>' : ''}</td></tr>`).join('')}</table></div>
      ${(p.rules || []).length ? `<p class="small muted">Operating rules</p>${p.rules.map(x => `<blockquote>${esc(x)}</blockquote>`).join('')}` : ''}</details>`).join('');
  const rows = S.draft.map((n, i) => `<tr>
      <td class="num muted">${i + 1}</td>
      <td><input type="text" data-i="${i}" data-f="name" value="${esc(n.name)}" aria-label="Stage ${i + 1} name"${n.name_original ? ` title="${esc(n.name_original)}"` : ''}></td>
      <td><select data-i="${i}" data-f="kind" aria-label="Stage ${i + 1} type">${Object.entries(kinds).map(([k, v]) => `<option value="${esc(k)}"${k === n.kind ? ' selected' : ''}>${esc(v)}</option>`).join('')}</select></td>
      <td><input type="number" min="0" step="any" data-i="${i}" data-f="power_kw" value="${n.power_kw ?? ''}" aria-label="Stage ${i + 1} power, kW"></td>
      <td><input type="number" min="0" step="any" data-i="${i}" data-f="throughput" value="${n.throughput ?? ''}" aria-label="Stage ${i + 1} rate"></td>
      <td><select data-i="${i}" data-f="unit" aria-label="Stage ${i + 1} rate unit">${[...new Set(['', ...rateUnits(), n.unit || ''])].map(u => `<option${u === (n.unit || '') ? ' selected' : ''}>${esc(u)}</option>`).join('')}</select></td>
      <td><span class="seg" role="group" aria-label="Stage ${i + 1} data source"><button type="button" data-act="mode" data-i="${i}" data-m="manual" aria-pressed="${n.mode !== 'live'}">Manual</button><button type="button" data-act="mode" data-i="${i}" data-m="live" aria-pressed="${n.mode === 'live'}">Live</button></span></td>
      <td class="ops"><button class="btn" type="button" data-act="up" data-i="${i}"${i === 0 ? ' disabled' : ''} aria-label="Move stage ${i + 1} up">Up</button> <button class="btn" type="button" data-act="down" data-i="${i}"${i === S.draft.length - 1 ? ' disabled' : ''} aria-label="Move stage ${i + 1} down">Down</button> <button class="btn" type="button" data-act="del" data-i="${i}" aria-label="Remove stage ${i + 1}">Remove</button></td></tr>`).join('');
  const u = tw.product.unit;
  const P = [['tariff_day', 'Day tariff, ₸/kWh', tw.tariff.day], ['tariff_night', 'Night tariff, ₸/kWh', tw.tariff.night],
    ['price', `Sale price, ₸/${u}`, tw.product.price], ['material', `Materials, ₸/${u}`, tw.costs.material],
    ['payroll_month', 'Payroll per month, ₸', tw.costs.payroll_month], ['defect_norm', 'Defect norm, %', tw.quality.defect_norm == null ? null : +(tw.quality.defect_norm * 100).toFixed(3)],
    ['working_days', 'Working days per month', tw.schedule.working_days], ['nominal_output_day', `Output per day, ${u}`, tw.product.nominal_output_day]];
  $('#view-plant').innerHTML = `
    <section><div class="head"><h1 id="h-plant">${esc(tw.company || c.name)}</h1><span class="muted">${esc(c.industry_name)}</span></div>
      <p class="muted">${c.has_data ? `${nf(c.log_rows)} shifts in the log · ${c.passports.length} equipment passports · ${S.state.twin.nodes.length} stages` : c.log_rows ? `${nf(c.log_rows)} shifts in the log · no parameters sheet yet` : 'No files yet.'}</p></section>
    <div class="cols even">
      <section><h2>Files</h2>
        <div class="drop" id="drop" tabindex="0" role="button" aria-label="Upload files: Excel, CSV or PDF">Drop Excel, CSV or PDF passports here, or <span class="link">choose files</span>
          <input type="file" id="fileInput" multiple accept=".xlsx,.xlsm,.csv,.txt,.pdf" hidden></div>
        <div class="row"><button class="btn" data-act="demo">Load demo data</button>
          ${r ? `<span class="small" id="importResult">Imported: ${r.sheets.filter(s => s.kind !== 'unknown').length} of ${r.sheets.length} sheets recognised, ${r.passports.length} passports, ${r.warnings.length} warnings</span>` : ''}</div>
        ${(c.warnings || []).map(w => `<p class="note warn">${esc(w)}</p>`).join('')}
        ${sheets}
        <div class="connect"><h3>Connect a source</h3>
          <p class="small muted">Pull the plant’s files from where they already live, on a schedule. Read-only; every pull is checked like an upload.</p>
          <div class="src-types">
            <span class="src-type on">Google Sheets</span><span class="src-type on">Link to Excel / CSV</span>
            <span class="src-type soon" title="Planned">1C</span><span class="src-type soon" title="Planned">PostgreSQL / ClickHouse</span><span class="src-type soon" title="Planned">OPC UA / MQTT</span></div>
          <div class="row"><label class="sr" for="srcUrl">Link</label><input type="text" id="srcUrl" placeholder="https://docs.google.com/spreadsheets/d/… (shared: anyone with the link can view)" style="flex:1;min-width:14rem">
            <label class="sr" for="srcEvery">Sync</label><select id="srcEvery"><option value="manual">Sync by hand</option><option value="15min">Every 15 min</option><option value="hourly" selected>Every hour</option><option value="daily">Every day</option></select>
            <button class="btn primary" data-act="srcAdd">Connect</button></div>
          <div id="srcList">${srcHtml()}</div></div></section>
      <section><h2>Parameters</h2>
        <div class="params">${P.map(([k, l, v]) => `<label class="field">${esc(l)}<input type="number" min="0" step="any" data-param="${k}" value="${v ?? ''}"></label>`).join('')}</div>
        <div class="row"><button class="btn primary" data-act="saveParams">Save parameters</button></div></section>
    </div>
    ${recoveryHtml(c.recovery)}
    <section><div class="head"><h2>Production chain</h2>${S.draftDirty ? '<span class="st warn">Unsaved changes</span>' : ''}</div>
      <div class="scroll"><table class="chain"><tr><th></th><th>Stage</th><th>Type</th><th>kW</th><th>Rate</th><th>Unit</th><th>Data</th><th></th></tr>${rows}</table></div>
      <div class="row"><button class="btn" data-act="addNode">Add stage</button>
        <button class="btn primary" data-act="saveNodes"${S.draftDirty ? '' : ' disabled'}>Save chain</button></div></section>
    ${passports ? `<section><h2>Equipment passports</h2>${passports}</section>` : ''}`;
  const drop = $('#drop'), input = $('#fileInput');
  drop.onclick = () => input.click();
  drop.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); input.click(); } };
  input.onchange = () => upload(input.files);
  drop.ondragover = e => { e.preventDefault(); drop.classList.add('over'); };
  drop.ondragleave = () => drop.classList.remove('over');
  drop.ondrop = e => { e.preventDefault(); drop.classList.remove('over'); upload(e.dataTransfer.files); };
}

const resetDerived = () => { S.wi = {}; S.opt = S.capex = S.advice = S.morning = null; S.chat = []; S.sources = []; };

const upload = guard(async files => {
  if (!files || !files.length) return;
  const fd = new FormData();
  for (const f of files) fd.append('files', f);
  const drop = $('#drop'); if (drop) drop.firstChild.textContent = 'Importing… ';
  let r;
  try { r = await api('/api/import', { method: 'POST', body: fd }); } catch (e) { renderPlant(); throw e; }
  S.draftDirty = false; resetDerived(); S.importRes = r;
  await load();
  toast(`Imported: ${r.sheets.filter(s => s.kind !== 'unknown').length} sheets recognised, ${r.passports.length} passports` + (r.warnings.length ? `, ${r.warnings.length} warnings` : ''));
});

/* ---------------------------------------------------------------- Losses: the answer, with the calculation behind each figure */

function renderLosses() {
  const a = S.state.analysis, el = $('#view-losses');
  const head = $('#lossHead');
  if (!a.ready) { el.innerHTML = emptyState(a); head.innerHTML = ''; return; }
  const items = a.losses.items, max = Math.max(1, ...items.map(i => i.amount));
  const recs = Object.fromEntries((a.recommendations || []).map(r => [r.id, r]));
  const kpis = a.kpis.filter(k => k.id !== 'losses');
  const figs = kpis.map(k => `<button class="fig" data-act="kpi" data-id="${esc(k.id)}" aria-label="${esc(k.label)}: how this was calculated">
      <span class="fig-l">${esc(k.label)}</span><span class="fig-v num">${esc(fmtKpi(k))}</span>
      <span class="fig-s"><span class="st ${esc(k.status)}">${STATUS[k.status] || ''}</span>${k.compare ? ' · ' + nb(k.compare) : ''}</span>
      ${k.extra ? `<span class="fig-s">${nb(k.extra)}</span>` : ''}</button>`).join('');
  const HUES = ['#2a6fdb', '#e8853d', '#7a5fd1', '#2a9d8f', '#c94f7c'];
  const cards = items.map((i, n) => { const r = recs[i.id] || {}; return `<article class="loss" data-loss="${esc(i.id)}" style="--hue:${HUES[n % HUES.length]}">
      <div class="loss-head"><h3><i class="sw-dot"></i>${esc(i.title)}</h3><span class="amt num">${tg(i.amount)}<small> / month</small></span></div>
      <div class="loss-meter"><span style="width:${(i.amount / max * 100).toFixed(1)}%"></span><em>${pct(i.amount / (a.losses.total || 1), 0)} of all losses</em></div>
      ${r.title ? `<p class="loss-do"><b>Do:</b> ${esc(r.title)}</p>` : ''}
      <div class="row no-print"><button class="btn primary" data-act="applyLoss" data-id="${esc(i.id)}">Try in Scenarios</button></div>
      <details><summary>Why, and how it was calculated</summary>
        <p>${nb(i.summary)}</p>
        ${(i.evidence || []).length ? `<blockquote>Shift log: ${esc(i.evidence.join('; '))}</blockquote>` : ''}
        ${r.action ? `<p>${esc(r.action)}</p>` : ''}
        ${r.passport_rule ? `<blockquote>Passport: ${esc(r.passport_rule)}</blockquote>` : ''}
        ${calc(i.formula + ' = ' + tg(i.amount), i.inputs)}
        ${r.note ? `<p class="small muted">${esc(r.note)}</p>` : ''}</details></article>`; }).join('');
  const split = items.length ? `<div class="lossbar no-print" role="img" aria-label="Losses split: ${esc(items.map(i => i.title + ' ' + tg(i.amount)).join(', '))}">
      ${items.map((i, n) => `<span style="flex:${i.amount};background:${HUES[n % HUES.length]}" title="${esc(i.title)}: ${tg(i.amount)}"></span>`).join('')}</div>
    <div class="lossleg no-print">${items.map((i, n) => `<span><i style="background:${HUES[n % HUES.length]}"></i>${esc(i.title)} <b class="num">${tg(i.amount)}</b></span>`).join('')}
      <span class="muted">≈ ${tg(a.losses.total * 12)} a year</span></div>` : '';
  const ref = a.reference;
  const check = ref ? `<details class="fold" id="refCheck" data-ok="${ref.ok ? 1 : 0}"><summary><h2>Check against the reference sheet</h2><span class="st ${ref.ok ? 'ok' : 'bad'}">${ref.ok ? 'All within' : 'Outside'} ±${nf(ref.tolerance * 100)}%</span></summary>
      <div class="scroll"><table><tr><th>Loss</th><th class="r">Ours</th><th class="r">Reference</th><th class="r">Deviation</th></tr>${ref.rows.map((r, i) =>
        `<tr${i === ref.rows.length - 1 ? ' class="total"' : ''}><td>${esc(r.title)}${r.source ? `<br><small class="brk">${esc(r.source)}</small>` : ''}</td><td class="r num">${tg(r.ours)}</td><td class="r num">${tg(r.reference)}</td><td class="r num"><span class="${r.ok ? '' : 'neg'}">${nf(r.delta * 100, 2)}%</span></td></tr>`).join('')}</table></div></details>` : '';
  const m = a.maintenance, util = (a.utilization || []).filter(u => u.utilization != null);
  const maint = m ? `<details class="fold"><summary><h2>Press maintenance</h2><span class="st ${m.status === 'ok' ? 'ok' : 'bad'}">${m.status === 'ok' ? 'On schedule' : m.status === 'service_overdue' ? 'Service overdue' : 'Diagnostic overdue'}</span></summary>
      <table><tr><td>Engine hours</td><td class="r num">${nf(m.motohours, 1)}${NB}h</td></tr><tr><td>Service interval</td><td class="r num">${nf(m.interval)}${NB}h</td></tr>
      <tr><td>Until service</td><td class="r num">${nf(m.hours_left, 1)}${NB}h, about ${nf(m.shifts_left, 1)} shifts</td></tr>
      ${m.diagnostic_overdue_by > 0 ? `<tr><td>Diagnostic due at ${nf(m.diagnostic_at)}${NB}h</td><td class="r num neg">${nf(m.diagnostic_overdue_by, 1)}${NB}h overdue</td></tr>` : ''}
      <tr><td>Repair risk, one-off</td><td class="r num">${tg(m.repair_cost)}</td></tr></table>
      <p class="small muted">${esc(m.note)}</p></details>` : '';
  const utilSec = util.length ? `<details class="fold"><summary><h2>Stage load</h2><span class="st warn">${esc((util.find(u => u.bottleneck) || {}).name || '')} is the bottleneck</span></summary>
      <div class="scroll"><table><tr><th>Stage</th><th class="r">Load</th><th></th><th>Basis</th></tr>${util.map(u =>
        `<tr><td>${stage(u.name, origOf(u.node_id))}${u.bottleneck ? ' <span class="st warn">Bottleneck</span>' : ''}</td><td class="r num">${pct(u.utilization, 0)}</td>
         <td style="width:28%"><span class="bar" style="width:${Math.min(100, u.utilization * 100).toFixed(1)}%"></span></td><td class="muted small">${nb(u.basis)}</td></tr>`).join('')}</table></div></details>` : '';
  const total = a.kpis.find(k => k.id === 'losses');
  head.innerHTML = (S.state.company.has_data ? '' : `<p class="note" id="noData" style="margin-bottom:1rem">No files yet. These figures come from the default chain and parameters.
      <span class="row no-print" style="margin-top:.5rem"><a class="btn" href="#plant">Upload files</a><button class="btn primary" data-act="demo">Load demo data</button></span></p>`) + `<p class="print-only"><b>${esc(S.state.twin.company || S.state.company.name)}</b></p><div class="head"><div><h1 class="muted" style="font-size:1rem;font-weight:400">Money lost per month</h1><p class="answer-fig num" id="total">${tg(a.losses.total)}</p></div>
      <div class="row no-print">${total ? '<button class="btn" data-act="kpi" data-id="losses">How this was calculated</button>' : ''}<button class="btn" data-act="print">Print report</button></div></div>${split}`;
  el.innerHTML = `
    ${figs ? `<div class="figs" id="kpis">${figs}</div>` : ''}
    <div class="cols even">
      <div class="col"><section><h2>${items.length ? 'Where it goes, largest first' : 'No losses above the norm'}</h2>${cards}</section></div>
      <div class="col">${checksHtml(a.checks)}<div class="folds">${check}${maint}${utilSec}</div>${otherIndustries(a.other)}</div>
    </div>`;
}

const CHECK_WORD = { conflict: ['bad', 'Conflict'], suspicious: ['warn', 'Suspicious'], info: ['warn', 'Confirm'], agree: ['ok', 'Agrees'] };

function checksHtml(ch) {
  if (!ch || !ch.items || !ch.items.length) return '';
  const c = ch.counts || {}, open = ch.items.filter(i => i.status !== 'agree'), ok = ch.items.filter(i => i.status === 'agree');
  const item = i => `<li class="chk" data-check="${esc(i.id)}"><span class="st ${CHECK_WORD[i.status][0]}">${CHECK_WORD[i.status][1]}</span>
      <div><b>${esc(i.title)}</b><p class="small">${nb(i.detail)}</p>
      <details><summary class="small">Sources</summary><table class="small">${i.sources.map(s => `<tr><td>${esc(s.label)}</td><td class="r num">${esc(val(s.value))}</td><td class="brk muted">${esc(s.source)}</td></tr>`).join('')}
        ${(i.rows || []).length ? `<tr><td>Rows</td><td colspan="2" class="brk muted">${esc(i.rows.slice(0, 6).join(', '))}${i.rows.length > 6 ? ` and ${i.rows.length - 6} more` : ''}</td></tr>` : ''}</table></details></div></li>`;
  return `<section id="checks"><div class="head"><h2>Your files, checked against each other</h2>
      <span class="small muted num">${c.agree || 0} agree · ${(c.conflict || 0) + (c.suspicious || 0) + (c.info || 0)} to look at</span></div>
    <p class="small muted">The spreadsheet, the shift log and the equipment passports describe the same machines. Where they disagree, one of them is wrong.</p>
    <ul class="chks">${open.map(item).join('')}</ul>
    ${ok.length ? `<details><summary>${ok.length} checks agree</summary><ul class="chks">${ok.map(item).join('')}</ul></details>` : ''}</section>`;
}

function recoveryHtml(rc) {
  if (!rc) return '';
  const lvl = { error: ['bad', 'Impossible'], warning: ['warn', 'Check'], info: ['off', 'Note'] };
  return `<section id="recovery"><div class="head"><h2>Shift log recovered from an unfamiliar layout</h2>
      <span class="small muted">${esc(rc.sheet)} · header in row ${esc((rc.header_rows || []).join(' and '))}</span></div>
    <p class="small muted">Columns were matched by their headers and by the values under them. Confirm the ones marked Check.${rc.quarantined ? ` ${rc.quarantined} row${rc.quarantined > 1 ? 's are' : ' is'} kept aside and not counted until confirmed.` : ''}</p>
    <div class="cols even"><div class="scroll"><table class="small"><tr><th>Field</th><th>Header in the file</th><th class="r">Match</th></tr>${(rc.mapping || []).map(m =>
        `<tr><td>${esc(m.label)}</td><td class="brk">${esc(m.header)}</td><td class="r"><span class="st ${m.status === 'auto' ? 'ok' : 'warn'}">${m.status === 'auto' ? 'Sure' : 'Check'}</span> <span class="num muted">${nf(m.confidence * 100)}%</span></td></tr>`).join('')}</table></div>
      <ul class="chks">${(rc.findings || []).map(f => `<li class="chk"><span class="st ${lvl[f.level][0]}">${lvl[f.level][1]}</span><p class="small">${nb(f.message)}</p></li>`).join('')}</ul></div></section>`;
}

function otherIndustries(o) {
  if (!o || (!o.metal && !o.mill)) return '';
  let h = '';
  if (o.metal) {
    const m = o.metal;
    h += `<details><summary>Metal shop, ${m.days} days in the log</summary>
      <div class="scroll"><table><tr><th>Area</th><th class="r">Availability</th><th class="r">Scrap</th><th class="r">kWh/t</th></tr>${m.areas.map(x => `<tr><td>${esc(x.area)}</td><td class="r num">${pct(x.availability)}</td><td class="r num">${x.scrap_above_norm ? '<span class="st bad">Above norm</span> ' : ''}${pct(x.scrap_rate, 2)}</td><td class="r num">${nf(x.kwh_per_t, 1)}</td></tr>`).join('')}</table></div>
      <p class="small">Downtime ${nf(m.idle_total_h, 1)}${NB}h, most of it at ${esc(m.worst_area)} (${pct(m.worst_share, 0)}). ${m.reasons.slice(0, 3).map(r => `${esc(r.reason)}: ${nf(r.hours, 1)}${NB}h`).join('; ')}.</p><p class="small muted">${esc(m.note)}</p></details>`;
  }
  if (o.mill) {
    const m = o.mill;
    h += `<details><summary>Flour mill, yield ${pct(m.yield)} against a norm of ${pct(m.yield_norm, 0)}</summary>
      <div class="scroll"><table><tr><th>Date</th><th class="r">Yield</th><th class="r">kWh/t</th><th></th></tr>${m.days.map(d => `<tr><td class="num">${esc(d.date)}</td><td class="r num">${pct(d.yield)}</td><td class="r num">${nf(d.kwh_per_t, 1)}</td><td>${d.anomaly ? '<span class="st bad">Abnormal day</span>' : ''}</td></tr>`).join('')}</table></div>
      <p class="small muted">${esc(m.note)}</p></details>`;
  }
  return `<section><h2>Other industries in the file</h2>${h}</section>`;
}

/* ---------------------------------------------------------------- What-if */

function sliderSpec() {
  const tw = S.state.twin, b = (S.state.analysis.baseline || {});
  return [
    { k: 'material_price_pct', label: 'Material price', min: -30, max: 50, step: 1, unit: '%', def: 0, signed: true },
    { k: 'price_pct', label: 'Sale price', min: -20, max: 20, step: 1, unit: '%', def: 0, signed: true },
    { k: 'volume_pct', label: 'Volume (demand)', min: -50, max: 50, step: 5, unit: '%', def: 0, signed: true },
    { k: 'shifts', label: 'Shifts per day', min: 1, max: 3, step: 1, unit: '', def: tw.schedule.shifts_per_day || 2 },
    { k: 'downtime_h_day', label: 'Downtime', min: 0, max: 8, step: 0.5, unit: NB + 'h/day', def: 0 },
    { k: 'defect_pct', label: 'Defect rate', min: 0, max: 10, step: 0.1, unit: '%', def: +((b.defect_rate || 0) * 100).toFixed(1) },
    { k: 'tariff_day', label: 'Day tariff', min: 15, max: 70, step: 0.5, unit: NB + '₸/kWh', def: tw.tariff.day || 40 },
  ];
}

function initWhatIf() {
  for (const s of sliderSpec()) if (S.wi[s.k] == null) S.wi[s.k] = s.def;
  if (S.wi.night == null) S.wi.night = false;
  if (S.wi.idle == null) S.wi.idle = true;
}

function whatIfParams() {
  const p = {};
  for (const s of sliderSpec()) {
    const v = S.wi[s.k];
    if (v == null || Math.abs(v - s.def) < 1e-9) continue;
    if (s.k === 'defect_pct') p.defect_rate = v / 100; else p[s.k] = v;
  }
  if (S.wi.night) p.night_cycles = 1;
  if (S.wi.idle === false) p.idle_preheat = false;
  return p;
}

function renderWhatIf() {
  const a = S.state.analysis, el = $('#view-whatif');
  if (!a.ready) { el.innerHTML = emptyState(a); return; }
  const sl = sliderSpec().map(s => `<label class="slider"><span>${esc(s.label)}</span><output id="o-${s.k}" class="num"></output>
      <input type="range" min="${s.min}" max="${s.max}" step="${s.step}" value="${S.wi[s.k]}" data-wi="${s.k}"></label>`).join('');
  el.innerHTML = `<div class="cols">
    <div class="col"><section><div class="head"><h1>Scenario</h1><button class="link" data-act="resetWi">Reset</button></div>
      ${sl}
      <label class="check"><input type="checkbox" data-wic="night"${S.wi.night ? ' checked' : ''}><span>Move one steaming cycle to the night tariff</span></label>
      <label class="check"><input type="checkbox" data-wic="idle"${S.wi.idle ? ' checked' : ''}><span>Idle preheating of the chamber, as now</span></label></section></div>
    <div class="col"><section id="wiOut" aria-live="polite"></section></div></div>
    <div class="cols even">
      <section><h2>Best plan</h2>
        <div class="row end"><label class="field">Extra volume we could sell, %<input type="number" id="optDemand" value="0" min="0" max="100" style="width:11rem"></label>
          <label class="field">Press service cost, ₸<input type="number" id="optService" value="0" min="0" step="10000" style="width:9rem"></label>
          <button class="btn primary" data-act="optimize">Find best plan</button></div><div id="optOut" class="col" style="gap:.8rem"></div></section>
      <section><h2>Is a second press worth buying?</h2>
        <div class="row end"><label class="field">Price, ₸<input type="number" id="capexPrice" value="25000000" min="1" step="100000" style="width:9rem"></label>
          <label class="field">Demand growth, %<input type="number" id="capexDemand" value="0" min="0" max="200" style="width:8rem"></label>
          <button class="btn primary" data-act="capex">Check</button></div><div id="capexOut" class="col" style="gap:.5rem"></div></section></div>`;
  updateSliderLabels(); renderWhatIfResult(); renderOpt(); renderCapex();
}

function updateSliderLabels() {
  for (const s of sliderSpec()) {
    const o = $('#o-' + s.k); if (!o) continue;
    const v = S.wi[s.k];
    o.textContent = (s.signed && v > 0 ? '+' : '') + nf(v, s.step < 1 ? 1 : 0) + s.unit;
  }
}

let wiTimer = null;
function scheduleWhatIf() { clearTimeout(wiTimer); wiTimer = setTimeout(guard(refreshWhatIf), 70); }

async function refreshWhatIf() {
  if (!S.state.analysis.ready) { S.wiRes = null; return; }
  S.wiRes = await api('/api/whatif', { method: 'POST', body: whatIfParams() });
  renderWhatIfResult(); syncLine();
}

function renderWhatIfResult() {
  const el = $('#wiOut'), r = S.wiRes; if (!el) return;
  if (!r) { el.innerHTML = '<p class="muted">Calculating…</p>'; return; }
  const s = r.scenario, b = r.baseline, d = r.delta_profit, changed = Object.keys(whatIfParams()).length > 0, u = esc(S.state.twin.product.unit);
  const rows = [['Revenue', b.revenue, s.revenue], ['Materials', b.materials, s.materials], ['Energy', b.energy, s.energy], ['Payroll', b.payroll, s.payroll], ['Indirect', b.indirect, s.indirect], ['Profit', b.profit, s.profit]];
  const dcls = (n, x) => Math.abs(x) < 0.5 ? 'muted' : (n === 'Revenue' || n === 'Profit' ? x > 0 : x < 0) ? 'pos' : 'neg';
  el.innerHTML = `<div><p class="muted">Profit per month</p>
      <p><span class="profit num">${tg(s.profit)}</span> <span class="num ${d > 0.5 ? 'pos' : d < -0.5 ? 'neg' : 'muted'}" id="wiDelta" style="margin-left:.5rem">${changed ? signedTg(d) + ' against now' : 'Current state'}</span></p></div>
    ${s.capacity_limited ? `<p class="note warn" id="wiCap">The press cannot keep up: demand ${nf(s.demand_day)}${NB}${u} per day, capacity ${nf(s.capacity_day)}. Output is limited by capacity.</p>` : ''}
    <div class="stats">
      <div><small>Margin</small><b class="num">${pct(s.margin)}</b><small class="num">now ${pct(b.margin)}</small></div>
      <div><small>Cost per good ${u}</small><b class="num">${tg(s.unit_cost)}</b><small class="num">now ${tg(b.unit_cost)}</small></div>
      <div><small>Break-even</small><b class="num">${s.break_even_units == null ? '—' : nf(s.break_even_units) + NB + u}</b><small class="num">${s.break_even_share == null ? 'not reached' : pct(s.break_even_share, 0) + ' of output'}</small></div>
      <div><small>Good output</small><b class="num">${nf(s.good_output)}${NB}${u}</b><small class="num">press load ${pct(s.press_utilization, 0)}</small></div></div>
    <div class="scroll"><table><tr><th></th><th class="r">Now</th><th class="r">Scenario</th><th class="r">Change</th></tr>${rows.map(([n, x, y]) =>
      `<tr${n === 'Profit' ? ' class="total"' : ''}><td>${n}</td><td class="r num">${tg(x)}</td><td class="r num">${tg(y)}</td><td class="r num ${dcls(n, y - x)}">${Math.abs(y - x) < 0.5 ? '—' : signedTg(y - x)}</td></tr>`).join('')}</table></div>
    <details><summary>How this was calculated</summary>${calc('Profit = good output × price − (materials + energy at day and night tariff + payroll by shift + indirect)', [], 'Parameters sheet and shift log; indirect costs from the planned unit cost')}</details>`;
}

function renderOpt() {
  const el = $('#optOut'), o = S.opt; if (!el) return;
  if (!o) { el.innerHTML = ''; return; }
  el.innerHTML = `<p class="small muted num">${o.considered} plans checked, ${o.evaluated} feasible on this equipment. Compared with changing nothing (defect rate stays ${pct(o.drift_defect_rate)}).</p>` +
    o.top.map((p, i) => `<article class="plan${i === 0 ? ' best' : ''}"><div class="loss-head"><h3>${i === 0 ? 'Best plan' : 'Plan ' + (i + 1)}</h3><span class="num pos"><b>${signedTg(p.delta)}</b> per month</span></div>
      <ol>${p.steps.map(s => `<li>${nb(s)}</li>`).join('')}</ol>
      <div class="row"><button class="btn" data-act="applyPlan" data-i="${i}">Apply to scenario</button><span class="small muted num">Profit ${tg(p.profit)}</span></div></article>`).join('') +
    (o.note ? `<p class="small muted">${esc(o.note)}</p>` : '');
}

function renderCapex() {
  const el = $('#capexOut'), c = S.capex; if (!el) return;
  el.innerHTML = c ? `<p class="note" data-verdict="${c.payback_months ? 'yes' : 'no'}"><span class="st ${c.payback_months ? 'ok' : 'bad'}">${c.payback_months ? 'Yes' : 'No'}</span> · ${nb(c.verdict)}</p>
    <p class="small muted num">Profit gain with a second press: ${tg(c.gain_month)} per month. Press load now: ${pct(c.press_utilization, 0)}.</p>` : '';
}

function applyParams(p) {
  const spec = Object.fromEntries(sliderSpec().map(s => [s.k, s]));
  for (const s of Object.values(spec)) S.wi[s.k] = s.def;
  S.wi.night = false; S.wi.idle = true;
  for (const [k, v] of Object.entries(p || {})) {
    if (k === 'defect_rate' && v != null) S.wi.defect_pct = +(v * 100).toFixed(1);
    else if (k === 'night_cycles') S.wi.night = v >= 1;
    else if (k === 'idle_preheat') S.wi.idle = v !== false;
    else if (spec[k] && v != null) S.wi[k] = v;
  }
  renderWhatIf(); setTab('whatif'); window.scrollTo(0, 0); scheduleWhatIf();
}

/* ---------------------------------------------------------------- Live */

const SAMPLE_DEVICE = { device: 'node_2_vibropress', ts: 1764669600, oil_temp: 88.4, vib_rms: 6.2, rate_m2h: 90, P_total_W: 34800, scrap_pct: 6.9 };

/* the plant's own photo as the twin: boxes are stages, coloured by live state, labelled with their losses */
function photoHtml() {
  const sc = S.state.scene || {}, nodes = S.state.twin.nodes.filter(n => n.kind !== 'storage');
  const pending = Object.entries(sc.placements || {}).filter(([, p]) => p.confirmed === false);
  return `<section id="photoTwin"><div class="head"><h1>Your plant</h1>
      <div class="row"><label class="btn" for="photoInput">${sc.image ? 'Replace photo or video' : 'Upload a photo or video'}</label>
        <input type="file" id="photoInput" accept="image/*,video/*" hidden>${sc.image ? '<button class="btn" data-act="photoDelete">Remove</button>' : ''}</div></div>
    ${sc.image ? `<div class="row small"><label class="field" style="display:flex;gap:.4rem;align-items:center">Place a stage
        <select id="placeNode">${nodes.map(n => `<option value="${esc(n.id)}">${esc(n.name)}${(sc.placements || {})[n.id] ? ' (placed)' : ''}</option>`).join('')}</select></label>
        <span class="muted">then drag a box around it on the photo.</span>
        ${pending.length ? `<button class="btn primary" data-act="photoConfirm">Confirm ${pending.length} suggested by the local model</button>` : ''}</div>
      <div class="photo" id="photo"><img src="${esc(sc.image)}" alt="Photo of the plant" draggable="false"><div id="boxes"></div><div id="drawBox" class="pbox draw" hidden></div></div>
      <p class="small muted">${esc((sc.vlm || {}).label || '')}${sc.model ? ` · boxes suggested by ${esc(sc.model)} on this computer; nothing was sent out` : ''}${(sc.safety_issues || []).length ? ` · seen in the photo: ${esc(sc.safety_issues.join('; '))}` : ''}</p>`
      : `<p class="muted">Use a phone photo or a short video of the shop floor. ${(sc.vlm || {}).available ? `A local vision model (${esc(sc.vlm.model)}) will suggest where each machine is; you confirm.` : 'You place each machine on the photo with a drag. With a local vision model installed (Ollama), it suggests the boxes for you.'} The picture stays on this computer.</p>`}
  </section>`;
}

function photoBoxes() {
  const host = $('#boxes'); if (!host) return;
  const sc = S.state.scene || {}, a = S.state.analysis, live = (S.live && S.live.nodes) || {};
  host.innerHTML = Object.entries(sc.placements || {}).map(([id, p]) => {
    const n = S.state.twin.nodes.find(x => x.id === id); if (!n) return '';
    const l = live[id], st = l ? (l.status === 'alarm' ? 'bad' : l.status === 'warning' ? 'warn' : 'ok') : 'off';
    const word = l ? (l.status === 'alarm' ? 'Alarm' : l.status === 'warning' ? 'Deviation' : 'Live') : 'Manual';
    const loss = (a.losses.items || []).filter(i => i.node_id === id).reduce((s, i) => s + i.amount, 0);
    const reading = l && l.last ? [l.last.temperature_c != null ? `${nf(l.last.temperature_c, 1)} °C` : '', l.impact ? `${tg(l.impact.per_hour)} per hour` : ''].filter(Boolean).join(' · ') : '';
    const [x1, y1, x2, y2] = p.bbox;
    return `<div class="pbox ${st}${p.confirmed === false ? ' guess' : ''}" style="left:${x1 * 100}%;top:${y1 * 100}%;width:${(x2 - x1) * 100}%;height:${(y2 - y1) * 100}%">
      <span class="ptag"><b>${esc(n.name)}</b> <span class="st ${st}">${word}</span>${loss ? `<br>${tg(loss)} per month` : ''}${reading ? `<br>${esc(reading)}` : ''}${p.confirmed === false ? '<br><i>suggested</i>' : ''}</span></div>`;
  }).join('');
}

function bindPhoto() {
  const input = $('#photoInput'); if (input) input.onchange = () => uploadPhoto(input.files[0]);
  const ph = $('#photo'); if (!ph) return;
  photoBoxes();
  const box = $('#drawBox'); let start = null;
  const at = e => { const r = ph.getBoundingClientRect(); return [Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)), Math.max(0, Math.min(1, (e.clientY - r.top) / r.height))]; };
  ph.onpointerdown = e => { start = at(e); ph.setPointerCapture(e.pointerId); box.hidden = false; };
  ph.onpointermove = e => { if (!start) return; const [x, y] = at(e);
    Object.assign(box.style, { left: Math.min(x, start[0]) * 100 + '%', top: Math.min(y, start[1]) * 100 + '%', width: Math.abs(x - start[0]) * 100 + '%', height: Math.abs(y - start[1]) * 100 + '%' }); };
  ph.onpointerup = guard(async e => {
    if (!start) return; const [x, y] = at(e), s = start; start = null; box.hidden = true;
    if (Math.abs(x - s[0]) < 0.02 || Math.abs(y - s[1]) < 0.02) return;
    const id = $('#placeNode').value, placements = { ...(S.state.scene.placements || {}) };
    placements[id] = { bbox: [Math.min(x, s[0]), Math.min(y, s[1]), Math.max(x, s[0]), Math.max(y, s[1])], source: 'manual', confirmed: true };
    S.state.scene = await api('/api/scene/placements', { method: 'PUT', body: { placements } });
    renderLiveView();
  });
}

const uploadPhoto = guard(async f => {
  if (!f) return;
  const fd = new FormData(); fd.append('file', f);
  const sec = $('#photoTwin'); if (sec) sec.querySelector('.head h1').textContent = 'Your plant: reading the picture…';
  try { S.state.scene = await api('/api/scene/photo', { method: 'POST', body: fd }); } finally { renderLiveView(); }
  const n = Object.keys(S.state.scene.placements || {}).length;
  toast(n ? `${n} machine${n > 1 ? 's' : ''} placed. Check the boxes.` : (S.state.scene.note || 'Photo saved. Drag a box around each machine.'));
});

function renderLiveView() {
  const base = location.origin;
  $('#view-live').innerHTML = photoHtml() + `
    <section><div class="head"><h1>Sensor stream</h1>
        <div class="row"><button class="btn primary" data-act="simulate">Simulate stream</button><button class="btn" data-act="resetLive">Reset</button></div></div>
      <div id="liveOut" class="col" style="gap:1.2rem" aria-live="polite"></div>
      <details><summary>Webhook address and emulator command</summary>
        <p class="small muted">The plant sends readings to</p><pre>${esc(base)}/webhook</pre>
        <p class="small muted" style="margin-top:.5rem">Replay the data pack emulator</p><pre>python3 dataset/iot_emulator.py --url ${esc(base)}/webhook --interval 2</pre></details></section>
    <div class="cols even">
      <div class="col"><section><h2>Connect a device</h2>
        <label class="field" for="mapSample">One JSON message from the controller, gateway or meter</label>
        <textarea id="mapSample" spellcheck="false">${esc(JSON.stringify(SAMPLE_DEVICE, null, 1))}</textarea>
        <div class="row"><button class="btn" data-act="mapDevice">Map fields</button></div>
        <div id="mapOut"></div></section>
        <section><h2>Device profiles</h2><div id="profilesOut"></div></section></div>
      <div class="col"><section><h2>Security</h2>
        <ul>
          <li>Outbound only. The plant sends data; the service never connects into the plant network and needs no open ports.</li>
          <li>Read only. There is no machine control command: readings come in, nothing goes back.</li>
          <li>Readings only: temperature, vibration, rate, kW. No video, no personal data.</li>
          <li>Each message is checked for format and size (64 KB at most), with an optional device token <code>QAZTWIN_WEBHOOK_TOKEN</code>.</li>
          <li>Hosted on the plant's own server or in a data centre in Kazakhstan. By default the server listens on the local address only.</li>
        </ul></section>
        <section><h2>Integration steps</h2>
        <table><tr><th>Step</th><th>Method</th><th>Status</th></tr>
          <tr><td>1. Files</td><td>Excel, CSV, PDF</td><td><span class="st ok">Works now</span></td></tr>
          <tr><td>2. Photo</td><td>Paper log or machine screen</td><td><span class="st off">Planned</span></td></tr>
          <tr><td>3. Current clamps</td><td>Own 4G link, energy meter profile</td><td><span class="st warn">Accepted, untested</span></td></tr>
          <tr><td>4. RS-485 gateway</td><td>Modbus, read only, flat JSON profile</td><td><span class="st warn">Accepted, untested</span></td></tr>
          <tr><td>5. OPC UA, MQTT, 1C</td><td></td><td><span class="st off">Planned</span></td></tr></table></section></div></div>`;
  renderLive(); renderProfiles(); renderMap(); bindPhoto();
}

function spark(history, metric, limit, op) {
  const vals = history.map(h => h[metric]).filter(v => typeof v === 'number');
  if (vals.length < 2) return '';
  const lo = Math.min(...vals, limit ?? Infinity), hi = Math.max(...vals, limit ?? -Infinity), pad = (hi - lo || 1) * 0.15;
  const W = 200, H = 40, y = v => H - 4 - (v - (lo - pad)) / ((hi + pad) - (lo - pad)) * (H - 8), x = i => 2 + i * (W - 8) / (vals.length - 1);
  const pts = vals.map((v, i) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(' ');
  const bad = v => limit != null && (op === '>' ? v > limit : v < limit), lastV = vals[vals.length - 1];
  return `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="Trend, last ${vals.length} readings">
    ${limit != null ? `<line x1="0" x2="${W}" y1="${y(limit).toFixed(1)}" y2="${y(limit).toFixed(1)}" stroke="#b3261e" stroke-width="1" stroke-dasharray="3 3" vector-effect="non-scaling-stroke"/>` : ''}
    <polyline points="${pts}" fill="none" stroke="#14161a" stroke-width="1.5" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>
    <circle cx="${x(vals.length - 1).toFixed(1)}" cy="${y(lastV).toFixed(1)}" r="3" fill="${bad(lastV) ? '#b3261e' : '#14161a'}"/>
    ${vals.map((v, i) => `<rect x="${(x(i) - 4).toFixed(1)}" y="0" width="8" height="${H}" fill="transparent" data-tip="${esc(history[i].ts || '')}: ${nf(v, 2)}"/>`).join('')}</svg>`;
}

function renderLive() {
  const el = $('#liveOut'), L = S.live; if (!el) return;
  if (!L) { el.innerHTML = '<p class="muted">Loading…</p>'; return; }
  const canon = L.canonical || {}, nodes = Object.values(L.nodes || {});
  const nodeUnits = Object.fromEntries(S.state.twin.nodes.map(n => [n.id, n.unit]));
  const active = nodes.find(n => n.status === 'alarm'), last = (L.alarms || [])[0];
  let h = '';
  if (active && last) {
    const imp = last.impact;
    h += `<article class="alarm" role="alert"><div class="loss-head"><h2><span class="st bad">Alarm</span> · ${stage(last.node_name, origOf(last.node_id))}</h2>
        ${imp ? `<span class="amt num" id="alarmCost">${tg(imp.per_hour)}<small> per hour</small></span>` : ''}</div>
      <p>${nb(last.message)}</p>
      <p><b>Action.</b> ${nb(last.action)}</p>
      <details open><summary>How this was calculated</summary>${calc(imp ? imp.formula : '', last.violations.map(v => ({ name: `${v.label}, limit ${v.op} ${lim(v.limit)} ${v.unit}`, value: v.value != null ? val(v.value) : '', source: v.source })))}</details></article>`;
  } else if (last) {
    h += `<p class="note"><span class="st ok">Normal now</span> · Last alarm ${esc(last.ts)}: ${nb(last.message)}</p>`;
  }
  if (!nodes.length) {
    h += `<p class="note" id="liveEmpty">No sensor data yet. All stages are on manual input. Simulate a stream or run the emulator.</p>`;
  }
  for (const n of nodes) {
    const lm = (L.limits || {})[n.node_id] || {};
    const st = n.status === 'alarm' ? ['bad', 'Alarm'] : n.status === 'warning' ? ['warn', 'Deviation, waiting for a second reading'] : ['ok', 'Normal'];
    h += `<div><div class="head"><h2>${stage(n.name, origOf(n.node_id))}</h2><span><span class="st ${st[0]}">${st[1]}</span>${n.known ? '' : ' · <span class="st warn">Not in the chain</span>'}</span></div>
      <p class="small muted num">${n.count} messages · last ${esc(n.ts || '—')} · profile ${esc((L.profiles[n.profile] || {}).name || n.profile)}</p>
      <div class="scroll"><table class="metrics"><tr><th>Reading</th><th class="r">Value</th><th>Limit</th><th>State</th><th>Trend</th></tr>${Object.entries(n.last || {}).map(([k, v]) => {
        const [lk, op] = LIMIT_OF[k] || [], l = lk && lm[lk], c0 = canon[k] || { label: k, unit: '' };
        const c = k === 'throughput_per_hour' && nodeUnits[n.node_id] ? { ...c0, unit: nodeUnits[n.node_id] } : c0;
        const bad = l && (op === '>' ? v > l.value : v < l.value);
        return `<tr class="${bad ? 'over' : ''}"><td>${esc(c.label)}</td><td class="r num">${nf(v, v % 1 ? (k === 'vibration_mm_s' ? 2 : 1) : 0)}${NB}${esc(c.unit)}</td>
          <td class="num">${l ? `<span data-tip="${esc(l.source)}" tabindex="0">${op === '>' ? 'max' : 'min'} ${lim(l.value)}</span>` : '<span class="muted">none</span>'}</td>
          <td>${l ? `<span class="st ${bad ? 'bad' : 'ok'}">${bad ? (op === '>' ? 'Over limit' : 'Below minimum') : 'Within limit'}</span>` : ''}</td>
          <td>${spark(n.history || [], k, l ? l.value : null, op)}</td></tr>`; }).join('')}</table></div></div>`;
  }
  const m = L.maintenance;
  h += `<p class="small muted num">${m && nodes.length ? `Press engine hours from the sensor: ${nf(m.motohours, 1)}${NB}h, ${nf(m.hours_left, 1)}${NB}h until service${m.diagnostic_overdue_by > 0 ? `, diagnostic overdue by ${nf(m.diagnostic_overdue_by, 1)}${NB}h` : ''}. ` : ''}
    Messages received: <span id="liveReceived">${L.received || 0}</span>, rejected: ${L.rejected || 0}${L.simulating ? ' · simulation running' : ''}. An alarm needs two readings in a row over the limit.</p>`;
  el.innerHTML = h;
}

function renderProfiles() {
  const el = $('#profilesOut'), L = S.live; if (!el || !L) return;
  el.innerHTML = `<div class="scroll"><table><tr><th>Profile</th><th>Connection</th><th class="r">Readings</th></tr>${Object.values(L.profiles).map(p =>
    `<tr><td>${esc(p.name)}${p.note ? `<br><small>${esc(p.note)}</small>` : ''}</td><td>${esc(p.protocol)}</td><td class="r num">${Object.keys(p.map).length}</td></tr>`).join('')}</table></div>`;
}

function renderMap() {
  const el = $('#mapOut'), m = S.map; if (!el) return;
  if (!m) { el.innerHTML = ''; return; }
  el.innerHTML = `<div class="calc"><p><b>Proposed mapping</b> <span class="muted small">· ${m.mode === 'claude' ? 'proposed by Claude' : 'matched by field names'}</span></p>
    <p class="small">Stage: field <code>${esc(m.node_field)}</code> = <code>${esc(m.node_value)}</code>${m.metrics_path ? `, readings in <code>${esc(m.metrics_path)}</code>` : ''}</p>
    <div class="scroll"><table><tr><th>Reading</th><th>Device field</th><th class="r">Multiplier</th><th class="r">Result</th></tr>${Object.entries(m.canonical).map(([k, c]) =>
      `<tr><td>${esc(c.label)}, ${esc(c.unit)}</td><td><select data-map="${esc(k)}" aria-label="Device field for ${esc(c.label)}"><option value="">—</option>${m.fields.map(f => `<option${m.map[k] === f ? ' selected' : ''}>${esc(f)}</option>`).join('')}</select></td>
       <td class="r"><input type="number" step="any" data-scale="${esc(k)}" value="${m.scale[k] ?? 1}" style="width:5.5rem" aria-label="Multiplier for ${esc(c.label)}"></td><td class="r num">${m.preview[k] == null ? '—' : nf(m.preview[k], 2)}</td></tr>`).join('')}</table></div>
    ${Object.values(m.reasons || {}).length ? `<p class="small muted">${Object.entries(m.reasons).map(([k, r]) => `${esc((m.canonical[k] || {}).label || k)}: ${esc(r)}`).join(' · ')}</p>` : ''}
    <div class="row end"><label class="field">Profile name<input type="text" id="profileName" value="Shop gateway" style="width:12rem"></label>
      <button class="btn primary" data-act="saveProfile">Save profile</button><button class="btn" data-act="sendSample">Send this message to the webhook</button></div></div>`;
}

/* ---------------------------------------------------------------- Advisor */

const STARTERS = [
  ['Understand', ['Where are we losing money and where do we start?', 'Why did defects rise last week?', 'What is our bottleneck?']],
  ['Decide', ['Should we move to three shifts?', 'Should we buy a second press for 25 000 000 ₸?', 'What if materials cost 10% more?']],
  ['Maintenance', ['Which machine needs service first?', 'What should we do about the press right now?']],
  ['Brainstorm', ['Find the best plan for next month', 'What if a big order brings +20% volume?', 'How do we cut the electricity bill?']],
];
const FOLLOW = ['What should I do first?', 'Find the best plan for next month', 'Which machine needs service first?', 'What if a big order brings +20% volume?'];

function bubble(m, last) {
  if (m.role === 'user') return `<div class="chat-row me"><div class="bub me">${esc(m.text)}</div></div>`;
  if (m.pending) return '<div class="chat-row"><div class="bub ai typing" aria-label="Thinking"><i></i><i></i><i></i></div></div>';
  const ad = m.ad, g = ad.guard || {}, ok = !(g.blocked || []).length;
  return `<div class="chat-row"><div class="avatar" aria-hidden="true">Q</div><div class="bub ai">
    <div class="answer"${last ? ' id="answer"' : ''}>${nb(ad.text)}</div>
    <p class="bub-meta"${last ? ' id="guardLine"' : ''}><span class="st ${ok ? 'ok' : 'bad'}">Numbers verified: ${g.verified ?? 0} of ${g.checked ?? 0}</span>
      <span> · ${ad.mode === 'claude' ? 'Claude (' + esc(ad.model) + ')' : ad.mode === 'blocked' ? 'Claude’s draft was rejected by the number check; the engine answered' : 'Engine answer, no AI key'}${g.retried ? ' · one retry' : ''}</span></p>
    ${ad.rejected ? `<details><summary>Rejected draft</summary><p class="small"><span class="st bad">Not in the calculations</span> · ${esc(ad.rejected.numbers.join(', '))}</p><div class="answer">${esc(ad.rejected.text)}</div></details>` : ''}
    ${(ad.trace || []).length ? `<details><summary>How I worked it out (${ad.trace.length} engine call${ad.trace.length > 1 ? 's' : ''})</summary><pre>${ad.trace.map(t => `${esc(t.tool)}(${esc(Object.keys(t.input || {}).length ? JSON.stringify(t.input) : '')})`).join('\n')}</pre></details>` : ''}
    ${last ? `<div class="chips">${FOLLOW.filter(q => q !== m.q).slice(0, 3).map(q => `<button class="chip" data-act="quick">${esc(q)}</button>`).join('')}
      <a class="chip ghost" href="#whatif">Open Scenarios</a><a class="chip ghost" href="#floor">See it on the floor</a></div>` : ''}
  </div></div>`;
}

function morningInner(m) {
  return `<p><b>Hi, I’m your plant assistant.</b> I read your files, the live sensors and the maintenance model, and I ask the engine for every number, so nothing I say is made up.</p>
    ${m ? `<p class="small muted">This morning, for ${esc(m.to)}:</p>${m.lines.map(l => `<p>${nb(l)}</p>`).join('')}
      <div class="row">${m.buttons.map((b, i) => `<button class="btn" data-act="${i ? 'goLosses' : 'ack'}">${esc(b)}</button>`).join('')}</div>` : '<p class="muted">Reading this morning’s figures…</p>'}`;
}

function renderAdvisor() {
  const a = S.state.analysis, el = $('#view-advisor');
  if (!a.ready) { el.innerHTML = emptyState(a); return; }
  const m = S.morning, ai = S.state.ai, chat = S.chat || (S.chat = []);
  const hello = `<div class="chat-row"><div class="avatar" aria-hidden="true">Q</div><div class="bub ai" id="morning">${morningInner(m)}</div></div>`;
  const starters = chat.length ? '' : `<div class="starters">${STARTERS.map(([h, qs]) => `<div><h3>${esc(h)}</h3>${qs.map(q => `<button class="chip" data-act="quick">${esc(q)}</button>`).join('')}</div>`).join('')}</div>`;
  el.innerHTML = `<div class="chat-wrap">
    <section class="chat" aria-label="Conversation with the plant assistant">
      <div class="chat-head"><h1>Plant assistant</h1><span class="st ${ai.available ? 'ok' : 'off'}">${esc(ai.label)}</span>
        ${chat.length ? '<button class="btn ghost" data-act="chatClear">New conversation</button>' : ''}</div>
      <div class="chat-log" id="chatLog" aria-live="polite">${hello}${starters}${chat.map((x, i) => bubble(x, i === chat.length - 1)).join('')}</div>
      <div class="chat-input"><label class="sr" for="question">Ask the assistant</label>
        <textarea id="question" rows="1" placeholder="Ask anything about your plant, or think out loud: “we want to grow 30% next year, where do we start?”">${esc(S.draftQ || '')}</textarea>
        <button class="btn primary" data-act="ask" id="askBtn">Send</button></div>
      <p class="small muted chat-foot">Enter to send, Shift+Enter for a new line. Every number is checked against the engine before you see it.</p>
    </section>
    <aside class="chat-side">
      <section><h2>What I can do</h2><ul class="numlist">
        <li>Explain where the money goes, with the formula and the cell behind every figure</li>
        <li>Price a decision: shifts, a new machine, prices, a big order</li>
        <li>Plan maintenance from the wear model and live sensors</li>
        <li>Search for the best plan for next month</li></ul></section>
      <details><summary>Check the numbers in any text</summary>
        <textarea id="guardText" style="font-family:inherit;font-size:1rem">${esc(S.guardText)}</textarea>
        <div class="row"><button class="btn" data-act="guardCheck">Check numbers</button></div>
        <div id="guardOut">${guardHtml()}</div></details>
    </aside></div>`;
  const log = $('#chatLog'); if (log) log.scrollTop = log.scrollHeight;
}

function guardHtml() {
  const g = S.guardRes; if (!g) return '';
  return `<ul class="numlist">${g.numbers.map(n => `<li class="num"><span class="st ${n.ok ? 'ok' : 'bad'}">${n.ok ? 'In the calculations' : 'Not found'}</span> ${esc(n.number)}</li>`).join('')}</ul>
    <p class="small muted" style="margin-top:.4rem">${g.blocked.length ? `${g.blocked.length} of ${g.checked} numbers are not in the engine’s results. An answer with them is rejected.` : `All ${g.checked} numbers are in the engine’s results.`}</p>`;
}

const loadMorning = guard(async () => {
  S.morning = await api('/api/morning');
  const el = $('#morning');  // update the greeting only: a full re-render would wipe what the user is typing
  if (el) el.innerHTML = morningInner(S.morning); else if (S.tab === 'advisor') renderAdvisor();
});

const ask = guard(async q => {
  const box = $('#question');
  const text = (q ?? (box ? box.value : '')).trim();
  if (!text) { if (box) box.focus(); return; }
  S.chat = S.chat || [];
  S.chat.push({ role: 'user', text }, { role: 'ai', pending: true });
  S.draftQ = ''; renderAdvisor();
  let ad;
  try { ad = await api('/api/advice', { method: 'POST', body: { question: text } }); }
  catch (e) { ad = { text: 'I could not reach the engine: ' + e.message, guard: { checked: 0, verified: 0, blocked: [] }, mode: 'offline' }; }
  S.chat[S.chat.length - 1] = { role: 'ai', ad, q: text };
  renderAdvisor();
  const nb2 = $('#question'); if (nb2) nb2.focus();
});

/* ---------------------------------------------------------------- navigation and actions */

function setTab(t) {
  if (!TABS.includes(t)) t = 'floor';
  S.tab = t;
  document.querySelectorAll('#nav a').forEach(a => { if (a.dataset.tab === t) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
  document.querySelectorAll('.view').forEach(s => s.classList.toggle('active', s.id === 'view-' + t));
  $('#twin').hidden = !(TWIN_ON[t] && S.state && S.state.twin.nodes.length);
  $('#lossHead').hidden = t !== 'losses';
  Line.resize();
  if (location.hash !== '#' + t) history.replaceState(null, '', '#' + t);
  if (!S.state) return;
  if (t === 'advisor' && S.state.analysis.ready) loadMorning();
  if (t === 'live') renderLive();
  if (t === 'plant') loadSources();
  if (t === 'welcome') renderWelcome();
  if (t === 'floor' && window.QT.floor) window.QT.floor.init();
}

function markDraft() { S.draftDirty = true; renderPlant(); }

const ACT = {
  kpi(d) {
    const k = S.state.analysis.kpis.find(x => x.id === d.id); if (!k) return;
    const rows = k.id === 'losses' ? S.state.analysis.losses.items.map(i => ({ name: i.title, value: tg(i.amount), source: i.formula })) : [];
    receipt(k.label, fmtKpi(k), k.formula, rows, k.source + (k.extra ? '. ' + k.extra : ''));
  },
  mode(d) { S.draft[+d.i].mode = d.m; markDraft(); },
  up(d) { const i = +d.i; if (i > 0) { [S.draft[i - 1], S.draft[i]] = [S.draft[i], S.draft[i - 1]]; markDraft(); } },
  down(d) { const i = +d.i; if (i < S.draft.length - 1) { [S.draft[i + 1], S.draft[i]] = [S.draft[i], S.draft[i + 1]]; markDraft(); } },
  del(d) { if (S.draft.length <= 2) return toast('A chain needs at least 2 stages', true); S.draft.splice(+d.i, 1); markDraft(); },
  addNode() { if (S.draft.length >= 8) return toast('8 stages at most', true); S.draft.push({ name: 'New stage', kind: 'generic', power_kw: 0, unit: rateUnits()[0], mode: 'manual' }); markDraft(); },
  async saveNodes() {
    await api('/api/twin/nodes', { method: 'PUT', body: { company: S.companies.active, nodes: S.draft.map(n => ({ id: n.id, name: n.name, kind: n.kind, power_kw: n.power_kw, throughput: n.throughput, unit: n.unit, mode: n.mode })) } });
    S.draftDirty = false; await load(); toast('Chain saved');
  },
  async saveParams() {
    const body = {};
    document.querySelectorAll('[data-param]').forEach(i => { if (i.value !== '') body[i.dataset.param] = i.dataset.param === 'defect_norm' ? i.value / 100 : +i.value; });
    await api('/api/twin/params', { method: 'PUT', body });
    resetDerived(); await load(true); toast('Parameters saved, losses recalculated');
  },
  async demo() { await api('/api/demo', { method: 'POST' }); resetDerived(); S.draftDirty = false; S.importRes = null; await load(); toast('Demo data loaded'); },
  applyLoss(d) { const r = (S.state.analysis.recommendations || []).find(x => x.id === d.id); if (r && r.whatif) applyParams(r.whatif); else setTab('whatif'); },
  resetWi() { S.wi = {}; initWhatIf(); renderWhatIf(); scheduleWhatIf(); },
  async optimize(d, el) {
    el.disabled = true;
    try { S.opt = await api('/api/optimize', { method: 'POST', body: { demand_pct: +$('#optDemand').value || 0, service_cost: +$('#optService').value || 0 } }); }
    finally { el.disabled = false; }
    renderOpt();
  },
  applyPlan(d) { const p = S.opt.top[+d.i]; if (p) applyParams(p.params); },
  async capex() { S.capex = await api('/api/capex', { method: 'POST', body: { price_tg: +$('#capexPrice').value || 0, demand_pct: +$('#capexDemand').value || 0 } }); renderCapex(); },
  async photoDelete() { S.state.scene = await api('/api/scene', { method: 'DELETE' }); renderLiveView(); },
  async photoConfirm() {
    const placements = Object.fromEntries(Object.entries(S.state.scene.placements || {}).map(([k, p]) => [k, { ...p, confirmed: true }]));
    S.state.scene = await api('/api/scene/placements', { method: 'PUT', body: { placements } });
    renderLiveView(); toast('Boxes confirmed');
  },
  async simulate() { await api('/api/live/simulate', { method: 'POST', body: { ticks: 12, interval: 1 } }); toast('Simulation started: two normal readings, then a fault'); await pollLive(); },
  async resetLive() { await api('/api/live/reset', { method: 'POST' }); S.lastAlarm = null; await pollLive(); await load(true); toast('Stream reset, stages back on manual input'); },
  async mapDevice() { S.map = await api('/api/profiles/map', { method: 'POST', body: { sample: $('#mapSample').value } }); renderMap(); },
  async saveProfile() {
    const map = {}, scale = {};
    document.querySelectorAll('[data-map]').forEach(s => { if (s.value) map[s.dataset.map] = s.value; });
    document.querySelectorAll('[data-scale]').forEach(i => { if (map[i.dataset.scale]) scale[i.dataset.scale] = +i.value || 1; });
    await api('/api/profiles', { method: 'POST', body: { name: $('#profileName').value, node_field: S.map.node_field, metrics_path: S.map.metrics_path, map, scale } });
    await pollLive(); renderProfiles(); toast('Profile saved');
  },
  async sendSample() {
    let msg;
    try { msg = JSON.parse($('#mapSample').value); } catch (e) { throw new Error('The message is not valid JSON'); }
    const r = await api('/webhook', { method: 'POST', body: msg });
    await pollLive(); toast(`Message accepted: stage ${r.node_id}, status ${r.status}`);
  },
  ask() { ask(); },
  async guardCheck() { S.guardText = $('#guardText').value; S.guardRes = await api('/api/guard/check', { method: 'POST', body: { text: S.guardText } }); $('#guardOut').innerHTML = guardHtml(); },
  print() { document.querySelectorAll('#view-losses details').forEach(d => { d.open = true; }); window.print(); },
  quick(d, el) { ask(el.textContent); },
  chatClear() { S.chat = []; renderAdvisor(); },
  async welExplore(d) {
    localStorage.setItem('qt-seen', '1');
    if (d.id !== S.companies.active) { await api('/api/company/select', { method: 'POST', body: { id: d.id } }); resetDerived(); await load(); }
    setTab('floor');
  },
  welCreate() { localStorage.setItem('qt-seen', '1'); ACT.newCompany(); },
  async srcAdd() {
    const url = $('#srcUrl').value.trim(); if (!url) { $('#srcUrl').focus(); return; }
    toast('Connecting and importing…');
    const r = await api('/api/connectors', { method: 'POST', body: { url, every: $('#srcEvery').value } });
    toast(r.connector.status === 'ok' ? 'Connected: ' + r.connector.message : r.connector.message, r.connector.status !== 'ok');
    await load(); await loadSources();
  },
  async srcSync(d) { const r = await api(`/api/connectors/${encodeURIComponent(d.id)}/sync`, { method: 'POST' }); toast(r.connector.message, r.connector.status !== 'ok'); await load(); await loadSources(); },
  async srcDel(d) { await api(`/api/connectors/${encodeURIComponent(d.id)}`, { method: 'DELETE' }); await loadSources(); },
  ack() { toast('Marked as read'); },
  goLosses() { setTab('losses'); },
  retry() { start(); },
  newCompany() {
    dialog(`<h2 id="dlgTitle">New company</h2><label class="field">Name<input type="text" id="ncName" maxlength="80"></label>
      <label class="field">Industry<select id="ncInd">${Object.entries(S.companies.industries).map(([k, v]) => `<option value="${esc(k)}">${esc(v)}</option>`).join('')}</select></label>
      <div><button class="btn primary" data-act="createCompany">Create</button></div>`);
    $('#ncName').focus();
  },
  async createCompany() {
    await api('/api/company', { method: 'POST', body: { name: $('#ncName').value, industry: $('#ncInd').value } });
    $('#dlg').close(); resetDerived(); S.draftDirty = false; S.importRes = null; await load(); setTab('plant');
    toast('Company created');
  },
};

document.addEventListener('click', e => {
  const nav = e.target.closest('#nav a, a.brand, a[href^="#"].btn');
  if (nav) { e.preventDefault(); return setTab((nav.getAttribute('href') || '').slice(1)); }
  const el = e.target.closest('[data-act]'); if (!el || !ACT[el.dataset.act]) return;
  guard(ACT[el.dataset.act])(el.dataset, el);
});
window.addEventListener('hashchange', () => setTab(location.hash.slice(1)));
$('#newCompanyBtn').onclick = () => { if (S.companies) ACT.newCompany(); };
$('#companySelect').onchange = guard(async e => {
  await api('/api/company/select', { method: 'POST', body: { id: e.target.value } });
  resetDerived(); S.draftDirty = false; S.importRes = null; await load(); setTab(S.tab);
});
document.addEventListener('input', e => {
  const t = e.target;
  if (t.dataset.wi) { S.wi[t.dataset.wi] = +t.value; updateSliderLabels(); scheduleWhatIf(); }
  else if (t.dataset.wic) { S.wi[t.dataset.wic] = t.checked; scheduleWhatIf(); }
  else if (t.dataset.f && t.dataset.i != null) {
    const n = S.draft[+t.dataset.i], f = t.dataset.f;
    n[f] = (f === 'power_kw' || f === 'throughput') ? (t.value === '' ? null : +t.value) : t.value;
    if (!S.draftDirty) { S.draftDirty = true; const b = $('[data-act=saveNodes]'); if (b) b.disabled = false; }
  }
});
document.addEventListener('keydown', e => {
  if (e.key === 'Enter' && !e.shiftKey && e.target.id === 'question') { e.preventDefault(); ask(); }
  if (e.key === 'Enter' && e.target.id === 'ncName') guard(ACT.createCompany)();
});
function showTip(t, x, y) {
  const tip = $('#tip');
  if (!t) { tip.hidden = true; return; }
  tip.textContent = t.dataset.tip; tip.hidden = false;
  tip.style.left = Math.max(8, Math.min(window.innerWidth - tip.offsetWidth - 8, x + 12)) + 'px';
  tip.style.top = (y + 14) + 'px';
}
document.addEventListener('mousemove', e => showTip(e.target.closest ? e.target.closest('[data-tip]') : null, e.clientX, e.clientY));
document.addEventListener('focusin', e => { const t = e.target.closest && e.target.closest('[data-tip]'); if (t) { const r = t.getBoundingClientRect(); showTip(t, r.left, r.bottom - 8); } });
document.addEventListener('focusout', () => showTip(null));

/* ---------------------------------------------------------------- live polling */

async function pollLive() {
  try { S.live = await api('/api/live'); } catch (e) { return; }
  const a = (S.live.alarms || [])[0];
  if (a && a.id !== S.lastAlarm) {
    if (S.lastAlarm !== undefined && S.tab !== 'live') toast(a.message + ' Open Sensors.', true);
    S.lastAlarm = a.id;
    if (S.state && S.state.analysis.ready && S.tab === 'advisor') loadMorning();
  }
  if (S.tab === 'live') { renderLive(); photoBoxes(); if (!$('#profilesOut').innerHTML) renderProfiles(); }
  const modes = JSON.stringify(S.live.modes || {});
  if (modes !== S.modesSeen) {  // a stage went live (or was reset): show it in the chain builder too
    S.modesSeen = modes;
    if (S.draft && !S.draftDirty) { for (const n of S.draft) if (S.live.modes[n.id]) n.mode = S.live.modes[n.id]; if (S.tab === 'plant') renderPlant(); }
  }
  syncLine();
  if (window.QT.floor && S.tab === 'floor') window.QT.floor.update();
}

/* ---------------------------------------------------------------- the line (the twin) */

const Line = (() => {
  const cv = $('#line'), ctx = cv.getContext('2d'), H = 172, BH = 76, BY = 6, BELT = BY + BH + 13;
  const FONT = '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif';
  const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let W = 0, boxes = [], blocks = [], drops = [], last = 0, spawn = 0, seeded = false;
  const accs = {};
  let M = { nodes: [], losses: [], speed: 1, defect: 0, unit: '' };
  const C = { text: '#14161a', muted: '#5a606b', line: '#c9cdd3', ok: '#17692b', okDot: '#2a9d47', warn: '#8a5a00', warnDot: '#e0a100',
    bad: '#b3261e', badSoft: '#fdf3f2', loss: '#c2410c', block: '#8e96a1' };

  function resize() {
    const dpr = window.devicePixelRatio || 1, w = cv.clientWidth;
    if (!w) return;
    W = w; cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); layout(); reseed();
  }
  function layout() {
    const n = M.nodes.length; if (!n || !W) { boxes = []; return; }
    const gap = Math.max(14, Math.min(44, W / n * 0.2)), bw = Math.min(220, (W - 2 - gap * (n - 1)) / n);
    const x0 = (W - (bw * n + gap * (n - 1))) / 2;
    boxes = M.nodes.map((nd, i) => ({ x: x0 + i * (bw + gap), y: BY, w: bw, h: BH, nd }));
  }
  function reseed() {
    if (boxes.length < 2) return;
    const xa = boxes[0].x + boxes[0].w / 2, xb = boxes[boxes.length - 1].x + boxes[boxes.length - 1].w / 2, y = BELT;
    blocks = []; drops = []; for (let x = xa; x < xb; x += 36) blocks.push({ x, y, bad: false, fall: 0 });
    seeded = true;
  }
  function set(m) { const n = M.nodes.length; M = m; layout(); if (!seeded || n !== m.nodes.length) reseed(); }
  function status(nd) {
    const l = nd.live;
    if (!l) return nd.mode === 'live' ? ['off', 'Live, waiting'] : ['off', 'Manual'];
    return l.status === 'alarm' ? ['bad', 'Alarm'] : l.status === 'warning' ? ['warn', 'Live, deviation'] : ['ok', 'Live, normal'];
  }
  function fit(s, maxW) { s = String(s); if (ctx.measureText(s).width <= maxW) return s; while (s.length > 1 && ctx.measureText(s + '…').width > maxW) s = s.slice(0, -1); return s.trimEnd() + '…'; }
  function wrap(text, x, y, maxW, lh, maxLines) {
    const words = String(text).split(/\s+/), lines = []; let line = '';
    for (const w of words) { const t = line ? line + ' ' + w : w; if (ctx.measureText(t).width > maxW && line) { lines.push(line); line = w; } else line = t; }
    lines.push(line);
    const out = lines.slice(0, maxLines);
    if (lines.length > maxLines) out[maxLines - 1] += ' ' + lines[maxLines];
    out.forEach((l, i) => ctx.fillText(fit(l, maxW), x, y + i * lh));
  }
  function frame(ts) {
    const dt = Math.min(0.05, (ts - last) / 1000 || 0); last = ts;
    if (!W || cv.offsetParent === null) { requestAnimationFrame(frame); return; }
    ctx.clearRect(0, 0, W, H);
    if (!boxes.length) { requestAnimationFrame(frame); return; }
    const alarm = M.nodes.some(n => n.live && n.live.status === 'alarm');
    const beltY = BELT, xa = boxes[0].x + boxes[0].w / 2, xb = boxes[boxes.length - 1].x + boxes[boxes.length - 1].w / 2;
    const pressBox = boxes.find(b => b.nd.kind === 'press') || boxes[Math.min(1, boxes.length - 1)];
    const speed = Math.max(0, M.speed) * (alarm ? 0.45 : 1);
    ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(xa, beltY + 4.5); ctx.lineTo(xb, beltY + 4.5);
    for (const b of boxes) { const cx = Math.round(b.x + b.w / 2) + 0.5; ctx.moveTo(cx, b.y + b.h); ctx.lineTo(cx, beltY + 4.5); }
    ctx.stroke();
    if (!still) {
      spawn += dt * speed;
      if (spawn > 0.75 && speed > 0.01) { spawn = 0; blocks.push({ x: xa, y: beltY, bad: null, fall: 0 }); }
      for (const b of blocks) {
        if (b.fall) { b.fall += dt; b.y += 70 * dt; continue; }
        b.x += 48 * speed * dt;
        if (b.bad === null && b.x > pressBox.x + pressBox.w / 2) b.bad = Math.random() < M.defect * 3;  // x3 so that a 2–7% rate is visible
        if (b.bad && b.x > pressBox.x + pressBox.w + 14) b.fall = 0.001;
      }
      blocks = blocks.filter(b => b.x < xb && b.y < H);
    }
    for (const b of blocks) { ctx.globalAlpha = b.fall ? Math.max(0, 1 - b.fall * 1.4) : 1; ctx.fillStyle = b.bad ? C.loss : C.block; ctx.fillRect(Math.round(b.x - 5), Math.round(b.y - 3), 10, 7); }
    ctx.globalAlpha = 1;
    ctx.textBaseline = 'top'; ctx.textAlign = 'left';
    for (const b of boxes) {
      const [st, label] = status(b.nd), x = Math.round(b.x) + 0.5, y = b.y + 0.5, tw = b.w - 18;
      ctx.fillStyle = st === 'bad' ? C.badSoft : '#fff'; ctx.fillRect(x, y, b.w, b.h);
      ctx.strokeStyle = st === 'bad' ? C.bad : C.line; ctx.lineWidth = st === 'bad' ? 2 : 1; ctx.strokeRect(x, y, b.w, b.h);
      ctx.fillStyle = st === 'off' ? C.line : C[st + 'Dot'] || C.bad; ctx.beginPath(); ctx.arc(x + 12, y + 14, 3.5, 0, 7); ctx.fill();
      ctx.fillStyle = st === 'off' ? C.muted : C[st]; ctx.font = `${st === 'off' ? 400 : 600} 11px ${FONT}`; ctx.fillText(fit(label, tw - 12), x + 20, y + 8);
      ctx.fillStyle = C.text; ctx.font = `600 12.5px ${FONT}`; wrap(b.nd.name, x + 9, y + 25, tw, 15, 2);
      const u = b.nd.util, l = b.nd.live;
      let sub = '';
      if (l && l.last && l.last.temperature_c != null) sub = `${nf(l.last.temperature_c, 1)} °C · ${nf(l.last.throughput_per_hour ?? 0, 0)} ${M.unit}/h`;
      else if (u && u.utilization != null) sub = `Load ${nf(u.utilization * 100, 0)}%` + (u.bottleneck ? ' · bottleneck' : '');
      else if (b.nd.sub) sub = b.nd.sub;
      else if (b.nd.power_kw) sub = `${nf(b.nd.power_kw, 0)} kW`;
      ctx.font = `11px ${FONT}`; ctx.fillStyle = C.muted; ctx.fillText(fit(sub, tw), x + 9, y + b.h - 18);
    }
    const maxL = Math.max(1, ...M.losses.map(l => l.amount)), floor = H - 4;
    ctx.textAlign = 'center';
    for (const l of M.losses) {
      const b = boxes.find(x => x.nd.id === l.node_id); if (!b) continue;
      const same = M.losses.filter(o => o.node_id === l.node_id), idx = same.indexOf(l), cx = b.x + b.w / 2;
      const acc = (accs[l.id] || 0) + dt * (0.5 + 2.2 * l.amount / maxL); accs[l.id] = acc;
      const y0 = BELT + 16 + same.length * 15;
      if (!still && acc > 1) { accs[l.id] = 0; drops.push({ x: cx + (idx - (same.length - 1) / 2) * 22, y: y0, y0, v: 12 }); }
      if (still) { ctx.fillStyle = C.loss; ctx.beginPath(); ctx.arc(cx + (idx - (same.length - 1) / 2) * 22, y0 + 10, 2.5, 0, 7); ctx.fill(); }
      ctx.fillStyle = C.loss; ctx.font = `600 11.5px ${FONT}`;
      ctx.fillText('−' + nf(Math.round(l.amount)) + ' ₸/mo', Math.max(52, Math.min(W - 52, cx)), BELT + 12 + idx * 15);
    }
    ctx.textAlign = 'left';
    for (const d of drops) {
      d.v += 120 * dt; d.y += d.v * dt;
      ctx.globalAlpha = Math.max(0, 1 - (d.y - d.y0) / (floor - d.y0)); ctx.fillStyle = C.loss; ctx.beginPath(); ctx.arc(d.x, d.y, 2.5, 0, 7); ctx.fill();
    }
    ctx.globalAlpha = 1;
    drops = drops.filter(d => d.y < floor);
    requestAnimationFrame(frame);
  }
  window.addEventListener('resize', resize);
  resize(); requestAnimationFrame(frame);
  return { set, resize };
})();

function syncLine() {
  const st = S.state; if (!st) return;
  const a = st.analysis, tw = st.twin, p = whatIfParams(), norm = tw.quality.defect_norm ?? 0;
  const util = Object.fromEntries((a.utilization || []).map(u => [u.node_id, u]));
  const liveNodes = (S.live && S.live.nodes) || {};
  const r = S.wiRes, pressLive = Object.values(liveNodes).find(n => n.last && n.last.defect_rate_pct != null);
  const losses = ((a.losses && a.losses.items) || []).filter(it => !(it.id === 'day_tariff' && p.night_cycles >= 1) && !(it.id === 'idle_preheat' && p.idle_preheat === false) &&
    !(it.id === 'excess_defects' && p.defect_rate != null && p.defect_rate <= norm + 1e-9)).map(it => ({ id: it.id, node_id: it.node_id, amount: it.amount }));
  const speed = r && r.baseline.output ? r.scenario.output / r.baseline.output : 1, total = losses.reduce((s, l) => s + l.amount, 0);
  const alarm = tw.nodes.some(n => liveNodes[n.id] && liveNodes[n.id].status === 'alarm'), anyLive = tw.nodes.some(n => liveNodes[n.id]);
  Line.set({
    nodes: tw.nodes.map((n, i) => ({ ...n, util: util[n.id], live: liveNodes[n.id],
      sub: n.kind !== 'storage' ? null : i === 0 ? (tw.costs.material ? `Materials ${nf(tw.costs.material)} ₸/${tw.product.unit}` : '')
        : (r ? `Good ${nf(r.scenario.good_output)} ${tw.product.unit}/mo` : '') })), losses, unit: tw.product.unit, speed,
    defect: pressLive ? pressLive.last.defect_rate_pct / 100 : r ? r.scenario.defect_rate : (a.economics ? a.economics.defect_rate : 0),
  });
  $('#lineTitle').textContent = tw.company || st.company.name;
  $('#lineState').innerHTML = (alarm ? '<span class="st bad">Alarm, line slowed</span> · ' : anyLive ? '<span class="st ok">Live</span> · ' : 'Manual data · ') +
    `scenario pace ${nf(speed * 100)}% · ` + (total > 0 ? `losing ${tg(total)} per month` : 'no losses in this scenario');
  const twin = $('#twin'), want = !(TWIN_ON[S.tab] && tw.nodes.length);
  if (twin.hidden !== want) { twin.hidden = want; Line.resize(); }
}

/* ---------------------------------------------------------------- start */

async function start() {
  try {
    await load(); setTab(TABS.includes(location.hash.slice(1)) ? location.hash.slice(1) : (localStorage.getItem('qt-seen') ? 'floor' : 'welcome'));
    await pollLive(); S.lastAlarm = ((S.live && S.live.alarms) || [])[0]?.id ?? null;
  } catch (e) {
    document.querySelectorAll('.view').forEach(v => { v.innerHTML = ''; });
    $('#view-losses').innerHTML = `<section id="loadError"><h1>Could not load the plant</h1><p>${esc(e.message)}</p><div><button class="btn primary" data-act="retry">Try again</button></div></section>`;
    document.querySelectorAll('.view').forEach(s => s.classList.toggle('active', s.id === 'view-losses'));
  }
}
start();
setInterval(pollLive, 1000);
