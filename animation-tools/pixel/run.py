"""Pixel output runner (pix-1): one command from a movement file to a pixel-animated clip with evidence.

    python3 pixel/run.py PROJECT.json --bake MOVEMENT.json --out OUT_DIR [--blender PATH] [--panels DIR] [--grey DIR] [--until STAGE]

Stages, each timed and recorded in OUT_DIR/receipt.json:
  plan      drawing cadence per actor (ones, twos, threes) from the movement itself
  passes    Blender: kit figures and place, low-resolution id / light / shadow pictures
  pixelize  palette, bands, outlines, faces, sky, dust -> small and enlarged frames
  encode    24 fps video from the enlarged frames (whole-pixel enlargement only)
  checks    pixel-specific checks (pixel/checks.py)
  sheets    contact sheet and comparisons (pixel/sheets.py)
The receipt lists every input and output by sha256 with the tool versions, so a clip can be
traced to the exact movement, kit and code that made it. Nothing is drawn or placed by hand
between stages. Missing input stops the run with the name of what is missing.
"""
import json, sys, os, subprocess, time, hashlib, platform, math

HERE = os.path.dirname(os.path.abspath(__file__)); STAGES = ['plan', 'passes', 'pixelize', 'encode', 'checks', 'sheets']
JOINTS = ('hip', 'head', 'Lhand', 'Rhand', 'Lankle', 'Rankle')

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
def tree_sha(d, ext='.png'):
    h = hashlib.sha256(); n = 0
    for fn in sorted(os.listdir(d)):
        if fn.endswith(ext): h.update(fn.encode()); h.update(sha(os.path.join(d, fn)).encode()); n += 1
    return h.hexdigest(), n
def arg(A, k, d=None): return A[A.index(k) + 1] if k in A else d
def need(p, what):
    if not p or not os.path.exists(p): sys.exit('PIXEL RUN STOPPED: missing %s (%s)' % (what, p))

def plan(bake, proj):
    """Which frame each actor is posed from. Fast movement is drawn on ones, ordinary movement on twos,
    near-stillness on threes; actors in a declared contact group share one cadence so a held drawing never breaks a grip."""
    F = bake['frames']; fps = bake['fps']; a0, a1 = proj['first'], proj['last']; cad = proj['cadence']; actors = proj['actors']
    group = {a: [a] for a in actors}
    for g in proj.get('contact_groups', []):
        for a in g: group[a] = g
    def speed(a, f):
        if f <= 0 or a not in F[f]['J'] or a not in F[f - 1]['J']: return 0.0
        return max(math.dist(F[f]['J'][a][j], F[f - 1]['J'][a][j]) for j in JOINTS) * fps
    step = lambda v: 1 if v >= cad['ones_at'] else 2 if v >= cad['twos_at'] else 3
    rows = []; key = {}; shot = None
    for f in range(a0, a1 + 1):
        sh = F[f]['n'].split()[0]; cut = sh != shot; shot = sh; pose = {}
        for a in actors:
            if a not in F[f]['J']: continue
            v = max(speed(m, f) for m in group[a]); st = step(v); k = key.get(a)
            fast_since = k is not None and any(step(max(speed(m, g) for m in group[a])) == 1 for g in range(k + 1, f + 1))
            if cut or k is None or f - k >= st or fast_since: key[a] = f
            pose[a] = key[a]
        for g in proj.get('contact_groups', []):          # one key for the whole group: the newest
            ks = [pose[a] for a in g if a in pose]
            if ks:
                for a in g:
                    if a in pose: pose[a] = max(ks); key[a] = max(ks)
        rows.append(dict(f=f, shot=shot, pose=pose))
    return rows

