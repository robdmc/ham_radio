# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["smaz-py3", "unishox2-py3", "tokenizers<0.23"]
# ///
"""Other recommended compressors on test.json: SMAZ, Unishox2, trained word pieces (BPE) + arithmetic coding (size calculated, no coder built), and BPE with callsigns and locators packed separately. Shoco would not build. Run from explore/squeeze after classic.py: uv run trial/rivals.py"""
import json,math,re,collections,sys
from concurrent.futures import ProcessPoolExecutor
D=json.load(open('test.json')); Q=D['qso']; T=[('contact',m,s) for s in Q for m in Q[s]]+[('line',m,'') for m in D['chat']]+[('page',m,'') for m in D['pages']]
CALL=re.compile(r'\b(?=[A-Z0-9]*[0-9][A-Z])(?:[A-Z]{1,2}|[0-9][A-Z]|[A-Z][0-9])[0-9][A-Z]{1,4}\b'); GRID=re.compile(r'\b[A-R]{2}[0-9]{2}(?:[a-xA-X]{2})?\b')
def lib():
    import smaz,unishox2; R=[]
    for k,m,s in T:
        r={}; c=smaz.compress(m); assert smaz.decompress(c)==m; r['SMAZ']=len(c); c,n=unishox2.compress(m); assert unishox2.decompress(c,n)==m; r['Unishox2']=len(c)
        R.append(r)
    return R
def bpe(s,V):
    """word pieces learned from ham text plus the other sources' contacts; coded by how often each piece follows the last (falling back to how common it is)"""
    from tokenizers import Tokenizer,models,trainers,pre_tokenizers
    ham=open('train.txt').read().replace('\0','\n').split('\1'); oth=[m for o in Q if o!=s for m in Q[o]] if s else []; out={}
    for hyb in (0,1):
        P=(lambda t:GRID.sub('\x02',CALL.sub('\x03',t))) if hyb else (lambda t:t)
        k=Tokenizer(models.BPE()); k.pre_tokenizer=pre_tokenizers.Split(__import__('tokenizers').Regex(r' ?[^\s]+|\s'),'isolated'); al=[chr(c) for c in range(32,127)]+['\n','\x02','\x03']
        k.train_from_iterator([P(x) for x in ham[::3]]+[P(x) for x in oth]*150,trainers.BpeTrainer(vocab_size=V,initial_alphabet=al,show_progress=False)); N=k.get_vocab_size(); E=N
        def count(texts):
            u=collections.Counter(); b=collections.defaultdict(collections.Counter)
            for e in k.encode_batch([P(x) for x in texts]):
                p=E
                for i in e.ids+[E]: u[i]+=1; b[p][i]+=1; p=i
            return u,b,sum(u.values())
        A=count([l for d in ham for l in d.split('\n') if l]); B=count(oth) if oth else None
        def pr(C,p,i): u,b,n=C; q=(u[i]+.1)/(n+.1*(N+1)); c=b.get(p); 
        def prob(C,p,i):
            u,b,n=C; q=(u[i]+.05)/(n+.05*(N+1)); c=b.get(p)
            if c: t=sum(c.values()); d=len(c); q=(c[i]+d*q)/(t+d)
            return q
        for kind,m,o in T:
            if o!=s: continue
            x=P(m); bits=28*x.count('\x03')+15*x.count('\x02') if hyb else 0; p=E
            for i in k.encode(x).ids+[E]: q=prob(A,p,i); q=.3*q+.7*prob(B,p,i) if B else q; bits-=math.log2(q); p=i
            out[(kind,m,o,hyb)]=math.ceil((bits+1)/8)
    return out
if __name__=='__main__':
    R=lib(); print({n:sum(r.get(n,0) for r in R) for n in R[0]},flush=True)
    for V in (2000,8000):
        with ProcessPoolExecutor(4) as X: 
            for o in X.map(bpe,list(Q)+[''],[V]*12):
                for r,(k,m,s) in zip(R,T):
                    for h in (0,1):
                        if (k,m,s,h) in o: r[('BPE %d'%V)+(' + packed callsigns' if h else '')]=o[(k,m,s,h)]
    C=json.load(open('classic.json')); 
    C=[c for c in C if c[0]!='ten pages']; assert [c[1] for c in C]==[len(t[1]) for t in T]
    for i,r in enumerate(R):
        r['plain text']=len(T[i][1]); r['Huffman']=C[i][3]['letter codes (Huffman)']; r['JSC (JS8Call)']=C[i][3]['JS8Call word table']; r['PPMd, pre-trained']=C[i][3]['PPMd, pre-trained']
    json.dump([[*t,r] for t,r in zip(T,R)],open('rivals.json','w'))
    def air(b):
        t=b//96*4.0; b%=96; return t+(0 if b==0 else .7 if b<=12 else 1.1 if b<=24 else 2.0 if b<=48 else 4.0)
    G={'contact':[i for i,t in enumerate(T) if t[0]=='contact'],'line':[i for i,t in enumerate(T) if t[0]=='line'],'short<=40':[i for i,t in enumerate(T) if len(t[1])<=40],'page':[i for i,t in enumerate(T) if t[0]=='page']}
    print({g:(len(v),round(sum(len(T[i][1]) for i in v)/len(v))) for g,v in G.items()}); print(f'{"":32}'+''.join(f'{g:>26}' for g in G)); 
    for n in ('plain text','SMAZ','Unishox2','Huffman','JSC (JS8Call)','BPE 2000','BPE 2000 + packed callsigns','BPE 8000','BPE 8000 + packed callsigns','PPMd, pre-trained'):
        o=f'{n:32}'
        for g,v in G.items():
            w=[i for i in v if n in R[i]]
            o+=f'{8*sum(R[i][n] for i in w)/sum(len(T[i][1]) for i in w):8.2f} {sum(R[i][n] for i in w)/len(w):7.1f}B {sum(air(R[i][n]) for i in w)/len(w):6.2f}s' if w else ' '*26
        print(o)
