"""Actual source-local numerical state readback; no private/physical approval.

All local join-shaped records are inert mathematical fixtures only, not
actual enrolled source signatures or registered production gate witnesses.
No global admission can pass without actual independent current gates.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from world import scene_global_state_admission as G,actor_state as ACT,visibility_worker as VIS,continuity_directives as CD,plan_world as PW
from plan import readings as RD,story,continuity_obligations as CO
from motion import camera as CAM,worker as W
from regress.scene_global_physical_work import build,docpin,metric_fixture
from regress.scene_pipeline_requests import source
from regress.f5_source_plan_effects import entity,event,ref

def recurring():
    text='In a gallery, Nia waits. In a workshop, Nia waits.'
    rows=lambda p:[entity(p+'room',1,'a gallery','place','gallery'),entity(p+'actor',1,'Nia','person','Nia'),event(p+'wait',1,'waits','wait',p+'actor',places=[['in',p+'room']]),entity(p+'room2',2,'a workshop','place','workshop'),dict(ref(p+'actor2',2,'Nia',p+'actor'),among=[p+'actor']),event(p+'wait2',2,'waits','wait',p+'actor',places=[['in',p+'room2']])]
    t='2027-01-01T06:00:00Z';reg=RD.new_register(text)
    raw=[W.canon(dict(format=RD.FORMAT,reader='fixture-'+p,kind='person',recorded_as='live',made_at=t,source_sha256=W.sha(text.encode()),records=rows(p))) for p in ('a','b')]
    for q in raw:RD.register(reg,q,text,t)
    return text,story.text_source(text,'typed story'),RD.compare(text,raw,reg)['reading']

def fixture(h,text,src,rd):
    a=build(text,h,source_pair=(src,rd));inputs=[]
    for k,x in enumerate(a[4]):
        r=x['plan'];rp=x['plan_pin'];P=r['scope']['plan'];S=x['stage']['stage'];M=x['candidate']['motion']
        pp=docpin('ordinary-plan-'+str(k),'plan-2',P);sp=docpin('ordinary-stage-'+str(k),'stage',S);mp=docpin('ordinary-motion-'+str(k),'motion',M)
        want={v['sha256'] for v in M['skeletons'].values()};rh=h/('readback-'+str(k));rh.mkdir();_,_,_,ss=metric_fixture(P,rh);rigs={W.sha(b):b for b in ss.values() if W.sha(b) in want}
        need=set(rigs)==want
        if not need:raise AssertionError('actual local numeric rig fixture bytes absent')
        C=CAM.solve_camera(S,M,width=160,height=120,sensor_width_mm=36.,rig_bytes={who:rigs[v['sha256']] for who,v in M['skeletons'].items()});cp=docpin('ordinary-camera-'+str(k),'camera',C)
        L=CO.derive(P);n=M['samples_n'];raw=[PW.canon(q) for q in (P,S,M,L)]
        author=dict(format=CD.FORMAT,plan_sha256=W.sha(raw[0]),stage_sha256=W.sha(raw[1]),ledger_sha256=W.sha(raw[3]),actors={v['id']:[dict(i=[0,n-1],condition='healthy',breathing=True,source='synthetic source-local numeric world fixture only',fallback_attention={'kind':'point','point_m':[0,1.45,4]},idle_intent='waits in place',still_reason='source wait')] for v in S['people']},props={},air=None)
        who=next(iter(M['skeletons']))
        author['air']=dict(source='synthetic rigid material fixture',scope=[dict(id='inert-rigid',kind='rigid',mode='rigid',anchor=None,source='synthetic source-local material',source_sha256='1'*64,fixture=True)],gravity_mps2=[0,-9.81,0],field=dict(source='synthetic calm native samples',samples=[dict(i=i,velocity_mps=[0,0,0]) for i in range(n)]),entities=[dict(id='inert-rigid',kind='rigid',mode='rigid',position_m=[10,0,0],material_source='synthetic source-local material')],coverage=[dict(id=v['id'],effects=['inert-rigid'] if v['id']==who else [],source='synthetic explicit complete source material inventory',fixture=True,none_reason='rigid inert fixture no consumer') for v in S['people']+S['things']+S['objects']])
        raw.append(PW.canon(author));world=CD.compile(*raw,dict(zip(('plan','stage','motion','ledger','author'),map(W.sha,raw))),diagnostic=True)['world']
        V=VIS.derive(M,C,rigs);T=ACT.compile_state(M,world['actor_state_plan'],V);A=world['tracks']['air'];tp=docpin('actor-tracks-'+str(k),'actor-state-tracks',T);ap=docpin('air-tracks-'+str(k),'air-tracks',A)
        numeric=G.J.numeric(r['scope']['projection_source'],r['scope']['projected_reader'],P,S,M,C,L,world['actor_state_plan'],T,V,world['air_roster'],world['air_spec'],A,rigs)
        # Pure shape of exact selected responsibilities ONLY, not a signed
        # independent prop or ordinary source / material / air gate PASS.
        # Real derive independently demands actual current producer/gates.
        F=dict(format=G.PP.FORMAT,roles=dict(plan=pp,stage=sp,motion=mp,camera=cp,actor_tracks=tp,air_tracks=ap));fp=docpin('prop-proof-'+str(k),G.PP.KIND,F)
        scope=r['scope'];pr=dict(runtime=rp,source=a[2]['source'],reading=a[2]['reading'],source_event=a[2]['source_event'],scene=scope['scene'],global_frames=scope['global_frames'],global_native_range=scope['local_native_range'],source_units=scope['source_units'])
        met=next(q for q in a[2]['scenes'] if q['scene']==scope['scene']);j=dict(format=G.LOCAL_JOIN_RULE,authority='CURRENT_SOURCE_NATIVE_NUMERICAL_JOIN_ONLY',source_projection=pr,current_source_event=a[2]['source_event'],roles={'plan':pp,'stage':sp,'motion':mp,'camera':cp,'actor-tracks':tp,'air-tracks':ap,'prop-proof':fp,'source':a[2]['source'],'reading':a[2]['reading']},rigs=[q['rig'] for q in met['actor_intrinsics']],native=numeric,physical_verified=False,visual_verified=False,production_release=False)
        jp=docpin('state-join-'+str(k),G.J.KIND,j)
        inputs.append(dict(join=j,join_pin=jp,runtime=r,runtime_pin=rp,plan=P,plan_pin=pp,stage=S,stage_pin=sp,motion=M,motion_pin=mp,camera=C,camera_pin=cp,tracks=T,tracks_pin=tp,air=A,air_pin=ap,prop_proof=F,prop_pin=fp,physical_witnesses=None))
    return [a[0],a[1],a[2],a[3],inputs]

class Tests(unittest.TestCase):
    def test_complete_source_local_state_and_cross_cut_hold(self):
        with tempfile.TemporaryDirectory() as t:
            for k,(text,src,rd) in enumerate((source(0),recurring(),source(1,single=True))):
                h=Path(t).resolve()/str(k);h.mkdir();a=fixture(h,text,src,rd);d=G.scope(*a)
                self.assertEqual(len(d['scenes']),len(a[4]));self.assertFalse(d['production_release']);self.assertIsNone(d['global_physical_world']);self.assertFalse(d['actual_global_transport_verified'])
                self.assertEqual(len(d['editorial_cuts']),len(d['scenes'])-1);self.assertTrue(all(v['physical_elapsed'] is None and v['physical_transport'] is None for v in d['editorial_cuts']))
                self.assertEqual(bool(d['source_identity_transitions']),k==1)
                self.assertTrue(all(v['physical_elapsed'] is None and v['physical_transfer'] is None and v['status'].startswith('HOLD') for v in d['source_identity_transitions']))
                self.assertTrue(all(not v['opening']['physical_coordinates_exported'] and not v['closing']['wind_field_carried'] and not v['physical_gate_witnesses'] and v['local_review_debts'] for v in d['scenes']))
                self.assertEqual(d['status'],'HOLD_EXACT_LOCAL_PHYSICAL_OR_SOURCE_TRANSITION_PROOF')
                for fault in ('missing','duplicate','foreign-scene','source-event','role','clock','missing-actor','foreign-rig','false-authority'):
                    b=copy.deepcopy(a);x=b[4][0];j=x['join']
                    if fault=='missing':b[4].pop()
                    elif fault=='duplicate':b[4].append(copy.deepcopy(x))
                    elif fault=='foreign-scene':j['source_projection']['scene']='foreign'
                    elif fault=='source-event':j['source_projection']['source_event']='foreign'
                    elif fault=='role':j['roles']['motion']['id']='foreign'
                    elif fault=='clock':j['source_projection']['global_native_range'][1]+=1
                    elif fault=='missing-actor':
                        x['tracks']['tracks'].clear();tp=docpin(x['tracks_pin']['id'],'actor-state-tracks',x['tracks']);x['tracks_pin']=tp;j['roles']['actor-tracks']=tp;x['prop_proof']['roles']['actor_tracks']=tp;x['prop_pin']=docpin(x['prop_pin']['id'],G.PP.KIND,x['prop_proof']);j['roles']['prop-proof']=x['prop_pin']
                    elif fault=='foreign-rig':j['rigs'][0]['id']='foreign'
                    else:j['physical_verified']=True
                    x['join_pin']=docpin(x['join_pin']['id'],G.J.KIND,j)
                    with self.subTest(fault=fault):self.assertRaises(ValueError,G.scope,*b)
                print('actual local state source',k,'scenes',len(d['scenes']),'recurring',len(d['source_identity_transitions']),'held',len(d['holds']),flush=True)
    def test_no_private_scope(self):
        with patch.object(G.MA,'active',side_effect=G.MA.Refused('no private scope')),patch.object(G.PC,'exact') as read,patch.object(G.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=G.KIND,draft=False,version=1,fp='a'*64,sha256='b'*64)}}),id='x');self.assertEqual(G.gate(c)[0]['verdict'],'NEEDS REVIEW')
            self.assertRaises(ValueError,G.stage_metadata,None,None,None,[],[],None,{},approved_media=True);read.assert_not_called();tree.assert_not_called()
        self.assertTrue(G.roles([G.MW.KIND,G.J.KIND]));self.assertTrue(G.roles([G.MW.KIND,G.J.KIND,G.J.KIND]));self.assertFalse(G.roles([G.MW.KIND]));self.assertFalse(G.roles([G.MW.KIND,'typed-story-global-physical-work-roster']))
    def test_exact_private_registered_route_and_receipts(self):
        from studio import run as RUN,department_graph as DG,media_authority as MA,studio_app as APP,scene_runtime_receipts as RR,policy as POL
        import gateset as GS
        from regress.scene_intrinsic_binding import pin
        for n in (1,2):
            kinds=[G.MW.KIND]+[G.J.KIND]*n;ids=['a'+str(i) for i in range(len(kinds))];o=G.declaration('proof-'+str(n))
            st=dict(id='whole-state',run=['{py}',G.WORKER,G.MODE],inputs=ids,makes=[o]);graph=dict(name='source',stages=[st])
            self.assertEqual(RUN.coordinator_mode(st),G.MODE);self.assertTrue(RUN.media_stage(st));self.assertIn(G.MODE,RUN.PRIVATE_GATE_READ_MODES);self.assertEqual(DG.declaration(G.MODE,st['id'],{'output_id':o['id']})[2],st['makes'])
            self.assertEqual(MA.roster(graph,[st['id']],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],G.MODE)
            self.assertIn(st,MA.ordinary_scene_stages(graph));self.assertEqual(POL.POLICY['gates'][G.KIND]['global-state-admission'],G.RULES)
            self.assertEqual(GS.ROUTES[G.KIND]['global-state-admission'][0],G.gate)
            with self.assertRaises(APP.Held):APP.verify_data_graph(graph)
            with tempfile.TemporaryDirectory() as td:
                path=Path(td)/'project.json';path.write_bytes(W.canon(graph))
                with patch.object(RUN,'load',side_effect=AssertionError('private source read')),patch.object(RUN,'_run',side_effect=AssertionError('private source read')):
                    for args in ({},{'approved_media':True},{'approved_media':True,'media_authorization':{}}):
                        report,status=RUN.run(path,quiet=True,**args);self.assertEqual(status,3);self.assertTrue(report['release']['blocked'])
            rec={i:{**pin(i,k),'draft':False} for i,k in zip(ids,kinds)};guards=['src:'+G.WORKER,'src:studio/scene_runtime_receipts.py'];rec.update({i:{**pin(i,'code'),'draft':False} for i in guards})
            actual={i:(None,v) for i,v in rec.items()};raw=b'INERT SYNTHETIC RECEIPT ONLY';r=RR.build(G.MODE,False,o,raw,actual,ids,guards);files={o['path']:dict(sha256=W.sha(raw),bytes=len(raw))}
            self.assertTrue(RR.matches(st,r,files,r['selected'],r['guards'],rec))
            bad=copy.deepcopy(r);bad['selected'][0]['sha256']='f'*64;self.assertFalse(RR.matches(st,bad,files,r['selected'],r['guards'],rec))
            for bad in (dict(st,diagnostic=True),dict(st,guard_inputs=['foreign']),dict(st,inputs=[])):self.assertRaises(ValueError,RUN.coordinator_mode,bad)
if __name__=='__main__':unittest.main(verbosity=2)
