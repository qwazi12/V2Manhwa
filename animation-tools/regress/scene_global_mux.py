"""Whole-source AV mux metadata and independent numeric decode controls only.
The pixel/PCM digests are inert synthetic values, never actual media evidence.
"""
import copy,sys,unittest
from pathlib import Path
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from film import scene_global_mux as M
from regress.scene_global_audio_production import fixture as audio_fixture,pin
def fixture(k,spoken,rate):
    x=audio_fixture(k,spoken);a=M.A.source_scope(*x);src,rd=x[:2];sa=M.A.SA.compile(src,rd);j=M.A.J.compile(src,rd,sa);join=M.A.JOIN.compile(src,rd,sa,j)
    refs={key:pin(key,kind) for key,kind in M.BASE.items()}
    v={k:a[k] for k in ('source','reading','source_event','join_sha256','global_native_range','global_samples')}
    v.update(format=M.V_ADMISSION+'-1',authority='EXACT_CURRENT_LOCAL_VISUAL_SOURCE_ASSEMBLY_ADMISSION_ONLY',canvas=[1280,720],source_work=pin('work','typed-scene-local-metric-work-orders'),assembly_sha256=sa['assembly_sha256'],actual_video_written=False,whole_video_decoded=False,whole_visual_reviewed=False,audio_verified=False,production_release=False,scenes=[],rates={},cut_review=[])
    for s in a['scenes']:
        lo,hi=s['global_native_range'];step=240//rate;start,stop=lo//step,hi//step;hashes=[M.dsha([k,s['scene'],t]) for t in range(lo,hi,step)]
        v['scenes'].append({key:s[key] for key in ('scene','location','source_units','source_events','global_native_range','global_samples')}|dict(roles=dict(plan=s['ordinary_plan'],motion=s['native_motion'],rendered=pin('rendered'+s['scene'],'rendered')),rates={str(rate):dict(source_frames=[0,stop-start],destination_frames=[start,stop],native_step=step,global_native_range=[lo,hi],frame_count=stop-start,ordered_bgr_sha256=hashes,frame_roster_sha256=M.dsha(hashes))}))
    for z in join['cuts']:v['cut_review'].append(dict(kind='source-cut',source=z,actual_cross_cut_reviewed=False,per_rate={str(rate):[{'source':z['from_scene']},{'source':z['to_scene']}]},id='cut:'+z['id'],required='INDEPENDENT_VISUAL_BOUNDARY_REVIEW_WITH_EXACT_SOURCE_STATE_NO_INFERRED_TRANSIT'))
    for z in join['recurrences']:v['cut_review'].append(dict(kind='source-recurrence',source=z,actual_cross_cut_reviewed=False,per_rate={str(rate):[]},id='return:'+z['entity'],required='INDEPENDENT_RETURN_IDENTITY_COSTUME_PROP_STATE_AND_GAP_REVIEW'))
    count=a['global_native_range'][1]//(240//rate);N=a['global_samples'][1];duration=Fraction(count,rate)
    v['rates'][str(rate)]=dict(fps=[rate,1],native_step=240//rate,frames=count,ordered_frame_roster_sha256=M.dsha([k,rate,count]),duration=[duration.numerator,duration.denominator])
    pix=M.expected_pixels(v,rate)
    vm={k:v[k] for k in ('source','reading','source_event','join_sha256','global_native_range','global_samples')}
    vm.update(format=M.V_MASTER+'-1',authority='CURRENT_INDEPENDENT_DECODED_VISUAL_MASTER_INPUT_ONLY',admission=refs['visual_admission'],clip=refs['visual_clip'],rate=[rate,1],size=v['canvas'],frames_n=count,frames_sha256=v['rates'][str(rate)]['ordered_frame_roster_sha256'],measurement=dict(clip_identity={'sha256':refs['visual_clip']['sha256'],'bytes':1},ordered_decoded_bgr_sha256=M.dsha(pix),pts_roster_sha256=M.dsha([[i*24000//rate,24000//rate] for i in range(count)]),streams=1,pixel_format='decoded-bgr24',time_base=[1,24000],codec_tools_sha256='a'*64),source_scope_sha256=a['source_scope_sha256'],source_work=v['source_work'],assembly_sha256=v['assembly_sha256'],actual_video_decoded=True,cut_review=v['cut_review'],visual_reviewed=False,audio_verified=False,production_release=False)
    vr={k:v[k] for k in ('source','reading','source_event','join_sha256','global_native_range','global_samples')}
    vr.update(format=M.V_REVIEW+'-1',authority='CURRENT_INDEPENDENT_SOURCE_GLOBAL_VISUAL_REVIEW_ONLY',admission=refs['visual_admission'],clip=refs['visual_clip'],visual_master=refs['visual_master'],source_scope_sha256=a['source_scope_sha256'],source_work=v['source_work'],size=v['canvas'],cut_review_sha256=M.dsha(v['cut_review']),rate=[rate,1],frames_n=count,frames_sha256=vm['frames_sha256'],request_sha256='a'*64,review_sha256='b'*64,unit_roster_sha256='c'*64,review_event='fixture',reviewer='fixture',reviewer_key_id='fixture',reviewed_units=sum((s['rates'][str(rate)]['frame_count']+2*rate-1)//(2*rate) for s in v['scenes'])+len(v['cut_review']),actual_global_visual_reviewed=True,audio_verified=False,production_release=False)
    am={k:a[k] for k in ('source','reading','source_event','source_scope_sha256','join_sha256','global_native_range','global_samples','original_narrator')}
    am.update(format=M.AM.rules(M.AM.MASTER),authority='CURRENT_APPROVED_GLOBAL_SCENE_PCM_AND_INDEPENDENT_LISTENING_ONLY_NO_MUX_OR_RELEASE',admission=refs['audio_admission'],pcm=refs['audio_pcm'],sample_rate=48000,channels=2,rates=[24,48,60],actual_mix_verified=True,production_release=False,scene_clocks=[dict(scene=s['scene'],global_native_range=s['global_native_range'],global_samples=s['global_samples'],effects_master=s['local_effects_master']) for s in a['scenes']],pcm_measurement=dict(raw_sha256=refs['audio_pcm']['sha256'],pcm_sha256='c'*64,channels=2,rate=48000,width=2,samples_per_channel=N,duration=[duration.numerator,duration.denominator]),transition_review=dict(event='test-only',by='fixture',key_id='fixture',evidence_sha256='d'*64),independent_listening=dict(event='test-only-2',by='fixture',key_id='fixture',evidence_sha256='e'*64))
    return [rate,refs,v,vm,vr,a,am]
class Tests(unittest.TestCase):
    def test_two_sources_all_rates(self):
        for k in (0,1):
            for spoken in (False,True):
                for rate in (24,48,60):
                    x=fixture(k,spoken,rate);d=M.scope(*x);self.assertEqual(d['frames_n'],d['global_native_range'][1]//(240//rate));self.assertEqual(d['samples_per_channel'],x[5]['global_samples'][1]);self.assertFalse(d['production_release'])
                    self.assertEqual(bool(d['original_narrator']),spoken)
                    for f in ('source','motion','plan','missing','order','wrong-rate','visual-clip','no-visual-master','no-visual-review','review-count','pcm','narrator','no-listening','cut','frame'):
                        z=copy.deepcopy(x);v,vm,vr,a,am=z[2:]
                        if f=='source':a['source_event']='foreign'
                        elif f=='motion':a['scenes'][0]['native_motion']={**a['scenes'][0]['native_motion'],'sha256':'f'*64}
                        elif f=='plan':a['scenes'][0]['ordinary_plan']={**a['scenes'][0]['ordinary_plan'],'id':'foreign'}
                        elif f=='missing':v['scenes'].pop()
                        elif f=='order':a['scenes'].reverse()
                        elif f=='wrong-rate':vm['rate']=[120,1]
                        elif f=='visual-clip':vm['clip']={**vm['clip'],'id':'foreign'}
                        elif f=='no-visual-master':vm['format']=M.V_ADMISSION+'-1'
                        elif f=='no-visual-review':vr['format']=M.V_MASTER+'-1'
                        elif f=='review-count':vr['reviewed_units']-=1
                        elif f=='pcm':am['pcm_measurement']['samples_per_channel']-=1
                        elif f=='narrator':am['original_narrator']=None if spoken else {'invented':True}
                        elif f=='no-listening':am['independent_listening']={}
                        elif f=='cut':a['cuts'][0]['global_sample']+=1
                        else:v['scenes'][0]['rates'][str(rate)]['ordered_bgr_sha256'][0]='f'*64
                        with self.subTest(f=f):self.assertRaises(ValueError,M.scope,*z)
    def test_numeric_decode(self):
        for k,rate in ((0,24),(1,60)):
            q=fixture(k,False,rate);d=M.scope(*q);v=q[2];N=d['samples_per_channel'];n=d['frames_n'];w,h=d['size'];pix=M.expected_pixels(v,rate)
            streams=[dict(codec_type='video',codec_name='h264',pix_fmt='gbrp',width=w,height=h,avg_frame_rate=str(rate),r_frame_rate=str(rate),start_pts=0,time_base='1/24000',duration_ts=n*24000//rate),dict(codec_type='audio',codec_name='pcm_s16le',sample_rate='48000',channels=2,time_base='1/48000',start_pts=0,duration_ts=N)]
            vp=[dict(media_type='video',pts=i*24000//rate,best_effort_timestamp=i*24000//rate,duration=24000//rate) for i in range(n)]
            vh=[(Fraction(i,rate),Fraction(1,rate),w*h*3,p) for i,p in enumerate(pix)];ap=[dict(media_type='audio',pts=0,best_effort_timestamp=0,nb_samples=N)];identity={'sha256':'f'*64,'bytes':1}
            args=[d,v,streams,vp,vh,ap,d['pcm_sha256'],d['pcm_sha256'],N,identity];measured=M.decoded_scope(*args);self.assertTrue(measured['exact_av_sync']);work=M.actual_review_scope(d,pin('decoded',M.DECODED),pin('mixed',M.OUTPUT),measured);self.assertEqual(work['global_samples'],d['global_samples']);self.assertFalse(work['actual_full_mixed_playback_reviewed'])
            for fault in ('extra','video-pts','audio-pts','rgb','pcm','count'):
                x=copy.deepcopy(args)
                if fault=='extra':x[2].append({'codec_type':'subtitle'})
                elif fault=='video-pts':x[3][1]['pts']+=1
                elif fault=='audio-pts':x[5][0]['pts']=1
                elif fault=='rgb':a,b,c,_=x[4][1];x[4][1]=(a,b,c,'e'*64)
                elif fault=='pcm':x[7]='e'*64
                else:x[8]-=1
                self.assertRaises(ValueError,M.decoded_scope,*x)
            argv=M.command(d,'source.mov','source.wav','master.mov','ffmpeg');self.assertIn('copy',argv);self.assertIn('pcm_s16le',argv);self.assertNotIn('-shortest',argv);self.assertNotIn('-r',argv)
    def test_no_scope(self):
        from types import SimpleNamespace as NS
        from unittest.mock import patch
        for mode in M.MODES:
            with patch.object(M.TREE,'selected_tree',side_effect=AssertionError('private source access')) as tree,patch.object(M.PC,'exact',side_effect=AssertionError('private source access')) as exact,patch.object(M,'qualify',side_effect=AssertionError('runtime called before signed scope')) as qual,patch.object(M,'decode',side_effect=AssertionError('actual codec')) as dec:
                c=NS(m=NS(d={'artifacts':{'x':dict(kind=mode,draft=False,version=1,sha256='a'*64,fp='b'*64,parents=[],guard_parents=[])}}),id='x',project={},root=None)
                self.assertEqual(M.gate(c)[0]['verdict'],'NEEDS REVIEW')
                self.assertRaises(ValueError,M.stage,c.m,None,{},[],[],None,M.declaration(mode,'x',24),mode=mode,approved_media=True)
                for x in (tree,exact,qual,dec):x.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
