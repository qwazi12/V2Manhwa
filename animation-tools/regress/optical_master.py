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
