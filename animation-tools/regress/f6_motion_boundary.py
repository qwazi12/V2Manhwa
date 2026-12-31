"""Independent adapter/camera/contact regression for actual solved numeric rigs."""
import copy,unittest
from pathlib import Path
from f6_motion import fixture,ST,S,C,numeric_skeleton,planner,MotionTests
# Import as module-qualified below; avoid rerunning imported class via unittest discovery.
import f6_motion as F
import tempfile
from unittest import TestCase
del MotionTests

class BoundaryTests(TestCase):
    def test_presence_and_digest(self):
        p,l,_=fixture(0);who=p['characters'][0]['id']
        for kind in ('absent','empty','gap','stale','overlap','end'):
            q=copy.deepcopy(p);rows=q['presence'][who]
            if kind=='absent':rows[0]['state']='absent'
            elif kind in ('empty','stale'):rows.clear()
            elif kind=='gap':rows[0]['f'][0]+=1
            elif kind=='overlap':rows.append(copy.deepcopy(rows[0]))
            else:rows[-1]['f'][1]-=1
            if kind!='stale':planner.X.seal(q)
            r=ST.from_plan(q,l);self.assertTrue(r['unresolved'],kind)
        self.assertFalse(ST.from_plan(p,l)['unresolved'])
    def test_coplanar_ambiguity_and_native_contacts(self):
        _,_,s=fixture(0)
        with tempfile.TemporaryDirectory() as d:
            paths={'tall':numeric_skeleton(Path(d),'tall')}
            bad=copy.deepcopy(s);dup=copy.deepcopy(s['surfaces'][0]);dup['id']='another-surface';bad['surfaces'].append(dup)
            m,r=S.solve(bad,paths);self.assertIsNone(m);self.assertIn('overlap',r[0]['why'])
            m,c,r=S.solve_bundle(s,paths);self.assertTrue(m,r)
            self.assertTrue(m['contacts'])
            for a in m['contacts']:
                if not a['a']['patch'].endswith('sole'):
                    self.assertIsNone(a['load']['claim'])
            self.assertTrue({'Lheel','Rheel','Lball','Rball'}<={a['a']['patch'] for a in m['contacts']})
            p=Path(d)/'m.json';p.write_text(S.text(m))
            self.assertFalse([x for x in F.support.check(p) if x['verdict']=='FAIL'])
            b=copy.deepcopy(s);sh=b['shots'][0];sh['i']=[0,360];second=copy.deepcopy(sh);second['i']=[360,720];b['shots']=[sh,second]
            m2=copy.deepcopy(m);m2['parents']['stage']=S.stage_sha(b)
            with self.assertRaisesRegex(ValueError,'duplicate'):C.solve_camera(b,m2)
            second['id']='different';m2['parents']['stage']=S.stage_sha(b)
            c=C.solve_camera(b,m2);self.assertEqual(sum(map(len,c['samples'].values())),720)

if __name__=='__main__':unittest.main(verbosity=2)
