"""Unsigned original setup and inert, untrusted decision rosters only."""
from copy import deepcopy
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_story_advance as F
from regress.source_fixture_helpers import pin
from studio import typed_actor_owner_requests as A


def example(ids,kind):
    # For IR.groups presentation only. This object cannot satisfy pending().
    records = {i:dict(pin(i,kind),draft=False) for i in ids}
    return SimpleNamespace(project='TEST-ONLY-PRIVATE',d=dict(artifacts=records,
        source=dict(event='TEST-ONLY-EVENT',scope={'test_only':True}),scope_id='TEST-ONLY-SCOPE'))


class Tests(unittest.TestCase):
    command = F.Tests.command

    def test_unsigned_public_entry_and_current_declarations(self):
        home,spec = F.fixture(self)
        entry = F.F.ref(home,'original-entry.json',spec)
        row = self.command(entry)
        self.assertIn('owner-signed',row['reason'])
        self.assertNotIn('owner_request',str(row))
        project = A.PC.strict(Path(row['project']['path']).read_bytes())
        targets = A._targets(project,home)
        self.assertEqual(len(set(targets.values())),3)
        self.assertEqual(targets[A.TD.SI.MODE],A.TD.SI.MODE)
        self.assertEqual(targets[A.TD.JOB],A.TD.JOB)
        plan, = set(targets)-{A.TD.SI.MODE,A.TD.JOB}
        by = {s['id']:s for s in project['stages']}
        self.assertEqual(by[plan]['makes'][0]['kind'],A.OA.KIND)
        inert = example([targets[plan],A.TD.SI.MODE],A.OA.KIND)
        self.assertRaises(ValueError,A.pending,inert,project,home,[])
        self.assertRaises(ValueError,A.pending,None,project,home,[])
        for sid in (plan,A.TD.SI.MODE,A.TD.JOB):
            bad = deepcopy(project)
            stage = next(s for s in bad['stages'] if s['id']==sid)
            stage['inputs'][0],stage['inputs'][1] = stage['inputs'][1],stage['inputs'][0]
            self.assertRaises(ValueError,A._targets,bad,home)
        self.assertRaises(ValueError,A._targets,dict(project,stages=project['stages']+[by[plan]]),home)

    def test_original_roster_has_no_future_intent_or_spending(self):
        ids = [A.TD.SI.MODE,'test-only-original-owner-intent']
        m = example(ids[:1],A.OA.KIND)
        first = A._group(m,A.IR.DESIGN,ids[:1],ids[:1])
        self.assertEqual((first['item_count'],first['pending_count']),(1,1))
        self.assertRaises(ValueError,A._group,m,A.IR.DESIGN,ids,ids)
        m = example(ids,A.OA.KIND)
        before = deepcopy(m.d)
        summary = A._group(m,A.IR.DESIGN,ids,ids)
        self.assertEqual(summary['request_sha256'],A.IR.SG.digest(A.IR.owner_request(m,A.IR.DESIGN)))
        self.assertEqual((summary['item_count'],summary['pending_count']),(2,2))
        self.assertEqual(A._group(m,A.IR.DESIGN,ids,ids[:1])['item_count'],2)
        self.assertEqual(m.d,before)
        self.assertNotIn('TEST-ONLY',str(summary))
        self.assertNotIn(ids[0],str(summary))
        self.assertNotIn(ids[1],str(summary))
        for wrong in ([],ids[:1],ids+ids[:1]):
            self.assertRaises(ValueError,A._group,m,A.IR.DESIGN,wrong,wrong)
        self.assertRaises(ValueError,A._group,m,A.IR.DESIGN,ids,['another-actor'])
        self.assertRaises(ValueError,A._group,m,A.IR.START,ids,ids)
        m.d['source']['event'] = 'TEST-ONLY-RENEWAL'
        changed = A._group(m,A.IR.DESIGN,ids,ids)
        self.assertNotEqual(changed['request_sha256'],summary['request_sha256'])
        m.d['artifacts'][ids[0]]['fp'] = 'c'*64
        self.assertNotEqual(A._group(m,A.IR.DESIGN,ids,ids)['request_sha256'],changed['request_sha256'])
        m.d['artifacts'][ids[0]]['draft'] = True
        self.assertRaises(ValueError,A._group,m,A.IR.DESIGN,ids,ids)

    def test_dispatch_is_only_an_unapproved_direct_decision(self):
        ids = [A.TD.JOB]
        m = example(ids,A.DD.JOB_KIND)
        request = A.IR.owner_request(m,A.IR.START)
        self.assertEqual([r['gate'] for r in request['items']],[A.AD.AUTH_GATE])
        summary = A._group(m,A.IR.START,ids,ids)
        self.assertEqual(summary['request_sha256'],A.IR.SG.digest(request))
        self.assertTrue(summary['individual_gate_replay_required'])
        self.assertNotIn('items',summary)
        for k in ('approved','provider_authorized','execution_authorized','release_authorized'):
            self.assertIs(summary[k],False)
        held = dict(F.T.CA.held('test-only'),owner_request=summary)
        row = F.T._finish(None,None,None,{},1,held,[dict(state='BLOCKED')])
        self.assertEqual(row['status'],'HELD')
        self.assertEqual(row['runner_exit'],1)
        self.assertIsNone(row['continuation']['next_project'])
        m.d['artifacts'].update(example(['another-job'],A.DD.JOB_KIND).d['artifacts'])
        self.assertRaises(ValueError,A._group,m,A.IR.START,ids,ids)
        self.assertRaises(ValueError,A._group,m,A.IR.START,['another-job'],['another-job'])


    def test_component_owner_keeps_every_current_dispatch(self):
        # Unsigned declarations from the actual one-scene entry. No fake grants,
        # settled delivery, candidate files, reviewer packets or authorizations.
        from regress import typed_single_actor_setup as setup, typed_component_transport as C
        worker = setup.Tests()
        self.addCleanup(worker.doCleanups)
        base,h,s,jobs,pack,pins,recipes = setup.fixture(worker)
        who, = s['cast']
        early = C.TC.continuation(base,h,s,jobs,pack,pins,recipes)
        project = early['project']
        scope = C.TA.runtime_scope(project,h)
        requests = C.T.continuation(project,h,scope,jobs,pack,pins,recipes)['requests']
        q, = requests
        job = q['inputs'][0]
        doc,units,current = C.inert_batch(project,h,q,pins,recipes[who]['state'])
        ids = [A.TD.JOB,job]
        m = example(ids,A.DD.JOB_KIND)
        for i in ids:
            m.d['artifacts'][i].update(current[i])
        before = deepcopy(m.d)
        args = (m,project,scope['cast'],requests,{job:doc},current,[job])
        summary = A._component_group(*args)
        self.assertEqual((summary['item_count'],summary['pending_count']),(2,1))
        self.assertEqual(summary['request_sha256'],A.IR.SG.digest(A.IR.owner_request(m,A.IR.START)))
        self.assertEqual(m.d,before)
        self.assertTrue(summary['individual_gate_replay_required'])
        self.assertFalse(any(summary[k] for k in
            ('approved','provider_authorized','execution_authorized','release_authorized')))
        for private in [*ids,*units,who,str(h),'TEST-ONLY','items']:
            self.assertNotIn(private,str(summary))
        for fake in (None,m):
            self.assertRaises(ValueError,A.pending_components,fake,project,h,scope,[],{})
        self.assertRaises(ValueError,A._group,m,A.IR.START,ids,[job])
        for change in ([],ids,[job,job],[A.TD.JOB],['foreign']):
            self.assertRaises(ValueError,A._component_group,*args[:-1],change)
        for change in ([],requests+requests,[dict(q,params=dict(q['params'],role=C.T.ROLE+'other'))]):
            self.assertRaises(ValueError,A._component_group,*args[:3],change,*args[4:])
        foreign = deepcopy(m)
        foreign.d['artifacts'].update(example(['unknown'],A.DD.JOB_KIND).d['artifacts'])
        self.assertRaises(ValueError,A._component_group,foreign,*args[1:])
        for i in ids:
            other = deepcopy(m)
            other.d['artifacts'][i]['fp'] = A.PC.digest(['stale',i])
            self.assertRaises(ValueError,A._component_group,other,*args[1:])
        for changed in (doc['jobs'][:-1],doc['jobs'][::-1],doc['jobs']*2):
            bad = dict(doc,jobs=changed)
            bad['jobs_sha256'] = A.PC.digest({k:v for k,v in bad.items() if k!='jobs_sha256'})
            self.assertRaises(ValueError,A._component_group,*args[:4],{job:bad},current,[job])
        self.assertFalse(list(h.rglob('*.png')))

    def test_no_decision_route_on_run_faults(self):
        project = dict(stages=[dict(id='next',makes=[dict(id='downstream')])])
        blocked = [dict(state='BLOCKED',stage='next')]
        release = dict(blocked=True,source_authorised=True,problems=[])
        report = dict(unlinked=[],released=None,release=release,files={})
        self.assertTrue(A.held_run(project,1,report,blocked))
        absent = dict(code='LINEAGE FAIL',gate='LIN-01',artifact='downstream')
        held = dict(report,release=dict(release,problems=[absent]))
        self.assertTrue(A.held_run(project,1,held,blocked))
        self.assertFalse(A.held_run(project,1,dict(held,files={'downstream':{}}),blocked))
        for change in (dict(source_authorised=False),dict(blocked=False),
                       dict(problems=[dict(absent,artifact='wrong')]),
                       dict(problems=[dict(absent,gate='LIN-06')]),
                       dict(problems=[dict(code='LINEAGE FAIL')])):
            self.assertFalse(A.held_run(project,1,dict(report,release=dict(release,**change)),blocked))
        self.assertFalse(A.held_run(project,1,dict(report,unlinked=['test']),blocked))
        self.assertFalse(A.held_run(project,1,report,blocked+[dict(state='FAILED',stage='bad')]))
        self.assertFalse(A.held_run(project,1,report,[]))
        self.assertFalse(A.held_run(project,3,report,blocked))


if __name__=='__main__':
    unittest.main()
