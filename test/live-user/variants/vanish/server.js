import { createServer } from 'node:http';
import { readFileSync } from 'node:fs';
import { add, load } from './data.js';
import { page } from './page.js';

const css = readFileSync(new URL('./public/style.css', import.meta.url));

export function app(file) {
  return createServer(async (req, res) => {
    if (req.method === 'GET' && req.url === '/style.css') {
      res.writeHead(200, { 'content-type': 'text/css' });
      return res.end(css);
    }
    if (req.method === 'GET' && req.url === '/') {
      res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' });
      return res.end(page(await load(file)));
    }
    if (req.method === 'POST' && req.url === '/dishes') {
      let body = '';
      for await (const chunk of req) body += chunk;
      const form = new URLSearchParams(body);
      await add(file, { name: form.get('name') ?? '', dish: form.get('dish') ?? '', type: form.get('type') ?? '' });
      res.writeHead(303, { location: '/' });
      return res.end();
    }
    res.writeHead(404, { 'content-type': 'text/plain' });
    res.end('Not found');
  });
}

if (import.meta.main ?? process.argv[1] === new URL(import.meta.url).pathname) {
  const port = Number(process.env.PORT ?? 3000);
  app(process.env.DATA_FILE ?? 'data/dishes.json').listen(port, () => console.log(`http://localhost:${port}`));
}
