"""S7/S8 noise in 3 kHz (S9=-73 dBm, 6 dB per S unit) + CW + SSB. Band modelled: 7.025-7.125 MHz."""
import wb; from wb import *; import json, sys
from multiprocessing import Pool
from scipy.ndimage import uniform_filter1d
from scipy.signal import firwin, lfilter, hilbert
S=lambda s,over=0: -73-6*(9-s)+over
MORSE=dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789?/",".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. ... - ..- ...- .-- -..- -.-- --.. ----- .---- ..--- ...-- ....- ..... -.... --... ---.. ----. ..--.. -..-.".split()))
def cw(dur,rng):
    n=int(dur*F8); k=np.zeros(n); t=rng.uniform(-3,3)
    while t<dur:
        call="".join(rng.choice(list("AKNW")))+str(rng.integers(0,10))+"".join(rng.choice(list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"),3))
        dit=1.2/rng.uniform(16,32)
        for ch in rng.choice([f"CQ CQ DE {call} {call} K",f"R R UR 599 599 TN BK",f"TU 73 DE {call} EE"]):
            if ch==" ": t+=4*dit; continue
            for e in MORSE[ch]:
                l=dit*(3 if e=='-' else 1); a,b=int(t*F8),int((t+l)*F8)
                if b>0 and a<n: k[max(a,0):b]=1
                t+=l+dit
            t+=2*dit
        t+=rng.exponential(4)+1
    h=np.hanning(int(.010*F8)); return np.convolve(k,h/h.sum(),'same')
def ssb(dur,rng,i):
    a=np.load(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)),f"sp{i%4}.npy")).astype(float); a=np.roll(np.tile(a,int(dur*F8/len(a))+2),rng.integers(len(a)))[:int(dur*F8)]
    a=lfilter(firwin(201,[300,2700],pass_zero=False,fs=F8),1,a); e=np.sqrt(np.maximum(uniform_filter1d(a**2,800),0))+.05*a.std(); a=a/e**.5   # mild speech compression
    x=np.conj(hilbert(a)); return x/np.quantile(abs(x),.999)          # LSB, peak envelope = 1
def add(s,x,f,dBm,N0dBm,rng):
    y=fade(x,rng,.001,.3)[:len(x)]; y=resample_poly(y,16,1)[:len(s)]*np.sqrt(10**((dBm-N0dBm)/10)*3000/FS)
    s[:len(y)]+=(y*np.exp(2j*np.pi*((f*np.arange(len(y))/FS)%1))).astype(np.complex64)
def interference(dur,rng,N0dBm,ncw=20,nssb=5):
    s=np.zeros(int(dur*FS),np.complex64)
    for _ in range(ncw): add(s,cw(dur,rng),rng.uniform(-49e3,0),rng.uniform(S(6),S(9,20)),N0dBm,rng)
    for i in range(nssb): add(s,ssb(dur,rng,i),3500+i*9500+rng.uniform(-1e3,3e3),rng.uniform(S(7),S(9,20)),N0dBm,rng)
    return s
