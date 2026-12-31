"""ONE COMMAND. make.py WORK BLENDER BLOODSHOT_DIR [FPS ...]   movement -> Blender -> dressing -> Bloodshot -> sound -> checks -> receipt"""
import subprocess as sp, sys, time, json, os, hashlib, shutil
W, BL, BS = sys.argv[1:4]; R = [int(x) for x in sys.argv[4:]] or [24, 48, 60]; H = os.path.dirname(os.path.abspath(__file__)); T = {}; py = sys.executable
for f in ['checks.json', 'receipt.json'] + [f'raw-{r}.mp4' for r in R] + [f'The Last Step - {r} fps.mp4' for r in R]:
    if os.path.exists(f'{W}/{f}'): os.remove(f'{W}/{f}')                # an old result can never stand in for a new one
def do(name, cmd, need, cwd=H, env=None):
    t = time.time(); p = sp.run(cmd, cwd=cwd, env={**os.environ, **(env or {})}, capture_output=True, text=True); T[name] = round(time.time() - t, 2)
    if p.returncode or not all(os.path.exists(n) for n in need): sys.exit(f'{name} FAILED\n{(p.stdout + p.stderr)[-1500:]}')
    print(f'{name}: {T[name]} s'); return p.stdout
do('art preparation', [py, 'art.py', W + '/art', W + '/parts'], [W + '/parts/atlas.json']); do('movement', [py, 'move.py', W + '/movement.json'], [W + '/movement.json']); do('sound', [py, 'sound.py', W + '/sound.wav'], [W + '/sound.wav'])
do('blender', [BL, '-b', '--factory-startup', '--python', 'stage3d.py', '--', W + '/movement.json', W + '/camera.json', W + '/preview'], [W + '/camera.json']); shutil.copy(H + '/../film/hybrid_scene.blood', BS + '/src/examples/flagship/')
for r in R:
    do(f'dressing {r}', [py, 'dress.py', W + '/movement.json', W + '/camera.json', W + '/parts', W, str(r)], [f'{W}/scene-{r}.txt'])
    do(f'bloodshot {r}', ['./scripts/bloodshot', 'render', 'hybrid_scene', f'{W}/raw-{r}.mp4', '--shutter-samples', '1'], [f'{W}/raw-{r}.mp4'], BS, dict(HYBRID_SCENE=f'{W}/scene-{r}.txt'))
    do(f'finish {r}', ['ffmpeg', '-v', 'error', '-y', '-i', f'{W}/raw-{r}.mp4', '-i', W + '/sound.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', f'{W}/The Last Step - {r} fps.mp4'], [f'{W}/The Last Step - {r} fps.mp4'])
c = sp.run([py, 'check.py', W] + [str(r) for r in R], cwd=H, text=True, capture_output=True); print(c.stdout, c.stderr[-800:]); ok = c.returncode == 0 and os.path.exists(W + '/checks.json')
sha = lambda f: hashlib.sha256(open(f, 'rb').read()).hexdigest(); json.dump(dict(verdict='PASS' if ok else 'FAIL', status='DRAFT, not approved', seconds=T, files={f'{r} fps': dict(sha256=sha(f'{W}/The Last Step - {r} fps.mp4'), bytes=os.path.getsize(f'{W}/The Last Step - {r} fps.mp4')) for r in R}), open(W + '/receipt.json', 'w'), indent=1); sys.exit(not ok)
