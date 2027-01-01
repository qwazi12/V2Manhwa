"""Only temporary test signing keys and metadata, no media reads."""
import sys,unittest,tempfile,json,uuid
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
import keys
from studio import source_review_identity as S,signer as SG
from finish import production_cels as PC
from world import background_plan as B
from render import environment_recipe as ER
from motion import worker as W
def sign(f,person):return B.CM.signed(f,person,'2000-01-01T00:00:00Z',uuid.uuid4().hex)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.trust,cls.people=keys.make(Path(cls.tmp.name)/'keys',{'owner':'owner','owner2':'owner','reviewer':'reviewer'})
        # Genuine alternate reviewer principal bound to the SAME owner key.
        a=cls.trust/'allowed_signers';line=a.read_text().splitlines()[0];a.write_text(a.read_text()+line.replace('owner ','alias ',1)+'\n')
        r=cls.trust/'roles.json';v=json.loads(r.read_text());v['alias']='reviewer';r.write_text(json.dumps(v))
        cls.people['alias']=SG.Signer(cls.people['owner'].key,'alias')
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.events={};self.m=SimpleNamespace(project='original',trust=self.trust,ledger=lambda:self.events)
        self.a=dict(id='surface',kind='plate',fp='a'*64,sha256='b'*64,version=1)
        self.doc=dict(shot='S',i=4,surface_ids=['ground'])
    def test_distinct_roles(self):
        for expected in ('owner','reviewer'):
            d=sign(ER.facts(self.m.project,self.doc,self.a,expected),self.people[expected])
            self.assertEqual(ER.verify_signature(self.m,self.doc|{expected:d},self.a,expected),self.people[expected].id)
    def test_second_owner_not_reviewer(self):
        f=ER.facts(self.m.project,self.doc,self.a,'reviewer')
        s=sign(f,self.people['owner2'])
        # Generic reviewer permission does verify this owner: the actual bug.
        self.assertFalse(SG.counts({k:s[k] for k in SG.FORM},s['sig'],self.trust,'reviewer',{}))
        with self.assertRaises(PC.Invalid):ER.verify_signature(self.m,self.doc|{'reviewer':s},self.a,'reviewer')
    def test_alias_same_key(self):
        d=sign(ER.facts(self.m.project,self.doc,self.a,'reviewer'),self.people['alias'])
        k=ER.verify_signature(self.m,self.doc|{'reviewer':d},self.a,'reviewer')
        self.assertEqual(k,self.people['owner'].id)
        with self.assertRaises(PC.Invalid):S.apart(k,self.people['owner'].id)
        self.assertEqual(S.apart(self.people['reviewer'].id,self.people['owner'].id),self.people['reviewer'].id)
    def test_legacy_plate_scope(self):
        plate=dict(id=self.a['id'],asset=self.a,version=1,guide_shot='S')
        p=plate|{'approval':sign(B.plate_facts(plate),self.people['owner'])}
        self.assertEqual(S.plate_owner(self.m,self.a,p),self.people['owner'].id)
        with self.assertRaises(PC.Invalid):S.plate_owner(self.m,self.a,p|{'guide_shot':'other'})
        with self.assertRaises(PC.Invalid):S.plate_owner(self.m,self.a|{'id':'foreign'},p)
    def test_native_plate_owner_event(self):
        v=dict(key_id=self.people['owner'].id,event='original',evidence=[{'exact':'metadata'}])
        approval=dict(format='environment-native-owner-plate-1',artifact=self.a,owner_event=v['event'],evidence_sha256=W.sha(W.canon(v['evidence'])))
        from studio import art_terminal_verifier as A
        with patch.object(A,'signed',return_value=v):
            self.assertEqual(S.plate_owner(self.m,self.a,{'approval':approval}),v['key_id'])
            for a in [approval|{'owner_event':'foreign'},approval|{'artifact':self.a|{'sha256':'c'*64}},approval|{'evidence_sha256':'d'*64}]:
                with self.assertRaises(PC.Invalid):S.plate_owner(self.m,self.a,{'approval':a})
    def test_aux_paint_distinct_owner(self):
        from render import ordinary_auxiliary as OA
        owner=self.people['owner'].id;reviewer=self.people['reviewer'].id
        with patch.object(OA,'reviewer_scope',return_value={}),patch.object(OA,'require_review',side_effect=[owner,reviewer]) as r:
            self.assertEqual(OA.paint_review(self.m,'paint',self.a,'recipe',self.a,{},{}),reviewer)
            self.assertEqual([x.args[1:5] for x in r.call_args_list],[('recipe',OA.OWNER,OA.OWNER_RULE,'owner'),('paint',OA.ART,OA.ART_RULE,'reviewer')])
        with patch.object(OA,'reviewer_scope',return_value={}),patch.object(OA,'require_review',side_effect=[owner,owner]):
            with self.assertRaises(PC.Invalid):OA.paint_review(self.m,'paint',self.a,'recipe',self.a,{},{})
    def test_wrong_source_scope(self):
        f=ER.facts(self.m.project,self.doc,self.a,'reviewer')
        s=sign(f,self.people['reviewer'])
        with self.assertRaises(PC.Invalid):ER.verify_signature(self.m,self.doc|{'reviewer':s,'i':5},self.a,'reviewer')
if __name__=='__main__':unittest.main()
