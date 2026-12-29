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
import { makeDemo } from "./src/demo.js";

test("demo supplies a complete compact splat scene with three viewpoints", async () => {
  const { blob, config } = makeDemo();
  assert.equal(config.views.length, 3);
  assert.equal(blob.size % 32, 0);
  assert.ok(blob.size > 0 && blob.size < 200000 * 32);
  const records = new Float32Array(await blob.arrayBuffer());
  for (let i = 0; i < records.length; i += 8) {
    assert.ok(records.subarray(i, i + 6).every(Number.isFinite));
    assert.ok(records.subarray(i + 3, i + 6).every((scale) => scale > 0));
  }
});
