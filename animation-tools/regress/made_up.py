"""MADE-UP PEOPLE AND PICTURES for regress/f_all.py: the commands of its projects' stages. A helper, not a suite.
Everything is plain shapes on the bodies of character/fixture.py. The painter works out its own picture from the movement and the camera; it shares no code with the gates.

  made_up.py skeleton SHEET OUT.json
  made_up.py move SPEC OUT.json SKELETON...           motion-3: people who stand, raise an arm, turn the head
  made_up.py view SPEC MOTION CAMERA.json PLAN.json   camera-1 and picture-plan-2
  made_up.py cel SPEC ID OUT.json                     one drawn layer: the colours of one part
  made_up.py paint SPEC MOTION CAMERA PLAN OUT_DIR CEL...     rendered-2 and one video for each rate
  made_up.py cues SPEC MOTION OUT.json                sound-plan-2
  made_up.py sound SPEC SOUND-PLAN OUT_DIR            the mix and soundtrack-1

SPEC is the project's own declared data: {hz, seconds, fps:[..], people:[{id, x, does}], faults:{name: value}}. A fault is something a real worker could get wrong."""
import copy, hashlib, json, math, subprocess, sys, wave
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parent.parent
for d in ('studio', 'character', 'gates'): sys.path.append(str(R / d))
W, H = 320, 240
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
load = lambda p: json.loads(Path(p).read_text())
def save(p, d): Path(p).parent.mkdir(parents=True, exist_ok=True); Path(p).write_text(json.dumps(d)); return sha(p)
ease = lambda u: (lambda v: v * v * v * (v * (6 * v - 15) + 10))(min(1., max(0., u)))
BONES = {'torso': ('C', 'pelvis', 'chest', .27), 'head': ('C', 'neck', 'head_top', .2), 'upper': ('S', 'shoulder', 'elbow', .09), 'fore': ('S', 'elbow', 'wrist', .08), 'hand': ('S', 'wrist', 'middle2', .09),
         'thigh': ('S', 'hip', 'knee', .13), 'shin': ('S', 'knee', 'ankle', .11), 'boot': ('S', 'heel', 'toe', .1)}
TINTS = [[[60, 60, 170], [190, 160, 60]], [[60, 150, 70], [170, 80, 170]], [[170, 100, 50], [60, 170, 190]]]


def parts():
    out = []
    for name, (side, a, b, w) in BONES.items(): out += [(name, 'C', [a, b], w)] if side == 'C' else [(name, s, [s + a, s + b], w) for s in 'LR']
    return out
def ident(who, name, side): return f'{who}.{side}.{name}'
def colours(spec, who, name, side):
    n = [p['id'] for p in spec['people']].index(who) + spec.get('tint', 0); a, b = TINTS[n % 3]; k = [q[0] for q in parts()].index(name)
    shift = lambda c, i: [int(np.clip(v + ((k * 37 + i * 29 + j * 53) % 60) - 30, 25, 225)) for j, v in enumerate(c)]
    even = lambda c, light: [int(np.clip(v * light / (.114 * c[0] + .587 * c[1] + .299 * c[2]), 5, 250)) for v in c]      # every colour equally light, so that only the shading says where the light is
    return [even(shift(a, 0), 128), even(shift(b, 1), 122)]


# ---------------------------------------------------------------- movement
def standing(person):
    import articulation as AR
    return dict(copy.deepcopy(AR.STAND if person['does'] == 'spread' else AR.two(shoulder=dict(abd=5), elbow=dict(flex=4))), root=dict(yaw=person.get('yaw', 0)))
