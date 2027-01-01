"""Current recorded negative review discovery and exact managed handoff.
Disposable synthetic metadata signatures only; no actual production media.
"""
import sys,tempfile,unittest,copy
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
import run
from studio import review_retake_desk as D,retake_queue as RQ,production_desk as Desk,manager as MG,dag_scheduler as DS
from manifest import Manifest
from regress import keys
from types import SimpleNamespace
from unittest.mock import patch
class Case:
    def __init__(self,tmp):
        h=Path(tmp);self.out=h/'out';self.out.mkdir();self.trust,self.people=keys.make(h/'keys',{'owner':'owner','reviewer':'reviewer'})
        self.m=Manifest(self.out/'manifest.json',project='retake-fixture',trust=self.trust)
        self.policy={'raw':['data'],'gates':{D.AV.JOB:{D.AV.HUMAN:D.AV.HUMAN_RULE},D.VS.JOB:{D.VS.HUMAN:D.VS.HUMAN_RULE}},'human':{D.AV.HUMAN:'reviewer',D.VS.HUMAN:'reviewer'}}
        stages=[]
        for sid,k in [('av',D.AV.JOB),('vis',D.VS.JOB),('source','data')]:
            p=self.out/(sid+'.json');p.write_text('{}');self.m.register(sid,k,p.name)
            st=DS.Stage(sid,(),(DS.Output(sid,p.name),),(('cpu',1),),MG.digest(sid),2,60.)
            stages.append(dict(stage=st.record(),department='final',inputs=[],output_kinds={sid:k},capabilities=['metadata'],quote_micro=0))
        # Existing signed negative metadata, actual synthetic signature
        # mechanism; this is not an enrolled live reviewer or valid art.
        for sid,c in [('av',D.AV),('vis',D.VS)]:
            self.m.record(sid,c.HUMAN,'FAIL',[dict(rule=c.HUMAN,verdict='FAIL',observed='Fixture negative observation',observation=dict(id='unit',rate=24,defects=[dict(frame=2,category='anatomy',observed='Fixture detached wrist')]))],c.HUMAN_RULE,by=self.people['reviewer'])
        p=self.out/'foreign.json';p.write_text('{}');self.m.register('foreign',D.AV.JOB,p.name)
        self.m.record('foreign',D.AV.HUMAN,'FAIL',[dict(rule=D.AV.HUMAN,verdict='FAIL',observed='unmanaged fixture')],D.AV.HUMAN_RULE,by=self.people['reviewer'])
        plan=dict(format=MG.PLAN,project=self.m.project,policy_sha256=MG.digest(self.policy),budget={'cap_micro':0,'wall_ns':180*10**9},quotas={'workers':2,'cpu':2},departments={'final':2},workers={'worker':dict(departments=['final'],capabilities=['metadata'],slots=2,no_paid=True)},required_stages=['av','vis','source'],release_requested=False,jobs=stages)
        self.manager=MG.Manager(self.out/'manager.json',self.m.path,self.policy,manifest_factory=lambda path,project:Manifest(path,project,trust=self.trust));self.manager.initialize(plan)
        self.P={'name':self.m.project};self.scope_sha='a'*64;self.config_sha='b'*64;self.project_raw=MG.canon(self.P) if hasattr(MG,'canon') else b'{}'
    def _record(self):return self.manager.load()[1],self.manager.manifest(self.m.project)
class T(unittest.TestCase):
    def test_actual_registered_managed_current_defects_discovered_without_media(self):
        with tempfile.TemporaryDirectory() as tmp:
            x=Case(tmp);q,m=x._record()
            with patch.object(D.RR,'plan_current',side_effect=AssertionError('no live planning in discovery')),patch.object(m,'file',side_effect=AssertionError('no media/source read')):
                z=D.discover(m,q)
            self.assertEqual({r['job']['id'] for r in z['recorded_reviews']},{'av','vis'});self.assertFalse(z['may_execute']);self.assertEqual([r['job']['id'] for r in D.discover(m,q,stage='vis')['recorded_reviews']],['vis'])
            self.assertTrue(all(not r['actionable'] and r['target_stage'] is None and r['symptoms'][0]['native_i']==20 for r in z['recorded_reviews']))
            with self.assertRaises(ValueError):D.discover(m,q,artifact='foreign')
            self.assertFalse(q['claims'])
    def test_existing_desk_cli_method_hold_without_current_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            x=Case(tmp)
            z=Desk.Desk.review_retake_status(x,artifact='av',verify_current=True)
            self.assertEqual(z['state'],'LIVE_REVIEW_REWITNESS_REQUIRED');self.assertFalse(z['may_execute']);self.assertNotIn('current_proposal',z)
            with self.assertRaises(ValueError):Desk.Desk.review_retake_status(x,diagnoses=[{}])
            self.assertFalse(x._record()[0]['claims'])
    def test_existing_queue_no_review_job_retake(self):
        with tempfile.TemporaryDirectory() as tmp:
            x=Case(tmp);q,m=x._record();z=RQ.build(m,q,x.policy,only_artifact='av')
            t=[r for r in z['tasks'] if r['category']=='REVIEW_DEFECT_INDEPENDENT_DIAGNOSIS_REQUIRED']
            self.assertEqual(len(t),1,z);self.assertFalse(t[0]['actionable']);self.assertIsNone(t[0]['target_stage'])
            self.assertFalse(any(r['category']=='HUMAN_REJECTED_RETAKE_REQUIRED' for r in z['tasks']))
    def test_stale_review_and_exact_managed_handoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            x=Case(tmp);q,m=x._record();p=m.file('av');p.write_text('{"changed":true}');m.register('av',D.AV.JOB,p.name)
            q,m=x._record();self.assertEqual(D.discover(m,q,artifact='av')['recorded_reviews'],[])
            o=dict(stage='source',scope=dict(atomic_output_ids=['source'],affected_stages=['source']),selected=dict(target=D.RR.pin(m.d['artifacts']['source'])),diagnosis={'fixture':'no actual signed approval'},review_verdict_sha256='c'*64)
            r=D.handoff(q,o);self.assertEqual(r['stage'],'source');self.assertFalse(r['actionable']);self.assertFalse(q['claims'])
            bad=copy.deepcopy(o);bad['scope']['atomic_output_ids'].append('vis')
            with self.assertRaises(ValueError):D.handoff(q,bad)
if __name__=='__main__':unittest.main()
