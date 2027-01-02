"""Project inert runner rows into both command responses. No runner or grant."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from studio import typed_story_advance as T

AE,PC = T.AE,T.PC
PRIVATE = 'private-detail-must-not-appear'


class Tests(unittest.TestCase):
    def setUp(self):
        self.project = dict(stages=[dict(id='inputs'),dict(id='drawing',department='art'),
                                    dict(id='join',department='finish')])
        self.raw = PC.canon(self.project)
        self.rows = [dict(stage='inputs',state='REGISTERED'),
                     dict(stage='drawing',state='FAILED',department=PRIVATE,why=[PRIVATE],attempts=99),
                     dict(stage='join',state='BLOCKED',makes=[PRIVATE])]
        self.release = dict(blocked=True,source_authorised=False,problems=[
            dict(code='NEEDS REVIEW',gate='playback',artifact=PRIVATE,detail=PRIVATE),
            dict(code=PRIVATE,gate=PRIVATE,artifact=PRIVATE,detail=PRIVATE)])
        self.failed = [dict(stage='drawing',department='art',state='FAILED'),
                       dict(stage='join',department='finish',state='BLOCKED')]

    def report(self,step,code=1):
        rep = dict(stages=self.rows,chapter_continuation=step,release=self.release,
                   files={PRIVATE:{}},invalid=[PRIVATE])
        return AE._report(self.raw,PC.sha(self.raw),rep,code)

    def observe(self,step,*,review=False,code=1):
        entry = self.report(step,code)
        story = T._private_result(None,self.project,self.project,{},entry,() if review else None)
        self.assertEqual(story['status'],'HELD')
        self.assertFalse(story['executed_next_graph'] or story['provider_authorized'])
        self.assertTrue(entry['release']['blocked'])
        self.assertFalse(entry['release']['source_authorised'])
        self.assertEqual(story['problems'],entry['release']['problems'])
        self.assertEqual(story['blocked_stages'],entry['blocked_stages'])
        for row in (entry,story):
            self.assertFalse(row['production_ready'] or row['release_authorized'])
            self.assertEqual(row['runner_exit'],code)
            self.assertNotIn(PRIVATE,json.dumps(row))
        return story

    def test_stages_and_problems_visible_with_and_without_a_continuation(self):
        for step in (None,T.CA.held('Separate evidence required.')):
            story = self.observe(step)
            self.assertEqual(story['blocked_stages'],self.failed)
            self.assertEqual(story.get('continuation'),step)
            self.assertEqual(story['problems'],[dict(code='NEEDS REVIEW',gate='playback'),
                                                dict(code='OTHER_GATE_PROBLEM',gate='OTHER_GATE')])

    def test_review_retains_holds_and_rejects_authority(self):
        step = dict(status='HELD',review=dict(status='RETAKE_REQUIRED'),execution_authorized=False,
                    production_ready=False,release_authorized=False,provider_authorized=False)
        story = self.observe(step,review=True)
        self.assertEqual(story['blocked_stages'],self.failed)
        self.assertEqual(story['continuation'],step)
        self.rows = []
        self.release['problems'] = []
        story = self.observe(step,review=True,code=3)
        self.assertEqual((story['blocked_stages'],story['problems']),([],[]))
        for key in ('provider_authorized','release_authorized','production_ready','execution_authorized'):
            with self.assertRaises(ValueError):
                self.observe(dict(step,**{key:True}),review=True,code=3)
        with self.assertRaises(ValueError):
            self.observe(dict(step,next_project={'path':'unexpected'}),review=True,code=3)
        self.release['problems'] = [dict(code='MEDIA_AUTHORITY_BLOCKED',detail=PRIVATE)]
        self.assertEqual(self.observe(None,review=True,code=3)['problems'],
                         [dict(code='MEDIA_AUTHORITY_BLOCKED',gate=None)])

    def test_no_successor_from_failed_or_blocked_stage_even_with_hold_exit(self):
        step = dict(T.CA.held('Inconsistent proposal.'),next_project=dict(path=PRIVATE))
        for state in ('FAILED','BLOCKED'):
            self.rows = [dict(stage='drawing',state=state)]
            story = self.observe(step,code=3)
            self.assertIsNone(story.get('continuation'))
            self.assertEqual(story['blocked_stages'],[dict(stage='drawing',department='art',state=state)])
            with self.assertRaisesRegex(ValueError,'failed run'):
                T._finish(None,self.project,self.project,{},3,step,story['blocked_stages'])
        self.rows = [dict(stage='inputs',state='CURRENT')]
        self.assertIsNone(self.observe(step,code=1).get('continuation'))
        self.release['source_authorised'] = True
        self.assertIsNone(self.report(step,code=3)['continuation'])
        self.rows.extend([dict(stage='drawing',state='CURRENT'),dict(stage='join',state='RAN')])
        self.assertEqual(self.report(step,code=3)['continuation'],step)
        self.release['source_authorised'] = False
        self.assertIsNone(self.report(step,code=3)['continuation'])

    def test_reject_foreign_duplicate_invalid_stage_and_release(self):
        for row in (dict(stage='unknown',state='FAILED'),self.rows[0],dict(stage='join',state=PRIVATE)):
            with self.assertRaises(ValueError):
                AE.blocked_stages(self.project,self.rows[:2]+[row])
        self.project['stages'][1]['department'] = 'unsafe/path'
        with self.assertRaises(ValueError):
            AE.blocked_stages(self.project,self.rows)
        for rep in (dict(released={}),dict(release=dict(blocked=False))):
            with self.assertRaises(ValueError):
                AE._report(self.raw,PC.sha(self.raw),rep,3)


if __name__=='__main__':
    unittest.main(verbosity=2)
