from wb import *; import json
from multiprocessing import Pool
BW=40000; DUR=48; SL=3.75
def run(a):
    mode,load,seed=a; rng=np.random.default_rng(seed); P=[]; n=int(round(load*DUR/(SL if mode!='random' else TPK)))
    ns=int(DUR/SL)
    if mode=='random': ft=[(rng.uniform(-BW/2+300,BW/2-300),rng.uniform(0,DUR-TPK)) for _ in range(int(load*(DUR-TPK)/TPK))]
    else:
        ft=[]
        for k in range(ns):
            c=rng.choice(80,load,replace=(mode=='grid')); ft+=[(-BW/2+250+500*x+rng.normal(0,10),k*SL+.1) for x in c]
    for f,t in ft: P.append(dict(f=float(f),t=float(t),snr=float(rng.uniform(3,28)),fade=True,pay=pay(rng)))
    s=synth(P,DUR+1,rng,'typical'); w=static_weight(s,BW/2); D=detect(s,thr=.28,fmax=BW/2+100)
    got=set(filter(None,(decode(s,f,x,w) for _,f,x in D)))
    ok=[p['pay'] in got for p in P]; weak=[o for o,p in zip(ok,P) if p['snr']<11]; st=[o for o,p in zip(ok,P) if p['snr']>=19]
    return dict(mode=mode,load=load,n=len(P),ok=sum(ok),weak=f"{sum(weak)}/{len(weak)}",strong=f"{sum(st)}/{len(st)}")
if __name__=="__main__":
    J=[(m,l,i*7+l*100) for i,m in enumerate(('random','grid','clear')) for l in (1,5,10,20)]
    with Pool(2) as p:
        for r in p.imap(run,J): print(json.dumps(r),flush=True)
