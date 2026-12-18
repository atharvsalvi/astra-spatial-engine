"""Small reproducible gsplat baseline. Uses gsplat's standard densification strategy.
Reference: https://github.com/nerfstudio-project/gsplat/tree/v1.5.3
Compare native 3DGS and 2DGS renders on the same desk frames.
"""
import os, json, time, random
from pathlib import Path
import numpy as np, torch
from PIL import Image
from scipy.spatial import cKDTree
from pytorch_msssim import ssim
from gsplat import rasterization, export_splats
from gsplat.strategy import DefaultStrategy

torch.manual_seed(42); np.random.seed(42); random.seed(42)
torch.set_num_threads(4)
import sys
from gsplat.rendering import rasterization_2dgs
import hashlib
source, renderer = sys.argv[1:]
assert source in ('colmap','vggt350','vggt518') and renderer in ('2dgs','3dgs')
disks = renderer == '2dgs'
out = Path(source+'-'+renderer)
out.mkdir(exist_ok=True)
(out/'metrics.json').unlink(missing_ok=True)
geometry_file = Path(source+'.npz')
geometry_hash = hashlib.sha256(geometry_file.read_bytes()).hexdigest()
ref=np.load('reference.npz')
geom=np.load(geometry_file)
frames=torch.from_numpy(ref['frames'])
names=ref['names'].tolist()
images=names
h,w=frames.shape[1:3]
views=torch.tensor(geom['poses'],device='cuda',dtype=torch.float32)
intrinsics=torch.tensor(geom['K'],device='cuda',dtype=torch.float32)
xyz,colors=geom['xyz'],geom['colors']
scene_scale=float(ref['radius'])
distances=cKDTree(xyz).query(xyz,k=4)[0][:,1:]
scales=np.log(np.maximum(np.sqrt((distances**2).mean(1)),1e-6))
def param(x): return torch.nn.Parameter(torch.as_tensor(x,dtype=torch.float32,device='cuda'))
n=len(xyz)
params=torch.nn.ParameterDict({
    'means':param(xyz), 'scales':param(np.repeat(scales[:,None],3,axis=1)),
    'quats':param(np.random.rand(n,4)), 'opacities':param(np.full(n,np.log(.1/.9))),
    'sh0':param(((colors-.5)/.28209479177387814)[:,None]), 'shN':param(np.zeros((n,15,3)))})
lrs={'means':1.6e-4*scene_scale,'scales':.005,'quats':.001,'opacities':.05,'sh0':.0025,'shN':.0025/20}
optim={k:torch.optim.Adam([v],lr=lrs[k],eps=1e-15) for k,v in params.items()}
strategy=DefaultStrategy(key_for_gradient="gradient_2dgs" if disks else "means2d",refine_start_iter=500,refine_stop_iter=2500,reset_every=3000,refine_every=100,verbose=False)
strategy.check_sanity(params,optim)
state=strategy.initialize_state(scene_scale=scene_scale)
train=[i for i in range(len(images)) if i%8!=0]; test=[i for i in range(len(images)) if i%8==0]
steps=4000
config={'renderer':renderer,'geometry_hash':geometry_hash,'initial_points':n,'steps':steps,'width':w,'height':h,'train_images':len(train),'held_out_images':len(test),
        'seed':42,'torch':torch.__version__,'cuda':torch.version.cuda,'gpu':torch.cuda.get_device_name(0),
        'source':str(source),'scene_scale':scene_scale,'gsplat':'1.5.3',
        'evaluation_note':'Views held out of photometric training; Both geometry stages use all images. Shared lens correction.'}
(out/'config.json').write_text(json.dumps(config,indent=2))
(out/'cameras.json').write_text(json.dumps({'names':names,'world_to_camera':views.cpu().tolist(),'intrinsics':intrinsics.cpu().tolist(),'width':w,'height':h}))
print('DATA_READY',json.dumps(config),flush=True)
def render(i,degree,diagnostic=False):
    fn=rasterization_2dgs if disks else rasterization
    extra=dict(render_mode='RGB+ED',distloss=True) if disks else (dict(render_mode="RGB+ED") if diagnostic else {})
    return fn(**extra,means=params['means'],quats=params['quats'],scales=params['scales'].exp(),
        opacities=params['opacities'].sigmoid(),colors=torch.cat([params['sh0'],params['shN']],1),
        viewmats=views[i:i+1],Ks=intrinsics[i:i+1],width=w,height=h,sh_degree=degree,
        near_plane=.01,far_plane=1e6,packed=False)
