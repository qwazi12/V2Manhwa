"""Fixed private metadata coordinator for the source precipitation chain.
No media, no provider, no approval. Every typed successor is a distinct draft.
"""
from pathlib import Path
from world import precipitation as P,precipitation_record as PR,precipitation_exposure as PPE,state_gate as WG
from motion import worker as W
from finish import production_cel_worker as CW
from render import native_raster_worker as NW
from studio import role_output as RO
AUTH='precipitation-authoring';RULES='precipitation-authoring-record-2'
MODES=(AUTH,PR.SPEC,PR.TRACK,PPE.KIND)
WORKER='world/precipitation_coordinator.py'
BASE=['story-source','story-reading','plan-2','motion','wind-source','wind-contract','wind-pin','wind-field']
FILES={k:k+'.json' for k in MODES}
need=PR.need

def declaration(mode,id,scoped=False):
    need(mode in MODES and isinstance(id,str) and bool(id),'unknown precipitation output mode/identity')
    p=FILES[mode]
    return dict(id=id,kind=mode,path=RO.scoped(id,p) if scoped else p)

def roles(mode,kinds):
    """Closed selected roles, independent of optional code/report guards."""
    if mode==AUTH:return kinds==['data',*BASE[:3]]
    if mode==PR.SPEC:return kinds==[*BASE,AUTH]
    if mode==PR.TRACK:return kinds==[*BASE,PR.SPEC]
    if mode==PPE.KIND:
        return kinds[:len(BASE)+3]==[*BASE,PR.SPEC,PR.TRACK,'stage'] and len(kinds)>len(BASE)+3 and all(k=='skeleton' for k in kinds[len(BASE)+3:])
    return False

def author(source_raw,reading_raw,plan_raw,raw):
    src=W.exact_json(source_raw,'normalized source');r=W.exact_json(reading_raw,'normalized reading');p=W.exact_json(plan_raw,'source plan');q=W.exact_json(raw,'raw authored weather')
    need(src.get('format')=='story-source-1' and P.exact(src,p['source']) and src['sha256']==P.P.X.sha(src['units']),'source differs from exact normalized source plan')
    need(p.get('format')=='plan-2' and p['plan_sha256']==P.P.X.sha({k:v for k,v in p.items() if k!='plan_sha256'}) and not P.P.validate_source_effects(p,r),'independent current source weather/ownership ledger differs')
    need(type(q) is dict and set(q)=={'format','spec'} and q['format']=='precipitation-authoring-1','exact author wrapper required')
    s=q['spec'];keys={'format','authority','source_assumption','receiver_surface','receiver_model','receiver_material','emitter','drop','gravity_mps2','initial_receiver_kg','schedule','drain'}
    need(type(s) is dict and set(s)==keys and s['format']=='precipitation-spec-1' and s['authority']=='AUTHOR_INFERRED_CANDIDATE','exact separate inferred finite physical model, not source authority')
    need(s['receiver_surface'] in {x['id'] for place in p['places'] for x in place['surfaces']},'foreign authored finite receiver')
    events=[x for x in p['reader']['source_effects'] if x.get('field') in ('precipitation','residual_water')]
    need(events and all(x['actor']=='world' and x['target'] is None and x['verb'] in ('rain','rain_stop','runoff') for x in events),'source weather not supported finite collector rain/cessation/runoff scope')
    rows=s['schedule'];need(type(rows) is list and len(rows)==len(events),'exact source weather event schedule required')
    actions={x['event']:x for x in p['actions'] if x['role']=='told'}
    native_per=P.exact_index(P.rational([240,1],positive=True)/P.rational(p['timing']['hz'],positive=True),'exact source rain native clock')
    prev=-1
    for x,e in zip(rows,events):
        need(type(x) is dict and set(x)=={'event','i','source','rate_kg_m2_s'} and x['event']==e['event'] and P.exact(x['source'],e['source']),'stale or foreign authored weather event/source')
        lo,hi=p['timing']['actions'][actions[e['event']]['id']]['f']
        need(type(x['i']) is int and prev<x['i'] and lo*native_per<=x['i']<hi*native_per,'weather author onset outside exact source action')
        prev=x['i'];rate=P.number(x['rate_kg_m2_s'],'weather flux',0.,1.)
        need((rate>0)==(e['verb']=='rain'),'cessation/runoff must not emit precipitation')
    # Full geometry/material, numeric model and onset dynamics independently
    # checked later at exact typed spec gate; raw author remains draft.
    return W.canon(q)+b'\n'

