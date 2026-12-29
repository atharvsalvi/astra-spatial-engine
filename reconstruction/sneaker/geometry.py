from pathlib import Path
import numpy as np, json, pycolmap as pc
from PIL import Image, ImageDraw
root=Path('full_reconstruction')
count=json.loads(Path('capture.json').read_text())['count']
rec=pc.Reconstruction(root/'sparse_best')
images=sorted(rec.images.values(),key=lambda im:im.name)
frames=[]; masks=[]; poses=[]; intrinsics=[]; names=[]
for im in images:
    cam=rec.cameras[im.camera_id]
    assert cam.model.name=='SIMPLE_PINHOLE'
    K=cam.calibration_matrix()
    rgb=np.asarray(Image.open(root/'images'/im.name))
    mask=np.asarray(Image.open(root/'alpha'/im.name))
    frames.append(np.uint8(rgb*(mask[...,None].astype('float32')/255)))
    masks.append(mask)
    pose=np.eye(4,dtype='float32')
    pose[:3]=im.cam_from_world().matrix()
    poses.append(pose)
    intrinsics.append(K)
    names.append(im.name)
centers=np.linalg.inv(np.stack(poses))[:,:3,3]
shift=centers-centers.mean(0)
radius=float(np.linalg.norm(shift,axis=1).max())
assert radius>1e-6,'Camera centers collapsed. Inspect the masks.'
u,s,v=np.linalg.svd(shift,full_matrices=False)
xy=shift@v[:2].T
xy=xy/np.max(np.abs(xy))*205+240
board=Image.new('RGB',(480,480),'white')
draw=ImageDraw.Draw(board)
for i,(x,y) in enumerate(xy):
    if i: draw.line([tuple(xy[i-1]),(x,y)],fill='#9ba9bf',width=2)
    draw.ellipse((x-3,y-3,x+3,y+3),fill='#2656b3' if i else 'red')
    if i%8==0:draw.text((x+4,y+4),str(i),fill='black')
board.save('trajectory.png')
pts=[p for p in rec.points3D.values() if p.track.length()>=3 and p.error<=3]
print('Registered',len(images),'of',count,'| stable points',len(pts),'| focal length',round(K[0,0]),flush=True)
assert len(images)>=count*.9 and len(pts)>=100,'Insufficient coverage. Inspect the mask sheet and registration log.'
assert s[1]>s[0]*.08,'Camera path is nearly a line. Inspect rotation and masks.'
xyz=np.array([p.xyz for p in pts],dtype='float32')
colors=np.array([p.color for p in pts],dtype='float32')/255
np.savez('reference.npz',frames=np.stack(frames),masks=np.stack(masks),names=names,radius=radius)
np.savez('colmap.npz',poses=poses,K=intrinsics,xyz=xyz,colors=colors)
print('GEOMETRY READY')
