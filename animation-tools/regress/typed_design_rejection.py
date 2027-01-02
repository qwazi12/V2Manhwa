"""Unsigned rejection history and binding checks. No files, signers or workers."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character')]
from manifest import Manifest, finding_id
from regress.source_fixture_helpers import pin
from studio import typed_cast_retake_inputs as RI

R,TA,PC = RI.R,RI.TA,RI.PC


class History:
    """Use the real lookup on metadata rows. There is no authority or storage."""
    verdict = Manifest.verdict


def fixture():
    m = History()
    i = 'typed-observation-'+PC.digest('inert actor')[:32]
    pack = pin(R.TR.PACK,TA.DR.PACK_KIND)
    intake = dict(pack=deepcopy(pack),event='inert-intake',packet_sha256=PC.digest('packet'))
    obs = dict(actor='test-only',pack=pack,measurement_intake=intake)
    a = dict(pin(i,TA.DA.OBS_KIND,PC.digest(obs)),draft=False)
    scope = dict(observation_sha256=TA.W.sha(TA.W.canon(obs)),measurement_intake=deepcopy(intake))
    e = dict(rule='independent-generated-observation-review',verdict='FAIL',
             scope=scope,observed='Inert rejection of this measurement.')
    e['finding'] = finding_id(e)
    v = dict(artifact=i,gate=R.GATE,rule_version=R.RULE,version=a['version'],fp=a['fp'],
             sha256=a['sha256'],verdict='FAIL',evidence=[e])
    m.d = dict(artifacts={i:a},verdicts=[v])
    return m,i,obs


def offer(m,i):
    plan = dict(actor_views={'test-only':{}},measurements=[dict(output_id=i)])
    return RI.after_actor_check(m,None,None,None,None,[],None,plan)


class Tests(unittest.TestCase):
    def assertHeld(self,report):
        self.assertEqual(report['status'],'HELD')
        self.assertIsNone(report['next_project'])
        self.assertNotIn('retake',report)
        self.assertTrue(all(report[k] is False for k in
                            ('execution_authorized','provider_authorized','production_ready',
                             'media_authorized','release_authorized','executed_next_graph')))

    def test_later_result_cannot_erase_failure(self):
        for verdict in ('PASS','NEEDS REVIEW','NOT APPLICABLE','FAIL'):
            m,i,_ = fixture()
            history = m.d['verdicts']
            history.append(dict(history[0],verdict=verdict,evidence=[]))
            self.assertEqual(m.verdict(i,R.GATE,R.RULE)['verdict'],verdict)
            with self.assertRaises(ValueError):
                RI.require_clear(m,i)
            self.assertTrue(RI.prior_defect(m,i))
            with self.subTest(verdict=verdict),self.assertRaises(ValueError):
                RI._pending(m,i)
            self.assertHeld(offer(m,i))

    def test_re_registration_is_not_separate_retake_proof(self):
        for patch in (dict(version=2),dict(fp='c'*64),dict(sha256='d'*64),
                      dict(version=True),dict(draft=True)):
            m,i,_ = fixture()
            m.d['artifacts'][i].update(patch)
            self.assertTrue(RI.prior_defect(m,i))
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                RI._pending(m,i)
            self.assertHeld(offer(m,i))
        m,i,_ = fixture()
        m.d['verdicts'][0]['rule_version'] = 'previous-rule'
        with self.assertRaises(ValueError):
            RI._pending(m,i)
        self.assertHeld(offer(m,i))

    def test_unrelated_review_and_unsigned_failure(self):
        m,i,_ = fixture()
        self.assertTrue(RI.prior_defect(m,i))
        with self.assertRaisesRegex(ValueError,'unsigned'):
            RI._pending(m,i)
        self.assertHeld(offer(m,i))
        for patch in (dict(gate='another-gate'),dict(artifact='another-actor')):
            other,j,_ = fixture()
            other.d['verdicts'][0].update(patch)
            self.assertFalse(RI.prior_defect(other,j))
            self.assertIsNone(RI.require_clear(other,j))
            self.assertIsNone(offer(other,j))

    def test_stale_or_generic_rejection_does_not_bind(self):
        m,i,obs = fixture()
        v = m.verdict(i,R.GATE,R.RULE)
        rows = v['evidence']
        self.assertIsNone(RI._failed_evidence(obs,rows))
        with self.assertRaises(ValueError):
            TA.GO.reviewed_observation(obs,v)
        for update in (lambda e:e['scope']['measurement_intake'].update(event='replacement'),
                       lambda e:e['scope'].update(observation_sha256=PC.digest('other')),
                       lambda e:e.update(observed='Different failed measurement.'),
                       lambda e:e.update(verdict='NEEDS REVIEW'),lambda e:e.update(rule='generic'),
                       lambda e:e.pop('finding'),lambda e:e.update(extra='unexpected')):
            bad = deepcopy(rows)
            update(bad[0])
            with self.subTest(line=update.__code__.co_firstlineno),self.assertRaises(ValueError):
                RI._failed_evidence(obs,bad)
        for bad in ([],rows*2):
            with self.assertRaises(ValueError):
                RI._failed_evidence(obs,bad)
        obs['measurement_intake']['event'] = 'replacement'
        with self.assertRaises(ValueError):
            RI._failed_evidence(obs,rows)


if __name__=='__main__':
    unittest.main()
