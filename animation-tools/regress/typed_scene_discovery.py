"""Original typed setup to layout replay, using only inert text and JSON.

No manifest, permissions, signatures, media, measurement or private calls.
The only shared input read by prepare is the shipped segment model JSON.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_layout_discovery as R
from studio import typed_scene_discovery as T

D, F, RUN, W = T.D, R.F, R.RUN, R.W


def fixture(test,story,*,with_inputs=False):
    old,home = F.Tests.home(test),F.Tests.home(test)
    prior,packet,pins = R.I.L.fixture(test,old,story)
    spec = R.I.entry(home,story,reversed(packet['metric_documents']))
    _,args = F.Tests.prepare(test,home,spec)
    _,prepared,_ = F.APP.prepared(*args)
    before = F.load(dict(path=old/'setup-project.json'))
    commands = R.I.relocate_pose_history(home,prior['stages'][len(before['stages']):])
    project = dict(prepared,stages=prepared['stages']+commands)
    first = D.layout.continuation(project,home,packet,pins)
    test.assertEqual(len(first['requests']),2*len(story))
    p = F.ref(home,'declared-layouts.json',first['project'])
    current,*_ = RUN.load(p['path'],None,expected_project_sha=p['sha256'])
    replay = D.layout.continuation(current,home,packet,pins)
    test.assertEqual(replay['requests'],[])
    graph = D.layout.PC.project_structure(current,RUN.PL.POLICY,ROOT,home)
    fields,_ = D.selection(graph,D._target(current)[0])
    work = W.exact_json(packet['metric_work']['raw'],'fixture metric work')
    result = current,home,graph,fields,replay,work
    return (*result,packet,pins) if with_inputs else result


class Tests(unittest.TestCase):
    def test_spoken_clock_selection_is_diagnostic_only(self):
        # Pure metadata role projection, without any source audio or clock
        # contents. A matching declaration proves no approval.
        by,out,chosen,guards = {},{},{},{}
        for module in (T.L.G,T.L.JR,T.L):
            sid = module.KIND
            row = module.declaration(sid)
            by[sid] = dict(run=['{py}',module.WORKER,module.MODE],diagnostic=True,makes=[row])
            out[sid] = [row]
            chosen[sid],guards[sid] = {},{}
        clock = T.L.KIND
        for sid in (T.L.G.KIND,T.L.JR.KIND):
            chosen[clock][sid] = (sid,out[sid][0])
        g = by,out,{},{},chosen,guards
        self.assertEqual(T.timing_id(g,'spoken'),clock)
        with self.assertRaises(ValueError):
            T.timing_id(g,'wordless')
        by[clock]['diagnostic'] = False
        with self.assertRaises(ValueError):
            T.timing_id(g,'spoken')
        by[clock]['diagnostic'] = True
        guards[clock][T.L.G.KIND] = chosen[clock].pop(T.L.G.KIND)
        with self.assertRaises(ValueError):
            T.timing_id(g,'spoken')

    def test_ordered_returns_and_unsigned_hold(self):
        for story in (F.A,F.B):
            with self.subTest(scenes=len(story)):
                project,home,graph,fields,replay,work = fixture(self,story)
                rows,aid,model,extra,sids = T.selection(project,home,graph,fields,replay,work)
                self.assertEqual([r['scene'] for r in rows],[r['scene'] for r in work['scenes']])
                self.assertEqual(len(rows),len(story))
                self.assertEqual(extra,[T.audio.KIND,model,*[r['metric_return'] for r in rows]])
                self.assertIsNone(T.timing_id(graph,'wordless'))
                with self.assertRaises(ValueError):
                    T.timing_id(graph,'spoken')
                stages,roster,records,source = R.descriptors(graph,sids)
                D._roster(graph,sids,stages,roster)
                pins,products,_ = D._records(graph,sids,fields,records,source,extra=extra)
                self.assertEqual(pins[model]['sha256'],T.MODEL_SHA256)
                self.assertEqual(pins[aid]['kind'],'audio-intent')
                self.assertIn(T.audio.KIND,products)
                for row in rows:
                    self.assertIn(row['metric_review'],products)
                    self.assertIn(row['metric_return'],products)
                with patch.object(D.LN,'proven',side_effect=AssertionError('unscoped receipt')), \
                     patch.object(W,'regular',side_effect=AssertionError('unscoped read')), \
                     patch.object(T.CA,'store_next',side_effect=AssertionError('unauthorized stage')):
                    result = T.after_layout(None,project,home,None,None,stages,graph,fields,{},replay)
                    self.assertEqual(result['status'],'HELD')
                    self.assertIsNone(result['next_project'])
                    self.assertFalse(result['production_ready'] or result['executed_next_graph'])
                    self.assertEqual(T.CA.after_run(None,project,home,None,None,stages)['status'],'HELD')

    def test_reject_missing_swapped_stale_and_guard_only_roles(self):
        base = fixture(self,F.A)
        for fault in ('missing','reordered','swapped','guard','model-copy','model-hash','audio-role',
                      'blocked-return','draft-review','stale-actor','changed-audio','model-grant'):
            with self.subTest(fault=fault):
                p,h,g,f,plan,work = deepcopy(base)
                by,out,_,_,selected,guards = g
                rows = plan['scene_bindings']
                result = rows[0]['metric_return']
                review = rows[0]['metric_review']
                sid = next(s for s in by if out[s][0]['id']==result)
                if fault=='missing':
                    rows.pop()
                if fault=='reordered':
                    rows.reverse()
                if fault=='swapped':
                    rows[0]['metric_return'] = rows[1]['metric_return']
                if fault=='guard':
                    guards[sid][review] = selected[sid].pop(review)
                if fault=='model-copy':
                    out[T.MODEL][0]['path'] = str(h/'copy.json')
                if fault=='model-hash':
                    out[T.MODEL][0]['hash'] = '0'*64
                if fault=='audio-role':
                    by[T.audio.KIND]['run'][-1] = 'other'
                if fault in ('missing','reordered','swapped','guard','model-copy','model-hash','audio-role'):
                    with self.assertRaises(ValueError):
                        T.selection(p,h,g,f,plan,work)
                    continue
                _,aid,model,extra,sids = T.selection(p,h,g,f,plan,work)
                stages,roster,records,source = R.descriptors(g,sids)
                if fault=='blocked-return':
                    next(r for r in stages if r['stage']==sid)['state'] = 'BLOCKED'
                    with self.assertRaises(ValueError):
                        D._roster(g,sids,stages,roster)
                    continue
                if fault=='draft-review':
                    records[review]['draft'] = True
                if fault=='stale-actor':
                    records[f['actor_binding']]['version'] += 1
                if fault=='changed-audio':
                    records[aid]['sha256'] = 'f'*64
                if fault=='model-grant':
                    inputs = source['scope']['inputs']
                    inputs.remove(next(r for r in inputs if r['id']==model))
                with self.assertRaises(ValueError):
                    D._records(g,sids,f,records,source,extra=extra)


if __name__=='__main__':
    unittest.main(verbosity=2)
