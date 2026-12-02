/* The shop floor in 3D: every stage of the chain as a machine you can orbit around, click and inspect.
   Nothing here computes a business number: utilisation, losses, alarms and readings come from the server
   (engine.py / live.py) via window.QT; this file only places, animates and labels them. */
import * as THREE from './vendor/three.module.js';
import { OrbitControls } from './vendor/OrbitControls.js';
import { RoomEnvironment } from './vendor/RoomEnvironment.js';

const QT = window.QT;
const SPACING = 11, BELT_Y = 0.9;
const COL = { floor: 0xd5d9de, body: 0x8a96a3, dark: 0x3d4650, accent: 0xf2b134, steel: 0xb8c0c8,
  ok: 0x2f9e6b, warn: 0xe0a100, bad: 0xd43f3a, tile: 0x9c8f80, defect: 0xd43f3a };

let renderer, scene, camera, controls, host, labels, panel, raycaster, pointer, clock;
let machines = [], belts = [], tiles = [], coins = [], people = [], key = '', selected = null, fly = null;
const keys = new Set();

function mat(color, extra = {}) {
  const steel = color === COL.steel || color === COL.dark;  // bare metal reads as metal: low roughness, reflective
  return new THREE.MeshStandardMaterial({ color, roughness: steel ? 0.38 : 0.55, metalness: steel ? 0.75 : 0.2, ...extra });
}
function canvasTex(w, h, draw, repeat) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...repeat); }
  return t;
}
function concrete(ctx, w, h) {  // polished concrete: mottled grey, fine speckle, saw-cut slab joints
  ctx.fillStyle = '#b9bdc0'; ctx.fillRect(0, 0, w, h);
  for (let i = 0; i < 900; i++) { const r = 6 + Math.random() * 40; ctx.fillStyle = `rgba(${Math.random() < .5 ? '255,255,255' : '60,64,70'},${0.02 + Math.random() * 0.04})`; ctx.beginPath(); ctx.arc(Math.random() * w, Math.random() * h, r, 0, 7); ctx.fill(); }
  for (let i = 0; i < 9000; i++) { ctx.fillStyle = `rgba(40,40,40,${Math.random() * 0.25})`; ctx.fillRect(Math.random() * w, Math.random() * h, 1, 1); }
  ctx.strokeStyle = 'rgba(70,74,80,.55)'; ctx.lineWidth = 2; ctx.strokeRect(1, 1, w - 2, h - 2);
}
function cladding(ctx, w, h) {  // corrugated wall panels
  const g = ctx.createLinearGradient(0, 0, 16, 0); g.addColorStop(0, '#d7dce1'); g.addColorStop(.5, '#eef1f4'); g.addColorStop(1, '#c9ced4');
  ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
}
function box(w, h, d, color, x = 0, y = 0, z = 0) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), typeof color === 'number' ? mat(color) : color);
  m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; return m;
}
function cyl(rt, rb, h, color, x = 0, y = 0, z = 0, seg = 24) {
  const m = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg), typeof color === 'number' ? mat(color) : color);
  m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; return m;
}

/* ------------------------------------------------------------------ machine models, one per stage kind */