def entries(rec,selected):
    return {i:dict(path=str(rec[i][0]),kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],parents=a['parents'],draws=a.get('draws'),draft=bool(a.get('draft'))) for i in selected for a in [rec[i][1]]}
def author_selected(E,selected):
    ri,si,bi,pi=selected
    need(si in PR.REC.ancestry(E,pi) and bi in PR.REC.ancestry(E,pi) and si in PR.REC.ancestry(E,bi),'independent normalized source/reading direct lineage missing')
    data=[W.read_json(E,i,{E[i]['kind']})[1] for i in (si,bi,pi,ri)]
    return author(*data)

def selected_tree(m,root,project,selected,guards):
    # Full independent closure per attempt, but calculate project declaration
    # paths once and hash every exact selected/guard ancestor only once. Never
    # reuse an earlier witness or read an unregistered side file.
    from manifest import Manifest,dependency_refs
    from gateset import Ctx
    from assets import pack_gate as PG
    need(isinstance(m,Manifest) and isinstance(project,dict) and project.get('name')==m.project,'ordinary live manifest/project required')
    ids=[*selected,*guards];need(selected and all(isinstance(i,str) and i for i in ids) and len(ids)==len(set(ids)),'missing/duplicate selected or guard role')
    live=Manifest(m.path,project=m.project,trust=m.trust);ctx=Ctx(root,project,live.path,m=live,id=None);declared=PG._declared(ctx)
    rec={};active=set()
    def visit(i):
        need(i not in active,'registered weather dependency cycle')
        if i in rec:return
        active.add(i);q,a=PG._pin(live,i,declared);rec[i]=(q,a)
        for r in dependency_refs(a):
            visit(r['id']);b=rec[r['id']][1]
            need(all(r[k]==b[k] for k in ('id','version','fp','sha256')),'stale current weather dependency '+r['id'])
        active.remove(i)
    for i in ids:visit(i)
    need(all(m.d['artifacts'].get(i)==a for i,(_,a) in rec.items()),'stale caller manifest')
    return live,ctx,rec

def normalized_proof(live,root,project,selected):
    from studio import source_normalization as SN
    from gateset import Ctx
    for i,fn,rule in ((selected[1],SN.source_gate,'SN-01'),(selected[2],SN.reading_gate,'SN-02')):
        rows=fn(Ctx(root,project,live.file(i),m=live,id=i))
        need(any(x['rule']==rule and x['verdict']=='PASS' for x in rows) and not any(x['verdict']=='FAIL' for x in rows),'actual registered normalized source/reader replay missing '+i)

