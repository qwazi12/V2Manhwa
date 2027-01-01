"""Original numerical metadata controls; no images, devices or subprocess."""
import unittest,sys,copy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'gates')]
from render import optical_physical_light as L

def fixture(blocked=False):
    u=np.array([0.,1.,0.]); floor=np.array([[-2,0,-2],[-2,0,2],[2,0,2],[2,0,-2]],float)
    g={'floor':dict(world=floor,normal=u)}
    if blocked:g['roof']=dict(world=floor*.5+u,normal=u)
    src={k:dict(material='stone-'+k,source='exact-'+k) for k in g}
    mats={k:dict(material=x['material'],source=x,model='opaque-lambertian',reflectance=.5,reflectance_error=.001,transmission=.0004,transmission_error=.0001) for k,x in src.items()}
    a,d=10.,100.
    probes=[dict(normal=(np.eye(3)[i]*s).tolist(),irradiance=a+d*max(0.,float((np.eye(3)[i]*s)@u)),error=.1) for i in range(3) for s in (-1,1)]
    light=dict(basis='rh-yup-m',model='uniform-single-directional-hard-lambertian',irradiance_unit='W/m2',direction=u.tolist(),direction_error=.001,ambient=a,ambient_error=.1,direct=d,direct_error=.1,probes=probes)
    ir=a if blocked else a+d
    rows={'floor':dict(world_m=[0,0,0],irradiance=ir,irradiance_error=.1,radiance=ir*.5/np.pi,radiance_error=.05,shadow='BLOCKED' if blocked else 'CLEAR')}
    return [light,mats,rows,g,{},['floor'],src,u.tolist()]

class T(unittest.TestCase):
    def test_two_layouts(self):
        for block in (False,True):
            args=fixture(block);r=L.assess(*args);self.assertEqual(r['floor']['shadow'],'BLOCKED' if block else 'CLEAR')
    def test_actor_triangle_and_uncertainty(self):
        # Non-capsule finite measured caster geometry; one interior hit and
        # one near-edge uncertain cone. No renderer pixels.
        p=np.array([[-1,1,-1],[0,1,1],[1,1,-1]],float)
        self.assertEqual(L.ray_face(np.array([0.,0.,0.]),np.array([0.,1.,0.]),.001,p),'BLOCKED')
        self.assertEqual(L.ray_face(np.array([0.,0.,1.]),np.array([0.,1.,0.]),.001,p),'UNKNOWN')
        self.assertEqual(L.ray_face(np.array([4.,0.,0.]),np.array([0.,1.,0.]),.001,p),'CLEAR')
    def test_wrong_measurements(self):
        for which in ('direction','probe','duplicate','material','radiance','shadow','position','missing'):
            x=fixture(True)
            if which=='direction':x[0]['direction']=[1,0,0]
            elif which=='probe':x[0]['probes'][0]['irradiance']=50
            elif which=='duplicate':x[0]['probes'][1]=x[0]['probes'][0]
            elif which=='material':x[1]['floor']['material']='unapproved'
            elif which=='radiance':x[2]['floor']['radiance']=15
            elif which=='shadow':x[2]['floor']['shadow']='CLEAR'
            elif which=='position':x[2]['floor']['world_m']=[1,0,0]
            else:x[1].pop('roof')
            with self.assertRaises(ValueError,msg=which):L.assess(*x)
    def test_unknown_material(self):
        x=fixture(True);x[1]['roof']['transmission']=.4
        with self.assertRaises(L.PC.Hold):L.assess(*x)
    def test_missing_scope(self):
        c=SimpleNamespace(id='proof',m=SimpleNamespace(d={'artifacts':{'proof':dict(version=1,fp='a'*64,sha256='b'*64)}}))
        with patch.object(L.CW,'selected_tree',side_effect=AssertionError('no source closure before scope')),patch.object(L.ER,'load',side_effect=AssertionError('no media')):
            self.assertEqual(L.gate(c)[0]['verdict'],'NEEDS REVIEW')
            with self.assertRaises(ValueError):L.stage(None,None,None,[],[],None,{},mode=L.KIND)
    def test_roles_and_instrument_hold(self):
        L.roles(L.BASE+[L.CA.REF,L.INTENT])
        with self.assertRaises(ValueError):L.roles(L.BASE+['actor-shadow-geometry',L.INTENT])
        self.assertFalse(L.CAPABILITIES)
        o=dict(id='test',kind=L.KIND,path='optical-light/test.json',fps=24,shot='s',frames=[0,0],logical='all')
        L.declaration(o)
        with self.assertRaises(ValueError):L.declaration(dict(o,frames=[0,1]))
        ids=['r','p','e','n','c','l','i'];rec={i:(None,dict(id=i,kind=k,version=1,fp='a'*64,sha256='b'*64)) for i,k in zip(ids,L.BASE+[L.INTENT])}
        d=dict(format=L.INTENT+'-1',output=o,inputs=[L.PC.pin(rec[i][1]) for i in ids[:-1]],capability='invented',measurement={},owner={},reviewer={})
        with patch.object(L.RPV,'jd',return_value=d),patch.object(L.OP,'signatures'),patch.object(L,'exact_frame_sources',side_effect=AssertionError('no source access before independent enrollment')):
            with self.assertRaises(L.PC.Hold):L.qualify(None,None,rec,ids,o)
        with self.assertRaises(ValueError):L.intent_shape(dict(d,inputs=d['inputs'][::-1]),o,d['inputs'])
    def test_exact_route_and_legacy_refusal(self):
        from studio import run as RUN,department_graph as DG,policy as PL,gateset as GS,registry as REG,lineage as LIN
        _,_,oo=DG.declaration(L.KIND,'light',dict(output_id='proof',fps=24,shot='s',i=0))
        st=dict(id='light',run=['{py}',L.WORKER,L.KIND],inputs=[str(i) for i in range(7)],makes=oo)
        self.assertEqual(RUN.coordinator_mode(st),L.KIND);self.assertTrue(RUN.media_stage(st))
        self.assertIn(L.KIND,RUN.PRIVATE_GATE_READ_MODES)
        self.assertEqual(PL.POLICY['gates'][L.KIND]['independent-physical-light'],L.RULES)
        self.assertEqual(GS.ROUTES[L.KIND]['independent-physical-light'][0],L.gate)
        self.assertFalse(LIN.environment_matches(st,{}, {oo[0]['path']:{'sha256':'a'*64}}))
        with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,diagnostic=True))
        for row in L.REGISTRY:self.assertFalse(REG.checker_problem(row))
        pre=['renderrequest','bloodshotlayers','plan-2','shot-plan','world-source-evidence']
        self.assertEqual(L.OP.source_roles(pre+[L.N.KIND,L.KIND,L.OP.RAW,L.OP.INTENT]),1)
        with self.assertRaises(ValueError):L.OP.source_roles(pre+[L.N.KIND,L.OP.RAW,L.OP.INTENT])
        with self.assertRaises(ValueError):L.OP.source_roles(pre+[L.N.KIND,'actor-shadow-geometry',L.OP.RAW,L.OP.INTENT])
        # Old proxy and illustrative shadow/receiver holds are preserved.
        from render import actor_shadow as A,environment_rank_layers as ERL
        from render import environment_light_calibration as LC
        self.assertEqual(PL.POLICY['gates'][L.E.LIGHT]['physical-light'],LC.RULES)
        self.assertFalse(LC.ENROLLED)
        for k in (A.KIND,ERL.RECEIVER):self.assertEqual(PL.POLICY['gates'][k]['physical-light'],'not-built')
if __name__=='__main__':unittest.main()
