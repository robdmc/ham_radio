"""Blind wideband DATAC3 skimmer test. Complex band, FS=128 kHz, SNR in 3 kHz (Codec2 convention)."""
import ctypes as C, numpy as np, scipy.fft as sf, time
from scipy.signal import resample_poly
import os; L=C.CDLL(os.environ.get("CODEC2_LIB","libcodec2.so.1.2")); L.freedv_open.restype=C.c_void_p
for n in ("close","rawdatarx","rawdatacomptx","rawdatapreamblecomptx","rawdatapostamblecomptx","rawdatacomprx","nin","get_rx_status","set_frames_per_burst","set_sync"):
    getattr(L,"freedv_"+n).argtypes=[C.c_void_p]+{"rawdatacomptx":[C.c_void_p]*2,"rawdatapreamblecomptx":[C.c_void_p],"rawdatapostamblecomptx":[C.c_void_p],
      "rawdatacomprx":[C.c_void_p]*2,"rawdatarx":[C.c_void_p]*2,"set_frames_per_burst":[C.c_int],"set_sync":[C.c_int]}.get(n,[])
L.freedv_gen_crc16.restype=C.c_ushort; L.freedv_gen_crc16.argtypes=[C.c_char_p,C.c_int]
F8=8000; FS=128000; NP=880; ND=25520; NPK=2*NP+ND; TPK=NPK/F8
_tx=L.freedv_open(12)
mix=np.exp(-2j*np.pi*1500*np.arange(NPK)/F8)
def crc(b): c=L.freedv_gen_crc16(b,126); return bytes([c>>8,c&255])
def modulate(pay):
    b=pay+crc(pay); o=np.zeros(NPK,np.complex64); p=o.ctypes.data
    L.freedv_rawdatapreamblecomptx(_tx,p); L.freedv_rawdatacomptx(_tx,p+8*NP,b); L.freedv_rawdatapostamblecomptx(_tx,p+8*(NP+ND))
    o=o*mix; return o/np.sqrt(np.mean(abs(o)**2))
_t=modulate(bytes(126)); PRE=_t[:NP]; POST=_t[-NP:]
def fade(x,rng,delay=0.002,spread=1.0):
    """Watterson, two equal paths, Gaussian Doppler (2-sigma = spread). MPP = 2 ms, 1 Hz"""
    d=int(delay*F8); n=len(x)+d; y=np.zeros(n,np.complex128); M=1<<int(np.ceil(np.log2(n*4)))
    f=np.fft.fftfreq(M,1/F8); H=np.exp(-f**2/(4*(spread/2)**2))
    for k in (0,d):
        k_=np.flatnonzero(H>1e-6); S=np.zeros(M,complex); S[k_]=(rng.normal(size=len(k_))+1j*rng.normal(size=len(k_)))*H[k_]
        g=np.fft.ifft(S)*M; g=g/np.sqrt(2*np.sum(H**2)); y[k:k+len(x)]+=g[:n][k:k+len(x)]*x/np.sqrt(2)
    return y
def static_env(N,rng,kind):
    """noise amplitude envelope at FS. Broadband lightning crashes over steady hiss; mean POWER = 1"""
    if kind=='hiss': return None
    rate,med,sig={'typical':(1.2,17,6),'stormy':(3,22,7)}[kind]     # crashes/s, median dB over floor, spread dB
    R=2000; n=N*R//FS+2; g=np.ones(n)
    for t in rng.uniform(0,n,rng.poisson(rate*n/R)).astype(int):
        for _ in range(1+rng.poisson(2)):                       # strokes per crash
            u=t+int(rng.exponential(.04)*R); tau=rng.uniform(.005,.04)*R; k=np.arange(int(8*tau))
            k=k[u+k<n]; g[u+k]+=10**(rng.normal(med,sig)/10)*np.exp(-k/tau)
    g/=g.mean(); return np.sqrt(np.interp(np.arange(N)*R/FS,np.arange(n),g)).astype(np.float32)
