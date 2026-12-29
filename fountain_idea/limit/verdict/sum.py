import json,collections,math
S=__import__("os").path.dirname(__import__("os").path.abspath(__file__))+"/"
def load(f):
    D={}
    for l in open(S+f):
        r=json.loads(l); D[(r["modem"],r["channel"],r["snr"])]={e["seed"]:(e["airtime"],e["work"],e["read"],e["wrong"]) for e in r["each"]}
    return D
A,W=load("air.jsonl"),load("work.jsonl")
mods=["rxonly:ruleskip","rxonly:rx","final.modem:final","final.modem:final_turbo"]
print("wrong reads:",sum(x[3] for d in A.values() for x in d.values()),"unread:",{k:sum(not x[2] for x in d.values()) for k,d in A.items() if any(not x[2] for x in d.values())})
for base in ("8hs2","rxonly:rx"):
  print("\nbit/s gain over",base)
  for s in (-12.,-6.,0.):
    for c in ("awgn","measured","moderate","disturbed"):
        row=[]
        for m in mods:
            a,b=A[(m,c,s)],A[(base,c,s)]; k=sorted(a); x=[a[i][0] for i in k]; y=[b[i][0] for i in k]; n=len(k)
            R=sum(y)/sum(x); d=[y[i]-R*x[i] for i in range(n)]; mx=sum(x)/n; se=math.sqrt(sum(v*v for v in d)/(n-1)/n)/mx
            row.append(f"{100*(R-1):+6.1f} ±{100*se:.1f}")
        print(f"{s:+4.0f} {c:10s}"," | ".join(row))
print("\nwork (one job, quiet) relative to 8hs2: per trial, and per second of airtime")
for s in (-12.,-6.,0.):
    for c in ("awgn","measured","disturbed"):
        b=W[("8hs2",c,s)]; wb=sum(v[1] for v in b.values()); out=[]
        for m in mods[:3]:
            a=W[(m,c,s)]; out.append(f"{sum(v[1] for v in a.values())/wb:4.2f}x")
        print(f"{s:+4.0f} {c:10s} 8hs2 {wb/len(b):.2f}s "," | ".join(out))
for m in ["8hs2"]+mods[:3]:
    print(m, "total work", round(sum(v[1] for k,d in W.items() if k[0]==m for v in d.values()),1), "total airtime", round(sum(v[0] for k,d in W.items() if k[0]==m for v in d.values()),1))
