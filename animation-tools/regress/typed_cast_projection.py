"""One-scene static return inventory against labelled, inert candidate data."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_full_scene_scope as F
from studio import typed_actor_projection as actors, typed_cast_projection as cast

PC,TD,TR = cast.PC,cast.TD,cast.TR


class Tests(unittest.TestCase):
    def test_shared_returns_are_distinct_from_actor_acquisition(self):
        from gateset import ROUTES
        home,p,s,_,_ = F.fixture(self)
        graph = F.R.graph_for(p,home)
        by,out,_,_,selected,guards = graph
        req = PC.requirements(**{k:s[k] for k in (
            'cast','rates','character_mode','render_mode','environment_mode',
            'sound_mode','audio_mode','source_mode')})
        before = deepcopy((s,req))
        rules,audit = actors.project(p,s,home,graph,req)
        from regress import typed_role_declarations as declaration_checks
        declaration_checks.check(self,p,home,audit,rules,graph)
        self.assertEqual((s,req),before)
        who, = s['cast']
        bound = audit['bindings']
        sources,raw = bound[TR.SOURCE],bound[TR.RAW]
        self.assertGreater(len(raw),1)
        self.assertEqual((bound[TR.BATCH],bound[TR.PACK]),([TR.BATCH],[TR.PACK]))
        self.assertEqual(list(selected[TR.PACK]),[TD.JOB,TR.BATCH])
        ids,_,_ = TR._selection(p,graph)
        direct = [ids[k] for k in TR.DR.EVIDENCE]
        self.assertEqual(list(selected[TR.BATCH]),direct+raw)
        for src,item in zip(sources,raw,strict=True):
            self.assertEqual(list(selected[src]),direct)
            self.assertEqual(list(selected[item]),[*direct,src])
            self.assertEqual(out[src][0]['draws'],out[item][0]['draws'])
        views = bound['design-view@'+who]
        self.assertCountEqual([by[i]['inputs'][1] for i in views],raw)

        observed = set()
        for key,mode in cast.MODES.items():
            self.assertNotIn(key,req)
            self.assertFalse(rules[key].optional)
            for sid in bound[key]:
                self.assertNotIn(sid,observed)
                observed.add(sid)
                self.assertEqual(TR.RUN.coordinator_mode(by[sid]),mode)
                self.assertEqual(Counter(o['kind'] for _,o in selected[sid].values()),
                                 dict(rules[key].exact_parent_kinds))
                self.assertFalse(guards[sid])
        self.assertEqual(observed,TR._declared(graph))
        self.assertTrue(observed<=set(s['auxiliary']))
        self.assertFalse(observed.intersection(audit['auxiliary']))
        self.assertIn(ids['settlement_attestation'],audit['auxiliary'])

        report = PC.examine(PC.canon(p),PC.canon(s),PC.digest(s),policy=F.R.RUN.PL.POLICY,
                            routes=ROUTES,root=ROOT,home=home)
        for key in cast.MODES:
            self.assertEqual([r['stage'] for r in report['bound_rows'] if r['role']==key],bound[key])
        self.assertIsNone(report['current_actor_design_scope'])
        faults = report['structural_faults']
        self.assertFalse([f for f in faults if f['role'] in cast.MODES or f['stage'] in observed])
        self.assertFalse([f for f in report['holds'] if f['role'] in cast.MODES
                          and f['code']=='EXACT_ARTIFACT_PARENT_SCOPE'])
        missing = {f['role'] for f in faults if f['code']=='MISSING_ROLE'}
        for stem in ('design-art-jobs','design-return-bytes','design-raw','design-batch','design-pack'):
            self.assertIn(stem+'@'+who,missing)
        for stem in ('design-observation','design-recipe'):
            self.assertTrue(any(f['code']=='MISSING_DIRECT_INPUT' and f['role']==stem+'@'+who
                                for f in faults))
        self.assertFalse(report['shape_complete'] or report['production_ready'])
        self.assertIsNone(report['contract'])

        for attack in ('hidden','reused','duplicate'):
            bad = deepcopy(s)
            if attack=='hidden':bad['auxiliary'].remove(sources[0])
            if attack=='reused':bad['bindings']['design-pack@'+who] = [TR.PACK]
            if attack=='duplicate':bad['auxiliary'].append(raw[0])
            with self.subTest(attack=attack),self.assertRaises(ValueError):
                actors.project(p,bad,home,graph,req)
        for attack in ('order','retry','actor','exchange','guard'):
            stages = deepcopy(p['stages'])
            change = {st['id']:st for st in stages}
            if attack=='order':
                a,b = [stages.index(change[i]) for i in sources[:2]]
                stages[a],stages[b] = stages[b],stages[a]
            if attack=='retry':change[TR.PACK]['retries'] = False
            if attack=='actor':
                for sid in (sources[0],raw[0]):
                    change[sid]['makes'][0]['draws']['actor'] = 'foreign'
            if attack=='exchange':
                for k in ('inputs','needs'):
                    change[raw[0]][k][-1] = sources[1]
            if attack=='guard':
                st = change[sources[0]]
                st['inputs'].remove(ids['settlement_attestation'])
                st['guard_inputs'] = [ids['settlement_attestation']]
            changed = dict(p,stages=stages)
            with self.subTest(attack=attack),self.assertRaises(ValueError):
                actors.project(changed,dict(s,project_sha256=PC.digest(changed)),home,
                               F.R.graph_for(changed,home),req)


if __name__=='__main__':
    unittest.main(verbosity=2)
