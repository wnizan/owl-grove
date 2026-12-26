// Plays the published game on a phone simulator with real touches, and saves pictures and a report.
//   node tests/simulators/run.mjs android|ios <url> <out-dir>     (url "local" plays the files of this checkout)
// Android: Chrome in the emulator, driven over the DevTools protocol (adb). iOS: Safari in the simulator, driven by safaridriver.
import { execFileSync, spawn } from 'node:child_process';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { join, extname, normalize, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const [, , platform, where, out] = process.argv;
let url = where, server = null;
if (where === 'local') {
  const root = join(dirname(fileURLToPath(import.meta.url)), '../..'), T = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.webmanifest': 'application/manifest+json', '.png': 'image/png', '.json': 'application/json', '.webp': 'image/webp', '.woff2': 'font/woff2' };
  server = createServer((q, a) => { const f = normalize(decodeURIComponent(new URL(q.url, 'http://x').pathname)).replace(/^([/\\]|\.\.)+/, '') || 'index.html';
    try { const b = readFileSync(join(root, f)); a.writeHead(200, { 'content-type': T[extname(f)] || 'application/octet-stream' }).end(b); } catch { a.writeHead(404).end(); } });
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
  adb('shell', 'am', 'set-debug-app', '--persistent', 'com.android.chrome');
  adb('shell', `echo "chrome --disable-fre --no-default-browser-check --no-first-run --remote-allow-origins=*" > /data/local/tmp/chrome-command-line`);
  if (server) adb('reverse', 'tcp:8080', 'tcp:8080');
  const launch = () => { try { adb('shell', 'am', 'start', '-n', 'com.android.chrome/com.google.android.apps.chrome.Main', '-a', 'android.intent.action.VIEW', '-d', url); } catch (e) { console.log(String(e)); } };
  launch();
  adb('forward', 'tcp:9222', 'localabstract:chrome_devtools_remote');
  let page;
  for (let i = 0; i < 150 && !page; i++) { try { page = (await (await fetch('http://127.0.0.1:9222/json/list')).json()).find(t => t.type === 'page' && t.url.startsWith(url)); } catch {} if (!page) { await sleep(1000); if (i % 25 === 24) launch(); } } // a phone that has just started may drop the first one
  if (!page) { writeFileSync(`${out}/no-page.png`, adb('exec-out', 'screencap', '-p')); throw new Error('Chrome did not open the game'); }
  let ws, id = 0; const wait = new Map();
  const connect = async () => { ws = new WebSocket(page.webSocketDebuggerUrl); await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
    ws.onmessage = e => { const m = JSON.parse(e.data); if (wait.has(m.id)) { wait.get(m.id)(m); wait.delete(m.id); }
      if (m.method === 'Runtime.exceptionThrown') (report.errors ||= []).push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text); }; };
  await connect();
  const find = async () => (await (await fetch('http://127.0.0.1:9222/json/list')).json()).find(t => t.type === 'page' && t.url.startsWith(url));
  const cdp = (method, params = {}) => new Promise(r => { const n = ++id; wait.set(n, r); ws.send(JSON.stringify({ id: n, method, params })); });
  await cdp('Runtime.enable');
  return {
    js: async body => { const r = await cdp('Runtime.evaluate', { expression: `(async()=>{${body}})()`, awaitPromise: true, returnByValue: true }); if (r.result?.exceptionDetails) throw new Error(r.result.exceptionDetails.exception?.description); return r.result.result.value; },
    touch: async (x, y, times = 1) => { const sent = []; for (let i = 0; i < times; i++) { // like a finger: a touch does not wait until the page is done with the one before
      sent.push(cdp('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] })); await sleep(30); sent.push(cdp('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] })); await sleep(80); } await Promise.all(sent); },
    shot: n => writeFileSync(`${out}/${n}.png`, adb('exec-out', 'screencap', '-p')),
    back: () => adb('shell', 'input', 'keyevent', '4'),
    offline: async on => { if (on) await unplug(); adb('shell', 'svc', 'wifi', on ? 'disable' : 'enable'); adb('shell', 'svc', 'data', on ? 'disable' : 'enable'); await sleep(4000); },
    reload: async () => { cdp('Page.reload'); await sleep(6000); ws.close(); page = await find(); if (!page) throw new Error('the page did not come back'); await connect(); await cdp('Runtime.enable'); },
    info: () => adb('shell', 'getprop', 'ro.build.version.release').toString().trim(),
  };
}