def noise(N,rng,kind='hiss'):
    x=(rng.standard_normal(N,np.float32)+1j*rng.standard_normal(N,np.float32))/np.float32(np.sqrt(2))
    e=static_env(N,rng,kind); return (x if e is None else x*e).astype(np.complex64)
def synth(pkts,dur,rng,kind='hiss'):
    """pkts: dicts f,t,snr,fade,pay. snr is against AVERAGE noise power in 3 kHz"""
    N=int(dur*FS); s=noise(N,rng,kind)
    for p in pkts:
        x=modulate(p['pay'])
        if p['fade']: x=fade(x,rng)
        x=resample_poly(np.pad(x,(0,80)),16,1)*np.sqrt(10**(p['snr']/10)*3000/FS)
        i=int(p['t']*FS); x=x[:max(0,N-i)]
        s[i:i+len(x)]+=(x*np.exp(2j*np.pi*((p['f']*np.arange(len(x))/FS)%1)+2j*np.pi*rng.random())).astype(np.complex64)
    return s
def static_weight(s,fmax=50000):
    """1 ms broadband noise level from the MEDIAN across the band (ignores signals) -> weight 1/power"""
    n=len(s)//128; X=sf.fft(s[:n*128].reshape(n,128),axis=1); f=np.fft.fftfreq(128,1/FS)
    P=np.median(abs(X[:,abs(f)<fmax])**2,axis=1); P=np.convolve(np.pad(P,2,mode='edge'),np.ones(5)/5,'valid')
    return np.minimum(1,1.5*np.median(P)/(P+1e-30)).astype(np.float32)
