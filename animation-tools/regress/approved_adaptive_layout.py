"""Disposable signatures, actual numeric source->adaptive constraints->layout.

Upstream artwork/source-record standing and articulation are mocked ONLY in
these fixtures; actual source grant and exact owner/reviewer decisions use a
temporary registry outside the project. No live approval, media, or provider.
"""
import copy,tempfile,sys,unittest,os
from unittest.mock import patch
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from f5_generality import GOOD,authored,contract,numeric_skeleton
from motion import layout_approved as A,worker as W,stage as ST
from manifest import Manifest
from gateset import Ctx
from studio import native_gates as NG,run as RUN,production_contract as P
import keys
class Tests(unittest.TestCase):
    def fixture(self,k):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);base=Path(t.name).resolve();h=base/'proj';h.mkdir()
        trust,keys0=keys.make(base/'keys-temp',{'fixture-owner':'owner','fixture-reviewer':'reviewer'})
        project={'name':'fixture-adaptive-layout','stages':[]}
        m=Manifest(h/'manifest.json',project=project['name'],trust=trust);p=authored(GOOD[k]['text'])
        paths={x:numeric_skeleton(base,x) for x in ('tall','small')};raw,c,ss=contract(p,GOOD[k],paths)
        def put(i,k,d,parents=(),guards=(),draft=False):
            f=h/(i+'.json');f.write_bytes(d if type(d) is bytes else W.canon(d)+b'\n');m.register(i,k,f.name,parents=parents,guard_parents=guards,draft=draft);return Ctx(R,project,f,m=m,id=i)
        put('story','story-source',p['source']);put('plan','plan-2',raw,['story']);put('src-record','original-story-source-record',{},['story','plan'])
        rigs=[];guards=[]
        for i,b in ss.items():
            put('rig-'+i,'skeleton',b);rigs.append('rig-'+i);put('art-'+i,'articulation',{},['rig-'+i]);guards.append('art-'+i)
        # Geometry-only fixture: canonical art bindings are tested separately
        # with actual registered same-shape distinct rig metadata.
        put('fixture-design-jobs','design-job-set',{})
        adoptions=[]
        for key in ss:
            i='fixture-adoption-'+key;put(i,'candidate-design-adoption',{});adoptions.append(i)
        anchors=copy.deepcopy(c['anchors'])
        for a in anchors.values():
            if a['role']=='actor spawn':a['role']='entry'
        K=dict(format=A.LA.FORMAT,source='reusable synthetic geometry test fixture only',clearance_m=c['clearance_m'],objects=c['objects'],surfaces=c['surfaces'],anchors=anchors,routes=c['routes'],default_facing={x['anchor']:x['facing'] for x in c['actors'].values()},action_bindings=c['action_constraints'])
        B=dict(format=A.LR.FORMAT,bindings={x:y['skeleton'] for x,y in c['actors'].items()},rig_sha256={k:W.sha(v) for k,v in ss.items()})
        Pr=dict(format='metric-prop-geometry-1',props={p:{k:v for k,v in a.items() if k!='anchor'} for p,a in c['props'].items()})
        vals=[];claims=[];unit=p['source']['units'][0]
        for role,d in [('kit',K),('bindings',B),('props',Pr)]:
            for path,v in A.leaves(d):
                key=role+path;vals.append((key,v));claims.append(dict(role=role,path=path,calibration='calibration',measurement=key))
        cal=dict(format=A.CAL,origin='synthetic disposable independent fixture geometry only',basis='rh-yup-m',units=W.UNITS,source_unit=unit['id'],quote=unit['text'],span=[0,len(unit['text'])],method='surveyed-metric',values=dict(vals))
        for i,d in [('kit',K),('bindings',B),('props',Pr),('claims',dict(format=A.CLAIMS,fields=claims)),('calibration',cal)]:put(i,'data',d)
        m.source('synthetic fixture source only',True,keys0['fixture-owner'])
        ids=['story','plan','src-record','kit','bindings','props','claims','calibration','fixture-design-jobs',*adoptions,*rigs]
        def stage(mode,i,selected):
            out=A.declaration(mode,i);s=dict(id=i+'-stage',run=['{py}',A.WORKER,mode],inputs=list(selected),guard_inputs=guards,makes=[out],cwd='.')
            project['stages'].append(s);self.assertEqual(RUN.coordinator_mode(s),mode);self.assertEqual(RUN.articulation_guard_worker(s),mode)
            folder=h/'.staging'/('fixture-'+str(os.getpid()))/(i+'-1');folder.mkdir(parents=True)
            A.stage_metadata(m,R,project,selected,guards,folder,out,mode=mode,code_only=False)
            return put(i,out['kind'],(folder/out['path']).read_bytes(),selected,guards)
        return m,project,put,stage,ids,rigs,guards,keys0
    def test_exact_two_numeric_source_layouts(self):
        for k in (0,1):
            m,project,put,stage,ids,rigs,guards,key=self.fixture(k)
            # ONLY test-only mocked standing, not an actual approved asset.
            with patch.object(A.PC,'approved'),patch.object(A,'rig_guard'),patch.object(A,'current_actor_bindings',return_value=[]):
                ctx=stage(A.REVIEW,'review',ids);d=A.CEL.read(ctx.file)
                self.assertEqual(A.gate(ctx)[0]['verdict'],'PASS')
                self.assertTrue(m.source_ok())
                m.record('review',A.OWNER,'PASS',A.decision(A.OWNER,d),A.OWNER_RULE,by=key['fixture-owner'])
                m.record('review',A.REVIEWER,'PASS',A.decision(A.REVIEWER,d),A.SRC_RULE,by=key['fixture-reviewer'])
                c=stage(A.CONSTRAINT,'constraints',['review','plan',*rigs]);self.assertEqual(A.gate(c)[0]['verdict'],'PASS',A.gate(c))
                l=stage(A.LAYOUT,'layout',['constraints','plan',*rigs]);g=NG.layout(l);self.assertEqual(g[0]['verdict'],'PASS',g)
                raw=A.CEL.read(l.file);self.assertEqual(raw['format'],'metric-layout-1')
                s=ST.from_plan(A.CEL.read(m.file('plan')),raw['layout']);self.assertFalse(ST.problems(s))
                self.assertEqual(A.sha(raw),d['layout_sha256'])
    def test_scope_and_signature_fault(self):
        m,project,put,stage,ids,rigs,guards,key=self.fixture(0)
        with patch.object(A.PC,'approved'),patch.object(A,'rig_guard'),patch.object(A,'current_actor_bindings',return_value=[]):
            ctx=stage(A.REVIEW,'review',ids);d=A.CEL.read(ctx.file);a=m.d['artifacts']['review']
            m.record('review',A.OWNER,'PASS',A.decision(A.OWNER,d),A.OWNER_RULE,by=key['fixture-owner'])
            m.record('review',A.REVIEWER,'PASS',A.decision(A.REVIEWER,d),A.SRC_RULE,by=key['fixture-owner'])
            with self.assertRaises(Exception):A.verify_reviews(m,a,d)
            wrong=copy.deepcopy(d);wrong['fields'][0]['value_sha256']='0'*64
            m.record('review',A.REVIEWER,'PASS',A.decision(A.REVIEWER,wrong),A.SRC_RULE,by=key['fixture-reviewer'])
            with self.assertRaises(Exception):A.verify_reviews(m,a,d)
            m.record('review',A.REVIEWER,'PASS',A.decision(A.REVIEWER,d),A.SRC_RULE,by=key['fixture-reviewer']);A.verify_reviews(m,a,d)
            # Guard-only raw kit cannot become selected role; no draft relabel.
            bad=put('guarded','adaptive-geometry-review',d,[i for i in ids if i!='kit'],[*guards,'kit']);self.assertEqual(A.gate(bad)[0]['verdict'],'FAIL')
            bad=put('draft','adaptive-geometry-review',d,ids,guards,True);self.assertEqual(A.gate(bad)[0]['verdict'],'FAIL')
            q=A.CEL.read(m.file('claims'));q['fields'].pop()
            with self.assertRaises(ValueError):A.claim_scope(A.CEL.read(m.file('story')),A.CEL.read(m.file('kit')),A.CEL.read(m.file('bindings')),A.CEL.read(m.file('props')),q,{'calibration':A.CEL.read(m.file('calibration'))})
            q=A.CEL.read(m.file('calibration'));q['method']='source-bound-design-intent'
            with self.assertRaises(ValueError):A.claim_scope(A.CEL.read(m.file('story')),A.CEL.read(m.file('kit')),A.CEL.read(m.file('bindings')),A.CEL.read(m.file('props')),A.CEL.read(m.file('claims')),{'calibration':q})
    def test_native_contract_distinct_from_diagnostic(self):
        for profile in ('native-generated','native-reuse'):
            q=P.requirements('chapter-package' if profile=='native-reuse' else 'typed-text','wordless',['hero'],[24],character_mode=profile)
            self.assertIn('approved-adaptive-constraints',q['layout'].direct)
            self.assertEqual(P.expected_coordinator('layout',character_mode=profile),A.LAYOUT)
        q=P.requirements('typed-text','wordless',['hero'],[24]);self.assertNotIn('approved-adaptive-constraints',q['layout'].direct)
if __name__=='__main__':unittest.main(verbosity=2)
