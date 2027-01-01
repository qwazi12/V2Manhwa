"""Pure metadata/numeric arrays only. No media source, codec or real keys."""
import sys,copy,unittest
from pathlib import Path
from fractions import Fraction
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'gates'),str(R/'regress')]
import run
import numpy as np
from film import ordinary_prop_master as M
from regress import mux_worker as X
from f_prop_layer_scope import pin

def fixture(rate=24,local=False):
    _,motion,shots,request,candidate,*_=X.fixture()
    C=M.PC.digest(['candidate',rate]);refs={k:pin(v,k) for k,v in dict(M.VISUAL_ROLES,**(M.LOCAL if local else M.PROCEDURAL)).items()}
    candidate.update(kind=M.PP.CANDIDATE,format=M.PP.RULES,authority='ACTUAL_ISOLATED_PROP_CANDIDATE_NOT_VISUAL_OR_RELEASE',request=refs['request'])
    visual=dict(format=M.B.RULES,kind=M.B.RENDERED,authority=M.B.VISUAL_AUTHORITY,visual_profile='ordinary-prop',visual_only=True,audio_verified=False,final_decoded_master_verified=False,production_release=False,source_grant_sha256='c'*64,inputs={M.PP.CANDIDATE:refs['candidate'],'motion':refs['motion'],'renderrequest':refs['request']},visuals={str(rate):refs['clip']})
    pcm=np.arange(8000,dtype='<i2').reshape(4000,2)%91;pcm=pcm.astype('<i2');sound=dict(local=local,report=refs['report'],mix=refs['mix'],plan=refs['plan'],pcm_sha256=M.W.sha(pcm.tobytes()),samples_per_channel=4000,seconds_exact=[1,12])
    return rate,refs,visual,candidate,request,motion,shots,sound,pcm

