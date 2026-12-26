# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "numba"]
# ///
"""How our signal copes with another of ours: spacing in Hz against how much louder the other is. About 5 minutes.

  uv run explore/crowd.py OUT.json

The wanted signal is at 0 dB SNR and gives up after 8 s; the other is on for all of it. Each goes through its own measured path, in simulated noise.
"""
import json, sys
import numpy as np, compare, cpm, find, paths
from concurrent.futures import ProcessPoolExecutor
LONG=8.; OFF=(0,125,250,375,500,625); LEV=(None,-10,-5,0,10,20); FS=8000
def go(job):
    off,lev,align,k=job; r=np.random.default_rng(1000+k); a,b=cpm.Cpm(128,LONG),cpm.Cpm(128,16.); body=r.bytes(128); th=paths.THROUGH['measured']
    w=th(a.send(body),np.random.default_rng(k)); w=w[:int(LONG*FS)]; w=w/np.sqrt(np.mean(abs(w)**2)); x=np.zeros(12*FS,complex); t=2.; i=int(t*FS); x[i:i+len(w)]+=w
    if lev is not None:
        v=th(b.send(r.bytes(128)),np.random.default_rng(k+500)); v=v/np.sqrt(np.mean(abs(v)**2)); s=0. if align else r.uniform(.2,1.8); j=i if align else int(s*FS); n=min(len(v),len(x)-j); sign=1 if k%2 else -1
        x[j:j+n]+=10**(lev/20)*v[:n]*np.exp(2j*np.pi*sign*off*np.arange(n)/FS)
    x+=np.sqrt(FS/3000/2)*(r.normal(size=len(x))+1j*r.normal(size=len(x))); x=x.astype(np.complex64)
    got=compare.our_receive(a,body,FS,r.uniform(-5,5),r.uniform(-.005,.005),x[i-FS//2:i+int((LONG+.55)*FS)])
    H,_=find.find(x,FS,a); f=any(abs(h[1])<6 and -.006<h[0]-t<.012 for h in H); return off,lev,align,got[0],got[1],f,got[2]
if __name__=='__main__':
    part=sys.argv[1]; N=12
    J=[(0,None,False,k) for k in range(N)]+[(o,l,False,k) for o in OFF for l in LEV[1:] for k in range(N)]+[(0,l,True,k) for l in (-10,-5,0) for k in range(N)]
    with ProcessPoolExecutor(7) as p: R=list(p.map(go,J,chunksize=2))
    json.dump(R,open(part,'w')); print('wrong answers',sum(v[6] for v in R))
    print('rows: Hz apart; columns: other signal relative to ours, dB. decoded% / bit/s / found%'); cell=lambda q: f"{100*np.mean([v[3] for v in q]):4.0f}/{sum(v[3] for v in q)*1024/sum(v[4] for v in q):4.0f}/{100*np.mean([v[5] for v in q]):4.0f}"
    print('alone',cell([v for v in R if v[1] is None])); print(' '*6+''.join(f'{l:>16}' for l in LEV[1:]))
    for o in OFF: print(f'{o:5} '+''.join(f"{cell([v for v in R if v[0]==o and v[1]==l and not v[2]]):>16}" for l in LEV[1:]))
    print('same frequency AND same start'); print(' '*6+''.join(f"{cell([v for v in R if v[2] and v[1]==l]):>16}" for l in (-10,-5,0)))
