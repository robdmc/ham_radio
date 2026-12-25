"""usage: m.py lib mode name task"""
import sys, ctypes as C, numpy as np, json
from multiprocessing import Pool
from scipy.signal import welch
lib,mode,name,task=sys.argv[1],int(sys.argv[2]),sys.argv[3],sys.argv[4]
L=C.CDLL(lib); L.freedv_open.restype=C.c_void_p; V=C.c_void_p
for n,a in dict(close=[V],rawdatacomptx=[V,V,C.c_char_p],rawdatapreamblecomptx=[V,V],rawdatapostamblecomptx=[V,V],rawdatarx=[V,V,V],nin=[V],set_frames_per_burst=[V,C.c_int],get_bits_per_modem_frame=[V],get_n_tx_modem_samples=[V],get_n_tx_preamble_modem_samples=[V],get_n_tx_postamble_modem_samples=[V]).items(): getattr(L,"freedv_"+n).argtypes=a
L.freedv_gen_crc16.restype=C.c_ushort; L.freedv_gen_crc16.argtypes=[C.c_char_p,C.c_int]
F=8000; T=L.freedv_open(mode); NB=L.freedv_get_bits_per_modem_frame(T)//8; NPR=L.freedv_get_n_tx_preamble_modem_samples(T); ND=L.freedv_get_n_tx_modem_samples(T); NPO=L.freedv_get_n_tx_postamble_modem_samples(T); N=NPR+ND+NPO
def crc(b): c=L.freedv_gen_crc16(b,NB-2); return bytes([c>>8,c&255])
def tx(p):
    o=np.zeros(N+4000,np.complex64); a=o.ctypes.data; L.freedv_rawdatapreamblecomptx(T,a); L.freedv_rawdatacomptx(T,a+8*NPR,p+crc(p)); L.freedv_rawdatapostamblecomptx(T,a+8*(NPR+ND)); return o[:N]
def rapp(x,backoff,p=2):       # solid-state PA: peak of waveform sits `backoff` dB below saturation
    s=abs(x).max()*10**(backoff/20); return x/(1+(abs(x)/s)**(2*p))**(1/(2*p))
def bw(x):
    x=x*np.exp(-2j*np.pi*1500*np.arange(len(x))/F); f,p=welch(x,F,nperseg=2048,window='blackmanharris',return_onesided=False); o=np.argsort(f); f,p=f[o],p[o]
    k=f[p>p[abs(f)<90].mean()*10**-2.6]; c=np.cumsum(p)/p.sum(); e=10**-2.6/(1+10**-2.6); return round(k.max()-k.min()),round(np.interp(1-e/2,c,f)-np.interp(e/2,c,f))
def fade(x,rng,delay=.002,spread=1.):
    d=int(delay*F); n=len(x)+d; y=np.zeros(n,complex); M=1<<int(np.ceil(np.log2(n*4))); f=np.fft.fftfreq(M,1/F); H=np.exp(-f**2/(4*(spread/2)**2)); q=np.flatnonzero(H>1e-6)
    for k in (0,d):
        S=np.zeros(M,complex); S[q]=(rng.normal(size=len(q))+1j*rng.normal(size=len(q)))*H[q]; g=np.fft.ifft(S)*M/np.sqrt(2*np.sum(H**2)); y[k:k+len(x)]+=g[k:k+len(x)]*x/np.sqrt(2)
    return y
def static(n,rng):             # same 'typical' crash model as wb.py, steady floor = 1
    R=2000; m=n*R//F+2; g=np.ones(m)
    for t in rng.uniform(0,m,rng.poisson(1.2*m/R)).astype(int):
        for _ in range(1+rng.poisson(2)):
            u=t+int(rng.exponential(.04)*R); tau=rng.uniform(.005,.04)*R; k=np.arange(int(8*tau)); k=k[u+k<m]; g[u+k]+=10**(rng.normal(17,6)/10)*np.exp(-k/tau)
    return np.interp(np.arange(n)*R/F,np.arange(m),g)
def dec(y,p):
    y=np.concatenate([y/y.std()*3000,np.zeros(2*F)]).clip(-32000,32000).astype(np.int16); r=L.freedv_open(mode); L.freedv_set_frames_per_burst(r,1); b=C.create_string_buffer(8192); q=0; ok=False
    while q+(k:=L.freedv_nin(r))<=len(y):
        z=L.freedv_rawdatarx(r,b,y.ctypes.data+2*q); q+=k
        if z>=NB and b.raw[:NB-2]==p: ok=True; break
    L.freedv_close(r); return ok
def one(a):
    kind,snr,seed=a; rng=np.random.default_rng(seed); p=rng.bytes(NB-2); x=tx(p); x=x/np.sqrt(np.mean(abs(x)**2)); x=fade(x,rng) if kind!='awgn' else x
    n=len(x)+int(.8*F); w=(rng.normal(size=n)+1j*rng.normal(size=n))/np.sqrt(2); g=static(n,rng) if kind=='static' else np.ones(n); y=w*np.sqrt(g); i=int(.4*F)
    y[i:i+len(x)]+=x*np.sqrt(10**(snr/10)*3000/F)          # SNR in 3 kHz against steady floor
    Y=np.fft.fft(y); f=np.fft.fftfreq(n,1/F); Y[abs(f-1500)>400]=0; y=np.fft.ifft(Y)
    return dec(y.real,p) or (kind=='static' and dec((y*np.minimum(1,1.5/g)).real,p))
if task=="width":
    rng=np.random.default_rng(0); B=[tx(rng.bytes(NB-2)) for _ in range(30)]; X=np.concatenate(B); pk=[10*np.log10((abs(b)**2).max()/np.mean(abs(b)**2)) for b in B]
    print(json.dumps(dict(name=name,payload=NB-2,air_s=round(N/F,2),bps=round((NB-2)*8/(N/F)),papr=round(float(np.mean(pk)),1),width_ideal=bw(X),PA_6dB_backoff=bw(rapp(X,6)),PA_3dB=bw(rapp(X,3)),PA_0dB=bw(rapp(X,0)),PA_overdriven=bw(rapp(X,-3)))))
else:
    with Pool(2) as P:
        for kind,S in (('awgn',(-8,-6,-4,-2,0)),('fade',(-6,-4,-2,0,2,4)),('static',(0,3,6,9,12))):
            print(name,kind," ".join(f"{s:+d}dB:{sum(P.map(one,[(kind,s,1000+j) for j in range(200)]))/2:.0f}%" for s in S),flush=True)
