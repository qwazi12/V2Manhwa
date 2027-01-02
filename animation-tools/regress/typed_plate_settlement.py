"""Unsigned environment declarations and receipt shapes. No private artifacts."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress import production_cels as F, chapter_environment_returns as B
from regress import typed_plate_provider as V
from studio import typed_plate_settlement as S

E = S.E


def refresh(auth,content,charge):
    """Rehash inert metadata only, never a live job approval or settlement."""
    auth['authorization_sha256'] = S.P.AD.digest({k:v for k,v in auth.items() if k!='authorization_sha256'})
    content['authorization_sha256'] = charge['authorization_sha256'] = auth['authorization_sha256']


def fixture(n):
    _,_,pins,work,_ = B.fixture(ROOT,B.order('local',0,1))
    pins['source'] = B.pin('source','story-source')
    refs = [pins['analysis'],pins['source']]
    for job in work['jobs']:
        job['scope']['source_refs'] = refs
    B.seal(work)
    items = [work['jobs'][n]['id']]
    wp = pins['work']
    ip = B.pin('intent-'+str(n),E.NEI.INTENT)
    model = dict(provider='fixture',model='fixture',version='one',adapter='future-adapter',
                 tool='fixture',executable_sha256='1'*64)
    intent = dict(partition=E.NEI.partition_id(wp,items),work_order=wp,
                  intent=dict(format=E.ED.INTENT,model=model,work_jobs=items))
    jobs = E.ED.recipe(work,wp,intent['intent'],ip,refs)
    part = work,wp,intent,ip,jobs,items
    jid,rid = 'job-'+str(n),'request-'+str(n)
    job, = jobs['jobs']
    inputs = [jid,wp['id'],ip['id'],*[p['id'] for p in refs],*S.TD.PRQ.TOOLS]
    pins[ip['id']] = ip
    pins[jid] = B.pin(jid,E.DD.JOB_KIND,E.W.sha(E.W.canon(jobs)+b'\n'))
    _,_,_,_,auth,_,content,charge = F.data()
    auth.update(job_set=pins[jid],jobs=[job['id']],work_claims=S._partition(*part),
                inputs=[pins[i] for i in sorted(inputs[1:-len(S.TD.PRQ.TOOLS)])])
    charge['budget_key'] = S.AT.budget_key(auth)
    content['files'][0].update(job=job['id'],canvas=job['canvas'])
    refresh(auth,content,charge)
    terminal = S.PBS._ids(S.ROLE,rid)[S.PBS.TERMINAL]
    pins[terminal] = B.pin(terminal,S.PBS.TERMINAL,charge['terminal_evidence_sha256'])
    pins[rid] = B.pin(rid,S.TD.PRQ.KIND,auth['provider_request_sha256'])
    stage = dict(id=rid,inputs=list(inputs),makes=[S.TD.PRQ.declaration(rid,S.ROLE)])
    project = dict(name=auth['project'],source=dict(origin=S.TD.SAS.OS.ORIGIN),
                   environment_mode='native-generated',character_order_scope={},
                   stages=[dict(id=S.TD.JOB),stage])
    return part,(project,rid,inputs,deepcopy(pins),jobs,auth,content,charge)


class Tests(unittest.TestCase):
    def test_two_ordered_requests_and_unsigned_hold(self):
        project,scope,req = V.fixture()
        jobs = ['job-0','job-1']
        stages = len(project['stages'])
        requests = []
        groups = []
        for n in range(2):
            for step in range(1+len(V.E.KINDS)):
                project,scope,batch = V.advance(project,scope,req)
                self.assertEqual(len(batch),1)
                if step==0:
                    requests.append(batch[0]['id'])
                graph = V.graph(project)
                order,issued,done = S._progress(graph)
                self.assertEqual(order,jobs)
                self.assertEqual(list(issued),jobs[:n+1])
                self.assertEqual(list(issued.values()),requests)
                self.assertEqual(done,n+int(step==len(V.E.KINDS)))
                if n==0:
                    with self.assertRaises(ValueError):
                        S._requests(graph)
            groups.append(project['stages'][stages:])
            stages = len(project['stages'])
            if n==0:
                with self.assertRaisesRegex(ValueError,'independently authorized current stage'):
                    S.prefix_current(None,project,graph,jobs,{})
        self.assertEqual(S._requests(graph),dict(zip(jobs,requests)))
        with self.assertRaisesRegex(ValueError,'independently authorized current stage'):
            S.current(None,project,graph,jobs,{})
        first,second = groups
        start = project['stages'][:-(len(first)+len(second))]
        for tail in (second,second+first,first[:1]+second[:1],first[:-1]+second):
            with self.assertRaises(ValueError):
                S._progress(V.graph(dict(project,stages=start+tail)))
        changed = deepcopy(graph)
        changed[0][requests[0]]['inputs'][0] = 'job-1'
        with self.assertRaises(ValueError):
            S._requests(changed)
        changed = deepcopy(graph)
        changed[0][jobs[1]]['diagnostic'] = True
        with self.assertRaises(ValueError):
            S._progress(changed)

    def test_exact_prior_settlement_and_distinct_future_claims(self):
        # Inert shapes after a hypothetical journal scan. No signer or grant.
        _,a = fixture(0)
        _,b = fixture(1)
        b[5]['reservation']['attempt_id'] = b[6]['attempt_id'] = b[7]['attempt_id'] = 'attempt-2'
        refresh(*b[5:])
        auth = a[5]
        pins = {x[5]['job_set']['id']:x[5]['job_set'] for x in (a,b)}
        claims = {x[5]['job_set']['id']:x[5]['work_claims'] for x in (a,b)}
        first,second = claims
        aid = auth['reservation']['attempt_id']
        prior = dict(attempts={aid:dict(key='ledger',authorization=auth,uncertain=False,
                     begin=True,started=True,terminal=dict(outcome='completed'))},
                     ledgers={'ledger':dict(rows=[dict(attempt_id=aid,status='completed')])})
        self.assertEqual(S._history(b[5],claims,pins,prior),{first:auth})
        empty = dict(attempts={},ledgers={})
        self.assertEqual(S._history(a[5],claims,pins,empty),{})
        with self.assertRaises(ValueError):
            S._history(b[5],claims,pins,empty)
        with self.assertRaises(ValueError):
            S._history(a[5],claims,pins,prior)
        # A different registration of a later view is still already paid.
        alias = deepcopy(prior)
        shadow = alias['attempts'][aid]['authorization'] = deepcopy(b[5])
        shadow['job_set']['id'] = 'other-registration'
        shadow['reservation']['attempt_id'] = aid
        with self.assertRaisesRegex(ValueError,'source-view'):
            S._history(a[5],claims,pins,alias)
        for change in ('partial','uncertain','terminal','stale','swapped','reused','duplicate','unfinished'):
            changed = deepcopy(prior)
            expected = deepcopy(claims)
            row = changed['attempts'][aid]
            if change=='partial':
                row['authorization']['jobs'] = []
            elif change=='uncertain':
                row['uncertain'] = True
            elif change=='terminal':
                row['terminal']['outcome'] = 'failed'
            elif change=='stale':
                row['authorization']['job_set']['version'] += 1
            elif change=='swapped':
                row['authorization'] = b[5]
            elif change=='reused':
                key = 'source_view_sha256'
                expected[second]['rows'][0][key] = expected[first]['rows'][0][key]
            elif change=='duplicate':
                duplicate = changed['attempts']['again'] = deepcopy(row)
                duplicate['authorization']['reservation']['attempt_id'] = 'again'
                changed['ledgers']['ledger']['rows'].append(dict(attempt_id='again',status='completed'))
            else:
                changed['ledgers']['ledger']['rows'][0]['status'] = 'reserved'
            with self.subTest(change=change),self.assertRaises(ValueError):
                S._history(dict(b[5],work_claims=expected[second]),expected,pins,changed)

    def test_foreign_or_stale_partition_and_rehashed_claims(self):
        a,active = fixture(0)
        b,other = fixture(1)
        self.assertNotEqual(a[2]['partition'],b[2]['partition'])
        for part,args in ((a,active),(b,other)):
            before = deepcopy(args)
            rows = S.receipts(*args)
            self.assertEqual(list(rows.values()),args[6]['files'])
            self.assertEqual(S._partition(*part),args[5]['work_claims'])
            self.assertFalse(args[4]['provider_authorized'])
            self.assertFalse(args[5]['may_launch'])
            self.assertEqual(args,before)
        for n in (2,3,4,5):
            bad = list(a)
            bad[n] = b[n]
            with self.subTest(index=n),self.assertRaises(ValueError):
                S._partition(*bad)
        for change in ('missing','other','source','work','view','duplicate','attempt','charge','receipt'):
            args = deepcopy(active)
            project,rid,inputs,pins,jobs,auth,content,charge = args
            if change=='missing':
                del auth['work_claims']
            elif change=='other':
                auth['work_claims']['rows'][0]['work_job'] = b[-1][0]
            elif change=='source':
                pins['source']['version'] += 1
            elif change=='work':
                pins['work']['version'] += 1
            elif change=='view':
                auth['work_claims']['rows'][0]['source_view_sha256'] = other[5]['work_claims']['rows'][0]['source_view_sha256']
            elif change=='duplicate':
                content['files'] *= 2
            elif change=='attempt':
                content['attempt_id'] = 'other'
            elif change=='charge':
                charge['budget_key'] = 'e'*64
            else:
                content['files'][0]['job'] = other[5]['jobs'][0]
            refresh(auth,content,charge)
            with self.subTest(change=change),self.assertRaises(ValueError):
                S.receipts(*args)


if __name__=='__main__':
    unittest.main(verbosity=2)
