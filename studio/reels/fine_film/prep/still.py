"""Clean cut-outs of the photos with the video matting model (steadier on hair and jackets)."""
import sys,cv2,numpy as np,onnxruntime as ort; from pathlib import Path
o=ort.SessionOptions(); o.intra_op_num_threads=1; n=ort.InferenceSession(str(Path.home()/'.cache/forma-studio/models/rvm_resnet50.onnx'),o,providers=['CPUExecutionProvider'])
for k in sys.argv[1:]:
    im=cv2.imread(f'../ranbir_mix/img/{k}.png'); s=1500/max(im.shape[:2]); im=cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA); h,w=im.shape[:2]; x=im[...,::-1].transpose(2,0,1)[None].astype(np.float32)/255; r=[np.zeros((1,1,1,1),np.float32)]*4
    for _ in range(4): f,a,*r=n.run(None,dict(src=x,r1i=r[0],r2i=r[1],r3i=r[2],r4i=r[3],downsample_ratio=np.array([512/max(h,w)],np.float32)))
    old=cv2.imread(f'../ranbir_mix/img/{k}_cut.png',cv2.IMREAD_UNCHANGED); print(k,w,h,'rvm cover %.2f'%a.mean(),'old %.2f'%(old[...,3].mean()/255)); cv2.imwrite(f'still/{k}.png',np.dstack([im,(np.clip(a[0,0],0,1)*255).astype(np.uint8)]))
