"""Estimate the entire desk trajectory in one VGGT coordinate system."""
from pathlib import Path
import sys, time, json
import numpy as np
import torch
import torch.nn.functional as F

def seed_points(depth, conf, rgb, poses, K, limit=50000):
    good = np.isfinite(depth) & (depth > 0) & np.isfinite(conf)
    if good.sum() < 1000:
        raise ValueError("Insufficient finite VGGT predictions")
    good &= conf >= np.percentile(conf[good], 60)
    ids = np.flatnonzero(good)
    sample = np.random.default_rng(42).choice(ids, min(limit, len(ids)), replace=False)
    i, y, x = np.unravel_index(sample, depth.shape)
    pixels = np.column_stack([x, y, np.ones(len(x))])
    rays = np.einsum("nij,nj->ni", np.linalg.inv(K)[i], pixels)
    local = rays * depth[i,y,x,None] - poses[i,:3,3]
    xyz = np.einsum("nji,nj->ni", poses[i,:3,:3], local)
    return xyz.astype("f"), rgb[i,y,x].astype("f")

def main():
    sys.path.insert(0, "/kaggle/working/vggt-src")
    from vggt.models.vggt import VGGT
    from vggt.utils.pose_enc import pose_encoding_to_extri_intri
    shared = np.load("reference.npz")
    frames = shared["frames"]
    n,h,w,_ = frames.shape
    assert n == 60
    weights = torch.hub.load_state_dict_from_url(
        "https://huggingface.co/facebook/VGGT-1B/resolve/main/model.pt",
        map_location="cpu", weights_only=True)
    model = VGGT()
    model.load_state_dict(weights)
    del weights
    model.point_head = model.track_head = None
    model.eval().cuda()
    W=int(sys.argv[1])
    H={350:196,518:294}[W]
    tag='vggt'+str(W)
    torch.cuda.synchronize()
    start=time.perf_counter()
    x=torch.from_numpy(frames).permute(0,3,1,2).float()/255
    x=F.interpolate(x,(H,W),mode='bilinear',align_corners=False,antialias=True)
    with torch.no_grad(), torch.autocast('cuda',dtype=torch.float16):
        result=model(x.cuda())
    for key in ('pose_enc','depth','depth_conf'):
        if not torch.isfinite(result[key]).all():
            raise ValueError('Non-finite VGGT output: '+key)
    ext, intr = pose_encoding_to_extri_intri(result["pose_enc"].float(), (H,W))
    poses = np.tile(np.eye(4,dtype="f"),(n,1,1))
    poses[:,:3] = ext[0].cpu().numpy()
    K = intr[0].cpu().numpy().copy()
    depth = result["depth"][0,...,0].float().cpu().numpy()
    conf = result["depth_conf"][0].float().cpu().numpy()
    xyz,colors = seed_points(depth,conf,x.permute(0,2,3,1).numpy(),poses,K)
    K[:,0] *= w/W
    K[:,1] *= h/H
    centers = np.linalg.inv(poses)[:,:3,3]
    radius = np.linalg.norm(centers-centers.mean(0),axis=1).max()
    assert radius>1e-6 and np.isfinite(xyz).all() and np.isfinite(K).all()
    # Set the same numeric camera radius as the baseline for clipping and loss scales.
    factor = float(shared["radius"])/radius
    poses[:,:3,3] *= factor
    xyz *= factor
    np.savez(tag+".npz", poses=poses, K=K, xyz=xyz, colors=colors)
    report=dict(width=W,height=H,points=len(xyz),seconds=time.perf_counter()-start,
                peak_GiB=torch.cuda.max_memory_allocated()/2**30)
    Path(tag+".json").write_text(json.dumps(report,indent=2))
    print(report)

if __name__ == "__main__":
    try:
        main()
    except torch.cuda.OutOfMemoryError:
        if sys.argv[1] != "518":
            raise
        print("518 x 294 exceeded GPU memory. Keeping the four completed runs.")
        sys.exit(42)
