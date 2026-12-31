"""ADAPTER (audit only). Puts the Last Step movement (240 samples a second, flat x/y) into the studio's bake format so the ORIGINAL gates can read it.
  python3 adapter.py MOVEMENT.json CAMERA.json FPS OUT.json [--raw]
Changes no motion. What it has to supply, because the sample never had it, is listed here so nobody mistakes it for evidence:
  depth      the sample is flat. The only depths it states are those of its grey preview (stage3d.py SEG): arms +-0.2 m, legs +-0.1 m.
             Contacts are judged with every depth at 0 (--flat): the drawings are flat, and +-0.2 m would put two gripping hands 0.4 m apart by assumption.
  floor      the sample's planted ankle is 0.095 m up, the studio's is 0.07 m for a 1.75 m body. The whole world is lowered 0.025 m, bodies unchanged.
  rig report the sample writes none. `over` is its own foot miss; arm miss, neck and path are not reported. --raw leaves the report out, as the sample does.
  no camera  shots N and E are drawings with no camera. They get the grey preview's stand-in, and nothing about their framing is judged."""
import json, math, sys
DROP = .025
HEIGHT = lambda d: round(d['sole'] + d['th'] + d['sh'] + d['hipneck'] + 2 * d['head'] * .75, 3)
def bake(M, C, fps, raw=False, flat=False):
    hz = M['hz']; step = hz // fps; F = M['frames']; O = dict(fps=fps, unit='m', places={}, h={w: HEIGHT(M['dim'][w]) for w in 'HP'}, hair={}, frames=[], stones={}); span = {s[0]: s[1:] for s in C['shots']}
    for n in range(round(M['seconds'] * fps)):
        i = n * step
        if i >= len(F): break
        f = F[i]; sh = C['cam'][i]['shot']; J = {}; D = {}
        for w in 'HP':
            q = f[w]; s = -q['face']; a, h = q['lean'], q['head']; p = lambda k, z: [q[k][0], q[k][1] - DROP, z]
            hd = [q['neck'][0] - math.sin(h) * .2, q['neck'][1] + math.cos(h) * .2 - DROP, 0.]
            j = dict(hip=p('hip', 0.), neck=p('neck', 0.), head=hd, spine=[-math.sin(a), math.cos(a), 0.], chestf=[s * math.cos(a), s * math.sin(a), 0.], nose=[s * math.cos(h), s * math.sin(h), 0.], face=[float(s), 0., 0.])
            for S, za, zl in ((('L', 0., 0.), ('R', 0., 0.)) if flat else (('L', .2, .1), ('R', -.2, -.1))): j.update({S + 'sh': p('sh', za), S + 'elbow': p('elb' + S, za), S + 'hand': p('hand' + S, za), S + 'hip': p('hip', zl), S + 'knee': p('knee' + S, zl), S + 'ankle': p('ank' + S, zl), S + 'wrist': p('wr' + S, za)})
            J[w] = j
            if not raw: D[w] = dict(over=max(0., q['miss']) / O['h'][w], arm=0., turn=0., lift=0., pole=0, motion='run' if f['t'] < (2.04 if w == 'P' else 2.6) else '', seen=1., neck=math.degrees(h - a), moving=False, root=[q['hip'][0], 0., 0.])
        c = C['cam'][i]
        if sh in 'NE': eye, look, fov, roll = [.4, .95, -4.5], [.4, .95, 0.], 39.6, 0.
        else:                                                     # from what the camera recorded: where (0,0) and (1,0) of the deck plane fall on a 960 x 540 picture
            ex = [c['x'][0] - c['o'][0], c['x'][1] - c['o'][1]]; k = math.hypot(*ex); u = [ex[0] / k, ex[1] / k]; d = [480 - c['o'][0], 270 - c['o'][1]]; X = (d[0] * u[0] + d[1] * u[1]) / k; Y = (d[0] * u[1] - d[1] * u[0]) / k; w_ = 960 / k; eye, look, fov, roll = [X, Y - DROP, -w_ * 50 / 36], [X, Y - DROP, 0.], math.degrees(2 * math.atan(18 / 50)), math.degrees(math.atan2(ex[1], ex[0]))
        O['frames'].append(dict(t=round(f['t'], 4), n=sh, what='', eye=eye, look=look, fov=fov, roll=roll, J=J, diag=D, st={}))
    return O
if __name__ == '__main__': json.dump(bake(json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), int(sys.argv[3]), '--raw' in sys.argv, '--flat' in sys.argv), open(sys.argv[4], 'w'))
