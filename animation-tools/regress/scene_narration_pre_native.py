"""Actual ordinary source scene sound work using disposable source review fixture.
No media, actual credentials, audio generation or renderer."""
import copy,os,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT/'regress'),str(ROOT)]
from typed_story_scene_assembly import pair,B,T
from f5_source_plan_effects import entity,event,ref,rec
from plan import story
from regress.layout_requirements import fixture
from plan import story_scene_record as SR,story_scene_jobs_record as JR,story_scene_join_record as JOIN,story_scene_native_candidate as N,story_scene_asset_binding as AB,story_scene_assembly as SA,story_scene_jobs as J,planner as PP,readings as RD
from studio import source_normalization as SN,reader_attestation as RA,run as RUN,department_graph as DG,policy as PL
from finish import source_scene_sound_record as SS
from narration import scene_narration_record as NR,align as AL,scene_narration_pre_native as PN,scene_narration_review as GR
from regress.scene_local_timing import fixture as speech_fixture
from narration import scene_local_timing as LT
from fractions import Fraction as F
from unittest.mock import patch
from motion import worker as W
from manifest import Manifest
from gateset import Ctx
import keys
def dialogue_pair(repeat):
    last='Hello' if repeat else 'Goodbye'
    text=f'Nia waits in a shop. Sol waits in the shop. Ivo waits in the shop. Uma waits in the shop. Nia says "Hello" to Sol while Ivo says "{last}" to Uma. Tess waits in a hall.'
    rows=[entity('p1',1,'a shop','place','shop'),entity('a1',1,'Nia','person','Nia'),event('w1',1,'waits','wait','a1',places=[['in','p1']])]
    for u,(i,n) in enumerate([('b1','Sol'),('a2','Ivo'),('b2','Uma')],2):rows += [ref('pl'+str(u),u,'the shop','p1'),entity(i,u,n,'person',n),event('w'+str(u),u,'waits','wait',i,places=[['in','p1']])]
    rows += [ref('r1',5,'Nia','a1'),ref('r2',5,'Sol','b1'),ref('r3',5,'Ivo','a2'),ref('r4',5,'Uma','b2'),event('s1',5,'says','speak','a1',nth=1,places=[['to','b1']],target='b1',says='Hello'),event('s2',5,'says','speak','a2',nth=2,places=[['to','b2']],target='b2',says=last),rec('ord','order',5,'while',first='s1',second='s2',relation='during'),entity('p3',6,'a hall','place','hall'),entity('a3',6,'Tess','person','Tess'),event('w6',6,'waits','wait','a3',places=[['in','p3']])]
    ids={x['id'] for x in rows}
    def rename(v):
        if isinstance(v,str) and v in ids:return 'b'+v
        if isinstance(v,list):return [rename(x) for x in v]
        return v
    other=[]
    for r in rows:
        z=copy.deepcopy(r);z['id']='b'+z['id']
        for k in ('actor','target','means','among','first','second'):
            if k in z:z[k]=rename(z[k])
        if 'places' in z:z['places']=[[w,rename(i)] for w,i in z['places']]
        other.append(z)
    reg=RD.new_register(text);files=[]
    for name,rr in [('reader-a',rows),('reader-b',other)]:
        raw=W.canon(dict(format=RD.FORMAT,reader=name,kind='person',recorded_as='live',made_at=T,source_sha256=W.sha(text.encode()),records=rr));RD.register(reg,raw,text,T);files.append(raw)
    C=RD.compare(text,files,reg);return text,(story.text_source(text,'typed story'),C['reading'],C,files,reg)

