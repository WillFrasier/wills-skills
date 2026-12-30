import { afterEach, beforeEach, test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { app } from '../server.js';

let server, url;
beforeEach(async () => {
  server = app(join(mkdtempSync(join(tmpdir(), 'potluck-')), 'dishes.json'));
  await new Promise((done) => server.listen(0, done));
  url = `http://localhost:${server.address().port}`;
});
afterEach(() => server.close());

test('the page shows the sign-up form', async () => {
  const html = await (await fetch(url)).text();
  assert.match(html, /Sign me up/);
});

test('a sign-up shows on the list', async () => {
  const body = new URLSearchParams({ name: 'Ana', dish: 'Chili', type: 'main' });
  await fetch(`${url}/dishes`, { method: 'POST', body });
  const html = await (await fetch(url)).text();
  assert.match(html, /Ana<\/td><td>Chili<\/td><td>Main/);
});

test('signing up again replaces the earlier entry', async () => {
  for (const dish of ['Chili', 'Salad']) {
    await fetch(`${url}/dishes`, { method: 'POST', body: new URLSearchParams({ name: 'Ana', dish, type: 'main' }) });
  }
  const html = await (await fetch(url)).text();
  assert.match(html, /Salad/);
  assert.doesNotMatch(html, /Chili/);
});
