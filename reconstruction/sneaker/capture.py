"""Extract ordered frames and isolate a rotating foreground object."""
from pathlib import Path
import cv2, numpy as np
from PIL import Image
import urllib.request, hashlib, json

def sample(video, count, start, stop):
    cap=cv2.VideoCapture(str(video))
    try:
        fps=cap.get(cv2.CAP_PROP_FPS)
        total=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        assert fps>0 and total>=count, 'Check the MP4 and selected frame count.'
        first=round(start*fps)
        last=total if stop is None else min(total,round(stop*fps))
        assert 0<=first<=last-count, 'Select a longer segment.'
        ids=np.linspace(first,last,count,endpoint=False,dtype=int)
        i=0
        for j in range(last):
            if i==count: break
            if not cap.grab(): raise ValueError(f'Video stopped at frame {j}')
            if j==ids[i]:
                ok,frame=cap.retrieve()
                assert ok,'Could not decode video frame'
                h,w=frame.shape[:2]
                assert h>w, 'Expected the portrait Pexels sneaker clip'
                yield cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
                i+=1
    finally:
        cap.release()

def segmenter():
    import onnxruntime as ort
    path=Path('isnet-general-use.onnx')
    digest='fc16ebd8b0c10d971d3513d564d01e29'
    def valid():
        return path.is_file() and hashlib.md5(path.read_bytes()).hexdigest()==digest
    if not valid():
        urllib.request.urlretrieve('https://github.com/danielgatis/rembg/releases/download/v0.0.0/'+path.name,path)
    assert valid(),'Incomplete IS-Net download. Enable Internet and retry.'
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=4
    net=ort.InferenceSession(str(path),opts,providers=['CPUExecutionProvider'])
    def infer(rgb):
        x=cv2.resize(rgb,(1024,1024),interpolation=cv2.INTER_AREA).astype('float32')
        x=x/max(1,float(x.max()))-.5
        y=net.run([net.get_outputs()[0].name],{net.get_inputs()[0].name:x.transpose(2,0,1)[None]})[0].squeeze()
        return cv2.resize((y-y.min())/max(float(np.ptp(y)),1e-6),rgb.shape[1::-1])
    return infer

def extract(video,count=72,start=0,stop=None,threshold=.5,infer=None):
    infer=infer or segmenter()
    cache=Path('cutouts')
    cache.mkdir(exist_ok=True)
    masks=[]
    for i,rgb in enumerate(sample(video,count,start,stop)):
        h,w=rgb.shape[:2]
        prob=infer(rgb)
        num,labels,stats,_=cv2.connectedComponentsWithStats((prob>threshold).astype('uint8'))
        assert num>1, f'Empty mask at {i}. Check the clip or lower the threshold.'
        label=1+np.argmax(stats[1:,4])
        x,y,bw,bh,area=stats[label]
        masks.append((y,y+bh,float(area/(w*h))))
        alpha=np.where(labels==label,prob,0)
        np.savez(cache/f'{i}.npz',rgb=rgb,alpha=np.uint8(255*alpha))
        if i%8==0: print(f'Masked {i+1}/{count}',flush=True)
    # One symmetric crop for every frame keeps the optical center and focal length fixed.
    pad=int(.08*w)
    margin=max(0,min(min(a,h-b) for a,b,_ in masks)-pad)
    margin=min(margin,(h-w)//2)
    scale=min(1,960/w,1190/(h-2*margin))
    size=(round(w*scale),round((h-2*margin)*scale))
    root=Path('full_reconstruction')
    for d in ['images','masks','alpha']: (root/d).mkdir(parents=True,exist_ok=True)
    board=Image.new('RGB',(4*216,3*245),'#e8ebef')
    picks=np.linspace(0,count-1,12,dtype=int).tolist()
    for i in range(count):
        name=f'frame_{i:04d}.png'
        with np.load(cache/f'{i}.npz') as data:
            def resize(key):
                return cv2.resize(data[key][margin:h-margin],size,interpolation=cv2.INTER_AREA)
            rgb=resize('rgb')
            alpha=resize('alpha')
        # Keep only interior features for SfM. Use the full silhouette when fitting.
        mask=cv2.erode(np.uint8(alpha>155)*255,np.ones((9,9),np.uint8))
        Image.fromarray(rgb).save(root/'images'/name)
        Image.fromarray(mask).save(root/'masks'/(name+'.png'))
        Image.fromarray(alpha).save(root/'alpha'/name)
        if i in picks:
            a=alpha[...,None].astype('float32')/255
            tile=Image.fromarray(np.uint8(rgb*a+[42,50,68]*(1-a)))
            tile.thumbnail((210,239))
            k=picks.index(i)
            board.paste(tile,(216*(k%4)+(216-tile.width)//2,245*(k//4)+(245-tile.height)//2))
    board.save('masks.jpg',quality=94)
    details=dict(count=count,start=start,stop=stop,threshold=threshold,size=size,areas=[m[2] for m in masks])
    Path('capture.json').write_text(json.dumps(details))
    print('Frames:',count,'Shared crop:',size,'Foreground fraction range:',np.round(np.ptp(details['areas']),3))
    return board
