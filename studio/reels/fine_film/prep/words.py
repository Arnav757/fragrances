import sys,json,numpy as np,soundfile as sf
from faster_whisper import WhisperModel
import os
m=WhisperModel('small.en',device='cpu',compute_type='int8',cpu_threads=4) if len(sys.argv)<2 else WhisperModel(sys.argv[1],device='cpu',compute_type='int8',cpu_threads=4)
O={}
for i in range(1,6):
    x,sr=sf.read(f'v{i}.wav'); seg,_=m.transcribe(f'v{i}.wav',word_timestamps=True,language='en',beam_size=5)
    w=[(q.word.strip(),round(q.start,2),round(q.end,2)) for s in seg for q in s.words]; O[i]=w
    # voiced runs from the energy envelope: the real edges, not the transcriber's guess
    e=np.sqrt(np.convolve(x**2,np.ones(int(.02*sr))/int(.02*sr),'same')); on=e>max(.012,.05*e.max()); r=[];a=None;hop=int(.005*sr); o=on[::hop]
    for k,v in enumerate(o):
        if v and a is None: a=k
        if not v and a is not None:
            if r and a*.005-r[-1][1]<.11: r[-1][1]=k*.005
            else: r.append([a*.005,k*.005])
            a=None
    r=[(round(p,2),round(q,2)) for p,q in r if q-p>.06]
    print(f'v{i} {len(x)/sr:.2f}s',' '.join(f'{a}@{b}-{c}' for a,b,c in w)); print('    runs',r)
json.dump(O,open('raw_words.json','w'))
