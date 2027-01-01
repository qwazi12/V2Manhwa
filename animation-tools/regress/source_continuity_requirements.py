"""Symbolic source obligations only, no picture or production authority."""
import sys,tempfile,unittest,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from world import continuity_record as CR,plan_world as PW
from plan import planner,story,continuity_obligations as CO
from finish import production_cels as PC
from manifest import Manifest
from gateset import Ctx
import keys,run
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.h=Path(t.name).resolve()
        trust,people=keys.make(self.h/'keys',{'owner':'owner','reviewer':'reviewer'})
        self.h=self.h/'project';self.h.mkdir()
        self.m=Manifest(self.h/'manifest.json','fixture',trust=trust);self.owner=people['owner']
        self.p=self.h/'plan.json';self.plan=planner.make(story.text_source('A guard waits. A clerk nods. The guard looks at the clerk.'),delivery_rates=(24,48,60));self.p.write_bytes(PW.canon(self.plan))
        self.m.register('plan','plan-2',self.p.name,draft=False);self.m.source('fixture',True,by=self.owner,note='disposable metadata source only')
        self.c=Ctx(ROOT,{},self.p,m=self.m,id='plan')
        self.rec={'plan':(self.p,self.m.d['artifacts']['plan'])}
    def test_exact_metadata(self):
        # Plan gate's complete independent witness is explicitly substituted;
        # actual owner source signature is disposable and current.
        with patch.object(PC,'approved') as approved:
            d=CR.approved_requirements(self.m,self.c,self.rec,['plan'],[])
            self.assertFalse(d['production_release']);self.assertFalse(d['obligations']['production_eligible']);self.assertFalse(d['obligations']['world_verified'])
            self.assertTrue(CO.verify(self.plan,CO.canon(d['obligations'])));self.assertEqual(d['plan'],PC.pin(self.rec['plan'][1]))
            approved.assert_called_once()
    def test_registered_guarded_source_replay(self):
        project=dict(name='fixture',stages=[dict(id='requirements',run=['{py}',run.CONTINUITY_WORKER,CR.SOURCE_REQUIREMENTS],makes=[dict(id='req',kind=CR.SOURCE_REQUIREMENTS,path=CR.SOURCE_REQUIREMENTS+'.json')])])
        def put(i,kind,value,parents,guards=(),draft=False):
            p=self.h/(i+'.json');p.write_bytes(PW.canon(value));self.m.register(i,kind,p.name,parents=parents,guard_parents=guards,draft=draft)
            return Ctx(ROOT,project,p,m=self.m,id=i)
        with patch.object(PC,'approved'):
            doc=CR.approved_requirements(self.m,self.c,self.rec,['plan'],[])
            c=put('req',CR.SOURCE_REQUIREMENTS,doc,['plan'])
            self.assertEqual(CR.requirements_gate(c)[0]['verdict'],'PASS')
            c=put('ledger',CR.LEDGER,doc['obligations'],['plan'],['req'],True)
            self.assertEqual([f['verdict'] for f in CR.source(c)],['PASS','NEEDS REVIEW'])
            c=put('bad-ledger',CR.LEDGER,doc['obligations'],['plan'],[],True)
            self.assertEqual(CR.source(c)[0]['verdict'],'FAIL')
            bad=copy.deepcopy(doc);bad['obligations']['world_verified']=True
            c=put('forged',CR.SOURCE_REQUIREMENTS,bad,['plan'])
            self.assertEqual(CR.requirements_gate(c)[0]['verdict'],'FAIL')
    def test_missing_approval_and_alias(self):
        with patch.object(PC,'approved',side_effect=PC.Hold('no independent plan witness')),self.assertRaises(PC.Hold):CR.approved_requirements(self.m,self.c,self.rec,['plan'],[])
        rec=copy.deepcopy(self.rec);rec['plan'][1]['draft']=True
        with self.assertRaises(ValueError):CR.approved_requirements(self.m,self.c,rec,['plan'],[])
        rec=copy.deepcopy(self.rec);rec['alias']=rec['plan']
        with self.assertRaises(ValueError):CR.approved_requirements(self.m,self.c,rec,['plan'],['alias'])
        self.p.write_bytes(self.p.read_bytes()+b' ')
        with self.assertRaises(PC.Hold):CR.approved_requirements(self.m,self.c,self.rec,['plan'],[])
    def test_exact_coordinator(self):
        s=dict(id='o',run=['{py}',run.CONTINUITY_WORKER,CR.SOURCE_REQUIREMENTS],inputs=['plan'],makes=[dict(id='src-req',kind=CR.SOURCE_REQUIREMENTS,path=CR.SOURCE_REQUIREMENTS+'.json')])
        self.assertEqual(run.coordinator_mode(s),CR.SOURCE_REQUIREMENTS);self.assertFalse(run.media_stage(s))
        s['diagnostic']=True
        with self.assertRaises(ValueError):run.coordinator_mode(s)
if __name__=='__main__':unittest.main(verbosity=2)
