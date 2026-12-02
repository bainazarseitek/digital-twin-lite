/* Records the 2-minute demo video: Playwright drives the real app, macOS `say` narrates, ffmpeg assembles.
   Structure (hackathon guidance): problem → solution → demo (most of the time) → impact → how it was built.
   Usage, with the server running on BASE and the data-pack plant loaded:
     PW=<playwright dir> EXE=<chromium> BASE=http://localhost:8000 OUT=docs/demo.mp4 node scripts/demo_video.cjs
   Needs: uv (for edge-tts) or macOS `say`, ffmpeg, ffprobe. Every figure said aloud is one the app shows on screen. */
const { execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');
const { chromium } = require((process.env.PW || '.') + '/node_modules/playwright');
const BASE = process.env.BASE || 'http://localhost:8000';
const OUT = path.resolve(process.env.OUT || 'docs/demo.mp4');
const VOICE = process.env.VOICE || 'Samantha';
const WORK = fs.mkdtempSync('/tmp/qaztwin-demo-');
const W = 1280, H = 800;

const SCENES = [
  { say: 'Small plants in Kazakhstan run on Excel and paper. Losses show up weeks late, and a real digital twin costs millions. QazTwin Lite builds one in a minute, from the files a plant already has.',
    cap: 'The problem: SME plants run on Excel; digital twins cost millions',
    act: async p => { await p.waitForTimeout(6000); await p.click('.wel-card >> text=AstanaBetonProm'); } },
  { say: 'This is a sixteen person tile plant in Astana, as a 3D floor built from its spreadsheet and two machine passports. The red ring is the bottleneck.',
    cap: 'Built from one Excel file and two PDF passports',
    act: async p => { await drag(p, 260); } },
  { say: 'The press runs at eighty three percent. It loses seven hundred thirty thousand tenge a month to defects. Its inspection is five hours overdue, and the wear model gives it about fifteen hours to the vibration limit.',
    cap: 'Bottleneck, losses in tenge, predictive maintenance',
    act: async p => { await p.click('[data-f3=bottleneck]'); await p.waitForTimeout(1800); await scrollPanel(p, '.f3-pred'); } },
  { say: 'Is today better than yesterday? Defects jumped to seven percent five days ago, and the forecast says they stay there unless the mould is fixed.',
    cap: 'Trends, deltas and a 5-day forecast, each point linked to its rows',
    act: async p => { await p.click('[data-f3=trend][data-id=defect_rate]'); } },
  { say: 'Change the plant in plain words. A third shift would cost three point eight million tenge a month, because demand does not grow.',
    cap: 'Type a change; the engine prices it before anything is applied',
    act: async p => { await p.click('[data-f3=close]'); await typeSlow(p, '#f3Cmd', 'work 3 shifts'); await p.click('.f3-cmd button[type=submit]'); } },
  { say: 'Every figure comes from Python, never from the language model, with its formula and source cell. It matches the reference answer to the tenge: one million thirteen thousand a month.',
    cap: 'Losses: 1 013 791 ₸ a month, 0.00 % off the reference',
    act: async p => { await p.click('[data-cmd=cancel]').catch(() => {}); await p.click('#nav a[data-tab=losses]'); } },
  { say: 'Pro mode. Sensor readings stream in, the press overheats, and the floor shows the alarm, what it costs per hour, and the stop rule from the passport.',
    cap: 'Live: webhook stream → alarm in tenge per hour',
    act: async p => { await p.request.post(BASE + '/api/live/simulate', { data: { interval: 0.6, ticks: 30 } }); await p.click('#nav a[data-tab=floor]'); await p.waitForTimeout(3500); await p.click('[data-f3=bottleneck]'); } },
  { say: 'Seventeen industry templates and five demo plants. This water bottler has a different bottleneck: the filling line.',
    cap: 'Any industry: bakery, metal, bottling, brick, and more',
    act: async p => { await p.click('[data-f3=close]').catch(() => {}); await p.selectOption('#companySelect', 'demo-shymkent-su-beverages'); await p.waitForTimeout(2500); await p.click('[data-f3=bottleneck]'); } },
  { say: 'And an assistant to think with. It answers from the engine, and every number it says is checked before you see it.',
    cap: 'Plant assistant: every number verified against the engine',
    act: async p => { await p.selectOption('#companySelect', 'astana-beton-prom'); await p.waitForTimeout(1500); await p.click('#nav a[data-tab=advisor]'); await p.waitForTimeout(800); await p.click('text=Which machine needs service first?'); } },
  { say: 'Built today with Claude Code: thirty one research agents, a test hook, an independent auditor, and end to end tests that caught the bugs Claude made. QazTwin Lite: see your plant, fix the money.',
    cap: 'Built with Claude Code · 61 tests · end-to-end user test',
    act: async p => { await p.click('#nav a[data-tab=floor]'); await p.waitForTimeout(500); await p.click('[data-f3=overview]'); } },
];

async function drag(p, dx) {
  const x = W / 2, y = H / 2 + 60;
  await p.mouse.move(x, y); await p.mouse.down();
  for (let i = 0; i <= 30; i++) { await p.mouse.move(x + dx * i / 30, y - 10 * i / 30); await p.waitForTimeout(40); }
  await p.mouse.up();
}
async function scrollPanel(p, sel) { await p.evaluate(s => { const el = document.querySelector(s); if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' }); }, sel); }
async function typeSlow(p, sel, text) { await p.click(sel); await p.keyboard.type(text, { delay: 70 }); }
const dur = f => parseFloat(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).toString());

(async () => {
  // 1. narration per scene. AUDIO=<one recorded file> CUTS=<seconds between scenes, comma-separated> uses a human or
  //    ElevenLabs recording cut at its pauses; otherwise each line is synthesised.
  if (process.env.AUDIO) {
    const cuts = [0, ...process.env.CUTS.split(',').map(Number), dur(process.env.AUDIO)];
    if (cuts.length !== SCENES.length + 1) throw new Error(`CUTS needs ${SCENES.length - 1} values`);
    SCENES.forEach((s, i) => {
      s.audio = path.join(WORK, `r${i}.wav`);
      execFileSync('ffmpeg', ['-loglevel', 'error', '-y', '-i', process.env.AUDIO, '-ss', String(cuts[i]), '-to', String(cuts[i + 1]), s.audio]);
      s.len = dur(s.audio);
    });
  } else SCENES.forEach((s, i) => {
    // Microsoft neural voice through edge-tts (free, no key; only the narration text is sent); macOS `say` as fallback
    try {
      s.audio = path.join(WORK, `s${i}.mp3`);
      execFileSync('uvx', ['edge-tts', '--voice', process.env.EDGE_VOICE || 'en-US-AndrewMultilingualNeural', '--rate=+4%',
        '--text', s.say, '--write-media', s.audio], { stdio: 'ignore' });
    } catch (e) {
      s.audio = path.join(WORK, `s${i}.aiff`);
      execFileSync('say', ['-v', VOICE, '-r', '178', '-o', s.audio, s.say]);
    }
    s.len = dur(s.audio);
  });
  console.log('narration', SCENES.reduce((a, s) => a + s.len + 0.6, 0).toFixed(1), 's');

  // 2. drive the app and record
  await fetch(BASE + '/api/live/reset', { method: 'POST' }).catch(() => {});
  await fetch(BASE + '/api/company/select', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: 'astana-beton-prom' }) });
  const b = await chromium.launch({ ...(process.env.EXE ? { executablePath: process.env.EXE } : {}), args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const ctx = await b.newContext({ viewport: { width: W, height: H }, recordVideo: { dir: WORK, size: { width: W, height: H } } });
  const p = await ctx.newPage();
  const t0 = Date.now();
  await p.goto(BASE + '/#welcome'); await p.waitForSelector('.wel-card', { timeout: 20000 }); await p.waitForTimeout(1000);
  await p.addStyleTag({ content: `#demoCap{position:fixed;left:50%;bottom:92px;transform:translateX(-50%);z-index:99;background:rgba(20,22,26,.88);color:#fff;
    font:600 17px/1.35 -apple-system,system-ui,sans-serif;padding:.55rem 1rem;border-radius:8px;max-width:80%;text-align:center;pointer-events:none}` });
  const starts = [];
  for (const s of SCENES) {
    starts.push((Date.now() - t0) / 1000);
    await p.evaluate(c => { let d = document.getElementById('demoCap'); if (!d) { d = document.createElement('div'); d.id = 'demoCap'; document.body.appendChild(d); } d.textContent = c; }, s.cap);
    const t = Date.now();
    try { await s.act(p); } catch (e) { console.log('scene action failed:', e.message.split('\n')[0]); }
    const left = s.len * 1000 + 600 - (Date.now() - t);
    if (left > 0) await p.waitForTimeout(left);
  }
  await p.waitForTimeout(800);
  const video = await p.video().path();
  await ctx.close(); await b.close();

  // 3. narration placed at each scene's start, muxed with the screen recording
  const inputs = ['-y', '-i', video], filters = [];
  SCENES.forEach((s, i) => { inputs.push('-i', s.audio); filters.push(`[${i + 1}:a]adelay=${Math.round(starts[i] * 1000)}|${Math.round(starts[i] * 1000)}[a${i}]`); });
  const mix = filters.join(';') + ';' + SCENES.map((_, i) => `[a${i}]`).join('') + `amix=inputs=${SCENES.length}:normalize=0[aout]`;
  execFileSync('ffmpeg', [...inputs, '-filter_complex', mix, '-map', '0:v', '-map', '[aout]', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
    '-preset', 'veryfast', '-crf', '26', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', '-shortest', OUT], { stdio: 'inherit' });
  console.log('wrote', OUT, (fs.statSync(OUT).size / 1e6).toFixed(1), 'MB,', dur(OUT).toFixed(1), 's');
})();
