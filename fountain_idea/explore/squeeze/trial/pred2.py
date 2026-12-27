"""Our predictor: mixes what followed the last 0-8 letters and the last words, in long training (fixed) and in this conversation (session). Codes with a real arithmetic coder."""
import numpy as np, numba as nb
NC=18; SB=18; B=16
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
def suffix(t,a,i,q):
    """hash of the last three letters of the word that starts at a"""
    U=np.uint64; low=lambda c: c+32 if 65<=c<=90 else c; b=a
    while b<i and (97<=low(t[b])<=122 or 48<=t[b]<=57 or t[b]==39): b+=1
    h=U(3)
    for k in range(max(a,b-3),b): h=mixh(h,U(low(t[k])))
    return h
@nb.njit(cache=True)
def whash(t):
    g=np.uint64(5)
    for k in range(len(t)-1,-1,-1): g=mixh(g,np.uint64(t[k]))
    return g
@nb.njit(cache=True)
def ctx(t,i,H,FC,FV,fold):
    """hashes for the letter at i, from what precedes it. Case is ignored here."""
    U=np.uint64; low=lambda c: c+32 if 65<=c<=90 else (32 if c==10 and fold else c)
    h=U(0); H[0]=mixh(U(0),U(1000)); shape=U(7)
    for k in range(1,9):
        c=low(t[i-k]) if i>=k else 0
        h=mixh(h,U(c+1))
        if k<=6: H[k]=mixh(h,U(1000+k)); shape=mixh(shape,U(97 if 97<=c<=122 else 48 if 48<=c<=57 else c))
        if k==8: H[7]=mixh(h,U(1008))
    w=np.zeros(4,np.uint64); e=np.zeros(4,np.uint64); fam=np.zeros(4,np.uint64); j=i-1
    for q in range(4):
        g=U(5)
        while j>=0 and (97<=low(t[j])<=122 or 48<=t[j]<=57 or t[j]==39): g=mixh(g,U(low(t[j]))); j-=1
        w[q]=g; e[q]=suffix(t,j+1,i,q)
        if q: z=g&U(65535); fam[q]=U(FV[z])+U(1) if FC[z]==np.uint16(g>>U(48)) else mixh(e[q],U(77))
        while j>=0 and not (97<=low(t[j])<=122 or 48<=t[j]<=57): 
            if t[j]<=1: j=-1; break
            j-=1
    H[8]=mixh(w[0],U(2000)); H[9]=mixh(mixh(w[0],w[1]),U(2001)); H[10]=mixh(mixh(mixh(w[0],w[1]),w[2]),U(2002)); H[11]=mixh(mixh(w[0],w[2]),U(2003)); H[12]=mixh(shape,U(2004))
    H[13]=mixh(mixh(w[0],fam[1]),U(2005)); H[14]=mixh(mixh(mixh(w[0],fam[1]),fam[2]),U(2006)); H[15]=mixh(mixh(mixh(mixh(w[0],fam[1]),fam[2]),fam[3]),U(2007)); H[16]=mixh(mixh(w[0],e[1]),U(2008)); H[17]=mixh(mixh(mixh(w[0],w[1]),fam[2]),U(2009))
@nb.njit(cache=True)
def ctxcase(t,i,H,G):
    """hashes for "is it a capital?", letter known"""
    U=np.uint64; a=cls(t[i-1]) if i>=1 else 6; b=cls(t[i-2]) if i>=2 else 6; c=cls(t[i-3]) if i>=3 else 6; r=0; n=0; j=i-1
    while j>=0 and n<6 and i-j<40:
        q=cls(t[j]); 
        if q==1 or q==2: r=r*2+(q==1); n+=1
        j-=1
    l=t[i]+32 if 65<=t[i]<=90 else t[i]; r=r+(1<<n)
    v=(U(a),U(a*8+b),U(a*64+b*8+c),mixh(U(r),U(a)),mixh(U(r),U(a*8+b)),mixh(U(l),U(a*8+b)),mixh(H[8],U(l*8+a)),mixh(H[9],U(l*8+a)),mixh(H[10],U(l*8+a)),mixh(H[3],U(l)),mixh(H[5],U(l)),mixh(U(r&7),U(a*8+b)),mixh(U(r),U(l)),mixh(H[13],U(l*8+a)),mixh(H[14],U(l*8+a)),mixh(H[16],U(l*8+a)),mixh(H[17],U(l*8+a)),mixh(H[4],U(l*8+a)))
    for k in range(NC): G[k]=mixh(v[k],U(3000+k))
