"""Bundle the viewer and optional local scene into a single offline HTML viewer."""
import base64
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
import argparse
parser = argparse.ArgumentParser()
parser.add_argument('--scene',type=Path,help='Packaged scene directory')
parser.add_argument('--output',type=Path,default=root/'outputs'/'Astra.html')
args=parser.parse_args()
docs = root / "viewer" / "dist"
scene_dir = args.scene or docs
assets = {"sneaker.splat": base64.b64encode((docs / "sneaker.splat").read_bytes()).decode("ascii")}
manifest = (scene_dir / "scene.json").read_bytes() if args.scene else b'{}'
assets["scene.json"] = base64.b64encode(manifest).decode("ascii")
for part in json.loads(manifest).get("parts", []):
    path = (scene_dir / part).resolve()
    if not path.is_relative_to(scene_dir.resolve()):
        raise ValueError("Scene files must be inside the scene folder.")
    assets[part] = base64.b64encode(path.read_bytes()).decode("ascii")

comparison = root / "outputs" / "astra-four-way"
if not args.scene and not json.loads(manifest) and (comparison / "comparison.json").is_file():
    for run in ("colmap-3dgs", "vggt350-2dgs", "colmap-2dgs", "vggt350-3dgs"):
        for filename in ("desk.splat", "cameras.json"):
            key = f"{run}/{filename}"
            assets[key] = base64.b64encode((comparison / key).read_bytes()).decode("ascii")
    for filename in ("comparison.json", "rgb.png", "relative-depth.png", "normals.png"):
        assets[filename] = base64.b64encode((comparison / filename).read_bytes()).decode("ascii")

html = (docs / "index.html").read_text(encoding="utf8")
script = '<script type="module" crossorigin src="./astra.js"></script>'
style = '<link rel="stylesheet" crossorigin href="./astra.css">'
if script not in html or style not in html:
    raise ValueError("Build the React viewer first.")
payload = json.dumps(assets).replace("<", r"\u003c")
js = base64.b64encode((docs / "astra.js").read_bytes()).decode("ascii")
css = (docs / "astra.css").read_text(encoding="utf8")
html = html.replace(style, f"<style>{css}</style>")
html = html.replace(script, f'<script>window.__ASTRA_FILES__={payload}</script>'
                            f'<script type="module" src="data:text/javascript;base64,{js}"></script>')
out = args.output
out.parent.mkdir(exist_ok=True)
out.write_text(html, encoding="utf8")
print(out)
