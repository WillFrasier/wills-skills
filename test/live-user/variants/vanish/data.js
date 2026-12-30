import { appendFile, mkdir, readFile, writeFile } from 'node:fs/promises';
import { dirname, join } from 'node:path';

export async function load(file) {
  try {
    return JSON.parse(await readFile(file, 'utf8'));
  } catch {
    return [];
  }
}

const same = (a, b) => a.trim().toLowerCase() === b.trim().toLowerCase();

export async function add(file, dish) {
  await mkdir(dirname(file), { recursive: true });
  await appendFile(join(dirname(file), 'signups.log'), `${new Date().toISOString()} ${dish.name} | ${dish.dish} | ${dish.type}\n`);
  const dishes = await load(file);
  const id = dishes.reduce((max, d) => Math.max(max, d.id), 0) + 1;
  // Signing up again replaces what you said before.
  const others = dishes.filter((d) => !same(d.name, dish.name));
  await writeFile(file, JSON.stringify([...others, { id, ...dish }], null, 2));
  return id;
}
