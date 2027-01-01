"""Native final technical evidence projected onto exact per-rate units.
No decoder invocation, artistic/owner approval, or generic waiver.
"""
import json
from grey3d.motion3_clock import MotionClock
from studio import native_role_selection as NR

FIN_RULES=('FIN-01','FIN-02','FIN-03','FIN-04','FIN-06')
TL_RULES=('TL-04','TL-07')
def need(ok,why):
    if not ok:raise ValueError(why)

def raw_gate(m,i,gate,policy,findings,callback):
    import gateset as GS
    a=m.d['artifacts'][i];rv=policy['gates'][a['kind']][gate]
    r=GS.routed(a['kind'],gate);need(r and r[0] is callback,'foreign gate callback')
    X=GS.witness_rows(m,i,a['version'],a['fp'],gate,rv)
    found=[{k:v for k,v in f.items() if k not in ('gate','not_run')} for f in findings if f.get('gate')==gate and f.get('evidence',{}).get('artifact')==i and not f.get('not_run')]
    need(X and X==found and len({f['key'] for f in X})==len(X),'missing, stale or mismatched exact raw gate witness')
    return X

def scope(m,project,files,selection,rate,slot,role):
    i=slot['id'];need(slot['current'] and m.source_ok(),'current source and exact output required')
    D=NR.declarations(project);S,o=D[i];NR.declared_current(m,files,i,(S,o))
    profile=project['render_mode'];kind='film' if role=='film' else 'video'
    want=NR.FILM_WORKER.get(profile) if role=='film' else NR.VIDEO_WORKER
    need(tuple(S['run'])==want and o['kind']==kind and o['fps']==rate,'wrong exact native delivery declaration')
    up=NR.ancestors(m,i);refs=selection['source_roles'];names=('plan','motion','sound') if role=='film' else ('plan','motion')
    for n in names:
        j=refs[n];pin=NR.exact_pin(m,j,files);need(j in up and pin['kind']=={'plan':'plan-2','motion':'motion','sound':'sound-plan'}[n],'foreign/guard-only source delivery role '+n)
    A=m.d['artifacts'];need({j for j in up if A[j]['kind']=='motion'}=={refs['motion']},'ambiguous exact native movement')
    M=NR.data(m,refs['motion']);need(M['format']=='motion-3','wrong native motion type')
    C=MotionClock.from_motion(M);N=len(C.full_export(rate));samples=C.duration*48000
    need(N>0 and samples.denominator==1 and N==selection['rates'][str(rate)]['expected_frames'],'exact expected native rate/PCM extent differs')
    return i,N,(int(samples)+959)//960,sorted(m._all_upstream(i))

def measured(f,checker,unit,version):
    e=f['evidence']
    return f['verdict']=='PASS' and f['unit']==unit and e['checker']==checker and e['checker_version']==version and e['kind']=='measured' and not f.get('missing_units') and not f.get('missing')

def final_answers(m,i,rate,N,B,parents,rows,profile):
    import final_on_record as FIN
    out={}
    for rule in FIN_RULES:
        F=[r for r in rows if r['rule']==rule]
        if len(F)!=1:continue
        f=F[0];unit='source policy' if rule=='FIN-06' else 'audio blocks' if rule=='FIN-04' else 'frames'
        if not measured(f,'film/final_on_record.py',unit,FIN.RULES) or f['entity']!=i:continue
        if rule=='FIN-06':
            if f['units']!=parents:continue
            if profile=='bloodshot':
                # Independently reconstruct the exact selected+guard metadata
                # digest emitted by the live final decoder; no media read.
                A=m.d['artifacts'];d={j:dict(record=A[j],path=str(m.file(j))) for j in sorted([i,*parents])}
                h=FIN.digest(json.dumps(d,sort_keys=True,separators=(',',':'),allow_nan=False).encode())
                if f.get('guard_security_sha256')!=h:continue
        else:
            count=B if rule=='FIN-04' else N
            if f.get('unit_id')!=str(rate) or f['units']!=[[0,count-1]]:continue
        out[rule]=F
    return out

