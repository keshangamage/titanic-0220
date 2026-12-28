// Checks every quotation in src/data/accounts.ts, word for word, against the
// 1912 inquiry transcripts published by the Titanic Inquiry Project.
// Usage: node tools/check-quotes.mjs [folder to keep the pages in]
// Pages already in the folder are not fetched again.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { createServer } from 'vite';

const folder = process.argv[2] ?? 'node_modules/.cache/transcripts';
mkdirSync(folder, { recursive: true });
const vite = await createServer({ server: { middlewareMode: true }, appType: 'custom', logLevel: 'error' });
const { ACCOUNTS, saidAt } = await vite.ssrLoadModule('/src/data/accounts.ts');
await vite.close();

const ENTITIES = { nbsp: ' ', quot: '"', amp: '&', lt: '<', gt: '>', apos: "'", rsquo: "'", lsquo: "'", ldquo: '"', rdquo: '"', ndash: '-', mdash: '-', hellip: '...' };
const text = (html) =>
  html
    .replace(/<(script|style)[\s\S]*?<\/\1>/gi, ' ')
    .replace(/<[^>]+>/g, ' ')
    .replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(Number(n)))
    .replace(/&(\w+);/g, (m, n) => ENTITIES[n] ?? m);
// The published pages run some words together and space others apart, and use
// straight and curly marks by turns. Letters, figures and stops must agree.
const bare = (s) => s.replace(/[“”‘’"'`´\u0091-\u0094]/g, '').replace(/[–—\u0096\u0097]/g, '-').replace(/[\s\u00a0]+/g, '');

async function page(a) {
  const file = join(folder, `${a.page}.html`);
  if (!existsSync(file)) {
    const res = await fetch(saidAt(a).url, { signal: AbortSignal.timeout(30_000) });
    if (!res.ok) throw new Error(`${res.status} ${saidAt(a).url}`);
    writeFileSync(file, Buffer.from(await res.arrayBuffer()));
  }
  return text(new TextDecoder('windows-1252').decode(readFileSync(file)).replace(/â€™/g, "'").replace(/â€œ|â€\u009d/g, '"'));
}

const wrong = [];
let checked = 0;
const pages = new Map();
const names = [...new Set(ACCOUNTS.map((a) => a.page))];
// A few at a time, to be polite to the archive.
for (let i = 0; i < names.length; i += 6)
  await Promise.all(names.slice(i, i + 6).map(async (n) => pages.set(n, await page(ACCOUNTS.find((a) => a.page === n)))));

for (const a of ACCOUNTS) {
  const raw = pages.get(a.page);
  const whole = bare(raw);
  const found = (quote, where, inside) => {
    checked++;
    // “…” stands for words left out; the parts on either side must follow in order.
    let from = 0;
    for (const part of quote.split('…')) {
      const i = inside.indexOf(bare(part), from);
      if (i < 0) return wrong.push(`${a.id}: ${where} not found: ${part.trim()}`);
      from = i + 1;
    }
  };
  for (const w of a.words) found(w, 'words', whole);
  found(a.line, 'line', bare(a.words.join(' ')));
  if (a.asked) found(a.asked, 'question', whole);
  if (a.q) {
    const n = raw.search(new RegExp(`(^|\\D)${a.q}\\.`));
    if (n < 0) wrong.push(`${a.id}: question ${a.q} is not on the page`);
    else if (!a.words.some((w) => bare(raw.slice(n, n + 2500)).includes(bare(w)))) wrong.push(`${a.id}: the words do not follow question ${a.q}`);
  }
}
for (const w of wrong) console.log('✗', w);
console.log(`${checked} quotations in ${ACCOUNTS.length} accounts, from ${names.length} pages. ${wrong.length ? `${wrong.length} do not match.` : 'All match.'}`);
process.exit(wrong.length ? 1 : 0);
