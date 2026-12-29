"""Round 2: the default `final` (64-valued code), from the copy of limit/final/ pinned at 03:49 (snap2/). mended: the same modem with the code of limit/nonbin/nb.py as of 03:49 (snap2/nbmend.py), which takes any message size."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent)); import bench
sys.path[:0] = [str(HERE / "snap2")]; from final import modem as M; import nbmend
assert all("snap2" in m.__file__ for m in (M, M.stream, M.turbo, M.nbc)); sys.path.remove(str(HERE / "snap2"))
final, today, patient = M.final, bench.today, bench.patient
def mended(size):
    keep = M.nbc.Code; M.nbc.Code = nbmend.Code
    try: return M.final(size)
    finally: M.nbc.Code = keep
