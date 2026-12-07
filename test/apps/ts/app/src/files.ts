import { readFile } from "node:fs/promises";
import path from "node:path";

export const COVERS_DIR = path.resolve(import.meta.dirname, "../public/covers");

export function resolveCoverPath(name: string): string {
  return path.join(COVERS_DIR, decodeURIComponent(name));
}

export async function readCover(name: string): Promise<Buffer | null> {
  try {
    return await readFile(resolveCoverPath(name));
  } catch {
    return null;
  }
}
