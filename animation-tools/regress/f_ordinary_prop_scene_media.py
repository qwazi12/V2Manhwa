"""Data-only scope controls; no protected media, codec, observer or enrollment."""
import unittest,sys,copy
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'gates'),str(R/'regress')]
import run
from render import ordinary_prop_scene_media as S,ordinary_prop_scene_bridge as B
from f_prop_layer_scope import pin

def fixture():
    cp=pin(B.PP.CANDIDATE,'candidate');op=pin(B.OPA.ALL,'complete');proof=pin(B.OPA.PROOF,'proof');p=pin('plate','plate');cat=pin('background-plate-catalog','cat')
    d=dict(candidate=cp,prop_complete=op,clock=dict(fps=[48,1],shot='s',frame=1,i=5),canvas=[8,8],owed=['hero.arm','prop.box'],expected=dict(parts=[dict(id='hero.arm',state='partial',occluded_by=['prop.box']),dict(id='prop.box',state='visible',occluded_by=[])]),associated={'hero.arm':dict(runs=[[0,2]]),'prop.box':dict(runs=[[10,4]])})
    scope=dict(rate='48',n=1,i=5,shot='s',logical={'bg':dict(kind='background',source=p,catalog=cat),'hero.arm':dict(kind='part',actor='hero',side='L',part='arm'),'prop.box':dict(kind='prop')},nonactors={'prop.box':dict(kind='whole-prop',actor='set',part='prop:box',side='C',independent=dict(proof=proof,answer=dict(prop_visible=[[10,4]],prop_amodal=[[10,4]]),measured=dict(amodal_pixels=4)))})
    plate=dict(guide_shot='s',guide_i=5,role='background-only',actor_placeholders=False,size=[8,8],surfaces=['wall'])
    ledger=dict(layers=[dict(id=k,measurement=dict(all_zero=False)) for k in scope['logical']])
    j=dict(context=dict(req=dict(frames=[dict(clock=dict(rate='48',n=1),props=[dict(scope=dict(faces=['box-front']))])])))
    return d,scope,proof,p,cat,plate,ledger,j

def evidence(d,scope):
    return [(pin(k,k+'-'+l),S.declaration(k,k+'-'+l,d,scope,l)) for k,l in [(S.VISIBLE,'hero.arm'),(S.VISIBLE,'prop.box'),(S.AMODAL,'hero.arm'),(S.AMODAL,'prop.box'),(S.PLATE,'empty-plate')]]
class T(unittest.TestCase):
    def test_distinct_mask_role_and_exact_clock(self):
        d,s,*_=fixture();rows=evidence(d,s);v,a,p=S.mask_roster(d,s,rows);self.assertEqual(set(v),{'hero.arm','prop.box'});self.assertEqual(set(a),set(v))
        self.assertEqual(len({x[1]['path'] for x in rows}),5)
    def test_foreign_duplicate_missing_mutation(self):
        d,s,*_=fixture()
        for how in ('missing','duplicate','tick','side','path','legacy','wrong-part','wrong-candidate'):
            rows=copy.deepcopy(evidence(d,s))
            if how=='missing':rows.pop()
            elif how=='duplicate':rows.append(rows[0])
            elif how=='tick':rows[0][1]['frames']=[6,7]
            elif how=='side':rows[0][1]['draws']['side']='R'
            elif how=='path':rows[0][1]['path']='native-mask.png'
            elif how=='legacy':rows[0][0]['kind']='native-render-visible-mask'
            elif how=='wrong-part':rows[0][1]['logical']='prop.box'
            else:d=copy.deepcopy(d);d['candidate']['id']='foreign'
            with self.assertRaises((ValueError,B.PC.Hold),msg=how):S.mask_roster(d,s,rows)
    def test_prop_masks_are_not_actor_masks(self):
        d,s,p,*_=fixture();self.assertEqual(S.prop_amodal(d,s,'prop.box',p),[[10,4]])
        with self.assertRaises(ValueError):S.prop_amodal(d,s,'hero.arm',p)
        with self.assertRaises(ValueError):S.prop_amodal(d,s,'prop.box',dict(p,id='foreign'))
        d['associated']['prop.box']['runs']=[[30,4]]
        with self.assertRaises(B.PC.Hold):S.prop_amodal(d,s,'prop.box',p)
    def test_hidden_prop_requires_actual_independent_evidence(self):
        d,s,p,*_=fixture();d['expected']['parts'][1]['state']='occluded';d['associated'].pop('prop.box')
        with self.assertRaises(B.PC.Hold):S.prop_amodal(d,s,'prop.box',p)
        s['nonactors']['prop.box']['independent']['answer']['prop_visible']=[]
        self.assertEqual(S.prop_amodal(d,s,'prop.box',p),[[10,4]])
    def test_empty_plate_requires_actual_independent_source(self):
        d,s,_,p,cat,plate,ledger,j=fixture()
        self.assertEqual(S.empty_plate_scope(d,j,s,p,cat,plate,ledger),s['logical']['bg'])
        for change in ('prop','actor','tick','static'):
            s0=copy.deepcopy(s);p0=copy.deepcopy(plate);l=copy.deepcopy(ledger)
            if change=='prop':p0['surfaces'].append('box-front')
            if change=='actor':p0['actor_placeholders']=True
            if change=='tick':p0['guide_i']+=1
            if change=='static':s0['logical']['wall']=dict(kind='set');l['layers'].append(dict(id='wall',measurement=dict(all_zero=False)))
            with self.assertRaises((ValueError,B.PC.Hold),msg=change):S.empty_plate_scope(d,j,s0,p,cat,p0,l)
    def test_no_media_scope_never_reads(self):
        with patch.object(S.CW,'selected_tree',side_effect=AssertionError('private source touched')),patch.object(S.N,'mask_png',side_effect=AssertionError('pixel encode touched')):
            for mode in S.MODES:
                with self.assertRaises(ValueError):S.stage(None,None,None,[],[],None,{},mode=mode,approved_media=False)
                with self.assertRaises(ValueError):S.stage(None,None,None,[],[],None,{},mode=mode,approved_media=True)
if __name__=='__main__':unittest.main()
