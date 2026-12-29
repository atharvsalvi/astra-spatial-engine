import React, { useEffect } from "react";

const source = "https://github.com/atharvsalvi/astra-spatial-engine/blob/main/viewer/demo-assets/Astra.ipynb";
const download = location.protocol === "file:"
  ? "https://astra-spatial-engine.vercel.app/Astra.ipynb"
  : "./Astra.ipynb";

export function Brand() {
  return (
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
  );
}

export default function Guide() {
  useEffect(() => { document.title = "Capture guide | Astra"; }, []);
  return (
    <div className="guide">
      <header>
        <Brand />
        <a className="guide-link" href="?demo">View demo</a>
        <a className="scene-link" href="?import">Open files</a>
      </header>
      <main>
        <aside>
          <span>Capture guide</span>
          <h1>From video to 3D</h1>
          <p>Run Astra on your own Kaggle GPU, then explore your scan in this browser.</p>
          <a className="scene-link" download="Astra.ipynb" href={download}>
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5"/></svg>
            Download Astra.ipynb
          </a>
          <a className="guide-link" href={source} target="_blank" rel="noreferrer">View notebook on GitHub ↗</a>
        </aside>
        <article>
          <section>
            <h2>Record a steady MP4</h2>
            <p>Aim for 10–30 seconds with at least 72 frames. Use soft light and fixed zoom. Avoid cuts, reflections and people moving through the shot.</p>
            <p><b>Room or desk</b> · Walk slowly in an arc around the subject. Keep nearby details in view as you move. Turning in place gives too little depth information.</p>
            <p><b>Rotating object</b> · Keep the camera still while the object turns against a plain background. Leave space around its edges. Try the <a href="https://www.pexels.com/video/shoe-spinning-around-4380323/" target="_blank" rel="noreferrer">sneaker demo clip</a> for practice.</p>
          </section>
          <section>
            <h2>Set up Kaggle</h2>
            <ol>
              <li>Download <a href={download} download="Astra.ipynb">Astra.ipynb</a>. Sign in to <a href="https://www.kaggle.com/code" target="_blank" rel="noreferrer">Kaggle Code ↗</a> and choose <b>New Notebook</b>.</li>
              <li>Use <b>File → Import Notebook</b> and select the downloaded file. Keep the notebook private.</li>
              <li>Under <b>Input</b>, choose <b>Add Input</b> and upload the MP4 as a private dataset. Attach that dataset only. Kaggle receives the original video, including audio.</li>
              <li>In notebook settings, enable <b>Internet</b> and choose <b>GPU T4</b> or <b>T4 ×2</b> as the accelerator. This uses your account’s GPU quota.</li>
            </ol>
          </section>
          <section>
            <h2>Run five cells in order</h2>
            <p>Click inside each code cell and press <kbd>Shift + Enter</kbd>. Wait for it to finish and check its output before continuing.</p>
            <dl>
              <dt>1 · Check the video</dt><dd>Look for the T4 name and six preview frames. If the notebook finds zero or multiple MP4s, check your attached inputs.</dd>
              <dt>2 · Choose a capture type</dt><dd>Keep <code>MODE = "scene"</code> for a moving camera. For a rotating object, set <code>MODE = "object"</code>. Check the 12 previews. If parts disappear, lower <code>THRESHOLD</code> to 0.35. If the background remains, try 0.65. Rerun this cell to check.</dd>
              <dt>3 · Check the camera path</dt><dd>COLMAP matches details across frames. Look for <code>GEOMETRY READY</code> and a smooth arc or loop. If fewer than 65 of 72 frames register, try a sharper clip with more overlap in a fresh session.</dd>
              <dt>4 · Train the 3D model</dt><dd>The first run can pause for several minutes while GPU code compiles. Let all 4,000 steps finish. Look for <code>TRAINING_COMPLETE</code>.</dd>
              <dt>5 · Download the result</dt><dd>Compare the input and rendered images. Click <code>astra.zip</code> or download it from <code>/kaggle/working</code> in the files panel. Save it before stopping the GPU session.</dd>
            </dl>
          </section>
          <section>
            <h2>Open your scan in Astra</h2>
            <p>Extract the ZIP. Click below and select <code>scan.splat</code> and <code>cameras.json</code> together from the same folder. Hold Ctrl on Windows or Command on Mac to select both. Astra reads them locally.</p>
            <p>Drag to look around. Use WASD to move through scenes, or scroll to zoom around objects. Press R to reset.</p>
            <a className="scene-link" href="?import">Open your scan →</a>
          </section>
        </article>
      </main>
    </div>
  );
}
