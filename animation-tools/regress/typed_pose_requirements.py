"""Pure numerical directional coverage controls. No image, approval or runner."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character')]
from studio import typed_pose_requirements as R
from character import fixture as FX
from regress.source_fixture_helpers import pin

PR,PC = R.PR,R.PC


def numeric(exact=0):
    body = FX.BODIES['tall']
    sheet = dict(character='numeric',id='numeric-sheet',version=1,fixture=True,
                 height=body['height'],offsets=FX.offsets(body),widths=FX.widths(body))
    rig = PR.SK.build(sheet,PC.digest(sheet))
    item = dict(job=PC.digest('numeric-pose'),numeric_faults=[],solver_problem='',
                pose={},camera=PR.CM.look_at([0,0,8],[0,0,0],22,720,900))
    geometry = rig['parts']['Lupperarm']
    cam,rotation,origin,_,_,required = PR.projection_basis(rig,item,geometry)
    points = [cam.project(origin+rotation@p)[0].tolist() for p in PR.native_triple(geometry,required)]
    group = dict(actor=sheet['character'],side='L',part='upperarm',job=PC.digest('numeric-group'),
                 source_components=[])
    item['layers'] = [group]
    measured = {}
    for n,view in enumerate(R.CJ.VIEWS):
        role = 'component-body:Lupperarm:'+view
        art = pin('numeric-'+view,'component-materialized',PC.digest(role))
        group['source_components'].append(dict(art=art,role=role,side='L',view=view,
                                               geometry=geometry,anchor_xy=points[0]))
        calibration = dict(format=PR.CAL_RULE,component=art,role=role,geometry=geometry,
                           source_xy=points,view_local=(required if n<exact else -required).tolist(),
                           canvas=[720,900],independent_method='test-only numerical control')
        measured[art['id']] = dict(doc=calibration,pin=pin('cal-'+view,PR.CAL,PC.digest(calibration)))
    return rig,item,measured,dict(source_event='test-only')


class Tests(unittest.TestCase):
    def test_missing_ambiguous_exact(self):
        for count,status in ((0,R.MISSING),(1,None),(2,R.AMBIGUOUS)):
            args = numeric(count)
            before = deepcopy(args)
            orders = R._requirements(*args)
            self.assertEqual(args,before)
            if status is None:
                self.assertEqual(orders,[])
                continue
            order, = orders
            self.assertEqual(order['status'],status)
            self.assertEqual(order['job'],args[1]['job'])
            self.assertEqual(order['group'],args[1]['layers'][0]['job'])
            self.assertEqual(order['part'],'Lupperarm')
            self.assertEqual(order['angle_deg'],PR.ANGLE_DEG)
            self.assertEqual(order['similarity_tol_px'],PR.SIMILARITY_TOL_PX)
            self.assertEqual(sum(c['outcome']=='EXACT_FIT' for c in order['candidates']),count)
            self.assertEqual(len(order['requested_view_local']),3)
            self.assertEqual(order['scope_sha256'],PC.digest({k:v for k,v in order.items() if k!='scope_sha256'}))
            for key in ('mirror_allowed','nearest_view_allowed','execution_authorized',
                        'provider_authorized','media_authorized','production_release'):
                self.assertIs(order[key],False)
            args[3]['source_event'] = 'changed'
            self.assertNotEqual(R._requirements(*args)[0]['scope_sha256'],order['scope_sha256'])
            hold = R.PendingSources(orders,[])
            self.assertEqual(hold.orders,orders)
            self.assertNotIn(order['unit'],str(hold))
            self.assertNotIn(order['part'],repr(hold))

    def test_missing_measurement_invalid_shape_and_unsupported(self):
        args = numeric(1)
        other = args[2].pop('numeric-side')
        self.assertEqual(R._requirements(*args)[0]['status'],R.UNCALIBRATED)
        args[2]['numeric-side'] = other
        other['doc']['view_local'] = [0,0,0]
        self.assertEqual(R._requirements(*args)[0]['status'],R.INVALID)
        args = numeric(1)
        extra = dict(actor='numeric',side='C',part='coat',job=PC.digest('unsupported'),
                     source_components=[dict(role='component-costume:coat:C:front',
                                             art=pin('coat','component-materialized'))])
        args[1]['layers'].append(extra)
        row, = R._requirements(*args)
        self.assertEqual(row['status'],R.UNSUPPORTED)
        self.assertIsNone(row['requested_view_local'])

    def test_foreign_or_incomplete_sources_and_unrelated_holds(self):
        for fault in ('foreign','repeated','missing','solver'):
            args = numeric()
            sources = args[1]['layers'][0]['source_components']
            if fault=='foreign':
                sources[0]['role'] = 'component-body:Rupperarm:front'
            elif fault=='repeated':
                sources[-1] = sources[0]
            elif fault=='missing':
                sources.pop()
            else:
                args[1]['solver_problem'] = 'inert fault'
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                R._requirements(*args)
        rule = dict(id='test',coordinator=PR.PLAN)
        self.assertEqual(R.pending(None,[rule],{'test':dict(status='WAIT_DEPENDENCIES')}),[])
        with self.assertRaises(ValueError):
            R.pending(None,[rule],{'test':dict(status='EXACT_DECLARATION_HELD')})


if __name__=='__main__':
    unittest.main()
