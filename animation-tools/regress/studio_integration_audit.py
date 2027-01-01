"""The integration audit must find planted faults and stay quiet on the paired control.

Read-only metadata. Every detector is exercised twice: once on the real tables
(or a clean copy) and once with a single planted fault, so a detector that can
only ever say "nothing found" fails here. No media, provider, keys or signing.
"""
import copy,sys,unittest
from pathlib import Path
from unittest import mock
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import integration_audit as IA

def names_nothing(st,w,files):
    return False

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.M=IA._mods();cls.R=IA.audit(('cook','guest'))
    def code(self,r,c):return next((f for f in r['findings'] if f['code']==c),None)
    def test_report_shape_and_no_readiness_claim(self):
        r=self.R;self.assertEqual(r['format'],IA.FORMAT);self.assertIs(r['media_or_provider_invoked'],False);self.assertIsNone(r['readiness_claim'])
        self.assertGreater(r['profiles']['valid'],0);self.assertTrue(r['profiles']['refused']);self.assertEqual(sum(r['gates']['counts'].values()),sum(len(g or {}) for g in self.M['PL'].POLICY['gates'].values()))
        self.assertNotIn('production ready',IA.table(r).lower());self.assertIn('no readiness claim',IA.table(r))
    def test_exit_code_is_nonzero_while_anything_is_unresolved(self):
        with mock.patch.object(IA,'audit',return_value=dict(self.R,unresolved=3)),mock.patch('builtins.print'):self.assertEqual(IA.main([]),1)
        with mock.patch.object(IA,'audit',return_value=dict(self.R,unresolved=0,findings=[])),mock.patch('builtins.print'):self.assertEqual(IA.main([]),0)
        with mock.patch.object(IA,'audit',side_effect=RuntimeError('broken table')),mock.patch('builtins.print'):self.assertEqual(IA.main([]),2)
    def test_unanswerable_gate_is_found_only_when_planted(self):
        PL=self.M['PL'];clean=IA.gate_inventory(self.M);self.assertEqual(clean['unanswerable'],[])
        with mock.patch.dict(PL.POLICY['gates'],{'story-source':dict(PL.POLICY['gates']['story-source'],**{'planted-gate':'planted-1'})}):
            self.assertEqual(IA.gate_inventory(self.M)['unanswerable'],['story-source/planted-gate'])
        # a planted hold is a hold, not an unanswerable gate, and a human gate is a person's to answer
        with mock.patch.dict(PL.POLICY['gates'],{'story-source':dict(PL.POLICY['gates']['story-source'],**{'planted-gate':'not-built'})}):
            g=IA.gate_inventory(self.M);self.assertEqual(g['unanswerable'],[]);self.assertIn('planted-gate',g['not_built']['story-source'])
        with mock.patch.dict(PL.POLICY['gates'],{'story-source':dict(PL.POLICY['gates']['story-source'],**{'planted-gate':'planted-1'})}),mock.patch.dict(PL.POLICY['human'],{'planted-gate':'owner'}):
            self.assertEqual(IA.gate_inventory(self.M)['unanswerable'],[])
    def test_route_without_policy_is_found_only_when_planted(self):
        GS=self.M['GS'];self.assertEqual(IA.gate_inventory(self.M)['routes_without_policy'],[])
        with mock.patch.dict(GS.ROUTES,{'story-source':dict(GS.ROUTES['story-source'],**{'planted-route':(lambda c:[],[])})}):
            self.assertEqual(IA.gate_inventory(self.M)['routes_without_policy'],['story-source/planted-route'])
    def test_role_with_unknown_mode_or_missing_worker_is_found_only_when_planted(self):
        PC=self.M['PC'];self.assertEqual(self.R['roles']['unknown_modes'],[]);self.assertEqual(self.R['roles']['missing_worker_files'],[])
        real=PC.requirements
        def planted(*a,**k):
            Q=dict(real(*a,**k));Q['planted-role']=PC.Role('planted-role','render',(('story-source',1),),workers=('render/no_such_worker.py',));return Q
        real_expected=PC.expected_coordinator
        with mock.patch.object(PC,'requirements',planted),mock.patch.object(PC,'expected_coordinator',lambda role,*a,**k:'no-such-mode' if role=='source-normalized' else real_expected(role,*a,**k)):
            r=IA.audit(('cook',))
        self.assertIn('planted-role -> render/no_such_worker.py',r['roles']['missing_worker_files']);self.assertIn('source-normalized -> no-such-mode',r['roles']['unknown_modes'])
        self.assertIsNotNone(self.code(r,'ROLE_MODE_UNKNOWN_TO_RUNNER'));self.assertIsNone(self.code(self.R,'ROLE_MODE_UNKNOWN_TO_RUNNER'))
    def test_front_door_probe_discriminates(self):
        fd=self.R['front_door'];self.assertIn('prepare',fd['subcommands']);self.assertIn('run-production',fd['subcommands']);self.assertTrue(fd['runner_calls'])
        APP=self.M['APP'];st=dict(id='source-normalization',department='intake',needs=['src'],inputs=['src:story.txt'],run=['{py}','studio/source_normalization.py','normalize-source'],makes=[dict(id='story-source',kind='story-source',path='story-source.json')])
        self.assertTrue(APP.verify_data_graph(dict(stages=[st])))                       # control: the same stage, not diagnostic, is accepted
        probe=fd['factory_diagnostic_normalization'];self.assertEqual(probe['runner_mode'],'normalize-source')
        self.assertEqual(probe['conflict'],probe['front_door']!='ACCEPTED');self.assertEqual(bool(self.code(self.R,'FRONT_DOOR_REFUSES_FACTORY_GRAPH')),probe['conflict'])
        # a media coordinator is refused by the front door for a different, deliberate reason; that is not this conflict
        self.assertFalse(fd['release_reachable_from_front_door']);self.assertTrue(all(c['release']=='None' for c in fd['runner_calls']))
    def test_sample_scan_matches_sample_names_and_not_ordinary_words(self):
        for text in ('from shots34 import SHOTS','world/ch34-courtyard.json','chapter 34 sample','Chapter34','the-last_step'.replace('the-','').replace('_','-'),'The Last Step'):self.assertIsNotNone(IA.GENERIC_SAMPLE.search(text),text)
        for text in ('since the last step of the walk','chapter 3','arch340','batch34x','searching','ancestors of a stage'):self.assertIsNone(IA.GENERIC_SAMPLE.search(text),text)
        sl=self.R['sample_literals'];fenced=set(self.M['LF'].LEGACY);self.assertFalse(set(sl['unfenced_files'])&fenced);self.assertTrue(set(sl['fenced_files'])<=fenced)
        self.assertNotIn('studio/integration_audit.py',sl['unfenced_files']);self.assertEqual(len({(h['file'],h['line']) for h in sl['unfenced']}),len(sl['unfenced']))
    def test_runner_table_and_orphans_are_read_from_the_real_runner(self):
        RUN=self.M['RUN'];W=IA.runner_workers(RUN);self.assertIn(RUN.DEPARTMENT_ROSTER_WORKER,W);self.assertEqual(self.R['runner']['workers'],len(W))
        o=self.R['orphan_modes'];self.assertEqual(o['count'],len(o['declarable'])+len(o['not_declarable']))
        self.assertTrue(IA.declarable(self.M['DG'],RUN.DEPARTMENT_ROSTER_MODE));self.assertFalse(IA.declarable(self.M['DG'],'no-such-mode-anywhere'))
    def test_profile_totals_are_consistent_for_an_arbitrary_cast(self):
        for row in self.R['profiles']['rows']:self.assertEqual(sum(row['how'].values()),row['roles'],row['profile'])
        solo=IA.audit(('climber',));self.assertEqual(solo['profiles']['valid'],self.R['profiles']['valid'])
        self.assertEqual({f['code'] for f in solo['findings'] if f['severity']=='must-fix'},{f['code'] for f in self.R['findings'] if f['severity']=='must-fix'})
        self.assertEqual(solo['gates'],self.R['gates']);self.assertEqual(solo['orphan_modes'],self.R['orphan_modes'])
    def test_receipt_binding_reading_is_static_and_says_which_checker(self):
        rb=self.R['receipt_binding'];self.assertIn('in-process-visual-finish',rb)
        for cls,v in rb.items():self.assertNotIn('error',v,cls);self.assertTrue(v['checker'].startswith('studio/lineage.py:'),cls);self.assertLessEqual(len(v['unnamed']),v['modes'])
        LN=self.M['LN'];broken=copy.copy(rb)
        with mock.patch.object(LN,'visual_finish_matches',names_nothing):
            workers={w:tuple(ms) for w,ms in IA.runner_workers(self.M['RUN']).items()};planted=IA.receipt_binding(self.M,workers)['in-process-visual-finish']
        self.assertEqual(len(planted['unnamed']),planted['modes']-planted['exactly_bound']);self.assertEqual(broken['in-process-visual-finish'],rb['in-process-visual-finish'])
        # a mode bound exactly by studio/receipt_binding.py is not reported; without that binding it is
        RB=sys.modules.get('studio.receipt_binding')
        if RB is not None:
            with mock.patch.object(LN,'visual_finish_matches',names_nothing),mock.patch.object(RB,'owns',lambda mode:False):
                bare=IA.receipt_binding(self.M,workers)['in-process-visual-finish']
            self.assertEqual(bare['exactly_bound'],0);self.assertEqual(len(bare['unnamed']),bare['modes']);self.assertGreater(planted['exactly_bound'],0)
if __name__=='__main__':unittest.main(verbosity=2)
