"""Native exact object-world swept model QA, numerical props only."""
import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'regress'),str(ROOT/'studio')]
from gates import swept_world_solids as Q,swept_world_support as SWW
from regress.swept_world_support import box,rect,obj
from motion import worker as W
from character import skeleton as SK
from f6_motion import numeric_skeleton,S,fixture

def solid(name,o,n=2,faces=None):
    return Q.Shape(SWW.WorldObject(o,n),SWW.Convex([SWW.Polygon(p) for p in (faces or box(name))]))
def plane(name,o,n=2,poly=None):
    return Q.Shape(SWW.WorldObject(o,n),SWW.Polygon(poly or rect(oid=name)))
class Tests(unittest.TestCase):
    def test_prop_prop_between_tick_and_clear(self):
        a=solid('box-a',obj('box-a',[-1,0,0],[1,0,0]));b=solid('box-b',obj('box-b',[1,0,0],[-1,0,0]))
        M=SimpleNamespace(n=2,contacts=[],surfaces=box('box-a')+box('box-b'))
        self.assertTrue(all(Q.projection_gap(a.at(0,t),b.at(0,t))>.5 for t in (0.,1.)))
        q=Q.classify(M,a,b);self.assertTrue(q['failed'],q);self.assertEqual(q['witness'][0]['fraction'],.5);self.assertEqual(q['witness'][0]['kind'],'CLOSED_CONVEX_INWARD_INTERSECTION')
        good=solid('box-b',obj('box-b',[3,0,0],[4,0,0]));q=Q.classify(M,a,good);self.assertFalse(q['failed']);self.assertEqual(q['intervals'],{'CLEAR_FINITE_DEFINED_INTERPOLANT':[[0,0]]})
        # Same actual rigid long rectangular storage box rotating in place.
        # Exact endpoints disjoint; midpoint angle intersects the small box.
        from scipy.spatial.transform import Rotation
        faces=box('long-storage',.05)
        for f in faces:
            for p in f['local']:p[0]*=8
        qa=SK.to_quaternion(Rotation.from_euler('z',-60,degrees=True).as_matrix());qb=SK.to_quaternion(Rotation.from_euler('z',60,degrees=True).as_matrix())
        a=solid('long-storage',obj('long-storage',[0,0,0],[0,0,0],qa,qb),faces=faces)
        b=solid('static-box',obj('static-box',[.3,0,0]));M.surfaces=faces+box('static-box')
        self.assertTrue(all(Q.projection_gap(a.at(0,t),b.at(0,t))>.001 for t in (0.,1.)))
        q=Q.classify(M,a,b);self.assertTrue(q['failed'],q);self.assertEqual(q['witness'][0]['fraction'],.5)
    def test_moving_prop_crosses_finite_support_plane(self):
        a=solid('box',obj('box',[0,1,0],[0,-1,0]));b=plane('platform',obj('platform',[0,0,0]),poly=rect('platform',h=.2))
        M=SimpleNamespace(n=2,contacts=[],surfaces=box('box')+[rect('platform',h=.2)])
        self.assertTrue(all(Q.projection_gap(a.at(0,t),b.at(0,t))>.5 for t in (0.,1.)))
        q=Q.classify(M,a,b);self.assertTrue(q['failed'],q);self.assertEqual(q['witness'][0]['kind'],'FINITE_POLYGON_INWARD_SOLID_INTERSECTION')
        # Crossing the infinite plane away from the finite rectangle
        # is not an intersection or false collision.
        a=solid('box',obj('box',[2,1,0],[2,-1,0]));q=Q.classify(M,a,b);self.assertFalse(q['failed']);self.assertEqual(q['intervals'],{'CLEAR_FINITE_DEFINED_INTERPOLANT':[[0,0]]})
        # Ordinary exact resting base touches only boundary, no
        # claimed material penetration or force waiver.
        a=solid('box',obj('box',[0,.06,0]));q=Q.classify(M,a,b);self.assertFalse(q['failed']);self.assertTrue(q['held'])
        self.assertEqual(q['intervals'],{'FINITE_MATERIAL_OR_SUPPORT_HOLD':[[0,0]]})
    def test_exact_contact_not_intersection_waiver(self):
        a=solid('a',obj('a',[-1,0,0],[1,0,0]));b=solid('b',obj('b',[1,0,0],[-1,0,0]))
        contact=dict(id='object-contact',a=dict(object='a',surface='a0'),b=dict(object='b',surface='b1'),i=dict(hold=[0,1]))
        M=SimpleNamespace(n=2,contacts=[contact],surfaces=box('a')+box('b'))
        q=Q.classify(M,a,b);self.assertTrue(q['failed']);self.assertEqual(q['witness'][0]['contact_ids'],['object-contact'])
        b=solid('b',obj('b',[1,0,0]));a=solid('a',obj('a',[.88,0,0]));q=Q.classify(M,a,b);self.assertFalse(q['failed']);self.assertEqual(q['intervals'],{'NAMED_CONTACT_MATERIAL_HOLD':[[0,0]]})
        # Same touching convex bodies, but claiming B's distant opposite
        # face contradicts exact finite material geometry.
        wrong=copy.deepcopy(contact);wrong['b']['surface']='b0';M.contacts=[wrong]
        z=Q.classify(M,a,b);self.assertTrue(z['failed'],z);self.assertEqual(z['witness'][0]['kind'],'NAMED_FINITE_FACE_CONTACT_CONTRADICTION')
        p=plane('a',obj('a',[0,0,0]),poly=rect('a',h=.2));z=plane('b',obj('b',[0,0,0]),poly=rect('b',h=.2))
        M.contacts=[];q=Q.classify(M,p,z);self.assertFalse(q['failed']);self.assertEqual(q['intervals'],{'OPEN_SURFACE_RELATION_HOLD':[[0,0]]})
    def test_two_actual_native_passive_prop_worlds(self):
        from f6_metric_layout import contract_fixture,G,ST
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();a=root/'clerk';a.mkdir();paths={k:numeric_skeleton(a,k) for k in ('small','tall')}
            p,l,s=fixture(1);m,c,why=S.solve_bundle(s,paths,width=160,height=120);self.assertIsNotNone(m,why)
            for base,d in [(a,m)]:
                x=Q.derive(d,base);self.assertFalse(any(r['failed'] for r in x['pairs']));self.assertTrue(any(r['kinds']==['closed','closed'] for r in x['pairs']));self.assertFalse(x['production_release']);print('actual passive multi-prop',[(v['objects'],v['intervals']) for v in x['pairs']],flush=True)
            base=root/'museum';base.mkdir();txt='In a museum, a visitor waits. The visitor looks at a painting.'
            p,raw,c,ss,paths=contract_fixture(1,base,txt);target=next(v['target'] for v in p['actions'] if v['verb']=='look');c['props'][target]['shape']=dict(kind='box',size=[.4,1.6,.15]);s=ST.from_plan(p,G.generate(raw,c,ss)['layout']);m,camera,why=S.solve_bundle(s,paths,width=160,height=120);self.assertIsNotNone(m,why)
            x=Q.derive(m,base);self.assertTrue(x['pairs']);self.assertFalse(any(r['failed'] for r in x['pairs']));self.assertTrue(any(r['held'] for r in x['pairs']));self.assertFalse(x['production_release']);print('actual distinct passive source',[(v['objects'],v['intervals']) for v in x['pairs']],flush=True)
    def test_actual_registered_exact_scope_and_named_contact_conflict(self):
        from manifest import Manifest
        from gateset import Ctx
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();paths={k:numeric_skeleton(root,k) for k in ('small','tall')};p,l,s=fixture(1);m,c,why=S.solve_bundle(s,paths,width=160,height=120);self.assertIsNotNone(m,why)
            M=Manifest(root/'manifest.json',project='swept-object-fixture')
            for k in paths:M.register(k,'skeleton',Path(paths[k]).name,draft=True)
            f=root/'m.json';f.write_bytes(W.canon(m));M.register('motion','motion',f.name,parents=['small'],draft=True)
            rows=Q.gate(Ctx(ROOT,{},f,m=M,id='motion'));self.assertEqual([r['verdict'] for r in rows],['PASS','NEEDS REVIEW'],rows)
            self.assertEqual(rows[0]['pair_count'],3);self.assertEqual(sum(rows[0]['categories'].values()),3*(m['samples_n']-1))
            unknown=copy.deepcopy(m);unknown['objects'].append(obj('unknown-world',[4,0,0]))
            z=Q.check(unknown,root);self.assertEqual(z[0]['verdict'],'NEEDS REVIEW');self.assertIn('unmeasured-geometry:unknown-world/no-finite-surface',z[0]['missing_units'])
            for label,pa,g in [('guard-only',[],['small']),('foreign',['small','tall'],[])]:
                q=root/(label+'.json');q.write_bytes(f.read_bytes());M.register(label,'motion',q.name,parents=pa,guard_parents=g,draft=True)
                self.assertEqual(Q.gate(Ctx(ROOT,{},q,m=M,id=label))[0]['verdict'],'FAIL')
            q=copy.deepcopy(m)
            a=next(v['id'] for v in q['surfaces'] if v['object']=='counter');b=next(v['id'] for v in q['surfaces'] if v['object']=='clock')
            q['contacts'].append(dict(id='incorrect-object-contact',mode='touch',a=dict(object='counter',surface=a),b=dict(object='clock',surface=b),i=dict(approach=None,acquire=None,hold=[0,1],release=None),reason='planted false numeric claim'))
            g=root/'wrong-contact.json';g.write_bytes(W.canon(q));M.register('wrong-contact','motion',g.name,parents=['small'],draft=True)
            # TMP01 separately says object-object physical contact not
            # measured; exact geometric diagnostic still runs and detects
            # actual impossible named finite face contact.
            bad=Q.gate(Ctx(ROOT,{},g,m=M,id='wrong-contact'))
            self.assertEqual(bad[0]['verdict'],'FAIL',bad);self.assertIn('NAMED_FINITE_FACE_CONTACT_CONTRADICTION',bad[0]['observed'])
if __name__=='__main__':unittest.main(verbosity=2)
