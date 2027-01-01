"""Two actual source-derived numerical layouts, disposable owner/reviewer signatures and simulated upstream art metadata only."""
import copy,os,sys,tempfile,unittest,uuid
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import native_light_authoring as NL,optical_calibrated_camera_request as R,optical_calibrated_acquisition as CA,native_environment_package as NEP
from regress.f6_motion import fixture,numeric_skeleton,S
from world import native_layout_authoring as NLA,environment_art_jobs as EJ,background_gate as BG,source_proof as SP,background_plan as B
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from manifest import Manifest
from gateset import Ctx
from character.common import signed
import keys

class Tests(unittest.TestCase):
    def test_two_native_camera_source_cycles(self):
        for k in (0,1):
            with tempfile.TemporaryDirectory() as t:
                base=Path(t).resolve();home=base/'project';home.mkdir();trust,people=keys.make(base/'keys',{'owner':'owner','reviewer':'reviewer'})
                m=Manifest(home/'manifest.json',project='native-light-fixture-'+str(k),trust=trust);project=dict(name=m.project,stages=[])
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
                m.source('DISPOSABLE synthetic numerical source grant',True,people['owner'])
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
                    q=geometry();ids=['rq','package','raster','cel','picture','camera','pack','layout'];oldpins=[pin(i) for i in ids]
                    jobout=dict(id='camera-job',kind=CA.JOB,path='optical-calibration/camera-job.json',fps=24,shot=shot,frames=[0,0],logical=logical,view='oblique')
                    # A detached source-root intent can be signed, but cannot
                    # remain current after adding that new late raw root.
                    d=dict(format=CA.CAMERA_INTENT+'-1',output=jobout,inputs=oldpins,payload={},owner=None,reviewer=None)
                    for role in ('owner','reviewer'):d[role]=signed(CA.signatures(m,d,role),people[role],'2027-01-01T00:00:00Z',uuid.uuid4().hex)
                    CA.OP.signatures(m,d,CA.signatures);put('late-root',CA.CAMERA_INTENT,d);self.assertFalse(m.source_ok())
                    m.source('DISPOSABLE regrant after camera root',True,people['owner']);newlayout=layout();self.assertEqual(newlayout.file.read_bytes(),oldraw);self.assertNotEqual(pin('layout'),oldpin);q=geometry()
                    with self.assertRaises(PC.Invalid):CA.intent_shape(d,CA.CAMERA_INTENT,jobout,[pin(i) for i in ids])
                    ro=R.declaration('camera-request',24,shot,0,logical,'oblique');project['stages'] += [dict(id='camera-request-stage',run=['{py}',R.WORKER,R.KIND],inputs=ids,makes=[ro]),dict(id='camera-job-stage',run=['{py}',CA.WORKER,CA.JOB],inputs=ids+[ro['id']],makes=[jobout])]
                    F=dict(movement=M,camera=C,layerplan=Pic)
                    with patch.object(CA.Q.D,'verified_request',return_value=(q,F)),patch.object(CA.M,'expected_environment',side_effect=AssertionError('no pixel source projection')),patch.object(CA.OP.RW,'read_png',side_effect=AssertionError('no media decode')):
                        grant0=copy.deepcopy(m.d['source']);live,c,rec=CW.selected_tree(m,ROOT,project,ids,[]);req=R.context(live,c,rec,ids,[],ro);self.assertGreaterEqual(len(req['available_world_controls']),6);self.assertFalse(req['independent_camera_observed'])
                        output=home/'.staging'/('fixture-'+str(os.getpid()))/'request-1';output.mkdir(parents=True)
                        from studio import run as RUN,department_graph as DG,lineage as LIN,studio_app as APP,policy as PL
                        import gateset as GS
                        actual=project['stages'][-2]
                        worker,dept,declared=DG.declaration(R.KIND,actual['id'],dict(output_id=ro['id'],fps=24,shot=shot,i=0,logical=logical,view='oblique'))
                        self.assertEqual((worker,declared),(R.WORKER,[ro]));self.assertEqual(RUN.coordinator_mode(actual),R.KIND);self.assertFalse(RUN.media_stage(actual));self.assertTrue(APP.verify_data_graph({'stages':[actual]}))
                        with self.assertRaises(ValueError):RUN.coordinator_mode(dict(actual,diagnostic=True))
                        r=RUN.coordinator_call(R.KIND,m,project,ids,[],output,declared=ro);self.assertFalse(r['production_release'])
                        files={ro['path']:dict(sha256=r['output']['sha256'])}
                        self.assertTrue(LIN.optical_camera_request_matches(actual,r,files,[pin(i) for i in ids],[]));bad=copy.deepcopy(r);bad['selected'][6]['id']='foreign'
                        self.assertFalse(LIN.optical_camera_request_matches(actual,bad,files,[pin(i) for i in ids],[]))
                        f=home/ro['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((output/ro['path']).read_bytes());m.register(ro['id'],R.KIND,ro['path'],parents=ids,shot=shot,frames=[0,0]);ctx=Ctx(ROOT,project,f,m=m,id=ro['id']);self.assertEqual(R.gate(ctx)[0]['verdict'],'PASS');self.assertEqual(GS.run_gates(m,ro['id'],PL.POLICY,ctx)['calibrated-camera-request'],'PASS');self.assertEqual(m.d['source'],grant0)
                        def response():
                            ll,cc,rr=CW.selected_tree(m,ROOT,project,ids+[ro['id']],[]);return R.response(ll,cc,rr,ids+[ro['id']],jobout)
                        with self.assertRaises(PC.Hold):response()
                        # The same exact numeric geometry cannot become a
                        # stationary calibration target merely by appearing
                        # in another moving set layer.
                        altered=copy.deepcopy(L)
                        for x in altered['objects']:
                            if x['id']=='fixture-raised':x['role']='set-dynamic'
                        LL=B.Layout(M,altered,Pic,C,B.MotionClock.from_motion(M),B.export_rate(24),*Pic['size'])
                        self.assertFalse(any(x.startswith('fixture-raised-face:') for x in CA.world_controls(LL,shot,0)))
                        pts=req['available_world_controls'];mat=camera(np.array([0.,14.,-18.]),np.array([0.,0.,0.])).tolist();payload=dict(camera=mat,size=[160,160],controls=sorted(pts))
                        CA.propose_camera(payload,pts)
                        packet=dict(format=R.PACKET,request=pin(ro['id']),output=jobout,payload=payload)
                        def review(packet):
                            m.record(ro['id'],R.OWNER,'PASS',R.owner_evidence(packet),R.OWNER_RULE,by=people['owner']);m.record(ro['id'],R.REVIEW,'PASS',R.reviewer_evidence(packet),R.REVIEW_RULE,by=people['reviewer'])
                        review(packet);self.assertEqual(response(),payload)
                        # Current production camera job cannot bypass the
                        # separate actual source art/receiver replay.
                        ll,cc,rr=CW.selected_tree(m,ROOT,project,ids+[ro['id']],[])
                        with patch.object(CA,'base_scope',side_effect=PC.Hold('real approved media/source receiver still required')) as replay:
                            with self.assertRaisesRegex(PC.Hold,'actual|real approved'):CA.job_doc(ll,cc,rr,ids+[ro['id']],jobout)
                            replay.assert_called_once()
                        ll,cc,rr=CW.selected_tree(m,ROOT,project,ids+['late-root'],[])
                        with patch.object(CA,'base_scope',side_effect=AssertionError('legacy root must be refused before source media replay')):
                            with self.assertRaisesRegex(PC.Invalid,'derived request'):CA.job_doc(ll,cc,rr,ids+['late-root'],jobout)

                        bad=copy.deepcopy(packet);bad['payload']['controls'][-1]='not-observed';review(bad)
                        with self.assertRaises(PC.Invalid):response()
                        review(packet);project['stages'][-1]['makes'][0]['view']='foreign'
                        self.assertEqual(R.gate(ctx)[0]['verdict'],'FAIL')
                        project['stages'][-1]['makes'][0]['view']='oblique';self.assertEqual(response(),payload)
                        m.source('DISPOSABLE revoked source',False,people['owner']);self.assertEqual(R.gate(ctx)[0]['verdict'],'NEEDS REVIEW')
                        with self.assertRaises(PC.Hold):response()
                    print('NATIVE CALIBRATED REQUEST',k,M['samples_n'],'exact finite proposed view; actual camera calibration and observer not proven',flush=True)
if __name__=='__main__':unittest.main(verbosity=2)
