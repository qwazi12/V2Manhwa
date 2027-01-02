"""Unsigned declaration replay. No provider work, receipts or approval."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_single_cels as F
from studio import typed_paint_projection as P

T,C,PC = P.T,P.C,P.PC
E = T.E


class Tests(unittest.TestCase):
    def test_request_and_evidence_inventory(self):
        from gateset import ROUTES
        h,p,scope,orders,batches = F.fixture(self)
        graph = E.TR._graph(p,h)
        before_job = p
        p,qs,_ = C.batch(p,h,graph,scope,orders,batches)
        jid = qs[-1]['id']
        profile = {k:scope[k] for k in E.TA.CSR.CO.PROFILE_FIELDS}
        req = PC.requirements('typed-text',cast=scope['cast'],rates=scope['rates'],**profile)
        groups = {key:kind for kind,((_,key),) in T._groups(req).items()}

        def inspect(doc,*,saved=False,has_model=True):
            s = F.S.W.repin(doc,scope)
            raw = P.PF.canon(doc) if saved else PC.canon(doc)
            s['project_sha256'] = PC.sha(raw)
            original = deepcopy(s)
            report = PC.examine(raw,PC.canon(s),PC.digest(s),policy=C.RUN.PL.POLICY,
                                routes=ROUTES,root=ROOT,home=h)
            self.assertEqual(original,s)
            self.assertFalse(report['production_ready'] or report['shape_complete']
                             or report['executable_scope_complete'])
            self.assertEqual(report['authority'],'STRUCTURAL_REQUIRED_INVENTORY_ONLY_NOT_GATE_PASS_OR_RELEASE')
            self.assertEqual(report['project_sha256'],s['project_sha256'])
            self.assertIsNone(report['contract'])
            self.assertIsNone(report['contract_sha256'])
            self.assertIsNone(report['current_actor_design_scope'])
            self.assertIsNone(report['current_blank_cel_scope'])
            self.assertTrue({'LIVE_EXECUTOR_UNPROVEN','ACTUAL_PREVIEW_RENDERER_PROOF_HELD',
                             'NATIVE_CHARACTER_TRANSPORT_UNPROVEN'}<={f['code'] for f in report['holds']})
            rows = {r['role']:r for r in report['bound_rows']}
            missing = {f['role'] for f in report['structural_faults'] if f['code']=='MISSING_ROLE'}
            if has_model:
                self.assertEqual(rows[C.ROLE]['stage'],C.ROOT)
                self.assertNotIn(C.ROLE,missing)
                self.assertFalse(any(f['role']==C.ROLE or f['stage']==C.ROOT
                                     for f in report['structural_faults']))
            else:
                self.assertNotIn(C.ROLE,rows)
                self.assertIn(C.ROLE,missing)
            # Local scene inputs never become singleton global equivalents.
            self.assertTrue({'motion','camera','design-pack@'+scope['cast'][0],
                             *req[C.JOBS].guard_direct}<=missing)
            canonical = {r['id']:r for r in report['canonical_roles']}
            for role in (C.JOBS,T.ROLE):
                self.assertEqual(canonical[role]['direct'],list(req[role].direct))
                self.assertEqual(canonical[role]['guard_direct'],list(req[role].guard_direct))
                if role in rows:
                    self.assertTrue(any(f['code']=='MISSING_DIRECT_INPUT' and f['role']==role
                                        and f['stage']==rows[role]['stage']
                                        for f in report['structural_faults']))
            self.assertTrue(({C.ROLE,C.JOBS,T.ROLE}|groups.keys()).isdisjoint(s['bindings']))
            self.assertEqual(C.ROOT in s['auxiliary'],has_model)
            unused = {f['role'] for f in report['structural_faults']
                      if f['code']=='UNCONSUMED_PRODUCTION_EVIDENCE'}
            return rows,missing,set(T.TOOLS)&unused

        absent = dict(before_job,stages=[s for s in before_job['stages'] if s['id']!=C.ROOT])
        rows,missing,unused = inspect(absent,has_model=False)
        self.assertTrue({C.ROLE,C.JOBS,T.ROLE,*groups}<=missing)
        self.assertEqual(unused,set(T.TOOLS))
        rows,missing,unused = inspect(before_job)
        self.assertTrue({C.JOBS,T.ROLE,*groups}<=missing)
        self.assertEqual(unused,set(T.TOOLS))
        rows,missing,unused = inspect(p)
        self.assertTrue({T.ROLE,*groups}<=missing)
        self.assertNotIn(C.JOBS,missing)
        self.assertEqual(rows[C.JOBS]['stage'],jid)
        self.assertEqual(rows[C.JOBS]['selected_inputs'],qs[-1]['inputs'])
        self.assertIn(C.model(graph,h),rows[C.JOBS]['selected_inputs'])
        self.assertTrue(set(batches[0]['acceptance_guard_ids'])<=set(rows[C.JOBS]['guard_inputs']))
        self.assertEqual(unused,set(T.TOOLS))

        # The job is already exact before any provider is requested. A
        # different data root, swapped inputs or hidden stage cannot earn it.
        for fault in ('model-alias','model-hidden','model-copy','stale','job-hidden',
                      'model-exchange','job-exchange','job-duplicate','job-retry'):
            doc = deepcopy(p)
            by = {st['id']:st for st in doc['stages']}
            root,job = by[C.ROOT],by[jid]
            path, = root['files']
            if fault=='model-copy':
                copy = str(h/'copy-model.json')
                doc['stages'].append(dict(root,id='copy-model',files=[copy],
                    assets={copy:dict(root['assets'][path],**{'is':'other input'})}))
            if fault=='stale':
                root['assets'][path]['sha256'] = 'a'*64
            if fault=='model-exchange':
                original = C.model(graph,h)
                other = scope['bindings']['source'][0]
                job['needs'][job['needs'].index(C.ROOT)] = other
                job['inputs'][job['inputs'].index(original)] = graph[1][other][0]['id']
            if fault=='job-exchange':
                job['inputs'][:2] = job['inputs'][:2][::-1]
            if fault=='job-duplicate':
                other = deepcopy(job)
                other['id'] = other['makes'][0]['id'] = 'another-job'
                other['makes'][0]['path'] = 'another-job.json'
                doc['stages'].append(other)
            if fault=='job-retry':
                job['retries'] = False
            s = F.S.W.repin(doc,deepcopy(scope))
            if fault=='model-alias':
                s['bindings'][C.ROLE] = [C.ROOT]
            if fault=='model-hidden':
                s['auxiliary'].remove(C.ROOT)
            if fault=='job-hidden':
                s['auxiliary'].remove(jid)
            with self.subTest(before_request=fault),self.assertRaises((ValueError,C.RUN.Invalid)):
                P.I.project(doc,s,h,E.TR._graph(doc,h),req)

        g = E.TR._graph(p,h)
        current = F.S.W.repin(p,scope)
        checks,mapped = T.TD.context(p,current,req,g,h)
        E._validate(checks,mapped,g,h,current)
        self.assertFalse(T._tools(p,current,checks,g,h))
        q, = T._next(p,h,g,current,checks,mapped,jid,[],manifest=None)
        rid = q['id']
        p = C.DG.extend(p,[q],h)['project']
        rows,missing,unused = inspect(p,saved=True)
        self.assertEqual((rows[C.JOBS]['stage'],rows[T.ROLE]['stage']),(jid,rid))
        self.assertEqual(rows[T.ROLE]['selected_inputs'],q['inputs'])
        self.assertEqual(set(rows[T.ROLE]['guard_inputs']),{mapped[k][0] for k in T.TOOLS})
        self.assertTrue(groups.keys()<=missing)
        self.assertFalse(unused)

        # Append only real planner proposals on this same unsigned graph.
        # The audit independently reconstructs every binding from scratch.
        g = E.TR._graph(p,h)
        current = F.S.W.repin(p,scope)
        checks,mapped = T.TD.context(p,current,req,g,h)
        expected = {}
        for key,kind in groups.items():
            q, = T._next(p,h,g,current,checks,mapped,jid,[],manifest=None)
            p = C.DG.extend(p,[q],h)['project']
            self.assertEqual(p['stages'][-1]['makes'][0]['kind'],kind)
            expected[key] = q['id']
            g = E.TR._graph(p,h)
            current = F.S.W.repin(p,scope)
            mapped = T.context(p,current,checks,g,h,
                               {k:v for k,v in mapped.items() if k not in {T.ROLE,C.JOBS,*groups}})
        rows,missing,unused = inspect(p)
        self.assertFalse(unused or groups.keys()&missing)
        for key,sid in expected.items():
            self.assertEqual((rows[key]['stage'],rows[key]['selected_inputs'],rows[key]['guard_inputs']),
                             (sid,list(g[4][sid]),list(g[5][sid])))
        self.assertIn('cel-raw',missing)
        self.assertFalse(T.pending(None,p,h,None,[],g,current,orders,jid,None)[1])

        for fault in ('alias','hidden','proof','swapped','preview','retry','foreign','repeated'):
            doc = deepcopy(p)
            by = {st['id']:st for st in doc['stages']}
            if fault=='proof':
                old = by[rid]['guard_inputs'][0]
                other, = current['bindings'][T.TD.TOOLS[0]]
                for field in ('guard_inputs','needs'):
                    ids = by[rid][field]
                    ids[ids.index(old)] = other
            if fault=='swapped':
                by[rid]['inputs'][-2:] = by[rid]['inputs'][-2:][::-1]
            if fault=='preview':
                a,b = batches[0]['acceptance_guard_ids'][:2]
                ids = by[jid]['needs']
                x,y = ids.index(a),ids.index(b)
                ids[x],ids[y] = b,a
            if fault=='retry':
                by[jid]['retries'] = False
            if fault=='foreign':
                by[expected['art-budget']]['makes'][0]['request_role'] = T.TD.ROLE
            if fault=='repeated':
                doc['stages'].append(deepcopy(by[expected['art-settlement']]))
            s = F.S.W.repin(doc,deepcopy(scope))
            if fault=='alias':
                s['bindings'][C.JOBS] = [jid]
            if fault=='hidden':
                s['auxiliary'].remove(expected['art-budget'])
            with self.subTest(fault=fault), self.assertRaises((ValueError,C.RUN.Invalid)):
                P.I.project(doc,s,h,E.TR._graph(doc,h),req)


if __name__=='__main__':
    unittest.main(verbosity=2)
