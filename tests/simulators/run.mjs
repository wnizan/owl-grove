// Plays the published game on a phone simulator with real touches, and saves pictures and a report.
//   node tests/simulators/run.mjs android|ios <url> <out-dir>     (url "local" plays the files of this checkout)
// Android: Chrome in the emulator, driven over the DevTools protocol (adb). iOS: Safari in the simulator, touched by a UI test.
import { execFileSync, spawn } from 'node:child_process';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { join, extname, normalize, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const [, , platform, where, out] = process.argv;
let url = where, server = null;
const ASK = `<script>window.__err=[];addEventListener('error',e=>__err.push(e.message));addEventListener('unhandledrejection',e=>__err.push(String(e.reason)));(async()=>{const F=(async()=>{}).constructor;for(;;)try{const m=await(await fetch('http://localhost:8081/ask',{method:'POST'})).json();if(!m)continue;let o;try{o={v:await F(m.body)()}}catch(e){o={e:String(e)}}await fetch('http://localhost:8081/',{method:'POST',body:JSON.stringify({id:m.id,...o})})}catch(e){await new Promise(r=>setTimeout(r,500))}})()</script>`;
if (where === 'local') {
  const root = join(dirname(fileURLToPath(import.meta.url)), '../..'), T = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.webmanifest': 'application/manifest+json', '.png': 'image/png', '.json': 'application/json', '.webp': 'image/webp', '.woff2': 'font/woff2' };
  server = createServer((q, a) => { const f = normalize(decodeURIComponent(new URL(q.url, 'http://x').pathname)).replace(/^([/\\]|\.\.)+/, '') || 'index.html';
    if (f === 'plain.html') return a.writeHead(200, { 'content-type': T['.html'] }).end(`<meta name=viewport content='width=device-width,initial-scale=1'><body style='margin:0;height:400px;background:#8cf;touch-action:none'><script>window.__p=[];addEventListener('pointerdown',e=>__p.push(e.timeStamp));for(const t of ['touchstart','touchend'])addEventListener(t,e=>e.preventDefault(),{passive:false})</script>${ASK}</body>`);
    try { let b = readFileSync(join(root, f)); if (f === 'index.html' && platform === 'ios') b = b.toString().replace('</body>', () => ASK + '</body>'); a.writeHead(200, { 'content-type': T[extname(f)] || 'application/octet-stream' }).end(b); } catch { a.writeHead(404).end(); } });
  await new Promise(r => server.listen(8080, '127.0.0.1', r)); url = 'http://localhost:8080/';
}
const unplug = async () => { if (server) { server.closeAllConnections(); await new Promise(r => server.close(r)); } };
mkdirSync(out, { recursive: true });
const sleep = ms => new Promise(r => setTimeout(r, ms));
const sh = (cmd, ...args) => execFileSync(cmd, args, { maxBuffer: 1 << 26, timeout: 60000 });
const report = { platform, url, checks: [] };
const save = () => writeFileSync(`${out}/report.json`, JSON.stringify({ ...report, stop: undefined }, null, 1));
const check = (name, ok, info) => { report.checks.push({ name, ok: !!ok, info }); save(); console.log(ok ? '✔' : '✖', name, info === undefined ? '' : JSON.stringify(info)); };

async function android() {
  const adb = (...a) => sh('adb', ...a);
  try { adb('shell', 'pm', 'grant', 'com.android.chrome', 'android.permission.POST_NOTIFICATIONS'); } catch (e) { console.log(String(e)); } // or Chrome opens its own question over the page
  // the emulator's Play services sometimes die in the first minutes, and Android then kills Chrome, which uses their fonts
  try { console.log(String(adb('shell', 'pm', 'disable-user', '--user', '0', 'com.google.android.gms')).trim()); } catch (e) { console.log(String(e)); }
  adb('shell', 'am', 'set-debug-app', '--persistent', 'com.android.chrome');
  adb('shell', `echo "chrome --disable-fre --no-default-browser-check --no-first-run --remote-allow-origins=*" > /data/local/tmp/chrome-command-line`);
  if (server) adb('reverse', 'tcp:8080', 'tcp:8080');
  const launch = () => { try { adb('shell', 'am', 'start', '-n', 'com.android.chrome/com.google.android.apps.chrome.Main', '-a', 'android.intent.action.VIEW', '-d', url); } catch (e) { console.log(String(e)); } };
  const why = () => adb('logcat', '-d', '-b', 'all').toString().split('\n').filter(l => /chrome/i.test(l) && /kill|died|crash|force.?stop|fatal|signal|lowmem|replac|install/i.test(l)).slice(-25).join('\n').slice(0, 5000);
  launch();
  adb('forward', 'tcp:9222', 'localabstract:chrome_devtools_remote');
  let page;
  for (let i = 0; i < 150 && !page; i++) { try { page = (await (await fetch('http://127.0.0.1:9222/json/list')).json()).find(t => t.type === 'page' && t.url.startsWith(url)); } catch {} if (!page) { await sleep(1000); if (i % 25 === 24) launch(); } } // a phone that has just started may drop the first one
  if (!page) { console.log(why()); writeFileSync(`${out}/no-page.png`, adb('exec-out', 'screencap', '-p')); throw new Error('Chrome did not open the game'); }
  let ws, id = 0; const wait = new Map();
  const connect = async () => { ws = new WebSocket(page.webSocketDebuggerUrl); await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
    ws.onmessage = e => { const m = JSON.parse(e.data); if (wait.has(m.id)) { wait.get(m.id)[0](m); wait.delete(m.id); }
      if (m.method === 'Runtime.exceptionThrown') (report.errors ||= []).push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text); };
    ws.onclose = () => { for (const [, no] of wait.values()) no(new Error('Chrome went away')); wait.clear(); }; };
  await connect();
  let seen; const find = async () => { for (let i = 0; i < 20; i++) { // switching the network off can cut adb's line for a moment
    try { adb('forward', 'tcp:9222', 'localabstract:chrome_devtools_remote'); const l = await (await fetch('http://127.0.0.1:9222/json/list')).json(); seen = l.map(t => t.type + ' ' + t.url).join(', '); const t = l.find(t => t.type === 'page' && t.url.startsWith(url)); if (t) return t; } catch (e) { seen = String(e.cause || e); } await sleep(1000); } };
  const cdp = (method, params = {}) => { const p = new Promise((r, no) => { if (ws.readyState !== 1) return no(new Error('Chrome went away')); const n = ++id; wait.set(n, [r, no]); ws.send(JSON.stringify({ id: n, method, params })); }); p.catch(() => {}); return p; };
  const comeBack = async () => { page = await find(); if (!page) { // the whole browser went away: say why, and open the game again as a player would
      writeFileSync(`${out}/10-lost.png`, adb('exec-out', 'screencap', '-p')); console.log(why()); launch(); page = await find(); }
    if (!page) throw new Error('the page did not come back; Chrome shows: ' + seen); await connect(); await cdp('Runtime.enable'); };
  const ask = async body => { const r = await cdp('Runtime.evaluate', { expression: `(async()=>{${body}})()`, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(r.result.exceptionDetails.exception?.description); return r.result.result.value; };
  await cdp('Runtime.enable');
  return {
    js: body => ask(body).catch(async e => { if (e.message !== 'Chrome went away') throw e; await comeBack(); return ask(body); }),
    touch: async (x, y, times = 1) => { const sent = []; for (let i = 0; i < times; i++) { // like a finger: a touch does not wait until the page is done with the one before
      sent.push(cdp('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] })); await sleep(30); sent.push(cdp('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] })); await sleep(80); } await Promise.all(sent); },
    shot: n => writeFileSync(`${out}/${n}.png`, adb('exec-out', 'screencap', '-p')),
    back: () => adb('shell', 'input', 'keyevent', '4'),
    offline: async on => { if (on) await unplug(); adb('shell', 'svc', 'wifi', on ? 'disable' : 'enable'); adb('shell', 'svc', 'data', on ? 'disable' : 'enable'); await sleep(4000); },
    reload: async () => { cdp('Page.reload').catch(() => {}); await sleep(6000); ws.close(); await comeBack(); },
    info: () => adb('shell', 'getprop', 'ro.build.version.release').toString().trim(),
  };
}

