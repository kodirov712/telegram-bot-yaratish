// 3D sahna: har sahifaning o'z buyumi bor. Barmoq bilan aylantirsa bo'ladi.
import {Scene, PerspectiveCamera, WebGLRenderer, Group, Mesh, MeshStandardMaterial, MeshPhysicalMaterial, BoxGeometry, CylinderGeometry,
  SphereGeometry, TorusGeometry, OctahedronGeometry, ExtrudeGeometry, Shape, Path, DirectionalLight, AmbientLight, PointLight,
  PMREMGenerator, PlaneGeometry, ShadowMaterial, PCFShadowMap, ACESFilmicToneMapping} from 'three';
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js';
import {RoundedBoxGeometry} from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';

const M = (color, roughness = .45, metalness = 0) => new MeshStandardMaterial({color, roughness, metalness});
const teal = M(0x14625e), red = M(0xc92d45, .35), gold = M(0xe8b440, .22, .9), cream = M(0xf7efdd, .5), dark = M(0x13201f, .4), steel = M(0xb9c4c2, .25, .9);
const add = (g, geo, mat, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) => {
  const m = new Mesh(geo, mat); m.position.set(x, y, z); m.rotation.set(rx, ry, rz); m.castShadow = m.receiveShadow = true; g.add(m); return m;
};

