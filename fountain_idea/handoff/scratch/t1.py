from wb import *
rng=np.random.default_rng(1); print("gain",GAIN,"peak",QCAL)
P=[dict(f=float(rng.uniform(-48e3,48e3)),t=float(rng.uniform(.3,4)),snr=6,fade=False,pay=pay(rng)) for _ in range(5)]
s=synth(P,9,rng); t=time.time(); D=detect(s); td=time.time()-t; print("detect s",td,"cands",len(D))
for d in D[:12]: print(d)
for p in P: print(round(p['f'],1),round(p['t'],3),"genie",decode(s,p['f'],p['t'])==p['pay'])
t=time.time(); g=[decode(s,f,x) for _,f,x in D]; print("decode s each",(time.time()-t)/max(1,len(D))); print("blind",sum(p['pay'] in g for p in P))
