from wb import *
rng=np.random.default_rng(1); print("GAIN",GAIN,"cal peak (expect .5)",QCAL)
detect(noise(FS*3,rng)) # jit
for kind in ('hiss','typical','stormy'):
    x=noise(FS*30,rng,kind); X=sf.fft(x[:FS*30]); n=len(X); k=np.arange(-100*30,100*30); y=sf.ifft(X[k%n]); e=abs(y); print(kind,"Vd200Hz %.1f dB"%(20*np.log10(np.sqrt(np.mean(e**2))/e.mean())),"floor below mean %.1f dB"%(10*np.log10(np.mean(abs(x)**2)/(np.median(abs(x)**2)/np.log(2)))))
    t=time.time(); D=detect(x); print("  noise-only 30 s: cands",len(D),"cpu/realtime %.2f"%((time.time()-t)/30), "max",D[0][0] if D else None)
P=[dict(f=float(rng.uniform(-48e3,48e3)),t=float(rng.uniform(.3,20)),snr=3,fade=False,pay=pay(rng)) for _ in range(20)]
s=synth(P,25,rng); D=detect(s); print("cands",len(D),[round(d[0],2) for d in D[:30]])
for p in P: print(round(p['f']),round(p['t'],2),"genie",decode(s,p['f'],p['t'])==p['pay'],"det",[(round(d[0],2),round(d[1]-p['f'],1),round(d[2]-p['t'],4)) for d in D if abs(d[1]-p['f'])<40 and abs(d[2]-p['t'])<.1][:2])
t=time.time(); g=[decode(s,f,x) for _,f,x in D]; print("decode each",(time.time()-t)/len(D),"blind",sum(p['pay'] in g for p in P))