def export(step):
    data={k:v.detach().cpu() for k,v in params.items()}
    assert all(torch.isfinite(v).all() for v in data.values())
    torch.save({'step':step,'splats':data,'config':config,'optimizers':{k:v.state_dict() for k,v in optim.items()},'strategy_state':state},out/'checkpoint.pt')
    if disks:
        # Compact preview only: approximate oriented disks with thin ellipsoids.
        data['scales']=data['scales'].clone()
        data['scales'][:,2]=data['scales'][:,:2].min(1).values+np.log(.02)
    export_splats(**data,format='ply',save_to=str(out/'desk.ply'))
    export_splats(means=data['means'],scales=data['scales'],quats=data['quats'],opacities=data['opacities'],sh0=data['sh0'],shN=data['shN'],format='splat',save_to=str(out/'desk.splat'))
    print('EXPORTED',step,len(data['means']),flush=True)
# Compile the forward/backward paths without changing weights or Adam state.
warm_start=time.perf_counter()
for degree in range(4):
    tmp=render(train[0],degree)
    warm_loss=tmp[0][...,:3].mean()
    if disks:
        warm_loss=warm_loss+tmp[2].mean()+tmp[3].mean()+tmp[4].mean()
    warm_loss.backward()
    for opt in optim.values(): opt.zero_grad(set_to_none=True)
    del tmp,warm_loss
torch.cuda.synchronize()
warmup=time.perf_counter()-warm_start
torch.cuda.reset_peak_memory_stats()
started=time.perf_counter()

for step in range(steps):
    if step%len(train)==0: random.shuffle(train)
    i=train[step%len(train)]
    gt=frames[i].to('cuda',dtype=torch.float32)[None]/255
    degree=min(step//1000,3)
    result=render(i,degree)
    rendered,alpha,info=result[0][...,:3],result[1],result[-1]
    strategy.step_pre_backward(params,optim,state,step,info)
    loss=.8*(rendered-gt).abs().mean()+.2*(1-ssim(rendered.permute(0,3,1,2),gt.permute(0,3,1,2),data_range=1,size_average=True))
    if disks and step>=500:
        normal,surface,distortion=result[2:5]
        loss=loss+0.01*distortion.mean()
        if step>=1000:
            error=1-(normal*surface).sum(-1)
            loss=loss+0.05*(error*alpha.detach()[...,0]).mean()
    assert torch.isfinite(loss), 'Non-finite training loss'
    loss.backward()
    for opt in optim.values(): opt.step(); opt.zero_grad(set_to_none=True)
    optim['means'].param_groups[0]['lr']=lrs['means']*(.01**((step+1)/steps))
    if len(params['means'])>140000: strategy.refine_stop_iter=step
    strategy.step_post_backward(params,optim,state,step,info,packed=False)
    if step%100==0:
        status={'step':step,'loss':float(loss.detach()),'splats':len(params['means']),'elapsed_seconds':time.perf_counter()-started}
        (out/'progress.json').write_text(json.dumps(status,indent=2)); print(status,flush=True)
torch.cuda.synchronize()
training=time.perf_counter()-started
peak=torch.cuda.max_memory_allocated()/2**30
export(steps)
torch.cuda.synchronize()
eval_start=time.perf_counter()
metrics=[]
with torch.no_grad():
    for j,i in enumerate(test):
        frame=render(i,3,diagnostic=True)
        pred=frame[0][...,:3].clamp(0,1)
        depth=frame[0][0,...,3].cpu().numpy()
        alpha=frame[1][0,...,0].cpu().numpy()
        np.savez_compressed(out/(names[i]+'.depth.npz'),depth=depth,alpha=alpha)
        gt=frames[i].to('cuda',dtype=torch.float32)[None]/255
        mse=(pred-gt).square().mean()
        score={'image':names[i],'psnr':float(-10*torch.log10(mse)),
               'ssim':float(ssim(pred.permute(0,3,1,2),gt.permute(0,3,1,2),data_range=1,size_average=True))}
        metrics.append(score)
        Image.fromarray((pred[0]*255).byte().cpu().numpy()).save(out/(names[i]+'.png'))
torch.cuda.synchronize()
summary={'training_seconds':training,'warmup_seconds':warmup,'evaluation_and_io_seconds':time.perf_counter()-eval_start,'training_peak_GiB':peak,'result':'completed','steps':steps,'gaussians':len(params['means']),
         'training_and_evaluation_seconds':time.perf_counter()-started,'psnr_mean':float(np.mean([m['psnr'] for m in metrics])),
         'ssim_mean':float(np.mean([m['ssim'] for m in metrics])),'views':metrics,
         'ply_bytes':(out/'desk.ply').stat().st_size,'max_gpu_allocated_gb':torch.cuda.max_memory_allocated()/1024**3}
(out/'metrics.json').write_text(json.dumps(summary,indent=2))
print('TRAINING_COMPLETE',out,summary['psnr_mean'],summary['ssim_mean'],flush=True)