@nb.njit(cache=True,parallel=True)
def count(t,CH,N0,N1,bits,FC,FV,fold):
    """long training: how often each bit followed each context"""
    mask=np.uint64((1<<bits)-1)
    for k in nb.prange(NC):
        H=np.zeros(NC,np.uint64); G=np.zeros(NC,np.uint64)
        for i in range(len(t)):
            if t[i]==1: continue
            s=i
            ctx(t[max(0,i-60):i+1],min(i,60),H,FC,FV,fold); c=t[i]; l=c+32 if 65<=c<=90 else c; node=1
            for b in range(6,-1,-1): y=(l>>b)&1; bump(CH[k],N0[k],N1[k],mixh(H[k],np.uint64(node)),mask,y); node=node*2+y
            if 97<=l<=122: ctxcase(t[max(0,i-60):i+1],min(i,60),H,G); bump(CH[k],N0[k],N1[k],G[k],mask,int(c<97))
@nb.njit(cache=True,inline='always')
def bump(C,A,Z,h,mask,y):
    j=h&mask; q=np.uint16((h>>np.uint64(48))|np.uint64(1)); m=j^np.uint64(1)
    if C[j]!=q:
        if C[m]==q: j=m
        else:
            if C[m]==0 or (C[j]!=0 and A[m]+Z[m]<A[j]+Z[j]): j=m
            if C[j]!=0 and A[j]+Z[j]>1 and (h>>np.uint64(40))&np.uint64(3): return
            C[j]=q; A[j]=0; Z[j]=0
    if y: 
        if Z[j]==255: Z[j]=128; A[j]=(A[j]+1)//2
        Z[j]+=1
    else:
        if A[j]==255: A[j]=128; Z[j]=(Z[j]+1)//2
        A[j]+=1
@nb.njit(cache=True,inline='always')
def look(C,A,Z,h,mask):
    j=h&mask; q=np.uint16((h>>np.uint64(48))|np.uint64(1))
    if C[j]==q: return A[j],Z[j]
    j=j^np.uint64(1)
    if C[j]==q: return A[j],Z[j]
    return A[j]*0,Z[j]*0
@nb.njit(cache=True,inline='always')
def bucket(a,z):
    n=a+z; b=0 if n<=1 else 1 if n==2 else 2 if n<=4 else 3 if n<=8 else 4 if n<=16 else 5 if n<=48 else 6 if n<=150 else 7
    return b+(8 if a>0 and z>0 else 0)
@nb.njit(cache=True,inline='always')
def lev(n): return n if n<=4 else 5 if n<=6 else 6 if n<=9 else 7 if n<=14 else 8 if n<=24 else 9 if n<=49 else 10 if n<=120 else 11
def start_weights():
    """W1..W3: how far to trust each context, chosen by longest match, bit position, letters before; WF: second layer; L: what each pair of counts is worth; A1, A2: last correction"""
    q=np.array([0,1,2,3,4,5.5,8,12,19,35,80,180]); l=np.log((q[None]+.3)/(q[:,None]+.3)); g=(np.arange(33)-16)/2.
    return (np.full((16,2*NC,B),.1),np.full((129,2*NC,B),.1),np.full((1024,2*NC,B),.1),np.full((160,3),1/3),np.tile(l,(2*NC,1,1)),np.tile(g,(1024,1)),np.tile(g,(65536,1)))
LEARNED,LAYER2,SSE,FOLD,FAMILY,ENDING=1,2,4,8,16,32
@nb.njit(cache=True)
def guess(h,node,flag,l1,l2,S,T,W,x,bk,ix,m,opt):
    """probability of a 1. x: evidence; bk: how much of it there was; ix, m: what learn() needs"""
    CH,N0,N1,ms=S; Ch,M0,M1=T; W1,W2,W3,WF,L,A1,A2=W; top=0; msk=np.uint64((1<<SB)-1)
    for k in range(NC):
        off=(k in (13,14,15,17) and not opt&FAMILY) or (k==16 and not opt&ENDING)
        for q in range(2):
            j=k+q*NC; ix[j,0]=-1; x[j]=0; bk[j]=0
            if off: continue
            a,z=look(CH[k],N0[k],N1[k],h[k],ms) if q==0 else look(Ch[k],M0[k],M1[k],h[k],msk); a=int(a); z=int(z)
            if a+z:
                ix[j,0]=lev(a); ix[j,1]=lev(z); x[j]=L[j,ix[j,0],ix[j,1]] if opt&LEARNED else np.log((z+.3)/(a+.3)); bk[j]=bucket(a,z)
                if q==0 and k<=7: top=max(top,k)
    s=m[1]; s[0]=top+8*flag; s[1]=128 if flag else node; s[2]=(cls(l1)*8+cls(l2))*8+(7 if flag else min(6,int(np.log2(node)))); u=np.zeros(3)
    for k in range(2*NC): u[0]+=W1[s[0],k,bk[k]]*x[k]; u[1]+=W2[s[1],k,bk[k]]*x[k]; u[2]+=W3[s[2],k,bk[k]]*x[k]
    for k in range(3): u[k]=max(-14.,min(14.,u[k]))
    s[3]=s[1] if opt&LAYER2 else 159
    f=WF[s[3],0]*u[0]+WF[s[3],1]*u[1]+WF[s[3],2]*u[2]; f=max(-14.,min(14.,f)); m[0][:3]=u; m[0][3]=f; o=f
    if opt&SSE:
        y=max(-7.99,min(7.99,f))*2+16; i=int(y); w=y-i; s[4]=s[1]; s[5]=((l1&127)*131+s[1]*7+(l2&127)*8191)&65535; s[6]=i+(w>.5); g=A1[s[4],i]*(1-w)+A1[s[4],i+1]*w; e=A2[s[5],i]*(1-w)+A2[s[5],i+1]*w; o=.5*f+.25*g+.25*e
    q=int(65536/(1+np.exp(-o))); return min(65535-7,max(8,q))
