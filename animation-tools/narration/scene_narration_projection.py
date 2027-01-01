"""Scene-local projection of a single original narrator metadata clock.

This is deliberately not a voice generator, decoder, alignment/reviewer
enrollment or retimer. A caller must independently verify the original
alignment and witness. Matching metadata alone never authorizes narration.
"""
from narration import align as AL,plan_timing as PT,source_review as SR,scene_gap_scope as GAP
from plan import story_scene_join as JOIN,story as STORY
from motion import worker as W
from world import source_state_effects as SSE

FORMAT='scene-narration-projection-2'
def need(v,m):
    if not v:raise ValueError(m)
def digest(v):return W.sha(W.canon(v))
def sample_span(q):
    a,b=[SR.sample(t) for t in q['time']]
    need(0<=a<b,'invalid original sample interval')
    return [a,b]
def request(source,reading,assembly,roster,join,aligned,text):
    need(JOIN.compile(source,reading,assembly,roster)==join,'stale exact source join')
    need(type(text) is str and W.sha(text.encode())==aligned['input_sha256']['text'],'foreign original narrator text')
    C,_,rows=PT.intervals(aligned)
    need(C.hz==240 and C.samples_n==join['clock']['native_samples'],'independent retiming required; original scene clock differs')
    expected=join['narration']['shots'];actual=aligned['shots']
    need(len(expected)==len(actual) and all(all(a[k]==b[k] for k in ('id','source_ids','native_range')) for a,b in zip(expected,actual)),'original narrator cut/source differs; no local retime')
    # Exact original lexical coverage (including punctuation in claims).
    words=aligned['words'];tokens=AL.lexical(text)
    need(len(tokens)==len(words) and all([a,z]==w['chars'] and t==w['text'] and w['i']==i for i,((a,z,t),w) in enumerate(zip(tokens,words))),'missing/changed original transcript words')
    gaps=aligned['silence_obligations'];tasks=[]
    # Stable global source IDs, not local numerical role aliases. Keep all
    # global relations (including cross-scene ones) and local source effects.
    for u in source['units']:tasks.append(dict(id='unit:'+u['id'],unit=u['id'],kind='unit',source=u))
    for e in STORY.ledger(reading):tasks.append(dict(id='event:'+e['id'],unit=e['unit'],kind='event',source=e))
    for n,r in enumerate(reading.get('relations',[])):tasks.append(dict(id='relation:'+str(n),unit=r['unit'],kind='relation',source=r))
    for s in assembly['scenes']:
        _,_,_,ind=SSE.event_map(s['source'],s['plan'],s['reading']);need(ind,'independent local source missing')
        for n,e in enumerate(s['plan']['reader'].get('source_effects',[])):
            r=e.get('relation',e.get('source'));need(isinstance(r,dict),'unbound local source effect')
            tasks.append(dict(id='effect:'+s['id']+':'+str(n),unit=r['unit'],kind='effect',source=e))
    uids={u['id'] for u in source['units']}
    need(len({t['id'] for t in tasks})==len(tasks) and all(t['unit'] in uids for t in tasks),'foreign/duplicate source meaning task')
    Q=dict(format=FORMAT+'-review-scope',source_sha256=source['sha256'],reading_sha256=join['reading_sha256'],join_sha256=join['join_sha256'],
      alignment_sha256=W.sha(AL.canonical(aligned)),input_sha256=aligned['input_sha256'],sample_rate=48000,
      total_samples=SR.sample(aligned['duration']),words=[dict(word=w,samples=sample_span(w)) for w in words],
      gaps=[dict(gap=g,samples=sample_span(g)) for g in gaps],source_tasks=tasks,
      shots=expected,authority='METADATA_REQUEST_ONLY_INDEPENDENT_ORIGINAL_WORD_TIME_AND_SOURCE_REVIEW_REQUIRED')
    Q['gap_ownership']=GAP.derive(Q,join);return Q