async function ios() {
  const udid = process.env.SIM_UDID;
  const drv = spawn('safaridriver', ['-p', '4455'], { stdio: 'inherit' }); report.stop = () => drv.kill(); await sleep(3000);
  const wd = async (method, path, body) => { const r = await (await fetch('http://127.0.0.1:4455' + path, { method, headers: { 'content-type': 'application/json' }, body: body && JSON.stringify(body) })).json(); if (r.value?.error) throw new Error(`${r.value.error}: ${r.value.message}`); return r.value; };
  let s;
  for (let i = 0; i < 6 && !s; i++) { try { s = await wd('POST', '/session', { capabilities: { alwaysMatch: { browserName: 'Safari', platformName: 'iOS', 'safari:useSimulator': true, 'safari:deviceUDID': udid } } }); } catch (e) { console.log('session:', e.message); await sleep(10000); } }
  if (!s) throw new Error('safaridriver could not open the simulator');
  const p = `/session/${s.sessionId}`;
  await wd('POST', `${p}/timeouts`, { script: 60000 }); await wd('POST', `${p}/url`, { url }); await sleep(4000);
  return {
    js: async body => { const r = await wd('POST', `${p}/execute/async`, { script: `const cb=arguments[arguments.length-1];(async()=>{${body}})().then(v=>cb({v}),e=>cb({e:String(e)}))`, args: [] }); if (r.e) throw new Error(r.e); return r.v; },
    touch: async (x, y, times = 1) => { const actions = [{ type: 'pointerMove', duration: 0, x: Math.round(x), y: Math.round(y) }]; for (let i = 0; i < times; i++) actions.push({ type: 'pointerDown', button: 0 }, { type: 'pointerUp', button: 0 });
      await wd('POST', `${p}/actions`, { actions: [{ type: 'pointer', id: 'f1', parameters: { pointerType: 'touch' }, actions }] }); },
    click: async sel => { const e = await wd('POST', `${p}/element`, { using: 'css selector', value: sel }); await wd('POST', `${p}/element/${Object.values(e)[0]}/click`, {}); },
    shot: n => { sh('xcrun', 'simctl', 'io', udid, 'screenshot', `${out}/${n}.png`); },
    offline: unplug, reload: async () => { await wd('POST', `${p}/refresh`, {}); await sleep(5000); },
    info: () => `${s.capabilities['safari:deviceName'] || ''} ${s.capabilities['safari:platformVersion'] || s.capabilities.browserVersion}`,
  };
}

