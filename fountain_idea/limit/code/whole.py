"""Work of a whole reception, from the first possible try (since = 0), on benchmark signals: python whole.py CHANNEL SNR SEEDS MODEM..."""
import sys, time; sys.path.insert(0, ".."); import bench, numpy as np, codemodems as cm
ch, snr = sys.argv[1], float(sys.argv[2]); a, b = map(int, sys.argv[3].split(":"))
for name in sys.argv[4:]:
    m = getattr(cm, name)(128); T, W, C = [], [], []
    for i in range(a, b):
        msg, path, noise = (np.random.default_rng([i, k]) for k in range(3)); body = msg.bytes(128); x = m.send(body); d, H = bench.draw(ch, path); y = np.r_[np.zeros(2000), bench.through(x, d, H), np.zeros(400)]; y = y + noise.normal(size=(len(y), 2)) @ [1, 1j] * np.sqrt(8000 / 3000 / 10 ** (snr / 10) / 2)
        c0 = time.process_time(); r = m.receive(y, 0.); C.append(time.process_time() - c0); T.append(r[1] if r and r[0] == body else 40.); W.append(m.effort)
    print(f"{ch} {snr} {name:9s} airtime {np.mean(T):6.2f} effort {np.mean(W):6.0f} listen-seconds, {np.mean(C):5.1f} s of processor", flush=True)
