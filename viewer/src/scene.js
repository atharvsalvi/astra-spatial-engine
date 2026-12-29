import { sneaker } from "./demo.js";

import * as THREE from "three";
export async function importCapture(files) {
  const model = files.find((f) => /\.splat$/i.test(f.name));
  const cameras = files.find((f) => /\.json$/i.test(f.name));

  if (
    files.length !== 2 ||
    !model ||
    !cameras ||
    !model.size ||
    model.size % 32
  )
    throw Error(
      "Choose one compact .splat file and one matching cameras.json together.",
    );
  const {
    world_to_camera: poses,
    intrinsics,
    height,
    capture_mode,
  } = JSON.parse(await cameras.text());
  const fy = intrinsics[0][1][1];
  if (!(fy > 0 && height > 0 && poses.length >= 3))
    throw Error("Invalid camera calibration.");
  const up = new THREE.Vector3(),
    center = new THREE.Vector3();
  const path = poses.map((rows) => {
    const m = new THREE.Matrix4().set(...rows.flat());
    if (!m.elements.every(Number.isFinite) || Math.abs(m.determinant()) < 1e-8)
      throw Error("Invalid camera pose.");
    const p = new THREE.Vector3().setFromMatrixPosition(m.invert());
    center.add(p);
    up.sub(new THREE.Vector3().setFromMatrixColumn(m, 1));
    return {
      position: p.toArray(),
      target: p
        .clone()
        .add(new THREE.Vector3().setFromMatrixColumn(m, 2))
        .toArray(),
    };
  });
  center.divideScalar(path.length);
  const scale = path.reduce(
    (r, v) => Math.max(r, center.distanceTo(new THREE.Vector3(...v.position))),
    0,
  );
  if (!scale || !up.length()) throw Error("Invalid camera trajectory.");
  const config = {
    title: model.name.slice(0, -6),
    up: up.normalize().toArray(),
    bytes: model.size,
    fov: (2 * Math.atan(height / (2 * fy)) * 180) / Math.PI,
    movementScale: scale / 5.66,
    views: [0.35, 0.65, 0.85].map((f, i) => ({
      ...path[Math.round(f * (path.length - 1))],
      label: "View " + (i + 1),
    })),
  };

  if (capture_mode === "object") {
    const data = new Float32Array(await model.arrayBuffer());
    const center = new THREE.Vector3();
    const point = new THREE.Vector3();
    for (let i = 0; i < data.length; i += 8)
      center.add(point.fromArray(data, i));
    center.multiplyScalar(8 / data.length);
    for (const v of config.views) v.target = center.toArray();
    config.orbit = true;
    config.fov *= 1.12;
  }
  return { config, blob: model };
}
export async function loadScene(signal, progress) {
  const embedded = window.__ASTRA_FILES__;
  const params = new URLSearchParams(location.search);
  if (params.has("import")) return null;

  const get = async (path) => {
    if (embedded) {
      if (!Object.hasOwn(embedded, path)) throw Error("Missing scene data");
      return new Response(
        Uint8Array.from(atob(embedded[path]), (c) => c.charCodeAt(0)),
      );
    }
    const res = await fetch(path, { signal, cache: "no-store" });
    if (!res.ok) throw Error("Unable to load " + path);
    return res;
  };
  if (!params.has("demo") && embedded?.["comparison.json"]) {
    const query = params;
    if (query.has("home")) return null;
    const { runs } = await (await get("comparison.json")).json();
    const run = runs.find((row) => row.run === query.get("run")) || runs[0];
    const model = await (await get(run.run + "/desk.splat")).blob();
    if (model.size !== run.preview_bytes) throw Error("Incomplete model");
    const cameras = await (await get(run.run + "/cameras.json")).blob();
    const scene = await importCapture([
      new File([model], run.run + ".splat"),
      new File([cameras], "cameras.json"),
    ]);
    scene.config.title = "Desk";
    return { ...scene, runs, run };
  }
  const custom =
    embedded && !params.has("demo") && (await (await get("scene.json")).json());
  const config = custom?.parts?.length
    ? custom
    : { ...sneaker, parts: ["sneaker.splat"] };
  let received = 0;
  const parts = [];
  for (const path of config.parts) {
    const stream = (await get(path)).body.getReader();
    while (true) {
      const { done, value } = await stream.read();
      if (done) break;
      received += value.byteLength;
      parts.push(value);
      progress(received / config.bytes);
    }
  }
  if (received !== config.bytes) throw Error("Incomplete scene data.");
  return { config, blob: new Blob(parts) };
}
