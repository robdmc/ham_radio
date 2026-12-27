# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "numba"]
# ///
"""Does this computer give exactly the bytes every other one does? Runs pred.py and plain.py, both ways, on fixed.json. About ten seconds.

  uv run check.py          compare
  uv run check.py --write  after changing the design or the trained file on purpose: record new expected bytes
"""
import json, sys, hashlib, platform, pred, plain
# made-up contacts in all three styles, then odd cases. Each list is one contact, remembered from line to line.
TALK = [["CQ CQ CQ DE K1ABC K1ABC K1ABC PSE K", "K1ABC DE W9XYZ W9XYZ KN", "W9XYZ DE K1ABC GM ES TNX FER CALL = UR RST 579 579 = NAME SAM SAM = QTH BANGOR ME = HW? W9XYZ DE K1ABC KN", "K1ABC DE W9XYZ = R R FB SAM = UR 599 = NAME PAT = QTH MADISON WI = RIG 100 W TO DIPOLE UP 40 FT = WX SNOW 28 F = BK", "W9XYZ DE K1ABC = TNX PAT 73 73 SK"],
        ["Hi Pat, copy you fine on 7.104 MHz tonight.", "The generator's running again, but we need 20 litres of fuel & fresh batteries by Friday.\nRoad is open as far as the bridge.", "ok, will pass that along. Anything else?", "No, that is all. Thanks, and 73!"],
        ["CQ CQ de K1ABC K1ABC K", "K1ABC de W9XYZ. Good evening Sam, ur RST 579. Name Pat, QTH Madison, WI.", "W9XYZ DE K1ABC. FB PAT, NICE SIGNAL TONIGHT.", "k1abc de w9xyz. rig is 100 watts to a dipole up 40 feet.", "Same dipole here, hi hi. 73 Pat", "VK3ABC de EA5XYZ. My grid is IM98, QTH Valencia.", "EA5XYZ DE VK3ABC QTH MELBOURNE GRID QF22", "My locator is IO91wm, OK?"],
        ["", "a", "\n", "   ", "E E", "0123456789", "~!@#$%^&*()_+{}|:\"<>?[]\\;',./`-=", "zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz", "xQ7#kV9@bZ2!mW4$", "THE QUICK brown fOX JUMPS over THE lazy DOG " * 6]]
def main():
    file = pred.load.__globals__["__file__"].replace("pred.py", "model.bin"); model = hashlib.sha256(open(file, "rb").read()).hexdigest(); made = []; bad = 0
    want = None if "--write" in sys.argv else json.load(open("fixed.json"))
    if want and want["model"] != model: sys.exit("model.bin is not the one fixed.json was made with")
    for n, talk in enumerate(TALK):
        A, B, C, D = pred.load(), pred.load(), plain.Plain(), plain.Plain(); row = []
        for i, m in enumerate(talk):
            c = A.send(m); p = C.send(m); row.append(c.hex()); ok = c == p and B.take(c) == m and D.take(c) == m and (want is None or want["bytes"][n][i] == c.hex()); bad += not ok
            if not ok: print("DIFFERENT:", repr(m[:50]), c.hex()[:40], p.hex()[:40])
        made.append(row)
    print(f"{sum(map(len, TALK))} messages, {sum(len(m) for t in TALK for m in t)} letters, {sum(len(x) // 2 for r in made for x in r)} bytes on {platform.machine()}, Python {platform.python_version()}:", f"{bad} WRONG" if bad else "all exactly right")
    if want is None and not bad: json.dump(dict(model=model, talk=TALK, bytes=made), open("fixed.json", "w"), indent=1)
    sys.exit(bool(bad))
if __name__ == "__main__": main()
