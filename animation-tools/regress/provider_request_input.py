"""Structural JSON and refusal cases only. No trust, signing or live store.
No provider, model, private input, credentials, media, worker or budget calls.
"""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
import gateset
from assets import design_dispatch as DD
from studio import provider_request_input as I

G,AD,STORE = I.G,I.AD,I.STORE
NOW = 111_000_000_000


def record(i,kind):
    return dict(id=i,kind=kind,version=1,fp=G.digest(['pin',i]),sha256=G.digest(['content',i]),
                draft=False,parents=[])


def metadata(design=True):
    """An unsigned item. Paths and reference IDs are inert strings."""
    root = 'metadata'
    job = record('work',DD.JOB_KIND if design else I.CEL.JOB_KIND)
    parent = record('selected','data')
    job['parents'] = [{k:parent[k] for k in ('id','version','fp','sha256')}]
    tools = [record(k+':absent',k) for k in ('provider-executable','provider-config','provider-command','provider-model')]
    records = {a['id']:a for a in [job,parent,*tools]}
    scope = dict(project=root,stage=DD.STAGE if design else AD.STAGE,role=DD.ROLE if design else AD.ROLE,
                 operation=AD.OPERATION,provider='gemini-api',model='metadata-only',
                 auth_channel=G.PROVIDERS['gemini-api'],executable='/absent/approved-gemini-broker',
                 executable_version='inert',executable_sha256=tools[0]['sha256'],
                 config_sha256=tools[1]['sha256'],command_sha256=tools[2]['sha256'],
                 source_refs=[AD.ref(job),AD.ref(parent)],execution_refs=[AD.ref(t) for t in tools],
                 environment=dict(G.ENV))
    units = [G.digest('unit')]
    closure = G.digest('closure')
    adapter = 'metadata-only'
    work = AD.work_key(root,AD.pin(job),units,closure,G.digest(scope),adapter)
    q = dict(format='provider-request-1',scope=scope,attempt_id=AD.attempt_id(work,1),ordinal=1,
             timeout_ms=2000,quote_micro=3,quota_units=2,credit_units=1)
    identity = dict(project=root)
    head = STORE.init_head(identity,'live')
    journal = dict(format=STORE.FORMAT,identity=identity,mode='live',head=head,events=[])
    snapshot = STORE.scan(journal,identity,'live',head)
    # Unsigned structural values only, never registered or submitted.
    budget = dict(format='provider-budget-1',project=root,id='absent-budget',version=1,
                  issued_ns=NOW-1,expires_ns=NOW+5_000_000_000,currency='USD',scope=scope,quota_unit='images',
                  max_total_micro=8,max_attempt_micro=4,max_attempts=2,max_parallel=1,
                  max_timeout_ms=3000,max_quota_units=4,allow_credits=True,max_credit_units=2)
    position = dict(store_head=head,ledger=STORE.base_ledger(budget,scope))
    source = dict(event='source-id',scope={'tag':'source'})
    art = dict(event='art-id',evidence=['inert marker'])
    rows = ['another inert marker']
    body = dict(format=I.RULES,id=job['id'],version=1,project=root,issued_ns=NOW-1,expires_ns=NOW+4_000_000_000,
                job_set=AD.pin(job),jobs=units,closure_sha256=closure,source_event=source['event'],
                source_scope_sha256=G.digest(source['scope']),owner_art_event=art['event'],
                owner_art_sha256=G.digest(art['evidence']),job_evidence_sha256=G.digest(rows),
                adapter=adapter,attempt=1,currency='USD',quota_unit='images',request=q,position=position)
    binding = dict(job=job,selected=list(records),records=records,closure=closure,source=source,art=art,
                   rows=rows,units=units)
    return body,binding,snapshot,budget


