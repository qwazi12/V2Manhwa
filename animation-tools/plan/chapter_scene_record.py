"""Trusted draft-only chapter scene records. Never native metric plan-2.
Replays the exact current canonical source and both independent raw readings.
"""
from fractions import Fraction
from pathlib import Path
from plan import chapter_scene_assembly as CSA, schema as X, planner as PP, story
from motion import worker as W
RULES='chapter-scene-record-1';SOURCE='chapter-scene-source-plan';KIND='chapter-scene-assembly';REPLAY='chapter-current-source-replay'
MODES={SOURCE:(SOURCE,'chapter-scene-source-plan.json'),KIND:(KIND,'chapter-scene-assembly.json'),REPLAY:('chapter-source-record','chapter-source-record.json')}
class Refused(ValueError):pass
def need(ok,msg):
    if not ok:raise Refused(msg)
def canon(d):return W.canon(d)+b'\n'
def validated_plan(P,q,R,src):
    fresh={k:X.sha(W.exact_json((Path(X.HERE)/(k+'.json')).read_bytes(),'current '+k+' library')) for k in ('actions','camera','lexicon')}
    need(fresh==X.library_sha(),'planner action, camera or lexical library changed since process start')
    need(src==story.text_source(q['text'],'typed story'),'exact normalized chapter source mismatch')
    need(not R['unresolved'] and P['source']==src,'unresolved or foreign source plan')
    # Only natural or explicitly requested exact length. Deterministic replay
    # prevents a producer changing arbitrary action timing while resealing.
    modes=(None,Fraction(P['timing']['frames'],24));match=False
    for secs in modes:
        try:want=PP.make(src,seconds=secs,reading=R,delivery_rates=(24,48,60))
        except (PP.PlanError,ValueError):continue
        if want==P:match=True;break
    need(match,'source plan differs from exact independent chapter semantic replay')
    CSA.compile(P,q);return P

def classify(m,ids):
    need(len(ids)==len(set(ids)),'duplicate role');out={};data=[]
    for i in ids:
        a=m.d['artifacts'][i];k=a['kind']
        if k=='code':continue
        if k=='data':data.append(i);continue
        need(k not in out,'ambiguous selected role '+k);out[k]=i
    need('chapter-source-record' in out,'exact current registered chapter source replay required')
    # Use the current replay receipt's exact package ID, not arbitrary reads
    # of private source files to guess or select roles by their contents.
    rec=W.exact_json(m.file(out['chapter-source-record']).read_bytes(),'source replay receipt');package=rec['package']['id']
    need(package in data,'exact selected canonical package missing');out['package']=package
    others=[i for i in data if i!=package];need(len(others)<=1,'ambiguous selected source candidates')
    if others:out['candidate']=others[0]
    return out

def verified(m,root,project,i,checker):
    from gateset import Ctx
    findings=checker(Ctx(root,project,m.file(i),m=m,id=i));need(any(x['verdict']=='PASS' for x in findings) and not any(x['verdict']=='FAIL' for x in findings),'registered independent source replay failed for '+i)

def direct(m,i):return {r['id'] for r in m.d['artifacts'][i]['parents']}
def package(m,root,project,r):
    from series import chapter_source_record as CSR
    from series.source_text import source_text
    source_rec=r['chapter-source-record'];need(r['package'] in direct(m,source_rec),'chapter source replay lacks exact direct package')
    verified(m,root,project,source_rec,CSR.gate)
    raw=m.file(r['package']).read_bytes();_,q=source_text(raw,'chapter-package');return q

def source_selected(m,root,project,ids):
    from studio import source_normalization as SN
    r=classify(m,ids);base={'package','chapter-source-record','story-source','story-reading'};need(set(r) in (base,base|{'candidate'}),'exact selected canonical package, normalized independent source/reading and live chapter source roles required')
    q=package(m,root,project,r)
    src=r['story-source'];read=r['story-reading'];need(r['package'] in direct(m,src) and r['chapter-source-record'] in direct(m,src) and {src,r['package']}<=direct(m,read),'source or independent normalized reading has unrelated direct ancestry')
    verified(m,root,project,src,SN.source_gate);verified(m,root,project,read,SN.reading_gate)
    R=W.exact_json(m.file(read).read_bytes(),'independent normalized reading');S=W.exact_json(m.file(src).read_bytes(),'normalized chapter source');P=W.exact_json(m.file(r['candidate']).read_bytes(),'source semantic candidate') if 'candidate' in r else PP.make(S,reading=R,delivery_rates=(24,48,60))
    validated_plan(P,q,R,S)
    return dict(format='chapter-scene-source-plan-1',plan=P,request_sha256=q['request_sha256'],authority='EXACT_INDEPENDENT_SEMANTIC_PLAN_NO_METRIC_WORLD',production_blocking=True)

def assembly_selected(m,root,project,ids):
    r=classify(m,ids);need(set(r)=={'package','chapter-source-record',SOURCE},'exact selected source plan, canonical package and live chapter source replay required')
    q=package(m,root,project,r);i=r[SOURCE];a=m.d['artifacts'][i];need(a['draft'] and {r['package'],r['chapter-source-record']}<=direct(m,i),'scene semantic source must have exact direct current package and replay parents')
    want=source_selected(m,root,project,[x for x in direct(m,i) if m.d['artifacts'][x]['kind']!='code']);d=W.exact_json(m.file(i).read_bytes(),'chapter scene source plan');need(d==want,'registered semantic source does not reproduce independently')
    out=CSA.compile(d['plan'],q);need(CSA.merge(d['plan'],q,out['scenes'])==out and out['production_blocking'],'canonical scene merge differs or authority enlarged');return out

