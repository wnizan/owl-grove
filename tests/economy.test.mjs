// Guards the pace of the game: prizes must stay a treat. If a number is changed on purpose, change its limit here too.
import test from 'node:test';
import assert from 'node:assert/strict';
import { G, E } from './load-game.mjs';

const { ECON, LOGIN, QUESTS } = E;
const board = L => { const c = G.careerSpec(L); return G.generate(c.n, L, c.lo, c.hi, c.target, c.K); };
const levelPoints = (n, diff, t) => {
  const b = E.bonuses(n, diff, t, E.starTime(n, diff));
  let owls = 0; for (let i = 1; i <= n; i++) owls += E.owlPts(n, i);
  return { total: owls + b.fin + b.clean + b.spd, ...b };
};

test('three stars need a clean solve inside the target time', () => {
  assert.equal(E.starsFor(0, 100, 100), 3);
  assert.equal(E.starsFor(0, 101, 100), 2);
  assert.equal(E.starsFor(1, 10, 100), 2);
  assert.equal(E.starsFor(2, 10, 100), 1);
});

test('the target time is fair: more for bigger and harder boards, from one minute to seven', () => {
  for (const L of [1, 5, 10, 15, 20, 25, 35, 45, 60, 80]) {
    const b = board(L), s = E.starTime(b.n, b.score);
    assert.ok(s >= 60 && s <= 420, `level ${L}: ${s}s`);
  }
  assert.ok(E.starTime(9, 80) > E.starTime(7, 45) && E.starTime(7, 45) > E.starTime(5, 20));
});

test('points: a perfect solve of a small board is worth about 200, and hard boards are worth clearly more', () => {
  const small = levelPoints(5, 20, 40).total, big = levelPoints(9, 80, 200).total;
  assert.ok(small >= 150 && small <= 300, `5×5: ${small}`);
  assert.ok(big >= 2 * small && big <= 700, `9×9: ${big}`);
});

test('a slow solve gets no speed bonus and never a negative one', () => {
  assert.equal(E.bonuses(7, 45, 9999, 170).spd, 0);
});

test('a day of 10 levels and the daily puzzle: at most two packs and about three hints of feathers', () => {
  let fe = 0, pp = 0;
  for (let i = 0; i < 10; i++) { fe += E.feathersFor(8, 3, 'car'); pp += E.packPts(8, 3, 'car'); }
  fe += E.feathersFor(8, 3, 'day') + ECON.challenge + ECON.chestFe + ECON.questFe + 3 * Math.max(...QUESTS.map(q => q.r)) + Math.max(...LOGIN.map(l => l.fe));
  pp += E.packPts(8, 3, 'day') + ECON.challengePack;
  assert.ok(pp / ECON.packGoal <= 2, `${pp} pack points`);
  assert.ok(fe / ECON.hintPrice <= 3.6, `${fe} feathers`);
  assert.ok(fe < ECON.packPrice * 1.1, `${fe} feathers buy about one pack at most`);
});

test('small random boards cannot be farmed for packs', () => {
  for (const n of [5, 6]) assert.equal(E.packPts(n, 3, 'rnd'), 0);
  assert.ok(E.feathersFor(5, 3, 'rnd') <= 2);
});
