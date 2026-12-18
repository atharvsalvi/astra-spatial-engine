"""Build one portable Kaggle notebook from the experiment scripts."""
import json
from pathlib import Path
root=Path(__file__).resolve().parent
cells=[]
def cell(code, markdown=False):
    data=dict(cell_type='markdown' if markdown else 'code',source=code.splitlines(True),id='astra-'+str(len(cells)),metadata={})
    if not markdown:
        compile(code,'notebook','exec')
        data.update(outputs=[],execution_count=None)
    cells.append(data)
def source(name):
    code=(root/name).read_text(encoding='utf8')
    compile(code,name,'exec')
    return code

cell("""# Astra | Four ways to reconstruct a scene
Start a fresh private Kaggle session with Internet and a T4. Attach your desk-frames.zip or its extracted dataset. Run cells 1–8 in order. Cell 9 is optional.

All runs use the same lens correction from COLMAP and 60 frames for geometry. Each run fits 52 images at 1024 × 576 for 4,000 steps and scores the same eight remaining views. Geometry includes camera poses, intrinsics and starting points. The 2DGS recipe also includes surface losses. Compare A with C and D with B to change the rendering recipe. Compare A with D and C with B to change the geometry.

Higher PSNR and SSIM indicate closer matches to the reference images. Check the native renders for detail. The viewer approximates 2D disks with thin ellipsoids. Relative depth and normals help spot artifacts, but cannot establish physical accuracy. Training time excludes renderer warmup and exports. Training memory reports peak PyTorch allocation on GPU 0.

[VGGT](https://arxiv.org/abs/2503.11651) · [2DGS](https://arxiv.org/abs/2403.17888) · [gsplat](https://github.com/nerfstudio-project/gsplat/tree/v1.5.3)""",True)
cell("""import os, sys, subprocess, json
from pathlib import Path
os.chdir('/kaggle/working')
os.environ.update(CUDA_VISIBLE_DEVICES='0',TORCH_CUDA_ARCH_LIST='7.5',MAX_JOBS='2',
                  TORCH_EXTENSIONS_DIR='/kaggle/working/torch_extensions')
def run_script(script,*args):
    subprocess.run([sys.executable,'-u',script,*args],check=True)
run_script('-c',"import torch; assert torch.cuda.is_available() and 'T4' in torch.cuda.get_device_name(0), 'Select a T4 accelerator in Kaggle'; print(torch.cuda.get_device_name(0))")
subprocess.run([sys.executable,'-m','pip','install','-q','gsplat==1.5.3','pytorch-msssim==1.0.0','ninja','huggingface_hub','einops','safetensors'],check=True)
revision='a288dd0f14786c93483e45524328726ab7b1b4ce'
if not Path('vggt-src/.git').exists():
    subprocess.run(['git','init','vggt-src'],check=True)
subprocess.run(['git','-C','vggt-src','fetch','--depth=1','https://github.com/facebookresearch/vggt.git',revision],check=True)
subprocess.run(['git','-C','vggt-src','checkout','--detach',revision],check=True)
print('Setup complete')""")
def embed(name):
    return f"Path({name!r}).write_text({source(name)!r}, encoding='utf8')\n"
reg=source('registration.py')
marker="    report['frame_count']=60"
assert reg.count(marker)==1
reg=reg.replace(marker,"""    import hashlib
    digest=hashlib.sha256(b''.join(p.read_bytes() for p in sorted(images.glob('frame_*.jpg')))).hexdigest()
    report['frames_sha256']=digest
"""+marker)
cell(reg+"\nassert registration_ok\n"+embed('prepare.py')+"run_script('prepare.py')\nprint('Shared frames ready')")
cell("# Estimate cameras and starting points at 350 x 196\n"+embed('predict.py')+embed('fit.py')+"run_script('predict.py','350')")
for label,geometry,renderer in [('A','colmap','3dgs'),('B','vggt350','2dgs'),('C','colmap','2dgs'),('D','vggt350','3dgs')]:
    cell(f"# {label} | {geometry} + {renderer}\nrun_script('fit.py','{geometry}','{renderer}')")
cell(source('report.py')+"""
from IPython.display import display, FileLink
def show_results(high=False):
    output,*sheets=report(high)
    display(FileLink(output))
    for title,sheet in zip(['Reference and renders','Relative depth (near is bright)','Normals from depth'],sheets):
        print(title)
        display(sheet)
show_results()""")
cell("""**Download astra-four-way.zip now.** It includes the native validation renders, three comparison sheets, scores, camera data and four viewer previews. Full checkpoints and PLY files stay in the individual run folders.

Optional E repeats B with VGGT at 518 × 294. Training and scoring remain at 1024 × 576. This may exceed T4 memory. The four-run archive remains separate.""",True)
cell("""# Optional E | higher-resolution VGGT + 2DGS
probe=subprocess.run([sys.executable,'-u','predict.py','518'])
if probe.returncode==42:
    print('Skipped E due to GPU memory limits.')
else:
    probe.check_returncode()
    run_script('fit.py','vggt518','2dgs')
    show_results(True)""")
nb=dict(cells=cells,metadata=dict(kernelspec=dict(name='python3',display_name='Python 3',language='python')),nbformat=4,nbformat_minor=5)
(root/'Astra-Four-Way.ipynb').write_text(json.dumps(nb,indent=1)+'\n',encoding='utf8',newline='\n')
