#!/usr/bin/env node
// Render contact sheet Three.js headless memakai Playwright Chromium.
// File disajikan lewat server HTTP lokal karena modul ES diblokir di file://.
import { chromium } from 'playwright';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import fs from 'node:fs';

const args = process.argv.slice(2);
function opt(name, fallback) {
  const i = args.indexOf(name);
  return i >= 0 ? args[i + 1] : fallback;
}
const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const glb = path.resolve(opt('--glb', 'assets/decoded/models/wajah-rezal-v5-1.glb'));
const out = path.resolve(opt('--out', 'output/contact-sheet.png'));
const label = opt('--label', 'Hasil');
if (!fs.existsSync(glb)) { console.error('GLB tidak ditemukan:', glb); process.exit(1); }
fs.mkdirSync(path.dirname(out), { recursive: true });

const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript',
  '.json': 'application/json', '.png': 'image/png', '.glb': 'model/gltf-binary' };
const server = http.createServer((req, res) => {
  const urlPath = decodeURIComponent(new URL(req.url, 'http://127.0.0.1').pathname);
  const filePath = path.join(root, urlPath);
  if (!filePath.startsWith(root) || !fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
    res.writeHead(404); res.end('tidak ditemukan'); return;
  }
  res.writeHead(200, { 'Content-Type': types[path.extname(filePath)] || 'application/octet-stream' });
  fs.createReadStream(filePath).pipe(res);
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const port = server.address().port;
const rel = path.relative(path.join(root, 'scripts'), glb).split(path.sep).join('/');
const url = `http://127.0.0.1:${port}/scripts/contact.html?file=${encodeURIComponent(rel)}&label=${encodeURIComponent(label)}`;
const browser = await chromium.launch({
  args: ['--use-gl=swiftshader'],
  ...(process.env.PLAYWRIGHT_CHROMIUM_PATH ? { executablePath: process.env.PLAYWRIGHT_CHROMIUM_PATH } : {}),
});
try {
  const page = await browser.newPage({ viewport: { width: 1600, height: 1200 } });
  page.on('pageerror', e => console.error('pageerror:', e.message));
  page.on('console', m => { if (m.type() === 'error') console.error('console:', m.text()); });
  await page.goto(url);
  await page.waitForFunction(() => document.title === 'DONE', null, { timeout: 120000 });
  await page.waitForTimeout(500);
  await page.screenshot({ path: out, fullPage: true });
  console.log('contact sheet:', out);
} finally {
  await browser.close();
  server.close();
}