def review_scope(Q,text,review):
    """Reuse NRW word/gap, claims and disposition vocabulary. This validates
    completeness and ownership, not signature or actual listening."""
    need(type(review) is dict and set(review)=={'word_observations','gap_observations','claims','source_dispositions'},'exact narrator-only witness scope required; diegetic speech needs separate authority')
    for k,x,v in [('word_observations','words','WORDS_AND_TIME_CONFIRMED'),('gap_observations','gaps','NO_UNTRANSCRIBED_SPEECH')]:
        rows=review[k];need(type(rows) is list and len(rows)==len(Q[x]),'missing independent '+k)
        for r,e in zip(rows,Q[x]):
            need(set(r)=={'scope','decision','observed'} and r['scope']==e and r['decision']==v,'wrong original '+k);SR.statement(r['observed'])
    words=[w['word'] for w in Q['words']];shots={s['id']:s for s in Q['shots']};tasks={t['id']:t for t in Q['source_tasks']}
    used={};cursor=0;prior=-1;unit_order=[t['unit'] for t in Q['source_tasks'] if t['kind']=='unit'];event_order=[t['id'] for t in Q['source_tasks'] if t['kind']=='event'];event_prior=-1
    for c in review['claims']:
        need(set(c)=={'word_range','text','decision','task_ids','observed'},'wrong original claim shape');SR.statement(c['observed'])
        a,b=c['word_range'];need(type(a) is int and type(b) is int and a==cursor and a<b<=len(words),'original words not completely partitioned')
        w=words[a:b];need(c['text']==text[w[0]['chars'][0]:w[-1]['chars'][1]],'changed original spoken assertion')
        ids=c['task_ids'];need(type(ids) is list and len(ids)==len(set(ids)) and all(i in tasks and i not in used for i in ids),'unknown or duplicate source assertion')
        need((c['decision']=='SUPPORTED_ASSERTION' and ids) or (c['decision']=='NONASSERTIVE_CONNECTIVE' and not ids),'unresolved spoken claim')
        allowed=set.intersection(*(set(shots[z['shot_id']]['source_ids']) for z in w))
        for i in ids:
            u=tasks[i]['unit'];n=unit_order.index(u);need(u in allowed and n>=prior,'foreign/reordered spoken source unit')
            if i in event_order:
                j=event_order.index(i);need(j>=event_prior,'source event chronology reversed');event_prior=j
            prior=n;used[i]=[a,b]
        cursor=b
    need(cursor==len(words),'missing original spoken claim tail')
    d=review['source_dispositions'];need(type(d) is list and [x['task_id'] for x in d]==list(tasks),'missing/reordered source dispositions')
    for x in d:
        need(set(x)=={'task_id','decision','word_range','shot_id','observed'},'wrong source disposition');SR.statement(x['observed']);i=x['task_id']
        if i in used:need(x['decision']=='NARRATED' and x['word_range']==used[i] and x['shot_id'] is None,'wrong exact narrated disposition')
        else:need(x['decision']=='VISUAL_CARRY_REQUIRED' and x['word_range'] is None and x['shot_id'] in shots and tasks[i]['unit'] in shots[x['shot_id']]['source_ids'],'foreign visual carry obligation')
    return dict(scope=Q,review=review)

