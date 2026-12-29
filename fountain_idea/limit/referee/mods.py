"""The modems under test, from the copy of limit/final/ pinned at 01:53 (snap/), so that edits there cannot move the results. claimed: the stream of the claim (final_weak since 01:52); newer: what `final` names since 01:52."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent)); import bench
sys.path.insert(0, str(HERE / "snap")); from final import modem as M
assert "snap" in M.__file__ and "snap" in M.stream.__file__ and "snap" in M.turbo.__file__
sys.path.remove(str(HERE / "snap"))
claimed, newer = M.final_weak, M.final
today, patient = bench.today, bench.patient
def turn(size, at): return M.Modem(size, 40., rule="ladder", passes=16, skip=4., weak=200., parity="g11", plan=(("8hs2", at), ("2rc3", None)))
def scaled(size): return turn(size, 4.5 * (8 * size + 24) / 1048)      # the claimed stream with the turn moved in step with the message length; the same thing at 128 bytes
