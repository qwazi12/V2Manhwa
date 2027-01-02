"""Unsigned story continuations must stop before reopening any source.

All files are temporary text or JSON. A declaration does not run its worker.
"""
import contextlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_story_advance as public, typed_design_requests as design
from studio import typed_actor_requests as actors

APP,F,T = public.APP,public.F,public.T
TR,R = T.TR,T.RUN


class Tests(unittest.TestCase):
    def chapter(self,*args):
        # Enter the real chapter entry and RUN.run. Even an exchange with a
        # correctly pinned JSON envelope must stop before private graph load.
        stdout,stderr = io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):
            code = APP.main(['advance-chapter',*args])
        self.assertEqual(code,3,stderr.getvalue())
        report = json.loads(stdout.getvalue())
        self.assertEqual(report['runner_exit'],3)
        self.assertIsNone(report['continuation'])
        self.assertFalse(report['production_ready'] or report['release_authorized'])
        self.assertTrue(report['release']['blocked'])
        self.assertFalse(report['release']['source_authorised'])
        problem, = report['release']['problems']
        self.assertEqual(problem['code'],'MEDIA_AUTHORITY_BLOCKED')

    def test_first_private_return_and_unsigned_review(self):
        home,spec = public.fixture(self)
        entry = F.ref(home,'entry.json',spec)
        setup = public.Tests.command(self,entry)
        ref = setup['project']
        base = F.load(ref)
        scope = actors.runtime_scope(base,home)
        self.assertEqual(len(scope['cast']),1)
        self.assertFalse(T.MA.ordinary_scene_stages(base))
        jobs = design.design_document(base,home,scope)
        ids,owners,_ = TR._selection(base,TR._graph(base,home))
        groups = TR._groups(base,jobs,ids,owners)
        first = TR._extend(base,home,groups[TR.SOURCE])
        self.assertTrue(T._append_only(base,first))
        self.assertTrue(TR.applies(first))
        self.assertEqual({R.coordinator_mode(s) for s in first['stages'][len(base['stages']):]},
                         {TR.DR.SOURCE_KIND})
        # Dispatch must select the shared design boundary, where a missing
        # manifest cannot be replaced by a saved graph or reported stages.
        held = T.CA.after_run(None,first,home,None,None,[])
        self.assertIn('full-cast design receipts',held['holds'][0]['reason'])
        self.assertEqual((held['status'],held['next_project']),('HELD',None))
        self.assertFalse(held['executed_next_graph'] or held['release_authorized'])

        out = home/'registered-output'
        out.mkdir()
        auth = F.ref(home,'empty-authorization.json',{})
        review = F.ref(home,'unsigned-review.json',dict(proof={},reply=None))
        auth_args = ['--authorization',auth['path'],'--authorization-sha256',auth['sha256']]
        review_args = ['--review-request',review['path'],'--review-request-sha256',review['sha256']]
        report = ['--report-sha256',setup['report']['sha256']]
        def save(doc):
            child = T.CA.store_next(ref['path'],doc,ref['sha256'])
            return ['--project',child['path'],'--project-sha256',child['sha256'],'--out',str(out)]

        args = save(first)
        review_path = Path(review['path'])
        review_path.unlink()  # a refused command cannot even require the file to exist
        with patch.object(T,'_entry',side_effect=AssertionError('story reopened before authority')), \
             patch.object(R,'load',side_effect=AssertionError('private graph loaded before authority')), \
             patch.object(R,'_run',side_effect=AssertionError('unexpected production dispatch')):
            denied = public.Tests.command(self,entry,*report,*args)
            self.assertIn('Fresh exact owner authorization',denied['reason'])
            denied = public.Tests.command(self,entry,*report,*args,*auth_args)
            self.assertNotIn('project',denied)
            self.assertNotIn('continuation',denied)
            self.assertRegex(denied['reason'].lower(),r'owner|authori[sz]|signed')
            self.chapter(*args,*auth_args)
            self.chapter(*args,*auth_args,*review_args)
            self.chapter('--project',ref['path'],'--project-sha256',ref['sha256'],
                         '--out',str(out),*auth_args,*review_args)
            # Review and retake are exclusive, even for an existing project.
            conflict = public.Tests.command(self,entry,*report,*args,*auth_args,*review_args,
                '--retake-request',review['path'],'--retake-request-sha256',review['sha256'])
            self.assertIn('Retakes require',conflict['reason'])

            # Isolate each review worker from the preceding design fence.
            # A pending stage shell and an unsigned envelope must not read
            # the selected work, run a reviewer or advance the project.
            for mode in (R.GLOBAL_VISUAL_MODES[2],R.GLOBAL_FINAL_PLAYBACK_MODES[0]):
                for rate in (24,48,60):
                    with self.subTest(mode=mode,rate=rate):
                        sid = 'pending-'+str(rate)
                        worker,dept,outputs = TR.DG.declaration(mode,sid,dict(output_id=sid,fps=rate))
                        inputs = ['admission','work','target']
                        stage = dict(id=sid,department=dept,needs=inputs,inputs=inputs,guard_inputs=[],
                                     run=['{py}',worker,mode],makes=outputs,retries=0)
                        self.assertEqual(R.coordinator_mode(stage),mode)
                        pending = save(dict(base,stages=[*base['stages'],stage]))
                        self.chapter(*pending,*auth_args,*review_args)
                        refused = public.Tests.command(self,entry,*report,*pending,*auth_args)
                        self.assertNotIn('project',refused)
                        self.assertIn('signed owner scope',refused['reason'])
                        bad = public.Tests.command(self,entry,*report,*pending,*auth_args,*review_args)
                        self.assertIn('signed owner scope',bad['reason'])
        self.assertEqual(list(out.iterdir()),[])
        self.assertEqual(T.PC.sha(Path(ref['path']).read_bytes()),ref['sha256'])
        alternate = F.ref(home,'different.json',APP.FACTORY.canon(dict(base,name='another')))
        Path(ref['path']).unlink()
        refused = public.Tests.command(self,entry,*report,'--project',alternate['path'],
                                       '--project-sha256',alternate['sha256'])
        self.assertIn('Missing saved setup',refused['reason'])
        self.assertFalse(Path(ref['path']).exists())


if __name__=='__main__':
    unittest.main(verbosity=2)