const HELP = `const $=id=>document.getElementById(id),cs=()=>[...document.querySelectorAll('#board .c')],mid=e=>{const r=e.getBoundingClientRect();return[r.left+r.width/2,r.top+r.height/2]};
const sol=()=>{const c=cs(),n=Math.round(Math.sqrt(c.length)),co=c.map(x=>x.style.getPropertyValue('--f')),ids=[...new Set(co)],reg=co.map(x=>ids.indexOf(x));let s=null;const uc=[],ur=[],cur=[];const go=i=>{if(i===n){s=cur.map((x,i)=>i*n+x);return true}for(let x=0;x<n;x++){const g=reg[i*n+x];if(uc[x]||ur[g]||(i&&Math.abs(cur[i-1]-x)<2))continue;uc[x]=ur[g]=1;cur[i]=x;if(go(i+1))return true;uc[x]=ur[g]=0}return false};go(0);return s};`;
let failed = false, pageEvents = null;
setTimeout(() => { check('the run finished in time', false); report.stop?.(); process.exit(1); }, 14 * 60000).unref();
try {
  const d = await ({ android, ios })[platform]();
  const js = b => d.js(HELP + b);
  if (platform === 'ios') pageEvents = () => js(`return window.__ev`);
  const tapOn = async (sel, times) => { const p = await js(`const e=document.querySelector(${JSON.stringify(sel)});return e&&e.getClientRects().length?mid(e):null`); if (!p) return false; if (d.click && !times) await d.click(sel); else await d.touch(p[0], p[1], times); await sleep(d.click ? 2500 : 700); return true; };
  if (platform === 'ios') { d.shot('0-as-opened'); await d.touch(150, 60); await sleep(1500); await d.touch(150, 60); await sleep(1500); } // closes Safari's own tip
  if (platform === 'ios') await js(`window.__ev=[];for(const t of ['pointerdown','pointerup','pointercancel','click'])addEventListener(t,e=>__ev.push(t+' '+Math.round(e.timeStamp)+' '+(e.target.id||e.target.dataset?.i||e.target.tagName)),true)`);
  report.device = d.info();
  await sleep(2500);
  const a = await js(`await document.fonts.ready;const s=document.querySelector('script:last-of-type').textContent;return{ver:(document.documentElement.innerHTML.match(/APP_VER='([^']+)/)||[])[1],view:document.body.dataset.v,font:[...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family).join(),size:[innerWidth,innerHeight,devicePixelRatio],wide:document.documentElement.scrollWidth<=innerWidth+1,ua:navigator.userAgent}`);
  check('the game opens on the home screen', a.view === 'home', a); check('the font loads', /Fredoka/.test(a.font)); check('no sideways scroll', a.wide);
  d.shot('1-first-start');
  if (await js(`return !$('login').hidden`)) await tapOn('#lgget'); await sleep(d.click ? 4000 : 1500);
  check('the daily gift is taken by touch', await js(`return $('login').hidden`));
  d.shot('2-home');
  await tapOn('#h-car'); check('the tutorial opens', await js(`return !$('tut').hidden`)); d.shot('3-tutorial');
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
  const s = await js(`return sol()`);
  const lost = []; const seat = async k => { for (let i = 0; i < 3; i++) { await tapOn(cell(k), 2); if (await js(`return cs()[${k}].dataset.v`) === 'o') return; lost.push(k); } };
  await tapOn(cell(s[0]), 2); check('a double tap places an owl', await js(`return cs()[${s[0]}].dataset.v`) === 'o');
  check('no accidental page zoom', await js(`return visualViewport.scale`) === 1); d.shot('6-first-owl');
  for (const k of s.slice(1)) await seat(k);
  check('every double tap was understood the first time', !lost.length, { lost });
  await sleep(4500); const w = await js(`return{win:!$('win').hidden,stars:document.querySelectorAll('#stars svg.on').length,score:$('wsc')?.textContent,go:mid($('go'))[1]<innerHeight}`);
  d.shot('7-win'); check('the level is solved by touch and the win screen fits', w.win && w.stars === 3 && w.go, w);
  if (d.back) { d.back(); await sleep(1200); } else await tapOn('#whome');
  check('leaving the win screen goes home, to level 2', await js(`return document.body.dataset.v==='home'&&/2/.test($('hc-t').textContent)`));
  await tapOn('#h-path'); await sleep(1500); d.shot('8-map'); check('the map opens', await js(`return !$('pathv').hidden`)); if (d.back) d.back(); else await tapOn('#pback'); await sleep(900);
  await tapOn('#h-alb'); await sleep(1200); d.shot('9-collection'); check('the collection opens', await js(`return !$('album').hidden`)); if (d.back) d.back(); else await tapOn('#aback'); await sleep(900);
  check('and closes back to the home screen', await js(`return $('album').hidden&&$('pathv').hidden&&document.body.dataset.v==='home'`));
  if (platform === 'ios' && !server) report.note = 'offline was not tried';
  else if (await js(`return !navigator.serviceWorker`)) report.note = 'this browser session has no offline storage';
  else {
    if (server) await js(`await navigator.serviceWorker.register('sw.js')`); // the game itself does this only on its https address
    const k = await js(`return Promise.race([navigator.serviceWorker.ready.then(async()=>(await caches.keys()).join()),new Promise(r=>setTimeout(r,15000,''))])`); check('offline copy is ready', /owl-grove/.test(k), k);
    await d.offline(true); await d.reload();
    const o = await js(`return{online:navigator.onLine,view:document.body.dataset.v,level:$('hc-t')?.textContent}`); d.shot('10-offline'); check('works without internet, progress kept', o.view === 'home' && /2/.test(o.level), o); if (platform === 'android') await d.offline(false);
  }
  check('no errors in the page', !report.errors, report.errors);
} catch (e) { check('the run finished', false, String(e.stack || e)); }
if (server) report.url = 'the files of this checkout';
if (pageEvents) try { report.events = await pageEvents(); } catch {}
report.stop?.(); delete report.stop;
failed = report.checks.some(c => !c.ok);
save();
process.exit(failed ? 1 : 0);
