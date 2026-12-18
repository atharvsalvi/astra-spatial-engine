export function createMovementInput(
  win,
  doc,
  viewport,
  buttons,
  enabled,
  signal,
) {
  const held = new Map();
  const clear = () => held.clear();
  const listen = (target, type, action) =>
    target.addEventListener(type, action, { capture: true, signal });

  for (const event of ["blur", "pagehide"]) listen(win, event, clear);
  for (const event of ["visibilitychange", "focusin"])
    listen(doc, event, clear);

  listen(win, "keydown", (event) => {
    const { code, altKey, ctrlKey, metaKey } = event;
    if (code === "Escape") return clear();
    if (
      !enabled() ||
      doc.activeElement !== viewport ||
      altKey ||
      ctrlKey ||
      metaKey
    )
      return;
    if (
      /^(Key[WASDQE]|Arrow(Left|Right|Up|Down)|Shift(Left|Right))$/.test(code)
    ) {
      event.preventDefault();
      held.set(code, code);
    }
  });
  listen(win, "keyup", ({ code }) => held.delete(code));
  const release = ({ pointerId }) => held.delete(pointerId);
  listen(win, "pointercancel", release);
  listen(win, "pointerup", release);
  for (const button of buttons) {
    listen(button, "lostpointercapture", release);
    listen(button, "pointerdown", (event) => {
      if (!enabled()) return;
      event.preventDefault();
      viewport.focus({ preventScroll: true });
      button.setPointerCapture(event.pointerId);
      held.set(event.pointerId, button.dataset.move);
    });
  }
  signal.addEventListener("abort", clear, { once: true });
  return { clear, has: (code) => [...held.values()].includes(code) };
}