function reel(r) {
  const g = new Group(), s = new Shape().absarc(0, 0, r, 0, Math.PI * 2);
  for (let i = 0; i < 5; i++) { const a = i / 5 * Math.PI * 2; s.holes.push(new Path().absarc(Math.cos(a) * r * .58, Math.sin(a) * r * .58, r * .24, 0, Math.PI * 2)); }
  s.holes.push(new Path().absarc(0, 0, r * .12, 0, Math.PI * 2));
  const geo = new ExtrudeGeometry(s, {depth: .05, bevelSize: .02, bevelThickness: .02, curveSegments: 28});
  add(g, geo, gold, 0, 0, .14); add(g, geo, gold, 0, 0, -.19);
  add(g, new CylinderGeometry(r * .86, r * .86, .26, 48), dark, 0, 0, 0, Math.PI / 2);
  return g;
}
function stripes(g, w, h, y) {
  for (let i = 0; i < 5; i++) {
    const s = new Shape(), x = -w / 2 + .12 + i * w / 5, k = w / 10;
    s.moveTo(x, -h / 2); s.lineTo(x + k, -h / 2); s.lineTo(x + k + .14, h / 2); s.lineTo(x + .14, h / 2);
    add(g, new ExtrudeGeometry(s, {depth: .24, bevelEnabled: false}), cream, 0, y, -.12);
  }
}
const make = {
  home() {
    const g = new Group(), body = new Group();
    add(body, new RoundedBoxGeometry(2.5, 1.5, .2, 4, .07), teal, 0, -.3);
    for (const [x, y, w] of [[-.5, 0, 1.1], [-.5, -.32, 1.1], [-.66, -.64, .8]]) add(body, new RoundedBoxGeometry(w, .12, .04, 2, .02), cream, x, y, .11);
    add(body, new ExtrudeGeometry(new Shape().moveTo(-.2, -.26).lineTo(.28, 0).lineTo(-.2, .26), {depth: .08, bevelSize: .03, bevelThickness: .03}), red, .68, -.32, .1);
    add(body, new RoundedBoxGeometry(2.5, .28, .22, 3, .05), dark, 0, .6); stripes(body, 2.5, .28, .6);
    const arm = new Group(), bar = new Group(); arm.position.set(-1.2, .78, 0); bar.position.set(1.2, .12, 0);
    add(bar, new RoundedBoxGeometry(2.5, .28, .22, 3, .05), dark); stripes(bar, 2.5, .28, 0); arm.add(bar); body.add(arm);
    const r1 = reel(.62), r2 = reel(.42); r1.position.set(1.35, .75, -.75); r2.position.set(-1.5, -.45, .55);
    g.add(body, r1, r2); g.scale.setScalar(.8); g.position.y = -.3;
    g.tick = t => { const k = t % 4; arm.rotation.z = k < 3.4 ? .42 : k < 3.5 ? .42 * (3.5 - k) * 10 : .42 * (k - 3.5) * 2; r1.rotation.z = t * .7; r2.rotation.z = -t; };
    return g;
  },
  premium() {
    const g = new Group(), gem = new MeshPhysicalMaterial({color: 0xff5f78, roughness: .05, metalness: .1, clearcoat: 1, flatShading: true, iridescence: .7});
    g.position.y = -.1; add(g, new CylinderGeometry(.72, 1.15, .4, 8, 1), gem, 0, .45); add(g, new CylinderGeometry(1.15, .01, 1.25, 8, 1), gem, 0, -.375);
    const ring = add(g, new TorusGeometry(1.6, .035, 12, 80), gold);
    const bits = [0, 1, 2, 3].map(() => add(g, new OctahedronGeometry(.13), gold));
    g.tick = t => { ring.rotation.set(1.3, Math.sin(t * .6) * .35, 0); bits.forEach((b, i) => { const a = t * .7 + i * 1.57; b.position.set(Math.cos(a) * 1.6, Math.sin(a * 2) * .4, Math.sin(a) * 1.2); b.rotation.y = t * 2; }); };
    return g;
  },
  voice() {
    const g = new Group(), mic = new Group();
    add(mic, new SphereGeometry(.55, 40, 28), steel, 0, .8); add(mic, new TorusGeometry(.55, .07, 14, 48), gold, 0, .72, 0, Math.PI / 2);
    for (let i = 0; i < 6; i++) add(mic, new TorusGeometry(.56, .012, 6, 40), dark, 0, .8, 0, 0, i * Math.PI / 6);
    add(mic, new CylinderGeometry(.42, .24, 1.5, 36), red, 0, -.08); add(mic, new RoundedBoxGeometry(.16, .28, .1, 2, .04), cream, 0, .1, .34);
    mic.rotation.z = -.35; g.add(mic);
    const bars = [-1.7, -1.4, -1.1, 1.1, 1.4, 1.7].map(x => add(g, new RoundedBoxGeometry(.15, 1, .15, 2, .06), gold, x));
    g.tick = t => bars.forEach((b, i) => { b.scale.y = .35 + Math.abs(Math.sin(t * 3 + i * 1.3)) * .9; });
    return g;
  },
  topup() {
    const g = new Group(), coins = [];
    const coin = (x, y, z) => { const c = new Group(); add(c, new CylinderGeometry(.6, .6, .15, 48), gold); add(c, new TorusGeometry(.52, .03, 8, 48), gold, 0, .08, 0, Math.PI / 2); c.position.set(x, y, z); g.add(c); return c; };
    [[-.85, 3], [.25, 6], [1.25, 2]].forEach(([x, n], s) => { for (let i = 0; i < n; i++) coin(x + Math.sin(i * 2 + s) * .05, -.95 + i * .17, s === 1 ? -.2 : .25); });
    for (let i = 0; i < 2; i++) coins.push(coin(i ? 1.25 : -.85, 1, 0));
    g.tick = t => coins.forEach((c, i) => { c.position.y = .75 + Math.sin(t * 1.6 + i * 2) * .18; c.rotation.set(1.3, 0, t * 1.4 + i); });
    return g;
  },
  ref() {
    const g = new Group(), lid = new Group();
    add(g, new RoundedBoxGeometry(1.6, 1.1, 1.6, 4, .06), red, 0, -.4); add(g, new BoxGeometry(.28, 1.12, 1.63), gold, 0, -.4); add(g, new BoxGeometry(1.63, 1.12, .28), gold, 0, -.4);
    add(lid, new RoundedBoxGeometry(1.78, .32, 1.78, 4, .06), red); add(lid, new BoxGeometry(.28, .34, 1.81), gold); add(lid, new BoxGeometry(1.81, .34, .28), gold);
    add(lid, new TorusGeometry(.26, .07, 12, 32), gold, -.25, .38, 0, 0, 0, .6); add(lid, new TorusGeometry(.26, .07, 12, 32), gold, .25, .38, 0, 0, 0, -.6); g.add(lid);
    g.tick = t => { lid.position.y = .32 + Math.max(0, Math.sin(t * 1.8)) * .22; lid.rotation.z = Math.max(0, Math.sin(t * 1.8)) * .1; };
    return g;
  },
};

