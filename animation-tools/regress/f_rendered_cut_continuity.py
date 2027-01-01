"""Data-only independent per-part continuity controls; no image files/media."""
import sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from f_rendered_visible_ownership import rig,camera,R

class Tests(unittest.TestCase):
    def controls(self,shape,actor,part):
        P,i,J=rig(shape,actor,part);mid=np.mean([J[j] for j in P.parts[i]['bone']],axis=0);M=camera(mid,f=150.)
        P.d={'redraws':[]};P.m={'presence':{}};P.S=[{'actors':{actor:{'joints':J}}} for _ in range(20)];P.shots=[dict(id='a',i=[0,10],scene='room'),dict(id='b',i=[10,20],scene='room')]
        G=P.geometry(i,M,J);self.assertIn('p',G)
        cells=np.zeros((R.CH,R.CW),bool);cells[2:30,3:43]=True;other=np.zeros_like(cells);other[:10,3:43]=True
        pix=np.zeros((R.CH,R.CW,3),float);calls=[];ticks=[]
        def p(n,t,cell):return NS(i=i,a=actor,n=n,i_=t,drawn_i=t,camera=M.copy(),g=G,q=[1.,0.,0.,0.],off=np.zeros(2),share=1.,size=20.,patch=pix.copy(),clear=np.ones_like(cells),cell=cell.copy())
        s=NS(P=P,native_layers=None);s.pair=lambda *a:R.Judge.pair(s,*a)
        f=NS(r='24',i=10,n=1,shot='b',tick=lambda *a:ticks.append(a),say=lambda *a:calls.append(a))
        return P,i,s,f,p(0,0,cells),p(1,10,cells),p(1,10,other),calls,ticks
    def test_same_view_cut_genuine_and_swapped(self):
        for shape,actor,part in [('tall','station-clerk','Lforearm'),('small','harbor-sailor','Rshin')]:
            with self.subTest(actor=actor):
                P,i,s,f,u,v,bad,calls,ticks=self.controls(shape,actor,part)
                R.Judge.cut_continuity(s,f,{i:u},{i:v});self.assertFalse(calls);self.assertIn(('RND-05',i,True),ticks)
                R.Judge.cut_continuity(s,f,{i:u},{i:bad});self.assertTrue(any(x[:3]==('RND-05','FAIL','swap') for x in calls),calls)
                # Actual source restyle/redraw is reviewable, not silently accepted or classified as a proven identity fault.
                P.d['redraws']=[dict(actor=actor,i=[10,20],reason='source change')];calls.clear()
                R.Judge.cut_continuity(s,f,{i:u},{i:bad});self.assertTrue(any(x[:3]==('RND-05','NEEDS REVIEW','swap') for x in calls),calls)
    def test_noncomparable_cut_or_absence_not_false_fault(self):
        P,i,s,f,u,v,bad,calls,ticks=self.controls('small','worker','Lshin')
        for kind in ('camera','scene','absent','gap','source-state'):
            with self.subTest(kind=kind):
                P,i,s,f,u,v,bad,calls,ticks=self.controls('small','worker','Lshin')
                if kind=='camera':bad.camera[0,3]+=10
                elif kind=='scene':P.shots[1]['scene']='station'
                elif kind=='absent':P.m['presence']={'worker':[dict(state='absent',i=[3,6])]}
                elif kind=='gap':bad.n=2
                else:s.native_layers={('24',0):{'logical':{P.parts[i].get('layer',i):{'source_performance':{'source_state':{'pose':'open'}}}}},('24',1):{'logical':{P.parts[i].get('layer',i):{'source_performance':{'source_state':{'pose':'closed'}}}}}}
                R.Judge.cut_continuity(s,f,{i:u},{i:bad});self.assertFalse(calls);self.assertFalse(ticks)
    def test_absent_actor_no_observed_parts_or_landmarks(self):
        for shape,actor,part in [('tall','guide','Lhand'),('small','student','Rfoot')]:
            P,i,J=rig(shape,actor,part);P.m={'presence':{actor:[dict(state='absent',i=[2,10])]}};P.effects={}
            zero=np.zeros((P.h,P.w),bool);ghost=zero.copy();ghost[0,0]=True
            for V,A,lm,fail in [(zero,zero,{},False),(ghost,zero,{},True),(zero,ghost,{},True),(None,None,{'ankle':[1,2]},True)]:
                calls=[];f=NS(i=3,vis={} if V is None else {i:V},whole={} if A is None else {i:A},obs={i:{'landmarks':lm}},ordinary={},d={'expected':{'parts':[]}},tick=lambda *a:None,say=lambda *a:calls.append(a))
                s=NS(P=P,skip=lambda *a:None,native_layers=None)
                R.Judge.expect(s,f);self.assertEqual(any(x[:3]==('RND-03','FAIL','extra-part') for x in calls),fail,calls)
if __name__=='__main__':unittest.main(verbosity=2)
