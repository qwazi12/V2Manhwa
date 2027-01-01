"""Registered original source and actual accountable independent comparison.

Disposable source/reader/reviewer keys only; source and reading are ordinary
non-draft normalized metadata. The generated separate local plans are draft.
No media, provider, artwork or actual owner release.
"""
import copy,os,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress.typed_story_scene_assembly import pair,A,B,T
from plan import story_scene_join_record as CR,story_scene_join as JOIN,story_scene_jobs_record as JR,story_scene_jobs as J,story_scene_record as SR,story_scene_assembly as SA,planner as PP,readings as RD,story
from studio import source_normalization as SN,reader_attestation as RA
from motion import worker as W
from manifest import Manifest
from gateset import Ctx
import keys
def inventory_pair(name,loc,dest,obj,verb1='carry',verb2='carry'):
    v1={'carry':'carries','hold':'holds','look':'looks'}[verb1];v2={'carry':'carries','hold':'holds','look':'looks'}[verb2]
    text=f'In a {loc}, {name} {v1} '+('at ' if verb1=='look' else '')+f'a {obj}. In a {dest}, {name} {v2} '+('at ' if verb2=='look' else '')+f'the {obj}.'
    def rows(p):
        a=[]
        def put(i,k,u,q,**kw):a.append(dict(id=p+i,type=k,unit=f'000_{u:03d}',quote=q,**kw))
        def ent(i,u,q,k,n):put(i,'entity',u,q,what=k,name=n)
        def ref(j,u,q,i):put(j,'reference',u,q,means=[p+i],among=[p+i])
        def ev(i,u,q,v,place):put(i,'event',u,q,verb=v,actor=p+'actor',target=p+'prop',places=[['in',p+place]]+([['at',p+'prop']] if v=='look' else []))
        ent('loc',1,'a '+loc,'place',loc);ent('actor',1,name,'person',name);ent('prop',1,'a '+obj,'thing',obj);ev('ev1',1,v1,verb1,'loc')
        ent('dest',2,'a '+dest,'place',dest);ref('act2',2,name,'actor');ref('prop2',2,'the '+obj,'prop');ev('ev2',2,v2,verb2,'dest')
        return a
    reg=RD.new_register(text);files=[]
    for p in 'ab':
        raw=W.canon(dict(format=RD.FORMAT,reader='reader-'+p,kind='person',recorded_as='live',made_at=T,source_sha256=W.sha(text.encode()),records=rows(p)))
        RD.register(reg,raw,text,T);files.append(raw)
    C=RD.compare(text,files,reg)
    return text,story.text_source(text,'typed story'),C['reading'],C,files,reg

def gap_pair(name,loc,otherloc,dest,obj,other,verb1='look',verb2='look'):
    v1={'carry':'carries','look':'looks'}[verb1];v2={'carry':'carries','look':'looks'}[verb2]
    text=f'In a {loc}, {name} {v1} '+('at ' if verb1=='look' else '')+f'a {obj}. In a {otherloc}, {other} waits. After, {name} {v2} '+('at ' if verb2=='look' else '')+f'the {obj} in a {dest}.'
    def rows(p):
        a=[]
        def put(i,k,u,q,**kw):a.append(dict(id=p+i,type=k,unit=f'000_{u:03d}',quote=q,**kw))
        def ent(i,u,q,k,n):put(i,'entity',u,q,what=k,name=n)
        def ref(j,u,q,i):put(j,'reference',u,q,means=[p+i],among=[p+i])
        def ev(i,u,q,v,place):put(i,'event',u,q,verb=v,actor=p+'actor',target=p+'prop',places=[['in',p+place]]+([['at',p+'prop']] if v=='look' else []))
        ent('loc',1,'a '+loc,'place',loc);ent('actor',1,name,'person',name);ent('prop',1,'a '+obj,'thing',obj);ev('ev1',1,v1,verb1,'loc')
        ent('midloc',2,'a '+otherloc,'place',otherloc);ent('other',2,other,'person',other);put('mid','event',2,'waits',verb='wait',actor=p+'other',places=[['in',p+'midloc']])
        ent('dest',3,'a '+dest,'place',dest);ref('act3',3,name,'actor');ref('prop3',3,'the '+obj,'prop');ev('ev3',3,v2,verb2,'dest');put('time','order',3,'After',first=p+'ev1',second=p+'ev3',relation='before')
        return a
    reg=RD.new_register(text);files=[]
    for p in 'ab':
        raw=W.canon(dict(format=RD.FORMAT,reader='reader-'+p,kind='person',recorded_as='live',made_at=T,source_sha256=W.sha(text.encode()),records=rows(p)))
        RD.register(reg,raw,text,T);files.append(raw)
    C=RD.compare(text,files,reg)
    return text,story.text_source(text,'typed story'),C['reading'],C,files,reg

