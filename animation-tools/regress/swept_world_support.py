"""Independent native finite geometry controls, no media or approvals."""
import copy,sys,tempfile,unittest
from types import SimpleNamespace
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'regress'),str(ROOT/'gates'),str(ROOT/'studio')]
from gates import swept_world_support as Q
from motion import worker as W
from character import skeleton as SK
from f6_motion import numeric_skeleton,fixture,S

def rect(oid='plane',h=.06,y=0.,sid='floor'):
    return dict(id=sid,object=oid,local=[[-h,y,-h],[-h,y,h],[h,y,h],[h,y,-h]],friction=dict(value=.8,source='synthetic numerical fixture'))
def box(oid='cube',h=.06):
    a=h
    faces=[[[a,-a,-a],[a,a,-a],[a,a,a],[a,-a,a]], [[-a,-a,a],[-a,a,a],[-a,a,-a],[-a,-a,-a]],
           [[-a,a,-a],[-a,a,a],[a,a,a],[a,a,-a]],[[-a,-a,a],[-a,-a,-a],[a,-a,-a],[a,-a,a]],
           [[-a,-a,a],[a,-a,a],[a,a,a],[-a,a,a]],[[-a,a,-a],[a,a,-a],[a,-a,-a],[-a,-a,-a]]]
    return [dict(id=oid+str(i),object=oid,local=v,friction=dict(value=.8,source='synthetic')) for i,v in enumerate(faces)]
def obj(i,p0,p1=None,q0=None,q1=None):
    if q0 is None:q0=[1.,0.,0.,0.]
    d=dict(id=i,static=p1 is None,transforms=[dict(p=list(p0),q=q0)])
    if p1 is not None:d['transforms'].append(dict(p=list(p1),q=q1 or q0))
    return d
