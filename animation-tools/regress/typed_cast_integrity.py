"""Adversarial replay of the ordinary two-actor setup, using inert JSON only.

Use the source-first factory, declaration fixtures and real metadata CLI.
No execution, approvals, live verifiers, content or image readers.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_actor_requests as A, typed_component_requests as F, typed_return_requests as R
from studio import typed_component_requests as TC

TA,PC,TR = TC.TA,TC.PC,TC.TR


class Tests(unittest.TestCase):
    home = F.Tests.home
    prepare = F.Tests.prepare
    prepared = F.Tests.prepared
    next_metadata = F.Tests.next_metadata
    compose = F.Tests.compose

    def test_next_metadata_rejects_disguised_component_sources(self):
        h,p,s = self.prepared()
        self.next_metadata(h,p,s)
        # Keep the exact files and an exhaustive stage partition. Hiding both
        # generated IDs must not make an exchange of same-kind roots legal.
        a,b = sorted(TC.ROLE+actor for actor in s['cast'])
        bound = s['bindings']
        left,right = bound[a][0],bound[b][0]
        renamed = {i:i.replace(TC.PREFIX,'other-',1) for i in (left,right)}
        for st in p['stages']:
            st['id'] = renamed.get(st['id'],st['id'])
            if 'needs' in st:
                st['needs'] = [renamed.get(i,i) for i in st['needs']]
        bound[a],bound[b] = [renamed[right]],[renamed[left]]
        self.assertFalse(any(st['id'].startswith('src-'+TC.PREFIX) for st in p['stages']))
        blocked = self.next_metadata(h,p,s,status=3)
        self.assertIn('component',blocked['reason'].lower())

    def test_actor_return_authority_and_cross_cast_reuse(self):
        h,p,s,jobs = R.fixture(self)
        pack,pins = A._data(jobs)
        plan = TA.continuation(p,h,s,jobs,pack,pins)
        self.assertTrue(plan['requests'])
        self.assertFalse(plan['can_execute'])
        for fault in ('missing','foreign'):
            changed = deepcopy(pins)
            source = changed.pop(TA.SAS.SOURCE)
            if fault=='foreign':
                changed[TA.SAS.SOURCE] = dict(source,id='foreign')
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                TA.continuation(p,h,s,jobs,pack,changed)
        # Two different actor roles claim identical original bytes but
        # different decoded measurements. Even a freshly pinned pack is bad.
        left,right = plan['measurements']
        role = min(set(left['jobs']) & set(right['jobs']))
        items = {row['job']:row for row in pack['items']}
        first,second = (items[t['jobs'][role]] for t in (left,right))
        self.assertNotEqual(first['measurement']['decoded_pixel_sha256'],
                            second['measurement']['decoded_pixel_sha256'])
        key = second['raw']['id']
        digest = first['raw']['sha256']
        second['measurement']['sha256'] = digest
        second['raw'] = pins[key] = dict(pins[key],sha256=digest,fp=PC.digest([key,digest]))
        pins[TR.PACK]['sha256'] = PC.sha(TC.PF.canon(pack))
        with self.assertRaises(ValueError):
            TA.continuation(p,h,s,jobs,pack,pins)

    def test_component_recipe_requires_exact_typed_pins(self):
        p,h,s,jobs,pack,pins,recipes = F.fixture(self)
        proposal = TC.continuation(p,h,s,jobs,pack,pins,recipes)
        self.assertFalse(proposal['can_execute'])
        who = sorted(recipes)[0]
        ri, = proposal['actor_stages']['design-recipe@'+who]
        for key,value in (('pack',True),('job_set',1.0),('raw',True)):
            # A JSON boolean or float is not an integer artifact version,
            # even though Python dictionary equality can mistake it for 1.
            changed = deepcopy(recipes)
            recipe = changed[who]
            target = recipe['bindings'][0]['raw'] if key=='raw' else recipe[key]
            self.assertEqual(target['version'],1)
            target['version'] = value
            current = deepcopy(pins)
            current[ri]['sha256'] = PC.sha(TC.PF.canon(recipe))
            with self.subTest(key=key),self.assertRaises(ValueError):
                TC.continuation(p,h,s,jobs,pack,current,changed)

    def test_component_reuse_cannot_hide_extra_views_or_another_dispatch(self):
        p,h,s,jobs,pack,pins,recipes = F.fixture(self)
        proposal = TC.continuation(p,h,s,jobs,pack,pins,recipes)
        doc = proposal['project']
        def replay(graph):
            return TC.continuation(graph,h,TA.runtime_scope(graph,h),jobs,pack,pins,recipes)
        self.assertEqual(replay(doc)['requests'],[])
        for field in ('inputs','guard_inputs'):
            graph = deepcopy(doc)
            left,right = graph['stages'][-2:]
            extra = right['inputs'][-1]
            self.assertNotIn(extra,left['needs'])
            left['needs'].append(extra)
            left[field].append(extra)
            # The direct/guard complement remains valid at the graph level.
            PC.project_structure(graph,TC.RUN.PL.POLICY,ROOT,h)
            with self.subTest(field=field),self.assertRaises(ValueError):
                replay(graph)
        duplicate = deepcopy(proposal['requests'][0])
        duplicate['id'] = duplicate['params']['output_id'] = 'repeated-component-dispatch'
        graph = TA.DG.extend(doc,[duplicate],h)['project']
        with self.assertRaises(ValueError):
            replay(graph)


if __name__=='__main__':
    unittest.main()