const BUILD = {
  storage(g, n, i, last) {
    if (!last) {  // raw materials: sand and gravel piles, a cement silo
      for (const [x, z, r, c] of [[-1.8, -1.2, 1.5, 0xc9a66b], [1.2, -1.6, 1.2, 0x9a9488], [-0.6, 1.6, 1.1, 0xb8a27a]]) {
        const p = new THREE.Mesh(new THREE.ConeGeometry(r, r * 1.1, 20), mat(c, { roughness: 1 }));
        p.position.set(x, r * 0.55, z); p.castShadow = p.receiveShadow = true; g.add(p);
      }
      g.add(cyl(1, 1, 4.5, COL.steel, 2.2, 3.4, 1.4), cyl(1, 0.25, 1.2, COL.steel, 2.2, 0.6, 1.4));
      for (const dx of [-0.7, 0.7]) for (const dz of [-0.7, 0.7]) g.add(box(0.12, 1.2, 0.12, COL.dark, 2.2 + dx, 0.6, 1.4 + dz));
    } else {  // finished goods: racks of pallets
      for (const z of [-1.6, 1.6]) {
        for (const y of [0.05, 1.5, 2.95]) g.add(box(5, 0.1, 1.6, COL.accent, 0, y, z));
        for (const x of [-2.45, 2.45]) g.add(box(0.12, 4.2, 1.6, 0x2b6cb0, x, 2.1, z));
        for (const y of [0.1, 1.55]) for (const x of [-1.6, 0, 1.6]) g.add(box(1.2, 0.9, 1.2, COL.tile, x, y + 0.5, z));
      }
    }
    return {};
  },
  mixer(g) {
    g.add(box(3.6, 0.4, 3.6, COL.dark, 0, 0.2, 0));
    for (const dx of [-1.5, 1.5]) for (const dz of [-1.5, 1.5]) g.add(box(0.2, 3, 0.2, COL.dark, dx, 1.9, dz));
    g.add(box(3.6, 0.3, 3.6, COL.accent, 0, 3.4, 0));
    const drum = cyl(1.4, 1.4, 1.8, COL.steel, 0, 4.6, 0, 20); g.add(drum);
    g.add(cyl(1.4, 0.4, 1.2, COL.steel, 0, 2.7, 0));
    const paddle = box(2.4, 0.15, 0.25, COL.dark, 0, 5.6, 0); g.add(paddle);
    g.add(cyl(0.9, 0.9, 3, COL.steel, -2.6, 5, -1.2), cyl(0.9, 0.2, 1, COL.steel, -2.6, 3, -1.2));
    return { spin: paddle };
  },
  press(g) {
    g.add(box(4, 0.5, 3, COL.dark, 0, 0.25, 0));
    for (const dx of [-1.6, 1.6]) g.add(box(0.5, 5, 0.6, 0x2b6cb0, dx, 2.75, 0));
    g.add(box(4, 0.7, 1.4, 0x2b6cb0, 0, 5.4, 0));
    g.add(box(2.8, 0.3, 2.2, COL.steel, 0, 1.3, 0));  // mould table
    const head = new THREE.Group();
    head.add(box(2.8, 0.6, 1.6, COL.accent, 0, 0, 0), cyl(0.25, 0.25, 2, COL.steel, 0, 1.3, 0));
    head.position.y = 3.2; g.add(head);
    g.add(box(1.2, 1.6, 1, COL.body, 2.8, 0.8, 1));  // hydraulic unit
    return { piston: head };
  },
  steam(g) {
    const shell = box(7, 3.2, 3.6, 0x9aa6b1, 0, 1.6, 0); g.add(shell);
    g.add(box(0.15, 2.8, 3.2, COL.dark, 3.55, 1.5, 0));
    for (let x = -3; x <= 3; x += 1.5) g.add(box(0.1, 3.3, 3.7, COL.steel, x, 1.65, 0));
    g.add(cyl(0.2, 0.2, 2, COL.steel, -2.6, 4.2, 1));
    return { steam: new THREE.Vector3(-2.6, 5.2, 1), shell };
  },
  packaging(g) {
    g.add(cyl(1.6, 1.6, 0.3, COL.dark, 0, 0.15, 0));
    const turn = new THREE.Group();
    turn.add(box(1.8, 0.2, 1.8, 0xa47a4a, 0, 0.4, 0), box(1.5, 1.4, 1.5, COL.tile, 0, 1.2, 0));
    g.add(turn);
    g.add(box(0.3, 3.6, 0.3, COL.accent, 2, 1.8, 0), box(0.5, 0.6, 0.6, COL.steel, 1.8, 2, 0));
    return { spin: turn };
  },
  tank(g) {
    for (const [x, z, r, h] of [[-1.2, -0.6, 1.3, 5], [1.5, 0.8, 1.1, 4.2]]) {
      g.add(cyl(r, r, h, COL.steel, x, h / 2 + 0.6, z), cyl(r, 0.3, 0.6, COL.steel, x, 0.3, z));
      g.add(new THREE.Mesh(new THREE.SphereGeometry(r, 20, 10, 0, Math.PI * 2, 0, Math.PI / 2), mat(COL.steel)).translateX(x).translateY(h + 0.6).translateZ(z));
      g.add(box(0.15, h, 0.15, COL.accent, x + r, h / 2 + 0.6, z));  // ladder
    }
    g.add(cyl(0.15, 0.15, 2.6, COL.dark, 0.15, 1.2, 0.1).rotateZ(Math.PI / 2));  // pipe
    return {};
  },
  cutter(g) {
    g.add(box(5, 0.9, 3, COL.dark, 0, 0.45, 0), box(4.8, 0.08, 2.8, COL.steel, 0, 0.94, 0));
    const gantry = new THREE.Group();
    gantry.add(box(0.3, 1.6, 0.3, COL.accent, 0, 1.6, -1.6), box(0.3, 1.6, 0.3, COL.accent, 0, 1.6, 1.6), box(0.4, 0.4, 3.6, COL.accent, 0, 2.5, 0));
    const torch = box(0.3, 0.8, 0.3, COL.bad, 0, 1.9, 0); gantry.add(torch);
    g.add(gantry);
    return { gantry, torch };
  },
  welder(g) {
    g.add(box(3.4, 1, 2, COL.dark, 0, 0.5, 0), box(1.6, 0.5, 1.2, COL.steel, 0, 1.25, 0));
    const arm = new THREE.Group();
    arm.add(cyl(0.4, 0.5, 0.6, COL.accent, 0, 0.3, 0), box(0.35, 2.2, 0.35, COL.accent, 0, 1.4, 0), box(1.8, 0.3, 0.3, COL.accent, 0.8, 2.5, 0));
    arm.position.set(-1.8, 0, -0.8); g.add(arm);
    const spark = new THREE.PointLight(0x9fd8ff, 0, 6); spark.position.set(0, 1.8, 0); g.add(spark);
    return { arm, spark };
  },
  mill(g) {
    g.add(box(3.2, 2.4, 2.4, 0x2b6cb0, 0, 1.2, 0), box(3.4, 0.3, 2.6, COL.accent, 0, 2.5, 0));
    g.add(new THREE.Mesh(new THREE.ConeGeometry(1.2, 1.6, 4, 1, true), mat(COL.steel, { side: THREE.DoubleSide })).rotateX(Math.PI).translateY(-3.5));
    const roll = cyl(0.5, 0.5, 2.6, COL.steel, 0, 1.4, 1.3).rotateX(Math.PI / 2); g.add(roll);
    g.add(cyl(0.12, 0.12, 4, COL.steel, -1.2, 4.6, 0));
    return { roll };
  },
  extruder(g) {
    g.add(box(6, 0.8, 1.4, COL.dark, 0, 0.4, 0));
    g.add(cyl(0.5, 0.5, 5, 0x2b6cb0, 0.4, 1.4, 0).rotateZ(Math.PI / 2));
    for (let x = -1.6; x <= 2.4; x += 0.8) g.add(cyl(0.6, 0.6, 0.25, COL.bad, x, 1.4, 0).rotateZ(Math.PI / 2));  // heater bands
    g.add(new THREE.Mesh(new THREE.ConeGeometry(0.9, 1.4, 16), mat(COL.steel)).translateX(-1.6).translateY(2.7));
    const screw = cyl(0.25, 0.25, 0.6, COL.accent, 3.2, 1.4, 0).rotateZ(Math.PI / 2); g.add(screw);
    return { roll: screw };
  },
  filler(g) {
    g.add(box(3.6, 1, 2.4, COL.steel, 0, 0.5, 0));
    const carousel = new THREE.Group();
    carousel.add(cyl(1.1, 1.1, 0.2, COL.dark, 0, 0, 0));
    for (let k = 0; k < 10; k++) { const a = k / 10 * Math.PI * 2; carousel.add(cyl(0.14, 0.14, 0.7, 0x5aa9e6, Math.cos(a) * 0.9, 0.45, Math.sin(a) * 0.9)); }
    carousel.position.y = 1.1; g.add(carousel);
    g.add(cyl(0.12, 0.12, 2, COL.dark, 0, 2.6, 0), cyl(1.2, 1.2, 0.5, COL.steel, 0, 3.7, 0));
    return { spin: carousel };
  },
  sewing(g) {
    for (const z of [-1.2, 1.2]) for (const x of [-1.6, 0, 1.6]) {
      g.add(box(1.2, 0.08, 0.8, 0xcfd6dd, x, 0.9, z), box(0.08, 0.9, 0.08, COL.dark, x - 0.5, 0.45, z), box(0.08, 0.9, 0.08, COL.dark, x + 0.5, 0.45, z));
      g.add(box(0.5, 0.45, 0.25, 0xf4f6f8, x, 1.15, z), box(0.08, 0.3, 0.08, COL.dark, x + 0.15, 1.05, z));
    }
    return {};
  },
  generic(g) { g.add(box(4, 2.6, 3, COL.body, 0, 1.3, 0), box(4.1, 0.3, 3.1, COL.accent, 0, 2.7, 0)); return {}; },
};

/* ------------------------------------------------------------------ data from the server */

function info(n) {
  const st = QT.S.state, a = st && st.analysis, live = QT.S.live && QT.S.live.nodes && QT.S.live.nodes[n.id];
  const util = a && (a.utilization || []).find(u => u.node_id === n.id);
  const losses = a && a.losses ? (a.losses.items || []).filter(l => l.node_id === n.id || l.node_kind === n.kind) : [];
  const recs = a ? (a.recommendations || []).filter(r => r.node_id === n.id) : [];
  const maint = a && a.maintenance && a.maintenance.node_id === n.id ? a.maintenance : null;
  return { util, losses, recs, maint, live, lossTotal: losses.reduce((s, l) => s + (l.amount || 0), 0) };
}

function statusOf(d) {
  if (d.live && d.live.status === 'alarm') return 'alarm';
  if (d.util && d.util.bottleneck) return 'bottleneck';
  if (d.lossTotal > 0) return 'loss';
  return 'ok';
}

/* ------------------------------------------------------------------ scene */

