"""Draft-only seating procurement, source scoped; never force/source approval."""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from studio import run as RUN,department_graph as DG,department_work_roster as DW,production_contract as PC,plan_compilation as AP
from regress.department_work_roster import pair,profile
from regress.f6_seat_cycle import fixture
from motion import stage as ST
from plan import planner as PP,story,schema as X

class Tests(unittest.TestCase):
    def test_two_unrelated_nonseat_sources(self):
        for prop in (False,True):
            _,S,R,*_=pair(prop);P=AP.compile_semantics(S,R,{'fps':[24,48,60]});pr=profile(S,R,P['plan_sha256'],prop);pr['character_mode']='native-generated'
            q=DW.compile(S,R,P,pr,{})['scenes'][0];rows={r['role']:r for r in q['roles']}
            self.assertEqual(q['seat_force_scope']['status'],DW.SEAT_NO)
            for k in DW.SEAT_ROLES:
                r=rows[k];self.assertEqual(r['state'],DW.SEAT_NO);self.assertFalse(r['production_blocking']);self.assertEqual(r['unknown_prerequisites'],[]);self.assertEqual(r['next_action'],'NO_SEAT_WORK_ORDER')
                self.assertEqual(r['contract']['mode'],'diagnostic');self.assertTrue(r['contract']['optional'])
            self.assertTrue(all(not (DW.SEAT_ROLES&set(r['contract']['direct']+r['contract']['guard_direct'])) for r in rows.values() if r['contract']['mode']=='production'))
    def test_actual_two_source_seat_stages_and_missing_wrong_chair(self):
        with tempfile.TemporaryDirectory() as td:
            for k in (0,1):
                h=Path(td)/str(k);h.mkdir();P,L,rig,a,r=fixture(h,k);s=ST.from_plan(P,L)
                before=DW.seat_force_scope(P);self.assertEqual(before['status'],DW.SEAT_PENDING);self.assertIsNone(before['native_chair'])
                q=DW.seat_force_scope(P,s);self.assertEqual(q['status'],DW.SEAT_CYCLE);self.assertEqual(q['native_chair'],a['target']);self.assertEqual(q['native_actor'],a['actor']);self.assertFalse(q['measurement_authorized']);self.assertFalse(q['production_eligible'])
                bad=copy.deepcopy(s);bad['supported_posture']['binding']['chair']='foreign'
                with self.assertRaises((ValueError,StopIteration,KeyError)):DW.seat_force_scope(P,bad)
                bad=copy.deepcopy(s);bad.pop('supported_posture')
                with self.assertRaises(ValueError):DW.seat_force_scope(P,bad)
                bad=copy.deepcopy(s);bad['source']['plan_sha256']='0'*64
                with self.assertRaises(ValueError):DW.seat_force_scope(P,bad)
            # An actual source planner preserves the extra actor; it cannot
            # imply a coupled chair, substitute rig or erase background cast.
            p=PP.make(story.text_source('A guard waits by a stool in a corridor. A clerk waits in the corridor. The guard sits down on the stool. The guard rises.','typed story'),delivery_rates=(24,48,60))
            self.assertGreater(len(p['characters']),1);self.assertTrue(any(x['verb']=='sit' for x in p['reader']['events']))
            self.assertEqual(DW.seat_force_scope(p)['status'],DW.SEAT_UNSUPPORTED)
    def test_exact_legacy_graph_shapes_and_draft_receipts(self):
        q=PC.requirements('typed-text','wordless',['guard'],[24],character_mode='native-generated')
        for k in DW.SEAT_ROLES:self.assertEqual(q[k].mode,'diagnostic');self.assertTrue(q[k].optional)
        for k in ('seat-cycle-proof','seat-cycle-force-work-order'):
            self.assertIn('seat-diagnostic-stage',q[k].direct);self.assertIn('seat-diagnostic-motion',q[k].direct)
            self.assertNotIn('stage',q[k].direct);self.assertNotIn('motion',q[k].direct)
        # Exact DG generated declarations, never a worker invocation.
        sem=dict(plan='plan-2',layout='metric-layout',stage='stage',motion='motion',rig='skeleton',model='data',proof='seat-cycle-proof')
        def selected(names):return {i:(i+'-stage',dict(id=i,kind=sem[i])) for i in names.split()}
        for k,names,cmd in (
            ('seat-diagnostic-stage','plan layout',['{py}','motion/worker.py','--inputs','{inputs}','--mode','stage','--plan','plan','--layout','layout','--output','{stage}/job','--diagnostic']),
            ('seat-diagnostic-motion','plan layout stage rig model',['{py}','motion/worker.py','--inputs','{inputs}','--mode','motion','--plan','plan','--layout','layout','--output','{stage}/job','--diagnostic','--stage','stage','--model','model','--skeleton','logical=rig']),
            ('seat-cycle-proof','plan layout stage motion rig model',['{py}','motion/seat_cycle_record.py','--inputs','{inputs}','--output','{stage}/job','--diagnostic']),
            ('seat-cycle-force-work-order','plan layout stage motion rig model proof',['{py}','motion/seat_cycle_force_work.py','seat-cycle-force-work-order'])):
            params={'output_id':'job'}
            if k=='seat-diagnostic-motion':params['rig_bindings']={'logical':'rig'}
            w,dept,o=DG.declaration(k,'job-stage',params);st=dict(id='job-stage',department=dept,makes=o,run=cmd,diagnostic=True)
            a=selected(names);self.assertTrue(PC.seat_diagnostic_shape(k,st,a),k)
            self.assertFalse(PC.seat_diagnostic_shape(k,dict(st,diagnostic=False),a),k)
            self.assertFalse(PC.seat_diagnostic_shape(k,dict(st,run=cmd+['foreign']),a),k)
            if 'rig' in a:
                bad=dict(a);bad.pop('rig');self.assertFalse(PC.seat_diagnostic_shape(k,st,bad),k)
            if len(o)>1:
                self.assertEqual(o[1]['kind'],'report')
                bad=copy.deepcopy(st);bad['makes'][1]['id']='guest';self.assertFalse(PC.seat_diagnostic_shape(k,bad,a),k)
if __name__=='__main__':unittest.main(verbosity=2)
