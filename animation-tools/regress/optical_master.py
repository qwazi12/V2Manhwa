"""Optical master pure metadata and actual no-scope refusal; no codecs/files."""
import sys,unittest,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress'),str(ROOT/'film')]
from film import optical_master as O
from finish import production_cels as PC
from studio import media_authority as MA
from regress.optical_review import make
from regress.native_raster_plan import pin

def fixture():
    r,rows,sem,s,e,d,a,q,F,shots,review,qual,parts=make()
    ad=O.OR.admitted_descriptor(24,a,q,F,shots,s,e,review,qual,parts);ar=pin('admission',O.OR.ADMISSION);master=pin('master','sound-master')
    motion=pin('motion','motion');snd=dict(local=False,report=pin('report','sound-worker-report'),plan=pin('sound-plan','sound-plan'),mix=pin('mix','sound-worker-pcm'),pcm_sha256='a'*64)
    args=[24,ar,master,ad,a[0],a[3],a[1],motion,snd]
    return args

class T(unittest.TestCase):
    def test_intent_and_command(self):
        a=fixture();d=O.make_intent(*a);self.assertFalse(d['release_authority']);self.assertEqual(d['frames_n'],len(a[3]['frames']));self.assertEqual(d['samples_per_channel'],a[3]['samples_per_channel'])
        argv=O.command(d,Path('/tmp/future-frames'),Path('/tmp/future-mix.wav'),Path('/tmp/future-master.mov'),'/tmp/ffmpeg')
        self.assertEqual(argv[1:],['-nostdin','-v','error','-n','-framerate','24','-start_number','0','-i','/tmp/future-frames/f%d.png','-i','/tmp/future-mix.wav','-map','0:v:0','-map','1:a:0','-map_metadata','-1','-map_chapters','-1','-c:v','libx264rgb','-crf','0','-preset','medium','-pix_fmt','rgb24','-fps_mode','passthrough','-video_track_timescale','24000','-c:a','pcm_s16le','-f','mov','/tmp/future-master.mov'])
        self.assertNotEqual(d['format'],O.MX.FORMAT);self.assertFalse(O.MX.format_ok(d))
    def test_foreign_roles(self):
        a=fixture()
        for idx,value in [(0,48),(1,pin('legacy','bloodshot-render-candidate')),(5,pin('wrong',O.Q.EXECUTION)),(2,pin('wrong','data'))]:
            v=copy.deepcopy(a);v[idx]=value
            with self.assertRaises(PC.Invalid):O.make_intent(*v)
        with self.assertRaises(PC.Invalid):O.typed_roles(['final-mux-intent',O.OR.ADMISSION,'sound-master'],O.MASTER)
    def test_sound_role_binding(self):
        ad=fixture()[3]
        for local in (False,True):
            master_kind=O.LS.KINDS['sound_master'] if local else 'sound-master';report_kind=O.LS.KINDS['sound_report'] if local else 'sound-worker-report';mix_kind=O.LS.KINDS['mix'] if local else 'sound-worker-pcm'
            roles={i:k for i,k in [('m',master_kind),('report',report_kind),('mix',mix_kind),('motion','motion'),('shots','shot-plan'),('plan','sound-plan')]}
            rec={i:(None,dict(pin(i,k),draft=False)) for i,k in roles.items()}
            refs={i:dict(id=i,version=rec[i][1]['version'],fingerprint=rec[i][1]['fp'],sha256=rec[i][1]['sha256']) for i in roles}
            clock=dict(sample_rate=48000,channels=2,samples_per_channel=ad['samples_per_channel'],rates=[24,48,60]);pcm=dict(pcm_sha256=dict(mix='a'*64))
            report=dict(stems=dict(mix=dict(sha256=refs['mix']['sha256'],pcm_sha256='a'*64)))
            plan=dict(format='sound-plan-2',motion=dict(sha256=refs['motion']['sha256']),seconds_exact=ad['seconds_exact'],sample_rate=48000)
            if local:
                lin=dict(roles=dict(motion=refs['motion'],shots=refs['shots'],sound_plan=refs['plan']))
                report.update(clock=clock,evidence=pcm,source_lineage=lin)
                master=dict(format=O.LS.FORMATS['sound_master'],mode=O.LS.MODE,authority='EXACT_APPROVED_LOCAL_SOURCE_PCM_MASTER_INTERNAL_ONLY',clock=clock,pcm=pcm,source_lineage=lin,roles=dict(report=refs['report'],mix=refs['mix']))
            else:
                master=dict(format=O.SM.FORMAT,version=O.SM.VERSION,authority='EXACT_EXISTING_SOUND_MASTER_INPUT_ONLY_NO_FILM_OR_RELEASE',clock=dict(clock,seconds_exact=ad['seconds_exact']),pcm=pcm,roles=dict(report=refs['report'],mix=refs['mix'],motion=refs['motion'],shots=refs['shots'],sound_plan=refs['plan']))
            docs={'m':master,'report':report,'plan':plan}
            with patch.object(O.RPV,'jd',side_effect=lambda _,i:docs[i]):
                self.assertEqual(O.sound_scope(rec,'m',ad,'motion','shots')['mix'],'mix')
                with self.assertRaises(PC.Invalid):O.sound_scope(rec,'m',ad,'other','shots')
    def test_actual_prepare_two_native_source_cases(self):
        # Exercise both coordinator modes through exact typed source/clock
        # checks. Approved media, actual PNG/PCM and producer gate boundaries
        # are mocked with inert metadata/arrays; no file or codec operation.
        from contextlib import ExitStack
        from types import SimpleNamespace
        from fractions import Fraction
        from regress.f_semantic_on_record import case
        from grey3d.motion3_clock import MotionClock
        import numpy as np
        for k,rate,local in ((0,24,False),(1,48,True)):
            with self.subTest(k=k,rate=rate,local=local):
                source,shots,q,native,_=case(k,rate)
                native['samples']=[dict(i=i) for i in range(native['samples_n'])]
                C=MotionClock.from_motion(native);N=int(C.duration*48000);seconds=[C.duration.numerator,C.duration.denominator]
                q['size']=[16,16];q['rates']={r:case(k,int(r))[2]['rates'][r] for r in ('24','48','60')}
                K={'ad':O.OR.ADMISSION,'request':'renderrequest','exec':O.Q.EXECUTION,'shots':'shot-plan','motion':'motion','plan':'sound-plan','sm':O.LS.KINDS['sound_master'] if local else 'sound-master','report':O.LS.KINDS['sound_report'] if local else 'sound-worker-report','mix':O.LS.KINDS['mix'] if local else 'sound-worker-pcm','intent':O.INTENT}
                refs={i:dict(pin(i,kind),sha256=O.B.digest([source['plan_sha256'],i])) for i,kind in K.items()}
                raw=b'inert source mix bytes not audio';refs['mix']['sha256']=O.P.sha(raw)
                parent={'ad':['request','exec','shots'],'intent':['ad','sm']}
                rec={i:(Path('/inert')/i/'receipt.json',dict(ref,draft=False,parents=[refs[x] for x in parent.get(i,[])])) for i,ref in refs.items()}
                q['inputs']={'movement':refs['motion']}
                # Numerical pixels are entirely synthetic, never encoded.
                image=np.zeros((16,16,3),dtype=np.uint8);image[:,:,0]=k
                src=b'inert pixel payload';pcm='a'*64
                with patch.object(O.MA,'active'):
                    rgba=O.OP.rgba_digest(image,O.INTENT)
                clock,expected=O.FIN.clock_records(native,shots,q,rate)
                rows=[dict(n=n,i=i,shot=sid,path=f'{rate}/f{n}.png',image_sha256=O.P.sha(src),bytes=len(src),decoded_bgr_sha256=O.RW.sha(image.tobytes()),decoded_rgba_sha256=rgba) for n,i,sid in expected]
                ad=dict(format=O.OR.ADMISSION+'-1',authority='APPROVED_OPTICAL_FLATTENED_INPUT_ONLY',release_authority=False,rate=[rate,1],request=refs['request'],execution=refs['exec'],shots=refs['shots'],size=q['size'],frames=rows,frames_n=len(rows),seconds_exact=seconds,samples_per_channel=N)
                rr=lambda i:dict(id=i,version=refs[i]['version'],fingerprint=refs[i]['fp'],sha256=refs[i]['sha256'])
                sc=dict(sample_rate=48000,channels=2,samples_per_channel=N,rates=[24,48,60]);E=dict(pcm_sha256=dict(mix=pcm));report=dict(stems=dict(mix=dict(sha256=refs['mix']['sha256'],pcm_sha256=pcm)))
                if local:
                    lin=dict(roles=dict(motion=rr('motion'),shots=rr('shots'),sound_plan=rr('plan')))
                    report.update(clock=sc,evidence=E,source_lineage=lin)
                    sm=dict(format=O.LS.FORMATS['sound_master'],mode=O.LS.MODE,authority='EXACT_APPROVED_LOCAL_SOURCE_PCM_MASTER_INTERNAL_ONLY',clock=sc,pcm=E,source_lineage=lin,roles=dict(report=rr('report'),mix=rr('mix')))
                else:
                    sm=dict(format=O.SM.FORMAT,version=O.SM.VERSION,authority='EXACT_EXISTING_SOUND_MASTER_INPUT_ONLY_NO_FILM_OR_RELEASE',clock=dict(sc,seconds_exact=seconds),pcm=E,roles=dict(report=rr('report'),mix=rr('mix'),motion=rr('motion'),shots=rr('shots'),sound_plan=rr('plan')))
                docs=dict(ad=ad,request=q,shots=shots,motion=native,sm=sm,report=report,plan=dict(format='sound-plan-2',motion=dict(sha256=refs['motion']['sha256']),seconds_exact=seconds,sample_rate=48000))
                live=SimpleNamespace(_all_upstream=lambda i:{'motion','shots','report','mix','plan'})
                ctx=SimpleNamespace()
                outputs=[dict(id='intent',kind=O.INTENT,path=f'optical-master-intents/{rate}/intent.json',fps=rate),dict(id='film',kind='film',path=f'optical-masters/{rate}/master.mov',fps=rate)]
                specs=[(O.INTENT,['ad','sm'],outputs[0]),(O.MASTER,['intent','ad','sm'],outputs[1])]
                project={'stages':[dict(makes=[o],run=['{py}','film/optical_master.py',mode],inputs=ids) for mode,ids,o in specs]}
                with ExitStack() as st:
                    for mod,fn,kw in ((O.MA,'active',{}),(O.MA,'require',{}),(O.CW,'selected_tree',{'return_value':(live,ctx,rec)}),(O.CW,'snapshot_same',{}),(O.PC,'approved',{}),(O.Q.D,'verified_request',{'return_value':(q,{'movement':native})}),(O.RPV,'jd',{'side_effect':lambda _,i:docs[i]}),(O.MX,'live_master',{}),(Path,'iterdir',{'return_value':[Path(f'f{x["n"]}.png') for x in rows]}),(O.MX,'safe_path',{'side_effect':lambda b,p:b/p}),(O.RW,'read_png',{'return_value':(src,image)}),(O.FIN,'pcm_wav',{'return_value':(range(N),pcm)}),(O.P,'safe_bytes',{'return_value':raw})):
                        st.enter_context(patch.object(mod,fn,**kw))
                    for mode,ids,o in specs:
                        actual=O.prepare(live,ROOT,project,ids,[],o,mode)
                        self.assertEqual(actual[2]['rate'],[rate,1]);self.assertEqual(actual[2]['samples_per_channel'],N)
                        self.assertFalse(actual[2]['release_authority']);docs['intent']=actual[2]
                    # Missing/moved selected frame/PCM authority must refuse.
                    sm['clock']=dict(sm['clock'],samples_per_channel=N-1)
                    with self.assertRaises(ValueError):O.prepare(live,ROOT,project,specs[0][1],[],specs[0][2],O.INTENT)
    def test_no_scope(self):
        from studio import run as R,department_graph as D,studio_app as APP,policy as P,registry as REG,lineage as L
        for mode in (O.INTENT,O.MASTER):
            worker,_,os=D.declaration(mode,'result',dict(output_id='result',fps=24));s=dict(id='result',inputs=['ad','sound'] if mode==O.INTENT else ['intent','ad','sound'],run=['{py}',worker,mode],makes=os)
            self.assertEqual(R.coordinator_mode(s),mode);self.assertEqual(MA.roster({'stages':[s]},['result'],R.coordinator_mode,R.MEDIA_MODES)[0]['mode'],mode)
            with self.assertRaises(ValueError):APP.verify_data_graph({'stages':[s]})
            with self.assertRaises(ValueError):R.coordinator_mode(dict(s,diagnostic=True))
            with patch.object(O.CW,'selected_tree') as tree,patch.object(O.subprocess,'Popen') as pop:
                with self.assertRaises(MA.Refused):R.coordinator_call(mode,None,{'stages':[s]},s['inputs'],[],None,declared=os[0],approved_media=True)
                tree.assert_not_called();pop.assert_not_called()
        from studio import lineage as L
        s=dict(id='m',run=['{py}',O.__file__.split('/animation-tools/')[1],O.MASTER],inputs=['intent','ad','sound'],makes=[dict(id='m',kind='film',fps=24,path='optical-masters/24/master.mov')])
        o=s['makes'][0];refs=[dict(id=i,kind=k) for i,k in zip(s['inputs'],[O.INTENT,O.OR.ADMISSION,'sound-master'])]
        e=dict(format=O.RULES,authority='OPTICAL_MASTER_ACTUAL_DECODE_NOT_PLAYBACK_OR_RELEASE',intent=refs[0],admission=refs[1],sound_master=refs[2],output=dict(sha256='a'*64,bytes=10),command_sha256='b'*64,input_sha256='c'*64,decode_findings=[dict(rule='FIN-'+r,verdict='PASS' if r!='05' else 'NEEDS REVIEW') for r in ('02','03','04','05')],release_authority=False)
        w=dict(format=O.RULES,mode=O.MASTER,output=o|e['output'],selected=refs,execution_receipt=e,production_eligible=False,authority=e['authority'])
        f={o['path']:e['output']};self.assertTrue(L.optical_master_matches(s,w,f));self.assertFalse(L.optical_master_matches(s,dict(w,selected=refs[:-1]),f))
        self.assertEqual(P.POLICY['gates']['film']['playback'],'owner-playback-2')
        self.assertTrue(all(k in P.POLICY['gates']['film'] for k in ('sequence','shot','final-decoded','timeline')))
        for r in O.REGISTRY:self.assertFalse(REG.checker_problem(r))
    def test_final_dispatch_no_media(self):
        from types import SimpleNamespace
        c=SimpleNamespace(id='f',m=SimpleNamespace(d={'artifacts':{'f':{'parents':[{'id':'i'}]},'i':{'kind':O.INTENT}}}))
        with patch.object(O,'final_gate',return_value=['typed optical']) as g:self.assertEqual(O.FIN.gate(c),['typed optical']);g.assert_called_once()
if __name__=='__main__':unittest.main()
