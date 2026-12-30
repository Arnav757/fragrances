"""Eyes, mouth, chin per frame -> clips/<shot>/lm.json"""
import sys,json,glob,cv2,numpy as np,mediapipe as mp
fm=mp.solutions.face_mesh.FaceMesh(static_image_mode=False,max_num_faces=1,refine_landmarks=True,min_detection_confidence=.3,min_tracking_confidence=.3)
for n in sys.argv[1:]:
    O={}
    for f in sorted(glob.glob(f'clips/{n}/u*.jpg')):
        im=cv2.imread(f); h,w=im.shape[:2]; r=fm.process(np.clip(im[...,::-1].astype(np.float32)*1.6,0,255).astype(np.uint8))
        if not r.multi_face_landmarks: continue
        L=np.array([(p.x*w,p.y*h) for p in r.multi_face_landmarks[0].landmark]); d=lambda a,b:float(np.linalg.norm(L[a]-L[b]))
        O[int(f[-8:-4])]=dict(eyeL=L[[33,133,159,145]].mean(0).tolist(),eyeR=L[[362,263,386,374]].mean(0).tolist(),irisL=L[468].tolist(),irisR=L[473].tolist(),mouth=L[[13,14,61,291]].mean(0).tolist(),nose=L[1].tolist(),chin=L[152].tolist(),brow=L[[105,334]].mean(0).tolist(),top=L[10].tolist(),earL=round(d(159,145)/d(33,133),3),earR=round(d(386,374)/d(362,263),3),open=round(d(13,14)/d(61,291),3))
    json.dump(O,open(f'clips/{n}/lm.json','w')); k=sorted(O)
    if not k: print(n,'no face'); continue
    m=O[k[len(k)//2]]; print(n,len(k),'faces; mid',{a:[round(v) for v in m[a]] for a in ('eyeL','eyeR','mouth','chin','top')},'blinks',[i for i in k if O[i]['earR']<np.median([O[j]['earR'] for j in k])*.62][:24])
