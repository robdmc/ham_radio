import numpy as np,pred2 as p,random,sys,time,os
from concurrent.futures import ProcessPoolExecutor
BITS=23; fam=p.families('classes.npz'); docs=open('train.txt').read().split('\1'); random.Random(0).shuffle(docs); n=len(docs)//12; J=lambda v:p.arr('\1'.join('\0'+d+'\0' for d in v))
def counts(fold):
    f=f'c{fold}.npy'
    if not os.path.exists(f):
        S=[np.zeros((p.NC,1<<BITS),d) for d in (np.uint16,np.uint8,np.uint8)]; p.count(J(docs[n:]),*S,BITS,*fam,fold); low=S[1].astype(np.int16)+S[2]<16
        for a,k in zip(S,'abc'): a[low]=0; np.save(f'c{fold}{k}.npy',a)
        open(f,'w').write('x')
def go(j):
    name,opt=j; f=8 if opt&8 else 0; S=(*[np.load(f'c{f}{k}.npy') for k in 'abc'],np.uint64((1<<BITS)-1)); h=J(docs[:n]); cut=len(h)*4//5; W=p.start_weights(); T=p.fresh(); c=np.zeros(len(h)); o=[]
    for lr,a,b in ((.015,0,cut//3),(.006,0,cut),(.003,cut,len(h))): c[:]=0; p.run(h[a:b],1,S,T,W,lr,True,np.zeros(0,np.uint8),c,*fam,opt); o.append(c.sum()/(b-a))
    print(f'{name:34} {o[-1]:.4f} bits/char on validation',flush=True); return name,o[-1]
if __name__=='__main__':
    t=time.time(); counts(0); counts(8); print('counted',time.time()-t,flush=True)
    A=dict(learned=1,layer2=2,sse=4,newline=8,families=16,endings=32); jobs=[('none',0),('all',63)]+[('only '+k,v) for k,v in A.items()]+[('all but '+k,63-v) for k,v in A.items()]
    with ProcessPoolExecutor(6) as X: list(X.map(go,jobs))
    print(time.time()-t)
