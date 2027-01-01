"""Original two-location source assembly and finite numerical scene input.
No real approvals, media, camera or art; only disposable metadata envelopes.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from world import scene_environment_input as E
from motion import scene_runtime as T,scene_local_metric as L
from regress.scene_local_metric import case
from regress.scene_intrinsic_binding import fixture,pin
from regress.typed_story_scene_assembly import A,B,pair
from regress.layout_requirements import fixture as metric_fixture
from plan import scene_metric_work as M,scene_intrinsic_binding as I,story_scene_assembly as SA
from character import skeleton as SK
from motion import worker as W

def inputs(text,home,j=0):
    # Actual source assembly and canonical numeric stage in either local scene.
    # Reuse the independent metric fixture recipe, not an edited clock/scene ID.
    if j==0:args=case(text,home)
    else:
        S,R,*_=pair(text);wk,wp,act,ap,prop,prp=fixture(text,S,R);sp=pin('story-source','story-source');rp=pin('story-reading','story-reading');wk.update(normalized=sp,reading=rp)
        a=SA.compile(S,R);s=a['scenes'][j];K,B0,Pr,ss=metric_fixture(s['plan'],home)
        for x in act['actors']:
            i=x['source_entity']
            if i in B0['bindings']:
                raw=ss[B0['bindings'][i]];x['rig']['sha256']=W.sha(raw);x['source_geometry_sha256']=W.sha(raw);x['height_m']=SK.Skeleton(W.exact_json(raw,'fixture')).height
        if prop:
            for x in prop['fields']:
                if x['entity'] in Pr['props']:x['intrinsic_sha256']=L.sha(Pr['props'][x['entity']])
        z=I.combine(wk,wp,act,ap,prop,prp);work=M.compile(S,R,sp,rp,wk,wp,z,pin('intrinsic',I.KIND));intent=L.intent(work,work['scenes'][j]);packet=dict(format=L.PACKET,intent=intent,kit='kit',binding='binding',claims='claims',calibrations=['cal'])
        fields=[];values={};u=s['source']['units'][0]
        for role,obj in [('kit',K),('bindings',B0),('props',Pr)]:
            for i,v in L.LA.leaves(obj):
                m=role+i;values[m]=v;fields.append(dict(role=role,path=i,calibration='cal',measurement=m))
        cal=dict(format=L.LA.CAL,origin='synthetic numeric control',basis='rh-yup-m',units=W.UNITS,source_unit=u['id'],quote=u['text'],span=[0,len(u['text'])],method='surveyed-metric',values=values,scene_intent=intent)
        args=[S,R,work,packet,K,B0,Pr,ss,dict(format=L.LA.CLAIMS,fields=fields),{'cal':cal}]
    z=L.numeric(*args);w=args[2];wp=pin('work',T.M.KIND);mp=pin('metric-'+str(j),L.RETURN)
    met=dict(format=L.AR,authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',work=wp,source_event=w['source_event'],proof=z,physical_state_verified=False,physical_support_verified=False,production_release=False)
    r=T.source_plan(args[0],args[1],w,wp,met,mp);p=dict(format=T.rules(T.PLAN),authority='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY',scope=r);pp=pin('runtime-'+str(j),T.PLAN);s=T.numeric_stage(p,pp,met,mp);return p,pp,s,pin('stage-'+str(j),T.STAGE),met,mp

class Tests(unittest.TestCase):
    def test_two_source_environment_scopes(self):
        with tempfile.TemporaryDirectory() as tmp:
            for k,text in enumerate((A,B)):
                a=[];ds=[]
                for j in (0,1):
                    h=Path(tmp)/f'{k}-{j}';h.mkdir();q=inputs(text,h,j);d=E.source_inputs(*q);a.append(q);ds.append(d)
                    self.assertFalse(d['complete_layout']);self.assertFalse(d['physical_verified']);self.assertFalse(d['visual_verified']);self.assertFalse(d['production_release'])
                    self.assertEqual(d['source_units'],q[0]['scope']['source_units']);self.assertEqual(d['location'],q[0]['scope']['location']);self.assertEqual(d['set_objects'][0]['stage_geometry'],q[2]['stage']['objects'][0]);self.assertEqual(d['surfaces'][0]['stage_geometry'],q[2]['stage']['surfaces'][0]);self.assertEqual({r['id'] for r in d['props']},{r['id'] for r in q[2]['stage']['things']})
                    self.assertEqual(d['environment_source_events'],[]);self.assertIsNone(d['authoring_template']['locations'][0]['states']);self.assertEqual(d['authoring_template']['locations'][0]['sky'],{'status':'UNKNOWN_NOT_ABSENCE'});self.assertIsNone(d['authoring_template']['surface_materials'][d['surfaces'][0]['id']])
                    self.assertEqual(d['shots'][0]['local_native_half_open'][0],0);self.assertEqual(d['shots'][0]['global_native_half_open'][0],d['local_native_range'][0]);self.assertEqual(d['shots'][-1]['local_native_half_open'][1],d['local_native_samples']-1)
                    self.assertTrue(all(r['location']==d['location'] and r['camera'] is None for r in d['shots']))
                    for fault in ('source','foreign-location','stage','time','metric','stage-role','draft','shot','foreign-unit'):
                        v=[copy.deepcopy(x) for x in q]
                        if fault=='source':v[0]['scope']['source_event']='foreign'
                        elif fault=='foreign-location':v[0]['scope']['location']='foreign'
                        elif fault=='stage':v[2]['stage']['surfaces'][0]['local'][0][0]-=1
                        elif fault=='time':v[2]['local_native_range'][1]+=1
                        elif fault=='metric':v[5]['id']='foreign-metric'
                        elif fault=='stage-role':v[1]['id']='foreign-plan'
                        elif fault=='draft':v[0]['format']='plan-2'
                        elif fault=='shot':v[0]['scope']['global_shots'][0]['global_frames'][0]+=1
                        elif fault=='foreign-unit':v[0]['scope']['source_units'][0]='foreign'
                        with self.subTest(story=k,scene=j,fault=fault):self.assertRaises(ValueError,E.source_inputs,*v)
                self.assertNotEqual(ds[0]['location'],ds[1]['location']);self.assertEqual(ds[0]['local_native_range'][1],ds[1]['local_native_range'][0]);self.assertEqual(ds[1]['shots'][0]['local_native_half_open'][0],0)
                self.assertRaises(ValueError,E.source_inputs,*a[0][:2],*a[1][2:])
    def test_private_route_and_fail_closed(self):
        from studio import run as RUN,department_graph as DG,gateset as GS,policy as PL
        self.assertTrue(E.roles([T.PLAN,T.STAGE,L.RETURN]));self.assertFalse(E.roles([T.PLAN,T.STAGE,'metric-layout']))
        st=dict(run=['{py}',E.WORKER,E.MODE],inputs=['plan','stage','metric'],makes=[E.declaration('env')],diagnostic=True)
        self.assertEqual(RUN.coordinator_mode(st),E.MODE);self.assertTrue(RUN.media_stage(st));self.assertIn(E.MODE,RUN.PRIVATE_GATE_READ_MODES);self.assertIn(E.MODE,RUN.CODE_GUARD_MODES);self.assertEqual(DG.declaration(E.MODE,'env',{'output_id':'env'})[2],st['makes'])
        self.assertIn(E.KIND,PL.POLICY['internal']);self.assertIs(GS.ROUTES[E.KIND]['scene-environment-input'][0],E.gate)
        for bad in (dict(st,diagnostic=False),dict(st,guard_inputs=['metric']),dict(st,inputs=['plan','stage']),dict(st,inputs=['plan','stage','plan'])):self.assertRaises(ValueError,RUN.coordinator_mode,bad)
        with patch.object(E.MA,'active',side_effect=E.MA.Refused('no current source scope')),patch.object(E.PC,'exact') as read,patch.object(E.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=E.KIND,draft=True,version=1,sha256='a'*64,fp='b'*64)}}),id='x');self.assertEqual(E.gate(c)[0]['verdict'],'NEEDS REVIEW')
            self.assertRaises(ValueError,E.stage_metadata,None,None,None,[],[],None,{},approved_media=True);read.assert_not_called();tree.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
