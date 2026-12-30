import { test } from "node:test";
import assert from "node:assert/strict";
import { html, raw } from "../src/views/html.ts";

test("escapes interpolated strings", () => {
  assert.equal(html`<p>${"<b>&"}</p>`.value, "<p>&lt;b&gt;&amp;</p>");
});

test("nests fragments without double escaping", () => {
  const inner = html`<em>${"a<b"}</em>`;
  assert.equal(html`<p>${inner}</p>`.value, "<p><em>a&lt;b</em></p>");
});

test("joins arrays and skips empty values", () => {
  assert.equal(html`${["a", "b"]}${null}${false}${undefined}${0}`.value, "ab0");
});

test("raw passes through", () => {
  assert.equal(html`${raw("<br>")}`.value, "<br>");
});
