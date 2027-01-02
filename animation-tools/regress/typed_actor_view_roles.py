"""Unsigned cast records only. Never create a grant, receipt file, worker or key."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_actor_views as A, typed_cast_settlement as C
from regress.source_fixture_helpers import pin
from studio import typed_actor_view_roles as R

TR,TD,PC,V = R.TR,R.TD,R.PC,R.V


def fixture(n=2,*,fault=None):
    """Replay actual whole-set and actor metadata validators on labelled stand-ins."""
    work,design,orders,jobs,_,pins,dispatch = A.fixture(n)
    raw = work['source']
    def root(sid,p):
        return dict(id=sid,assets={p['id']:{'sha256':p['sha256']}})
    project = dict(name='unsigned-actor-roles',source=dict(origin=A.SAS.OS.ORIGIN),
                   character_order_scope=A.TA.CSR.bind(orders),
                   stages=[root(TD.STORY,raw),root(TD.DISPATCH,jobs['intent']),
                           dict(id=TD.JOB,inputs=[A.SAS.WORK,A.SI.MODE,raw['id'],jobs['intent']['id']])])
    cast = sorted(orders['actors'])
    rules = PC.requirements('typed-text',cast=cast,rates=orders['rates'],**orders['profile'])
    ids = {k:TD.JOB if k=='job_set' else 'test-'+k for k in TR.DR.EVIDENCE}
    del pins[TR.PACK]
    attempt = C._attempt(project,jobs,ids,pins,jobs['jobs'],1,fault=fault)
    pack = C._pack(jobs,pins,[attempt])
    covered = C.CS.validate(project,jobs,pins,[attempt],pack=pack)
    views = V.derive(work,design,orders,jobs,pack,pins,dispatch)
    PC.need(covered=={a:v['jobs'] for a,v in views.items()},'different settled actor assignments')

    # These placeholders represent graph output IDs only. No Manifest,
    # signed transport, enrollment, real registration or approval is present.
    groups = TR.return_groups(jobs,ids,{i:i for i in ids.values()})
    mapped = {k:[q['id'] for q in seq] for k,seq in groups.items()}
    for sid,rid in zip(mapped[TR.SOURCE],mapped[TR.RAW],strict=True):
        pins[sid] = pin(sid,TR.DR.SOURCE_KIND,pins[rid]['sha256'])
    settlement = {kind:ids[k] for k,kind in TR.DR.EVIDENCE.items()}
    for key in R._lane():
        if key in mapped:
            continue
        (kind,_), = rules[R._role(key,cast[0])].kinds
        sid = settlement.get(kind,'test-'+key)
        mapped[key] = [sid]
        if sid not in pins:
            pins[sid] = pin(sid,kind,PC.digest(['TEST_ONLY',sid]))
    return views,cast,rules,mapped,pins


class Tests(unittest.TestCase):
    def test_exact_actor_references_to_one_settled_attempt(self):
        for n in (1,2):
            args = fixture(n)
            views,cast,rules,mapped,pins = args
            original = deepcopy(mapped)
            report = R._inventory(*args)
            self.assertEqual(mapped,original)
            self.assertEqual(report['views'],views)
            self.assertFalse(report['execution_authorized'] or report['provider_authorized']
                             or report['production_release'])
            self.assertEqual(set(report['evidence']),{i for v in mapped.values() for i in v})
            for who in cast:
                key = lambda stem:'design-'+stem+'@'+who
                for stem in ('dispatch-intent','observation','recipe','view','adoption'):
                    self.assertNotIn(key(stem),report['roles'])
                for stem in ('art-jobs','provider-request','budget','preflight','ledger','executor',
                             'studio-readiness','readiness','authorization','started','terminal-content',
                             'terminal','billing-record','billing-source','charge','settlement',
                             'return-bytes','raw','batch','pack'):
                    role = key(stem)
                    self.assertEqual(report['roles'][role]['view'],who)
                    refs = R.evidence_ids(report,role)
                    self.assertTrue(refs)
                    self.assertTrue(all(rules[role].kinds==((pins[i]['kind'],1),) for i in refs))
                self.assertEqual(R.evidence_ids(report,key('raw')),{p['id'] for p in views[who]['raw']})
                self.assertEqual(R.evidence_ids(report,key('art-jobs')),{TD.JOB})
                self.assertEqual(R.evidence_ids(report,key('pack')),{TR.PACK})
            for shared in (TR.SOURCE,TR.RAW):
                refs = [i for a in cast for i in R.evidence_ids(report,R._role(shared,a))]
                self.assertCountEqual(refs,mapped[shared])
            self.assertEqual(len(report['roles']),20*n)
            self.assertFalse(R.evidence_ids(None,key('pack')))
            with self.assertRaises(ValueError):
                R.checked(report,{},None,{},rules)

    def test_missing_or_foreign_evidence_does_not_resolve(self):
        args = fixture(2)
        for fault in ('missing','mix','duplicate','stale','settlement','wrong-role','alias','raw','grant'):
            views,cast,rules,mapped,pins = deepcopy(args)
            a,b = cast
            if fault=='missing':
                views.pop(b)
            elif fault=='mix':
                views[a],views[b] = views[b],views[a]
            elif fault=='duplicate':
                mapped[TR.RAW][-1] = mapped[TR.RAW][0]
            elif fault=='stale':
                pins[TD.JOB] = dict(pins[TD.JOB],version=2)
            elif fault=='settlement':
                mapped.pop('scene-design-settlement')
            elif fault=='wrong-role':
                mapped['scene-design-terminal'],mapped['scene-design-settlement'] = (
                    mapped['scene-design-settlement'],mapped['scene-design-terminal'])
            elif fault=='alias':
                mapped['design-pack@'+a] = [TR.PACK]
            elif fault=='raw':
                views[b]['raw'][0] = views[a]['raw'][0]
            else:
                views[a]['provider_authorized'] = True
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                R._inventory(views,cast,rules,mapped,pins)
        with self.assertRaises(ValueError):fixture(fault='partial')


if __name__=='__main__':
    unittest.main(verbosity=2)
