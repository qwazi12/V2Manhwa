"""Two unrelated source-local actual native camera/metric environments.
Numeric homogeneous vertices only. No art, provider, media, actual approvals.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from world import scene_environment_input as E,scene_environment_views as V,scene_environment_requirements as Q
from motion import scene_runtime_motion as N,scene_runtime_camera as C,worker as W
from regress.scene_runtime_motion import source_case
from regress.scene_environment_input import inputs as environment_inputs
from regress.layout_requirements import fixture as metric_fixture
from regress.scene_intrinsic_binding import pin
from regress.typed_story_scene_assembly import A,B

class Tests(unittest.TestCase):
    def test_two_source_native_view_jobs(self):
        with tempfile.TemporaryDirectory() as tmp:
            contexts=[]
            for k,text in enumerate((A,B)):
                h=Path(tmp)/str(k);h.mkdir()
                if k==0:a=source_case(text,h)
                else:
                    a=environment_inputs(text,h,j=1);_,_,_,ss=metric_fixture(a[0]['scope']['plan'],h);a=(*a,ss,W.MODEL.read_bytes())
                n=N.scope(*a);self.assertEqual(n['status'],'NUMERIC_CANDIDATE',n['refusals']);p,pp,s,sp,m,mp=a[:6];e=E.source_inputs(p,pp,s,sp,m,mp);npin=pin('native-'+str(k),N.KIND);rigs={q['id']:a[6][q['skeleton']] for q in s['stage']['people']};c=C.scope(p,pp,s,sp,n,npin,rigs,[160,120]);args=[e,pin('env-'+str(k),E.KIND),c,pin('camera-'+str(k),C.KIND),n,npin,p,s,m];d=V.prepare(*args);contexts.append(args)
                self.assertFalse(d['complete_layout']);self.assertFalse(d['visual_verified']);self.assertFalse(d['physical_verified']);self.assertFalse(d['production_release']);self.assertFalse(d['actual_visibility_verified']);self.assertEqual(d['source_event'],e['source_event']);self.assertEqual(d['source_environment_events'],[]);self.assertIsNone(d['authoring_template']['locations'][0]['states'])
                self.assertTrue(d['geometry_jobs']);self.assertEqual(d['delivery_rates'],[24,48,60]);self.assertEqual(d['canvas'],[160,120]);self.assertEqual(d['global_native_range'][0]>0,bool(k))
                start=e['global_native_range'][0];end=e['global_native_range'][1];jobs={j['id']:j for j in d['geometry_jobs']}
                for rate in d['delivery_rates']:
                    step=240//rate;self.assertEqual([x['global_frame'] for x in d['uses'] if x['rate']==rate],list(range(start//step,end//step)));self.assertEqual([x['local_frame'] for x in d['uses'] if x['rate']==rate],list(range((end-start)//step)))
                self.assertTrue(all(x['local_native_i'] in jobs[x['job']]['native_use_ticks'] and x['scene']==e['scene'] for x in d['uses']))
                for j in jobs.values():
                    q=j['geometry'];self.assertEqual(q['scene'],e['scene']);self.assertEqual(q['location'],e['location']);self.assertEqual(q['source_effects_elapsed'],[]);self.assertIsNone(q['appearance_state']);self.assertEqual([v['id'] for v in q['set_faces']],[v['id'] for v in e['surfaces']]);self.assertTrue(all(not f['optical_material_verified'] for f in q['set_faces']+q['prop_faces']))
                # Exact evidence requests derived from real current draft geometry;
                # no new queue/approval, no environment state invented.
                plan=Q.requirements(d,pin('view-'+str(k),V.KIND),e,args[1]);self.assertTrue(plan['all_dependencies_held']);self.assertFalse(plan['production_release']);self.assertFalse(plan['provider_authorized'])
                self.assertEqual(plan['counts']['finite-source-face-material'],len(e['surfaces']));self.assertEqual(plan['counts']['source-view-clean-background-and-layer-proof'],len(d['geometry_jobs']));self.assertEqual(plan['counts'].get('distinct-source-prop-art-and-material',0),len(e['props']));self.assertEqual(plan['counts'].get('distinct-source-prop-material',0),len(e['props']));self.assertEqual(plan['counts']['unobserved-environment-effect-scope'],1)
                work={u['id']:u for u in plan['work']};self.assertEqual(len(work),len(plan['work']));self.assertTrue(all(set(w['prerequisites'])<=set(work) and w['status']=='HOLD_INDEPENDENT_EVIDENCE_OWED' for w in work.values()))
                light=next(w for w in work.values() if w['role']=='source-light-material-field');materials={w['id'] for w in work.values() if w['role'] in ('finite-source-face-material','distinct-source-prop-material')};self.assertTrue(materials<=set(light['prerequisites']));self.assertTrue(all(light['id'] not in work[i]['prerequisites'] for i in materials))
                for j in d['geometry_jobs']:
                    w=next(x for x in plan['work'] if x['target']==j['id']);self.assertEqual(w['scope']['local_native_ticks'],j['native_use_ticks']);self.assertEqual(w['scope']['delivery_uses_n'],sum(u['job']==j['id'] for u in d['uses']))
                for fault in ('scene','source','invented-effect','missing-use','wrong-frame','approved','foreign-geometry'):
                    q=copy.deepcopy(d)
                    if fault=='scene':q['location']='foreign'
                    elif fault=='source':q['source_event']='foreign'
                    elif fault=='invented-effect':q['source_environment_events']=[{'event':'invented'}]
                    elif fault=='missing-use':q['uses'].pop()
                    elif fault=='wrong-frame':q['uses'][0]['global_frame']+=1
                    elif fault=='approved':q['physical_verified']=True
                    elif fault=='foreign-geometry':q['geometry_jobs'][0]['geometry']['appearance_state']='invented'
                    with self.subTest(source=k,work_fault=fault):self.assertRaises(ValueError,Q.requirements,q,pin('view-'+str(k),V.KIND),e,args[1])
                self.assertTrue(any(f['projection'] is not None for j in jobs.values() for f in j['geometry']['set_faces']));self.assertEqual(V.prepare(*args),d)
                sid=next(iter(c['camera']['samples']))
                for fault in ('scene','location','source','camera-parent','matrix','sample','stage-geometry','set-face','native-geometry','runtime-clock','source-unit','source-weather','rate','authority','missing-camera-shot'):
                    z=[copy.deepcopy(x) for x in args]
                    if fault=='scene':z[2]['scene']='foreign'
                    elif fault=='location':z[0]['location']='foreign'
                    elif fault=='source':z[0]['source_event']='foreign'
                    elif fault=='camera-parent':z[2]['camera']['parents']['motion_sha256']='0'*64
                    elif fault=='matrix':z[2]['camera']['samples'][sid][0]['matrix'][0][3]+=.5
                    elif fault=='sample':z[2]['camera']['samples'][sid][0]['i']+=1
                    elif fault=='stage-geometry':z[0]['surfaces'][0]['stage_geometry']['local'][0][0]-=1
                    elif fault=='set-face':z[0]['surfaces'].pop()
                    elif fault=='native-geometry':z[4]['motion']['surfaces'][0]['local'][0][0]-=1
                    elif fault=='runtime-clock':z[2]['native_range'][1]+=1
                    elif fault=='source-unit':z[0]['source_units'][0]='foreign'
                    elif fault=='source-weather':z[0]['environment_source_events']=[dict(event='invented',local_effect_i=0)]
                    elif fault=='rate':z[6]['scope']['global_shots'][0]['window']['exports']['60'][1]+=1
                    elif fault=='authority':z[2]['production_ready']=True
                    elif fault=='missing-camera-shot':z[2]['camera']['samples'].pop(sid)
                    with self.subTest(story=k,fault=fault):self.assertRaises(ValueError,V.prepare,*z)
            self.assertRaises(ValueError,V.prepare,*contexts[0][:2],*contexts[1][2:])
    def test_private_route_and_clipping(self):
        from studio import run as RUN,department_graph as DG,gateset as GS,policy as PL
        self.assertTrue(V.roles([E.KIND,C.KIND]));self.assertFalse(V.roles([E.KIND,'camera']))
        st=dict(run=['{py}',V.WORKER,V.MODE],inputs=['env','cam'],makes=[V.declaration('view-work')],diagnostic=True)
        self.assertEqual(RUN.coordinator_mode(st),V.MODE);self.assertTrue(RUN.media_stage(st));self.assertIn(V.MODE,RUN.PRIVATE_GATE_READ_MODES);self.assertIn(V.MODE,RUN.CODE_GUARD_MODES);self.assertIn(V.KIND,PL.POLICY['internal']);self.assertIs(GS.ROUTES[V.KIND]['scene-environment-view-work'][0],V.gate);self.assertEqual(DG.declaration(V.MODE,'view-work',{'output_id':'view-work'})[2],st['makes'])
        for bad in (dict(st,diagnostic=False),dict(st,guard_inputs=['extra']),dict(st,inputs=['env']),dict(st,inputs=['env','env'])):self.assertRaises(ValueError,RUN.coordinator_mode,bad)
        with patch.object(V.MA,'active',side_effect=V.MA.Refused('no current owner scope')),patch.object(V.PC,'exact') as read,patch.object(V.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=V.KIND,draft=True,version=1,sha256='a'*64,fp='b'*64)}}),id='x');self.assertEqual(V.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,V.stage_metadata,None,None,None,[],[],None,{},approved_media=True);read.assert_not_called();tree.assert_not_called()
        # Finite geometry clipping is not a mask; test a different explicit
        # rectilinear metric camera where near/offscreen support is known.
        M=np.array([[10,0,16,0],[0,10,10,0],[0,0,1,0]],float);front=np.array([[-1,-1,2],[1,-1,2],[1,1,2],[-1,1,2]],float);z=V.clip_face(M,front,32,20);self.assertEqual(z['bbox_px'],[11.,5.,21.,15.]);self.assertAlmostEqual(z['projected_area_px2'],100.)
        behind=front.copy();behind[:,2]=-2;self.assertIsNone(V.clip_face(M,behind,32,20));self.assertIsNone(V.clip_face(M,front+[100,0,0],32,20))
        near=np.array([[-1,-1,-1],[1,-1,2],[1,1,2],[-1,1,-1]],float);z=V.clip_face(M,near,32,20);self.assertIsNotNone(z);self.assertLessEqual(z['projected_area_px2'],640.00001);self.assertNotIn('visible',z)
if __name__=='__main__':unittest.main(verbosity=2)
