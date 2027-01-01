"""Numerical and inert metadata controls only, no actual images or approvals."""
import copy,sys,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'gates'),str(R/'regress')]
import run
from render import ordinary_prop_actor_semantics as A
from f_prop_layer_scope import pin
import f_face_hand_proof as Face
import f_body_topology as Body

def fixture(actor):
    m=dict(format='motion-3',hz=[240,1],samples_n=21,samples=[dict(i=i,actors={actor:{}}) for i in range(21)])
    c=dict(rates={});cp=pin(A.PP.CANDIDATE,'candidate-'+actor);op=pin(A.OPA.ALL,'prop-'+actor);rows=[]
    for r in (24,48,60):
        c['rates'][str(r)]=[]
        for n,i in enumerate(range(0,20,240//r)):
            z=dict(n=n,i=i,shot='s',image_sha256=A.PC.digest([actor,r,n]));c['rates'][str(r)].append(z)
            d=dict(format=A.RULES,kind=A.FRAME,candidate=cp,prop_complete=op,production_release=False,clock=dict(fps=[r,1],i=i,frame=n,shot='s'),image=dict(sha256=z['image_sha256']),actors=[dict(actor=actor)],body=dict(raw_picture_sha256=z['image_sha256'],findings=[],sockets={actor+':shoulder':dict(state='visible',residual=[0,0],radius=6.)}),mouths=[],speech_mode='narrator_only')
            rows.append((pin(A.FRAME,'frame-'+str(r)+'-'+str(n)),d))
    speech=dict(treatment=dict(mode='narrator_only',events=[]),events=[],tracks={})
    return m,c,cp,op,rows,speech
class T(unittest.TestCase):
    def test_unrelated_cast_and_exact_sequence(self):
        for n in ('clerk','sailor'):
            d=A.sequence_data(*fixture(n));self.assertEqual(d['required'],11);self.assertEqual(d['comparable_socket_transitions'],8);self.assertEqual(d['speech']['covered'],0)
    def test_foreign_frame_actor_source_and_seam(self):
        for change in ('missing','duplicate','source','actor','image','body','jump','narrator-lips'):
            a=fixture('pilot');p=a[4]
            if change=='missing':p.pop()
            elif change=='duplicate':p.append(p[0])
            elif change=='source':p[0][1]['candidate']=dict(p[0][1]['candidate'],id='foreign')
            elif change=='actor':p[0][1]['actors'][0]['actor']='other'
            elif change=='image':p[0][1]['image']['sha256']='a'*64
            elif change=='body':p[0][1]['body']['findings']=[dict(verdict='FAIL')]
            elif change=='jump':p[1][1]['body']['sockets']['pilot:shoulder']['residual']=[12,0]
            else:p[0][1]['mouths']=[dict(scope={})]
            with self.assertRaises((ValueError,A.PC.Hold),msg=change):A.sequence_data(*a)
    def test_actual_body_raw_side_identity_and_extra_limbs(self):
        h='a'*64;clock=dict(fps=[24,1],shot='s',frame=0,i=0);scope=dict(actor='crew',pack=dict(sha256=h))
        d=dict(image=dict(sha256=h),clock=clock,associated={'crew.Lshin':dict(region='anonymous-r',runs=[[0,3]])})
        f=dict(expected=dict(parts=[dict(id='crew.Lshin',actor='crew',name='Lshin',side='L')]))
        raw=dict(actor='crew',asset_pack_sha256=h,image_sha256=h,clock=clock,visible_parts=[dict(id='crew.Lshin',name='Lshin',side='L',region='anonymous-r',visible_pixels=3)],extra_parts=[],identity='OBSERVED_MATCH',method='INDEPENDENT_ACTUAL_BODY_GROUP_NO_RENDERER_LABELS_OR_PROJECTED_MARKS',observed='Numerical no-media independent-review fixture fields only.')
        self.assertTrue(A.body_observation(d,f,scope,raw))
        for mut in (lambda r:r.update(asset_pack_sha256='b'*64),lambda r:r['visible_parts'][0].update(side='R'),lambda r:r['visible_parts'][0].update(region='foreign'),lambda r:r.update(extra_parts=['arm']),lambda r:r.update(visible_parts=[]),lambda r:r['visible_parts'][0].update(visible_pixels=2)):
            x=copy.deepcopy(raw);mut(x)
            with self.assertRaises(ValueError):A.body_observation(d,f,scope,x)
    def test_detached_body_and_wrong_face_eye_hand_side(self):
        b=Body.Tests();a,z,o=b.arrays();self.assertEqual(A.BT.local_contact([14.5,15],6,a,z,a,z,a,z,o,states=('visible','visible'))['state'],'visible')
        det=a.copy();det[:,14]=False
        self.assertEqual(A.BT.local_contact([14.5,15],6,det,z,a,z,a,z,o,states=('visible','visible'))['state'],'fail')
        f=Face.Tests();s=f.scope();x=f.raw(s);self.assertTrue(A.FH.raw_actor(s,x))
        for mut in (lambda z:z['hands'][0].update(side='R'),lambda z:z['hands'][0].update(count=6),lambda z:z['face'].update(eye_marks={'L':[5,5],'R':[7,5]}),lambda z:z['face'].update(expression='fear')):
            y=copy.deepcopy(x);mut(y)
            with self.assertRaises(ValueError):A.FH.raw_actor(s,y)
    def test_independent_whole_prop_contact_not_static_alias(self):
        from types import SimpleNamespace
        proof=pin(A.OPA.PROOF,'proof');acq=pin(A.OPA.ACQ,'acq');clock=dict(rate='48',n=1,i=5,shot='s');contact=dict(id='grip',mode='grip',a=dict(actor='a',part='Lhand'),b=dict(object='box',surface='box-face'))
        h=dict(mode='attached',actor='a',hand='Lhand',contact='grip',held_drawn_i=0,hold=None);u=dict(logical='prop.box',scope_sha256='a'*64,scope=dict(prop='box',faces=['box-face'],held_contact=h));r=dict(frames=[dict(clock=clock,props=[u])])
        z=np.zeros((8,8),bool);z[1,1:4]=True;runs=A.PV.mask_runs(z)
        obs=dict(mode='attached',actor='a',side='L',receiver=None,state='OBSERVED',contact_pixels=[9],other_runs=runs);ind=dict(scope_sha256='a'*64,proof=proof,acquisition=acq,answer=dict(contact=obs),measured=dict(contact_pixels=[9]))
        sc=dict(rate='48',n=1,i=5,shot='s',drawn={'a':0},nonactors={'prop.box':dict(kind='whole-prop',independent=ind)})
        comp=dict(units=[dict(clock=clock,logical='prop.box',proof=proof,scope_sha256='a'*64)],force_proof=pin('native-prop-contact-force','force'),holds=[],force_coverage=[dict(rate='48',n=1,prop='box',actor_force_owed=True)])
        f=SimpleNamespace(vis={'a.Lhand':z,'prop.box':z},whole={'prop.box':z},ordinary={'prop.box':dict(verdict='PASS',measured_colour=True)})
        self.assertEqual(A.whole_grip(contact,f,sc,r,comp),'prop.box')
        for fault in ('side','surface','contact','proof','force','reviewed-hand'):
            q=copy.deepcopy(contact);s=copy.deepcopy(sc);rr=copy.deepcopy(r);co=copy.deepcopy(comp);ff=copy.deepcopy(f)
            if fault=='side':q['a']['part']='Rhand'
            elif fault=='surface':q['b']['surface']='foreign'
            elif fault=='contact':rr['frames'][0]['props'][0]['scope']['held_contact']['contact']='foreign'
            elif fault=='proof':s['nonactors']['prop.box']['independent']['proof']['id']='foreign'
            elif fault=='force':co['force_coverage'][0]['actor_force_owed']=False
            else:ff.vis['a.Lhand']=np.roll(z,4,axis=0)
            with self.assertRaises((ValueError,A.PC.Hold),msg=fault):A.whole_grip(q,ff,s,rr,co)
    def test_wordless_no_narration_and_spoken_exact_source(self):
        word=dict(format='audio-intent-1',narration='wordless');spoken=dict(word,narration='spoken')
        none=dict(mode='no_source_speech',events=[]);silent=dict(mode='silent_source',events=[dict(event='talk')]);narr=dict(mode='narrator_only',events=[]);dia=dict(mode='diegetic_dialogue',events=[])
        self.assertEqual(A.speech_disposition(none,word,False),('no_source_speech',False))
        self.assertEqual(A.speech_disposition(silent,word,False),('silent_source',False))
        for t in (none,narr,dia):self.assertEqual(A.speech_disposition(t,spoken,True),(t['mode'],True))
        for t,i,n in ((none,word,True),(none,spoken,False),(silent,spoken,True),(narr,word,False),(dia,word,False)):
            with self.assertRaises(ValueError):A.speech_disposition(t,i,n)
        for mode in ('no_source_speech','silent_source'):
            m,c,cp,op,rows,_=fixture('quiet')
            for _,d in rows:d['speech_mode']=mode
            speech=dict(treatment=dict(mode=mode,events=[]),events=[],tracks={})
            self.assertEqual(A.sequence_data(m,c,cp,op,rows,speech)['speech']['covered'],0)
            rows[0][1]['mouths']=[dict(scope={})]
            with self.assertRaises(ValueError):A.sequence_data(m,c,cp,op,rows,speech)
    def test_spoken_narration_without_dialogue_still_reviewed(self):
        p=dict(format='plan-2');t=dict(mode='no_source_speech',events=[]);intent=dict(format='audio-intent-1',narration='spoken');ids={'plan-2':'p','narration':'n'}
        with patch.object(A.SP,'treatment',return_value=t),patch.object(A.SP,'reviewed_voice',return_value=(p,dict(witness=dict(review=dict(diegetic=[]))),'timing')) as review:
            z=A.speech_source(None,ids,p,intent);review.assert_called_once_with(None,'p','n');self.assertEqual(z['tracks'],{})
        with patch.object(A.SP,'treatment',return_value=t),patch.object(A.SP,'reviewed_voice',return_value=(p,dict(witness=dict(review=dict(diegetic=['foreign']))),'timing')):
            with self.assertRaises(ValueError):A.speech_source(None,ids,p,intent)
        with patch.object(A.SP,'treatment',return_value=t),patch.object(A.SP,'reviewed_voice',side_effect=AssertionError('wordless narrator accessed')):
            self.assertEqual(A.speech_source(None,{'plan-2':'p'},p,dict(intent,narration='wordless'))['tracks'],{})
        with self.assertRaises(ValueError):A.assert_no_guard_narration({'n':(None,dict(kind='narration'))},['n'],{})
    def test_no_actor_no_raw_review_or_narration_required(self):
        from types import SimpleNamespace
        keys=A.COMMON|{A.B.FRAME};rec={k:(None,dict(kind=k)) for k in keys}
        self.assertEqual(set(A.grouped(rec,list(rec),A.FRAME)),keys)
        d=dict(clock=dict(i=0,frame=0,fps=[24,1],shot="s"),image=dict(sha256="a"*64),body=dict(findings=[]),actors=[],mouths=[]);f=dict(expected=dict(parts=[]));a=dict(associated={})
        with patch('studio.art_terminal_verifier.signed',side_effect=AssertionError('orphan reviewer called')):
            self.assertTrue(A.review_frame(SimpleNamespace(),'frame',d,None,f,a))
    def test_expected_visible_actor_not_erased_by_missing_association(self):
        from types import SimpleNamespace
        d=dict(clock=dict(i=0,frame=0,fps=[24,1],shot='s'),image=dict(sha256='a'*64),body=dict(findings=[]),actors=[dict(actor='visitor',face={'visible':False},hands=[])],mouths=[])
        f=dict(expected=dict(parts=[dict(id='visitor.Lhand',actor='visitor',state='visible')]))
        with patch('studio.art_terminal_verifier.signed',side_effect=AssertionError('missing association must hold first')):
            with self.assertRaisesRegex(A.PC.Hold,'missing independent association'):A.review_frame(SimpleNamespace(),'frame',d,None,f,dict(associated={}))
            f['expected']['parts'][0]['state']='out'
            self.assertTrue(A.review_frame(SimpleNamespace(),'frame',d,None,f,dict(associated={})))
    def test_exact_actor_sequence_guard(self):
        from types import SimpleNamespace
        good=dict(id='sequence',kind=A.SEQUENCE,version=2,fp='a'*64,sha256='b'*64,draft=False)
        ref={k:good[k] for k in ('id','version','fp','sha256')};m=SimpleNamespace(d=dict(artifacts={'sequence':good}));a=dict(parents=[],guard_parents=[ref])
        with patch('gateset.witness_rows',return_value=[dict(rule='OPAS-02',verdict='PASS')]):
            self.assertEqual(A.B.sequence_guard(m,a),'sequence')
            with self.assertRaises(A.PC.Hold):A.B.sequence_guard(m,dict(parents=[],guard_parents=[]))
            with self.assertRaises(ValueError):A.B.sequence_guard(m,dict(parents=[dict(id='sequence')],guard_parents=[]))
            with self.assertRaises(ValueError):A.B.sequence_guard(m,dict(parents=[],guard_parents=[dict(ref,version=1)]))
        with patch('gateset.witness_rows',return_value=[]):
            with self.assertRaises(A.PC.Hold):A.B.sequence_guard(m,a)
    def test_no_actual_review_and_no_private_read(self):
        with patch.object(A.CW,'selected_tree',side_effect=AssertionError('private source read')):
            for mode in A.MODES:
                with self.assertRaises(ValueError):A.stage(None,None,None,[],[],None,{},mode=mode,approved_media=False)
                with self.assertRaises(ValueError):A.stage(None,None,None,[],[],None,{},mode=mode,approved_media=True)
        with patch('studio.art_terminal_verifier.signed',side_effect=ValueError('no reviewer')):
            d=dict(body=dict(findings=[]),actors=[dict(actor='x')]);f=dict(expected=dict(parts=[dict(actor='x',id='x.head')]));a=dict(associated={'x.head':{}})
            with self.assertRaises(A.PC.Hold):A.review_frame(type('M',(),{'d':dict(artifacts={'frame':{}})})(),'frame',d,None,f,a)
if __name__=='__main__':unittest.main()
