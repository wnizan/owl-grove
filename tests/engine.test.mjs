// Unit tests for the puzzle engine, run with:  node --test tests/
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { G, html } from './load-game.mjs';

const solutionCells = (n, rowsToCols) => rowsToCols.map((x, i) => i * n + x);
const owlCells = owl => [...owl].map((v, k) => (v ? k : -1)).filter(k => k >= 0);

// One board is "valid" when: exactly one solution, pure logic reaches that same solution,
// the solution obeys every rule, and every region is one connected piece.
function checkBoard(n, p, label) {
  assert.equal(p.reg.length, n * n, `${label}: board size`);
  assert.equal(new Set(p.reg).size, n, `${label}: ${n} regions`);
  const sols = G.solve(n, p.reg, 2);
  assert.equal(sols.length, 1, `${label}: exactly one solution`);
  assert.deepEqual(solutionCells(n, sols[0]), p.sol, `${label}: stored solution is the solution`);
  const L = G.logic(n, p.reg);
  assert.ok(L, `${label}: solvable by logic alone, no guessing`);
  assert.deepEqual(owlCells(L.owl), p.sol, `${label}: logic reaches the true solution`);
  assert.equal(L.tier, p.tier, `${label}: reported tier`);
  const R = k => Math.floor(k / n), C = k => k % n;
  for (const a of p.sol) for (const b of p.sol) if (a < b) {
    assert.ok(R(a) !== R(b) && C(a) !== C(b) && p.reg[a] !== p.reg[b], `${label}: one owl per row, column and region`);
    assert.ok(Math.abs(R(a) - R(b)) > 1 || Math.abs(C(a) - C(b)) > 1, `${label}: owls never touch`);
  }
  for (let g = 0; g < n; g++) {
    const cells = p.reg.map((v, k) => (v === g ? k : -1)).filter(k => k >= 0), seen = new Set([cells[0]]), q = [cells[0]];
    while (q.length) { const k = q.pop(); for (const m of [k - n, k + n, C(k) ? k - 1 : -1, C(k) < n - 1 ? k + 1 : -1]) if (m >= 0 && m < n * n && p.reg[m] === g && !seen.has(m)) { seen.add(m); q.push(m); } }
    assert.equal(seen.size, cells.length, `${label}: region ${g} is connected`);
  }
}

test('the same level always gives the same board', () => {
  for (const [n, seed] of [[5, 1], [7, 33], [9, 120]]) {
    const a = G.generate(n, seed, 1, 5), b = G.generate(n, seed, 1, 5);
    assert.deepEqual(a.reg, b.reg);
    assert.deepEqual(a.sol, b.sol);
  }
});

test('career levels 1-150: valid boards, difficulty within the level range', () => {
  const widened = [];
  for (let L = 1; L <= 150; L++) {
    const s = G.careerSpec(L), p = G.generate(s.n, L, s.lo, s.hi);
    checkBoard(s.n, p, `career ${L}`);
    // the generator may widen the range by one step if a rare board takes too long; it never drops logic-solvability
    assert.ok(p.tier >= s.lo - 1 && p.tier <= s.hi + 1, `career ${L}: tier ${p.tier} near ${s.lo}-${s.hi}`);
    if (p.tier < s.lo || p.tier > s.hi) widened.push(L);
  }
  assert.ok(widened.length <= 8, `few widened levels (${widened.join(',')})`);
});

test('difficulty rises with the career', () => {
  const sizes = [1, 10, 25, 50, 100].map(L => G.careerSpec(L).n);
  assert.deepEqual(sizes, [...sizes].sort((a, b) => a - b), 'board size never shrinks');
  assert.equal(G.careerSpec(1).n, 5);
  assert.equal(G.careerSpec(200).n, 9);
  assert.ok(G.careerSpec(30).boss && G.careerSpec(30).lo >= 4, 'every tenth level from 20 is a hard boss');
  assert.ok(!G.careerSpec(31).boss);
});

test('daily puzzles for a whole year are valid and stay friendly', () => {
  for (let d = 0; d < 365; d++) {
    const [n, lo, hi] = G.DAYSPEC[d % 7], p = G.generate(n, 50000 + 20800 + d, lo, hi);
    checkBoard(n, p, `day ${d}`);
    // a daily puzzle should be finishable without hints: at most 8×8 and never needing look-ahead (tier 4+)
    assert.ok(n <= 8, `day ${d}: board at most 8×8`);
    assert.ok(p.tier <= 3, `day ${d}: no look-ahead needed (tier ${p.tier})`);
  }
});

