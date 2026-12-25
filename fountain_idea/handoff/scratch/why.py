s=open('/home/claude/six/diag2.py').read(); s=s[:s.index("with Pool(2)")]; exec(s)
def r2(j):          # same path+noise; if it fails, retry from other start points (fresh receiver) - success means sync, not data, was the problem
    rng=np.random.default_rng(20000+j); p=rng.bytes(NB-2); x=tx(p); x=x/np.sqrt(np.mean(abs(x)**2)); x=fade(x,rng)
    n=len(x)+int(.8*F); y=(rng.normal(size=n)+1j*rng.normal(size=n))/np.sqrt(2); i=int(.4*F); y[i:i+len(x)]+=x*np.sqrt(10/8*3)
    Y=np.fft.fft(y); f=np.fft.fftfreq(n,1/F); Y[abs(f-1500)>400]=0; y=np.fft.ifft(Y).real
    if dec(y,p): return 0
    return 1 if any(dec(y[k:],p) for k in (400,900,1500,2100,2600,3000)) else 2
with Pool(2) as P:
    r=P.map(r2,range(600)); print(label,"+10 dB: first-try fails",sum(v>0 for v in r),"of 600; rescued by restarting receiver",r.count(1),"; still lost",r.count(2),flush=True)
