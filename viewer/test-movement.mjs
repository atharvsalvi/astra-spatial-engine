import { test } from "node:test";
import assert from "node:assert/strict";
import { createMovementInput } from "./src/movement-input.js";

test("keyboard and touch holds release independently and stop on blur or teardown", () => {
  const [win, doc, touch] = Array.from({ length: 3 }, () => new EventTarget());
  const camera = {
    focus() {
      doc.activeElement = camera;
    },
  };
  touch.dataset = { move: "KeyW" };
  touch.setPointerCapture = () => {};
  const lifecycle = new AbortController();
  const controls = createMovementInput(
    win,
    doc,
    camera,
    [touch],
    () => true,
    lifecycle.signal,
  );
  const send = (type, target = win) =>
    target.dispatchEvent(
      Object.assign(new Event(type), { code: "KeyW", pointerId: 9 }),
    );
  send("keydown");
  assert.equal(controls.has("KeyW"), false);
  send("pointerdown", touch);
  send("keydown");
  send("keyup");
  assert.equal(controls.has("KeyW"), true);
  send("pointercancel");
  assert.equal(controls.has("KeyW"), false);
  send("keydown");
  assert.equal(controls.has("KeyW"), true);
  send("blur");
  assert.equal(controls.has("KeyW"), false);
  lifecycle.abort();
  send("keydown");
  assert.equal(controls.has("KeyW"), false);
});
import { sneaker } from "./src/demo.js";
import { readFileSync } from "node:fs";
test("shoe data and presets match the captured demo", () => {
  const data = readFileSync(new URL("./demo-assets/sneaker.splat", import.meta.url));
  assert.equal(data.length, sneaker.bytes);
  assert.equal(sneaker.views.length, 3);
  for (const view of sneaker.views)
    assert.deepEqual(view.target, sneaker.views[0].target);
  for (let i = 0; i < data.length; i += 32) {
    for (let j = 0; j < 6; j++) {
      const value = data.readFloatLE(i + j * 4);
      assert.ok(Number.isFinite(value) && (j < 3 || value > 0));
    }
  }
});
