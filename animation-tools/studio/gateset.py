"""GATE ROUTING. The one place where a gate the policy requires is wired to the check that answers it.
A tool does not decide which gates it gets: the policy (studio/check.py POLICY) says what a kind of file must pass, and this table says what
runs for each. A required gate with no route here is answered by a person or by a stage that is not built yet, and blocks until then.
The tool named on each verdict is derived here from the checker's own code (gate@hash of its files), never from a string a caller passes.
A check that crashes is a FAIL. A check that returns nothing is NEEDS REVIEW."""
import sys,json,hashlib,importlib.util; from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/'studio'),str(R/'gates'),str(R/'grey3d'),str(R/'world')]
import check as CK, timeline, continuity, blocking, movement, interaction_check
rec=CK.rec
class Ctx:
    """what a check may look at: the file being judged, the project it belongs to, and a way to make the file again"""
    def __init__(s,root,project,file,rerun=None): s.root=Path(root); s.project=project; s.file=Path(file); s.rerun=rerun; s._c={}
    def bake(s):
        if 'b' not in s._c: s._c['b']=json.loads(s.file.read_text())
        return s._c['b']
    def plan(s):
        if 'p' not in s._c:
            p=s.root/s.project['plan']; sp=importlib.util.spec_from_file_location('plan_'+hashlib.sha1(str(p).encode()).hexdigest()[:8],p); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); s._c['p']=m
        return s._c['p']
def ident(files): h=hashlib.sha256(); [h.update((R/f).read_bytes()) for f in files]; return h.hexdigest()[:12]
def g_source(c):
    import tempfile
    if not c.rerun: return [rec('SRC-01','NEEDS REVIEW','no way to make this file again was given, so it cannot be shown to be what its inputs produce')]
    with tempfile.TemporaryDirectory() as t: p=c.rerun(t); same=p.exists() and CK.sha(p)==CK.sha(c.file)
    return [rec('SRC-01','PASS' if same else 'FAIL','made again from its inputs, the file comes out byte for byte the same' if same else 'made again from its inputs, the file comes out different (or not at all)','the file on record is exactly what its inputs produce')]
def g_camera(c):
    import camera_gate as CG; P=c.plan(); X,_=CG.run(P.SHOTS,CG.Baked(c.bake(),P.SHOTS),getattr(P,'DANGER',(9,1,5)))
    return [rec('CAM-'+rule,'FAIL' if sev=='FAIL' else 'PASS',f'{sev}: {msg}'[:220],shot=i) for i,sev,rule,msg in X if sev!='note'] or [rec('CAM','PASS',f'no camera fault in {len(P.SHOTS)} shots')]
def g_blocking(c):
    F=c.bake()['frames']; E=[]
    for s in c.plan().SHOTS: held=[b for (a,h),(b,j) in zip(s.get('meet',[])[::2],s.get('meet',[])[1::2])]+s.get('falling',[]); E+=blocking.check(F,s,held=held)[0]
    return E
def g_world(c):
    import qa; b,_=qa.check(json.loads(c.file.read_text()))
    return [rec('WORLD-'+x['check'].replace(' ','-'),'FAIL',f"{x['time']} s, {x['thing']}: {x['defect']}"[:220],x['fix']) for x in b] or [rec('WORLD','PASS','the world holds together: no fault in scale, collision, support, cause, continuity, light or camera')]
ROUTES={
 'bake':{'source':(g_source,['grey3d/bake.py']),
         'joints':(lambda c:CK.tool('JNT',['joint_check.py',c.file],R/'grey3d'),['grey3d/joint_check.py']),
         'movement':(lambda c:movement.check(c.bake(),c.plan().SHOTS),['gates/movement.py']),
         'camera':(g_camera,['grey3d/camera_gate.py','grey3d/cam.py']),
         'blocking':(g_blocking,['gates/blocking.py']),
         'contact':(lambda c:interaction_check.events(c.bake()['frames'],c.plan().SHOTS),['gates/interaction_check.py']),
         'timeline':(lambda c:timeline.check_plan(c.plan().SHOTS,c.bake()['fps'])+timeline.check_bake(c.bake(),c.plan().SHOTS),['gates/timeline.py']),
         'continuity':(lambda c:continuity.check(c.bake()['frames'],c.plan().SHOTS,c.bake()['fps']),['gates/continuity.py'])},
 'world':{'world':(g_world,['world/qa.py','world/engine.py'])},
}
def routed(kind,gate): return ROUTES.get(kind,{}).get(gate)
def run_gates(m,i,policy,ctx,only_missing=False):
    """answer every routed gate the policy requires of this file and record each verdict. Returns {gate: verdict or why it was not run}."""
    from manifest import gates_for
    a=m.d['artifacts'][i]; gates,bad=gates_for(policy,a['kind']); out={}
    for g,rv in gates.items():
        r=routed(a['kind'],g)
        if not r: out[g]='NOT RUN: answered by a person, or by a stage that is not built yet'; continue
        if only_missing and m.verdict(i,g,rv): out[g]=m.verdict(i,g,rv)['verdict']; continue
        fn,files=r
        try: E=list(fn(ctx))
        except Exception as x: E=[rec(g.upper(),'FAIL',f'the check itself crashed: {type(x).__name__}: {x}'[:220],'the check runs to the end')]
        if not E: E=[rec(g.upper(),'NEEDS REVIEW','the check produced no evidence')]
        v=CK.agg(E); m.record(i,g,v,[e for e in E if e['verdict']!='PASS'] or E[:3],rule_version=rv,tool=f'{g}@{ident(files)}'); out[g]=v
    return out
