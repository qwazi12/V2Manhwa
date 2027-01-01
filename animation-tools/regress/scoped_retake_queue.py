"""Actual code-only metadata desk retake/recheck scopes.
Two unrelated original text fixtures, disposable signer controls only. No
media, codec, model, external work or paid calls.
"""
import sys,tempfile,unittest,copy,json,importlib.util
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'regress'),str(R)]
# Pin actual studio/run.py, never regress/run.py of unrelated fixture.
spec=importlib.util.spec_from_file_location('run',R/'studio/run.py');RUN=importlib.util.module_from_spec(spec);sys.modules['run']=RUN;spec.loader.exec_module(RUN)
import production_desk as PD,manager as MG,dag_scheduler as D,policy as PL,gateset as GS
from manifest import Manifest
from studio import retake_queue as RQ
from motion import worker as W
from plan import story
from keys import make

class Tests(unittest.TestCase):
    def case(self,h,k):
        out=h/'out';out.mkdir();a=h/'source.txt';b=h/'other.txt';a.write_text(['A guard waits in a courtyard.','A clerk walks through a shop.'][k]);b.write_text(['A dog sleeps by a gate.','A cook closes a drawer.'][k]);x=h/'copy_meta.py';x.write_text('import sys\nfrom pathlib import Path\np=Path(sys.argv[2]);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(Path(sys.argv[1]).read_bytes())\n')
        def source(i,p):return dict(id=i,department='intake',files=[str(p)],kind='data',assets={str(p):{'sha256':W.sha(p.read_bytes()),'is':'original fixture source'}})
        def normalize(i,dep,src,oid):return dict(id=i,department='planning',needs=[dep],inputs=['src:'+src.name],run=['{py}',str(x),str(src),'{stage}/'+i+'/source.json'],makes=[dict(id=oid,kind='story-source',path=i+'/source.json')],diagnostic=True,retries=2,timeout=60)
        # Scope-specific stage and unrelated branch. Guard-only child still
        # depends on exact left normalization, though its data is from right.
        st=[source('raw-left',a),source('raw-right',b),normalize('left','raw-left',a,'left.norm'),normalize('right','raw-right',b,'right.norm'),
            dict(id='guard-child',department='planning',needs=['left','raw-right'],inputs=['src:other.txt','left.norm'],run=['{py}',str(x),str(b),'{stage}/guard.json'],makes=[dict(id='guard.out',kind='data',path='guard.json')],diagnostic=True,retries=1,timeout=30)]
        project=dict(name='scoped-retake-'+str(k),fps=24,stages=st);pf=h/'project.json';pf.write_bytes(W.canon(project));ps=W.sha(pf.read_bytes())
        scope=dict(format=PD.PC.FORMAT,project=project['name'],project_sha256=ps,source_mode='typed-text',source_sha256=W.sha(a.read_bytes()),audio_mode='wordless',cast=['guard' if k==0 else 'clerk'],rates=[24],bindings={'source':['raw-left']},auxiliary=['raw-right','left','right','guard-child']);sf=h/'scope.json';sf.write_bytes(W.canon(scope));ss=W.sha(sf.read_bytes())
        conf=dict(format=PD.FORMAT,project_sha256=ps,scope_sha256=ss,budget={'cap_micro':0,'wall_ns':600*10**9},departments={'planning':2},quotas={'workers':2,'cpu':2},workers={'worker':dict(departments=['planning'],capabilities=['metadata'],slots=2,no_paid=True)},jobs={i:dict(department='planning',capabilities=['metadata'],resources={'cpu':1},quote_micro=0,credits_units=0,estimated_wall_ns=10**9,priority=10,work_mode='CODE_ONLY') for i in ('left','right','guard-child')});cf=h/'config.json';cf.write_bytes(W.canon(conf));cs=W.sha(cf.read_bytes())
        # Validated actual Desk graph, direct real normalization function to
        # materialize exact metadata fixture only. No generic stage falsely
        # claimed executed or approved, no immutable production store touched.
        desk=PD.Desk(pf,out,sf,ss,cf,cs);trust,keys=make(h/'keys',{'owner':'owner','reviewer':'reviewer'});m=Manifest(out/'manifest.json',project['name'],trust=trust)
        for i,(f,kind,hash0) in desk.paths.items():m.register(i,kind,str(f))
        from studio import source_normalization as SN
        from finish import reviewed_sound as RS
        for sid,raw,oid in [('left','src:source.txt','left.norm'),('right','src:other.txt','right.norm')]:
            p=out/(sid+'-fixture-source.json');p.write_bytes(W.canon(SN.derive_source(RS.entries(m,[raw]),raw)));m.register(oid,'story-source',p.name,parents=[raw,*desk.code_ids[sid]],draft=True)
        p=out/'guard-fixture.json';p.write_bytes(W.canon({'fixture':'guard metadata'}));m.register('guard.out','data',p.name,parents=['src:other.txt',*desk.code_ids['guard-child']],guard_parents=['left.norm'],draft=True)
        m.source('exact original test source permission',True,keys['owner'])
        desk.manager.manifest_factory=lambda path,project:Manifest(path,project,trust=trust);desk.initialize();return desk,m,project,keys
    def test_two_actual_readback_recheck_and_guard_impact(self):
        for k in (0,1):
            with tempfile.TemporaryDirectory() as t:
                desk,m,project,keys=self.case(Path(t).resolve(),k);before=m.d['artifacts']['right.norm'].copy();left=m.d['artifacts']['left.norm'];p=m.file('left.norm')
                # Exact current wrong normalized output, not stale raw bytes.
                p=m.root/'planted-left-source.json';p.write_bytes(W.canon(story.text_source('Foreign invented scene.','typed story')));m.register('left.norm','story-source',p.name,parents=[z['id'] for z in left['parents']],guard_parents=[z['id'] for z in left.get('guard_parents',[])],draft=True)
                GS.reset_witness(m);report=desk.retake_status(artifact='left.norm');tasks=[x for x in report['tasks'] if x['category']=='RECHECK_CURRENT_METADATA'];self.assertEqual(len(tasks),1,report);t0=tasks[0];self.assertTrue(t0['actionable']);self.assertIn('guard.out',t0['impact']['artifact_ids']);self.assertNotIn('right.norm',t0['impact']['artifact_ids']);self.assertTrue(any(e['dependent']=='guard.out' and e['edge']=='guard' for e in t0['impact']['dependency_edges']))
                result=desk.recheck_artifact('left.norm',t0['id'],head=report['head']);self.assertEqual(result['gates']['normalize-source'],'FAIL');self.assertTrue(result['no_new_attempt']);self.assertEqual(result['head'],report['head'])
                with self.assertRaises(ValueError):desk.recheck_artifact('left.norm',t0['id'],head=report['head'])
                new=desk.retake_status(artifact='left.norm');failed=[x for x in new['tasks'] if x['category']=='CODE_ONLY_RETAKE_REQUIRED'];self.assertEqual(len(failed),1,new);self.assertEqual(failed[0]['target_stage'],'left');self.assertFalse(failed[0]['actionable']);self.assertEqual(failed[0]['scope']['entity'],'left.norm');self.assertIn('guard.out',failed[0]['impact']['artifact_ids']);self.assertNotIn('right.norm',failed[0]['impact']['artifact_ids']);self.assertFalse(new['production_ready'])
                # Current failed output alone is not a permission to restart
                # unchanged deterministic work, and no attempt is consumed.
                with self.assertRaises(ValueError):desk.claim_retake('left.norm',failed[0]['id'],'worker',2*10**9,head=new['head'])
                fresh=desk.manager.manifest(project['name']);self.assertEqual(fresh.d['artifacts']['right.norm'],before);self.assertEqual(len(desk.manager.load()[1]['claims']),0)
    def test_current_human_signature_only_affects_exact_consumers(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();d=h/'out';d.mkdir();trust,keys=make(h/'keys',{'owner':'owner','reviewer':'reviewer'});m=Manifest(d/'manifest.json','scoped-generic-review',trust=trust)
            def put(i,kind,x,parents=()):p=d/(i+'.json');p.write_bytes(W.canon(x));m.register(i,kind,p.name,parents=parents)
            put('left-review','fixture-reviewed',{'story':'original A'});put('left','data',{'metadata':'A only'});m.register('left','data','left.json',guard_parents=['left-review']);put('right','fixture-reviewed',{'story':'original B'});policy={'raw':['data'],'gates':{'fixture-reviewed':{'review':'review-1'}},'human':{'review':'reviewer'}};ev=[dict(rule='review',verdict='PASS',observed='disposable exact metadata observation only')]
            for i in ('left-review','right'):m.record(i,'review','PASS',ev,'review-1',by=keys['reviewer'])
            qw=[]
            for i in ('left','right'):
                s=D.Stage(i,(),(D.Output(i+'.out',i+'-out.json'),),(('cpu',1),),MG.digest(i),2,60.)
                qw.append(dict(stage=s.record(),department='planning',inputs=[i],output_kinds={i+'.out':'data'},capabilities=['metadata'],quote_micro=0))
            plan=dict(format=MG.PLAN,project=m.project,policy_sha256=MG.digest(policy),budget={'cap_micro':0,'wall_ns':180*10**9},quotas={'workers':2,'cpu':2},departments={'planning':2},workers={'worker':dict(departments=['planning'],capabilities=['metadata'],slots=2,no_paid=True)},required_stages=['left','right'],release_requested=False,jobs=qw)
            q=MG.Manager(d/'manager.json',m.path,policy,manifest_factory=lambda path,project:Manifest(path,project,trust=trust));q.initialize(plan)
            l=q.claim('left','worker',q.snapshot_for('left'),30*10**9);r=q.claim('right','worker',q.snapshot_for('right'),30*10**9)
            m.record('left-review','review','PASS',ev,'review-1',by=keys['reviewer']);s=q.status()['jobs'];self.assertEqual(s['left']['state'],'RECOVERY_REQUIRED');self.assertEqual(s['right']['state'],'CLAIMED');self.assertEqual(q.snapshot_for('right').record(),r['snapshot']);self.assertNotEqual(q.snapshot_for('left').record(),l['snapshot'])
    def test_exact_bounded_retake_reservation_after_fixture_terminal(self):
        from production_desk import MG as M
        from regress.production_desk import Case,S
        with tempfile.TemporaryDirectory() as tmp:
            x=Case(Path(tmp));a,b,c=x.names
            trust,keys=make(x.base/'keys',{'owner':'owner'})
            m=Manifest(x.m.path,project=x.m.project,trust=trust)
            m.source('exact original fixture permission',True,keys['owner'])
            x.d.manager.manifest_factory=lambda path,project:Manifest(path,project,trust=trust)
            st=x.snapshot();h=x.d.claim('one',3*S,head=st['head'])
            self.assertEqual(h['stage'],a)
            # Synthetic failed terminal metadata only; no successful worker.
            p=x.out/'terminal-report.json';p.write_text('fixture terminal; no process spawned');m.register('terminal','report',p.name,parents=[r['id'] for r in h['snapshot']['refs']])
            x.d.manager.finish(h['claim_id'],'one',error='fixture failed',terminal_evidence=M.fresh_ref(m,'terminal'),verify_terminal=lambda *_:True)
            q,_=x.d._record();oid=q['jobs'][a][0].outputs[0].id
            z=x.out/'stale-fixture.json';z.write_text('original candidate metadata');m.register(oid,'data',z.name,parents=[r['id'] for r in h['snapshot']['refs']],draft=True)
            z.write_text('changed unregistered fixture bytes')
            report=x.d.retake_status(artifact=oid);tasks=[r for r in report['tasks'] if r['category']=='STALE_ARTIFACT_RECOMPUTE_REQUIRED']
            self.assertEqual(len(tasks),1,report);self.assertTrue(tasks[0]['actionable'],report)
            t=tasks[0];self.assertEqual(t['target_stage'],a);self.assertNotIn(c,t['impact']['affected_stages'])
            r=x.d.claim_retake(oid,t['id'],'one',3*S,head=report['head'])
            self.assertEqual(r['ordinal'],2);self.assertEqual(r['stage'],a);self.assertEqual(r['retake_scope']['id'],t['id'])
            with self.assertRaises(ValueError):x.d.claim_retake(oid,t['id'],'one',3*S,head=report['head'])
            self.assertEqual(len(x.d.manager.load()[1]['claims']),2)
if __name__=='__main__':unittest.main(verbosity=2)
