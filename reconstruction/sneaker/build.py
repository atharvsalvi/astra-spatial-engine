"""Generate the standalone sneaker notebook, sharing the tested Astra trainer."""
import ast, json, sys
from pathlib import Path
here=Path(__file__).resolve().parent
cells=[]
def cell(text,md=False):
    item={'cell_type':'markdown' if md else 'code','metadata':{},'source':text.splitlines(True),'id':f'sneaker-{len(cells)}'}
    if not md:
        compile(text,'cell','exec')
        item.update(outputs=[],execution_count=None)
    cells.append(item)
def read(name): return (here/name).read_text(encoding='utf8')
def script(name,text):
    compile(text,name,'exec')
    return f'Path({name!r}).write_text({text!r},encoding="utf8")\n'

worker=next(ast.literal_eval(node.value) for node in ast.walk(ast.parse(read('../registration.py')))
    if isinstance(node,ast.Assign) and getattr(node.targets[0],'id','')=='worker')
worker=worker.replace("reader.camera_model='SIMPLE_RADIAL'","reader.camera_model='SIMPLE_PINHOLE'\nreader.mask_path=str(r/'masks')")
worker=worker.replace("glob('*.jpg')","glob('*.png')")
worker=worker[:worker.index('seq=')]+"""kwargs={'matching_options':match} if 'matching_options' in pc.match_exhaustive.__doc__ else {'sift_options':match}
t=time.time()
pc.match_exhaustive(db, device=pc.Device.cuda, **kwargs)
"""+worker[worker.index("stats['matching_seconds']"):]
worker=worker.replace("assert stats['largest_model_registration_fraction']>=0.9, 'Less than 90% registered: inspect before training'","")
fit=read('../fit.py').replace('desk.','sneaker.').replace('frames=torch.from_numpy',"""silhouettes=torch.from_numpy(ref['masks'])
frames=torch.from_numpy""").replace('    if disks and step>=500:',"""    target=silhouettes[i].to('cuda',dtype=torch.float32)[None,:,:,None]/255
    loss=loss+.1*(alpha-target).abs().mean()
    if disks and step>=500:""").replace('Both geometry stages use all images. Shared lens correction.', 'All registered images inform geometry. Scores include black background.')
assert 'loss=loss+.1*' in fit and 'reader.mask_path' in worker
public = '--public' in sys.argv
if public:
    fit=fit.replace('sneaker.', 'scan.').replace('Compare native 3DGS and 2DGS renders on the same desk frames.', 'Train on your registered video frames.').replace('Scores include black background.', 'Object mode scores include the black background.')
    cell("""# Astra | Video to 3D
[Capture guide](https://astra-spatial-engine.vercel.app/?guide) Â· [Viewer](https://astra-spatial-engine.vercel.app/?import)

Use a fresh private Kaggle notebook. Attach exactly one MP4 as a private input. Choose a T4 GPU and enable Internet. Run each of the five code cells separately with Shift+Enter. Stop if a check fails.

Record at least 72 frames in one continuous take with fixed zoom. Walk in an arc around a stationary scene or rotate one rigid object against a plain backdrop. In cell 2 choose the mode that matches the clip. The notebook downloads dependencies and uses COLMAP and gsplat on your Kaggle account. Object mode also downloads IS-Net for background removal. Keep personal videos and outputs private.""", True)
else:
    cell("""# Astra | Sneaker reconstruction
Use [Shoe Spinning Around by Danny Orloff](https://www.pexels.com/video/shoe-spinning-around-4380323/). Attach just the original portrait MP4 as a private Kaggle input. Select a T4 and enable Internet. Run one code cell at a time in a fresh session.

This uses [IS-Net](https://github.com/danielgatis/rembg) for foreground masks, COLMAP for relative poses and gsplat for 3D Gaussian splatting. A rotating rigid shoe can act like an orbiting camera when stationary background features are excluded. A full turn and unseen surfaces are not guaranteed.""",True)
cell("""# 1. Verify input and preview the unmodified clip
import os, sys, subprocess, json
from pathlib import Path
from IPython.display import display, FileLink
from PIL import Image
os.chdir('/kaggle/working')
os.environ.update(CUDA_VISIBLE_DEVICES='0',TORCH_CUDA_ARCH_LIST='7.5',MAX_JOBS='2',TORCH_EXTENSIONS_DIR='/kaggle/working/torch_extensions')
def run(*args):
    subprocess.run([sys.executable,'-u',*args],check=True)
run('-c',"import torch; assert torch.cuda.is_available() and 'T4' in torch.cuda.get_device_name(0),'Select a T4 accelerator'; print(torch.cuda.get_device_name(0))")
videos=[p for p in Path('/kaggle/input').rglob('*') if p.suffix.lower()=='.mp4']
assert len(videos)==1, f'Attach exactly one MP4. Found {videos}'
video=videos[0]
print(video.name)
"""+script('capture.py',read('capture.py'))+"""
exec(compile(Path('capture.py').read_text(),'capture.py','exec'))
strip=Image.new('RGB',(900,266))
for j,rgb in enumerate(sample(video,6,0,None)):
    tile=Image.fromarray(rgb)
    tile.thumbnail((150,266))
    strip.paste(tile,(150*j,0))
display(strip)""")
if public:
    cell("""## Choose a capture type
Leave MODE as "scene" for a moving camera. Change it to "object" for a rotating object with a stationary camera. To skip cuts, set START and STOP in seconds. The selected interval needs 72 frames.""", True)
    cell("""# 2. Sample your video and inspect the frame sheet
MODE = "scene"
START = 0
STOP = None
THRESHOLD = 0.5
assert MODE in ("scene", "object")
assert not Path('full_reconstruction/database.db').exists(), 'Start a fresh session to change inputs after registration.'
if MODE == "object":
    run('-m','pip','install','-q','onnxruntime')
    infer = None
else:
    infer = lambda rgb: np.ones(rgb.shape[:2],dtype="float32")
display(extract(video,72,START,STOP,THRESHOLD,infer=infer))
Path('mode.txt').write_text(MODE)
""")
    cell("""**Check all 12 previews.** Scene mode keeps the full image. In object mode check the edges. For missing parts try THRESHOLD = 0.35. For leftover background try 0.65. Repeat cell 2 before continuing if needed.""", True)
