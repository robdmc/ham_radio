from expC import *
rng=np.random.default_rng(3); N0=S(7); nz=noise(FS*20,rng,'typical'); nz/=np.sqrt(np.median(abs(nz)**2)/np.log(2)); I=interference(20,rng,N0)
def lvl(x,bw=3000): return N0+10*np.log10(np.mean(abs(x)**2)*FS/FS)
print("noise floor S7 =",N0,"; average incl crashes %.1f dBm in 3 kHz"%(N0+10*np.log10(np.mean(abs(nz)**2))))
for nm,x in (("noise",nz),("noise+qrm",nz+I)):
    p=np.fft.fftshift(np.mean(abs(np.fft.fft(x[:len(x)//256*256].reshape(-1,256),axis=1))**2,0))/256; f=np.fft.fftshift(np.fft.fftfreq(256,1/FS)); b=abs(f)<50000
    d=N0+10*np.log10(p[b]*500/3000)     # dBm per 500 Hz
    print(nm,"dBm/500Hz: min %.0f median %.0f max %.0f; channels >6 dB over quiet: %.0f%%"%(d.min(),np.median(d),d.max(),100*np.mean(d>N0+10*np.log10(np.mean(abs(nz)**2)/6)+6)))
