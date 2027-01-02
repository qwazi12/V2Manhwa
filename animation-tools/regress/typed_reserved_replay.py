"""Unsigned metadata only. No store, executor or signing operations."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]

from regress import typed_settled_replay as fixture
from studio import typed_reserved_replay as R

STORE, G, NOW = R.STORE, R.G, fixture.NOW


def journal():
    """Add the full issued and reserved decision shapes to the inert scan fixture."""
    doc,body,auth,guards,_ = fixture.rows()
    q, pos = body['request'],body['position']
    _,binding,_,budget = fixture.metadata()
    delta = q['timeout_ms'] * 10**6
    auth.pop('authorization_sha256')
    auth['issued_ns'] = NOW-1
    auth['reservation']['deadline_ns'] = NOW-1+delta
    auth.update(version=STORE.AUTH, inputs=[STORE.AD.pin(binding['records']['selected'])],
                executable_sha256=q['scope']['executable_sha256'],command_sha256=q['scope']['command_sha256'],
                budget=dict(id=budget['id'],version=1,sha256=G.digest(budget),
                            preflight_sha256=G.digest('flight'),readiness_sha256=G.digest('ready'),
                            signed_events=['budget','flight','ready'],trust_sha256=G.digest('untrusted')))
    auth['authorization_sha256'] = STORE.sha(auth)
    b = auth['budget']
    issued = dict(format='provider-decision-1',version=1,guard=G.VERSION,status='ELIGIBLE_TO_RESERVE',
                  production_blocking=True,may_launch=False,may_reserve=True,fixture=False,
                  provider_invoked=False,actual_charge='NOT_INVOKED',inputs=guards,
                  provider=q['scope']['provider'],project=body['project'],attempt_id=q['attempt_id'],
                  scope_sha256=auth['scope_sha256'],request_sha256=guards['request'],
                  budget_id=b['id'],budget_version=b['version'],budget_sha256=b['sha256'],
                  preflight_sha256=b['preflight_sha256'],readiness_sha256=b['readiness_sha256'],
                  signed_events=b['signed_events'],trust_sha256=b['trust_sha256'],
                  reservation=auth['reservation'],counters=dict(prior_spent_micro=0,
                  active_reserved_micro=0,active_attempts=0,prior_quota_units=0,prior_credit_units=0))
    reserved = deepcopy(issued)
    reserved['reservation']['deadline_ns'] = NOW+delta
    reserved[R.E.STAMP] = G.digest('envelope')
    events = doc['events']
    events[0]['body'].update(issued_decision=deepcopy(issued),provider_decision=reserved,
                             authorization=deepcopy(auth))
    head = pos['store_head']
    for n,event in enumerate(events):
        event['prev'] = head
        event['body']['provider_ledger']['rows'][0]['deadline_ns'] = NOW-1+delta
        if 1 <= n <= 3:
            evidence = event['body']['evidence']
            evidence['authorization_sha256'] = auth['authorization_sha256']
            if n == 1:
                evidence.update(deadline_ns=NOW-1+delta,reservation_event_sha256=head)
            if n == 3:
                evidence['process_sha256'] = STORE.sha(events[2]['body']['evidence'])
        event.pop('hash')
        head = event['hash'] = STORE.sha(event)
    doc['head'] = head
    return doc,body,auth,guards


def partial(doc,n):
    return dict(doc,head=doc['events'][n-1]['hash'],events=doc['events'][:n])


def paint_history(*,conflict=False):
    """Join existing inert request, receipt and append-only journal examples."""
    from regress import typed_paint_charges as C
    args = C.fixture()
    p,jid,pins,jobs,approved,rows = (args[k] for k in ('project','jid','pins','jobs','approved','rows'))
    args.pop('request_id')
    args.pop('ledger')
    name = p['name']
    identity = dict(project=name)
    log = dict(format=STORE.FORMAT,identity=identity,mode='live',events=[],head=STORE.init_head(identity,'live'))
    def append(kind,time,record):
        event = dict(seq=len(log['events'])+1,prev=log['head'],kind=kind,time_ns=time,body=deepcopy(record))
        event['hash'] = log['head'] = STORE.sha(event)
        log['events'].append(event)
        return event['hash']

    sample = fixture.metadata(False)[0]
    scope = sample['request']['scope']
    scope.update(project=name,source_refs=[STORE.AD.ref(a) for a in [pins[jid],*jobs['selected_inputs']]])
    for ref in scope['execution_refs']:
        i = ref['id'] = ref['kind']+':inert.json'
        pins[i] = dict(id=i,kind=ref['kind'],fp=ref['fingerprint'],version=1,sha256=ref['sha256'])
    digest = G.digest(scope)
    budget = rows[0]['authorization']['budget']
    ledger = dict(format='provider-ledger-1',project=name,budget_id=budget['id'],budget_version=1,
                  budget_sha256=budget['sha256'],scope_sha256=digest,rows=[])
    requests = []
    for n,batch in enumerate(C.T.S.sequence(jobs,pins[jid],approved)):
        rid = batch['request_id']
        now = NOW+10*n
        body = dict(sample,id=jid,project=name,job_set=pins[jid],jobs=batch['jobs'],issued_ns=now-1,
                    position=dict(store_head=log['head'],ledger=deepcopy(ledger)))
        key = STORE.AD.work_key(name,pins[jid],batch['jobs'],body['closure_sha256'],digest,body['adapter'])
        aid = STORE.AD.attempt_id(key,1)
        q = body['request'] = dict(sample['request'],attempt_id=aid,ordinal=n+1,quote_micro=100,
                                   quota_units=n+2,credit_units=n)
        request_hash = pins[rid]['sha256'] = G.digest(q)
        requests.append((rid,body))
        if n==len(rows):
            break
        receipt = rows[n]
        auth,charge = receipt['authorization'],receipt['charge']
        auth.update({k:body[k] for k in ('source_event','owner_art_event','closure_sha256','adapter')})
        auth.update(issued_ns=now-1,scope_sha256=digest,provider_request_sha256=request_hash,
                    executable_sha256=scope['executable_sha256'],command_sha256=scope['command_sha256'])
        auth['reservation'].update(attempt_id=aid,deadline_ns=now-1+q['timeout_ms']*10**6)
        receipt['content'].update({k:auth[k] for k in
            ('adapter','executable_sha256','command_sha256','provider_request_sha256')})
        charge['provider_request_sha256'] = request_hash
        C.F._seal(receipt,pins)
        events = journal()[0]['events']
        reserve = events[0]['body']
        guards = reserve['guard_pins']
        guards.update(request=request_hash,ledger=G.digest(ledger))
        for which in ('issued_decision','provider_decision'):
            decision = reserve[which]
            decision.update(project=name,attempt_id=aid,scope_sha256=digest,request_sha256=request_hash,
                            budget_id=budget['id'],budget_sha256=budget['sha256'],inputs=guards,
                            reservation=dict(auth['reservation']),counters=dict(prior_spent_micro=10*n,
                            active_reserved_micro=0,active_attempts=0,prior_quota_units=2*n,prior_credit_units=0))
            decision.update({k:budget[k] for k in ('preflight_sha256','readiness_sha256','signed_events','trust_sha256')})
            if conflict and n:
                decision['counters']['prior_spent_micro'] += 1
        reserve['provider_decision']['reservation']['deadline_ns'] += 1
        record = dict(auth['reservation'],started_ns=now,status='reserved',charged_micro=None,
                      charge_basis='pending',charge_evidence=None)
        ledger['rows'].append(record)
        link = dict(budget_key=STORE.budget_key(ledger),provider_ledger=ledger)
        reservation = append('RESERVE',now,dict(reserve,authorization=auth,**link))
        begin = fixture.RT.begin_scope(auth,dict(test='unsigned'),reservation,record,now+1,G.digest('lease'))
        append('BEGIN',now+1,dict(link,attempt_id=aid,evidence=begin))
        common = dict(attempt_id=aid,authorization_sha256=auth['authorization_sha256'])
        start = dict(events[2]['body']['evidence'],process_start_ns=now+1,observed_ns=now+2,**common)
        record['status'] = 'running'
        append('STARTED',now+2,dict(link,attempt_id=aid,evidence=start))
        terminal = dict(events[3]['body']['evidence'],process_sha256=STORE.sha(start),observed_ns=now+3,
                        receipt_sha256=charge['terminal_evidence_sha256'],**common)
        append('TERMINAL',now+3,dict(link,attempt_id=aid,evidence=terminal))
        proof = dict(status='completed',charged_micro=charge['charged_micro'],charge_basis='provider-ledger',
                     charge_evidence=STORE.AD.ref(receipt['settlement']['charge_evidence']))
        record.update(proof)
        end = append('SETTLE',now+4,dict(link,attempt_id=aid,terminal_evidence_sha256=terminal['receipt_sha256'],**proof))
        receipt['settlement'].update(reservation_event_sha256=reservation,terminal_event_sha256=end)
        C.F._seal(receipt,pins)
    return dict(args,requests=requests,journal=log,scope_sha256=digest)


class Tests(unittest.TestCase):
    def test_serial_paint_charges_and_reserved_positions_stay_held(self):
        args = paint_history()
        before = deepcopy(args)
        held = R.paint_history(**args)
        self.assertEqual(args,before)
        self.assertEqual(held['status'],'HELD')
        self.assertEqual(held['request_id'],args['requests'][-1][0])
        self.assertEqual(held['counters'],args['counters'])
        self.assertTrue(all(held[k] is False for k in ('execution_authorized','provider_authorized',
                        'media_authorized','spend_authorized','art_approved','release_authorized')))
        # The ordinary reader of existing guard evidence still rejects history.
        event = args['journal']['events'][5]
        r = event['body']
        with self.assertRaisesRegex(ValueError,'prior charge'):
            R._decisions(r,r['guard_pins'],r['authorization'],args['requests'][1][1],event['time_ns'])
        # Both decisions agree, all journal links are recomputed, but the
        # second reservation overstated the first settlement's actual cost.
        with self.assertRaisesRegex(ValueError,'prior charge'):
            R.paint_history(**paint_history(conflict=True))
        for change in ('omit','reorder','receipt','target','scope','parent','head','tools','counter'):
            a = deepcopy(args)
            first,second,target = a['requests']
            if change=='omit':
                a['requests'].pop(0)
            elif change=='reorder':
                a['requests'][:2] = [second,first]
            elif change=='receipt':
                a['rows'][1]['settlement']['reservation_event_sha256'] = G.digest('other')
            elif change=='target':
                a['pins'][target[0]]['sha256'] = G.digest('other')
            elif change=='scope':
                a['scope_sha256'] = G.digest('other')
            elif change=='parent':
                a['charge_ids'].reverse()
            elif change=='head':
                target[1]['position']['store_head'] = first[1]['position']['store_head']
            elif change=='tools':
                a['pins'][first[1]['request']['scope']['execution_refs'][0]['id']]['fp'] = G.digest('other')
            else:
                a['counters']['prior_spent_micro'] -= 1
            with self.subTest(change=change),self.assertRaises(ValueError):
                R.paint_history(**a)

    def test_exact_prior_at_every_phase_no_fresh_use(self):
        doc,body,auth,guards = journal()
        original = deepcopy((doc,body,auth,guards))
        for n,phase in enumerate(R.PHASES,1):
            with self.subTest(phase=phase):
                short = partial(doc,n)
                current = fixture.scan(short)
                prior, actual = R._cut(short,current,body,auth,guards)
                self.assertEqual(actual,phase)
                self.assertEqual(prior,fixture.metadata()[2])
                with self.assertRaises(ValueError):
                    R.I._position(body,current)
        self.assertEqual((doc,body,auth,guards),original)

    def test_environment_claims_cannot_be_inferred(self):
        doc,body,auth,guards = journal()
        current = fixture.scan(doc)
        for flags in (dict(plate=True),dict(plate=True,cel=True),dict(plate=1),dict(cel=True)):
            with self.subTest(flags=flags), self.assertRaises(ValueError):
                R._cut(doc,current,body,auth,guards,**flags)

    def test_changed_reservation_or_stale_head(self):
        doc,body,auth,guards = journal()
        now = fixture.scan(doc)
        for k in guards:
            with self.subTest(guard=k),self.assertRaises(ValueError):
                R._cut(doc,now,body,auth,dict(guards,**{k:G.digest('foreign')}))
        with self.assertRaises(ValueError):
            R._cut(doc,fixture.scan(partial(doc,2)),body,auth,guards)
        b = deepcopy(body)
        b['position']['store_head'] = now['head']
        with self.assertRaises(ValueError):
            R._cut(doc,now,b,auth,guards)
        with self.assertRaises(ValueError):
            R._cut(doc,now,dict(body,source_event='elsewhere'),auth,guards)

    def test_chain_valid_conflicting_guard_decisions(self):
        for field,value in (('status','BLOCKED'),('may_launch',True),('may_reserve',False),
                            ('fixture',True),('budget_version',True),('guard','wrong'),
                            ('provider_invoked',True),('trust_sha256',G.digest('foreign')),
                            ('code','refusal'),('signed_events',[]),('inputs',{})):
            doc,body,auth,guards = journal()
            short = partial(doc,1)
            first, = short['events']
            first['body']['issued_decision'][field] = value
            first.pop('hash')
            short['head'] = first['hash'] = STORE.sha(first)
            current = fixture.scan(short)
            with self.subTest(field=field),self.assertRaises(ValueError):
                R._cut(short,current,body,auth,guards)

    def test_changed_deadline_or_uncertain_terminal(self):
        for n in (1,4):
            doc,body,auth,guards = journal()
            short = partial(doc,n)
            last = short['events'][-1]
            if n == 1:
                last['body']['provider_decision']['reservation']['deadline_ns'] += 1
            else:
                last['body']['evidence']['outcome'] = 'unknown'
            last.pop('hash')
            short['head'] = last['hash'] = STORE.sha(last)
            current = fixture.scan(short)
            with self.assertRaises(ValueError):
                R._cut(short,current,body,auth,guards)

    def test_no_fallback_when_settlement_is_registered(self):
        from studio import typed_design_requests as TD, provider_settlement_stage as PBS
        doc,body,_,_ = journal()
        rid = 'shared'
        sid = PBS._ids(TD.ROLE,rid)[PBS.SETTLEMENT]
        m = SimpleNamespace(path='inert',d={'artifacts':{sid:{'draft':True}}})
        p = {}
        args = m,p,TD.JOB,[TD.JOB],dict(body,id=TD.JOB),rid,fixture.scan(doc)
        with self.assertRaises(ValueError):
            R.pending(*args)
        with TD.PRQ._published_check(m,p):
            self.assertIsNone(R.pending(*args))
            with self.assertRaises(ValueError):
                R.pending(m,{},*args[2:])
        with self.assertRaises(ValueError):
            R.pending(*args)


if __name__ == '__main__':
    unittest.main()
