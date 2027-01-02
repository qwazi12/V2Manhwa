"""Refuse altered in-memory Desk history. No files, workers or authorization."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from studio import typed_retake_projection as P
from regress import typed_retake_history as H

M = P.M


def generation(plan):
    raw,wrapped = deepcopy(plan),deepcopy(plan)
    n = len(raw['jobs'])
    for row,target in zip(raw['jobs'],wrapped['jobs']):
        sid = row['stage']['id']
        row['stage']['definition_sha256'] = H.raw(sid)
        target['stage']['definition_sha256'] = H.job(sid,n)['stage']['definition_sha256']
    return H.pins(n),raw,wrapped


def fixture(*,second=False):
    journal,first = H.initial()
    if second:
        # Inert data records only. The journal never enters a Manager.
        H.finish(journal,first['jobs'][0])
    body,next_plan = H.proposal(journal,first,'b')
    parts = [generation(first),generation(next_plan)]
    if second:
        H.add(journal,P.TH.EVENT,body)
        body,next_plan = H.proposal(journal,next_plan,'c')
        parts.append(generation(next_plan))
    return parts,journal,journal['head'],H.SOURCE,body['grant_sha256']


class Tests(unittest.TestCase):
    def test_changed_project_or_source_suffix(self):
        a = dict(id='a',run=['worker'])
        old = dict(name='inert',stages=[a])
        for stages in ([a],[dict(a,run=['other']),dict(a,id='b')],
                       [a,dict(id='b',files=['extra'])],[a,dict(a,id='b',diagnostic=True)]):
            with self.assertRaises(M.ManagerError):
                P._prefix(old,dict(old,stages=stages),{},{})

    def test_prior_desk_only_fields_and_budget_stay_frozen(self):
        a = dict(id='a',run=['worker'])
        old = dict(name='inert',stages=[a])
        new = dict(old,stages=[a,dict(a,id='b')])
        row = dict(credits_units=0,priority=1,estimated_wall_ns=10,work_mode='CODE_ONLY')
        config = dict(scope_sha256='scope',project_sha256='project',jobs=dict(a=row),
                      workers=dict(w=1),budget=dict(cap_micro=0))
        for change in (dict(credits_units=1),dict(priority=True),dict(estimated_wall_ns=11),
                       dict(work_mode='PRODUCTION')):
            altered = dict(config,jobs=dict(a=dict(row,**change),b=row))
            with self.assertRaises(M.ManagerError):
                P._prefix(old,new,config,altered)
        for change in (dict(workers=dict(w=2)),dict(budget=dict(cap_micro=1))):
            with self.assertRaises(M.ManagerError):
                P._prefix(old,new,config,dict(config,**change))

    def test_unverified_desk_or_unpinned_head(self):
        with self.assertRaises(M.ManagerError):
            P.preview([{}],{},head=M.digest('head'),source_sha256=H.SOURCE,
                      grant_sha256=M.digest('grant'))
        parts,journal,_,source,grant = fixture()
        with self.assertRaisesRegex(M.ManagerError,'independent Manager history head'):
            P._proposal(parts,journal,M.digest('foreign head'),source,grant)

    def test_no_imputed_completion_or_history_mutation(self):
        for second in (False,True):
            args = fixture(second=second)
            saved = deepcopy(args)
            with self.assertRaises(P.TH.MissingHistory):
                P._proposal(*args)
            self.assertEqual(saved,args)

    def test_wrong_earlier_definition_or_input(self):
        parts,*args = fixture()
        parts[0][2]['jobs'][0]['stage']['definition_sha256'] = M.digest('rekeyed')
        with self.assertRaisesRegex(M.ManagerError,'Prior Desk differs'):
            P._proposal(parts,*args)
        parts,*args = fixture()
        parts[1][1]['jobs'][0]['inputs'].append('foreign')
        with self.assertRaisesRegex(M.ManagerError,'historical Manager job'):
            P._proposal(parts,*args)

    def test_missing_generation_wrong_scope_or_source(self):
        parts,journal,head,source,grant = fixture(second=True)
        with self.assertRaisesRegex(M.ManagerError,'All historical Desks'):
            P._proposal(parts[1:],journal,head,source,grant)
        with self.assertRaisesRegex(M.ManagerError,'Wrong historical Desk'):
            P._proposal(parts,journal,head,M.digest('other source'),grant)
        parts[0][0]['scope_sha256'] = M.digest('other scope')
        with self.assertRaisesRegex(M.ManagerError,'Wrong historical Desk'):
            P._proposal(parts,journal,head,source,grant)

    def test_completed_prefix_keeps_first_definition_in_memory(self):
        parts,journal,_,source,grant = fixture()
        old = parts[0][2]['jobs'][0]
        H.finish(journal,old)
        head = journal['head']
        snapshot = deepcopy((parts,journal))
        body = P._proposal(parts,journal,head,source,grant)
        self.assertEqual((parts,journal),snapshot)
        result = P.TH.preview(journal,head,body,source_sha256=source,grant_sha256=grant)
        self.assertEqual(result['jobs'],[old,parts[1][2]['jobs'][1]])
        self.assertNotEqual(result['jobs'][0],parts[1][2]['jobs'][0])
        self.assertEqual(body['jobs'],result['jobs'][1:])
        self.assertIs(result['release_requested'],False)
        self.assertEqual(journal['head'],head)

    def test_reused_grant(self):
        parts,journal,head,source,_ = fixture(second=True)
        prior = journal['events'][-1]['body']['grant_sha256']
        with self.assertRaisesRegex(M.ManagerError,'reused private'):
            P._proposal(parts,journal,head,source,prior)


if __name__=='__main__':
    unittest.main()
