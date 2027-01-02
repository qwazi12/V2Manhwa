"""Inert witness shapes only. No pixels, signed approvals or private producers."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress import production_cels as F
from studio import typed_layer_requests as T

P = T.P


def observations(rows):
    """Synthetic answers to the existing unsigned review template."""
    proxy = [r for r in rows if r['rule'] in ('CELV-02','CELV-04')]
    return T.CO.evidence([dict(r,verdict='NEEDS REVIEW') for r in proxy],
        [dict(unit=r['unit_id'],scope_sha256=r['visual_scope_sha256'],
              verdict=r['verdict'],observed=r['observed']) for r in proxy])


def fixture(group='quantified'):
    job, = F.data()[3]['jobs']
    job['geometry'] = None if group=='unresolved' else dict(p=[[2,2],[9,9]],z=[1,1],w=3)
    if group=='occluded':
        job['state'] = 'occluded'
    job['id'] = P.digest({k:v for k,v in job.items() if k not in ('uses','id')})
    cel = F.pin('current-layer',P.CEL_KIND)
    artifact = dict(cel,shot=job['shot'],frames=[job['i'],job['i']+1])
    ctx = SimpleNamespace(m=SimpleNamespace(d={'artifacts':{cel['id']:artifact}}),id=cel['id'])
    measure = dict(decoded_bgra_sha256=P.digest('inert decoded identity'),
                   visible_pixels=0 if group=='occluded' else 12,
                   bbox=None if group=='occluded' else [2,2,10,10])
    rows = [P.CVR.finding(ctx,'CELV-01','PASS','inert technical row',job['id'],'measured')]
    def add(rule,unit,scope):
        row = P.CVR.finding(ctx,rule,'PASS','inert example observation for '+unit,unit,'proxy',scope)
        rows.append(dict(row,review_event='inert-review',review_scope_sha256=scope['scope_sha256']))
    for item in P.CVR.unit_scope(job,artifact,measure):
        add('CELV-02',item['unit'],item)
    rules = {'occluded':['CGQ-01'],'unresolved':['CGQ-02'],
             'quantified':['CGQ-03','CGQ-04','CGQ-05','CGQ-06','CGQ-07']}[group]
    for rule in rules:
        details = dict(scope=T.CQ.digest(T.CQ.scope(job)),actual_decoded=measure['decoded_bgra_sha256'],
                       finding=T.CQ.item(rule,'NEEDS REVIEW','inert geometry observation'),
                       metrics=dict(alpha_sha256=P.digest('inert alpha'),paint_pixels=measure['visible_pixels']))
        add('CELV-04',job['id']+'/'+rule,dict(scope_sha256=P.digest(details),exact=details))
    rows.append(P.CVR.finding(ctx,'CELV-07','PASS','inert summary',
                              job['id']+'/independent-picture','proxy'))
    return job,cel,rows,dict(verdict='PASS',event='inert-review',evidence=observations(rows))


class Tests(unittest.TestCase):
    def test_complete_metadata_never_supplies_its_own_authority(self):
        for group in ('quantified','unresolved','occluded'):
            inputs = fixture(group)
            before = deepcopy(inputs)
            job,cel,rows,_ = inputs
            self.assertEqual(T._reviewed_digest(*inputs),P.digest('inert decoded identity'))
            self.assertEqual(inputs,before)
            with self.assertRaises(ValueError):
                T._decoded(job,cel,rows)
            with self.assertRaises(ValueError):
                T._layer_digest(None,F.pin('jobs',P.JOB_KIND),job,cel)

    def test_missing_or_wrong_review(self):
        for change in ('event','scope','answer','missing','unsigned','summary','technical','alias',
                       'duplicate','wrong_job','clock','raw','failed','unknown'):
            job,cel,rows,d = fixture()
            if change=='event':
                d['event'] = 'superseded'
            elif change=='scope':
                rows[1]['review_scope_sha256'] = P.digest('stale')
            elif change=='answer':
                rows[1]['observed'] = 'a different observation'
            elif change=='missing':
                d['evidence'].pop()
            elif change=='unsigned':
                del rows[-2]['review_event']
            elif change=='summary':
                rows.pop()
            elif change=='technical':
                rows[0]['evidence']['kind'] = 'proxy'
            elif change=='alias':
                cel['version'] += 1
            elif change=='duplicate':
                rows[2] = deepcopy(rows[1])
            elif change=='wrong_job':
                job['part'] = 'other'
            elif change=='clock':
                rows[1]['frames'] = [1,2]
            elif change=='raw':
                rows[-2]['evidence']['sha256'] = P.digest('changed')
            elif change=='failed':
                rows[0]['verdict'] = 'FAIL'
            else:
                d['verdict'] = 'NEEDS REVIEW'
            with self.subTest(change=change),self.assertRaises(ValueError):
                T._reviewed_digest(job,cel,rows,d)

    def test_rehashed_answers_do_not_waive_machine_scope_or_failure(self):
        for change in ('inner_fail','false_pass','pixels','alpha','decoded','pose','missing_visual',
                       'missing_geometry','reordered'):
            job,cel,rows,d = fixture()
            r = rows[-2]
            detail = r['visual_scope']
            if change in ('inner_fail','false_pass'):
                detail['finding']['verdict'] = 'FAIL' if change=='inner_fail' else 'PASS'
            elif change=='pixels':
                detail['metrics']['paint_pixels'] += 1
            elif change=='alpha':
                detail['metrics']['alpha_sha256'] = P.digest('different alpha')
            elif change=='decoded':
                detail['actual_decoded'] = P.digest('different layer')
            elif change=='pose':
                detail['scope'] = P.digest('different source scope')
            elif change=='missing_visual':
                rows.pop(1)
            elif change=='missing_geometry':
                rows.pop(-3)
            else:
                rows[1],rows[2] = rows[2],rows[1]
            r['review_scope_sha256'] = r['visual_scope_sha256'] = P.digest(detail)
            d['evidence'] = observations(rows)
            with self.subTest(change=change),self.assertRaises(ValueError):
                T._reviewed_digest(job,cel,rows,d)


if __name__=='__main__':
    unittest.main(verbosity=2)
