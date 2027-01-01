"""Canonical chapter scene narration timing. No PCM access or approval.

A single exact globally aligned narrator clock is fit *before* metric staging.
The local alignment partition is a deterministic projection of that evidence,
not a fresh transcription or an independently approved audio recording.
"""
import copy
from fractions import Fraction
from narration import align as AL,plan_timing as PT,scene_narration_projection as NP
from plan import chapter_scene_native as CN,planner as PP,schema as X,story
from motion import worker as W

FORMAT='chapter-scene-narration-timing-1'
class Refused(ValueError):pass
def need(ok,s):
    if not ok:raise Refused(s)
def sha(x):return W.sha(W.canon(x))
def rat(v):return [v.numerator,v.denominator]

def request(q,S,R):
    P=PP.make(S,reading=R,delivery_rates=(24,48,60))
    N=CN.propose_schedule(P,R,q)
    need(not N['unresolved'] and N['scenes'],'canonical source scene schedule incomplete')
    shots=[];physical=[];complex_scope=False
    for n in N['scenes']:
        p=n['plan'];b={x['id']:x for x in p['beats']};seq=p['shots']
        # Connected source beat/shot components: a beat continuing across a
        # cut remains one narration cohort; the original individual shot IDs
        # and physical beat identities remain distinct.
        groups=[]
        for sh in seq:
            need(sh['beats'] and all(k in b for k in sh['beats']),'foreign local physical beat roster')
            if groups and set(sh['beats'])&groups[-1][0]:
                groups[-1][0].update(sh['beats']);groups[-1][1].append(sh)
            else:groups.append((set(sh['beats']),[sh]))
        need(set().union(*(g[0] for g in groups))==set(b) and sum(len(g[0]) for g in groups)==len(b),'noncontiguous or reused physical beat groups')
        for i,(bs,ss) in enumerate(groups):
            k=next(iter(bs)) if len(bs)==len(ss)==1 else f'cohort-{i+1:03d}'
            complex_scope |= len(bs)!=1 or len(ss)!=1
            for sh in ss:
                row=dict(id=n['scene']+':'+sh['id'],beat_id=n['scene']+':'+k,scene=n['scene'],local_shot=sh['id'],local_beat=k,source_ids=sh['units'],panels=next(z['panels'] for z in n['shots'] if z['local_shot']==sh['id']))
                if len(bs)!=1 or len(ss)!=1:row['physical_beats']=sh['beats']
                shots.append(row)
        for v in p['beats']:
            physical.append(dict(scene=n['scene'],beat=v['id'],source_ids=v['units'],shots=[x['id'] for x in seq if v['id'] in x['beats']]))
    units=[u['id'] for u in S['units']]
    covered=list(dict.fromkeys(u for sh in shots for u in sh['source_ids']))
    omitted=[u for u in units if u not in covered]
    # Credit-only exclusions must remain explicit and are not visual carry.
    credits={r['unit'] for r in R['relations'] if r['type']=='chapter-credit'}
    need(len(covered)==len(set(covered)) and covered==[u for u in units if u in covered] and set(omitted)<=credits,'canonical chapter source cohort lost, duplicated or reordered')
    d=dict(format=FORMAT+'-request',request_sha256=q['request_sha256'],source_sha256=S['sha256'],reading_sha256=X.sha(R),natural_schedule_sha256=N['schedule_sha256'],shots=shots,credit_only_source_units=omitted)
    if complex_scope:d['physical_beats']=physical
    return N,d

def shift_time(row,dt):
    d=copy.deepcopy(row);a,b=[Fraction(*x)-dt for x in row['time']]
    d['time']=[rat(a),rat(b)]
    if 'native_exact' in d:d['native_exact']=[rat(a*240),rat(b*240)]
    return d