function init() {
  host = document.getElementById('floor3d');
  if (!host || renderer) return;
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true });
  } catch (e) {
    host.innerHTML = '<p class="muted pad">3D needs WebGL, which this browser has turned off. The other screens work without it.</p>';
    return;
  }
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio));
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  host.querySelector('.f3-canvas').appendChild(renderer.domElement);
  labels = host.querySelector('.f3-labels'); panel = host.querySelector('.f3-panel');
  scene = new THREE.Scene(); scene.background = new THREE.Color(0xdfe4e9); scene.fog = new THREE.Fog(0xdfe4e9, 80, 170);
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;  // soft studio reflections on metal
  camera = new THREE.PerspectiveCamera(42, 2, 0.1, 400);
  controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true; controls.maxPolarAngle = Math.PI * 0.47; controls.minDistance = 6; controls.maxDistance = 90;
  scene.add(new THREE.HemisphereLight(0xfff6ea, 0x6c7783, 0.7));
  const sun = new THREE.DirectionalLight(0xfff1dc, 2.4);
  sun.position.set(20, 40, 25); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -60, right: 60, top: 30, bottom: -30, far: 120 });
  scene.add(sun);
  raycaster = new THREE.Raycaster(); pointer = new THREE.Vector2(); clock = new THREE.Clock();
  renderer.domElement.addEventListener('pointerdown', e => { pointer.down = [e.clientX, e.clientY]; });
  renderer.domElement.addEventListener('pointerup', onClick);
  renderer.domElement.addEventListener('pointermove', onHover);
  host.addEventListener('keydown', e => { if (/^(w|a|s|d|arrow\w+)$/i.test(e.key)) { keys.add(e.key.toLowerCase()); e.preventDefault(); } });
  host.addEventListener('keyup', e => keys.delete(e.key.toLowerCase()));
  host.addEventListener('blur', () => keys.clear(), true);
  host.addEventListener('click', e => {
    const b = e.target.closest('[data-f3]'); if (!b) return;
    if (b.dataset.f3 === 'overview') { select(null); overview(); }
    else if (b.dataset.f3 === 'bottleneck') { const m = machines.find(m => statusOf(info(m.node)) === 'alarm') || machines.find(m => statusOf(info(m.node)) === 'bottleneck'); if (m) select(m); }
    else if (b.dataset.f3 === 'close') select(null);
    else if (b.dataset.f3 === 'newco') document.getElementById('newCompanyBtn').click();
    else if (b.dataset.f3 === 'trend') { select(null); selected = 'trend:' + b.dataset.id; panel.innerHTML = trendPanel(b.dataset.id); panel.hidden = false; }
    else if (b.dataset.f3 === 'plan') { select(null); selected = 'plan'; panel.innerHTML = planHtml(); panel.hidden = false; }
    else if (b.dataset.f3 === 'tab') QT.setTab(b.dataset.tab);
    else if (b.dataset.f3 === 'machine') { const m = machines.find(m => m.node.id === b.dataset.id); if (m) select(m); }
  });
  const form = host.querySelector('.f3-cmd'), out = host.querySelector('.f3-cmd-out');
  form.addEventListener('keydown', e => e.stopPropagation());  // typing must not walk the camera
  form.addEventListener('submit', async e => {
    e.preventDefault();
    const text = form.querySelector('input').value.trim(); if (!text) return;
    try { proposal = await QT.api('/api/twin/command', { method: 'POST', body: { text } }); } catch (err) { QT.toast(err.message, true); return; }
    out.innerHTML = proposalHtml(proposal); out.hidden = false;
  });
  out.addEventListener('click', async e => {
    const b = e.target.closest('[data-cmd]'); if (!b) return;
    if (b.dataset.cmd === 'cancel') { out.hidden = true; proposal = null; return; }
    if (b.dataset.cmd === 'whatif') { QT.setTab('whatif'); return; }
    if (b.dataset.cmd === 'apply' && proposal && proposal.nodes) {
      const nodes = proposal.nodes.map(n => ({ id: n.id || undefined, name: n.name, kind: n.kind, power_kw: n.power_kw, throughput: n.throughput, unit: n.unit, mode: n.mode, note: n.note }));
      try { await QT.api('/api/twin/nodes', { method: 'PUT', body: { nodes, company: QT.S.companies.active } }); } catch (err) { QT.toast(err.message, true); return; }
      out.hidden = true; proposal = null; form.querySelector('input').value = '';
      await QT.reload(); QT.toast('The line was changed. Every figure was recalculated by the engine.');
    }
  });
  panel.addEventListener('input', e => {
    const id = e.target.dataset.speed; if (!id) return;
    speeds[id] = +e.target.value;
    const b = e.target.parentElement.querySelector('b'); if (b) b.textContent = e.target.value + '%';
    clearTimeout(lineTimer); lineTimer = setTimeout(refreshLine, 120);
  });
  new ResizeObserver(resize).observe(host);
  renderer.setAnimationLoop(tick);
}

function clearScene() {
  for (const o of [...machines.map(m => m.group), ...belts.map(b => b.group), ...tiles.map(t => t.mesh), ...coins.map(c => c.sprite), ...(scene.userData.static || [])]) scene.remove(o);
  machines = []; belts = []; tiles = []; coins = []; labels.innerHTML = ''; scene.userData.static = [];
}

