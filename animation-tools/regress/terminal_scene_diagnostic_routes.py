"""Closed diagnostic route metadata; no files of production media."""
import sys,unittest,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import run as RUN,policy as PL,gateset as GS,production_contract as PC
from studio import department_graph as DG
from plan import story_scene_record as TSA,story_scene_jobs_record as TSJ,story_scene_join_record as TSC
from world import finite_fracture as FF
from motion import terminal_route as TR
class Tests(unittest.TestCase):
    def test_typed_scene_and_environment_routes(self):
        for mod,n,g in ((TSA,2,'typed-story-scenes'),(TSJ,1,TSJ.KIND),(TSC,1,TSC.KIND),(FF,5,'finite-fracture')):
            w,d,m=DG.declaration(mod.KIND,'s',{'output_id':'scope'})
            self.assertEqual((w,m),(mod.WORKER,[mod.declaration('scope')]))
            st=dict(run=['{py}',w,mod.KIND],makes=m,inputs=[str(i) for i in range(n)],diagnostic=True)
            self.assertEqual(RUN.coordinator_mode(st),mod.KIND)
            self.assertNotIn(mod.KIND,RUN.MEDIA_MODES)
            self.assertEqual(PL.POLICY['gates'][mod.KIND][g],mod.RULES)
            self.assertEqual(GS.ROUTES[mod.KIND][g][0],mod.gate)
            with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,diagnostic=False))
    def test_terminal_diagnostic_route_and_production_guards(self):
        w,d,m=DG.declaration('terminal-diagnostic-stage','s',{'output_id':'metric'})
        self.assertEqual((w,d),('motion/worker.py','layout'));self.assertEqual([i['kind'] for i in m],['stage','report'])
        for k,fn,gate in ((TR.PROPOSAL,TR.proposal_gate,'terminal-proposal'),(TR.PROOF,TR.proof_gate,'terminal-proof')):
            w,d,m=DG.declaration(k,'s',{'output_id':'terminal'})
            self.assertEqual((w,d),('motion/terminal_route.py','motion'))
            self.assertEqual(GS.ROUTES[k][gate][0],fn);self.assertNotIn(k,RUN.MEDIA_MODES)
        for source in ('typed-text','chapter-package'):
            q=PC.requirements(source,'wordless',['first','second'],[24,48,60],character_mode='native-generated')
            self.assertIn('swept-body-source-documents',q['motion'].guard_direct)
            self.assertEqual(q[TR.PROPOSAL].mode,'diagnostic');self.assertEqual(q[TR.PROOF].mode,'diagnostic')
            self.assertNotIn(TR.PROOF,q['motion'].direct)
            self.assertIn('terminal-diagnostic-stage',q[TR.PROPOSAL].direct)
            self.assertEqual(FF.KIND in q,True)
            self.assertEqual(TSC.KIND in q,source=='typed-text')
    def test_actual_graph_extension_closed_diagnostic_commands(self):
        with tempfile.TemporaryDirectory() as t:
            home=Path(t).resolve();p={'name':'metadata-only-native','fps':[24,48,60],'stages':[]}
            for i,k in [('plan','plan-2'),('layout','metric-layout'),('stage','stage'),('motion','motion'),('rig','skeleton')]:
                p['stages'].append(dict(id=i,department='motion',needs=[],run=['{py}','motion/worker.py','{inputs}','{stage}'],makes=[dict(id=i,kind=k,path=i+'.json')],diagnostic=True))
            p['stages'].append(dict(id='model',department='motion',files=[str(home/'model.json')],kind='data'))
            q=dict(id='proof',mode='grounded-turn-proof',needs=['plan','layout','stage','motion','rig','model'],inputs=['plan','layout','stage','motion','rig','src:model.json'],params={'output_id':'proof'})
            terminal=dict(id='terminal-stage',mode='terminal-diagnostic-stage',needs=['plan','layout'],inputs=['plan','layout'],params={'output_id':'metric'})
            z=DG.extend(p,[q,terminal],home)['project'];a,b=z['stages'][-2:]
            self.assertEqual(a['run'],['{py}','motion/grounded_turn_record.py','--inputs','{inputs}','--output','{stage}/proof','--diagnostic']);self.assertTrue(a['diagnostic'])
            self.assertIsNone(RUN.coordinator_mode(a));self.assertTrue(b['diagnostic']);self.assertEqual([x['kind'] for x in b['makes']],['stage','report'])
            with self.assertRaises(ValueError):DG.extend(p,[dict(q,inputs=['plan','layout','stage','motion','src:model.json'])],home)
    def test_seat_work_actual_diagnostic_graph_and_report_siblings(self):
        from motion import seat_cycle_force_work as SFW
        with tempfile.TemporaryDirectory() as t:
            home=Path(t).resolve();p={'name':'metadata-seat-source','fps':[24,48,60],'stages':[]}
            for i,k in [('plan','plan-2'),('layout','metric-layout'),('rig','skeleton')]:
                p['stages'].append(dict(id=i,department='motion',needs=[],run=['{py}','motion/worker.py','{inputs}','{stage}'],makes=[dict(id=i,kind=k,path=i+'/'+i+'.json')],diagnostic=True))
            p['stages'].append(dict(id='model',department='motion',files=[str(home/'model.json')],kind='data'))
            stage=dict(id='stage',mode='seat-diagnostic-stage',needs=['plan','layout'],inputs=['plan','layout'],params={'output_id':'stage'})
            motion=dict(id='motion',mode='seat-diagnostic-motion',needs=['plan','layout','stage','rig','model'],inputs=['plan','layout','stage','rig','src:model.json'],params={'output_id':'motion','rig_bindings':{'r1':'rig'}})
            base=DG.extend(p,[stage,motion],home)['project'];self.assertTrue(all(s['diagnostic'] for s in base['stages'][-2:]));self.assertIn('r1=rig',base['stages'][-1]['run'])
            with self.assertRaises(ValueError):DG.extend(p,[stage,dict(motion,params={'output_id':'motion','rig_bindings':{'r1':'foreign'}})],home)
            src=['plan','layout','stage','motion','rig','src:model.json'];deps=['plan','layout','stage','motion','rig','model']
            proof=dict(id='seat-proof',mode='seat-cycle-proof',needs=deps,inputs=src,params={'output_id':'seat-proof'})
            work=dict(id='seat-force',mode=SFW.KIND,needs=deps+['seat-proof'],inputs=src+['seat-proof'],params={'output_id':'seat-force'})
            z=DG.extend(base,[proof,work],home)['project'];a,b=z['stages'][-2:]
            self.assertTrue(a['diagnostic']);self.assertNotIn('guard_inputs',a);self.assertIsNone(RUN.coordinator_mode(a))
            self.assertTrue(b['diagnostic']);self.assertEqual(RUN.coordinator_mode(b),SFW.KIND);self.assertEqual(b['guard_inputs'],['motion-receipt','stage-receipt'])
            with self.assertRaises(ValueError):DG.extend(base,[proof,dict(work,inputs=[i for i in work['inputs'] if i!='rig'])],home)
            self.assertEqual(PL.POLICY['gates'][SFW.KIND][SFW.GATE],SFW.RULES);self.assertEqual(GS.ROUTES[SFW.KIND][SFW.GATE][0],SFW.gate)
if __name__=='__main__':unittest.main()
