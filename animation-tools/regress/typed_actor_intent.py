"""Read-only actor intents on disposable original-authoring metadata.

No signed authority, provider, execution, approval or media is supplied.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_actor_views as F
from studio import typed_actor_intent as I, typed_actor_view_roles as R


def fixture(n=2):
    originals = {}
    args = F.fixture(n,originals=originals)
    work,design,orders,jobs,pack,pins,dispatch = args
    return F.V.derive(*args),orders['actors'],work,design,dispatch,pins,originals


class Tests(unittest.TestCase):
    def test_one_reviewed_job_per_actor_and_no_dispatch(self):
        for n in (1,2):
            args = fixture(n)
            before = deepcopy(args)
            views,cast,work,design,dispatch,pins,originals = args
            roles = I.derive(*args)
            self.assertTrue(I.verify(roles,*args))
            self.assertEqual(args,before)
            self.assertEqual(set(roles),{I.PREFIX+k for k in cast})
            self.assertEqual(len({v['work_jobs'][0] for v in roles.values()}),n)
            for who,order in cast.items():
                key = I.PREFIX+who
                v = roles[key]
                approved,_ = F.V.CB._order(order,work,design,True)
                self.assertEqual(v['work_jobs'],[approved['job_id']])
                self.assertEqual(v['scene_job'],order['canonical_job'])
                self.assertEqual(v['view'],who)
                self.assertEqual(v['format'],I.FORMAT)
                self.assertIs(v['derived'],True)
                self.assertEqual({v[k]['id'] for k in ('scene_owner','plan_owner')},set(originals))
                for k in ('scene_owner','plan_owner','scene_work','plan_work','dispatch_source'):
                    self.assertEqual(v[k],views[who][k])
                    self.assertEqual(v[k],pins[v[k]['id']])
                self.assertFalse(R.evidence_ids(dict(roles=roles),key))
                for k in ('owner_evidence','dispatch_authorized','execution_authorized',
                          'provider_authorized','production_release'):
                    self.assertIs(v[k],False)
                # The public result and the unchanged shared request both
                # fail where a dispatch for the single plan job is required.
                with self.assertRaises(ValueError):
                    F.DD.validate_intent(v)
                with self.assertRaises(ValueError):
                    F.V.CB.actor_intent(dispatch,approved['job_id'])
                with self.assertRaises(ValueError):
                    F.DD.recipe(design,v['plan_work'],v,v['dispatch_source'],
                                [views[who]['source'],v['plan_owner']])

    def test_reject_edited_projection_or_aliased_producer(self):
        args = fixture()
        roles = I.derive(*args)
        a,b = sorted(roles)
        for fault in ('two','foreign','missing','alias','flag','dispatch','actor','selected'):
            altered = deepcopy(roles)
            left,right = altered[a],altered[b]
            if fault=='two':
                left['work_jobs'] = sorted(left['work_jobs']+right['work_jobs'])
            elif fault=='foreign':
                left['work_jobs'] = right['work_jobs']
            elif fault=='missing':
                del left['plan_owner']
            elif fault=='alias':
                left['scene_owner'] = left['plan_owner']
            elif fault=='flag':
                left['owner_evidence'] = True
            elif fault=='dispatch':
                left['dispatch_authorized'] = True
            elif fault=='actor':
                altered[a],altered[b] = right,left
            else:
                left['evidence'] = [left['dispatch_source']['id']]
                with self.assertRaises(ValueError):
                    R.evidence_ids(dict(roles=altered),a)
            if fault in ('two','foreign'):
                with self.assertRaisesRegex(ValueError,'exactly this actor plan job'):
                    F.V.CB.actor_intent(dict(args[4],work_jobs=left['work_jobs']),roles[a]['work_jobs'][0])
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                I.verify(altered,*args)

    def test_both_originals_and_exact_actor_required_for_derivation(self):
        args = fixture()
        for fault in ('absent','stale','changed','resealed','wrong-job','other-actor','partial-cast'):
            for side in ('scene_owner','plan_owner'):
                bad = deepcopy(args)
                views,cast,work,design,dispatch,pins,originals = bad
                a,b = sorted(views)
                i = views[a][side]['id']
                if fault=='absent':
                    originals.pop(i)
                elif fault=='stale':
                    pins[i] = dict(pins[i],version=2)
                elif fault in ('changed','resealed'):
                    d = originals[i] = deepcopy(originals[i])
                    d['subjects'][0]['style'] = 'foreign creative choices'
                    if fault=='resealed':
                        pins[i] = dict(pins[i],sha256=F.digest(d))
                        for v in views.values():
                            v[side] = pins[i]
                elif fault=='wrong-job':
                    views[a]['plan_job'] = views[b]['plan_job']
                elif fault=='other-actor':
                    views[a] = views[b]
                else:
                    views.pop(a)
                with self.subTest(fault=fault,side=side),self.assertRaises(ValueError):
                    I.derive(*bad)


if __name__=='__main__':
    unittest.main(verbosity=2)
