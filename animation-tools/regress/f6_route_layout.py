"""Candidate layout proposals preserve source/geometry and verify native motion."""
import sys,tempfile,copy,unittest,hashlib
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R)]
from f6_prop_carry import source,F
from motion import route_layout as Q

def constraints(p,l,w,rig,points,budget=1):
    k=l['people'][w['actor']]['skeleton'];d=np.array(l['requests'][w['carry']]['params']['carry_route']['goal_xz'])-np.array(l['people'][w['actor']]['at'])
    pts=np.asarray(points);lo=pts.min(0)-.01;hi=pts.max(0)+.01
    box=lambda a,b:[[float(x),float(y)] for x,y in ((a[0],a[1]),(b[0],a[1]),(b[0],b[1]),(a[0],b[1]))]
    return dict(format=Q.FORMAT,source='independently authored synthetic position alternatives',plan_sha256=Q.digest(p),layout_sha256=Q.digest(l),skeleton_sha256={k:hashlib.sha256(Path(rig).read_bytes()).hexdigest()},actor=w['actor'],carry=w['carry'],origin_region_xz=box(lo,hi),destination_region_xz=box(lo+d,hi+d),origin_points_xz=points,max_trials=budget)

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.tmp=tempfile.TemporaryDirectory();c.root=Path(c.tmp.name);c.controls=[source(k,c.root) for k in (0,1)]
    @classmethod
    def tearDownClass(c):c.tmp.cleanup()
    def test_exact_geometry_source_unchanged_on_both_morphologies(self):
        for s,rig,p,l,w in self.controls:
            k=l['people'][w['actor']]['skeleton'];a=l['people'][w['actor']]['at'];points=[a,[a[0]+.01,a[1]]];c=constraints(p,l,w,rig,points,2);before=copy.deepcopy(l)
            wit,ls=Q.candidates(p,l,c,{k:rig});self.assertEqual(w,wit);self.assertEqual(ls[0],before)
            for proposal in ls:
                changed=copy.deepcopy(proposal);changed['people'][w['actor']]['at']=a
                changed['requests'][w['carry']]=l['requests'][w['carry']]
                self.assertEqual(changed,before)
            self.assertEqual(l,before)
    def test_forgery_or_bad_region_never_solve(self):
        s,rig,p,l,w=self.controls[0];k=l['people'][w['actor']]['skeleton'];a=l['people'][w['actor']]['at'];c=constraints(p,l,w,rig,[a])
        for field,value in [('actor','wrong'),('carry','other'),('layout_sha256','0'*64),('plan_sha256','0'*64),('max_trials',True),('max_trials',9),('origin_points_xz',[[5.,5.]]),('origin_region_xz',[[0,0],[1,1],[0,1],[1,0]]),('skeleton_sha256',{k:'0'*64})]:
            bad=dict(c);bad[field]=value;out,m,r=Q.propose(p,l,bad,{k:rig});self.assertIsNone(out);self.assertIsNone(m);self.assertEqual(r['status'],'HOLD');self.assertEqual(r['attempts'],[])
    def test_native_tall_unchanged_and_small_original_red(self):
        for n,(s,rig,p,l,w) in enumerate(self.controls):
            k=l['people'][w['actor']]['skeleton'];a=l['people'][w['actor']]['at'];c=constraints(p,l,w,rig,[a] if n==0 else [a,[0.,0.]],1 if n==0 else 2)
            out,m,r=Q.propose(p,l,c,{k:rig});self.assertEqual(len(r['attempts']),1 if n==0 else 2);self.assertFalse(r['production_eligible'])
            if n==0:
                self.assertIsNotNone(m,r);self.assertEqual(out,l);self.assertEqual(r['status'],'NATIVE_DRAFT');self.assertEqual(r['attempts'][0]['native_checks']['failed'],0)
                self.assertTrue(r['attempts'][0]['unresolved_reviews'])
            else:
                self.assertIsNone(m);self.assertIsNone(out);self.assertEqual(r['status'],'HOLD');self.assertTrue(all(v['why'] for v in r['attempts']));self.assertTrue(any('table_top' in str(v['why']) for v in r['attempts']))
if __name__=='__main__':unittest.main(verbosity=2)
