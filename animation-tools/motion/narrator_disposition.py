"""Exact source narrator treatment and separately reviewed body choreography.

This is source/body-treatment metadata, never actual sound, lip animation,
fabricated movement or film approval. Registered creation must independently
verify reviewed narration and a separate current human body review.
"""
import copy,hashlib,json,unicodedata
from pathlib import Path
FORMAT='narrator-disposition-1';KIND='narrator-disposition'
BODY='narrator-body-review';BODY_FORMAT=BODY+'-1'
GATE='narrator-body-proof';RULES='narrator-body-1'
AUTHORITY='SOURCE_SPEECH_AND_BODY_TREATMENT_ONLY_NO_PHYSICAL_VISUAL_OR_AUDIO_APPROVAL'
MOUTH='NO_DIEGETIC_LIP_SYNC_KEEP_SOURCE_EXPRESSION';AUDIO='NARRATOR_ONLY_NO_ACTOR_VOICE'
# Only existing body-source actions, not generated speech=idle or connecting
# scene bridges. Their independent movement/contact gates still apply.
BODY_VERBS=frozenset(('wait','breathe','nod','look','notice','walk','run','turn','step','brace','reach','grip','hold','release','carry','rise','recover','stop','slip','fall','pull','take','offer','give','drop','lift','put_down'))
def need(ok,msg):
    if not ok:raise ValueError(msg)
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def text(x):return isinstance(x,str) and any(unicodedata.category(c)[0] in 'LNPSM' for c in x)
def hexsha(x):return isinstance(x,str) and len(x)==64 and all(c in '0123456789abcdef' for c in x)
def valid_pin(x,*,body=False):
    return type(x) is dict and set(x)==({'kind'} if body else set())|{'id','version','fingerprint','sha256'} and text(x['id']) and type(x['version']) is int and x['version']>0 and hexsha(x['fingerprint']) and hexsha(x['sha256']) and (not body or x['kind']==BODY)
