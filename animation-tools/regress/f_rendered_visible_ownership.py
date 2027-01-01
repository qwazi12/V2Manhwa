"""Actual final-render gate numerical ownership/finite-frustum controls.
No images, files, media, model, reviewer or provider. Independent masks here
are synthetic boolean geometry controls, not actual visual proof.
"""
import sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress'),str(ROOT/'character')]
from gates import rendered as R
from finish import layerplan as LP
from character import skeleton as SK,fixture as FX
from f_component_jobs import data

def rig(shape,actor,part):
    S,_,*_=data();b=FX.BODIES[shape];S.update(character=actor,height=b['height'],offsets=FX.offsets(b),widths=FX.widths(b));K=SK.build(S,'1'*64,1);sk=SK.Skeleton(K);J=sk.fk(sk.grounded({}));parts={p['id']:p for p in LP.parts_of(actor,K)}
    P=object.__new__(R.Plan);P.parts=parts;P.actor={i:actor for i in parts};P.w=P.h=80
    i=actor+'.'+part;return P,i,J

def camera(mid,f=90.,shift=0.,depth=3.):
    return np.array([[f,0,40,40*depth-f*mid[0]+shift],[0,f,40,40*depth-f*mid[1]],[0,0,1,depth]],float)

def sample(P,i,g,*,state='out',V=None,A=None,F=None,landmarks=None):
    calls=[];ticks=[];own=np.full((P.h,P.w),-1,np.int16)
    if V is not None:own[V]=0
    f=NS(own=own,ix={i:0} if V is not None else {},vis={i:V} if V is not None else {},whole={i:A} if A is not None else {},F={i:F} if F is not None else {},claim={i:{'state':state}},behind={i:0.},meet=[],ordinary={},obs={i:{'landmarks':landmarks or {}}},tick=lambda *v:ticks.append(v),say=lambda *v:calls.append(v))
    p=R.Judge.present(NS(P=P),f,i,g);return p,calls

class Tests(unittest.TestCase):
    def test_distinct_actor_tiny_duplicate_visible_ownership(self):
        P,a,J=rig('tall','station-clerk','Lhand');Q,b,K=rig('small','harbor-sailor','Rfoot')
        parts={**P.parts,**Q.parts};A=np.zeros((80,80),bool);B=A.copy();A[20:22,20:22]=True;B[70:72,70:72]=True
        for other in (b,'station-clerk.Rhand'):
            with self.subTest(other=other):
                calls=[];ticks=[]
                def run(a_mask,b_mask):
                    f=NS(d={'observed':{'parts':[{'id':a,'visible':'first'},{'id':other,'visible':'second'}]}},ordinary={},say=lambda *x:calls.append(x),tick=lambda *x:ticks.append(x))
                    s=NS(P=NS(w=80,h=80,parts=parts,effects={}),picture=lambda p,*_:np.asarray(a_mask if p=='first' else b_mask,np.uint8)*255,empty=lambda *_:None)
                    R.Judge.masks(s,f);return f
                run(A,B);self.assertFalse(calls);calls.clear()
                run(A,A.copy());pair='|'.join(sorted((a,other)));self.assertTrue(any(q[:4]==('RND-06','FAIL','claimed-twice',pair) for q in calls),calls);self.assertIn(('RND-06',pair),ticks)
                calls.clear();B1=B.copy();B1[20,20]=True;run(A,B1)
                self.assertTrue(any(q[1]=='FAIL' and '1 of the same visible pixels' in q[4] for q in calls),calls)
    def test_proven_out_no_ghost_and_no_landmark_on_unseen_part_two_rigs(self):
        for shape,actor,part in (('tall','station-clerk','Lhand'),('small','harbor-sailor','Rfoot')):
            with self.subTest(actor=actor):
                P,i,J=rig(shape,actor,part);ends=[J[j] for j in P.parts[i]['bone']];mid=np.mean(ends,axis=0)
                g=P.geometry(i,camera(mid,shift=1000.),J);self.assertTrue(g['out']);self.assertTrue(g['out_geometry'])
                p,calls=sample(P,i,g);self.assertTrue(p.gone);self.assertFalse(calls)
                ghost=np.zeros((80,80),bool);ghost[3:5,3:5]=True
                for kwargs in (dict(V=ghost,A=ghost),dict(A=ghost),dict(landmarks={P.parts[i]['bone'][0]:[3,3]})):
                    p,calls=sample(P,i,g,**kwargs);self.assertTrue(p.gone);self.assertTrue(any(v[1:3]==('FAIL','out-of-frame-ghost') for v in calls),calls)
                # Formerly both centers behind camera implied out even if
                # a real finite body capsule crossed the near plane.
                high=max(x[2] for x in ends);depth=.05-high-P.parts[i]['width']/4
                near=P.geometry(i,camera(mid,depth=depth),J);self.assertIn('unknown',near);self.assertNotIn('out',near)
    def test_visible_sliver_not_gone_and_cannot_vanish_two_rigs(self):
        for shape,actor,part in (('tall','student','Rforearm'),('small','worker','Lshin')):
            with self.subTest(actor=actor):
                P,i,J=rig(shape,actor,part);mid=np.mean([J[j] for j in P.parts[i]['bone']],axis=0);found=None
                # Pure numeric finite-projection masks only; no image file.
                for shift_y in np.linspace(120,160,161):
                    M=camera(mid,f=180.,shift=98.);M[1,3]+=shift_y;g=P.geometry(i,M,J)
                    if g.get('out') or g.get('unknown'):continue
                    F=R.stamp((80,80),g);n=int(F.sum());full=R.full_area(g)
                    if full>R.TOL['min_px'] and 0<n<min(10,.10*full):found=(g,F);break
                self.assertIsNotNone(found,'numeric sliver not found');g,F=found
                p,calls=sample(P,i,g,state='partial',F=F);self.assertFalse(p.gone);self.assertTrue(any(v[1:3]==('FAIL','missing-part') for v in calls),calls)
                # Actual observed few visible pixels do not prove anatomy,
                # but are never silently classified out or absent.
                p,calls=sample(P,i,g,state='partial',V=F,A=F,F=F);self.assertFalse(p.gone);self.assertTrue(any(v[1:3]==('NEEDS REVIEW','too-small') for v in calls),calls)
                # An "out" claim is incorrect with any proven in-frame part.
                p,calls=sample(P,i,g,state='out',F=F);self.assertTrue(any(v[1:3]==('FAIL','claim') for v in calls),calls)
    def test_zero_sample_without_finite_exclusion_held(self):
        P,i,J=rig('small','engineer','Rhand');g=dict(p=(np.array([-.8,10.]),np.array([-.7,10.])),w=.1,z=(1.,1.))
        F=np.zeros((80,80),bool);p,calls=sample(P,i,g,state='out',F=F)
        self.assertIsNone(p);self.assertTrue(any(v[1]=='NEEDS REVIEW' for v in calls))
if __name__=='__main__':unittest.main(verbosity=2)
