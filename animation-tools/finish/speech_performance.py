"""Exact source speech treatment and independently measured phoneme metadata.
Narrator-only recap never drives actor lips. Diegetic rows are diagnostic
mouth drawing obligations only, not generated speech, mix or animation.
"""
from fractions import Fraction
import re,copy
from plan import schema as X
from narration import align as AL
from grey3d.motion3_clock import MotionClock
from motion import worker as W
RULES='source-speech-performance-1'
KIND='speech-performance-draft'
MODES={'narrator_only','diegetic_dialogue','silent_source'}
# Explicit supported ARPAbet → coarse drawing role. Reviewer supplies every
# measured phone, boundaries and exact shape classification. No G2P or ASR.
PHONE={}
for shape,phones in {'MBP':'M B P','FV':'F V','L':'L','AI':'AA AE AH AY','E':'EH EY IH IY','O':'AO OW OY','U':'UH UW','WQ':'W','R':'R ER','TH':'TH DH','SH':'SH ZH CH JH','C':'D T S Z K G N NG HH Y','AW':'AW'}.items():
    for phone in phones.split():PHONE[phone]=shape
VOWELS={'AA','AE','AH','AO','AW','AY','EH','ER','EY','IH','IY','OW','OY','UH','UW'}
def need(v,msg):
    if not v:raise ValueError(msg)
def roster(p):
    need(p['format']=='plan-2' and p['plan_sha256']==X.sha({k:v for k,v in p.items() if k!='plan_sha256'}),'stale source speech plan')
    units={x['id']:x for x in p['source']['units']};actors={x['id'] for x in p['characters']};rows=[]
    for e in p['reader']['events']:
        if not e.get('words') and e.get('verb') not in ('speak','shout'):continue
        need(e['verb'] in ('speak','shout') and e['actor'] in actors and e['unit'] in units,'foreign speech event or speaker')
        a=[a for a in p['actions'] if a['role']=='told' and a['event']==e['id']]
        need(len(a)==1 and all(a[0][k]==e[k] for k in ('actor','unit','verb','words')),'source speech action missing or wrong speaker')
        prov=a[0]['prov'];u=units[e['unit']];lo,hi=prov['span']
        need(prov['kind']=='source' and prov['unit']==e['unit'] and type(lo)==type(hi)==int and 0<=lo<hi<=len(u['text']) and u['text'][lo:hi]==prov['quote']==e['quote'],'source dialogue quote/span differs')
        where=[s['id'] for s in p['shots'] if a[0]['id'] in s['actions'] and e['unit'] in s['units']]
        need(len(where)==1,'source speech missing exact sole told action shot')
        rows.append(dict(event=e['id'],actor=e['actor'],unit=e['unit'],action=a[0]['id'],shot=where[0],words=e.get('words'),source=copy.deepcopy(prov),frame_window=p['timing']['actions'][a[0]['id']]['f']))
    need(len(rows)==len({r['event'] for r in rows}),'duplicate source speech event')
    return rows
def treatment(p,intent):
    need(intent.get('format','audio-intent-1')=='audio-intent-1','wrong speech intent format')
    rows=roster(p);mode=intent.get('source_speech')
    need(mode is None or mode in MODES,'unknown source speech treatment')
    if rows:need(mode is not None,'explicit source speech requires exact narrator-only, silent or independently aligned diegetic treatment')
    if mode=='narrator_only':need(intent.get('narration')=='spoken','narrator-only recap needs actual supplied spoken narration')
    if mode=='silent_source':need(intent.get('narration')=='wordless','silent source treatment conflicts with narration')
    # No unreviewed wordless source omission accepted by the production shot
    # adapter; silent source semantics and actual visible dialogue remain held.
    return dict(mode=mode or 'no_source_speech',events=rows,mouth='NO_DIEGETIC_LIP_SYNC' if mode=='narrator_only' else 'HOLD_SPEECH_PERFORMANCE' if rows else 'NO_SPEECH_EVENT',audio_authority='NONE')