export function createStage(el) {
  const still = matchMedia('(prefers-reduced-motion:reduce)').matches;
  const r = new WebGLRenderer({alpha: true, antialias: true, powerPreference: 'low-power'});
  r.setPixelRatio(Math.min(devicePixelRatio, 2)); r.shadowMap.enabled = true; r.shadowMap.type = PCFShadowMap; r.toneMapping = ACESFilmicToneMapping;
  el.append(r.domElement);
  const scene = new Scene(), cam = new PerspectiveCamera(30, 1, .1, 50), pivot = new Group();
  scene.environment = new PMREMGenerator(r).fromScene(new RoomEnvironment(), .04).texture; scene.environmentIntensity = .55;
  const sun = new DirectionalLight(0xfff0d8, 2.6); sun.position.set(-3, 6, 5); sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024); sun.shadow.radius = 5;
  Object.assign(sun.shadow.camera, {left: -4, right: 4, top: 4, bottom: -4});
  const rim = new PointLight(0xff5f78, 25); rim.position.set(3, 1.5, -2.5);
  const floor = new Mesh(new PlaneGeometry(20, 20), new ShadowMaterial({opacity: .3})); floor.rotation.x = -Math.PI / 2; floor.position.y = -1.25; floor.receiveShadow = true;
  scene.add(sun, rim, new AmbientLight(0xffffff, .3), floor, pivot);
  const cache = {}; let cur, born = 0, dx = 0, spin = 0, last, raf = 0, on = true;
  el.addEventListener('pointerdown', e => { last = e.clientX; el.setPointerCapture(e.pointerId); });
  el.addEventListener('pointermove', e => { if (last !== undefined) { dx = (e.clientX - last) * .012; spin += dx; last = e.clientX; if (still) frame(0); } });
  for (const k of ['pointerup', 'pointercancel']) el.addEventListener(k, () => { last = undefined; });
  const size = () => { const w = el.clientWidth, h = el.clientHeight; if (!w || !h) return; r.setSize(w, h); cam.aspect = w / h; cam.position.set(0, .9, Math.max(8, 9.2 / cam.aspect)); cam.lookAt(0, -.05, 0); cam.updateProjectionMatrix(); if (still) frame(0); };
  new ResizeObserver(size).observe(el);
  function frame(ms) {
    raf = 0; const t = still ? 1 : ms / 1000;
    if (last === undefined) { dx *= .95; spin += dx; spin *= .985; }
    if (cur) {
      if (!born) born = t;
      const k = still ? 1 : Math.min(1, (t - born) / .7), e = 1 - (1 - k) ** 3;
      cur.tick(t); pivot.scale.setScalar(.5 + .5 * e);
      pivot.rotation.set(.06, Math.sin(t * .6) * .38 - .2 + spin + (1 - e) * 3, 0); pivot.position.y = Math.sin(t * 1.3) * .05;
    }
    r.render(scene, cam); loop();
  }
  const loop = () => { if (!raf && on && !still && !document.hidden) raf = requestAnimationFrame(frame); };
  document.addEventListener('visibilitychange', loop);
  return {
    show(name) {
      on = !!name; el.hidden = !on; if (!on) return;
      const g = cache[name] ||= make[name]();
      if (g !== cur) { pivot.clear(); pivot.add(g); cur = g; born = 0; }
      size(); still ? frame(0) : loop();
    },
  };
}
