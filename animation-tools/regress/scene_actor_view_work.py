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
    def test_private_scope_refusal(self):
        self.assertTrue(V.roles([D.KIND,C.KIND]));self.assertFalse(V.roles([D.KIND,'camera']))
        with patch.object(V.MA,'active',side_effect=V.MA.Refused('no owner scope')),patch.object(V.PC,'exact') as read,patch.object(V.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=V.KIND,draft=True,version=1,fp='a'*64,sha256='b'*64)}}),id='x')
            self.assertEqual(V.gate(c)[0]['verdict'],'NEEDS REVIEW')
            with self.assertRaises(ValueError):V.stage_metadata(None,None,None,[],[],None,{},approved_media=True)
            read.assert_not_called();tree.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
