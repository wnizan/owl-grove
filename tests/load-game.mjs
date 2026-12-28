// Loads the pure parts of the game (board generator, solvers, colours, hint logic) straight out of index.html,
// so the tests always check the exact code that ships. Nothing is copied by hand.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
export const html = readFileSync(join(root, 'index.html'), 'utf8');

const between = (a, b) => {
  const i = html.indexOf(a), j = html.indexOf(b, i + a.length);
  if (i < 0 || j < 0) throw new Error(`index.html changed: cannot find "${a}" … "${b}"`);
  return html.slice(i, j);
};
const lineStarting = s => {
  const i = html.indexOf(s);
  if (i < 0) throw new Error(`index.html changed: cannot find "${s}"`);
  return html.slice(i, html.indexOf('\n', i));
};

const engine = between('/*ENGINE*/', '/*/ENGINE*/').replace('/*ENGINE*/', '');
const specs = ['const COLORS=', 'const HUES=', 'const CAREER=', 'const DAYSPEC=', 'const RNDD='].map(lineStarting).join('\n') + '\n' + between('function careerSpec(', '\nconst TIER_W=');
const colours = between('function regionColors(', '/* screens */');
const hints = between('let HX=null;', 'function hintX(){');
export const TEXT = new Function(`${between('/*TEXT*/', '/*/TEXT*/')}\nreturn TEXT`)();

// deduce() reads the live board (P, M, RC) and settings (S); the harness lets tests set them.
const factory = new Function('T', `${engine}\n${specs}\n${colours}\nlet P,M,RC,S={auto:true};\n${hints}
return { generate, solve, logic, placeOwls, grow, mulberry, careerSpec, regionColors, deduce, CAREER, DAYSPEC, RNDD, COLORS, HUES,
  setBoard(p, m, rc, auto = true) { P = p; M = m; RC = rc; S.auto = auto; } };`);

export const G = factory(TEXT.he), GEN = factory(TEXT.en); // the same game in Hebrew and in English

// The economy: prices, prizes, stars and points.
export const E = new Function(`${between('const ECON=', 'let S={v:VER')}
return { ECON, LOGIN, QUESTS, starTime, starsFor, owlPts, bonuses, feathersFor, packPts };`)();
