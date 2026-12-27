"""Group words by the company they keep: 14,000 commonest words -> 250 families, from their neighbours one and two words away."""
import re,collections,numpy as np,random
from scipy.sparse import coo_matrix
from sklearn.utils.extmath import randomized_svd
from sklearn.cluster import MiniBatchKMeans
docs=open('train.txt').read().split('\1'); random.Random(0).shuffle(docs); t='\n'.join(docs[len(docs)//12:]).lower(); w=re.findall(r"[a-z0-9']+|[.\n\0]",t); c=collections.Counter(x for x in w if x not in '.\n\0'); V=[x for x,n in c.most_common(14000) if n>=8]; I={x:i for i,x in enumerate(V)}; F={x:i for i,x in enumerate(['.','\n']+V[:2500])}
a=np.array([I.get(x,-1) for x in w]); f=np.array([F.get('\n' if x=='\0' else x,-1) for x in w]); M=[]
for d in (-2,-1,1,2):
    s=np.roll(f,-d); k=(a>=0)&(s>=0); m=coo_matrix((np.ones(k.sum()),(a[k],s[k])),(len(V),len(F))).tocsr(); r=np.asarray(m.sum(1)).ravel()+1; q=(np.asarray(m.sum(0)).ravel()+1)**.75; m=m.tocoo(); v=np.log(m.data*q.sum()/(r[m.row]*q[m.col])); g=v>0; M.append(coo_matrix((v[g],(m.row[g],m.col[g])),m.shape))
from scipy.sparse import hstack
U,s,_=randomized_svd(hstack(M).tocsr(),100,random_state=0); X=U*s**.5; X/=np.linalg.norm(X,axis=1,keepdims=True)+1e-9; L=MiniBatchKMeans(250,random_state=0,n_init=3,batch_size=4096).fit_predict(X)
np.savez('classes.npz',words=np.array(V),label=L); print(len(V))
for x in ('monday','antenna','watts','thanks','london','icom','dipole','is'):
    if x in I: print(x,':',' '.join([V[i] for i in np.flatnonzero(L==L[I[x]])][:14]))
