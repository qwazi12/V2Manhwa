"""Trusted draft source-population work orders (never source approval).
Exact current authorized original source and optionally normalized/comparison
records. Unresolved source-integrity can expose actionable work before reader
preparation; its NEEDS REVIEW remains unchanged. No visual/model/media work.
"""
from collections import Counter
from plan import source_population_work as Q,story
from motion import worker as W
from studio import source_normalization as SN,role_output as RO
from finish import production_cel_worker as CW,production_cels as PC
from world import state_gate as WG
from series import source_integrity as SI,chapter_source_record as CSR,source_text
KIND=MODE='source-population-work-order';RULES=Q.FORMAT;WORKER='studio/population_work_record.py';GATE=KIND
need=PC.need

def declaration(i):
    need(PC.AD.ident(i),'exact population work order identity');return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))

def roles(kinds):
    c=Counter(kinds);chapter=[k for k in (SI.KIND,CSR.KIND) if c[k]]
    need(c['data']==1 and c[SN.SOURCE]<=1 and c['reader-reveal-comparison']<=1 and len(chapter)<=1 and all(c[k]==1 for k in chapter) and set(c)<={'data',SN.SOURCE,'reader-reveal-comparison',SI.KIND,CSR.KIND},'exact original source, optional normal source/comparison and chapter-only integrity/source roles')
    need(c[SN.SOURCE]==1 or chapter==[SI.KIND],'no-normalized-source path requires actual chapter integrity diagnostic')
    need(not c['reader-reveal-comparison'] or c[SN.SOURCE]==1,'comparison requires exact current normalized source')
    return True

def derive(c,m,E):
    from gateset import Ctx
    from studio import reader_commit_reveal as CR,reader_work_orders as RWO
    need(m.source_ok(),'current exact owner source permission required for population work order')
    ids=[i for i,x in E.items() if x['kind']!='code'];roles([E[i]['kind'] for i in ids]);source=next(i for i in ids if E[i]['kind']=='data');norm=next((i for i in ids if E[i]['kind']==SN.SOURCE),None);chapter=next((i for i in ids if E[i]['kind'] in (SI.KIND,CSR.KIND)),None);comparison=next((i for i in ids if E[i]['kind']==CR.COMPARISON_KIND),None)
    raw=SN.read(E,source);mode=SN.source_mode(raw);text,req=source_text.source_text(raw,mode);need((mode=='chapter-package')==bool(chapter),'chapter package requires exact current source or integrity replay role; typed text forbids chapter role')
    expected_norm=story.text_source(text,'typed story');chapter_blockers=[]
    if chapter:
        a=E[chapter];d=W.exact_json(SN.read(E,chapter),'chapter source record');source_replay=d['source_replay'] if a['kind']==SI.KIND else d
        pin=dict(id=source,version=E[source]['version'],fingerprint=E[source]['fingerprint'],sha256=E[source]['sha256']);need(source_replay.get('package')==pin and source in {x['id'] for x in a['parents']},'foreign/stale chapter package selected for work')
        if a['kind']==SI.KIND:
            need(a['draft'] is True,'chapter integrity cannot be production authority')
            F=SI.gate(Ctx(c.root,c.project,m.file(chapter),m=m,id=chapter));need(F and F[0]['rule']=='CSI-01' and F[0]['verdict']=='PASS' and all(x['rule']=='CSI-02' and x['verdict']=='NEEDS REVIEW' for x in F[1:]),'current original chapter integrity replay failed')
            chapter_blockers=d['source_blockers'];need(len(F)==1+len(chapter_blockers),'chapter source unresolved inventory differs')
        else:
            F=CSR.gate(Ctx(c.root,c.project,m.file(chapter),m=m,id=chapter));need(F and all(x['verdict']=='PASS' for x in F),'current original chapter source replay failed')
    if norm:
        need(set(SN._direct(m,norm))=={source,*([chapter] if chapter else [])},'normalized source selected from foreign exact source role')
        _,current=SN._source_proof(c,m,SN._rows(m,SN._direct(m,norm)),diagnostic=True);nraw=SN.read(E,norm);need(W.exact_json(nraw,'normalized source')==current==expected_norm,'normalized source readback differs')
    else:
        need(bool(chapter) and E[chapter]['kind']==SI.KIND,'no-normalized path only source integrity')
        nraw=Q.canon(expected_norm) # source request display only, never registered normalization
    cr=None
    if comparison:
        need(E[comparison]['draft'] is False,'draft comparison cannot imply accountable reader output')
        F=CR.gate(Ctx(c.root,c.project,m.file(comparison),m=m,id=comparison));need(F and all(x['verdict']=='PASS' for x in F),'current independent reader comparison replay failed')
        ancestors=m._upstream(comparison);orders=[i for i in ancestors if m.d['artifacts'][i]['kind']==RWO.KIND];need(len(orders)==1,'comparison not bound to exact addressed source work-order scope')
        order=W.exact_json(m.file(orders[0]).read_bytes(),'current reader work order');need(order['source']==RWO.pin(m,source) and order['normalized_source']==RWO.pin(m,norm) and order['chapter_source']==(RWO.pin(m,chapter) if chapter else None),'comparison belongs to foreign source/normalized/chapter scope');cr=SN.read(E,comparison)
    metadata=Q.from_source_artifacts(raw,nraw,cr)
    return dict(format=RULES,authority='CURRENT_SOURCE_POPULATION_WORK_METADATA_ONLY',roles=dict(original=RWO.pin(m,source),normalized=RWO.pin(m,norm) if norm else None,chapter=RWO.pin(m,chapter) if chapter else None,comparison=RWO.pin(m,comparison) if comparison else None),source_event=m.d['source']['event'],normalized_readback_only=norm is None,unresolved_chapter_source=chapter_blockers,population=metadata,source_semantics_approved=False,production_release=False,provider_authorized=False)