function build(nodes) {
  clearScene();
  const len = (nodes.length - 1) * SPACING, x0 = -len / 2, add = o => { scene.add(o); scene.userData.static.push(o); };
  const W = len + 40, D = 36;
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(W, D), new THREE.MeshStandardMaterial({
    map: canvasTex(512, 512, concrete, [W / 6, D / 6]), roughness: 0.42, metalness: 0.05 }));
  floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; add(floor);
  const aisle = new THREE.Mesh(new THREE.PlaneGeometry(len + 14, 5), new THREE.MeshStandardMaterial({ color: 0x4f8a6b, roughness: 0.35 }));
  aisle.rotation.x = -Math.PI / 2; aisle.position.set(0, 0.012, 9.5); aisle.receiveShadow = true; add(aisle);  // green epoxy walkway
  for (const z of [-6.2, 6.2, 7, 12]) add(box(len + 14, 0.02, 0.2, COL.accent, 0, 0.02, z));  // safety lines
  const wallMat = new THREE.MeshStandardMaterial({ map: canvasTex(64, 64, cladding, [W / 0.9, 1]), roughness: 0.5, metalness: 0.35 });
  add(box(W, 9, 0.3, wallMat, 0, 4.5, -D / 2));  // back wall
  for (const x of [-W / 2, W / 2]) add(box(0.3, 9, D, wallMat, x, 4.5, 0));  // side walls
  const glass = new THREE.MeshStandardMaterial({ color: 0xcfe8ff, emissive: 0xbfdcff, emissiveIntensity: 0.6, roughness: 0.1 });
  for (let x = -W / 2 + 4; x < W / 2 - 2; x += 6) add(box(4, 1.6, 0.1, glass, x, 7.2, -D / 2 + 0.2));  // clerestory windows
  const beam = mat(0x2d5d8c, { metalness: 0.6, roughness: 0.45 });
  for (let x = -W / 2 + 2; x <= W / 2 - 2; x += SPACING) {  // steel portal frame columns along the back wall
    add(box(0.5, 9, 0.5, beam, x, 4.5, -D / 2 + 0.6)); add(box(0.9, 0.12, 0.6, beam, x, 0.06, -D / 2 + 0.6));
  }
  add(box(W, 0.5, 0.5, beam, 0, 8.6, -D / 2 + 0.6));  // crane rail
  const crane = new THREE.Group(); crane.add(box(1.2, 0.7, 14, COL.accent, 0, 8.1, -D / 2 + 7.5), box(0.8, 0.8, 0.8, COL.dark, 0, 7.5, -D / 2 + 6));
  add(crane); scene.userData.crane = { g: crane, span: len / 2 + 4 };
  people = []; scene.userData.people = people;
  const vest = mat(0xff7a1a, { roughness: 0.6 }), skin = mat(0xd9a07a, { roughness: 0.8 }), helmet = mat(0xf5d02c, { roughness: 0.4 });
  const person = (x, z, walk) => {
    const g = new THREE.Group();
    g.add(box(0.5, 0.8, 0.28, mat(0x2e3a4c), 0, 0.4, 0), box(0.55, 0.7, 0.32, vest, 0, 1.15, 0));
    g.add(new THREE.Mesh(new THREE.SphereGeometry(0.17, 16, 12), skin).translateY(1.65), new THREE.Mesh(new THREE.SphereGeometry(0.2, 16, 8, 0, Math.PI * 2, 0, Math.PI / 2), helmet).translateY(1.72));
    g.traverse(o => { o.castShadow = true; }); g.position.set(x, 0, z); add(g); people.push({ g, walk, x0: x, phase: Math.random() * 6 });
  };
  const lift = new THREE.Group();  // forklift with a pallet, driving the aisle
  lift.add(box(1.6, 0.9, 1.1, COL.accent, 0, 0.75, 0), box(0.1, 2.2, 1, COL.dark, 0.9, 1.4, 0), box(1.1, 0.12, 1, 0xa47a4a, 1.5, 0.45, 0), box(0.9, 0.7, 0.9, COL.tile, 1.5, 0.85, 0));
  lift.add(box(0.06, 1.1, 0.06, COL.dark, -0.5, 1.75, 0.45), box(0.06, 1.1, 0.06, COL.dark, -0.5, 1.75, -0.45), box(1.2, 0.06, 1.0, COL.dark, -0.2, 2.3, 0));
  for (const [x, z] of [[-0.5, 0.55], [0.5, 0.55], [-0.5, -0.55], [0.5, -0.55]]) lift.add(cyl(0.3, 0.3, 0.2, 0x1f2329, x, 0.3, z).rotateX(Math.PI / 2));
  lift.traverse(o => { o.castShadow = true; }); lift.position.set(-len / 2, 0, 9.5); add(lift); scene.userData.lift = { g: lift, span: len / 2 + 6 };
  scene.userData.person = person;
  nodes.forEach((n, i) => {
    const g = new THREE.Group(); g.position.set(x0 + i * SPACING, 0, 0);
    const kind = BUILD[n.kind] ? n.kind : 'generic';
    const parts = BUILD[kind](g, n, i, i > 0);
    const ring = new THREE.Mesh(new THREE.RingGeometry(3.9, 4.4, 48), new THREE.MeshBasicMaterial({ color: COL.ok, transparent: true, opacity: 0.85 }));
    ring.rotation.x = -Math.PI / 2; ring.position.y = 0.03; g.add(ring);
    const pad = new THREE.Mesh(new THREE.CircleGeometry(3.9, 48), new THREE.MeshBasicMaterial({ color: COL.ok, transparent: true, opacity: 0.12 }));
    pad.rotation.x = -Math.PI / 2; pad.position.y = 0.02; g.add(pad);
    const beacon = cyl(0.25, 0.25, 0.4, new THREE.MeshStandardMaterial({ color: COL.bad, emissive: COL.bad, emissiveIntensity: 0 }), 0, 7, 0);
    beacon.visible = false; g.add(beacon);
    g.traverse(o => { o.userData.machine = n.id; });
    scene.add(g);
    const el = document.createElement('button');
    el.type = 'button'; el.className = 'f3-tag'; el.dataset.f3 = 'machine'; el.dataset.id = n.id;
    labels.appendChild(el);
    machines.push({ node: n, group: g, parts, ring, pad, beacon, el, top: { mixer: 7.4, press: 6.6, tank: 7, cutter: 3.6, welder: 3.6, filler: 4.6, extruder: 3.6, sewing: 2.6, mill: 6 }[kind] || 5.4, phase: Math.random() * 6 });
  });
  machines.forEach((m, i) => { if (m.node.kind !== 'storage') scene.userData.person(m.group.position.x + 1.5, 3.6, false); });
  scene.userData.person(-len / 2 + 3, 8.4, true); scene.userData.person(len / 4, 10.6, true);
  for (let i = 0; i < nodes.length - 1; i++) {  // conveyors between stages
    const a = x0 + i * SPACING + 2.6, b = x0 + (i + 1) * SPACING - 2.6, g = new THREE.Group();
    g.add(box(b - a, 0.18, 1.3, COL.dark, (a + b) / 2, BELT_Y, 0));
    for (let x = a + 0.5; x < b; x += 1.6) for (const z of [-0.55, 0.55]) g.add(box(0.1, BELT_Y, 0.1, COL.steel, x, BELT_Y / 2, z));
    scene.add(g); belts.push({ group: g, a, b, i, next: 0 });
  }
  overview(true);
  update();
}

/* ------------------------------------------------------------------ update from new data */

let lastState = null, maint = null, maintAt = 0, proposal = null, trend = null, trendKey = '', line = null, lineBase = null;
const speeds = {};
let lineTimer;
async function refreshLine() {
  try {
    line = await QT.api('/api/line', { method: 'POST', body: { speeds } });
    if (!Object.keys(speeds).length) lineBase = line;
  } catch (e) { line = null; }
  if (selected && typeof selected === 'object') { const el = panel.querySelector('.f3-line'); if (el) el.innerHTML = lineHtml(selected.node.id); }
}
function lineHtml(id) {
  if (!line || !line.available) return '';
  const st = line.stages.find(x => x.node_id === id), f = QT.fmt, e = QT.esc, u = e(line.unit);
  const max = Math.max(...line.stages.map(x => x.rate));
  let h = '<h4>Speed and line balance</h4>';
  if (st) h += `<label class="f3-speed">Speed <b class="num">${f.lim(st.speed_pct)}%</b> of rated
      <input type="range" min="30" max="130" step="5" value="${st.speed_pct}" data-speed="${e(id)}" aria-label="Speed of ${e(st.name)}, percent of rated"></label>
    <table class="f3-t"><tr><th>Rate</th><td class="num">${f.lim(st.rate)} ${u}/h</td></tr>
      <tr><th>Time for one ${u}</th><td class="num">${f.nf(st.seconds_per_unit, 1)} s</td></tr>
      <tr><th>Load at today’s output</th><td class="num">${st.load == null ? '—' : f.pct(st.load, 0)}</td></tr></table>
    <p class="src">${e(st.basis)}</p>`;
  else h += '<p class="muted">This stage has no rate in the product’s units, so it does not limit the line in the model.</p>';
  h += `<div class="f3-bars">${line.stages.map(x => `<div class="f3-bar-row${x.limiting ? ' lim' : ''}"><span>${e(x.name)}</span>
      <i style="width:${(x.rate / max * 100).toFixed(1)}%"></i><b class="num">${f.lim(x.rate)}</b></div>`).join('')}</div>
    <p><b>The line runs at ${f.lim(line.line_rate)} ${u}/h, limited by ${e(line.limiting)}.</b>
      ${line.next_limit ? `Speed it up and ${e(line.next_limit)} limits next, at ${f.lim(line.next_limit_rate)} ${u}/h.` : ''}</p>
    <p>Capacity ${f.lim(line.capacity_day)} ${u}/day against ${f.lim(line.demand_day)} made${line.headroom_pct != null ? `: ${line.headroom_pct >= 0 ? f.pct(line.headroom_pct, 0) + ' headroom' : 'short by ' + f.pct(-line.headroom_pct, 0)}` : ''}.
      ${lineBase && line.capacity_day !== lineBase.capacity_day ? `Was ${f.lim(lineBase.capacity_day)} ${u}/day at rated speeds.` : ''}</p>
    <p class="src">${e(line.formula)}. More capacity earns money only if there is demand for it: try “output +15%” below.</p>`;
  return h;
}

