"""Our text compressor. It guesses the next bit from what followed the last 0-8 letters and the last few words, both in long training (fixed, in model.bin) and in this contact (remembered as it goes), and an arithmetic coder spends few bits where the guess was good.
Everything that decides the bytes is whole numbers, so any computer gets the same answer. plain.py is the same thing without numba; check.py holds both to fixed examples.

  M = pred.load(); code = M.send("CQ CQ DE K1ABC")      the other end: pred.load().take(code)
"""
import numpy as np, numba as nb, os, re, hashlib, unicodedata
NC=14      # kinds of context
SB=18      # this contact's memory: 2^SB places for each kind
XB=12      # evidence: 1.0 is 2^12
WB=20      # weights: 1.0 is 2^20
PB=16      # chances and learning rates: 1.0 is 2^16
VB=6       # a trained pattern is 16 bits: 10 to recognise it, 6 for what it says
BB=21      # 2^BB buckets of 4 patterns
RATE=262   # how fast it learns: .004
U=np.uint64
@nb.njit(cache=True,inline='always')
def mixh(a,b): 
    x=(a^(b+np.uint64(0x9E3779B97F4A7C15)))*np.uint64(0xBF58476D1CE4E5B9); x^=x>>np.uint64(29); x*=np.uint64(0x94D049BB133111EB); return x^(x>>np.uint64(32))
@nb.njit(cache=True,inline='always')
def cls(c):
    if 65<=c<=90: return 1
    if 97<=c<=122: return 2
    if 48<=c<=57: return 3
    if c==32: return 4
    if c==10: return 5
    if c<=1: return 6
    return 7
@nb.njit(cache=True)
def caller(t,i,who):
    """if a callsign ended just before the letter at i, its prefix and number (where that station is); else what it was"""
    U=np.uint64; low=lambda c: c+32 if 65<=c<=90 else c; word=lambda c: 97<=low(c)<=122 or 48<=c<=57
    if i<1 or t[i-1]<=1: return U(0)
    if word(t[i-1]) or i<5: return who
    a=i-1
    while a>0 and i-a<9 and word(t[a-1]): a-=1
    n=i-1-a; d=-1                                                  # letters or a digit, then the number, then 1-4 letters
    if n<4 or n>7: return who
    for j in (a+2,a+1):
        if 48<=t[j]<=57 and d<0: d=j
    if d<0 or i-1-d<2 or i-1-d>5 or (d==a+1 and t[a]<=57) or (t[a]<=57 and t[a+1]<=57): return who
    for j in range(d+1,i-1):
        if t[j]<=57: return who
    h=U(9)
    for j in range(a,d+1): h=mixh(h,U(low(t[j])))
    return h
@nb.njit(cache=True)
def ctx(t,i,H,who):
    """hashes for the letter at i, from what precedes it. Case is ignored here."""
    U=np.uint64; low=lambda c: c+32 if 65<=c<=90 else c
    h=U(0); H[0]=mixh(U(0),U(1000)); shape=U(7)
    for k in range(1,9):
        c=low(t[i-k]) if i>=k else 0
        h=mixh(h,U(c+1))
        if k<=6: H[k]=mixh(h,U(1000+k)); shape=mixh(shape,U(97 if 97<=c<=122 else 48 if 48<=c<=57 else c))
        if k==8: H[7]=mixh(h,U(1008))
    w=np.zeros(3,np.uint64); j=i-1
    for q in range(3):
        g=U(5)
        while j>=0 and (97<=low(t[j])<=122 or 48<=t[j]<=57 or t[j]==39): g=mixh(g,U(low(t[j]))); j-=1
        w[q]=g
        while j>=0 and not (97<=low(t[j])<=122 or 48<=t[j]<=57): 
            if t[j]<=1: j=-1; break
            j-=1
    H[8]=mixh(w[0],U(2000)); H[9]=mixh(mixh(w[0],w[1]),U(2001)); H[10]=mixh(mixh(mixh(w[0],w[1]),w[2]),U(2002)); H[11]=mixh(mixh(w[0],w[2]),U(2003)); H[12]=mixh(shape,U(2004)); H[13]=mixh(mixh(mixh(w[0],w[1]),who),U(2006))
