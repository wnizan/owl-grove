// End-to-end tests: plays the real game in a headless Chromium browser (Edge or Chrome) at phone size.
// No packages to install: it talks to the browser over the DevTools protocol with Node's built-in WebSocket.
//   node tests/e2e.mjs            (set CHROME_PATH to use a specific browser)
import { createServer } from 'node:http';
import { readFile, mkdtemp, rm } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { spawn } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join, dirname, extname, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const sleep = ms => new Promise(r => setTimeout(r, ms));

/* ---------- a tiny static server for the game folder ---------- */
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.webmanifest': 'application/manifest+json', '.png': 'image/png', '.json': 'application/json', '.webp': 'image/webp', '.woff2': 'font/woff2' };
const server = createServer(async (req, res) => {
  const path = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname)).replace(/^([/\\])+/, '') || 'index.html';
  if (path.includes('..')) { res.writeHead(403).end(); return; }
  try { const body = await readFile(join(root, path)); res.writeHead(200, { 'content-type': TYPES[extname(path)] || 'application/octet-stream' }).end(body); }
  catch { res.writeHead(404).end(); }
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const base = `http://127.0.0.1:${server.address().port}/index.html`;

/* ---------- start a headless browser ---------- */
const candidates = [process.env.CHROME_PATH,
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Google/Chrome/Application/chrome.exe', '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].filter(Boolean);
const browserPath = candidates.find(p => existsSync(p));
if (!browserPath) { console.error('No Chrome/Edge found. Set CHROME_PATH.'); process.exit(2); }
const profile = await mkdtemp(join(tmpdir(), 'owl-e2e-'));
const port = 9300 + Math.floor(Math.random() * 500);
// CI runners (GitHub Actions on Ubuntu) block the browser's own sandbox, so it is turned off only there
const browser = spawn(browserPath, ['--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--mute-audio', ...(process.env.CI ? ['--no-sandbox'] : []),
  `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, 'about:blank'], { stdio: 'ignore' });

// wait up to 30 s for the browser to come up and open its first page (slow on busy CI runners)
let pageTarget;
for (let i = 0; i < 300 && !pageTarget; i++) {
  try { pageTarget = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'); } catch {}
  if (!pageTarget) await sleep(100);
}
if (!pageTarget) { console.error('The browser did not start within 30 seconds.'); browser.kill(); process.exit(3); }
const ws = new WebSocket(pageTarget.webSocketDebuggerUrl);
await new Promise(r => ws.addEventListener('open', r));
let msgId = 0; const pending = new Map(), consoleErrors = [];
ws.addEventListener('message', e => {
  const m = JSON.parse(e.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
  if (m.method === 'Runtime.exceptionThrown') consoleErrors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
  if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') consoleErrors.push(m.params.args.map(a => a.value ?? a.description).join(' '));
});
const cdp = (method, params = {}) => new Promise(r => { const id = ++msgId; pending.set(id, r); ws.send(JSON.stringify({ id, method, params })); });
await cdp('Runtime.enable'); await cdp('Page.enable');
await cdp('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });
// the language of the phone: Hebrew, unless a scenario says otherwise
const agent = (await cdp('Browser.getVersion')).result.userAgent.replace('Headless', '');
const phoneSpeaks = lang => cdp('Emulation.setUserAgentOverride', { userAgent: agent, acceptLanguage: lang });
await phoneSpeaks('he-IL,he');

// run code in the page; the helpers below are available to every snippet
const HELPERS = `
  const $=id=>document.getElementById(id), sleep=ms=>new Promise(r=>setTimeout(r,ms));
  const cellsEl=()=>[...document.querySelectorAll('#board .c')], v=k=>cellsEl()[k].dataset.v||'';
  const tapAt=k=>{const c=cellsEl()[k],r=c.getBoundingClientRect(),o={bubbles:true,clientX:r.left+r.width/2,clientY:r.top+r.height/2,pointerId:1,button:0,isPrimary:true};
    c.dispatchEvent(new PointerEvent('pointerdown',o));$('board').dispatchEvent(new PointerEvent('pointerup',o))};
  const dbl=async k=>{tapAt(k);await sleep(90);tapAt(k);await sleep(380)};
  // read the board from the screen (each region has its own colour) and solve it, like a player would
  const solveScreen=()=>{const cs=cellsEl(),n=Math.round(Math.sqrt(cs.length)),cols=cs.map(c=>c.style.getPropertyValue('--f')),ids=[...new Set(cols)],reg=cols.map(c=>ids.indexOf(c));
    let sol=null;const uc=[],ur=[],cur=[];const go=i=>{if(i===n){sol=cur.map((x,i)=>i*n+x);return true}for(let x=0;x<n;x++){const g=reg[i*n+x];if(uc[x]||ur[g]||(i&&Math.abs(cur[i-1]-x)<2))continue;uc[x]=ur[g]=1;cur[i]=x;if(go(i+1))return true;uc[x]=ur[g]=0}return false};go(0);return{n,sol}};
  const hearts=()=>document.querySelectorAll('#hearts svg:not(.off)').length;
  const noSideScroll=()=>document.documentElement.scrollWidth<=innerWidth+1;
  const closeGifts=async()=>{for(let i=0;i<3;i++){if(!$('login').hidden){$('lgget').click();await sleep(800)}if(!$('disc').hidden){$('pack').click();await sleep(1300);$('dgo').click();await sleep(300)}await sleep(200);if(!$('news').hidden){$('nwok').click();await sleep(300)}}};
  const store=()=>JSON.parse(localStorage.getItem('owl-grove-v1')||'null');
`;
async function run(body) {
  const r = await cdp('Runtime.evaluate', { expression: `(async()=>{${HELPERS}\n${body}\n})()`, awaitPromise: true, returnByValue: true });
  if (r.result.exceptionDetails) throw new Error(r.result.exceptionDetails.exception?.description || r.result.exceptionDetails.text);
  return r.result.result.value;
}
async function open(url = base, { clear = false } = {}) {
  if (clear) { await cdp('Page.navigate', { url }); await sleep(600); await run(`localStorage.clear();`); }
  await cdp('Page.navigate', { url }); await sleep(1600);
}

/* ---------- the scenarios ---------- */
const results = [];
async function scenario(name, fn) {
  if (process.env.ONLY && !new RegExp(process.env.ONLY).test(name)) return; // ONLY='pack|first' re-runs a few scenarios
  const before = consoleErrors.length, t0 = Date.now();
  try { await fn(); if (consoleErrors.length > before) throw new Error('console errors: ' + consoleErrors.slice(before).join(' | ')); results.push([name, true]); console.log(`✔ ${name} (${Date.now() - t0}ms)`); }
  catch (e) { results.push([name, false, e.message]); console.log(`✖ ${name}\n    ${e.message}`); }
}
const check = (cond, msg) => { if (!cond) throw new Error(msg); };

await scenario('first start: home screen, daily gift, nothing overflows the phone width', async () => {
  await open(base, { clear: true });
  const r = await run(`return{view:document.body.dataset.v,login:!$('login').hidden,fe:+$('fe').textContent,wide:noSideScroll(),level:$('hc-t').textContent}`);
  check(r.view === 'home', 'starts on the home screen');
  check(r.login, 'daily gift is offered');
  check(/שלב 1$/.test(r.level), 'career starts at level 1, got ' + r.level);
  check(r.wide, 'home screen fits the width');
  const g = await run(`$('lgget').click();await sleep(700);return{fe:+$('fe').textContent,login:!$('login').hidden}`);
  check(!g.login && g.fe > r.fe, 'gift adds feathers and closes');
});

await scenario('tutorial: mark × where an owl cannot sit, then double tap the one cell left; level 1 opens after', async () => {
  const r = await run(`await closeGifts();$('h-car').click();await sleep(400);const open=!$('tut').hidden,cell=k=>document.querySelector('#tut-b .c[data-i="'+k+'"]');
    const dbl2=async k=>{cell(k).click();await sleep(60);cell(k).click();await sleep(250)};
    cell(0).click();await sleep(400);const outside=$('tut-fb').textContent;
    const lessons=[[[12,13,15],14,0],[[10,14,15],13,12],[[4,5,6],7,15]],out={open,outside,xs:[],glow:[],wrongOwl:''};
    for(const [xs,ans,bad] of lessons){
      for(const k of xs){cell(k).click();await sleep(420)}
      out.xs.push(document.querySelectorAll('#tut-b .c svg.x').length);out.glow.push(cell(ans).classList.contains('tp'));
      if(!out.wrongOwl){await dbl2(bad);out.wrongOwl=$('tut-fb').textContent;await sleep(300)}
      await dbl2(ans);if($('tut-go').hidden)return{...out,stuck:ans};$('tut-go').click();await sleep(300)}
    await sleep(800);return{...out,closed:$('tut').hidden,view:document.body.dataset.v,seen:store().tut}`);
  check(r.open, 'the tutorial opens on the first press of the main button');
  check(/מתמקדים/.test(r.outside), 'a tap outside the outlined cells explains where to look: ' + r.outside);
  check(r.xs.join() === '3,3,3', 'the player marks × on the impossible cells in each lesson: ' + r.xs);
  check(r.glow.every(Boolean), 'once the × are in, the right cell glows');
  check(/המהבהבת/.test(r.wrongOwl), 'a wrong owl points to the glowing cell with a reason: ' + r.wrongOwl);
  check(!r.stuck, 'each lesson accepts its owl (stuck at ' + r.stuck + ')');
  check(r.closed && r.view === 'game' && r.seen === 1, 'after the last lesson, level 1 opens and the tutorial is remembered');
});

await scenario('taps: tap marks ×, tap again erases, double tap places an owl', async () => {
  const r = await run(`await closeGifts();$('h-car').click();await sleep(700);
    const {n,sol}=solveScreen(),empty=[...Array(n*n).keys()].find(k=>!sol.includes(k));
    const out={};tapAt(empty);await sleep(450);out.x=v(empty);tapAt(empty);await sleep(450);out.erased=v(empty);
    await dbl(sol[0]);out.owl=v(sol[0]);out.score=$('score').textContent;out.view=document.body.dataset.v;out.wide=noSideScroll();
    const sizes=new Set(cellsEl().map(c=>Math.round(c.getBoundingClientRect().width*10)));out.sameSize=sizes.size===1;return out`);
  check(r.view === 'game', 'career opens the game screen');
  check(r.x === 'x', 'one tap marks ×, got ' + r.x);
  check(r.erased === '' || r.erased === 'a', 'second tap erases, got ' + r.erased);
  check(r.owl === 'o', 'double tap places an owl');
  check(r.score !== '0', 'a correct owl scores points');
  check(r.sameSize, 'all cells are the same size');
  check(r.wide, 'game screen fits the width');
});

await scenario('mistake: costs a heart, turns into ×, cancels a bonus, no points taken', async () => {
  const r = await run(`const {n,sol}=solveScreen(),h0=hearts(),s0=$('score').textContent;
    const wrong=[...Array(n*n).keys()].find(k=>!sol.includes(k)&&!['o','a','x'].includes(v(k)));
    await dbl(wrong);await sleep(800);return{h0,h1:hearts(),cell:v(wrong),s0,s1:$('score').textContent,toast:$('toast').textContent}`);
  check(r.h1 === r.h0 - 1, `heart lost (${r.h0} → ${r.h1})`);
  check(r.cell === 'x', 'wrong owl becomes ×');
  check(r.s1 === r.s0, 'score is not reduced');
  check(/בונוס/.test(r.toast), 'player is told a bonus was cancelled: ' + r.toast);
});

await scenario('"Mark ×" hint: explains, highlights, applies, uses one hint', async () => {
  const r = await run(`const x0=+$('xbadge').textContent;$('hintx').click();await sleep(500);
    const shown={card:!$('hxc').hidden,text:$('hxt').textContent,targets:document.querySelectorAll('.c.tg').length,dim:document.querySelectorAll('.c.dim').length};
    $('hxgo').click();await sleep(600);return{...shown,x0,x1:+$('xbadge').textContent,mode:document.body.classList.contains('hintmode')}`);
  check(r.card && r.text.length > 20, 'hint card with an explanation');
  check(r.targets >= 1, 'cells to mark are highlighted');
  check(r.dim > 0, 'the rest of the board is dimmed');
  check(r.x1 === r.x0 - 1 && !r.mode, 'one hint used and the board is back to normal');
});

await scenario('"Find an owl" hint places a correct owl', async () => {
  const r = await run(`const h0=+$('hbadge').textContent,o0=cellsEl().filter(c=>c.dataset.v==='o').length;$('hint').click();await sleep(500);
    const {sol}=solveScreen();return{h0,h1:+$('hbadge').textContent,o0,o1:cellsEl().filter(c=>c.dataset.v==='o').length,right:cellsEl().every((c,k)=>c.dataset.v!=='o'||sol.includes(k))}`);
  check(r.o1 === r.o0 + 1 && r.right, 'one more owl, in a right place');
  check(r.h1 === r.h0 - 1, 'one owl hint used');
});

await scenario('progress is saved and restored after reloading', async () => {
  const before = await run(`await sleep(300);return cellsEl().map(c=>c.dataset.v==='o'?'o':c.dataset.v==='x'?'x':'.').join('')`);
  await open(base);
  const after = await run(`await closeGifts();$('h-car').click();await sleep(700);return cellsEl().map(c=>c.dataset.v==='o'?'o':c.dataset.v==='x'?'x':'.').join('')`);
  check(before === after, `same owls and × after reload\n    before ${before}\n    after  ${after}`);
});

await scenario('a save never lands on a different board (fingerprint)', async () => {
  await run(`const s=store();s.cur.car.f='not-this-board';localStorage.setItem('owl-grove-v1',JSON.stringify(s));`);
  await open(base);
  const r = await run(`await closeGifts();$('h-car').click();await sleep(700);return cellsEl().filter(c=>['o','x'].includes(c.dataset.v)).length`);
  check(r === 0, 'a save for another board is ignored');
});

await scenario('solving a level: celebration, score breakdown, pack meter, next level', async () => {
  const r = await run(`const {sol}=solveScreen();for(const k of sol){if(v(k)==='o')continue;if(v(k)==='x'){tapAt(k);await sleep(400)}await dbl(k)}
    await sleep(3800);
    const out={dancer:$('dOwl').innerHTML===document.querySelector('#owl').innerHTML,win:!$('win').hidden,stars:document.querySelectorAll('#stars svg.on').length,bd:$('wbd').textContent,score:$('wsc').textContent,go:$('go').textContent,meter:($('wpp')||{}).textContent,wide:noSideScroll()};
    $('go').click();await sleep(900);if(!$('disc').hidden){$('pack').click();await sleep(1300);$('dgo').click();await sleep(800)}
    out.level=$('g-lv').textContent;out.max=store().car.max;return out`);
  check(r.win, 'celebration opens');
  check(r.dancer, 'the dancing owl is the owl in use');
  check(r.stars >= 1 && r.stars <= 3, 'stars shown');
  check(/ינשופים במקום/.test(r.bd), 'score breakdown shown: ' + r.bd);
  check(+r.score.replace(/\D/g, '') > 0, 'level score counted up');
  check(r.wide, 'celebration fits the width');
  check(r.level === '2' && r.max >= 2, `next level opens and unlocks (level ${r.level}, max ${r.max})`);
});

await scenario('review fixes: an owl scores once, a new day keeps the unfinished game, a reload after winning moves on', async () => {
  // 1) remove a correct owl and place it again: no second score
  const a = await run(`$('g-home').click();await sleep(500);$('h-car').click();await sleep(800);const {sol}=solveScreen();const k=sol.find(i=>v(i)!=='o');
    await dbl(k);const s1=$('score').textContent;tapAt(k);await sleep(400);await dbl(k);return{s1,s2:$('score').textContent,lvl:store().car.lvl}`);
  check(a.s1 === a.s2, `re-placing the same owl does not score again (${a.s1} → ${a.s2})`);
  // 2) a new day: the startup save must not wipe the unfinished career board
  await run(`const s=store();s.login.claimed=null;s.login.last='2000-01-01';localStorage.setItem('owl-grove-v1',JSON.stringify(s))`);
  const before = await run('return store().cur.car.m');
  await open(base);
  const after = await run('return store().cur.car && store().cur.car.m');
  check(before && after === before, 'the unfinished board survives opening the game on a new day');
  // 3) finish the level, reload during the celebration: the home screen offers the next level
  const b = await run(`await closeGifts();$('h-car').click();await sleep(800);const {sol}=solveScreen();for(const k of sol){if(v(k)==='o')continue;if(v(k)==='x'){tapAt(k);await sleep(400)}await dbl(k)}await sleep(1600);return store().car.lvl`);
  await open(base);
  const c = await run(`await closeGifts();return{lvl:store().car.lvl,btn:$('hc-t').textContent}`);
  check(c.lvl === b + 1 && c.btn.includes(String(b + 1)), `after a reload the next level is offered (${b} → ${c.lvl}, ${c.btn})`);
});

await scenario('rating: a restart after losing all hearts costs a star; a random board pays only once', async () => {
  const solve = `const {sol}=solveScreen();for(const k of sol){if(v(k)==='o')continue;await dbl(k)}await sleep(3800)`;
  // 1) three wrong owls, start over, then a clean solve: two stars, and no clean-solve bonus
  await run(`const s=store();s.car={lvl:4,max:4};s.cur={};s.best={};localStorage.setItem('owl-grove-v1',JSON.stringify(s))`);
  await open(base);
  const a = await run(`await closeGifts();$('h-car').click();await sleep(900);const w=solveScreen(),free=()=>[...Array(w.n*w.n).keys()].find(k=>!w.sol.includes(k)&&!['o','a','x'].includes(v(k)));
    for(let i=0;i<3;i++){await dbl(free());await sleep(900)}await sleep(500);const asked=!$('ask').hidden;$('askn').click();await sleep(700);
    ${solve};return{asked,stars:document.querySelectorAll('#stars svg.on').length,bd:$('wbd').textContent}`);
  check(a.asked, 'running out of hearts offers a restart');
  check(a.stars === 2, 'a clean solve after a restart gives 2 stars, got ' + a.stars);
  check(!/בלי טעויות/.test(a.bd) && /זמן היעד/.test(a.bd), 'no clean-solve bonus, target time shown: ' + a.bd);
  // 2) replaying: 3 stars are possible, but nothing is paid twice
  const b = await run(`const s0=store();$('again').click();await sleep(900);${solve};const s1=store();return{stars:document.querySelectorAll('#stars svg.on').length,same:s0.score===s1.score&&s0.fe===s1.fe&&(s0.pp|0)===(s1.pp|0)}`);
  check(b.stars === 3, 'a clean, quick replay gives 3 stars, got ' + b.stars);
  check(b.same, 'a replay pays nothing');
  // 3) a random board pays the first time only
  const c = await run(`$('whome').click();await sleep(600);$('h-rnd').click();await sleep(300);document.querySelector('#rp-n [data-n="5"]').click();document.querySelector('#rp-d [data-d="0"]').click();$('rp-go').click();await sleep(1000);
    const p=store();${solve};const s0=store();$('again').click();await sleep(900);{${solve}}const s1=store();$('whome').click();await sleep(500);return{paid:s0.score>p.score,same:s0.score===s1.score&&s0.fe===s1.fe}`);
  check(c.paid && c.same, 'random board: paid once (' + JSON.stringify(c) + ')');
});

await scenario('results: no way around a mistake, no skipped pack, no leftovers', async () => {
  const wrong = `const free=()=>{const w=solveScreen();return[...Array(w.n*w.n).keys()].find(k=>!w.sol.includes(k)&&!['o','a','x'].includes(v(k)))}`;
  const solve = `for(const k of solveScreen().sol){if(v(k)==='o')continue;await dbl(k)}await sleep(1500)`;
  const seed = (o) => run(`const s=store();Object.assign(s,{cur:{},best:{},stars:{},re:{},pp:0,mode:'car'},${JSON.stringify(o)});localStorage.setItem('owl-grove-v1',JSON.stringify(s))`);
  const node = L => `$('h-path').click();await sleep(500);document.querySelector('.node[data-l="${L}"]').click();await sleep(700)`;
  // 1) the level being played, chosen again on the map, goes on with its mistakes
  await seed({ car: { lvl: 4, max: 4 }, best: { 'c-1': 50 } }); await open(base);
  const a = await run(`await closeGifts();${wrong};$('h-car').click();await sleep(700);await dbl(free());await sleep(700);const h1=hearts();$('g-home').click();await sleep(400);${node(4)};return{h1,h2:hearts()}`);
  check(a.h1 === 2 && a.h2 === 2, `the map does not give the hearts back (${a.h1} → ${a.h2})`);
  // 2) leaving it for another level and winning there does not clear the mistake either
  const b = await run(`$('g-home').click();await sleep(400);${node(1)};${solve};$('whome').click();await sleep(500);${node(4)};const h=hearts();${solve};return{h,st:store().stars['c-4']}`);
  check(b.h === 3 && b.st === 2, `a second try after a mistake gives 2 stars, got ${b.st}`);
  // 3) out of hearts, and home before the question appears: it waits for the board
  await seed({ car: { lvl: 4, max: 4 } }); await open(base);
  const c = await run(`await closeGifts();${wrong};$('h-car').click();await sleep(700);for(let i=0;i<2;i++){await dbl(free());await sleep(500)}await dbl(free());$('g-home').click();await sleep(1000);
    const home=$('ask').hidden;$('h-car').click();await sleep(900);const game=!$('ask').hidden;$('askn').click();await sleep(400);return{home,game}`);
  check(c.home && c.game, 'the out-of-hearts question shows only over the board: ' + JSON.stringify(c));
  // 4) a full pack opens also when the player goes home instead
  await seed({ car: { lvl: 4, max: 4 }, pp: 19 }); await open(base);
  const d = await run(`await closeGifts();$('h-car').click();await sleep(700);${solve};const ready=/חבילת/.test($('go').textContent);$('whome').click();await sleep(1000);const open=!$('disc').hidden;$('pack').click();await sleep(1300);$('dgo').click();await sleep(300);return{ready,open,view:document.body.dataset.v,left:!$('disc').hidden}`);
  check(d.ready && d.open && d.view === 'home' && !d.left, 'the pack opens on the home screen: ' + JSON.stringify(d));
  // 5) resetting while level 1 is open leaves nothing of the old board
  await seed({ car: { lvl: 1, max: 1 }, solved: 1 }); await open(base);
  const e = await run(`await closeGifts();${wrong};$('h-car').click();await sleep(700);await dbl(free());await sleep(700);$('g-set').click();await sleep(200);$('reset').click();$('reset').click();await sleep(500);return{cur:store().cur.car||null,max:store().car.max}`);
  check(!e.cur && e.max === 1, 'reset clears the open board: ' + JSON.stringify(e));
});

// daily missions: only a first win moves them, and each square of a board counts once
{
  const solve = `for(const k of solveScreen().sol){if(v(k)==='o')continue;await dbl(k)}await sleep(1500)`;
  const seedQ = o => run(`const s=store(),d=s.login.last;Object.assign(s,{cur:{},best:{},stars:{},re:{},pp:0,rk:null,daily:{done:{}},car:{lvl:4,max:4},rnd:{n:6,d:0,seed:7},q:{d,b:false,list:['owls','combo','solve3'].map(id=>({id,p:0,c:false}))}},${JSON.stringify(o || {})});localStorage.setItem('owl-grove-v1',JSON.stringify(s))`);
  const snap = `(()=>{const s=store();return{q:s.q.list.map(x=>x.p).join(),bal:[s.fe,s.score,s.pp|0,s.solved,s.inv.hint,s.inv.xh].join()}})()`;
  for (const [name, start] of [['career', `$('h-car').click()`], ['daily', `$('h-day').click()`], ['random', `$('h-rnd').click();await sleep(300);$('rp-go').click()`]])
    await scenario(`missions, ${name}: the first win counts, a replay changes nothing but still scores`, async () => {
      await open(base); await seedQ(); await open(base);
      const r = await run(`await closeGifts();${start};await sleep(1000);const a=${snap},n=solveScreen().n;${solve};const b=${snap};$('again').click();await sleep(800);if(!$('disc').hidden){$('pack').click();await sleep(1300);$('dgo').click();await sleep(300)}
        for(const k of solveScreen().sol){if(v(k)==='o')continue;await dbl(k)}const live=+$('score').textContent.replace(/\D/g,''),combo=$('combo').textContent;await sleep(1500);return{a,b,c:${snap},n,live,combo,stars:document.querySelectorAll('#stars svg').length}`);
      check(r.a.q === '0,0,0' && r.b.q === `${r.n},1,1` && r.a.bal !== r.b.bal, 'the first win moves the missions and pays: ' + JSON.stringify(r));
      check(r.c.q === r.b.q && r.c.bal === r.b.bal, 'a replay moves no mission and pays nothing: ' + JSON.stringify(r));
      check(r.live > 0 && /×/.test(r.combo) && r.stars === 3, 'a replay still has points, combo and stars: ' + JSON.stringify(r));
    });
  await scenario('missions: starting an unsolved board over, or reloading it, counts each owl once', async () => {
    await open(base); await seedQ(); await open(base);
    const p = `store().q.list[0].p`;
    const a = await run(`await closeGifts();$('h-car').click();await sleep(900);const {sol}=solveScreen();await dbl(sol[0]);await dbl(sol[1]);return ${p}`);
    await open(base);
    const r = await run(`await closeGifts();$('h-car').click();await sleep(900);const w=solveScreen(),free=()=>[...Array(w.n*w.n).keys()].find(k=>!w.sol.includes(k)&&!['o','a','x'].includes(v(k)));
      const kept=${p};for(let i=0;i<3;i++){await dbl(free());await sleep(500)}await sleep(700);$('askn').click();await sleep(700);await dbl(w.sol[0]);await dbl(w.sol[1]);const same=${p};await dbl(w.sol[2]);return{kept,same,next:${p}}`);
    check(a === 2 && r.kept === 2 && r.same === 2 && r.next === 3, `2 owls, reload, start over, the same 2, a new one: ${a}, ${JSON.stringify(r)}`);
  });
}

await scenario('daily puzzle: solve it, streak counts, then it leaves the home screen until tomorrow', async () => {
  const r = await run(`$('g-home').click();await sleep(600);$('h-day').click();await sleep(1200);
    const view=document.body.dataset.v,cells=cellsEl().length;const {sol}=solveScreen();for(const k of sol)await dbl(k);await sleep(3800);
    const win=!$('win').hidden;$('go').click();await sleep(900);if(!$('disc').hidden){$('pack').click();await sleep(1300);$('dgo').click();await sleep(800)}
    return{view,cells,win,home:document.body.dataset.v,gone:$('h-day').hidden,sc:$('hsc').textContent,done:Object.keys(store().daily.done).length}`);
  check(r.view === 'game' && r.cells >= 36, 'daily board opens');
  check(r.win, 'daily celebration');
  check(r.done >= 1, 'daily marked done');
  check(r.home === 'home' && r.gone && /\d/.test(r.sc), 'solved daily leaves the home screen until tomorrow; the home screen shows the score (' + r.sc + ')');
});

await scenario('random game: pick 8×8 hard, get an 8×8 board', async () => {
  const r = await run(`$('h-rnd').click();await sleep(300);document.querySelector('#rp-n [data-n="8"]').click();document.querySelector('#rp-d [data-d="2"]').click();$('rp-go').click();await sleep(1500);
    return{cells:cellsEl().length,sub:$('g-sub').textContent,fill:$('board').getBoundingClientRect().width/innerWidth}`);
  check(r.cells === 64, '8×8 board, got ' + r.cells);
  check(/קשה/.test(r.sub), 'labelled hard');
  check(r.fill > .88, 'a large board uses almost the whole phone width (' + Math.round(r.fill * 100) + '%)');
});

await scenario('path, album, rewards and help screens open and close', async () => {
  const r = await run(`$('g-home').click();await sleep(600);const out={};
    $('h-path').click();await sleep(500);out.nodes=document.querySelectorAll('.node').length;out.locked=document.querySelectorAll('.node.lock').length;$('pback').click();await sleep(200);
    $('h-alb').click();await sleep(400);out.cards=document.querySelectorAll('#agrid .hcard').length;const ls=document.querySelector('#agrid .hcard.lock svg');out.shadow=getComputedStyle(ls).filter;out.inner=[...ls.querySelectorAll('*')].some(e=>getComputedStyle(e).filter!=='none');$('aback').click();await sleep(200);
    $('h-rew').click();await sleep(400);out.shop=document.querySelectorAll('[data-buy]').length;out.quests=document.querySelectorAll('[data-q]').length;$('rback').click();await sleep(200);
    $('h-help').click();await sleep(300);out.help=!$('helpv').hidden;$('hback').click();await sleep(200);
    out.locked2=document.body.classList.contains('lock');return out`);
  check(r.nodes > 5 && r.locked > 0, 'path shows levels, future ones locked');
  check(r.cards === 16, '16 album cards');
  check(r.shadow.includes('brightness(0)') && !r.inner, 'locked owls are shadows, with the filter on the svg itself (Safari ignores one inside it)');
  check(r.shop >= 4 && r.quests === 3, 'shop and 3 daily missions');
  check(r.help, 'help screen opens');
  check(!r.locked2, 'page scrolls again after closing');
});

await scenario('old save from the first version migrates safely', async () => {
  await run(`localStorage.setItem('owl-grove-v1',JSON.stringify({mode:'lv',diff:2,lvl:[12,3,7,1,1],best:{'5-1':30,'5-2':40,'6-1':60},stars:{'5-1':3},cur:{0:{k:'5-12',m:'2200100000020000000000000',t:5,done:true}},coll:{1:2,9:1},skin:9,fe:310,inv:{hint:7,freeze:1},login:{last:'2020-01-01',streak:4,total:9,claimed:'2020-01-01'}}))`);
  await open(base);
  const r = await run(`const s0=store();await closeGifts();const s=store();return{v:s0.v,car:s0.car.lvl,fe:s0.fe,skin:s0.skin,coll:Object.keys(s0.coll),oldBoard:'5-1' in s0.best,xh:s0.inv.xh}`);
  check(r.v === 3, 'save upgraded');
  check(r.car === 4, 'career resumes after 3 solved levels → level 4, got ' + r.car);
  check(r.fe === 310 && r.skin === 9 && r.coll.includes('9') && r.coll.length === 2, `feathers, chosen owl and album kept (${JSON.stringify(r)})`);
  check(!r.oldBoard, 'old board results dropped');
  check(r.xh > 0, 'new × hints added');
});

await scenario('owl pack: fits the phone, no sideways scroll, clear "use this owl" button', async () => {
  await run(`const s=store();s.fe=999;localStorage.setItem('owl-grove-v1',JSON.stringify(s))`);
  await open(base);
  const r = await run(`await closeGifts();$('h-rew').click();await sleep(500);document.querySelector('[data-buy=pack]').click();await sleep(800);
    const packOpen=!$('disc').hidden,ox=getComputedStyle($('disc')).overflowX;$('pack').click();await sleep(1500);
    const c=document.querySelector('#dcard .hcard').getBoundingClientRect(),fits=c.left>=0&&c.right<=innerWidth;
    const b=$('duse'),label=b.textContent,was=b.disabled;let after='';if(!was){b.click();await sleep(300);after=b.textContent}
    const id=+b.dataset.id;$('dgo').click();await sleep(400);$('rback').click();await sleep(200);return{packOpen,ox,fits,label,after,id,skin:store().skin,was}`);
  check(r.packOpen, 'a pack opens from the shop');
  check(r.ox === 'hidden', 'the pack screen never scrolls sideways');
  check(r.fits, 'the card fits the screen width');
  check(/לשחק איתו|בשימוש/.test(r.label), 'clear button: ' + r.label);
  if (!r.was) check(/בשימוש/.test(r.after) && r.skin === r.id, 'pressing it puts that owl on the board');
});

await scenario('going back: one step at a time, and never to a finished board', async () => {
  const r = await run(`await closeGifts();const out={},top=()=>document.elementFromPoint(innerWidth/2,innerHeight*.7)?.closest('.view,.ov,#homev,#gamev')?.id,back=async()=>{history.back();await sleep(400)};
    $('h-alb').click();await sleep(400);document.querySelector('#agrid .hcard:not(.lock)').click();await sleep(400);out.a=[top()];await back();out.a.push(top());await back();out.a.push(top());
    $('h-car').click();await sleep(800);$('hintx').click();await sleep(400);await back();out.b=[!$('hxc').hidden,document.body.dataset.v];await back();out.b.push(document.body.dataset.v);
    $('h-car').click();await sleep(800);const {sol}=solveScreen(),l0=$('g-lv').textContent;for(const k of sol){if(v(k)==='o')continue;if(v(k)==='x'){tapAt(k);await sleep(420)}await dbl(k)}await sleep(2600);
    out.win=!$('win').hidden;$('wpath').click();await sleep(600);$('pback').click();await sleep(900);
    out.c=[document.body.dataset.v,+$('g-lv').textContent-+l0,cellsEl().filter(c=>c.dataset.v==='o').length,document.body.classList.contains('lock')];await back();out.home=document.body.dataset.v;return out`);
  check(r.a.join() === 'zoom,album,homev', 'back closes the card, then the collection: ' + r.a);
  check(r.b.join() === 'false,game,home', 'back closes the hint and stays on the board, then goes home: ' + r.b);
  check(r.win, 'level solved');
  check(r.c.join() === 'game,1,0,false', 'closing the map after a win opens the next level, not the solved board: ' + r.c);
  check(r.home === 'home', 'and back from there goes home');
});

await scenario('owls on the board come alive: each blinks, tilts or looks aside within 10-30 seconds', async () => {
  const r = await run(`$('h-car').click();await sleep(800);const {sol}=solveScreen();await dbl(sol[0]);await dbl(sol[1]);
    const seen=new Set(),lid=document.querySelector('#owlz image').getAttribute('href');
    for(let i=0;i<34;i++){await sleep(1000);for(const k of sol.slice(0,2)){const c=cellsEl()[k];for(const a of ['i-blink','i-blink2','i-tilt'])if(c.classList.contains(a))seen.add(k);if(c.querySelector('svg.o').style.getPropertyValue('--gx'))seen.add(k)}}
    return{moved:seen.size,lid}`);
  check(r.moved === 2, 'both placed owls moved at least once in 34 seconds (' + r.moved + ')');
  check(/^assets\/owls\/\d+-1\.webp$/.test(r.lid), 'a blink shows the closed-eyes picture of the owl in use: ' + r.lid);
});

// the words differ in length, so everything about room on the screen is checked in both languages
for (const [lang, phone] of [['Hebrew', 'he-IL,he'], ['English', 'en-US,en']]) {
  await phoneSpeaks(phone);

  await scenario(`the owl above the board never covers the rules, on any phone height (${lang})`, async () => {
    await open(base, { clear: true });
    const sky = await run(`const c=()=>document.querySelector('meta[name=theme-color]').content,out=[];await closeGifts();out.push(c());$('h-car').click();await sleep(400);if(!$('tut').hidden)$('tut-skip').click();await sleep(1500);out.push(c());return out`);
    check(sky[0] === '#7bc8ec' && sky[1] === '#c0dfea', 'the status bar takes the colour of the sky: ' + sky);
    const bad = []; let seen = 0;
    for (const [w, h] of [[320, 568], [360, 560], [375, 553], [320, 640], [360, 740], [360, 800], [390, 844], [411, 800], [412, 783], [412, 915], [600, 800], [768, 1024]]) {
      await cdp('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: true }); await sleep(500);
      const r = await run(`const p=$('pal'),a=p.getBoundingClientRect(),c=getComputedStyle(p),t=$('rstrip');
        return{on:c.display!=='none'&&c.visibility!=='hidden',strip:!t.hidden&&t.offsetHeight>0,cut:Math.max(...[...t.children].map(d=>d.scrollWidth-d.clientWidth)),fits:document.querySelector('.ctrl').getBoundingClientRect().bottom<=innerHeight,over:t.getBoundingClientRect().bottom-(a.top+a.height*.125),
          apart:[...t.children].every((d,i)=>{const s=d.children[0].getBoundingClientRect(),w=d.children[1].getBoundingClientRect(),n=t.children[i+1]?.children[1].getBoundingClientRect();return Math.abs(s.left+s.width/2-w.left-w.width/2)<2&&w.top-s.bottom<8&&(!n||Math.max(w.left-n.right,n.left-w.right)>=6)})}`);
      if (r.on) seen++;
      if (!r.strip || !r.apart || r.cut > 0 || !r.fits || (r.on && r.over > 0)) bad.push(`${w}x${h} ${JSON.stringify(r)}`);
    }
    await cdp('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });
    check(!bad.length, 'covered or cut on ' + bad.join(', '));
    check(seen >= 4, 'the owl is still there on ordinary phones: ' + seen);
  });

  await scenario(`tutorial: the lesson and its buttons are in sight on small screens too (${lang})`, async () => {
    const bad = [];
    for (const [w, h] of [[375, 549], [320, 454], [320, 568], [360, 560], [390, 664], [667, 331]]) {
      await cdp('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: true });
      await open(base, { clear: true });
      const r = await run(`const out=[],see=id=>{const b=$(id).getBoundingClientRect();if(!b.height||b.top<0||b.bottom>innerHeight)out.push(id+' '+Math.round(b.top)+'-'+Math.round(b.bottom))};
        await closeGifts();$('h-car').click();await sleep(700);see('tut-t');see('tut-skip');
        for(const c of document.querySelectorAll('#tut-b .c.tf')){c.click();c.click();if(!$('tut-go').hidden)break}
        await sleep(100);see('tut-t');see('tut-fb');see('tut-go');see('tut-skip');return out`);
      if (r.length) bad.push(`${w}x${h}: ${r.join(', ')}`);
    }
    await cdp('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });
    check(!bad.length, 'out of sight on ' + bad.join(' | '));
  });

  await scenario(`home: the sign hangs from the branch and the menu is in sight, on any phone (${lang})`, async () => {
    const bad = [];
    for (const [w, h] of [[375, 553], [320, 568], [360, 560], [375, 600], [390, 664], [360, 720], [390, 844], [600, 800], [820, 1180]]) {
      await cdp('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: true });
      await open(base, { clear: true });
      const r = await run(`await closeGifts();await sleep(2600);$('install').hidden=false;$('hsc').textContent='148,210';$('fe').textContent='1,235';const q=s=>document.querySelector(s).getBoundingClientRect(),B=q('.branch'),C=q('.career'),out=[];
        if(B.left>C.left||B.right<C.right)out.push('the branch is narrower than the sign');
        const bark=B.top+B.height*.47,wood=B.top+B.height*.72,rope=C.top-C.height*.737+parseFloat(getComputedStyle(document.querySelector('.career'),'::before').clipPath.slice(6));
        if(wood>C.top)out.push('the sign covers the branch');if(rope<bark-9||rope>wood)out.push('the ropes end at '+Math.round(rope)+', the branch is at '+Math.round(bark)+'-'+Math.round(wood));
        if(q('.hnav').bottom>innerHeight)out.push('menu out of sight');if(q('.hero-owl').top<q('h1').bottom-10)out.push('the owl covers the title');return out`);
      if (r.length) bad.push(`${w}x${h}: ${r.join(', ')}`);
    }
    await cdp('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });
    check(!bad.length, bad.join(' | '));
  });

  await scenario(`win screen: everything down to the small buttons is in sight on small screens, also with the lucky line (${lang})`, async () => {
    const bad = [];
    for (const [w, h] of [[375, 549], [320, 480], [320, 568], [360, 560], [390, 664], [412, 780]]) {
      await cdp('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: true });
      await open(base, { clear: true });
      const r = await run(`await closeGifts();$('h-car').click();await sleep(500);if(!$('tut').hidden)$('tut-skip').click();await sleep(700);Math.random=()=>0;for(const k of solveScreen().sol){if(v(k)==='o')continue;await dbl(k)}await sleep(3800);
        const out=[],W=$('win');if(W.hidden)return['no win screen'];if(!document.querySelector('.pill.lucky'))out.push('no lucky line');if(W.scrollHeight>W.clientHeight)out.push('scrolls '+W.scrollHeight);
        for(const id of ['wt','go','again','wpath','whome']){const b=$(id).getBoundingClientRect();if(!b.height||b.top<0||b.bottom>innerHeight)out.push(id+' '+Math.round(b.top)+'-'+Math.round(b.bottom))}
        const sg=document.querySelector('.stage').getBoundingClientRect().height;if(sg<90)out.push('tiny owl '+sg);return out`);
      if (r.length) bad.push(`${w}x${h}: ${r.join(', ')}`);
    }
    await cdp('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });
    check(!bad.length, 'out of sight on ' + bad.join(' | '));
  });
}
await phoneSpeaks('he-IL,he');

await scenario('a long press never selects words, on any screen', async () => {
  await open(base, { clear: true });
  const r = await run(`return[...document.body.querySelectorAll('*')].filter(e=>!['SCRIPT','STYLE'].includes(e.tagName)&&getComputedStyle(e).userSelect!=='none').length`);
  check(r === 0, r + ' elements can be selected');
});

await scenario('tutorial: a double tap seats the owl even when the phone sends one click for two taps', async () => {
  await open(base, { clear: true });
  const r = await run(`await closeGifts();$('h-car').click();await sleep(700);
    const tap=c=>{const b=c.getBoundingClientRect(),o={bubbles:true,clientX:b.left+b.width/2,clientY:b.top+b.height/2,pointerId:1,button:0,isPrimary:true};for(const t of ['pointerdown','pointerup'])c.dispatchEvent(new PointerEvent(t,o))};
    for(const c of document.querySelectorAll('#tut-b .c.tf')){tap(c);tap(c);c.dispatchEvent(new MouseEvent('click',{bubbles:true,detail:1}));if(!$('tut-go').hidden)break}
    return !$('tut-go').hidden`);
  check(r, 'the owl was not seated');
});

await scenario('two quick taps never enlarge the page on an iPhone', async () => {
  await open(base, { clear: true });
  const r = await run(`return getComputedStyle(document.documentElement).touchAction+' '+getComputedStyle($('board')).touchAction`);
  check(r === 'manipulation none', r); // Chrome has no such zoom to try, so the rule itself is checked
});

await scenario('double tap: understood even when the phone is busy; two slow taps are still two taps', async () => {
  await cdp('Emulation.setTouchEmulationEnabled', { enabled: true });
  await open(base, { clear: true });
  const touch = async (p, gap) => { const sent = []; for (let i = 0; i < 2; i++) { sent.push(cdp('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [p] })); await sleep(20); sent.push(cdp('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] })); await sleep(gap); } await Promise.all(sent); await sleep(300); };
  const busy = sel => `document.querySelector('${sel}').addEventListener('pointerup',()=>{const t=performance.now();while(performance.now()-t<600);},{once:true});`; // the page is stuck right after the first tap
  const mid = `const mid=e=>{const r=e.getBoundingClientRect();return{x:r.left+r.width/2,y:r.top+r.height/2}};`;
  const t = await run(`${mid}await closeGifts();$('h-car').click();await sleep(700);${busy('#tut-b')}return mid(document.querySelector('#tut-b .c[data-i="0"]'))`);
  await touch(t, 90);
  const tut = await run(`const m=$('tut-fb').textContent;$('tut-skip').click();await sleep(900);return m`);
  check(/לא יכול לשבת/.test(tut), 'the tutorial took it as a double tap: ' + tut);
  const b = await run(`${mid}const {sol}=solveScreen();${busy('#board')}return{k:sol[0],j:sol[1],p:mid(cellsEl()[sol[0]]),q:mid(cellsEl()[sol[1]])}`);
  await touch(b.p, 90);
  check(await run(`return v(${b.k})`) === 'o', 'the board seated an owl');
  await touch(b.q, 450);
  check(await run(`return v(${b.j})`) !== 'o', 'two slow taps do not seat an owl');
  await cdp('Emulation.setTouchEmulationEnabled', { enabled: false });
});

await scenario('language: the game speaks the language of the phone, unless the player chose one in the settings', async () => {
  const now = `const now=()=>({lang:document.documentElement.lang,dir:document.documentElement.dir,play:$('hc-t').textContent,title:document.title,app:document.querySelector('link[rel=manifest]').getAttribute('href'),name:document.querySelector('meta[name=apple-mobile-web-app-title]').content,on:document.querySelector('#o-lang [aria-pressed=true]').dataset.l});`;
  const pick = l => `$('settings').click();await sleep(200);document.querySelector('#o-lang [data-l="${l}"]').click();await sleep(200);const st=$('st').textContent;$('close-set').click();`;
  const at = async () => { await open(base); return run(`${now}await closeGifts();return now()`); };
  await open(base, { clear: true });
  const he = await at(); check(he.lang === 'he' && he.dir === 'rtl' && /שלב 1/.test(he.play) && he.on === '' && he.app === 'manifest.webmanifest', 'a Hebrew phone: ' + JSON.stringify(he));
  // another language on the phone, with no choice made
  await phoneSpeaks('en-GB,en,he'); const en = await at(); check(en.lang === 'en' && en.dir === 'ltr' && /level 1/.test(en.play) && en.title === 'The Owl · Logic Puzzles' && en.app === 'manifest-en.webmanifest', 'an English phone: ' + JSON.stringify(en));
  await phoneSpeaks('fr-FR,fr'); check((await at()).lang === 'en', 'a language the game does not speak: English');
  await phoneSpeaks('fr-FR,fr,he'); check((await at()).lang === 'he', 'French first and Hebrew second: Hebrew');
  // a choice wins over the phone, at once and after a reload, and also after a reset
  const a = await run(`${now}${pick('en')}return{...now(),st}`); check(a.lang === 'en' && a.dir === 'ltr' && a.on === 'en' && a.st === 'Settings' && a.app === 'manifest-en.webmanifest' && a.name === 'The Owl' && /level 1/.test(a.play), 'English chosen: ' + JSON.stringify(a));
  check((await at()).lang === 'en', 'the choice is kept');
  const b = await run(`${now}$('settings').click();$('reset').click();$('reset').click();await sleep(400);return now()`); check(b.lang === 'en' && b.on === 'en', 'a reset does not touch the language: ' + JSON.stringify(b));
  const c = await run(`${now}${pick('')}return now()`); check(c.lang === 'he' && c.on === '' && c.app === 'manifest.webmanifest' && c.name === 'הינשוף', 'back to the language of the phone: ' + JSON.stringify(c));
  // the phone changes its language while the game is open, in the middle of a level
  const d = await run(`$('h-car').click();await sleep(500);if(!$('tut').hidden)$('tut-skip').click();await sleep(700);await dbl(solveScreen().sol[0]);return{lbl:$('g-lbl').textContent,score:$('score').textContent,o:cellsEl().filter(c=>c.dataset.v==='o').length}`);
  await phoneSpeaks('en-US,en');
  const e = await run(`await sleep(2300);return{lbl:$('g-lbl').textContent,sub:$('g-sub').textContent,score:$('score').textContent,o:cellsEl().filter(c=>c.dataset.v==='o').length,cell:cellsEl()[0].getAttribute('aria-label')}`);
  await phoneSpeaks('he-IL,he');
  check(d.lbl === 'שלב' && e.lbl === 'Level' && /^Row 1, column 1/.test(e.cell) && e.score === d.score && e.o === 1, 'the open board follows and loses nothing: ' + JSON.stringify([d, e]));
});

await scenario('English: no Hebrew is left on any screen, and a level is played to its end', async () => {
  await phoneSpeaks('en-US,en'); await open(base, { clear: true });
  const r = await run(`const bad=[],seen=n=>{for(const e of document.querySelectorAll('body *')){if(e.closest('script,style,#o-lang')||!e.checkVisibility())continue;const t=[...e.childNodes].filter(x=>x.nodeType===3).map(x=>x.data).join(' ')+' '+(e.getAttribute('aria-label')||'')+(e.title||'');if(/[\u0590-\u05FF]|undefined|NaN/.test(t))bad.push(n+': '+t.trim().slice(0,60))}if(!noSideScroll())bad.push(n+' is too wide')};
    seen('gift');await closeGifts();seen('home');$('h-car').click();await sleep(400);seen('tutorial');for(const c of document.querySelectorAll('#tut-b .c.tf')){c.click();await sleep(400);seen('tutorial ×')}$('tut-skip').click();await sleep(700);seen('board');
    $('hintx').click();await sleep(400);seen('hint');$('hxgo').click();await sleep(400);const {n,sol}=solveScreen();await dbl([...Array(n*n).keys()].find(k=>!sol.includes(k)&&!['o','a','x'].includes(v(k))));seen('mistake');await sleep(800);$('hint').click();await sleep(300);seen('find');
    for(const k of sol){if(v(k)==='o')continue;if(v(k)==='x'){tapAt(k);await sleep(400)}await dbl(k)}await sleep(3800);const win=!$('win').hidden;document.querySelector('.wmore').open=true;seen('win');$('whome').click();await sleep(500);
    for(const [b,x] of [['h-path','pback'],['h-alb','aback'],['h-rew','rback']]){$(b).click();await sleep(400);seen(b);$(x).click();await sleep(200)}
    $('h-help').click();await sleep(200);$('h-about').click();document.querySelectorAll('details').forEach(d=>d.open=true);await sleep(200);seen('help and about');$('abback').click();$('hback').click();
    $('h-rnd').click();await sleep(300);seen('random');$('rp-x').click();$('settings').click();await sleep(200);$('reset').click();seen('settings');$('close-set').click();return{bad:[...new Set(bad)],win}`);
  await phoneSpeaks('he-IL,he');
  check(r.win, 'level 1 is solved'); check(!r.bad.length, r.bad.join(' | '));
});

/* ---------- report ---------- */
ws.close(); browser.kill(); server.close();
await sleep(300); await rm(profile, { recursive: true, force: true }).catch(() => {});
const failed = results.filter(r => !r[1]);
console.log(`\n${results.length - failed.length}/${results.length} end-to-end scenarios passed`);
process.exit(failed.length ? 1 : 0);
