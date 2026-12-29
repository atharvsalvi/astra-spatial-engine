// Camera directions are derived from the registered turntable views.
// Recenter the shoe and correct for the tilt of the sneaker in the video.
export const sneaker = {
  title: "Sneaker · 3D scan",
  demo: true,
  bytes: 72478 * 32,
  up: [-0.274115, -0.387625, 0.879789],
  fov: 21,
  views: [
    ["Side", [0.73149, 0.54716, 0.40688], 4],
    ["Sole", [0.42216, 0.01967, -0.90631], 6.55],
    ["Front", [-0.58537, 0.60637, 0.5382], 5.45],
  ].map(([label, direction, distance]) => {
    const target = [-0.49577, -1.34772, 0.47316];
    return {
      label,
      target,
      position: direction.map((x, i) => target[i] + distance * x),
    };
  }),
};
