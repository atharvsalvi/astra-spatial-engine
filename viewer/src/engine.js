import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import * as THREE from "three";
import {
  Viewer,
  SceneFormat,
  SceneRevealMode,
} from "@mkkellogg/gaussian-splats-3d";
import { createMovementInput } from "./movement-input.js";

export function mountScene({
  viewport,
  buttons,
  dialog,
  config,
  blob,
  speed,
  onReady,
  onView,
  onFps,
  onError,
}) {
  const orbitMode = config.demo || config.orbit;
  const controller = new AbortController();
  const { signal } = controller;
  const on = (target, type, fn) =>
    target.addEventListener(type, fn, { signal });
  let frame,
    disposed = false;
  const keys = createMovementInput(
    window,
    document,
    viewport,
    buttons,
    () => !orbitMode && ready && !dialog.open,
    signal,
  );
  let orbit,
    viewer,
    camera,
    ready = false,
    drag = null,
    lastTime = 0,
    frames = 0,
    fpsStart = 0,
    sortDirty = false,
    lastSortTime = 0;
  const worldUp = new THREE.Vector3(),
    forward = new THREE.Vector3(),
    right = new THREE.Vector3(),
    movement = new THREE.Vector3();
  const turn = new THREE.Quaternion();
  function selectView(index) {
    if (!camera) return;
    const v = config.views[index],
      p = new THREE.Vector3(...v.position),
      target = new THREE.Vector3(...v.target);
    camera.position.copy(p);
    camera.up.copy(worldUp);
    camera.lookAt(target);
    if (orbit) {
      orbit.target.copy(target);
      orbit.update();
    }
    camera.updateMatrixWorld(true);
    keys.clear();
    if (ready) viewer.runSplatSort(true, true);
    onView(index);
  }
  function look(dx, dy) {
    if (!ready) return;
    sortDirty = true;
    turn.setFromAxisAngle(worldUp, -dx * 0.0025);
    camera.quaternion.premultiply(turn);
    right.set(1, 0, 0).applyQuaternion(camera.quaternion);
    const old = camera.quaternion.clone();
    turn.setFromAxisAngle(right, -dy * 0.0025);
    camera.quaternion.premultiply(turn);
    camera.getWorldDirection(forward);
    if (Math.abs(forward.dot(worldUp)) > 0.985) camera.quaternion.copy(old);
  }
  viewport.tabIndex = 0;
  on(viewport, "pointerdown", (e) => {
    if (!ready) return;
    viewport.focus({ preventScroll: true });
    if (orbitMode) return;
    drag = { x: e.clientX, y: e.clientY, id: e.pointerId };
    viewport.setPointerCapture(e.pointerId);
  });
  on(viewport, "pointermove", (e) => {
    if (!drag || drag.id !== e.pointerId) return;
    look(e.clientX - drag.x, e.clientY - drag.y);
    drag.x = e.clientX;
    drag.y = e.clientY;
  });
  for (const event of ["pointerup", "pointercancel", "lostpointercapture"])
    on(viewport, event, () => (drag = null));
  on(window, "keydown", (e) => {
    if (
      e.code === "KeyR" &&
      document.activeElement === viewport &&
      !dialog.open
    )
      selectView(0);
    if (e.code === "Escape") drag = null;
  });
  on(window, "blur", () => (drag = null));
  function tick(time) {
    frame = requestAnimationFrame(tick);
    const dt = Math.min((time - lastTime) / 1000, 0.05);
    lastTime = time;
    if (!ready) return;
    camera.getWorldDirection(forward);
    right.set(1, 0, 0).applyQuaternion(camera.quaternion);
    movement.set(0, 0, 0);
    if (keys.has("KeyW") || keys.has("ArrowUp")) movement.add(forward);
    if (keys.has("KeyS") || keys.has("ArrowDown")) movement.sub(forward);
    if (keys.has("KeyD") || keys.has("ArrowRight")) movement.add(right);
    if (keys.has("KeyA") || keys.has("ArrowLeft")) movement.sub(right);
    if (keys.has("KeyE")) movement.add(worldUp);
    if (keys.has("KeyQ")) movement.sub(worldUp);
    if (movement.lengthSq()) {
      sortDirty = true;
      camera.position.addScaledVector(
        movement.normalize(),
        dt *
          speed.current *
          config.movementScale *
          (keys.has("ShiftLeft") || keys.has("ShiftRight") ? 3 : 1),
      );
    }
    camera.updateMatrixWorld();
    if (sortDirty && time - lastSortTime > 100 && !viewer.sortRunning) {
      viewer.runSplatSort(true, true);
      sortDirty = false;
      lastSortTime = time;
    }
    viewer.update();
    viewer.render();
    frames++;
    if (time - fpsStart > 1000) {
      onFps(Math.round((frames * 1000) / (time - fpsStart)));
      frames = 0;
      fpsStart = time;
    }
  }

  worldUp.fromArray(config.up).normalize();
  camera = new THREE.PerspectiveCamera(
    config.fov,
    viewport.clientWidth / viewport.clientHeight,
    0.01,
    1000,
  );
  function frameScene() {
    if (orbitMode) {
      camera.fov = Math.min(
        93,
        Math.max(
          config.fov,
          (2 * Math.atan(0.29 / camera.aspect) * 180) / Math.PI,
        ),
      );
      camera.updateProjectionMatrix();
    }
  }
  frameScene();
  selectView(0);
  const renderer = new THREE.WebGLRenderer({
    antialias: false,
    alpha: false,
    powerPreference: "high-performance",
  });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
  renderer.setSize(viewport.clientWidth, viewport.clientHeight);
  viewport.appendChild(renderer.domElement);
  if (orbitMode) {
    orbit = new OrbitControls(camera, renderer.domElement);
    orbit.enablePan = false;
    orbit.minDistance =
      camera.position.distanceTo(new THREE.Vector3(...config.views[0].target)) *
      0.42;
    orbit.maxDistance = orbit.minDistance * 5.5;
    orbit.rotateSpeed = 0.65;
    orbit.target.fromArray(config.views[0].target);
    orbit.update();
    orbit.addEventListener("change", () => {
      sortDirty = true;
    });
  }

  on(renderer.domElement, "webglcontextlost", (e) => {
    e.preventDefault();
    ready = false;
    onError(new Error("Graphics connection lost. Reload to reconnect."));
  });
  viewer = new Viewer({
    rootElement: viewport,
    sceneRevealMode: orbitMode
      ? SceneRevealMode.Instant
      : SceneRevealMode.Default,
    renderer,
    camera,
    selfDrivenMode: false,
    useBuiltInControls: false,
    sharedMemoryForWorkers: false,
    gpuAcceleratedSort: false,
    integerBasedSort: true,
    sphericalHarmonicsDegree: 0,
  });
  on(window, "resize", () => {
    camera.aspect = viewport.clientWidth / viewport.clientHeight;
    frameScene();
    camera.updateProjectionMatrix();
    renderer.setSize(viewport.clientWidth, viewport.clientHeight);
  });

  const url = URL.createObjectURL(blob);
  async function load() {
    try {
      await viewer.addSplatScene(url, {
        format: SceneFormat.Splat,
        showLoadingUI: false,
        progressiveLoad: false,
        splatAlphaRemovalThreshold: 1,
      });
      if (disposed) return;
      ready = true;
      selectView(0);
      onReady();
      frame = requestAnimationFrame(tick);
    } catch (error) {
      if (!disposed) onError(error);
    } finally {
      URL.revokeObjectURL(url);
    }
  }
  load();
  return {
    selectView,
    clear: keys.clear,
    dispose() {
      disposed = true;
      controller.abort();
      cancelAnimationFrame(frame);
      keys.clear();
      URL.revokeObjectURL(url);
      orbit?.dispose();
      viewer.dispose();
      renderer.dispose();
      renderer.domElement.remove();
    },
  };
}
