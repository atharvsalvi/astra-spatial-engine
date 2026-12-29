import Guide from "./Guide.jsx";
import "./guide.css";
import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { mountScene } from "./engine.js";
import { loadScene, importCapture } from "./scene.js";
import credits from "./credits.txt?raw";
import "./style.css";
import "./layout.css";

const labels = {
  "colmap-3dgs": "A · COLMAP + 3DGS",
  "vggt350-2dgs": "B · VGGT + 2DGS",
  "colmap-2dgs": "C · COLMAP + 2DGS",
  "vggt350-3dgs": "D · VGGT + 3DGS",
};
const Comparison = React.memo(function Comparison({ scene }) {
  const dialog = useRef(null);
  const [sheet, setSheet] = useState("rgb");
  const sheets = {
    rgb: "Renders",
    "relative-depth": "Relative depth",
    normals: "Surface normals",
  };
  return (
    <>
      <select
        aria-label="Desk model"
        value={scene.run.run}
        onChange={(e) => {
          location.search = "?run=" + e.target.value;
        }}
      >
        {scene.runs.map(({ run }) => (
          <option key={run} value={run}>
            {labels[run]}
          </option>
        ))}
      </select>
      <button id="compare" onClick={() => dialog.current.showModal()}>
        Compare
      </button>
      <dialog id="results" ref={dialog} aria-label="Desk comparison">
        <button
          className="close"
          aria-label="Close results"
          onClick={() => dialog.current.close()}
        >
          ×
        </button>
        <h2>Desk comparison</h2>
        <p>Eight views held out of image fitting · 4,000 steps · 1024 × 576</p>
        <table>
          <thead>
            <tr>
              <th>Model</th>
              <th>PSNR (dB)</th>
              <th>SSIM</th>
              <th>Training</th>
            </tr>
          </thead>
          <tbody>
            {scene.runs.map((row) => (
              <tr
                key={row.run}
                className={row.run === scene.run.run ? "selected" : ""}
              >
                <td>
                  <a href={"?run=" + row.run}>{labels[row.run]}</a>
                </td>
                <td>{row.psnr_mean.toFixed(2)}</td>
                <td>{row.ssim_mean.toFixed(4)}</td>
                <td>{row.training_seconds.toFixed(1)} s</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p>
          Higher scores mean a closer image match. All 60 views informed
          geometry. Training times exclude warmup and exports.
        </p>
        <nav>
          {Object.entries(sheets).map(([key, label]) => (
            <button
              key={key}
              aria-pressed={sheet === key}
              onClick={() => setSheet(key)}
            >
              {label}
            </button>
          ))}
        </nav>
        <p>
          {sheet === "rgb"
            ? "Native renders follow the reference column. The viewer approximates 2D disks with thin ellipsoids."
            : "Depth is scaled per image. Bright areas are closer. Normals come from depth. Neither verifies physical accuracy."}
        </p>
        <img
          alt={sheets[sheet] + " for eight views"}
          src={
            "data:image/png;base64," + window.__ASTRA_FILES__[sheet + ".png"]
          }
        />
      </dialog>
    </>
  );
});
function Header({ title, fps, help, scene }) {
  async function fullscreen() {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else await document.documentElement.requestFullscreen();
    } catch {
      window.alert("Fullscreen is unavailable in this browser.");
    }
  }
  return (
    <header>
      <a className="brand" href="?" aria-label="Astra home">
        <svg viewBox="0 0 36 36" aria-hidden="true">
          <path
            fill="currentColor"
            d="M18 0Q20 16 36 18Q20 20 18 36Q16 20 0 18Q16 16 18 0Z"
          />
          <circle cx="29" cy="7" r="3" />
        </svg>
        Astra
      </a>
      {scene?.runs ? <Comparison scene={scene} /> : <h1>{title}</h1>}
      <div id="fps">{fps ? fps + " FPS" : ""}</div>
      {!scene?.runs && <a className="guide-link" href="?guide">Capture guide</a>}
      {!scene?.runs && (
        <a
          className="scene-link"
          href={
            new URLSearchParams(location.search).has("import")
              ? "?demo"
              : "?import"
          }
        >
          {new URLSearchParams(location.search).has("import")
            ? "Try demo"
            : "Open files"}
        </a>
      )}
      <button onClick={help} id="help" aria-label="Show controls">
        <svg viewBox="0 0 24 24">
          <rect x="2" y="5" width="20" height="14" rx="3" />
          <path d="M6 10h1m3 0h1m3 0h1m3 0h.2M8 15h8" />
        </svg>
        <span>Controls</span>
      </button>
      <button
        onClick={fullscreen}
        id="fullscreen"
        aria-label="Toggle fullscreen"
      >
        <svg viewBox="0 0 24 24">
          <path d="M9 4H4v5m11-5h5v5M4 15v5h5m6 0h5v-5" />
        </svg>
      </button>
    </header>
  );
}
function Toolbar({ demo, views, active, jump, speed }) {
  return (
    <footer>
      <nav id="views" aria-label="Camera views">
        {views.map((v, i) => (
          <button key={i} aria-pressed={active === i} onClick={() => jump(i)}>
            {v.label}
          </button>
        ))}
      </nav>
      {demo ? (
        <div id="hint">Drag to rotate · Scroll or pinch to zoom</div>
      ) : (
        <>
          <div id="hint">Drag to look &nbsp; · &nbsp; WASD to move</div>
          <label className="speed">
            Speed
            <input
              id="speed"
              type="range"
              min="0.1"
              max="2"
              step="0.1"
              defaultValue="0.5"
              onChange={(e) => (speed.current = e.target.valueAsNumber)}
              aria-label="Movement speed"
            />
          </label>
        </>
      )}
      <button
        id="reset"
        onClick={() => jump(0)}
        title="Reset view (R)"
        aria-label="Reset view"
      >
        <svg viewBox="0 0 24 24">
          <path d="M4 10a8 8 0 1 1 1.4 7M4 4v6h6" />
        </svg>
        <span>Reset</span>
      </button>
    </footer>
  );
}
function Help({ dialog, demo, orbit }) {
  return (
    <dialog ref={dialog} id="help-dialog">
      <button
        onClick={() => dialog.current.close()}
        id="close-help"
        className="close"
        aria-label="Close controls"
      >
        ×
      </button>
      <h2>Camera controls</h2>
      {orbit ? (
        <p>
          Drag to rotate the object. Scroll or pinch to zoom. Use the saved
          views or R to reset.
        </p>
      ) : demo ? (
        <>
          <p>
            Drag to rotate the shoe. Scroll or pinch to zoom. Select Side, Sole
            or Front to jump to a saved view. Press R to reset.
          </p>
          <p>
            Reconstructed from 72 frames with COLMAP and 3D Gaussian splatting.
            Fine details may blur outside the recorded angles.
          </p>
          <p>
            Footage by{" "}
            <a
              href="https://www.pexels.com/video/shoe-spinning-around-4380323/"
              target="_blank"
              rel="noreferrer"
            >
              Danny Orloff on Pexels
            </a>
            . Independent demo, unaffiliated with the brand.
          </p>
        </>
      ) : (
        <>
          <dl>
            <dt>Drag / touch</dt>
            <dd>Look around</dd>
            <dt>W A S D / arrows</dt>
            <dd>Move through the room</dd>
            <dt>Q / E</dt>
            <dd>Move down / up</dd>
            <dt>Shift</dt>
            <dd>Move faster</dd>
            <dt>Escape</dt>
            <dd>Cancel held movement keys and mouse dragging</dd>
            <dt>R</dt>
            <dd>Return to the starting view</dd>
          </dl>
          <p>
            This prototype uses free-flight navigation. Walls and furniture do
            not stop the camera. Use the saved views if you leave the captured
            space.
          </p>
        </>
      )}
      <p className="credits">
        Rendering: GaussianSplats3D + Three.js · Training: gsplat
        <br />
      </p>
      <details>
        <summary>Open-source credits and licenses</summary>
        <pre style={{ whiteSpace: "pre-wrap" }}>{credits}</pre>
      </details>
    </dialog>
  );
}
function ScenePanel({ status, error, progress, open }) {
  const files = useRef(null);
  const empty = status === "empty";
  return (
    <div id="loading" role="status" aria-live="polite">
      <svg className="cube" viewBox="0 0 64 64" aria-hidden="true">
        <path fill="#d9e5ff" d="M32 4 58 18 32 32 6 18Z" />
        <path fill="#96b6ff" d="M6 18 32 32V60L6 46Z" />
        <path fill="#3465ed" d="M58 18 32 32V60L58 46Z" />
      </svg>
      <h2 id="load-title">
        {empty
          ? "Open a 3D scene"
          : error
            ? "Unable to open scene"
            : status === "building"
              ? "Building your view"
              : "Loading scene"}
      </h2>
      <p id="load-text">
        {error ||
          (empty
            ? "Choose the .splat file and cameras.json together from the same capture."
            : status === "building"
              ? "Preparing the 3D view..."
              : Math.round(progress * 100) + "%")}
      </p>
      {empty ? (
        <div id="importer">
          <input
            ref={files}
            id="files"
            type="file"
            accept=".splat,.json"
            multiple
            hidden
            onChange={(e) => {
              const list = Array.from(e.target.files);
              e.target.value = "";
              if (list.length) open(list);
            }}
          />
          <button id="choose" onClick={() => files.current.click()}>
            Choose model and cameras
          </button>
          <p>Files stay on this device.</p>
          <a className="guide-link" href="?guide">Start from a video</a>
        </div>
      ) : error ? (
        <button id="retry" onClick={() => location.reload()}>
          Try again
        </button>
      ) : (
        <progress
          id="progress"
          max={1}
          value={status === "building" ? undefined : progress}
        />
      )}
    </div>
  );
}

function App() {
  const viewport = useRef(null),
    dialog = useRef(null),
    controls = useRef(null),
    engine = useRef(null),
    speed = useRef(0.5);
  const [scene, setScene] = useState(null);
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState("");
  const [progress, setProgress] = useState(0);
  const [active, setActive] = useState(0);
  const [fps, setFps] = useState(0);
  const title = scene?.config.title || "Scene viewer";
  const ready = status === "ready";
  function fail(e) {
    setError(e.message || "Check the scene files and try again.");
    setStatus("error");
  }
  function show(value) {
    setScene(value);
    setStatus(value ? "building" : "empty");
  }
  async function open(files) {
    setError("");
    setStatus("building");
    try {
      show(await importCapture(files));
    } catch (e) {
      setError(
        e instanceof TypeError || e instanceof SyntaxError
          ? "Check the cameras.json file and try again."
          : e.message,
      );
      setStatus("empty");
    }
  }
  useEffect(() => {
    const controller = new AbortController();
    loadScene(controller.signal, setProgress)
      .then((value) => {
        if (!controller.signal.aborted) show(value);
      })
      .catch((e) => {
        if (!controller.signal.aborted) fail(e);
      });
    return () => controller.abort();
  }, []);
  useEffect(() => {
    document.title = title + " | Astra";
  }, [title]);
  useEffect(() => {
    if (!scene) return;
    try {
      const instance = mountScene({
        ...scene,
        viewport: viewport.current,
        buttons: controls.current.querySelectorAll("button"),
        dialog: dialog.current,
        speed,
        onReady: () => {
          setStatus("ready");
          viewport.current.focus({ preventScroll: true });
        },
        onView: setActive,
        onFps: setFps,
        onError: fail,
      });
      engine.current = instance;
      return () => {
        instance.dispose();
        engine.current = null;
      };
    } catch (e) {
      fail(e);
    }
  }, [scene]);
  return (
    <>
      <div
        id="viewport"
        ref={viewport}
        tabIndex={0}
        aria-label={
          scene?.config.demo || scene?.config.orbit
            ? "Interactive object. Drag to rotate and scroll to zoom."
            : "Interactive 3D room"
        }
        data-scene-ready={ready}
      />
      <Header
        scene={scene}
        title={title}
        fps={fps}
        help={() => {
          engine.current?.clear();
          dialog.current.showModal();
        }}
      />
      {!ready && (
        <ScenePanel
          status={status}
          error={error}
          progress={progress}
          open={open}
        />
      )}
      <Toolbar
        demo={scene?.config.demo || scene?.config.orbit}
        views={scene?.config.views || []}
        active={active}
        jump={(i) => engine.current?.selectView(i)}
        speed={speed}
      />
      <div
        ref={controls}
        hidden={scene?.config.demo || scene?.config.orbit}
        className={
          scene?.config.demo || scene?.config.orbit ? "" : "touch-controls"
        }
        aria-label="Movement controls"
      >
        <button data-move="KeyW" aria-label="Move forward">
          ↑
        </button>
        <div>
          <button data-move="KeyA" aria-label="Move left">
            ←
          </button>
          <button data-move="KeyS" aria-label="Move backward">
            ↓
          </button>
          <button data-move="KeyD" aria-label="Move right">
            →
          </button>
        </div>
        <div>
          <button data-move="KeyQ" aria-label="Move down">
            −
          </button>
          <button data-move="KeyE" aria-label="Move up">
            +
          </button>
        </div>
      </div>

      <Help
        orbit={scene?.config.orbit}
        dialog={dialog}
        demo={scene?.config.demo}
      />
    </>
  );
}
createRoot(document.getElementById("root")).render(
  new URLSearchParams(location.search).has("guide") ? (
    <Guide />
  ) : (
    <App />
  ),
);
