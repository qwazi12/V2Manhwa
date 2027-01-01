"""Registered inert source metadata and two unrelated numerical work cases.
No image decoder, media proof, key, provider or actual approval."""
import copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from studio.manifest import Manifest
from world import supplied_background_adoption as A,environment_art_jobs as J
from regress import f_environment_art_jobs as F

class Tests(unittest.TestCase):
    def fixture(self,root,k):
        f=F.Tests();f.setUp()
        if k:
            f.f.l['scene']='warehouse';f.f.l['locations'][0]['palette']['wood']=[80,50,30]
            f.f.m['objects'][1]['transforms'][0]['p']=[-.8,0,0]
            f.proof=f.complete_proof(compressed=True)
        else:f.f.l['scene']='courtyard';f.proof=f.complete_proof(compressed=True)
        m=Manifest(root/'manifest.json',project=f.f.l['scene'])
        def put(i,kind,d,parents=(),draft=False):
            raw=d if isinstance(d,bytes) else J.W.canon(d)
            p=root/(i+'.bin' if isinstance(d,bytes) else i+'.json');p.write_bytes(raw)
            m.register(i,kind,p.name,parents=parents,draft=draft)
            return A.PC.pin(m.d['artifacts'][i])
        src=put('supplied',A.SOURCE,b'inert fixture, not image '+str(k).encode())
        mo=put('motion','motion',f.f.m);ca=put('camera','camera',f.f.c,['motion']);pi=put('picture','picture-plan',f.f.p,['motion','camera'])
        la=put('layout','background-layout',f.f.l,['motion','camera','picture'])
        pins={'motion':mo,'camera':ca,'picture-plan':pi,'background-layout':la}
        w=J.recipe(f.f.m,f.f.c,f.f.p,f.f.l,f.proof,pins,stage=f.stage,tracks=f.tracks)
        put('work',J.KIND,w,['motion','camera','picture','layout'])
        bg=next(j for j in w['jobs'] if j['scope']['role']=='background' and all(z['status'] not in ('AMBIGUOUS','EDGE_UNMEASURABLE') for z in j['scope']['landmark_checks']));prop=next(j for j in w['jobs'] if j['scope']['role']=='prop')
        return m,put,bg,prop
    def test_two_current_registered_requests_and_stale_source(self):
        for k in (0,1):
            with self.subTest(scene=k),tempfile.TemporaryDirectory() as tmp:
                m,put,bg,prop=self.fixture(Path(tmp),k)
                read=Path.read_bytes
                def no_source(p):
                    if p.name=='supplied.bin':raise AssertionError('source image read forbidden')
                    return read(p)
                with patch.object(Path,'read_bytes',no_source):
                    d=A.request(m,'supplied','work',bg['id'])
                    self.assertEqual(d['guide'],bg['scope']);self.assertEqual(d['uses'],bg['uses'])
                    self.assertFalse(d['actual_pixels_verified']);self.assertFalse(d['provider_return']);self.assertFalse(d['production_release'])
                    with self.assertRaises(ValueError):A.request(m,'supplied','work',prop['id'])
                ref=put('request',A.REQUEST,d,['supplied','work'])
                from types import SimpleNamespace
                c=SimpleNamespace(m=m,id='request',file=m.file('request'))
                with patch.object(Path,'read_bytes',no_source):
                    self.assertEqual(A.request_gate(c)[0]['verdict'],'PASS')
                with self.assertRaisesRegex(ValueError,'independent reviewer'):
                    A.decisions(m,m.d['artifacts']['request'],d)
                original=m.file('supplied').read_bytes()
                put('supplied',A.SOURCE,b'changed inert source')
                put('supplied',A.SOURCE,original)
                self.assertNotEqual(A.request(m,'supplied','work',bg['id'])['source'],d['source'])
                with self.assertRaisesRegex(ValueError,'stale'):
                    A.metadata_closure(m.d['artifacts'],'request')
                with patch.object(Path,'read_bytes',no_source):
                    self.assertEqual(A.request_gate(c)[0]['verdict'],'FAIL')
                put('foreign','design-art-raw',b'inert provider-role bytes')
                with self.assertRaises(ValueError):A.request(m,'foreign','work',bg['id'])
    def test_exact_independent_packet_requirements(self):
        for k in (0,1):
            with tempfile.TemporaryDirectory() as tmp:
                m,put,bg,_=self.fixture(Path(tmp),k);d=A.request(m,'supplied','work',bg['id']);ref=put('request',A.REQUEST,d,['supplied','work'])
                g=d['guide'];w,h=g['canvas'];sid=g['surfaces'][0]['id'];H='f'*64
                p=dict(format=A.REVIEW+'-1',request=ref,source=d['source'],job=d['job'],use=d['uses'][0],surface_runs=[[w*h,sid]],rgba_sha256=H,surface_rgba={sid:{'pixels':w*h,'rgba_sha256':H}},source_refs=g['source_refs'],review=dict.fromkeys(('source_design','palette_and_light','actor_prop_free','visible_surface_ownership'),'OBSERVED_MATCH'),landmarks=[dict(id=z['id'],object=z['object'],surface=z['surface'],status='OBSERVED_MATCH' if z['status']=='VISIBLE' else 'NOT_VISIBLE',pixel=z['pixel'] if z['status']=='VISIBLE' else None,patch_sha256=H if z['status']=='VISIBLE' else None,claims_sha256=J.SP.digest(z['claims'])) for z in g['landmark_checks']])
                # Structural packet only, not measured or signed. Numeric
                # content was deliberately not observed and never accepted.
                self.assertEqual(A.packet_shape(p,d,ref),p)
                for field,val in [('source',dict(d['source'],version=999)),('use',dict(p['use'],i=999)),('surface_runs',[[w*h-1,sid]]),('surface_rgba',{}),('source_refs',[])]:
                    bad=copy.deepcopy(p);bad[field]=val
                    with self.subTest(field=field),self.assertRaises(ValueError):A.packet_shape(bad,d,ref)
                for label in ('UNKNOWN','MISMATCH'):
                    bad=copy.deepcopy(p);bad['review']['actor_prop_free']=label
                    with self.assertRaises(ValueError):A.packet_shape(bad,d,ref)
                self.assertNotEqual(A.owner_evidence(d,ref,p),A.owner_evidence(d,ref,dict(p,rgba_sha256='e'*64)))
    def test_future_read_requires_current_media_scope_before_io(self):
        with patch.object(A.PC,'exact',side_effect=AssertionError('must not read')):
            with self.assertRaisesRegex(ValueError,'authorized current stage'):A.verify_observation(None,None,'foreign',{})
if __name__=='__main__':unittest.main(verbosity=2)
