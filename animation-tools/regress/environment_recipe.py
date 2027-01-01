"""Exact metadata and original tiny arrays; no image files/codecs/render."""
import unittest,sys,copy,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import environment_recipe as R,environment_raster as E
from finish import background_observation as V,production_cels as PC
from manifest import Manifest
from gateset import Ctx
from regress.environment_raster import sample,run
from unittest.mock import patch

def row_for():
    L,s,t,p,o,b,d=sample();g,pin=E.scope(L,s)
    runs=[]
    for x in d['mask'].ravel():
        k='crate' if x else None
        if runs and runs[-1][1]==k:runs[-1][0]+=1
        else:runs.append([1,k])
    row=dict(asset=None,rate='24',shot='a',i=0,location='loc',state=s['state'],surface_ids=['crate'],runs=runs,
        rgba_sha256=V.digest(d['rgba']),scope=pin,material_refs={'crate':'red'},source_refs=[],review={'source_design':'OBSERVED_MATCH','lighting_state':'OBSERVED_MATCH','actor_free':'OBSERVED_MATCH','visible_surface_ownership':'OBSERVED_MATCH'},reviewer=None,owner=None)
    return L,s,d,row

def a(i,kind,parents=()):
    return dict(id=i,kind=kind,version=1,fp='1'*64,sha256='2'*64,draft=False,parents=[{'id':p} for p in parents],shot=None,frames=None)

def packet():
    rec={i:(None,a(i,k)) for i,k in [('q','renderrequest'),('l','background-layout'),('c','background-plate-catalog'),('p',R.PROP_KIND),('s','panel')]}
    rec['p'][1].update(shot='a',frames=[0,0],parents=[{'id':'l'},{'id':'s'}])
    rec['pkg']=(None,a('pkg',R.KIND,rec))
    r=R.roles(rec,rec['pkg'][1]);L,s,d,row=row_for()
    row['asset']=R.pin(rec['p'][1]);row['source_refs']=[R.pin(rec['s'][1])]
    doc=dict(format=R.FORMAT,authority='INDEPENDENT_SOURCE_OBSERVATIONS_ONLY',inputs={k:R.pin(rec[r[k][0]][1]) for k in ('renderrequest','background-layout','background-plate-catalog')},observations=[row])
    return rec,r,L,s,d,row,doc

