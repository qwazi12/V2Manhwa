"""Exact same-source local ordinary layout/stage numerical controls only."""
import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from motion import scene_ordinary_geometry as G,scene_local_metric as L,scene_runtime as T,worker as W
from studio import scene_ordinary_plan as O
from regress.scene_local_metric import case
from regress.scene_intrinsic_binding import pin
from regress.scene_pipeline_requests import source
from regress.typed_story_scene_assembly import A,B
from plan import story_scene_assembly as SA

def docs(args,explicit=False):
    if explicit:
        s=next(s for s in SA.compile(args[0],args[1])['scenes'] if s['id']==args[3]['intent']['scene']);P=s['plan']
        for a in P['actions']:
            assert a['verb']=='wait'
            i,j=P['timing']['actions'][a['id']]['f'];args[4]['action_bindings'][a['id']]=dict(source='explicit synthetic independently reviewed idle phases only',motion_phases={'breathe':[10*i,10*j]})
        fields=[];values={}
        for role,obj in [('kit',args[4]),('bindings',args[5]),('props',args[6])]:
            for path,v in L.LA.leaves(obj):
                m=role+path;values[m]=v;fields.append(dict(role=role,path=path,calibration='cal',measurement=m))
        args[8]['fields']=fields;args[9]['cal']['values']=values
    z=L.numeric(*args);w=args[2];wp=pin('work',T.M.KIND)
    met=dict(format=L.AR,authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',work=wp,source_event=w['source_event'],proof=z,physical_state_verified=False,physical_support_verified=False,production_release=False)
    mp=pin('metric',L.RETURN,W.sha(W.canon(met)+b'\n'));r=T.source_plan(args[0],args[1],w,wp,met,mp)
    runtime=dict(format=T.rules(T.PLAN),authority='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY',scope=r,production_release=False,physical_state_verified=False)
    rp=pin('runtime',T.PLAN,W.sha(W.canon(runtime)+b'\n'));raw=W.canon(r['plan'])
    s=T.numeric_stage(runtime,rp,met,mp)
    return raw,runtime,rp,met,mp,z['layout'],s

class Tests(unittest.TestCase):
    def test_exact_two_source_geometry_and_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            for n in (0,1):
                text,src,reading=source(n);h=Path(tmp)/str(n);h.mkdir()
                d=docs(case(text,h,scene_index=n,source_pair=(src,reading)),explicit=True)
                self.assertEqual(G.layout_scope(*d[:5]),d[5])
                self.assertEqual(G.stage_scope(*d),d[6]['stage'])
                self.assertEqual(d[5]['plan_sha256'],W.sha(d[0]));self.assertRaises(ValueError,G.layout_scope,d[0]+b'\n',*d[1:5])
                self.assertEqual(d[1]['scope']['plan']['reader']['recorded_as'],'fixture')
                self.assertFalse(d[6]['physical_state_verified'])
                for field,value in [('scene','foreign'),('local_native_range',[1,2]),('source_events',[]),('source_event','foreign')]:
                    bad=copy.deepcopy(d);bad[6][field]=value
                    with self.subTest(field=field):self.assertRaises(ValueError,G.stage_scope,*bad)
                bad=copy.deepcopy(d);bad[5]['layout']['people'][next(iter(bad[5]['layout']['people']))]['at']=[99,99]
                self.assertRaises(ValueError,G.stage_scope,*bad)
                bad=copy.deepcopy(d);bad[4]['id']='same-bytes-foreign-review';self.assertRaises(ValueError,G.stage_scope,*bad)
    def test_native_proxy_is_not_ordinary_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            for n,text in enumerate((A,B)):
                h=Path(tmp)/str(n);h.mkdir();d=docs(case(text,h))
                self.assertEqual(G.layout_scope(*d[:5]),d[5])
                self.assertRaisesRegex(G.PC.Hold,'source action/phase authority held',G.stage_scope,*d)
    def test_actual_route_contract(self):
        from studio import run as RUN,department_graph as DG,scene_runtime_receipts as R,policy as PL
        import gateset as GS, native_gates as NG
        for mode,n,key in ((G.LAYOUT,2,'layout'),(G.STAGE,3,'stage')):
            o=G.declaration(mode,'x');st=dict(run=['{py}',G.WORKER,mode],makes=[o],inputs=['x'+str(i) for i in range(n)])
            self.assertEqual(RUN.coordinator_mode(st),mode);self.assertTrue(RUN.media_stage(st));self.assertEqual(RUN.coordinator_execution(mode),R.EXECUTION)
            for modes in (RUN.CODE_GUARD_MODES,RUN.MEDIA_MODES,RUN.PRIVATE_GATE_READ_MODES):self.assertIn(mode,modes)
            self.assertEqual(DG.declaration(mode,'stage',{'output_id':'x'})[2],[o]);self.assertIs(GS.ROUTES[o['kind']][key][0],getattr(NG,key));self.assertIn(G.WORKER,GS.ROUTES[o['kind']][key][1]);self.assertIn(G.rules(mode),PL.POLICY['gates'][o['kind']][key])
            for fault in (dict(st,diagnostic=True),dict(st,guard_inputs=['runtime']),dict(st,inputs=[])):
                self.assertRaises(ValueError,RUN.coordinator_mode,fault)
            # Same ordinary artifact kind cannot be adopted via generic
            # authored layout/stage when direct plan is source-local.
            parent={'kind':'plan-2','parents':[{'id':'runtime'}]};c=NS(id='x',project={'stages':[]},m=NS(d={'artifacts':{'x':{'kind':o['kind'],'draft':False,'parents':[{'id':'ordinary-plan'}]},'ordinary-plan':parent,'runtime':{'kind':G.RT.PLAN}}}))
            with patch.object(NG,'row',return_value={'verdict':'FAIL'}) as r:self.assertEqual(getattr(NG,key)(c),[{'verdict':'FAIL'}]);self.assertIn('exact corresponding local',r.call_args.args[-1])
    def test_private_scope_refusal(self):
        for mode in G.MODES:
            o=G.declaration(mode,'x');st=dict(run=['{py}',G.WORKER,mode],makes=[o])
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=o['kind'],draft=False,version=1,sha256='a'*64,fp='b'*64)}}),project={'stages':[st]},id='x')
            with patch.object(G.MA,'active',side_effect=G.MA.Refused('no private scope')),patch.object(G.PC,'exact') as read,patch.object(G.TREE,'selected_tree') as tree:
                self.assertEqual(G.gate(c)[0]['verdict'],'NEEDS REVIEW')
                self.assertRaises(ValueError,G.stage_metadata,None,None,None,[],[],None,{},mode=mode,approved_media=True)
                read.assert_not_called();tree.assert_not_called()
        self.assertFalse(G.roles(G.LAYOUT,['plan-2','data']));self.assertFalse(G.roles(G.STAGE,['plan-2','metric-layout','data']))
if __name__=='__main__':unittest.main(verbosity=2)
