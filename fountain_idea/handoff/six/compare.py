s=open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'m.py')).read(); s=s[:s.index('if task=="width"')]; exec(s)
SET=dict(fade=(-4,-2,0,4,10),static=(0,3,6,12))[task]; n_=int(sys.argv[5])
with Pool(2) as P:
    for x in SET:
        r=P.map(one,[(task,x,300000+j) for j in range(n_)],chunksize=10); json.dump([bool(v) for v in r],open(f"F_{name}_{task}_{x}.json","w")); print(name,task,f"{x:+d} dB {100*sum(map(bool,r))/n_:.1f}%",flush=True)
