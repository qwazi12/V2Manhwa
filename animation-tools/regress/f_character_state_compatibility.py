"""Two unrelated canonical character reuse metadata controls."""
import sys,copy,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'regress'),str(R)]
import run
from assets import character_state_compatibility as C,design_jobs as DJ,design_adoption as DA,historical_character_archive as HA,pack as P
from motion import worker as W
H='a'*64
def fixture(k):
    entity,state,hair=('clerk','uniform','present') if k==0 else ('mountaineer','winter-coat','absent')
    p=dict(id='prior',kind='asset-pack',version=1,fingerprint='b'*64,sha256=H)
    d=dict(format=P.PACK,actor=entity,active_state=state,source_views={'expressions':{'neutral':{}}},materials={},states=[dict(id=state,hair=dict(status=hair,anchor='head',art={'file':'inert-metadata'} if hair=='present' else None,material='hair' if hair=='present' else None))])
    def f(id,field,value):return dict(id=id,kind='fact',subject=entity,field=field,value=value,spans=[dict(chapter=2,item=id,sha256=H)])
    sf=[f('state','state',state),f('hair','hair',dict(state=state,status=hair))]
    asof=dict(facts=sf,assets=[dict(entity=entity,kind='asset-pack',state=state,sha256=H,spans=[])],conflicts=[])
    m=NS(d={'artifacts':{'prior':{'draft':False}}},problems=lambda *a:[],unwitnessed=lambda *a:[])
    return m,p,d,sf,asof,entity,state,f
class Tests(unittest.TestCase):
    def test_two_actual_current_approved_candidate_scopes(self):
        for k in (0,1):
            m,p,d,sf,a,e,s,f=fixture(k)
            ctx=dict(chapter=3,world_reference={'catalog_as_of':a});intent=dict(chapter=3,entity=e,state=s)
            with patch.object(DJ,'pin',return_value=(p,W.canon(d))),patch.object(DA,'approved_live',return_value=True):
                self.assertEqual(DJ._reusable(m,['prior'],e,sf,a,dict(expressions=['neutral'])),(p,None))
            h,sc=HA.current_catalog(ctx,intent,p,d,include_scope=True);self.assertTrue(W.ishex(h));self.assertEqual(sc,C.source_state(e,sf,a));self.assertTrue(W.ishex(sc['sha256']))
    def test_old_named_state_does_not_hide_structured_or_appearance_change(self):
        for k in (0,1):
            for field,value in [('costume',{'new':'armored sleeve'}),('state',{'injury':'missing hand'}),('appearance','scar on cheek'),('condition','broken arm'),('hair','longer')]:
                m,p,d,sf,a,e,s,f=fixture(k);sf.append(f('changed',field,value))
                with patch.object(DJ,'pin',return_value=(p,W.canon(d))),patch.object(DA,'approved_live',return_value=True):
                    x,why=DJ._reusable(m,['prior'],e,sf,a,dict(expressions=['neutral']));self.assertIsNone(x,(k,field));self.assertTrue(why)
                with self.assertRaises(ValueError,msg=(k,field)):HA.current_catalog(dict(chapter=3,world_reference={'catalog_as_of':a}),dict(chapter=3,entity=e,state=s),p,d)
    def test_active_hair_state_and_conflict(self):
        for k in (0,1):
            m,p,d,sf,a,e,s,f=fixture(k);want=sf[1]['value']['status'];d['states'][0]['hair']['status']='absent' if want=='present' else 'present'
            with patch.object(DJ,'pin',return_value=(p,W.canon(d))),patch.object(DA,'approved_live',return_value=True):
                self.assertEqual(DJ._reusable(m,['prior'],e,sf,a,dict(expressions=['neutral'])),(None,'CURRENT_SOURCE_HAIR_STATE_CHANGED'))
            with self.assertRaisesRegex(ValueError,'HAIR_STATE_CHANGED'):HA.current_catalog(dict(chapter=3,world_reference={'catalog_as_of':a}),dict(chapter=3,entity=e,state=s),p,d)
            a['conflicts']=[dict(subject=e,field='hair',facts=[])];self.assertRaises(C.Hold,C.source_state,e,sf,a)
    def test_scope_hash_and_missing_or_foreign_current_source(self):
        m,p,d,sf,a,e,s,f=fixture(0);v=C.source_state(e,sf,a);sf[1]['spans'][0]['sha256']='c'*64
        self.assertNotEqual(v['sha256'],C.source_state(e,sf,a)['sha256'])
        sf[1]['spans']=[];self.assertRaises(C.Hold,C.source_state,e,sf,a)
        sf[1]['subject']='other';self.assertRaises(C.Hold,C.source_state,e,sf,a)
    def test_current_approval_never_replaced_by_compatibility(self):
        m,p,d,sf,a,e,s,f=fixture(0)
        with patch.object(DJ,'pin',return_value=(p,W.canon(d))),patch.object(DA,'approved_live',return_value=False):
            self.assertEqual(DJ._reusable(m,['prior'],e,sf,a,dict(expressions=['neutral'])),(None,'NO_UNIQUE_CURRENT_APPROVED_PACK'))
if __name__=='__main__':unittest.main()
