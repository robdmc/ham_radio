import sys; lib,mode,label=sys.argv[1:4]; sys.argv=["m.py",lib,mode,label,"none"]
src=open("/home/claude/six/m.py").read(); src=src[:src.index('if task=="width"')]; exec(src)
def run(a):
    snr,delay,spread,seed=a; rng=np.random.default_rng(seed); p=rng.bytes(NB-2); x=tx(p); x=x/np.sqrt(np.mean(abs(x)**2)); x=fade(x,rng,delay,spread)
    n=len(x)+int(.8*F); y=(rng.normal(size=n)+1j*rng.normal(size=n))/np.sqrt(2); i=int(.4*F); y[i:i+len(x)]+=x*np.sqrt(10**(snr/10)*3000/F)
    Y=np.fft.fft(y); f=np.fft.fftfreq(n,1/F); Y[abs(f-1500)>400]=0; return dec(np.fft.ifft(Y).real,p)
with Pool(2) as P:
    out=[]
    for snr in (-4,-2,0,4,10):
        r=P.map(run,[(snr,.002,1.,70000+j) for j in range(800)],chunksize=20); out.append(f"{snr:+d} dB: {sum(r)/8:.1f}%"); print(out[-1],flush=True)
    print(label,"|"," | ".join(out),flush=True)