def limit_tones(X,binhz,ratio=5):
    """clip narrow spectral peaks (>ratio x local 500 Hz median, 10 Hz resolution) down to that ceiling"""
    P=uniform_filter1d(abs(X)**2,max(1,int(10/binhz))); d=max(1,int(5/binhz)); Q=P[::d]; w=100
    pad=np.pad(Q,w//2,mode='edge'); med=np.median(np.lib.stride_tricks.sliding_window_view(pad,w+1)[:len(Q)],axis=1)
    m=np.interp(np.arange(len(P)),np.arange(len(Q))*d,med); return X*np.sqrt(np.minimum(1,ratio*m/(P+1e-30))).astype(np.float32)
def debirdie(s):
    """same limiter over the whole band in 2.05 s half-overlapped blocks, for the detector only"""
    B=NF; H=B//2; w=np.sin(np.pi*(np.arange(B)+.5)/B).astype(np.float32); x=np.pad(s,(H,B)); o=np.zeros_like(x)
    for b in range(0,len(x)-B+1,H):
        X=np.fft.fftshift(sf.fft(x[b:b+B]*w)); o[b:b+B]+=sf.ifft(np.fft.ifftshift(limit_tones(X,BIN))).astype(np.complex64)*w
    return o[H:H+len(s)]
def decode2(s,f,t,w):
    g=decode(s,f,t,w)
    if g: return g,0
    i0=int((t-.25)*FS); i0-=i0%128; n=int((TPK+.6)*FS); n-=n%128
    if i0<0: i0=0
    a=s[i0:i0+n]; 
    if len(a)<FS*3: return None,1
    j=i0//128; W=np.repeat(w[j:j+len(a)//128],128); a=a[:len(W)]*W
    X=sf.fft(a*np.exp(-2j*np.pi*((f*np.arange(len(a))/FS)%1)).astype(np.complex64)); hb=int(400*len(a)/FS); k=np.arange(-hb,hb+1)
    Y=np.zeros_like(X); Y[k]=limit_tones(X[k],FS/len(a),3); y=sf.ifft(Y)
    return decode(np.pad(y,(FS//2,FS//2)).astype(np.complex64),0.0,t-i0/FS+.5),1
def run(a):
    nS,interf,place,seed=a; rng=np.random.default_rng(seed); N0=S(nS); SL=3.9; ns=10; DUR=ns*SL+1.5
    I=interference(DUR,rng,N0) if interf else np.zeros(int(DUR*FS),np.complex64)
    nz=noise(len(I),rng,'typical'); nz/=np.sqrt(np.median(abs(nz)**2)/np.log(2)); bg=nz+I;   # steady floor (not the crash average) sits at S7/S8
    P=[]; lev=[S(6),S(7),S(8),S(9),S(9,10)]; nm=["S6","S7","S8","S9","S9+10"]
    for k in range(ns):
        t=.5+k*SL
        if place=='clear':       # sense 500 Hz channels for up to 2 s before transmitting
            q=bg[int(max(0,t-2)*FS):int(t*FS)]; n=len(q)//256*256; p=np.fft.fftshift(np.mean(abs(np.fft.fft(q[:n].reshape(-1,256),axis=1))**2,0)); fr=np.fft.fftshift(np.fft.fftfreq(256,1/FS))
            ok=np.flatnonzero(abs(fr)<48500); o=ok[np.argsort(p[ok])][:len(ok)*2//5]; pool=rng.permutation(fr[o])
        else: pool=rng.uniform(-48500,48500,400)
        c=[]
        for f in pool:
            if all(abs(f-g)>=1000 for g in c): c.append(float(f))
            if len(c)==10: break
        for i,f in enumerate(c): P.append(dict(f=f,t=t,L=i%5,snr=lev[i%5]-N0,fade=True,pay=pay(rng)))
    s=bg.copy()
    sig=synth(P,DUR,np.random.default_rng(seed+9),'hiss')-noise(int(DUR*FS),np.random.default_rng(seed+9),'hiss'); s+=sig[:len(s)]
    w=static_weight(s); t0=time.time(); D=detect(debirdie(s) if interf else s,thr=.28); td=(time.time()-t0)/DUR
    t0=time.time(); G=[decode2(s,f,x,w) for _,f,x in D]; te=time.time()-t0
    g0={g for g,m in G if g and m==0}; g1={g for g,m in G if g}
    R={}
    for i in range(5):
        Q=[p for p in P if p['L']==i]; R[nm[i]]=[sum(p['pay'] in g0 for p in Q),sum(p['pay'] in g1 for p in Q),sum(any(abs(d[1]-p['f'])<30 and abs(d[2]-p['t'])<.03 for d in D) for p in Q),len(Q)]
    return dict(noise=nS,interf=interf,place=place,seed=seed,cands=len(D),det_rt=round(td,2),dec_s=round(te,1),R=R)
if __name__=="__main__":
    if len(sys.argv)>1:
        t=time.time(); 
        for a in ((7,True,'random',5),(7,True,'clear',5)): print(json.dumps(run(a)),round(time.time()-t))
        sys.exit()
    J=[(n,i,p,100+sd) for sd in range(int(__import__("os").environ["A"]),int(__import__("os").environ["B"])) for n in (7,8) for i,p in ((False,'random'),(True,'random'),(True,'clear'))]
    with Pool(2) as pool:
        for r in pool.imap(run,J): print(json.dumps(r),flush=True)
