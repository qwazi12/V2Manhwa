"""Original data-only symbolic source/author scope. No signing, media or approval."""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from world import continuity_record as CR,continuity_authority as A,continuity_directives as CD,plan_world as PW
from plan import planner,story,continuity_obligations as CO
from finish import production_cels as PC
from fractions import Fraction
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name);self.rec={};self.m=Mock();self.m.source_ok.return_value=True;self.m.source_scope.return_value={'identity':{'test':'metadata'}};self.m.project='fixture';self.m.trust={};self.m.ledger.return_value={};self.m.d={'source':{'event':'current'},'artifacts':{}}
    def put(self,i,kind,d,parents=(),draft=False,guards=()):
        p=self.root/(i+'.json');p.write_bytes(PW.canon(d))
        a=dict(id=i,kind=kind,version=1,fp=CD.digest(i.encode()),sha256=CD.digest(p.read_bytes()),parents=[dict(id=x) for x in parents],guard_parents=[dict(id=x) for x in guards],draft=draft)
        self.rec[i]=(p,a);self.m.d['artifacts'][i]=a;return PC.pin(a)
    def fixture(self,text):
        self.rec.clear();self.m.d['artifacts'].clear()
        p=planner.make(story.text_source(text),delivery_rates=(24,48,60));l=CO.derive(p)
        ticks=int(Fraction(240)/Fraction(*p['timing']['hz'])*p['timing']['frames'])
        s=dict(hz=240,samples_n=ticks+1,source={'plan_sha256':p['plan_sha256']},people=[{'id':i} for i in l['actors']],things=[{'id':i} for i in l['props']],objects=[{'id':'set'}])
        pp=self.put('plan','plan-2',p);sp=self.put('stage','stage',s,['plan'])
        self.put('requirements',CR.SOURCE_REQUIREMENTS,dict(format=CR.SOURCE_RULES,plan=pp,obligations=l,authority='SOURCE_WORLD_OBLIGATIONS_ONLY',production_release=False),['plan'])
        lp=self.put('ledger',CR.APPROVED_LEDGER,l,['plan','requirements'])
        # CO canonical wire bytes are exact (PW.canon uses same for ASCII originals).
        self.rec['ledger'][0].write_bytes(CO.canon(l));self.rec['ledger'][1]['sha256']=CD.digest(CO.canon(l));lp=PC.pin(self.rec['ledger'][1])
        u=dict(format=CD.FORMAT,plan_sha256=pp['sha256'],stage_sha256=sp['sha256'],ledger_sha256=lp['sha256'],actors={a:[dict(i=[0,ticks],condition='healthy',breathing=True,source='original authored intent only',fallback_attention={'kind':'point','point_m':[1,1,2]},idle_intent='individually waiting',still_reason='quiet authored interval')] for a in l['actors']},props={q:dict(source='author declaration',max_speed_mps=1.,attachments=[]) for q in l['props']},air=dict(source='author inventory only',scope=[],entities=[],coverage=[dict(id=z,source='authored declaration only',effects=[],none_reason='no authored effect identified') for z in [*l['actors'],*l['props'],'set']],gravity_mps2=[0,-9.8,0],field=None))
        up=self.put('raw','data',u)
        pins=dict(plan=pp,stage=sp,ledger=lp,raw=up)
        self.args=p,s,l,u,pins
        self.selected=['plan','stage','ledger','raw']
        body=dict(format=A.APPROVED_FORMAT,project_identity={'test':'metadata'},source_event='current',roles={**pins,'requirements':PC.pin(self.rec['requirements'][1])},scope=A.symbolic_coverage(*self.args))
        # Empty stamp placeholders are never accepted by real verifier. Tests
        # substitute only the independent approval boundary, not scope replay.
        self.put('review','data',dict(subject=body,author=None,reviewer=None))
        return body
    def test_two_worlds_exact_symbolic(self):
        for src in ('In a station, a clerk waits. A guard nods.','In a yard, a cook waits by a cup.'):
            body=self.fixture(src)
            with patch.object(PC,'approved') as approve,patch.object(A,'signatures') as sig:
                raw=CR.approved_ledger(self.m,None,self.rec,['plan','requirements'],[])
                self.assertEqual(raw,CO.canon(self.args[2]))
                author,b=A.approved_author(self.m,None,self.rec,self.selected,['review'])
                self.assertEqual(author,self.rec['raw'][0].read_bytes());self.assertEqual(b,body);self.assertTrue(b['scope']['material_physical_visual_owed']);self.assertFalse(b['scope']['force_material_visual_approved'])
                self.assertEqual(b['scope']['terminal_lifecycle_checked'],True)
                sig.assert_called_once();self.assertGreater(approve.call_count,0)
    def test_draft_or_foreign_input(self):
        self.fixture('In a station, a clerk waits. A guard nods.')
        with patch.object(PC,'approved'):
            self.rec['ledger'][1]['draft']=True
            with self.assertRaisesRegex(ValueError,'draft'):A.approved_author(self.m,None,self.rec,self.selected,['review'])
            self.rec['ledger'][1]['draft']=False
            self.rec['requirements'][1]['parents']=[]
            with self.assertRaisesRegex(ValueError,'ancestry'):CR.approved_ledger(self.m,None,self.rec,['plan','requirements'],[])
            self.rec['requirements'][1]['parents']=[{'id':'plan'}]
            with self.assertRaisesRegex(ValueError,'guard alias'):CR.approved_ledger(self.m,None,self.rec,['plan','requirements'],['review'])
    def test_missing_review_or_wrong_packet(self):
        self.fixture('In a station, a clerk waits. A guard nods.')
        with patch.object(PC,'approved'):
            with self.assertRaisesRegex(A.Hold,'signed'):A.approved_author(self.m,None,self.rec,self.selected,[])
            with self.assertRaisesRegex(A.Hold,'signed'):A.approved_author(self.m,None,self.rec,self.selected,['review'])
            self.m.d['source']['event']='later'
            with self.assertRaisesRegex(ValueError,'exact current authored'):A.approved_author(self.m,None,self.rec,self.selected,['review'])
    def test_wrong_prop_and_effect_scope(self):
        self.fixture('In a yard, a cook waits by a cup.')
        p,s,l,u,pins=self.args
        self.assertTrue(l['props'])
        d=copy.deepcopy(u);d['props'].clear()
        with self.assertRaisesRegex(A.Hold,'prop handling'):A.symbolic_coverage(p,s,l,d,pins)
        d=copy.deepcopy(u);prop=next(iter(d['props']));d['props'][prop]['attachments']=[dict(i=[0,0],actor=next(iter(l['actors'])),joint='Lhand',offset_world_m=[0,0,0])]
        with self.assertRaisesRegex(ValueError,'without source owner'):A.symbolic_coverage(p,s,l,d,pins)
        d=copy.deepcopy(u);d['air']['coverage'].pop()
        with self.assertRaisesRegex(ValueError,'coverage differs'):A.symbolic_coverage(p,s,l,d,pins)
    def test_missing_terminal_actor(self):
        self.fixture('In a station, a clerk waits. A guard nods.')
        p,s,l,u,pins=self.args
        d=copy.deepcopy(u);d['actors'][next(iter(l['actors']))][0]['i'][1]-=1
        with self.assertRaisesRegex(A.Hold,'terminal actor'):A.symbolic_coverage(p,s,l,d,pins)
if __name__=='__main__':unittest.main()