def validate_diegetic(review,base,al,p):
    """Called inside independent signed original word/meaning review.
    Each spoken role explicitly identifies the source event + actual original
    PCM word spans. Nothing is filled by a language/phoneme model.
    """
    rows=review.get('diegetic',[]);need(type(rows) is list,'diegetic review roster must be explicit list')
    events={r['event']:r for r in roster(p)};seen=set();used=set();out=[]
    for d in rows:
        need(type(d) is dict and set(d)=={'event','actor','word_range','phones','observed'} and isinstance(d['observed'],str) and len(d['observed'].strip())>=8,'exact independent diegetic speaker observation missing')
        e=events.get(d['event']);need(e and e['words'] and d['actor']==e['actor'] and d['event'] not in seen,'foreign, duplicate or unspecified source speaker')
        seen.add(d['event']);a,b=d['word_range'];need(type(a)==type(b)==int and 0<=a<b<=len(al['words']) and not used&set(range(a,b)),'invalid or overlapping actual word range')
        used.update(range(a,b));w=al['words'][a:b];expected=[v[2] for v in AL.lexical(e['words'])]
        need([x['text'] for x in w]==expected,'supplied spoken words do not exactly match source quoted words; translation/summary not diegetic')
        claims=[c for c in review['claims'] if c['word_range']==[a,b] and c['decision']=='SUPPORTED_ASSERTION' and 'event:'+e['event'] in c['task_ids']]
        need(len(claims)==1,'diegetic words require same exact independently reviewed source event claim')
        scope={x['id']:set(x['source_ids']) for x in al['shots']};need(all(e['unit'] in scope.get(x['shot_id'],set()) for x in w),'diegetic word appears in another source unit')
        phones=d['phones'];need(type(phones) is list and bool(phones),'complete independent phone timing required')
        j=0;actual=[]
        for i in range(a,b):
            t,z=base['words'][i]['samples'];cursor=t
            while j<len(phones) and phones[j].get('word')==i:
                x=phones[j];need(set(x)=={'word','phone','samples','viseme','observed'} and isinstance(x['observed'],str) and len(x['observed'].strip())>=8,'missing exact phone observation')
                raw=x['phone'];need(isinstance(raw,str) and re.fullmatch(r'[A-Z]{1,2}[012]?',raw),'unsupported observed phoneme system')
                phone=raw.rstrip('012');need(phone in PHONE and (raw==phone or phone in VOWELS) and x['viseme']==PHONE[phone],'unsupported phone/viseme or mismatched measured shape')
                c,h=x['samples'];need(type(c)==type(h)==int and cursor==c<h<=z,'phoneme gap, overlap, foreign or guessed sample clock')
                actual.append(dict(word=i,phone=raw,samples=[c,h],viseme=x['viseme']));cursor=h;j+=1
            need(cursor==z,'missing measured phonemes in exact supplied word')
        need(j==len(phones),'foreign phoneme tail or reordered words')
        out.append(dict(**e,word_range=[a,b],samples=[base['words'][a]['samples'][0],base['words'][b-1]['samples'][1]],phones=actual))
    return out
def native(p,motion,base,al,review):
    """Exact source-local desired drawing roles at native sample instants.
    No motion or face deformation, no audible scheduling. Incomplete state,
    novel phonemes, offscreen visibility or separate source assets stay held.
    """
    events=validate_diegetic(review,base,al,p);C=MotionClock.from_motion(motion);C.require_ticks(motion['samples'])
    need(Fraction(*al['hz'])==C.hz and al['samples_n']==C.samples_n and Fraction(*al['duration'])==C.duration,'source voice/native clock differs')
    samples=Fraction(48000,C.hz);need(samples.denominator==1,'nonexact native/PCM sample mapping')
    step=samples.numerator;per=C.hz/Fraction(*p['fps']);need(per.denominator==1,'source plan clock cannot map to native')
    actors={a['id'] for a in p['characters']};need(actors==set(motion['presence']),'actor lifecycle roster differs')
    V=X.View(p);tracks={};holds=[];wanted={r['event'] for r in events}
    for e in roster(p):
        if e['event'] not in wanted:holds.append(dict(event=e['event'],reason='no exact separately observed diegetic speaker/word/phoneme evidence; no lip request'))
    for e in events:
        if any(u['unit']==e['unit'] for u in p.get('unresolved',[])):
            holds.append(dict(event=e['event'],reason='source speech unit still unresolved; no actor mouth request'));continue
        a,b=e['frame_window'];lo=int(a*per)*step;hi=int(b*per)*step
        if not lo<=e['samples'][0]<e['samples'][1]<=hi or not all(w['shot_id']==e['shot'] for w in al['words'][e['word_range'][0]:e['word_range'][1]]):
            holds.append(dict(event=e['event'],reason='measured voice lies outside source action window; replan, no invented timing'));continue
        person=e['actor'];start=e['samples'][0]//step;end=(e['samples'][1]+step-1)//step;ps=e['phones'];rr=[];bad=False
        # Every intersecting native interval, not just ticks where actor
        # happens to be visible, must have independently present source body.
        for i in range(start,min(end+1,C.samples_n)):
            present=[z for z in motion['presence'][person] if z['i'][0]<=i<=z['i'][1]]
            if len(present)!=1 or present[0]['state']!='present' or person not in motion['samples'][i]['actors']:bad=True;break
        prior=V.before[e['action']]['people'].get(person,{})
        after=V.after[e['action']]['people'].get(person,{})
        states=[prior,after]+[V.after[aid]['people'].get(person,{}) for aid in V.order if start<=V.T[aid]['effect']*per<=end]
        if bad or any(str(st.get('condition','')).lower() in ('dead','unconscious','absent') or st.get('present') is not True or st.get('conscious') is not True for st in states):
            holds.append(dict(event=e['event'],reason='speaker native presence or source condition unresolved'));continue
        for i in range(start,min(end,C.terminal_i)):
            t=i*step;hits=[x for x in ps if x['samples'][0]<=t<x['samples'][1]]
            need(len(hits)<=1,'overlapping measured phones')
            rr.append(dict(i=i,sample=t,viseme=hits[0]['viseme'] if hits else None,phone=hits[0] if hits else None,actor=person,event=e['event'],authority='MEASURED_PHONE_AT_NATIVE_TICK' if hits else 'BETWEEN_WORDS_OR_SUBTICK_NO_GUESSED_MOUTH'))
        tracks[e['event']]=rr
    return dict(format=RULES,authority='DIAGNOSTIC_ORIGINAL_DIEGETIC_MOUTH_REQUESTS_ONLY',art_approved=False,audio_authorized=False,production_eligible=False,hz=[C.hz.numerator,C.hz.denominator],samples_n=C.samples_n,events=events,tracks=tracks,holds=holds)