def main():
    A = sys.argv[1:]; proj = json.load(open(A[0])); bakep = arg(A, '--bake'); OUT = arg(A, '--out'); until = arg(A, '--until', STAGES[-1])
    blender = arg(A, '--blender', os.environ.get('BLENDER', 'blender')); need(bakep, 'movement file (--bake)')
    if not OUT: sys.exit('PIXEL RUN STOPPED: missing --out')
    os.makedirs(OUT, exist_ok=True); kitp = os.path.join(HERE, proj['kit']); need(kitp, 'kit'); bake = json.load(open(bakep))
    R = dict(tool='pix-1', project=proj['name'], started=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), machine=dict(system=platform.platform(), cpu=platform.processor(), cores=os.cpu_count()),
             inputs=dict(movement_sha256=sha(bakep), kit_sha256=sha(kitp), project_sha256=sha(A[0]), code={fn: sha(os.path.join(HERE, fn)) for fn in sorted(os.listdir(HERE)) if fn.endswith('.py')}),
             frames=[proj['first'], proj['last']], canvas=[proj['width'], proj['height']], scale=proj['scale'], stages={}, manual_steps_between_stages=0)
    def stage(name, fn):
        t0 = time.time(); out = fn(); R['stages'][name] = dict(seconds=round(time.time() - t0, 2), **(out or {})); json.dump(R, open(OUT + '/receipt.json', 'w'), indent=1)
        print('stage %-9s %6.1fs' % (name, R['stages'][name]['seconds'])); return STAGES.index(name) >= STAGES.index(until)
    PD = OUT + '/passes'; PX = OUT + '/px'; n = proj['last'] - proj['first'] + 1
    def s_plan():
        rows = plan(bake, proj); os.makedirs(PD, exist_ok=True)
        json.dump(dict(bake=os.path.abspath(bakep), kit=kitp, out=PD, width=proj['width'], height=proj['height'], margin=proj.get('margin', 1), frames=rows, entities={a: i + 1 for i, a in enumerate(proj['actors'])}), open(PD + '/job.json', 'w'))
        dps = {}
        for a in proj['actors']:
            for sh in sorted({r['shot'] for r in rows}):
                fr = [r for r in rows if r['shot'] == sh and a in r['pose']]
                if fr: dps.setdefault(a, {})[sh] = round(len({r['pose'][a] for r in fr}) / (len(fr) / bake['fps']), 1)
        F = bake['frames']; cls = {}
        for a in proj['actors']:
            for sh in sorted({r['shot'] for r in rows}):
                fr = [r['f'] for r in rows if r['shot'] == sh and a in r['pose'] and r['f'] > 0 and a in F[r['f'] - 1]['J']]
                pk = max([max(math.dist(F[f]['J'][a][j], F[f - 1]['J'][a][j]) for j in JOINTS) * bake['fps'] for f in fr[1:]] or [0])
                cls.setdefault(a, {})[sh] = 'fast' if pk >= proj['cadence']['ones_at'] else 'ordinary' if pk >= proj['cadence']['twos_at'] else 'quiet'
        json.dump(dict(rows=rows, drawings_per_second=dps, shot_class=cls), open(OUT + '/cadence.json', 'w')); return dict(drawings_per_second=dps, shot_class=cls)
    def s_passes():
        ver = subprocess.run([blender, '--version'], capture_output=True, text=True).stdout.split('\n')[0]
        r = subprocess.run([blender, '-b', '--factory-startup', '-P', os.path.join(HERE, 'render_passes.py'), '--', PD + '/job.json'], capture_output=True, text=True)
        open(OUT + '/blender.log', 'w').write(r.stdout[-200000:] + r.stderr[-20000:])
        if 'PIXPASS done' not in r.stdout: sys.exit('PIXEL RUN STOPPED: Blender stage failed, see blender.log')
        h, c = tree_sha(PD + '/id'); return dict(blender=ver, id_frames=c, id_tree_sha256=h, light_tree_sha256=tree_sha(PD + '/light')[0], shadow_tree_sha256=tree_sha(PD + '/shadow')[0])
    def s_pix():
        r = subprocess.run([sys.executable, os.path.join(HERE, 'pixelize.py'), PD, kitp, bakep, PX, '--scale', str(proj['scale'])], capture_output=True, text=True)
        if 'PIXELIZE done' not in r.stdout: sys.exit('PIXEL RUN STOPPED: palette stage failed\n' + r.stderr[-3000:])
        h, c = tree_sha(PX + '/small'); return dict(frames=c, small_tree_sha256=h, big_tree_sha256=tree_sha(PX + '/big')[0], palette_size=json.load(open(PX + '/frames.json'))['palette_size'])
    def s_enc():
        mp4 = OUT + '/' + proj['name'] + '.mp4'
        r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(bake['fps']), '-start_number', str(proj['first']), '-i', PX + '/big/%04d.png', '-frames:v', str(n), '-c:v', 'libx264', '-crf', '10', '-preset', 'slow',
                            '-pix_fmt', 'yuv420p', '-sws_flags', 'neighbor', '-movflags', '+faststart', mp4], capture_output=True, text=True)
        if r.returncode: sys.exit('PIXEL RUN STOPPED: encode failed\n' + r.stderr[-2000:])
        pr = subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate,nb_read_frames', '-of', 'json', mp4], capture_output=True, text=True)
        return dict(video=os.path.basename(mp4), video_sha256=sha(mp4), probe=json.loads(pr.stdout)['streams'][0])
    def s_checks():
        r = subprocess.run([sys.executable, os.path.join(HERE, 'checks.py'), OUT, kitp, bakep, A[0]], capture_output=True, text=True); open(OUT + '/checks.log', 'w').write(r.stdout + r.stderr)
        if not os.path.exists(OUT + '/checks.json'): sys.exit('PIXEL RUN STOPPED: checks did not report\n' + r.stderr[-3000:])
        c = json.load(open(OUT + '/checks.json')); return dict(verdict=c['verdict'], counts=c['counts'], exit=r.returncode)
    def s_sheets():
        cmd = [sys.executable, os.path.join(HERE, 'sheets.py'), OUT, A[0]] + (['--panels', arg(A, '--panels')] if arg(A, '--panels') else []) + (['--grey', arg(A, '--grey')] if arg(A, '--grey') else [])
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode: sys.exit('PIXEL RUN STOPPED: sheets failed\n' + r.stderr[-3000:])
        return dict(files={fn: sha(os.path.join(OUT, fn)) for fn in sorted(os.listdir(OUT)) if fn.endswith(('.jpg', '.png')) or fn.endswith('compare.mp4')})
    T0 = time.time()
    for name, fn in zip(STAGES, (s_plan, s_passes, s_pix, s_enc, s_checks, s_sheets)):
        if stage(name, fn): break
    tot = time.time() - T0; made = sum(R['stages'][s]['seconds'] for s in ('passes', 'pixelize', 'encode') if s in R['stages'])
    R['measured'] = dict(total_seconds=round(tot, 1), render_seconds=round(made, 1), frames=n, seconds_per_frame=round(made / n, 3), minutes_of_compute_per_finished_minute=round(made / n * bake['fps'], 2), paid_calls=0, cost_usd=0.0)
    json.dump(R, open(OUT + '/receipt.json', 'w'), indent=1); print(json.dumps(R['measured'])); print('verdict', R['stages'].get('checks', {}).get('verdict'))

if __name__ == '__main__': main()
