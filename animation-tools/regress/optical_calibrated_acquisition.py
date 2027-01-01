"""Pure metric metadata/numeric geometry controls; no actual image or process."""
import sys,unittest,copy
from pathlib import Path
from unittest.mock import patch
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'gates')]
from studio import run as RUN,department_graph as DG,policy as PL,gateset as GS,registry as REG
from render import optical_calibrated_acquisition as C
def pin(i,kind):return dict(id=i,kind=kind,version=1,fp='a'*64,sha256='b'*64)
def camera(eye,target):
    z=np.array(target)-np.array(eye);z/=np.linalg.norm(z);up=np.array([0.,1.,0.])
    if abs(up@z)>.9:up=np.array([1.,0.,0.])
    x=np.cross(up,z);x/=np.linalg.norm(x);y=np.cross(z,x);R=np.stack([x,y,z])
    K=np.array([[90.,0,80.],[0,90.,80.],[0,0,1.]])
    return K@np.c_[R,-R@eye]
def xy(p,M):
    v=M@np.r_[p,1.];return (v[:2]/v[2]).tolist()
def calibration_case():
    # Noncoplanar source world controls in current scene units.
    world={str(i):v for i,v in enumerate([[-.8,-.7,4.],[.9,-.7,4.],[-.8,.7,4.],[.9,.7,4.],[.2,.3,5.],[-.2,-.1,5.],[-.4,.4,6.],[.5,-.2,6.]])}
    M=camera(np.array([0.,0.,0.]),[0,0,4])
    proposed=C.propose_camera(dict(camera=M.tolist(),size=[160,160],controls=sorted(world)),world)
    p=dict(proposed=proposed)
    physical={'a':[-.2,0,4.2],'b':[.2,0,4.2],'c':[0,.3,4.2],'m':[0,.1,4.2]}
    parts=[dict(id='w'+i,kind='point',xy=xy(v,M)) for i,v in world.items()]+[dict(id='p'+i,kind='point',xy=xy(v,M)) for i,v in physical.items()]+[dict(id='face',kind='planar-facet',corners=['pa','pb','pc'],interior='pm',visibility='fully-visible')]
    obs=dict(raw_observation=dict(source='observer',parts=parts),capability='unavailable',control_map={k:'w'+k for k in world},physical_map={k:'p'+k for k in physical},facet_map={'f':'face'},other_facets={},visual_review={k:'OBSERVED_MATCH' for k in ('same_held_pose','exact_actor_part_identity','same_design_material','actual_calibrated_view','distinct_independent_source')},source_origin='INDEPENDENT_OBSERVED_POSED_REFERENCE_NOT_RENDERER_OR_PROXY')
    return world,p,obs
def surface(box=False):
    if box:
        v=np.array([[-.6,-.4,3.],[.8,-.4,3.],[.8,.65,3.],[-.6,.65,3.],[-.6,-.4,4.],[.8,-.4,4.],[.8,.65,4.],[-.6,.65,4.]])
        t=[[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]]
    else:
        v=np.array([[-.4,-.45,3.],[.65,-.25,3.],[-.05,.65,3.],[.15,.05,4.]])
        t=[[0,2,1],[0,1,3],[1,2,3],[2,0,3]]
    views={};reports={};faces=[]
    names=[f'v{j:03}' for j in range(len(v))]
    groups={}
    for j,tri in enumerate(t):
        a,b,c=v[tri];normal=np.cross(b-a,c-a);normal/=np.linalg.norm(normal);key=tuple(np.round(normal,8));groups.setdefault(key,[]).append(j)
    fs={}
    for pidx,(normal,group) in enumerate(groups.items()):
        n=np.asarray(normal,float);vi=sorted({k for j in group for k in t[j]});centre=v[vi].mean(axis=0)
        a,b,c=v[t[group[0]]];offset=(b-a)/np.linalg.norm(b-a);vs=[]
        for r,delta in enumerate((-.5,.5)):
            eye=centre+3*n+delta*offset;M=camera(eye,centre);vid=f'p{pidx:02}{r}';vs.append(vid)
            views[vid]=dict(source=pin(vid,C.VIEW),matrix=M.tolist(),size=[160,160])
            physical={names[i]:xy(v[i],M) for i in vi};facets={}
            for j in group:
                k=f'f{j:02}';p='m'+k;corners=[names[i] for i in t[j]]
                physical[p]=xy(v[t[j]].mean(axis=0),M);facets[k]=dict(corners=corners,interior=p)
            reports[vid]=dict(physical=physical,facets=facets)
        for j in group:fs[j]=dict(id=f'f{j:02}',corners=[names[i] for i in t[j]],interior='m'+f'f{j:02}',views=vs)
    faces=[fs[j] for j in range(len(t))]
    return views,reports,dict(vertices=names,faces=faces),v
