"""Unsigned declaration and receipt-shape tests. Only temporary text and JSON.

No registered returns, signing, media files, journal access or worker calls.
The runner declares every billing stage. No returned evidence has been approved.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_design_requests as F, inert_receipt_inputs as C
from studio import typed_return_requests as T

TD,PC,DD,DR,RUN = T.TD,T.PC,T.DD,T.DR,T.RUN


def _prepared_projection(test):
    """Share only the initial CLI projection within a class, never a test mutation."""
    cls = type(test)
    if '_prepared_cast' not in vars(cls):
        maker = F.Tests()
        cls.addClassCleanup(maker.doCleanups)
        home,p,s = maker.prepared()
        doc = maker.compose(home,p,s,128)
        cls._prepared_cast = home,doc,PC.sha((home/'successor.json').read_bytes())
        cls.addClassCleanup(delattr,cls,'_prepared_cast')
    home,doc,digest = cls._prepared_cast
    result = deepcopy(doc)
    loaded,_,_ = RUN.load(home/'successor.json',home/'out',expected_project_sha=digest)
    F.F.APP.verify_data_graph(loaded)
    test.assertEqual(loaded,result['project'])
    test.assertEqual(result['project_sha256'],PC.digest(loaded))
    test.assertEqual(result['scope_sha256'],PC.digest(result['scope']))
    return home,result


def _base(test,projection=None):
    home,result = _prepared_projection(test) if projection is None else projection
    p,s = result['project'],result['scope']
    jobs = F.design_document(p,home,s)
    added = {d['role']:d['stage'] for d in result['added']}
    request = added[TD.ROLE]
    budget,ledger = (added[k] for k in TD.POSITIONS)
    preflight = added[TD.PREFLIGHT]

    executor = added['scene-design-executor']
    auth = added['scene-design-authorization']
    test.assertEqual(F.R.stage(p,auth)['inputs'],
                     [TD.JOB,request,budget,preflight,added['scene-design-readiness'],ledger])
    test.assertEqual(F.R.stage(p,added['scene-design-started'])['inputs'],[auth,executor])
    content,terminal = added['scene-design-terminal-content'],added['scene-design-terminal']
    from studio import provider_settlement_stage as PBS
    record,bill,charge,settled = [added[k] for k in PBS.roles(TD.ROLE)]
    test.assertEqual(F.R.stage(p,record)['guard_inputs'],[terminal])
    for i,inputs in [(record,[auth]),(bill,[auth,request,record]),(charge,[auth,terminal,bill]),
                     (settled,[auth,terminal,charge,content])]:
        test.assertEqual(F.R.stage(p,i)['inputs'],inputs)
        test.assertTrue(PBS.verify_declaration(p,F.R.stage(p,i)))
    test.assertEqual(s['project_sha256'],PC.digest(p))
    return home,p,s,jobs


def fixture(test,*,projection=None):
    """A full declaration graph only, usable by later observation planner controls."""
    home,p,s,jobs = _base(test,projection)
    ids,owners,_ = T._selection(p,T._graph(p,home))
    groups = T._groups(p,jobs,ids,owners)
    for name,batch in groups.items():
        test.assertEqual(T._next(T._graph(p,home),groups),(name,batch))
        p = T._extend(p,home,batch)
        s['auxiliary'].extend(q['id'] for q in batch)
    s['project_sha256'] = PC.digest(p)
    T.validate(p,home,jobs)
    return home,p,s,jobs


def receipts(p,jobs):
    """No signature, actual authorization, returned bytes or live journal."""
    return C.records(p['name'],C.pin(TD.JOB,DD.JOB_KIND),jobs['jobs'])


class Tests(unittest.TestCase):
    home = F.Tests.home
    prepare = F.Tests.prepare
    next_metadata = F.Tests.next_metadata
    compose = F.Tests.compose
    prepared = F.Tests.prepared

    def test_ordinary_setup_holds(self):
        h,result = _prepared_projection(self)
        hold, = [r for r in result['remaining'] if r['role']==T.SOURCE]
        self.assertEqual(hold['blocker'],'CURRENT_SETTLED_DESIGN_REQUIRED')
        self.assertFalse(hold['proposal'] or hold.get('proposals') or hold['execution_authorized']
                         or hold['provider_authorized'] or hold['media_authorized'])
        no_settlement = deepcopy(result['project'])
        no_settlement['stages'] = [s for s in no_settlement['stages'] if not any(
            o['kind']==DR.EVIDENCE['settlement_attestation'] for o in s.get('makes',()))]
        self.assertFalse(T.applies(no_settlement))
        self.assertTrue(T.applies(result['project']))
        self.assertFalse(T._declared(T._graph(result['project'],h)))
        h,p,s,jobs = _base(self)
        self.assertTrue(T.applies(p))
        held = T.after_run(None,p,h,None,s['project_sha256'],[])
        self.assertEqual(held['status'],'HELD')
        self.assertIsNone(held['next_project'])
        with self.assertRaises(ValueError):
            T.validate(p,h,jobs)

    def test_exact_cast_and_return_modes(self):
        h,p,s,jobs = fixture(self)
        graph = T._graph(p,h)
        by,_,_,_,selected,guards = graph
        self.assertEqual(len(s['cast']),2)
        self.assertFalse(T.applies(p))
        self.assertNotIn(T.PACK,s['bindings'])
        self.assertEqual(len(T._declared(graph)),2*len(jobs['jobs'])+2)
        self.assertEqual(list(selected[T.PACK]),[TD.JOB,T.BATCH])
        self.assertFalse(RUN.media_stage(by[T.BATCH]) or RUN.media_stage(by[T.PACK]))
        ids,owners,_ = T._selection(p,graph)
        T._start_guard(graph,ids,owners)
        for k in ('terminal_evidence','terminal_attestation'):
            bad = deepcopy(p)
            worker = F.R.stage(bad,owners[ids[k]])
            worker['guard_inputs'] = []
            with self.assertRaises(ValueError):
                T.validate(bad,h,jobs)
        direct = [ids[k] for k in DR.EVIDENCE]
        raw = [T.raw_id(j['id']) for j in jobs['jobs']]
        self.assertEqual(list(selected[T.BATCH]),direct+raw)
        for j,i in zip(jobs['jobs'],raw):
            src = by[i]['inputs'][-1]
            self.assertEqual(by[src]['makes'],[DR.original_declaration(j,src)])
            self.assertEqual(by[i]['makes'],[DR.declaration(j,i)])
            self.assertTrue(RUN.media_stage(by[src]) and RUN.media_stage(by[i]))
            self.assertEqual(list(selected[src]),direct)
            self.assertEqual(list(selected[i]),direct+[src])
            self.assertFalse(guards[src] or guards[i])
        for consumer in (T.checked,T.for_observation):
            with self.assertRaises(ValueError):
                consumer(None,p,h)

    def test_reject_substitution(self):
        h,p,_,jobs = fixture(self)
        first,second = [T.raw_id(j['id']) for j in jobs['jobs'][:2]]
        for change in ('source','side','missing','renamed','swapped','diagnostic','settlement','guard',
                       'missing-start','missing-billing','boolean-retries','float-retries'):
            other = deepcopy(p)
            by = {st['id']:st for st in other['stages']}
            started, = [i for i,row in by.items() if any(o['kind']=='provider-process-start-attestation'
                                                          for o in row.get('makes',()))]
            if change=='source':
                by[first]['inputs'][-1] = by[first]['needs'][-1] = by[second]['inputs'][-1]
            if change in ('boolean-retries','float-retries'):
                by[by[first]['inputs'][-1]]['retries'] = False if change=='boolean-retries' else 0.0
            if change=='side':
                d = by[first]['makes'][0]['draws']
                d['side'] = 'R' if d['side']=='L' else 'L'
            if change=='missing':
                by[T.BATCH]['inputs'].pop()
                by[T.BATCH]['needs'].pop()
            if change=='renamed':
                by[T.PACK]['makes'][0]['path'] = 'foreign.json'
            if change=='swapped':
                by[T.PACK]['inputs'].reverse()
            if change=='diagnostic':
                by[by[started]['inputs'][0]]['diagnostic'] = True
            if change=='settlement':
                settlement = by[next(i for i in by[first]['inputs'] if i.startswith('provider-settlement-attestation-'))]
                charge, = [i for i in settlement['inputs'] if i.startswith('provider-charge-attestation-')]
                settlement['inputs'].remove(charge)
                settlement['needs'].remove(charge)
            if change=='guard':
                terminal = next(i for i in by[first]['inputs'] if i in by and any(
                    o['kind']==DR.EVIDENCE['terminal_attestation'] for o in by[i].get('makes',())))
                by[first]['inputs'].remove(terminal)
                by[first]['guard_inputs'] = [terminal]
            if change=='missing-start':
                other['stages'].remove(by[started])
            if change=='missing-billing':
                bill, = [st for st in by.values() if st['id'].startswith('provider-charge-source-')]
                record, = [i for i in bill['inputs'] if i.startswith('provider-billing-record-')]
                bill['inputs'].remove(record)
                bill['needs'].remove(record)
            with self.subTest(change=change),self.assertRaises(ValueError):
                T.validate(other,h,jobs)

    def test_reject_incomplete_or_wrong_receipts(self):
        _,p,_,jobs = _base(self)
        evidence = receipts(p,jobs)
        self.assertEqual(list(T._receipts(p,jobs,*evidence)),[j['id'] for j in jobs['jobs']])
        for change in ('missing','duplicate','reordered','wrong-job','wrong-attempt','canvas','size',
                       'over-limit','incomplete','foreign-charge','hash','foreign-source','reused-bytes'):
            a,t,c = deepcopy(evidence)
            doc = deepcopy(jobs)
            rows = t['files']
            if change=='missing':rows.pop()
            if change=='duplicate':rows.append(rows[0])
            if change=='reordered':rows.reverse()
            if change=='wrong-job':rows[0]['job']=PC.digest('foreign')
            if change=='wrong-attempt':t['attempt_id']='other'
            if change=='canvas':rows[0]['canvas']=[1,1]
            if change=='size':rows[0]['bytes']=True
            if change=='over-limit':c['charged_micro']=a['reservation']['reserved_micro']+1
            if change=='incomplete':t['status']='failed'
            if change=='foreign-charge':c['provider_request_sha256']=PC.digest('other')
            if change=='hash':rows[0]['sha256']='missing'
            if change=='reused-bytes':rows[0]['sha256']=rows[1]['sha256']
            if change=='foreign-source':
                next(r for r in doc['references'] if r['kind']=='data')['sha256']=PC.digest('other')
                doc['jobs_sha256']=PC.digest({k:v for k,v in doc.items() if k!='jobs_sha256'})
            with self.subTest(change=change),self.assertRaises(ValueError):
                T._receipts(p,doc,a,t,c)


if __name__=='__main__':
    unittest.main()