def reviewed_voice(m,plan_id,nset):
    from narration import source_review as SR
    from finish import sound_master as SM
    A=m.d['artifacts'];need(A[plan_id]['kind']=='plan-2' and not A[plan_id].get('draft') and A[nset]['kind']=='narration','exact selected source plan and supplied narration required')
    SM.security_closure(m,[plan_id,nset])
    proof=SR.verify(m,nset);need(proof is not None,'independent supplied speech review missing')
    w=proof['witness'];refs=w['scope']['inputs'];want=SR.derive(m,nset,*(refs[k]['id'] for k in ('original_plan','source','reader')))
    p=W.exact_json(SM.read(m.file(plan_id),A[plan_id]['sha256']),'approved retimed plan')
    timing=[r['id'] for r in A[plan_id]['parents'] if A[r['id']]['kind']==SR.KIND]
    need(len(timing)==1 and not A[timing[0]].get('draft') and W.exact_json(SM.read(m.file(timing[0]),A[timing[0]]['sha256']),'reviewed source timing')==want and want['plan']==p,'speech source differs from actual reviewed timing successor')
    return p,proof,timing[0]
def reviewed_narrator(m,plan_id,intent_id,nset):
    """Reusable source-speech disposition for exact stage/body planning; no
    lip/audio generation, actual body/performance acceptance still separate."""
    from narration import source_review as SR
    from finish import sound_master as SM
    A=m.d['artifacts'];need(A[intent_id]['kind']=='audio-intent' and not A[intent_id].get('draft'),'exact original audio intent required')
    SM.security_closure(m,[intent_id])
    intent=W.exact_json(SM.read(m.file(intent_id),A[intent_id]['sha256']),'source audio intent')
    need(intent.get('format')=='audio-intent-1' and intent.get('effects') is True and isinstance(intent.get('reason'),str) and intent['reason'].strip(),'explicit original audio intent absent')
    p,proof,timing=reviewed_voice(m,plan_id,nset);w=proof['witness'];t=treatment(p,intent)
    need(t['mode']=='narrator_only' and not w['review'].get('diegetic'),'explicit narrator-only recap cannot use diegetic actor voice')
    disp={x['task_id']:x for x in w['review']['source_dispositions']};rows=[]
    for e in t['events']:
        d=disp.get('event:'+e['event']);need(d and d['decision'] in ('NARRATED','VISUAL_CARRY_REQUIRED'),'missing exact source speech disposition')
        rows.append(dict(**e,reviewed_source_disposition=copy.deepcopy(d),mouth_policy='NO_DIEGETIC_LIP_SYNC_KEEP_SOURCE_EXPRESSION',body_authority='NONE'))
    return dict(format='reviewed-narrator-source-speech-1',mode='narrator_only',inputs={k:SR.pin(m,i) for k,i in [('plan',plan_id),('intent',intent_id),('narration',nset),('reviewed_timing',timing)]},review_sha256=W.sha(W.canon(proof)),events=rows,authority='SOURCE_SPEECH_TREATMENT_ONLY_NO_BODY_OR_AUDIO_APPROVAL')
