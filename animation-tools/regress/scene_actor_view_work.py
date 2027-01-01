import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from assets import scene_actor_view_work as V,scene_actor_drawing_work as D
from motion import scene_runtime_camera as C,worker as W
from regress.scene_actor_drawing_work import fixture_scope
from regress.scene_intrinsic_binding import pin
from regress.typed_story_scene_assembly import A,B

class Tests(unittest.TestCase):
    def test_two_actual_candidate_projections(self):
        with tempfile.TemporaryDirectory() as t:
            for idx,text in enumerate((A,B)):
                folder=Path(t)/str(idx);folder.mkdir();a=fixture_scope(text,folder);d=D.prepare(*a)
                p,pp,s,sp,n,npin=a[:6];rigs={i:x['rig'] for i,x in a[-1].items()}
                camera=C.scope(p,pp,s,sp,n,npin,{i:W.canon(x) for i,x in rigs.items()},[160,120]);args=[d,pin('drawing',D.KIND),camera,pin('camera',C.KIND),n,npin,p,pp,s,sp,rigs,a[8],{i:x['pack'] for i,x in a[-1].items()}]
                out=V.prepare(*args);self.assertFalse(out['provider_authorized']);self.assertFalse(out['chosen_exposures'])
                for rate,exp in d['clock']['export_frames'].items():
                    actual=[(r['native'],r['shot'],u['frame']) for r in out['guide_rows'] for u in r['export_uses'] if u['rate']==int(rate)]
                    self.assertEqual(actual,[(r['native'],r['shot'],r['frame']) for r in exp])
                for r in out['guide_rows']:
                    self.assertEqual({x['source_entity'] for x in r['actors']},set(rigs))
                    self.assertTrue(all(x['geometry']['chosen_view'] is None and x['geometry']['actual_visibility'] is None for x in r['actors']))
                for i,x in out['exposure_review'].items():
                    self.assertIsNone(x['chosen_drawn_ticks']);self.assertTrue(all(r['exposure_decision'] is None for r in x['base_24_grid_review_intervals']))
                for fault in ('scene','camera','native','part','state','export','rig','pose','visibility','promote'):
                    z=copy.deepcopy(args);who=next(iter(rigs))
                    if fault=='scene':z[2]['scene']='foreign'
                    elif fault=='camera':next(iter(z[2]['camera']['samples'].values()))[0]['i']+=1
                    elif fault=='native':z[4]['motion']['samples'][0]['actors'][who]['joints']['head'][0]+=.1
                    elif fault=='part':next(iter(z[0]['actors'][0]['asset_scope']['body'].values()))['socket']='foreign'
                    elif fault=='state':z[0]['actors'][0]['state']='foreign-wardrobe'
                    elif fault=='export':z[0]['clock']['export_frames']['60'].pop()
                    elif fault=='rig':z[10][who]['character']='foreign'
                    elif fault=='pose':z[0]['actors'][0]['pose_ticks'][0]['pose_sha256']='a'*64
                    elif fault=='visibility':z[2]['actual_visibility_verified']=True
                    elif fault=='promote':z[0]['provider_authorized']=True
                    with self.subTest(fault=fault):self.assertRaises(ValueError,V.prepare,*z)
    def test_exact_predecessor_replay_refuses_stale_or_failed(self):
        from contextlib import nullcontext
        for module,rules,key in ((D,('TSAW-01','TSAW-02'),'actor-drawing-work'),(C,('TSCW-01','TSCW-02'),'runtime-camera-world-candidate')):
            o=module.declaration('item');ctx=NS(root=ROOT,project={'stages':[dict(run=['{py}',module.WORKER,module.MODE],makes=[o])]});rec={'item':(Path('/tmp/inert.json'),{'draft':True})}
            good=[dict(rule=rules[0],verdict='PASS'),dict(rule=rules[1],verdict='NEEDS REVIEW')]
            with patch.object(V.MA,'stage_scope',return_value=nullcontext()) as scope,patch.object(module,'gate',return_value=good) as gate:
                V.replay(ctx,None,rec,'item',module,key,rules);scope.assert_called_once();gate.assert_called_once()
                gate.return_value=good[:1]
                with self.assertRaises(V.PC.Hold):V.replay(ctx,None,rec,'item',module,key,rules)
                gate.return_value=[dict(rule=rules[0],verdict='FAIL'),good[1]]
                with self.assertRaises(V.PC.Hold):V.replay(ctx,None,rec,'item',module,key,rules)
    def test_registered_ordinary_view_work_route(self):
        from studio import run as RUN,department_graph as DG,studio_app as APP,gateset as GS,policy as POL,lineage as LN,registry as REG
        self.assertEqual(RUN.SCENE_ACTOR_VIEW_WORK_MODE,V.MODE);self.assertEqual(POL.POLICY['gates'][V.KIND],{'actor-view-work':V.RULES})
        fn,code=GS.routed(V.KIND,'actor-view-work');self.assertIs(fn,V.gate);self.assertIn(V.WORKER,code);self.assertTrue(all((ROOT/f).is_file() for f in code))
        self.assertEqual(REG.SUITES['scene_actor_view_work'],'regress/scene_actor_view_work.py')
        for suffix in ('one','two'):
            o=V.declaration('actor-view-'+suffix);ids=['actor-'+suffix,'camera-'+suffix]
            d=dict(id='drawing',run=['{py}',D.WORKER,D.MODE],inputs=['a','b','c','d','e','f'],makes=[D.declaration(ids[0])],diagnostic=True)
            c=dict(id='camera',run=['{py}',C.WORKER,C.MODE],inputs=['a','b','c','d','e'],makes=[C.declaration(ids[1])],diagnostic=True)
            st=dict(id='view-'+suffix,needs=['drawing','camera'],run=['{py}',V.WORKER,V.MODE],inputs=ids,makes=[o],diagnostic=True)
            self.assertEqual(DG.declaration(V.MODE,st['id'],{'output_id':o['id']}),(V.WORKER,'animation',[o]))
            self.assertEqual(RUN.coordinator_mode(st),V.MODE);self.assertEqual(RUN.coordinator_execution(V.MODE),'in-process-metadata');self.assertTrue(RUN.media_stage(st));self.assertIn(V.MODE,RUN.PRIVATE_GATE_READ_MODES);self.assertIn(V.MODE,RUN.CODE_GUARD_MODES)
            self.assertEqual(V.MA.roster({'stages':[st]},[st['id']],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],V.MODE)
            self.assertTrue(RUN.actor_view_inputs(st,[d,c],ids))
            for wrong in (dict(d,run=['{py}','fake.py','anything']),dict(d,diagnostic=False),dict(d,makes=[C.declaration(ids[0])])):
                with self.assertRaises(ValueError):RUN.actor_view_inputs(st,[wrong,c],ids)
            with self.assertRaises(ValueError):RUN.actor_view_inputs(st,[d,c],ids[:1])
            for bad in (dict(st,diagnostic=False),dict(st,guard_inputs=['extra']),dict(st,inputs=ids[:1]),dict(st,inputs=ids[:1]*2)):
                with self.assertRaises(ValueError):RUN.coordinator_mode(bad)
            bad=dict(st,run=['{py}','other.py','anything']);self.assertTrue(RUN.media_stage(bad))
            with tempfile.TemporaryDirectory() as t:
                p=Path(t)/'project.json';forged=dict(bad,inputs=[],needs=[]);p.write_bytes(W.canon(dict(name='forged-view-work',stages=[forged])))
                with self.assertRaisesRegex(RUN.Invalid,'exact private diagnostic source-local actor view worker required'):RUN.load(p,Path(t)/'out')
            with patch.object(V.TREE,'selected_tree',side_effect=AssertionError('unexpected private read')) as read:
                with self.assertRaisesRegex(ValueError,'code-only'):RUN.coordinator_call(V.MODE,None,{'stages':[st]},ids,[],None,declared=o)
                with self.assertRaises(ValueError):RUN.coordinator_call(V.MODE,None,{'stages':[st]},ids,[],None,declared=o,approved_media=True)
                with self.assertRaisesRegex(ValueError,'actor view ancestry'):APP.verify_data_graph({'stages':[st]})
                read.assert_not_called()
            selected=[pin(ids[0],D.KIND),pin(ids[1],C.KIND)];guards=[pin('code:worker','code')];files={o['path']:dict(sha256='b'*64,bytes=20)}
            proof=dict(format=V.RULES,mode=V.MODE,diagnostic=True,output=dict(o,sha256='b'*64),selected=selected,guards=guards,provider_authorized=False,production_release=False)
            self.assertTrue(LN.scene_actor_view_work_matches(st,proof,files,selected,guards))
            for fault in ('draft','source','guard','provider','release','mode','path','foreign','guard-only'):
                b=copy.deepcopy(proof);q=copy.deepcopy(st)
                if fault=='draft':b['diagnostic']=False
                elif fault=='source':b['selected'][0]['sha256']='e'*64
                elif fault=='guard':b['guards']=[]
                elif fault=='provider':b['provider_authorized']=True
                elif fault=='release':b['production_release']=True
                elif fault=='mode':q['diagnostic']=False
                elif fault=='path':b['output']['path']='foreign.json'
                elif fault=='foreign':b['selected'][1]['kind']='camera'
                else:b['guards'].append(b['selected'].pop())
                self.assertFalse(LN.scene_actor_view_work_matches(q,b,files,selected,guards))
    def test_private_scope_refusal(self):
        self.assertTrue(V.roles([D.KIND,C.KIND]));self.assertFalse(V.roles([D.KIND,'camera']))
        with patch.object(V.MA,'active',side_effect=V.MA.Refused('no owner scope')),patch.object(V.PC,'exact') as read,patch.object(V.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=V.KIND,draft=True,version=1,fp='a'*64,sha256='b'*64)}}),id='x')
            self.assertEqual(V.gate(c)[0]['verdict'],'NEEDS REVIEW')
            with self.assertRaises(ValueError):V.stage_metadata(None,None,None,[],[],None,{},approved_media=True)
            read.assert_not_called();tree.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