@nb.njit(cache=True)
def learn(y,W,x,bk,ix,m,lr,opt):
    W1,W2,W3,WF,L,A1,A2=W; u=m[0]; s=m[1]; e0=lr*(y-1/(1+np.exp(-u[0]))); e1=lr*(y-1/(1+np.exp(-u[1]))); e2=lr*(y-1/(1+np.exp(-u[2])))
    for k in range(2*NC):
        if ix[k,0]<0: continue
        if opt&LEARNED: c=L[k]; c[ix[k,0],ix[k,1]]+=lr*3*(y-1/(1+np.exp(-x[k])))
        W1[s[0],k,bk[k]]+=e0*x[k]; W2[s[1],k,bk[k]]+=e1*x[k]; W3[s[2],k,bk[k]]+=e2*x[k]
    if opt&LAYER2:
        g=.1*lr*(y-1/(1+np.exp(-u[3])))
        for k in range(3): WF[s[3],k]+=g*u[k]
    if opt&SSE: A1[s[4],s[6]]+=5*lr*(y-1/(1+np.exp(-A1[s[4],s[6]]))); A2[s[5],s[6]]+=5*lr*(y-1/(1+np.exp(-A2[s[5],s[6]])))
@nb.njit(cache=True)
def run(t,start,S,T,W,lr,reset,out,cost,FC,FV,opt):
    """encode t[start:], learning as it goes. Returns bytes written. reset: forget the session at each \\1."""
    H=np.zeros(NC,np.uint64); G=np.zeros(NC,np.uint64); x=np.zeros(2*NC); bk=np.zeros(2*NC,np.int64); ix=np.zeros((2*NC,2),np.int64); m=(np.zeros(4),np.zeros(7,np.int64)); Ch,M0,M1=T; msk=np.uint64((1<<SB)-1); lo=np.uint64(0); hi=np.uint64(0xFFFFFFFF); n=0; U=np.uint64
    for i in range(start,len(t)):
        c=t[i]
        if c==1:
            if reset: Ch[:]=0; M0[:]=0; M1[:]=0
            continue
        a=max(0,i-60); ctx(t[a:i+1],i-a,H,FC,FV,opt&FOLD); l=c+32 if 65<=c<=90 else c; node=1
        for b in range(6,-2,-1):
            if b>=0: y=(l>>b)&1; h=H
            else:
                if not 97<=l<=122: break
                ctxcase(t[a:i+1],i-a,H,G); y=int(c<97); h=G
            if b>=0:
                for k in range(NC): G[k]=mixh(H[k],U(node))
            p=guess(G,node,int(b<0),t[i-1] if i else 0,t[i-2] if i>1 else 0,S,T,W,x,bk,ix,m,opt); cost[i]-=np.log2(p/65536 if y else 1-p/65536); learn(y,W,x,bk,ix,m,lr,opt)
            for k in range(NC): bump(Ch[k],M0[k],M1[k],G[k],msk,y)
            if len(out):
                mid=lo+(hi-lo)//U(65536)*U(p)
                if y: hi=mid
                else: lo=mid+U(1)
                while (lo^hi)<U(1<<24): out[n]=np.uint8(hi>>U(24)); n+=1; lo=(lo<<U(8))&U(0xFFFFFFFF); hi=((hi<<U(8))&U(0xFFFFFFFF))|U(255)
            node=node*2+y
    if len(out):                                                   # shortest byte string inside [lo, hi], zeros after it understood
        for nb_ in range(0,5):
            k=U(32-8*nb_); v_=((lo+((U(1)<<k)-U(1)))>>k)<<k
            if v_<=hi and v_>=lo:
                for q in range(nb_): out[n]=np.uint8((v_>>U(24-8*q))&U(255)); n+=1
                break
    return n
