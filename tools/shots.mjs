// Captures the running app at chosen moments, for visual review.
// Usage: node tools/shots.mjs <outDir> [--url http://localhost:5220] [--size 1280x720] "name:t=4200,view=orbit,az=33,cut=1" ...
// Views: cinematic orbit bridge crowsnest lifeboat underwater wireless staircase. The last two and the bridge are walkable:
//   walk=x/z or walk=x/z/y  stand there (ship frame, metres; y picks the deck)    yaw, pitch  look (degrees; yaw 0 = bow, + = port)
//   thing=<id>              stand at that thing and open its panel                 fov  zoom, 1 is normal
//   ui=0                    hide the interface                                     bare=1  hide the markers only
import { chromium } from '@playwright/test';
import { mkdirSync } from 'node:fs';

const args = process.argv.slice(2);
const flag = (n, d) => {
  const i = args.indexOf(`--${n}`);
  if (i < 0) return d;
  const v = args[i + 1];
  args.splice(i, 2);
  return v;
};
const url = flag('url', 'http://localhost:5220');
const [w, h] = flag('size', '1280x720').split('x').map(Number);
const dpr = Number(flag('dpr', '1'));
const quality = flag('quality', 'high');
const out = args.shift();
mkdirSync(out, { recursive: true });

const browser = await chromium.launch({
  channel: process.env.SHOT_CHANNEL || 'chromium',
  args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--hide-scrollbars'],
});
const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: dpr });
const logs = new Set();
page.on('console', (m) => ['error', 'warning'].includes(m.type()) && logs.add(`${m.type()}: ${m.text().slice(0, 1500)}`));
page.on('pageerror', (e) => logs.add(`pageerror: ${e.message}`));
await page.addInitScript((q) => {
  localStorage.setItem('titanic-0220:prefs', JSON.stringify({ quality: q }));
}, quality);
await page.goto(url);
try {
  await page.waitForFunction(() => window.titanic?.ready === true, null, { timeout: 30000 });
} catch {
  console.log('NOT READY');
}
for (const spec of args) {
  const colon = spec.indexOf(':');
  const [name, rest] = colon < 0 ? [spec, ''] : [spec.slice(0, colon), spec.slice(colon + 1)];
  const o = Object.fromEntries(rest.split(',').filter(Boolean).map((kv) => kv.split('=')));
  await page.evaluate((o) => {
    const T = window.titanic;
    if (o.assist) T.prefs.getState().set({ visibilityAssist: o.assist === '1' });
    if (o.t) T.clock.getState().seek(Number(o.t));
    if (o.view) T.view.getState().setCamera(o.view);
    if (o.cut) T.view.getState().setCutaway(o.cut === '1');
    if (o.az || o.el || o.dist || o.tx || o.ty)
      T.camera.orbit?.({ az: o.az && Number(o.az), el: o.el && Number(o.el), dist: o.dist && Number(o.dist), tx: o.tx && Number(o.tx), ty: o.ty && Number(o.ty) });
    if (o.zoom || o.cx || o.cy) T.camera.section?.({ zoom: o.zoom && Number(o.zoom), cx: o.cx && Number(o.cx), cy: o.cy && Number(o.cy) });
    if (o.sheet) T.view.getState().openSheet(o.sheet === 'none' ? null : { kind: o.sheet, id: o.id });
    if (o.play) T.clock.getState().play();
    if (o.ui) document.querySelectorAll('.ui, .marks').forEach((e) => (e.style.display = o.ui === '0' ? 'none' : ''));
    if (o.bare) document.querySelectorAll('.marks').forEach((e) => (e.style.opacity = o.bare === '1' ? 0 : 1));
  }, o);
  if (['bridge', 'wireless', 'staircase'].includes(o.view) || o.walk || o.thing) {
    await page.waitForFunction((v) => !v || window.titanic.rooms.getState().shown === v || window.titanic.rooms.getState().status[v] === 'failed', o.view, { timeout: 30000 });
    await page.evaluate((o) => {
      const T = window.titanic;
      const w = T.walker;
      if (!w.asset) return;
      if (o.thing) {
        const x = w.asset.data.things.find((q) => q.id === o.thing);
        if (!x) return console.error(`no thing called ${o.thing}`);
        T.placeWalker([x.stand.x, x.stand.y, x.stand.z], x.stand.yaw, x.stand.pitch);
        T.rooms.setState({ thing: o.thing, walked: true });
        T.view.getState().openSheet({ kind: 'thing', id: o.thing });
      } else if (o.walk || o.yaw || o.pitch) {
        const [x, z, y] = o.walk ? o.walk.split('/').map(Number) : [w.pos[0], w.pos[2], w.pos[1]];
        T.placeWalker([x, y ?? w.pos[1], z], Number(o.yaw ?? 0), Number(o.pitch ?? 0));
        T.rooms.setState({ walked: true });
      }
      if (o.fov) T.camera.zoom?.(Number(o.fov));
    }, o);
  }
  await page.waitForTimeout(Number(o.wait ?? 2600));
  await page.screenshot({ path: `${out}/${name}.png` });
}
const info = await page.evaluate(() => {
  const g = window.titanic?.gl;
  return g ? { calls: g.info.render.calls, tris: g.info.render.triangles, programs: g.info.programs?.length, fps: window.titanic.fps } : null;
});
console.log(JSON.stringify(info));
for (const l of logs) console.log(l);
await browser.close();