else:
    cell("""# 2. Extract 72 frames and preview the isolated shoe
START=0
STOP=None  # Set to a time in seconds to exclude cuts or a repeated turn
THRESHOLD=0.5
assert not Path('full_reconstruction/database.db').exists(), 'Use a fresh session to change masks after reconstruction.'
run('-m','pip','install','-q','onnxruntime')
display(extract(video,72,START,STOP,THRESHOLD))""")
    cell("""**Check the 12 cutouts.** Look for intact laces, heel and sole, with the background and any turntable removed. If a cutout is missing parts, try 0.35 in cell 2. For excess background try 0.65. Stop if the shoe changes shape or there are cuts. Adjust START and STOP to use one uninterrupted rotation.""",True)
cell("""# 3. Recover the camera path from matching features
geometry_ready=False
assert not Path('full_reconstruction/database.db').exists(), 'Use a fresh session before repeating registration.'
run('-m','pip','install','-q','pycolmap-cuda12==4.2.1')
"""+script('sfm.py',worker)+script('geometry.py',read('geometry.py'))+"""
with open('registration.log','w') as log:
    result=subprocess.run([sys.executable,'-u','sfm.py'],stdout=log,stderr=subprocess.STDOUT)
print(Path('registration.log').read_text()[-1600:])
if result.returncode: display(FileLink('registration.log'))
result.check_returncode()
try:
    run('geometry.py')
finally:
    if Path('trajectory.png').exists(): display(Image.open('trajectory.png'))
geometry_ready=True""")
cell("""**Inspect the camera path before training.** The red dot marks the start. Expect an ordered arc or loop. Stop if you see a collapsed cluster, jumps or tangled lines. The next cell requires at least 65 registered views and 100 stable 3D points.""",True)
cell("""# 4. Fit the model with COLMAP + 3DGS
assert geometry_ready
run('-m','pip','install','-q','gsplat==1.5.3','pytorch-msssim==1.0.0','ninja')
"""+script('fit.py',fit)+"""run('fit.py','colmap','3dgs')""")
if public:
    package=read('package.py')
    package=package[:package.index("    archive.writestr('source.txt'")]
    package=package.replace('astra-sneaker.zip','astra.zip').replace('sneaker.splat','scan.splat').replace('Masked input','Input')
    cell("""# 5. Save the scan and compare the renders
camera_file=Path('colmap-3dgs/cameras.json')
cameras=json.loads(camera_file.read_text())
cameras['capture_mode']=Path('mode.txt').read_text()
camera_file.write_text(json.dumps(cameras))
"""+script('package.py',package)+"""run('package.py')
display(FileLink('astra.zip'))
display(Image.open('validation.jpg'))""")
    cell("""Download **astra.zip** before ending the session. If the link fails, find it in /kaggle/working. Extract the ZIP. In [Astra](https://astra-spatial-engine.vercel.app/?import) select **scan.splat** and **cameras.json** together. Keep both files from the same run. Stop your GPU session after saving the files.""",True)
    target=here.parents[1]/'viewer'/'demo-assets'/'Astra.ipynb'
else:
    cell("""# 5. Compare held-out views and download the Astra viewer bundle
"""+script('package.py',read('package.py'))+"""run('package.py')
display(FileLink('astra-sneaker.zip'))
display(Image.open('validation.jpg'))""")
    cell("""Download **astra-sneaker.zip** before stopping the session. Extract it and select **sneaker.splat** and **cameras.json** together in [Astra](https://astra-spatial-engine.vercel.app/?import). Compare the shoe edges and fine details in validation.jpg. Scores include the black background and are not comparable with the desk benchmark.""",True)
    target=here/'Astra-Sneaker.ipynb'
target.write_text(json.dumps(dict(cells=cells,nbformat=4,nbformat_minor=5,metadata={'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}}),indent=1)+'\n',encoding='utf8', newline='\n')
print(target)
