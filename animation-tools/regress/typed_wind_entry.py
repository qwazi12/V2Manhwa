"""Typed prepare and prepared replay with disposable, unsigned world JSON.

No reference is a current measurement, a worker result or an authorization.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import character_setup as F, design_work_inputs as D, stage_one_coverage as S
from studio import typed_wind_requests as T


def fixture(test):
    home = F.Tests.home(test)
    spec,_ = F.fixture(home,F.B)
    S.add_action(home,spec)
    spec,_ = D.entry(home,given=spec)
    refs = {}
    for role in T.ROLES.values():
        def inert(n):
            return F.ref(home,role+'-'+str(n)+'.json',
                         dict(format='test-source-only',role=role,index=n,approved=False))
        refs[role] = [inert(1),inert(2)] if role in T.MANY else inert(1)
    spec['factory'][T.FIELD] = refs
    return home,spec


class Tests(unittest.TestCase):
    def test_pinned_world_inputs_survive_prepare(self):
        h,spec = fixture(self)
        refs = spec['factory'][T.FIELD]
        report,args = F.Tests.prepare(self,h,spec)
        _,project,current = F.APP.prepared(*args)
        self.assertTrue(current['production_blocking'])
        self.assertEqual(F.load(report['outputs']['factory-spec.json'])[T.FIELD],refs)
        graph = T.PC.project_structure(project,T.RUN.PL.POLICY,ROOT,h)
        actual = T.roots(graph,h)
        self.assertEqual(set(actual),set(refs))
        for role,value in refs.items():
            items = value if role in T.MANY else [value]
            self.assertEqual(len(actual[role]),len(items))
            for sid,item in zip(actual[role],items):
                output, = graph[1][sid]
                self.assertTrue(output['source'])
                self.assertEqual(current['inputs'][sid[4:]],dict(item,id=output['id'],stage=sid))
                self.assertEqual(output['hash'],item['sha256'])

        # Re-pinning just the entry and its report must not hide a removed
        # role in the frozen original factory specification.
        changed = deepcopy(spec)
        del changed['factory'][T.FIELD]['wind-authoring-source']
        entry = F.ref(h,'other-entry.json',changed)
        replacement = F.ref(h,'other-report.json',dict(report,entry_spec_sha256=entry['sha256']))
        with self.assertRaisesRegex(ValueError,'world sources differ'):
            F.APP.prepared(entry['path'],entry['sha256'],replacement['path'],replacement['sha256'])

        target = Path(refs['wind-transition-review-packet']['path'])
        target.write_text('{}',encoding='utf8')
        with self.assertRaises(ValueError):
            F.APP.prepared(*args)
        with self.assertRaises(ValueError):
            T.roots(graph,h)
        target.unlink()
        with self.assertRaises((ValueError,OSError)):
            F.APP.prepared(*args)
        with self.assertRaises((ValueError,OSError)):
            T.roots(graph,h)

    def test_invalid_source_references_block_before_project_creation(self):
        for fault in ('aliased','unknown','stale','empty-list','extra-key'):
            with self.subTest(fault=fault):
                h,spec = fixture(self)
                refs = spec['factory'][T.FIELD]
                if fault=='aliased':
                    refs['wind-authoring-source'] = refs['continuity-author-source']
                elif fault=='unknown':
                    refs['wind-output'] = refs.pop('wind-authoring-source')
                elif fault=='stale':
                    refs['wind-authoring-source']['sha256'] = '0'*64
                elif fault=='empty-list':
                    refs['air-model-material-reference'] = []
                else:
                    refs['air-model-review-packet']['approved'] = True
                F.Tests.prepare(self,h,spec,expected=2)


if __name__=='__main__':
    unittest.main(verbosity=2)
