"""Native swept proxy controls: no media, rendering or altered thresholds."""
import sys,unittest,tempfile,copy
from pathlib import Path
from types import SimpleNamespace
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'gates'),str(ROOT/'regress'),str(ROOT/'studio')]
from gates import swept_body as Q
from motion import worker as W
from f6_motion import fixture,numeric_skeleton,S
from character import skeleton as SK

class Tests(unittest.TestCase):
    def test_actual_two_native_controls(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();paths={k:numeric_skeleton(root,k) for k in ('small','tall')}
            for k in (0,1):
                p,l,s=fixture(k);m,c,why=S.solve_bundle(s,paths,width=160,height=120);self.assertIsNotNone(m,why)
                d=Q.derive(m,root);N=len(SK.Skeleton(W.exact_json(Path(paths['tall' if k==0 else 'small']).read_bytes(),'rig')).parts)
                self.assertEqual(len(d['pairs']),N*(N-1)//2);self.assertFalse(d['physical_continuous_motion_approved'])
                bad=[x for x in d['pairs'] if x['failed']];print('actual',k,len(d['pairs']),len(bad),[(x['parts'],x['axial_witness'][:1]) for x in bad[:4]],flush=True)
                self.assertTrue(any('CLEAR_DEFINED_INTERPOLANT' in x['intervals'] for x in d['pairs']))
                self.assertTrue(any(x['held'] for x in d['pairs']))
    def test_between_tick_model_crossing(self):
        # Exact rigid two-actor capsule translation: endpoints clear, halfway
        # axial intersection. Independent actual rig FK rather than linear
        # interpolation of world joint claims.
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();path=numeric_skeleton(root,'small');raw=Path(path).read_bytes();sk=SK.Skeleton(W.exact_json(raw,'rig'))
            def row(x):
                a=dict(root=dict(p=[x,1.,0.],q=[1.,0.,0.,0.]),local={j:[1.,0.,0.,0.] for j in Q.T.TURNING});a['joints']={j:p.tolist() for j,p in sk.fk_local(a['root'],a['local']).items()};return a
            def actor(w,xs):
                rows=[row(x) for x in xs];M=SimpleNamespace(need={w:np.ones(2,bool)},there={w:np.ones(2,bool)},samples=[dict(actors={w:r}) for r in rows],root={w:np.array([r['root']['p'] for r in rows])},turn={w:{j:np.repeat(np.eye(3)[None],2,axis=0) for j in ('pelvis',*Q.T.TURNING)}},joint=lambda w,j:np.asarray([r['joints'][j] for r in rows]))
                return Q.Actor(M,w,sk)
            a,b=actor('a',[-1.,1.]),actor('b',[1.,-1.]);M=SimpleNamespace(n=2,contacts=[])
            q=Q.check_pair(M,a,'head',b,'head');self.assertTrue(q['failed'],q);self.assertEqual(q['axial_witness'][0]['fraction'],.5)
            self.assertGreater(Q.segdist(*a.parts['head'][0][0],*b.parts['head'][0][0]),.5)
            self.assertGreater(Q.segdist(*a.parts['head'][0][1],*b.parts['head'][0][1]),.5)
            safe=actor('b',[3.,3.]);q=Q.check_pair(M,a,'head',safe,'head');self.assertFalse(q['failed']);self.assertEqual(q['intervals'],{'CLEAR_DEFINED_INTERPOLANT':[[0,0]]})
            # Opposing entry/exit at consecutive native samples must not
            # be reported as a clear or safely absent continuous interval.
            a.use=np.array([True,False]);b.use=np.array([False,True])
            q=Q.check_pair(M,a,'head',b,'head');self.assertTrue(q['held']);self.assertFalse(q['failed']);self.assertEqual(q['intervals'],{'LIFECYCLE_BOUNDARY_HOLD':[[0,0]]})
            b.use=np.array([False,False]);q=Q.check_pair(M,a,'head',b,'head');self.assertFalse(q['held']);self.assertEqual(q['intervals'],{'ABSENT_ENDPOINT_SCOPE':[[0,0]]})
    def test_exact_contact_does_not_hide_axial_crossing_and_self_attachment(self):
        from scipy.spatial.transform import Rotation
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();path=numeric_skeleton(root,'small');sk=SK.Skeleton(W.exact_json(Path(path).read_bytes(),'rig'))
            def row(p,elbow=None):
                r=dict(root=dict(p=list(p),q=[1.,0.,0.,0.]),local={j:[1.,0.,0.,0.] for j in Q.T.TURNING})
                if elbow is not None:r['local']['Lelbow']=SK.to_quaternion(elbow)
                J,F=sk.fk_local(r['root'],r['local'],frames=True);r['joints']={j:q.tolist() for j,q in J.items()};return r,F
            def actor(w,positions,rotations=None):
                rs=[row(p,None if rotations is None else rotations[i]) for i,p in enumerate(positions)];rows=[r[0] for r in rs]
                M=SimpleNamespace(need={w:np.ones(2,bool)},there={w:np.ones(2,bool)},samples=[dict(actors={w:r}) for r in rows],root={w:np.array([r['root']['p'] for r in rows])},turn={w:{j:np.array([v[1][j] for v in rs]) for j in ('pelvis',*Q.T.TURNING)}},joint=lambda w,j:np.asarray([r['joints'][j] for r in rows]))
                return Q.Actor(M,w,sk)
            a=actor('a',[[-1,1,0],[1,1,0]]);b=actor('b',[[1,1,0],[-1,1,0]])
            c=dict(id='exact-head-contact',a=dict(actor='a',part='head',patch='head_front'),b=dict(actor='b',part='head',patch='head_front'),i=dict(hold=[0,1]))
            M=SimpleNamespace(n=2,contacts=[c],patch=lambda actor,part:dict(part='head') if part=='head_front' else None)
            q=Q.check_pair(M,a,'head',b,'head');self.assertTrue(q['failed']);self.assertEqual(q['axial_witness'][0]['contact_ids'],['exact-head-contact'])
            a=actor('a',[[0,1,0],[0,1,0]]);distance=a.parts['head'][1]
            b=actor('b',[[distance,1,0],[distance,1,0]]);q=Q.check_pair(M,a,'head',b,'head');self.assertFalse(q['failed']);self.assertTrue(q['held']);self.assertEqual(q['intervals'],{'CONTACT_PROXY_HOLD':[[0,0]]})
            # Same actor elbow: common exact socket can explain only local
            # joint overlap; folded forearm crossing back along the humerus
            # at the interpolation midpoint remains a numeric failure.
            U=sk.offset['Lelbow'];V=sk.offset['Lwrist'];u=-U/np.linalg.norm(U);v=V/np.linalg.norm(V)
            mid=Rotation.align_vectors([u],[v])[0].as_matrix()
            z=np.cross(v,[1,0,0] if abs(v[0])<.8 else [0,1,0]);z/=np.linalg.norm(z)
            rotations=[mid@Rotation.from_rotvec(z*np.pi*k/4).as_matrix() for k in (-1,1)]
            a=actor('a',[[0,1,0],[0,1,0]],rotations);M.contacts=[]
            R=a.parts['Lupperarm'][1]+a.parts['Lforearm'][1]
            for j in (0,1):
                self.assertFalse(Q.core_outside_attachment(*a.parts['Lupperarm'][0][j],*a.parts['Lforearm'][0][j],[a.J['Lelbow'][j]],R))
            q=Q.check_pair(M,a,'Lupperarm',a,'Lforearm');self.assertTrue(q['failed'],q);self.assertEqual(q['axial_witness'][0]['fraction'],.5)
    def test_actual_two_actor_source_native(self):
        from regress.actor_perception import Tests as AP
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();p,r,s,m,rigs,c=AP().numeric(root,'In a station, a courier nods to a guard.','courier','guard',270)
            d=Q.derive(m,root);cross=[v for v in d['pairs'] if v['parts'][0].split('/')[0]!=v['parts'][1].split('/')[0]]
            self.assertEqual(len(cross),48*48);self.assertFalse(any(x['failed'] for x in cross));self.assertTrue(all(x['intervals']=={'CLEAR_DEFINED_INTERPOLANT':[[0,m['samples_n']-2]]} for x in cross))
            print('actual co-present independent actors',len(cross),m['samples_n'],flush=True)
    def test_registered_gate_exact_direct_rig_and_scope(self):
        from manifest import Manifest
        from gateset import Ctx
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();paths={k:numeric_skeleton(root,k) for k in ('small','tall')};p,l,s=fixture(0);m,c,why=S.solve_bundle(s,paths,width=160,height=120);self.assertIsNotNone(m,why)
            MF=Manifest(root/'manifest.json',project='swept-body-numeric')
            for i in ('small','tall'):MF.register(i,'skeleton',Path(paths[i]).name,draft=True)
            path=root/'motion.json';path.write_bytes(W.canon(m));MF.register('movement','motion',path.name,parents=['tall'],draft=True)
            z=Q.gate(Ctx(ROOT,{},path,m=MF,id='movement'));self.assertEqual([x['verdict'] for x in z],['PASS','NEEDS REVIEW'],z)
            self.assertEqual(z[0]['pair_count'],1128);self.assertEqual(sum(z[0]['interval_categories'].values()),1128*(m['samples_n']-1));self.assertEqual(len(z[0]['swept_scope_sha256']),64)
            for i,pa,g in [('guard-only',[],['tall']),('foreign',['tall','small'],[]),('wrong',['small'],[])]:
                h=root/(i+'.json');h.write_bytes(path.read_bytes());MF.register(i,'motion',h.name,parents=pa,guard_parents=g,draft=True)
                self.assertEqual(Q.gate(Ctx(ROOT,{},h,m=MF,id=i))[0]['verdict'],'FAIL')
    def test_unknown_presence_or_bad_rig(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();paths={k:numeric_skeleton(root,k) for k in ('small','tall')};p,l,s=fixture(0);m,c,why=S.solve_bundle(s,paths,width=160,height=120);self.assertIsNotNone(m,why)
            q=copy.deepcopy(m);w=next(iter(q['skeletons']));q['skeletons'][w]['sha256']='0'*64
            with self.assertRaises(Exception):Q.derive(q,root)
            q=copy.deepcopy(m);q['samples'][10]['actors'].pop(w)
            self.assertEqual(Q.check(q,root)[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
