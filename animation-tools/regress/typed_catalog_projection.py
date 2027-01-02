"""Declared C3 stages on the prepared original one-scene graph, no live proof."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_full_scene_scope as F
from studio import typed_catalog_projection as C


class Tests(unittest.TestCase):
    def test_declared_returns_to_scene_catalog(self):
        h,p,s,_,_ = F.fixture(self)
        graph = F.R.graph_for(p,h)
        by,out,_,anc,selected,guards = graph
        req = C.PC.requirements(**{k:s[k] for k in (
            'cast','rates','character_mode','render_mode','environment_mode',
            'sound_mode','audio_mode','source_mode')})
        rules,audit = C.actors.project(p,s,h,graph,req)
        before = deepcopy((p,audit,rules))
        roles = C.project(p,audit,h,graph,rules)
        self.assertEqual((p,audit,rules),before)
        who, = s['cast']
        def key(stem):
            return stem+'@'+who
        def one(stem):
            sid, = roles[key(stem)]
            return sid
        package = ('asset-catalog','asset-pack','multiview-link','design-adoption','assembly-jobs')
        self.assertEqual(set(roles),{key(stem) for stem in (
            'component-return-bytes','component-raw','component-batch','component-pack',
            'component-observation','component-recipe','component-materialized','multiview',*package)})
        self.assertFalse(roles.keys() & audit['bindings'].keys())
        covered = [sid for ids in roles.values() for sid in ids]
        self.assertEqual(len(covered),len(set(covered)))
        self.assertTrue(set(covered)<=set(audit['auxiliary']))
        self.assertTrue(all(rules[k]==req[k] for k in roles))
        job, = audit['bindings'][key('component-art-jobs')]
        settled, = audit['bindings'][key('component-settlement')]
        sources = roles[key('component-return-bytes')]
        raw = roles[key('component-raw')]
        parts = roles[key('component-materialized')]
        batch,pack = one('component-batch'),one('component-pack')
        obs,recipe,multi = one('component-observation'),one('component-recipe'),one('multiview')
        self.assertEqual(list(selected[pack]),[job,batch])
        self.assertEqual(list(selected[obs])[:2],[job,pack])
        self.assertEqual(list(selected[recipe]),[*selected[obs],obs])
        self.assertEqual(list(selected[multi]),[recipe,*parts])
        from studio import typed_actor_requests as actor
        self.assertGreater(len(parts),1)
        self.assertEqual(actor._component_order(selected[multi],recipe),parts)
        self.assertEqual(actor._component_order([recipe,'z','a'],recipe),['z','a'])
        for changed in ([recipe],[parts[0],recipe],[recipe,*parts,parts[0]]):
            self.assertRaises(ValueError,actor._component_order,changed,recipe)
        for src,item,part in zip(sources,raw,parts,strict=True):
            self.assertIn(settled,selected[src])
            self.assertIn(src,selected[item])
            self.assertIn(item,selected[batch])
            self.assertEqual(out[src][0]['draws'],out[item][0]['draws'])
            self.assertEqual(list(selected[part]),[recipe,item])
            self.assertFalse(guards[part])
        scene, = s[C.TP.FIELD]
        self.assertIn(multi,anc[scene['stages']['actor_binding']])
        catalog,assets,link,adoption,assembly = [one(stem) for stem in package]
        self.assertEqual(list(selected[link]),[recipe,multi,catalog,assets])
        self.assertEqual(list(guards[assembly]),[adoption])
        self.assertNotIn(adoption,selected[assembly])
        self.assertTrue({assets,adoption}<=selected[scene['stages']['actor_binding']].keys())
        from gateset import ROUTES
        report = C.PC.examine(C.PC.canon(p),C.PC.canon(s),C.PC.digest(s),
                              policy=F.R.RUN.PL.POLICY,routes=ROUTES,root=ROOT,home=h)
        for stem in package:
            name,sid = key(stem),one(stem)
            row, = [r for r in report['bound_rows'] if r['role']==name]
            self.assertEqual((row['stage'],row['selected_inputs'],row['guard_inputs']),
                             (sid,list(selected[sid]),[adoption] if sid==assembly else []))
            self.assertFalse(any(f['code']=='MISSING_ROLE' and f['role']==name or
                                 f['code']=='AUXILIARY_BYPASS' and f['stage']==sid
                                 for f in report['structural_faults']))
        self.assertFalse(report['production_ready'] or report['shape_complete'])
        self.assertIsNone(report['contract'])
        self.assertIsNone(report['current_actor_design_scope'])
        with self.assertRaises(ValueError):
            C.catalog.checked(None,p,h,C.TA.runtime_scope(p,h),[],{})

        for attack in ('hidden','reused','duplicate','settlement','missing-pack','aliased-assembly'):
            bad = deepcopy(audit)
            if attack=='hidden':bad['auxiliary'].remove(sources[0])
            if attack=='reused':bad['bindings'][key('component-raw')] = raw
            if attack=='duplicate':bad['auxiliary'].append(parts[0])
            if attack=='settlement':del bad['bindings'][key('component-settlement')]
            if attack=='missing-pack':bad['auxiliary'].remove(assets)
            if attack=='aliased-assembly':bad['bindings'][key('articulation')] = [assembly]
            with self.subTest(attack=attack),self.assertRaises(ValueError):
                C.project(p,bad,h,graph,rules)

        for attack in ('side','actor','raw','order','batch','part','guard','retry',
                       'drop-adoption','swap-adoption','pack-worker','assembly-retry'):
            stages = deepcopy(by)
            if attack in ('side','actor'):
                for sid in (sources[0],raw[0]):
                    d = stages[sid]['makes'][0]['draws']
                    d[attack] = 'L' if attack=='side' else 'other'
            if attack in ('raw','batch','part'):
                sid,old,new = {'raw':(raw[0],sources[0],sources[1]),
                               'batch':(pack,batch,C.TR.BATCH),
                               'part':(parts[0],raw[0],raw[1])}[attack]
                for k in ('needs','inputs'):
                    ids = stages[sid][k]
                    ids[ids.index(old)] = new
            if attack=='order':
                for k in ('needs','inputs'):
                    ids = stages[batch][k]
                    a,b = ids.index(raw[0]),ids.index(raw[1])
                    ids[a],ids[b] = ids[b],ids[a]
            if attack=='guard':
                stages[assembly]['inputs'].append(stages[assembly]['guard_inputs'].pop())
            if attack=='drop-adoption':
                stages[assembly]['needs'].remove(adoption)
                stages[assembly]['guard_inputs'].clear()
            if attack=='swap-adoption':
                stages[assembly]['needs'].remove(adoption)
                stages[assembly]['needs'].append(catalog)
                stages[assembly]['guard_inputs'] = [catalog]
            if attack=='pack-worker':stages[assets]['run'] = list(stages[catalog]['run'])
            if attack=='assembly-retry':stages[assembly]['retries'] = False
            if attack=='retry':stages[recipe]['retries'] = False
            changed = dict(p,stages=list(stages.values()))
            with self.subTest(attack=attack),self.assertRaises(ValueError):
                C.project(changed,dict(audit,project_sha256=C.PC.digest(changed)),h,
                          F.R.graph_for(changed,h),rules)


if __name__=='__main__':
    unittest.main(verbosity=2)