class Tests(unittest.TestCase):
    def test_registered_pre_native_source(self):
        self._registered_case()
    def test_registered_paired_quote_ownership(self):
        for repeat in (False,True):
            with self.subTest(repeat=repeat):self._registered_case(repeat)
    def test_registered_prior_only_gap_scope(self):
        self._registered_case(prior_only=True)
    def _registered_case(self,repeat=None,prior_only=False):
        with tempfile.TemporaryDirectory() as td:
            h=Path(td).resolve();d=h/'project';d.mkdir()
            trust,people=keys.make(h/'keys',{'owner':'owner','reader-a':'reader','reader-b':'reader','reviewer':'reviewer'})
            source_text,raw_pair=(B,pair(B)) if repeat is None else dialogue_pair(repeat)
            src,R,C,files,reg=raw_pair;self.assertFalse(R['unresolved']);P=PP.make(src,reading=R,delivery_rates=(24,48,60));review=RD.review(P,people['reviewer'],'disposable independent source review')
            m=Manifest(d/'manifest.json',project='scene-sound-work-fixture',trust=trust);project=dict(name=m.project,source=dict(origin='disposable original fixture'),fps=[24,48,60],stages=[])
            def put(i,k,b,parents=(),draft=False,path=None):
                f=d/(path or (i+('.txt' if i=='source' else '.json')));f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b if type(b) is bytes else W.canon(b)+b'\n');m.register(i,k,f.relative_to(d).as_posix(),parents=parents,draft=draft);return Ctx(ROOT,project,f,m=m,id=i)
            put('source','data',source_text.encode());put('reader-a','data',files[0]);put('reader-b','data',files[1]);put('register','data',reg);put('review','data',review)
            att=RA.create(m,'source','register',['reader-a','reader-b'],'review',[people['reader-a'],people['reader-b']],people['reviewer']);put('accountability','data',att)
            ss=SN.derive_source(SN._rows(m,['source']),'source');put('story','story-source',ss,['source'])
            ins=['source','story','reader-a','reader-b','register','review','accountability'];rr=SN.derive_reading(SN._rows(m,ins),'source','story',['reader-a','reader-b'],'register','review');put('reading','story-reading',rr,ins)
            assembly=SA.compile(ss,rr);roster=J.compile(ss,rr,assembly)
            ai='src:audio-intent.json'
            put(ai,'audio-intent',dict(format='audio-intent-1',narration='spoken',effects=True,reason='disposable no-media local clock control',**({} if repeat is None else {'source_speech':'diegetic_dialogue'})),path='audio-intent.json')
            project['stages'].append(dict(id='global-intent',department='sound',kind='audio-intent',files=[str(d/'audio-intent.json')]))
            # Exact metadata only, no WAV, no actual independent review.
            join=__import__('plan.story_scene_join',fromlist=['compile']).compile(ss,rr,assembly,roster)
            text='Ivo waits. He looks. Ivo waits. He looks.' if repeat is None else 'Nia Ivo Hello Tess'
            per=4 if repeat is None else 1
            tok=AL.lexical(text);words=[];beats=[];g=[];prior=F(0)
            for ix,sh in enumerate(join['narration']['shots']):
                a,b=[F(v,240) for v in sh['native_range']];lo=a+F(1,4);hi=b-F(1,4);dt=(hi-lo)/per
                for n in range(per):
                    i=ix*per+n;x,y,t=tok[i];words.append(dict(i=i,chars=[x,y],text=t,time=AL.span(lo+n*dt,lo+(n+1)*dt)))
                refs=sh['source_ids'] if ix==0 else join['narration']['shots'][ix-1]['source_ids']+([] if prior_only else sh['source_ids'])
                g.append(dict(id='gap:'+str(ix*per),time=AL.span(prior,lo),kind='hold',intent='Exact editorial visibility',source_ids=refs))
                prior=hi
                beats.append(dict(id='beat'+str(ix),source_ids=sh['source_ids'],word_range=[ix*per,ix*per+per],shots=[dict(id=sh['id'],source_ids=sh['source_ids'],word_range=[ix*per,ix*per+per],fixed_silence=None)]))
            end=b;g.append(dict(id='gap:'+str(len(words)),time=AL.span(prior,end),kind='hold',intent='Exact editorial visibility',source_ids=sh['source_ids']))
            raw=dict(text=text.encode(),audio=b'INERT NOT AUDIO')
            raw['words']=W.canon(dict(format='narration-words-1',version=1,text_sha256=W.sha(raw['text']),audio_sha256=W.sha(raw['audio']),audio_duration=[end.numerator,end.denominator],words=words))
            raw['scope']=W.canon(dict(format='narration-source-scope-1',version=1,source_ids=join['narration']['source_ids']))
            raw['plan']=W.canon(dict(format='narration-semantic-plan-1',version=1,**{k+'_sha256':W.sha(raw[k]) for k in ('text','audio','words','scope')},beats=beats,silences=g))
            with patch.object(AL,'wav_duration',return_value=end):
                al=AL.align(*(raw[k] for k in ('text','audio','words','scope','plan')),{k:W.sha(v) for k,v in raw.items()})
            self.assertEqual(al['verdict'],'PASS')
            nr=NR.SOURCE+':original';source_path=d/'original.json'
            source_ctx=put(nr,NR.SOURCE,dict(format=NR.SOURCE+'-1',text=text,alignment=al),path='original.json')
            project['stages'].append(dict(id='narration-metadata',department='sound',kind=NR.SOURCE,files=[str(source_path)]))
            m.source(project['source']['origin'],True,people['owner'])
            def declare(i,mod,parents,dept):
                made=mod.declaration(i);st=dict(id=i+'-stage',department=dept,run=['{py}',mod.WORKER,mod.MODE],diagnostic=True,inputs=parents,guard_inputs=[],makes=[made]);project['stages'].append(st)
                self.assertEqual(RUN.coordinator_mode(st),mod.MODE);self.assertFalse(RUN.media_stage(st))
                return made
            def stage(i,mod,parents,dept):
                made=declare(i,mod,parents,dept);out=d/'.staging'/('fixture-'+str(os.getpid()))/(i+'-1');out.mkdir(parents=True)
                z=RUN.coordinator_call(mod.MODE,m,project,parents,[],out,declared=made);self.assertFalse(z['production_release'])
                good=(out/made['path']).read_bytes();path=str(Path('.store')/(i+'-stage')/'fixture-generation'/made['path']);return put(i,mod.KIND,good,parents,draft=True,path=path)
            stage('assembly',SR,['story','reading'],'planning');stage('jobs',JR,['assembly'],'planning')
            stage('join',JOIN,['jobs'],'planning')
            self.assertEqual([x['verdict'] for x in NR.source_gate(source_ctx)],['PASS','NEEDS REVIEW'])
            roles=['join',nr,ai];o=declare('pre-native',PN,roles,'sound')
            out=d/'.staging'/('fixture-'+str(os.getpid()))/'pre-native-1';out.mkdir(parents=True)
            z=RUN.coordinator_call(PN.MODE,m,project,roles,[],out,declared=o);self.assertFalse(z['media_authorized'])
            good=(out/o['path']).read_bytes();dest=Path('.store')/'pre-native-stage'/'fixture-generation'/o['path'];ctx=put('pre-native',PN.KIND,good,roles,draft=True,path=str(dest))
            q=PN.gate(ctx);self.assertEqual([x['verdict'] for x in q],['PASS','NEEDS REVIEW'],q)
            req=W.exact_json(good,'pre-native narrator request');self.assertFalse(req['source_only']['native_scene_results_required']);self.assertNotIn('scene_sound',req);self.assertFalse(req['production_release'])
            self.assertTrue(all(z['native_motion'] is None and z['scene_sound_plan'] is None for z in req['source_only']['scenes']))
            scope=req['review_scope']['gap_ownership']
            if prior_only:
                self.assertEqual(len(scope['missing_local_source_fragments']),1)
                self.assertIn('unowned local source fragment',q[1]['observed'])
                self.assertIn('HOLD_NO_LOCAL_SOURCE_REFERENCE_FOR_GAP_FRAGMENT',req['holds'])
                self.assertFalse(scope['acoustic_carry_authorized']);self.assertFalse(scope['sfx_authorized'])
                self.assertIsNone(scope['cross_cut_obligations'][0]['actual_acoustic_continuity'])
                counterfeit=copy.deepcopy(req);counterfeit['review_scope']['gap_ownership']['missing_local_source_fragments']=[]
                forged=put('pre-native',PN.KIND,counterfeit,roles,draft=True,path=str(dest));self.assertEqual(PN.gate(forged)[0]['verdict'],'FAIL')
            else:self.assertFalse(scope['missing_local_source_fragments'])

            if repeat is not None:
                self.assertEqual(req['source_only']['source_quote_ownership_complete'],not repeat)
                dialogue=req['source_only']['source_dialogue_work'];self.assertEqual(len(dialogue['speech_events']),2)
                # Structural review template only: all source meanings
                # retained as visual-carry obligations, no listening claim.
                from narration import scene_narration_projection as NP
                Q=req['review_scope'];items=[x['word'] for x in Q['words']]
                rv=dict(word_observations=[dict(scope=x,decision='WORDS_AND_TIME_CONFIRMED',observed='Synthetic metadata only') for x in Q['words']],gap_observations=[dict(scope=x,decision='NO_UNTRANSCRIBED_SPEECH',observed='Synthetic metadata only') for x in Q['gaps']],
                    claims=[dict(word_range=[x['i'],x['i']+1],text=x['text'],decision='NONASSERTIVE_CONNECTIVE',task_ids=[],observed='Synthetic nonassertive test only') for x in items],
                    source_dispositions=[dict(task_id=x['id'],decision='VISUAL_CARRY_REQUIRED',word_range=None,shot_id=next(sh['id'] for sh in Q['shots'] if x['unit'] in sh['source_ids']),observed='Synthetic visual carry only') for x in Q['source_tasks']])
                w=NP.review_scope(Q,text,rv)
                # The current real registered source gate is replayed; only
                # metadata templates are constructed. No independent voice
                # signature, PCM or actual media exists.
                d0=F(Q['total_samples'],48000)
                ap=dict(id='narration-source-audio:original',kind=GR.AUDIO,version=1,fp='4'*64,sha256=Q['input_sha256']['audio'])
                rp=GR.R.S.pin(GR.PC.exact(m,ctx,'pre-native'),'pre-native')
                pcm=dict(raw_sha256=ap['sha256'],pcm_sha256='5'*64,channels=1,rate=48000,width=2,samples_per_channel=Q['total_samples'],duration=[d0.numerator,d0.denominator])
                speaker=dict(decision='INDEPENDENTLY_CONFIRMED_NON_DIEGETIC_NARRATOR_ONLY',observed='Synthetic structural control only')
                legacy=dict(format=NR.RULES,review_scope=Q,projection=dict(independent_review_verified=False),source_event=req['source_event'],source_scope_sha256=req['source_scope_sha256'],original_metadata=req['original_metadata'],
                    source_dialogue_work=dialogue,source_dialogue_review_scope=req['source_only']['source_dialogue_review_scope'],production_blocking=True)
                legacy_pin=dict(rp,kind=NR.KIND)
                for rq,pin in ((req,rp),(legacy,legacy_pin)):
                    if repeat:
                        with self.assertRaisesRegex(ValueError,'OWNERSHIP HOLD'):GR.reviewer_row(rq,pin,ap,text,pcm,rv,speaker)
                    else:
                        unsigned=GR.reviewer_row(rq,pin,ap,text,pcm,rv,speaker)
                        self.assertTrue(unsigned['witness']['source_dialogue_review_scope']['source_identity_complete'])
                        self.assertFalse(unsigned['witness']['source_dialogue_review_scope']['actual_diegetic_overlap_verified'])
                if repeat:
                    # Simulate ONLY the already-entered authorization call
                    # to exercise earliest actual source recheck. No private
                    # media path is accessed and no signature is made.
                    declared=GR.declaration('future-global');project['stages'].append(dict(id='future-review',run=['{py}',GR.WORKER,GR.MODE],diagnostic=True,inputs=['pre-native',ap['id']],makes=[declared]))
                    try:
                        # First unsigned, then a deliberately misleading
                        # affirmative record genuinely signed by the already
                        # disposable fixture reviewer. Neither may cure the
                        # source ambiguity; no actual key or voice is used.
                        for signed in (False,True):
                            if signed:
                                m.record('pre-native',GR.REVIEW,'PASS',[dict(rule='SNR-WITNESS-01',verdict='PASS',observed='Synthetic malicious affirmative cannot resolve source ownership')],rule_version=GR.RULES,by=people['reviewer'])
                                self.assertEqual(m.verdict('pre-native',GR.REVIEW,GR.RULES)['verdict'],'PASS')
                            rec0=GR.PC.exact(m,ctx,'pre-native');rec0[ap['id']]=(d/'never-open.wav',ap)
                            with patch.object(GR.MA,'active',return_value=GR.MODE),patch.object(GR,'authorized',return_value=None),patch.object(GR,'original_audio',side_effect=AssertionError('original PCM accessed despite source hold')):
                                with self.assertRaisesRegex(ValueError,'OWNERSHIP HOLD'):GR.derive(m,ctx,rec0,['pre-native',ap['id']],[],declared)
                            with patch.object(GR.MA,'active',return_value=GR.MODE),patch.object(GR,'authorized',return_value={'inputs':['pre-native',ap['id']]}),patch.object(GR.SR,'pcm_proof',side_effect=AssertionError('PCM proof invoked despite source hold')):
                                with self.assertRaisesRegex(ValueError,'OWNERSHIP HOLD'):GR.metadata_ownership_preflight(m,'pre-native')
                                with self.assertRaisesRegex(ValueError,'OWNERSHIP HOLD'):GR.original_audio(m,ctx,rec0,ap['id'],Q,declared)
                    finally:project['stages'].pop()

                intent=W.exact_json(m.file(ai).read_bytes(),'source intent metadata')
                proj=LT.source_projection(ss,rr,assembly,roster,join,Q,al,text,w,intent)
                speaker_rows=[x for sc in proj['scenes'] for x in sc['source_speaker_obligations']]
                self.assertEqual(len(speaker_rows),2)
                self.assertTrue(all(x['actual_diegetic_phones'] is None and not x['actor_mouth_authorized'] for x in speaker_rows))
                self.assertTrue(all(x['status']==('HOLD_SOURCE_QUOTE_SPEAKER_OR_ADDRESSEE_OWNERSHIP_UNRESOLVED' if repeat else 'HOLD_SEPARATE_INDEPENDENT_LOCAL_SPEAKER_WORD_PHONE_ALIGNMENT_REQUIRED') for x in speaker_rows))

                if repeat:
                    self.assertTrue(all(x['exact_quote'] is None and 'SOURCE_QUOTE_OWNERSHIP_AMBIGUOUS_OR_WORDS_DIFFER' in x['holds'] for x in dialogue['speech_events']))
                    self.assertIn('SOURCE_DIEGETIC_QUOTE_SPEAKER_ADDRESSEE_OWNERSHIP_UNRESOLVED_BEFORE_NATIVE',req['holds'])
                    self.assertIn('ownership unresolved before native',q[1]['observed'])
                    bad=copy.deepcopy(req);bad['source_only']['source_quote_ownership_complete']=True
                    forged=put('pre-native',PN.KIND,bad,roles,draft=True,path=str(dest));self.assertEqual(PN.gate(forged)[0]['verdict'],'FAIL')
                else:self.assertEqual([x['exact_quote']['text'] for x in dialogue['speech_events']],['Hello','Goodbye'])

            self.assertFalse(any(a['kind'] in (N.KIND,SS.KIND) for a in m.d['artifacts'].values()))
            # A changed/wider source-only request cannot be rehashed into
            # actual native or independent timing authority.
            bad=copy.deepcopy(req);bad['source_only']['scenes'][0]['native_motion']='fake';ctx=put('pre-native',PN.KIND,bad,roles,draft=True,path=str(dest));self.assertEqual(PN.gate(ctx)[0]['verdict'],'FAIL')
            bad=put('pre-native',PN.KIND,good,roles,draft=False,path=str(dest));self.assertEqual(PN.gate(bad)[0]['verdict'],'FAIL')
    def test_two_source_speaker_contexts(self):
        for k in (0,1):
            src,r,a,j,join,Q,al,text,w,intent=speech_fixture(k)
            md=dict(format=NR.SOURCE+'-1',text=text,alignment=al)
            scope=PN.requirements(src,r,a,j,join,md,intent)
            self.assertEqual(scope['review_scope'],Q);self.assertFalse(scope['native_scene_results_required'])
            self.assertTrue(all(x['native_motion'] is None and x['diegetic_word_alignment'] is None and x['source_speech']['events'] for x in scope['scenes']))
            req=dict(format=PN.RULES,source_event='fixture-event',source_scope_sha256='1'*64,original_metadata=dict(id='metadata'),review_scope=Q,source_only=scope,production_blocking=True)
            pin=dict(id='requirements',kind=PN.KIND,version=1,fp='2'*64,sha256='3'*64);ap=dict(id='narration-source-audio:original',kind=GR.AUDIO,version=1,fp='4'*64,sha256=Q['input_sha256']['audio'])
            d=F(Q['total_samples'],48000);pcm=dict(raw_sha256=ap['sha256'],pcm_sha256='5'*64,channels=1,rate=48000,width=2,samples_per_channel=Q['total_samples'],duration=[d.numerator,d.denominator])
            speaker=dict(decision='INDEPENDENTLY_CONFIRMED_NON_DIEGETIC_NARRATOR_ONLY',observed='Synthetic observation not actual listening')
            v=GR.reviewer_row(req,pin,ap,text,pcm,w['review'],speaker);self.assertEqual(v['witness']['requirements'],pin)
            self.assertFalse(LT.source_projection(src,r,a,j,join,Q,al,text,w,intent)['independent_review_verified'])
            for f in ('native-relabel','pin-cross-scope','wrong-audio','wrong-source','native-inject'):
                rr=copy.deepcopy(req);p=copy.deepcopy(pin);aa=copy.deepcopy(ap);pp=copy.deepcopy(pcm)
                if f=='native-relabel':rr['format']=NR.RULES
                elif f=='pin-cross-scope':p['kind']=NR.KIND
                elif f=='wrong-audio':aa['sha256']='f'*64
                elif f=='wrong-source':rr['source_only']['review_scope']['join_sha256']='0'*64
                else:rr['source_only']['native_scene_results_required']=True
                with self.subTest(source=k,fault=f),self.assertRaises(ValueError):GR.reviewer_row(rr,p,aa,text,pp,w['review'],speaker)
        self.assertTrue(GR.roles([PN.KIND,GR.AUDIO]));self.assertTrue(GR.roles([NR.KIND,GR.AUDIO]));self.assertFalse(GR.roles([PN.KIND,NR.KIND,GR.AUDIO]))
        # No private review can accept a kind-shaped producer or replace
        # source input with native work. Exact DG metadata mode stays usable.
        with tempfile.TemporaryDirectory() as td:
            h=Path(td).resolve();p=dict(name='static-source-pre-native',fps=[24,48,60],stages=[dict(id='requirements',department='sound',needs=[],run=['{py}','fixture.py'],makes=[PN.declaration('requirements')]),dict(id='original',department='sound',kind=GR.AUDIO,files=[str(h/'original.wav')])])
            q=dict(id='global-review',mode=GR.MODE,needs=['requirements','original'],inputs=['requirements','narration-source-audio:original'],params=dict(output_id='reviewed'))
            with self.assertRaisesRegex(ValueError,'exact trusted original narrator audio'):DG.extend(p,[q],h)
        self.assertFalse(RUN.media_stage(dict(run=['{py}',PN.WORKER,PN.MODE],diagnostic=True,inputs=['join','metadata','intent'],makes=[PN.declaration('pn')])))

if __name__=='__main__':unittest.main(verbosity=2)
