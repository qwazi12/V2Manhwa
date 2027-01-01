"""Independent narration listening/meaning witness. No speech synthesis/ASR.
Metadata cannot prove a spoken assertion; only an enrolled independent reviewer
may attest to every aligned word/gap and each source grounded semantic claim.
"""
from fractions import Fraction
import json
from narration import align as AL, timing_record as T
from world import source_state_effects as SSE
from motion import worker as W
from finish import sound_master as SM

RULES='narration-source-witness-2'
GATE='narration-witness'
KIND='reviewed-narration-timing'
FORMAT=KIND+'-1'
ROLES=T.ROLES

def need(v,msg):
    if not v:raise ValueError(msg)
def pcm_proof(b):
    duration=AL.wav_duration(b)
    chunks={k:(a,z) for k,a,z in AL._riff_chunks(b,12,len(b)) if k in (b'fmt ',b'data')}
    ch,hz,width,align=AL._pcm_format(b,*chunks[b'fmt ']);a,z=chunks[b'data']
    need(hz==48000 and width==2 and ch in (1,2),'production requires exact supplied 48k PCM16 mono/stereo')
    return dict(raw_sha256=W.sha(b),pcm_sha256=W.sha(b[a:z]),channels=ch,rate=hz,width=width,samples_per_channel=(z-a)//align,duration=[duration.numerator,duration.denominator])
def sample(t):
    q=Fraction(*t)*48000;need(q.denominator==1,'word/gap boundary is not an exact original PCM sample');return q.numerator
def pin(m,i):
    a=m.d['artifacts'][i];return dict(id=i,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'])
def scope(m,nset,plan,source,reader):
    A=m.d['artifacts'];ids=[nset,plan,source,reader]
    need(len(set(ids))==4 and [A[i]['kind'] for i in ids]==['narration','plan-2','story-source','story-reading'],'wrong typed independent review parents')
    need({source,reader}<={r['id'] for r in A[plan]['parents']},'plan not directly bound to exact source and independent reading')
    need(m.source_ok(),'current exact source permission missing')
    def read(i):return SM.read(m.file(i),A[i]['sha256'])
    raw=read(nset);d=W.exact_json(raw,'narration set')
    need(set(d)=={'format',*ROLES} and d['format']=='narration-set-1','wrong original narration set')
    pp=[r['id'] for r in A[nset]['parents']]
    b={};role={}
    for k in ROLES:
        match=[i for i in pp if A[i]['kind']==(T.AUDIO if k=='audio' else 'data') and A[i]['sha256']==d[k]]
        need(len(match)==1,'missing/ambiguous exact original '+k);role[k]=match[0];b[k]=read(match[0])
    need(len(set(role.values()))==5 and set(pp)==set(role.values()),'foreign or duplicate narration input role')
    closure=SM.security_closure(m,ids);need(not any(A[i].get('draft') for i in closure),'draft ancestry cannot authorize narration')
    pr,sr,rr=read(plan),read(source),read(reader);P=W.exact_json(pr,'plan');S=W.exact_json(sr,'source');R=W.exact_json(rr,'reading')
    units,events,told,_=SSE.event_map(S,P,R)
    al=AL.align(*(b[k] for k in ROLES),{k:d[k] for k in ROLES},240)
    need(al['verdict']=='PASS' and not al['blocking'],'native narration timing or pace unresolved')
    need(set(units)==set(W.exact_json(b['scope'],'scope')['source_ids']),'source meaning scope omits or invents units')
    pcm=pcm_proof(b['audio']);need(pcm['duration']==al['duration'] and pcm['raw_sha256']==d['audio'],'PCM proof differs from aligned original')
    shots={s['id']:s for s in al['shots']}
    tasks=[]
    def task(kind,key,u,value):
        need(u in units,'unknown source unit for meaning obligation')
        tasks.append(dict(id=kind+':'+str(key),unit=u,source=value,kind=kind))
    for k,u in units.items():task('unit',k,k,u)
    for k,e in events.items():task('event',k,e['unit'],e)
    for j,r in enumerate(P['reader'].get('relations',[])):task('relation',j,r['unit'],r)
    for j,e in enumerate(P['reader'].get('source_effects',[])):
        r=e.get('relation',e.get('source'));need(isinstance(r,dict),'unbound source effect')
        task('effect',j,r['unit'],e)
    word=[dict(word=w,samples=[sample(t) for t in w['time']]) for w in al['words']]
    gaps=[dict(gap=g,samples=[sample(t) for t in g['time']]) for g in al['silence_obligations']]
    base=dict(format=RULES,source_scope_sha256=W.sha(W.canon(m.source_scope())),inputs={k:pin(m,i) for k,i in dict(nset=nset,original_plan=plan,source=source,reader=reader,**role).items()},pcm=pcm,alignment_sha256=W.sha(AL.canonical(al)),words=word,gaps=gaps,source_tasks=tasks)
    return base,al,shots,list(units),b,pr,sr,raw
def statement(s):
    need(isinstance(s,str) and 8<=len(s.strip())<=4000,'specific independently observed evidence required')
def row(m,nset,plan,source,reader,review):
    base,al,shots,ordered,b,*_=scope(m,nset,plan,source,reader)
    need(set(review) in ({'word_observations','gap_observations','claims','source_dispositions'},{'word_observations','gap_observations','claims','source_dispositions','diegetic'}),'incomplete independent narration review')
    for k,expected,verdict in [('word_observations',base['words'],'WORDS_AND_TIME_CONFIRMED'),('gap_observations',base['gaps'],'NO_UNTRANSCRIBED_SPEECH')]:
        rows=review[k];need(isinstance(rows,list) and len(rows)==len(expected),'incomplete independent '+k)
        for x,e in zip(rows,expected):
            need(set(x)=={'scope','decision','observed'} and x['scope']==e and x['decision']==verdict,'wrong or unresolved independent '+k);statement(x['observed'])
    tasks={t['id']:t for t in base['source_tasks']};used={};cursor=0;prior=-1;event_prior=-1;event_order=[t['id'] for t in base['source_tasks'] if t['kind']=='event'];text=b['text'].decode('utf-8')
    for c in review['claims']:
        need(set(c)=={'word_range','text','decision','task_ids','observed'},'wrong claim schema');statement(c['observed'])
        a,z=c['word_range'];need(type(a)==type(z)==int and a==cursor and a<z<=len(al['words']),'claim partition missing/duplicate/reordered words')
        words=al['words'][a:z];need(c['text']==text[words[0]['chars'][0]:words[-1]['chars'][1]],'claim changed exact transcript words')
        keys=c['task_ids'];need(isinstance(keys,list) and len(keys)==len(set(keys)) and all(k in tasks and k not in used for k in keys),'duplicate/unknown source meaning')
        need((c['decision']=='SUPPORTED_ASSERTION' and keys) or (c['decision']=='NONASSERTIVE_CONNECTIVE' and not keys),'unsupported assertion or unresolved claim')
        allowed=set.intersection(*(set(shots[w['shot_id']]['source_ids']) for w in words))
        for k in keys:
            u=tasks[k]['unit'];n=ordered.index(u)
            need(u in allowed and n>=prior,'claim source ownership or chronology conflict')
            if k in event_order:
                eidx=event_order.index(k);need(eidx>=event_prior,'source event chronology reversed within unit');event_prior=eidx
            prior=n;used[k]=[a,z]
        cursor=z
    need(cursor==len(al['words']),'unreviewed spoken claim tail')
    dispositions=review['source_dispositions'];need(isinstance(dispositions,list) and [x['task_id'] for x in dispositions]==list(tasks),'source meaning omission or reordering')
    for d in dispositions:
        need(set(d)=={'task_id','decision','word_range','shot_id','observed'},'wrong meaning disposition');statement(d['observed'])
        k=d['task_id']
        if k in used:need(d['decision']=='NARRATED' and d['word_range']==used[k] and d['shot_id'] is None,'source assertion disposition conflicts with spoken claim')
        else:need(d['decision']=='VISUAL_CARRY_REQUIRED' and d['word_range'] is None and d['shot_id'] in shots and tasks[k]['unit'] in shots[d['shot_id']]['source_ids'],'unreviewed/unowned source-only content')
    if 'diegetic' in review:
        from finish import speech_performance as SP
        SP.validate_diegetic(review,base,al,W.exact_json(SM.read(m.file(plan),m.d['artifacts'][plan]['sha256']),'original source plan'))
    return dict(rule='NRW-01',verdict='PASS',observed='Independent reviewer attests complete source meanings, spoken words/times and no omitted speech; visual carry obligations remain.',witness=dict(scope=base,review=review))
def verify(m,nset):
    r=m.verdict(nset,GATE,RULES)
    if r is None:return None
    need(r['verdict']=='PASS' and len(r['evidence'])==1,'independent narration witness not affirmative')
    e=r['evidence'][0];p=e['witness']['scope']['inputs'];need(p['nset']['id']==nset,'foreign narration witness')
    expected=row(m,nset,p['original_plan']['id'],p['source']['id'],p['reader']['id'],e['witness']['review'])
    need(W.canon(expected)==W.canon(e),'source/word/meaning witness differs from live exact evidence')
    need(json.loads((m.trust/'roles.json').read_text()).get(r['by'])=='reviewer','independent reviewer required; owner cannot substitute')
    need(m._signed(r,'reviewer',action='verdict',i=nset,gate=GATE,rule_version=RULES,finding='',decision='PASS',evidence=r['evidence'])=='','invalid/stale independent narration witness signature')
    from studio.reader_attestation import principal_identity
    from studio.source_review_identity import apart
    owner=m.d['source'];need(principal_identity(r['by']) and principal_identity(owner['by']) and principal_identity(r['by'])!=principal_identity(owner['by']),'source owner principal alias is not an independent narration reviewer')
    apart(r['key_id'],owner['key_id'])
    from manifest import Manifest
    fresh=Manifest(m.path,project=m.project,trust=m.trust)
    need(fresh.d==m.d and fresh.source_ok(),'narration source/review changed during verification')
    return expected
def derive(m,nset,plan,source,reader):
    e=verify(m,nset);need(e is not None,'missing independently signed source narration witness')
    base,al,shots,units,b,p,s,n=scope(m,nset,plan,source,reader)
    need(e['witness']['scope']==base,'review bound to different canonical source or plan')
    q,d=T.rederive(p,s,n,b)
    return dict(format=FORMAT,authority='SOURCE_NARRATION_TIMING_ONLY',source_review_sha256=W.sha(W.canon(e)),inputs=base['inputs'],plan=q,retiming=d,visual_carry=[x for x in e['witness']['review']['source_dispositions'] if x['decision']=='VISUAL_CARRY_REQUIRED'])
def finding(c,rule,v,msg):
    r=T.line(c,rule,v,msg)
    r['evidence'].update(checker='narration/source_review.py',checker_version=RULES)
    return r
def gate(c):
    try:
        m,S,a,E=T.scope(c);d=W.exact_json(c.file.read_bytes(),'reviewed narration timing')
        need(a['kind']==KIND and not a.get('draft'),'wrong reviewed timing artifact')
        refs=d['inputs'];need({i for i,x in E.items() if x['kind']!='code'}=={x['id'] for x in refs.values()},'exact direct reviewed timing roles required')
        q=derive(m,*(refs[k]['id'] for k in ('nset','original_plan','source','reader')))
        need(W.canon(q)==W.canon(d),'reviewed timing differs from independent replay')
        from studio import native_chapter_coverage as NC
        NC.check_retime_guard(m,c,'reviewed-narration-timing',[i for i,x in E.items() if x['kind']!='code'],[r['id'] for r in a.get('guard_parents',[])],q['plan'])
        return [finding(c,'NRW-02','PASS','exact complete independent narration witness and source-bound native retiming; visual carry still owed')]
    except (Exception,SystemExit) as e:return [finding(c,'NRW-02','FAIL',e)]

REGISTRY=[dict(id='NRW-02',family='narration-source-review',purpose='complete independently signed narration/source review and exact retiming replay',applies_to=['studio'],inputs=['narration-set-1','story-source-1','reading-1','plan-2'],unit='item',tolerance='exact current original source, words, PCM and approved review',tolerance_source='exact original source and enrolled independent reviewer',department='sound',severity='blocking',checker='narration/source_review.py:gate',controls=['narration_source_review:test_signed_control'],faults=['narration_source_review:test_changed_original_bytes','narration_source_review:test_owner_not_reviewer','narration_source_review:test_reject_missing_and_wrong_claim'])]
