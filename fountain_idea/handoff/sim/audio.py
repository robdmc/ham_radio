from expC import *; from scipy.io import wavfile; import subprocess
rng=np.random.default_rng(42); DUR=46; n=DUR*F8; N0=S(7)
# complex 8 kHz stream = USB audio passband; power 1 = noise floor in 8 kHz
nz=noise(DUR*FS,rng,'typical'); e=static_env(n*16,rng,'typical')[::16][:n]; e=e/np.median(e)
x=(rng.standard_normal(n)+1j*rng.standard_normal(n))/np.sqrt(2)*e
amp=lambda dBm: np.sqrt(10**((dBm-N0)/10)*3000/F8)
log=[]
def put(sig,t,fc,dBm,fd=True):
    y=fade(sig,rng)[:len(sig)] if fd else sig; i=int(t*F8); y=y[:n-i]; x[i:i+len(y)]+=amp(dBm)*y*np.exp(2j*np.pi*fc*np.arange(len(y))/F8)
def pkt(t,fc,dBm,nm):
    p=pay(rng); put(modulate(p),t,fc,dBm); log.append((t,fc,nm,p))
pkt(5,1500,S(9,10),"S9+10"); pkt(11,1500,S(9),"S9"); pkt(17,1500,S(8),"S8")
for k in range(2):
    for i,(fc,l,nm) in enumerate(((550,S(9),"S9"),(1200,S(9,10),"S9+10"),(1850,S(9),"S9"),(2500,S(9,5),"S9+5"))): pkt(23+k*3.75,fc,l,nm)
c=cw(14,rng); put(c.astype(complex),32,700,S(9)); c=cw(14,rng); put(c.astype(complex),32,2300,S(9,6))
v=ssb(14,rng,0); put(v,32,4000,S(9,10))            # LSB voice nearby, heard inverted in a USB passband
pkt(34,1500,S(9,10),"S9+10 + QRM"); pkt(40,1500,S(9),"S9 + QRM")
a=np.convolve(x,firwin(301,[250,2850],pass_zero=False,fs=F8),'same').real
# decode check from the audio itself, per 500 Hz channel (before AGC)
for t,fc,nm,p in log:
  res=[]
  for bl in (0,1):
    i=int((t-.25)*F8); seg=hilbert(a)[i:i+int((TPK+.6)*F8)]; Y=sf.fft(seg*np.exp(-2j*np.pi*fc*np.arange(len(seg))/F8)); f=np.fft.fftfreq(len(seg),1/F8); Y[abs(f)>330]=0
    W=np.minimum(1,1.5/e[i:i+len(seg)]**2) if bl else 1    # static level a wideband SDR would measure
    y=(sf.ifft(Y)*W*np.exp(2j*np.pi*1500*np.arange(len(seg))/F8)).real; y=np.concatenate([y/y.std()*3000,np.zeros(F8)]).clip(-32000,32000).astype(np.int16)
    rx=L.freedv_open(12); L.freedv_set_frames_per_burst(rx,1); b=C.create_string_buffer(4096); q=0; ok=False
    while q+(k:=L.freedv_nin(rx))<=len(y):
        r=L.freedv_rawdatarx(rx,b,y.ctypes.data+2*q); q+=k
        if r>=128 and b.raw[:126]==p: ok=True
    L.freedv_close(rx); res.append('decoded' if ok else 'lost')
  print(f"{t:5.2f}s {fc} Hz {nm}: radio audio {res[0]}, with blanker {res[1]}")
# receiver AGC: fast attack, ~0.5 s decay
g=np.empty(n); lv=a[:F8].std()*2; 
for i,m in enumerate(abs(a)): lv=m if m>lv else max(lv*(1-1/(.5*F8)), .5*np.std(a[:F8])); g[i]=lv
o=a/(g**.7); fi=int(.3*F8); o[:fi]*=np.linspace(0,1,fi); o[-fi:]*=np.linspace(1,0,fi); o=o/np.quantile(abs(o),.9995)*.7
o=resample_poly(o.clip(-.95,.95),6,1).clip(-.98,.98); wavfile.write("datac3_40m_demo.wav",48000,(o*32767).astype(np.int16))
subprocess.run("ffmpeg -y -loglevel error -i datac3_40m_demo.wav -b:a 160k datac3_40m_demo.mp3; true",shell=True)
print("rms per segment",[round(float(o[a_*48000:b_*48000].std()),3) for a_,b_ in ((1,4),(5,8),(11,14),(17,20),(23,30),(33,45))])