def decode(raw):
    def unique(rows):
        ans={}
        for k,v in rows:need(k not in ans,'duplicate narrator record field');ans[k]=v
        return ans
    need(type(raw) is bytes,'exact narrator disposition bytes required')
    return json.loads(raw.decode('utf-8'),object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite narrator value')))
def frame(v,N):return type(v) is list and len(v)==2 and all(type(x) is int for x in v) and 0<=v[0]<v[1]<=N

def roster(P):
    """Independent exact source speech roster (no audio/pose assumptions)."""
    from plan import schema as X
    need(P['format']=='plan-2' and P['plan_sha256']==X.sha({k:v for k,v in P.items() if k!='plan_sha256'}),'stale semantic source plan')
    units={u['id']:u for u in P['source']['units']};actors={a['id'] for a in P['characters']};out=[]
    for e in P['reader']['events']:
        if not e.get('words') and e['verb'] not in ('speak','shout'):continue
        need(e['verb'] in ('speak','shout') and e['actor'] in actors and e['unit'] in units,'foreign speech event, actor or unit')
        aa=[a for a in P['actions'] if a['role']=='told' and a['event']==e['id']]
        need(len(aa)==1 and all(aa[0][k]==e[k] for k in ('actor','unit','verb','words')),'source speech actor/action differs')
        a=aa[0];prov=a['prov'];lo,hi=prov['span']
        need(prov['kind']=='source' and prov['unit']==e['unit'] and type(lo)==type(hi)==int and 0<=lo<hi<=len(units[e['unit']]['text']) and units[e['unit']]['text'][lo:hi]==prov['quote']==e['quote'],'foreign source dialogue span')
        where=[s['id'] for s in P['shots'] if a['id'] in s['actions'] and e['unit'] in s['units']]
        need(len(where)==1,'source speech action needs exact sole source shot')
        out.append(dict(event=e['id'],actor=e['actor'],unit=e['unit'],action=a['id'],shot=where[0],words=e.get('words'),source=copy.deepcopy(prov),frame_window=P['timing']['actions'][a['id']]['f']))
    need(len({x['event'] for x in out})==len(out),'duplicate source speech')
    return out

def reviewed_scope(P,speech,*,plan_raw=None):
    need(set(speech)=={'format','mode','inputs','review_sha256','events','authority'} and speech['format']=='reviewed-narrator-source-speech-1' and speech['mode']=='narrator_only' and speech['authority']=='SOURCE_SPEECH_TREATMENT_ONLY_NO_BODY_OR_AUDIO_APPROVAL','source speech requires independently reviewed narrator-only treatment')
    need(set(speech['inputs'])=={'plan','intent','narration','reviewed_timing'} and all(valid_pin(x) for x in speech['inputs'].values()) and hexsha(speech['review_sha256']),'exact reviewed narration parent scope missing')
    if plan_raw is not None:need(speech['inputs']['plan']['sha256']==sha(plan_raw),'source speech treatment bound to other exact plan bytes')
    expect=roster(P);need(bool(expect),'source speech roster empty')
    need(len(speech['events'])==len(expect),'source speech omitted or duplicated')
    for q,e in zip(speech['events'],expect):
        need(set(q)==set(e)|{'reviewed_source_disposition','mouth_policy','body_authority'} and all(q[k]==v for k,v in e.items()),'source speech action/words/window differs')
        r=q['reviewed_source_disposition']
        wr=r.get('word_range');need(type(wr) is list and len(wr)==2 and all(type(x) is int for x in wr) and 0<=wr[0]<wr[1],'invalid independently reviewed narrator word range')
        need(r['task_id']=='event:'+e['event'] and r['decision']=='NARRATED' and r.get('shot_id') is None and q['mouth_policy']==MOUTH and q['body_authority']=='NONE','narrator-only treatment does not prove narrated source meaning; visual-only/unreviewed source speech remains held')
    return expect

def body_rows(P,speech,body,*,plan_raw=None):
    want=reviewed_scope(P,speech,plan_raw=plan_raw);N=P['timing']['frames'];A={a['id']:a for a in P['actions']};T=P['timing']['actions']
    need(set(body)=={'format','plan_sha256','source_speech_sha256','events'} and body['format']==BODY_FORMAT and body['plan_sha256']==P['plan_sha256'] and body['source_speech_sha256']==sha(canon(speech)),'body review not bound to exact narrator scope and semantic plan')
    need(type(body['events']) is list and len(body['events'])==len(want),'every source speech event needs exact body/visual treatment')
    result={}
    for b,e in zip(body['events'],want):
        need(type(b) is dict and set(b)=={'event','action','actor','frame_window','mode','body_actions','shots','reason','mouth_policy','audio_policy'},'wrong body disposition fields')
        need(all(b[k]==e[k] for k in ('event','action','actor','frame_window')) and b['mouth_policy']==MOUTH and b['audio_policy']==AUDIO and text(b['reason']),'body disposition changed source speech/time/role or lacks deliberate no-lip/no-voice reason')
        lo,hi=e['frame_window'];need(frame(e['frame_window'],N),'invalid source speech window')
        shots=[s for s in P['shots'] if max(lo,s['f'][0])<min(hi,s['f'][1])]
        need(b['shots']==[s['id'] for s in shots] and shots,'body treatment does not cover exact speech shot sequence')
        ids=b['body_actions'];need(type(ids) is list and all(text(x) for x in ids) and len(ids)==len(set(ids)),'invalid distinct body-action roster')
        speaker=e['actor'];speech_act=A[e['action']];recipient=speech_act.get('recipient') or speech_act.get('target')
        if b['mode']=='CUTAWAY':
            need(not ids and all(speaker not in {s['focus'],*s['extra']} for s in shots),'cutaway must intentionally exclude source speaker throughout; no false body action')
        elif b['mode']=='BODY':
            need(ids,'speech is not a body action; exact reviewed separate performance required')
            intervals=[]
            for i in ids:
                need(i in A and i!=e['action'],'foreign or self-substituted speech action')
                a=A[i];need(a['actor'] in {speaker,recipient} and a['verb'] in BODY_VERBS,'body treatment requires source speaker/recipient and actual supported body verb')
                # Connecting/closing idle is never a proxy for speaking.
                need(a['role']=='told' and a['prov']['kind']=='source' or a['role'] in ('reaction','consequence') and a['prov']['kind']!='source' and e['action'] in a['prov'].get('from',[]),
                     'body action is not independently source-owned or explicitly linked reviewed reaction')
                if a['verb'] in ('wait','breathe'):need(a['role']=='told','no inferred idle substitution for speech')
                f=T[i]['f'];need(frame(f,N) and max(lo,f[0])<min(hi,f[1]),'reviewed body action does not overlap exact source speech')
                intervals.append((max(lo,f[0]),min(hi,f[1])))
            cursor=lo
            for a,z in sorted(intervals):
                if a<=cursor:cursor=max(cursor,z)
            need(cursor==hi,'reviewed actual body/reaction action windows do not cover full source speech')
        else:raise ValueError('unknown source body/visual disposition')
        result[e['action']]=dict(source_speech=copy.deepcopy(speech['events'][len(result)]),body_treatment=copy.deepcopy(b))
    return result

def validate(P,raw,*,plan_raw=None):
    d=decode(raw)
    need(type(d) is dict and set(d)=={'format','authority','plan_semantic_sha256','inputs','source_speech','body_review','body_review_sha256','production_eligible'} and d['format']==FORMAT and d['authority']==AUTHORITY and d['production_eligible'] is False and d['plan_semantic_sha256']==P['plan_sha256'],'wrong exact diagnostic speech/body disposition')
    inp=d['inputs'];need(set(inp)=={'plan','intent','narration','reviewed_timing','body_review'} and all(inp[k]==d['source_speech']['inputs'][k] for k in d['source_speech']['inputs']),'narrator/body input role pins differ')
    need(hexsha(d['body_review_sha256']) and valid_pin(inp['body_review'],body=True), 'independent signed body review required')
    return body_rows(P,d['source_speech'],d['body_review'],plan_raw=plan_raw)

def pin(m,i,kind):
    from assets import design_jobs as DJ
    r,b=DJ.pin(m,i);need(r['kind']==kind,'foreign registered '+kind)
    return r,b

def body_review_row(m,plan_id,intent_id,nset,body_id):
    from finish.speech_performance import reviewed_narrator
    speech=reviewed_narrator(m,plan_id,intent_id,nset)
    r,p=pin(m,plan_id,'plan-2');b,raw=pin(m,body_id,BODY)
    a=m.d['artifacts'][body_id]
    need(not a['draft'],'draft body review cannot establish independent treatment')
    expected={q['id'] for q in speech['inputs'].values()}
    need({q['id'] for q in a['parents'] if m.d['artifacts'][q['id']]['kind']!='code'}==expected,'body review missing exact current selected source narrator parents')
    body=decode(raw);rows=body_rows(decode(p),speech,body,plan_raw=p)
    return dict(rule='NBD-01',verdict='PASS',observed='Independent human review of exact source speech body/visual direction; no lip, actor voice, physical motion or artwork approval',witness=dict(body=b,source_speech_sha256=sha(canon(speech)),plan=r,events=rows))

def prepare_registered(m,plan_id,intent_id,nset,body_id):
    from finish.speech_performance import reviewed_narrator
    from studio.manifest import Manifest
    need(m.source_ok(),'authorized source scope required')
    e=body_review_row(m,plan_id,intent_id,nset,body_id);r=m.verdict(body_id,GATE,RULES)
    need(r and r['verdict']=='PASS' and r['evidence']==[e],'missing/stale exact independent body reviewer witness')
    need(json.loads((m.trust/'roles.json').read_text()).get(r['by'])=='reviewer' and m._signed(r,'reviewer',action='verdict',i=body_id,gate=GATE,rule_version=RULES,finding='',decision='PASS',evidence=r['evidence'])=='','invalid independent body review signature')
    speech=reviewed_narrator(m,plan_id,intent_id,nset);P,p=pin(m,plan_id,'plan-2');B,body=pin(m,body_id,BODY)
    out=dict(format=FORMAT,authority=AUTHORITY,plan_semantic_sha256=decode(p)['plan_sha256'],inputs=dict(**speech['inputs'],body_review=B),source_speech=speech,body_review=decode(body),body_review_sha256=sha(canon(r)),production_eligible=False)
    validate(decode(p),canon(out),plan_raw=p)
    fresh=Manifest(m.path,project=m.project,trust=m.trust);need(fresh.d==m.d and fresh.source_ok(),'source review scope changed during body treatment derivation')
    return out

def verify_registered(m,raw,**ids):
    need(canon(prepare_registered(m,**ids))==raw,'reviewed narrator disposition differs from exact current independent evidence')
    return True

def selected(m,ids):
    """Selected direct roles only; immutable guards never substitute body review."""
    wanted={'plan':'plan-2','intent':'audio-intent','nset':'narration','body':'narrator-body-review','timing':'reviewed-narration-timing'}
    A=m.d['artifacts'];rows=[i for i in ids if A[i]['kind']!='code']
    need(len(rows)==len(set(rows))==len(wanted),'exact selected narrator treatment parent count required')
    refs={}
    for k,v in wanted.items():
        a=[i for i in rows if A[i]['kind']==v]
        need(len(a)==1,'missing or duplicate exact narrator treatment '+v);refs[k]=a[0]
    expected=prepare_registered(m,refs['plan'],refs['intent'],refs['nset'],refs['body'])
    need(expected['inputs']['reviewed_timing']['id']==refs['timing'],'foreign/guard-only reviewed timing successor')
    return expected

def body_candidate(m,ids):
    """Propose only already source-owned body windows or exact excluded-speaker cutaways.
    No new source root can invalidate upstream signed narration. No reviewer
    decision is synthesized; the candidate has a separate blocking signature.
    """
    from finish.speech_performance import reviewed_narrator
    need(m.source_ok(),'authorized current source required for narrator body review candidate')
    roles=('plan-2','audio-intent','narration','reviewed-narration-timing');A=m.d['artifacts']
    need(len(ids)==len(set(ids))==len(roles),'exact four registered source roles')
    R={}
    for k in roles:
        hits=[i for i in ids if A[i]['kind']==k];need(len(hits)==1 and not A[hits[0]]['draft'],'missing, ambiguous or draft body candidate '+k);R[k]=hits[0]
    payload=reviewed_narrator(m,R['plan-2'],R['audio-intent'],R['narration'])
    need(payload['inputs']['reviewed_timing']['id']==R['reviewed-narration-timing'],'foreign reviewed narration timing candidate')
    _,raw=pin(m,R['plan-2'],'plan-2');P=decode(raw);events=reviewed_scope(P,payload,plan_raw=raw)
    result=[]
    for e in events:
        lo,hi=e['frame_window'];shots=[s for s in P['shots'] if max(lo,s['f'][0])<min(hi,s['f'][1])]
        if all(e['actor'] not in {s['focus'],*s['extra']} for s in shots):
            mode='CUTAWAY';ids=[];reason='Proposed source cutaway excludes the speaker throughout; independent reviewer must confirm the choice.'
        else:
            sa=next(a for a in P['actions'] if a['id']==e['action']);recipient=sa.get('recipient') or sa.get('target');ids=[]
            for a in P['actions']:
                if a['id']==e['action'] or a['actor'] not in (e['actor'],recipient) or a['verb'] not in BODY_VERBS:continue
                if not (a['role']=='told' and a['prov']['kind']=='source' or a['role'] in ('reaction','consequence') and a['prov']['kind']!='source' and e['action'] in a['prov'].get('from',[])):continue
                if a['verb'] in ('wait','breathe') and a['role']!='told':continue
                f=P['timing']['actions'][a['id']]['f']
                if max(lo,f[0])<min(hi,f[1]):ids.append(a['id'])
            mode='BODY';reason='Proposed existing source-owned body performance only; independent reviewer must confirm coverage and visual intent.'
        result.append(dict(event=e['event'],action=e['action'],actor=e['actor'],frame_window=e['frame_window'],mode=mode,body_actions=ids,shots=[q['id'] for q in shots],reason=reason,mouth_policy=MOUTH,audio_policy=AUDIO))
    d=dict(format=BODY_FORMAT,plan_sha256=P['plan_sha256'],source_speech_sha256=sha(canon(payload)),events=result)
    # Missing/ambiguous body coverage holds rather than inventing actions.
    body_rows(P,payload,d,plan_raw=raw)
    return canon(d)

def stage_body_candidate(m,root,project,selected_ids,guards,output,declared,*,code_only=True):
    from finish import production_cel_worker as CW,production_cels as PC,art_dispatch as AD
    from motion import worker as W
    need(type(code_only) is bool,'invalid exact candidate code-only boolean')
    if code_only:
        need(output is None,'code-only candidate preview cannot target output')
        return dict(authority='CODE_ONLY_NO_OUTPUT',production_eligible=False)
    need(type(declared) is dict and set(declared)=={'id','kind','path'} and declared['kind']==BODY and declared['path']=='narrator-body-review.json' and AD.ident(declared['id']),'wrong exact authored body review candidate output')
    hits=[s for s in project['stages'] if declared['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and hits[0].get('run')==['{py}','motion/narrator_disposition.py','candidate'] and hits[0].get('makes')==[declared],'candidate needs exact non-diagnostic authoring stage')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected_ids,guards)
    ids=[i for i in selected_ids if rec[i][1]['kind']!='code'];need(set(ids)==set(hits[0]['inputs']),'candidate exact selected roles differ')
    raw=body_candidate(live,ids)
    CW.snapshot_same(live,c,rec,selected_ids,guards)
    W.atomic_output(p,{declared['path']:raw})
    f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected_ids,guards);need(f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==sha(raw),'candidate publication changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==sha(raw):f.unlink()
        raise
    return dict(output=dict(declared,sha256=sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected_ids],guards=[PC.pin(rec[i][1]) for i in guards],production_eligible=False)

def stage_metadata(m,root,project,selected_ids,guards,output,declared,*,code_only=True):
    """In-process metadata coordinator: exact independent body proof only."""
    from finish import production_cel_worker as CW,production_cels as PC,art_dispatch as AD
    from motion import worker as W
    need(type(code_only) is bool,'explicit runtime mode required')
    if code_only:
        need(output is None,'code-only preview cannot write narrator disposition')
        return dict(format=FORMAT,authority='CODE_ONLY_NO_OUTPUT',production_eligible=False)
    need(type(declared) is dict and set(declared)=={'id','kind','path'} and declared['kind']==KIND and declared['path']=='narrator-disposition.json' and AD.ident(declared['id']),'wrong exact narrator disposition output')
    hits=[s for s in project['stages'] if declared['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and hits[0].get('run')==['{py}','motion/narrator_disposition.py','build'] and hits[0].get('makes')==[declared],'narrator disposition must remain exact diagnostic metadata')
    p=CW.attempt_folder(m,output);live,_,rec=CW.selected_tree(m,root,project,selected_ids,guards)
    ids=[i for i in selected_ids if rec[i][1]['kind']!='code'];need(set(ids)==set(hits[0]['inputs']),'selected narrator role list differs')
    d=selected(live,ids);raw=canon(d)
    def fresh():
        _,_,now=CW.selected_tree(live,root,project,selected_ids,guards);need(now==rec,'narrator treatment scope changed')
    fresh();W.atomic_output(p,{'narrator-disposition.json':raw});f=p/'narrator-disposition.json'
    try:fresh();need(f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==sha(raw),'narrator disposition staged bytes changed')
    except Exception:
        if p.resolve()==p and f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==sha(raw):f.unlink()
        raise
    return dict(format=FORMAT,output=dict(id=declared['id'],kind=KIND,path=declared['path'],sha256=sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected_ids],guards=[PC.pin(rec[i][1]) for i in guards],production_release=False,production_eligible=False)

def gate(c):
    from rendered import finding,on_record
    def line(rule,v,why):
        return finding(rule,v,why,'exact independent source speech and separate body/visual disposition; no visual/audio/physical acceptance',
          entity=c.id,units=[c.id] if v=='PASS' else [],required=[c.id],unit='artifact',kind='measured' if v!='NEEDS REVIEW' else 'declared',
          source='current signed independent narrator/body source scope',checker=('motion/narrator_disposition.py',RULES),artifact=on_record(c.m,c.id,c.file))
    try:
        from world import state_gate as WG
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a['draft'] is True,'diagnostic narrator disposition cannot become approved visual/physical authority')
        expected=selected(m,[r['id'] for r in a['parents']])
        need(canon(expected)==c.file.read_bytes() and WG.snapshot(c)[1]==S,'registered narrator disposition differs from current independent source/body review')
        return [line('NBD-02','PASS','exact reviewed source and body treatment independently replayed'),line('NBD-03','NEEDS REVIEW','physical body/eyes/expression/mouth and narrator audio placement still require independent production checks')]
    except (Exception,SystemExit) as e:return [line('NBD-02','FAIL',str(e))]

def native_stage_scope(stage):
    """Structural native guard; registered stage independently replays source."""
    D=stage.get('source',{}).get('narrator_disposition_sha256');need(hexsha(D),'missing exact narrator parent hash')
    rows=stage.get('source_performance');need(type(rows) is list and rows,'missing original narrator source event metadata')
    R={r['id']:r for r in stage['requests']};wanted={r['id'] for r in stage['requests'] if r['verb']=='narrator_recount'};seen=set()
    for x in rows:
        need(type(x) is dict and set(x)=={'source_speech','body_treatment','native_i'},'wrong native source performance scope')
        e,b=x['source_speech'],x['body_treatment'];i=e['action'];need(i in wanted and i not in seen,'foreign/duplicate source speech request');seen.add(i)
        r=R[i];sp=x['native_i']
        need(r['i']==sp and r['actor']==e['actor']==b['actor'] and b['action']==i and e['event']==b['event'] and r['part'] is None and r['phases']=={},'source performance native request mismatch')
        need(r['params']==dict(disposition_sha256=D,source_event=e['event'],mouth_policy=MOUTH,audio_policy=AUDIO) and e['mouth_policy']==b['mouth_policy']==MOUTH and b['audio_policy']==AUDIO and e['reviewed_source_disposition']['decision']=='NARRATED','source speech audio/lip treatment changed')
        shocks=[s for s in stage['shots'] if max(sp[0],s['i'][0])<min(sp[1],s['i'][1])]
        need(b['shots']==[q['id'] for q in shocks],'native speech shot scope changed')
        if b['mode']=='CUTAWAY':need(not b['body_actions'] and all(e['actor'] not in q['subject'] for q in shocks),'native cutaway includes actor')
        elif b['mode']=='BODY':
            actual=[R[j] for j in b['body_actions']]
            recipient=r.get('recipient') or (r.get('target') or {}).get('person')
            need(actual and all(q['verb']!='narrator_recount' and q['id']!=i and q['actor'] in (e['actor'],recipient) for q in actual),'actual physical body requests missing or foreign actor')
            spans=sorted((max(sp[0],q['i'][0]),min(sp[1],q['i'][1])) for q in actual);cursor=sp[0]
            for a,z in spans:
                if a<=cursor:cursor=max(cursor,z)
            need(cursor==sp[1],'native body/reaction requests do not cover exact source speech')
        else:raise ValueError('unknown native source treatment')
    return seen==wanted

REGISTRY=[dict(id=i,family='source-narrator-body',purpose=p,applies_to=['studio'],inputs=['reviewed-narrator-source-speech-1',BODY_FORMAT,FORMAT],unit='artifact',tolerance='exact source words/event, independent signed current review and full body/cutaway timing',
 tolerance_source='independent narrator source review and body reviewer signature; actual native body/audio/visual evidence separate',department='planning',severity='blocking',
 checker='motion/narrator_disposition.py:'+fn,controls=['narrator_body_review:test_exact_independent_body_signature_then_actual_source_native'],
 faults=['narrator_body_review:test_exact_independent_body_signature_then_actual_source_native','narrator_body:test_no_fake_idle_wrong_actor_stale_words_and_omitted_body']) for i,p,fn in (
 ('NBD-01','independent exact source narrator body/visual treatment review','body_review_row'),
 ('NBD-02','exact current source speech and body reviewer signature replay','gate'),
 ('NBD-03','no renderer, actor lip/voice, physical or visual acceptance from source disposition','gate'))]
