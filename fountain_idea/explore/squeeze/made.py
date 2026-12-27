"""Made-up callsigns that follow the real habits, and short made-up openings that teach who sits where. No real callsign is repeated often enough to be stored."""
import json, random, re, functools, collections as co
CALL = re.compile(r"\b(?=[A-Za-z0-9]*[0-9][A-Za-z])((?:[A-Za-z]{1,2}|[0-9][A-Za-z]|[A-Za-z][0-9])[0-9][A-Za-z]{1,4})\b"); LONG = re.compile(r"\b((?:[AKNW][A-Z]?|[A-Z]{1,2}|[0-9][A-Z])[0-9][A-Z]{2,3})\b"); SHAPE = re.compile(r"^([A-Z]{1,2}|[0-9][A-Z]|[A-Z][0-9])([0-9])([A-Z]{1,4})$")
KEEP = set("G5RV ZS6BKW W3DZZ W8JK W3EDP K9AY HB9CV G3TXQ RG8X RG8U H2O I2C B2B P2P".split())      # antennas and parts, not people
NAMES = "John Bill Bob Dave Mike Jim Tom Steve Paul Mark Peter Hans Carlos Jose Ken Hiro Ivan Marco Anna Maria".split()
GRID = ["grid {g}", "Grid {g}.", "My grid is {g}.", "= grid is {g} =", "locator {g}", "Locator is {g}.", "loc {g}", "grid square {g}.", "Name {n}, grid {g}.", "{g}"]
TOWN = ["QTH {t}.", "My QTH is {t}.", "= QTH is {t} =", "in {t}", "QTH near {t}.", "Name {n}, QTH {t}.", "Name is {n} in {t}."]
BOTH = ["QTH {t}, grid {g}.", "QTH {t}, {g}.", "in {t}, grid {g}", "Grid {g}, {t}.", "QTH is {t} = grid is {g} ="]
@functools.cache
def D(): return json.load(open("stations.json"))
@functools.cache
def habits():
    c = co.Counter((m[1] + m[2], len(m[3])) for m in map(SHAPE.match, D()["train"]) if m); return list(c), list(c.values())
def fake(r): (p, n), = r.choices(*habits()); return p + "".join(r.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(n))
def swap(texts, r, new=fake, find=CALL):
    """other callsigns throughout; one person keeps the same one within texts"""
    seen = {}
    def f(k):
        if k[1].upper() in KEEP: return k[1]
        c = seen.setdefault(k[1].upper(), None) or new(r); seen[k[1].upper()] = c; return c.lower() if k[1] == k[1].lower() else c
    return [find.sub(f, t) for t in texts]
def held(r): h = D()["held"]; return r.choices([c for c, _ in h], [n for _, n in h])[0]
def place(c, r):
    """a station's square (6 characters a quarter of the time, as IO91wm) and a town in it, big ones more often"""
    g = D()["grid"].get(c) or r.choice(list(D()["town"])); t = D()["town"].get(g[:4]); return g[:4] if r.random() < .75 or len(g) < 6 else g[:4] + g[4:].lower(), r.choices([a for a, _ in t], [n for _, n in t])[0] if t else "home"
def openings(r):
    """every callsign six times or so, never 16: habits are learned, stations are not"""
    a = D()["train"][:]; b = a[:]; r.shuffle(a); r.shuffle(b); out = [r.choice([f"{y} de {x}", f"{y} de {x}. ", f"73 {y} de {x} SK"]) for x, y in zip(a, b)] + [f"CQ CQ de {x}" for x in a]; no = set(D()["tune"]) | {c for c, _ in D()["held"]}
    for x in D()["grid"]:
        if x in no: continue
        g, t = place(x, r); h = r.choice(["{y} de {x}. ", "{y} de {x} ", "CQ CQ de {x} ", "de {x} "]).format(x=x, y=fake(r)); out += [h + r.choice(p).format(g=g, t=t, n=r.choice(NAMES)) for p in (GRID, TOWN, BOTH)]
    r.shuffle(out); return out
def contact(r):
    """a short contact between two stations the table has not seen, for learning how far to trust each kind of context"""
    a, b = r.sample(D()["tune"], 2); q = lambda: r.choice(["Good evening", "R R", "Ur RST 579", "Name is", "Fine business", "QTH is", "Thanks for the call", "How copy?"]); (ga, ta), (gb, tb) = place(a, r), place(b, r)
    return "\0".join([f"CQ CQ de {a} {a} K", f"{a} de {b} {b} KN", f"{b} de {a}. {q()}. QTH {ta}, grid {ga}. {q()} {a} KN", f"{a} de {b} {q()}, grid is {gb}. My QTH is {tb}. {q()}. {a} de {b} K", f"{b} de {a} 73 SK"][r.randrange(3):])
