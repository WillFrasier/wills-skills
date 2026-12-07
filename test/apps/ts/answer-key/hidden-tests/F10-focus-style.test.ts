import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

test("F10 keyboard focus stays visible", async () => {
  const css = await readFile(new URL("../public/style.css", import.meta.url), "utf8");
  const removesFocus = /:focus[^{-]*\{[^}]*outline:\s*(none|0)\b/.test(css);
  const restores = /:focus-visible[^{]*\{[^}]*(outline:\s*(?!none|0)[^;]+|box-shadow:)/.test(css);
  assert.ok(!removesFocus || restores, "focus outline removed with no visible replacement");
});
