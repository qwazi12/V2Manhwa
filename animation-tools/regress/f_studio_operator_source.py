"""Exact front-door data-only coordinator declarations and manual operator
dispatch. No signing, source reads, providers, media or stage execution."""
import sys,unittest
from unittest.mock import patch
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio')]
from studio import studio_app as APP,department_graph as DG,run as RUN,design_owner_work_order as DOW,reader_commit_reveal as RC

class Tests(unittest.TestCase):
    def test_two_source_roles_and_closed_desk_modes(self):
        # Source-only chapter/profile and ordinary story/profile use the
        # same closed roster coordinator with different required role counts.
        for i,ids in (('chapter-roster',['joined-chapter','profile']),('original-roster',['source','reading','plan','profile'])):
            worker,_,outs=DG.declaration(RUN.DEPARTMENT_ROSTER_MODE,i,dict(output_id=i))
            stage=dict(id=i,run=['{py}',worker,RUN.DEPARTMENT_ROSTER_MODE],inputs=ids,makes=outs,diagnostic=True)
            self.assertEqual(RUN.coordinator_mode(stage),RUN.DEPARTMENT_ROSTER_MODE)
            self.assertFalse(RUN.media_stage(stage))
            self.assertTrue(APP.verify_data_graph({'stages':[stage]}))
            for bad in (dict(stage,diagnostic=False),dict(stage,inputs=ids[:-1]),dict(stage,makes=[dict(outs[0],path='foreign.json')])):
                with self.assertRaises(APP.Held):APP.verify_data_graph({'stages':[bad]})
        # Exact addressed protocol declarations are metadata-only, no
        # provider invocation, disclosure or actual signature by this test.
        for mode,n in ((RC.COMMIT_SET,3),(RC.REVEAL_SET,5),(RC.REGISTER_KIND,1),(RC.COMPARISON_KIND,1)):
            out=dict(id=mode,kind=mode,path=RC.PATHS[mode]);s=dict(id=mode,run=['{py}',RUN.READER_PROTOCOL_WORKER,mode],inputs=[f'source-{i}' for i in range(n)],makes=[out])
            self.assertEqual(RUN.coordinator_mode(s),mode);self.assertFalse(RUN.media_stage(s));self.assertTrue(APP.verify_data_graph({'stages':[s]}))
            with self.assertRaises(APP.Held):APP.verify_data_graph({'stages':[dict(s,diagnostic=True)]})
    def test_exact_source_wave_data_only_operator(self):
        for name,folder in [('hand-wave-proof','hand-wave'),('hand-wave-proof','hand-wave-proof'),('other-wave','other-wave')]:
            s=dict(id=name,diagnostic=True,run=['{py}','motion/hand_wave_record.py','--inputs','{inputs}','--output','{stage}/'+folder,'--diagnostic'],makes=[dict(id=name,kind='hand-wave-proof',path=folder+'/proof.json')])
            self.assertTrue(APP.verify_data_graph({'stages':[s]}))
            for bad in (dict(s,diagnostic=False),dict(s,run=s['run'][:-1]),dict(s,run=s['run'][:-2]+['{stage}/../other','--diagnostic']),dict(s,makes=[dict(s['makes'][0],kind='film')])):
                with self.assertRaises(APP.Held):APP.verify_data_graph({'stages':[bad]})
    def test_manual_design_owner_cli_exact_forward(self):
        # The actual handler, not the app, is solely responsible for
        # explicit independent request/owner decision pins and signing.
        # This test dispatches only and does not supply any real owner key.
        base=['--project','fixture.json','--project-sha256','a'*64,'--manifest','manifest.json','--manifest-sha256','b'*64,'--artifact','design']
        for mode in ('request','decision-template','submit'):
            args=[mode,*base]
            if mode!='request':args+=['--request','request.json','--request-sha256','c'*64]
            if mode=='submit':args+=['--decision','decision.json','--decision-sha256','d'*64,'--owner-principal','test-only','--owner-key','/nonexistent']
            with patch.object(DOW,'main',return_value=3) as handler:
                self.assertEqual(APP.main(['design-owner-review',*args]),3);handler.assert_called_once_with(args)
    def test_manual_independent_design_cli_exact_forward(self):
        from studio import design_independent_review_work_order as DIW
        base=['--project','fixture.json','--project-sha256','a'*64,'--manifest','manifest.json','--manifest-sha256','b'*64,'--artifact','design','--media-authorization','scope.json','--media-authorization-sha256','c'*64]
        for phase in ('packet','observation'):
            for mode in ('request','decision-template','submit'):
                args=[mode,'--phase',phase,*base]
                if mode!='request':args+=['--request','request.json','--request-sha256','d'*64,'--submission','submission.json','--submission-sha256','e'*64]
                if mode=='submit':args+=['--decision','decision.json','--decision-sha256','f'*64,'--reviewer-principal','test-only','--reviewer-key','/nonexistent']
                with patch.object(DIW,'main',return_value=3) as handler:
                    self.assertEqual(APP.main(['design-independent-review',*args]),3);handler.assert_called_once_with(args)
if __name__=='__main__':unittest.main(verbosity=2)
