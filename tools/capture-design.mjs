// Reproducible screenshots and layout checks through a dedicated headless Chrome.
import { spawn } from 'node:child_process';
import { mkdtemp, mkdir, readFile, writeFile } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const chrome = process.env.CHROME_BIN || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const output = path.join(root, 'docu', 'screenshots');
await mkdir(output, { recursive: true });
const profile = await mkdtemp(path.join(os.tmpdir(), 'makerlab-design-'));
const child = spawn(chrome, [
  '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
  '--disable-extensions', '--hide-scrollbars', '--remote-debugging-port=0',
  `--user-data-dir=${profile}`, 'about:blank',
], { windowsHide: true, stdio: 'ignore' });
const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
let socket;
try {
  let port;
  for (let attempt = 0; attempt < 100; attempt++) {
    try { port = (await readFile(path.join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0]; break; } catch { await delay(100); }
  }
  assert.ok(port, 'Chrome debug port unavailable');
  const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  socket = new WebSocket(targets.find((target) => target.type === 'page').webSocketDebuggerUrl);
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject; });
  let sequence = 0;
  const pending = new Map();
  socket.onmessage = ({ data }) => {
    const message = JSON.parse(data);
    if (!pending.has(message.id)) return;
    const { resolve, reject, timer } = pending.get(message.id);
    pending.delete(message.id);
    clearTimeout(timer);
    message.error ? reject(new Error(JSON.stringify(message.error))) : resolve(message.result);
  };
  const command = (method, params = {}) => new Promise((resolve, reject) => {
    const id = ++sequence;
    const timer = setTimeout(() => { pending.delete(id); reject(new Error(`CDP timeout: ${method}`)); }, 15000);
    pending.set(id, { resolve, reject, timer });
    socket.send(JSON.stringify({ id, method, params }));
  });
  const evaluate = async (expression) => {
    const result = await command('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    assert.ok(!result.exceptionDetails, JSON.stringify(result.exceptionDetails));
    return result.result.value;
  };
  await command('Page.enable');
  const shots = [
    ['startseite-desktop.png', 'index.html', 1440, 1000, false],
    ['teilnehmerportal-desktop.png', 'dashboard.html', 1440, 1000, false],
    ['mail-backend-desktop.png', 'mail-settings.html', 1440, 1000, false],
    ['startseite-mobil.png', 'index.html', 390, 844, true],
  ];
  for (const [filename, page, width, height, mobile] of shots) {
    const url = `http://127.0.0.1:8765/docu/design/${page}`;
    assert.equal((await fetch(url)).status, 200);
    await command('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile });
    await command('Page.navigate', { url });
    for (let attempt = 0; attempt < 50; attempt++) {
      if (await evaluate(`document.readyState === 'complete' && location.pathname.endsWith(${JSON.stringify(page)})`)) break;
      await delay(100);
    }
    await evaluate('document.fonts.ready');
    const layout = await evaluate(`({ width: innerWidth, scroll: document.documentElement.scrollWidth, brokenImages: [...document.images].filter(i => !i.complete || i.naturalWidth === 0).length })`);
    assert.equal(layout.width, width);
    assert.ok(layout.scroll <= width, `${filename}: horizontal overflow ${layout.scroll}/${width}`);
    assert.equal(layout.brokenImages, 0, 'Broken preview image');
    const metrics = await command('Page.getLayoutMetrics');
    const screenshot = await command('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true, clip: { x: 0, y: 0, width, height: Math.ceil(metrics.cssContentSize.height), scale: 1 } });
    await writeFile(path.join(output, filename), Buffer.from(screenshot.data, 'base64'));
    console.log(`${filename}: ${width}x${Math.ceil(metrics.cssContentSize.height)}, layout and images OK`);
    if (page === 'mail-settings.html') {
      assert.equal(await evaluate(`document.querySelector('#secret').type`), 'password');
      await evaluate(`document.querySelector('#days').value = '14'; document.querySelector('#days').dispatchEvent(new Event('input')); document.querySelector('#mail-form').requestSubmit()`);
      assert.match(await evaluate(`document.querySelector('#reminder-summary').textContent`), /14 days/);
      assert.match(await evaluate(`document.querySelector('.toast').textContent`), /no email was sent/);
      console.log('Mail preview: input, feedback and password field checks passed');
      await command('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
      assert.ok(await evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Admin mobile overflow');
    }
  }
  await command('Page.navigate', { url: 'http://127.0.0.1:8765/docu/design/dashboard.html' });
  await delay(300);
  assert.ok(await evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Participant mobile overflow');
  console.log('All three mobile layouts checked. No real email was sent.');
  await command('Browser.close');
} finally {
  socket?.close();
  child.kill();
}
// Dedicated Chrome profile remains in system temp, never in the interactive profile.
