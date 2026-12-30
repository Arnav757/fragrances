import sys,json,cv2,numpy as np,torch; sys.path.insert(0,'/home/user/fragrances/studio/lib')
src=open('/home/user/fragrances/studio/lib/photoprep.py').read(); a=src.index('class SR('); b=src.index('net.load_state_dict'); 
import torch.nn as nn, torch.nn.functional as F2; from pathlib import Path; CACHE=Path.home()/'.cache/forma-studio'
ns=dict(nn=nn,torch=torch,F=F2,CACHE=CACHE); exec(src[a:src.index('\n',b)],ns); net=ns['net'].eval(); torch.set_num_threads(2)
im=cv2.imread('clips/tears/u0467.jpg'); cx,cy=964,365; c=im[cy-100:cy+100,cx-150:cx+150]; c=cv2.fastNlMeansDenoisingColored(c,None,3,6,5,15)
with torch.no_grad(): y=net(torch.from_numpy(c[...,::-1].copy()).permute(2,0,1)[None].float()/255)[0].clamp(0,1).permute(1,2,0).numpy()[...,::-1]
cv2.imwrite('eye_x4.png',(y*255).astype(np.uint8)); json.dump(dict(iris=[cx,cy]),open('eye.json','w')); print('eye',y.shape)