def gate(c,mode):
    from world import state_gate as WG
    rule='CSA-01' if mode==SOURCE else 'CSA-02'
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==mode and a['draft'],'scene plan/assembly must remain draft')
        ids=[q['id'] for q in a['parents'] if S[q['id']][0]['kind']!='code'];d=(source_selected if mode==SOURCE else assembly_selected)(m,c.root,c.project,ids)
        need(c.file.read_bytes()==canon(d),'actual record differs from independent registered replay');need(WG.snapshot(c)[1]==S,'registered ancestry changed')
        return [row(c,rule,'PASS','exact current independently replayed source and scene scope'),row(c,'CSA-03','NEEDS REVIEW','metric scene layout, cross-location state/transport, narration and rendered edit review independently required','declared')]
    except (Exception,SystemExit) as e:return [row(c,rule,'FAIL',str(e))]
def source_gate(c):return gate(c,SOURCE)
def assembly_gate(c):return gate(c,KIND)
def row(c,rule,v,msg,kind='measured'):
    a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact selected chapter replay and independent source reading; no production authority',evidence=dict(kind=kind,source='live exact registered source and deterministic semantic/edit replay',checker='plan/chapter_scene_record.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
def replay_selected(m,ids):
    from series import chapter_source_record as CSR
    rows={};need(len(ids)>=3,'exact replay package, spec and registered originals required')
    for i in ids:
        a=m.d['artifacts'][i];p=m.file(i)
        rows[i]=dict(version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],path=str(p.resolve()),kind=a['kind'],draft=a['draft'],draws=a.get('draws'),parents=a['parents'],**({'guard_parents':a['guard_parents']} if a.get('guard_parents') else {}))
    # Factory pins package and replay spec as first/second selected roles.
    # CSR itself independently checks their exact schemas before reading the
    # authorized original roster. Never inspect arbitrary data to infer roles.
    return CSR.derive(rows,ids[1],ids[0],trust=m.trust,checked_at=CSR.now())

def stage_metadata(m,root,project,selected_ids,guards,output,declared,*,mode,code_only=True):
    from finish import production_cel_worker as CW,production_cels as PC
    need(mode in MODES,'unknown scene coordinator mode');k,name=MODES[mode]
    if code_only:need(output is None,'code-only preview cannot write');return dict(format=RULES,production_eligible=False)
    if mode==REPLAY and isinstance(declared,dict) and declared.get('id')=='prior-chapter-source-record':name='prior-chapter-source-record.json'
    need(type(declared) is dict and set(declared)=={'id','kind','path'} and (declared['kind'],declared['path'])==(k,name),'wrong exact scene output')
    hits=[s for s in project['stages'] if declared in s.get('makes',[])];need(len(hits)==1 and (mode==REPLAY or hits[0].get('diagnostic') is True) and hits[0].get('run')==['{py}','plan/chapter_scene_record.py',mode] and hits[0]['makes']==[declared],'scene coordinator must remain exact draft except approved source replay')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected_ids,guards);ids=[i for i in selected_ids if rec[i][1]['kind']!='code'];need(ids==hits[0]['inputs'],'selected scene input order/scope differs')
    diagnostic=hits[0].get('diagnostic') is True
    if not diagnostic:PC.approved(c,live,[*selected_ids,*guards])
    # This is identical current source checker DERIVE, using real runner trust
    # instead of a caller-declared fixture registry. No signature acceptance.
    d=replay_selected(live,ids) if mode==REPLAY else (source_selected if mode==SOURCE else assembly_selected)(live,root,project,ids)
    raw=canon(d)
    def fresh():
        fresh_m,fresh_c,now=CW.selected_tree(live,root,project,selected_ids,guards);need(now==rec,'scene selected/guard ancestry changed')
        if not diagnostic:PC.approved(fresh_c,fresh_m,[*selected_ids,*guards])
        again=replay_selected(fresh_m,ids) if mode==REPLAY else (source_selected if mode==SOURCE else assembly_selected)(live,root,project,ids);need(canon(again)==raw,'source permission/scene replay changed')
    fresh();W.atomic_output(p,{name:raw});f=p/name
    try:fresh();need(f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw),'staged scene record changed')
    except Exception:
        if p.resolve()==p and f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=mode,output=dict(id=declared['id'],kind=k,path=name,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected_ids],guards=[PC.pin(rec[i][1]) for i in guards],production_release=False,production_eligible=False)
REGISTRY=[dict(id=i,family='chapter-scene-record',purpose=p,applies_to=['studio'],inputs=['chapter-scene-source-plan-1','chapter-scene-assembly-1'],unit='item',tolerance='exact immutable selected canonical source + two independent readings + scene edit replay',tolerance_source='live chapter source replay and exact planner',department='planning',severity='blocking',checker='plan/chapter_scene_record.py:gate',controls=['f5_scene_assembly_routes:test_actual_factory_two_chapters'],faults=['f5_scene_assembly_routes:test_bad_or_guard_only_scene_source']) for i,p,fn in [('CSA-01','independently replay exact chapter source semantic plan','source_gate'),('CSA-02','independently replay exact location scene assembly','assembly_gate'),('CSA-03','no unverified metric scene transport narration or production authority','assembly_gate')]]
