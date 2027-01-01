"""Actual current source-authorized native numerical motion with physical HOLD.
Disposable fixture signatures and schema-only mocked upstream artwork/source
standing. No live calibration, actual owner/reviewer or media.
"""
import copy,sys,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
import grounded_jump_authority as source_fixture
from motion import grounded_jump_authority as GJA,grounded_jump_motion as GJP,approved_native as AN,layout_approved as AAG,worker as W
from studio import manifest as MF
from manifest import Manifest
import gateset as GS,policy as PL
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.controls=[]
        for k in (0,1):
            helper=source_fixture.Tests('test_closed_native_production_roles');helper.addCleanup=cls.addClassCleanup
            m,project,put,stage,ids,guards,sign,L,P,rig=helper.fixture(k,motion=True)
            with patch.object(AAG.PC,'approved'),patch.object(AAG,'rig_guard'),patch.object(AAG,'layout',return_value=L):
                r=stage(GJA,GJA.REVIEW,'review',ids,guards);d=AAG.CEL.read(r.file)
                m.record('review',GJA.RG,'PASS',GJA.decision(GJA.RG,d),GJA.RR,by=sign['fixture-reviewer'])
                m.record('review',GJA.OG,'PASS',GJA.decision(GJA.OG,d),GJA.OR,by=sign['fixture-owner'])
                auth=stage(GJA,GJA.KIND,'auth',[*ids,'review'],guards);assert GS.run_gates(m,'auth',PL.POLICY,auth)[GJA.SG]=='PASS'
                s=stage(AN,AN.STAGE,'stage',['plan','layout','auth'],[])
                a=stage(AN,AN.MOTION,'motion',['plan','layout','stage','rig','sheet','art','segment-model'],[])
                M=AAG.CEL.read(a.file)
                result=GS.run_gates(m,'motion',PL.POLICY,a);print('current source native numeric fixture',k,result,flush=True)
                cls.controls.append((m,project,put,stage,sign,L,P,rig,M,result))
    def test_two_source_native_numeric_receipts_and_mandatory_holds(self):
        for m,project,put,stage,sign,L,P,rig,M,result in self.controls:
            d=M['solver'][GJP.RECEIPT];self.assertFalse(d['physical_force_approved']);self.assertFalse(d['visual_approval']);self.assertFalse(d['production_release'])
            self.assertEqual(d['source_authority']['id'],'auth');self.assertEqual(d['native_clock']['samples_n'],M['samples_n'])
            self.assertEqual(M['solver']['independent_native_checks']['failed'],0);self.assertEqual(result['bound'],'NEEDS REVIEW')
            v=m.verdict('motion','bound',PL.POLICY['gates']['motion']['bound']);rows={q['rule']:q for q in v['evidence'] if q['rule'] in ('ANM-01','GJP-01','GJP-02')}
            self.assertEqual(rows['ANM-01']['verdict'],'PASS');self.assertEqual(rows['GJP-01']['verdict'],'PASS')
            self.assertEqual(rows['GJP-02']['verdict'],'NEEDS REVIEW');self.assertTrue(rows['GJP-02']['missing_units']);self.assertFalse(MF.reviewable(rows['GJP-02']))
            self.assertFalse(m.d['artifacts']['motion']['draft']);self.assertTrue(any(q['gate']=='bound' for q in m.own('motion',PL.POLICY)))
            a=next(q for q in P['actions'] if q['verb']=='jump');q=d['jumps'][a['id']];self.assertEqual(q['landing_i'],P['timing']['actions'][a['id']]['effect']*10)
            self.assertTrue(q['support_samples']);self.assertTrue(d['missing_physical_units']);self.assertNotIn('camera',m.d['artifacts'])
            with patch.object(AAG.PC,'approved'),patch.object(AAG,'rig_guard'),patch.object(AAG,'layout',return_value=L):
                with self.assertRaisesRegex(Exception,'grounded jump actual numeric motion remains held'):stage(AN,AN.CAMERA,'camera',['plan','stage','motion','rig'],['art'])
    def test_foreign_lifecycle_and_generic_review_refused(self):
        m,project,put,stage,sign,L,P,rig,M,result=self.controls[0]
        v=m.verdict('motion','bound',PL.POLICY['gates']['motion']['bound']);row=next(q for q in v['evidence'] if q['rule']=='GJP-02')
        with self.assertRaises(ValueError):m.resolve('motion','bound',row['finding'],sign['fixture-reviewer'],'generic reviewer cannot invent material pressure','no actual physical measurements',PL.POLICY['gates']['motion']['bound'])
        bad=copy.deepcopy(M);bad['solver'][GJP.RECEIPT]['source_authority']['id']='foreign-source'
        ctx=put('forged','motion',bad,['plan','layout','stage','rig','sheet','art','segment-model'])
        from motion import grounded_jump_record as GJR
        self.assertIn('current independently remeasured native numeric receipt exists',GJR.production_hold(m,['motion'],['native-guides'])[0]['detail'])
        with patch.object(AAG.PC,'approved'),patch.object(AAG,'rig_guard'),patch.object(AAG,'layout',return_value=L):
            f=GJP.bound(ctx);self.assertEqual(f[0]['verdict'],'FAIL')
            # The actual finite ground/landing proof cannot be replaced by
            # a merely relabeled producer receipt.
            bad=copy.deepcopy(M);a=next(q for q in P['actions'] if q['verb']=='jump');landing=bad['solver'][GJP.RECEIPT]['jumps'][a['id']]['landing_i']
            bad['contacts']=[q for q in bad['contacts'] if not (q.get('a',{}).get('patch')=='Lsole' and q.get('mode')=='plant' and q['i']['hold'][0]==landing)]
            ctx=put('forged-landing','motion',bad,['plan','layout','stage','rig','sheet','art','segment-model'])
            self.assertEqual(GJP.bound(ctx)[0]['verdict'],'FAIL')
            bad=copy.deepcopy(M);bad['objects'][0]['transforms'][0]['p'][1]+=.02
            ctx=put('forged-ground','motion',bad,['plan','layout','stage','rig','sheet','art','segment-model'])
            self.assertEqual(GJP.bound(ctx)[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
