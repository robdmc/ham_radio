# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Clean the downloaded practice contacts in raw/corpus into corpus.json: {collection: [transmission, ...]}, repeats removed. See get.sh for where they come from."""
import re, html, glob, json, difflib
R = "raw/corpus/"; rd = lambda f: open(R + f, encoding="latin1").read().replace("\r\n", "\n").replace("\r", "\n"); one = lambda t: re.sub(r"\s+", " ", "".join(c if 32 <= ord(c) < 127 else " " for c in t)).strip()
def paragraphs(f): return [p for p in map(one, re.split(r"\n[ \t]*\n", rd(f))) if len(p) >= 40 and re.search(r"\bDE\b", p)]
def k7mem(f):
    t = open(f, encoding="latin1").read(); t = re.sub(r"(?s).*Complete Text of QSO.*?</t[hd]>.*?SK as[^<]*</t[hd]>", "", t); t = one(html.unescape(re.sub(r"<[^>]+>", " ", t))); t = re.sub(r"^(vvv )+|\*? ?Estimated Transmission.*", "", t); return re.sub(r" ([.,?])", r"\1", t).upper()      # capitals there only mark quiz answers
C = dict(iw5edi=paragraphs("MORSE1.txt") + paragraphs("MORSE2.txt"), n1ea=paragraphs("master_qso_format.txt"), k7mem=[k7mem(f) for f in sorted(glob.glob(R + "k7mem/*.html"))])
key = lambda t: re.sub(r"[^A-Z0-9]", "", t.upper()); seen = set(); pieces = set()
for c in C:                                                       # drop exact and near repeats: over 60% of its 5-word runs already seen
    keep = []
    for t in C[c]:
        w = t.upper().split(); g = {" ".join(w[i:i + 5]) for i in range(len(w) - 4)}
        if key(t) in seen or (g and len(g & pieces) > .6 * len(g)): continue
        seen.add(key(t)); pieces |= g; keep.append(t)
    print(f"{c:8} {len(C[c]):5} transmissions, {len(keep):5} after removing repeats, {sum(map(len, keep)):7} characters"); C[c] = keep
json.dump(C, open("corpus.json", "w"))
import os
if os.path.exists("test.json"):
    Q = json.load(open("test.json"))["qso"]
    for s in Q:                                                   # is any test contact in here?
        w = [m.upper().split() for m in Q[s]]; g = [" ".join(x[i:i + 5]) for x in w for i in range(len(x) - 4)]; h = [x for x in g if x in pieces]; print(f"  {s:11} {len(h):3} of {len(g):4} five-word runs also in the collections", h[:3])