@nb.njit(cache=True)
def ctxcase(t,i,H,G):
    """hashes for "is it a capital?", letter known"""
    U=np.uint64; a=cls(t[i-1]) if i>=1 else 6; b=cls(t[i-2]) if i>=2 else 6; c=cls(t[i-3]) if i>=3 else 6; r=0; n=0; j=i-1
    while j>=0 and n<6 and i-j<40:
        q=cls(t[j]); 
        if q==1 or q==2: r=r*2+(q==1); n+=1
        j-=1
    l=t[i]+32 if 65<=t[i]<=90 else t[i]; r=r+(1<<n)
    v=(U(a),U(a*8+b),U(a*64+b*8+c),mixh(U(r),U(a)),mixh(U(r),U(a*8+b)),mixh(U(l),U(a*8+b)),mixh(H[8],U(l*8+a)),mixh(H[9],U(l*8+a)),mixh(H[10],U(l*8+a)),mixh(H[3],U(l)),mixh(H[5],U(l)),mixh(U(r&7),U(a*8+b)),mixh(U(r),U(l)),mixh(H[13],U(l*8+a)))
    for k in range(NC): G[k]=mixh(v[k],U(3000+k))
@nb.njit(cache=True,inline='always')
def bump(C,A,Z,h,mask,y,fade):
    """count one more y (0 or 1) for pattern h. fade: when surprised, half forget the opposite"""
    j=h&mask; q=np.uint16((h>>U(48))|U(1)); m=j^U(1)
    if C[j]!=q:
        if C[m]==q: j=m
        else:
            if C[m]==0 or (C[j]!=0 and int(A[m])+int(Z[m])<int(A[j])+int(Z[j])): j=m
            if C[j]!=0 and int(A[j])+int(Z[j])>1 and (h>>U(40))&U(3): return
            C[j]=q; A[j]=0; Z[j]=0
    p,n=(int(Z[j]),int(A[j])) if y else (int(A[j]),int(Z[j]))
    if p==255: p=128; n=(n+1)//2
    if fade and n>1: n=(n+2)//2
    if y: Z[j]=p+1; A[j]=n
    else: A[j]=p+1; Z[j]=n
@nb.njit(cache=True,inline='always')
def bucket(a,z):
    """how much evidence: 0-7 by count, 8-15 if both 0 and 1 have been seen"""
    n=a+z; b=0 if n<=1 else 1 if n==2 else 2 if n<=4 else 3 if n<=8 else 4 if n<=16 else 5 if n<=48 else 6 if n<=150 else 7
    return b+(8 if a>0 and z>0 else 0)
@nb.njit(cache=True,inline='always')
def squash(u,SQ):
    """evidence to chance, by table and straight lines between"""
    u=min(49151,max(-49152,u))+49152; i=u>>6; f=u&63; return (int(SQ[i])*(64-f)+int(SQ[i+1])*f+32)>>6
@nb.njit(cache=True,inline='always')
def find(CELL,h):
    """what training says about pattern h: 1-63, or 0 if nothing"""
    b=(h>>U(1))&U((1<<BB)-1); c=h>>U(48+VB)
    for s in range(4):
        e=U(CELL[b,s])
        if e>>U(VB)==c and e&U(63): return np.int64(e&U(63))
    return 0