def project(source,reading,assembly,roster,join,aligned,text,work,witness=None):
    Q=request(source,reading,assembly,roster,join,aligned,text)
    # A plain supplied witness is always unverified. It cannot remove HOLD.
    if witness is not None:need(witness==review_scope(Q,text,witness['review']),'wrong original global narration witness')
    need(work['format']=='typed-story-scene-sound-work-1' and all(work[k]==join[k] for k in ('source_sha256','reading_sha256','assembly_sha256','jobs_sha256','join_sha256')) and work['global_sample_scope']==[0,Q['total_samples']] and work['global_narration']==join['narration'] and work['production_eligible'] is False,'foreign local sound work')
    jobs=roster['scenes'];need([s['scene'] for s in work['scenes']]==[j['scene'] for j in jobs],'missing/reordered local sound work')
    out=[];all_fragments=[]
    for s,j in zip(work['scenes'],jobs):
        a,b=[i*200 for i in j['window']['native_range']]
        need(s['job_sha256']==j['job_sha256'] and s['source_units']==j['source_units'] and s['location']==j['location'] and s['global_sample_scope']==[a,b] and s['local_sample_scope']==[0,b-a] and s['local_audio_intent']['narration']=='spoken','foreign local spoken sound scope')
        shot=[r for r in Q['shots'] if r['scene']==j['scene']]
        expected_shots=[]
        for r in shot:
            lo,hi=r['native_range']
            expected_shots.append(dict(id=r['id'],local_shot=r['local_shot'],source_units=r['source_ids'],local_native_range=[lo-a//200,hi-a//200],global_native_range=[lo,hi],global_samples=[lo*200,hi*200]))
        need(s['shot_context']==expected_shots,'foreign local narration shot/source/time ownership')
        ids={r['id'] for r in shot};fr=[]
        for typ,key,obj in [('WORD','words','word'),('NO_SPEECH_GAP','gaps','gap')]:
            for row in Q[key]:
                q=row[obj]
                if q['shot_id'] not in ids:continue
                x,y=row['samples'];need(a<=x<y<=b,'speech or original gap fragment crosses local clock')
                # Original gap ownership may span both sides. Never assign
                # every original gap source to each local scene.
                refs=next(r['source_ids'] for r in shot if r['id']==q['shot_id'])
                z=dict(kind=typ,original=q,original_samples=[x,y],local_samples=[x-a,y-a],scene=j['scene'],shot=q['shot_id'],local_source_ids=refs if typ=='WORD' else [u for u in q['source_ids'] if u in refs],actual_pcm_slice_verified=False)
                if typ=='NO_SPEECH_GAP':z['gap_source_ownership']=GAP.fragment(Q['gap_ownership'],q['id'],q['shot_id'])
                fr.append(z)
        fr.sort(key=lambda x:x['original_samples']);cursor=a
        for x in fr:need(x['original_samples'][0]==cursor,'missing or duplicated scene-local narration interval');cursor=x['original_samples'][1]
        need(cursor==b,'local narration tail missing');all_fragments.extend(fr)
        tasks=[x for x in Q['source_tasks'] if x['unit'] in j['source_units']]
        dispositions=[] if witness is None else [x for x in witness['review']['source_dispositions'] if x['task_id'] in {t['id'] for t in tasks}]
        out.append(dict(scene=j['scene'],location=j['location'],job_sha256=j['job_sha256'],original_samples=[a,b],local_samples=[0,b-a],fragments=fr,source_tasks=tasks,source_dispositions=dispositions,missing_local_gap_source_fragments=[x for x in Q['gap_ownership']['missing_local_source_fragments'] if x['scene']==j['scene']],actual_scene_silence=None,acoustic_carry_authorized=False,sfx_authorized=False,narrator_world_position=None,diegetic_speaker=None,local_audio_scheduled=False))
    need(len(all_fragments)==len(Q['words'])+len(Q['gaps']),'original narrator interval reused or omitted')
    return dict(format=FORMAT,scope_sha256=digest(Q),sound_work_sha256=digest(work),original_inputs=Q['input_sha256'],original_sample_scope=[0,Q['total_samples']],scenes=out,gap_ownership=Q['gap_ownership'],witness_metadata_sha256=None if witness is None else digest(witness),independent_review_verified=False,actual_pcm_verified=False,actual_audio_verified=False,retimed=False,production_eligible=False,status='HOLD_CURRENT_INDEPENDENT_GLOBAL_NARRATION_SOURCE_MEANING_AND_TIMING_REQUIRED')
