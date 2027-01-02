"""Unsigned C2 metadata from one prepared story. No worker or signing calls."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_single_actor_setup as setup, typed_actor_requests as F
from regress.source_fixture_helpers import pin
from studio import typed_actor_inputs as I

TA,TD,TR = I.TA,I.TD,I.TR


class Tests(unittest.TestCase):
    def test_declared_and_measured_pairs(self):
        project,home,scope,jobs,pack,pins,_ = setup.fixture(self,fps=24)
        who, = scope['cast']
        self.assertEqual(scope['rates'],[24,48,60])
        replay = TA.continuation(project,home,scope,jobs,pack,pins)
        self.assertEqual(replay['requests'],[])
        self.assertFalse(replay['can_execute'] or replay['provider_authorized'] or replay['production_release'])
        by,out = TR._graph(project,home)[:2]
        obs, = replay['actor_stages']['design-observation@'+who]
        recipe, = replay['actor_stages']['design-recipe@'+who]
        pair = [scope['bindings'][name][0] for name in I.PLAN]
        outputs = [out[sid][0]['id'] for sid in pair]
        raw = by[TD.JOB]['inputs'][2]
        base = [TD.JOB,TR.PACK,I.SCENE[0],raw,I.SCENE[1]]
        deps = [TD.JOB,TR.PACK,I.SCENE[0],TD.STORY,I.SCENE[1]]
        for sid,tail in ((obs,[]),(recipe,[obs])):
            self.assertEqual(by[sid]['needs'],deps+pair+tail)
            self.assertEqual(by[sid]['inputs'],base+outputs+tail)
            self.assertEqual(by[sid]['guard_inputs'],[])
        self.assertTrue(I.check_declaration(project,by[obs]))
        with self.assertRaises(ValueError):
            I.context(None,None,{},base+outputs)
        for fault in ('both','guard','reorder','duplicate','extra','alias','retry'):
            changed = deepcopy(by[obs])
            if fault=='retry':
                changed['retries'] = 1
            else:
                if fault=='guard':
                    changed['guard_inputs'] = outputs
                for k in ('inputs','needs'):
                    v = changed[k]
                    if fault in ('both','guard'):
                        del v[-2:]
                    elif fault=='reorder':
                        v[-2:] = v[-2:][::-1]
                    elif fault=='duplicate':
                        v[-1] = v[-2]
                    elif fault=='extra':
                        v.append('foreign')
                    else:
                        v[-1] = I.SCENE[1]
            bad = dict(project,stages=[changed if t['id']==obs else t for t in project['stages']])
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                I.check_declaration(bad,changed)

        bundle,old = F._measurements(jobs,pack,pins)
        inputs = old+[pins[i] for i in outputs]
        targets = replay['measurements']
        with self.assertRaises(ValueError):
            TA._entries(bundle,targets,jobs,pack,inputs)
        for row in bundle['entries']:
            row['packet']['inputs'] = sorted(inputs,key=lambda p:p['id'])
        self.assertEqual(set(TA._entries(bundle,targets,jobs,pack,inputs)),{obs})
        for change in (dict(version=True),dict(kind='data'),dict(kind=I.PLANNED[0]),
                       dict(id=I.SCENE[1])):
            bad = inputs[:-1]+[dict(inputs[-1],**change)]
            with self.subTest(change=change),self.assertRaises(ValueError):
                I.measurement_inputs(bad,jobs)
        with self.assertRaises(ValueError):
            I.measurement_inputs(inputs[:-1],jobs)
        with self.assertRaises(ValueError):
            TA._entries(bundle,targets,jobs,pack,inputs[:-1]+[dict(inputs[-1],version=2)])

    def test_scope_cannot_be_downgraded_by_omitting_both_inputs(self):
        raw = 'test-only-story'
        pair = ['test-only-record','test-only-intent']
        roles = dict(source=raw,source_record=pair[0],original_intent=pair[1])
        base = [TD.JOB,TR.PACK,I.SCENE[0],raw,I.SCENE[1]]
        self.assertEqual(I._roster(sorted(base+pair),raw,I.SD.SINGLE,roles),pair)
        self.assertEqual(I._roster(base,raw,I.SD.MULTI,None),[])
        for ids,authority,work in ((base,I.SD.SINGLE,None),(base,I.SD.SINGLE,roles),
                (base+pair,I.SD.MULTI,None),(base+pair[:1],I.SD.SINGLE,roles),
                (base+pair+pair,I.SD.SINGLE,roles),(base+[pair[0],'wrong'],I.SD.SINGLE,roles),
                (base+pair,I.SD.SINGLE,dict(roles,source='other'))):
            with self.subTest(ids=ids,authority=authority),self.assertRaises(ValueError):
                I._roster(ids,raw,authority,work)

    def test_same_story_reading_and_subjects(self):
        source = {k:pin('test-'+k,'data') for k in ('source','normalized','reading')}
        plan = {k:TA.A.auth(p) for k,p in source.items()}
        original = dict(source=plan['source'],subjects=[dict(test_value=1)],
                        source_record=pin('test-record',I.SCENE[0]),intent=pin('test-intent',I.OA.KIND))
        owner = dict(original,source_record=pin('plan-record',I.PLANNED[0]),
                     intent=pin('plan-intent',I.OA.KIND))
        I._same_source(source,plan,original,owner)
        for k in plan:
            altered = deepcopy(plan)
            altered[k]['version'] += 1
            with self.subTest(changed=k),self.assertRaises(ValueError):
                I._same_source(source,altered,original,owner)
        for mutation in (dict(subjects=[dict(test_value=True)]),dict(intent=original['intent']),
                         dict(source_record=original['source_record'])):
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):
                I._same_source(source,plan,original,dict(owner,**mutation))


if __name__=='__main__':
    unittest.main(verbosity=2)
