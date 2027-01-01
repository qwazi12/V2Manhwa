"""Pure numerical/metadata controls, no bitmap or calibrated device access."""
import sys,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'gates')]
from render import source_shadow_proof as S

def tetra(dx=0.,z=3.):
    v=np.array([[-.6,-.5,z],[.8,-.1,z],[.05,.9,z],[.16,.14,z+1.]])
    v[:,0]+=dx
    return dict(vertices=v.tolist(),triangles=[[0,2,1],[0,1,3],[1,2,3],[2,0,3]])
def box(dx=0.,z=3.):
    v=np.array([[-.4,-.6,z],[.9,-.6,z],[.9,.8,z],[-.4,.8,z],[-.4,-.6,z+1],[.9,-.6,z+1],[.9,.8,z+1],[-.4,.8,z+1]])
    v[:,0]+=dx
    return dict(vertices=v.tolist(),triangles=[[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]])
def fixture(ref,hidden=False):
    p=np.array([[-2,-2,5],[-2,2,5],[2,2,5],[2,-2,5.]])
    g=dict(floor=dict(world=p,normal=[0,0,-1]));cam=[[5,0,.5,0],[0,5,.5,0],[0,0,1,0]]
    return [g,{'person':[ref]},['floor'],['floor'],[5.],cam,[1,1],[0,0,-1],.0001,[(np.array([hidden]),np.array([3. if hidden else np.nan]),np.array([4. if hidden else np.nan]))]]

class T(unittest.TestCase):
    def test_two_unrelated_finite_shapes(self):
        for ref in (tetra(),box()):
            for hidden in (False,True):
                x=S.geometry(*fixture(ref,hidden));self.assertFalse(x['unknown'].any());self.assertTrue(x['cast']['person'][0]);self.assertEqual(bool(x['visible']['person'][0]),not hidden);self.assertEqual(bool(x['hidden']['person'][0]),hidden)
                obs=dict(receiver_runs=[[1,True]],visible={'person':[[1,not hidden]]},unknown_runs=[[1,False]])
                r=S.compare(x,obs);self.assertEqual(r['hidden']['person'],[[1,hidden]])
    def test_cone_matches_scalar_and_uncertainty(self):
        pts=np.array([[0.,0.,0.],[0.,0.,1.],[4.,0.,0.]])
        p=np.array([[-1,1,-1],[0,1,1],[1,1,-1]],float);u=[0,1,0]
        x=S.face_hits(pts,u,.001,p)
        want=[dict(CLEAR=S.CLEAR,BLOCKED=S.BLOCKED,UNKNOWN=S.UNKNOWN)[S.L.ray_face(v,np.array(u),.001,p)] for v in pts]
        self.assertEqual(x.tolist(),want)
        a=fixture(tetra());a[-1]=[(np.array([True]),np.array([4.]),np.array([6.]))]
        x=S.geometry(*a);self.assertTrue(x['visibility_unknown'][0]);self.assertTrue(x['cast']['person'][0])
        with self.assertRaises(S.PC.Hold):S.compare(x,dict(receiver_runs=[[1,True]],visible={'person':[[1,False]]},unknown_runs=[[1,False]]))
    def test_overlap_static_and_foreign(self):
        a=fixture(tetra());a[1]['another']=[box(z=2.)]
        x=S.geometry(*a);self.assertTrue(x['overlap'][0]);self.assertTrue(x['unknown'][0]);self.assertFalse(any(v.any() for v in x['cast'].values()))
        a=fixture(tetra());a[0]['roof']=dict(world=np.array([[-1,-1,2],[-1,1,2],[1,1,2],[1,-1,2]]),normal=[0,0,-1])
        x=S.geometry(*a);self.assertTrue(x['static_blocked'][0]);self.assertFalse(x['cast']['person'][0])
        a=fixture(box());a[3]=['unregistered']
        with self.assertRaises(ValueError):S.geometry(*a)
        a=fixture(box());a[4]=[4.5]
        with self.assertRaises(ValueError):S.geometry(*a)
    def test_wrong_visibility(self):
        x=S.geometry(*fixture(box()))
        for v in ({'wrong':[[1,True]]},{'person':[[1,False]]}):
            with self.assertRaises(ValueError):S.compare(x,dict(receiver_runs=[[1,True]],visible=v,unknown_runs=[[1,False]]))
        with self.assertRaises(ValueError):S.compare(x,dict(receiver_runs=[[1,False]],visible={'person':[[1,True]]},unknown_runs=[[1,False]]))
    def test_missing_scope(self):
        c=SimpleNamespace(id='proof',m=SimpleNamespace(d={'artifacts':{'proof':dict(version=1,fp='a'*64,sha256='b'*64)}}))
        with patch.object(S.CW,'selected_tree',side_effect=AssertionError('no source access')),patch.object(S,'registered_geometry',side_effect=AssertionError('no actual source media')):
            self.assertEqual(S.gate(c)[0]['verdict'],'NEEDS REVIEW')
            with self.assertRaises(ValueError):S.stage(None,None,None,[],[],None,{},mode=S.KIND)
        self.assertFalse(S.CAPABILITIES);S.roles(S.ROLES)
        with self.assertRaises(ValueError):S.roles(['renderrequest',S.N.KIND,'actor-shadow-geometry',S.INTENT])
    def test_shared_route_and_legacy_hold(self):
        from studio import run as RUN,department_graph as DG,policy as P,gateset as GS,registry as R,lineage as LIN,optical_profile as OPT
        from render import ordinary_auxiliary as OA
        _,_,outs=DG.declaration(S.KIND,'shadow',dict(output_id='shadow-proof',fps=24,shot='s',i=0))
        st=dict(id='shadow',run=['{py}',S.WORKER,S.KIND],inputs=['request','noc','light','intent'],makes=outs)
        self.assertEqual(RUN.coordinator_mode(st),S.KIND);self.assertTrue(RUN.media_stage(st));self.assertIn(S.KIND,RUN.PRIVATE_GATE_READ_MODES)
        self.assertEqual(P.POLICY['gates'][S.KIND]['independent-shadow-visibility'],S.RULES)
        self.assertEqual(GS.ROUTES[S.KIND]['independent-shadow-visibility'][0],S.gate)
        self.assertFalse(LIN.environment_matches(st,{}, {outs[0]['path']:{'sha256':'a'*64}}))
        with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,diagnostic=True))
        for row in S.REGISTRY:self.assertFalse(R.checker_problem(row))
        self.assertFalse(OPT.profile_issues(dict(render_mode='bloodshot',stages=[dict(id='shadow',makes=[dict(kind=S.KIND)])])))
        self.assertFalse(OPT.profile_issues(dict(render_mode='bloodshot',stages=[dict(id='light',makes=[dict(kind=S.L.KIND)])])))
        OA.role_set(list(OA.COMMON)+['plate','background-plate-catalog']+[S.N.KIND]*3+[S.KIND]*3,OA.RECIPE)
        with self.assertRaises(OA.Hold):OA.require_shadow_sources(None,None,{}, {},[dict(rate='24',shot='s',i=0)])
if __name__=='__main__':unittest.main()