async function refreshTrends() {
  const k = QT.S.companies && QT.S.companies.active + JSON.stringify(QT.S.state.twin.nodes.length);
  if (k === trendKey) return; trendKey = k;
  try { const r = await fetch('/api/trends'); trend = r.ok ? await r.json() : null; } catch (e) { trend = null; }
  renderTrends();
}
const fmtT = (s, v) => s.id === 'defect_rate' ? QT.fmt.pct(v, 1) : s.id === 'kwh_per_unit' ? QT.fmt.nf(v, 2) : QT.fmt.nf(v, 0);
function spark(s, w, h, big) {  // history solid, forecast dashed; both on one scale
  const v = s.points.map(p => p.value), fc = (s.forecast && s.forecast.values) || [];
  const all = v.concat(fc), lo = Math.min(...all), hi = Math.max(...all), n = all.length;
  const x = i => 4 + i * (w - 8) / (n - 1), y = val => h - 4 - (hi > lo ? (val - lo) / (hi - lo) : 0.5) * (h - 8);
  const d = v.map((val, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(val).toFixed(1)}`).join('');
  const f = fc.length ? `M${x(v.length - 1).toFixed(1)},${y(v[v.length - 1]).toFixed(1)}` + fc.map((val, k) => `L${x(v.length + k).toFixed(1)},${y(val).toFixed(1)}`).join('') : '';
  const avg = y(s.average);
  return `<svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" role="img" aria-label="${QT.esc(s.label)} over ${v.length} days, forecast ${fc.length} days">
    <line x1="4" x2="${w - 4}" y1="${avg}" y2="${avg}" class="sp-avg"/>${fc.length ? `<rect x="${x(v.length - 1)}" y="0" width="${w - x(v.length - 1)}" height="${h}" class="sp-fzone"/>` : ''}
    <path d="${d}" class="sp-line"/>${f ? `<path d="${f}" class="sp-fc"/>` : ''}
    ${big ? s.points.map((p, i) => `<circle cx="${x(i)}" cy="${y(p.value)}" r="6" class="sp-hit"><title>${QT.esc(p.date)}: ${fmtT(s, p.value)}</title></circle>`).join('') +
      fc.map((val, k) => `<circle cx="${x(v.length + k)}" cy="${y(val)}" r="6" class="sp-hit"><title>Forecast, day +${k + 1}: ${fmtT(s, val)}</title></circle>`).join('') : ''}
    <circle cx="${x(v.length - 1)}" cy="${y(v[v.length - 1])}" r="3.5" class="sp-dot"/></svg>`;
}
function forecastHtml(s) {
  const f = s.forecast; if (!f) return '';
  const end = f.values[f.values.length - 1], up = end > s.last, good = s.better === 'up' ? up : !up, flat = Math.abs(end - s.last) < Math.abs(s.last) * 0.01;
  return `<span class="tr-f ${flat ? 'flat' : good ? 'good' : 'bad'}">Forecast in ${f.days_ahead} days: ${fmtT(s, end)}${flat ? ', flat' : good ? ', improving' : ', getting worse'}</span>`;
}
function deltaHtml(s) {
  const d = s.delta_previous, flat = Math.abs(d) < 1e-9, cls = flat ? 'flat' : s.improved ? 'good' : 'bad';
  const txt = s.id === 'defect_rate' ? QT.fmt.nf(Math.abs(d) * 100, 1) + ' pt' : fmtT(s, Math.abs(d));
  const a = s.delta_average, aBetter = s.better === 'up' ? a > 0 : a < 0, aFlat = Math.abs(a) < Math.abs(s.average) * 0.01;
  const atxt = s.id === 'defect_rate' ? QT.fmt.nf(Math.abs(a) * 100, 1) + ' pt' : fmtT(s, Math.abs(a));
  return `<span class="tr-d ${cls}">${flat ? '= same as' : (d > 0 ? '▲ ' : '▼ ') + txt + (s.improved ? ' better than' : ' worse than')} the day before</span>` +
    `<span class="tr-d ${aFlat ? 'flat' : aBetter ? 'good' : 'bad'}">${aFlat ? '= on' : (a > 0 ? '▲ ' : '▼ ') + atxt + (aBetter ? ' better than' : ' worse than')} the month average</span>`;
}
function renderTrends() {
  const el = host.querySelector('.f3-trends');
  if (!trend || !trend.series.length) { el.innerHTML = ''; return; }
  el.innerHTML = `<p class="tr-h">Last day ${QT.esc(trend.last)} · ${trend.days} days</p>` + trend.series.map(s => `<button type="button" class="tr" data-f3="trend" data-id="${s.id}">
    <span class="tr-l">${QT.esc(s.label)}</span><b class="num">${fmtT(s, s.last)}</b>${deltaHtml(s)}${forecastHtml(s)}${spark(s, 190, 34)}</button>`).join('');
}
function trendPanel(id) {
  const s = trend.series.find(x => x.id === id), e = QT.esc;
  return `<div class="f3-ph"><div><h3>${e(s.label)}</h3><p class="muted">${trend.days} days from the shift log · ${s.better === 'up' ? 'higher is better' : 'lower is better'}</p></div>
    <button type="button" class="btn ghost" data-f3="close" aria-label="Close">✕</button></div>
    ${spark(s, 320, 120, true)}<p class="src">Grey line: month average ${fmtT(s, s.average)}. Dashed, shaded: forecast for the next ${s.forecast ? s.forecast.days_ahead : 0} working days (${QT.esc(s.forecast ? s.forecast.method : '')}). Hover a point for its day.</p>${forecastHtml(s)}
    <table class="f3-t"><tr><th>Last day</th><td class="num">${fmtT(s, s.last)}</td></tr><tr><th>Day before</th><td class="num">${fmtT(s, s.previous)}</td></tr>
    <tr><th>Month average</th><td class="num">${fmtT(s, s.average)}</td></tr></table>${deltaHtml(s)}
    <h4>History</h4><table class="f3-t f3-hist">${s.points.slice().reverse().map(p => `<tr><th>${e(p.date)}<br><small>${e(p.source)}</small></th><td class="num">${fmtT(s, p.value)}</td></tr>`).join('')}</table>`;
}

function proposalHtml(p) {
  const e = QT.esc, f = QT.fmt;
  let h = `<p><b>${e(p.summary)}</b></p>`;
  if (p.action === 'chain') {
    h += `<p class="f3-chain">${p.nodes.map(n => `<span${n.id ? '' : ' class="new"'}>${e(n.name)}${n.throughput ? ' · ' + f.lim(n.throughput) + ' ' + e(n.unit || '') : ''}</span>`).join('<i>→</i>')}</p>
      <div class="f3-act"><button type="button" class="btn primary" data-cmd="apply">Apply to the plant</button><button type="button" class="btn" data-cmd="cancel">Cancel</button></div>`;
  } else if (p.action === 'whatif' && p.result) {
    const r = p.result, sc = r.scenario, b = r.baseline;
    h += `<table class="f3-t"><tr><th>Profit per month</th><td class="num">${f.tg(b.profit)} → <b>${f.tg(sc.profit)}</b></td></tr>
      <tr><th>Change</th><td class="num ${r.delta_profit < 0 ? 'neg' : 'pos'}">${f.signedTg(r.delta_profit)}</td></tr>
      <tr><th>Output per month</th><td class="num">${f.lim(b.output)} → ${f.lim(sc.output)}</td></tr></table>
      ${sc.capacity_note ? `<p class="src">${e(sc.capacity_note)}</p>` : ''}
      <div class="f3-act"><button type="button" class="btn" data-cmd="whatif">Open Scenarios</button><button type="button" class="btn" data-cmd="cancel">Close</button></div>`;
  } else h += '<div class="f3-act"><button type="button" class="btn" data-cmd="cancel">Close</button></div>';
  return h;
}
let lineKey = '';
function refreshLineOnce() {
  const k = (QT.S.companies && QT.S.companies.active) + JSON.stringify(QT.S.state.twin.nodes.map(n => [n.id, n.throughput]));
  if (k === lineKey) return; lineKey = k; for (const id in speeds) delete speeds[id]; refreshLine();
}
async function refreshMaint() {
  if (Date.now() - maintAt < 3000) return; maintAt = Date.now();
  try { const r = await fetch('/api/maintenance'); if (r.ok) { maint = await r.json(); update(true); } } catch (e) { /* keep the last one */ }
}
const maintOf = id => maint && maint.machines.find(m => m.node_id === id);

function update(fromMaint) {
  const st = QT.S.state; if (!renderer || !st) return;
  if (st !== lastState) { lastState = st; maintAt = 0; trendKey = ''; lineKey = ''; maint = null; }  // new data: refetch everything
  if (!fromMaint) { refreshMaint(); refreshTrends(); refreshLineOnce(); }
  const nodes = st.twin.nodes || [];
  const k = JSON.stringify(nodes.map(n => [n.id, n.kind]));
  if (k !== key) { key = k; if (nodes.length) build(nodes); else clearScene(); }
  host.querySelector('.f3-empty').hidden = nodes.length > 0;
  const act = QT.S.companies && QT.S.companies.active;
  host.querySelector('.f3-demo').hidden = !(act === 'astana-beton-prom' || String(act).startsWith('demo-'));
  for (const m of machines) {
    const d = info(m.node), s = statusOf(d);
    const c = s === 'alarm' || s === 'bottleneck' ? COL.bad : s === 'loss' ? COL.warn : COL.ok;
    m.status = s; m.ring.material.color.setHex(c); m.pad.material.color.setHex(c);
    m.beacon.visible = s === 'alarm';
    m.lossRate = d.lossTotal;
    const u = d.util && d.util.utilization != null ? QT.fmt.pct(d.util.utilization, 0) + ' busy' : '';
    const live = d.live && d.live.last ? d.live.last : null;
    const viol = d.live && d.live.status === 'alarm' && d.live.violations && d.live.violations[0];
    m.el.className = 'f3-tag f3-' + s;
    m.el.innerHTML = `<b>${QT.esc(m.node.name)}</b>` +
      (s === 'alarm' ? `<span class="f3-flag">Alarm: ${QT.esc(viol.label)} ${QT.fmt.lim(viol.value)} ${QT.esc(viol.unit)}</span>` : '') +
      (s === 'bottleneck' ? '<span class="f3-flag">Bottleneck</span>' : '') +
      (u ? `<span>${u}</span>` : '') +
      (d.lossTotal ? `<span class="f3-loss">−${QT.fmt.tg(d.lossTotal)} / month</span>` : '') +
      (live && live.temperature_c != null ? `<span>${QT.fmt.lim(live.temperature_c)} °C · ${QT.fmt.lim(live.vibration_mm_s)} mm/s</span>` : '') + maintTag(m.node.id);
    m.el.setAttribute('aria-label', m.node.name + (s === 'ok' ? '' : ', ' + s));
  }
  const bn = machines.find(m => m.status === 'alarm') || machines.find(m => m.status === 'bottleneck');
  host.querySelector('[data-f3=bottleneck]').disabled = !bn;
  if (selected === 'plan') panel.innerHTML = planHtml();
  else if (typeof selected === 'string' && selected.startsWith('trend:')) { if (trend) panel.innerHTML = trendPanel(selected.slice(6)); }
  else if (selected) renderPanel(selected);
}

function maintTag(id) {
  const mm = maintOf(id); if (!mm) return '';
  const t = mm.tasks.find(x => x.status === 'overdue') || mm.tasks.find(x => x.status === 'soon');
  const p = mm.prediction;
  if (p && p.status !== 'ok') return `<span class="f3-flag">Vibration limit in ${QT.fmt.lim(p.hours_to_limit)} h</span>`;
  if (t) return `<span class="${t.status === 'overdue' ? 'f3-flag' : 'f3-due'}">🔧 ${QT.esc(t.task)}: ${t.status === 'overdue' ? 'overdue' : 'in ' + QT.fmt.lim(t.due_in_h) + ' h'}</span>`;
  return '';
}

function maintHtml(id) {
  const mm = maintOf(id), e = QT.esc, f = QT.fmt; if (!mm) return '';
  let h = '<h4>Maintenance forecast</h4>';
  const p = mm.prediction;
  if (!p) h += '<p class="muted">No vibration forecast yet: connect a vibration sensor (Sensors) or enter the service interval on the Setup & data screen.</p>';
  if (p) h += `<div class="f3-pred f3-${p.status}"><b>Vibration reaches ${f.lim(p.limit)} mm/s in about ${f.lim(p.hours_to_limit)} h (${f.lim(p.days_to_limit)} working days)</b>
    <p class="src">Now ${f.lim(p.vibration_now)} mm/s, ${e(p.vibration_source)}. ${e(p.formula)}</p><p class="src">${e(p.model)}</p></div>`;
  h += '<table class="f3-t f3-tasks">' + mm.tasks.map(t => `<tr><th>${e(t.task)}<br><small>every ${f.lim(t.every_h)} h · prevents ${e(t.prevents)}</small></th>
    <td class="num ${t.status}">${t.due_in_h == null ? 'ask the engineer' : t.status === 'overdue' ? 'overdue ' + f.lim(-t.due_in_h) + ' h' : 'in ' + f.lim(t.due_in_h) + ' h'}</td></tr>`).join('') + '</table>';
  if (mm.hours_source) h += `<p class="src">Engine hours ${f.lim(mm.hours)} from the ${e(mm.hours_source)}.</p>`;
  return h;
}

function planHtml() {
  const e = QT.esc, f = QT.fmt;
  if (!maint || !maint.next.length) return '<p class="muted">No engine hours yet, so no service dates. Upload the shift log or connect the sensors.</p>';
  return `<div class="f3-ph"><div><h3>Maintenance plan</h3><p class="muted">Soonest first, across the whole floor</p></div><button type="button" class="btn ghost" data-f3="close" aria-label="Close">✕</button></div>
    <table class="f3-t f3-tasks">${maint.next.map(t => `<tr><th><button type="button" class="link" data-f3="machine" data-id="${e(t.node_id)}">${e(t.name)}</button><br>${e(t.task)}</th>
    <td class="num ${t.status}">${t.status === 'overdue' ? 'overdue ' + f.lim(-t.due_in_h) + ' h' : 'in ' + f.lim(t.due_in_h) + ' h'}</td></tr>`).join('')}</table>
    ${maint.machines.filter(m => m.prediction).sort((a, b) => a.prediction.hours_to_limit - b.prediction.hours_to_limit).slice(0, 3).map(m => `<p><b>${e(m.name)}</b>: vibration limit in about ${f.lim(m.prediction.hours_to_limit)} h</p>`).join('')}
    <p class="src">Model trained on ${f.lim(maint.training.readings)} readings of ${f.lim(maint.training.machines)} machines run to failure (${e(maint.training.file)}). It is replaced by the plant's own history as it accumulates.</p>`;
}

function renderPanel(m) {
  const d = info(m.node), f = QT.fmt, n = m.node, e = QT.esc;
  const row = (k, v, src) => `<tr><th>${e(k)}</th><td class="num">${v}</td></tr>` + (src ? `<tr class="src"><td colspan="2">${e(src)}</td></tr>` : '');
  let h = `<div class="f3-ph"><div><h3>${e(n.name)}</h3>${n.name_original ? `<p class="muted">${e(n.name_original)}</p>` : ''}</div>
    <button type="button" class="btn ghost" data-f3="close" aria-label="Close">✕</button></div><table class="f3-t">`;
  if (n.power_kw) h += row('Rated power', f.lim(n.power_kw) + ' kW', n.source);
  if (n.throughput) h += row('Rated output', f.lim(n.throughput) + ' ' + e(n.unit || ''), n.note);
  if (d.util && d.util.utilization != null) h += row(d.util.bottleneck ? 'Busy (bottleneck)' : 'Busy', f.pct(d.util.utilization), d.util.basis);
  if (d.maint) h += row('Engine hours', `${f.lim(d.maint.motohours)} of ${f.lim(d.maint.interval)}`, d.maint.status === 'diagnostic_overdue' ? `Inspection at ${f.lim(d.maint.diagnostic_at)} h is overdue by ${f.lim(d.maint.diagnostic_over_by ?? d.maint.diagnostic_overdue_by)} h` : '');
  if (d.live && d.live.last) {
    const L = d.live.last;
    if (L.temperature_c != null) h += row('Temperature now', f.lim(L.temperature_c) + ' °C');
    if (L.vibration_mm_s != null) h += row('Vibration now', f.lim(L.vibration_mm_s) + ' mm/s');
    if (L.throughput_per_hour != null) h += row('Output rate now', f.lim(L.throughput_per_hour) + ' ' + e(n.unit || '/h'));
    if (d.live.impact && d.live.status === 'alarm') h += row('Costing now', f.tg(d.live.impact.per_hour) + ' / hour', d.live.impact.formula);
  }
  h += '</table>';
  if (d.live && d.live.status === 'alarm') h += `<div class="f3-alarm"><b>Alarm.</b> ${(d.live.violations || []).map(v => `${e(v.label)} ${f.lim(v.value)} ${e(v.unit)} (limit ${v.op} ${f.lim(v.limit)})`).join('; ')}<p class="src">${e((d.live.violations[0] || {}).source || '')}</p></div>`;
  if (d.losses.length) h += '<h4>Money lost here</h4>' + d.losses.map(l => `<div class="f3-l"><span>${e(l.title)}</span><b class="num">${f.tg(l.amount)}</b><p class="src">${e(l.formula)}</p></div>`).join('');
  if (d.recs.length) h += '<h4>What to do</h4>' + d.recs.map(r => `<p>${e(r.action)}</p>`).join('');
  h += `<div class="f3-line">${lineHtml(n.id)}</div>`;
  h += maintHtml(n.id);
  h += `<div class="f3-act">${d.losses.length ? '<button type="button" class="btn" data-f3="tab" data-tab="losses">Losses with receipts</button>' : ''}
    <button type="button" class="btn" data-f3="tab" data-tab="whatif">Try a change in Scenarios</button>
    ${d.live ? '<button type="button" class="btn" data-f3="tab" data-tab="live">Sensor readings</button>' : ''}</div>`;
  panel.innerHTML = h; panel.hidden = false;
}

/* ------------------------------------------------------------------ camera */

function overview(now) {
  const n = machines.length, len = Math.max(1, n - 1) * SPACING;
  const to = { pos: new THREE.Vector3(len * 0.12, Math.max(22, len * 0.55), Math.max(30, len * 0.85)), target: new THREE.Vector3(0, 1.5, 0) };
  if (now) { camera.position.copy(to.pos); controls.target.copy(to.target); } else fly = { ...to, t: 0, from: camera.position.clone(), fromT: controls.target.clone() };
}

function select(m) {
  selected = m;
  if (typeof m === 'string') return;
  for (const x of machines) x.el.classList.toggle('f3-sel', x === m);
  if (!m) { panel.hidden = true; return; }
  const p = m.group.position;
  fly = { pos: new THREE.Vector3(p.x + 6, 10, 17), target: new THREE.Vector3(p.x + 2.5, 2.6, 0), t: 0, from: camera.position.clone(), fromT: controls.target.clone() };
  renderPanel(m);
}

function pick(e) {
  const r = renderer.domElement.getBoundingClientRect();
  pointer.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
  raycaster.setFromCamera(pointer, camera);
  const hit = raycaster.intersectObjects(machines.map(m => m.group), true)[0];
  return hit && machines.find(m => m.node.id === hit.object.userData.machine);
}
function onClick(e) {
  if (!pointer.down || Math.hypot(e.clientX - pointer.down[0], e.clientY - pointer.down[1]) > 5) return;  // a drag, not a click
  select(pick(e) || null);
}
function onHover(e) { renderer.domElement.style.cursor = pick(e) ? 'pointer' : 'grab'; }

function resize() {
  if (!renderer) return;
  const w = host.clientWidth, h = host.clientHeight; if (!w || !h) return;
  renderer.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix();
}

/* ------------------------------------------------------------------ animation */

const tileGeo = new THREE.BoxGeometry(0.7, 0.25, 0.7), tileMat = mat(COL.tile), defectMat = mat(COL.defect, { emissive: COL.defect, emissiveIntensity: 0.3 });
function coinTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d');
  x.fillStyle = '#d43f3a'; x.beginPath(); x.arc(32, 32, 28, 0, 7); x.fill();
  x.fillStyle = '#fff'; x.font = 'bold 34px system-ui, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('₸', 32, 34);
  return new THREE.CanvasTexture(c);
}
let coinMat;

