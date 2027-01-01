"""Inert JSON only. No signing, trust, worker runs, private files or approvals.

Check the ordinary CLI at the invalid-pin barrier and its continuation at the
unsigned barrier. Separately replay real declarative planning on metadata.
"""
import contextlib
from copy import deepcopy
import io
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_metric_requests as R, typed_layout_discovery as L
from studio import typed_metric_discovery as T

F, W, RUN, D = R.F, R.W, R.RUN, T.D


def fixture(test,story):
    home = F.Tests.home(test)
    project,packet,pins = R.fixture(test,home,story)
    ref = F.ref(home,'typed-metric-input.json',project)
    current,*_ = RUN.load(ref['path'],None,expected_project_sha=ref['sha256'])
    test.assertEqual(current,project)
    graph = T.TM.PC.project_structure(current,RUN.PL.POLICY,ROOT,home)
    # Discard all supplied role labels. Discovery must find them in the graph.
    docs = [packet[k] for k in ('source_authority','source_work','owner_intent')]+packet['adoptions']
    raw = {e['pin']['id']:e['raw'] for e in docs}
    snapshot = SimpleNamespace(project=current['name'],d=dict(artifacts=pins,source=dict(event='inert-event')))
    return home,ref,current,graph,snapshot,raw


class Tests(unittest.TestCase):
    def test_auto_select_and_declare_then_route_to_layout(self):
        for story in (F.A,F.B):
            with self.subTest(scenes=len(story)):
                home,ref,project,graph,snapshot,raw = fixture(self,story)
                self.assertTrue(T.applies(project))
                fields,ids,sids,recipes = T.selection(graph)
                self.assertEqual(set(fields),T.TM.FIELDS)
                self.assertEqual(len(recipes),len(story))
                self.assertTrue(set(recipes)<=sids)
                rows,roster,records,source = L.descriptors(graph,sids)
                D._roster(graph,sids,rows,roster)
                _,products,_ = D._records_for(graph,sids,ids,records,source)
                self.assertTrue(set(ids)<=set(products))
                seen = []
                def read(i):
                    seen.append(i)
                    return raw[i]
                plan = T._plan(snapshot,project,home,fields,ids,snapshot.d['artifacts'],read)
                self.assertCountEqual(seen,list(raw))
                self.assertEqual(tuple(q['mode'] for q in plan['requests']),T.TM.MODES)
                self.assertFalse(plan['can_execute'] or plan['media_authorized'] or plan['production_release'])
                next_ref = T.CA.store_next(ref['path'],plan['project'],ref['sha256'])
                actual,*_ = RUN.load(next_ref['path'],None,expected_project_sha=next_ref['sha256'])
                self.assertTrue(next_ref['requires_fresh_exact_scope'])
                self.assertEqual(actual['stages'][:-3],project['stages'])
                self.assertTrue(D.applies(actual))
                self.assertFalse(T.applies(actual))
                self.assertFalse(T.applies(dict(project,source=dict(origin='foreign'))))

    def test_ordinary_advance_unsigned_stops_before_reads(self):
        home,ref,project,graph,_,_ = fixture(self,F.B)
        _,_,sids,_ = T.selection(graph)
        rows = L.descriptors(graph,sids)[0]
        auth = F.ref(home,'unsigned.json',{})
        stderr = io.StringIO()
        with patch.object(RUN,'run',side_effect=AssertionError('worker run')), contextlib.redirect_stderr(stderr):
            code = F.APP.main(['advance-chapter','--project',ref['path'],'--project-sha256',ref['sha256'],
                               '--authorization',auth['path'],'--authorization-sha256','0'*64,
                               '--out',str(home/'unused')])
        self.assertEqual(code,3)
        self.assertIn('independent file pin mismatch',stderr.getvalue())
        with patch.object(W,'regular',side_effect=AssertionError('private read')), \
             patch.object(D.LN,'proven',side_effect=AssertionError('receipt read')), \
             patch.object(T.CEL,'approved',side_effect=AssertionError('approval')), \
             patch.object(T.CA,'store_next',side_effect=AssertionError('new graph')):
            report = T.CA.after_run(None,project,home,ref['path'],ref['sha256'],rows)
        self.assertEqual(report['status'],'HELD')
        self.assertIn('signed original source',report['holds'][0]['reason'])
        self.assertIsNone(report['next_project'])
        self.assertFalse(report['release_authorized'] or report['executed_next_graph'])

    def test_foreign_actor_or_incomplete_review(self):
        home,_,project,graph,snapshot,raw = fixture(self,F.A)
        fields,ids,_,_ = T.selection(graph)
        for fault in ('missing-final','foreign-rig','wrong-recipe','guard','draft'):
            with self.subTest(fault=fault):
                change = deepcopy(graph)
                by,out,_,_,selected,guards = change
                if fault=='missing-final':
                    out.pop('actor-1-articulation')
                if fault=='foreign-rig':
                    edges = selected['actor-0-articulation']
                    edges.pop('actor-0-rig')
                    edges['actor-1-rig'] = selected['actor-1-articulation']['actor-1-rig']
                if fault=='wrong-recipe':
                    edges = selected['actor-0-adopt']
                    edges.pop('actor-0-recipe')
                    edges['actor-1-recipe'] = selected['actor-1-adopt']['actor-1-recipe']
                if fault=='guard':
                    guards['actor-0-adopt']['actor-0-sheet'] = selected['actor-0-adopt'].pop('actor-0-sheet')
                if fault=='draft':
                    by['actor-0-adopt']['diagnostic'] = True
                with self.assertRaises(ValueError):
                    T.selection(change)
        for fault in ('changed-intent','swapped-adoption','wrong-reader','old-event','foreign-prop'):
            with self.subTest(fault=fault):
                m,docs = deepcopy((snapshot,raw))
                pins = m.d['artifacts']
                if fault=='changed-intent':
                    docs[fields['owner_intent']] += b' '
                if fault=='swapped-adoption':
                    docs['actor-0-adopt'] = docs['actor-1-adopt']
                if fault=='wrong-reader':
                    pins['story-reading']['version'] += 1
                if fault=='old-event':
                    m.d['source']['event'] = 'different-event'
                if fault=='foreign-prop':
                    pins[fields['adoptions'][0]]['kind'] = T.P.BIND
                with self.assertRaises(ValueError):
                    T._plan(m,project,home,fields,ids,pins,docs.__getitem__)

    def test_optional_prop_requires_current_work_review_and_matching_source(self):
        home,_,project,graph,snapshot,raw = fixture(self,F.B)
        fields,_,_,_ = T.selection(graph)
        # Structural selection only. The inert story has no props and may
        # never acquire a prop binding by adding unrelated data declarations.
        out = graph[1]
        work = fields['source_work']
        producer = next(s for s,items in out.items() if items[0]['id']==work)
        roots = [s for s,items in out.items() if len(items)==1 and items[0].get('source')
                 and items[0]['kind']=='data'][:3]
        review = dict(id='extra-review',mode=T.P.REVIEW,params=dict(output_id='extra-review'),
                      needs=[producer,*roots],inputs=[work,*[out[s][0]['id'] for s in roots]])
        binding = dict(id='extra-binding',mode=T.P.BIND,params=dict(output_id='extra-binding'),
                       needs=['extra-review'],inputs=['extra-review'])
        def extend(q):
            doc = T.TM.DG.extend(project,q,home)['project']
            return doc,T.TM.PC.project_structure(doc,RUN.PL.POLICY,ROOT,home)
        _,partial = extend([review])
        with self.assertRaises(ValueError):
            T.selection(partial)
        full,graph = extend([review,binding])
        fields,ids,sids,_ = T.selection(graph)
        self.assertIn('extra-binding',ids)
        self.assertIn('extra-review',sids)
        pins = snapshot.d['artifacts']
        for row in (review,binding):
            pins[row['id']] = R.pin(row['id'],row['mode'],W.sha(row['id'].encode()))
        with self.assertRaisesRegex(ValueError,'prop roster'):
            T._plan(snapshot,full,home,fields,ids,pins,raw.__getitem__)
        graph[4]['extra-review'].pop(work)
        with self.assertRaises(ValueError):
            T.selection(graph)

    def test_current_private_roster_and_record_closure(self):
        _,_,_,graph,_,_ = fixture(self,F.B)
        fields,ids,sids,recipes = T.selection(graph)
        base = L.descriptors(graph,sids)
        for fault in ('blocked','scope','ungranted-root','source-hash','stale','missing-guard','draft'):
            with self.subTest(fault=fault):
                rows,roster,records,source = deepcopy(base)
                if fault in ('blocked','scope'):
                    if fault=='blocked':
                        next(r for r in rows if r['stage']==recipes[0])['state'] = 'BLOCKED'
                    else:
                        roster['stages'] = [q for q in roster['stages'] if q['id']!=recipes[0]]
                    with self.assertRaises(ValueError):
                        D._roster(graph,sids,rows,roster)
                    continue
                roots = source['scope']['inputs']
                if fault=='ungranted-root':
                    roots.pop()
                if fault=='source-hash':
                    roots[0]['sha256'] = '0'*64
                if fault=='stale':
                    records[fields['source_work']]['version'] += 1
                if fault=='missing-guard':
                    records['actor-0-assembly']['guard_parents'].clear()
                if fault=='draft':
                    records[fields['adoptions'][0]]['draft'] = True
                with self.assertRaises(ValueError):
                    D._records_for(graph,sids,ids,records,source)


if __name__=='__main__':
    unittest.main(verbosity=2)
