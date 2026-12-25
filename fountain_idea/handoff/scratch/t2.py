from wb import *
rng=np.random.default_rng(2)
def direct(x,mode,fpb=1,setfpb=True,tail=8000):
    y=np.concatenate([np.zeros(2000),x*np.exp(2j*np.pi*1500*np.arange(len(x))/F8),np.zeros(tail)])*3000
    y=(y+ (rng.normal(size=len(y))+1j*rng.normal(size=len(y)))*3000*.1).astype(np.complex64)
    rx=L.freedv_open(12); 
    if setfpb: L.freedv_set_frames_per_burst(rx,1)
    buf=C.create_string_buffer(4096);p=0;ev=[]
    while True:
        k=L.freedv_nin(rx)
        if p+k>len(y):break
        if mode=='c': r=L.freedv_rawdatacomprx(rx,buf,y[p:p+k].copy().ctypes.data)
        else: r=L.freedv_rawdatarx(C.c_void_p(rx),buf,(y[p:p+k].real).astype(np.int16).copy().ctypes.data_as(C.c_void_p))
        p+=k
        if r: ev.append((r,crc(buf.raw[:126])==buf.raw[126:128]))
    L.freedv_close(rx);return ev
for mode in 'cr':
  for sf_ in (True,False):
    ok=0
    for i in range(20):
        ev=direct(modulate(pay(rng)),mode,setfpb=sf_); ok+=any(e[1] for e in ev)
    print(mode,sf_,ok,"/20",ev)
