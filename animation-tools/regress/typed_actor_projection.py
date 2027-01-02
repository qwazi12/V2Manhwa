"""Audit actual actor declarations with the existing inert one-scene fixture."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_full_scene_scope as F
from studio import typed_actor_projection as I

PC,TA,TR = I.PC,I.TA,I.C.TR


class Tests(unittest.TestCase):
    def test_exact_scene_actors_retain_native_debt(self):
        from gateset import ROUTES
        home,p,s,_,_ = F.fixture(self)
        graph = F.R.graph_for(p,home)
        by,out,_,_,selected,guards = graph
        req = PC.requirements(**{k:s[k] for k in (
            'cast','rates','character_mode','render_mode','environment_mode',
            'sound_mode','audio_mode','source_mode')})
        before = deepcopy(s)
        rules,audit = I.project(p,s,home,graph,req)
        self.assertEqual(s,before)
        who, = s['cast']
        from dataclasses import replace
        from collections import Counter
        for k,rule in req.items():
            if k in ('design-observation@'+who,'design-recipe@'+who):
                counts = Counter(dict(rule.exact_parent_kinds))
                counts.update([TA.SAS.SOURCE,TA.OA.KIND])
                rule = replace(rule,direct=(*rule.direct,TA.SAS.SOURCE,TA.SI.MODE),
                               exact_parent_kinds=tuple(sorted(counts.items())))
            self.assertEqual(rules[k],rule)
        def key(stem):
            return stem+'@'+who
        def stages(stem):
            return audit['bindings'][key(stem)]
        def one(stem):
            sid, = stages(stem)
            return sid

        views = stages('design-view')
        recipe = one('design-recipe')
        sheet,rig = one('character-sheet'),one('skeleton')
        raw = [i for i,(_,o) in selected[TR.BATCH].items() if o['kind']==TA.DD.RAW_KIND]
        self.assertGreater(len(raw),1)
        self.assertCountEqual([by[i]['inputs'][1] for i in views],raw)
        self.assertEqual(list(selected[one('c2-package')]),[recipe,*views])
        self.assertEqual(list(selected[rig]),[sheet])
        self.assertEqual(list(selected[one('articulation-orders')]),[sheet,rig])
        self.assertIn(one('c2-sheet-signature'),selected[sheet])
        self.assertIn(rig,selected[s[I.TP.FIELD][0]['stages']['camera']])
        self.assertNotIn(TR.PACK,audit['bindings'].get(key('design-pack'),()))

        report = PC.examine(PC.canon(p),PC.canon(s),PC.digest(s),policy=F.R.RUN.PL.POLICY,
                            routes=ROUTES,root=ROOT,home=home)
        actors = {key(stem) for stem in ('design-observation','design-recipe','design-view',
                  'c2-package','c2-design-draft','c2-design-set','c2-model-sheet','c2-sheet-unsigned',
                  'c2-sheet-signature','character-sheet','skeleton','articulation-orders')}
        ids = set()
        for role in actors:
            rows = [r for r in report['bound_rows'] if r['role']==role]
            self.assertEqual([r['stage'] for r in rows],audit['bindings'][role])
            self.assertTrue(rows)
            for row in rows:
                sid = row['stage']
                self.assertNotIn(sid,ids)
                ids.add(sid)
                self.assertIn(sid,s['auxiliary'])
                self.assertNotIn(sid,audit['auxiliary'])
                self.assertEqual(row['outputs'],out[sid])
                self.assertEqual(row['selected_inputs'],list(selected[sid]))
                self.assertEqual(row['guard_inputs'],list(guards[sid]))
        faults = report['structural_faults']
        missing = {f['role'] for f in faults if f['code']=='MISSING_ROLE'}
        self.assertFalse(actors & missing)
        self.assertFalse(any(f['code']=='AUXILIARY_BYPASS' and f['stage'] in ids for f in faults))
        for stem in ('design-art-jobs','design-provider-request','design-raw','design-pack'):
            self.assertIn(key(stem),missing)
        for stem in ('design-observation','design-recipe'):
            omissions = [f for f in faults if f['code']=='MISSING_DIRECT_INPUT' and f['role']==key(stem)]
            self.assertEqual(len(omissions),1)
            self.assertEqual(omissions[0]['detail'],'missing direct required stages: '+
                             ', '.join(sorted([key('design-art-jobs'),key('design-pack')])))
            self.assertFalse(any(f['code']=='EXACT_ARTIFACT_PARENT_SCOPE' and f['role']==key(stem)
                                 for f in report['holds']))
            self.assertEqual(len(selected[one(stem)]),7+int(stem=='design-recipe'))
            for k in ('character-source-context','original-design-intent',TA.SAS.SOURCE,TA.SI.MODE):
                sid, = audit['bindings'][k]
                self.assertIn(out[sid][0]['id'],selected[one(stem)])
        self.assertTrue(any(f['code']=='NATIVE_CHARACTER_ACTUAL_PROOF_REQUIRED'
                            and f['role']==key('design-observation') for f in report['holds']))
        self.assertFalse(report['shape_complete'] or report['production_ready'])
        self.assertIsNone(report['contract'])

        for change in ('hidden','reused','duplicate','cast'):
            bad = deepcopy(s)
            if change=='hidden':bad['auxiliary'].remove(sheet)
            if change=='reused':bad['bindings'][key('skeleton')] = [rig]
            if change=='duplicate':bad['auxiliary'].append(views[0])
            if change=='cast':bad[I.TP.FIELD][0]['actors'] = ['foreign']
            with self.subTest(change=change),self.assertRaises(ValueError):
                I.project(p,bad,home,graph,req)
        for change in ('view','signature','guard','retry'):
            bad = deepcopy(p)
            st = {r['id']:r for r in bad['stages']}
            if change=='view':
                a,b = views[:2]
                for k in ('inputs','needs'):
                    st[a][k][1] = st[b][k][1]
            elif change=='signature':
                sig = one('c2-sheet-signature')
                for k in ('inputs','needs'):
                    st[sheet][k].remove(sig)
            elif change=='guard':
                sig = one('c2-sheet-signature')
                st[sheet]['inputs'].remove(sig)
                st[sheet]['guard_inputs'] = [sig]
            else:
                st[rig]['retries'] = False
            with self.subTest(change=change),self.assertRaises(ValueError):
                I.project(bad,dict(s,project_sha256=PC.digest(bad)),home,F.R.graph_for(bad,home),req)


if __name__=='__main__':
    unittest.main(verbosity=2)
