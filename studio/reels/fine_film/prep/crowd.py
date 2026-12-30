import json,os,numpy as np,soundfile as sf,onnxruntime
from kokoro_onnx import Kokoro
C=os.path.expanduser('~/.cache/forma-studio/'); k=Kokoro(C+'kokoro-v0_19.onnx',C+'voices.json')
V=['af_bella','am_adam','bf_emma','am_michael','af_sarah','bm_george','af_nicole','bm_lewis','bf_isabella','af_sky','af']
L=["I'm fine.","All good.","Just tired.","I'm okay.","It's nothing.","Long day.","No, really, I'm fine.","Just busy.","Don't worry about me.","Everything's fine.","I'm good."]
n=0
for i,v in enumerate(V):
    for j in ((0,),(0,),(0,))[0]+(1+(i*3)%10,1+(i*3+4)%10):
        x,sr=k.create(L[j],voice=v,speed=[.95,1.05,.88,1.0][(i+j)%4],lang='en-gb' if v[0]=='b' else 'en-us'); sf.write(f'voice/crowd/{n:02d}.wav',x,sr); n+=1
print(n,'clips',sr)
