// Release checks: one version number everywhere, and a history entry for it.
// The version lives in index.html (APP_VER); sw.js, package.json and CHANGELOG.md must match it,
// so an installed app always picks up a new release and players see what changed.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const read = f => readFileSync(join(root, f), 'utf8');
const html = read('index.html');
const APP_VER = (html.match(/const APP_VER='(\d+\.\d+\.\d+)'/) || [])[1];

test('the game declares a version (major.minor.patch)', () => {
  assert.ok(APP_VER, 'APP_VER not found in index.html');
});

test('sw.js cache name, package.json and CHANGELOG.md use the same version', () => {
  assert.match(read('sw.js'), new RegExp(`const CACHE = 'owl-grove-${APP_VER.replace(/\./g, '\\.')}'`));
  assert.equal(JSON.parse(read('package.json')).version, APP_VER);
  assert.equal((read('CHANGELOG.md').match(/^## (\d+\.\d+\.\d+)/m) || [])[1], APP_VER, 'newest CHANGELOG.md entry');
});

test('the in-game version history starts with the current version and goes down', () => {
  const list = JSON.parse(html.match(/const CHANGES=(\[.*?\]);\n/)[1]);
  assert.equal(list[0].v, APP_VER);
  const num = v => v.split('.').reduce((a, x) => a * 1000 + +x, 0);
  for (let i = 1; i < list.length; i++) assert.ok(num(list[i - 1].v) > num(list[i].v), `${list[i - 1].v} before ${list[i].v}`);
  for (const c of list) assert.ok(c.items.length > 0, `version ${c.v} has notes`);
});

test('legal pages are present: terms, privacy, accessibility, copyright', () => {
  for (const id of ['lg-terms', 'lg-privacy', 'lg-a11y', 'lg-rights']) assert.ok(html.includes(`id="${id}"`), id);
  assert.match(html, /© 2026 wnizan/);
});