def move(spec_file, out, *skeletons):
    import skeleton as SK, temporal as T
    spec = load(spec_file); bad = spec.get('faults', {}); hz = spec['hz']; n = round(hz * spec['seconds']) + 1; odd = 2 * (hz // spec['fps'][0]) + 1; rows = [dict(i=i, actors={}) for i in range(n)]; contacts, bodies = [], {}
    by = {load(p)['character']: Path(p) for p in skeletons}
    for person in spec['people']:
        who, s = person['id'], SK.load(by[person['body']]); bodies[who] = dict(path=by[person['body']].name, sha256=sha(by[person['body']]), species='human')
        rest = s.grounded({'root': dict(yaw=0)}); P, M = s.fk(rest, frames=True); low = min(q[1] for q in s.patch('Lsole', P, M)['points'])
        for i in range(n):
            t = i / hz; u = ease(t / spec['seconds']); pose = {'root': dict(yaw=0), 'Lshoulder': dict(abd=10 + (55 * u if person['does'] == 'raise' else 4 * u)), 'Rshoulder': dict(abd=10), 'Lelbow': dict(flex=5 + 30 * u), 'neck': dict(turn=0)}
            if person['does'] in ('spread', 'hang'): pose = standing(person)
            if person['does'] == 'nod': pose['neck'] = dict(flex=12 * u)
            pose.pop('neck', None) if not pose.get('neck', {}).get('flex') else None
            pose = s.grounded(pose); pose['root']['pos'][0] += person['x']; pose['root']['pos'][1] -= low
            if bad.get('slow slide') == who: pose['root']['pos'][2] += .10 * t / spec['seconds']
            root, local = s.to_local(pose); root['q'] = [float(v) for v in root['q']]; local = {j: [float(v) for v in local.get(j, (1., 0., 0., 0.))] for j in T.TURNING}
            if bad.get('off-grid head flip') == who and i == odd: local['head'] = [0., 0., 1., 0.]                 # half a turn, on one native sample that no 24 frame shows
            J = s.fk_local(root, local)
            if bad.get('reversed thumb') == who:                                                                   # the thumb on the wrong side of its palm, in joints and turns alike
                w = J['Rwrist']; along = J['Rhand'] - w; along = along / np.linalg.norm(along); across = J['Rindex1'] - J['Rlittle1']; across = across - along * (across @ along); across = across / np.linalg.norm(across)
                for k in range(1, 5): J[f'Rthumb{k}'] = J[f'Rthumb{k}'] - 2 * across * ((J[f'Rthumb{k}'] - w) @ across)
            rows[i]['actors'][who] = dict(root=root, local=local, joints={j: [round(float(v), 6) for v in q] for j, q in J.items()})
        for side in 'LR':
            for part, patch in (('foot', 'sole'), ('toes', 'toe')):
                contacts.append(dict(id=f'{who}-{side}{part}', a=dict(actor=who, part=side + part, patch=side + patch), b=dict(object='ground', surface='ground', patch=None), mode='plant', i=dict(approach=None, acquire=0, hold=[0, n - 1], release=n - 1), load=dict(claim=.5, unit='BW'), reason='stands'))
    people = [p['id'] for p in spec['people']]; still = lambda v: [dict(p=v, q=[1, 0, 0, 0])]
    if bad.get('bad grip'): a, b = people[:2]; contacts.append(dict(id='grip', a=dict(actor=a, part='Rhand', patch='Rpalm'), b=dict(actor=b, part='Lforearm', patch='Lwrist_ring_outer'), mode='grip', i=dict(approach=0, acquire=10, hold=[20, n - 20], release=n - 10), load=dict(claim=60, unit='N'), reason='holds on'))
    ground = dict(id='ground', static=True, transforms=still([0, 0, 0]))
    if bad.get('carried platform'):                                       # the ground under everybody rises and falls, and nobody's weight on it changes
        ground = dict(id='ground', static=False, transforms=[still([0, round(.25 * math.sin(2 * math.pi * 2 * i / hz), 6), 0])[0] for i in range(n)])
        for i, r in enumerate(rows):
            for a in r['actors'].values():
                up = ground['transforms'][i]['p'][1]; a['root']['p'][1] += up
                for q in a['joints'].values(): q[1] += up
    d = dict(format='motion-3', hz=hz, samples_n=n, basis=bad.get('basis', 'rh-yup-m'), skeletons=bodies, surfaces=[dict(id='ground', object='ground', material='stone', friction=dict(value=.8, source='made up'), local=[[-4., 0., -4.], [-4., 0., 4.], [4., 0., 4.], [4., 0., -4.]])],
             objects=[ground], presence={p: [dict(i=[0, n - 1], state='present', reason='')] for p in people}, samples=rows, contacts=contacts, events=[])
    if bad.get('missing sample'): del d['samples'][odd]
    if bad.get('boolean clock'): d['samples'][0]['i'], d['samples'][1]['i'] = False, True
    save(out, d)


# ---------------------------------------------------------------- camera and picture plan
def row_of(eye, fov, size=(W, H)): x, y, z = eye; w, h = size; k = w / 2 / math.tan(math.radians(fov) / 2); return [[k, 0, -w / 2, w / 2 * z - k * x], [0, -k, -h / 2, h / 2 * z + k * y], [0, 0, -1, z]]
def eye_at(spec, i): return ([0., .9, 9.], 13.) if spec.get('canvas') else ([.1 * i / (spec['hz'] * spec['seconds']), 1., 5.2], 32)
def view(spec_file, motion, camera, plan):
    spec, M = load(spec_file), load(motion); last = M['hz'] * spec['seconds']; last = round(last); step = math.gcd(*[M['hz'] // f for f in spec['fps']]); bad = spec.get('faults', {})
    hc = save(camera, dict(format='camera-1', samples=dict(S1=[dict(i=i, matrix=row_of(*eye_at(spec, i), spec.get('canvas', (W, H)))) for i in range(0, last, step)])))
    cast = {p['id']: dict(parts=[dict(id=ident(p['id'], n, s), name=n, side=s, bone=b, width=w, colours=colours(spec, p['id'], n, s)) for n, s, b, w in parts()]) for p in spec['people'] if p['id'] != bad.get('unchecked background actor')}
    save(plan, dict(format='picture-plan-2', fps=[[f, 1] for f in spec['fps']], size=spec.get('canvas', [W, H]), shots=[dict(id='S1', i=[0, last])], actors=cast, set=[], light=dict(toward=[-1, 1, .3]), motion=dict(sha256=sha(motion)), camera=dict(sha256=hc)))
def cel(spec_file, which, out): spec = load(spec_file); who, side, name = which.split('.'); save(out, dict(shows=which, colours=colours(spec, who, name, side)))


# ---------------------------------------------------------------- pictures
def paint(spec_file, motion, camera, plan, out, *cels):
    """each layer is cited as the first version of its file, which is what the projects of f_all.py give"""
    import cv2
    from manifest import fingerprint
    spec, M, P = load(spec_file), load(motion), load(plan); bad = spec.get('faults', {}); out = Path(out); (out / 'i').mkdir(parents=True, exist_ok=True); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    layer = {load(c)['shows']: dict(id='cel:' + Path(c).stem, version=1, fingerprint=fingerprint('cel', sha(c), [], None, None, False), sha256=sha(c)) for c in cels}; tint = {load(c)['shows']: load(c)['colours'] for c in cels}
    def png(name, a): data = cv2.imencode('.png', a, [cv2.IMWRITE_PNG_COMPRESSION, 1])[1].tobytes(); (out / f'i/{name}.png').write_bytes(data); return dict(path=f'i/{name}.png', sha256=hashlib.sha256(data).hexdigest())
    back = np.stack([95 + 20 * np.sin(xx / 37), 150 + 25 * yy / H, 175 + 20 * np.sin(yy / 23)], -1).astype(np.uint8); plate = png('plate', back); rates = {}
    for fps in spec['fps']:
        docs, raw = [], b''
        for n in range(round(spec['seconds'] * fps)):
            i = n * M['hz'] // fps; eye, fov = eye_at(spec, i); k = W / 2 / math.tan(math.radians(fov) / 2); px = lambda p: np.array([W / 2 + k * (p[0] - eye[0]) / (eye[2] - p[2]), H / 2 - k * (p[1] - eye[1]) / (eye[2] - p[2]), eye[2] - p[2]]); rows = []
            for who, a in P['actors'].items():
                if bad.get('omitted actor') == who: continue
                J = M['samples'][i]['actors'][who]['joints']
                for p in a['parts']:
                    q0, q1 = px(J[p['bone'][0]]), px(J[p['bone'][1]]); shift = np.zeros(3)
                    if bad.get('detached boot') == p['id'] and n >= 2: shift[1] = 16
                    q0, q1 = q0 + shift, q1 + shift; w = p['width'] * k * (1 / q0[2] + 1 / q1[2]) / 2; d = q1[:2] - q0[:2]; v = np.clip(((xx - q0[0]) * d[0] + (yy - q0[1]) * d[1]) / max(d @ d, 1e-9), 0, 1)
                    rows.append([p, who, q0[2] + v * (q1[2] - q0[2]), np.hypot(xx - q0[0] - v * d[0], yy - q0[1] - v * d[1]) <= w / 2, {b: [round(float(z), 3) for z in q[:2]] for b, q in zip(p['bone'], (q0, q1))}, (q0[:2] + q1[:2]) / 2, np.linalg.norm(d) / 2 + w / 2, p['id']])
            if bad.get('extra limb') and n == 5: r = copy.deepcopy(next(r for r in rows if r[7] == bad['extra limb'])); r[3] = np.roll(np.roll(r[3], -45, 1), -30, 0); r[5] = r[5] + [-45, -30]; r[4] = {}; r[7] += '-again'; rows.append(r)
            im = back.copy(); depth = np.stack([np.where(r[3], r[2], np.inf) for r in rows]); ids = np.where(np.isfinite(depth.min(0)), depth.argmin(0), -1)       # the nearest part at every pixel
            for r in range(len(rows)):
                p, who, _, _, _, mid, rad, name = rows[r]; m = ids == r; g = ((mid[0] - xx) + (mid[1] - yy)) / rad / 1.4; c = tint[p['id']]; base = np.array(c[0], float)[None, None] * np.ones((H, W, 3)); base[yy > mid[1]] = c[1]; im[m] = np.clip(base * (1 + .16 * g[..., None]), 0, 255)[m]
            expected, seen = [], []
            for r, (p, who, _, m, marks, _, _, name) in enumerate(rows):
                v = ids == r; state = 'out' if not m.any() else 'occluded' if not v.any() else 'partial' if (m & ~v).any() or m[[0, -1]].any() or m[:, [0, -1]].any() else 'visible'
                said = dict(id=name, actor=who, name=p['name'], side=p['side'], state=state, occluded_by=sorted({rows[q][7] for q in np.unique(ids[m]) if q >= 0}) if state == 'occluded' else [])
                if bad.get('missing hand called hidden') == name: said.update(state='occluded', occluded_by=[ident(who, 'torso', 'C')])
                if not name.endswith('-again'): expected.append(said)
                if bad.get('missing hand called hidden') == name: im[v] = back[v]; m = rows[0][3]; v = np.zeros((H, W), bool)     # not painted, and the mask of another part handed in for it
                if m.any(): seen.append(dict(id=name, amodal=png(f'{fps}-{n}-{r}-whole', m.astype(np.uint8) * 255), visible=png(f'{fps}-{n}-{r}', v.astype(np.uint8) * 255) if v.any() else None, layer=layer[p['id']]['id'], landmarks=marks if v.any() else {}))
            if bad.get('cut hand in the picture only'):                                       # masks, landmarks and layers say all is well; the finished pixels have a gap at the wrist
                r = next(r for r in rows if r[7] == bad['cut hand in the picture only']); b = np.array(list(r[4].values())[0]); gap = r[3] & (np.hypot(xx - b[0], yy - b[1]) < 5); im[gap] = back[gap]
            who_ = dict(source='observer' if bad.get('renderer says observer') else 'renderer', observer=dict(name='made-up painter', version='1'), parts=seen)
            docs.append(dict(format='parts-2', fps=[fps, 1], shot='S1', frame=bool(n) if bad.get('boolean frames') and n < 2 else n, i=i, image=dict(png(f'{fps}-{n}', im), width=W, height=H), plate=plate, projection=dict(matrix=row_of(eye, fov), width=W, height=H),
                             bound_to=dict(motion=sha(motion), camera=sha(camera), plan=sha(plan), skeleton={a: x['sha256'] for a, x in M['skeletons'].items()}, layers=[layer[p['id']] for p in {r[0]['id']: r[0] for r in rows}.values()]), expected=dict(source='plan+projection', parts=expected), observed=who_)); raw += im.tobytes()
        f = out / f'film-{fps}.mov'; late = ['-output_ts_offset', '1.000'] if bad.get('video starts late') else []
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-c:v', 'png', '-pix_fmt', 'rgb24', '-video_track_timescale', '48000', *late, str(f)], input=raw, check=True); rates[str(fps)] = dict(frames=docs, video=dict(path=f.name, sha256=sha(f)))
    save(out / 'rendered.json', dict(format='rendered-2', rates=rates))


def drawings(spec_file, motion, camera, plan, body, sheet, out, *cels):
    """drawings-1: one person, one frame, drawn part by part on the skeleton by the rasteriser of character/fixture.py. A fault moves or cuts drawn parts, never the skeleton"""
    import fixture as X, skeleton as SK, assembly as AS
    from manifest import fingerprint
    spec, M, C, S = load(spec_file), load(motion), load(camera), load(sheet); bad = spec.get('faults', {}); person = spec['people'][0]; w, h = spec['canvas']; s = SK.load(body); a = M['samples'][0]['actors'][person['id']]
    pose = s.grounded(standing(person)); pose['root']['pos'] = a['root']['p']; P, T = s.fk(pose, frames=True); off = max(np.linalg.norm(P[j] - np.array(q)) for j, q in a['joints'].items())
    if off > 1e-4: raise SystemExit(f'the drawn pose is {off} m off the movement')
    view = next(x for x in C['samples']['S1'] if x['i'] == 0); eye = dict(matrix=view['matrix'], width=w, height=h); L = X.paint(s, S, P, T, eye)
    for name, side in (('detached hand', 'hand'), ('detached boot', 'foot')):
        if name in bad: k = (bad[name], side); L[k] = L[k].moved(*((22, 0) if side == 'hand' else (0, 16)))
    if 'hole under the neck' in bad:                                     # paint missing in the trunk, where the neck in front of it hides the hole
        t, n = L['C', 'torso'], L['C', 'neck']; both = t.mask & n.mask; ys, xs = np.nonzero(both); t.mask[(np.abs(np.arange(h)[:, None] - ys.mean()) < 6) & (np.abs(np.arange(w)[None] - xs.mean()) < 9) & both] = False
    img, shows = X.compose(L); out = Path(out); cite = {Path(c).stem: dict(id='cel:' + Path(c).stem, version=1, fingerprint=fingerprint('cel', sha(c), [], None, None, False), sha256=sha(c)) for c in cels}
    ev = X.evidence(out / 'f0', s, S, person['id'], P, eye, L, img, shows, dict(motion=sha(motion), skeleton=sha(body), camera=sha(camera), plan=sha(plan), layers=list(cite.values())), dict(shot='S1', frame=0, i=0, fps=[spec['fps'][0], 1]), 'renderer')
    for p in ev['observed']['parts']: p['layer'] = 'cel:' + p['id']
    save(out / 'drawings.json', dict(format='drawings-1', frames=[ev], base='f0', reviews=[]))


# ---------------------------------------------------------------- the older drawing check
def legacy(spec_file, out):
    """art-records-1 with its pack and drawn files: one older figure on four frames. A fault cuts the drawn hand or foot off; every named point stays where it was"""
    import cv2
    sys.path.append(str(R / 'finish')); import guides as GD, fixture_art as FA
    bad = load(spec_file).get('faults', {}); out = Path(out); (out / 'cels').mkdir(parents=True); n = 4; body = lambda k: {j: [x + .3 * k, y, 0] for j, (x, y) in dict(hip=(0, 1.), neck=(0, 1.5), head=(0, 1.7), Lsh=(-.2, 1.45), Rsh=(.2, 1.45), Lelbow=(-.35, 1.2), Relbow=(.35, 1.2), Lhand=(-.5, .95), Rhand=(.5, .95), Lhip=(-.1, 1.), Rhip=(.1, 1.), Lknee=(-.12, .5), Rknee=(.12, .5), Lankle=(-.14, .05), Rankle=(.14, .05)).items()}
    B = dict(fps=24, frames=[dict(t=i / 24, n=i, what='', eye=[0, 1.2, -5.], look=[0, 1.1, 0], fov=50, roll=0, J=dict(guard=body(i / 3)), st={}) for i in range(n)], h=dict(guard=1.75), hair=dict(guard=0), places=[], stones={}); hm = save(out / 'pack/movement.json', B)
    save(out / 'pack/guides.json', dict(canvas=[GD.W, GD.H], shots=[dict(id='S1', timeline=[0, n - 1])], movement=dict(sha256=hm))); names = dict(head='head_center', hip='pelvis', Lhand='left_wrist', Rhand='right_wrist', Lankle='left_foot', Rankle='right_foot'); recs = []
    for i in range(0, n, 2):
        P = GD.actor2d(B['frames'][i], 'guard'); f = FA.figure(P, (60, 60, 220), GD.W, GD.H); yy, xx = np.mgrid[0:GD.H, 0:GD.W]
        for name, j in (('detached hand', 'hand'), ('detached boot', 'ankle')):
            if name in bad: q = P[bad[name] + j]; r = np.hypot(xx - q[0], yy - q[1]); f[(r > 7) & (r < 13)] = 0
        cv2.imwrite(str(out / f'cels/c{i}.png'), f)
        recs.append(dict(shot='S1', exposure=[i, i + 1], members=['guard'], cel=dict(path=f'c{i}.png', sha256=sha(out / f'cels/c{i}.png'), canvas_px=[GD.W, GD.H]), actors=[dict(actor_id='guard', landmarks=[dict(id=l, xy=[round(P[j][0] + .8, 2), round(P[j][1] - .6 - i / 3, 2)], visibility='visible', method='independent_observer', uncertainty_px=2) for j, l in names.items()])]))
    save(out / 'observations.json', dict(version='made up', records=recs)); save(out / 'records.json', dict(format='art-records-1', pack='pack', observations='observations.json', cels='cels'))


# ---------------------------------------------------------------- sound
CUES = [('tap', .25, 320), ('knock', .6, 140)]
def cues_of(spec): return CUES + [('footstep', .8, 220)] * bool(spec.get('footstep'))
def cues(spec_file, motion, out):
    spec = load(spec_file); L = spec['seconds']
    save(out, dict(format='sound-plan-2', seconds=L, sample_rate=48000, rates=spec['fps'], cues=[dict(id=i, kind='tap', t=t * L, source=spec['people'][0]['id'], tolerance=.03) for i, t, _ in cues_of(spec)], unheard=[], silences=[], loudness=dict(lufs=-20, tolerance=2), motion=dict(sha256=sha(motion))))
def sound(spec_file, plan, out):
    spec = load(spec_file); out = Path(out); out.mkdir(parents=True, exist_ok=True); sr = load(plan)['sample_rate']; L = spec['seconds']; bad = spec.get('faults', {})
    x = .0045 * np.random.default_rng(7).standard_normal(round(L * sr)); n = int(.09 * sr); t = np.arange(n) / sr
    for i, at, f in cues_of(spec):
        if bad.get('missing cue') != i: s = int(at * L * sr); x[s:s + n] += .3 * (np.sin(2 * np.pi * f * t) + .5 * np.random.default_rng(f).standard_normal(n)) * np.exp(-t * 55)
    def wav(name, y): w = wave.open(str(out / name), 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.repeat(np.clip(y, -1, 1)[:, None], 2, 1) * 32767).astype('<i2').tobytes()); w.close()
    import soundtrack as SN
    wav('mix.wav', x); wav('mix.wav', x * 10 ** ((-20 - SN.lufs(out / 'mix.wav')) / 20)); ref = dict(path='mix.wav', sha256=sha(out / 'mix.wav')); save(out / 'soundtrack.json', dict(format='soundtrack-1', files=[dict(ref, rate=f) for f in spec['fps']], mix=ref))


def convert(source, out, how=''):
    """older geometry through the converter; 'changed' alters one number of the receipt afterwards"""
    sys.path.append(str(R / 'grey3d')); import motion3_conversion as MC
    b = MC.convert(Path(source).read_bytes(), sha(source))
    if how == 'changed': d = json.loads(b); d['output']['records'][0]['value'][0] += 1.; b = MC.canonical_bytes(d)
    Path(out).write_bytes(b)


def skeleton(sheet, out):
    import skeleton as SK
    SK.save(SK.build(load(sheet), sha(sheet)), out)


if __name__ == '__main__':
    if len(sys.argv) < 2: print('a helper of regress/f_all.py; nothing to run by itself'); sys.exit(0)
    dict(convert=convert, skeleton=skeleton, move=move, view=view, cel=cel, paint=paint, drawings=drawings, legacy=legacy, cues=cues, sound=sound)[sys.argv[1]](*sys.argv[2:])
