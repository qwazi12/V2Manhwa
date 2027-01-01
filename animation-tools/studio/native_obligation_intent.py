"""Compile what native departments owe, never a witness of execution or pixels.
Selected, current, independently approved data only. No media, no provider.
All delivery-rate clocks must agree. The old whole-film obligations engine
uses one chosen (lowest) native delivery clock; per-rate exact rosters remain
in this intent and actual final per-rate gates are still owed independently.
"""
from pathlib import Path
from fractions import Fraction
from bisect import bisect_right
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from studio import role_output as RO
from grey3d.motion3_clock import MotionClock
KIND='native-obligation-intent';RULES=KIND+'-1';WORKER='studio/native_obligation_intent.py';PATH=KIND+'.json'
ROLES={'plan':'plan-2','motion':'motion','exposure':'xsheet','picture':'picture-plan','sound':'sound-plan'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def roster(rows,label):
    need(isinstance(rows,list) and all(isinstance(x,dict) and isinstance(x.get('id'),str) and x['id'] for x in rows) and len({x['id'] for x in rows})==len(rows),'duplicate/missing '+label+' identity')
    return {x['id']:x for x in rows}
def interval(a,b,last):
    need(type(a) is type(b) is int and 0<=a<b<=last,'foreign native half-open source timing');return [a,b-1]
def derive_numeric(P,M,X,L,S,pins,rates):
    need(set(pins)==set(ROLES) and all(pins[k]['kind']==v for k,v in ROLES.items()),'wrong exact registered artifact kinds')
    need(P.get('format')=='plan-2' and not P.get('unresolved') and M.get('format')=='motion-3' and X.get('format')=='xsheet-2' and L.get('format')=='picture-plan-2' and S.get('format')=='sound-plan-2','foreign/ambiguous native plan department input')
    c=MotionClock.from_motion(M);last=c.terminal_i;need(last>0,'empty native timeline')
    mh=pins['motion']['sha256'];xh=pins['exposure']['sha256']
    need(X['motion']['sha256']==L['motion']['sha256']==S['motion']['sha256']==mh and L['xsheet']['sha256']==xh,'foreign motion/exposure department lineage')
    need(X.get('source_semantics',{}).get('source_plan_sha256')==P['plan_sha256'],'exposure source semantics missing or foreign')
    need(Fraction(*S['seconds_exact'])==c.duration and S['sample_rate']==48000,'foreign sound native duration')
    need(isinstance(rates,list) and rates and all(type(r) is int and r in (24,48,60) for r in rates) and len(set(rates))==len(rates),'invalid requested export rates')
    need(set(X['rates'])==set(L['expected'])=={str(r) for r in rates},'incomplete per-rate finishing roster')
    need(X['shots']==L['shots'],'picture shot partition differs from exposure');shots=roster(X['shots'],'shot');cursor=0
    for q in X['shots']:
        need(q['i'][0]==cursor,'unplanned native shot gap');interval(*q['i'],last);cursor=q['i'][1]
    need(cursor==last,'native shots do not cover all delivery time')
    actors=set(M['skeletons']);need(set(X['drawings'])==set(L['actors'])==actors,'foreign/missing native actor exposures')
    drawings={};exposures=[];by_interval={}
    for a,rows in X['drawings'].items():
        for d in rows:
            need(d['id'] not in drawings and d['shot'] in shots,'duplicate/foreign exposure');span=interval(d['i'],d['until'],last);lo,hi=shots[d['shot']]['i'];need(lo<=d['i']<d['until']<=hi,'exposure crosses shot');drawings[d['id']]=(a,d);by_interval.setdefault((a,d['shot']),[]).append(d);exposures.append(dict(id=d['id'],i=span,actor=a,shot=d['shot']))
    for key,rows in list(by_interval.items()):
        rows.sort(key=lambda d:d['i']);need(all(a['until']<=b['i'] for a,b in zip(rows,rows[1:])),'overlapping exposures');by_interval[key]=([d['i'] for d in rows],rows)
    layers=roster(L['layers'],'layer');rate_rows={}
    for rate in sorted(rates):
        key=str(rate);xr=X['rates'][key];pr=L['expected'][key];ticks=list(c.full_export(rate));rows=xr['frames'];need(xr['fps']==[rate,1] and xr['frames_n']==len(ticks)==len(rows)==len(pr),'missing/foreign native delivery frame count')
        for n,(i,f,g) in enumerate(zip(ticks,rows,pr)):
            need((f['n'],f['i'],g['n'],g['i'])==(n,i,n,i) and f['shot']==g['shot'] and f['shot'] in shots and shots[f['shot']]['i'][0]<=i<shots[f['shot']]['i'][1] and set(f['show'])==actors,'foreign native frame or actor roster')
            for a,did in f['show'].items():
                starts,owed=by_interval.get((a,f['shot']),([],[]));ix=bisect_right(starts,i)-1;want=owed[ix]['id'] if ix>=0 and i<owed[ix]['until'] else None
                need(did==want,'exposure not the current source frame')
            need(all(p['layer'] in layers and p['actor'] in actors and f['show'][p['actor']] is not None for p in g['parts']),'picture layer/actor absent from exposure roster')
        rate_rows[key]=dict(fps=rate,frames=len(ticks),clock_sha256=PC.digest(ticks))
    sound=[];seen=set()
    for q in [*S['cues'],*S['slots']]:
        need(q['id'] not in seen,'duplicate source sound cue/voice identity');seen.add(q['id'])
        if isinstance(q['i'],list):span=interval(*q['i'],last)
        elif 'bed_i' in q:span=interval(*q['bed_i'],last)
        else:
            need(type(q['i']) is int and 0<=q['i']<last,'sound cue outside actual delivered native clock');span=[q['i'],q['i']]
        sound.append(dict(id=q['id'],i=span,kind=q['kind']))
    # Declared layer stack owes its existence (including transparency when
    # absent) throughout the actual film. This is not a rendered-pixel claim.
    extras=dict(exposures=exposures,layers=[dict(id=k,i=[0,last-1]) for k in layers],sound=sound,export=dict(id='export',fps=min(rates),frames=rate_rows[str(min(rates))]['frames']))
    return dict(format=RULES,roles=pins,rates=rate_rows,coverage=extras,authority='NATIVE_EXPECTED_OBLIGATIONS_ONLY_NOT_MEASURED_OUTPUT',production_release=False)
def declaration(i,scoped=False):return dict(id=i,kind=KIND,path=RO.scoped(i,PATH) if scoped else PATH)
def derive(m,c,rec,selected,guards):
    ids={k:[i for i in selected if rec[i][1]['kind']==v] for k,v in ROLES.items()};need(all(len(x)==1 for x in ids.values()) and len(selected)==len(ids) and all(rec[i][1]['kind']=='code' for i in guards),'exact current native department intent parents and implementation-only guards')
    ids={k:x[0] for k,x in ids.items()};PC.approved(c,m,[*selected,*guards])
    pins={k:PC.pin(rec[i][1]) for k,i in ids.items()};docs={k:PC.CEL.read(rec[i][0]) for k,i in ids.items()}
    need(ids['plan'] in m._upstream(ids['motion']) and all(ids['motion'] in m._upstream(ids[k]) for k in ('exposure','picture','sound')) and ids['exposure'] in m._upstream(ids['picture']),'missing actual selected input lineage')
    rates=c.project.get('fps',24);rates=rates if isinstance(rates,list) else [rates]
    return derive_numeric(*(docs[k] for k in ROLES),pins,rates)
def exact_declared(project,id,selected):
    try:o=RO.declared_output(project,id,KIND)
    except ValueError as e:raise ValueError('native obligation intent must be built by exact declared coordinator') from e
    hit=[q for q in project['stages'] if q.get('makes')==[o] and q.get('run')==['{py}',WORKER,KIND] and not q.get('diagnostic')]
    need(RO.matches(o,declaration(id)) and len(hit)==1 and hit[0].get('inputs')==selected and not hit[0].get('guard_inputs'),'native obligation intent must be built by exact declared coordinator');return o
def stage_metadata(m,root,project,selected,guards,output,declared,*,code_only=True):
    if code_only:need(output is None,'code-only cannot publish native obligation intent');return dict(format=RULES,production_release=False)
    need(declared==exact_declared(project,declared['id'],selected),'wrong native obligation intent declaration')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);d=derive(live,c,rec,selected,guards);CW.snapshot_same(live,c,rec,selected,guards)
    raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(f.read_bytes()==raw,'changed native intent publication')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(format=RULES,output={**declared,'sha256':W.sha(raw)},production_release=False)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return [dict(rule='NOI-01',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact expected native layer/exposure/sound obligations and all-rate clock; never actual visual evidence',evidence=dict(kind='measured' if v=='PASS' else 'declared',checker=WORKER,checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))]
    try:
        selected=PC.selected(a);guards=PC.guarded(a);exact_declared(c.project,c.id,selected);need(a['kind']==KIND and a['draft'] is False,'exact non-draft intent required');live,ctx,rec=CW.selected_tree(c.m,c.root,c.project,selected,guards);d=derive(live,ctx,rec,selected,guards);need(PC.same(d,PC.CEL.read(c.file)),'native intent differs from actual source replay');CW.snapshot_same(live,ctx,rec,selected,guards);return row('PASS','current exact expected native obligations, independent actual output still owed')
    except PC.Hold as e:return row('NEEDS REVIEW',e)
    except Exception as e:return row('FAIL',e)
REGISTRY=[dict(id='NOI-01',family='native-obligations',department='studio',purpose='exact all rate native expected coverage with no manually supplied layer/cue omissions',applies_to=['studio'],inputs=list(ROLES.values()),unit='artifact',tolerance='exact current source and native clock; no inferred execution',tolerance_source='current exposure/picture/sound department plans',severity='blocking',checker=WORKER+':gate',controls=['native_obligation_intent:test_two_source_native_department_intents'],faults=['native_obligation_intent:test_scope_mutations'])]
