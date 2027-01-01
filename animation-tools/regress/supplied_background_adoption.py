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
                self.assertIn(A.OBS,RUN.MEDIA_MODES);self.assertIn(A.OBS,PL.POLICY['gates']);self.assertEqual(PL.POLICY['gates']['background-projection-preflight']['actual-raster'],'not-built')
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
    def test_observation_adoption_routes_refuse_before_access(self):
        from studio import run as RUN,department_graph as DG,studio_app as APP,gateset as GS,policy as PL,lineage as LIN
        from types import SimpleNamespace
        for k in (0,1):
            with self.subTest(scene=k),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp).resolve();m,put,bg,_=self.fixture(root,k)
                path=root/'candidate.png';path.write_bytes(b'inert-not-png')
                src=A.SOURCE+':candidate';m.register(src,A.SOURCE,path.name)
                sp=A.PC.pin(m.d['artifacts'][src]);d=A.request(m,src,'work',bg['id'])
                put('req',A.REQUEST,d,[src,'work'])
                source=dict(id='source',department='background',kind=A.SOURCE,files=[str(path)],assets={str(path):{'sha256':sp['sha256'],'is':'original source-role inert fixture'}})
                work=dict(id='work',department='background',run=['{py}','motion/worker.py'],makes=[dict(id='work',kind=A.J.KIND,path='work.json')])
                request=dict(id='request',department='background',run=['{py}',A.WORKER,A.REQUEST],inputs=[src,'work'],needs=['source','work'],makes=[A.declaration(A.REQUEST,'req',bg['id'])])
                base=dict(name=m.project,fps=[24,48,60],stages=[source,work,request])
                obs=dict(id='obs',mode=A.OBS,needs=['request','source','work'],inputs=['req',src,'work'],params={'output_id':'observed'})
                adopt=dict(id='adopt',mode=A.ADOPT,needs=['obs','request','source','work'],inputs=['observed','req',src,'work'],params={'output_id':'adopted'})
                graph=DG.extend(base,[obs,adopt],root)['project']
                # Register deliberately incomplete inert documents solely to
                # exercise gates with absent media permission. No PASS/human
                # evidence or synthetic observation is created.
                put('observed',A.OBS,{'not':'observation'},['req',src,'work'])
                put('adopted',A.ADOPT,{'not':'adoption'},['observed','req',src,'work'])
                for mode,st in zip(A.MEDIA_MODES,graph['stages'][-2:]):
                    with self.subTest(mode=mode):
                        o=st['makes'][0];self.assertEqual(RUN.coordinator_mode(st),mode);self.assertTrue(RUN.media_stage(st));self.assertIn(mode,RUN.PRIVATE_GATE_READ_MODES)
                        with self.assertRaises(APP.Held):APP.verify_data_graph({'stages':[st]})
                        with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,diagnostic=True))
                        c=SimpleNamespace(m=m,id=o['id'],file=m.file(o['id']),project=graph,root=Path.cwd())
                        gate='supplied-background-observation' if mode==A.OBS else 'supplied-background-adoption'
                        with patch.object(Path,'read_bytes',side_effect=AssertionError('permission must precede any read')),patch.object(A.PC,'exact',side_effect=AssertionError('no source closure access')):
                            with self.assertRaisesRegex(ValueError,'code-only'):RUN.coordinator_call(mode,m,graph,st['inputs'],[],None,declared=o)
                            with self.assertRaises(ValueError):A.stage_media(m,Path.cwd(),graph,st['inputs'],[],None,o,mode=mode,approved_media=True)
                            with self.assertRaises(ValueError):RUN.coordinator_call(mode,m,graph,st['inputs'],[],None,declared=o,approved_media=True)
                            result=GS.ROUTES[mode][gate][0](c)
                            self.assertEqual(result[0]['verdict'],'NEEDS REVIEW')
                        self.assertFalse(LIN.supplied_background_media_matches(st,{}, {},[],[]))
                self.assertEqual(PL.POLICY['gates'][A.OBS][A.ADOPT_OWNER],A.ADOPT_RULES)
                self.assertEqual(PL.POLICY['gates']['background-projection-preflight']['actual-raster'],'not-built')
                self.assertIsNone(m.verdict('observed',A.ADOPT_OWNER,A.ADOPT_RULES))
                with self.assertRaises(ValueError):DG.extend(base,[dict(obs,inputs=[src,'req','work'])],root)
                # An unresolved packet can never be relabeled as observed.
                with self.assertRaises(ValueError):A.observed_shape({'actual_source_pixels_verified':False},A.PC.pin(m.d['artifacts']['req']),d,None,None,None)
    def test_supplied_plate_route_and_missing_coverage(self):
        from studio import run as RUN,department_graph as DG,studio_app as APP,gateset as GS,policy as PL,lineage as LIN
        from world import native_background_coverage as NBC,environment_art_returns as EAR
        from render import native_environment_package as NEP
        from types import SimpleNamespace
        for k in (0,1):
            with self.subTest(scene=k),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp).resolve();m,put,bg,_=self.fixture(root,k)
                path=root/'candidate.png';path.write_bytes(b'inert-source-not-png')
                src=A.SOURCE+':candidate';m.register(src,A.SOURCE,path.name)
                sp=A.PC.pin(m.d['artifacts'][src]);d=A.request(m,src,'work',bg['id'])
                put('req',A.REQUEST,d,[src,'work']);put('obs',A.OBS,{'not':'observation'},['req',src,'work'])
                put('ad',A.ADOPT,{'not':'adoption'},['obs','req',src,'work'])
                ids=['ad','obs','req',src,'work','layout','motion','camera','picture']
                p=put('plate','plate',{'not':'materialized artwork'},ids)
                put('catalog','background-plate-catalog',{'not':'catalog'},['plate','layout','motion','camera','picture'])
                put('package','environment-surface-package',{'not':'package'},['catalog'])
                self.assertTrue(NEP.source_scope(m,None,'package'))
                self.assertTrue(A.supplied_plate(m.d['artifacts']['plate'],m.d['artifacts']))
                u=bg['uses'][0];worker,dept,makes=DG.declaration(A.PLATE,'stage',{'output_id':'plate','job':bg['id'],'use':u})
                st=dict(id='stage',department=dept,run=['{py}',worker,A.PLATE],inputs=ids,makes=makes)
                self.assertEqual(RUN.coordinator_mode(st),A.PLATE);self.assertTrue(RUN.media_stage(st));self.assertIn(A.PLATE,RUN.PRIVATE_GATE_READ_MODES)
                with self.assertRaises(APP.Held):APP.verify_data_graph({'stages':[st]})
                with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,diagnostic=True))
                with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,inputs=ids[:-1]))
                c=SimpleNamespace(m=m,id='plate',file=m.file('plate'),project={'stages':[st]},root=Path.cwd())
                with patch.object(Path,'read_bytes',side_effect=AssertionError('permission before reads')),patch.object(A.PC,'exact',side_effect=AssertionError('must not open source closure')):
                    with self.assertRaises(ValueError):A.plate_stage(m,Path.cwd(),c.project,ids,[],None,makes[0],approved_media=True)
                    with self.assertRaises(ValueError):RUN.coordinator_call(A.PLATE,m,c.project,ids,[],None,declared=makes[0])
                    for gate in (EAR.plate_gate,EAR.gate):
                        self.assertEqual(gate(c)[0]['verdict'],'NEEDS REVIEW')
                self.assertFalse(LIN.supplied_background_plate_matches(st,{}, {},[],[]))
                work=A.W.exact_json(m.file('work').read_bytes(),'fixture work')
                # One correct numerical source-view row does not prove
                # coverage of a distinct native job or missing rate/tick.
                # Inert record pins are deliberately not signed art evidence.
                row=dict(shot=u['shot'],i=u['i'],scope=bg['scope'],uses=bg['uses'],use=u,plate=p,observation=A.PC.pin(m.d['artifacts']['obs']))
                with self.assertRaisesRegex(ValueError,'coverage incomplete'):NBC.roster(work,[row])
                with self.assertRaisesRegex(ValueError,'rate/tick'):NBC.roster(work,[dict(row,use=dict(u,rate='120'))])
                self.assertEqual(PL.POLICY['gates']['background-projection-preflight']['actual-raster'],'not-built')
    def test_future_read_requires_current_media_scope_before_io(self):
        with patch.object(A.PC,'exact',side_effect=AssertionError('must not read')):
            with self.assertRaisesRegex(ValueError,'authorized current stage'):A.verify_observation(None,None,'foreign',{})
if __name__=='__main__':unittest.main(verbosity=2)
