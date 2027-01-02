"""Unsigned original setup with inert metric documents and shipped model JSON."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_layout_inputs as I, typed_stage_requests as S
from studio import typed_scene_discovery as T

F, PC, NM = I.F, S.PC, S.NM


class Tests(unittest.TestCase):
    def test_model_is_one_supplied_role_only(self):
        old,home = F.Tests.home(self),F.Tests.home(self)
        _,packet,_ = I.L.fixture(self,old,F.B)
        spec = I.entry(home,F.B,packet['metric_documents'])
        report,args = F.Tests.prepare(self,home,spec)
        _,project,current = F.APP.prepared(*args)
        scope = F.load(report['outputs']['production-scope.json'])
        self.assertTrue(current['production_blocking'])
        self.assertEqual(scope['bindings'][T.MODEL_ROLE],[T.MODEL])
        self.assertNotIn(T.MODEL,scope['auxiliary'])
        self.assertEqual(scope['rates'],[24,48,60])
        self.assertNotIn(T.MODEL_ROLE,S.Tests.propose(self,home,project,scope))
        roots = [s for s in scope['auxiliary'] if s.startswith('src-'+I.T.PREFIX)]
        self.assertEqual(len(roots),len(packet['metric_documents']))
        self.assertNotIn('layout',scope['bindings'])
        self.assertNotIn('motion',scope['bindings'])
        from gateset import ROUTES
        audit = PC.examine(F.APP.ref(report['project'],home),PC.canon(scope),PC.digest(scope),
                           policy=T.RUN.PL.POLICY,routes=ROUTES,root=ROOT,home=home)
        self.assertEqual([r['stage'] for r in audit['bound_rows'] if r['role']==T.MODEL_ROLE],
                         [T.MODEL])
        self.assertFalse(any(f['role']==T.MODEL_ROLE or f['stage']==T.MODEL
                             for f in audit['structural_faults']))
        self.assertFalse(audit['production_ready'])
        self.assertIsNone(audit['contract'])

        by,out = PC.project_structure(project,T.RUN.PL.POLICY,ROOT,home)[:2]
        role = PC.Role(T.MODEL_ROLE,'motion',(('data',1),),mode='supplied')
        for wrong in (replace(role,mode='source'),replace(role,many=True),
                      replace(role,optional=True),replace(role,department='layout')):
            with self.subTest(rule=wrong),self.assertRaises(ValueError):
                T.model_bindings(project,home,by,out,{T.MODEL_ROLE:wrong})
        for fault in ('omit','move','draft','digest','owner','alias','copied','no-layout'):
            altered = deepcopy(project)
            stages = altered['stages']
            model, = [s for s in stages if s['id']==T.MODEL]
            path, = model['files']
            if fault=='omit':
                stages.remove(model)
            elif fault=='move':
                model['department'] = 'layout'
            elif fault=='draft':
                model['diagnostic'] = True
            elif fault=='digest':
                model['assets'][path]['sha256'] = 'a'*64
            elif fault=='owner':
                model['assets'][path]['is'] = 'substituted'
            elif fault=='no-layout':
                stages[:] = [s for s in stages if s['id'] not in roots]
            else:
                # Declaration only. Never open an alternate or caller-named file.
                foreign = str(home/'copy.json')
                copy = dict(model,files=[foreign],assets={foreign:model['assets'][path]})
                if fault=='alias':
                    stages.append(dict(copy,id='copy-model'))
                else:
                    stages[stages.index(model)] = copy
            with self.subTest(declaration=fault),self.assertRaises(ValueError):
                NM.prepared_scope(PC.canon(altered),report['character_setup']['character_work'],home)

        for fault in ('hidden','reused','substituted'):
            bad = deepcopy(scope)
            if fault=='hidden':
                bad['auxiliary'].extend(bad['bindings'].pop(T.MODEL_ROLE))
            elif fault=='reused':
                bad['bindings']['layout'] = [T.MODEL]
            else:
                bad['auxiliary'].remove(roots[0])
                bad['auxiliary'].append(T.MODEL)
                bad['bindings'][T.MODEL_ROLE] = [roots[0]]
            with self.subTest(binding=fault),self.assertRaisesRegex(ValueError,'segment model binding'):
                S.Tests.propose(self,home,project,bad)

    def test_no_layout_no_implicit_model(self):
        home,project,scope = S.Tests.prepare(self,F.B)
        self.assertNotIn(T.MODEL_ROLE,scope['bindings'])
        self.assertNotIn(T.MODEL,{s['id'] for s in project['stages']})
        self.assertIn(T.MODEL_ROLE,S.Tests.propose(self,home,project,scope))


if __name__=='__main__':
    unittest.main()
