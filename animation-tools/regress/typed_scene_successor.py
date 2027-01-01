"""Two-scene ordinary proposal snapshots from temporary text and JSON only.

No worker, current approval, signature, grant or private execution is simulated.
The runner is checked at the unsigned stop. Positive cases exercise only static
selection, receipt structure, DS.prepare, append-only storage and RUN.load.
"""
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_layout_discovery as LD, typed_plan_bindings as TP
from studio import typed_scene_successor as S

RUN, CA, PC, F = S.RUN, S.CA, S.PC, TP.F


def fixture(test,story=F.A):
    home,p,scope,packet,pins = TP.fixture(test,story)
    result = TP.B.advance(p,home,packet,pins,scope=scope)
    project = TP.L.Tests.declared(test,home,p,packet,pins)
    test.assertEqual(project,result['project'])
    return home,project,result['scope'],packet,pins


def graph_for(project,home):
    return PC.project_structure(project,RUN.PL.POLICY,ROOT,home)


def replay(test,h,p,packet,pins,rows):
    graph = graph_for(p,h)
    current = TP.B.TL.continuation(p,h,packet,pins)
    test.assertEqual(current['requests'],[])
    scope,orders = S.rebuild(p,h,graph,packet,pins,current,rows)
    test.assertEqual(scope[TP.B.FIELD],rows)
    test.assertEqual(scope['project_sha256'],PC.digest(p))
    return scope,orders,S.batch(p,h,graph,scope,orders)


class Tests(unittest.TestCase):
    def test_prepare_through_ordered_batches_with_append_only_storage(self):
        h,p,s,packet,pins = fixture(self)
        rows = s[TP.B.FIELD]
        original = F.load(dict(path=h/'setup-entry-report.json'))
        expected = F.load(original['outputs']['department-orders.json'])
        ref = F.ref(h,'ordinary-source.json',p)
        modes = [*S.TSR.PRIOR,S.TSR.KIND]
        for n,required in enumerate((modes,[S.TSR.SHOT,S.TSR.EXPOSURE],list(S.TPR.MODES.values()))):
            with self.subTest(batch=n):
                scope,orders,(doc,requests,_) = replay(self,h,p,packet,pins,rows)
                self.assertEqual(orders,expected)
                self.assertEqual(scope['bindings'],s['bindings'])
                self.assertCountEqual([q['mode'] for q in requests],required*len(rows))
                self.assertEqual(doc['stages'][:len(p['stages'])],p['stages'])
                new = doc['stages'][len(p['stages']):]
                self.assertEqual(len(new),len(requests))
                for q,st in zip(requests,new):
                    self.assertEqual(st['id'],q['id'])
                    self.assertEqual(RUN.media_stage(st),q['mode']==S.TSR.KIND)
                    self.assertFalse(st.get('diagnostic'))
                before = Path(ref['path']).read_bytes()
                next_ref = CA.store_next(ref['path'],doc,ref['sha256'])
                self.assertTrue(next_ref['requires_fresh_exact_scope'])
                self.assertEqual(CA.store_next(ref['path'],doc,ref['sha256']),next_ref)
                self.assertEqual(Path(ref['path']).read_bytes(),before)
                with self.assertRaises(ValueError):
                    CA.store_next(ref['path'],dict(doc,name='different'),ref['sha256'])
                with self.assertRaises(ValueError):
                    CA.store_next(ref['path'],doc,'0'*64)
                p,*_ = RUN.load(next_ref['path'],None,expected_project_sha=next_ref['sha256'])
                self.assertEqual(p,doc)
                ref = next_ref
        _,_,(same,requests,_) = replay(self,h,p,packet,pins,rows)
        self.assertEqual(same,p)
        self.assertEqual(requests,[])

    def test_foreign_scope_or_rewritten_source(self):
        h,p,s,packet,pins = fixture(self,[('station','Elle'),('tower','Ian')])
        rows = s[TP.B.FIELD]
        current = TP.B.TL.continuation(p,h,packet,pins)
        graph = graph_for(p,h)
        self.assertTrue(S.rebuild(p,h,graph,packet,pins,current,rows)[1]['scenes'])
        for fault in ('order','claim','work','different-project','request','stale-audio','metric'):
            doc,local,proposal,data,roster = deepcopy((p,rows,current,packet,pins))
            if fault=='order':local.reverse()
            if fault=='claim':proposal['media_authorized']=True
            if fault=='work':
                doc['character_order_scope']['work_sha256']='0'*64
                proposal['project']=doc
            if fault=='different-project':proposal['project']=dict(doc,name='other')
            if fault=='request':proposal['requests']=[dict(id='foreign')]
            if fault=='stale-audio':
                aid=data['audio_intent']['pin']['id']
                roster[aid]=dict(roster[aid],version=9)
            if fault=='metric':data['metric_returns'].reverse()
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                S.rebuild(doc,h,graph_for(doc,h),data,roster,proposal,local)
        root, = graph[1]['src-department-profile']
        path = Path(root['path'])
        path.write_text(path.read_text(encoding='utf8')+' ',encoding='utf8')
        with self.assertRaises(ValueError):
            S.rebuild(p,h,graph,packet,pins,current,rows)

    def test_unsigned_stop_and_stale_same_run_structure(self):
        h,p,s,packet,pins = fixture(self)
        rows = s[TP.B.FIELD]
        _,_,(doc,_,_) = replay(self,h,p,packet,pins,rows)
        graph = graph_for(doc,h)
        fields,_ = S.D.selection(graph,S.D._target(doc)[0])
        sids,extra = S.evidence(graph,rows)
        seen = {o['kind'] for i in sids for o in graph[1][i]}
        self.assertTrue({S.TSR.KIND,*S.TSR.PRIOR,'motion','camera','plan-2'}<=seen)
        self.assertIn('src-reader-register',sids)
        stages,roster,records,source = LD.descriptors(graph,sids)
        S.D._roster(graph,sids,stages,roster)
        S.D._records(graph,sids,fields,records,source,extra=extra)
        with patch.object(S.CA,'store_next',side_effect=AssertionError('unsigned append')), \
             patch.object(S.W,'regular',side_effect=AssertionError('unsigned metadata read')), \
             patch.object(S.D.LN,'proven',side_effect=AssertionError('unsigned receipt read')):
            for result in (CA.after_run(None,doc,h,None,None,stages),
                           S.after_scenes(None,doc,h,None,None,stages,graph,packet,{},rows)):
                self.assertEqual(result['status'],'HELD')
                self.assertIsNone(result['next_project'])
                self.assertFalse(result['production_ready'] or result['executed_next_graph'])
        camera = rows[1]['stages']['camera']
        intent = next(i for i in sids if graph[1][i][0]['kind']==S.TSR.KIND)
        bad = dict(stages=[v for v in roster['stages'] if v['id']!=intent])
        with self.assertRaises(ValueError):
            S.D._roster(graph,sids,stages,bad)
        failed = [dict(st,state='BLOCKED') if st['stage']==camera else st for st in stages]
        with self.assertRaises(ValueError):
            S.D._roster(graph,sids,failed,roster)
        for fault in ('guard','draft','scope','stale'):
            rec,src = deepcopy((records,source))
            if fault=='guard':rec[rows[1]['camera']]['guard_parents'].clear()
            if fault=='draft':rec[rows[0]['motion']]['draft']=True
            if fault=='scope':src['scope']['inputs'].pop()
            if fault=='stale':rec[rows[0]['plan']]['version']+=1
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                S.D._records(graph,sids,fields,rec,src,extra=extra)


if __name__=='__main__':
    unittest.main(verbosity=2)
