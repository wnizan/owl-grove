// The game speaks Hebrew and English: every word exists in both, and no word of one language is left in the other.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { html, TEXT, G, GEN } from './load-game.mjs';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const HE = /[\u0590-\u05FF]/;
const shape = v => Array.isArray(v) ? v.map(shape) : typeof v === 'object' ? Object.fromEntries(Object.keys(v).sort().map(k => [k, shape(v[k])])) : typeof v === 'function' ? `function(${v.length})` : typeof v;
const pages = html.slice(html.indexOf('<body'), html.indexOf('<script>', html.indexOf('<body')));
const code = html.slice(html.indexOf('/*/TEXT*/')).replace(/const CHANGES=\[[\s\S]*?\n\];/, '');

test('both languages have the same texts, of the same kind', () => {
  assert.deepEqual(shape(TEXT.en), shape(TEXT.he));
});

test('no Hebrew in the English texts', () => {
  const walk = (v, path) => { if (typeof v === 'object') for (const k in v) walk(v[k], `${path}.${k}`); else assert.ok(!HE.test(String(v)), path); };
  walk(TEXT.en, 'en');
  for (const m of pages.matchAll(/<div class="only-en"[^>]*>([\s\S]*?)<\/div>/g)) assert.ok(!HE.test(m[1]), m[1].slice(0, 80));
  for (const c of JSON.parse(html.match(/const CHANGES=(\[[\s\S]*?\n\]);\n/)[1])) assert.ok(!HE.test(c.en.join()), c.v);
});

test('every word on the page and in the code comes from the texts', () => {
  const rest = pages.replace(/<div class="only-he">[\s\S]*?<\/div>/g, '').replace('<button data-l="he" lang="he">עברית</button>', '');
  assert.ok(!HE.test(rest), 'Hebrew written straight into the page: ' + rest.match(/.{0,60}[\u0590-\u05FF].{0,60}/)?.[0]);
  assert.ok(!HE.test(code), 'Hebrew written straight into the code: ' + code.match(/.{0,60}[\u0590-\u05FF].{0,60}/)?.[0]);
  assert.equal(pages.split('class="only-he"').length, pages.split('class="only-en"').length + 1, 'each long text has both languages (and one line shows the English name)');
});

test('every key that the page or the code asks for exists', () => {
  const keys = [...pages.matchAll(/data-[ta]="(\w+)"/g), ...code.matchAll(/(?:[^\w.$]|\.\.\.)T\.(\w+)/g)].map(m => m[1]);
  assert.ok(keys.length > 150);
  for (const k of keys) assert.ok(k in TEXT.he, k);
  for (const k in TEXT.he) assert.ok(keys.includes(k), `${k} is not used`);
});

test('the explained hint makes the same steps in both languages', () => {
  const seen = new Set();
  for (let L = 1; L <= 40; L++) {
    const s = G.careerSpec(L), p = G.generate(s.n, L, s.lo, s.hi, s.target ?? -1, s.K ?? 4), rc = G.regionColors(s.n, p.reg, L * 31 + s.n), M = Array(s.n ** 2).fill(0);
    for (let i = 0; i < 300; i++) {
      G.setBoard(p, M, rc); GEN.setBoard(p, M, rc);
      const a = G.deduce(), b = GEN.deduce(); if (!a) break;
      assert.deepEqual(b.cells, a.cells); assert.ok(!HE.test(b.text + b.btn), b.text); assert.ok(HE.test(a.text), a.text);
      assert.doesNotMatch(a.text + b.text, /undefined|NaN|\[object/);
      seen.add(b.text.replace(/<[^>]*>/g, '').replace(/the \w+ area|(row|column)s? \d|\d/g, '#'));
      if (a.kind === 'owl') M[a.cells[0]] = 2; else for (const k of a.cells) M[k] = 1;
    }
  }
  assert.ok(seen.size >= 5, 'several kinds of steps were compared: ' + seen.size);
});

test('the English app has its own name, and is the same app', () => {
  const he = JSON.parse(readFileSync(join(root, 'manifest.webmanifest'))), en = JSON.parse(readFileSync(join(root, 'manifest-en.webmanifest')));
  const words = ['name', 'short_name', 'description', 'lang', 'dir'];
  for (const k of words) assert.ok(en[k] && en[k] !== he[k], k);
  const same = m => Object.fromEntries(Object.entries(m).filter(([k]) => !words.includes(k)));
  assert.deepEqual(same(en), same(he)); // one start_url (and so one app), the same icons and colours
  assert.ok(!HE.test(JSON.stringify(en)));
});
