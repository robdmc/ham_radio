from wb import *; from multiprocessing import Pool
def one(a):
    sp,d,seed=a; rng=np.random.default_rng(seed); ok=0
    n=int((TPK+1.2)*F8); x=(rng.standard_normal(n)+1j*rng.standard_normal(n))*np.sqrt(8000/3000/2)
    P=pay(rng)
    for k in ([0] if sp==0 else [-1,0,1]):
        p=P if k==0 else pay(rng); y=fade(modulate(p),rng)*10**((12+(d if k else 0))/20); i=int(.4*F8); x[i:i+len(y)]+=y*np.exp(2j*np.pi*k*sp*np.arange(len(y))/F8)
    X=sf.fft(x); f=np.fft.fftfreq(n,1/F8); X[abs(f)>330]=0; y=(sf.ifft(X)*np.exp(2j*np.pi*1500*np.arange(n)/F8)).real
    y=np.concatenate([y/y.std()*3000,np.zeros(F8)]).clip(-32000,32000).astype(np.int16); rx=L.freedv_open(12); L.freedv_set_frames_per_burst(rx,1); b=C.create_string_buffer(4096); q=0
    while q+(k:=L.freedv_nin(rx))<=len(y):
        r=L.freedv_rawdatarx(rx,b,y.ctypes.data+2*q); q+=k
        if r>=128 and b.raw[:126]==P: ok=1
    L.freedv_close(rx); return ok
with Pool(2) as p:
    for sp,d in ((0,0),(500,0),(500,10),(600,0),(600,10),(700,10),(1000,10)): print("spacing",sp,"neighbors +%d dB"%d,sum(p.map(one,[(sp,d,s) for s in range(100)])),"/100",flush=True)