class Tests(unittest.TestCase):
    def test_registered_join_review(self):
        cases=[(text,*pair(text)) for text in (A,B)]+[inventory_pair('Nia','hall','kitchen','cup'),inventory_pair('Ivo','station','garden','bag','carry','look')]+ [gap_pair('Nia','hall','garden','kitchen','cup','Sol'),gap_pair('Ivo','station','workshop','library','bag','Oren','carry','look')]
        for n,(text,src,R,C,files,reg) in enumerate(cases):
            tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);h=Path(tmp.name).resolve();d=h/'project';d.mkdir();trust,people=keys.make(h/'keys',{'owner':'owner','reader-a':'reader','reader-b':'reader','reviewer':'reviewer'})
            P=PP.make(src,reading=R,delivery_rates=(24,48,60));review=RD.review(P,people['reviewer'],'disposable independent original scene source review only')
            m=Manifest(d/'manifest.json',project='typed-scene-source-'+str(n),trust=trust);project=dict(name=m.project,source=dict(origin='disposable exact story'),fps=[24,48,60],stages=[])
            def put(i,k,b,parents=(),guards=(),draft=False):
                p=d/(i+('.txt' if i=='source' else '.json'));p.write_bytes(b if type(b) is bytes else W.canon(b)+b'\n');m.register(i,k,p.name,parents=parents,guard_parents=guards,draft=draft);return Ctx(ROOT,project,p,m=m,id=i)
            put('source','data',text.encode());put('reader-a','data',files[0]);put('reader-b','data',files[1]);put('register','data',reg);put('review','data',review)
            att=RA.create(m,'source','register',['reader-a','reader-b'],'review',[people['reader-a'],people['reader-b']],people['reviewer']);put('accountability','data',att);m.source(project['source']['origin'],True,people['owner'])
            c=put('story','story-source',SN.derive_source(SN._rows(m,['source']),'source'),['source']);self.assertEqual(SN.source_gate(c)[0]['verdict'],'PASS')
            ins=['source','story','reader-a','reader-b','register','review','accountability'];normalized=SN.derive_reading(SN._rows(m,ins),'source','story',['reader-a','reader-b'],'register','review')
            c=put('reading','story-reading',normalized,ins);self.assertEqual([q['verdict'] for q in SN.reading_gate(c)],['PASS','PASS'],SN.reading_gate(c))
            made=SR.declaration('assembly');stage=dict(id='assembly-stage',department='planning',run=['{py}',SR.WORKER,SR.MODE],diagnostic=True,inputs=['story','reading'],guard_inputs=[],makes=[made]);project['stages'].append(stage)
            out=d/'.staging'/('fixture-'+str(os.getpid()))/'assembly-1';out.mkdir(parents=True)
            r=SR.stage_metadata(m,ROOT,project,['story','reading'],[],out,made,mode=SR.MODE,diagnostic=True,code_only=False);self.assertFalse(r['production_release'])
            c=put('assembly',SR.KIND,(out/made['path']).read_bytes(),['story','reading'],draft=True);q=SR.gate(c);self.assertEqual([x['verdict'] for x in q],['PASS','NEEDS REVIEW'],q);z=W.exact_json(c.file.read_bytes(),'typed story scene assembly')
            self.assertEqual(z['assembly'],SA.compile(src,normalized));self.assertTrue(z['production_blocking']);self.assertEqual(len(z['assembly']['scenes']),2 if n<4 else 3)
            made=JR.declaration('jobs');project['stages'].append(dict(id='jobs-stage',department='planning',run=['{py}',JR.WORKER,JR.MODE],diagnostic=True,inputs=['assembly'],guard_inputs=[],makes=[made]))
            out=d/'.staging'/('fixture-'+str(os.getpid()))/'jobs-1';out.mkdir(parents=True)
            JR.stage_metadata(m,ROOT,project,['assembly'],[],out,made,mode=JR.MODE,diagnostic=True,code_only=False)
            good=(out/made['path']).read_bytes();c=put('jobs',JR.KIND,good,['assembly'],draft=True)
            self.assertEqual([x['verdict'] for x in JR.gate(c)],['PASS','NEEDS REVIEW'],JR.gate(c))
            made=CR.declaration('join');project['stages'].append(dict(id='join-stage',department='planning',run=['{py}',CR.WORKER,CR.MODE],diagnostic=True,inputs=['jobs'],guard_inputs=[],makes=[made]))
            out=d/'.staging'/('fixture-'+str(os.getpid()))/'join-1';out.mkdir(parents=True)
            CR.stage_metadata(m,ROOT,project,['jobs'],[],out,made,code_only=False)
            b=(out/made['path']).read_bytes();c=put('join',CR.KIND,b,['jobs'],draft=True);self.assertEqual([x['verdict'] for x in CR.gate(c)],['PASS','NEEDS REVIEW'],CR.gate(c))
            z=W.exact_json(b,'join')['join'];review={k:[dict(scope=x,decision='ACKNOWLEDGE_EDITORIAL_DISCONTINUITY_KEEP_PHYSICAL_STATE_UNRESOLVED',observed='Fixture exact editorial boundary observation') for x in z[k]] for k in ('cuts','recurrences')}
            self.assertIsNone(CR.verified_review(c));e=CR.review_row(c,review);m.record('join',CR.REVIEW_GATE,'PASS',[e],rule_version=CR.RULES,by=people['reviewer'])
            self.assertEqual(CR.verified_review(c),e);self.assertEqual([x['verdict'] for x in CR.gate(c)],['PASS','NEEDS REVIEW'])
            bad=copy.deepcopy(review);bad['cuts'][0]['scope']['elapsed']=[1,1];self.assertRaises(ValueError,CR.review_row,c,bad)
            bad=copy.deepcopy(review);bad['cuts'][0]['decision']='PHYSICAL_TELEPORT_APPROVED';self.assertRaises(ValueError,CR.review_row,c,bad)
            m.record('join',CR.REVIEW_GATE,'PASS',[e],rule_version=CR.RULES,by=people['owner']);self.assertRaisesRegex(ValueError,'independent reviewer',CR.verified_review,c)
            m.file('source').write_bytes(text.encode()+b' ');self.assertEqual(CR.gate(c)[0]['verdict'],'FAIL')
    def test_source_prop_inventory_across_cut_not_planner_defaults(self):
        from plan import source_location_state as LS
        for args in (('Nia','hall','kitchen','cup'),('Ivo','station','garden','bag','carry','look')):
            text,S,R,C,*_=inventory_pair(*args)
            self.assertFalse(R['unresolved'],C)
            a=SA.compile(S,R);j=J.compile(S,R,a);z=JOIN.compile(S,R,a,j)
            self.assertTrue(z['production_blocking']);self.assertEqual(len(z['recurrences']),2)
            actor=next(e['id'] for e in R['entities'] if e['kind']=='character')
            prop=next(e['id'] for e in R['entities'] if e['kind']=='prop')
            # Source place word is manner, because the action target is prop.
            scope=LS.derive(S,R);loc=scope['actors'][actor]['events'][0]
            self.assertTrue(any(q['role']=='manner' and q['quote']==args[1] for q in loc['explicit_source_words']))
            self.assertEqual(z['cuts'][0]['shared_entities'],sorted((actor,prop)))
            p=next(q for q in z['recurrences'] if q['entity']==prop)
            for key in ('prior_source_inventory','current_source_inventory'):
                x=p[key];self.assertEqual(x['source_identity']['id'],prop)
                self.assertIsNone(x['metric_state']);self.assertIsNone(x['continuous_ownership'])
                self.assertIsNone(x['physical_location']);self.assertEqual(len(x['source_events']),1)
                ev=x['source_events'][0];self.assertEqual(ev['target'],prop)
                self.assertEqual(ev['editorial_frames'],next(q['global_frames'] for q in a['global_actions'] if q['event']==ev['event']))
                self.assertTrue(any(q['quote']==args[3] and q['entity']==prop for q in ev['words']))
            before=p['prior_source_inventory']['source_events'][0];after=p['current_source_inventory']['source_events'][0]
            self.assertEqual(before['source_holder'],actor)
            if len(args)==4:
                self.assertEqual(after['ownership_assertion'],'SOURCE_ASSERTS_HOLDING_DURING_EVENT');self.assertEqual(after['source_holder'],actor)
            else:
                self.assertIsNone(p['after']['held_by']) # local solver default, NOT released in source
                self.assertIn('held_by',p['changed_fields'])
                self.assertEqual(after['ownership_assertion'],'NOT_ASSERTED_BY_EVENT');self.assertIsNone(after['source_holder'])
            self.assertEqual(p['boundary_state_authority'],'LOCAL_PLANNER_ENDPOINTS_NOT_INDEPENDENT_SOURCE_OBSERVATIONS')
            self.assertIsNone(p['ownership_transfer_across_cut']);self.assertIsNone(p['transport']);self.assertIsNone(p['elapsed'])
            self.assertIsNone(p['hand_continuity_across_cut']);self.assertIsNone(p['condition_continuity_across_cut'])
            self.assertEqual(z['clock']['native_samples'],z['clock']['plan_frames']*10+1)
            # Planted source locative noun missing, leaving preposition only, refused.
            bad=copy.deepcopy(R);bad['account']=[q for q in bad['account'] if not(q['event']==loc['event'] and q.get('entity')==loc['after']['place'] and S['units'][0]['text'][slice(*q['span'])]==args[1])]
            with self.assertRaises(ValueError):SA.compile(S,bad)
            review={k:[dict(scope=x,decision='ACKNOWLEDGE_EDITORIAL_DISCONTINUITY_KEEP_PHYSICAL_STATE_UNRESOLVED',observed='Fixture source only editorial review') for x in z[k]] for k in ('cuts','recurrences')}
            self.assertEqual(JOIN.review_row(z,review)['verdict'],'PASS')
            forged=copy.deepcopy(review);next(q for q in forged['recurrences'] if q['scope']['entity']==prop)['scope']['ownership_transfer_across_cut']=actor
            with self.assertRaises(ValueError):JOIN.review_row(z,forged)
    def test_noncontiguous_source_order_and_editorial_gap(self):
        from regress.layout_requirements import fixture
        from motion import solve as SOL
        for args in (('Nia','hall','garden','kitchen','cup','Sol'),('Ivo','station','workshop','library','bag','Oren','carry','look')):
            text,S,R,C,*_=gap_pair(*args);self.assertFalse(R['unresolved'],C)
            a=SA.compile(S,R);r=J.compile(S,R,a);z=JOIN.compile(S,R,a,r)
            self.assertEqual(len(z['cuts']),2);self.assertEqual(len(z['recurrences']),2);self.assertTrue(z['production_blocking'])
            order=z['cross_scene_source_order'];self.assertEqual(len(order),1);o=order[0]
            self.assertEqual(o['source'],next(x for x in R['relations'] if x['type']=='order'))
            self.assertEqual(o['source']['quote'],'After');self.assertEqual(o['relation'],'before')
            self.assertEqual(o['from_event'],R['events'][0]['id']);self.assertEqual(o['to_event'],R['events'][2]['id'])
            self.assertEqual(o['authority'],'EXACT_SOURCE_RELATIVE_ORDER_ONLY_NO_DURATION')
            self.assertLessEqual(o['from_editorial_frames'][1],o['to_editorial_frames'][0]);self.assertIsNone(o['diegetic_elapsed']);self.assertIsNone(o['transport'])
            self.assertEqual(o['crossed_cuts'],[x['id'] for x in z['cuts']]);self.assertTrue(all(x['source_relative_order']==order for x in z['cuts']))
            mid=r['scenes'][1]
            for recur in z['recurrences']:
                self.assertEqual(recur['source_relative_order'],order)
                gap=recur['intervening_editorial_gap']
                self.assertEqual(gap['scenes'],[dict(scene=mid['scene'],source_units=mid['source_units'],source_events=mid['source_events'],editorial_native_range=mid['window']['native_range'])])
                self.assertEqual(gap['editorial_native_range'],mid['window']['native_range'])
                self.assertIsNone(gap['diegetic_elapsed']);self.assertIsNone(gap['physical_presence']);self.assertIsNone(gap['transport'])
                self.assertIsNone(recur['ownership_transfer_across_cut'])
            # Actual native local geometry and motion/camera on the
            # intervening and recurring later scenes, independent worlds.
            # No unsupported first-scene carry calibration is assumed.
            with tempfile.TemporaryDirectory() as td:
                h=Path(td)
                for n in (1,2):
                    scene=a['scenes'][n];folder=h/str(n);folder.mkdir();K,B0,P0,ss=fixture(scene['plan'],folder)
                    q=J.stage_candidate(S,R,a,r,scene['id'],W.canon(K),W.canon(B0),W.canon(P0),ss);paths={}
                    for k,v in ss.items():f=folder/(k+'.json');f.write_bytes(v);paths[k]=f
                    m,c,why=SOL.solve_bundle(q['stage'],paths,width=160,height=120)
                    self.assertIsNotNone(m,why);self.assertIsNotNone(c,why)
                    self.assertEqual(m['samples_n'],r['scenes'][n]['local_native_samples'])
            review={k:[dict(scope=x,decision='ACKNOWLEDGE_EDITORIAL_DISCONTINUITY_KEEP_PHYSICAL_STATE_UNRESOLVED',observed='Fixture source only editorial review') for x in z[k]] for k in ('cuts','recurrences')}
            self.assertEqual(JOIN.review_row(z,review)['verdict'],'PASS')
            for mutation in ('source_order','gap','elapsed'):
                bad=copy.deepcopy(review);q=bad['recurrences'][0]['scope']
                if mutation=='source_order':q['source_relative_order']=[]
                elif mutation=='gap':q['intervening_editorial_gap']['scenes']=[]
                else:q['intervening_editorial_gap']['diegetic_elapsed']=q['intervening_editorial_gap']['editorial_native_range']
                with self.assertRaises(ValueError):JOIN.review_row(z,bad)
            bad=copy.deepcopy(R);cue=o['source']
            bad['account']=[q for q in bad['account'] if not(q['unit']==cue['unit'] and q['span']==cue['span'] and q['how']=='join')]
            with self.assertRaises(ValueError):JOIN.source_cross_scene_order(S,bad,a,r)
    def test_narration_and_transition_scope(self):
        from narration import align as AL
        from fractions import Fraction
        from unittest.mock import patch
        for text in (A,B):
            S,R,*_=pair(text);a=SA.compile(S,R);r=J.compile(S,R,a);c=JOIN.compile(S,R,a,r)
            self.assertEqual(len(c['cuts']),1);self.assertIsNone(c['cuts'][0]['elapsed']);self.assertIsNone(c['cuts'][0]['transport'])
            self.assertEqual(len(c['recurrences']),int(text==B))
            shots=c['narration']['shots'];t=' '.join('word' for x in shots);tokens=AL.lexical(t);audio=b'INERT TEST ONLY NOT PCM'
            duration=Fraction(c['clock']['plan_frames'],24)
            raw=dict(text=t.encode(),audio=audio);words=[];beats=[];silences=[];prev=Fraction(0)
            for i,(s,(lo,hi,w)) in enumerate(zip(shots,tokens)):
                start=Fraction(s['native_range'][0],240)+Fraction(1,8);end=Fraction(s['native_range'][1],240)-Fraction(1,8)
                self.assertGreater(end,start)
                words.append(dict(i=i,chars=[lo,hi],text=w,time=AL.span(start,end)))
                refs=set(s['source_ids'])|(set(shots[i-1]['source_ids']) if i else set());ids=[u for u in c['narration']['source_ids'] if u in refs]
                if start>prev:silences.append(dict(id='gap:'+str(i),time=AL.span(prev,start),kind='hold',intent='Fixture exact measured silence',source_ids=ids))
                prev=end;beats.append(dict(id='beat-'+str(i),source_ids=s['source_ids'],word_range=[i,i+1],shots=[dict(id=s['id'],source_ids=s['source_ids'],word_range=[i,i+1],fixed_silence=None)]))
            silences.append(dict(id='gap:'+str(len(shots)),time=AL.span(prev,duration),kind='hold',intent='Fixture exact measured silence',source_ids=shots[-1]['source_ids']))
            raw['words']=W.canon(dict(format='narration-words-1',version=1,text_sha256=W.sha(raw['text']),audio_sha256=W.sha(audio),audio_duration=AL.rat(duration),words=words));raw['scope']=W.canon(dict(format='narration-source-scope-1',version=1,source_ids=c['narration']['source_ids']))
            q=dict(format='narration-semantic-plan-1',version=1,**{k+'_sha256':W.sha(raw[k]) for k in ('text','audio','words','scope')},beats=beats,silences=silences);raw['plan']=W.canon(q)
            with patch.object(AL,'wav_duration',return_value=duration):
                candidate=JOIN.align_candidate(S,R,a,r,c,raw,{k:W.sha(v) for k,v in raw.items()})
                self.assertFalse(candidate['cut_mismatches']);self.assertTrue(candidate['production_blocking'])
                bad=copy.deepcopy(q);bad['beats'][0]['shots'][0]['id']='foreign';raw['plan']=W.canon(bad)
                self.assertRaisesRegex(ValueError,'shot roster',JOIN.align_candidate,S,R,a,r,c,raw,{k:W.sha(v) for k,v in raw.items()})
            # Real alignment length mismatch stays blocked, not padded or
            # silently retimed, despite internally consistent word metadata.
            later=duration+Fraction(1,12);wr=W.exact_json(raw['words'],'measured words');wr['audio_duration']=AL.rat(later);raw['words']=W.canon(wr)
            q['words_sha256']=W.sha(raw['words']);q['silences'][-1]['time'][1]=AL.rat(later);raw['plan']=W.canon(q)
            with patch.object(AL,'wav_duration',return_value=later):
                candidate=JOIN.align_candidate(S,R,a,r,c,raw,{k:W.sha(v) for k,v in raw.items()})
                self.assertEqual(candidate['status'],'BLOCKED')
                self.assertIn('INDEPENDENT_SCENE_TIMING_RETARGET_REQUIRED_BEFORE_MOTION',candidate['holds'])
                self.assertTrue(candidate['cut_mismatches'])
            bad=copy.deepcopy(c);bad['cuts'][0]['native_tick']+=20
            self.assertRaisesRegex(ValueError,'stale scene join',JOIN.align_candidate,S,R,a,r,bad,raw,{k:W.sha(v) for k,v in raw.items()})
if __name__=='__main__':unittest.main(verbosity=2)
