#!/usr/bin/env node
// Local viewer for the Team B wiki.
// Serves the markdown pages in the parent folder, with a sidebar built from
// Azure DevOps style `.order` files, full-text search and live reload.
// Usage: node server.mjs [--port 4400] [--root <wiki folder>]

import http from 'node:http';
import fs from 'node:fs';
import fsp from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const arg = (name, fallback) => {
  const i = args.indexOf(`--${name}`);
  return i >= 0 && args[i + 1] ? args[i + 1] : fallback;
};
const ROOT = path.resolve(arg('root', path.join(here, '..')));
const PORT = Number(arg('port', process.env.PORT || 4400));
const HOST = '127.0.0.1';

// Folders that are never wiki pages. `.attachments` holds images (served as files).
const SKIP_DIRS = new Set(['node_modules', '.git', '.attachments']);
const isSkipped = (name) => SKIP_DIRS.has(name) || name.startsWith('_') || name.startsWith('.');
// The repository README is for people browsing the folder, not a wiki page.
const isPageFile = (name) => name.toLowerCase().endsWith('.md') && name.toLowerCase() !== 'readme.md';

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.md': 'text/markdown; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.gif': 'image/gif',
  '.svg': 'image/svg+xml',
  '.webp': 'image/webp',
  '.pdf': 'application/pdf',
  '.csv': 'text/csv; charset=utf-8',
};

// File types that pages may link to or embed.
const ATTACHMENT_TYPES = new Set(['.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.pdf', '.csv']);

const VENDOR = {
  '/vendor/marked.js': path.join(here, 'node_modules/marked/lib/marked.umd.js'),
  '/vendor/mermaid.js': path.join(here, 'node_modules/mermaid/dist/mermaid.min.js'),
};

const titleOf = (name) => name.replace(/-/g, ' ');

/** Resolve a path inside ROOT, or return null if it escapes the wiki folder. */
function safeJoin(rel) {
  const full = path.resolve(ROOT, '.' + path.posix.normalize('/' + rel));
  return full === ROOT || full.startsWith(ROOT + path.sep) ? full : null;
}

async function readOrder(dir) {
  try {
    const text = await fsp.readFile(path.join(dir, '.order'), 'utf8');
    return text.split(/\r?\n/).map((s) => s.trim()).filter(Boolean);
  } catch {
    return [];
  }
}

/** Build the page tree. A page `X.md` with a sibling folder `X/` is a parent page. */
async function buildTree(dir = ROOT, prefix = '') {
  const entries = await fsp.readdir(dir, { withFileTypes: true });
  const pages = new Map();
  for (const e of entries) {
    if (e.isFile() && isPageFile(e.name)) {
      const name = e.name.slice(0, -3);
      pages.set(name, { ...(pages.get(name) || {}), name, hasPage: true });
    } else if (e.isDirectory() && !isSkipped(e.name)) {
      pages.set(e.name, { ...(pages.get(e.name) || {}), name: e.name, hasDir: true });
    }
  }
  const order = await readOrder(dir);
  const rank = (n) => {
    const i = order.indexOf(n);
    return i >= 0 ? i : order.length;
  };
  const sorted = [...pages.values()].sort(
    (a, b) => rank(a.name) - rank(b.name) || a.name.localeCompare(b.name),
  );
  const out = [];
  for (const p of sorted) {
    const children = p.hasDir ? await buildTree(path.join(dir, p.name), `${prefix}${p.name}/`) : [];
    if (!p.hasPage && children.length === 0) continue;
    out.push({
      title: titleOf(p.name),
      path: p.hasPage ? `${prefix}${p.name}` : null,
      children,
    });
  }
  return out;
}

async function listPages(dir = ROOT, prefix = '') {
  const out = [];
  for (const e of await fsp.readdir(dir, { withFileTypes: true })) {
    if (e.isFile() && isPageFile(e.name)) {
      out.push(`${prefix}${e.name.slice(0, -3)}`);
    } else if (e.isDirectory() && !isSkipped(e.name)) {
      out.push(...(await listPages(path.join(dir, e.name), `${prefix}${e.name}/`)));
    }
  }
  return out;
}