def verify_alignment_plan(Q,aligned,text=None,*,require_actual=False):
    """Preserve exact real alignment allocation bytes, distinct from request."""
    if 'chapter_alignment_plan' not in aligned:
        # Existing supplied timing-only metadata remains review-required.
        need(not require_actual and aligned['input_sha256']['plan']==sha(Q) and not any(k in aligned for k in ('chapter_request_sha256','chapter_alignment_scope','chapter_word_alignment')),'actual canonical chapter allocation bytes required or legacy timing proposal lacks exact request binding')
        return
    need(aligned['chapter_request_sha256']==sha(Q),'foreign canonical chapter timing request hash')
    raw=aligned['chapter_alignment_plan'].encode('utf-8');src=aligned['chapter_alignment_scope'].encode('utf-8');words=aligned['chapter_word_alignment'].encode('utf-8');pins=aligned['input_sha256']
    need(W.sha(raw)==pins['plan'] and W.sha(src)==pins['scope'] and W.sha(words)==pins['words'],'actual semantic allocation/scope/word bytes changed')
    need(type(text) is str and W.sha(text.encode())==pins['text'],'foreign exact original narrator text')
    measured=AL._words(AL._json(words,'exact original measured word bytes'),text,pins,Fraction(*aligned['duration']))
    need(len(measured)==len(aligned['words']) and all(x['i']==w['i'] and x['chars']==w['chars'] and x['text']==w['text'] and [rat(x['t']),rat(x['u'])]==w['time'] for x,w in zip(measured,aligned['words'])),'actual measured original word spans changed')
    plan=AL._json(raw,'canonical chapter allocation');scope=AL._json(src,'canonical chapter source scope')
    AL.shape(scope,'format version source_ids','source scope');AL.header(scope,'narration-source-scope-1')
    need(scope['source_ids']==list(dict.fromkeys(u for z in Q['shots'] for u in z['source_ids'])),'actual source allocation scope differs')
    AL.shape(plan,'format version text_sha256 audio_sha256 words_sha256 scope_sha256 beats silences','semantic plan');AL.header(plan,'narration-semantic-plan-1')
    need(all(plan[k+'_sha256']==pins[k] for k in ('text','audio','words','scope')),'actual semantic allocation pins differ')
    # Re-run exact AL allocation and cut selection from original measured
    # duration metadata. Actual PCM duration/word observations remain a
    # distinct independent current reviewer gate, never this pure replay.
    duration=Fraction(*aligned['duration']);clock=AL.MotionClock(Fraction(240),AL.exact_index(duration*240,'exact chapter narrator duration')+1)
    _,allocated,_=AL._plan(plan,scope,measured,duration,pins,canonical_chapter_shots=Q['shots'])
    slices,_=AL._cuts(allocated,measured,clock)
    need([x['native_range'] for x in aligned['shots']]==[[v.start_i,v.end_i] for v in slices],'actual allocation shared-grid cut replay differs')

    need(len(plan['beats'])==len(aligned['beats']),'actual allocation beat roster differs')
    actual=[]
    for b,g in zip(plan['beats'],aligned['beats']):
        AL.shape(b,'id source_ids word_range shots','beat')
        need(all(b[k]==g[k] for k in ('id','source_ids','word_range')) and [s['id'] for s in b['shots']]==g['shot_ids'],'actual allocation/source cohort differs')
        for sh in b['shots']:
            AL.shape(sh,'id source_ids word_range fixed_silence','shot');actual.append((b['id'],sh))
    need(len(actual)==len(aligned['shots']),'actual allocation shot roster differs')
    for (bid,sh),row in zip(actual,aligned['shots']):
        need(bid==row['beat_id'] and all(sh[k]==row[k] for k in ('id','source_ids','word_range')),'actual source/word allocation differs')
        if sh['word_range'][0]==sh['word_range'][1]:
            need(sh['fixed_silence'] is not None and AL.timepair(sh['fixed_silence'],sh['id'])==tuple(Fraction(*x) for x in row['time']),'actual fixed silent-shot duration differs')
        else:need(sh['fixed_silence'] is None,'speaking shot cannot receive invented fixed silence')
    # Compare each actual authored measured gap with all its projected shot
    # fragments. Exact partition already checked by PT.intervals.
    gaps=plan['silences'];rows=aligned['silence_obligations'];seen=[]
    need(type(gaps) is list and len({g['id'] for g in gaps})==len(gaps),'duplicate original gap allocation')
    for g in gaps:
        AL.shape(g,'id time kind intent source_ids','silence')
        fragments=sorted([x for x in rows if x['id']==g['id']],key=lambda x:Fraction(*x['time'][0]))
        start,end=AL.timepair(g['time'],g['id']);cursor=start
        for x in fragments:
            a,b=[Fraction(*v) for v in x['time']];need(a==cursor<b and all(x[k]==g[k] for k in ('kind','intent','source_ids')),'original gap allocation or fragment changed');cursor=b
            seen.append((x['id'],x['shot_id']))
        need(cursor==end,'original gap not completely allocated')
    need(len(seen)==len(rows) and set(seen)=={(x['id'],x['shot_id']) for x in rows},'foreign or duplicate original silence fragment')

