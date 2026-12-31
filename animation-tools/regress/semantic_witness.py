"""Pure metadata/array tests of production witness boundary; no media writes."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT/'observer'),str(ROOT)]
import semantic_witness as W
class Tests(unittest.TestCase):
    def setUp(s):
        s.p=b'data-only inert picture bytes';s.x=np.zeros((8,8,3),np.uint8)
        s.clock=dict(shot='one',frame=0,i=0,fps=[24,1])
        s.owed=[dict(id='actor.L.hand',question='finger-count',place={'box':[0,0,4,4]},state='visible')]
        s.sc=W.SEM.scope(s.p,s.x,'one',0,0,[24,1]);s.r={'source':'observer','receipt':{'observer':'test','picture':s.sc['picture_sha256'],'pixels':s.sc['pixels_sha256']}}
    def test_no_test_list_or_fabricated_boolean(s):
        with patch.object(W.TRUST,'trusted',return_value=(True,'TEST LIST')) as q:
            ok,why=W.current_trust(s.r,s.sc,s.clock,{},['actor.L.hand'])
            s.assertFalse(ok);q.assert_not_called()
            F=W.bind_current(s.r,Path('.'),s.owed,s.p,s.x,s.clock,{})
            s.assertFalse(any(x['verdict']=='PASS' for x in F))
    def test_exact_pixel_scope(s):
        with patch.object(W.TRUST,'ENROLLED',{'test':{}}),patch.object(W.TRUST,'_test',{}),patch.object(W.TRUST,'trusted',return_value=(True,'enrolled')) as q:
            s.assertTrue(W.current_trust(s.r,s.sc,s.clock,{},['actor.L.hand'])[0])
            s.r['receipt']['pixels']='x'*64
            s.assertFalse(W.current_trust(s.r,s.sc,s.clock,{},['actor.L.hand'])[0]);s.assertEqual(q.call_count,1)
    def test_test_override_same_name_never_counts(s):
        with patch.object(W.TRUST,'ENROLLED',{'test':{}}),patch.object(W.TRUST,'_test',{'test':{}}),patch.object(W.TRUST,'trusted',return_value=(True,'TEST LIST')) as q:
            s.assertFalse(W.current_trust(s.r,s.sc,s.clock,{},['actor.L.hand'])[0]);q.assert_not_called()
    def test_unwitnessed_scope_refuses_semantic_pass(s):
        with patch.object(W.TRUST,'ENROLLED',{'test':{}}),patch.object(W.TRUST,'_test',{}),patch.object(W.TRUST,'trusted',return_value=(False,'old run')):
            F=W.bind_current(s.r,Path('.'),s.owed,s.p,s.x,s.clock,{})
            s.assertFalse(any(f['verdict']=='PASS' for f in F))
            s.assertTrue(any(f['rule']=='SEM-01' and f['missing_units']==['actor.L.hand'] for f in F))
if __name__=='__main__':unittest.main(verbosity=2)
