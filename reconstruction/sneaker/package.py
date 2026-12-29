from pathlib import Path
from PIL import Image, ImageDraw
import json, zipfile, numpy as np
root=Path('colmap-3dgs')
metrics=json.loads((root/'metrics.json').read_text())
assert (root/'sneaker.splat').stat().st_size==32*metrics['gaussians']>0
with np.load('reference.npz') as ref:
    names=ref['names'].tolist()
    frames=ref['frames']
views=metrics['views']
board=Image.new('RGB',(456,len(views)*224+28),'#ffffff')
draw=ImageDraw.Draw(board)
draw.text((12,7),'Masked input',fill='black')
draw.text((244,7),'3DGS render',fill='black')
with zipfile.ZipFile('astra-sneaker.zip','w',zipfile.ZIP_DEFLATED) as archive:
    for f in ('sneaker.splat','cameras.json','metrics.json','config.json'):
        archive.write(root/f,f)
    for j,v in enumerate(views):
        name=v['image']
        render=root/(name+'.png')
        archive.write(render,'renders/'+name)
        for k,img in enumerate([Image.fromarray(frames[names.index(name)]),Image.open(render)]):
            img.thumbnail((220,220))
            board.paste(img,(k*228+(228-img.width)//2,28+j*224))
    board.save('validation.jpg',quality=94)
    for f in ('validation.jpg','masks.jpg','trajectory.png','capture.json','full_reconstruction/sfm_report.json'):
        archive.write(f)
    archive.writestr('source.txt','Intended input: Shoe Spinning Around by Danny Orloff, https://www.pexels.com/video/shoe-spinning-around-4380323/\nGenerated with Astra, IS-Net, COLMAP and gsplat. Scores include the black background.\n')
print('READY TO DOWNLOAD: astra-sneaker.zip')
