import numpy as np
from scipy.signal import welch, firwin
F=8000; N=128; CP=48; rng=np.random.default_rng(0)   # 16 ms symbol, 6 ms guard, 62.5 Hz carriers (DATAC3 numerology)
def ofdm(nc,ns=6000):
    d=(rng.choice([-1,1],(ns,nc))+1j*rng.choice([-1,1],(ns,nc)))/np.sqrt(2); f=(np.arange(nc)-(nc-1)/2)*62.5
    t=np.arange(-CP,N)/F; E=np.exp(2j*np.pi*f[:,None]*t); return d,(d@E).ravel(),f
def bw(x):
    f,p=welch(x,F,nperseg=4096,window='blackmanharris',return_onesided=False); o=np.argsort(f); f,p=f[o],p[o]
    ref=p[abs(f)<120].mean(); k=f[p>ref*10**-2.6]; psd=k.max()-k.min()
    c=np.cumsum(p)/p.sum(); e=10**-2.6/(1+10**-2.6); pw=np.interp(1-e/2,c,f)-np.interp(e/2,c,f); return psd,pw
def clip(x,papr_db):
    if papr_db is None: return x
    m=np.sqrt(np.mean(abs(x)**2))*10**(papr_db/20); return x*np.minimum(1,m/np.maximum(abs(x),1e-9))
print("carriers taps(ms) | -26 dB PSD width | width holding all but -26 dB of power | self-noise dB, guard left for 2 ms echo")
for nc in (9,8,7,6):
    d,x,f=ofdm(nc)
    for ms in (0,8,12,16):
        y=clip(x,5)
        if ms:
            L=int(ms*8)+1; best=None
            h=firwin(L,nc*62.5/2+25,fs=F,window=('kaiser',4.0)); y=np.convolve(y,h,'same')
        t=np.arange(N)/F; R=y.reshape(-1,CP+N)
        # sample window starts 3 ms into the guard so filter ringing + 2 ms echo share it
        s=24; W=R[:,CP-s:CP-s+N]; H=np.exp(-2j*np.pi*f[:,None]*(np.arange(-s,N-s)/F)); r=(W@H.T)/N
        g=(r*d.conj()).mean(0); ev=10*np.log10(np.mean(abs(r/g-d)**2)); a,b=bw(y); print(f"{nc} {ms:3d} ms | {a:5.0f} Hz | {b:5.0f} Hz | {ev:5.1f}")
UW=40
for nc in (9,8,7,6):
    fr=int(np.ceil((2048+UW)/(8*nc))); T=fr*5*.022; print(nc,"carriers: data %.2f s, on-air %.2f s, %.0f bit/s, power per carrier %+.1f dB"%(T,T+.22,1024/T,10*np.log10(9/nc)))