function pace() {  // product speed and defect share follow the engine's figures, and the live feed when there is one
  const a = QT.S.state && QT.S.state.analysis, press = machines.find(m => m.node.kind === 'press');
  let speed = 1, defect = a && a.economics ? a.economics.defect_rate || 0 : 0;
  const live = press && QT.S.live && QT.S.live.nodes && QT.S.live.nodes[press.node.id];
  if (live && live.last && press.node.throughput) {
    speed = Math.max(0.2, Math.min(1.4, (live.last.throughput_per_hour || 0) / press.node.throughput));
    if (live.last.defect_rate_pct != null) defect = live.last.defect_rate_pct / 100;
  }
  if (line && lineBase && lineBase.line_rate) speed *= line.line_rate / lineBase.line_rate;  // the belts follow the speed sliders
  return { speed, defect };
}

function tick() {
  const dt = Math.min(0.05, clock.getDelta()), t = clock.elapsedTime;
  if (!host || !host.offsetParent) return;  // tab hidden: do no work
  const { speed, defect } = pace();
  if (keys.size) {  // WASD / arrows walk the camera across the floor
    const f = new THREE.Vector3(); camera.getWorldDirection(f); f.y = 0; f.normalize();
    const r = new THREE.Vector3().crossVectors(f, camera.up).normalize(), v = new THREE.Vector3();
    if (keys.has('w') || keys.has('arrowup')) v.add(f); if (keys.has('s') || keys.has('arrowdown')) v.sub(f);
    if (keys.has('d') || keys.has('arrowright')) v.add(r); if (keys.has('a') || keys.has('arrowleft')) v.sub(r);
    v.multiplyScalar(dt * 18); camera.position.add(v); controls.target.add(v); fly = null;
  }
  if (fly) {
    fly.t = Math.min(1, fly.t + dt * 1.6); const k = 1 - Math.pow(1 - fly.t, 3);
    camera.position.lerpVectors(fly.from, fly.pos, k); controls.target.lerpVectors(fly.fromT, fly.target, k);
    if (fly.t >= 1) fly = null;
  }
  controls.update();
  const U = scene.userData;
  if (U.lift) { const L = U.lift, ph = (t * 0.08) % 2, fw = ph < 1; L.g.position.x = (fw ? -1 + 2 * ph : 3 - 2 * ph) * L.span; L.g.rotation.y = fw ? 0 : Math.PI; }
  if (U.crane) U.crane.g.position.x = Math.sin(t * 0.07) * U.crane.span;
  for (const p of people) {
    p.g.position.y = Math.abs(Math.sin((t + p.phase) * (p.walk ? 6 : 1.2))) * (p.walk ? 0.06 : 0.02);
    if (p.walk) { const k = Math.sin((t + p.phase) * 0.12); p.g.position.x = p.x0 + k * 14; p.g.rotation.y = Math.cos((t + p.phase) * 0.12) > 0 ? Math.PI / 2 : -Math.PI / 2; }
    else p.g.rotation.y = Math.sin((t + p.phase) * 0.4) * 0.6 + Math.PI;
  }
  for (const m of machines) {
    const P = m.parts;
    if (P.piston) P.piston.position.y = 2.4 + Math.abs(Math.sin((t + m.phase) * 3.2 * speed)) * 1.4;
    if (P.spin) P.spin.rotation.y += dt * 2 * speed;
    if (P.roll) P.roll.rotation.y += dt * 6 * speed;
    if (P.gantry) { P.gantry.position.x = Math.sin((t + m.phase) * 0.8 * speed) * 2; P.torch.position.z = Math.sin((t + m.phase) * 1.9 * speed) * 1.2; }
    if (P.arm) { P.arm.rotation.y = Math.sin((t + m.phase) * 1.3 * speed) * 0.9; P.spark.intensity = Math.random() < 0.5 ? 8 : 0; }
    if (P.steam && Math.random() < dt * 3) puff(m.group.position.clone().add(P.steam));
    const hot = m.status === 'alarm' || m.status === 'bottleneck';
    m.ring.scale.setScalar(hot ? 1 + 0.06 * Math.sin(t * 5) : 1);
    m.pad.material.opacity = hot ? 0.16 + 0.12 * Math.sin(t * 5) : 0.12;
    if (m.beacon.visible) { m.beacon.material.emissiveIntensity = 1.5 + 1.5 * Math.sin(t * 10); m.beacon.rotation.y += dt * 8; }
    if (m.lossRate > 0 && Math.random() < dt * Math.min(3, 0.4 + m.lossRate / 300000)) coin(m);
  }
  for (const b of belts) {  // product moves along each conveyor; a defect share of pieces leaving the press is red
    b.next -= dt * speed;
    if (b.next <= 0) {
      b.next = 0.9;
      const fromPress = machines[b.i] && machines[b.i].node.kind === 'press';
      const bad = fromPress && Math.random() < defect * 4;  // shown 4x so a few % is visible; the panel has the real figure
      const mesh = new THREE.Mesh(tileGeo, bad ? defectMat : tileMat); mesh.castShadow = true;
      mesh.position.set(b.a, BELT_Y + 0.22, 0); scene.add(mesh); tiles.push({ mesh, b, bad });
    }
  }
  for (let i = tiles.length - 1; i >= 0; i--) {
    const p = tiles[i]; p.mesh.position.x += dt * 2.4 * speed;
    if (p.bad && p.mesh.position.x > p.b.a + 2.5) { p.mesh.position.z += dt * 3; p.mesh.position.y -= dt * 1.2; }  // rejected off the belt
    if (p.mesh.position.x > p.b.b || p.mesh.position.y < 0.1) { scene.remove(p.mesh); tiles.splice(i, 1); }
  }
  for (let i = coins.length - 1; i >= 0; i--) {
    const c = coins[i]; c.life -= dt; c.sprite.position.y += dt * (c.steam ? 1.2 : 1.6);
    c.sprite.material.opacity = Math.max(0, Math.min(1, c.life)) * (c.steam ? 0.5 : 1);
    if (c.steam) c.sprite.scale.multiplyScalar(1 + dt * 0.6);
    if (c.life <= 0) { scene.remove(c.sprite); c.sprite.material.dispose(); coins.splice(i, 1); }
  }
  renderer.render(scene, camera);
  placeLabels();
}