def decoded(x):
    *a,pcm=x;d=M.build_intent(*a);r=d['rate'][0];rows=x[3]['rates'][str(r)];w,h=d['size'];N=d['samples_per_channel']
    v=dict(codec_type='video',codec_name='h264',pix_fmt='gbrp',width=w,height=h,avg_frame_rate=f'{r}/1',r_frame_rate=f'{r}/1',start_pts=0,time_base='1/24000',duration_ts=len(rows)*24000//r)
    au=dict(codec_type='audio',codec_name='pcm_s16le',sample_rate='48000',channels=2,time_base='1/48000',start_pts=0,duration_ts=N)
    vp=[dict(media_type='video',pts=n*24000//r,best_effort_timestamp=n*24000//r,duration=24000//r) for n,_ in enumerate(rows)]
    vh=[(Fraction(n,r),Fraction(1,r),w*h*3,z['decoded_bgr_sha256']) for n,z in enumerate(rows)]
    ap=[dict(media_type='audio',pts=n,best_effort_timestamp=n,nb_samples=min(1000,N-n)) for n in range(0,N,1000)]
    return d,rows,[v,au],vp,vh,ap,pcm.copy(),pcm.copy(),dict(sha256='d'*64,bytes=100)
class T(unittest.TestCase):
    def test_all_rates_and_both_sound_profiles(self):
        for r in (24,48,60):
            for local in (False,True):
                x=fixture(r,local);d=M.build_intent(*x[:-1]);self.assertFalse(d['production_release']);self.assertFalse(d['audio_verified']);self.assertEqual(d['samples_per_channel'],4000)
                z=M.decoded_scope(*decoded(x),local_voice=dict(slots=[],original=None) if local else None);self.assertEqual(z['samples_per_channel'],4000);self.assertTrue(z['exact_sync'])
                cmd=M.command(d,'/tmp/private/source.mov','/tmp/private/source.wav','/tmp/private/master.mov','/usr/bin/false')
                self.assertEqual(cmd[cmd.index('-c:v')+1],'copy');self.assertFalse(any(q in cmd for q in ('-shortest','-r','-ar','-t','-af','-vf')))
    def test_native_prepare_two_source_clocks(self):
        # Exercise the actual coordinator prepare path; no live signer,
        # codec, image/audio read or qualified runtime. Mock explicit external
        # approval and I/O boundaries only. Native clock/roster, source role
        # typing and sound-master metadata are independently rederived.
        from contextlib import ExitStack
        from types import SimpleNamespace
        from regress.f_semantic_on_record import case
        from grey3d.motion3_clock import MotionClock
        from render import ordinary_prop_visual_story_review as SR
        for k,rate,local in ((0,24,False),(1,48,True)):
            with self.subTest(k=k,rate=rate,local=local):
                source,shots,q,native,_=case(k,rate);native['samples']=[dict(i=i) for i in range(native['samples_n'])];C=MotionClock.from_motion(native)
                q['size']=[320,180];q['rates']={r:case(k,int(r))[2]['rates'][r] for r in ('24','48','60')}
                roles=dict(M.VISUAL_ROLES,**(M.LOCAL if local else M.PROCEDURAL))
                refs={name:dict(pin(kind,name),sha256=M.PC.digest([source['plan_sha256'],name])) for name,kind in roles.items()}
                parents={'visual':['candidate','request','motion','clip'],'clip':['candidate','motion','shots']}
                rec={name:(None,dict(ref,draft=False,parents=[refs[x] for x in parents.get(name,[])])) for name,ref in refs.items()}
                source_grant={'fixture':source['plan_sha256']}
                visual=dict(format=M.B.RULES,kind=M.B.RENDERED,authority=M.B.VISUAL_AUTHORITY,visual_profile='ordinary-prop',visual_only=True,audio_verified=False,final_decoded_master_verified=False,production_release=False,source_grant_sha256=M.PC.digest(source_grant),inputs={M.PP.CANDIDATE:refs['candidate'],'motion':refs['motion'],'renderrequest':refs['request']},visuals={str(rate):refs['clip']})
                candidate=dict(kind=M.PP.CANDIDATE,format=M.PP.RULES,authority='ACTUAL_ISOLATED_PROP_CANDIDATE_NOT_VISUAL_OR_RELEASE',request=refs['request'],size=q['size'],rates={})
                for r,z in q['rates'].items():
                    hz=int(r);candidate['rates'][r]=[dict(f,time=[Fraction(f['n'],hz).numerator,Fraction(f['n'],hz).denominator],t_ns=f['n']*10**9//hz,width=320,height=180,path=f'{r}/f{f["n"]}.png',image_sha256=M.PC.digest([k,r,f,'image']),decoded_bgr_sha256=M.PC.digest([k,r,f,'RGB'])) for f in z['frames']]
                sound_ref=lambda i:dict(id=i,version=refs[i]['version'],fingerprint=refs[i]['fp'],sha256=refs[i]['sha256'])
                ns=int(C.duration*48000);seconds=[C.duration.numerator,C.duration.denominator]
                clock=dict(sample_rate=48000,channels=2,samples_per_channel=ns,rates=[24,48,60]);pcm=dict(pcm_sha256=dict(mix='a'*64))
                report=dict(stems=dict(mix=dict(sha256=refs['mix']['sha256'],pcm_sha256='a'*64)))
                plan=dict(format='sound-plan-2',motion=dict(sha256=refs['motion']['sha256']),seconds_exact=seconds,sample_rate=48000)
                if local:
                    lin=dict(roles=dict(motion=sound_ref('motion'),shots=sound_ref('shots'),sound_plan=sound_ref('plan')))
                    report.update(clock=clock,evidence=pcm,source_lineage=lin)
                    master=dict(format=M.LS.FORMATS['sound_master'],mode=M.LS.MODE,authority='EXACT_APPROVED_LOCAL_SOURCE_PCM_MASTER_INTERNAL_ONLY',clock=clock,pcm=pcm,source_lineage=lin,roles=dict(report=sound_ref('report'),mix=sound_ref('mix')))
                else:
                    master=dict(format=M.OM.SM.FORMAT,version=M.OM.SM.VERSION,authority='EXACT_EXISTING_SOUND_MASTER_INPUT_ONLY_NO_FILM_OR_RELEASE',clock=dict(clock,seconds_exact=seconds),pcm=pcm,roles=dict(report=sound_ref('report'),mix=sound_ref('mix'),motion=sound_ref('motion'),shots=sound_ref('shots'),sound_plan=sound_ref('plan')))
                docs=dict(visual=visual,candidate=candidate,request=q,motion=native,shots=shots,sound_master=master,report=report,plan=plan)
                ctx=SimpleNamespace(project={'stages':[]});manifest=SimpleNamespace(d={'source':source_grant},source_ok=lambda:True,_all_upstream=lambda i:{'motion','shots','plan','report','mix'})
                o=M.declaration(M.INTENT,'master-intent',rate)
                with ExitStack() as st:
                    for mod,fn in ((M.MA,'active'),(M.PC,'approved'),(M.HA,'require_read_scope'),(M.B,'live_gate'),(M.B,'sequence_guard'),(SR,'guard_id'),(M.MW,'live_master')):
                        st.enter_context(patch.object(mod,fn,return_value=None))
                    st.enter_context(patch.object(M.RPV,'jd',side_effect=lambda _,i:docs[i]))
                    d,g,got=M.prepare(ctx,manifest,rec,list(rec),[],o,M.INTENT)
                    self.assertEqual((d['samples_per_channel'],d['seconds_exact'],d['rate']),(ns,seconds,[rate,1]))
                    self.assertIs(got,candidate);self.assertFalse(d['production_release'])
                    master['clock']=dict(master['clock'],samples_per_channel=ns-1)
                    with self.assertRaises(ValueError):M.prepare(ctx,manifest,rec,list(rec),[],o,M.INTENT)
    def test_source_role_faults(self):
        for how in ('clip','candidate','legacy','role','sound','sample','unapproved'):
            x=fixture();a=list(x[:-1])
            if how=='clip':a[2]['visuals']['24']=dict(a[2]['visuals']['24'],id='foreign')
            elif how=='candidate':a[3]['request']=dict(a[3]['request'],id='foreign')
            elif how=='legacy':a[2]['format']='rendered-2'
            elif how=='role':a[1]['mix']['kind']=M.LOCAL['mix']
            elif how=='sound':a[7]['report']=dict(a[7]['report'],id='foreign')
            elif how=='sample':a[7]['samples_per_channel']+=1
            else:a[2]['production_release']=True
            with self.assertRaises(ValueError,msg=how):M.build_intent(*a)
    def test_wrong_actual_decode_video_audio_sync(self):
        for how in ('extra-stream','rgb','missing-frame','pts','audio-late','audio-gap','pcm','source','clip','duration','audio-rate','rotated'):
            a=list(decoded(fixture(48)))
            if how=='extra-stream':a[2].append(dict(codec_type='data'))
            elif how=='rgb':a[4][1]=(*a[4][1][:3],'f'*64)
            elif how=='missing-frame':a[4].pop()
            elif how=='pts':a[3][1]['pts']+=1
            elif how=='audio-late':a[5][0]['pts']=10
            elif how=='audio-gap':a[5][1]['pts']+=1
            elif how=='pcm':a[6][100,0]+=1
            elif how=='source':a[7][100,0]+=1
            elif how=='clip':a[6][1:4,0]=32767
            elif how=='duration':a[0]['seconds_exact']=[1,11]
            elif how=='audio-rate':a[2][1]['sample_rate']='44100'
            else:a[2][0]['tags']={'rotate':'90'}
            with self.assertRaises(ValueError,msg=how):M.decoded_scope(*a)
    def test_wrong_local_narration_or_scope_refused(self):
        a=decoded(fixture(local=True))
        with self.assertRaises(M.PC.Hold):M.decoded_scope(*a)
        with self.assertRaises(ValueError):M.decoded_scope(*a,local_voice=dict(slots=[dict(kind='narration',samples=[0,1])],original=np.zeros((4000,2),dtype='<i2')))
    def test_distinct_role_contract(self):
        for mode in M.MODES:
            for snd in (M.LOCAL,M.PROCEDURAL):
                kinds=set(M.VISUAL_ROLES.values())|set(snd.values())|({M.INTENT} if mode!=M.INTENT else set())|({M.MASTER} if mode==M.DECODED else set())
                rec={k:(None,dict(kind=k)) for k in kinds};self.assertIn('visual',M.roles(rec,list(rec),mode))
                rec.pop(M.B.RENDERED)
                with self.assertRaises(ValueError):M.roles(rec,list(rec),mode)
    def test_exact_declared_audio_worker_sibling_guard(self):
        for local in (False,True):
            role=M.LOCAL if local else M.PROCEDURAL
            outs=[{'id':i,'kind':role['mix'] if i in ('mix','effects','voice') else role['report'] if i=='r' else 'soundtrack'} for i in ('r','mix','effects','voice',*(() if local else ('descriptor',)))]
            rec={o['id']:(None,dict(kind=o['kind'],draft=False)) for o in outs}
            g={'report':'r','mix':'mix'};guards=[o['id'] for o in outs if o['id'] not in ('r','mix')]
            M.sound_sibling_guards({'stages':[{'makes':outs}]},rec,g,guards)
            with self.assertRaises(ValueError):M.sound_sibling_guards({'stages':[{'makes':outs}]},rec,g,guards[:-1])
            rec['foreign']=(None,dict(kind=role['mix'],draft=False))
            with self.assertRaises(ValueError):M.sound_sibling_guards({'stages':[{'makes':outs}]},rec,g,guards[:-1]+['foreign'])
    def test_no_private_media_or_codec_without_authority(self):
        self.assertFalse(M.QUALIFIED)
        with patch.object(M.CW,'selected_tree',side_effect=AssertionError('source bytes touched')),patch.object(M.VV,'isolated',side_effect=AssertionError('codec launched')):
            for mode in M.MODES:
                with self.assertRaises(ValueError):M.stage(None,None,None,[],[],None,{},mode=mode)
                with self.assertRaises(ValueError):M.stage(None,None,None,[],[],None,{},mode=mode,approved_media=True)
if __name__=='__main__':unittest.main()