def derive(m,root,project,selected,guards,mode):
    live,c,rec=selected_tree(m,root,project,selected,guards)
    need(all(rec[i][1]['kind'] in ('code','report') for i in guards),'only exact supporting code/report guards, never hidden author source')
    E=entries(rec,selected);need(roles(mode,[E[i]['kind'] for i in selected]),'exact ordered selected precipitation role roster required')
    if mode==AUTH:
        normalized_proof(live,root,project,selected);raw=author_selected(E,selected)
    else:
        # The fixed spec path must independently re-run exact typed author
        # provenance. No arbitrary direct data author or legacy raw promotion.
        from gateset import Ctx
        if mode==PR.SPEC:
            ai=selected[-1];a=rec[ai][1]
            ar=author_gate(Ctx(root,project,rec[ai][0],m=live,id=ai))
            need(a.get('draft') is True and any(x['rule']=='PPA-01' and x['verdict']=='PASS' for x in ar) and not any(x['verdict']=='FAIL' for x in ar),'actual registered weather author current source replay missing')
            need({q['id'] for q in a['parents']} >= set(selected[:3]),'weather author belongs to foreign normalized source')
        else:
            si=selected[len(BASE)];a=rec[si][1];g=PR.spec_gate(Ctx(root,project,rec[si][0],m=live,id=si))
            need(a.get('draft') is True and any(x['rule']=='PPT-01' and x['verdict']=='PASS' for x in g) and not any(x['verdict']=='FAIL' for x in g),'actual current typed weather specification replay missing')
            need(sum(rec[x['id']][1]['kind']==AUTH for x in a['parents'])==1,'legacy raw weather authority cannot supply this fixed stage')
        raw=(PPE.build(E,diagnostic=True) if mode==PPE.KIND else PR.build(E,diagnostic=True,emit='spec' if mode==PR.SPEC else 'tracks'))[FILES[mode]]
    _,_,now=selected_tree(live,root,project,selected,guards);need(now==rec,'selected native precipitation source changed')
    return raw,rec

def stage(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    need(code_only is False,'fixed diagnostic metadata worker requires actual coordinator attempt')
    need(isinstance(declared,dict) and RO.matches(declared,declaration(mode,declared['id'])),'wrong exact precipitation declaration')
    path=CW.attempt_folder(m,output);raw,rec=derive(m,root,project,selected,guards,mode)
    f=NW.atomic_stage(m,path,declared['path'],raw)
    try:
        _,_,now=selected_tree(m,root,project,selected,guards)
        need(now==rec and f.resolve()==f and f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw),'precipitation source changed while staging')
    except Exception:
        if f.resolve()==f and f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format='precipitation-coordinator-1',mode=mode,output=dict(id=declared['id'],kind=mode,path=declared['path'],sha256=W.sha(raw)),selected=[PR.REC.pin(i,entries(rec,[i])) for i in selected],guards=[PR.REC.pin(i,entries(rec,[i])) for i in guards],must_register_draft=True,production_eligible=False,authority='NATIVE_WEATHER_METADATA_ONLY')

def author_gate(c):
    def line(rule,v,detail,kind='measured'):
        a=c.m.d['artifacts'][c.id]
        return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(detail)[:300],expected='exact original normalized source and separately supplied inferred rain/collector specification',evidence=dict(kind=kind,source='registered selected independent source/reading/plan and author wrapper',checker='world/precipitation_coordinator.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==AUTH and a.get('draft') is True,'exact diagnostic typed weather author required')
        sel=[q['id'] for q in a['parents']];rec={i:(Path(path),b) for i,(b,path) in S.items()};E=entries(rec,sel);need(roles(AUTH,[E[i]['kind'] for i in sel]),'wrong exact selected author source roles')
        normalized_proof(m,c.root,c.project,sel)
        need(author_selected(E,sel)==Path(c.file).read_bytes() and WG.snapshot(c)[1]==S,'typed weather author differs from exact original source bytes')
        return [line('PPA-01','PASS','exact source span, weather-event schedule/clock and distinct author candidate verified'),line('PPA-02','NEEDS REVIEW','actual source physical material/geometry, water and visual authority absent','declared')]
    except (Exception,SystemExit) as e:return [line('PPA-01','FAIL',e)]
REGISTRY=[dict(id=i,family='precipitation-authoring',purpose=p,applies_to=['studio'],inputs=[AUTH,'story-source','story-reading','plan-2'],unit='item',tolerance='exact current normalized source event/clock and inferred author scope',tolerance_source='source independent reading and explicit author wrapper',department='world',severity='blocking',checker='world/precipitation_coordinator.py:author_gate',controls=['precipitation_coordinator:test_actual_fixed_modes_and_factory','precipitation_coordinator:test_current_coordinator_receipts_two_sources'],faults=['precipitation_coordinator:test_foreign_author_and_guard_only']) for i,p in [('PPA-01','exact current independent source weather author'),('PPA-02','actual physical/source/material/visual authority remains separately held')]]