class T(unittest.TestCase):
    def test_independent_camera(self):
        world,j,p=calibration_case();self.assertEqual(set(C.view_report(j,p)['control_pixels']),set(world))
    def test_wrong_calibration(self):
        world,j,p=calibration_case()
        q=copy.deepcopy(p);q['raw_observation']['parts'][0]['xy'][0]+=4
        with self.assertRaises(ValueError):C.view_report(j,q)
        q=copy.deepcopy(p);q['raw_observation']['parts'][-1]['visibility']='occluded'
        with self.assertRaises(C.PC.Hold):C.view_report(j,q)
        with self.assertRaises(ValueError):C.propose_camera(dict(camera=j['proposed']['matrix'],size=[160,160],controls=['x']*6),world)
        w={k:[*v[:2],4.] for k,v in world.items()}
        with self.assertRaises(C.PC.Hold):C.propose_camera(dict(camera=j['proposed']['matrix'],size=[160,160],controls=sorted(w)),w)
    def test_two_measured_surfaces(self):
        for box in (False,True):
            views,reports,top,v=surface(box);g=C.assemble_surface(views,reports,top)
            self.assertTrue(np.allclose(g['vertices'],v,atol=1e-7))
            hidden=copy.deepcopy(reports);f=top['faces'][0];hidden[f['views'][0]]['facets'].pop(f['id'])
            with self.assertRaises(C.PC.Hold):C.assemble_surface(views,hidden,top)
            bad=copy.deepcopy(top);bad['faces'].pop()
            with self.assertRaises(ValueError):C.assemble_surface(views,reports,bad)
    def test_nonseam_intersection(self):
        # Two nonadjacent triangles cross a measured physical interior.
        v=np.array([[-1.,-1.,0.],[1.,-1.,0.],[0.,1.,0.],[0.,-.5,-1.],[0.,.5,1.],[0.,.8,-1.]])
        with self.assertRaises(C.PC.Hold):C.verify_no_crossing(v,np.array([[0,1,2],[3,4,5]]))
    def test_no_scope(self):
        for mode in C.MODES:
            p=dict(output_id='a',fps=24,shot='s',i=2,logical='head')
            if mode!=C.REF:p['view']='front'
            worker,dept,rows=DG.declaration(mode,'s',p);o=rows[0]
            st=dict(id='s',run=['{py}',worker,mode],makes=[o],inputs=[str(i) for i in range(3 if mode==C.VIEW else 9)])
            self.assertEqual(RUN.coordinator_mode(st),mode);self.assertIn(mode,RUN.PRIVATE_GATE_READ_MODES)
            with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,inputs=['foreign']))
            with patch.object(C.CW,'selected_tree',side_effect=AssertionError('must not read media')),patch.object(C.W,'atomic_stage',side_effect=AssertionError('must not stage')):
                with self.assertRaises(ValueError):C.stage(None,None,None,[],[],None,o,mode=mode,approved_media=True)
        _,j,p=calibration_case()
        with patch.object(C.MA,'active'),patch.object(C.OR,'observer_process',side_effect=AssertionError('must not invoke')):
            with self.assertRaises(C.PC.Hold):C.observe_view(None,j,p,{},b'',None)
        self.assertFalse(C.CAPABILITIES)
        for r in C.REGISTRY:self.assertFalse(REG.checker_problem(r))
    def test_native_package_exact_producer(self):
        from types import SimpleNamespace
        from render import native_environment_package as N,environment_recipe as E,optical_metric_worker as W,optical_metric_proof as MP
        o=N.declaration('pkg');a=dict(kind=E.KIND,version=1,fp='a'*64,sha256='b'*64,draft=False)
        stage=dict(id='s',run=['{py}',N.WORKER,N.MODE],makes=[o])
        c=SimpleNamespace(id='pkg',project={'stages':[stage]},m=SimpleNamespace(d={'artifacts':{'pkg':a}}))
        with patch.object(W.MA,'active') as auth,patch.object(N,'source_scope',return_value=True),patch.object(E,'load') as replay:
            self.assertEqual(W.gate(c)[0]['verdict'],'PASS');auth.assert_called_once_with(N.MODE);replay.assert_called_once_with(c)
        with patch.object(W.MA,'active'),patch.object(N,'source_scope',return_value=False),patch.object(E,'load',side_effect=AssertionError('foreign native source replay')):
            self.assertEqual(W.gate(c)[0]['verdict'],'FAIL')
            self.assertEqual(MP.source_visual(c)[0]['verdict'],'FAIL')
        stage['run']=['{py}','foreign.py',N.MODE]
        with patch.object(W.MA,'active',side_effect=W.MA.Refused('not approved')) as auth,patch.object(E,'load',side_effect=AssertionError('foreign producer')):
            self.assertEqual(W.gate(c)[0]['verdict'],'NEEDS REVIEW');auth.assert_called_once_with(E.KIND)
    def test_actual_routes(self):
        self.assertEqual(PL.POLICY['gates'][C.VIEW]['calibrated-source-acquisition'],C.RULES)
        self.assertEqual(PL.POLICY['gates'][C.REF]['calibrated-surface-proof'],C.RULES)
        self.assertEqual(GS.ROUTES[C.VIEW]['calibrated-source-acquisition'][0],C.gate)
        self.assertEqual(GS.ROUTES[C.REF]['calibrated-surface-proof'][0],C.gate)
if __name__=='__main__':unittest.main()
