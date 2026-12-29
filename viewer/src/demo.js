// A procedural .splat capture. Each record holds position, scale, RGBA and a unit quaternion.
export function makeDemo() {
  let seed = 17;
  const rand = () =>
    (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296;
  const { cos, sin, PI, abs, exp, max, min } = Math;
  const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * min(1, max(0, t)));
  const bytes = new Uint8ClampedArray(32 * 200000);
  const f = new Float32Array(bytes.buffer);
  let n = 0;
  function dot(x, y, z, w, h, d, color, light = 1, alpha = 255) {
    const i = n++ * 8;
    f[i] = x;
    f[i + 1] = y;
    f[i + 2] = z;
    f[i + 3] = w;
    f[i + 4] = h;
    f[i + 5] = d;
    const b = i * 4 + 24;
    bytes[b] = color[0] * light;
    bytes[b + 1] = color[1] * light;
    bytes[b + 2] = color[2] * light;
    bytes[b + 3] = alpha;
    bytes[b + 4] = 255;
    bytes[b + 5] = bytes[b + 6] = bytes[b + 7] = 128;
  }
  const ink = [33, 24, 51],
    red = [201, 47, 30],
    gold = [255, 185, 70],
    sun = [255, 251, 191];
  // A continuous horizon with a snow-capped peak and layers of foothills.
  for (let i = 0; i < 700; i++) {
    const a = 2 * PI * (i / 700 - 0.5),
      x = sin(a),
      z = -cos(a);
    for (let y = -2; y < 38; y += 1.2) {
      const sky = mix([255, 176, 119], [91, 80, 164], y / 22);
      dot(
        x * 39,
        y,
        z * 39,
        0.36,
        1,
        0.36,
        mix(
          sky,
          [255, 229, 138],
          0.8 * exp(-((a - 0.39) ** 2) * 12 - (y * y) / 100),
        ),
      );
    }
    for (let layer = 0; layer < 3; layer++) {
      const r = [30, 21, 14][layer];
      const peak = layer === 0 ? max(0, 8.6 - abs(a + 0.26) * 17) : 0;
      const top =
        max(
          peak,
          1.3 +
            0.8 * cos(a * 12 + layer * 5) +
            0.6 * sin(27 * a + layer) +
            0.3 * sin(a * 61) +
            rand() * 0.32,
        ) *
        (1 - layer * 0.18);
      for (let y = top; y > -0.6; y -= 0.38) {
        const color =
          y > 6.5 + 0.45 * sin(80 * a) + rand() * 0.65
            ? [255, 207, 191]
            : [
                [156, 108, 151],
                [106, 79, 130],
                [54, 49, 86],
              ][layer];
        dot(
          x * r,
          y,
          z * r,
          0.006 * r,
          0.27,
          0.006 * r,
          color,
          0.94 + 0.08 * rand() + 0.05 * sin(35 * a),
        );
      }
    }
  }
  for (let i = 0; i < 1850; i++) {
    const a = rand() * 2 * PI,
      r = 2.65 * Math.sqrt(rand());
    dot(14 + r * cos(a), 6.2 + r * sin(a), -34, 0.12, 0.12, 0.12, sun);
  }
  // Water, sunset glints and the dark reflection under each pillar.
  for (let i = 0; i < 42000; i++) {
    const a = rand() * 2 * PI,
      r = 17 * Math.sqrt(rand()),
      x = r * sin(a),
      z = r * cos(a);
    const glare = exp(-((x - 0.35 * (7 - z)) ** 2) / (1 + abs(z) * 0.35));
    const c = mix(
      [55, 62, 117],
      [246, 147, 152],
      0.28 - z * 0.045 + 0.12 * sin(11 * z),
    );
    const shadow = abs(abs(x) - 1.66) < 0.23 + rand() * 0.18 && z > -2 && z < 3;
    dot(
      x,
      -0.025 + rand() * 0.03,
      z,
      0.27,
      0.026,
      0.086,
      shadow ? [88, 42, 76] : mix(c, sun, glare * rand() * 1.5),
      0.8 + 0.33 * rand(),
    );
  }
  function post(x, z, y0, y1, r, color) {
    for (let j = 0; j < 22; j++) {
      const a = (j * PI) / 11;
      for (let y = y0; y < y1; y += 0.065)
        dot(
          x + r * sin(a),
          y,
          z + r * cos(a),
          r * 0.22,
          0.05,
          r * 0.22,
          color,
          0.64 + 0.31 * sin(a) + rand() * 0.06,
        );
    }
  }
  function beam(y, length, h, d, color, bend = 0) {
    for (let x = -length; x <= length; x += 0.036)
      for (let t = -h; t <= h; t += 0.033)
        dot(
          x,
          y + t + bend * (x / length) ** 4,
          -2,
          0.025,
          0.024,
          d,
          color,
          0.78 + (0.12 * t) / h + rand() * 0.09,
        );
  }
  for (const side of [-1, 1]) {
    post(side * 1.66, -2, 0, 4.4, 0.157, red);
    post(side * 1.66, -2, 0, 0.65, 0.176, ink);
    post(side * 1.66, -2, 0.65, 0.72, 0.18, gold);
    post(side * 1.66, -2, 4.1, 4.29, 0.23, ink);
  }
  beam(3.51, 2.24, 0.092, 0.092, red);
  beam(4.3, 2.56, 0.109, 0.15, red, 0.23);
  beam(4.48, 2.73, 0.078, 0.19, ink, 0.28);
  beam(3.91, 0.15, 0.27, 0.07, ink);
  for (let y = 3.76; y < 4.1; y += 0.05)
    dot(0, y, -1.85, 0.036, 0.022, 0.022, gold);
  // Timber jetty and pairs of warm lanterns.
  for (let j = 0; j < 30; j++) {
    const z = 1.4 + j * 0.31;
    for (let x = -1.24; x <= 1.24; x += 0.049)
      for (let k = 0; k < 6; k++)
        dot(
          x,
          0.16,
          z + k * 0.045,
          0.037,
          0.038,
          0.029,
          [133, 78, 65],
          0.56 + rand() * 0.2 + 0.1 * sin(4 * j) + 0.28 * abs(x),
        );
    if (j % 6 === 0)
      for (const side of [-1, 1]) {
        const x = side * 1.16;
        post(x, z, 0, 0.78, 0.113, ink);
        post(x, z, 0.78, 1.09, 0.104, [255, 187, 77]);
        post(x, z, 1.1, 1.17, 0.166, ink);
        dot(x, 0.94, z, 0.23, 0.23, 0.23, gold, 1, 85);
        dot(x, 0.94, z + 0.1, 0.066, 0.13, 0.04, sun);
      }
  }
  // Overhanging cherry trees, with clusters of individual blossoms.
  for (const side of [-1, 1]) {
    const branch = (x, y, z, dx, dy, dz, r, level) => {
      for (let t = 0; t < 1; t += 0.035) {
        const w = r * (1 - 0.38 * t);
        dot(
          x + dx * t,
          y + dy * t,
          z + dz * t,
          w,
          w * 1.35,
          w,
          ink,
          0.75 + rand() * 0.45,
        );
      }
      x += dx;
      y += dy;
      z += dz;
      if (level) {
        for (let j = 0; j < 3; j++)
          branch(
            x,
            y,
            z,
            (j - 1) * 0.95 + dx * 0.45,
            dy * 0.42 + rand() * 0.57,
            (rand() - 0.5) * 2,
            r * 0.56,
            level - 1,
          );
      } else {
        for (let j = 0; j < 290; j++) {
          const u = rand() - 0.5,
            v = rand() - 0.5,
            w = rand() - 0.5;
          if (u * u + v * v + w * w > 0.25) continue;
          dot(
            x + u * 1.6,
            y + v * 0.94,
            z + w * 1.45,
            0.054,
            0.043,
            0.05,
            mix([155, 47, 98], [255, 176, 190], rand() * 0.65 + v + 0.22),
          );
        }
      }
    };
    for (let j = 0; j < 3; j++)
      branch(
        side * (4.4 + j * 0.35),
        0,
        2.65 - j * 3,
        -side * 0.42,
        2.3 + j * 0.2,
        0.1,
        0.24,
        3,
      );
  }
  const config = {
    demo: true,
    title: "Sakura Lake · Demo",
    up: [0, 1, 0],
    movementScale: 3,
    fov: 53,
    views: [
      { label: "Pier", position: [0, 2.05, 7], target: [0, 1.95, -2] },
      { label: "Gate", position: [-2.7, 1.32, 3.3], target: [0, 2.32, -2] },
      { label: "Lake", position: [3.2, 2.2, 4], target: [-0.4, 1.95, -2] },
    ],
  };
  return { config, blob: new Blob([bytes.subarray(0, n * 32)]) };
}
