"""Rob's idea, item 10: one block of T seconds, phase = sum of a_k * step * f_k(t). Phase known. Ceiling per second when the 26 dB width is 500 Hz.
basis sin: f_k = sin(pi k t/T) (zero at both ends, so blocks join smoothly); walsh-like smooth steps: overlapping raised-cosine ramps (which is what gliding tones are)."""
import numpy as np, itertools, sys
from concurrent.futures import ProcessPoolExecutor
SN=(-6,0,6,10); F=-np.log((np.arange(12)+.5)/12)
def one(job):
    K,levels,amp=job; N=16*K; t=(np.arange(N)+.5)/N; B=np.array([np.sin(np.pi*k*t) for k in range(1,K+1)]); A=np.array(list(itertools.product(levels,repeat=K)),float); r=np.random.default_rng(0)
    W=np.exp(1j*amp*(A@B)); n=4000; z=W[r.integers(0,len(W),n)].ravel(); L=16*N; w=np.hanning(L); P=sum(abs(np.fft.fft(z[i:i+L]*w))**2 for i in range(0,len(z)-L,L//2)); f=np.fft.fftfreq(L,1/N); P=(P+P[-np.arange(L)])/2; o=np.argsort(abs(f)); a,p=abs(f[o]),P[o]; c=np.cumsum(p); out=np.r_[np.maximum.accumulate(p[::-1])[::-1][1:],0]
    # a pure carrier left in the signal is a line; keep it in the count, as it is real power
    ok=np.flatnonzero(out<=c/np.arange(1,L+1)*10**-2.6); wid=2*a[ok[0]]; rate=500/wid; res=[]
    for s in SN:
        tot=0
        for g in F:
            es=10**(s/10)*3000/rate*g; m=r.integers(0,len(W),250); y=np.sqrt(es/N)*W[m]+(r.normal(size=(250,N))+1j*r.normal(size=(250,N)))*np.sqrt(.5); met=2*np.sqrt(es/N)*(y@W.conj().T).real; d=met-met[np.arange(250),m][:,None]; mx=d.max(1); tot+=np.log2(len(W))-np.mean(mx+np.log(np.exp(d-mx[:,None]).sum(1)))/np.log(2)
        res.append(rate*max(0,tot/len(F)))
    return K,levels,amp,wid,res
if __name__=='__main__':
    J=[(K,l,a) for K,l in ((2,(-1,1)),(4,(-1,1)),(6,(-1,1)),(8,(-1,1)),(3,(-3,-1,1,3)),(4,(-3,-1,1,3)),(4,(0,1)),(6,(0,1)),(8,(0,1)),(5,(-1,0,1)),(3,(-7,-5,-3,-1,1,3,5,7))) for a in ((.4,.7,1.,1.4,2.) if max(l)<3 else (.2,.35,.5,.7) if max(l)<7 else (.1,.15,.25))]
    with ProcessPoolExecutor(3) as p: R=list(p.map(one,J))
    print('functions, values, step (rad), width x T, bit/s at',SN)
    for r in sorted(R,key=lambda r:-r[4][1])[:14]: print(r[0],r[1],r[2],round(r[3],1),[round(v) for v in r[4]])
    print('best at -6:',max(R,key=lambda r:r[4][0])); print('best at 10:',max(R,key=lambda r:r[4][3])); print('best 0/1:',max((r for r in R if r[1]==(0,1)),key=lambda r:r[4][1]))
