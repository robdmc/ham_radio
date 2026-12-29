"""What each of the three bits of a symbol gets alone (one pass, Gray), as a share of all the signal carries: sets the split of the message in split.py."""
import re
src = open("../scratch/bicm.py").read().replace("bits=bits(post),", "bits=np.array([1 + np.mean(np.log2(np.where(bit[v[use], j] == 1, post[use] @ bit[:, j], post[use] @ (1 - bit[:, j])))) for j in range(b)]),")
exec(src.split('if __name__')[0])
for snr in (-18, -15, -12, -9, -6, -3, 0): r = [run(8, 30, 20000, snr, s) for s in (1, 2)]; w = np.mean([q["whole"] for q in r]); b = np.mean([q["bits"] for q in r], 0); print(snr, "whole", round(w, 3), "bits", b.round(3), "shares", (b / w).round(3))