@nb.njit(cache=True)
def code(t,start,S,T,W,lr,mode,buf,cost,reset):
    """One loop for both ends. mode 0: only learn t[start:]. 1: also write it to buf. 2: read it back from buf into t, up to the closing \\0.
    Returns bytes written, or letters read. cost: bits spent on each letter, for reports only. reset: forget the contact at each \\1."""
    LN,SQ,XS,BS,CELL=S; C,A,Z=T; W1,W2=W; H=np.zeros(NC,U); G=np.zeros(NC,U); x=np.zeros(2*NC,np.int64); bk=np.zeros(2*NC,np.int64); mask=U((1<<SB)-1); lo=U(0); full=U(0xFFFFFFFF); hi=full; n=0; got=U(0); down=2*PB+XB-WB; half=1<<(down-1); lock=False; who=U(0)
    if mode==2:
        for q in range(4): got=(got<<U(8))|U(buf[n] if n<len(buf) else 0); n+=1
    for i in range(start,len(t)):
        if t[i]==1 and mode<2:
            if reset: C[:]=0; A[:]=0; Z[:]=0
            continue
        a=max(0,i-60); who=caller(t,i,who); ctx(t[a:i+1],i-a,H,who); c=t[i]; l=c+32 if 65<=c<=90 else c; node=1
        for b in range(6,-2,-1):                                   # seven bits of the letter, then: is it a capital?
            caps=b<0
            if caps:
                if mode==2: l=node-128; t[i]=l
                if lock or not 97<=l<=122: break
                ctxcase(t[a:i+1],i-a,H,G); y=int(c<97)
            else:
                y=(l>>b)&1
                for k in range(NC): G[k]=mixh(H[k],U(node))
            top=0; u=0; v=0; ev13=0
            kinds=NC if who else NC-1                              # the last kind of context is about where a caller is: no caller, no use
            x[NC-1]=0; bk[NC-1]=0; x[2*NC-1]=0; bk[2*NC-1]=0
            for k in range(kinds):
                e=find(CELL,G[k]); x[k]=XS[e]; bk[k]=BS[e]
                if k==13: ev13=e
                if e and k<=7: top=k
                j=G[k]&mask; q=np.uint16((G[k]>>U(48))|U(1)); x[NC+k]=0; bk[NC+k]=0
                if C[k,j]!=q: j^=U(1)
                if C[k,j]==q: n0=int(A[k,j]); n1=int(Z[k,j]); x[NC+k]=int(LN[n1])-int(LN[n0]); bk[NC+k]=bucket(n0,n1)
            s1=top+8*(1 if caps else 2 if ev13 else 0); s2=128 if caps else node                # weights are chosen by the longest pattern known, and by the place in the letter
            for k in range(2*NC): u+=int(W1[s1,k,bk[k]])*x[k]; v+=int(W2[s2,k,bk[k]])*x[k]
            u>>=WB; v>>=WB; p=min((1<<PB)-1,max(1,squash((u+v)>>1,SQ)))
            if mode:
                mid=lo+(hi-lo)//U(1<<PB)*U(p)
                if mode==2: y=int(got<=mid)
                if y: hi=mid
                else: lo=mid+U(1)
                while (lo^hi)<U(1<<24):
                    if mode==1: buf[n]=np.uint8(hi>>U(24))
                    else: got=((got<<U(8))&full)|U(buf[n] if n<len(buf) else 0)
                    n+=1; lo=(lo<<U(8))&full; hi=((hi<<U(8))&full)|U(255)
            if mode<2: cost[i]-=np.log2(p/65536 if y else 1-p/65536)
            e1=((y<<PB)-squash(u,SQ))*lr; e2=((y<<PB)-squash(v,SQ))*lr
            for k in range(2*NC): W1[s1,k,bk[k]]+=(e1*x[k]+half)>>down; W2[s2,k,bk[k]]+=(e2*x[k]+half)>>down
            for k in range(kinds): bump(C[k],A[k],Z[k],G[k],mask,y,1)
            if caps: t[i]=l-32*y
            node=node*2+y
        lock=t[i]==2 or t[i]==3 or (lock and t[i]!=0)
        if mode==2 and t[i]==0: return i-start
    if mode==1:                                                    # shortest ending inside [lo, hi]; missing bytes are read as zeros
        for m in range(5):
            k=U(32-8*m); e=((lo+((U(1)<<k)-U(1)))>>k)<<k
            if lo<=e<=hi:
                for q in range(m): buf[n]=np.uint8((e>>U(24-8*q))&U(255)); n+=1
                break
        while n and buf[n-1]==0: n-=1
    return n
