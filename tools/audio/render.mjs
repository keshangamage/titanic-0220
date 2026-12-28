/**
 * node tools/audio/render.mjs <out-dir> [set] [name-filter]
 *
 * Renders the scenes in scenes.mjs to 32-bit float WAV files, with a log of the
 * cues and captions. Then: python3 tools/audio/analyse.py <out-dir>
 */
import { mkdir, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { openHarness } from './bundle.mjs';
import { SETS } from './scenes.mjs';

const [out, set = 'scenes', only = ''] = process.argv.slice(2);
if (!out || !SETS[set]) {
  console.error(`usage: render.mjs <out-dir> [${Object.keys(SETS).join('|')}] [name-filter]`);
  process.exit(1);
}

function wav(rate, channels) {
  const [l, r] = channels.map((c) => new Float32Array(new Uint8Array(Buffer.from(c, 'base64')).buffer));
  const data = new Float32Array(l.length * 2);
  for (let i = 0; i < l.length; i++) {
    data[i * 2] = l[i];
    data[i * 2 + 1] = r[i];
  }
  const h = Buffer.alloc(44);
  h.write('RIFF', 0);
  h.writeUInt32LE(36 + data.byteLength, 4);
  h.write('WAVEfmt ', 8);
  h.writeUInt32LE(16, 16);
  h.writeUInt16LE(3, 20);
  h.writeUInt16LE(2, 22);
  h.writeUInt32LE(rate, 24);
  h.writeUInt32LE(rate * 8, 28);
  h.writeUInt16LE(8, 32);
  h.writeUInt16LE(32, 34);
  h.write('data', 36);
  h.writeUInt32LE(data.byteLength, 40);
  return Buffer.concat([h, Buffer.from(data.buffer)]);
}

await mkdir(out, { recursive: true });
const { browser, page, problems } = await openHarness();
const log = {};
try {
  for (const scene of SETS[set].filter((s) => s.name.includes(only))) {
    const r = await page.evaluate((s) => window.render(s), scene);
    await writeFile(join(out, `${scene.name}.wav`), wav(r.rate, r.channels));
    log[scene.name] = r.events;
    console.log(`${scene.name}: ${scene.seconds} s in ${Math.round(r.renderMs)} ms`);
    for (const e of r.events) console.log(`   ${e}`);
    if (Object.keys(log).length === 1) console.log(`   (sample bank ${Math.round(r.bankMs)} ms)`);
  }
} finally {
  await browser.close();
}
await writeFile(join(out, 'log.json'), JSON.stringify(log, null, 1));
if (problems.length) {
  console.error(problems.join('\n'));
  process.exitCode = 1;
}
