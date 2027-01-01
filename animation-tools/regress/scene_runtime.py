import sys,unittest,copy,tempfile
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from motion import scene_runtime as T,scene_local_metric as L
from regress.scene_local_metric import case
from regress.scene_intrinsic_binding import pin
from regress.typed_story_scene_assembly import A,B
class Tests(unittest.TestCase):
    def test_two_source_runtime_scopes(self):
        with tempfile.TemporaryDirectory() as t:
            for n,text in enumerate((A,B)):
                h=Path(t)/str(n);h.mkdir();args=case(text,h);z=L.numeric(*args);w=args[2];wp=pin('work',T.M.KIND);mp=pin('metric',L.RETURN)
                met=dict(format=L.AR,authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',work=wp,source_event=w['source_event'],proof=z,physical_state_verified=False,physical_support_verified=False,production_release=False)
                r=T.source_plan(args[0],args[1],w,wp,met,mp)
                self.assertEqual(r['projected_reader']['recorded_as'],'fixture');self.assertIsNone(r['projected_reader']['review'])
                plan=dict(format=T.rules(T.PLAN),authority='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY',scope=r);pp=pin('runtime',T.PLAN)
                d=T.numeric_stage(plan,pp,met,mp);self.assertEqual(d['stage'],z['stage']);self.assertFalse(d['physical_state_verified']);self.assertFalse(d['production_release'])
                for fault in ('source_plan','scene','work','clock','stage','source_event','metric','draft'):
                    p,m,mi=copy.deepcopy((plan,met,mp))
                    if fault=='source_plan':p['scope']['plan']={**p['scope']['plan'],'plan_sha256':'f'*64}
                    if fault=='scene':p['scope']['scene']='foreign'
                    if fault=='work':p['scope']['work']={**p['scope']['work'],'id':'foreign'}
                    if fault=='clock':p['scope']['local_native_range'][1]+=1
                    if fault=='stage':m['proof']['stage']['samples_n']+=1
                    if fault=='source_event':p['scope']['source_event']='foreign'
                    if fault=='metric':mi={**mi,'id':'foreign'}
                    if fault=='draft':p['format']='plan-2'
                    with self.subTest(fault=fault):self.assertRaises(ValueError,T.numeric_stage,p,pp,m,mi)
                bad=copy.deepcopy(met);bad['proof']['source_plan']['plan_sha256']='f'*64
                self.assertRaises(ValueError,T.source_plan,args[0],args[1],w,wp,bad,mp)
    def test_private_read_and_review_scope(self):
        for mode in T.MODES:
            with patch.object(T.MA,'active',side_effect=T.MA.Refused('no current owner scope')),patch.object(T.PC,'exact') as read,patch.object(T.TREE,'selected_tree') as tree:
                c=NS(m=NS(d={'artifacts':{'x':dict(kind=mode,draft=False,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
                self.assertEqual(T.gate(c)[0]['verdict'],'NEEDS REVIEW')
                with self.assertRaises(ValueError):T.stage_metadata(None,None,None,[],[],None,{},mode=mode,approved_media=True)
                read.assert_not_called();tree.assert_not_called()
        from studio import run as RUN,department_graph as DG
        for mode,n in [(T.REVIEW,1),(T.PLAN,1),(T.STAGE,2)]:
            st=dict(run=['{py}',T.WORKER,mode],inputs=['x'+str(i) for i in range(n)],makes=[T.declaration(mode,'o')])
            self.assertEqual(RUN.coordinator_mode(st),mode);self.assertTrue(RUN.media_stage(st));self.assertIn(mode,RUN.PRIVATE_GATE_READ_MODES)
            self.assertEqual(DG.declaration(mode,'stage',{'output_id':'o'})[2],st['makes'])
            for bad in (dict(st,diagnostic=True),dict(st,guard_inputs=['extra']),dict(st,inputs=[])):
                self.assertRaises(ValueError,RUN.coordinator_mode,bad)
        self.assertFalse(T.roles(T.PLAN,['plan-2']));self.assertFalse(T.roles(T.STAGE,[T.PLAN,'metric-layout']))
        # Mock signature boundary only; no real enrolled source keys.
        d={'source_event':'s','plan':{'plan_sha256':'a'*64},'scene':'first'}
        o=dict(by='Owner',key_id='o',event='o',evidence=T.decision(T.OWNER,d));r=dict(by='Reader',key_id='r',event='r',evidence=T.decision(T.REVIEWER,d))
        m=NS(d={'source':{'by':'Owner','key_id':'o'}})
        with patch.object(T,'signed',side_effect=[o,r]):self.assertEqual(T.verified(m,{},d),{'owner_event':'o','review_event':'r'})
        for rr in ({**r,'by':' owner '},{**r,'key_id':'o'},{**r,'evidence':T.decision(T.REVIEWER,{**d,'scene':'second'})}):
            with patch.object(T,'signed',side_effect=[o,rr]):self.assertRaises(ValueError,T.verified,m,{},d)
if __name__=='__main__':unittest.main(verbosity=2)
