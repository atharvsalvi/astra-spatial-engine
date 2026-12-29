# Astra Spatial Engine

[Explore the sneaker in 3D](https://astra-spatial-engine.vercel.app/) · [Open your own capture](https://astra-spatial-engine.vercel.app/?import)

The interactive sneaker comes from [Shoe Spinning Around by Danny Orloff](https://www.pexels.com/video/shoe-spinning-around-4380323/) on Pexels. Drag to orbit, scroll or pinch to zoom, or select Side, Sole and Front. This independent project has no affiliation with the footwear brand.

## Turn your own video into 3D

[Follow the step-by-step guide in Astra](https://astra-spatial-engine.vercel.app/?guide) · [Download Astra.ipynb](https://astra-spatial-engine.vercel.app/Astra.ipynb) · [View the notebook on GitHub](viewer/demo-assets/Astra.ipynb)

1. Record one continuous MP4 with at least 72 frames. Walk slowly in an arc around a still subject or film one rigid object rotating against a plain background. Keep the zoom fixed.
2. Sign in to [Kaggle](https://www.kaggle.com/code). Create a private notebook, import `Astra.ipynb` from the File menu and attach your MP4 as a private dataset through **Add Input**. Enable Internet and select a **T4** GPU. This uses your Kaggle quota. The original video goes to Kaggle, including any audio.
3. Run the five code cells individually. Check the preview, then choose `"scene"` for a moving camera or `"object"` for a rotating subject in cell 2. Check the frame sheet and camera path before training. Wait for `GEOMETRY READY` in cell 3 and `TRAINING_COMPLETE` in cell 4.
4. Download `astra.zip` from cell 5 before ending the session. Extract it and [open the viewer](https://astra-spatial-engine.vercel.app/?import). Select `scan.splat` and `cameras.json` together from that run. These two files are read locally.
5. Stop the GPU session. Keep the notebook and its outputs private if they contain personal images.

The standalone notebook includes the reconstruction scripts. Regenerate it with `python reconstruction/sneaker/build.py --public`. Vite serves the same tracked file from `viewer/demo-assets`.

## Reconstruct a rotating sneaker

Import [Astra-Sneaker.ipynb](reconstruction/sneaker/Astra-Sneaker.ipynb) into a private Kaggle notebook with Internet enabled and a T4 GPU. Attach the original portrait MP4 as the only video. Run the five cells in sequence. Check the isolated foreground in cell 2 and the camera trajectory in cell 3 before training. Extract the ZIP from cell 5 and open the matching splat file (`sneaker.splat`) and `cameras.json` together in **Open files**.

The published scan uses 72 registered images, 7,895 stable COLMAP points and 4,000 training steps. The compact model contains 72,478 Gaussians. Native renders averaged 30.72 dB PSNR and 0.9423 SSIM over nine views withheld from image fitting. Geometry used all views and scores include the black background. The compact viewer uses base colors, so appearance can differ from the native renders. The first masked frame misses part of the heel, and angles outside the captured path can show artifacts.

## Results on one indoor capture

| Geometry | Renderer | PSNR (dB) ↑ | SSIM ↑ | Training time | Splats |
| --- | --- | ---: | ---: | ---: | ---: |
| COLMAP | 3DGS | **34.73** | **0.9528** | 97.7 s | 130,164 |
| VGGT | 2DGS | 24.18 | 0.7985 | 175.3 s | 142,828 |
| COLMAP | 2DGS | 34.27 | 0.9483 | 166.8 s | 141,115 |
| VGGT | 3DGS | 24.90 | 0.8123 | 106.3 s | 142,636 |

Each run used an NVIDIA T4, 4,000 optimization steps and 1024 × 576 images. Training times exclude warmup, geometry estimation, evaluation and export. All 60 frames informed geometry. Each run fit 52 frames and evaluated every eighth frame with the native renderer. The [summary CSV](benchmarks/summary.csv) includes peak training memory and warmup times.

COLMAP led by 9.84 dB with 3DGS and 10.09 dB with 2DGS. The comparison changes estimated poses, intrinsics and starting points together. All runs share COLMAP lens correction. VGGT estimated geometry at 350 × 196. This single scene cannot establish which method produces more accurate physical measurements.

## Reconstruct your own scene

1. Record a short landscape 16:9 clip. Move slowly around a stationary subject, keeping adjacent views overlapping. Use a fixed zoom.
2. With Python 3.10 or later, run `python -m pip install opencv-python`, then `python tools/frames.py capture.mp4`. This samples 60 frames into `desk-frames.zip`. Choose a new output path with `--output` if the file already exists.
3. Import [Astra-Four-Way.ipynb](reconstruction/Astra-Four-Way.ipynb) into a fresh private Kaggle notebook. Attach the frame archive as a private dataset, enable Internet and select a T4 accelerator. The notebook uses GPU 0 and downloads VGGT weights.
4. Run code cells 1–8 in order. If registration fails, try a shorter clip with more texture and overlap. Download `astra-four-way.zip` before trying the optional 518 × 294 VGGT run, which may exceed T4 memory.

The notebook embeds the Python sources. Run `python reconstruction/build.py` after editing them to refresh the notebook. Model checkpoints stay in the Kaggle working directory.

## Explore the models

Use Node.js 22.16+ and npm. From the repository root run

```sh
cd viewer
npm ci
npm test
npm run build
cd ..
python tools/offline.py
```

Open `outputs/Astra.html` and choose **Open files**. Select the matching `desk.splat` and `cameras.json` from one run. For the four-model selector and comparison sheets, extract the four-way ZIP so that `outputs/astra-four-way/comparison.json` exists, then run the offline command again. On Windows, **Start Astra.cmd** rebuilds and opens the offline HTML after the initial npm build.

Drag to look around. Use WASD to move, Q/E to change height and R to reset. The viewer approximates 2D disks with thin ellipsoids. Use the native renders under **Compare** to judge image quality. For frontend development, run `npm run dev` in `viewer/` and use the file picker.

The generated HTML can contain a complete private capture. Keep it and all training artifacts out of version control. Only the compact sneaker demo is bundled. Personal recordings and training checkpoints stay local.

## Deploy on Vercel

Set the Vercel Root Directory to `viewer` and select the Vite preset. The included `viewer/vercel.json` runs `npm ci` and `npm run build` in that directory and publishes `dist`. The public viewer opens the reconstructed sneaker. Private reconstructions stay local.

## Credits

Astra builds on [NamaSpace Spatial Engine](https://github.com/piyush-2911/namaspace-spatial-engine). This project adds the four-way reconstruction experiment, held-out evaluation, surface diagnostics and React comparison interface.

- Geometry estimation uses [COLMAP](https://github.com/colmap/colmap) and [VGGT](https://github.com/facebookresearch/vggt).
- Training uses [gsplat](https://github.com/nerfstudio-project/gsplat) and the [2D Gaussian Splatting](https://arxiv.org/abs/2403.17888) approach.
- Rendering uses [GaussianSplats3D](https://github.com/mkkellogg/GaussianSplats3D) and [Three.js](https://threejs.org/). See [dependency notices](viewer/src/credits.txt).

Upstream code and model weights remain subject to their respective terms.
