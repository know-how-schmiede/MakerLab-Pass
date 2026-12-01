// Buildless design preview. Bind to loopback only; do not use as a production server.
import http from 'node:http';
import path from 'node:path';
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const types = { '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.png': 'image/png', '.md': 'text/plain; charset=utf-8' };
const server = http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url, 'http://127.0.0.1');
    const requested = decodeURIComponent(url.pathname === '/' ? '/docu/design/index.html' : url.pathname);
    const filename = path.resolve(root, `.${requested}`);
    const relative = path.relative(root, filename).replaceAll('\\', '/');
    if (relative.startsWith('../') || path.isAbsolute(relative) || !/^(docu\/design\/[^/]+\.(html|css|js)|docu\/Design-Guide\.md|images\/[^/]+\.png)$/.test(relative)) {
      res.writeHead(404).end('Not found');
      return;
    }
    const data = await readFile(filename);
    res.writeHead(200, { 'Content-Type': types[path.extname(filename)], 'Cache-Control': 'no-store' }).end(data);
  } catch {
    res.writeHead(404).end('Not found');
  }
});
server.listen(8765, '127.0.0.1', () => console.log('MakerLab Pass preview: http://127.0.0.1:8765/docu/design/index.html'));
