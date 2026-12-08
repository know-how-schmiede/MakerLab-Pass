import assert from 'node:assert/strict';
import { readdir, readFile, stat } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const decoder = new TextDecoder('utf-8', { fatal: true });
const version = await readFile(path.join(root, 'version.py'), 'utf8');
const currentVersion = version.match(/__version__ = "([0-9]+\.[0-9]+\.[0-9]+)"/)?.[1];
assert.ok(currentVersion, 'Missing central semantic project version');
const files = [];
async function collect(directory) {
  for (const entry of await readdir(directory, { withFileTypes: true })) {
    if (['.git', '.local', '.test-artifacts', 'node_modules', '.venv', '.venv-desktop', 'dist', 'build'].includes(entry.name)) continue;
    const filename = path.join(directory, entry.name);
    if (entry.isDirectory()) await collect(filename);
    else if (/\.(md|html)$/.test(entry.name)) files.push(filename);
  }
}
await collect(root);
let linkCount = 0;
for (const filename of files) {
  const content = decoder.decode(await readFile(filename));
  assert.ok(!content.includes('\ufffd'), `Invalid character: ${filename}`);
  assert.ok(!/[ \t]+$/m.test(content), `Trailing whitespace: ${filename}`);
  if (filename.endsWith('.md')) {
    assert.ok(/\b\d+\.\d+\.\d+\b/.test(content), `Missing version: ${filename}`);
    const header = content.split('\n').find(line => line.startsWith('**') && /Version|version/.test(line));
    if (header) assert.ok(header.includes(currentVersion), `Stale version header: ${filename}`);
    assert.equal((content.match(/```/g) || []).length % 2, 0, `Unmatched code fence: ${filename}`);
  }
  const targets = [
    ...[...content.matchAll(/!?\[[^\]]*\]\(([^)]+)\)/g)].map((match) => match[1]),
    ...[...content.matchAll(/(?:href|src)="([^"]+)"/g)].map((match) => match[1]),
  ];
  for (const raw of targets) {
    if (/^(https?:|mailto:|data:)/.test(raw)) continue;
    // Flask template links are verified against rendered responses in backend tests.
    if (raw.includes('{{')) continue;
    const [target, fragment] = raw.split('#');
    if (!target && !fragment) continue;
    const resolved = target ? path.resolve(path.dirname(filename), decodeURIComponent(target)) : filename;
    assert.ok((await stat(resolved)).isFile(), `Missing target: ${filename} -> ${raw}`);
    linkCount++;
    if (fragment && resolved.endsWith('.html')) {
      const html = decoder.decode(await readFile(resolved));
      assert.ok(html.includes(`id="${fragment}"`), `Missing anchor: ${filename} -> ${raw}`);
    }
  }
}
const timeline = await readFile(path.join(root, 'docu/Timeline.md'), 'utf8');
const headings = [...timeline.matchAll(/^## (.+)$/gm)].map((match) => match[1]);
const monthNames = ['Januar', 'Februar', 'März', 'April', 'Mai', 'Juni', 'Juli', 'August', 'September', 'Oktober', 'November', 'Dezember'];
const dates = headings.map((heading) => {
  const parts = heading.match(/^(\d{1,2})\. (\S+) (\d{4}) — Version /);
  assert.ok(parts, `Missing dated version entry: ${heading}`);
  const month = monthNames.indexOf(parts[2]);
  assert.ok(month >= 0, `Unknown month: ${heading}`);
  return Date.UTC(Number(parts[3]), month, Number(parts[1]));
});
assert.ok(dates.every((date, index) => index === 0 || dates[index - 1] >= date), 'Timeline dates must be newest first');
assert.match(headings.at(-1), /Ausgangsentwurf/);
console.log(`Passed: ${files.length} Markdown/HTML documents, ${linkCount} local links/images/anchors, UTF-8, whitespace, central version ${currentVersion} and newest-first Timeline.`);
