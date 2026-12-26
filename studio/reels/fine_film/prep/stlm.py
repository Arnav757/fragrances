import json,cv2,numpy as np,mediapipe as mp
fm=mp.solutions.face_mesh.FaceMesh(static_image_mode=True,max_num_faces=1,refine_landmarks=True,min_detection_confidence=.2); O={}
for k in "03 06 07 08 14 15 16 17 18 25 31 32 33".split():
    q=cv2.imread(f'still/{k}.png',-1); a=q[...,3:]/255.; im=(q[...,:3]*a+128*(1-a)).astype(np.uint8); h,w=im.shape[:2]; best=None
    for y0,y1,x0,x1 in ((0,h,0,w),(0,int(h*.6),0,w),(0,int(h*.45),int(w*.15),int(w*.85)),(int(h*.05),int(h*.45),int(w*.25),int(w*.9))):
        c=im[y0:y1,x0:x1]; c2=cv2.resize(c,None,fx=1.5,fy=1.5); r=fm.process(c2[...,::-1].copy())
        if r.multi_face_landmarks: L=np.array([(p.x*(x1-x0)+x0,p.y*(y1-y0)+y0) for p in r.multi_face_landmarks[0].landmark]); best=L; break
    if best is None: print(k,w,h,'none'); continue
    L=best; O[k]=dict(eyes=((L[[33,133,362,263]].mean(0)).tolist()),mouth=L[[13,14]].mean(0).tolist(),chin=L[152].tolist(),top=L[10].tolist(),size=[w,h]); print(k,w,h,{a:[round(v) for v in O[k][a]] for a in ('eyes','mouth','chin','top')})
json.dump(O,open('still/lm.json','w'))
