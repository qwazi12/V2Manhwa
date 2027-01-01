"""Data and finite-ray controls only, no actual image or renderer."""
import sys,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'gates')]
import run
from render import native_nonactor_observation as N,native_render_acquisition as A,native_render_assets as NA,ordinary_auxiliary as OA
import rendered as RD
class Tests(unittest.TestCase):
    def fixture(self):
        source={'kind':'prop','id':'table-top','source_object':'table','source_material':'wood','part':'prop:table'}
        r=dict(id='anon',part='prop:table',side='C',material='wood',runs=[[0,4]],landmarks={},samples=[dict(pixel=[0,0],rgb=[1,2,3])])
        a=dict(format=A.ANSWER,canvas=[4,4],regions=[r],unknown=[],relations=[])
        g=dict(part='prop:table',side='C',material='wood',runs=[[0,4]],visible=[[0,4]],amodal=[[0,4]],state='visible',occluded_by=[],unknown=None,colours=[[3,2,1]],source=source,joints={})
        return a,g
    def test_independent_prop_material(self):
        a,g=self.fixture();r=A.associate(a,{'table-top':g},A.CAPS)
        self.assertEqual(set(r['associated']),{'table-top'});self.assertEqual(r['unknown'],[])
    def test_ambiguous_and_material(self):
        a,g=self.fixture();r=A.associate(a,{'table-top':g,'second-table':dict(g)},A.CAPS);self.assertFalse(r['associated']);self.assertTrue(any('ambiguous' in x for x in r['unknown']))
        a,g=self.fixture();a['regions'][0]['material']='steel';r=A.associate(a,{'table-top':g},A.CAPS);self.assertIn('nonactor-material:table-top',r['unknown'])
        a,g=self.fixture();a['regions'][0]['part']='prop:chair';r=A.associate(a,{'table-top':g},A.CAPS);self.assertFalse(r['associated'])
        a,g=self.fixture();r=A.associate(a,{'table-top':g},A.CAPS,source_holds=['unrepresented-source-prop:cup']);self.assertIn('unrepresented-source-prop:cup',r['unknown'])
    def test_masks_unknown(self):
        _,g=self.fixture()
        self.assertEqual(N.compare_runs(g,[[0,4]],[[0,4]],[4,4])[0],'PASS')
        self.assertEqual(N.compare_runs(g,[[0,3]],[[0,4]],[4,4])[0],'NEEDS REVIEW')
        self.assertEqual(N.compare_runs(dict(g,unknown='depth'),[[0,4]],[[0,4]],[4,4])[0],'NEEDS REVIEW')
        with self.assertRaises(ValueError):N.compare_runs(g,[[0,4]],[[1,3]],[4,4])
    def test_exact_distinct_source_aliases(self):
        pin=lambda i,k:dict(id=i,kind=k,version=1,fp='a'*64,sha256='b'*64)
        compact=lambda p:dict(id=p['id'],version=p['version'],fingerprint=p['fp'],sha256=p['sha256'])
        q=pin('plan','plan-2');s=pin('stage','stage');r=pin('dust-recipe',OA.RECIPE);p=pin('dust-paint',OA.PAINT);sr=pin('set-recipe',OA.RECIPE);sp=pin('set-paint',OA.PAINT)
        rec={a['id']:(None,a) for a in [q,s,r,p,sr,sp]}
        scope=dict(rate='24',n=0,i=0,shot='S',logical={'effects':dict(kind='effects',raster=compact(pin('fx','bloodshot-raster')),auxiliary_recipe=compact(r),auxiliary_paint=compact(p)),'table-top':dict(kind='set',raster=compact(pin('set','bloodshot-raster')),auxiliary_recipe=compact(sr),auxiliary_paint=compact(sp))})
        common=dict(format=OA.RECIPE_RULE,input={'plan-2':q,'stage':s})
        docs={'plan':dict(props=[dict(id='table',name='table'),dict(id='cup',name='cup')]),'stage':dict(surfaces=[dict(id='table-top',object='table',material='wood')]),'dust-recipe':dict(common,layer=dict(id='effects',kind='effects'),uses=[dict(rate='24',n=0,i=0,shot='S',layer='effects',drawn_i=None)],style=dict(mode='finite-foreground-dust',particles=[dict(id='d1',material_source='dust-source'),dict(id='d2',material_source='dust-source')]),geometry=dict(primitives=[dict(id='d1'),dict(id='d2')])),'set-recipe':dict(common,layer=dict(id='table-top',kind='set'),uses=[dict(rate='24',n=0,i=0,shot='S',layer='table-top',drawn_i=None)],style=dict(mode='same-view-set'),geometry=dict(surface='table-top'))}
        with patch.object(N.RPV,'jd',side_effect=lambda rec,i:docs[i]):
            ans,holds=N.aliases(scope,rec)
            self.assertEqual(len(ans),3);self.assertEqual(ans['table-top']['part'],'prop:table');self.assertIn('unrepresented-source-prop:cup',holds)
            self.assertEqual({v['source_track'] for v in ans.values() if v['kind']=='dust'},{'d1','d2'})
            scope['nonactors']=ans;scope['candidate']=compact(pin('candidate','bloodshot-render-candidate'))
            vals=[NA.expected_draws(scope,NA.VISIBLE,i)['item'] for i in ans];self.assertEqual(len(set(vals)),3)
            docs['dust-recipe']['uses'][0]['i']=1
            with self.assertRaises(ValueError):N.aliases(scope,rec)
    def test_finite_ray_actor_depth(self):
        ray=np.array([[0.,0.,1.]]);cam={'eye':np.zeros(3)};body={'actor.hand':dict(primitive='capsule',centers_m=[[0,0,2],[0,0,2]],radius_m=.25)}
        hid,unknown,ids=N.occluded_by_body(np.array([True]),np.array([4.]),body,cam,ray)
        self.assertTrue(hid[0]);self.assertFalse(unknown[0]);self.assertEqual(ids,['actor.hand'])
        hid,unknown,ids=N.occluded_by_body(np.array([True]),np.array([2.]),body,cam,ray)
        self.assertFalse(hid[0]);self.assertTrue(unknown[0])
    def test_rnd_current_source_check(self):
        _,g=self.fixture();source=g['source'];z=dict(source=source,expected=g,visible_pixels=4,amodal_pixels=4,measured_colour=True,verdict='PASS')
        s=SimpleNamespace(native_layers={('24',0):{'nonactors':{'p':source}}},optical=False)
        errors=[];checks={}
        f=SimpleNamespace(r='24',n=0,ordinary={'p':z},seen=True,claim={'p':dict(state='visible',occluded_by=[])},vis={'p':np.ones(4,bool)},whole={'p':np.ones(4,bool)},tick=lambda rule,unit,ok=True:checks.update({(rule,unit):ok}),say=lambda *a:errors.append(a))
        RD.Judge.ordinary_nonactors(s,f);self.assertEqual(errors,[]);self.assertTrue(checks['RND-07','p'])
        f.vis['p']=np.ones(3,bool);RD.Judge.ordinary_nonactors(s,f);self.assertTrue(any(a[1]=='FAIL' for a in errors))
        errors.clear();f.ordinary={};RD.Judge.ordinary_nonactors(s,f);self.assertTrue(any(a[1]=='NEEDS REVIEW' for a in errors))
    def test_no_media_scope(self):
        with self.assertRaises(ValueError):N.geometry({}, {}, {}, {}, {})
        with self.assertRaises(ValueError):N.check_masks(None,[],{}, {}, {}, {},None)
if __name__=='__main__':unittest.main()
