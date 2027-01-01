"""Data-only controls for independent actual frame mouth evidence. No media."""
import sys, unittest,copy
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from finish import mouth_frame_proof as P,production_cels as PC,performance_exposure as PE
from studio import media_authority as MA
from assets import historical_character_archive as HA
from motion import worker as W

class Tests(unittest.TestCase):
    def scope(self):
        return dict(frame_image={'sha256':'a'*64},actor='a',event='e',head='head.a',view='front',expression='neutral',samples=[0,2000],phone={'viseme':'AA'},expected_marks={'left_corner':[10,20],'right_corner':[20,20],'upper_lip':[15,18],'lower_lip':[15,22]},canvas=[40,40])
    def obs(self,s):
        return dict(scope_sha256=W.sha(W.canon(s)),source_image_sha256=s['frame_image']['sha256'],head=s['head'],actor=s['actor'],event=s['event'],sample_interval=s['samples'],viseme=s['phone']['viseme'],view=s['view'],expression=s['expression'],observed_marks=copy.deepcopy(s['expected_marks']),verdict='PASS',observed='Independent reviewer records the actual mouth on the identified picture; numerical fixture only.')
    def test_scoped_landmarks(self):
        s=self.scope();o=self.obs(s);o['observed_marks']['upper_lip']=[15.5,18]
        self.assertEqual(P.evidence(s,o)['upper_lip'],.5)
    def test_wrong_phone_actor_frame_and_marks(self):
        s=self.scope()
        for key,value in [('actor','b'),('viseme','B'),('source_image_sha256','b'*64),('sample_interval',[2000,4000]),('observed_marks',{'left_corner':[2,2]}),('scope_sha256','c'*64)]:
            o=self.obs(s);o[key]=value
            with self.assertRaises(ValueError):P.evidence(s,o)
        o=self.obs(s);o['observed_marks']['lower_lip']=[28,30]
        with self.assertRaises(ValueError):P.evidence(s,o)
        o=self.obs(s);o['verdict']='UNKNOWN'
        with self.assertRaises(PC.Hold):P.evidence(s,o)
    def test_phone_exact_interval_only(self):
        e={'actor':'a','shot':'s','event':'e','phones':[dict(samples=[0,2000],viseme='AA')]}
        d={'treatment':{'mode':'diegetic_dialogue'},'events':[e],'tracks':{'e':[]}}
        self.assertEqual(P.phone(d,'a','s',[0,2000])[1]['viseme'],'AA')
        for interval in ([-1,2000],[1000,3000],[2000,4000]):
            with self.assertRaises(PC.Hold):P.phone(d,'a','s',interval)
        e['phones']=[dict(samples=[0,1000],viseme='AA'),dict(samples=[1000,2000],viseme='B')]
        with self.assertRaises(PC.Hold):P.phone(d,'a','s',[0,2000])
        d['treatment']['mode']='narrator_only'
        with self.assertRaises(PC.Hold):P.phone(d,'a','s',[0,1000])
    def test_visible_support_and_declaration(self):
        s=self.scope();o=self.obs(s);mask=np.ones((40,40),bool)
        self.assertEqual(P.evidence(s,o,mask)['upper_lip'],0)
        mask[18,15]=False
        with self.assertRaises(PC.Hold):P.evidence(s,o,mask)
        d=dict(id='proof',kind=P.KIND,path=P.KIND+'.json',fps=60,shot='s',frames=[0,1])
        self.assertEqual(P.declaration(d),d)
        for bad in ({**d,'fps':30},{**d,'frames':[0,2]},{**d,'path':'other.json'}):
            with self.assertRaises(ValueError):P.declaration(bad)
    def test_actual_projection_with_explicit_mock_pose(self):
        cal=dict(actor='a',viseme='AA',expression='neutral',view='front',view_yaw=0,role='mouth:front:neutral:AA',landmarks={k:{'head_local_m':v} for k,v in zip(P.MARKS,([-.1,0,0],[.1,0,0],[0,.04,0],[0,-.04,0]))})
        e=dict(actor='a',shot='s',event='e',action='act',source={'quote':'hi'},phones=[dict(samples=[0,2000],viseme='AA')])
        speech=dict(treatment={'mode':'diegetic_dialogue'},events=[e],tracks={'e':[dict(i=0,actor='a',sample=0,phone=e['phones'][0],viseme='AA')]})
        M=[[100,0,50,0],[0,100,50,0],[0,0,1,0]]
        pose=dict(root={},local={},joints={'head':[0,0,2]})
        sk=SimpleNamespace(character='a',fk_local=lambda *_,**kw:({'head':np.array([0.,0.,2.])},{'head':np.eye(3)}))
        camera={'samples':{'s':[dict(i=0,matrix=M,eye_m=[0,0,4])]}}
        frame=dict(i=0,frame=0,fps=[24,1],shot='s',projection={'matrix':M},image={'width':100,'height':100,'sha256':'a'*64},expected={'parts':[dict(actor='a',name='head',side='C',id='head.a',state='visible')]},observed={'parts':[dict(id='head.a',visible={'path':'dummy','sha256':'b'*64})]})
        with patch.object(P,'clock',return_value=(object(),[0,2000])),patch.object(PE,'transitions',return_value=(SimpleNamespace(order=[]),[],1)),patch.object(PE,'_sample_state',return_value={'present':True,'expression_role':'neutral','transitions':[]}):
            want=P.expected({'opening':{'people':{'a':{}}}},{'samples':[dict(i=0,actors={'a':pose})]},camera,sk,cal,speech,frame)
            self.assertEqual(want['expected_marks']['left_corner'],[45.,50.])
            with self.assertRaises(PC.Hold):P.expected({'opening':{'people':{'a':{}}}},{'samples':[dict(i=0,actors={'a':pose})]},camera,sk,{**cal,'view_yaw':90},speech,frame)
    def test_actual_held_candidate_selection_and_source_span_all_rates(self):
        from render import native_layer_provenance as NL
        for rate,actor in [(24,'clerk'),(48,'teacher'),(60,'sailor')]:
            with self.subTest(rate=rate):
                # Clock step 10/5/4, actual drawing held from tick 0. The
                # inert NL snapshot represents its existing verified output;
                # exercise real role/frame binding and source replay, no media.
                i=240//rate;motion={'format':'motion-3','hz':[240,1],'samples_n':241,'samples':[dict(i=n,actors={actor:{}}) for n in range(241)]}
                roles={'frame':'f','motion':'m','camera':'c'};A={k:dict(kind=t,sha256=k*64) for k,t in [('m','motion'),('c','camera'),('p','picture-plan'),('l','bloodshotlayers'),('x','bloodshot-render-candidate')]};A['f']={'parents':[dict(id=k) for k in A]}
                m=SimpleNamespace(d={'artifacts':A});rec={k:(Path(k),a) for k,a in A.items()};im={'sha256':'a'*64}
                f=dict(frame=1,i=i,shot='s',fps=[rate,1],image=im,bound_to={'plan':'p'*64,'layers':[]},observed={'parts':[]})
                sc=dict(n=1,i=i,shot='s',rate=str(rate),candidate_image=im,drawn={actor:0},layers=[])
                with patch.object(NL,'live_scope',return_value={(str(rate),1):sc}):
                    self.assertEqual(P.actual_drawn(None,m,rec,roles,f,motion,actor),0)
                    sc['drawn'][actor]=True
                    with self.assertRaises(ValueError):P.actual_drawn(None,m,rec,roles,f,motion,actor)
                    sc['drawn'][actor]=0;sc['candidate_image']={'sha256':'b'*64}
                    with self.assertRaises(ValueError):P.actual_drawn(None,m,rec,roles,f,motion,actor)
                C,_=P.clock(motion,f);end=i*200
                p=dict(samples=[0,2*end],viseme='AA');e=dict(actor=actor,shot='s',event='e',phones=[p]);speech={'tracks':{'e':[dict(i=n,actor=actor,viseme='AA',sample=n*200,phone=p) for n in range(i+1)]}}
                P.held_phone_span(C,speech,e,p,0,i)
                # Same viseme at both source ticks, but a distinct phone
                # hidden between sample ticks (50 PCM samples) in held art.
                e['phones']=[dict(samples=[0,50],viseme='AA'),dict(samples=[50,100],viseme='B'),dict(samples=[100,2*end],viseme='AA')]
                with self.assertRaises(PC.Hold):P.held_phone_span(C,speech,e,p,0,i)
                e['phones']=[dict(samples=[0,50],viseme='AA'),dict(samples=[100,2*end],viseme='AA')]
                with self.assertRaises(PC.Hold):P.held_phone_span(C,speech,e,p,0,i)
                e['phones']=[p];speech['tracks']['e'][1]['viseme']='B'
                with self.assertRaises(PC.Hold):P.held_phone_span(C,speech,e,p,0,i)

    def test_hold_intermediate_expression_not_equal_endpoints(self):
        for rate in (24,48,60):
            i=240//rate;actor='speaker';cal=dict(actor=actor,viseme='AA',expression='neutral',view='front',view_yaw=0,role='mouth:front:neutral:AA',landmarks={k:{'head_local_m':v} for k,v in zip(P.MARKS,([-.1,0,0],[.1,0,0],[0,.04,0],[0,-.04,0]))})
            M=[[100,0,50,0],[0,100,50,0],[0,0,1,0]];pose=dict(root={},local={},joints={'head':[0,0,2]});sk=SimpleNamespace(character=actor,fk_local=lambda *_,**kw:({'head':np.array([0.,0.,2.])},{'head':np.eye(3)}))
            motion={'format':'motion-3','hz':[240,1],'samples_n':241,'samples':[dict(i=n,actors={actor:pose}) for n in range(241)]};camera={'samples':{'s':[dict(i=i,matrix=M,eye_m=[0,0,4])]}}
            frame=dict(i=i,frame=1,fps=[rate,1],shot='s',projection={'matrix':M},image={'width':100,'height':100,'sha256':'a'*64},expected={'parts':[dict(actor=actor,name='head',side='C',id='head.a',state='visible')]},observed={'parts':[dict(id='head.a',visible={'sha256':'b'*64})]})
            p=dict(samples=[0,48000],viseme='AA');e=dict(actor=actor,shot='s',event='e',action='act',source={'quote':'hi'},phones=[p]);speech={'treatment':{'mode':'diegetic_dialogue'},'events':[e],'tracks':{'e':[dict(i=n,actor=actor,sample=n*200,phone=p,viseme='AA') for n in range(i+1)]}}
            def state(_,n,trans):return {'present':True,'expression_role':'fear' if n==1 else 'neutral','transitions':[]}
            with patch.object(PE,'transitions',return_value=(SimpleNamespace(order=[]),[],1)),patch.object(PE,'_sample_state',side_effect=state):
                # The physical frame tick alone would pass; current actual
                # held drawing from tick zero crosses a changed expression.
                self.assertEqual(P.expected({'opening':{'people':{actor:{}}}},motion,camera,sk,cal,speech,frame)['expression'],'neutral')
                with self.assertRaisesRegex(PC.Hold,'different source expression'):P.expected({'opening':{'people':{actor:{}}}},motion,camera,sk,cal,speech,frame,drawn_i=0)
    def test_independent_raw_packet_excludes_expected_fields(self):
        s=self.scope();s.update(shot='s',frame=0,i=0,fps=[24,1])
        r=dict(image_sha256='a'*64,head=s['head'],actor='a',shot='s',frame=0,i=0,fps=[24,1],viseme='AA',view='front',expression='neutral',landmarks=copy.deepcopy(s['expected_marks']),method='INDEPENDENT_PICTURE_LANDMARK_MEASUREMENT_WITHOUT_PREDICTED_MARKS',observed='Independent picture-only raw observation fixture.')
        row=dict(rule=P.REVIEW,verdict='PASS',observed=r['observed'],observation=r)
        self.assertEqual(P.evidence(s,P.raw_review(s,{'evidence':[row]}))['upper_lip'],0)
        with self.assertRaises(PC.Hold):P.raw_review(s,{'evidence':[row,row]})
        r['expected_marks']=s['expected_marks']
        with self.assertRaises(ValueError):P.raw_review(s,{'evidence':[row]})
    def test_selected_current_no_draft(self):
        A={str(i):dict(kind=k,draft=False) for i,k in enumerate(P.ROLE)}
        m=SimpleNamespace(d={'artifacts':A});ids=list(A)
        self.assertEqual(set(P.direct(m,ids)),set(P.ROLE.values()))
        for wrong in (ids[:-1],ids+[ids[0]]):
            with self.assertRaises(ValueError):P.direct(m,wrong)
        A[ids[0]]['draft']=True
        with self.assertRaises(ValueError):P.direct(m,ids)
    def test_no_scope_before_original_or_byte_read(self):
        c=SimpleNamespace(m=object(),project={},id='proof')
        with patch.object(MA,'active',side_effect=MA.Refused('missing')),patch.object(HA,'require_read_scope') as old:
            with self.assertRaises(PC.Hold):P.authorized(c,{'frame':'frame'})
            old.assert_not_called()
        with patch.object(MA,'active',return_value=P.KIND),patch.object(HA,'require_read_scope',side_effect=HA.Hold('missing')):
            with self.assertRaises(PC.Hold):P.authorized(c,{'frame':'frame'})
if __name__=='__main__':unittest.main()
