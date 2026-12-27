# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Write qso.txt, the example contacts read at startup: every sample contact in test.json, properly capitalized, callsigns replaced by made-up ones. For use on the air, not for testing on the same contacts."""
import json, random
from case import natural
from made import swap
Q = json.load(open("test.json"))["qso"]
open("qso.txt", "w").write("# Example contacts read at startup, one transmission a line. Both ends need the same file.\n" + "\n".join(m for s, v in Q.items() for m in swap([natural(m) for m in v], random.Random(s))) + "\n")
