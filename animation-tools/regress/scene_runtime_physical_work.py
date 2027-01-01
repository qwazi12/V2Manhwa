"""Actual local native source work order; disposable diagnostics, no private approval."""
import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from regress.scene_runtime_motion import source_case,A,B,pin
from motion import scene_runtime_motion as N,scene_runtime_physical_work as Q,worker as W

class Tests(unittest.TestCase):
    def test_two_native_source_work_orders(self):
        with tempfile.TemporaryDirectory() as td:
            for k,text in enumerate((A,B)):
                h=Path(td)/str(k);h.mkdir();args=source_case(text,h);c=N.scope(*args);self.assertEqual(c['status'],'NUMERIC_CANDIDATE',c['refusals']);p,pp,s,sp,metric,mp,rigs,model=args;cp=dict(pin('candidate',N.KIND),sha256=W.sha(W.canon(c)+b'\n'));a=[p,pp,s,sp,c,cp,metric,mp,rigs,model];w=Q.scope(*a)
                self.assertEqual(w['status'],'HOLD_INDEPENDENT_LOCAL_PHYSICAL_CALIBRATION');self.assertFalse(w['production_ready']);self.assertFalse(w['physical_support_verified']);self.assertFalse(w['production_release']);self.assertEqual(w['actual_numeric_evidence']['original_F3_failures'],0)
                self.assertEqual(set(w['actor_scope']),{r['id'] for r in s['stage']['people']});self.assertEqual(set(w['source_actions']),{r['id'] for r in s['stage']['requests']});self.assertEqual(set(w['contact_scope']),{r['id'] for r in c['motion']['contacts']});self.assertTrue(w['contact_scope']);self.assertEqual(w['native_i'],[0,c['motion']['samples_n']-1]);self.assertEqual(w,Q.scope(*a))
                for i,r in w['source_actions'].items():
                    self.assertTrue(r['required']);self.assertTrue(r['contact_ids']);self.assertEqual(set(r['contact_ids']),{j for j,q in w['contact_scope'].items() if r['source_actor'] in q['actors'] and Q.overlap(r['native_i'],q['native_i'])});self.assertEqual(r['physical_status'],'SOURCE_CALIBRATION_AND_CONTINUOUS_EVIDENCE_OWED')
                for what in ('rig','scene','approval','candidate_check','native_request','contact','clock','missing_model'):
                    b=copy.deepcopy(a)
                    if what=='rig':n=next(iter(b[8]));b[8][n]+=b' '
                    elif what=='scene':b[4]['scene']='foreign'
                    elif what=='approval':b[4]['physical_support_verified']=True
                    elif what=='candidate_check':b[4]['checks'][0]['verdict']='NEEDS REVIEW' if b[4]['checks'][0]['verdict']=='PASS' else 'PASS'
                    elif what=='native_request':w0=next(iter(b[4]['motion']['state']));b[4]['motion']['state'][w0][0]['request']='foreign'
                    elif what=='contact':b[4]['motion']['contacts'].pop()
                    elif what=='clock':b[4]['motion']['samples_n']+=1
                    else:b[9]=b'foreign model'
                    # Reseal disposable candidate metadata to exercise actual
                    # independent F3/replay, not only the stale digest guard.
                    b[5]['sha256']=W.sha(W.canon(b[4])+b'\n')
                    with self.subTest(what=what):self.assertRaises(ValueError,Q.scope,*b)
                b=copy.deepcopy(a);b[5]['sha256']='0'*64;self.assertRaises(ValueError,Q.scope,*b)
                print('local exact source work',w['scene'],'actions',len(w['source_actions']),'actual contacts',len(w['contact_scope']),flush=True)
    def test_private_read_refused(self):
        with patch.object(Q.MA,'active',side_effect=Q.MA.Refused('no owner scope')),patch.object(Q.PC,'exact') as read,patch.object(Q.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=Q.KIND,draft=True,version=1,sha256='a'*64,fp='b'*64)}}),id='x');self.assertEqual(Q.gate(c)[0]['verdict'],'NEEDS REVIEW')
            with self.assertRaises(ValueError):Q.stage_metadata(None,None,None,[],[],None,{},approved_media=True)
            read.assert_not_called();tree.assert_not_called()
        self.assertTrue(Q.roles([N.KIND]));self.assertFalse(Q.roles([N.KIND,N.KIND]));self.assertFalse(Q.roles(['motion']))
if __name__=='__main__':unittest.main(verbosity=2)
