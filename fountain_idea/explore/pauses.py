# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy"]
# ///
"""What do pauses to listen for "done" cost? Total time against sending non-stop, for several pause lengths. The first pause is placed knowing the
signal's strength; after it, the receiver says how much more it needs, about 25% off.

  uv run explore/pauses.py
"""
import numpy as np

# seconds of signal one 128-byte message needed, by SNR: find.py on the 18 scoring recordings, measured paths, place told
T = {-6.0: [4.51, 4.51, 3.54, 4.3, 3.9, 3.9, 3.71, 7.72, 3.37, 6.35, 6.35, 2.77, 3.9, 3.37, 2.77, 3.54, 2.64, 5.76, 4.51, 2.17, 1.87, 6.35, 4.09, 3.37, 4.3, 4.51, 5.48, 2.91, 6.04, 4.51, 1.78, 4.74, 3.71, 2.17, 1.7],
     0.0: [1.97, 2.64, 2.51, 2.51, 2.64, 1.87, 2.28, 1.87, 3.05, 3.54, 2.17, 2.17, 2.64, 2.07, 2.17, 3.54, 2.77, 1.7, 1.87, 1.87, 1.97, 1.62, 3.54, 2.17, 1.87, 2.51, 4.97, 3.37, 2.28, 3.71, 1.62, 1.78, 4.3, 2.17, 3.21],
     -12.0: [13.2, 12.57, 8.1, 8.5, 9.85, 10.86, 5.76, 15.28, 9.38, 9.85, 14.55, 11.97, 8.93, 8.5, 7.35, 6.04, 3.71, 9.38, 8.5, 3.9, 3.05, 13.86, 9.85, 8.5, 11.4, 11.4, 13.86, 8.93, 9.38, 11.97, 2.51, 10.34, 8.5, 4.97, 2.07],
     6.0: [1.7, 1.78, 1.87, 1.97, 1.87, 1.62, 2.07, 1.7, 2.17, 2.77, 1.7, 1.7, 1.97, 1.62, 1.7, 2.51, 1.97, 1.62, 1.62, 1.7, 1.7, 1.62, 2.39, 1.78, 1.62, 1.97, 1.87, 2.28, 1.78, 3.54, 1.62, 1.62, 3.9, 1.7, 2.91]}
LATE=.3                                  # the receiver needs this long to finish decoding
def fixed(need,first,g,p):
    t,wall=first,first+p
    while t<need+LATE: d=t*(g-1); t+=d; wall+=d+p
    return wall
def told(need,first,p,err,rng):
    """after the first pause the receiver says how much more it wants; its guess is off by err (share)"""
    t,wall=first,first+p
    while t<need+LATE: d=max(.5,(need+LATE-t)*np.exp(rng.normal(err*.8,err))); t+=d; wall+=d+p
    return wall
rng=np.random.default_rng(0); print('total time / non-stop airtime, strength known; and extra seconds'); P=(.9,1.5,2.,2.5,3.5); print('blocks    '+''.join(f'pause {p:<9}' for p in P))
for m in (1,4,16):
    A={s:np.concatenate([[rng.choice(v,m).sum()] for _ in range(400)]) for s,v in T.items()}; o=[]
    for p in P: q=[min((np.mean([told(x,first,p,.25,rng) for x in a])) for first in np.percentile(a,[30,50,60,70,80,90,95,99])+LATE) for a in A.values()]; o.append(f'{np.mean([c/a.mean() for c,a in zip(q,A.values())]):.2f} +{np.mean([c-a.mean() for c,a in zip(q,A.values())]):.1f}s')
    print(f'{m:4}      '+''.join(f'{v:<15}' for v in o))
