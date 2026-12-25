s=open('/home/claude/six/diag2.py').read(); s=s[:s.index("with Pool(2)")]; exec(s)
L.freedv_get_rx_status.argtypes=[V]
import collections
def r3(j):
    rng=np.random.default_rng(20000+j); p=rng.bytes(NB-2); x=tx(p); x=x/np.sqrt(np.mean(abs(x)**2)); x=fade(x,rng)
    n=len(x)+int(.8*F); y=(rng.normal(size=n)+1j*rng.normal(size=n))/np.sqrt(2); i=int(.4*F); y[i:i+len(x)]+=x*np.sqrt(10/8*3)
    Y=np.fft.fft(y); f=np.fft.fftfreq(n,1/F); Y[abs(f-1500)>400]=0; y=np.fft.ifft(Y).real
    y=np.concatenate([y/y.std()*3000,np.zeros(2*F)]).clip(-32000,32000).astype(np.int16); r=L.freedv_open(mode); L.freedv_set_frames_per_burst(r,1); b=C.create_string_buffer(8192); q=0; H=[]; ok=0
    while q+(k:=L.freedv_nin(r))<=len(y):
        z=L.freedv_rawdatarx(r,b,y.ctypes.data+2*q); q+=k; H.append((q/F,L.freedv_get_rx_status(r)))
        if z>=NB and b.raw[:NB-2]==p: ok=1; break
    L.freedv_close(r)
    if ok: return "ok"
    sy=[t for t,v in H if v&2]; er=any(v&8 for t,v in H)
    if not sy: return "never synced"
    return ("full-length sync, " if max(sy)-min(sy)>.8*ND/F else "lost sync early, ")+("bad data" if er else "no packet")
with Pool(2) as P: print(label,"+10 dB, 600:",dict(collections.Counter(P.map(r3,range(600)))),flush=True)
