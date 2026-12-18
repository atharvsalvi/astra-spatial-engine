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