class Tests(unittest.TestCase):
    def actor(self,root,positions):
        path=numeric_skeleton(root,'small');raw=Path(path).read_bytes();sk=SK.Skeleton(W.exact_json(raw,'actual fixture rig'));rows=[]
        for p in positions:
            q=dict(root=dict(p=list(p),q=[1.,0.,0.,0.]),local={j:[1.,0.,0.,0.] for j in Q.T.TURNING})
            q['joints']={j:v.tolist() for j,v in sk.fk_local(q['root'],q['local']).items()};rows.append(q)
        w='actor';n=len(rows)
        d=dict(format='motion-3',version=1,basis='rh-yup-m',hz=[240,1],samples_n=n,skeletons={w:dict(path=Path(path).name,sha256=W.sha(raw),species='human')},presence={w:[dict(i=[0,n-1],state='present',reason='synthetic numeric only')]},samples=[dict(i=i,actors={w:q}) for i,q in enumerate(rows)],objects=[],surfaces=[],contacts=[],events=[])
        T=Q.T.Motion(d,root);return d,T,Q.B.Actor(T,w,sk)
    def test_finite_plane_between_tick_crossing_and_upper_floor(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();_,_,at=self.actor(root,[[0,0,0],[0,0,0]])
            y=float(at.parts['head'][0][0,:,1].mean())
            # Same finite plate: every sampled head axis is outside the
            # outline, but the exact model midpoint passes through it.
            d,T,A=self.actor(root,[[-1,0,0]]*4+[[1,0,0]]*4)
            f=rect(y=y);O=Q.WorldObject(obj('plane',[0,0,0]),8);P=Q.Polygon(f);d['objects']=[obj('plane',[0,0,0])];d['surfaces']=[f]
            self.assertFalse(np.any(P.axial(A.parts['head'][0][:,0],A.parts['head'][0][:,1])))
            q=Q.pair(T,A,'head',O,P);self.assertTrue(q['failed'],q);self.assertEqual(q['witness'][0]['i'],3);self.assertEqual(q['witness'][0]['fraction'],.5)
            # Old sampled SUP02 geometric predicate saw no penetration;
            # other temporal speed gates are not claimed to pass this
            # intentionally planted kinematic fault.
            import support
            old=support.T.Motion(d,root);old_rows=support.sinking(old,support.Contacts(old));self.assertEqual(old_rows[0]['verdict'],'PASS',old_rows)
            # Actor remains under unrelated upper floor. Finite plane
            # geometry does NOT create an infinite below-plane volume.
            up=Q.Polygon(rect(h=3.,y=y+2.));d0,T0,A0=self.actor(root,[[0,0,0],[.02,0,0]])
            q=Q.pair(T0,A0,'head',Q.WorldObject(obj('plane',[0,0,0]),2),up);self.assertFalse(q['failed']);self.assertEqual(q['intervals'],{'CLEAR_FINITE_DEFINED_INTERPOLANT':[[0,0]]})
            # Exact continuous point sign change strictly within a small
            # finite outline, IVT proof, not inferred from a camera.
            p=Q.Polygon(rect(h=.2));self.assertTrue(p.temporal(np.array([0.,.01,0.]),np.array([0.,-.01,0.]),.02));self.assertFalse(p.temporal(np.array([.19,.01,0.]),np.array([.19,-.01,0.]),.1))
    def test_moving_closed_volume_between_ticks(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();d,T,A=self.actor(root,[[0,0,0],[0,0,0]]);y=float(A.parts['head'][0][0,:,1].mean())
            cube=Q.Convex([Q.Polygon(p) for p in box()]);O=Q.WorldObject(obj('cube',[-1,y,0],[1,y,0]),2)
            P=O.into(A.parts['head'][0]);self.assertFalse(np.any(cube.axial(P[:,0],P[:,1])))
            q=Q.pair(T,A,'head',O,cube);self.assertTrue(q['failed'],q);self.assertEqual(q['witness'][0]['fraction'],.5)
            safe=Q.WorldObject(obj('cube',[2,y,0],[3,y,0]),2);r=Q.pair(T,A,'head',safe,cube);self.assertFalse(r['failed']);self.assertEqual(r['intervals'],{'CLEAR_FINITE_DEFINED_INTERPOLANT':[[0,0]]})
            # Rigid local inverse transform at both endpoints actually
            # distinguishes it from the incorrect forward rotation.
            rot=SK.to_quaternion(SK.root_matrix(90,0,0));o=Q.WorldObject(obj('cube',[2,1,0],q0=rot),2)
            pt=np.asarray([[.1,.2,.3],[-.2,.3,.4]]);world=np.repeat((pt@o.R[0].T+o.p[0])[None],2,axis=0)
            self.assertTrue(np.allclose(o.into(world),np.repeat(pt[None],2,axis=0)))
    def test_finite_geometry_unknown_and_contact_no_waiver(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();d,T,A=self.actor(root,[[-1,0,0],[1,0,0]]);y=float(A.parts['head'][0][0,:,1].mean())
            f=rect(y=y);q=Q.Polygon(f);o=Q.WorldObject(obj('plane',[0,0,0]),2)
            T.contacts=[dict(id='claimed-head-touch',a=dict(actor='actor',part='head',patch='head_front'),b=dict(object='plane',surface='floor'),i=dict(hold=[0,1]))]
            result=Q.pair(T,A,'head',o,q);self.assertTrue(result['failed']);self.assertEqual(result['witness'][0]['contact_ids'],['claimed-head-touch'])
            d['objects']=[obj('plane',[0,0,0]),obj('unknown',[1,0,0])];d['surfaces']=[f]
            T=Q.T.Motion(d,root);shapes,unknown=Q.geometry(T);self.assertEqual(unknown,['unknown/no-finite-surface']);self.assertEqual(len(shapes),1)
            bad=copy.deepcopy(d);bad['objects']=[obj('cube',[0,0,0])];bad['surfaces']=box()[:-1];bad['things']={'cube':{'geometry':'closed-convex'}}
            with self.assertRaises(Exception):Q.geometry(Q.T.Motion(bad,root))
    def test_actual_two_source_native_world_scopes(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();paths={k:numeric_skeleton(root,k) for k in ('small','tall')}
            for k in (0,1):
                p,l,s=fixture(k);m,c,why=S.solve_bundle(s,paths,width=160,height=120);self.assertIsNotNone(m,why)
                d=Q.derive(m,root);bad=[q for q in d['rows'] if q['failed']];print('actual world control',k,len(d['rows']),len(bad),[(q['part'],q['geometry'],q['witness'][:1]) for q in bad[:4]],flush=True)
                self.assertFalse(bad);self.assertTrue(any('CLEAR_FINITE_DEFINED_INTERPOLANT' in q['intervals'] for q in d['rows']));self.assertFalse(d['physical_continuous_motion_approved'])
                self.assertTrue(any(q['held'] for q in d['rows']))
    def test_registered_gate_exact_source_rig_and_scope(self):
        from manifest import Manifest
        from gateset import Ctx
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();paths={k:numeric_skeleton(root,k) for k in ('small','tall')};p,l,s=fixture(0);m,c,why=S.solve_bundle(s,paths,width=160,height=120);self.assertIsNotNone(m,why)
            M=Manifest(root/'manifest.json',project='swept-world-fixture')
            for i in paths:M.register(i,'skeleton',Path(paths[i]).name,draft=True)
            f=root/'motion.json';f.write_bytes(W.canon(m));M.register('movement','motion',f.name,parents=['tall'],draft=True)
            rows=Q.gate(Ctx(ROOT,{},f,m=M,id='movement'));self.assertEqual([r['verdict'] for r in rows],['PASS','NEEDS REVIEW'],rows)
            self.assertEqual(rows[0]['pair_count'],48);self.assertEqual(sum(rows[0]['categories'].values()),48*(m['samples_n']-1))
            self.assertEqual(len(rows[0]['scope_sha256']),64);self.assertEqual(rows[1]['evidence']['kind'],'declared')
            for i,pa,g in [('guard-only',[],['tall']),('foreign',['small','tall'],[]),('wrong',['small'],[])]:
                q=root/(i+'.json');q.write_bytes(f.read_bytes());M.register(i,'motion',q.name,parents=pa,guard_parents=g,draft=True)
                self.assertEqual(Q.gate(Ctx(ROOT,{},q,m=M,id=i))[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
