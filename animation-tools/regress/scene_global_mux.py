"""Whole-source AV mux metadata and independent numeric decode controls only.
The pixel/PCM digests are inert synthetic values, never actual media evidence.
"""
import copy,sys,unittest
from pathlib import Path
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from film import scene_global_mux as M
from regress.scene_global_audio_production import fixture as audio_fixture,pin
def fixture(k,spoken,rate,recurring=False):
    # Native canonical original source fixture with independently distinct
    # actors/locations for both positive contexts. Repeated Nia is a real
    # required state-transition HOLD, never an invented positive state.
    if k==0 and not recurring:
        from unittest.mock import patch
        from regress import global_narrator_production as GN
        from regress.source_scene_sound_join import reading,story,entity,event
        text='In a stone corridor, Nia walks. In a wood hall, Sol walks.'
        rows=[dict(entity('p1',1,'a stone corridor','place','corridor'),traits=['stone']),entity('a1',1,'Nia','person','Nia'),event('w1',1,'walks','walk','a1',places=[['in','p1']]),dict(entity('p2',2,'a wood hall','place','hall'),traits=['wood']),entity('a2',2,'Sol','person','Sol'),event('w2',2,'walks','walk','a2',places=[['in','p2']])]
        with patch.object(GN,'source',return_value=(story.text_source(text,'typed story'),reading(text,rows))):x=audio_fixture(k,spoken)
    else:x=audio_fixture(k,spoken)
    a=M.A.source_scope(*x);src,rd=x[:2];sa=M.A.SA.compile(src,rd);j=M.A.J.compile(src,rd,sa);join=M.A.JOIN.compile(src,rd,sa,j)
    refs={key:pin(key,kind) for key,kind in M.BASE.items()}
    v={k:a[k] for k in ('source','reading','source_event','join_sha256','global_native_range','global_samples')}
    v.update(format=M.V_ADMISSION+'-2',authority='EXACT_CURRENT_LOCAL_VISUAL_SOURCE_ASSEMBLY_ADMISSION_ONLY',canvas=[1280,720],source_work=pin('work','typed-scene-local-metric-work-orders'),assembly_sha256=sa['assembly_sha256'],actual_video_written=False,whole_video_decoded=False,whole_visual_reviewed=False,audio_verified=False,production_release=False,scenes=[],rates={},cut_review=[])
    for s in a['scenes']:
        lo,hi=s['global_native_range'];step=240//rate;start,stop=lo//step,hi//step;hashes=[M.dsha([k,s['scene'],t]) for t in range(lo,hi,step)]
        v['scenes'].append({key:s[key] for key in ('scene','location','source_units','source_events','global_native_range','global_samples')}|dict(roles=dict(plan=s['ordinary_plan'],motion=s['native_motion'],camera=pin('camera'+s['scene'],'camera'),rendered=pin('rendered'+s['scene'],'rendered')),rates={str(rate):dict(source_frames=[0,stop-start],destination_frames=[start,stop],native_step=step,global_native_range=[lo,hi],frame_count=stop-start,ordered_bgr_sha256=hashes,frame_roster_sha256=M.dsha(hashes))}))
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
    state=dict(format=M.STATE+'-2',metric_work=v['source_work'],source=v['source'],reading=v['reading'],source_event=v['source_event'],assembly_sha256=v['assembly_sha256'],global_native_range=v['global_native_range'],production_release=False,global_physical_world=None,actual_global_transport_verified=False,actual_diegetic_elapsed_verified=False,status='HOLD_EXACT_LOCAL_PHYSICAL_OR_SOURCE_TRANSITION_PROOF' if recurring else 'CURRENT_LOCAL_PHYSICAL_AND_GLOBAL_EDITORIAL_SCOPE_ONLY',holds=[{'transition':{'status':'HOLD_INDEPENDENT_SOURCE_TRANSITION_CAUSAL_STATE_AND_ELAPSED_EVIDENCE'}}] if recurring else [],source_identity_transitions=[{'status':'HOLD_INDEPENDENT_SOURCE_TRANSITION_CAUSAL_STATE_AND_ELAPSED_EVIDENCE'}] if recurring else [],recurring_location_transitions=[],scenes=[],editorial_cuts=[])
    for s in v['scenes']:state['scenes'].append({k:s[k] for k in ('scene','location','source_units','source_events')}|dict(global_editorial_i=s['global_native_range'],roles=s['roles'],join=pin('state-'+s['scene'],'approved-native-state-join'),local_review_debts=[],production_release=False,global_physical_world=None,global_transport_verified=False))
    for z in join['cuts']:state['editorial_cuts'].append(dict(from_scene=z['from_scene'],to_scene=z['to_scene'],global_editorial_tick=z['native_tick'],physical_elapsed=None,physical_transport=None,shared_metric_world=None,authority='EXACT_EDITORIAL_ORDER_ONLY'))
    state['transition_work']=dict(format='source-recurrence-review-work-1',**{k:state[k] for k in ('source','reading','source_event','assembly_sha256')},rows=[dict(transition=t,hold_reasons=['EXACT_EXPLICIT_ADJACENT_SOURCE_EVENT_ELAPSED_EVIDENCE_MISSING_OR_AMBIGUOUS']) for t in state['source_identity_transitions']],local_debts=[],actual_global_transport_verified=False,actual_diegetic_elapsed_verified=False,production_release=False)
    return [rate,refs,v,vm,vr,state,a,am]