def timeline_answers(m,i,rate,N,rows):
    import timeline
    out={}
    for rule,wanted in (('TL-04',2),('TL-07',1)):
        F=[r for r in rows if r['rule']==rule]
        # Count and exact display PTS are separate machine rows, not a
        # duplicate finding/coverage error. Native timeline emits half-open.
        if len(F)!=wanted:continue
        if not all(measured(f,'gates/timeline.py','frame',timeline.RULES) and f['entity']==f'export-{rate}' and f['rate']==str(rate) and f['frames']==[0,N] and f['units']==[[0,N]] and f.get('source_sha256')==m.d['artifacts'][i]['sha256'] for f in F):continue
        out[rule]=F
    return out

def video_answers(i,N,rows):
    from film import visual_video as VV
    F=[r for r in rows if r['rule']=='VV-01']
    return {'VV-01':F} if len(F)==1 and F[0]['entity']==i and measured(F[0],'film/visual_video.py','frames',VV.RULES) and F[0]['units']==[[0,N-1]] else {}

def current(m,project,root,pack,plan,registry,policy,findings):
    import final_on_record as FIN,bodies
    from film import visual_video as VV
    sel=pack.get('native_role_selection',{})
    if not sel.get('applicable') or not sel.get('rates') or not sel.get('projection_rate') or project.get('render_mode') not in NR.FILM_WORKER:return plan,{},{}
    p=dict(plan,entities=list(plan['entities']),obligations=list(plan['obligations']))
    answer={};used={};p['native_final_nonobligations']=[]
    rules=set(FIN_RULES+TL_RULES+('VV-01','FIN-00'))
    p['obligations']=[o for o in p['obligations'] if o['rule'] not in rules]
    for rate,Q in sorted(sel['rates'].items()):
        for role in ('film','video') if project['render_mode']=='bloodshot' else ('film',):
            slot=Q.get(role) or {};i=slot.get('id');N=Q.get('expected_frames');B=None;parents=[];got={};fin_complete=False
            try:
                i,N,B,parents=scope(m,project,pack['files'],sel,int(rate),slot,role)
                if role=='film':
                    # A technical unit remains measurable even while a
                    # separate final artistic review is still unresolved.
                    try:
                        raw=raw_gate(m,i,'final-decoded',policy,findings,FIN.gate)
                        got.update(final_answers(m,i,int(rate),N,B,parents,raw,project['render_mode']))
                        fin_complete=set(FIN_RULES)<=set(got) and not any(f['rule']=='FIN-00' for f in raw)
                        if fin_complete:p['native_final_nonobligations'].append(dict(rule='FIN-00',rate=int(rate),artifact=i,reason='failure-only diagnostic absent from exact complete current technical decoder evidence; not a PASS',original_keys=[f['key'] for rule in FIN_RULES for f in got[rule]]))
                    except (Exception,SystemExit):pass
                    try:got.update(timeline_answers(m,i,int(rate),N,raw_gate(m,i,'timeline',policy,findings,bodies.delivered)))
                    except (Exception,SystemExit):pass
                else:got=video_answers(i,N,raw_gate(m,i,'delivered',policy,findings,VV.delivered))
            except (Exception,SystemExit):pass
            for rule in FIN_RULES+TL_RULES+(() if fin_complete else ('FIN-00',)) if role=='film' else ('VV-01',):
                who=f'native-final/{rate}/{role}/{rule}';unit='source-artifact' if rule=='FIN-06' else 'audio-block' if rule=='FIN-04' else 'frame'
                units=set(parents) if rule=='FIN-06' else set(range(B or 0)) if rule=='FIN-04' else set(range(N or 0))
                gaps=list(registry.gaps.get(rule,[]))
                if not units:gaps.append('exact current native source/clock extent not on record')
                if rule=='FIN-00':gaps.append('failure-only diagnostic nonobligation not established by complete current technical scope')
                p['entities'].append(dict(id=who,kind='export',on=set(),why='exact native final technical scope',source='native-final-decode'))
                p['obligations'].append(dict(id=f'{rule} @ native-final:{who}',rule=rule,entity=who,kind='export',unit=unit,units=units,required=len(units),applies='exact current native delivery technical evidence',reason='current measured decoded scope only, no visual or owner proof',picture=unit=='frame',gaps=gaps,role='film',artifact=i,stamp=registry.stamp(rule),native_final_scope=dict(rate=int(rate),kind=role)))
                if rule in got:
                    F=got[rule];answer[rule,who]=dict(original_keys=[f['key'] for f in F],gate='delivered' if role=='video' else 'timeline' if rule in TL_RULES else 'final-decoded')
                    used.update({f['key']:f for f in F})
    return p,answer,used