def arr(s): return np.frombuffer(s.encode('latin1'),np.uint8).astype(np.int64)
def fresh(): return tuple(np.zeros((NC,1<<SB),d) for d in (np.uint16,np.uint8,np.uint8))
SWAP=str.maketrans({'\u2019':"'",'\u2018':"'",'\u201c':'"','\u201d':'"','\u2013':'-','\u2014':'-','\u2026':'...','\u00b0':' deg','\u03a9':' ohm','\u2126':' ohm','\u00b5':'u','\u03bc':'u','\t':' '})
def tidy(s): return re.sub(r'[^\n\x20-\x7e]','?',re.sub('[\u0300-\u036f]','',unicodedata.normalize('NFKD',s.replace('\r\n','\n').translate(SWAP))))      # only plain keyboard characters can be sent
def lock(s):
    """three ways to write: Proper needs no mark; ALL CAPITALS and no capitals get one mark in front, and then no capitals are sent at all"""
    if sum(c.isalpha() for c in s)<8 or s.upper()!=s!=s.lower(): return s
    return ('\2' if s.upper()==s else '\3')+s.lower()
def unlock(s): return s[1:].upper() if s[:1]=='\2' else s[1:] if s[:1]=='\3' else s
SHAPE=(('<i4',(256,)),('<i4',(1538,)),('<i4',(64,)),('u1',(64,)),('<i4',(24,2*NC,16)),('<i4',(129,2*NC,16)),('<u2',(1<<BB,4)))      # model.bin: LN, SQ, XS, BS, W1, W2, CELL, end to end
def write(file,parts):
    with open(file,'wb') as f:
        for (d,s),a in zip(SHAPE,parts): assert a.shape==s; f.write(a.astype(d).tobytes())
def load(file=None,qso=None):
    """model.bin, then a text file of example contacts if given: one transmission a line, # for notes. Write them with proper capitals: the wording then serves all three styles"""
    raw=open(file or os.path.join(os.path.dirname(os.path.abspath(__file__)),'model.bin'),'rb').read(); o=0; P=[]
    for d,s in SHAPE: n=int(np.prod(s)); P.append(np.frombuffer(raw,d,n,o).reshape(s)); o+=n*np.dtype(d).itemsize
    assert o==len(raw); M=Model((*P[:4],P[6]),(P[4].copy(),P[5].copy())); text=open(qso).read() if qso else ''; M.version=hashlib.sha256(hashlib.sha256(raw).digest()+text.encode()).hexdigest()[:8]
    lines=[l for l in text.split('\n') if l.strip() and l[0]!='#']
    for l in lines: M.read(l)
    return M
class Model:
    """version names the files it was built from: both ends need the same. Each send, take and read is remembered, in the same order at both ends: use a fresh copy for every message, so that none needs another."""
    def __init__(s,S,W,T=None,hist='\0',version=''): s.S,s.W,s.T,s.hist,s.version=S,W,T or fresh(),hist,version
    def copy(s): return Model(s.S,tuple(w.copy() for w in s.W),tuple(a.copy() for a in s.T),s.hist,s.version)
    def _run(s,text,lr,mode,buf): t=arr(s.hist+text+'\0'); c=np.zeros(len(t)); n=code(t,len(s.hist),s.S,s.T,s.W,lr,mode,buf,c,False); c=c[len(s.hist):]; s.hist=(s.hist+text+'\0')[-60:]; return n,c
    def read(s,text): return s._run(lock(tidy(text)),RATE,0,np.zeros(0,np.uint8))[1]
    def send(s,text): text=lock(tidy(text)); b=np.zeros(4*len(text)+40,np.uint8); return b[:s._run(text,RATE,1,b)[0]].tobytes()
    def take(s,c,most=60000): h=len(s.hist); t=np.zeros(h+most,np.int64); t[:h]=arr(s.hist); n=code(t,h,s.S,s.T,s.W,RATE,2,np.frombuffer(c,np.uint8).copy(),np.zeros(0),False); r=bytes(t[h:h+n].astype(np.uint8)).decode('latin1'); s.hist=(s.hist+r+'\0')[-60:]; return unlock(r)