class PreRequestInput(unittest.TestCase):
    def test_unsigned_structure_only(self):
        for design in (True,False):
            b,_,snapshot,budget = metadata(design)
            frozen = deepcopy(b)
            self.assertEqual(I.conditional_item(b,NOW),dict(artifact=b['job_set'],gate=I.GATE,
                             rule_version=I.RULES,request_sha256=G.digest(b)))
            self.assertIsNone(I._position(b,snapshot))
            self.assertIsNone(I.check_guard_binding(b,snapshot['head'],G.canon(b['request']),
                                                    G.canon(b['position']['ledger']),budget))
            self.assertEqual(b,frozen)
            self.assertFalse(snapshot['attempts'])

    def test_exact_conditional_group_preserves_job_and_request(self):
        from studio import independent_reviewer as R
        b,f,_,_=metadata()
        m=SimpleNamespace(project=b['project'],d=dict(artifacts={'work':f['job']},source=f['source'],scope_id='scope'))
        item=I.conditional_item(b,NOW)
        group=R.groups(m,[item])
        self.assertFalse(group['approved'] or group['release'] or group['provider_authorized'])
        from studio import production_contract as PC
        self.assertIn(I.GATE,PC.OWNER_FLOOR)
        self.assertEqual(group['routes'][I.GATE],R.START)
        self.assertIn(dict(item,role='owner'),group['actions'][R.START])
        self.assertRaises(ValueError,R.groups,m,[item,item])
        self.assertRaises(ValueError,R.groups,m,[dict(item,artifact=dict(item['artifact'],version=2))])
        changed=deepcopy(b)
        changed['request']['quote_micro']+=1
        self.assertNotEqual(item,I.conditional_item(changed,NOW))

    def test_missing_unsigned_or_substituted_decision(self):
        b,_,_,_ = metadata()
        unsigned = I.conditional_item(b,NOW)
        for pre in (None,{},b,unsigned,dict(unsigned,verdict='NEEDS REVIEW')):
            with self.assertRaises(ValueError):
                I._decision(pre,NOW)
        with self.assertRaises(ValueError):
            I.verified(SimpleNamespace(),{},b['id'],[])
        for field in I.FIELDS.split():
            candidate = deepcopy(b)
            del candidate[field]
            with self.subTest(field=field),self.assertRaises(ValueError):
                I.check_shape(candidate,NOW)
        for field in I.REQUEST_FIELDS.split():
            candidate = deepcopy(b)
            del candidate['request'][field]
            with self.subTest(field=field),self.assertRaises(ValueError):
                I.check_shape(candidate,NOW)

    def test_invalid_amounts_and_clocks(self):
        b,_,_,_ = metadata()
        for field in ('timeout_ms','quota_units','credit_units','quote_micro','ordinal'):
            for x in (None,True,False,-1,1.5,'1'):
                q = dict(b['request'],**{field:x})
                with self.subTest(field=field,x=x),self.assertRaises(ValueError):
                    I.check_shape(dict(b,request=q),NOW)
        for change in (dict(timeout_ms=0),dict(timeout_ms=G.MAX_TIMEOUT_MS+1),dict(quota_units=0),
                       dict(ordinal=0),dict(extra=True)):
            with self.assertRaises(ValueError):
                I.check_shape(dict(b,request=dict(b['request'],**change)),NOW)
        for change in (dict(currency='other'),dict(quota_unit='unknown'),dict(attempt=True),dict(version=True),
                       dict(issued_ns=NOW+1),dict(expires_ns=NOW),dict(expires_ns=NOW+1)):
            with self.assertRaises(ValueError):
                I.check_shape(dict(b,**change),NOW)
        # A supplied zero is distinct from an absent quote or credit count.
        I.check_shape(dict(b,request=dict(b['request'],quote_micro=0,credit_units=0)),NOW)

    def test_wrong_job_or_source(self):
        b,f,_,_ = metadata()
        for change in (dict(jobs=[]),dict(jobs=b['jobs']*2),dict(jobs=[G.digest('other')]),
                       dict(job_set=dict(b['job_set'],version=2)),dict(project='elsewhere'),
                       dict(closure_sha256=G.digest('older')),dict(attempt=2)):
            with self.assertRaises(ValueError):
                I.check_shape(dict(b,**change),NOW)
        for selected in (f['selected'][:-1],f['selected']+['extra'],f['selected']*2):
            with self.assertRaisesRegex(ValueError,'selected input'):
                I._binding(b,**dict(f,selected=selected))
        wrong = deepcopy(f)
        wrong['records']['selected']['version'] += 1
        with self.assertRaisesRegex(ValueError,'absent/changed'):
            I._binding(b,**wrong)
        guard = deepcopy(f)
        guard['job']['guard_parents'] = guard['job'].pop('parents')
        guard['job']['parents'] = []
        with self.assertRaisesRegex(ValueError,'selected input'):
            I._binding(b,**guard)

    def test_swapped_or_stale_evidence(self):
        b,f,_,_ = metadata()
        for changes in (dict(source_event='old'),dict(owner_art_event='new'),
                        dict(source_scope_sha256=G.digest('another')),
                        dict(owner_art_sha256=b['job_evidence_sha256'],job_evidence_sha256=b['owner_art_sha256'])):
            with self.assertRaisesRegex(ValueError,'stale or swapped'):
                I._binding(dict(b,**changes),**f)
        changed = deepcopy(f)
        key = changed['selected'][-1]
        changed['records'][key]['sha256'] = G.digest('other')
        with self.assertRaisesRegex(ValueError,'absent/changed'):
            I._binding(b,**changed)

    def test_wrong_ledger_or_attempt(self):
        b,_,snapshot,budget = metadata()
        q = b['request']
        ledger = b['position']['ledger']
        for altered in (dict(ledger,scope_sha256=G.digest('wrong')),dict(ledger,project='wrong'),
                        dict(ledger,budget_version=True),dict(ledger,rows=[{}])):
            with self.assertRaises(ValueError):
                I.check_shape(dict(b,position=dict(b['position'],ledger=altered)),NOW)
        key = STORE.budget_key(ledger)
        for change in (dict(head=G.digest('wrong')),dict(last=NOW+1),dict(attempts={q['attempt_id']:{}}),
                       dict(ledgers={key:dict(ledger,rows=[{}])})):
            with self.assertRaises(ValueError):
                I._position(b,dict(snapshot,**change))
        actual = dict(snapshot,ledgers={key:ledger})
        other = dict(ledger,budget_sha256=G.digest('foreign'))
        with self.assertRaises(ValueError):
            I._position(dict(b,position=dict(b['position'],ledger=other)),actual)
        pins = dict(head=snapshot['head'],request=G.canon(q),ledger=G.canon(ledger),budget=budget)
        for changes in (dict(head=G.digest('older')),dict(request=G.canon(dict(q,quote_micro=4))),
                        dict(ledger=G.canon(other)),dict(budget=dict(budget,quota_unit='seconds'))):
            with self.assertRaises(ValueError):
                I.check_guard_binding(b,**dict(pins,**changes))

    def test_quote_credit_quota_timeout_above_cap(self):
        b,_,snapshot,budget = metadata()
        for change in (dict(quote_micro=5),dict(credit_units=3),dict(quota_units=5),dict(timeout_ms=3001)):
            altered = dict(b,request=dict(b['request'],**change))
            I.check_shape(altered,NOW)
            with self.subTest(change=change),self.assertRaisesRegex(ValueError,'exceeds signed budget'):
                I.check_guard_binding(altered,snapshot['head'],G.canon(altered['request']),
                                      G.canon(altered['position']['ledger']),budget)


if __name__=='__main__':
    unittest.main()