class Test(unittest.TestCase):
    def test_control(self):
        rec,r,L,s,d,row,doc=packet()
        self.assertEqual(R.typed_rows(doc,r,rec,{}, {'s'}),[row])
        _,faces=R.decode_observation(L,s,row,d['rgba'],R.PROP_KIND)
        self.assertEqual(faces[0]['receipt'],d['receipt'])
        result=run(sample(),faces)
        self.assertFalse(result['unknown_foreground'].any())
    def test_foreign_source(self):
        rec,r,L,s,d,row,doc=packet()
        with self.assertRaisesRegex(PC.Invalid,'foreign/future'):R.typed_rows(doc,r,rec,{},set())
    def test_wrong_native_tick(self):
        rec,r,L,s,d,row,doc=packet();row['i']=1
        with self.assertRaisesRegex(PC.Invalid,'native scope'):R.typed_rows(doc,r,rec,{}, {'s'})
    def test_stale(self):
        rec,r,L,s,d,row,doc=packet();doc['inputs']['renderrequest']['version']=9
        with self.assertRaisesRegex(PC.Invalid,'version mismatch'):R.typed_rows(doc,r,rec,{}, {'s'})
    def test_unknown_review(self):
        rec,r,L,s,d,row,doc=packet();row['review']['source_design']='UNKNOWN'
        with self.assertRaises(PC.Hold):R.typed_rows(doc,r,rec,{}, {'s'})
    def test_alpha_contamination(self):
        L,s,d,row=row_for();d['rgba'][0,0]=[3,4,5,255];row['rgba_sha256']=V.digest(d['rgba'])
        with self.assertRaisesRegex(PC.Invalid,'alpha/ownership'):R.decode_observation(L,s,row,d['rgba'],R.PROP_KIND)
    def test_source_scope(self):
        L,s,d,row=row_for();row['scope']['camera_sha256']='4'*64
        with self.assertRaisesRegex(PC.Invalid,'source geometry'):R.decode_observation(L,s,row,d['rgba'],R.PROP_KIND)
    def test_draft_source(self):
        rec,r,L,s,d,row,doc=packet();rec['p'][1]['draft']=True
        with self.assertRaisesRegex(PC.Invalid,'draft'):R.roles(rec,rec['pkg'][1])
    def test_guard_not_selected(self):
        rec,r,L,s,d,row,doc=packet();rec['pkg'][1]['parents']=[x for x in rec['pkg'][1]['parents'] if x['id']!='l'];rec['pkg'][1]['guard_parents']=[{'id':'l'}]
        with self.assertRaisesRegex(PC.Invalid,'exact selected'):R.roles(rec,rec['pkg'][1])
    def test_manifest_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m=Manifest(root/'manifest.json',project='original');p=root/'pkg.json';p.write_text('{}');m.register('pkg',R.KIND,'pkg.json')
            c=Ctx(ROOT,{'name':'original'},p,m=m,id='pkg')
            with patch.object(R.RPV,'decode_image',side_effect=AssertionError('must not decode')):
                result=R.gate(c)
            self.assertEqual(result[0]['verdict'],'FAIL')
            self.assertIn('exact selected',result[0]['observed'])
    def test_signature_wrong_scope(self):
        rec,r,L,s,d,row,doc=packet()
        from types import SimpleNamespace
        a=rec['p'][1];sig=R.facts('original',row,a,'reviewer');sig['sig']='bogus'
        row['reviewer']=sig;row['scope']['pose_sha256']='bad'
        with self.assertRaisesRegex(PC.Invalid,'wrong exact'):
            R.verify_signature(SimpleNamespace(project='original'),row,a,'reviewer')
    def test_two_native_sky_material_scopes(self):
        # Real two unrelated source numerical layouts, no images, codec or
        # actual reviewer. Native on-record source standing is mocked only at
        # the existing independently signed art boundary; no fixture approval
        # is used to infer actual physical sky material or visual art.
        from regress.f6_motion import fixture,numeric_skeleton,S
        from render import native_environment_package as NEP
        from world import background_plan as B,environment_art_returns as A
        from types import SimpleNamespace
        c=SimpleNamespace(project={})
        for k in (0,1):
            with tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);P,_,St=fixture(k)
                paths={n:numeric_skeleton(root,n) for n in ('small','tall')}
                for f in St['surfaces']:f['material']='fixture-stone' if not k else 'fixture-wood'
                for r in St['things']:r['material']='fixture-wood'
                M,C,why=S.solve_bundle(St,paths,width=40,height=30);self.assertIsNotNone(M,why)
                Pic=dict(format='picture-plan-2',size=[40,30],fps=[24,48,60],shots=[dict(id=q['id'],i=q['i']) for q in C['shots']])
                loc=P['places'][0]['id'];materials={s['material'] for s in M['surfaces']}
                sky=dict(id='fixture-sky',material='fixture-air-a',source='fixture author sky reference A')
                pal={mat:[80,90,100] for mat in materials}|{'fixture-air-a':[160,170,180],'fixture-air-b':[160,170,180]}
                layout=dict(format=B.LAYOUT,scene='fixture-scene',parents={},locations=[dict(id=loc,palette=pal,sky=sky,states=[dict(i=i,id='fixture-day',weather='fixture-calm',lighting='fixture-daylight') for i in range(M['samples_n'])])],objects=[dict(id=o['id'],location=loc,role='prop' if o['id'] in M['things'] else 'set-static') for o in M['objects']],surface_materials={s['id']:s['material'] for s in M['surfaces']},anchors=[],shots=[dict(id=q['id'],location=loc) for q in C['shots']])
                def context(l):
                    L=B.Layout(M,l,Pic,C,B.MotionClock.from_motion(M),B.export_rate(24),40,30);s=C['shots'][0]['id'];f=R.frame_record(L,s,0);g,scope=E.scope(L,f);return L,f,g,scope
                L,f,g,scope=context(layout)
                self.assertEqual(scope['sky_sha256'],B.digest(sky))
                self.assertNotIn(sky['id'],g['geometry'])
                self.assertEqual(E.observation_materials(L,f,[sky['id']]),{sky['id']:sky['material']})
                self.assertTrue((g['labels']==g['ids'].index(sky['id'])).any())
                self.assertTrue(np.isinf(g['depth'][g['labels']==g['ids'].index(sky['id'])]).all())
                # Actual native package row derives from signed plate once
                # standing is independently verified by existing upstream.
                rec={'plate':(None,a('plate','plate',['obs'])),'obs':(None,a('obs',A.OBS))}
                u=dict(rate='24',shot=f['shot'],i=0,frame=0)
                D=dict(uses=[u],surface_ids=[sky['id']],guide=dict(sky=copy.deepcopy(sky),source_refs=[]),observation=dict(surface_runs=[],rgba_sha256='a'*64,review=dict(source_design='OBSERVED_MATCH',palette_and_light='OBSERVED_MATCH',actor_prop_free='OBSERVED_MATCH',visible_surface_ownership='OBSERVED_MATCH')),review={})
                approval=dict(approval={'fixture':True})
                with patch.object(A,'data',return_value=D),patch.object(A,'native_plate_row',return_value=approval),patch.object(NEP.HA,'require_read_scope',return_value={'use':u}):
                    row=NEP.row(c,None,rec,'plate',{'plate':approval},L,'24')
                    self.assertEqual(row['material_refs'],{sky['id']:sky['material']})
                    self.assertEqual(row['scope'],scope);R.observation_scope(L,f,row)
                    for field,value in [('material','fixture-air-b'),('source','fixture different sky reference B')]:
                        changed=copy.deepcopy(layout);changed['locations'][0]['sky'][field]=value
                        LL,ff,gg,ss=context(changed)
                        # Prior implementation omitted this exact descriptor
                        # despite same logical sky ID, palette, camera, geometry.
                        self.assertEqual({n:v for n,v in scope.items() if n!='sky_sha256'},{n:v for n,v in ss.items() if n!='sky_sha256'})
                        self.assertNotEqual(scope['sky_sha256'],ss['sky_sha256'])
                        with self.assertRaisesRegex(PC.Invalid,'source geometry/camera/state/sky changed'):R.observation_scope(LL,ff,row)
                        with self.assertRaisesRegex(PC.Invalid,'reviewed sky guide'):NEP.row(c,None,rec,'plate',{'plate':approval},LL,'24')
                bad=copy.deepcopy(row);bad['material_refs'][sky['id']]=None
                with self.assertRaisesRegex(PC.Invalid,'changed source material'):R.observation_scope(L,f,bad)
                for field,value in [('palette',dict(pal,**{'fixture-air-a':[1,2,3]})),('states',[dict(v,lighting='foreign-light') for v in layout['locations'][0]['states']])]:
                    changed=copy.deepcopy(layout);changed['locations'][0][field]=value
                    LL,ff,gg,ss=context(changed)
                    with self.assertRaisesRegex(PC.Invalid,'source geometry/camera/state/sky changed'):R.observation_scope(LL,ff,row)
    def test_signature_required(self):
        rec,r,L,s,d,row,doc=packet()
        with self.assertRaises(PC.Hold):R.verify_signature(None,row,rec['p'][1],'reviewer')
if __name__=='__main__':unittest.main()
