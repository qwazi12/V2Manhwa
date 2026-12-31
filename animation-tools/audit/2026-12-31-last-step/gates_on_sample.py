"""ORIGINAL GATES ON THE SAMPLE. gates_on_sample.py TOOLS MOVEMENT.json CAMERA.json OUT.json   Every original movement gate, unchanged, at 24, 48 and 60."""
import json, sys, tempfile, subprocess; from pathlib import Path
T = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(Path(__file__).parent), str(T / 'gates'), str(T / 'grey3d')]
import adapter, plan, timeline, movement, blocking, interaction_check, continuity, world_actors, composition, camera_gate as CG
def run(M, C, fps, raw=False):
    B = adapter.bake(M, C, fps, raw); S = plan.SHOTS; F = B['frames']; FL = adapter.bake(M, C, fps, raw, True)['frames']; R = {}; tag = lambda g, E: R.__setitem__(g, E)
    def go(g, fn):
        try: tag(g, list(fn()))
        except (Exception, SystemExit) as x: tag(g, [dict(rule=g, verdict='FAIL', shot='all', frames=None, expected='the check runs to the end', observed=f'stopped: {type(x).__name__}: {x}')])
    go('timeline', lambda: timeline.check_plan(S, fps) + timeline.check_bake(B, S)); go('movement', lambda: movement.check(B, S)); go('contact', lambda: interaction_check.events(FL, S, fps)); go('continuity', lambda: continuity.check(FL, S, fps)); go('actors', lambda: world_actors.check(B, plan)); go('composition', lambda: composition.check(B, plan, None))
    def blk():
        E = blocking.paths(B, S, fps)
        for s in S: E += blocking.check(F, s, fps, held=[b for (a, h), (b, j) in zip(s.get('meet', [])[::2], s.get('meet', [])[1::2])] + (['P'] if s['id'] in 'EF' else []))[0]
        return E
    go('blocking', blk)
    def cam():
        K = CG.Baked(B, S); X, _ = CG.run(S, K, None); return [dict(rule='CAM-' + r, verdict={'FAIL': 'FAIL', 'EXCEPTION': 'NEEDS REVIEW', 'REVIEW': 'NEEDS REVIEW'}[v], shot=i, frames=list(K.G[i]), expected='', observed=m) for i, v, r, m in X if v in ('FAIL', 'EXCEPTION', 'REVIEW')] or [dict(rule='CAM', verdict='PASS', shot='all', frames=None, expected='', observed='')]
    go('camera', cam)
    def jnt():
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'b.json'; p.write_text(json.dumps(B)); o = subprocess.run([sys.executable, str(T / 'grey3d/joint_check.py'), str(p)], capture_output=True, text=True); L = [l for l in o.stdout.splitlines() if l.startswith(('FAIL', 'stretch'))]
            return [dict(rule='JNT', verdict='FAIL' if l.startswith('FAIL') else 'NEEDS REVIEW', shot='all', frames=None, expected='', observed=l) for l in L] or [dict(rule='JNT', verdict='PASS' if o.returncode == 0 else 'FAIL', shot='all', frames=None, expected='', observed=o.stdout[-200:])]
    go('joints', jnt); return R
if __name__ == '__main__':
    M, C = (json.load(open(f)) for f in sys.argv[2:4]); O = {str(f): run(M, C, f) for f in (24, 48, 60)}; O['24-as-delivered'] = {'movement': run(M, C, 24, True)['movement']}; json.dump(O, open(sys.argv[4], 'w'), indent=1)
    for k, R in O.items():
        for g, E in R.items(): print(k, g, {v: sum(e['verdict'] == v for e in E) for v in ('PASS', 'NEEDS REVIEW', 'FAIL')})
    for g, E in O['24'].items():
        for e in E:
            if e['verdict'] != 'PASS': print(g, e['rule'], e['verdict'], e['shot'], e['frames'], '|', e['observed'][:230])
