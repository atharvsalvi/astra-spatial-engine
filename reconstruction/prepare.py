import cv2, pycolmap, numpy as np
from pathlib import Path
sources=list(Path('/kaggle/working/full_reconstruction').glob('sfm_report.json'))
assert len(sources)==1, f'Expected one reconstruction, got {sources}'
source=sources[0].parent
rec=pycolmap.Reconstruction(source/'sparse_best')
assert rec.num_reg_images()==60
images=sorted(rec.images.values(),key=lambda i:i.name)
frames=[]; views=[]; intrinsics=[]; centers=[]; names=[]
for im in images:
    cam=rec.cameras[im.camera_id]
    assert cam.model.name=='SIMPLE_RADIAL', cam.model.name
    rgb=cv2.imread(str(source/'images'/im.name))
    assert rgb is not None
    rgb=cv2.cvtColor(rgb,cv2.COLOR_BGR2RGB)
    h,w=rgb.shape[:2]
    rgb=cv2.resize(rgb,(1024,round(h*1024/w)),interpolation=cv2.INTER_AREA)
    h,w=rgb.shape[:2]
    K=cam.calibration_matrix().copy(); K[0]*=w/cam.width; K[1]*=h/cam.height
    dist=np.array([cam.params[3],0.,0.,0.])
    newK,_=cv2.getOptimalNewCameraMatrix(K,dist,(w,h),0,(w,h))
    rgb=cv2.undistort(rgb,K,dist,None,newK)
    view=np.eye(4,dtype=np.float32); view[:3]=im.cam_from_world().matrix()
    centers.append(np.linalg.inv(view)[:3,3])
    frames.append(rgb)
    views.append(view); intrinsics.append(newK); names.append(im.name)
views=np.stack(views)
intrinsics=np.stack(intrinsics)
centers=np.stack(centers)
scene_scale=float(np.max(np.linalg.norm(centers-centers.mean(0),axis=1)))
points=list(rec.points3D.values())
xyz=np.array([p.xyz for p in points],dtype=np.float32)
colors=np.array([p.color for p in points],dtype=np.float32)/255
assert names==[f'frame_{i:04d}.jpg' for i in range(60)] and (w,h)==(1024,576)
np.savez('reference.npz',frames=np.stack(frames),names=names,radius=scene_scale)
np.savez('colmap.npz',poses=views,K=intrinsics,xyz=xyz,colors=colors)