function coin(m) {
  coinMat = coinMat || new THREE.SpriteMaterial({ map: coinTexture(), transparent: true });
  const s = new THREE.Sprite(coinMat.clone()); s.scale.setScalar(0.7);
  s.position.set(m.group.position.x + (Math.random() - 0.5) * 3, m.top - 1, (Math.random() - 0.5) * 2);
  scene.add(s); coins.push({ sprite: s, life: 1.8 });
}
function puff(p) {
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ color: 0xffffff, transparent: true, opacity: 0.5 }));
  s.scale.setScalar(0.6); s.position.copy(p); scene.add(s); coins.push({ sprite: s, life: 1.6, steam: true });
}

const v3 = new THREE.Vector3();
function placeLabels() {
  const w = renderer.domElement.clientWidth, h = renderer.domElement.clientHeight;
  for (const m of machines) {
    v3.set(m.group.position.x, m.top, 0).project(camera);
    const vis = v3.z < 1 && Math.abs(v3.x) < 1.1 && Math.abs(v3.y) < 1.1;
    m.el.style.display = vis ? '' : 'none';
    if (vis) m.el.style.transform = `translate(${(v3.x + 1) / 2 * w}px, ${(1 - v3.y) / 2 * h}px) translate(-50%, -100%)`;
  }
}

QT.floor = { init: () => { init(); update(); resize(); }, update: () => update() };
if (QT.S.state && QT.S.tab === 'floor') QT.floor.init();
