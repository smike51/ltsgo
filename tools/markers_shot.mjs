// Screenshot of a local page with a transparent background through headless Edge (DevTools protocol).
// node tools/markers_shot.mjs <page.html> <out.png> <width> <height> <profile dir>
import fs from 'fs';
import {spawn} from 'child_process';
const [page, out, w, h, prof] = process.argv.slice(2);
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const PORT = 9334;
const edge = spawn(EDGE, ['--headless=new', `--user-data-dir=${prof}`, `--remote-debugging-port=${PORT}`,
  '--hide-scrollbars', '--force-device-scale-factor=1', `--window-size=${w},${h}`, 'about:blank'], {stdio: 'ignore'});
const sleep = ms => new Promise(r => setTimeout(r, ms));
let t; for (let i = 0; i < 40 && !t; i++) { try { t = (await (await fetch(`http://127.0.0.1:${PORT}/json`)).json()).find(x => x.type === 'page'); } catch { await sleep(500); } }
const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
let id = 0; const pend = {};
ws.onmessage = m => { const d = JSON.parse(m.data); if (pend[d.id]) { pend[d.id](d.result); delete pend[d.id]; } };
const send = (method, params = {}) => new Promise(r => { pend[++id] = r; ws.send(JSON.stringify({id, method, params})); });
await send('Emulation.setDeviceMetricsOverride', {width: +w, height: +h, deviceScaleFactor: 1, mobile: false});
await send('Emulation.setDefaultBackgroundColorOverride', {color: {r: 0, g: 0, b: 0, a: 0}});
await send('Page.navigate', {url: 'file:///' + page.replace(/\\/g, '/')}); await sleep(2500);
const shot = await send('Page.captureScreenshot', {format: 'png', clip: {x: 0, y: 0, width: +w, height: +h, scale: 1}});
fs.writeFileSync(out, Buffer.from(shot.data, 'base64'));
await send('Browser.close').catch(() => {}); edge.kill();
process.exit(0);
