"""Unsigned numeric C3 review templates. No registered art, verdicts or worker calls."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress import f_component_catalog as F
from regress.source_fixture_helpers import pin
from assets import generated_design_observation as GO, articulation_raster as PR
from studio import design_independent_review_work_order as O


def fixture():
    jobs,pack,obs,*_ = F.data()
    pack['production_release'] = False
    obs['measurement_intake'] = dict(pack=obs['pack'],event='unsigned-test-only',packet_sha256='c'*64)
    units = GO.calibration_units(jobs,pack)
    rows = []
    for u in units:
        if not u['role'].startswith('component-body:'):
            continue
        # Synthetic, nonparallel axis and three anchors for shape validation
        # only. This is never submitted as a real measurement or decision.
        g = u['component']['geometry']
        axis = min(range(3),key=lambda n:abs(g['a'][n]-g['b'][n]))
        rows.append(dict(job=u['job'],role=u['role'],raw=deepcopy(u['raw']),
                         geometry=deepcopy(g),canvas=list(u['canvas']),
                         view_local=[int(n==axis) for n in range(3)],
                         source_xy=[[10,10],[10,34],[17,22]],
                         independent_method='inert numeric shape test only'))
    artifact = pin('inert-component-observation',GO.CC.OBS_KIND)
    req = dict(phase='observation',mode=GO.C3,artifact=artifact,future_observation=artifact['id'],
               gate='component-observation-review',rule_version='component-observation-review-1',
               units=units,packet_info=dict(observation=obs))
    return req,dict(note='Unsigned metadata template for arithmetic checks.',pose_calibrations=rows)


class Tests(unittest.TestCase):
    def test_one_exact_review_and_unchanged_note_only_path(self):
        req,submission = fixture()
        obs = req['packet_info']['observation']
        rows,units = submission['pose_calibrations'],req['units']
        original = deepcopy((req,submission))
        basic = GO.observation_review_evidence(obs,submission['note'])
        self.assertNotIn('pose_calibrations',basic[0])
        self.assertEqual(O._observation_evidence(req,dict(note=submission['note'])),('PASS',basic))
        evidence = GO.observation_review_evidence(obs,submission['note'],pose_calibrations=rows,units=units)
        self.assertEqual(evidence,[dict(basic[0],pose_calibrations=rows)])
        self.assertEqual(O._observation_evidence(req,submission),('PASS',evidence))
        envelope = dict(evidence=evidence)
        self.assertEqual(GO.reviewed_observation(obs,envelope,units=units),envelope)
        with self.assertRaises(ValueError):
            GO.reviewed_observation(obs,envelope)
        with self.assertRaises(ValueError):
            GO.reviewed_observation(dict(obs,format=GO.DA.OBS),envelope,units=units)
        with self.assertRaises(PR.Hold):
            PR.reviewer_calibration(rows[0],obs,dict(verdict=basic[0]['verdict'],evidence=basic),
                                    rows[0]['raw'],req['artifact'])
        self.assertEqual((req,submission),original)

    def test_decision_binds_both_job_set_and_every_measurement(self):
        req,submission = fixture()
        template = O.decision_template(req,submission)
        self.assertIs(template['approved'],False)
        with self.assertRaises(ValueError):
            O._check_decision(req,req,submission,template)
        # Only compare the request digests. No signer, manifest or recording.
        expected = O.decision_for(req,submission)
        O._check_decision(req,req,submission,expected)
        change = deepcopy(submission)
        change['pose_calibrations'][0]['source_xy'][2][0] += 1
        with self.assertRaises(ValueError):
            O._check_decision(req,req,change,expected)
        with self.assertRaises(ValueError):
            O._check_decision(req,dict(req,units=req['units'][:-1]),submission,expected)
        with self.assertRaises(ValueError):
            O._observation_evidence(dict(req,mode=GO.C2),submission)

    def test_invalid_rows_cannot_replace_calibrated_body_set(self):
        req,submission = fixture()
        obs = req['packet_info']['observation']
        units = req['units']
        other = next(u for u in units if not u['role'].startswith('component-body:'))
        good = GO.observation_review_evidence(obs,submission['note'],units=units,
                                              pose_calibrations=submission['pose_calibrations'])
        for fault in ('missing','duplicate','swap','foreign','extra','geometry','canvas',
                      'raw','pin_type','anchors','anchor_origin','view','method','empty'):
            with self.subTest(fault=fault):
                rows = deepcopy(submission['pose_calibrations'])
                if fault=='missing': rows.pop()
                if fault=='duplicate': rows[-1] = rows[0]
                if fault=='swap': rows[0],rows[1] = rows[1],rows[0]
                if fault=='foreign': rows[0].update(job=other['job'],role=other['role'],raw=other['raw'])
                if fault=='extra': rows[0]['approved'] = True
                if fault=='geometry': rows[0]['geometry']['radius'] *= 2
                if fault=='canvas': rows[0]['canvas'][0] += 1
                if fault=='raw': rows[0]['raw']['fp'] = '0'*64
                if fault=='pin_type': rows[0]['raw']['version'] = True
                if fault=='anchors': rows[0]['source_xy'][2] = [10,10]
                if fault=='anchor_origin': rows[0]['source_xy'][0] = [30,30]
                if fault=='view': rows[0]['view_local'] = [0,0,0]
                if fault=='method': rows[0]['independent_method'] = ''
                if fault=='empty': rows.clear()
                with self.assertRaises(ValueError):
                    O._observation_evidence(req,dict(submission,pose_calibrations=rows))
                with self.assertRaises(ValueError):
                    GO.reviewed_observation(obs,dict(evidence=[dict(good[0],pose_calibrations=rows)]),
                                            units=units)

    def test_current_units_reject_foreign_candidate_pack_or_work(self):
        jobs,pack,*_ = F.data()
        pack['production_release'] = False
        with self.assertRaises(ValueError):
            GO.calibration_units(jobs,dict(pack,items=pack['items'][:-1]))
        altered = deepcopy(pack)
        altered['items'][0]['raw']['sha256'] = '0'*64
        with self.assertRaises(ValueError):
            GO.calibration_units(jobs,altered)
        jobs['jobs'][0]['canvas'][0] += 1
        with self.assertRaises(ValueError):
            GO.calibration_units(jobs,pack)


if __name__=='__main__':
    unittest.main()
