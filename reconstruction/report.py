"""Compare native RGB renders and inspect relative depth and camera-space normals."""
from pathlib import Path
import csv, json, zipfile
import numpy as np
from PIL import Image, ImageDraw

def diagnostics(depth, alpha, K):
    valid = np.isfinite(depth) & (depth > 0) & (alpha > .5)
    if not valid.any():
        raise ValueError('No depth pixels with adequate opacity')
    z = np.where(valid, depth, 0)
    near, far = np.percentile(z[valid], [2,98])
    shade = np.where(valid, 1-np.clip((z-near)/max(far-near,1e-6),0,1),0)
    y,x = np.indices(z.shape,dtype='f')
    xyz = np.stack([(x-K[0,2])/K[0,0],(y-K[1,2])/K[1,1],np.ones_like(x)],-1)*z[...,None]
    dy,dx = np.gradient(xyz,axis=(0,1))
    normal = np.cross(dx,dy)
    lengths = np.linalg.norm(normal,axis=-1)
    mask = valid & (lengths>1e-12)
    for axis in (0,1):
        mask &= np.roll(valid,1,axis) & np.roll(valid,-1,axis)
    mask[[0,-1],:] = False
    mask[:,[0,-1]] = False
    normal /= np.maximum(lengths[...,None],1e-12)
    color = np.where(mask[...,None],(normal+1)*127.5,0)
    return Image.fromarray((shade*255).astype('uint8')), Image.fromarray(color.astype('uint8'))

def report(high=False):
    runs=['colmap-3dgs','vggt350-2dgs','colmap-2dgs','vggt350-3dgs']
    if high:
        runs.append('vggt518-2dgs')
    ref=np.load('reference.npz')
    names=ref['names'].tolist()
    frames=ref['frames']
    ids=list(range(0,60,8))
    assert len(names)==60 and frames.shape==(60,576,1024,3)
    rows, hashes, scores, files=[], {}, {}, []
    def sheet(labels):
        canvas=Image.new('RGB',(320*len(labels),32+180*len(ids)),'white')
        for j,label in enumerate(labels):
            ImageDraw.Draw(canvas).text((j*320+10,9),label,fill='black')
        return canvas
    rgb=sheet(['Reference']+runs)
    depth=sheet(runs)
    normals=sheet(runs)
    for j,i in enumerate(ids):
        rgb.paste(Image.fromarray(frames[i]).resize((320,180)),(0,32+j*180))
    for col,key in enumerate(runs):
        folder=Path(key)
        cfg=json.loads((folder/'config.json').read_text())
        cameras=json.loads((folder/'cameras.json').read_text())
        m=json.loads((folder/'metrics.json').read_text())
        assert (cfg['source']+'-'+cfg['renderer'])==key
        assert cfg['seed']==42 and cfg['train_images']==52 and cfg['held_out_images']==8
        assert m['steps']==4000 and cameras['names']==names
        assert hashes.setdefault(cfg['source'],cfg['geometry_hash'])==cfg['geometry_hash']
        assert [v['image'] for v in m['views']]==[names[i] for i in ids]
        size=(folder/'desk.splat').stat().st_size
        assert size==32*m['gaussians'] and size>0
        scores[key]=m['views']
        row=dict(run=key,initial=cfg['initial_points'],gaussians=m['gaussians'],preview_bytes=size)
        for field in ['psnr_mean','ssim_mean','training_seconds','warmup_seconds','training_peak_GiB','evaluation_and_io_seconds']:
            row[field]=m[field]
            assert np.isfinite(row[field])
        rows.append(row)
        files.extend(folder/f for f in ['cameras.json','desk.splat','config.json','metrics.json'])
        for j,i in enumerate(ids):
            path=folder/(names[i]+'.png')
            files.append(path)
            pos=(col*320,32+j*180)
            with Image.open(path) as img:
                assert img.size==(1024,576)
                rgb.paste(img.resize((320,180)),(pos[0]+320,pos[1]))
            with np.load(folder/(names[i]+'.depth.npz')) as arrays:
                a,b=diagnostics(arrays['depth'],arrays['alpha'],np.array(cameras['intrinsics'][i]))
            depth.paste(a.resize((320,180)),pos)
            normals.paste(b.resize((320,180)),pos)
    pairs=[(2,0),(1,3),(3,0),(1,2)]+([(4,1)] if high else [])
    deltas={}
    for a,b in pairs:
        delta={}
        for metric in ('psnr','ssim'):
            diff=np.array([u[metric]-v[metric] for u,v in zip(scores[runs[a]],scores[runs[b]])])
            delta[metric]={'mean':float(diff.mean()),'wins':int((diff>0).sum()),'per_view':diff.tolist()}
        deltas[runs[a]+' minus '+runs[b]]=delta
    for name,canvas in [('rgb',rgb),('relative-depth',depth),('normals',normals)]:
        path=Path(name+'.png')
        canvas.save(path)
        files.append(path)
    with open('summary.csv','w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    info=dict(runs=rows,views=names[::8],differences=deltas,
              protocol='All 60 frames inform geometry. Same 52 training and 8 validation images. Shared COLMAP lens calibration. Depth scaled per view, near is bright. Normals derived from expected depth. These diagnostics do not measure metric accuracy. 2DGS previews use thin ellipsoids.')
    Path('comparison.json').write_text(json.dumps(info,indent=2))
    files.extend(map(Path,['summary.csv','comparison.json','full_reconstruction/sfm_report.json','vggt350.json']))
    if high:
        files.append(Path('vggt518.json'))
    output='astra-five-runs.zip' if high else 'astra-four-way.zip'
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as archive:
        for file in files:
            archive.write(file)
    print(Path('summary.csv').read_text())
    return output, rgb, depth, normals
