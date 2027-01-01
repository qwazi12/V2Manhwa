"""Synthetic Stage 4 records only. No signers, enrollment, provider or media.

The fake verifier compares inert decisions to a test-local table. Fixtures
stand in for trust, time, qualification, canonical requests and live gate
evidence. No manifest, file or approval is created.
"""
import copy
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from studio import independent_reviewer as R
from film import scene_global_final_review as final, scene_global_visual_review as visual

digest = R.SG.digest


def pin(name, kind):
    return dict(id=name, kind=kind, sha256=digest(name), fp=digest([name]), version=1)


def identity(name):
    return dict(principal=name, key_id='inert-' + name, family=name + '-family',
                session=name + '-session', model_sha256=digest(name))


def when(n):
    return '2000-01-01T00:00:%02dZ' % n


class Tests(unittest.TestCase):
    def replace(self, obj, name, *args, **kwargs):
        p = patch.object(obj, name, *args, **kwargs)
        self.addCleanup(p.stop)
        return p.start()

    def setUp(self):
        self.table = {}
        self.replace(R, 'now', return_value=when(20))
        self.replace(R.SG, 'verify', side_effect=self.check)
        self.replace(Path, 'read_text', return_value='{"judge":"reviewer","owner":"owner"}')
        self.owner = identity('owner')
        self.maker = identity('maker')
        self.reviewer = identity('judge')
        self.examiner = identity('examiner')
        source = dict(by='owner', key_id=self.owner['key_id'], event='project-grant', scope={'id': 'original'})
        self.m = SimpleNamespace(project='inert', trust=R.SG.PINNED.resolve(), ledger=dict,
                                 d=dict(scope_id='local', source=source, artifacts={}, verdicts=[]))
        self.live = [dict(verdict='PASS', evidence=dict(kind='measured'))]
        self.witness = self.replace(R, '_witness', return_value=self.live)
        self.registry = {}
        self.replace(R, 'QUALIFICATIONS', self.registry)
        self.terms = dict(reviewer={k: v for k, v in self.reviewer.items() if k != 'session'},
                          hidden_set_sha256=digest('opaque'), planted=3, clean=3, minimum_correct=5)
        self.exam()
        self.scope(visual, 24)

    def check(self, facts, token, trust, role):
        # A different action, payload, project, identity, event or timestamp fails.
        if self.table.get(token) != (digest(facts), role):
            raise R.SG.Refused('inert decision mismatch')
        return role

    def packet(self, phase, body, who, at, role='reviewer'):
        n = len(self.table) + 1
        stamp = dict(by=who['principal'], key_id=who['key_id'], event='%032x' % n,
                     time=when(at), sig='fixture-%d' % n)
        facts = R.SG.facts('independent-review-' + phase, project=self.m.project, gate=phase,
                           rule_version=R.RULES, decision='attest', evidence=digest(body),
                           signer=stamp['by'], key_id=stamp['key_id'], event=stamp['event'], time=stamp['time'])
        self.table[stamp['sig']] = (digest(facts), role)
        return dict(body=copy.deepcopy(body), signed=stamp)

    def exam(self, planted=3, clean=3, start=2):
        pre = self.packet('exam-commitment', self.terms, self.examiner, 1)
        score = dict(commitment_sha256=digest(pre), started=when(start), planted_correct=planted, clean_correct=clean)
        self.qualification = dict(commitment=pre, result=self.packet('exam-result', score, self.examiner, 3))
        self.registry[('judge', self.reviewer['key_id'])] = ('examiner', self.examiner['key_id'], digest(pre))

    def scope(self, worker, rate):
        self.worker = worker
        self.output = dict(kind=visual.KIND if worker is visual else final.REVIEW, fps=rate)
        source = self.m.d['source']
        work = pin('work', visual.G.CLIP if worker is visual else final.MUX.OUTPUT)
        target = pin('technical', visual.G.MASTER if worker is visual else final.MUX.DECODED)
        plan = pin('plan', 'approved-chapter-global-source-scope')
        self.m.d['artifacts'] = {p['id']: dict(p, draft=False) for p in (work, target, plan)}
        req = dict(format=worker.HUMAN_RULE, project=self.m.project, rate=rate, frames_n=8,
                   source_event=source['event'], source_scope_sha256=digest(source['scope']),
                   source_work=plan, decoded_witness_sha256=digest(self.live), units=[],
                   excluded_owners=[dict(principal='owner', key_id=self.owner['key_id'])],
                   maker_opinion='omitted', approved=False, release=False)
        req.update(dict(clip=work, master=target) if worker is visual else dict(mixed_output=work, decoded=target))
        self.answers = []
        for label, ids in (('interval', [0, 1, 2]), ('return', [3, 7])):
            frames = [ids[0], ids[-1] + 1]
            scope = dict(id=label, frames=frames, rate=rate, frame_ids=ids, private_note='omitted')
            if worker is final:
                scope['samples'] = [f * (48000 // rate) for f in frames]
            fields = dict(id=label, rate=rate, frames=frames, scope_sha256=digest(scope), frame_ids_sha256=digest(ids))
            req['units'].append(dict(**fields, scope=scope, question='Check planned state.'))
            row = dict(**fields, examined=True, verdict='PASS', defects=[],
                       observed='Synthetic observation for unit ' + label)
            self.answers.append(dict(frame=ids[0], observation=row))
        self.req = req
        self.assign()

    def assign(self, makers=None, expires=30):
        body = dict(reviewer=self.reviewer, makers=[self.maker] if makers is None else makers,
                    qualification_sha256=digest(self.qualification), request_sha256=digest(self.req),
                    scope_id=self.m.d['scope_id'], expires=when(expires))
        self.proof = dict(qualification=self.qualification, assignment=self.packet('assignment', body, self.examiner, 4))

    def reply(self, at=5):
        body = dict(assignment_sha256=digest(self.proof['assignment']),
                    payload_sha256=digest(R._payload(self.req)), answers=self.answers)
        return self.packet('observations', body, self.reviewer, at)

    def call(self, reply=None):
        with patch.object(self.worker, 'request', return_value=self.req) as rebuild:
            result = R.stage_review(None, self.m, {}, [], [], self.output, self.proof, reply)
            rebuild.assert_called_once_with(None, self.m, {}, [], [], self.output, recorded=False)
            return result

    def test_both_live_routes_all_rates_and_blind_payload(self):
        for worker in (visual, final):
            for rate in (24, 48, 60):
                self.scope(worker, rate)
                q = self.call()
                self.assertEqual(set(q), {'format', 'work', 'approved_plan', 'rate', 'units'})
                self.assertEqual(q['rate'], rate)
                self.assertNotIn('omitted', str(q))
                self.assertNotIn('minimum_correct', str(q))
                self.assertEqual(q['units'][1]['frame_ids'], [3, 7])
                self.assertEqual('samples' in q['units'][0], worker is final)
                result = self.call(self.reply())
                self.assertEqual(result['status'], 'GATE_REPLAY_REQUIRED')
                self.assertEqual(result['gate'], worker.HUMAN)
                self.assertFalse(result['approved'] or result['release'] or result['provider_authorized'])
                self.assertFalse(self.m.d['verdicts'])

    def test_no_enrollment_blocks_before_private_scope(self):
        self.registry.clear()
        with patch.object(visual, 'request', side_effect=AssertionError('private access')):
            self.assertRaises(ValueError, R.stage_review, None, self.m, {}, [], [], self.output, self.proof)

    def test_unqualified_missing_changed_or_postdeclared_exam(self):
        self.exam(planted=1)
        self.assign()
        self.assertRaises(ValueError, self.call)
        self.exam(start=1)
        self.assign()
        self.assertRaises(ValueError, self.call)
        self.exam()
        self.assign()
        self.proof['qualification']['commitment']['body']['minimum_correct'] = 1
        self.assertRaises(ValueError, self.call)
        self.terms.update(clean=0, minimum_correct=2)
        self.exam(clean=0)
        self.assign()
        self.assertRaises(ValueError, self.call)

    def test_maker_cannot_approve_even_under_alias_or_new_key(self):
        for key in self.maker:
            maker = dict(self.maker, **{key: self.reviewer[key]})
            self.assign([self.maker, maker])
            self.assertRaises(ValueError, self.call)
        for maker in (dict(self.maker, family='JUDGE_family'), dict(self.maker, principal='J-u.DGE')):
            self.assign([maker])
            self.assertRaises(ValueError, self.call)
        self.assign([])
        self.assertRaises(ValueError, self.call)
        self.req['excluded_owners'][0]['key_id'] = self.reviewer['key_id']
        self.assign()
        self.assertRaises(ValueError, self.call)

    def test_stale_assignment_reply_version_and_scope(self):
        self.assign(expires=20)
        self.assertRaises(ValueError, self.call)
        self.assign()
        self.assertRaises(ValueError, self.call, self.reply(at=4))
        reply = self.reply()
        self.assign()
        self.assertRaises(ValueError, self.call, reply)
        reply = self.reply()
        self.m.d['artifacts']['work']['version'] += 1
        self.assertRaises(ValueError, self.call, reply)
        self.m.d['artifacts']['work']['version'] -= 1
        self.req['source_event'] = 'changed'
        self.assign()
        self.assertRaises(ValueError, self.call)

    def test_missing_duplicate_foreign_unsure_or_out_of_frame(self):
        original = copy.deepcopy(self.answers)
        for answers in (original[:-1], original + original, [original[0], original[0]], original[::-1]):
            self.answers = answers
            self.assertRaises(ValueError, self.call, self.reply())
        for change in (dict(verdict='UNSURE'), dict(verdict='NEEDS REVIEW'), dict(examined=False),
                       dict(rate=48), dict(scope_sha256='f'*64), dict(observed=''), dict(frames=[False, 3])):
            self.answers = copy.deepcopy(original)
            self.answers[0]['observation'].update(change)
            self.assertRaises(ValueError, self.call, self.reply())
        self.answers = copy.deepcopy(original)
        self.answers[1]['frame'] = 5
        self.assertRaises(ValueError, self.call, self.reply())

    def test_wrong_signer_and_modified_evidence(self):
        answer = self.reply()
        answer['signed']['by'] = 'maker'
        self.assertRaises(ValueError, self.call, answer)
        answer = self.reply()
        answer['body']['answers'][0]['observation']['observed'] = 'Edited after the signed observation.'
        self.assertRaises(ValueError, self.call, answer)

    def test_conflicting_or_missing_measurement_beats_reviewer(self):
        for witness in (None, [], [dict(verdict='FAIL', evidence=dict(kind='measured'))],
                        [dict(verdict='PASS', evidence=dict(kind='declared'))]):
            self.witness.return_value = witness
            self.req['decoded_witness_sha256'] = digest(witness)
            self.assign()
            self.assertRaises(ValueError, self.call, self.reply())

    def test_prior_defect_or_new_failure_never_clears_work(self):
        with patch.object(visual, 'prior_defect', return_value={'verdict': 'FAIL'}):
            self.assertRaises(ValueError, self.call, self.reply())
        self.answers[0]['observation'].update(verdict='FAIL', defects=[dict(frame=1, observed='Synthetic fault')])
        result = self.call(self.reply())
        self.assertEqual(result['status'], 'RETAKE_REQUIRED')
        self.assertFalse(result['approved'] or result['release'])

    def test_policy_coverage_and_exact_groups(self):
        for i, kind in enumerate(('film', 'film', 'design', 'renderrequest', 'preview')):
            p = pin(str(i), kind)
            self.m.d['artifacts'][p['id']] = dict(p, draft=False)
        roster = R.groups(self.m)
        routes = roster['routes']
        self.assertEqual(set(routes), set(R.policy.POLICY['human']))
        for gate, role in R.policy.POLICY['human'].items():
            self.assertEqual(routes[gate] == R.REVIEW, role == 'reviewer')
        items = [item for group in roster['actions'].values() for item in group]
        expected = [(i, g, v) for i, a in self.m.d['artifacts'].items()
                    for g, v in R.policy.POLICY['gates'][a['kind']].items() if g in routes]
        self.assertCountEqual([(x['artifact']['id'], x['gate'], x['rule_version']) for x in items], expected)
        for action in (R.START, R.DESIGN, R.FINISH):
            q = R.owner_request(self.m, action)
            stamp = self.packet('owner-group', q, self.owner, 6, 'owner')['signed']
            checked = R.check_owner_group(self.m, action, q, stamp)
            self.assertFalse(checked['approved'] or checked['release'])
            self.assertTrue(checked['individual_gate_replay_required'])
            self.assertRaises(ValueError, R.check_owner_group, self.m, action, dict(q, items=q['items'][:-1]), stamp)
        self.assertEqual(len(roster['actions'][R.FINISH]), 2)
        self.assertRaises(ValueError, R.owner_request, self.m, R.REVIEW)
        self.assertRaises(ValueError, R.owner_request, self.m, 'publish')

    def test_embedded_signoffs_and_unknown_policy_require_attention(self):
        item = dict(artifact=self.req['master'], gate=visual.HUMAN, rule_version=visual.HUMAN_RULE,
                    request_sha256=digest(self.req))
        roster = R.groups(self.m, [item])
        self.assertIn(dict(item, role='reviewer'), roster['actions'][R.REVIEW])
        self.assertRaises(ValueError, R.groups, self.m, [item, item])
        with patch.dict(R.policy.POLICY['human'], {'unmapped-owner-gate': 'owner'}):
            self.assertRaises(ValueError, R.groups, self.m)


if __name__ == '__main__':
    unittest.main(verbosity=2)
