"""Current owner decision requests only, two original metadata projects.
Disposable source/owner controls; no real approval or media.
"""
import sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'regress'),str(R)]
import manager as MG,dag_scheduler as D,keys
from manifest import Manifest

class Tests(unittest.TestCase):
    def test_current_owner_scope_two_projects(self):
        for text,parent,child in (('An original clerk waits in a station.','layout','actor-design'),('An original gardener sits near a tree.','setting','prop-design')):
            with self.subTest(text=text),tempfile.TemporaryDirectory() as t:
                h=Path(t).resolve();out=h/'project';out.mkdir();trust,people=keys.make(h/'disposable',{'owner-test':'owner'})
                m=Manifest(out/'manifest.json',parent+'-original-test',trust=trust)
                policy=dict(raw=['data'],gates={'layout-review':{'approve-layout':'layout-1'},'design-review':{'approve-design':'design-2','approve-view':'view-1'}},human={'approve-layout':'owner','approve-design':'owner','approve-view':'owner'})
                def put(id,kind,body,parents=()):
                    f=out/(id+'.json');f.write_text(body);m.register(id,kind,f.name,parents=parents)
                put('source','data',text);put(parent,'layout-review','fixture parent metadata',['source']);put(child,'design-review','fixture child metadata',[parent])
                st=D.Stage('prepare',(),(D.Output('candidate','candidate.json'),),(('cpu',1),),MG.digest(['prepare',text]),2,30.)
                plan=dict(format=MG.PLAN,project=m.project,policy_sha256=MG.digest(policy),budget=dict(cap_micro=0,wall_ns=100*10**9),quotas=dict(workers=1,cpu=1),departments=dict(art=1),workers={'test':dict(departments=['art'],capabilities=['data'],slots=1,no_paid=True)},required_stages=['prepare'],release_requested=False,jobs=[dict(stage=st.record(),department='art',inputs=['source',parent,child],output_kinds={'candidate':'data'},capabilities=['data'],quote_micro=0)])
                mgr=MG.Manager(out/'manager.json',m.path,policy,clock=lambda:10**18,manifest_factory=lambda path,project:Manifest(path,project,trust=trust));mgr.initialize(plan)
                def task(id,gate):
                    rows=[x for x in mgr.status()['owner_decisions'] if x['problem']['artifact']==id and x['problem']['gate']==gate];self.assertEqual(len(rows),1);return rows[0]
                p=task(parent,'approve-layout');c=task(child,'approve-design')
                self.assertFalse(p['actionable']);self.assertTrue(any(x['code']=='SOURCE PERMISSION' for x in p['remaining']))
                self.assertFalse(c['actionable']);self.assertTrue(any(x['artifact']==parent and x['gate']=='approve-layout' for x in c['remaining']))
                m.source('disposable source fixture',True,by=people['owner-test']);p=task(parent,'approve-layout');c=task(child,'approve-design')
                self.assertTrue(p['actionable']);self.assertFalse(c['actionable']);self.assertEqual(p['scope']['source_event'],m.d['source']['event'])
                self.assertEqual(p['scope']['rule_version'],'layout-1');self.assertEqual(c['scope']['rule_version'],'design-2')
                m.record(parent,'approve-layout','PASS',[dict(rule='fixture',verdict='PASS',observed='disposable metadata parent control only')],'layout-1',by=people['owner-test'])
                c=task(child,'approve-design');v=task(child,'approve-view');self.assertTrue(c['actionable']);self.assertTrue(v['actionable']);self.assertEqual(c['scope']['closure_sha256'],v['scope']['closure_sha256']);scope=c['scope']
                m.source('disposable source fixture',False)
                c=task(child,'approve-design');self.assertFalse(c['actionable']);self.assertTrue(any(x['code']=='SOURCE PERMISSION' for x in c['remaining']))
                m.source('disposable source fixture',True,by=people['owner-test']);c=task(child,'approve-design');self.assertTrue(c['actionable']);self.assertNotEqual(c['scope']['source_event'],scope['source_event'])
                put(parent,'layout-review','changed source-derived metadata',['source']);put(parent,'layout-review','fixture parent metadata',['source'])
                c=task(child,'approve-design');self.assertFalse(c['actionable']);self.assertIsNone(c['scope']['closure_sha256']);self.assertTrue(any(x['code']=='STALE INPUT' for x in c['remaining']))
                self.assertFalse(mgr.status()['jobs']['prepare']['state']=='COMPLETE')
if __name__=='__main__':unittest.main(verbosity=2)
