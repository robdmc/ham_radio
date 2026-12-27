# /// script
# requires-python = ">=3.11"
# dependencies = ["brotli", "zstandard", "pyppmd"]
# ///
"""Traditional compressors on the same text."""
import json,zlib,bz2,lzma,brotli,zstandard as zs,pyppmd,re,collections,heapq,math
from concurrent.futures import ProcessPoolExecutor
D=json.load(open('test.json')); Q=D['qso']; docs=open('train.txt').read().replace('\0','\n').split('\1'); big='\n\n'.join(D['pages'][1:11])
T=[('qso single',m,s) for s in Q for m in Q[s]]+[('chat',m,'') for m in D['chat']]+[('page',m,'') for m in D['pages']]+[('ten pages',big,'')]
others={s:'\n'.join(m for o in Q if o!=s for m in Q[o]) for s in Q}; others['']=''
base='\n'.join(docs[-1200:])[-4000000:]
import string
def huff(text):
    c=collections.Counter(text); 
    for x in string.printable[:96]+'\n\0': c[x]+=1
    h=[(n,i,(x,)) for i,(x,n) in enumerate(c.items())]; heapq.heapify(h); L=collections.Counter(); i=1000
    while len(h)>1:
        a=heapq.heappop(h); b=heapq.heappop(h)
        for x in a[2]+b[2]: L[x]+=1
        heapq.heappush(h,(a[0]+b[0],i,a[2]+b[2])); i+=1
    return L
E=re.compile(r'\{"((?:[^"\\]|\\.)*)"\s*,\s*(\d+)\s*,\s*(\d+)\}'); js={}
for w,n,i in E.findall(open('raw/jsc_map_main.cpp').read()): js.setdefault(w.replace('\\"','"').replace('\\\\','\\'),int(i))
wide=max(map(len,js)); print('JS8 words',len(js))
def jsize(m):
    m=m.upper().replace('\n',' '); bits=0; W=m.split(' ')
    for i,w in enumerate(W):
        if w=='' and i<len(W)-1: w=' '
        while w:
            for n in range(min(wide,len(w)),0,-1):
                if w[:n] in js: break
            else: bits+=13; w=w[1:]; continue
            x=js[w[:n]]//7; bits+=5
            while x>0: x-=1; bits+=4; x//=9
            w=w[n:]
    return math.ceil(bits/8)
def raw(b): c=zlib.compressobj(9,8,-15); return len(c.compress(b)+c.flush())
def ppm(b): return len(pyppmd.Ppmd7Encoder(6,200<<20).encode(b)) if 0 else (lambda e:len(e.encode(b)+e.flush()))(pyppmd.Ppmd7Encoder(6,200<<20))
P0={}
def one(j):
    k,m,s=j; b=m.encode(); o=others[s]; r={}; L=HU[s]; r['letter codes (Huffman)']=math.ceil((sum(L[c] for c in m)+L['\0'])/8); r['JS8Call word table']=jsize(m); r['zip']=raw(b); r['xz']=len(lzma.compress(b,lzma.FORMAT_RAW,filters=[{'id':lzma.FILTER_LZMA2,'preset':9}])); r['bzip2']=len(bz2.compress(b)); r['brotli']=len(brotli.compress(b,quality=11,mode=brotli.MODE_TEXT))
    d=zs.ZstdCompressionDict(DI+o.encode(),dict_type=zs.DICT_TYPE_RAWCONTENT); r['zstd + trained dictionary']=len(zs.ZstdCompressor(level=22,dict_data=d,write_content_size=False,write_checksum=False,write_dict_id=False).compress(b))-4        # 4: magic number nobody needs to send
    r['PPMd']=ppm(b); p=(base+'\n'+(o+'\n')*2).encode(); 
    if s not in P0: P0[s]=ppm(p)
    r['PPMd, pre-trained']=max(1,ppm(p+b)-P0[s]); return k,len(m),s,r
def init():
    global DI,HU
    DI=zs.train_dictionary(110000,[x.encode() for d in docs[:4000] for x in d.split('\n') if 20<len(x)<2000][:40000]).as_bytes(); DI=open('dict.bin','rb').read() if 0 else DI; HU={s:huff(docs[0]+''.join(docs[1:300]) if s=='' else others[s]) for s in others}
if __name__=='__main__':
    with ProcessPoolExecutor(4,initializer=init) as X: R=list(X.map(one,T,chunksize=8))
    json.dump(R,open('classic.json','w'))
    ks=['qso single','chat','page','ten pages']
    for n in R[0][3]: print(f'{n:28}',*[f"{8*sum(r[3][n] for r in R if r[0]==k)/sum(r[1] for r in R if r[0]==k):7.2f}" for k in ks])