// Safari 26 drops the touches of its own WebDriver (bugs.webkit.org/322937), so nothing automates Safari here: a UI test touches the
// simulator's glass, and a few lines added to the served page run this script's questions and send the answers to port 8081.
async function ios() {
  if (!server) throw new Error('on iPhone only the files of a checkout can be played (url "local")');
  const inApp = process.env.PLAY_IN === 'app', udid = process.env.SIM_UDID, asks = [], answers = new Map(); let n = 0, waiting = null;
  const line = createServer((q, a) => { a.setHeader('access-control-allow-origin', '*');
    if (q.url !== '/ask') { let t = ''; q.on('data', d => t += d); q.on('end', () => { a.end(); const m = JSON.parse(t); answers.get(m.id)?.(m); answers.delete(m.id); }); return; }
    const give = () => { waiting = null; clearTimeout(timer); a.end(JSON.stringify(asks.shift() || null)); }, timer = setTimeout(give, 5000);
    waiting = give; if (asks.length) give();
    a.on('close', () => { if (waiting === give) { waiting = null; clearTimeout(timer); } }); }); // the page went away while it waited
  await new Promise(r => line.listen(8081, '127.0.0.1', r));
  const js = async (body, ms = 40000) => { const id = ++n, r = await new Promise((ok, no) => { const t = setTimeout(() => { answers.delete(id); no(new Error('no answer from the page to: ' + body.slice(-120))); }, ms);
    answers.set(id, m => { clearTimeout(t); ok(m); }); asks.push({ id, body }); waiting?.(); }); if (r.e) throw new Error(r.e); return r.v; };
  // the finger: a UI test (tests/simulators/ios) that asks here what to touch next
  let hand = null, felt = null, ready; const up = new Promise(r => ready = r), log = [];
  const finger = createServer((q, a) => { let t = ''; q.on('data', d => t += d); q.on('end', () => { if (t === 'ready') ready(); if (t === 'done') felt?.();
    const say = m => { hand = null; clearTimeout(timer); a.end(JSON.stringify(m)); }, timer = setTimeout(say, 15000, { idle: 1 }); hand = say; }); });
  await new Promise(r => finger.listen(8082, '127.0.0.1', r));
  // on a busy Mac the finger sometimes gives up before it touched anything: then it is started again
  let test, over = false, starts = 0, awake = false; up.then(() => awake = true);
  const start = () => { starts++; test = spawn('xcodebuild', ['test-without-building', '-project', 'tests/simulators/ios/Finger.xcodeproj', '-scheme', 'Finger', '-destination', `id=${udid}`, '-derivedDataPath', 'finger-build', '-only-testing:Finger/Finger/testTouch'], { env: { ...process.env, TEST_RUNNER_PLAY_IN: inApp ? 'app' : 'safari' } });
    for (const o of [test.stdout, test.stderr]) o.on('data', d => { log.push(String(d)); if (log.length > 60) log.shift(); });
    test.on('exit', () => { if (!over && !awake && starts < 3) { console.log('the finger did not get up, starting it again'); start(); } }); };
  start();
  report.stop = () => { over = true; hand?.({ stop: 1 }); test.kill(); };
  const late = async (p, ms, what) => { let t; try { return await Promise.race([p, new Promise((_, no) => { t = setTimeout(() => { console.log(log.join('').slice(-3000)); no(new Error(what)); }, ms); })]); } finally { clearTimeout(t); } };
  const poke = async m => { for (let i = 0; i < 400 && !hand; i++) await sleep(50); if (!hand) throw new Error('the finger is away'); const f = new Promise(r => felt = r); hand(m); await late(f, 60000, 'the finger did not come back'); };
  await late(up, 900000, 'the finger did not start');
  if (!inApp) sh('xcrun', 'simctl', 'openurl', udid, url); // the app opens the game by itself
  await js('return 1', 90000); await sleep(5000);
  // where the page starts on the glass: the page swallows these first touches and says where it felt them
  await js(`window.__cal=null;window.__swallow=e=>{if(e.type==='pointerdown')__cal=[e.clientX,e.clientY];e.stopImmediatePropagation();e.preventDefault()};for(const t of ['pointerdown','pointerup','click'])addEventListener(t,__swallow,true)`);
  let cal = null; for (let i = 0; i < 6 && !cal; i++) { await poke({ x: 150, y: 200 }); await sleep(1500); cal = await js('return __cal'); }
  await js(`for(const t of ['pointerdown','pointerup','click'])removeEventListener(t,__swallow,true)`);
  if (!cal) { sh('xcrun', 'simctl', 'io', udid, 'screenshot', `${out}/no-touch.png`); throw new Error('the page felt no touch'); }
  const dx = 150 - cal[0], dy = 200 - cal[1]; report.offset = [dx, dy];
  return {
    js, slow: true,
    touch: async (x, y, times = 1, how) => { await poke({ x: x + dx, y: y + dy, times, how }); },
    hold: async (x, y) => { await poke({ x: x + dx, y: y + dy, hold: 1.5 }); },
    shot: k => { sh('xcrun', 'simctl', 'io', udid, 'screenshot', `${out}/${k}.png`); },
    offline: unplug, reload: async () => { await js(`setTimeout(()=>location.reload(),300)`); await sleep(7000); },
    info: () => Object.entries(JSON.parse(sh('xcrun', 'simctl', 'list', 'devices', '-j')).devices).flatMap(([r, l]) => l.filter(x => x.udid === udid).map(x => x.name + ', ' + r.split('.').pop())).join(),
  };
}

