import { beforeEach, test } from "node:test";
import assert from "node:assert/strict";
import { freshStudio, get, post, signInAs, startServer } from "./helpers.ts";

const { url, server } = await startServer();
test.after(() => server.close());
beforeEach(() => freshStudio());

test("home page shows today's classes", async () => {
  const res = await get(url, "/");
  assert.equal(res.status, 200);
  const body = await res.text();
  assert.match(body, /<main>/);
  assert.match(body, /Morning Flow/);
});

test("stylesheet is served", async () => {
  const res = await get(url, "/static/studio.css");
  assert.equal(res.status, 200);
  assert.match(res.headers.get("content-type") ?? "", /text\/css/);
});

test("schedule shows the requested week", async () => {
  const body = await (await get(url, "/schedule?week=2026-03-18")).text();
  assert.match(body, /Week of Mon 16 Mar/);
  assert.match(body, /Mat Pilates/);
});

test("unknown class is a 404", async () => {
  assert.equal((await get(url, "/classes/999")).status, 404);
  assert.equal((await get(url, "/classes/abc")).status, 404);
});

test("demo sign-in sets a session cookie", async () => {
  const res = await get(url, "/login?as=1");
  assert.equal(res.status, 303);
  assert.match(res.headers.get("set-cookie") ?? "", /studio_sid=/);
  assert.equal((await get(url, "/login?as=42")).status, 400);
});

test("account needs a sign-in", async () => {
  const res = await get(url, "/account");
  assert.equal(res.status, 303);
  assert.match(res.headers.get("location") ?? "", /^\/login/);
});

test("account page lists credits and bookings", async () => {
  const cookie = await signInAs(url, 1);
  const body = await (await get(url, "/account", cookie)).text();
  assert.match(body, /Class credits: <strong>8<\/strong>/);
  assert.match(body, /Strength Circuit/);
});

test("book a class from the class page", async () => {
  const cookie = await signInAs(url, 1);
  const res = await post(url, "/classes/206/book", cookie);
  assert.equal(res.status, 303);
  assert.match(res.headers.get("location") ?? "", /^\/classes\/206\?flash=/);
  const page = await (await get(url, "/classes/206", cookie)).text();
  assert.match(page, /booked in/);
});

test("saving the profile needs a name", async () => {
  const cookie = await signInAs(url, 2);
  assert.equal((await post(url, "/account", cookie, { name: " ", notes: "" })).status, 400);
  assert.equal((await post(url, "/account", cookie, { name: "Eli B", notes: "" })).status, 303);
});

test("members can't open teaching or admin pages", async () => {
  const cookie = await signInAs(url, 1);
  assert.equal((await get(url, "/teach", cookie)).status, 403);
  assert.equal((await get(url, "/admin", cookie)).status, 403);
});

test("instructor sees their roster", async () => {
  const cookie = await signInAs(url, 3);
  const res = await get(url, "/teach/classes/205", cookie);
  assert.equal(res.status, 200);
  assert.match(await res.text(), /Noor Vasquez-Hale/);
});

test("admin dashboard and cancelling a class", async () => {
  const cookie = await signInAs(url, 4);
  assert.equal((await get(url, "/admin", cookie)).status, 200);
  const res = await post(url, "/admin/classes/205/cancel", cookie);
  assert.equal(res.status, 303);
  const page = await (await get(url, "/classes/205", cookie)).text();
  assert.match(page, /Cancelled/);
});

test("admin adds a class", async () => {
  const cookie = await signInAs(url, 4);
  const res = await post(url, "/admin/classes", cookie, {
    typeId: "5", instructorId: "3", date: "2026-03-20", time: "07:15", room: "Room B", capacity: "8",
  });
  assert.equal(res.status, 303);
  const page = await (await get(url, res.headers.get("location") ?? "/", cookie)).text();
  assert.match(page, /Mobility Reset/);
  assert.match(page, /8 of 8 left/);
});

test("sign-in only follows local next= paths", async () => {
  const ok = await get(url, "/login?as=1&next=%2Faccount");
  assert.equal(ok.headers.get("location"), "/account");
  for (const bad of ["//evil.example", "/\\evil.example", "https://evil.example"]) {
    const res = await get(url, `/login?as=1&next=${encodeURIComponent(bad)}`);
    assert.equal(res.headers.get("location"), "/");
  }
});
