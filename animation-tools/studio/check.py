"""HISTORICAL DIAGNOSTIC ONLY. THE SAMPLE'S OWN ENTRY POINT (chapter 34 regression scene), kept for its tests. Any project, this one included, runs through
studio/run.py; the release policy is studio/policy.py; neither knows this chapter.
Runs every check that needs no drawing on the chapter 34 sample and writes historical sample verdicts into its own draft/reference manifest.
python3 studio/check.py --legacy-chapter34 bake        re-check the movement data (source, joints, movement, camera, blocking, contact, timeline, continuity)
python3 studio/check.py --legacy-chapter34 sheets      register the sample's old drawing sheets and film as DRAFT reference (they predate the manifest)
python3 studio/check.py --legacy-chapter34 plan        register the whole-chapter plan and record story coverage and whole-frame timing (needs MANHWA_PROJECT)
python3 studio/check.py --legacy-chapter34 status      what blocks a release right now
python3 studio/check.py --legacy-chapter34 findings ARTIFACT GATE                              open findings of the current version, with their ids
python3 studio/check.py --legacy-chapter34 resolve ARTIFACT GATE FINDING KEY_FILE NAME "why" "evidence looked at"
                                    an enrolled person settles ONE finding of this exact version, signed with their own key (studio/signer.py)
POLICY is what each kind of file must pass, and under which rule version, before it may go into a release.
A gate listed here that no tool records yet blocks on purpose: nothing of that kind can be released until the stage is built."""
import sys,json,subprocess,tempfile,importlib,os; from pathlib import Path
R=Path(__file__).resolve().parent.parent; G=R/'grey3d'; FILM=R/'film'; sys.path[:0]=[str(R/'studio'),str(R/'gates'),str(G),str(R/'plan')]
from manifest import Manifest,guard,sha,Blocked
import timeline,continuity,blocking,coverage,movement
from policy import POLICY,PY,agg,rec,tool
def bake_gates(m,i='bake'):
    """the sample's movement data through the routed gates (studio/gateset.py is the one place a gate is wired to its check)"""
    import gateset
    def rerun(t): subprocess.run([PY,'bake.py','scene34.py',str(Path(t)/'bake.json')],cwd=G,capture_output=True); return Path(t)/'bake.json'
    return gateset.run_gates(m,i,POLICY,gateset.Ctx(root=R,project=dict(plan='grey3d/shots34.py'),file=m.file(i),rerun=rerun))
def open_manifest():
    f=FILM/'manifest.json'
    if f.exists() and json.loads(f.read_text()).get('schema')!=2: os.replace(f,FILM/'manifest.schema1.json'); print('the old manifest was moved to manifest.schema1.json; its approvals are not carried over')
    m=Manifest(f,project='chapter 34 sample')
    if not m.d['source'].get('origin'): m.source('manhwa chapter 34, panels supplied by the recap project',False,note='internal test only; no release permission on record')
    return m