const HELP = `const $=id=>document.getElementById(id),cs=()=>[...document.querySelectorAll('#board .c')],mid=e=>{const r=e.getBoundingClientRect(),p=[r.left+r.width/2,r.top+r.height/2],z=+(e.closest('[style*=zoom]')?.style.zoom||1),on=q=>e.contains(document.elementFromPoint(q[0],q[1]));
if(z!==1&&!on(p)){const q=p.map(v=>v*z);if(on(q))return q}return p}; // Safari gives places inside a zoomed box as if it were not zoomed
const sol=()=>{const c=cs(),n=Math.round(Math.sqrt(c.length)),co=c.map(x=>x.style.getPropertyValue('--f')),ids=[...new Set(co)],reg=co.map(x=>ids.indexOf(x));let s=null;const uc=[],ur=[],cur=[];const go=i=>{if(i===n){s=cur.map((x,i)=>i*n+x);return true}for(let x=0;x<n;x++){const g=reg[i*n+x];if(uc[x]||ur[g]||(i&&Math.abs(cur[i-1]-x)<2))continue;uc[x]=ur[g]=1;cur[i]=x;if(go(i+1))return true;uc[x]=ur[g]=0}return false};go(0);return s};`;
let failed = false, pageEvents = null;
setTimeout(() => { check('the run finished in time', false); report.stop?.(); process.exit(1); }, 27 * 60000).unref();
try {
  const d = await ({ android, ios })[platform]();
  const js = b => d.js(HELP + b);
  if (platform === 'ios') pageEvents = () => js(`return window.__ev`);
  const tapOn = async (sel, times) => { const p = await js(`const e=document.querySelector(${JSON.stringify(sel)});return e&&e.getClientRects().length?mid(e):null`); if (!p) return false; await d.touch(p[0], p[1], times, twice); await sleep(d.slow ? 2000 : 700); return true; };
  // Which double tap reaches a page here? Tried on an empty page, so the answer has nothing to do with the game. (Safari in the simulator
  // gets only the first touch of doubleTap(), a web view gets both. Two separate touches arrive in Safari, if the machine is quick enough.)
  let twice = true;
  if (platform === 'ios') {
    twice = null; await d.js(`setTimeout(()=>location.href='/plain.html',200)`); for (let i = 0; i < 20; i++) { await sleep(3000); if (await d.js('return !!window.__p')) break; }
    for (const how of ['double', 'separate']) { const apart = []; for (let i = 0; i < 4; i++) { await d.js('__p.length=0'); await d.touch(185, 245, 2, how); await sleep(1500); apart.push(await d.js('return __p.length>1?Math.round(__p[1]-__p[0]):null')); }
      console.log('two touches on an empty page,', how + ':', apart.map(x => x === null ? 'one arrived' : x + ' ms apart').join(', ')); if (!twice && apart.every(x => x !== null && x < 330)) twice = how; }
    await d.touch(185, 245); await sleep(1000); await d.js(`setTimeout(()=>location.href='/',200)`); await sleep(7000); report.doubleTap = twice; }
  if (platform === 'ios') await js(`window.__ev=[];for(const t of ['pointerdown','pointerup','pointercancel','click'])addEventListener(t,e=>__ev.push(t+' '+Math.round(e.timeStamp)+' '+(e.target.id||e.target.dataset?.i||e.target.tagName)),true)`);
  report.device = d.info();
  await sleep(2500);
  const a = await js(`await document.fonts.ready;const s=document.querySelector('script:last-of-type').textContent;return{ver:(document.documentElement.innerHTML.match(/APP_VER='([^']+)/)||[])[1],view:document.body.dataset.v,font:[...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family).join(),size:[innerWidth,innerHeight,devicePixelRatio],wide:document.documentElement.scrollWidth<=innerWidth+1,ua:navigator.userAgent}`);
  check('the game opens on the home screen', a.view === 'home', a); check('the font loads', /Fredoka/.test(a.font)); check('no sideways scroll', a.wide);
  d.shot('1-first-start');
  if (await js(`return !$('login').hidden`)) await tapOn('#lgget'); await sleep(d.slow ? 4000 : 1500);
  check('the daily gift is taken by touch', await js(`return $('login').hidden`));
  d.shot('2-home');
  if (d.hold) { const h = await js(`return mid(document.querySelector('h1')||$('h-car'))`); await d.hold(h[0], h[1]); await sleep(1000); d.shot('2b-long-press');
    check('a long press selects no words', await js(`return !String(getSelection())&&document.body.dataset.v==='home'&&$('tut').hidden`)); }
  await tapOn('#h-car'); check('the tutorial opens', await js(`return !$('tut').hidden`)); d.shot('3-tutorial');
  check('the tutorial buttons are in sight', await js(`return $('tut-skip').getBoundingClientRect().bottom<=innerHeight`));
  if (twice) {
    const cells = await js(`return[...document.querySelectorAll('#tut-b .c.tf')].map(c=>c.dataset.i)`); let seated = false;
    for (const k of cells) if (!seated) { await tapOn(`#tut-b .c[data-i="${k}"]`, 2); seated = await js(`return !$('tut-go').hidden`); }
    check('a double tap seats the owl in the tutorial', seated);
    check('a double tap in the tutorial does not enlarge the page', await js(`return visualViewport.scale`) === 1); d.shot('3b-tutorial'); }
  await tapOn('#tut-skip'); await sleep(900); d.shot('4-board');
  const b = await js(`const r=$('board').getBoundingClientRect();return{view:document.body.dataset.v,n:cs().length,fits:r.left>=0&&r.right<=innerWidth&&r.bottom<=innerHeight,bottom:r.bottom}`);
  check('level 1 opens and the board fits the screen', b.view === 'game' && b.n === 25 && b.fits, b);
  const o = await js(`const q=$('pal').getBoundingClientRect(),t=$('rstrip'),c=getComputedStyle($('pal'));return{shown:c.display!=='none'&&c.visibility!=='hidden',covers:t.getBoundingClientRect().bottom-(q.top+q.height*.125),cut:Math.max(...[...t.children].map(d=>d.scrollWidth-d.clientWidth))}`);
  check('the owl above the board leaves the rules readable', o.cut <= 0 && (!o.shown || o.covers <= 0), o);
  const first = await js(`const s=sol();return cs().map((_,k)=>k).find(k=>!s.includes(k))`);
  const cell = k => `#board .c[data-i="${k}"]`;
  await tapOn(cell(first)); check('one tap marks ×', await js(`return cs()[${first}].dataset.v`) === 'x');
  await tapOn(cell(first)); check('another tap erases it', await js(`return cs()[${first}].dataset.v`) !== 'x');
  await tapOn('#hintx'); check('the "mark ×" card opens', await js(`return !$('hxc').hidden`)); d.shot('5-hint');
  if (d.back) { d.back(); await sleep(900); check('the phone back button closes only the card', await js(`return $('hxc').hidden&&document.body.dataset.v==='game'`)); } else await tapOn('#hxno');
  let won = 0;
  {
    // a machine too slow for two quick touches still has to show the win screen: then the page itself plays the double taps
    if (!twice) console.log('– no double taps here, so the page solves the level by itself');
    const s = await js(`return sol()`), pair = k => js(`const c=cs()[${k}],b=c.getBoundingClientRect(),o={bubbles:true,cancelable:true,clientX:b.left+b.width/2,clientY:b.top+b.height/2,pointerId:1,button:0,isPrimary:true};for(let i=0;i<2;i++){for(const t of ['pointerdown','pointerup'])c.dispatchEvent(new PointerEvent(t,o));await new Promise(r=>setTimeout(r,60))}await new Promise(r=>setTimeout(r,400))`);
    const two = k => twice ? tapOn(cell(k), 2) : pair(k);
    const lost = []; const seat = async k => { for (let i = 0; i < 3; i++) { await two(k); if (await js(`return cs()[${k}].dataset.v`) === 'o') return; lost.push(k); } };
    await two(s[0]); check('a double tap places an owl' + (twice ? '' : ' (not by touch)'), await js(`return cs()[${s[0]}].dataset.v`) === 'o');
    d.shot('6-first-owl');
    for (const k of s.slice(1)) await seat(k);
    check('every double tap was understood the first time', !lost.length, { lost });
    check('no accidental page zoom', await js(`return visualViewport.scale`) === 1);
    won = Date.now(); await sleep(4500); let w; for (let i = 0; i < 8 && !w?.go; i++) { if (i) await sleep(1500); w = await js(`return{win:!$('win').hidden,stars:document.querySelectorAll('#stars svg.on').length,score:$('wsc')?.textContent,go:mid($('go'))[1]<innerHeight,all:$('win').scrollHeight<=$('win').clientHeight,hidden:['go','again','wpath','whome'].filter(i=>{const p=mid($(i)),h=document.elementFromPoint(p[0],p[1]);return !h||!$(i).contains(h)})}`); } // the button slides in
    d.shot('7-win'); check((twice ? 'the level is solved by touch' : 'the level is solved') + ' and the win screen fits', w.win && w.stars === 3 && w.go, w); check('and so do its small buttons (home, map, again)', w.all && !w.hidden.length, w);
    if (d.back) { d.back(); await sleep(1200); } else await tapOn('#whome');
    check('leaving the win screen goes home, to level 2', await js(`return document.body.dataset.v==='home'&&/2/.test($('hc-t').textContent)`));
  }
  await tapOn('#h-path'); await sleep(1500); d.shot('8-map'); check('the map opens', await js(`return !$('pathv').hidden`)); if (d.back) d.back(); else await tapOn('#pback'); await sleep(900);
  await tapOn('#h-alb'); await sleep(1200); d.shot('9-collection'); check('the collection opens', await js(`return !$('album').hidden`)); if (d.back) d.back(); else await tapOn('#aback'); await sleep(900);
  await tapOn('#h-rew'); await sleep(1200); d.shot('9b-prizes'); check('the prizes open', await js(`return !$('rewv').hidden`)); if (d.back) d.back(); else await tapOn('#rback'); await sleep(900);
  check('and closes back to the home screen', await js(`return $('album').hidden&&$('pathv').hidden&&$('rewv').hidden&&document.body.dataset.v==='home'`));
  if (platform === 'ios' && !server) report.note = 'offline was not tried';
  else if (await js(`return !navigator.serviceWorker`)) report.note = 'this browser session has no offline storage';
  else {
    if (server) await js(`await navigator.serviceWorker.register('sw.js')`); // the game itself does this only on its https address
    const k = await js(`return Promise.race([navigator.serviceWorker.ready.then(async()=>(await caches.keys()).join()),new Promise(r=>setTimeout(r,15000,''))])`); check('offline copy is ready', /owl-grove/.test(k), k);
    // Chrome puts localStorage on the disk about once a minute. The emulator sometimes kills Chrome here (its Play services die and
    // take it along), and then the last minute is lost whatever the game does. So: let the save reach the disk first.
    if (platform === 'android') await sleep(Math.max(0, 70000 - (Date.now() - won)));
    await d.offline(true); await d.reload();
    const o = await js(`return{online:navigator.onLine,view:document.body.dataset.v,level:$('hc-t')?.textContent,gift:$('login').hidden}`); d.shot('10-offline'); check('works without internet, progress kept', o.view === 'home' && o.gift && (!won || /2/.test(o.level)), o); if (platform === 'android') await d.offline(false);
  }
  if (platform === 'ios') { const e = await js('return window.__err'); if (e.length) report.errors = e; }
  check('no errors in the page', !report.errors, report.errors);
} catch (e) { check('the run finished', false, String(e.stack || e)); }
if (server) report.url = 'the files of this checkout';
if (pageEvents) try { report.events = await pageEvents(); } catch {}
report.stop?.(); delete report.stop;
failed = report.checks.some(c => !c.ok);
save();
process.exit(failed ? 1 : 0);
