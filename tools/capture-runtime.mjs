// Check the actual running homepage in an isolated, hidden Chrome instance.
import { spawn } from 'node:child_process';
import { mkdtemp, mkdir, readFile, writeFile } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const url = process.env.PREVIEW_URL || 'http://127.0.0.1:8766';
const chrome = process.env.CHROME_BIN || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const output = path.join(root, 'docu/screenshots');
await mkdir(output, { recursive: true });
assert.equal((await fetch(url)).status, 200);
const profile = await mkdtemp(path.join(os.tmpdir(), 'makerlab-runtime-'));
const child = spawn(chrome, ['--headless=new', '--disable-gpu', '--no-first-run',
  '--no-default-browser-check', '--disable-extensions', '--hide-scrollbars',
  '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'],
  { windowsHide: true, stdio: 'ignore' });
let socket;
const delay = (ms) => new Promise(resolve => setTimeout(resolve, ms));
try {
  let port;
  for (let attempt = 0; attempt < 100; attempt++) {
    try { port = (await readFile(path.join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0]; break; }
    catch { await delay(100); }
  }
  assert.ok(port, 'Chrome debug port unavailable');
  const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  socket = new WebSocket(targets.find(target => target.type === 'page').webSocketDebuggerUrl);
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject; });
  let sequence = 0;
  const pending = new Map();
  socket.onmessage = ({ data }) => {
    const message = JSON.parse(data);
    const item = pending.get(message.id);
    if (!item) return;
    pending.delete(message.id);
    clearTimeout(item.timer);
    message.error ? item.reject(new Error(JSON.stringify(message.error))) : item.resolve(message.result);
  };
  const command = (method, params = {}) => new Promise((resolve, reject) => {
    const id = ++sequence;
    const timer = setTimeout(() => { pending.delete(id); reject(new Error(`CDP timeout: ${method}`)); }, 15000);
    pending.set(id, { resolve, reject, timer });
    socket.send(JSON.stringify({ id, method, params }));
  });
  const evaluate = async expression => {
    const result = await command('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    assert.ok(!result.exceptionDetails, JSON.stringify(result.exceptionDetails));
    return result.result.value;
  };
  const version = (await readFile(path.join(root, 'version.py'), 'utf8')).match(/__version__ = "([^"]+)"/)[1];
  await command('Page.enable');
  for (const [name, width, height, mobile] of [['installation-desktop.png', 1440, 1000, false], ['installation-mobil.png', 390, 844, true]]) {
    await command('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile });
    await command('Page.navigate', { url });
    let loaded = false;
    for (let attempt = 0; attempt < 50; attempt++) {
      loaded = await evaluate(`document.readyState === 'complete' && document.title.includes('MakerLab Pass')`);
      if (loaded) break;
      await delay(100);
    }
    assert.ok(loaded, 'Homepage failed to load');
    await evaluate('document.fonts.ready');
    const state = await evaluate(`({ title: document.title, text: document.body.innerText, width: innerWidth, scroll: document.documentElement.scrollWidth, broken: [...document.images].filter(i => !i.complete || i.naturalWidth === 0).length })`);
    assert.ok(state.title.includes(version));
    assert.match(state.text, /Application ready/);
    assert.equal(state.broken, 0);
    assert.ok(state.scroll <= state.width, `${name}: horizontal overflow`);
    const metrics = await command('Page.getLayoutMetrics');
    const shot = await command('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true,
      clip: { x: 0, y: 0, width, height: Math.ceil(metrics.cssContentSize.height), scale: 1 } });
    await writeFile(path.join(output, name), Buffer.from(shot.data, 'base64'));
    console.log(`${name}: ready, version ${version}, assets and layout verified (${width}px)`);
  }
  await command('Browser.close');
} finally {
  socket?.close();
  child.kill();
}