test('random games in every size and difficulty are valid', () => {
  for (const n of [5, 6, 7, 8, 9]) for (const d of G.RNDD) for (let i = 0; i < 6; i++)
    checkBoard(n, G.generate(n, 777000 + n * 100 + i, ...d.r), `random ${n}x${n} ${d.t} #${i}`);
});

test('neighbouring regions never share a colour, and similar hues are avoided', () => {
  let similar = 0, pairs = 0;
  for (let L = 1; L <= 80; L++) {
    const s = G.careerSpec(L), p = G.generate(s.n, L, s.lo, s.hi), cols = G.regionColors(s.n, p.reg, L * 31 + s.n);
    assert.equal(new Set(cols).size, s.n, `level ${L}: every region has its own colour`);
    const n = s.n;
    for (let k = 0; k < n * n; k++) for (const m of [k % n < n - 1 ? k + 1 : -1, k + n < n * n ? k + n : -1]) {
      if (m < 0 || p.reg[k] === p.reg[m]) continue;
      pairs++;
      const h1 = G.HUES[G.COLORS.indexOf(cols[p.reg[k]])], h2 = G.HUES[G.COLORS.indexOf(cols[p.reg[m]])];
      if (h1 != null && h2 != null && Math.min(Math.abs(h1 - h2), 360 - Math.abs(h1 - h2)) < 30) similar++;
    }
  }
  assert.ok(similar / pairs < 0.02, `hardly any neighbouring regions with near-identical hues (${similar}/${pairs})`);
});

test('"Mark ×" hint: solving whole boards with it alone is always correct and never stuck', () => {
  for (const auto of [true, false]) for (let L = 1; L <= 120; L += auto ? 2 : 7) {
    const s = G.careerSpec(L), p = G.generate(s.n, L, s.lo, s.hi), n = s.n, M = Array(n * n).fill(0);
    G.setBoard(p, M, p.reg.map(g => G.COLORS[g]), auto);
    for (let step = 0; step < 500 && M.filter(v => v === 2).length < n; step++) {
      const d = G.deduce();
      assert.ok(d, `level ${L} (auto ${auto}): a next step always exists`);
      assert.ok(d.text && d.text.length > 20, 'every step comes with an explanation');
      if (d.kind === 'x') for (const k of d.cells) { assert.ok(!p.sol.includes(k), `level ${L}: never marks × on an owl`); M[k] = 1; }
      else if (d.kind === 'owl') { assert.ok(p.sol.includes(d.cells[0]), `level ${L}: forced owl is right`); M[d.cells[0]] = 2; }
      else assert.fail(`unexpected step ${d.kind}`);
    }
    assert.deepEqual(M.map((v, k) => (v === 2 ? k : -1)).filter(k => k >= 0), p.sol, `level ${L}: reaches the solution`);
  }
});

test('"Mark ×" hint spots a wrong × first', () => {
  const p = G.generate(6, 7, 1, 2), M = Array(36).fill(0);
  M[p.sol[2]] = 1;
  G.setBoard(p, M, p.reg.map(g => G.COLORS[g]));
  const d = G.deduce();
  assert.equal(d.kind, 'wrong');
  assert.deepEqual(d.cells, [p.sol[2]]);
});

test('boards never depend on device speed: no clock in the generator, same seed gives the same board', () => {
  const src = html.slice(html.indexOf('function generate('), html.indexOf('/*/ENGINE*/'));
  assert.ok(!/Date\.now|performance\.now/.test(src), 'the generator must not read the clock');
  for (const [n, seed, lo, hi] of [[8, 14, 3, 4], [8, 24, 3, 4], [9, 37, 4, 5], [7, 50123, 2, 3]]) {
    const a = G.generate(n, seed, lo, hi), b = G.generate(n, seed, lo, hi);
    assert.deepEqual(a.reg, b.reg, `seed ${seed}: same regions`);
  }
});

test('difficulty curve: each chapter climbs, and its challenge is the hardest board in it', () => {
  for (let ch = 1; ch <= 5; ch++) {
    const s = [];
    for (let L = ch * 10 + 1; L <= ch * 10 + 10; L++) { const c = G.careerSpec(L); s.push(G.generate(c.n, L, c.lo, c.hi, c.target, c.K).score); }
    const early = (s[0] + s[1] + s[2]) / 3, late = (s[6] + s[7] + s[8]) / 3;
    assert.ok(late > early, `chapter ${ch + 1} gets harder (${s.join(' ')})`);
    assert.ok(s[9] >= Math.max(...s.slice(0, 9)) - 2, `chapter ${ch + 1}: the challenge is the hardest (${s.join(' ')})`);
  }
});
