"""Actual source-local numeric department work on two unrelated fixtures.
Only actor pack descriptor metadata is mocked, never actual art or live trust.
"""
import sys,tempfile,unittest,copy
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from studio import scene_department_join as J
from motion import scene_local_metric as L,worker as W
from world import scene_environment_input as EI
from regress.scene_actor_drawing_work import fixture_scope
from regress.scene_local_metric import case
from regress.scene_intrinsic_binding import pin
from regress.typed_story_scene_assembly import A,B
def docpin(i,k,d):return {**pin(i,k),'sha256':W.sha(W.canon(d)+b'\n')}
def build(text,h,scene_index=0):
    exact=L.numeric;captured=[]
    # Capture actual numerical fixture compiler inputs/output without
    # replacing the solver, source or geometry result.
    def capture(*a):
        d=exact(*a);captured.append((a,d));return d
    with patch.object(L,'numeric',side_effect=capture):q=fixture_scope(text,h,scene_index)
    raw,proof=captured[0]
    P,pp,Z,sp,n,cp,work,wp,I,ip,assets=q
    P.update(production_release=False,physical_state_verified=False)
    cp=docpin('native',J.N.KIND,n);q[5]=cp;mp=Z['metric_return']
    metric=dict(format=L.AR,authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',work=wp,source_event=work['source_event'],proof=proof,physical_state_verified=False,physical_support_verified=False,production_release=False)
    assert Z==J.RT.numeric_stage(P,pp,metric,mp)
    rigs={x['id']:raw[7][x['skeleton']] for x in Z['stage']['people']}
    camera=J.C.scope(P,pp,Z,sp,n,cp,rigs,[160,120]);cam=docpin('camera',J.C.KIND,camera)
    drawing=J.A.prepare(*q)
    dp=docpin('actor',J.A.KIND,drawing);view=J.V.prepare(drawing,dp,camera,cam,n,cp,P,pp,Z,sp,{i:a['rig'] for i,a in assets.items()},I,{i:a['pack'] for i,a in assets.items()})
    env=EI.source_inputs(P,pp,Z,sp,metric,mp)
    views=J.E.prepare(env,docpin('env',EI.KIND,env),camera,cam,n,cp,P,Z,metric)
    sound=J.S.scope(raw[0],raw[1],P,pp,Z,sp,metric,mp,dict(format='audio-intent-1',narration='wordless',effects=True,reason='Explicit numerical test only'))
    physical=J.F.scope(P,pp,Z,sp,n,cp,metric,mp,raw[7],W.MODEL.read_bytes())
    d=dict(plan=P,stage=Z,motion=n,camera_world=camera,actor_drawing=drawing,environment_views=views,sound=sound,physical=physical,actor_view=view)
    pins=dict(plan=pp,stage=sp,motion=cp,camera_world=cam,actor_drawing=dp,environment_views=docpin('views',J.E.KIND,views),sound=docpin('sound',J.S.KIND,sound),physical=docpin('physics',J.F.KIND,physical),actor_view=docpin('view',J.V.KIND,view))
    return d,pins
class Tests(unittest.TestCase):
    def test_two_actual_source_department_scopes(self):
        with tempfile.TemporaryDirectory() as t:
            examples=[]
            for i,text in enumerate((A,B)):
                h=Path(t)/str(i);h.mkdir();d,p=build(text,h,scene_index=i);examples.append((d,p));z=J.scope(d,p)
                self.assertFalse(z['production_release']);self.assertFalse(z['production_ready']);self.assertFalse(z['actual_audio_verified']);self.assertEqual(set(z['delivery']),{'24','48','60'})
                self.assertTrue(all(q['state']=='HOLD_NOT_YET_APPROVED' for q in z['required_work']))
                self.assertEqual(z['global_frames'][0]>0,bool(i));self.assertEqual(set(z['roles']),set(J.ROLES));self.assertEqual(J.scope(d,p),z)
                for fault in ('missing','scene','source','clock','actor','env','sound','physical','camera','view','view_clock','view_pose','exposure','approval','role'):
                    x,y=copy.deepcopy((d,p))
                    if fault=='missing':x.pop('physical')
                    elif fault=='scene':x['sound']['scene']='foreign'
                    elif fault=='source':x['environment_views']['source_event']='foreign'
                    elif fault=='clock':x['sound']['global_samples'][1]+=1
                    elif fault=='actor':x['actor_drawing']['actors'].pop()
                    elif fault=='env':x['environment_views']['uses'].pop()
                    elif fault=='sound':x['sound']['source_events'].pop()
                    elif fault=='physical':x['physical']['source_actions'].pop(next(iter(x['physical']['source_actions'])))
                    elif fault=='camera':x['environment_views']['camera_candidate']={**x['environment_views']['camera_candidate'],'id':'foreign'}
                    elif fault=='view':x.pop('actor_view');y.pop('actor_view')
                    elif fault=='view_clock':x['actor_view']['guide_rows'].pop()
                    elif fault=='view_pose':x['actor_view']['guide_rows'][0]['actors'][0]['pose_sha256']='f'*64
                    elif fault=='exposure':next(iter(x['actor_view']['exposure_review'].values()))['chosen_drawn_ticks']=[0]
                    elif fault=='approval':x['physical']['production_ready']=True
                    elif fault=='role':y['physical']['kind']='data'
                    with self.subTest(fault=fault):self.assertRaises(ValueError,J.scope,x,y)
            d,p=copy.deepcopy(examples[0]);d['actor_drawing']=examples[1][0]['actor_drawing'];self.assertRaises(ValueError,J.scope,d,p)
    def test_private_read_refused(self):
        with patch.object(J.MA,'active',side_effect=J.MA.Refused('no owner scope')),patch.object(J.PC,'exact') as read,patch.object(J.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=J.KIND,draft=True,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
            self.assertEqual(J.gate(c)[0]['verdict'],'NEEDS REVIEW')
            with self.assertRaises(ValueError):J.stage_metadata(None,None,None,[],[],None,{},approved_media=True)
            read.assert_not_called();tree.assert_not_called()
        from studio import run as RUN,department_graph as DG,studio_app as APP,lineage as LN,media_authority as MA
        st=dict(id='join',run=['{py}',J.WORKER,J.MODE],inputs=list(J.ROLES),makes=[J.declaration('o')],diagnostic=True)
        self.assertEqual(RUN.coordinator_mode(st),J.MODE);self.assertTrue(RUN.media_stage(st));self.assertIn(J.MODE,RUN.PRIVATE_GATE_READ_MODES)
        self.assertEqual(DG.declaration(J.MODE,'stage',{'output_id':'o'})[2],st['makes'])
        self.assertEqual(MA.roster({'stages':[st]},['join'],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],J.MODE)
        with self.assertRaisesRegex(ValueError,'exact signed private source read scope'):APP.verify_data_graph({'stages':[st]})
        for bad in (dict(st,diagnostic=False),dict(st,guard_inputs=['extra']),dict(st,inputs=st['inputs'][:-1])):self.assertRaises(ValueError,RUN.coordinator_mode,bad)
        selected=[pin(i,k) for i,k in J.ROLES.items()];o=st['makes'][0];files={o['path']:{'sha256':'a'*64}}
        w=dict(format=J.RULES,mode=J.MODE,diagnostic=True,output={**o,'sha256':'a'*64},selected=selected,guards=[],production_release=False)
        self.assertTrue(LN.scene_department_join_matches(st,w,files,selected,[]))
        for bad in (dict(w,production_release=True),dict(w,selected=selected[:-1]),dict(w,diagnostic=False)):
            self.assertFalse(LN.scene_department_join_matches(st,bad,files,selected,[]))
if __name__=='__main__':unittest.main(verbosity=2)
