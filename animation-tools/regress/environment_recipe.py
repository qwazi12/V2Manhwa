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
    def test_signature_required(self):
        rec,r,L,s,d,row,doc=packet()
        with self.assertRaises(PC.Hold):R.verify_signature(None,row,rec['p'][1],'reviewer')
if __name__=='__main__':unittest.main()
