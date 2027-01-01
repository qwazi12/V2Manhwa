"""Two unrelated actual numeric source stories + tetra/box calibrated samples.

Disposable signed scope, metadata-only current upstream VIEW standing mocked:
no source PNG, actual calibrated observer, external provider or renderer.
The actual closed-surface numeric solver and exact reference signatures run.
"""
import sys,tempfile,unittest,copy,uuid,os
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
import run as _bootstrap_runner
from render import optical_calibrated_acquisition as CA,optical_calibrated_reference_request as RR,native_environment_package as NEP
from regress.f6_motion import fixture,numeric_skeleton,S
from regress.optical_calibrated_acquisition import surface
from finish import production_cels as PC,production_cel_worker as CW
from manifest import Manifest
from gateset import Ctx
from motion import worker as W
from character.common import signed
import keys,numpy as np
class Tests(unittest.TestCase):
    def test_two_native_reference_source_cycles(self):
        for k in (0,1):
            with tempfile.TemporaryDirectory() as t:
                base=Path(t).resolve();home=base/'project';home.mkdir();trust,people=keys.make(base/'keys',{'owner':'owner','reviewer':'reviewer','second':'reviewer'})
                m=Manifest(home/'manifest.json',project='reference-fixture-'+str(k),trust=trust);project=dict(name=m.project,stages=[])
                p,_,stage=fixture(k);rigs={n:numeric_skeleton(base,n) for n in ('small','tall')};M,Cam,why=S.solve_bundle(stage,rigs,width=160,height=120);self.assertIsNotNone(M,why)
                views,reports,topology,vertices=surface(bool(k));shot=Cam['shots'][0]['id'];actor=next(iter(M['skeletons']));logical=actor+'.head';clock=dict(shot=shot,frame=0,i=0,fps=24)
                def pin(i):return PC.pin(m.d['artifacts'][i])
                def put(i,kind,d,parents=(),scoped=False,path=None):
                    f=home/(path or i+'.json');f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(W.canon(d)+b'\n');m.register(i,kind,str(f.relative_to(home)),parents=parents,**(dict(shot=shot,frames=[0,0]) if scoped else {}));return f
                put('source','data',dict(format='fixture-original',text=p['source']));put('story','story-source',p['source'],['source']);put('plan','plan-2',p,['story']);put('stage','stage',stage,['plan']);put('motion','motion',M,['stage']);put('camera','camera',Cam,['stage','motion']);put('picture','picture-plan',dict(fixture=True,shots=Cam['shots']),['motion','camera'])
                # Independent original delivery metadata roots all consented
                # before the generated camera/view evidence. Not actual media.
                for vid in sorted(views):put('delivery-'+vid,CA.DELIVERY,dict(fixture_original_delivery=vid,world=k))
                m.source('DISPOSABLE original numeric source grant with independently supplied delivery metadata',True,people['owner'])
                ids=['rq','package','raster','cel','picture','camera'];viewids=['view-'+v for v in sorted(views)];requestids=ids+viewids
                out=dict(id='reference',kind=CA.REF,path='optical-calibration/reference.json',fps=24,shot=shot,frames=[0,0],logical=logical)
                ro=RR.declaration('reference-request',24,shot,0,logical);project['stages']=[dict(id='reference-request-stage',run=['{py}',RR.WORKER,RR.KIND],inputs=requestids,makes=[ro]),dict(id='reference-stage',run=['{py}',CA.WORKER,CA.REF],inputs=requestids+[ro['id']],makes=[out])]
                jobs={}
                def build():
                    put('layout','background-layout',dict(fixture=True),['motion','camera','picture'])
                    from world import environment_art_returns as EAR
                    put('env-obs',EAR.OBS,dict(fixture=True),['layout'])
                    put('plate','plate',dict(fixture=True),['layout','env-obs']);put('catalog','background-plate-catalog',dict(fixture=True),['layout','plate'])
                    put('rq','renderrequest',dict(fixture=True),['motion','camera','picture']);put('package',CA.ER.KIND,dict(format=NEP.FORMAT,inputs={'renderrequest':pin('rq'),'background-layout':pin('layout')}),['rq','layout','catalog'])
                    put('cel',PC.CEL_KIND,dict(fixture=True),['picture']);put('raster','bloodshot-raster',dict(fixture=True),['rq','cel'])
                    put('pack','asset-pack',dict(fixture=True),['picture'])
                    basepins={k:pin(i) for k,i in zip(('request','package','raster','cel','plan','camera'),ids)}
                    # Current CAMERA and VIEW gate standing simulated, but
                    # exact role/manifest pins and derived parent chains real.
                    for vid in sorted(views):
                        ji='job-'+vid;vi='view-'+vid;di='delivery-'+vid;cr='camera-request-'+vid;vr='view-request-'+vid
                        jparents=ids+['pack','layout',cr];vparents=[ji,di,vr]
                        put(cr,CA.CAMERA_REQUEST,dict(source_event=m.d['source']['event'],fixture=True),ids+['pack','layout'],scoped=True)
                        camera=views[vid];jd=dict(format=CA.JOB+'-1',base=basepins,clock=clock,layer=logical,view=vid,source_pose_sha256='a'*64,receiver_scope_sha256='b'*64,design=pin('pack'),proposed=dict(matrix=camera['matrix'],size=camera['size']),authority='PROPOSED_VIEW_NOT_ACQUIRED')
                        put(ji,CA.JOB,jd,jparents,scoped=True);jobs[ji]=jd
                        put(vr,CA.VIEW_REQUEST,dict(source_event=m.d['source']['event'],fixture=True),[ji,di],scoped=True)
                        put(vi,CA.VIEW,dict(fixture_original_delivery=vid,world=k),vparents,scoped=True)
                        vo=dict(id=vi,kind=CA.VIEW,path=f'optical-calibration/{vi}.png',fps=24,shot=shot,frames=[0,0],logical=logical,view=vid)
                        if not any(s['id']==vi+'-stage' for s in project['stages']):project['stages'].insert(0,dict(id=vi+'-stage',run=['{py}',CA.WORKER,CA.VIEW],inputs=vparents,makes=[vo]))
                build()
                oldpins=[pin(i) for i in requestids];old=dict(format=CA.REF_INTENT+'-1',output=out,inputs=oldpins,payload={},owner=None,reviewer=None)
                for role in ('owner','reviewer'):old[role]=signed(CA.signatures(m,old,role),people[role],'2027-01-01T00:00:00Z',uuid.uuid4().hex)
                CA.OP.signatures(m,old,CA.signatures);put('late-detached-ref',CA.REF_INTENT,old);self.assertFalse(m.source_ok())
                m.source('DISPOSABLE regrant after late ref root',True,people['owner']);build()
                self.assertNotEqual(pin(viewids[0]),oldpins[6]);self.assertEqual(pin(viewids[0])['sha256'],oldpins[6]['sha256'])
                with self.assertRaises(PC.Invalid):CA.intent_shape(old,CA.REF_INTENT,out,[pin(i) for i in requestids])
                # Upstream independent real-view standing unavailable;
                # substitute known numerical measurements only, never a
                # claim of real image observation or approved body geometry.
                def observed(m0,c0,rec,parents,vo):
                    return CA.read(rec,parents[0]),{'fixture':True}
                def report(job,payload):return reports[job['view']]
                with patch.object(PC,'approved'),patch.object(CA,'view_payload',side_effect=observed),patch.object(CA,'view_report',side_effect=report),patch.object(CA.M,'expected_environment',side_effect=AssertionError('no actual source/pixel projection')),patch.object(CA.OP.RW,'read_png',side_effect=AssertionError('no media')),patch.object(CA.OR,'observer_process',side_effect=AssertionError('no observer')):
                    before=copy.deepcopy(m.d['source']);ll,cc,rr=CW.selected_tree(m,R,project,requestids,[]);req=RR.context(ll,cc,rr,requestids,[],ro);self.assertEqual(set(req['views']),set(views));self.assertFalse(req['independent_actual_reference_verified'])
                    attempt=home/'.staging'/('fixture-'+str(os.getpid()))/'reference-request-1';attempt.mkdir(parents=True)
                    from studio import run as RUN,department_graph as DG,lineage as LIN,studio_app as APP,policy as PL
                    import gateset as GS
                    actual=project['stages'][-2];worker,dept,declared=DG.declaration(RR.KIND,actual['id'],dict(output_id=ro['id'],fps=24,shot=shot,i=0,logical=logical))
                    self.assertEqual((worker,declared),(RR.WORKER,[ro]));self.assertEqual(RUN.coordinator_mode(actual),RR.KIND);self.assertFalse(RUN.media_stage(actual));self.assertTrue(APP.verify_data_graph({'stages':[actual]}))
                    with self.assertRaises(ValueError):RUN.coordinator_mode(dict(actual,diagnostic=True))
                    rec=RUN.coordinator_call(RR.KIND,m,project,requestids,[],attempt,declared=ro);self.assertFalse(rec['production_release'])
                    files={ro['path']:dict(sha256=rec['output']['sha256'])};self.assertTrue(LIN.optical_reference_request_matches(actual,rec,files,[pin(i) for i in requestids],[]))
                    badreceipt=copy.deepcopy(rec);badreceipt['selected'][-1]['id']='foreign';self.assertFalse(LIN.optical_reference_request_matches(actual,badreceipt,files,[pin(i) for i in requestids],[]))
                    f=home/ro['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((attempt/ro['path']).read_bytes());m.register(ro['id'],RR.KIND,ro['path'],parents=requestids,shot=shot,frames=[0,0]);ctx=Ctx(R,project,f,m=m,id=ro['id']);self.assertEqual(RR.gate(ctx)[0]['verdict'],'PASS');self.assertEqual(GS.run_gates(m,ro['id'],PL.POLICY,ctx)['calibrated-reference-request'],'PASS');self.assertEqual(m.d['source'],before)
                    def response():
                        ll,cc,rr=CW.selected_tree(m,R,project,requestids+[ro['id']],[]);return RR.response(ll,cc,rr,requestids+[ro['id']],out)
                    with self.assertRaises(PC.Hold):response()
                    payload=dict(topology=topology,reference_owner=None,reference_reviewer=None);d=RR.reference_document(req,payload);self.assertTrue(np.allclose(d['vertices'],vertices,atol=1e-7))
                    for role in ('owner','reviewer'):payload['reference_'+role]=signed(CA.MP.reference_facts(m,d,role),people[role],'2027-01-01T00:00:00Z',uuid.uuid4().hex)
                    packet=dict(format=RR.PACKET,request=pin(ro['id']),output=out,payload=payload)
                    def review(packet):
                        m.record(ro['id'],RR.OWNER,'PASS',RR.owner_evidence(packet),RR.OWNER_RULE,by=people['owner']);m.record(ro['id'],RR.REVIEW,'PASS',RR.reviewer_evidence(packet),RR.REVIEW_RULE,by=people['reviewer'])
                    review(packet);self.assertEqual(response(),payload)
                    # Actual REF still needs real current receiver/media base.
                    ll,cc,rr=CW.selected_tree(m,R,project,requestids+[ro['id']],[])
                    with patch.object(CA,'base_scope',side_effect=PC.Hold('actual source receiver still required')) as real:
                        with self.assertRaisesRegex(PC.Hold,'actual source receiver'):CA.reference_doc(ll,cc,rr,requestids+[ro['id']],out)
                        real.assert_called_once()
                    ll,cc,rr=CW.selected_tree(m,R,project,requestids+['late-detached-ref'],[])
                    with patch.object(CA,'base_scope',side_effect=AssertionError('raw native intent must not reach media')):
                        with self.assertRaisesRegex(PC.Invalid,'derived reference request'):CA.reference_doc(ll,cc,rr,requestids+['late-detached-ref'],out)
                    bad=copy.deepcopy(packet);bad['payload']['topology']['faces'].pop();review(bad)
                    with self.assertRaises((PC.Invalid,PC.Hold)):response()
                    review(packet);m.record(ro['id'],RR.REVIEW,'PASS',RR.reviewer_evidence(packet),RR.REVIEW_RULE,by=people['second'])
                    with self.assertRaisesRegex(PC.Invalid,'signer differs'):response()
                    review(packet)
                    # Even apparently valid observed geometry cannot be
                    # merged from other pose/receiver/camera time.
                    def wrong_observed(m0,c0,rr,parents,vo):
                        job,p=observed(m0,c0,rr,parents,vo);job=copy.deepcopy(job)
                        if vo['id']==viewids[-1]:job['receiver_scope_sha256']='c'*64
                        return job,p
                    with patch.object(CA,'view_payload',side_effect=wrong_observed):
                        self.assertEqual(RR.gate(ctx)[0]['verdict'],'FAIL')
                    project['stages'][-1]['makes'][0]['logical']='foreign'
                    self.assertEqual(RR.gate(ctx)[0]['verdict'],'FAIL');project['stages'][-1]['makes'][0]['logical']=logical
                    m.source('DISPOSABLE revoked source',False,people['owner']);self.assertEqual(RR.gate(ctx)[0]['verdict'],'NEEDS REVIEW')
                    with self.assertRaises(PC.Hold):response()
                    m.source('DISPOSABLE renewed source for independent duplicate-control test',True,people['owner']);build()
                    vi=viewids[-1];a=m.d['artifacts'][vi];parents=PC.selected(a)
                    put(vi,CA.VIEW,dict(fixture_original_delivery=sorted(views)[0],world=k),parents,scoped=True)
                    ll,cc,rr=CW.selected_tree(m,R,project,requestids,[])
                    with self.assertRaisesRegex(PC.Invalid,'duplicate/foreign'):RR.context(ll,cc,rr,requestids,[],ro)
                    self.assertEqual(RR.gate(ctx)[0]['verdict'],'FAIL')
                print('NATIVE CALIBRATED REFERENCE REQUEST',k,M['samples_n'],len(views),len(vertices),'pure measured topology fixture, actual observed reference not approved',flush=True)
if __name__=='__main__':unittest.main(verbosity=2)
