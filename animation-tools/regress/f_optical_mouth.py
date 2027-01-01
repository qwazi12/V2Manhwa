"""Pure exact optical source/phoneme/visible measurement controls, no media."""
import unittest,sys,copy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'gates'),str(ROOT/'regress')]
from finish import optical_mouth as O,mouth_frame_proof as MF,mouth_calibration as CL,performance_exposure as PE,production_cels as PC
from render import optical_review as OR,optical_parts as OP
from studio import run as RUN,department_graph as DG,studio_app as APP,production_contract as PR,optical_profile as OPT,media_authority as MA
from assets import historical_character_archive as HA
from motion import worker as W
import policy,gateset
H='a'*64

class Tests(unittest.TestCase):
    def scope(self):
        return dict(actor='a',event='e',head='a.head',shot='s',frame=1,i=10,fps=[24,1],drawn_i=0,samples=[2000,4000],phone={'samples':[0,48000],'viseme':'AI'},view='front',expression='neutral',frame_image={'sha256':H},canvas=[40,40],expected_marks={'left_corner':[12,20],'right_corner':[24,20],'upper_lip':[18,18],'lower_lip':[18,22]},calibration={'id':'cal'})
    def raw(self,s):
        q={k:s[k] for k in ('shot','frame','i','fps')};z=dict(image_sha256=H,clock=q,head=s['head'],actor=s['actor'],viseme=s['phone']['viseme'],view=s['view'],expression=s['expression'],landmarks=copy.deepcopy(s['expected_marks']),visibility='visible-distinct-mouth-landmarks',method='INDEPENDENT_ACTUAL_OPTICAL_MOUTH_MEASUREMENT_NO_PROJECTED_MARKS',observed='Independent actual mouth geometry optical numerical fixture only.')
        return dict(rule=O.REVIEW,verdict='PASS',observed=z['observed'],measurement=z)
    def test_wrong_actor_frame_exposure_and_hidden(self):
        s=self.scope();d={'scopes':[s]};row=self.raw(s);mask=np.ones((40,40),bool)
        masks=lambda k:lambda *_:mask
        self.assertEqual(O.review_rows(d,[row],masks),1)
        O.require_visible_marks(s,mask)
        z=O.compact(d);self.assertNotIn('expected_marks',z['scopes'][0]);self.assertEqual(z['scopes'][0]['drawn_i'],0)
        for mutate in (lambda x:x['measurement'].update(actor='other'),lambda x:x['measurement']['clock'].update(i=11),lambda x:x['measurement']['clock'].update(frame=2),lambda x:x['measurement'].update(image_sha256='b'*64),lambda x:x['measurement'].update(head='other.head'),lambda x:x['measurement'].update(viseme='O'),lambda x:x['measurement'].update(method='PROJECTED_EXPECTED'),lambda x:x['measurement']['landmarks'].update(lower_lip=[30,30])):
            q=copy.deepcopy(row);mutate(q)
            with self.assertRaises(ValueError):O.review_rows(d,[q],masks)
        q=copy.deepcopy(row);q['measurement']['visibility']='hidden'
        with self.assertRaises(PC.Hold):O.review_rows(d,[q],masks)
        mask[18,18]=False
        with self.assertRaises(PC.Hold):O.require_visible_marks(s,mask)
        with self.assertRaises(PC.Hold):O.review_rows(d,[row],masks)
        with self.assertRaises(PC.Hold):O.review_rows(d,[],masks)
        with self.assertRaises(ValueError):O.review_rows(d,[row,row],masks)
    def test_narrator_and_exact_optical_phone_roster(self):
        m={'format':'motion-3','hz':[240,1],'samples_n':241,'samples':[{'i':i} for i in range(241)]}
        frames={(str(r),n):{'i':n*(240//r),'shot':'s','image':{'sha256':f'{r*1000+n:064x}'}} for r in (24,48,60) for n in range(r)}
        p={'samples':[0,48000],'viseme':'AI'};e=dict(actor='a',shot='s',event='e',phones=[p])
        speech=dict(treatment={'mode':'diegetic_dialogue','events':[{'event':'e'}]},events=[e],tracks={'e':[]})
        self.assertEqual(len(O.obligations(speech,m,frames)[1]),132)
        q=copy.deepcopy(frames);q.pop(('48',2))
        with self.assertRaises(PC.Hold):O.obligations(speech,m,q)
        q=copy.deepcopy(speech);q['events'][0]['phones']=[dict(samples=[0,100],viseme='AI'),dict(samples=[100,48000],viseme='O')]
        with self.assertRaises(PC.Hold):O.obligations(q,m,frames)
        speech['treatment']['mode']='narrator_only';speech['tracks']={}
        self.assertEqual(O.obligations(speech,m,frames)[1],{})
        with self.assertRaises(ValueError):O.review_rows({'scopes':[]},[self.raw(self.scope())],lambda _:lambda *_:None)
    def test_held_different_viseme_blocks_before_pose(self):
        cal=dict(actor='a',viseme='AI',expression='neutral',view='front',view_yaw=0)
        event=dict(actor='a',shot='s',event='e',phones=[dict(samples=[0,2000],viseme='O'),dict(samples=[2000,4000],viseme='AI')])
        speech=dict(treatment={'mode':'diegetic_dialogue'},events=[event],tracks={'e':[dict(i=0,actor='a',sample=0,phone=event['phones'][0],viseme='O'),dict(i=10,actor='a',sample=2000,phone=event['phones'][1],viseme='AI')]})
        frame=dict(i=10,frame=1,fps=[24,1],shot='s',expected={'parts':[dict(actor='a',name='head',side='C',id='a.head',state='visible')]},observed={'parts':[dict(id='a.head',visible={'path':'fixture','sha256':H})]})
        with patch.object(MF,'clock',return_value=(SimpleNamespace(hz=240),[2000,4000])),patch.object(PE,'transitions',return_value=(SimpleNamespace(order=[]),[],1)),patch.object(PE,'_sample_state',return_value={'present':True,'expression_role':'neutral','transitions':[]}):
            with self.assertRaisesRegex(PC.Hold,'held actual mouth crosses changed viseme'):MF.expected({'opening':{'people':{'a':{}}}},None,None,None,cal,speech,frame,drawn_i=0)
    def test_route_native_spoken_only_and_private_read(self):
        for mode,src in (('native-generated','typed-text'),('native-reuse','chapter-package')):
            q=PR.requirements(src,'spoken',['a'],[24,48,60],character_mode=mode,render_mode='optical')
            self.assertEqual(q['optical-admission@24'].guard_direct,('optical-face-hand-coverage','optical-mouth-coverage'))
            self.assertIn('mouth-calibration',q['optical-mouth-coverage'].any_direct)
            self.assertEqual(q['mouth-calibration'].workers,(CL.WORKER,))
        for mode,audio in [('native-generated','wordless'),('supplied','spoken')]:
            self.assertNotIn('optical-mouth-coverage',PR.requirements('typed-text',audio,['a'],[24,48,60],character_mode=mode,render_mode='optical'))
        A={'part':{'kind':OP.KIND},'native':{'kind':'c2-unsigned-package'},'spoken':{'kind':'narration'},'g':{'kind':O.KIND}}
        rec={i:(None,z) for i,z in A.items()};m=SimpleNamespace(d={'artifacts':A},_upstream=lambda _:{'native','spoken'})
        with self.assertRaises(PC.Hold):OR.mouth_guard(m,rec,'part',[])
        self.assertEqual(OR.mouth_guard(m,rec,'part',['g']),['g'])
        with self.assertRaises(ValueError):OR.mouth_guard(m,rec,'part',['g','g'])
        self.assertTrue(OPT.exact_roles('optical-mouth-coverage',list(O.BASE)+['skeleton',CL.KIND],native=True));self.assertFalse(OPT.exact_roles('optical-mouth-coverage',list(O.BASE)+[CL.KIND],native=True))
        worker,dept,out=DG.declaration(O.KIND,'s',dict(output_id='proof'));st=dict(id='s',run=['{py}',worker,O.KIND],makes=out,inputs=list(map(str,range(9))),department=dept)
        self.assertEqual(RUN.coordinator_mode(st),O.KIND);self.assertTrue(RUN.media_stage(st));self.assertIn(O.KIND,RUN.PRIVATE_GATE_READ_MODES);self.assertIn(O.KIND,gateset.ROUTES)
        with self.assertRaises(APP.Held):APP.verify_data_graph({'stages':[st]})
        self.assertEqual(policy.POLICY['human'][O.REVIEW],'reviewer')
        c=SimpleNamespace(m=object(),project={},id='x')
        with patch.object(MA,'active',side_effect=MA.Refused('missing')),patch.object(HA,'require_read_scope') as old:
            with self.assertRaises(PC.Hold):O.authorized(c,{'parts':'p'})
            old.assert_not_called()
        with patch.object(MA,'active',return_value=O.KIND) as active,patch.object(HA,'require_read_scope',side_effect=HA.Hold('missing original producer')):
            with self.assertRaises(PC.Hold):CL.authorization(None,None,id='cal')
            self.assertIn(O.KIND,active.call_args.args)
if __name__=='__main__':unittest.main()
