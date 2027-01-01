"""Independent canonical source/clock final mixed review metadata and actual
numeric decode-contract controls. No audio/video/image creation/reading,
provider calls, real keys/signatures, actual approval or release."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from fractions import Fraction
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from film import scene_global_final_review as R,scene_global_mux as M
from regress.scene_global_mux import fixture as mux_fixture,pin
from regress.scene_global_audio_production import fixture as audio_fixture
def fixture(k,spoken,rate):
    data=mux_fixture(k,spoken,rate)
    d=M.scope(*data)
    # Before exact state-aware mux route is merged, this inert legacy test
    # fixture can model the new shape; never register or claim real proof.
    v=data[2];a=data[-2]
    if k==0 and len(data)==8:
        from regress import global_narrator_production as GN
        from regress.source_scene_sound_join import reading as read_source,story,entity,event
        text='In a stone corridor, Nia walks. In a wood hall, Sol walks.'
        rows=[dict(entity('p1',1,'a stone corridor','place','corridor'),traits=['stone']),entity('a1',1,'Nia','person','Nia'),event('w1',1,'walks','walk','a1',places=[['in','p1']]),dict(entity('p2',2,'a wood hall','place','hall'),traits=['wood']),entity('a2',2,'Sol','person','Sol'),event('w2',2,'walks','walk','a2',places=[['in','p2']])]
        with patch.object(GN,'source',return_value=(story.text_source(text,'typed story'),read_source(text,rows))):x=audio_fixture(k,spoken)
    else:x=audio_fixture(k,spoken)
    source,reading=x[:2];narrator=x[9]
    asm=R.SA.compile(source,reading);jobs=R.J.compile(source,reading,asm);join=R.JOIN.compile(source,reading,asm,jobs);v['clock']=asm['clock']
    state=dict(format=R.STATE.RULES,metric_work=v['source_work'],source=d['source'],reading=d['reading'],source_event=d['source_event'],assembly_sha256=asm['assembly_sha256'],global_native_range=d['global_native_range'],scenes=[dict(scene=q['scene'],location=q['location'],source_units=q['source_units'],source_events=q['source_events'],global_editorial_i=q['global_native_range'],roles=dict(plan=q['ordinary_plan'],motion=q['native_motion'])) for q in d['scenes']],holds=[],global_physical_world=None,actual_global_transport_verified=False,actual_diegetic_elapsed_verified=False,production_release=False,source_identity_transitions=join['recurrences'],recurring_location_transitions=[])
    if len(data)==8:state=data[5]
    if 'state_admission' not in d['roles']:d['roles']['state_admission']=pin('global-state',R.STATE.KIND)
    d['state_admission']=d['roles']['state_admission']
    # Distinct per-rate visual producer pins, exact common source/audio roles.
    for role in ('visual_master','visual_clip','visual_review'):d['roles'][role]=dict(d['roles'][role],id=role+str(rate))
    d['visual_independent_review']=d['roles']['visual_review']
    N=d['samples_per_channel'];F=d['frames_n'];P=M.expected_pixels(v,rate);w,h=d['size']
    streams=[dict(codec_type='video',codec_name='h264',pix_fmt='gbrp',width=w,height=h,avg_frame_rate=str(rate),r_frame_rate=str(rate),start_pts=0,time_base='1/24000',duration_ts=F*24000//rate),dict(codec_type='audio',codec_name='pcm_s16le',sample_rate='48000',channels=2,time_base='1/48000',start_pts=0,duration_ts=N)]
    vp=[dict(media_type='video',pts=i*24000//rate,best_effort_timestamp=i*24000//rate,duration=24000//rate) for i in range(F)];vh=[(Fraction(i,rate),Fraction(1,rate),w*h*3,p) for i,p in enumerate(P)];aps=[dict(media_type='audio',pts=0,best_effort_timestamp=0,nb_samples=N)];op=pin('mixed'+str(rate),M.OUTPUT,R.W.sha(('inert'+str(k)+str(rate)).encode()));meas=M.decoded_scope(d,v,streams,vp,vh,aps,d['pcm_sha256'],d['pcm_sha256'],N,dict(sha256=op['sha256'],bytes=10));ap=pin('admission'+str(rate),M.ADMISSION);dp=pin('decoded'+str(rate),M.DECODED)
    D=dict(format=M.rules(M.DECODED),authority='ACTUAL_INDEPENDENT_GLOBAL_AV_DECODE_TECHNICAL_ONLY',admission=ap,mixed_output=op,**{z:d[z] for z in ('source','reading','source_event','source_scope_sha256','join_sha256','rate','global_samples','global_native_range')},measurement=meas,aggregate_review_scope=dict(scenes=d['scenes'],cuts=d['cut_review'],source_recurrences=d['source_recurrence_review'],original_narrator=d['original_narrator'],state_admission=d['state_admission'],state_recurrence_review=d['state_recurrence_review'],visual_review=d['visual_independent_review'],audio_transition_review=d['audio_transition_review'],audio_listening=d['audio_independent_listening'],actual_full_mixed_playback_reviewed=False),actual_final_aggregate_review=False,production_release=False)
    soundplans=[]
    for i,q in enumerate(a['scenes']):
        N=q['local_samples'][1];e=q['source_events'][0];p=dict(format='sound-plan-2',sample_rate=48000,motion=dict(sha256=q['native_motion']['sha256']),seconds_exact=[Fraction(N,48000).numerator,Fraction(N,48000).denominator],cues=[dict(id=z['id'],cause=z['cause']) for z in q['cues']],unheard=[dict(event=e,reason='Inert explicit event-without-separate-cue fixture')],silences=[],slots=[])
        soundplans.append(dict(scene=q['scene'],pin=pin('sound'+str(i),'sound-plan'),plan=p,motion=dict(events=[dict(id=e,i=[0,10])],contacts=[]),master=q['local_effects_master']))
    return d,D,dp,op,ap,v,a,state,source,reading,narrator,soundplans

def request(data,U):
    d,D,dp,op,ap,v,*_=data
    keys=('source','reading','source_event','source_scope_sha256','join_sha256','roles','state_recurrence_review','size','frames_n','frames_sha256','global_samples','global_native_range','pcm_sha256')
    return dict(format=R.HUMAN_RULE,project='inert',source_work=v['source_work'],admission=ap,decoded=dp,mixed_output=op,rate=d['rate'][0],**{k:d[k] for k in keys},measurement_sha256=R.SEM.sha(D['measurement']),decoded_witness_sha256='a'*64,units=U,excluded_owners=[dict(principal='source-owner',key_id='owner-key')],authority='EXACT_ACTUAL_WHOLE_SOURCE_MIXED_PLAYBACK_REVIEW_WORK_ORDER_ONLY',approved=False,release=False)
class Tests(unittest.TestCase):
    def test_two_source_exact_final_duties(self):
        with tempfile.TemporaryDirectory() as t:
            key=Path(t);(key/'roles.json').write_text(json.dumps({'source-owner':'owner','independent':'reviewer','reviewer-alias':'reviewer'}))
            for k in (0,1):
                for spoken in (False,True):
                    x=fixture(k,spoken,24);U=R.units(*x);d=x[0];seen={z['scope']['kind'] for z in U}
                    self.assertTrue({'mixed-picture-with-sound','mixed-listening','mixed-shot-cut','source-event','source-scene-cut','explicitly-unheard-source-event'}<=seen)
                    self.assertEqual('actual-original-narrator-word' in seen,spoken);self.assertEqual('actual-original-narrator-gap' in seen,spoken);self.assertEqual('explicit-source-wordless' in seen,not spoken)
                    self.assertEqual([i for z in U if z['scope']['kind']=='mixed-picture-with-sound' for i in z['scope']['frame_ids']],list(range(d['frames_n'])))
                    self.assertEqual([i for z in U if z['scope']['kind']=='mixed-listening' for i in z['scope']['frame_ids']],list(range(d['frames_n'])))
                    req=request(x,U);obs=[dict(id=z['id'],scope_sha256=z['scope_sha256'],frames=z['frames'],frame_ids_sha256=z['frame_ids_sha256'],rate=24,examined=True,verdict='PASS',observed='Inert metadata-only response control; no actual mixed playback.',defects=[]) for z in U];E=R.SEM.validate_observations(req,obs)
                    v=dict(by='independent',key_id='inert-reviewer-key',event='fixture',verdict='PASS',evidence=E);m=NS(trust=key,d={'verdicts':[]},verdict=lambda *args:v,_signed=lambda *args,**kw:'')
                    result=R.consume(m,x[2],req) # explicit mocked signature shape only, not actual approval
                    self.assertFalse(result['production_release']);self.assertTrue(result['owner_release_required'])
                    for bad in (dict(v,by='source-owner'),dict(v,key_id='owner-key'),dict(v,evidence=E[:-1]),dict(v,verdict='FAIL'),dict(v,evidence=[dict(E[0],request_sha256='f'*64),*E[1:]])):
                        with patch.object(m,'verdict',return_value=bad):self.assertRaises(ValueError,R.consume,m,x[2],req)
                    for fault in ('missing-cut','state-held','foreign-rate','wrong-pcm','missing-source-event','foreign-scene','missing-sound-plan','fake-voice','wrong-global-clock','wrong-narrator'):
                        z=list(copy.deepcopy(x));d0,D,_,_,_,v0,a0,st,*_=z
                        if fault=='missing-cut':d0['cut_review'].pop()
                        elif fault=='state-held':st['holds']=[{'reason':'unknown state'}]
                        elif fault=='foreign-rate':D['measurement']['rate']=[48,1]
                        elif fault=='wrong-pcm':D['measurement']['pcm_sha256']='f'*64
                        elif fault=='missing-source-event':d0['scenes'][0]['source_events']=[]
                        elif fault=='foreign-scene':st['scenes'][0]['scene']='foreign'
                        elif fault=='missing-sound-plan':z[-1].pop()
                        elif fault=='fake-voice':z[-1][0]['plan']['slots']=[{'id':'foreign'}]
                        elif fault=='wrong-global-clock':D['global_samples'][1]-=1
                        else:z[-2]=None if spoken else {'invented':True}
                        with self.subTest(fault=fault):self.assertRaises(ValueError,R.units,*z)
    def test_all_rate_aggregate_and_missing_review(self):
        with tempfile.TemporaryDirectory() as t:
            key=Path(t);(key/'roles.json').write_text(json.dumps({'independent':'reviewer'}))
            for k in (0,1):
                records=[];v=None
                for rate in R.V.RATES:
                    x=fixture(k,False,rate);U=R.units(*x);req=request(x,U)
                    if v is None:v=copy.deepcopy(x[5])
                    else:v['rates'].update(x[5]['rates'])
                    obs=[dict(id=z['id'],scope_sha256=z['scope_sha256'],frames=z['frames'],frame_ids_sha256=z['frame_ids_sha256'],rate=rate,examined=True,verdict='PASS',observed='Inert numeric metadata fixture response only, no viewing.',defects=[]) for z in U];E=R.SEM.validate_observations(req,obs);z=dict(by='independent',key_id='fixture-only',event='fixture'+str(rate),verdict='PASS',evidence=E);m=NS(trust=key,d={'verdicts':[]},verdict=lambda *args:z,_signed=lambda *args,**kw:'');o=R.consume(m,x[2],req);records.append((pin('review'+str(rate),R.REVIEW),o))
                d=R.complete(v,records);self.assertTrue(d['all_rates_independently_reviewed']);self.assertFalse(d['production_release']);self.assertEqual(set(d['rates']),{'24','48','60'})
                self.assertRaises(ValueError,R.complete,v,records[:-1]);self.assertRaises(ValueError,R.complete,v,[records[0],records[0],records[2]])
                for k0 in ('pcm_sha256','source_scope_sha256','source_event','frames_sha256'):
                    b=copy.deepcopy(records);b[1][1][k0]='f'*64;self.assertRaises(ValueError,R.complete,v,b)
                b=copy.deepcopy(records);b[1][1]['roles']['visual_clip']=b[0][1]['roles']['visual_clip'];self.assertRaises(ValueError,R.complete,v,b)
    def test_actual_route_rates_and_code_only_refusal(self):
        from studio import run as RUN,policy as PL,scene_runtime_receipts as RR,department_graph as DG
        import gateset as GS
        def make(mode,id,rate=None):
            module=M if mode in M.MODES else R
            return dict(id=id,run=['{py}',module.WORKER,mode],makes=[module.declaration(mode,id,rate)],inputs=['i'+str(i) for i in range(len(M.BASE)+M.MODES.index(mode) if module is M else 3)])
        branches=[]
        allst=[]
        for rate in (24,48,60):
            prev=[make(mode,mode+str(rate),rate) for mode in M.MODES]
            st=make(R.REVIEW,'review'+str(rate),rate);st['needs']=[p['id'] for p in prev];st['inputs']=list(st['needs'])
            self.assertTrue(RUN.global_final_playback_inputs(st,prev,st['inputs']))
            neg=copy.deepcopy(prev);neg[-1]=make(M.DECODED,neg[-1]['id'],48 if rate!=48 else 60)
            self.assertRaises(ValueError,RUN.global_final_playback_inputs,st,neg,st['inputs'])
            neg=copy.deepcopy(prev);neg[-1]['diagnostic']=True
            self.assertRaises(ValueError,RUN.global_final_playback_inputs,st,neg,st['inputs'])
            branches.append(st);allst+=prev+[st]
        st=make(R.COMPLETE,'final');st['needs']=[p['id'] for p in branches];st['inputs']=list(st['needs'])
        self.assertTrue(RUN.global_final_playback_inputs(st,allst,st['inputs']))
        neg=copy.deepcopy(branches);neg[-1]=make(R.REVIEW,neg[-1]['id'],24)
        self.assertRaises(ValueError,RUN.global_final_playback_inputs,st,neg,st['inputs'])
        for z in branches+[st]:
            mode=z['run'][2];gate='global-final-playback-review' if mode==R.REVIEW else 'global-final-playback-complete'
            self.assertEqual(RUN.coordinator_mode(z),mode);self.assertIn(mode,RUN.CODE_GUARD_MODES);self.assertIn(mode,RUN.MEDIA_MODES);self.assertIn(mode,RUN.PRIVATE_GATE_READ_MODES);self.assertTrue(RUN.media_stage(z));self.assertTrue(RR.owns(mode))
            self.assertEqual(R.MA.ORDINARY_SCENE_PRIVATE[mode],(R.WORKER,mode));self.assertEqual(PL.POLICY['gates'][mode][gate],R.rules(mode));self.assertIs(GS.routed(mode,gate)[0],R.gate)
        self.assertEqual(PL.POLICY['human'][R.HUMAN],'reviewer')
    def test_no_private_scope(self):
        for mode in R.MODES:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=mode,draft=False,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
            with patch.object(R.MA,'active',side_effect=R.MA.Refused('no separate current private stage scope')),patch.object(R.PC,'exact',side_effect=AssertionError('private hash read')) as read,patch.object(R.TREE,'selected_tree',side_effect=AssertionError('private source read')) as tree:
                self.assertEqual(R.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,R.stage_metadata,None,None,None,[],[],None,{},mode=mode,approved_media=True);read.assert_not_called();tree.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
