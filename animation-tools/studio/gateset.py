"""GATE ROUTING. The one place where a gate the policy requires is wired to the check that answers it.
A tool does not decide which gates it gets: the policy (studio/check.py POLICY) says what a kind of file must pass, and this table says what
runs for each. A required gate with no route here is answered by a person or by a stage that is not built yet, and blocks until then.
The tool named on each verdict is derived here from the checker's own code (gate@hash of its files), never from a string a caller passes.
A check that crashes, or stops the process, is a FAIL on record. A check that returns nothing is NEEDS REVIEW.
All of a gate's evidence is kept on the verdict, the passing lines too, so what was covered can be read back."""
import sys,json,hashlib,importlib.util; from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/'studio'),str(R/'gates'),str(R/'grey3d'),str(R/'world')]
import policy as CK, timeline, continuity, blocking, movement, interaction_check
from manifest import sha
rec=CK.rec
SEEN={}                                                         # what THIS process found by running the checks itself. Held in memory only, never written or read from anywhere
def witness(m):
    """for manifest.guard and promote: the verdict this process found for exactly that version of a file, or None if it ran no such check"""
    k=str(Path(m.path).resolve()); return lambda i,version,fp,gate,rv:SEEN.get((k,i,version,fp,gate,rv))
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
    with tempfile.TemporaryDirectory() as t: p=c.rerun(t); same=p.exists() and sha(p)==sha(c.file)
    return [rec('SRC-01','PASS' if same else 'FAIL','made again from its inputs, the file comes out byte for byte the same' if same else 'made again from its inputs, the file comes out different (or not at all)','the file on record is exactly what its inputs produce')]
def g_camera(c):
    import camera_gate as CG; P=c.plan(); K=CG.Baked(c.bake(),P.SHOTS); X,_=CG.run(P.SHOTS,K,getattr(P,'ANCHORS',{}).get('axis')); V=dict(FAIL='FAIL',EXCEPTION='NEEDS REVIEW',REVIEW='NEEDS REVIEW')
    return [rec('CAM-'+rule,V[sev],('the plan asks for an exception; a person decides it against the baked frames: ' if sev=='EXCEPTION' else '')+msg[:230],'the measured camera matches the plan' if sev!='REVIEW' else 'the plan names the anchor of its line of action',shot=i,frames=list(K.G[i])) for i,sev,rule,msg in X if sev in V] or [rec('CAM','PASS',f'no camera fault in {len(P.SHOTS)} shots')]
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
         'movement':(lambda c:movement.check(c.bake(),c.plan().SHOTS,rig=getattr(c.plan(),'RIG',None)),['gates/movement.py','gates/rigcontract.py']),
         'camera':(g_camera,['grey3d/camera_gate.py','grey3d/cam.py']),
         'blocking':(g_blocking,['gates/blocking.py']),
         'contact':(lambda c:interaction_check.events(c.bake()['frames'],c.plan().SHOTS),['gates/interaction_check.py']),
         'timeline':(lambda c:timeline.check_plan(c.plan().SHOTS,c.bake()['fps'])+timeline.check_bake(c.bake(),c.plan().SHOTS),['gates/timeline.py']),
         'continuity':(lambda c:continuity.check(c.bake()['frames'],c.plan().SHOTS,c.bake()['fps']),['gates/continuity.py'])},
 'world':{'world':(g_world,['world/qa.py','world/engine.py'])},
}
def routed(kind,gate): return ROUTES.get(kind,{}).get(gate)
def run_gates(m,i,policy,ctx):
    """answer every routed gate the policy requires of this file. Every gate is run every time: a verdict already on record is never taken
    on trust. If what is on record is exactly what the check finds now (same verdict, same evidence, same checker code) nothing is written.
    If it differs, the check's own result replaces it and the difference is reported. Returns {gate: verdict or why it was not run}."""
    from manifest import gates_for
    a=m.d['artifacts'][i]; gates,bad=gates_for(policy,a['kind']); out={}
    for g,rv in gates.items():
        r=routed(a['kind'],g)
        if not r: out[g]='NOT RUN: answered by a person, or by a stage that is not built yet'; continue
        fn,files=r
        try: E=list(fn(ctx))
        except (Exception,SystemExit) as x: E=[rec(g.upper(),'FAIL',f'the check itself stopped without a verdict: {type(x).__name__}: {x}'[:220],'the check runs to the end and returns its evidence')]
        if not E: E=[rec(g.upper(),'NEEDS REVIEW','the check produced no evidence')]
        v=CK.agg(E); SEEN[(str(Path(m.path).resolve()),i,a['version'],a['fp'],g,rv)]=v; keep=E; tool=f'{g}@{ident(files)}'; was=m.verdict(i,g,rv); K=lambda X:json.loads(json.dumps([[e.get(k) for k in('rule','verdict','shot','frames','expected','observed')] for e in X]))
        if was and was['verdict']==v and was.get('tool')==tool and K(was['evidence'])==K(keep): out[g]=v; continue
        m.record(i,g,v,keep,rule_version=rv,tool=tool); out[g]=v if not was or was['verdict']==v else f"{v} (the record said {was['verdict']} by {was.get('tool') or 'an unnamed tool'}; it did not match the check and was replaced)"
    return out
