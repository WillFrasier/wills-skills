import { test } from "node:test";
import assert from "node:assert/strict";
import { Router } from "../src/router.ts";

const noop = () => {};

test("matches static and parameterised paths", () => {
  const r = new Router().add({ method: "GET", path: "/", handler: noop }, { method: "GET", path: "/classes/:id", handler: noop });
  assert.equal(r.match("GET", "/")?.route.path, "/");
  assert.deepEqual(r.match("GET", "/classes/204")?.params, { id: "204" });
  assert.deepEqual(r.match("GET", "/classes/204/")?.params, { id: "204" });
});

test("method has to match", () => {
  const r = new Router().add({ method: "POST", path: "/classes/:id/book", handler: noop });
  assert.equal(r.match("GET", "/classes/1/book"), null);
  assert.ok(r.hasPath("/classes/1/book"));
});

test("does not match partial paths", () => {
  const r = new Router().add({ method: "GET", path: "/classes/:id", handler: noop });
  assert.equal(r.match("GET", "/classes/1/book"), null);
  assert.equal(r.match("GET", "/classes"), null);
});

test("first matching route wins", () => {
  const r = new Router().add(
    { method: "GET", path: "/admin/classes/new", handler: noop },
    { method: "GET", path: "/admin/classes/:id", handler: noop },
  );
  assert.equal(r.match("GET", "/admin/classes/new")?.route.path, "/admin/classes/new");
});
