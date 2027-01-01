"""Pure exact review scopes/fault controls. No media, runtime, actual signature."""
import copy,sys,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'gates'),str(R/'regress')]
import run
from render import ordinary_prop_visual_story_review as V
from f_prop_layer_scope import pin
from f_semantic_on_record import case

def fixture(k):
    p,s,q,m,_=case(k);m['samples']=[dict(i=i,actors={}) for i in range(m['samples_n'])];clock=V.MotionClock.from_motion(m);size=[320,180]
    q['size']=size;q['rates']={};c=dict(kind=V.PP.CANDIDATE,format=V.PP.RULES,size=size,rates={});camera=dict(samples={});rows={};clips={}
    for sh in s['shots']:camera['samples'][sh['id']]=[dict(i=i,matrix=[[1,0,0,0],[0,1,0,0],[0,0,1,1]]) for i in range(*sh['i'])]
    for rate in (24,48,60):
        r=str(rate);F=[];C=[];clips[r]=pin(V.VV.MODE,'clip-'+r)
        for sh in s['shots']:
            for i in range(*sh['i'],240//rate):
                n=i//(240//rate);F.append(dict(n=n,i=i,shot=sh['id']));z=dict(n=n,i=i,shot=sh['id'],width=size[0],height=size[1],time=[clock.time(i).numerator,clock.time(i).denominator],image_sha256=V.PC.digest([k,r,n]),decoded_bgr_sha256=V.PC.digest([k,r,n,'decoded']));C.append(z)
                cam=camera['samples'][sh['id']][i-sh['i'][0]]
                rows[r,n]=dict(clock=dict(shot=sh['id'],frame=n,i=i,fps=[rate,1]),image_sha256=z['image_sha256'],decoded_bgr_sha256=z['decoded_bgr_sha256'],camera_sha256=V.PC.digest(cam),proof=pin(V.B.FRAME,'proof-'+r+'-'+str(n)),source_scope_sha256='a'*64)
        q['rates'][r]=dict(fps=[rate,1],frames_n=len(F),frames=F);c['rates'][r]=C
    return p,s,q,m,camera,dict(size=size,shots=s['shots']),c,rows,clips

def answer(u):
    return {k:copy.deepcopy(u[k]) for k in ('id','scope_sha256','visual_clip','rate','shot','frame_ids','frame_roster_sha256')}|dict(method=V.METHOD,verdict='PASS',observed='Explicit inert numerical reviewer fixture; no actual playback or authorization.',defects=[])
class T(unittest.TestCase):
    def test_two_unrelated_source_stories_all_rates(self):
        for k in (0,1):
            x=fixture(k);d=V.compile_units(*x)
            self.assertTrue(any(u['kind']=='camera' for u in d['units']));self.assertTrue(any(u['kind']=='source-coverage' for u in d['units']));self.assertEqual(set(d['rates']),{'24','48','60'})
            for r in (24,48,60):
                batches=[u for u in d['units'] if u['kind']=='actual-composite' and u['rate']==r]
                self.assertEqual([n for u in batches for n in u['frame_ids']],list(range(d['rates'][str(r)]['frames'])))
            self.assertEqual(V.observations(dict(scope=d),[answer(u) for u in d['units']])['missing'],[])
    def test_corrupt_source_or_frame_or_clip_refused(self):
        for change in ('frame','camera','candidate','duplicate','rate','clip','source'):
            x=fixture(0);p,s,q,m,cam,pic,c,rows,clips=x
            if change=='frame':rows['24',0]['image_sha256']='f'*64
            elif change=='camera':rows['24',0]['camera_sha256']='f'*64
            elif change=='candidate':c['kind']='bloodshot-render-candidate'
            elif change=='duplicate':rows['24',1]['proof']=rows['24',0]['proof']
            elif change=='rate':c['rates'].pop('48')
            elif change=='clip':clips['60']['kind']='video'
            else:p['plan_sha256']='a'*64
            with self.assertRaises(ValueError,msg=change):V.compile_units(*x)
    def test_observed_partial_foreign_scope_and_defect(self):
        d=V.compile_units(*fixture(1));job=dict(scope=d);rows=[answer(u) for u in d['units']]
        self.assertEqual(len(V.observations(job,rows[:-1])['missing']),1)
        for change in ('clock','clip','frame','id','digest','duplicate','verdict','method','defect'):
            o=copy.deepcopy(rows[:2])
            if change=='clock':o[0]['rate']=60 if o[0]['rate']!=60 else 24
            elif change=='clip':o[0]['visual_clip']['id']='foreign'
            elif change=='frame':o[0]['frame_ids'].pop()
            elif change=='id':o[0]['id']='foreign'
            elif change=='digest':o[0]['frame_roster_sha256']='f'*64
            elif change=='duplicate':o.append(o[0])
            elif change=='verdict':o[0]['verdict']='FAIL'
            elif change=='method':o[0]['method']='RENDERER_SELF_CERTIFIED'
            else:o[0]['defects']=[dict(frame=-1,category='camera',observed='wrong frame')]
            with self.assertRaises(ValueError,msg=change):V.observations(job,o)
        x=rows[0];x['verdict']='FAIL';x['defects']=[dict(frame=x['frame_ids'][0],category='continuity',observed='Actual inert example of observed identity jump')]
        self.assertEqual(V.observations(job,rows)['failures'],[x['id']])
    def test_guard_missing_stale_no_authority(self):
        p=pin(V.REVIEW,'review');a=dict(parents=[],guard_parents=[{k:p[k] for k in ('id','version','fp','sha256')}]);m=SimpleNamespace(d=dict(artifacts={'review':dict(p,draft=False)}))
        with patch('gateset.witness_rows',return_value=[dict(rule='OVS-02',verdict='PASS')]):
            self.assertEqual(V.guard_id(m,a),'review')
            with self.assertRaises(V.PC.Hold):V.guard_id(m,dict(parents=[],guard_parents=[]))
            with self.assertRaises(ValueError):V.guard_id(m,dict(parents=[dict(id='review')],guard_parents=[]))
        with patch('gateset.witness_rows',return_value=[]):
            with self.assertRaises(V.PC.Hold):V.guard_id(m,a)
    def test_visual_only_receipt_not_final_mixed_master(self):
        from render import ordinary_prop_actor_semantics as A
        refs={k:pin(k,k) for k in V.B.COMMON}
        src=dict(actor_sequence=pin(A.SEQUENCE,'actor-sequence'),story_review=pin(V.REVIEW,'visual-review'),visuals={r:pin(V.VV.MODE,'clip-'+str(r)) for r in (24,48,60)},frames=[pin(V.B.FRAME,'proof')],production_release=False)
        d=V.B.visual_receipt(refs,src,'a'*64)
        self.assertEqual(d['kind'],V.B.RENDERED);self.assertEqual(d['format'],V.B.RULES);self.assertNotEqual(d['format'],'rendered-2')
        self.assertTrue(d['visual_only']);self.assertFalse(d['audio_verified']);self.assertFalse(d['production_release']);self.assertFalse(d['final_decoded_master_verified'])
        for fault in ('sequence','review','candidate','clip','frame','release'):
            x=copy.deepcopy(src);z=copy.deepcopy(refs)
            if fault=='sequence':x['actor_sequence']['kind']='face-hand-coverage'
            elif fault=='review':x['story_review']['kind']=V.JOB
            elif fault=='candidate':z[V.PP.CANDIDATE]['kind']='bloodshot-render-candidate'
            elif fault=='clip':x['visuals'].pop(48)
            elif fault=='frame':x['frames'].append(x['frames'][0])
            else:x['production_release']=True
            with self.assertRaises(ValueError,msg=fault):V.B.visual_receipt(z,x,'a'*64)
    def test_no_source_read_or_review_enrollment(self):
        self.assertFalse(V.REVIEWERS)
        m=SimpleNamespace(trust=V.SG.PINNED,d=dict(artifacts={'job':{}}),verdict=lambda *args:dict(verdict='PASS',by='unqualified',evidence=[]),_signed=lambda *args,**kwargs:'')
        with self.assertRaises(V.PC.Hold):V.reviewed(m,'job',{})
        with patch.object(V.CW,'selected_tree',side_effect=AssertionError('protected source touched')):
            for mode in V.MODES:
                with self.assertRaises(ValueError):V.stage(None,None,None,[],[],None,{},mode=mode)
                with self.assertRaises(ValueError):V.stage(None,None,None,[],[],None,{},mode=mode,approved_media=True)
if __name__=='__main__':unittest.main()
