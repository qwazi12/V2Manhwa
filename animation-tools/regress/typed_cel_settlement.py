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


def _seal(row,pins):
    """Update inert hashes only. No signer, manifest or private state."""
    rid = row['request_id']
    chain = S.PBS._ids(S.ROLE,rid)
    auth,content,charge,sw = (row[k] for k in ('authorization','content','charge','settlement'))
    auth['authorization_sha256'] = S.P.AD.digest({k:v for k,v in auth.items()
                                                if k!='authorization_sha256'})
    for doc in (content,charge,sw):
        doc.update(authorization_sha256=auth['authorization_sha256'],
                   attempt_id=auth['reservation']['attempt_id'])
    charge['budget_key'] = S.AT.budget_key(auth)
    for kind,doc in ((S.PBS.AUTH,auth),(S.PBS.CONTENT,content),(S.PBS.CHARGE,charge)):
        sid = chain[kind]
        pins[sid] = F.pin(sid,kind,S.PC.digest(doc))
    for k in ('terminal_evidence','terminal_attestation','charge_evidence'):
        sw[k] = deepcopy(pins[chain[S.CD.EVIDENCE[k]]])
    sid = chain[S.PBS.SETTLEMENT]
    pins[sid] = F.pin(sid,S.PBS.SETTLEMENT,S.PC.digest(sw))