LEGACY='made before the manifest existed, over movement data that has since changed; kept as rough reference only'
if __name__=='__main__':
    if len(sys.argv)<2 or sys.argv[1]!='--legacy-chapter34':
        print('LEGACY ONLY: this is the Chapter 34 regression. For a new project use studio/run.py PROJECT.json. Explicit --legacy-chapter34 required.',file=sys.stderr);raise SystemExit(2)
    sys.argv.pop(1);c=sys.argv[1] if len(sys.argv)>1 else 'status'; m=open_manifest()
    if c=='bake':
        m.register('bake','bake','../grey3d/bake.json',note='from grey3d/scene34.py and shots34.py')
        for g,v in bake_gates(m).items(): print(f'{v:13}{g}')
    elif c=='sheets':
        S=sorted((FILM/'sheets').glob('*.png'))
        for p in S:
            n=p.stem; g=FILM/'gate'/f'{n}.json'; m.register('sheet:'+n,'sheet',f'sheets/{n}.png',shot=n.split('_')[0],draft=True,note=LEGACY)
            if g.exists():
                d=json.loads(g.read_text())
                if d.get('sha256')==sha(p):
                    E=[dict(rule='SHEET',verdict='FAIL',shot=n,frames=None,expected='',observed=f"drawing {x.get('cell')}, {x.get('who')}, {x.get('body_part')}: {x.get('defect')}"[:200]) for x in d.get('defects',[]) if x.get('severity')!='minor'][:6]
                    v='FAIL' if d['verdict']=='FAIL' else 'PASS' if d['verdict']=='PASS' and not E else 'NEEDS REVIEW'
                    if v=='PASS': E=[dict(rule='SHEET',verdict='PASS',shot=n,frames=None,expected='',observed=f"the judge found no wrong-level defect in {len(d.get('cells',[]))} drawings")]
                    elif v=='NEEDS REVIEW': E=[dict(e,verdict='NEEDS REVIEW') for e in E] or [dict(rule='SHEET',verdict='NEEDS REVIEW',shot=n,frames=None,expected='',observed=f"judge verdict {d['verdict']!r} is not a clear pass")]
                    m.record('sheet:'+n,'sheet',v,E,rule_version=POLICY['gates']['sheet']['sheet'],tool='film/sheet_gate.py (AI judge)')
        f=FILM/'film-silent.mp4'
        if f.exists():
            m.register('film','film','film-silent.mp4',parents=['bake']+['sheet:'+p.stem for p in S],draft=True,note=LEGACY); E=timeline.check_video(f,len(json.loads(m.file('bake').read_text())['frames']))
            m.record('film','timeline',agg(E),[e for e in E if e['verdict']!='PASS'] or E,rule_version=timeline.RULES,tool='gates/timeline.py')
        print(len(S),'old sheets registered as DRAFT reference'+(', and the old film' if f.exists() else ''))
    elif c=='plan':
        import re,glob,importlib.util; P=os.environ.get('MANHWA_PROJECT')
        if not P: raise SystemExit('NOT RUN: set MANHWA_PROJECT (the private panel folder is needed to know which panels exist)')
        m.register('plan:chapter34','plan','../plan/chapter34.py'); sp=importlib.util.spec_from_file_location('chapter34',R/'plan/chapter34.py'); M=importlib.util.module_from_spec(sp); sp.loader.exec_module(M)
        pid=lambda f:(lambda x:f'{x.group(1)}_{x.group(2)}')(re.search(r'(\d{3})\D*(\d{3})\.png$',os.path.basename(f))); panels={pid(f) for f in glob.glob(P+'/crops/*.png')}; script={pid(p+'.png') for b in json.load(open(P+'/script.json')) for p in b['panel_ids']}
        E=coverage.coverage(panels,script,M.rows(),getattr(M,'EXCLUDED',{}),getattr(M,'CARRIED',{})); m.record('plan:chapter34','coverage',agg(E),[e for e in E if e['verdict']!='PASS'] or E,rule_version=coverage.RULES,tool='plan/coverage.py')
        E2=timeline.check_rows(M.rows()); m.record('plan:chapter34','frames',agg(E2),[e for e in E2 if e['verdict']!='PASS'] or E2,rule_version=timeline.RULES,tool='gates/timeline.py')
        print(f'{agg(E):13}coverage'); print(f'{agg(E2):13}frames')
    elif c=='findings':
        for e in m.findings(sys.argv[2],sys.argv[3],rule_version=POLICY['gates'].get(m.d['artifacts'][sys.argv[2]]['kind'],{}).get(sys.argv[3])): print(f"{e['verdict']:13}{e['finding']}\n             {e.get('observed','')[:200]}")
    elif c=='resolve': import signer; m.resolve(*sys.argv[2:5],signer.Signer(sys.argv[5],sys.argv[6]),*sys.argv[7:9],rule_version=POLICY['gates'].get(m.d['artifacts'][sys.argv[2]]['kind'],{}).get(sys.argv[3])); print('recorded for this exact version; every other finding still blocks')
    else:
        ids=list(m.d['artifacts']); P=guard(m,ids,POLICY,'draft'); print(f"{len(ids)} files in the manifest; source authorised for release by the owner's signature: {m.source_ok()}")
        if not m.source_ok(): print('  NOT AUTHORISED   source  '+m.d['source']['note'])
        seen={}
        for p in P: seen.setdefault((p['code'],p['artifact'],p.get('gate')),[]).append(p['detail'])
        for (code,art,gate),D in seen.items(): print(f"  {code:17}{art}"+(f" [{gate}]" if gate else '')+(f"  {len(D)} open finding(s), first: " if len(D)>1 else '  ')+D[0][:150])
        print('RELEASE:','BLOCKED' if P or not m.source_ok() else 'clear')
