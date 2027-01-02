"""Unsigned native drawing metadata only. No accounts, job execution or media."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress import production_cels as F
from studio import typed_cel_settlement as S


def fixture(*,extra=False):
    """Shape examples for receipt matching only, never an approval or reservation."""
    numeric,selected,guards,jobs,auth,_,content,charge = F.data()
    if extra:
        job = dict(numeric['jobs'][0],i=1)
        job['id'] = S.P.digest({k:v for k,v in job.items() if k not in ('id','uses')})
        job['uses'] = [dict(job['uses'][0],i=1,frame=1)]
        numeric['jobs'].append(job)
        jobs = S.P.recipe(numeric,selected,guards)
    jid,rid = auth['job_set']['id'],'request'
    inputs = [jid,*[p['id'] for p in selected],*S.TD.PRQ.TOOLS]
    auth['job_set']['sha256'] = S.W.sha(S.W.canon(jobs)+b'\n')
    auth['inputs'] = deepcopy(jobs['selected_inputs'])
    auth['authorization_sha256'] = S.P.AD.digest({k:v for k,v in auth.items() if k!='authorization_sha256'})
    content['authorization_sha256'] = charge['authorization_sha256'] = auth['authorization_sha256']
    charge['budget_key'] = S.AT.budget_key(auth)
    terminal = S.PBS._ids(S.ROLE,rid)[S.PBS.TERMINAL]
    pins = {p['id']:deepcopy(p) for p in selected}
    pins[jid] = deepcopy(auth['job_set'])
    pins[rid] = F.pin(rid,S.TD.PRQ.KIND,auth['provider_request_sha256'])
    pins[terminal] = F.pin(terminal,S.PBS.TERMINAL,charge['terminal_evidence_sha256'])
    request = dict(id=rid,inputs=list(inputs),makes=[S.TD.PRQ.declaration(rid,S.ROLE)])
    project = dict(name=auth['project'],source=dict(origin=S.TD.SAS.OS.ORIGIN),
                   character_order_scope={},stages=[dict(id=S.TD.JOB),request])
    return project,rid,inputs,pins,jobs,auth,content,charge


class Tests(unittest.TestCase):
    def test_shape_and_unsigned_hold(self):
        args = fixture()
        before = deepcopy(args)
        project,rid,_,_,jobs,auth,content,_ = args
        self.assertTrue(S.is_request(project,rid))
        self.assertEqual(S.receipts(*args),{auth['jobs'][0]:content['files'][0]})
        self.assertFalse(auth['may_launch'])
        self.assertFalse(auth['provider_invoked'])
        self.assertFalse(jobs['production_release'])
        self.assertFalse(S.is_request(dict(project,source={}),rid))
        self.assertFalse(S.is_request(project,S.TD.JOB))
        self.assertFalse(S.applies(project,S.TD.PRQ.declaration(rid,S.TD.ROLE)))
        with self.assertRaisesRegex(ValueError,'independently authorized current stage'):
            S.current(None,project,None,auth['job_set']['id'],jobs)
        self.assertEqual(args,before)

    def test_incomplete_attempt_and_changed_pins(self):
        # Even a self-consistent receipt for a strict subset is insufficient.
        with self.assertRaisesRegex(ValueError,'incomplete paint roster'):
            S.receipts(*fixture(extra=True))
        for change in ('order','input','request','job','receipt','canvas','duplicate','empty',
                       'terminal','attempt','budget','limit','basis','authorization'):
            args = fixture()
            project,rid,inputs,pins,jobs,auth,content,charge = args
            row, = content['files']
            if change=='order':
                inputs[1],inputs[2] = inputs[2],inputs[1]
            elif change=='input':
                pins[inputs[1]]['version'] += 1
            elif change=='request':
                pins[rid]['sha256'] = 'f'*64
            elif change=='job':
                jobs['jobs'][0]['uses'].clear()
            elif change=='receipt':
                row['job'] = 'f'*64
            elif change=='canvas':
                row['canvas'] = [1,1]
            elif change=='duplicate':
                content['files'].append(row)
            elif change=='empty':
                content['files'].clear()
            elif change=='terminal':
                charge['terminal_evidence_sha256'] = 'f'*64
            elif change=='attempt':
                content['attempt_id'] = 'different'
            elif change=='budget':
                charge['budget_key'] = 'f'*64
            elif change=='limit':
                charge['charged_micro'] = auth['reservation']['reserved_micro']+1
            elif change=='basis':
                charge['charge_basis'] = 'observed-subscription-no-paid'
            else:
                auth['may_launch'] = True
            with self.subTest(change=change),self.assertRaises(ValueError):
                S.receipts(*args)


if __name__=='__main__':
    unittest.main(verbosity=2)