def align_chapter(q,S,R,text_bytes,audio_bytes,words_bytes,scope_bytes,plan_bytes,pins,*,physical_beat_windows=None):
    """Exact chapter-aware entry to existing measured alignment kernel.
    No audio generation, no source/reviewer grant. Caller must have separate
    permission to read original audio bytes.
    """
    _,Q=request(q,S,R)
    out=AL._align(text_bytes,audio_bytes,words_bytes,scope_bytes,plan_bytes,pins,240,canonical_chapter_shots=Q['shots'])
    out.update(chapter_request_sha256=sha(Q),chapter_alignment_plan=plan_bytes.decode('utf-8'),chapter_alignment_scope=scope_bytes.decode('utf-8'),chapter_word_alignment=words_bytes.decode('utf-8'))
    if physical_beat_windows is not None:out['chapter_physical_beat_windows']=physical_beat_windows
    verify_alignment_plan(Q,out,text_bytes.decode('utf-8'),require_actual=True)
    return out

def fit(q,S,R,text,aligned):
    N,Q=request(q,S,R)
    verify_alignment_plan(Q,aligned,text)
    C,total,_=PT.intervals(aligned);need(C.hz==240,'exact 240 Hz global narrator clock required')
    need(type(text) is str and W.sha(text.encode())==aligned['input_sha256']['text'],'foreign narrator transcript')
    words=aligned['words'];tokens=AL.lexical(text)
    need(len(words)==len(tokens) and all(w['i']==i and w['chars']==[a,b] and w['text']==t for i,(w,(a,b,t)) in enumerate(zip(words,tokens))),'missing or stale exact original narrator words')
    for row in words+aligned['silence_obligations']:
        expected_native=[rat(Fraction(*v)*240) for v in row['time']]
        need(row['native_exact']==expected_native,'foreign exact native word/gap time')
        NP.sample_span(row) # exact 48 kHz integral sample range
    import unicodedata
    for g in aligned['silence_obligations']:
        intent=g['intent'];visible=[c for c in intent if c not in AL._BLANK_GLYPHS and unicodedata.category(c)[0] in 'LNPS'] if isinstance(intent,str) else []
        need(g['kind'] in AL.KINDS and len(visible)>=8 and any(unicodedata.category(c)[0] in 'LN' for c in visible),'silence requires explicit meaningful visual intent')
    actual=aligned['shots'];expected=Q['shots'];need(len(actual)==len(expected) and all(all(a[k]==b[k] for k in ('id','beat_id','source_ids')) for a,b in zip(actual,expected)),'foreign or omitted canonical chapter shot')
    B=aligned['beats'];groups=[]
    for sh in actual:
        if groups and groups[-1][0]['beat_id']==sh['beat_id']:groups[-1].append(sh)
        else:groups.append([sh])
    want=[dict(id=g[0]['beat_id'],shot_ids=[s['id'] for s in g],source_ids=list(dict.fromkeys(u for s in g for u in s['source_ids'])),word_range=[g[0]['word_range'][0],g[-1]['word_range'][1]],native_range=[g[0]['native_range'][0],g[-1]['native_range'][1]]) for g in groups]
    need(B==want,'global narrator beat/shot/source partition differs')
    allocations=aligned.get('chapter_physical_beat_windows')
    if 'physical_beats' in Q:
        need(type(allocations) is list and len(allocations)==len(Q['physical_beats']),'explicit exact physical beat windows required for multi-beat/shot cohort')
        for base,a in zip(Q['physical_beats'],allocations):
            need(type(a) is dict and set(a)==set(base)|{'native_range'} and all(a[k]==v for k,v in base.items()),'foreign or reordered physical beat window')
            v=a['native_range'];need(type(v) is list and len(v)==2 and all(type(i) is int and i%20==0 for i in v) and v[0]<v[1],'physical beat window requires exact shared native grid')
    else:need(allocations is None,'unexpected physical beat window override on simple canonical shot')
    silent=[]
    for sh in actual:
        if sh['word_range'][0]!=sh['word_range'][1]:continue
        g=[x for x in aligned['silence_obligations'] if x['shot_id']==sh['id']]
        need(g and set(sh['source_ids'])<={u for x in g for u in x['source_ids']},'silent shot requires exact all source visual carry gap references')
        silent.append(dict(shot=sh['id'],source_ids=sh['source_ids'],native_range=sh['native_range'],gap_ids=[x['id'] for x in g]))
    need(all(Fraction(s['word_range'][1]-s['word_range'][0])<=3*Fraction(*s['duration']) for s in actual),'narrator exceeds checked words per second')
    # Reusable original word/gap and source meaning review request. Omitted
    # credit-only units are explicit non-story exclusions, not visual evidence.
    tasks=[dict(id='unit:'+u['id'],unit=u['id'],kind='unit',source=u) for u in S['units'] if u['id'] not in Q['credit_only_source_units']]
    tasks.extend(dict(id='event:'+e['id'],unit=e['unit'],kind='event',source=e) for e in story.ledger(R))
    tasks.extend(dict(id='relation:'+str(i),unit=r['unit'],kind='relation',source=r) for i,r in enumerate(R['relations']) if r['unit'] not in Q['credit_only_source_units'])
    for n in N['scenes']:
        for i,e in enumerate(n['plan']['reader'].get('source_effects',[])):
            anchor=e.get('relation',e.get('source'))
            need(type(anchor) is dict and anchor.get('unit'),'unbound local chapter source effect')
            tasks.append(dict(id='effect:'+n['scene']+':'+str(i),unit=anchor['unit'],kind='effect',source=e))
    need(len({x['id'] for x in tasks})==len(tasks) and all(t['unit'] in {u for sh in expected for u in sh['source_ids']} for t in tasks),'source meaning task has no exact retained scene scope')
    review_scope=dict(format=FORMAT+'-independent-review-request',source_sha256=S['sha256'],reading_sha256=X.sha(R),request_sha256=q['request_sha256'],input_sha256=aligned['input_sha256'],total_samples=C.terminal_i*200,shots=actual,words=[dict(word=w,samples=NP.sample_span(w)) for w in words],gaps=[dict(gap=g,samples=NP.sample_span(g)) for g in aligned['silence_obligations']],source_tasks=tasks,excluded_credit_units=Q['credit_only_source_units'])
    if allocations is not None or silent:
        review_scope['visual_timing_windows']=dict(physical_beats=allocations or [],silent_shots=silent)
    rows=[];all_words=[];all_gaps=[];at=0
    for n in N['scenes']:
        sid=n['scene'];p=n['plan']
        ids=[i for i,x in enumerate(expected) if x['scene']==sid];need(ids,'missing canonical scene')
        shots=[actual[i] for i in ids];lo=shots[0]['native_range'][0];hi=shots[-1]['native_range'][1]
        first=shots[0]['word_range'][0];last=shots[-1]['word_range'][1]
        need(lo==at,'scene narrator windows not contiguous')
        dt=Fraction(lo,240);lc=copy.deepcopy(aligned);lc.update(duration=rat(Fraction(hi-lo,240)),samples_n=hi-lo+1,export_frames={str(r):(hi-lo)*r//240 for r in (24,48,60)})
        local_shots=[];local_beats=[];local_words=[];local_gaps=[];fragments=[]
        m={x['id']:x for x in expected if x['scene']==sid}
        for s in shots:
            k=m[s['id']];a,b=[i-lo for i in s['native_range']]
            u=shift_time(s,dt);u.update(id=k['local_shot'],beat_id=k['local_beat'],native_range=[a,b],word_range=[x-first for x in s['word_range']],exposure_requests={str(r):dict(frame_range=[a*r//240,b*r//240],frames=(b-a)*r//240,drawing_cadence=None,authority='timing-request-only') for r in (24,48,60)})
            local_shots.append(u)
            if local_beats and local_beats[-1]['id']==u['beat_id']:
                g=local_beats[-1];g['source_ids']=list(dict.fromkeys(g['source_ids']+u['source_ids']));g['word_range'][1]=u['word_range'][1];g['native_range'][1]=u['native_range'][1];g['shot_ids'].append(u['id'])
            else:local_beats.append(dict(id=u['beat_id'],source_ids=u['source_ids'],word_range=list(u['word_range']),shot_ids=[u['id']],native_range=list(u['native_range'])))
        if allocations is not None:
            aa=[x for x in allocations if x['scene']==sid];cursor=lo
            for x in aa:
                a,b=x['native_range'];need(a==cursor and b<=hi,'physical beat allocation gap, overlap or scene escape');cursor=b
                need(x['shots']==[z['local_shot'] for z in expected if z['scene']==sid and any(sh['id']==z['id'] and sh['native_range'][0]<b and sh['native_range'][1]>a for sh in shots)],'physical beat allocation changes original source shot ownership')
            need(cursor==hi,'physical beat allocation leaves scene tail')
            lc['chapter_physical_beat_windows']=[dict(beat=x['beat'],source_ids=x['source_ids'],native_range=[v-lo for v in x['native_range']]) for x in aa]
        for w in words[first:last]:
            k=m[w['shot_id']];u=shift_time(w,dt);u.update(i=w['i']-first,shot_id=k['local_shot'],beat_id=k['local_beat']);local_words.append(u);all_words.append(w['i']);fragments.append(dict(kind='NARRATOR_WORD',original=w,local=u))
        # A cross-scene gap's original refs remain in the global record. Local
        # metadata contains only the exact intersection with this scene.
        local_units={u for sh in local_shots for u in sh['source_ids']}
        for g in aligned['silence_obligations']:
            if g['shot_id'] not in m:continue
            k=m[g['shot_id']];u=shift_time(g,dt);u.update(shot_id=k['local_shot'],beat_id=k['local_beat'],source_ids=[x for x in g['source_ids'] if x in local_units])
            need(u['source_ids'],'global gap has no explicit scene-local source ownership')
            local_gaps.append(u);all_gaps.append((g['id'],g['shot_id']));fragments.append(dict(kind='NO_NARRATOR_SPEECH_GAP',original=g,local=u))
        lc.update(shots=local_shots,beats=local_beats,words=local_words,silence_obligations=local_gaps)
        ar=AL.canonical(lc)
        try:fitplan,proof=PT.compile_chapter_projection(q,S,R,sid,ar)
        except PT.Refused as ex:raise Refused(sid+': exact measured narration window infeasible: '+str(ex)) from ex
        need(fitplan['actions']==p['actions'] and fitplan['reader']==p['reader'] and fitplan['source']==p['source'],'retime changed original independent semantic actions/readers')
        source_panels=[]
        for sh,k in zip(fitplan['shots'],[m[x['id']] for x in shots]):
            old=next(v for v in p['shots'] if v['id']==sh['id'])
            need(sh['units']==old['units']==k['source_ids'] and sh['focus']==old['focus'] and sh['part']==old['part'] and set(old['extra'])<=set(sh['extra']),'retime lost source shot/panel visibility')
            source_panels.append(dict(local_shot=sh['id'],global_shot=k['id'],panels=k['panels'],units=sh['units'],local_frames=sh['f'],global_frames=[lo//10+x for x in sh['f']]))
        rows.append(dict(scene=sid,location=n['location'],natural_local_sha256=n['local_sha256'],natural_plan_sha256=p['plan_sha256'],retimed_plan=fitplan,timing_proof=proof,source_panels=n['panels'],shots=source_panels,
            source_action_map=[dict(x,measured_local_timing=fitplan['timing']['actions'][x['local_action']]) for x in n['action_map']],local_native_range=[0,hi-lo],global_native_range=[lo,hi],global_frames=[lo//10,hi//10],original_word_range=[first,last],fragments=fragments,global_pcm_samples=[lo*200,hi*200],diegetic_elapsed=None,transport=None))
        at=hi
    need(at==C.terminal_i and all_words==list(range(len(words))) and len(all_gaps)==len(set(all_gaps)) and set(all_gaps)=={(x['id'],x['shot_id']) for x in aligned['silence_obligations']},'global narrator partition missing, duplicated or overlapping')
    return CN.sealed(dict(format=FORMAT,request=Q,alignment_sha256=W.sha(AL.canonical(aligned)),original_input_sha256=aligned['input_sha256'],source_schedule_sha256=N['schedule_sha256'],
        global_native_range=[0,at],global_pcm_samples=[0,at*200],sample_rate=48000,exports=aligned['export_frames'],independent_review_scope=review_scope,scenes=rows,edits=[dict(from_scene=a['scene'],to_scene=b['scene'],at_native=a['global_native_range'][1],diegetic_elapsed=None,transport=None) for a,b in zip(rows,rows[1:])],
        authority='SOURCE_BOUND_ALIGNED_CLOCK_PROPOSAL_ONLY',actual_pcm_verified=False,independent_narrator_review_verified=False,metric_or_physical_verified=False,production_blocking=True,production_release=False),'timing_sha256')

def verify(q,S,R,text,aligned,output):
    need(fit(q,S,R,text,aligned)==output,'stale or forged chapter-local narrator timing successor');return output

def validate_review(output,text,review):
    """Review vocabulary validation only; no independent signature/PCM proof."""
    need(output.get('format')==FORMAT and output.get('timing_sha256')==X.sha({k:v for k,v in output.items() if k!='timing_sha256'}),'invalid timing record')
    Q=output['independent_review_scope'];r=copy.deepcopy(review)
    if 'visual_timing_windows' in Q:
        w=r.pop('visual_timing_windows',None)
        need(type(w) is dict and set(w)=={'scope','decision','observed'} and w['scope']==Q['visual_timing_windows'] and w['decision']=='EXACT_SOURCE_EDITORIAL_VISUAL_TIMING_ACCEPTED','independent physical beat/silent-shot editorial timing review required')
        from narration import source_review as SR
        SR.statement(w['observed'])
        base=NP.review_scope(Q,text,r);base['visual_timing_windows']=w
        # Preserve the actual provided exact reviewer record in the signature.
        base['review']=review
        return base
    return NP.review_scope(Q,text,r)

MEASURED='INDEPENDENT_ORIGINAL_NARRATOR_EDITORIAL_CLOCK_NOT_DIEGETIC_TIME'
def schedule_from_reviewed(q,S,R,record):
    """Exact source schedule successor, pure and non-authorizing.

    Registered caller must separately replay current CNTR review/PCM gate.
    Do not accept a local re-sealed timing proposal or a naked 'verified' flag.
    """
    need(record.get('format')=='approved-chapter-scene-narration-timing-1' and record.get('reviewed_global_original_clock') is True and record.get('actual_pcm_identity_replayed') is True and record.get('metric_geometry_reapproval_required') is True and record.get('production_release') is False,'current independently reviewed original chapter narrator clock required')
    md=record['source_metadata'];d=Tverify(q,S,R,md,record['timing'])
    need(record['original_pcm']['raw_sha256']==d['original_input_sha256']['audio'] and record['original_pcm']['samples_per_channel']==d['global_pcm_samples'][1] and record['original_pcm']['rate']==48000,'foreign original independently measured sample clock')
    N,_=request(q,S,R);out=copy.deepcopy(N);out.pop('schedule_sha256')
    out.update(new_frames=d['global_native_range'][1]//10,native_range=d['global_native_range'],exports=d['exports'],authority=MEASURED,narration_timing_sha256=d['timing_sha256'])
    for scene,timed in zip(out['scenes'],d['scenes']):
        need(scene['scene']==timed['scene'] and scene['local_sha256']==timed['natural_local_sha256'],'foreign timing scene predecessor')
        scene.pop('local_sha256');scene.update(plan=timed['retimed_plan'],new_global_frames=timed['global_frames'],authority=MEASURED,narration_timing_sha256=d['timing_sha256'])
        scene['action_map']=[dict(x,local_timing=x['measured_local_timing']) for x in timed['source_action_map']]
        scene['shots']=[dict(local_shot=x['local_shot'],panels=x['panels'],units=x['units'],local_frames=x['local_frames']) for x in timed['shots']]
        scene.update(local_sha256=X.sha(scene))
    for i,e in enumerate(out['edits']):
        e['at_frame']=d['scenes'][i]['global_frames'][1]
        need(e['diegetic_elapsed'] is None and e['transport'] is None,'editorial time cannot prove travel')
    return CN.sealed(out,'schedule_sha256')

def Tverify(q,S,R,md,out):
    need(type(md) is dict and set(md)=={'format','text','alignment'} and md['format']=='scene-narration-alignment-metadata-1','exact original chapter narrator metadata required')
    return verify(q,S,R,md['text'],md['alignment'],out)
