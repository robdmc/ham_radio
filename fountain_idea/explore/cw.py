# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "numba"]
# ///
"""How long would the contacts and pages of talk.py take in Morse? Counts every dot, dash and space (PARIS = 50 dots); characters Morse lacks are skipped.

  uv run explore/cw.py

Says nothing about how weak a signal can be copied: that part of the comparison is estimated from published figures (dnote log).
"""
import numpy as np, talk, pred
M=dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,?/=-+:;'\"()@!&$",".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. ... - ..- ...- .-- -..- -.-- --.. ----- .---- ..--- ...-- ....- ..... -.... --... ---.. ----. .-.-.- --..-- ..--.. -..-. -...- -....- .-.-. ---... -.-.-. .----. .-..-. -.--. -.--.- .--.-. -.-.-- .-... ...-..-".split()))
def dots(t):
    n=0; miss=set()
    for w in t.upper().split():
        for c in w:
            if c not in M: miss.add(c); continue
            n+=sum(1 if e=='.' else 3 for e in M[c])+len(M[c])-1+3
        n+=4
    return n-7,miss
assert dots("PARIS PARIS")[0]+7==100
if __name__=='__main__':
    T=talk.prepare(11)
    for w in ('contact','page'):
        D=[sum(dots(pred.tidy(m))[0] for m in v) for _,v in T[w]]; C=[sum(len(pred.tidy(m)) for m in v) for _,v in T[w]]; print(w,'chars',np.mean(C),'skipped',set().union(*(dots(pred.tidy(m))[1] for _,v in T[w] for m in v)),{f'{s} wpm':(round(np.mean(D)*1.2/s,0),'s',round(sum(C)/(sum(D)*1.2/s),2),'c/s') for s in (10,13,20,25,30,35)})
