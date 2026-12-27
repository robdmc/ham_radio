import numpy as np,pred2 as p,random,json,time,ablate as ab,sys
from concurrent.futures import ProcessPoolExecutor
D=json.load(open('test.json')); Q=D['qso']; big='\n\n'.join(D['pages'][1:11])
def build(opt):
    f=8 if opt&8 else 0; S=(*[np.load(f'c{f}{k}.npy') for k in 'abc'],np.uint64((1<<ab.BITS)-1)); h=ab.J(ab.docs[:ab.n]); cut=len(h)*4//5; W=p.start_weights(); T=p.fresh(); c=np.zeros(len(h))
    for lr,a,b in ((.015,0,cut//3),(.006,0,cut),(.003,cut,len(h))): c[:]=0; p.run(h[a:b],1,S,T,W,lr,True,np.zeros(0,np.uint8),c,*ab.fam,opt)
    if opt==54 or 1: print(opt,'validation',round(c.sum()/(b-a),4),'entries M',round((S[0]!=0).sum()/1e6,1),flush=True)
    return p.Model(S,W,ab.fam,opt)
# what a callbook would say about each sample's stations: callsign, name, town
BOOK=json.load(open('callbook.json'))      # {source: 'CALL NAME TOWN' lines}; kept out of git, real people
def rate(v): return round(8*sum(b for _,b in v)/sum(a for a,_ in v),2)
def prime(M,s,others):
    P=M.copy()
    for _ in range(2):
        for o in others:
            for m in Q[o]: P.read(m,.01)
    return P
def go(j):
    kind,arg=j; M=build(54 if kind!='alt' else 62); o={}; z=lambda P,m:(len(m),len(P.copy().send(m)))
    if kind in('main','alt'):
        o['cold']=rate([z(M,m) for s in Q for m in Q[s]]); pr={s:prime(M,s,[x for x in Q if x!=s]) for s in Q}; o['single']=rate([z(pr[s],m) for s in Q for m in Q[s]]); r=[];bk=[];cl=[];f0=[];f1=[]
        for s in Q:
            P=pr[s].copy(); B=pr[s].copy(); Bk=pr[s].copy(); Cl=pr[s].copy(); Bk.read(BOOK[s]); Cl.read('\n'.join(l.split()[0] for l in BOOK[s].split('\n')))
            for i,m in enumerate(Q[s]):
                c=P.send(m); r.append((len(m),len(c))); assert B.take(c)==m; bk.append((len(m),len(Bk.send(m)))); cl.append((len(m),len(Cl.send(m))))
        o['memory']=rate(r); o['memory + both callsigns known']=rate(cl); o['memory + callbook']=rate(bk); o['bytes']=(sum(b for _,b in r),sum(b for _,b in cl),sum(b for _,b in bk))
        o['chat']=rate([z(M,m) for m in D['chat']]); o['page']=rate([z(M,m) for m in D['pages']]); o['ten']=rate([z(M,big)])
    else:
        rng=random.Random(arg)
        for k in (0,1,2,4,7,10):
            a=[];b=[]
            for s in Q:
                P=prime(M,s,rng.sample([x for x in Q if x!=s],k)); a+=[z(P,m) for m in Q[s]]
                for m in Q[s]: b.append((len(m),len(P.send(m))))
            o[k]=(rate(a),rate(b))
    print(kind,arg,o,flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(5) as X: list(X.map(go,[('main',0),('alt',0),('curve',1),('curve',2),('curve',3)]))