# ---------- detector ----------
import numba as nb
NF=1<<18; BIN=FS/NF; HOPS=int(1.875*FS); M=2048; RT=M*BIN; HALF=int(290/BIN); STEP=14   # 6.8 Hz grid, 1 ms steps
def _tmpl(p):
    P=sf.fft(np.pad(p,(0,NF//16-NP))); k=np.arange(-HALF,HALF+1); T=np.conj(P[k])
    return T.astype(np.complex64)
K=np.arange(-HALF,HALF+1); KM=(K%M).astype(np.int64); TP,TQ=_tmpl(PRE),_tmpl(POST); WIN=int(round(NP/F8*RT)); NV=int(1.875*RT)
@nb.njit(fastmath=True,cache=True)
def fill(X,fc,T,A):
    A[:]=0; n=len(X); h=len(T)//2
    for i in range(len(fc)):
        for j in range(len(T)): A[i,KM[j]]=X[(fc[i]+j-h)%n]*T[j]
@nb.njit(fastmath=True,cache=True)
def energy(A,E,NV_,W):
    for i in range(A.shape[0]):
        c=0.0
        for q in range(W): c+=A[i,q].real**2+A[i,q].imag**2
        for q in range(NV_):
            E[i,q]=c; c+=A[i,q+W].real**2+A[i,q+W].imag**2-A[i,q].real**2-A[i,q].imag**2
@nb.njit(fastmath=True,cache=True)
def hits(A,E,NV_,thr,floor,out):
    n=0
    for i in range(A.shape[0]):
        for q in range(NV_):
            r=(A[i,q].real**2+A[i,q].imag**2)
            if r>thr*E[i,q] and E[i,q]>floor and n<len(out): out[n,0]=r/E[i,q]; out[n,1]=i; out[n,2]=q; n+=1
    return n
ONE=np.ones(len(K),np.complex64)
def detect(s,thr=0.25,fmax=50000,workers=1,weight=True):
    if weight:
        w=static_weight(s); s=s.copy(); s[:len(w)*128]*=np.repeat(w,128)
    cand=[]; fk=np.arange(int(-fmax/BIN),int(fmax/BIN),STEP); B=128; A=np.zeros((B,M),np.complex64); E=np.zeros((B,NV),np.float32); out=np.zeros((20000,3))
    for b in range(0,max(1,len(s)-FS//2),HOPS):
        blk=s[b:b+NF]
        if len(blk)<NF: blk=np.pad(blk,(0,NF-len(blk)))
        X=sf.fft(blk,workers=workers); tmax=(len(s)-b)/FS-NP/F8
        for c in range(0,len(fk),B):
            fc=fk[c:c+B]; m=len(fc); fill(X,fc,ONE,A); energy(sf.ifft(A,axis=1,workers=workers),E,NV,WIN)
            for w_,T in ((0,TP),(1,TQ)):
                fill(X,fc,T,A); R=sf.ifft(A,axis=1,workers=workers); n=hits(R[:m],E,NV,thr/GAIN,0.0,out)
                o=out[:n]; o=o[o[:,2]/RT<tmax]
                if len(o): cand.append(np.stack([o[:,0]*GAIN,fc[o[:,1].astype(int)]*BIN,b/FS+o[:,2]/RT-(w_*(NP+ND)/F8)],1))
    res=[]
    if cand:
        Z=np.concatenate(cand); Z=Z[np.argsort(-Z[:,0])]; used=np.zeros(len(Z),bool)
        for i in range(len(Z)):
            if used[i]: continue
            res.append(tuple(float(v) for v in Z[i])); used|=(abs(Z[:,1]-Z[i,1])<30)&(abs(Z[:,2]-Z[i,2])<0.03)
    return res
GAIN=1.0
def _cal():
    global GAIN
    c=np.pad(resample_poly(np.pad(PRE,(0,80)),16,1),(FS//2,FS)).astype(np.complex64); assert RT==1000; X=sf.fft(np.pad(c,(0,NF-len(c)))).astype(np.complex64)
    A=np.zeros((1,M),np.complex64); E=np.zeros((1,NV),np.float32); z=np.zeros(1,np.int64)
    fill(X,z,ONE,A); energy(sf.ifft(A,axis=1),E,NV,WIN); fill(X,z,TP,A); r=abs(sf.ifft(A,axis=1)[0,:NV])**2; q=r.argmax(); GAIN=float(E[0,q]/r[q]); return q/RT
QCAL=_cal()
# ---------- decode ----------
_rx=None
def decode(s,f,t,w=None):
    """cut out one candidate, retune to 1500 Hz at 8 kHz, hand to stock DATAC3 receiver"""
    i0=int((t-0.25)*FS); n=int((TPK+0.6)*FS); n-=n%16
    a=np.zeros(n,np.complex64); lo=max(i0,0); hi=min(i0+n,len(s)); 
    if hi-lo<FS: return None
    a[lo-i0:hi-i0]=s[lo:hi]
    nn=sf.next_fast_len(n//16)*16; X=sf.fft(a,nn); kc=int(round(f*nn/FS)); h=int(330*nn/FS); k=np.arange(-h,h+1)
    Y=np.zeros(nn//16,np.complex64); Y[(k+int(round(1500*nn/FS)))%(nn//16)]=X[(k+kc)%nn]
    y=sf.ifft(Y)
    if w is not None:                     # de-weight static after filtering, 1 ms = 8 samples
        j=np.clip(np.arange(len(y))//8+i0//128,0,len(w)-1); y=y*w[j]
    y=(y/np.sqrt(np.mean(abs(y)**2)+1e-20)*4000).real.clip(-32000,32000).astype(np.int16)
    y=np.concatenate([y,np.zeros(8000,np.int16)])
    rx=L.freedv_open(12); L.freedv_set_frames_per_burst(rx,1); buf=C.create_string_buffer(4096); p=0; got=None
    while True:
        k=L.freedv_nin(rx)
        if p+k>len(y): break
        r=L.freedv_rawdatarx(rx,buf,y.ctypes.data+2*p); p+=k
        if r>=128 and crc(buf.raw[:126])==buf.raw[126:128]: got=buf.raw[:126]; break
    L.freedv_close(rx); return got
def pay(rng): return rng.bytes(126)