def stage_metadata(m,root,project,s,g,output,declared,*,code_only=True):
    if code_only:need(output is None,'metadata declaration only');return dict(format=RULES,production_release=False)
    need(declared==declaration(declared['id']),'exact declared population work output')
    live,c,rec=CW.selected_tree(m,root,project,s,g);need(all(rec[i][1]['kind']=='code' for i in g),'population work guards may contain implementation code only');ids=[i for i in s if rec[i][1]['kind']!='code'];hits=[z for z in project['stages'] if z.get('makes')==[declared] and z.get('run')==['{py}',WORKER,MODE]];need(len(hits)==1 and hits[0].get('diagnostic') is True and hits[0].get('inputs')==ids and not hits[0].get('guard_inputs'),'exact declared diagnostic population work stage')
    p=CW.attempt_folder(m,output);d=derive(c,live,SN._rows(live,ids));raw=Q.canon(d);f=p/declared['path']
    def fresh():
        m1,c1,r1=CW.selected_tree(live,root,project,s,g);need(r1==rec and derive(c1,m1,SN._rows(m1,ids))==d,'current source or comparison changed');SN._merge_ledger(c,m1)
    fresh();W.atomic_output(p,{declared['path']:raw})
    try:fresh();need(f.is_file() and not f.is_symlink() and f.read_bytes()==raw,'staged population work changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(mode=MODE,output=dict(declared,sha256=W.sha(raw)),diagnostic=True,production_release=False)

def gate(c):
    def row(v,o):
        a=c.m.d['artifacts'][c.id];return [dict(rule='POPULATION-WORK-01',verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(o)[:300],expected='current exact registered source-only population work orders, no source meaning/production approval',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='actual current immutable original source and independently replayed optional comparison scope',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m,S,a,E=SN.entries(c);need(a['kind']==KIND and a['draft'] is True and all(S[z['id']][0]['kind']=='code' for z in a.get('guard_parents',[])),'population work order is draft source metadata only; no semantic source via guard-only edge')
        d=derive(c,m,E);need(c.file.read_bytes()==Q.canon(d) and WG.snapshot(c)[1]==S,'current exact population work order replay differs');SN._merge_ledger(c,m)
        return row('PASS','exact current source population evidence requests; '+str(len(d['population']['jobs']))+' held source mentions; no source approval')
    except (Exception,SystemExit) as e:return row('FAIL',e)

def current(m,root,project):
    """Read-only operator display: never promote draft work or dispatch.
    A stored verdict alone is not current source evidence; replay actual gate.
    """
    from gateset import Ctx
    out=[]
    for st in project['stages']:
        if st.get('run')!=['{py}',WORKER,MODE]:continue
        for o in st.get('makes',[]):
            i=o['id'];a=m.d['artifacts'].get(i)
            if not a:out.append(dict(artifact=i,state='PENDING_REGISTERED_SOURCE_WORK',jobs=[]));continue
            try:
                from studio import lineage
                need(a['kind']==KIND and a['draft'] is True and o==declaration(i) and lineage.proven(m,i,st),'population work is not exact current ordinary diagnostic output')
                ctx=Ctx(root,project,m.file(i),m=m,id=i);F=gate(ctx)
            except (Exception,SystemExit) as e:out.append(dict(artifact=i,state='STALE_OR_UNVERIFIED_POPULATION_WORK',jobs=[],hold=str(e)));continue
            if not F or any(q['verdict']!='PASS' for q in F):out.append(dict(artifact=i,state='STALE_OR_UNVERIFIED_POPULATION_WORK',jobs=[],hold=F));continue
            d=W.exact_json(m.file(i).read_bytes(),'population work');out.append(dict(artifact=i,state=d['population']['status'],jobs=d['population']['jobs'],unresolved_chapter_source=d['unresolved_chapter_source'],source_semantics_approved=False))
    return out

REGISTRY=[dict(id='POPULATION-WORK-01',family='population-work',department='intake',purpose='exact current source crowd resolution work order replay without invented count or source approval',applies_to=['studio'],inputs=[RULES],unit='item',tolerance='exact registered current original source and optional independently replayed reader comparison; no source approval',tolerance_source='current authorized original source and exact source population work metadata',severity='blocking',checker=WORKER+':gate',gate=GATE,controls=['population_work_routes:test_actual_original_and_chapter_source_work'],faults=['population_work_routes:test_actual_original_and_chapter_source_work'])]

def metadata_witnesses(m,root,project,policy,registry,findings):
    """Exact diagnostic artifact evidence identity only, not a scene entity.
    Consume only an independently current actual PASS matching the registered
    gate and exact raw row. Retain raw audit; never suppress any review/fail,
    missing/stale/wrong evidence, or actual source population obligation.
    """
    import gateset as GS
    from studio import lineage,run as RUN
    from manifest import Manifest
    out=[]
    if policy.get('gates',{}).get(KIND)!={GATE:RULES}:return out
    route=GS.routed(KIND,GATE)
    if not route or route[0] is not GS.population_work_gate or WORKER not in route[1]:return out
    rule=registry.qualify('POPULATION-WORK-01',GATE)
    if rule is None or registry.by_id[rule].get('checker')!=WORKER+':gate':return out
    for st in project.get('stages',[]):
        try:
            if RUN.coordinator_mode(st)!=MODE:continue
            o=st['makes'][0];i=o['id'];a=m.d['artifacts'][i];need(a['kind']==KIND and a['draft'] is True and st.get('diagnostic') is True and o==declaration(i) and lineage.proven(m,i,st),'not exact current diagnostic work artifact')
            need(set(st['inputs'])=={q['id'] for q in a['parents'] if m.d['artifacts'][q['id']]['kind']!='code'} and all(m.d['artifacts'][q['id']]['kind']=='code' for q in a.get('guard_parents',[])),'current selected source lineage differs')
            matches=[f for f in findings if f.get('rule')=='POPULATION-WORK-01' and f.get('entity')==i];need(len(matches)==1,'missing or duplicate raw diagnostic population work evidence');f=matches[0]
            need(f.get('gate')==GATE and f.get('verdict')=='PASS' and not f.get('not_run') and f.get('evidence',{}).get('kind')=='measured' and f.get('units')==[i],'only actual independent measured PASS is a metadata identity match')
            witness=GS.witness_rows(m,i,a['version'],a['fp'],GATE,RULES);need(witness==[{k:v for k,v in f.items() if k not in ('gate','not_run')}],'stored or unrelated raw evidence is not a live machine witness')
            c=GS.Ctx(root,project,m.file(i),m=m,id=i);replay=GS.shaped(route[0](c),dict(artifact=i,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),route[1][0],RULES,allowed_checkers=route[1]);need(replay==witness and Manifest(m.path,m.project,trust=m.trust).d==m.d,'current exact diagnostic work replay changed')
            d=W.exact_json(m.file(i).read_bytes(),'current population work');out.append(dict(artifact=i,raw=f,source_status=d['population']['status'],pending_source_mentions=len(d['population']['jobs']),authority='EXACT_DIAGNOSTIC_METADATA_IDENTITY_ONLY_NO_SOURCE_OBLIGATION_COVERED'))
        except (Exception,SystemExit):continue
    return out
