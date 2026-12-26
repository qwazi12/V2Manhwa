"""Runs every check that needs no drawing on the chapter 34 sample and writes each verdict into the production manifest.
python3 studio/check.py bake        re-check the movement data (source, joints, movement, camera, blocking, contact, timeline, continuity)
python3 studio/check.py sheets      register the sample's drawing sheets with the sheet-gate verdict already on file for that exact file
python3 studio/check.py status      what blocks a release right now
python3 studio/check.py waive ARTIFACT GATE "who" "reason"     a person resolves an open NEEDS REVIEW for this exact version
REQUIRED is the list of gates each kind of file must pass before it may go into a release."""
import sys,json,subprocess,tempfile,importlib; from pathlib import Path
R=Path(__file__).resolve().parent.parent; G=R/'grey3d'; FILM=R/'film'; sys.path[:0]=[str(R/'studio'),str(R/'gates'),str(G)]
from manifest import Manifest,guard,sha,Blocked
REQUIRED={'bake':['source','joints','movement','camera','blocking','contact','timeline','continuity'],'sheet':['sheet'],'plate':[],'film':['timeline','sequence']}
PY=sys.executable
def agg(E): return 'FAIL' if any(e['verdict']=='FAIL' for e in E) else 'NEEDS REVIEW' if (not E or any(e['verdict']!='PASS' for e in E)) else 'PASS'      # no evidence is never a pass
def rec(rule,verdict,obs,exp='',shot='all',frames=None): return dict(rule=rule,verdict=verdict,shot=shot,frames=frames,expected=exp,observed=obs)
def tool(rule,cmd,cwd,ok=None,keep=('FAIL','stretch','EXCEPTION')):
    p=subprocess.run([PY,*map(str,cmd)],cwd=cwd,capture_output=True,text=True); o=p.stdout+p.stderr; good=(p.returncode==0) if ok is None else (ok in o)
    return [rec(rule,'PASS' if good else 'FAIL',l.strip()[:200]) for l in o.splitlines() if any(k in l for k in keep)] or [rec(rule,'PASS' if good else 'FAIL',o.strip().splitlines()[-1][:200] if o.strip() else 'no output')]
def bake_gates(m,i='bake',plan='shots34',scene='scene34'):
    import timeline,continuity,blocking,interaction_check; SHOTS=importlib.import_module(plan).SHOTS; f=m.file(i); B=json.loads(f.read_text()); F=B['frames']; out={}
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([PY,'bake.py',t+'/b.json'],cwd=G,capture_output=True); same=Path(t+'/b.json').exists() and sha(t+'/b.json')==sha(f)
        out['source']=[rec('SRC-01','PASS' if same else 'FAIL','the movement data is exactly what the scene and shot plan produce' if same else 'the movement data on file is not what the scene and shot plan produce now','checks that read the scene are only valid for a bake made from it')]
        out['camera']=tool('CAM',['camera_gate.py',plan,scene,t+'/cam'],G,ok='GATE: PASS')
    out['joints']=tool('JNT',['joint_check.py',f],G); out['movement']=tool('MOV',['check3d.py'],G,ok='PASS: no faults')
    out['blocking']=[]; out['contact']=interaction_check.events(F,SHOTS)
    for s in SHOTS:
        held=[b for (a,h),(b,j) in zip(s.get('meet',[])[::2],s.get('meet',[])[1::2])]+s.get('falling',[]); out['blocking']+=[r for r in blocking.check(F,s,held=held)[0]]
    out['timeline']=timeline.check_plan(SHOTS,B['fps'])+timeline.check_bake(B,SHOTS); out['continuity']=continuity.check(F,SHOTS,B['fps'])
    for g,E in out.items(): m.record(i,g,agg(E),[e for e in E if e['verdict']!='PASS'] or E[:3],rule_version='m0',tool=g)
    return {g:agg(E) for g,E in out.items()}
def open_manifest():
    m=Manifest(FILM/'manifest.json',project='chapter 34 sample')
    if not m.d['source'].get('origin'): m.source('manhwa chapter 34, panels supplied by the recap project',False,note='internal test only; no release permission on record')
    return m
if __name__=='__main__':
    c=sys.argv[1] if len(sys.argv)>1 else 'status'; m=open_manifest()
    if c=='bake':
        m.register('bake','bake','../grey3d/bake.json',note='from grey3d/scene34.py and shots34.py')
        for g,v in bake_gates(m).items(): print(f'{v:13}{g}')
    elif c=='sheets':
        for p in sorted((FILM/'sheets').glob('*.png')):
            n=p.stem; g=FILM/'gate'/f'{n}.json'; m.register('sheet:'+n,'sheet',f'sheets/{n}.png',parents=['bake'],shot=n.split('_')[0],note='drawn before the manifest existed; the bake it was drawn over is taken to be the one registered now')
            if g.exists():
                d=json.loads(g.read_text())
                if d.get('sha256')==sha(p): m.record('sheet:'+n,'sheet',d['verdict'] if d['verdict'] in('PASS','FAIL') else 'NEEDS REVIEW',[dict(rule='SHEET',verdict='FAIL',shot=n,frames=None,expected='',observed=f"drawing {x.get('cell')}, {x.get('who')}, {x.get('body_part')}: {x.get('defect')}"[:200]) for x in d.get('defects',[]) if x.get('severity')!='minor'][:6],rule_version='sheet-gate (AI judge)',tool='film/sheet_gate.py')
        print(len(list((FILM/'sheets').glob('*.png'))),'sheets registered')
    elif c=='waive': m.waive(sys.argv[2],sys.argv[3],sys.argv[4],sys.argv[5]); print('recorded')
    else:
        ids=list(m.d['artifacts']); P=guard(m,ids,REQUIRED,'draft'); print(f"{len(ids)} files in the manifest; source authorised for release: {m.d['source']['authorised']}")
        if not m.d['source']['authorised']: print('  NOT AUTHORISED source  '+m.d['source']['note'])
        seen=set()
        for p in P:
            k=(p['code'],p['artifact'],p.get('gate'))
            if k not in seen: seen.add(k); print(f"  {p['code']:14}{p['artifact']}"+(f" [{p['gate']}]" if p.get('gate') else '')+'  '+p['detail'][:150])
        print('RELEASE:','BLOCKED' if P or not m.d['source']['authorised'] else 'clear')
