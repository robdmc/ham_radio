# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Turn all-capitals contacts into ordinary writing: callsigns, Q codes, RST, rigs and prosigns keep their capitals; other words are written the way train.txt usually writes them in mid-sentence; names, places and sentence starts get one capital. Text that already has small letters is left alone."""
import re, collections, functools
CALL = re.compile(r"(?:[A-Z]{1,2}|[0-9][A-Z]|[A-Z][0-9])[0-9][A-Z]{1,4}(?:/[A-Z0-9]+)?"); WORD = re.compile(r"[A-Za-z0-9']+(?:/[A-Za-z0-9]+)?")
UP = set("CQ RST QTH QSO QSL QRM QRN QSB QRP QRT QRS QRZ QRO QRL QRX QSY QRA AR SK KN BK USA UK DX SSB CW FM RTTY SSTV PA OH NY MI IL WI ME WY FCC ARRL RNARS HF VHF UHF PSK SWR".split())
LOW = set("es de tnx tks txs fer ur urs hr hrs hw wid vy ge gm ga gd gn om yl pse agn abt cul cuagn hpe hpg mni nw cpy cpi btu nr fb rprt rpt sig sigs wx pwr ant ants rig rx tx txr xyl hi op tcvr info frm yr no u mny el on in is it or so to up am be by at an as me my do if us we all name ok solid good copy nice best temp down stn opr oprs buro made va loop beam vert vertical dipole wire yagi kilometers miles meters metres feet west east north south northeast northwest southeast southwest".split())
STATES = set('alabama alaska arizona arkansas california colorado connecticut delaware florida georgia hawaii idaho illinois indiana iowa kansas kentucky louisiana maine maryland massachusetts michigan minnesota mississippi missouri montana nebraska nevada ohio oklahoma oregon pennsylvania tennessee texas utah vermont virginia washington wisconsin wyoming england scotland wales ireland france germany italy spain london glasgow hull'.split())
@functools.cache
def names():
    import json; t = json.load(open('corpus.json')); return {w.lower() for v in t.values() for m in v for w in re.findall(r'\bNAME(?: HR| HERE| HRE)?(?: IS)? ([A-Z]{3,})\b', m.upper())} - LOW - {k for k, n in usual()[1].items() if n > 20 and usual()[0].get(k) == k}
@functools.cache
def usual():
    """how each word is most often written in mid-sentence"""
    c = collections.defaultdict(collections.Counter)
    for m in re.finditer(r"(?<=[a-z,] )[A-Za-z][A-Za-z0-9']*", open("train.txt").read()): c[m[0].lower()][m[0]] += 1
    return {w: x.most_common(1)[0][0] for w, x in c.items() if sum(x.values()) >= 5 and not (x.most_common(1)[0][0].isupper() and len(w) > 5)}, {w: sum(x.values()) for w, x in c.items()}
def shouted(t): a = [c for c in t if c.isalpha()]; return len(a) > 3 and sum(c.isupper() for c in a) > .75 * len(a)
def natural(t):
    if not shouted(t): return t
    U = usual()[0]; N = names(); out = []; o = 0; start = True; naming = 0
    for m in WORD.finditer(t):
        gap = t[o:m.start()]; w = m[0].upper(); l = w.lower(); o = m.end()
        if re.search(r"[.?!=]", gap) or m.start() == 0: start = True; naming = 0
        if CALL.fullmatch(w) or w in UP: x = w; naming = 0
        elif w in ("K", "R"): x = w
        elif w[0].isdigit(): x = w if re.fullmatch(r"[0-9]+[WCF]", w) else l
        elif any(c.isdigit() for c in w): x = w
        elif l in LOW: x = l
        elif naming == 4 or (naming and U.get(l) != l) or l in N: x = l.capitalize()
        elif l == 'new' and re.match(r' (YORK|MEXICO|JERSEY|HAMPSHIRE|ZEALAND)', t[o:].upper()): x = 'New'
        elif l in STATES or (l not in U and len(l) > 3 and re.search(r'\b(IN|FROM|FRM|NEAR|NR|OF|AT) (?:[A-Z]+ )?$', t[:m.start()].upper())): x = l.capitalize()
        else: x = U.get(l, l)
        if start and x == l: x = l.capitalize()
        if w == "I": x = "I"
        naming = 4 if w in ("NAME", "NAMES", "NME") else 3 if w == "QTH" else naming if l in ("is", "hr", "here", "hre", "my", "op", "nr", "near") and naming else max(0, naming - 1); start = False
        out += [gap, x]
    return "".join(out) + t[o:]
if __name__ == "__main__":
    import json, random
    r = random.Random(1); Q = json.load(open("test.json"))["qso"]; C = json.load(open("corpus.json"))
    print({s: f"{sum(map(shouted, v))} of {len(v)} shouted" for s, v in Q.items()})
    for m in [r.choice(v) for v in Q.values()] + [x for v in C.values() for x in r.sample(v, 5)]: print(" ", natural(m)[:260])
