from wb import *; import sys, json
from multiprocessing import Pool
def run(a):
    kind,snr,seed=a; rng=np.random.default_rng(seed); P=[]
    for slot in range(6):
        ch=rng.choice(np.arange(-48,49),20,replace=False)
        P+=[dict(f=float(c*1000+rng.uniform(-150,150)),t=float(.4+slot*4.6+rng.uniform(0,.9)),snr=snr,fade=True,pay=pay(rng)) for c in ch]
    s=synth(P,29,rng,kind); w=static_weight(s); t=time.time(); D=detect(s,thr=.28); td=(time.time()-t)/29
    near=lambda p:[d for d in D if abs(d[1]-p['f'])<30 and abs(d[2]-p['t'])<.03]
    nw=kind!='hiss'
    gen=[decode(s,p['f'],p['t'],w if nw else None)==p['pay'] for p in P]
    genraw=[decode(s,p['f'],p['t'])==p['pay'] for p in P] if nw else gen
    got=set(filter(None,(decode(s,f,x,w if nw else None) for _,f,x in D)))
    fa=sum(not any(abs(d[1]-p['f'])<300 and -.2<d[2]-p['t']<3.6 for p in P) for d in D)
    return dict(kind=kind,snr=snr,n=len(P),found=sum(bool(near(p)) for p in P),genie=sum(gen),genie_noblank=sum(genraw),blind=sum(p['pay'] in got for p in P),false_hits=fa,cands=len(D),det_rt=round(td,2))
if __name__=="__main__":
    J=[(k,s,1000+i*10+j) for i,k in enumerate(('hiss','typical','stormy')) for j,s in enumerate((-3,0,3,6,10))]
    with Pool(2) as p:
        for r in p.imap(run,J): print(json.dumps(r),flush=True)
