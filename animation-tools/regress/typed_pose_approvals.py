"""Unsigned declaration checks only. No files, signatures or approvals are supplied as proof."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_single_adoption as F
from studio import character_pose_requests as P, typed_actor_inputs as AI

CI = AI.originals


class Tests(unittest.TestCase):
    def test_original_scene_and_plan_selected_before_pose_approval(self):
        home,project,scope,roles,_,_ = F.fixture(self)
        by,out,_,_,selected,_ = F.TA.TR._graph(project,home)
        who, = scope['cast']
        bound = {**scope['bindings'],**roles}
        def one(stem):
            sid, = bound[stem+'@'+who]
            return sid

        design,component,assembly = map(one,('design-observation','component-observation','assembly-jobs'))
        # Selected ancestry only. Adoption must remain a guard.
        deps = {sid:{parent for parent,_ in values.values()} for sid,values in selected.items()}
        parents = P.PC.closure(by,deps)[assembly]
        self.assertNotIn(one('design-adoption'),parents)
        kinds = {o['id']:o['kind'] for sid in parents for o in out[sid]}
        upstream = set(kinds)
        intents = [i for i,k in kinds.items() if k==AI.OA.KIND]
        planned = CI.targets(by)
        self.assertCountEqual(intents,[CI.SCENE[1],planned[1]])

        def roster(stages=by,bindings=bound,ids=intents,anc=upstream):
            doc = dict(project,stages=list(stages.values()))
            return P._original_owners(doc,stages,bindings,who,design,component,anc,ids)
        pair,job = roster()
        self.assertEqual(pair,planned)
        self.assertEqual(job,one('component-art-jobs'))
        self.assertEqual(by[design]['inputs'][5:],by[job]['inputs'][7:9])
        self.assertEqual(roster(ids=intents[::-1]),(pair,job))
        with self.assertRaises(ValueError):
            F.poses.checked(None,project,home,scope,[],{})
        for bad in ([],intents[:1],intents[1:],intents+['other'],[intents[0]]*2,
                    [CI.SCENE[1],'substituted'],['other',pair[1]]):
            with self.subTest(intents=bad),self.assertRaises(ValueError):
                roster(ids=bad)
        for missing in (*CI.SCENE,*pair,design,component,job):
            with self.subTest(missing=missing),self.assertRaises(ValueError):
                roster(anc=upstream-{missing})
        for key in (*CI.PLAN,'design-observation@'+who,'component-observation@'+who):
            with self.subTest(role=key),self.assertRaises(ValueError):
                roster(bindings={**bound,key:[CI.SCENE[1]]})
        for sid,n in ((design,4),(job,6)):
            for kind in ('swap','guard','alias'):
                bad = deepcopy(by[sid])
                for field in ('needs','inputs'):
                    row = bad[field]
                    if kind=='swap':
                        row[n],row[n+2] = row[n+2],row[n]
                    elif kind=='guard':
                        if field=='inputs':
                            bad['guard_inputs'].append(row.pop(n+2))
                    else:
                        row[n+2] = row[n]
                with self.subTest(stage=sid,attack=kind),self.assertRaises(ValueError):
                    roster(stages={**by,sid:bad})

    def test_other_typed_paths_still_require_a_single_owner(self):
        def roster(stages,ids):
            return P._original_owners({},stages,{},None,None,None,set(ids),ids)
        for stages,owner in (({},'existing-owner'),({AI.TD.JOB:{}},CI.SCENE[1])):
            self.assertIsNone(roster(stages,[owner]))
            for ids in ([],[owner,owner],[owner,'other']):
                with self.assertRaises(ValueError):
                    roster(stages,ids)


if __name__=='__main__':
    unittest.main()