def serial(count=129):
    from regress import typed_paint_sequence as B
    jobs,job,approved = B.fixture(count)
    jid = job['id']
    seq = B.T.sequence(jobs,job,approved)
    pins = {p['id']:deepcopy(p) for p in jobs['selected_inputs']+jobs['guard_inputs']+[job]}
    selected = [p['id'] for p in jobs['selected_inputs']]
    guards = [p['id'] for p in jobs['guard_inputs']]
    worker,dept,makes = S.TR.DG.declaration('jobs',jid,dict(output_id=jid,scoped=True))
    stage = dict(id=jid,department=dept,run=['{py}',worker,'jobs'],makes=makes,
                 inputs=selected,guard_inputs=guards,needs=selected+guards,retries=0)
    project = dict(name=F.data()[4]['project'],source=dict(origin=S.TD.SAS.OS.ORIGIN),
                   fps=list(S.PC.RATES),render_mode='ordinary-prop',
                   character_order_scope={},stages=[dict(id=S.TD.JOB),stage])
    tools = [kind+':inert.json' for kind in S.TD.PRQ.TOOLS]
    proofs = ['proof-'+kind for kind in S.TD.PRQ.TOOLS]
    rows = []
    for n,q in enumerate(seq,1):
        rid = q['request_id']
        chain = S.PBS._ids(S.ROLE,rid)
        project['stages'].append(dict(id=rid,department=dept,inputs=[jid,*selected,*tools],
            guard_inputs=list(proofs),needs=[jid,*selected,*S.TD.PRQ.TOOLS,*proofs],retries=0,
            run=['{py}',S.TD.PRQ.WORKER,S.TD.PRQ.MODE],makes=[S.TD.PRQ.declaration(rid,S.ROLE)]))
        request_hash = S.PC.digest(['inert-request',rid])
        terminal_hash = S.PC.digest(['inert-terminal',rid])
        pins[rid] = F.pin(rid,S.TD.PRQ.KIND,request_hash)
        tid = chain[S.PBS.TERMINAL]
        pins[tid] = F.pin(tid,S.PBS.TERMINAL,terminal_hash)
        _,_,_,_,auth,_,content,charge = F.data()
        auth.update(job_set=deepcopy(job),jobs=list(q['jobs']),inputs=deepcopy(jobs['selected_inputs']),
                    issued_ns=n,provider_request_sha256=request_hash)
        auth['reservation'].update(attempt_id='inert-'+str(n),ordinal=n)
        sample, = content['files']
        content.update(provider_request_sha256=request_hash,
                       files=[dict(sample,job=i,sha256=S.PC.digest(['inert-file',i])) for i in q['jobs']])
        charge.update(provider_request_sha256=request_hash,terminal_evidence_sha256=terminal_hash)
        sw = dict(format='provider-art-settlement-witness-1',project=project['name'],
                  identity=dict(project=project['name']),reservation_event_sha256=S.PC.digest(['reserve',n]),
                  terminal_event_sha256=S.PC.digest(['end',n]))
        row = dict(request_id=rid,work_order=q['work_order'],job_scope_sha256=q['job_scope_sha256'],
                   authorization=auth,content=content,charge=charge,settlement=sw)
        _seal(row,pins)
        rows.append(row)
    return project,jid,pins,jobs,approved,rows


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


    def test_first_published_receipt_never_completes_the_roster(self):
        project,jid,pins,jobs,approved,rows = serial(257)
        partial = dict(project,stages=project['stages'][:3])
        st = partial['stages'][-1]
        first = rows[0]
        def args(row=first,doc=partial):
            return (doc,row['request_id'],st['inputs'],pins,jobs,
                    row['authorization'],row['content'],row['charge'])
        with self.assertRaises(ValueError):
            S._first_files(*args(),approved)
        for later in rows[1:]:
            for i in S.PBS._ids(S.ROLE,later['request_id']).values():
                pins.pop(i,None)
        self.assertIsNone(S._first_files(*args(),approved))
        with self.assertRaises(ValueError):
            S.receipts(*args())
        for row,doc,roster in ((first,project,approved),(first,partial,approved[:-1]),
                              (rows[1],partial,approved),(first,partial,approved[::-1])):
            with self.assertRaises(ValueError):
                S._first_files(*args(row,doc),roster)
        for key in ('authorization','content','charge'):
            damaged = deepcopy(first)
            damaged[key]['provider_request_sha256'] = '1'*64
            with self.assertRaises(ValueError):
                S._first_files(*args(damaged),approved)
        stale = deepcopy(pins)
        stale[jobs['selected_inputs'][0]['id']]['version'] += 1
        with self.assertRaises(ValueError):
            S._first_files(*args()[:3],stale,*args()[4:],approved)

    def test_serial_metadata_only(self):
        args = serial()
        before = deepcopy(args)
        project,jid,pins,jobs,approved,rows = args
        result = S.history(*args)
        self.assertEqual(args,before)
        self.assertEqual([len(r['authorization']['jobs']) for r in rows],[128,1])
        self.assertEqual(result['jobs'],approved)
        self.assertEqual(result['work_orders'],[r['work_order'] for r in rows])
        self.assertEqual(result['status'],'HELD')
        self.assertFalse(any(result[k] for k in ('execution_authorized','provider_authorized',
                         'media_authorized','spend_authorized','release_authorized','art_approved')))
        # A bounded first batch is never a complete single-request settlement.
        first = rows[0]
        with self.assertRaisesRegex(ValueError,'incomplete paint roster'):
            S.receipts(project,first['request_id'],project['stages'][-2]['inputs'],pins,jobs,
                       first['authorization'],first['content'],first['charge'])
        with self.assertRaises(ValueError):
            S._request(({s['id']:s for s in project['stages']},{jid:project['stages'][1]['makes']},
                        {},{},{},{}),jid)

    def test_serial_exact_order_and_identity(self):
        base = serial()
        for change in ('gap','repeat','swap','wrong-stage','different-job','stale-clock','fresh-clock',
                       'inputs','guard','shared-event','attempt','ordinal','ordinal-gap','reversed','grant',
                       'charge','wrong-terminal','bad-payload','canvas','budget','order','scope'):
            args = deepcopy(base)
            project,jid,pins,jobs,approved,rows = args
            a,b = rows
            if change=='gap':
                rows.pop()
            elif change=='repeat':
                rows[1] = deepcopy(a)
            elif change=='swap':
                rows.reverse()
            elif change=='wrong-stage':
                project['stages'][-2:] = project['stages'][-2:][::-1]
            elif change=='different-job':
                approved.pop()
            elif change in ('stale-clock','fresh-clock'):
                numeric = S.P.numeric_view(jobs)
                numeric['jobs'][-1]['uses'][0]['frame'] += 1
                if change=='fresh-clock':
                    jobs.update(S.P.recipe(numeric,jobs['selected_inputs'],jobs['guard_inputs']))
                    pins[jid]['sha256'] = S.W.sha(S.W.canon(jobs)+b'\n')
            elif change=='inputs':
                project['stages'][-1]['inputs'][1:3] = project['stages'][-1]['inputs'][2:0:-1]
            elif change=='guard':
                pins[jobs['guard_inputs'][0]['id']]['version'] += 1
            elif change=='order':
                a['work_order'] = b['work_order']
            elif change=='scope':
                b['job_scope_sha256'] = a['job_scope_sha256']
            elif change=='bad-payload':
                b['content']['files'][0]['bytes'] += 1
            else:
                auth = b['authorization']
                if change=='shared-event':
                    b['settlement']['reservation_event_sha256'] = a['settlement']['terminal_event_sha256']
                elif change=='attempt':
                    auth['reservation']['attempt_id'] = a['authorization']['reservation']['attempt_id']
                elif change in ('ordinal','ordinal-gap'):
                    auth['reservation']['ordinal'] = 1 if change=='ordinal' else 3
                elif change=='reversed':
                    auth['issued_ns'] = 1
                elif change=='grant':
                    auth['source_event'] = 'foreign'
                elif change=='charge':
                    b['charge']['charged_micro'] = auth['reservation']['reserved_micro']+1
                elif change=='wrong-terminal':
                    b['charge']['terminal_evidence_sha256'] = a['charge']['terminal_evidence_sha256']
                elif change=='canvas':
                    b['content']['files'][0]['canvas'] = [1,1]
                else:
                    auth['budget']['version'] += 1
                _seal(b,pins)
            with self.subTest(change=change), self.assertRaises(ValueError):
                S.history(*args)


if __name__=='__main__':
    unittest.main(verbosity=2)
