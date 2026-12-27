# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "numba"]
# ///
"""Can a short reply ("done", "need this much more"), whose whole waveform the listener knows in advance, be heard, and told from other people's?

  uv run explore/reply.py        about a minute

Eight possible replies. Each may start anywhere in 0.9 s and be up to 9 Hz off. Measured paths, simulated noise. The fit is judged against how well the
wrong replies fit around the same moment: without that, strangers' replies pass, because our signals are not plain noise.
"""
import numpy as np, scipy.fft as sf, cpm, paths
from scipy.stats import gamma
from concurrent.futures import ProcessPoolExecutor
FS=8000; R=8000/15; KINDS=8; LAG=.5; F=np.arange(-10,10.1,1.); PIECE=.25      # 8 possible replies, +-80 ms, +-3 Hz
def seq(key,secs): return np.random.default_rng(key).integers(0,8,int(secs*FS/30))
def thin(x): X=sf.fft(x); X[abs(sf.fftfreq(len(x),1/FS))>R/2]=0; return sf.ifft(X)[::15]
def stat(y,keys,secs,start):
    """chance of so good a fit on plain noise, best over replies, lags and tunings (small = found)"""
    z=thin(y); n=int(secs*R)//int(PIECE*R)*int(PIECE*R); q=int(PIECE*R); lags=np.arange(-int(LAG*R),int(LAG*R)+1); i0=int(round(start*R)); V=z[i0+lags[:,None]+np.arange(n)].reshape(len(lags),-1,q); E=np.sum(abs(V)**2,2); best=(1.,None,0,0); all_=[]; cells=len(lags)*len(F)*len(keys)
    t=np.arange(n)/R
    for a,k in enumerate(keys):
        s=thin(np.r_[cpm.wave('8hs2',seq(k,secs)),np.zeros(600)])[:n]; T=(s*np.exp(2j*np.pi*F[:,None]*t)).reshape(len(F),-1,q); C=abs(np.einsum('lpq,fpq->lfp',V,T.conj(),optimize=True))**2/E[:,None,:]/np.sum(abs(T)**2,2)
        all_.append(np.sum(-(q-1)*np.log(np.maximum(1-C,1e-9)),2))
    J=np.array(all_); np_=n//q; lv=J.mean(2); top=lv.max(0); g=(lv.sum(0)-top)/(len(J)-1)/np_; w=np.ones(41); g=np.convolve(g,w,'same')/np.convolve(np.ones(len(g)),w,'same'); g=np.array([g[max(0,i-60):i+61].max() for i in range(len(g))]); usual=np.maximum(1.,g*1.1); J=J/usual[None,:,None];      # at each moment, against the wrong replies then
    a,l,f=np.unravel_index(J.argmax(),J.shape); return min(1.,gamma.sf(J[a,l,f],np_)*cells),a,lags[l]/R,F[f]      # judged against how well the wrong replies fit
def faded(w,rng): v=paths.THROUGH['measured'](w,rng); return v/np.sqrt(np.mean(abs(v)**2))*10**(0/20)
def faded_true(key,secs,rng):
    """cut from a longer stretch, so that a short reply can land in a fade"""
    pre=rng.integers(0,8,int(rng.uniform(.5,4)*FS/30)); w=cpm.wave('8hs2',np.r_[pre,seq(key,secs),rng.integers(0,8,1100)]); v=faded(w,rng); a=len(pre)*30; return v[a:a+int(secs*FS)+160]
def one(job):
    secs,snr,foreign,mine,k=job; r=np.random.default_rng([k,int(secs*100),int(snr)+50,0 if foreign is None else int(foreign)+99]); keys=[(9000+k)*10+j for j in range(KINDS)]; n=int((secs+1.6)*FS); x=np.sqrt(FS/3000/2)*(r.normal(size=n)+1j*r.normal(size=n)); a=int(.7*FS)+int(r.uniform(-.45,.45)*FS)
    if mine: v=faded_true(keys[k%KINDS],secs,r); x[a:a+len(v)]+=10**(snr/20)*v*np.exp(2j*np.pi*r.uniform(-9,9)*np.arange(len(v))/FS)
    if foreign is not None: v=faded_true(777000+k,secs,r); b=int(.7*FS)+int(r.uniform(-.45,.45)*FS); x[b:b+len(v)]+=10**((snr+foreign)/20)*v
    p,which,_,_=stat(x,keys,secs,.7); return p,which==k%KINDS
def data(job):
    """only somebody's ordinary message on the air, or nothing"""
    k,snr=job; r=np.random.default_rng([k,5]); n=int(1.1*FS); x=np.sqrt(FS/3000/2)*(r.normal(size=n)+1j*r.normal(size=n)); 
    if snr is not None: m=cpm.Cpm(32,8.); v=faded(m.send(r.bytes(32)),r); b=int(r.uniform(0,6)*FS); x+=10**(snr/20)*v[b:b+n]
    return stat(x,[(9000+k)*10+j for j in range(KINDS)],.5,.2)[0]
if __name__=='__main__':
    with ProcessPoolExecutor(6) as P:
        N=100; f=lambda q: round(100*np.mean([p<1e-6 and ok for p,ok in q])); print('reply may start anywhere in 0.9 s, +-9 Hz: heard, %'); print('secs  '+''.join(f'{s:>7} dB' for s in (-15,-12,-9,-6)))
        for secs in (.5,1.,2.): print(f'{secs:4}  '+''.join(f'{f(P.map(one,[(secs,s,None,True,k) for k in range(N)],chunksize=5)):10}' for s in (-15,-12,-9,-6)),flush=True)
        q=np.array([p for p,_ in P.map(one,[(.5,0,g,False,k) for g in (0,10,20) for k in range(2000)],chunksize=10)]); print("stranger's reply only, 6000 pauses: smallest %.0e, share under 1e-1,1e-2,1e-3:"%q.min(),[float(np.mean(q<t)) for t in (.1,.01,.001)])
