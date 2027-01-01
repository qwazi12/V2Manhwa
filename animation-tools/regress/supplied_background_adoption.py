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
    def test_registered_route_and_source_root(self):
        from studio import run as RUN,department_graph as DG,studio_app as APP,gateset as GS,policy as PL,lineage as LIN,registry as REG
        from types import SimpleNamespace
        import os
        for k in (0,1):
            with self.subTest(scene=k),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp).resolve();m,_,bg,_=self.fixture(root,k)
                # Inert bytes deliberately not an image, only a source-type
                # registration and no decoder or actual image access.
                path=root/'candidate.png';path.write_bytes(b'not-a-picture')
                src=A.SOURCE+':candidate';m.register(src,A.SOURCE,path.name)
                pin=A.PC.pin(m.d['artifacts'][src]);source=dict(id='source',department='background',kind=A.SOURCE,files=[str(path)],assets={str(path):{'sha256':pin['sha256'],'is':'original supplied background test root, inert bytes'}})
                work=dict(id='work',department='background',run=['{py}','motion/worker.py'],makes=[dict(id='work',kind=A.J.KIND,path='work.json')])
                base=dict(name=m.project,fps=[24,48,60],stages=[source,work])
                req=dict(id='adopt',mode=A.REQUEST,needs=['source','work'],inputs=[src,'work'],params={'output_id':'req','job':bg['id']})
                project=DG.extend(base,[req],root)['project'];st=project['stages'][-1];o=st['makes'][0]
                self.assertEqual(RUN.coordinator_mode(st),A.REQUEST);self.assertFalse(RUN.media_stage(st));self.assertEqual(RUN.coordinator_execution(A.REQUEST),'in-process-metadata')
                self.assertTrue(APP.verify_data_graph(dict(stages=[source,st])))
                self.assertNotIn(A.OBS,RUN.MEDIA_MODES);self.assertNotIn(A.OBS,PL.POLICY['gates']);self.assertEqual(PL.POLICY['gates']['background-projection-preflight']['actual-raster'],'not-built')
                with self.assertRaises(ValueError):DG.extend(base,[dict(req,inputs=['work',src])],root)
                with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,diagnostic=True))
                with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,run=['{py}',A.WORKER,A.OBS]))
                staging=root/'.staging'/('attempt-'+str(os.getpid()))/'stage-1';staging.mkdir(parents=True)
                read=Path.read_bytes
                def no_source(p):
                    if p==path:raise AssertionError('supplied file read forbidden')
                    return read(p)
                ctx=SimpleNamespace(m=m,id=src,file=path,project=project,root=Path.cwd())
                with patch.object(Path,'read_bytes',no_source):
                    self.assertEqual(GS.ROUTES[A.SOURCE]['supplied-background-source'][0](ctx)[0]['verdict'],'PASS')
                    proof=RUN.coordinator_call(A.REQUEST,m,project,[src,'work'],[],staging,declared=o)
                    bad=copy.deepcopy(project);bad['stages'][0]['assets'][str(path)]['sha256']='a'*64
                    badctx=SimpleNamespace(m=m,id=src,file=path,project=bad,root=Path.cwd())
                    self.assertEqual(A.source_gate(badctx)[0]['verdict'],'FAIL')
                    import contextlib,io,json
                    args=['supplied-background-adoption-request',str(m.path),'--source',src,'--work','work','--job',bg['id']]
                    with contextlib.redirect_stdout(io.StringIO()) as out:
                        self.assertEqual(APP.main(args+['--project',m.project]),0)
                    self.assertFalse(json.loads(out.getvalue())['actual_pixels_verified'])
                    with contextlib.redirect_stdout(io.StringIO()) as out:
                        self.assertEqual(APP.main(args+['--project','foreign']),1)
                f=staging/o['path'];raw=read(f);files={o['path']:{'sha256':A.W.sha(raw)}}
                self.assertTrue(LIN.supplied_background_request_matches(st,proof,files,proof['selected'],[]))
                self.assertFalse(LIN.supplied_background_request_matches(st,dict(proof,actual_pixels_verified=True),files,proof['selected'],[]))
                self.assertFalse(LIN.supplied_background_request_matches(st,proof,files,list(reversed([dict(x,version=99) for x in proof['selected']])),[]))
                m.register('req',A.REQUEST,str(f.relative_to(root)),parents=[src,'work'])
                c=SimpleNamespace(m=m,id='req',file=f,project=project,root=Path.cwd())
                with patch.object(Path,'read_bytes',no_source):
                    self.assertEqual(GS.ROUTES[A.REQUEST]['supplied-background-request'][0](c)[0]['verdict'],'PASS')
                self.assertIsNone(m.verdict('req',A.REVIEW,A.RULES));self.assertIsNone(m.verdict('req',A.OWNER,A.RULES))
                for r in A.REGISTRY:self.assertFalse(REG.checker_problem(r))
    def test_future_read_requires_current_media_scope_before_io(self):
        with patch.object(A.PC,'exact',side_effect=AssertionError('must not read')):
            with self.assertRaisesRegex(ValueError,'authorized current stage'):A.verify_observation(None,None,'foreign',{})
if __name__=='__main__':unittest.main(verbosity=2)
