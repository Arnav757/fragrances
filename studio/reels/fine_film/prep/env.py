import numpy as np,soundfile as sf
x,sr=sf.read('voice/final.wav'); x=x.mean(1); n=sr//30; e=np.array([np.sqrt((x[max(0,i*n-n//2):i*n+n]**2).mean()) for i in range(len(x)//n)]); np.save('voice/env.npy',e/np.percentile(e,99)); print('env',len(e))
