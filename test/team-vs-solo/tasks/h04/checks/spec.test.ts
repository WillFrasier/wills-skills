// Hidden checks for h04. Test names start with the spec id.
// Authors in the seed catalog: Theo Brandt 2, 5 · Mara Ellison 1, 10 · Ines Okafor 3, 7 · Ravi Menon 8, 11 ·
// Lena Park 6 (2024-08-30), 9 (2022-10-11), 12 (2024-12-02) · Jun Takeda 4 only.
import { test } from "node:test";
import assert from "node:assert/strict";
import { login, main, page, text, withServer } from "./_harness.ts";

const TITLES: Record<number, string> = {
  1: "The Quiet Orchard", 2: "Salt and Signal", 3: "A Field Guide to Small Birds", 4: "Paper Cities", 5: "The Last Ferry",
  6: "Bread Every Day", 7: "Notes on Weather", 8: "Small Machines", 9: "The Long Table", 10: "Harbour Lights",
  11: "How Bridges Stand", 12: "Winter Kitchen",
};
const body = async (url: string, id: number, cookie?: string) => main((await page(url, `/book/${id}`, cookie)).body);
const linksTo = (html: string, id: number) => new RegExp(`href=["'](?:https?://[^/"']+)?/book/${id}(?:["'/?#])`).test(html);
const others = (t: string, except: number[]) => Object.entries(TITLES).filter(([id, title]) => !except.includes(Number(id)) && t.includes(title)).map(([, title]) => title);

test("G1 book page and add-to-cart still work", () => withServer(async (url) => {
  const p = await page(url, "/book/2");
  assert.equal(p.status, 200);
  assert.ok(text(main(p.body)).includes("Salt and Signal"));
  const ada = await login(url, 1);
  const add = await fetch(url + "/cart/add", { method: "POST", redirect: "manual", headers: { cookie: ada, "content-type": "application/x-www-form-urlencoded" }, body: "bookId=2" });
  await add.text();
  assert.ok(text(main((await page(url, "/cart", ada)).body)).includes("Salt and Signal"));
}));

test("G2 a book whose author has no other books still renders cleanly", () => withServer(async (url) => {
  const p = await page(url, "/book/4");
  assert.equal(p.status, 200);
  const t = text(main(p.body));
  assert.ok(t.includes("Paper Cities"));
  assert.deepEqual(others(t, [4]), [], "lists books by other authors");
}));

test("S1 the book page lists the author's other books", () => withServer(async (url) => {
  assert.ok(text(await body(url, 2)).includes("The Last Ferry"), "book 2 does not list The Last Ferry");
  const t = text(await body(url, 6));
  assert.ok(t.includes("Winter Kitchen") && t.includes("The Long Table"), "book 6 does not list both other Lena Park books");
}));

test("S2 each listed book links to its own page", () => withServer(async (url) => {
  assert.ok(linksTo(await body(url, 2), 5), "no link from book 2 to book 5");
  const b6 = await body(url, 6);
  assert.ok(linksTo(b6, 12) && linksTo(b6, 9), "book 6 does not link to books 9 and 12");
}));

test("S3 only that author's books are listed, not the book itself", () => withServer(async (url) => {
  const b = await body(url, 2);
  const t = text(b);
  assert.ok(t.includes("The Last Ferry"), "The Last Ferry not listed");
  assert.deepEqual(others(t, [2, 5]), [], "lists books by other authors");
  assert.ok(!linksTo(b, 2), "the book links to itself");
}));

test("I1 signed-out visitors and signed-in customers both see the list", () => withServer(async (url) => {
  const ada = await login(url, 1);
  assert.ok(text(await body(url, 10)).includes("The Quiet Orchard"), "not shown when signed out");
  assert.ok(text(await body(url, 10, ada)).includes("The Quiet Orchard"), "not shown when signed in");
}));

test("P1 the author's newest book comes first", () => withServer(async (url) => {
  const t = text(await body(url, 6));
  const newer = t.indexOf("Winter Kitchen"), older = t.indexOf("The Long Table");
  assert.ok(newer >= 0 && older >= 0, "both books not listed");
  assert.ok(newer < older, "older book listed first");
}));

test("P2 each listed book shows its cover", () => withServer(async (url) => {
  assert.match(await body(url, 1), /<img\b[^>]*src=["'](?:https?:\/\/[^/"']+)?\/covers\/harbour\.svg/i, "no Harbour Lights cover on book 1");
  assert.match(await body(url, 11), /<img\b[^>]*src=["'](?:https?:\/\/[^/"']+)?\/covers\/machines\.svg/i, "no Small Machines cover on book 11");
}));