def derive_registered(m,ids):
    """Exact selected native/source role replay, signed witness only. No audio
    output or phoneme inference. Narrator-only source cannot be recast."""
    from narration import source_review as SR
    from finish import sound_master as SM
    A=m.d['artifacts'];need(len(ids)==5,'exact five speech performance role inputs required')
    kinds={'plan-2':'plan','stage':'stage','motion':'motion','audio-intent':'intent','narration':'narration'}
    need({A[i]['kind'] for i in ids}==set(kinds),'missing/foreign exact speech role')
    selected={kinds[A[i]['kind']]:i for i in ids};docs={k:W.exact_json(SM.read(m.file(i),A[i]['sha256']),'exact speech '+k) for k,i in selected.items()}
    SM.security_closure(m,ids)
    p,st,mot,intent=(docs[k] for k in ('plan','stage','motion','intent'));n=selected['narration']
    need(st.get('source',{}).get('plan_sha256')==p['plan_sha256'] and mot.get('parents',{}).get('stage')==W.sha(W.canon(st)),'native speech plan/stage/motion lineage differs')
    need(selected['plan'] in m._upstream(selected['stage']) and selected['stage'] in m._upstream(selected['motion']),'detached speech stage/motion')
    pp,proof,timing=reviewed_voice(m,selected['plan'],n);need(pp==p,'registered source plan differs')
    w=proof['witness'];refs=w['scope']['inputs']
    base,al,_,_,_,*_=SR.scope(m,n,*(refs[k]['id'] for k in ('original_plan','source','reader')))
    t=treatment(p,intent);review=w['review']
    if t['mode']=='diegetic_dialogue':
        d=native(p,mot,base,al,review)
        d['holds'].append(dict(reason='actual separate diegetic supplied voice mix, visible mouth art and independent listening are not authorized/built; no dialogue audio scheduled'))
    elif t['mode']=='narrator_only':
        need(not review.get('diegetic'),'actor diegetic voice proof cannot become narrator-only recap')
        disp={x['task_id']:x for x in review['source_dispositions']}
        need(all('event:'+e['event'] in disp for e in t['events']),'unreviewed source speaker disposition')
        d=dict(format=RULES,authority='NARRATOR_ONLY_NO_LIP_SYNC',art_approved=False,audio_authorized=False,production_eligible=False,events=t['events'],tracks={},holds=[dict(reason='source speech conveyed by narrator or explicit visual carry; no actor lip sync')])
    else:raise ValueError('no explicit source speech performance mode')
    d.update(inputs={k:SR.pin(m,i) for k,i in selected.items()},review_sha256=W.sha(W.canon(proof)),treatment=t)
    return d
def gate(c):
    from world import state_gate as WG
    from narration import timing_record as T
    def line(v,msg,kind='measured'):
        x=T.line(c,'SPEECH-01',v,msg,kind);x['evidence'].update(checker='finish/speech_performance.py',checker_version=RULES);return x
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a.get('draft') is True,'speech performance must be diagnostic')
        ids=[r['id'] for r in a['parents'] if S[r['id']][0]['kind']!='code']
        d=derive_registered(m,ids);need(W.canon(d)==W.canon(WG.read(c.file)),'speech performance differs from exact independent source replay')
        need(WG.snapshot(c)[1]==S,'speech performance lineage changed')
        return [line('PASS','exact supplied speech/source actor/word/native mouth obligations only'),line('NEEDS REVIEW','actual independent character mouth art, separate approved diegetic listening/mix when applicable, no production speech authority','declared')]
    except (Exception,SystemExit) as e:return [line('FAIL',e)]
REGISTRY=[dict(id='SPEECH-01',family='source-speech-performance',purpose='exact independent speaker/source word/phone/native performance obligations; narrator never drives lips',applies_to=['studio'],inputs=['plan-2','motion-3','narration-set-1','audio-intent-1'],unit='item',tolerance='exact source and original sample/phoneme witness plus actor lifecycle',tolerance_source='independent source and supplied voice observation',department='finishing',severity='blocking',checker='finish/speech_performance.py:gate',controls=['speech_performance:test_actual_source_diagnostic'],faults=['speech_performance:test_wrong_phone_actor_timing','speech_performance:test_narrator_only'])]