class Tests(unittest.TestCase):
    def test_two_sources_all_rates(self):
        for k in (0,1):
            for spoken in (False,True):
                for rate in (24,48,60):
                    x=fixture(k,spoken,rate);d=M.scope(*x);self.assertEqual(d['frames_n'],d['global_native_range'][1]//(240//rate));self.assertEqual(d['samples_per_channel'],x[6]['global_samples'][1]);self.assertFalse(d['production_release'])
                    self.assertEqual(bool(d['original_narrator']),spoken)
                    for f in ('visual-v1','chapter-origin','chapter-master-origin','chapter-audio-origin','state-v1','source','motion','plan','missing','order','wrong-rate','visual-clip','no-visual-master','no-visual-review','review-count','state-debt','state-role','state-transfer','pcm','narrator','no-listening','cut','frame'):
                        z=copy.deepcopy(x);v,vm,vr,state,a,am=z[2:]
                        if f=='visual-v1':v['format']=M.V_ADMISSION+'-1'
                        elif f=='chapter-origin':v['origin']='canonical-chapter-panels'
                        elif f=='chapter-master-origin':vm['chapter_scope_sha256']='a'*64
                        elif f=='chapter-audio-origin':a['origin']='canonical-chapter-panels'
                        elif f=='state-v1':state['format']=M.STATE+'-1'
                        elif f=='source':a['source_event']='foreign'
                        elif f=='motion':a['scenes'][0]['native_motion']={**a['scenes'][0]['native_motion'],'sha256':'f'*64}
                        elif f=='plan':a['scenes'][0]['ordinary_plan']={**a['scenes'][0]['ordinary_plan'],'id':'foreign'}
                        elif f=='missing':v['scenes'].pop()
                        elif f=='order':a['scenes'].reverse()
                        elif f=='wrong-rate':vm['rate']=[120,1]
                        elif f=='visual-clip':vm['clip']={**vm['clip'],'id':'foreign'}
                        elif f=='no-visual-master':vm['format']=M.V_ADMISSION+'-1'
                        elif f=='no-visual-review':vr['format']=M.V_MASTER+'-1'
                        elif f=='review-count':vr['reviewed_units']-=1
                        elif f=='state-debt':state['holds']=[{'debt':'missing independent world proof'}]
                        elif f=='state-role':state['scenes'][0]['roles']={**state['scenes'][0]['roles'],'motion':{**state['scenes'][0]['roles']['motion'],'id':'other'}}
                        elif f=='state-transfer':state['editorial_cuts'][0]['physical_elapsed']=0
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
    def test_known_recurring_state_hold(self):
        self.assertRaises(M.PC.Hold,M.scope,*fixture(0,False,24,recurring=True))
    def test_no_scope(self):
        from types import SimpleNamespace as NS
        from unittest.mock import patch
        for mode in M.MODES:
            with patch.object(M.TREE,'selected_tree',side_effect=AssertionError('private source access')) as tree,patch.object(M.PC,'exact',side_effect=AssertionError('private source access')) as exact,patch.object(M,'qualify',side_effect=AssertionError('runtime called before signed scope')) as qual,patch.object(M,'decode',side_effect=AssertionError('actual codec')) as dec:
                c=NS(m=NS(d={'artifacts':{'x':dict(kind=mode,draft=False,version=1,sha256='a'*64,fp='b'*64,parents=[],guard_parents=[])}}),id='x',project={},root=None)
                self.assertEqual(M.gate(c)[0]['verdict'],'NEEDS REVIEW')
                self.assertRaises(ValueError,M.stage,c.m,None,{},[],[],None,M.declaration(mode,'x',24),mode=mode,approved_media=True)
                for x in (tree,exact,qual,dec):x.assert_not_called()
    def test_state_recurrence_v2_documentary_evidence_only(self):
        from tempfile import TemporaryDirectory
        from world import source_recurrence_review as RR
        from regress import source_recurrence_review as Q
        # Actual original source recurrence, native numeric state work. The
        # real fixture has local review debt and can never be admitted.
        with TemporaryDirectory() as t:
            for i in (0,1):
                h=Path(t)/str(i);h.mkdir();text,src,rd=Q.source(i);state=Q.G.scope(*Q.fixture(h,text,src,rd))
                evidence=dict(event='inert-shape-only',by='test-only',key_id='fixture-only',evidence_sha256='a'*64)
                self.assertRaises(M.PC.Hold,M.state_review_scope,state,evidence)
                # Isolated schema control only: remove the fixture debt to
                # test the later documentary reviewer contract. This does NOT
                # supply current SGSA independent witness or actual approval.
                q=copy.deepcopy(state)
                for scene in q['scenes']:scene['local_review_debts']=[]
                q['transition_work']=RR.source_work(q,src,rd);q['holds']=[dict(transition=x) for x in q['source_identity_transitions']+q['recurring_location_transitions']]
                self.assertRaises(M.PC.Hold,M.state_review_scope,q,None)
                w=M.state_review_scope(q,evidence);self.assertEqual(w['work_sha256'],M.dsha(q['transition_work']))
                self.assertEqual(w['authority'],'INDEPENDENT_REVIEWED_SOURCE_ELAPSED_HARD_CUT_IDENTITY_ONLY_NO_PHYSICAL_TRANSFER')
                for f in ('old','debt','unknown','omission','transport','foreign-source','invented-location'):
                    b=copy.deepcopy(q);r=b['transition_work']['rows'][0]
                    if f=='old':b['format']=M.STATE+'-1'
                    elif f=='debt':b['scenes'][0]['local_review_debts']=['missing actual native physical review']
                    elif f=='unknown':r['hold_reasons']=['unsupported recurrence state']
                    elif f=='omission':b['transition_work']['rows']=[]
                    elif f=='transport':r['actual_transport']=[0,1]
                    elif f=='foreign-source':b['transition_work']['source_event']='foreign'
                    else:r['role']='location'
                    self.assertRaises((ValueError,M.PC.Hold),M.state_review_scope,b,evidence)
    def test_dg_visual_successor_actual_extend(self):
        from tempfile import TemporaryDirectory
        from studio import run as RUN,department_graph as DG,role_output as RO
        from film import scene_global_visual_admission as V,scene_global_visual_master as VM,scene_global_visual_review as VR
        # Static declared metadata only; predecessor declarations do not certify actual art.
        with TemporaryDirectory() as t:
            for case,n in (('one',10),('two',19)):
                seeds=[dict(id='seed'+str(i),kind='data',path='seed/'+str(i)+'.json') for i in range(n)]
                base=dict(id='metadata',department='source',run=['{py}','studio/source_normalization.py','fixture'],makes=seeds)
                av=dict(id='admit',department='final',run=['{py}',V.WORKER,V.MODE],makes=[V.declaration('admit')],needs=['metadata'],inputs=[x['id'] for x in seeds])
                def local(i,r):
                    name='local'+str(i)
                    return dict(id=name,department='final',run=['{py}','film/visual_video.py','visual-video'],makes=[dict(id=name,kind='video',path=RO.scoped(name,f'visual-{r}.mov'),fps=r)],needs=['metadata'],inputs=[x['id'] for x in seeds[:3]])
                clips=[local(i,24) for i in range(1 if n==10 else 2)]
                project=dict(name='fixture-'+case,stages=[base,av,*clips])
                needs=['admit']+[x['id'] for x in clips]
                req=lambda i,m,ns,r=24:dict(id=i,mode=m,needs=ns,inputs=ns,params={'output_id':i,'fps':r})
                orders=[req('global-clip',VM.CLIP,needs),req('global-master',VM.MASTER,['admit','global-clip']),req('global-review',VR.MODE,['admit','global-clip','global-master'])]
                d=DG.extend(project,orders,Path(t))['project']
                self.assertEqual([RUN.coordinator_mode(x) for x in d['stages'][-3:]],[VM.CLIP,VM.MASTER,VR.MODE])
                self.assertEqual(len(project['stages']),2+len(clips))
                self.assertRaises(ValueError,DG.extend,project,[req('global-clip',VM.CLIP,needs,48)],Path(t))
                bad=copy.deepcopy(project);bad['stages'][-1]['diagnostic']=True
                self.assertRaises(ValueError,DG.extend,bad,[orders[0]],Path(t))
    def test_route_private_and_receipt(self):
        from studio import run as RUN,department_graph as DG,policy as PL,studio_app as APP
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        import gateset as GS
        for chapter in (False,True):
            for r in (24,48,60):
                for mode in M.MODES:
                    o=M.declaration(mode,'av',r);kinds=[M.CHAPTER_STATE if chapter and k==M.STATE else k for k in M.BASE.values()]+list(M.MODES[:M.MODES.index(mode)])
                    ids=['r'+str(i) for i in range(len(kinds))]
                    st=dict(id='av',run=['{py}',M.WORKER,mode],makes=[o],inputs=ids)
                    self.assertEqual(RUN.coordinator_mode(st),mode);self.assertTrue(RUN.media_stage(st))
                    self.assertEqual(DG.declaration(mode,'av',{'output_id':'av','fps':r})[2],[o])
                    g=next(iter(PL.POLICY['gates'][mode]));self.assertIs(GS.ROUTES[mode][g][0],M.gate)
                    self.assertRaises(APP.Held,APP.verify_data_graph,{'stages':[st]})
                    self.assertEqual(M.MA.roster({'stages':[st]},['av'],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],mode)
                    for bad in (dict(st,diagnostic=True),dict(st,guard_inputs=['foreign']),dict(st,inputs=ids[:-1]),dict(st,makes=[dict(o,path='foreign.json')])):
                        self.assertRaises(ValueError,RUN.coordinator_mode,bad)
                    S=sorted([pin(i,k) for i,k in zip(ids,kinds)],key=lambda x:x['id']);H=[pin('src:'+M.WORKER,'code')];art={x['id']:dict(x,draft=False) for x in S+H}
                    identity={'sha256':'a'*64,'bytes':10};files={o['path']:identity}
                    w=dict(format=M.rules(mode),mode=mode,authority='EXACT_PRIVATE_GLOBAL_AV_CANDIDATE_NOT_RELEASE' if mode==M.OUTPUT else 'EXACT_GLOBAL_AV_SCOPE_NO_RELEASE',output=dict(o,**identity),selected=S,guards=H,production_release=False)
                    if mode==M.OUTPUT:w['measurement']=dict(identity=identity,rate=[r,1],exact_av_sync=True,frames_n=r,samples_per_channel=48000,authority='ACTUAL_DECODED_GLOBAL_AV_NUMERICAL_EQUALITY_ONLY_NO_FINAL_PLAYBACK_OR_RELEASE',**{x:'b'*64 for x in ('ordered_bgr_sha256','video_pts_sha256','audio_pts_sha256','framehash_sha256','pcm_sha256')})
                    self.assertTrue(M.receipt_matches(st,w,files,S,H,art))
                    self.assertFalse(M.receipt_matches(st,dict(w,production_release=True),files,S,H,art))
                    self.assertFalse(M.receipt_matches(st,w,files,S,H,dict(art,**{S[0]['id']:dict(art[S[0]['id']],draft=True)})))
        with TemporaryDirectory() as t:
            import json
            p=Path(t)/'project.json';p.write_text(json.dumps({'stages':[st]}))
            with patch.object(RUN,'load',side_effect=AssertionError('private source read')) as read:
                self.assertEqual(RUN.run(p,quiet=True,approved_media=False)[1],3);read.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
