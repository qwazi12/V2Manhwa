"""THE HAND SWAP, ALONE. swap_test.py WORK OUT.json   Works on decoded frames in memory; writes no picture or video. Rule CUT-01 of check2.py, same limit.
control: the swap is removed (the pictures after it are shifted by the size of the jump's own neighbours: the frame before is held) -> the rule must pass there.
fault:   an unrelated picture is put inside a steady shot where there was no jump -> the rule must fail there."""
import json, math, subprocess, sys, numpy as np
W, O = sys.argv[1:]; C = json.load(open(W + '/camera.json')); out = []
for r in (24, 48, 60):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{W}/The Last Step - {r} fps.mp4', '-vf', 'scale=480:270:flags=area,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout; V = np.frombuffer(raw, np.uint8).reshape(-1, 270, 480).astype(np.int16)
    cut = sorted({math.ceil(s[1] * r - 1e-6) for s in C['shots'][1:]} - {math.ceil(4.0 * r - 1e-6)}); e0, e1 = math.ceil(5.6 * r - 1e-6), math.ceil(7.0 * r - 1e-6)
    def bad(V): D = [0.] + [float(np.abs(b - a).mean()) for a, b in zip(V, V[1:])]; lo = min(D[c] for c in cut); return [i for i in range(1, len(D)) if i not in cut and D[i] >= lo]
    b0 = bad(V); U = V.copy(); U[b0[0]:e1] = V[b0[0] - 1]; F = U.copy(); m = math.ceil(1.0 * r); F[m:math.ceil(2.0 * r)] = V[math.ceil(6.5 * r)]
    # holding one picture also changes the cut out of the shot, so the control is judged inside the shot only
    out.append(dict(fps=r, original=b0, swap_removed=[i for i in bad(U) if e0 < i < e1], swap_put_at=m, fault_found=bad(F)))
json.dump(out, open(O, 'w'), indent=1); print(*out, sep='\n'); sys.exit(not all(o['original'] and not o['swap_removed'] and o['swap_put_at'] in o['fault_found'] for o in out))
