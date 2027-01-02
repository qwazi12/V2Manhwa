"""Disposable per-scene JSON for the unsigned prepare and replay boundaries.

No source is an actual review, measurement, approval, private packet or grant.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import character_setup as F, design_work_inputs as D, typed_stage_requests as stage
from studio import typed_world_inputs as T

TW,PC,DO = T.TW,T.PC,T.DO


def fixture(test):
    h = F.Tests.home(test)
    spec,_ = D.entry(h,given=F.fixture(h,F.A)[0])
    orders = orders_for(spec)
    spec['factory'][T.FIELD] = documents(h,orders)
    return h,spec,orders


def orders_for(spec):
    pair = spec['reader_pair']
    text = Path(spec['source']['ref']['path']).read_text(encoding='utf8')
    comparison = F.RD.compare(text,[Path(pair[k]['path']).read_bytes() for k in ('first','second')],
                              F.load(pair['register']),review=F.load(spec['reading_review']))
    profile = DO.choices(spec['factory'],'typed-text',lambda r,label:F.load(r))
    return DO.prepare(text,comparison,profile)


def documents(h,orders):
    """Unapproved, distinct JSON for every requested local role."""
    groups = []
    for n,scene in enumerate(orders['scenes']):
        refs = {}
        for role in sorted(T.ROLES):
            if n==0 and role in TW.OPTIONAL:
                continue
            def inert(i):
                return F.ref(h,f'{n}-{role}-{i}.json',dict(format='unsigned-fixture-only',
                    scene=scene['scene'],role=role,index=i,approved=False))
            refs[role] = [inert(0),inert(1)] if role in TW.MANY else inert(0)
        groups.append(dict(scene=scene['scene'],source_plan_sha256=scene['source_plan_sha256'],inputs=refs))
    return groups


def graph(project,h):
    return PC.project_structure(project,TW.RUN.PL.POLICY,ROOT,h)


class Tests(unittest.TestCase):
    def test_prepared_groups_and_live_pin_replay(self):
        h,spec,orders = fixture(self)
        report,args = F.Tests.prepare(self,h,spec)
        _,project,current = F.APP.prepared(*args)
        self.assertEqual(F.load(report['outputs']['department-orders.json']),orders)
        scope = F.load(report['outputs']['production-scope.json'])
        self.assertTrue(current['production_blocking'])
        plan = stage.Tests.propose(self,h,project,scope)['plan']
        self.assertEqual(plan['status'],'WAIT_LOCAL_PLAN')
        self.assertIsNone(plan['proposal'])
        g = graph(project,h)
        actual = T.roots(g,h,orders)
        self.assertEqual(list(actual),[s['scene'] for s in orders['scenes']])
        self.assertEqual(TW.roots(g,h),{})
        self.assertEqual(T.state.roots(g,h),{})
        used = set()
        for row in spec['factory'][T.FIELD]:
            found = actual[row['scene']]
            self.assertEqual(set(found),set(row['inputs']))
            for role,ref in row['inputs'].items():
                expected = ref if role in TW.MANY else [ref]
                for sid,item in zip(found[role],expected,strict=True):
                    self.assertNotIn(sid,used)
                    used.add(sid)
                    self.assertIn(sid,scope['auxiliary'])
                    self.assertEqual(current['inputs'][sid[4:]],dict(item,id=g[1][sid][0]['id'],stage=sid))

        left,right = [roles[T.state.REVIEW][0] for roles in actual.values()]
        for fault in ('drop','exchange','duplicate','hidden','original'):
            p = deepcopy(project)
            by = {s['id']:s for s in p['stages']}
            a,b = by[left],by[right]
            if fault=='drop':
                p['stages'].remove(b)
            if fault=='exchange':
                # Both files still have their true hashes and role annotations.
                # Only the binding to the two scene plans has been exchanged.
                a['files'],b['files'] = b['files'],a['files']
                a['assets'],b['assets'] = b['assets'],a['assets']
                for st in (a,b):
                    st['assets'][st['files'][0]]['is'] = 'exact caller-pinned '+st['id'][4:]
            if fault=='duplicate':
                b['assets'][b['files'][0]]['sha256'] = a['assets'][a['files'][0]]['sha256']
            if fault=='hidden':
                b['id'] = 'src-other-role'
            if fault=='original':
                b['id'] = 'src-'+T.state.REVIEW
                b['assets'][b['files'][0]]['is'] = 'exact caller-pinned '+T.state.REVIEW
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                T.roots(graph(p,h),h,orders)

        changed = deepcopy(spec)
        changed['factory'][T.FIELD].reverse()
        entry = F.ref(h,'changed-entry.json',changed)
        other = F.ref(h,'changed-report.json',dict(report,entry_spec_sha256=entry['sha256']))
        with self.assertRaises(ValueError):
            F.APP.prepared(entry['path'],entry['sha256'],other['path'],other['sha256'])
        target = Path(g[1][right][0]['path'])
        target.write_text('{}',encoding='utf8')
        with self.assertRaises(ValueError):
            T.roots(g,h,orders)
        with self.assertRaises(ValueError):
            F.APP.prepared(*args)

    def test_invalid_scene_and_role_groups(self):
        h,spec,orders = fixture(self)
        report,_ = F.Tests.prepare(self,h,spec)
        original = F.load(report['outputs']['factory-spec.json'])
        for fault in ('missing','swapped','repeated','plan','review','shared','copied','unknown','empty','mixed'):
            fs = deepcopy(original)
            rows = fs[T.FIELD]
            a,b = (r['inputs'] for r in rows)
            key = T.state.REVIEW
            if fault=='missing': rows.pop()
            if fault=='swapped': rows.reverse()
            if fault=='repeated': rows[1]['scene'] = rows[0]['scene']
            if fault=='plan': rows[0]['source_plan_sha256'] = '0'*64
            if fault=='review': b.pop(key)
            if fault=='shared': b[key] = a[key]
            if fault=='copied': b[key] = F.ref(h,'copied.json',F.load(a[key]))
            if fault=='unknown': b['extra'] = b.pop(key)
            if fault=='empty': b[TW.ROLES['air_material_references']] = []
            if fault=='mixed': fs[T.state.FIELD] = {key:a[key]}
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                T.attach(fs,orders,h,lambda *args,**kw:self.fail('invalid roster reached registration'))


if __name__=='__main__':
    unittest.main()
