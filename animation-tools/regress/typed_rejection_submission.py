"""Unsigned review templates and rejection bindings. No signer or work call."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_design_rejection as F
from regress.source_fixture_helpers import pin
from studio import design_independent_review_work_order as D

RI = F.RI


def fixture():
    m,i,observation = F.fixture()
    req = dict(phase='observation',mode=D.GO.C2,artifact=D.PC.pin(m.d['artifacts'][i]),
               future_observation=i,gate=RI.R.GATE,rule_version=RI.R.RULE,
               selected=[pin(RI.TD.JOB,D.DD.JOB_KIND),deepcopy(observation['pack'])],
               packet_info=dict(observation=observation))
    return m,req,dict(verdict='FAIL',note='Inert rejection of this measurement.')


class Tests(unittest.TestCase):
    def test_exact_rejection_is_never_an_approval(self):
        m,req,submission = fixture()
        initial = deepcopy((req,submission))
        template = D.decision_template(req,submission)
        self.assertIs(template['approved'],False)
        self.assertIs(template['rejected'],False)
        explicit = dict(template,rejected=True)
        self.assertEqual(D.decision_for(req,submission),explicit)
        self.assertIsNone(D._check_decision(req,deepcopy(req),submission,explicit))
        verdict,evidence = D._observation_evidence(req,submission)
        self.assertEqual(verdict,'FAIL')
        i = req['artifact']['id']
        v = m.verdict(i,RI.R.GATE,RI.R.RULE)
        self.assertEqual(evidence,v['evidence'])
        obs = req['packet_info']['observation']
        RI._failed_evidence(obs,evidence)
        with self.assertRaises(ValueError):
            D.GO.reviewed_observation(obs,v)
        with self.assertRaisesRegex(ValueError,'unsigned'):
            RI._pending(m,i)
        with self.assertRaisesRegex(ValueError,'Prior design rejection'):
            RI.require_clear(m,i)
        self.assertEqual(initial,(req,submission))

    def test_prior_pass_and_unconfirmed_templates_cannot_reject(self):
        _,req,submission = fixture()
        ordinary = dict(note=submission['note'])
        approved = D.decision_for(req,ordinary)
        self.assertNotIn('rejected',approved)
        self.assertIs(approved['approved'],True)
        self.assertIs(D.decision_template(req,ordinary)['approved'],False)
        obs = req['packet_info']['observation']
        self.assertEqual(D._observation_evidence(req,ordinary),
                         ('PASS',D.GO.observation_review_evidence(obs,ordinary['note'])))
        reject = D.decision_for(req,submission)
        for decision in (approved,D.decision_template(req,submission),dict(reject,rejected=1),
                         dict(reject,approved=0),dict(reject,approved=True),
                         dict(reject,artifact=dict(req['artifact'],version=True))):
            with self.assertRaises(ValueError):
                D._check_decision(req,req,submission,decision)
        with self.assertRaises(ValueError):
            D._check_decision(req,req,ordinary,reject)
        with self.assertRaises(ValueError):
            D._check_decision(req,req,dict(submission,note='Another defect.'),reject)
        stale = deepcopy(req)
        stale['packet_info']['observation']['measurement_intake']['event'] = 'different'
        with self.assertRaises(ValueError):
            D._check_decision(req,stale,submission,reject)
        _,rows = D._observation_evidence(req,submission)
        with self.assertRaises(ValueError):
            RI._failed_evidence(stale['packet_info']['observation'],rows)

    def test_no_packet_component_alias_or_foreign_observation(self):
        _,req,submission = fixture()
        for bad in (dict(req,phase='packet'),dict(req,mode=D.GO.C3),dict(req,gate='other'),
                    dict(req,future_observation='other'),dict(req,selected=req['selected'][:1]),
                    dict(req,selected=req['selected'][1:]),dict(req,selected=req['selected']*2),
                    dict(req,selected=[req['selected'][0],dict(req['selected'][1],version=2)])):
            with self.assertRaises(ValueError):
                D.decision_for(bad,submission)
        for bad in (dict(submission,verdict='PASS'),dict(submission,verdict='UNSURE'),
                    dict(submission,approved=True),dict(submission,note='short'),dict(verdict='FAIL')):
            with self.assertRaises(ValueError):
                D.decision_for(req,bad)


if __name__=='__main__':
    unittest.main()
