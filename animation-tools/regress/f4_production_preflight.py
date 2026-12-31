"""Read-only preflight controls using actual policy/routes and data-only records."""
import copy,json,os,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent;sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import production_preflight as P,manager as MG,dag_scheduler as D
from manifest import Manifest

NOW=1_700_000_000_000_000_000

class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.inv=P.route_inventory()
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name).resolve()
        self.out=self.root/'out';self.out.mkdir();self.pf=self.root/'project.json';self.source=self.root/'source.json';self.source.write_text('{}')
        self.proj={'name':'fixture','source':{'origin':'synthetic data no release'},'fps':24,'stages':[dict(id='source',department='intake',files=[str(self.source)],kind='data')]}
        self.mp=self.out/'manifest.json';self.m=Manifest(self.mp,'fixture');self.worker=self.root/'fixture_worker.py';self.worker.write_text('raise RuntimeError("not executed")\n')
    def add_stage(self,sid,kind='data',dept='production',needs=('source',)):
        self.proj['stages'].append(dict(id=sid,department=dept,run=['{py}',str(self.worker)],needs=list(needs),makes=[dict(id=sid+'-result',kind=kind,path=sid+'.json')]))
    def write_project(self):self.pf.write_bytes(P.canon(self.proj))
    def register_source(self):
        self.m.register('src:source.json','data',str(self.source))
    def register(self,sid,kind='data',draft=False):
        path=self.out/'.store'/sid/'fixture-v1'/f'{sid}.json';path.parent.mkdir(parents=True,exist_ok=True);path.write_text('{}')
        self.m.register(sid+'-result',kind,str(path.relative_to(self.out)),parents=['src:source.json'],draft=draft)
        return self.m.d['artifacts'][sid+'-result']
    def pre(self,**kw):
        self.write_project();return P.project_preflight(self.pf,self.out,now_ns=NOW,**kw)
    def stage(self,r,i):return next(x for x in r['stages'] if x['stage']==i)
    def test_01_actual_routes_not_test_counts(self):
        inv=self.inv;rows={(x['kind'],x['gate']):x for x in inv['rows']}
        self.assertEqual(rows['plan-2','plan']['state'],'CONNECTED')
        self.assertEqual(rows['actor-state-plan','source-proof']['state'],'CONNECTED')
        self.assertEqual(rows['sheet','migration']['state'],'NOT_BUILT')
        self.assertEqual(rows['film','playback']['state'],'HUMAN_APPROVAL')
        self.assertEqual(rows['data',None]['state'],'RAW_NO_GATE')
        route=rows['plan-2','plan'];fn,files=P.GS.ROUTES['plan-2']['plan']
        self.assertEqual(route['tool'],'plan@'+P.GS.ident(files));self.assertEqual(route['checker_closure_sha256'][files[0]],P.OB.code_digest(ROOT/files[0]))
        self.assertTrue(inv['counts']['CONNECTED']>0);self.assertTrue(inv['counts']['NOT_BUILT']>0)
    def test_02_disconnected_invalid_and_human_conflict(self):
        calls=[]
        def checker(ctx):calls.append(ctx);raise AssertionError('metadata never executes a gate')
        policy=dict(raw=['data'],human={'review':'owner'},gates={'a':{'check':'v1'},'b':{'review':'v1'},'c':{'future':'not-built'},'d':{'invalid':'v1'},'e':{'check':'v1'}})
        routes={'b':{'review':(checker,['studio/gateset.py'])},'d':{'invalid':(checker,['missing.py'])},'e':{'check':(checker,['studio/gateset.py'])},'extra':{'orphan':(checker,['studio/gateset.py'])}}
        inv=P.route_inventory(policy,routes);states={(x['kind'],x['gate']):x['state'] for x in inv['rows']}
        self.assertEqual(states['a','check'],'MISSING_ROUTE');self.assertEqual(states['b','review'],'ROUTE_CONFLICT')
        self.assertEqual(states['c','future'],'NOT_BUILT');self.assertEqual(states['d','invalid'],'INVALID_ROUTE');self.assertEqual(states['e','check'],'CONNECTED')
        self.assertIn('ORPHAN_ROUTE',{x['state'] for x in inv['gaps']});self.assertEqual(calls,[])
    def test_03_missing_required_stage_and_scope_unknown(self):
        self.add_stage('plan','plan-2');r=self.pre();self.assertFalse(r['scope_complete_known']);self.assertFalse(r['release_ready']);self.assertEqual(self.stage(r,'plan')['execution'],'NOT_RUN')
        required=[dict(id='source',department='intake',outputs={'src:source.json':'data'},needs=[]),dict(id='plan',department='production',outputs={'plan-result':'plan-2'},needs=['source']),dict(id='draw',department='art',outputs={'draft-cel':'cel-candidate'},needs=['plan'])]
        c=P.canon(dict(format='production-readiness-contract-1',project='fixture',project_sha256=P.sha(self.pf.read_bytes()),required_stages=required))
        r=self.pre(contract_bytes=c,contract_sha256=P.sha(c));self.assertTrue(r['scope_complete_known']);self.assertEqual(self.stage(r,'draw')['structural'],'MISSING_STAGE');self.assertFalse(r['required_structural_complete'])
        with self.assertRaises(P.PreflightError):self.pre(contract_bytes=c,contract_sha256='0'*64)
    def test_04_real_manifest_record_not_live_witness(self):
        self.add_stage('plan','plan-2');self.register_source();a=self.register('plan','plan-2');r=self.pre()
        self.assertEqual(self.stage(r,'plan')['execution'],'BLOCKED')
        route=next(x for x in self.inv['rows'] if x['kind']=='plan-2' and x['gate']=='plan')
        rv=P.PL.POLICY['gates']['plan-2']['plan']
        # Deliberately manufacture a matching historical record. It cannot
        # grant preflight readiness or be called a live runner witness.
        checker=route['files'][0]['path'];ev=dict(artifact='plan-result',version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker=checker,checker_sha256=route['checker_closure_sha256'][checker])
        self.m.record('plan-result','plan','PASS',[dict(rule='fixture',verdict='PASS',observed='synthetic historical claim',evidence=ev)],rule_version=rv,tool=route['tool'])
        r=self.pre();row=self.stage(r,'plan');self.assertEqual(row['execution'],'CURRENT_RECORD_UNWITNESSED',row);self.assertFalse(r['release_ready'])
        self.m.record('plan-result','plan','PASS',[dict(rule='fixture',verdict='PASS',observed='wrong tool')],rule_version=rv,tool='plan@stale')
        r=self.pre();row=self.stage(r,'plan');self.assertEqual(row['execution'],'BLOCKED');self.assertEqual(row['outputs'][0]['gates'][0]['state'],'STALE_OR_UNBOUND_RECORD')
    def test_05_human_pending_and_policy_not_built(self):
        self.add_stage('preview','preview');self.add_stage('actor','sheet');self.register_source();self.register('preview','preview');self.register('actor','sheet')
        r=self.pre();self.assertEqual(self.stage(r,'preview')['execution'],'PENDING_REVIEW');self.assertEqual(self.stage(r,'actor')['execution'],'BLOCKED')
        self.assertIn('migration',{x['gate'] for x in self.stage(r,'actor')['gate_gaps']})
        self.assertIn('preview-result',{x['artifact'] for x in r['pending_human_decisions']})
    def test_06_stale_parent_and_wrong_output_path(self):
        self.add_stage('work');self.register_source();self.register('work')
        self.assertEqual(self.stage(self.pre(),'work')['execution'],'CURRENT_RECORD')
        self.source.write_text('changed');r=self.pre();self.assertEqual(self.stage(r,'work')['execution'],'BLOCKED')
        self.register_source();f=self.out/'wrong.json';f.write_text('wrong direct output');self.m.register('work-result','data','wrong.json',parents=['src:source.json'])
        self.assertEqual(self.stage(self.pre(),'work')['execution'],'BLOCKED')
    def test_guard_scope_current_and_reverted(self):
        self.add_stage('work');self.register_source();a=self.register('work')
        f=self.out/'sibling.json';f.write_text('guard');self.m.register('sibling','data',f.name)
        self.m.register('work-result','data',a['path'],parents=['src:source.json'],guard_parents=['sibling'])
        self.assertEqual(self.stage(self.pre(),'work')['execution'],'CURRENT_RECORD')
        f.write_text('changed');self.m.register('sibling','data',f.name)
        f.write_text('guard');self.m.register('sibling','data',f.name)
        self.assertEqual(self.stage(self.pre(),'work')['execution'],'BLOCKED')
    def test_guard_outside_scope_blocks_before_read(self):
        self.add_stage('work');self.register_source();a=self.register('work')
        f=self.root/'undeclared.json';f.write_text('guard');self.m.register('sibling','data',str(f))
        self.m.register('work-result','data',a['path'],parents=['src:source.json'],guard_parents=['sibling'])
        with self.assertRaisesRegex(ValueError,'outside declared'):
            P.safe_artifact(self.m,'work-result',{self.source.resolve()},self.root,self.out)
        self.assertEqual(self.stage(self.pre(),'work')['execution'],'BLOCKED')
    def test_07_manager_pinned_current_lease_not_worker_liveness(self):
        self.add_stage('work');self.register_source();self.write_project()
        st=self.proj['stages'][-1];req=dict(department='production',capabilities=['python'],resources={'cpu':1},quote_micro=0)
        s=D.Stage('work',(),(D.Output('work-result','work.json'),),(('cpu',1),),MG.digest(dict(project=self.proj['name'],stage=st,requirements=req)),2,3600.)
        plan=dict(format=MG.PLAN,project='fixture',policy_sha256=MG.digest(P.PL.POLICY),budget=dict(cap_micro=0,wall_ns=100*10**9),quotas=dict(workers=1,cpu=1),departments={'production':1},workers={'synthetic-worker':dict(departments=['production'],capabilities=['python'],slots=1,no_paid=True)},required_stages=['work'],release_requested=False,
                  jobs=[dict(stage=s.record(),department='production',inputs=['src:source.json'],output_kinds={'work-result':'data'},capabilities=['python'],quote_micro=0)])
        j=self.out/'manager.json';mgr=MG.Manager(j,self.mp,P.PL.POLICY,clock=lambda:NOW)
        mgr.initialize(plan);mgr.claim('work','synthetic-worker',mgr.snapshot_for('work'),5*10**9);head=mgr.load()[1]['head']
        before={p.name:p.read_bytes() for p in (j,self.mp,self.pf)};lock=j.with_suffix('.json.lock');lock.unlink(missing_ok=True)
        r=P.project_preflight(self.pf,self.out,journal=j,journal_head=head,now_ns=NOW)
        own=self.stage(r,'work')['ownership'];self.assertEqual(own['state'],'CURRENT_PINNED_LEASE',own);self.assertIn('liveness',own['detail'])
        u=P.project_preflight(self.pf,self.out,journal=j,now_ns=NOW);self.assertEqual(self.stage(u,'work')['ownership']['state'],'RECORDED_UNVERIFIED')
        expired=P.project_preflight(self.pf,self.out,journal=j,journal_head=head,now_ns=NOW+6*10**9);self.assertEqual(self.stage(expired,'work')['ownership']['state'],'RECONCILE_REQUIRED')
        self.assertFalse(lock.exists());self.assertEqual(before,{p.name:p.read_bytes() for p in (j,self.mp,self.pf)})
    def test_08_contract_route_not_inferred_and_historical_block(self):
        self.add_stage('work');self.register_source();self.register('work');self.write_project()
        rep=dict(project='fixture',manifest_rev=self.m.d['rev'],runId='fixture-run',stages=[dict(stage='work',state='FAILED',why=['historical failure'],draft=False,attempts=1)],release=dict(blocked=True))
        (self.out/'gate-report.json').write_bytes(P.canon(rep))
        r=self.pre();self.assertEqual(self.stage(r,'work')['execution'],'BLOCKED');self.assertTrue(r['historical_run']['matches_manifest_revision'])
        self.assertFalse(r['release_ready'])
if __name__=='__main__':unittest.main(verbosity=2)
