"""Metadata/real disposable signatures only, never generate pixels."""
import copy,sys,tempfile,unittest,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from assets import rig_successors as R,design_adoption as D,pack as P
from character import common as CM
from motion import worker as W
from f_design_adoption import data
from regress import keys
class Tests(unittest.TestCase):
    def args(self):
        o,p,j,f=data();S=D.recipe(o,p,j,f)['character_sheet'];S['approval']={'fixture':'pure numeric only'};sp=dict(id='sheet',kind='character-sheet',version=1,fp='2'*64,sha256='1'*64);K=R.skeleton(S,sp);kp=dict(id='skeleton',kind='skeleton',version=1,fp='3'*64,sha256=W.sha(W.canon(K)+b'\n'));return S,K,sp,kp
    def test_complete_roster(self):
        S,K,sp,kp=self.args();o=R.work_orders(S,K,sp,kp);self.assertEqual(len(o['items']),45);self.assertEqual(len({x['key'] for x in o['items']}),45);self.assertFalse(o['articulation_ready']);self.assertFalse(o['provider_authorized']);self.assertTrue(o['numeric_review_items']);self.assertTrue(all(x['requires_independent_assembled_pixels'] for x in o['items']));self.assertEqual(o,R.work_orders(S,K,sp,kp));self.assertTrue(W.canon(o))
    def test_wrong_rig(self):
        S,K,sp,kp=self.args();K['sheet']['sha256']='9'*64
        with self.assertRaises(ValueError):R.work_orders(S,K,sp,kp)
        S,K,sp,kp=self.args();S.pop('approval')
        with self.assertRaises(ValueError):R.skeleton(S,sp)
    def test_actual_owner_catalog_detached_signature(self):
        with tempfile.TemporaryDirectory() as t:
            trust,people=keys.make(Path(t)/'people',{'owner':'owner','reviewer':'reviewer'});C=dict(id='cat',version=1,actor='hero',sheet_sha256='1'*64,skeleton_sha256='2'*64);a=CM.signed(P.approval_facts(C),people['owner'],'2026-12-31T00:00:00Z',uuid.uuid4().hex);v=dict(verdict='PASS',by=people['owner'].principal,key_id=people['owner'].id,event=uuid.uuid4().hex,evidence=[dict(catalog_approval=a)]);self.assertEqual(R.catalog_signature(C,v,trust)['approval'],a)
            for bad in (dict(v,event=a['event']),dict(v,evidence=[dict(catalog_approval=dict(a,sig='00'))]),dict(v,evidence=[]),dict(v,by=people['reviewer'].principal)):
                with self.assertRaises(ValueError):R.catalog_signature(C,bad,trust)
            with self.assertRaises(ValueError):R.catalog_signature(dict(C,actor='other'),v,trust)
if __name__=='__main__':unittest.main()