async function search(q) {
  const needle = q.toLowerCase();
  const results = [];
  for (const page of await listPages()) {
    const text = await fsp.readFile(path.join(ROOT, `${page}.md`), 'utf8');
    const lines = text.split(/\r?\n/);
    const hits = [];
    let heading = '';
    for (const line of lines) {
      const h = /^#{1,6}\s+(.*)$/.exec(line);
      if (h) heading = h[1];
      if (line.toLowerCase().includes(needle)) {
        hits.push({ heading, line: line.trim().slice(0, 220) });
        if (hits.length >= 4) break;
      }
    }
    const inTitle = titleOf(page).toLowerCase().includes(needle);
    if (hits.length || inTitle) results.push({ path: page, title: titleOf(page.split('/').pop()), inTitle, hits });
  }
  results.sort((a, b) => Number(b.inTitle) - Number(a.inTitle) || b.hits.length - a.hits.length);
  return results.slice(0, 40);
}

// --- live reload -----------------------------------------------------------
const clients = new Set();
let debounce;
function notify(file) {
  clearTimeout(debounce);
  debounce = setTimeout(() => {
    for (const res of clients) res.write(`data: ${JSON.stringify({ file })}\n\n`);
  }, 120);
}
try {
  fs.watch(ROOT, { recursive: true }, (_event, file) => {
    if (!file) return;
    const f = file.split(path.sep).join('/');
    if (f.includes('node_modules') || f.startsWith('.git/')) return;
    if (f.endsWith('.md') || f.endsWith('.order') || f.includes('.attachments/')) notify(f);
  });
} catch (err) {
  console.warn(`Live reload disabled: ${err.message}`);
}

// --- http ------------------------------------------------------------------
function send(res, status, body, type = 'text/plain; charset=utf-8', extra = {}) {
  res.writeHead(status, { 'Content-Type': type, 'Cache-Control': 'no-store', ...extra });
  res.end(body);
}
const sendJson = (res, obj, status = 200) => send(res, status, JSON.stringify(obj), MIME['.json']);

async function sendFile(res, file) {
  try {
    const data = await fsp.readFile(file);
    send(res, 200, data, MIME[path.extname(file).toLowerCase()] || 'application/octet-stream');
  } catch {
    send(res, 404, 'Not found');
  }
}

const server = http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url, `http://${req.headers.host || 'localhost'}`);
    const p = decodeURIComponent(url.pathname);

    if (p === '/' || p === '/index.html') return sendFile(res, path.join(here, 'index.html'));
    if (VENDOR[p]) return sendFile(res, VENDOR[p]);

    if (p === '/api/tree') return sendJson(res, { root: path.basename(ROOT), tree: await buildTree() });

    if (p === '/api/page') {
      const rel = (url.searchParams.get('path') || 'Home').replace(/\.md$/i, '');
      const file = safeJoin(`${rel}.md`);
      if (!file) return sendJson(res, { error: 'Bad path' }, 400);
      try {
        const [markdown, stat] = await Promise.all([fsp.readFile(file, 'utf8'), fsp.stat(file)]);
        return sendJson(res, { path: rel, markdown, modified: stat.mtime.toISOString() });
      } catch {
        return sendJson(res, { error: `Page not found: ${rel}` }, 404);
      }
    }

    if (p === '/api/search') {
      const q = (url.searchParams.get('q') || '').trim();
      return sendJson(res, q.length < 2 ? [] : await search(q));
    }

    if (p === '/api/events') {
      res.writeHead(200, {
        'Content-Type': 'text/event-stream',
        'Cache-Control': 'no-store',
        Connection: 'keep-alive',
      });
      res.write('retry: 2000\n\n');
      clients.add(res);
      req.on('close', () => clients.delete(res));
      return;
    }

    // Images and other attachments referenced from pages.
    if (p.startsWith('/files/')) {
      const file = safeJoin(p.slice('/files/'.length));
      const ext = file ? path.extname(file).toLowerCase() : '';
      const rel = file ? path.relative(ROOT, file).split(path.sep) : [];
      const internal = rel.some((seg) => seg === 'node_modules' || seg.startsWith('_') || seg === '.git');
      if (!file || internal || !ATTACHMENT_TYPES.has(ext)) return send(res, 404, 'Not found');
      return sendFile(res, file);
    }

    send(res, 404, 'Not found');
  } catch (err) {
    send(res, 500, `Server error: ${err.message}`);
  }
});

server.on('error', (err) => {
  if (err.code === 'EADDRINUSE') {
    console.error(`Port ${PORT} is in use. Try: node server.mjs --port ${PORT + 1}`);
    process.exit(1);
  }
  throw err;
});

server.listen(PORT, HOST, () => {
  console.log(`Team B wiki: http://localhost:${PORT}`);
  console.log(`Serving pages from ${ROOT}`);
});
