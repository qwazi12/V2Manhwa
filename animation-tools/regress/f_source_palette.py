"""Current canonical source palette metadata tests; no media or live keys."""
import copy,sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from assets import design_jobs as J,design_adoption as D,pack as PACK
from f_design_adoption import data,H
from motion import worker as W

class Tests(unittest.TestCase):
    def fact(self,entity,state,material,rgb,light='neutral'):
        return dict(id='palette',kind='fact',subject=entity,field='palette',spans=[dict(chapter=2,item='p1',sha256=H,at=None)],value=dict(state=state,rgb_by_light={light:{material:rgb}}))
    def test_exact_material_source_region(self):
        o,p,j,f=data();D.recipe(o,p,j,f)
        # Valid panel and canvas but outside all independently observed roles.
        o['palette_samples'][0]['xy']=[400,100]
        with self.assertRaisesRegex(ValueError,'material-role region'):D.recipe(o,p,j,f)
        # Region edges are half-open; matching same source hash not sufficient.
        o,p,j,f=data();o['palette_samples'][0]['xy']=[300,299]
        with self.assertRaisesRegex(ValueError,'material-role region'):D.recipe(o,p,j,f)
        # Sample lies only in hand observation; cannot source a torso material.
        o,p,j,f=data();x=next(q for q in o['palette_samples'] if q['material']=='torso');x['xy']=[490,490]
        next(z for z in o['roles'] if z['role'].startswith('hand:'))['sources'][0]['region']=[480,480,20,20]
        with self.assertRaisesRegex(ValueError,'material-role region'):D.recipe(o,p,j,f)
    def test_current_source_palette_neutral_and_light(self):
        o,p,j,f=data();mat='torso';rgb=o['geometry']['palette']['neutral'][mat];r=self.fact(o['canonical_entity'],o['state'],mat,rgb);f['facts'].append(r)
        D.recipe(o,p,j,f)
        r['value']['rgb_by_light']['neutral'][mat]=[255,0,192]
        with self.assertRaisesRegex(ValueError,'explicit current canonical'):D.recipe(o,p,j,f)
        r['value']['rgb_by_light']={'night':{mat:rgb}}
        with self.assertRaisesRegex(ValueError,'explicit current canonical'):D.recipe(o,p,j,f)
        r['value']={'red':'coat'}
        with self.assertRaisesRegex(ValueError,'exact state/material/light'):D.recipe(o,p,j,f)
        r['value']=dict(state='other-costume',rgb_by_light={'neutral':{mat:rgb}})
        with self.assertRaisesRegex(ValueError,'exact state/material/light'):D.recipe(o,p,j,f)
    def test_native_reuse_current_wardrobe_palette_change(self):
        ent='actor';state='coat';p=dict(id='prior',kind='asset-pack',sha256=H)
        prior=dict(format=PACK.PACK,actor=ent,active_state=state,source_views={'expressions':{'neutral':{}}},materials={'torso':{'palette_key':'torso','rgb_by_light':{'neutral':[15,80,120],'night':[5,10,15]}}})
        cat=dict(assets=[dict(entity=ent,kind='asset-pack',state=state,sha256=H)],facts=[self.fact(ent,state,'torso',[15,80,120])]);statefacts=[dict(field='state',value=state)]
        m=NS(d={'artifacts':{'prior':{'draft':False}}},problems=lambda *a:[],unwitnessed=lambda *a:[])
        with patch.object(J,'pin',return_value=(p,W.canon(prior))),patch.object(D,'approved_live',return_value=True):
            self.assertEqual(J._reusable(m,['prior'],ent,statefacts,cat,dict(expressions=['neutral'])),(p,None))
            cat['facts'][0]['value']['rgb_by_light']['neutral']['torso']=[200,10,10]
            self.assertEqual(J._reusable(m,['prior'],ent,statefacts,cat,dict(expressions=['neutral'])),(None,'CURRENT_SOURCE_MATERIAL_PALETTE_CHANGED_OR_MISSING'))
            cat['facts']=[self.fact(ent,state,'torso',[5,10,15],'night')]
            self.assertEqual(J._reusable(m,['prior'],ent,statefacts,cat,dict(expressions=['neutral'])),(p,None))
            cat['facts'][0]['value']['rgb_by_light']={'sunset':{'torso':[5,10,15]}}
            self.assertEqual(J._reusable(m,['prior'],ent,statefacts,cat,dict(expressions=['neutral'])),(None,'CURRENT_SOURCE_MATERIAL_PALETTE_CHANGED_OR_MISSING'))
            cat['conflicts']=[dict(subject=ent,field='palette',facts=[])];self.assertEqual(J._reusable(m,['prior'],ent,statefacts,cat,dict(expressions=['neutral'])),(None,'CURRENT_SOURCE_PALETTE_SCOPE_UNRESOLVED'))
    def test_guard_only_source_refused_before_actual_read(self):
        o,*_=data();m=NS(_upstream=lambda _:set(),_all_upstream=lambda _:{'guard'});record={'guard':(Path('/not-read'),dict(kind='panel',sha256=H))}
        with patch.object(W,'regular',side_effect=AssertionError('should not read guard bytes')) as read:
            with self.assertRaisesRegex(ValueError,'uniquely registered'):D.actual_sources(m,record,'source',o)
            read.assert_not_called()
if __name__=='__main__':unittest.main()
