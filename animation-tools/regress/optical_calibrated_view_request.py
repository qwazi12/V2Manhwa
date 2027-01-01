"""Two actual source-derived numerical layouts, disposable owner/reviewer signatures and simulated upstream art metadata only."""
import copy,os,sys,tempfile,unittest,uuid
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import native_light_authoring as NL,optical_calibrated_camera_request as CR,optical_calibrated_view_request as R,optical_calibrated_acquisition as CA,native_environment_package as NEP
from regress.f6_motion import fixture,numeric_skeleton,S
from world import native_layout_authoring as NLA,environment_art_jobs as EJ,background_gate as BG,source_proof as SP,background_plan as B
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from manifest import Manifest
from gateset import Ctx
from character.common import signed
import keys

class Tests(unittest.TestCase):
    def test_two_native_view_source_cycles(self):
        for k in (0,1):
            with tempfile.TemporaryDirectory() as t:
                base=Path(t).resolve();home=base/'project';home.mkdir();trust,people=keys.make(base/'keys',{'owner':'owner','reviewer':'reviewer'})
                m=Manifest(home/'manifest.json',project='native-view-fixture-'+str(k),trust=trust);project=dict(name=m.project,stages=[])
                P,_,St=fixture(k);paths={n:numeric_skeleton(base,n) for n in ('small','tall')}
                # Original synthetic numerical material assumptions only.
                for f in St['surfaces']:f['material']='fixture-stone' if not k else 'fixture-wood'
                z=4. if not k else -4.; y=1.6 if not k else 2.1
                St['objects'].append(dict(id='fixture-raised',static=True,p=[0,0,0],q=[1,0,0,0]));St['surfaces'].append(dict(id='fixture-raised-face',object='fixture-raised',material='fixture-stone' if not k else 'fixture-wood',friction=dict(value=.8,source='explicit synthetic geometry fixture'),local=[[-2,y,z-.5],[-2,y,z+.5],[2,y,z+.5],[2,y,z-.5]]))
                for r in St['things']:r['material']='fixture-wood'
                M,C,why=S.solve_bundle(St,paths,width=160,height=120);self.assertIsNotNone(M,why)
                Pic=dict(format='picture-plan-2',size=[160,120],fps=[24,48,60],shots=[dict(id=q['id'],i=q['i']) for q in C['shots']])
                def put(i,kind,d,parents=(),draft=False):
                    path=str(Path('.store')/(i+'-stage')/'fixture-generation'/NL.declaration(i)['path']) if kind==NL.REQUEST else i+'.json';f=home/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(d if type(d) is bytes else W.canon(d)+b'\n');m.register(i,kind,path,parents=parents,draft=draft);return Ctx(ROOT,project,f,m=m,id=i)
                put('source','data',dict(format='fixture-source-root',text=P['source']))
                put('story','story-source',P['source'],['source']);put('plan','plan-2',P,['story']);put('source-record','original-story-source-record',dict(format='original-story-source-record-1',fixture=True),['story','plan'])
                put('stage','stage',St,['plan']);put('motion','motion',M,['stage']);put('camera','camera',C,['motion','stage']);put('picture','picture-plan',Pic,['motion','camera'])
                put('world-proof','world-source-evidence',dict(format='fixture-world-source-evidence',fixture=True),['source','plan','stage'])
                put('directives','world-directives',dict(format='world-directives-1',fixture=True),['plan','stage','world-proof'])
                source=['story','plan','stage','motion','camera','picture','directives','source-record']
                put('delivery',CA.DELIVERY,dict(fixture_original_delivery='metadata-only-'+str(k)));m.source('DISPOSABLE synthetic numerical source and original delivery grant',True,people['owner'])
                delivery_evidence=[dict(rule='fixture-delivery',verdict='PASS',observed='disposable metadata only, no actual pixels or delivery approval asserted')];m.record('delivery',R.DELIVERY_OWNER,'PASS',delivery_evidence,R.DELIVERY_RULE,by=people['owner'])
                loc=P['places'][0]['id'];materials={s['material'] for s in M['surfaces']}
                L=dict(format=B.LAYOUT,scene='fixture-scene',parents={k:BG.pin(m.d['artifacts'][i]) for k,i in (('motion','motion'),('camera','camera'),('plan','picture'))},
                    locations=[dict(id=loc,palette={mat:[80,90,100] for mat in materials},sky=None,states=[dict(i=i,id='fixture-day',weather='fixture-calm',lighting='fixture-daylight') for i in range(M['samples_n'])])],
                    objects=[dict(id=o['id'],location=loc,role='prop' if o['id'] in M['things'] else 'set-static') for o in M['objects']],
                    surface_materials={s['id']:s['material'] for s in M['surfaces']},anchors=[],shots=[dict(id=q['id'],location=loc) for q in C['shots']])
                # Actual layout authoring signatures on the existing request.
                # Only upstream actor/source standing is simulated, never
                # actual physical/visual measurements or owner keys.
                with patch.object(PC,'approved'):
                    def layout():
                        live,c,rec=CW.selected_tree(m,ROOT,project,source,[]);req=NLA.request(live,c,rec,source,[])
                        _,_,_,clock,units,first,shots,*_=NLA.numeric_context(live,c,rec,source,[])
                        put('layout-request',NLA.REQUEST,req,source)
                        u=min(first,key=lambda z:first[z]);text=units[u]['text'];expected,values=NLA.expected(L,clock.terminal_i,shots)
                        packet=dict(format=NLA.PACKET,request=PC.pin(m.d['artifacts']['layout-request']),author='owner',layout=L,
                                    claims=[dict(**x,relation='engineering-assumption',evidence=dict(artifact=req['context']['story'],unit=u,span=[0,len(text)],quote=text,method='author-choice',units=SP.field_units(key,values[key]),reason='explicit disposable fixture numeric layout; no real artwork')) for key,x in sorted(expected.items())])
                        m.record('layout-request',NLA.OWNER,'PASS',NLA.owner_evidence(packet),NLA.OWNER_RULE,by=people['owner'])
                        m.record('layout-request',NLA.REVIEW,'PASS',NLA.reviewer_evidence(packet),NLA.REVIEW_RULE,by=people['reviewer'])
                        live,c,rec=CW.selected_tree(m,ROOT,project,['layout-request'],[]);d=NLA.result(live,c,rec,['layout-request'],[])
                        put('layout-result',NLA.RESULT,d,['layout-request'])
                        ids=['motion','camera','picture','layout-request','layout-result'];live,c,rec=CW.selected_tree(m,ROOT,project,ids,[]);raw=EJ.layout_adopt(live,c,rec,ids,[])
                        return put('layout','background-layout',raw,ids)
                    old=layout();oldpin=PC.pin(m.d['artifacts']['layout']);oldraw=old.file.read_bytes()
                    from finish import cel_on_record as CEL
                    from regress.optical_calibrated_acquisition import camera
                    import numpy as np
                    def pin(i):return PC.pin(m.d['artifacts'][i])
                    def qpin(i):
                        d=pin(i);d['fingerprint']=d.pop('fp');return d
                    shot=C['shots'][0]['id'];actor=next(iter(M['skeletons']));logical=actor+'.head'
                    def geometry():
                        put('env-obs',EJ.KIND,dict(fixture=True),['layout'])
                        from world import environment_art_returns as EAR
                        put('plate-observation',EAR.OBS,dict(fixture=True),['env-obs'])
                        put('plate','plate',dict(fixture=True),['layout','plate-observation'])
                        put('catalog','background-plate-catalog',dict(fixture=True),['layout','plate'])
                        put('xsheet','xsheet',dict(fixture=True),['motion','camera','picture'])
                        pack='pack';put(pack,'asset-pack',dict(fixture=True),['source'])
                        q=dict(inputs={'movement':qpin('motion'),'layerplan':qpin('picture'),'camera':qpin('camera'),'xsheet':qpin('xsheet'),'designs':[qpin(pack)]},size=[160,120],rates={'24':{'frames':[{'n':0,'shot':shot,'i':0}]}})
                        put('rq','renderrequest',q,['motion','camera','picture','xsheet',pack])
                        put('package',CA.ER.KIND,dict(format=NEP.FORMAT,inputs={'renderrequest':pin('rq'),'background-layout':pin('layout')}),['rq','layout','catalog'])
                        body=dict(actor=actor,side='C',part='head',layer=logical,shot=shot,i=0,design=pin(pack))
                        job=dict(body,id=PC.digest(body),uses=[dict(rate='24',frame=0,i=0,shot=shot)])
                        numeric=dict(format=CEL.JOBS,version=CEL.RULES,inputs={k:pin(i) for k,i in (('motion','motion'),('camera','camera'),('xsheet','xsheet'),('plan','picture'))},shots={},painter_model={},packs={actor:pin(pack)},jobs=[job],authority='DIAGNOSTIC_NUMERIC_GUIDE_ONLY',production_eligible=False,provider_authorized=False,limitations=['native motion/camera artistic and physical approval not asserted','source shot reference and unseen material must be independently reviewed','legacy whole-actor art_worker request is not a native part-cel adapter'])
                        put('jobs',PC.JOB_KIND,PC.recipe(numeric,[pin('picture'),pin(pack)],[]),['picture',pack])
                        f=home/'cel-metadata.json';f.write_bytes(W.canon({'fixture':True})+b'\n');m.register('cel',PC.CEL_KIND,f.name,parents=['jobs'],draws=dict(actor=actor,side='C',part='head',item=job['id']),shot=shot,frames=[0,1])
                        put('returns',PC.RETURN_KIND,dict(format=PC.RETURN_FORMAT,version=PC.RULES,job_set=pin('jobs'),returns=[dict(job=job['id'],cel=pin('cel'))],art_approved=False,production_release=False),['jobs','cel'])
                        put('raster','bloodshot-raster',dict(fixture=True),['rq','cel','returns'])
                        return q
                    from regress.optical_calibrated_acquisition import xy
                    ids=['rq','package','raster','cel','picture','camera','pack','layout'];F=dict(movement=M,camera=C,layerplan=Pic)
                    jobout=dict(id='camera-job',kind=CA.JOB,path='optical-calibration/camera-job.json',fps=24,shot=shot,frames=[0,0],logical=logical,view='oblique')
                    cr=CR.declaration('camera-request',24,shot,0,logical,'oblique');project['stages'] += [dict(id='camera-request-stage',run=['{py}',CR.WORKER,CR.KIND],inputs=ids,makes=[cr]),dict(id='camera-job-stage',run=['{py}',CA.WORKER,CA.JOB],inputs=ids+[cr['id']],makes=[jobout])]
                    vo=dict(id='observed-view',kind=CA.VIEW,path='optical-calibration/observed-view.png',fps=24,shot=shot,frames=[0,0],logical=logical,view='oblique')
                    vr=R.declaration('view-request',24,shot,0,logical,'oblique');vparents=['camera-job','delivery'];project['stages'] += [dict(id='view-request-stage',run=['{py}',R.WORKER,R.KIND],inputs=vparents,makes=[vr]),dict(id='observed-view-stage',run=['{py}',CA.WORKER,CA.VIEW],inputs=[*vparents,vr['id']],makes=[vo])]
                    def scoped_put(i,kind,d,parents,path):
                        f=home/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(W.canon(d)+b'\n');m.register(i,kind,path,parents=parents,shot=shot,frames=[0,0]);return f
                    def build_camera():
                        q=geometry()
                        with patch.object(CA.Q.D,'verified_request',return_value=(q,F)):
                            ll,cc,rr=CW.selected_tree(m,ROOT,project,ids,[]);req=CR.context(ll,cc,rr,ids,[],cr);scoped_put(cr['id'],CR.KIND,req,ids,cr['path'])
                            pts=req['available_world_controls'];mat=camera(np.array([0.,14.,-18.]),np.array([0.,0.,0.])).tolist();payload=dict(camera=mat,size=[160,160],controls=sorted(pts));proposed=CA.propose_camera(payload,pts)
                            packet=dict(format=CR.PACKET,request=pin(cr['id']),output=jobout,payload=payload);m.record(cr['id'],CR.OWNER,'PASS',CR.owner_evidence(packet),CR.OWNER_RULE,by=people['owner']);m.record(cr['id'],CR.REVIEW,'PASS',CR.reviewer_evidence(packet),CR.REVIEW_RULE,by=people['reviewer'])
                            # Actual numeric proposal and signed current camera
                            # request; approved JOB's media/source standing is
                            # simulated only. Never create a real pose image.
                            jd=dict(format=CA.JOB+'-1',base={k:pin(i) for k,i in zip(('request','package','raster','cel','plan','camera'),ids[:6])},clock=req['clock'],layer=logical,view='oblique',source_pose_sha256=req['pose_sha256'],actor=actor,side='C',part='head',design=pin('pack'),material='fixture',part_art='fixture',source_views_sha256='a'*64,receiver_scope_sha256='b'*64,layout=pin('layout'),proposed=proposed,authority='PROPOSED_VIEW_NOT_ACQUIRED')
                            scoped_put(jobout['id'],CA.JOB,jd,ids+[cr['id']],jobout['path'])
                        return q,jd
                    q,jd=build_camera();oldpins=[pin(i) for i in vparents];old=dict(format=CA.VIEW_INTENT+'-1',output=vo,inputs=oldpins,payload={},owner=None,reviewer=None)
                    for role in ('owner','reviewer'):old[role]=signed(CA.signatures(m,old,role),people[role],'2027-01-01T00:00:00Z',uuid.uuid4().hex)
                    CA.OP.signatures(m,old,CA.signatures);put('late-detached-view',CA.VIEW_INTENT,old);self.assertFalse(m.source_ok())
                    m.source('DISPOSABLE regrant after late view-intent root',True,people['owner']);newlayout=layout();self.assertEqual(newlayout.file.read_bytes(),oldraw);self.assertNotEqual(pin('layout'),oldpin);q,jd=build_camera()
                    self.assertNotEqual(pin('camera-job'),oldpins[0]);self.assertEqual(pin('delivery'),oldpins[1])
                    with self.assertRaises(PC.Invalid):CA.intent_shape(old,CA.VIEW_INTENT,vo,[pin(i) for i in vparents])
                    orig_bytes=CA.P.safe_bytes
                    def metadata_only(path,cap):
                        self.assertNotEqual(cap,CA.P.MAX_PNG,'no actual posed image/source read')
                        self.assertNotEqual(Path(path).name,'delivery.json','no original delivery content read')
                        return orig_bytes(path,cap)
                    with patch.object(CA.Q.D,'verified_request',return_value=(q,F)),patch.object(CA.P,'safe_bytes',side_effect=metadata_only),patch.object(CA.M,'expected_environment',side_effect=AssertionError('no pixel projection')),patch.object(CA.OR,'observer_process',side_effect=AssertionError('no observer invocation')):
                        grant0=copy.deepcopy(m.d['source']);ll,cc,rr=CW.selected_tree(m,ROOT,project,vparents,[]);req=R.context(ll,cc,rr,vparents,[],vr);self.assertFalse(req['independent_observer_verified'])
                        output=home/'.staging'/('fixture-'+str(os.getpid()))/'view-request-1';output.mkdir(parents=True)
                        from studio import run as RUN,department_graph as DG,lineage as LIN,studio_app as APP,policy as PL
                        import gateset as GS
                        actual=project['stages'][-2];worker,dept,declared=DG.declaration(R.KIND,actual['id'],dict(output_id=vr['id'],fps=24,shot=shot,i=0,logical=logical,view='oblique'))
                        self.assertEqual((worker,declared),(R.WORKER,[vr]));self.assertEqual(RUN.coordinator_mode(actual),R.KIND);self.assertFalse(RUN.media_stage(actual));self.assertTrue(APP.verify_data_graph({'stages':[actual]}))
                        with self.assertRaises(ValueError):RUN.coordinator_mode(dict(actual,diagnostic=True))
                        result=RUN.coordinator_call(R.KIND,m,project,vparents,[],output,declared=vr);self.assertFalse(result['production_release'])
                        files={vr['path']:dict(sha256=result['output']['sha256'])};self.assertTrue(LIN.optical_view_request_matches(actual,result,files,[pin(i) for i in vparents],[]))
                        badreceipt=copy.deepcopy(result);badreceipt['selected'][1]['id']='foreign';self.assertFalse(LIN.optical_view_request_matches(actual,badreceipt,files,[pin(i) for i in vparents],[]))
                        f=home/vr['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((output/vr['path']).read_bytes());m.register(vr['id'],R.KIND,vr['path'],parents=vparents,shot=shot,frames=[0,0]);ctx=Ctx(ROOT,project,f,m=m,id=vr['id']);self.assertEqual(R.gate(ctx)[0]['verdict'],'PASS');self.assertEqual(GS.run_gates(m,vr['id'],PL.POLICY,ctx)['calibrated-view-request'],'PASS');self.assertEqual(m.d['source'],grant0)
                        def response():
                            ll,cc,rr=CW.selected_tree(m,ROOT,project,vparents+[vr['id']],[]);return R.response(ll,cc,rr,vparents+[vr['id']],vo)
                        with self.assertRaises(PC.Hold):response()
                        Mx=np.asarray(jd['proposed']['matrix']);world=jd['proposed']['controls'];physical={'a':[-.2,1.,0.],'b':[.2,1.,0.],'c':[0.,1.3,0.],'m':[0.,1.1,0.]}
                        parts=[dict(id='w'+i,kind='point',xy=xy(v,Mx)) for i,v in world.items()]+[dict(id='p'+i,kind='point',xy=xy(v,Mx)) for i,v in physical.items()]+[dict(id='face',kind='planar-facet',corners=['pa','pb','pc'],interior='pm',visibility='fully-visible')]
                        payload=dict(raw_observation=dict(source='observer',parts=parts),capability='not-enrolled',control_map={k:'w'+k for k in world},physical_map={k:'p'+k for k in physical},facet_map={'f':'face'},other_facets={},visual_review={k:'OBSERVED_MATCH' for k in ('same_held_pose','exact_actor_part_identity','same_design_material','actual_calibrated_view','distinct_independent_source')},source_origin='INDEPENDENT_OBSERVED_POSED_REFERENCE_NOT_RENDERER_OR_PROXY')
                        CA.view_report(jd,payload);packet=dict(format=R.PACKET,request=pin(vr['id']),output=vo,payload=payload)
                        def review(packet):
                            m.record(vr['id'],R.OWNER,'PASS',R.owner_evidence(packet),R.OWNER_RULE,by=people['owner']);m.record(vr['id'],R.REVIEW,'PASS',R.reviewer_evidence(packet),R.REVIEW_RULE,by=people['reviewer'])
                        review(packet);self.assertEqual(response(),payload)
                        ll,cc,rr=CW.selected_tree(m,ROOT,project,vparents+[vr['id']],[])
                        with self.assertRaisesRegex(PC.Hold,'not enrolled'):CA.view_source(ll,cc,rr,vparents+[vr['id']],vo)
                        ll,cc,rr=CW.selected_tree(m,ROOT,project,vparents+['late-detached-view'],[])
                        with self.assertRaisesRegex(PC.Invalid,'derived view request'):CA.view_payload(ll,cc,rr,vparents+['late-detached-view'],vo)
                        bad=copy.deepcopy(packet);bad['payload']['raw_observation']['parts'][0]['xy'][0]+=4;review(bad)
                        with self.assertRaises(PC.Invalid):response()
                        review(packet);project['stages'][-1]['makes'][0]['view']='foreign';self.assertEqual(R.gate(ctx)[0]['verdict'],'FAIL');project['stages'][-1]['makes'][0]['view']='oblique'
                        m.record('delivery',R.DELIVERY_OWNER,'PASS',[dict(rule='fixture-delivery',verdict='PASS',observed='changed permission event')],R.DELIVERY_RULE,by=people['owner'])
                        with self.assertRaises(PC.Invalid):response()
                        # A newly delivered raw root is not authorized by this
                        # request. Do not regrant permissions here.
                        put('new-late-delivery',CA.DELIVERY,dict(fixture_original_delivery='new late metadata root'))
                        self.assertFalse(m.source_ok());self.assertEqual(R.gate(ctx)[0]['verdict'],'NEEDS REVIEW')
                        m.source('DISPOSABLE revoked source',False,people['owner']);self.assertEqual(R.gate(ctx)[0]['verdict'],'NEEDS REVIEW')
                        with self.assertRaises(PC.Hold):response()
                    print('NATIVE CALIBRATED VIEW REQUEST',k,M['samples_n'],'numeric signed view response; actual independent delivery observation unproved',flush=True)
if __name__=='__main__':unittest.main(verbosity=2)
