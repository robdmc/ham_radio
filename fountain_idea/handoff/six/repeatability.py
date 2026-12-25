s=open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'m.py')).read(); s=s[:s.index('if task=="width"')]; exec(s)
import hashlib
def mk(seed,snr=0):
    rng=np.random.default_rng(seed); p=rng.bytes(NB-2); x=tx(p); h=hashlib.md5(x.tobytes()).hexdigest()[:6]; x=x/np.sqrt(np.mean(abs(x)**2)); x=fade(x,rng)
    n=len(x)+int(.8*F); w=(rng.normal(size=n)+1j*rng.normal(size=n))/np.sqrt(2); g=static(n,rng); y=w*np.sqrt(g); i=int(.4*F); y[i:i+len(x)]+=x*np.sqrt(10**(snr/10)*3000/F)
    Y=np.fft.fft(y); f=np.fft.fftfreq(n,1/F); Y[abs(f-1500)>400]=0; y=np.fft.ifft(Y); return (y*np.minimum(1,1.5/g)).real,y.real,p,h
A=[mk(90000+j) for j in range(60)]; B=[mk(90000+j) for j in range(60)]
print(name,"tx differs on repeat:",sum(a[3]!=b[3] for a,b in zip(A,B)),"/60")
R=[[dec(a[0],a[2]) for a in A] for _ in range(4)]; print("same input, 4 passes, decoded:",[sum(r) for r in R],"packets whose answer changed:",sum(len(set(c))>1 for c in zip(*R)))
q=[dec(a[1],a[2]) for a in A]; print("without blanker",sum(q))
