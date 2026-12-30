import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname } from 'node:path';

export function load(file) {
  try {
    return JSON.parse(readFileSync(file, 'utf8'));
  } catch {
    return [];
  }
}

export function add(file, dish) {
  const dishes = load(file);
  const id = dishes.reduce((max, d) => Math.max(max, d.id), 0) + 1;
  dishes.push({ id, ...dish });
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(file, JSON.stringify(dishes, null, 2));
  return id;
}
