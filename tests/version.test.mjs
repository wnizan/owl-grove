// Release checks: one version number everywhere, and a history entry for it.
// The version lives in index.html (APP_VER); sw.js, package.json and CHANGELOG.md must match it,
// so an installed app always picks up a new release and players see what changed.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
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

test('sw.js caches every file in assets/, and the page asks for nothing from other sites', () => {
  const core = new Function('self', `${read('sw.js')}; return CORE;`)({ addEventListener() {} });
  const files = readdirSync(join(root, 'assets'), { recursive: true, withFileTypes: true }).filter(f => f.isFile()).map(f => join(f.parentPath, f.name).slice(root.length + 1).replaceAll('\\', '/'));
  assert.deepEqual(core.filter(f => f.startsWith('assets/')).sort(), files.sort());
  assert.doesNotMatch(html, /(?:src|href)=["']?https?:\/\/[^"']+\.(?:css|js|woff2?|png|webp|svg)|fonts\.(?:googleapis|gstatic)/);
});

test('app icons are named after their content, so installed games notice a new icon', () => {
  const used = [html, read('sw.js'), read('manifest.webmanifest')].flatMap(t => [...t.matchAll(/["'](icons\/[^"']+\.png)["']/g)].map(m => m[1]));
  assert.ok(used.length >= 8);
  for (const f of new Set(used)) {
    assert.ok(existsSync(join(root, f)), `${f} exists`);
    assert.ok(f.endsWith(`-${createHash('sha256').update(readFileSync(join(root, f))).digest('hex').slice(0, 8)}.png`), `${f}: the picture changed, so its name must too (art/appicon.py does it)`);
  }
});

test('the in-game version history starts with the current version and goes down', () => {
  const list = JSON.parse(html.match(/const CHANGES=(\[[\s\S]*?\n\]);\n/)[1]);
  assert.equal(list[0].v, APP_VER);
  const num = v => v.split('.').reduce((a, x) => a * 1000 + +x, 0);
  for (let i = 1; i < list.length; i++) assert.ok(num(list[i - 1].v) > num(list[i].v), `${list[i - 1].v} before ${list[i].v}`);
  for (const c of list) assert.ok(c.he.length > 0 && c.en.length === c.he.length, `version ${c.v} has notes in both languages`);
});

test('legal pages are present: terms, privacy, accessibility, copyright', () => {
  for (const id of ['lg-terms', 'lg-privacy', 'lg-a11y', 'lg-rights']) assert.ok(html.includes(`id="${id}"`), id);
  assert.match(html, /© 2026 wnizan/);
});