@nb.njit(cache=True)
def back(code,hist,S,T,W,lr,most,FC,FV,opt):
    """decode one message after hist (which ends in \\0)"""
    U=np.uint64; H=np.zeros(NC,np.uint64); G=np.zeros(NC,np.uint64); x=np.zeros(2*NC); bk=np.zeros(2*NC,np.int64); ix=np.zeros((2*NC,2),np.int64); m=(np.zeros(4),np.zeros(7,np.int64)); Ch,M0,M1=T; msk=U((1<<SB)-1); lo=U(0); hi=U(0xFFFFFFFF); t=np.zeros(len(hist)+most,np.int64); t[:len(hist)]=hist; pos=0; v_=U(0)
    for q in range(4): v_=(v_<<U(8))|U(code[pos] if pos<len(code) else 0); pos+=1
    for i in range(len(hist),len(t)):
        a=max(0,i-60); ctx(t[a:i+1],i-a,H,FC,FV,opt&FOLD); node=1
        for b in range(6,-2,-1):
            if b<0:
                l=node-128; t[i]=l
                if not 97<=l<=122: break
                ctxcase(t[a:i+1],i-a,H,G)
            else:
                for k in range(NC): G[k]=mixh(H[k],U(node))
            p=guess(G,node,int(b<0),t[i-1] if i else 0,t[i-2] if i>1 else 0,S,T,W,x,bk,ix,m,opt); mid=lo+(hi-lo)//U(65536)*U(p); y=int(v_<=mid)
            if y: hi=mid
            else: lo=mid+U(1)
            while (lo^hi)<U(1<<24): lo=(lo<<U(8))&U(0xFFFFFFFF); hi=((hi<<U(8))&U(0xFFFFFFFF))|U(255); v_=((v_<<U(8))&U(0xFFFFFFFF))|U(code[pos] if pos<len(code) else 0); pos+=1
            learn(y,W,x,bk,ix,m,lr,opt)
            for k in range(NC): bump(Ch[k],M0[k],M1[k],G[k],msk,y)
            if b<0: t[i]=l-32*y
            node=node*2+y
        if t[i]==0: return t[len(hist):i]
    return t[len(hist):]
def arr(s): return np.frombuffer(s.encode('latin1'),np.uint8).astype(np.int64)
def fresh(): return tuple(np.zeros((NC,1<<SB),d) for d in (np.uint16,np.uint8,np.uint8))
def families(f):
    z=np.load(f); C=np.zeros(65536,np.uint16); V=np.zeros(65536,np.uint8)
    for w,l in list(zip(z['words'],z['label']))[::-1]: g=int(whash(arr(str(w)))); C[g&65535]=g>>48; V[g&65535]=l
    return C,V
class Model:
    def __init__(s,S,W,fam,opt=63,T=None,hist='\0',lr=.003): s.S,s.W,s.fam,s.opt,s.T,s.hist,s.lr=S,W,fam,opt,T or fresh(),hist,lr
    def copy(s): return Model(s.S,tuple(a.copy() for a in s.W),s.fam,s.opt,tuple(a.copy() for a in s.T),s.hist,s.lr)
    def read(s,text,lr=None):
        h=s.hist[-60:]; t=arr(h+text+'\0'); c=np.zeros(len(t)); run(t,len(h),s.S,s.T,s.W,lr or s.lr,False,np.zeros(0,np.uint8),c,*s.fam,s.opt); s.hist=(s.hist+text+'\0')[-200:]; return c[len(h):]
    def send(s,text):
        h=s.hist[-60:]; t=arr(h+text+'\0'); o=np.zeros(2*len(t)+40,np.uint8); n=run(t,len(h),s.S,s.T,s.W,s.lr,False,o,np.zeros(len(t)),*s.fam,s.opt); s.hist=(s.hist+text+'\0')[-200:]; return o[:n].tobytes()
    def take(s,code,most=60000): r=back(np.frombuffer(code,np.uint8),arr(s.hist[-60:]),s.S,s.T,s.W,s.lr,most,*s.fam,s.opt); r=bytes(r.astype(np.uint8)).decode('latin1'); s.hist=(s.hist+r+'\0')[-200:]; return r
