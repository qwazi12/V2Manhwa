"""Exact diagnostic source continuity and native world-authoring replay."""
from pathlib import Path
from studio import role_output as RO
from world import continuity_directives as CD,state_gate as WG,plan_world as PW
from plan import continuity_obligations as CO
from motion import worker as W
RULES='continuity-record-1';ADOPT_RULE='continuity-adoption-1';LEDGER='source-continuity';AUTHOR='continuity-authoring';COMPILE='continuity-world-compile'
APPROVED_LEDGER='approved-source-continuity';APPROVED_AUTHOR='approved-continuity-authoring';SYMBOLIC_RULES='approved-continuity-symbolic-1'
SYMBOLIC_MODES=(APPROVED_LEDGER,APPROVED_AUTHOR)
SOURCE_REQUIREMENTS='source-continuity-requirements';SOURCE_RULES='source-continuity-requirements-2'
MODES={SOURCE_REQUIREMENTS:(SOURCE_REQUIREMENTS,SOURCE_REQUIREMENTS+'.json'),'source-continuity':(LEDGER,'source-continuity.json'),'continuity-compile':(COMPILE,'continuity-world-compile.json'),'continuity-authoring':(AUTHOR,'continuity-authoring.json'),'continuity-directives':('world-directives','world-directives.json'),'native-continuity-proof':('native-continuity-proof','native-continuity-proof.json')}
MODES.update({k:(k,k+'.json') for k in SYMBOLIC_MODES})
def need(ok,msg):
    if not ok:raise ValueError(msg)
def selected(a,S):return [q['id'] for q in a['parents'] if S[q['id']][0]['kind']!='code']
def roles(m,ids,want):
    A=m.d['artifacts'];n=[i for i in ids if A[i]['kind']!='code'];need(len(n)==len(want),'wrong exact continuity selected role count')
    out={}
    for name,kind in want.items():
        q=[i for i in n if A[i]['kind']==kind];need(len(q)==1,'missing or duplicate selected '+kind);out[name]=q[0]
    return out
def row(c,rule,v,msg,kind='measured'):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact selected source/world continuity replay; no visual, physical or source permission approval',evidence=dict(kind=kind,source='actual registered source/native state and separately authored unknown directives',checker='world/continuity_record.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
def approved_requirements(m,c,rec,ids,guards):
    from finish import production_cels as PC
    selected=[i for i in ids if rec[i][1]['kind']!='code']
    need(len(selected)==1 and rec[selected[0]][1]['kind']=='plan-2' and rec[selected[0]][1].get('draft') is False,'exact approved current plan-2 required')
    from studio import native_chapter_coverage as NC
    need(all(i in m.d['artifacts'] for i in guards),'unregistered source obligation guard')
    from world import source_proof as SP
    from motion import chapter_scene_runtime as CRT
    local=SP.local_runtime(rec,selected[0])
    if local and local[1]==CRT.PLAN:
        # Distinct chapter scene proof comes from current canonical runtime
        # and independently replayed full chapter panel coverage, not an
        # old global plan or narration retime guard used as a local alias.
        need(not [i for i in guards if rec[i][1]['kind']!='code'],'chapter-local continuity cannot substitute a global coverage guard')
        SP.continuity_projection(c,m,rec,selected[0])
    else:
        NC.verify_guard(m,c,selected[0],guards)
        if local:SP.continuity_projection(c,m,rec,selected[0])
    PC.wait(m.source_ok(),'current source authorization required for obligations record')
    PC.approved(c,m,[*ids,*guards])
    p=WG.read(rec[selected[0]][0]);v=CO.derive(p)
    need(CO.verify(p,CO.canon(v)) and v['world_verified'] is False and v['production_eligible'] is False,'source obligations-only record cannot certify world')
    return dict(format=SOURCE_RULES,plan=PC.pin(rec[selected[0]][1]),obligations=v,authority='SOURCE_WORLD_OBLIGATIONS_ONLY',production_release=False)
def requirements_gate(c):
    from finish import production_cels as PC,production_cel_worker as CW
    def evidence(verdict,msg):
        f=row(c,'CONT-SOURCE-01',verdict,msg)
        f['expected']='exact source-approved symbolic obligations only; later source/author/physical/visual verification stays mandatory'
        f['evidence']['checker_version']=SOURCE_RULES
        return f
    try:
        from world import source_proof as SP
        SP.require_local_scope(c.m,c.project,[c.id]);m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==SOURCE_REQUIREMENTS and a.get('draft') is False,'draft cannot supply approved source obligations')
        ids=PC.selected(a);guards=PC.guarded(a);_,_,rec=CW.selected_tree(m,c.root,c.project,ids,guards)
        want=approved_requirements(m,c,rec,ids,guards)
        need(PW.canon(want)==PW.canon(WG.read(c.file)),'source obligations changed or self-resealed')
        need(WG.snapshot(c)[1]==S,'current source obligations changed')
        return [evidence('PASS','approved exact source plan replay; obligations only, no measured physical or visual authority')]
    except PC.Hold as e:return [evidence('NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [evidence('FAIL',str(e))]
def check_requirements_guard(m,c,S,a,plan,ledger):
    from finish import production_cels as PC
    ids=[q['id'] for q in a.get('guard_parents',[]) if S[q['id']][0]['kind']!= 'code']
    required=any(o.get('kind')==SOURCE_REQUIREMENTS for st in c.project.get('stages',[]) for o in st.get('makes',[]))
    if not ids and not required:return
    need(len(ids)==1 and S[ids[0]][0]['kind']==SOURCE_REQUIREMENTS,'exact independent source obligations guard required')
    d=WG.read(S[ids[0]][1]);need(d.get('plan')==PC.pin(S[plan][0]) and CO.canon(d.get('obligations'))==CO.canon(ledger),'foreign source obligation guard')
    from gateset import Ctx
    fs=requirements_gate(Ctx(c.root,c.project,S[ids[0]][1],m=m,id=ids[0]))
    need(fs and all(f['verdict']=='PASS' for f in fs),'current approved source obligation guard did not pass')
def approved_ledger(m,c,rec,ids,guards):
    """New immutable symbolic role, not a promoted diagnostic ledger."""
    from finish import production_cels as PC
    s=[i for i in ids if rec[i][1]['kind']!='code']
    r=roles(m,s,{'plan':'plan-2','requirements':SOURCE_REQUIREMENTS})
    need(all(rec[i][1].get('draft') is False for i in [*s,*guards]),'draft cannot supply approved symbolic ledger')
    need(not [i for i in guards if rec[i][1]['kind']!='code'],'symbolic ledger requires exact selected source requirements, not guard alias')
    PC.wait(m.source_ok(),'current owner source scope required')
    PC.approved(c,m,[*ids,*guards])
    q=rec[r['requirements']][1];need([i for i in PC.selected(q) if rec[i][1]['kind']!='code']==[r['plan']],'foreign independent source requirements ancestry')
    from world import source_proof as SP
    if SP.local_plan_record(rec,r['plan']):
        SP.continuity_projection(c,m,rec,r['plan'])
    p=WG.read(rec[r['plan']][0]);d=WG.read(rec[r['requirements']][0]);v=CO.derive(p)
    need(d==dict(format=SOURCE_RULES,plan=PC.pin(rec[r['plan']][1]),obligations=v,authority='SOURCE_WORLD_OBLIGATIONS_ONLY',production_release=False),'wrong exact source requirements replay')
    need(CO.verify(p,CO.canon(v)) and v['world_verified'] is False and v['production_eligible'] is False,'symbolic source obligations cannot certify world')
    return CO.canon(v)

def symbolic_gate(c,mode):
    from finish import production_cels as PC,production_cel_worker as CW
    def finding(v,msg):
        f=row(c,'CONT-SYMBOLIC-01' if mode==APPROVED_LEDGER else 'CONT-SYMBOLIC-02',v,msg,'measured' if v=='PASS' else 'declared')
        f['evidence']['checker_version']=SYMBOLIC_RULES;f['expected']='exact current source and approved symbolic declaration only; physical, material, visual and release gates remain independently required'
        return [f]
    try:
        from world import source_proof as SP
        SP.require_local_scope(c.m,c.project,[c.id]);m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==mode and a['draft'] is False,'symbolic continuation cannot be draft')
        ids=PC.selected(a);guards=PC.guarded(a);_,_,rec=CW.selected_tree(m,c.root,c.project,ids,guards)
        if mode==APPROVED_LEDGER:raw=approved_ledger(m,c,rec,ids,guards)
        else:
            from world import continuity_authority as CA
            raw,_=CA.approved_author(m,c,rec,ids,guards)
        need(raw==c.file.read_bytes(),'approved symbolic output differs from exact replay')
        again,rs=WG.snapshot(c);need(rs==S and again.source_ok() and again.d['source']==m.d['source'],'current symbolic continuity scope or source grant changed')
        if mode==APPROVED_AUTHOR:m.keep_events()
        return finding('PASS','exact newly authored current symbolic obligations, no physical/material/visual/release proof')
    except (PC.Hold,) as e:return finding('NEEDS REVIEW',str(e))
    except (Exception,SystemExit) as e:
        from world import continuity_authority as CA
        return finding('NEEDS REVIEW' if isinstance(e,CA.Hold) else 'FAIL',str(e))
def source(c):
    if c.m.d['artifacts'][c.id]['kind']==APPROVED_LEDGER:return symbolic_gate(c,APPROVED_LEDGER)
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==LEDGER and a['draft'],'source obligations only diagnostic')
        p=roles(m,selected(a,S),{'plan':'plan-2'})['plan']
        need(CO.verify(WG.read(S[p][1]),CO.canon(WG.read(c.file))),'continuity record differs')
        check_requirements_guard(m,c,S,a,p,WG.read(c.file))
        need(WG.snapshot(c)[1]==S,'continuity source changed')
        return [row(c,'CONT-01','PASS','exact independent actor/prop source and off-camera continuity obligations'),row(c,'CONT-03','NEEDS REVIEW','native world, source perception and visible behavior independently owed','declared')]
    except (Exception,SystemExit) as e:return [row(c,'CONT-01','FAIL',e)]
def author(c):
    if c.m.d['artifacts'][c.id]['kind']==APPROVED_AUTHOR:return symbolic_gate(c,APPROVED_AUTHOR)
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==AUTHOR and a['draft'],'world authoring remains diagnostic')
        direct=selected(a,S);raw=[i for i in direct if S[i][0]['kind']=='data']
        need(len(raw)<=1,'duplicate original authoring source')
        r=roles(m,[i for i in direct if i not in raw],{'plan':'plan-2','stage':'stage','ledger':LEDGER});d=WG.read(c.file)
        if raw:need(Path(S[raw[0]][1]).read_bytes()==c.file.read_bytes(),'typed authoring differs from exact selected authored raw bytes')
        need(type(d) is dict and set(d)=={'format','plan_sha256','stage_sha256','ledger_sha256','actors','props','air'} and d['format']==CD.FORMAT,'wrong exact world authoring envelope')
        need(all(d[k+'_sha256']==S[r[k]][0]['sha256'] for k in r),'stale world authoring source scope')
        need(CO.verify(WG.read(S[r['plan']][1]),Path(S[r['ledger']][1]).read_bytes()),'source ledger replay failed')
        need(WG.snapshot(c)[1]==S,'authoring scope changed')
        return [row(c,'CONT-02','PASS','authoring declaration exact typed source and stage pins'),row(c,'CONT-03','NEEDS REVIEW','separate independent source/author assumptions and native verification owed','declared')]
    except (Exception,SystemExit) as e:return [row(c,'CONT-02','FAIL',e)]
def compile_selected(m,root,project,ids):
    r=roles(m,ids,{'plan':'plan-2','stage':'stage','motion':'motion','ledger':LEDGER,'author':AUTHOR})
    return CD.prepare_registered(m,root,project,**r,diagnostic=True)
def compile_gate(c):
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==COMPILE and a['draft'],'continuity compiler is diagnostic only')
        d=WG.read(c.file);want=compile_selected(m,c.root,c.project,selected(a,S))
        need(PW.canon(want)==PW.canon(d),'native continuity compile differs from independent exact replay');need(d['production_eligible'] is False and d['production_blocking'] is True,'unapproved continuity cannot claim readiness')
        need(WG.snapshot(c)[1]==S,'continuity source scope changed')
        rows=[row(c,'CONT-04','PASS','exact native diagnostic world directive and ACT track replay')]
        # Do not demote actual native checker failures to a review-only label.
        bad=[f for k,v in d['world'].get('tracks',{}).items() if k.endswith('_findings') and isinstance(v,list) for f in v if f.get('verdict')=='FAIL']
        rows.extend(row(c,'CONT-04','FAIL',f.get('rule','native')+': '+str(f.get('observed',f.get('why','measured failure')))) for f in bad)
        rows.append(row(c,'CONT-03','NEEDS REVIEW','native/source/authoring holds remain; no semantic or visual approval','declared'))
        return rows
    except (Exception,SystemExit) as e:return [row(c,'CONT-04','FAIL',e)]
def stage_metadata(m,root,project,selected_ids,guards,output,declared,*,mode,code_only=True):
    from finish import production_cel_worker as CW,production_cels as PC,art_dispatch as AD
    need(type(code_only) is bool and mode in MODES,'invalid continuity metadata mode');kind,name=MODES[mode]
    if code_only:
        need(output is None,'code-only preview cannot target output')
        return dict(format=RULES,authority='CODE_ONLY_NO_OUTPUT',production_eligible=False)
    need(type(declared) is dict and set(declared)=={'id','kind','path'} and AD.ident(declared['id']) and (RO.matches(declared,dict(id=declared['id'],kind=kind,path=name)) if mode in (SOURCE_REQUIREMENTS,*SYMBOLIC_MODES) else (declared['kind'],declared['path'])==(kind,name)),'wrong exact continuity output')
    hits=[s for s in project['stages'] if declared['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(hits)==1 and (not hits[0].get('diagnostic') if mode in (SOURCE_REQUIREMENTS,*SYMBOLIC_MODES) else hits[0].get('diagnostic') is True) and hits[0].get('run')==['{py}','world/continuity_record.py',mode] and hits[0].get('makes')==[declared],'continuity metadata coordinator must remain diagnostic')
    from world import source_proof as SP
    SP.require_local_scope(m,project,[*selected_ids,*guards]);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected_ids,guards)
    ids=[i for i in selected_ids if rec[i][1]['kind']!='code'];need(set(ids)==set(hits[0]['inputs']),'continuity selected input list differs')
    if mode==SOURCE_REQUIREMENTS:
        raw=PW.canon(approved_requirements(live,c,rec,selected_ids,guards))
    elif mode==APPROVED_LEDGER:raw=approved_ledger(live,c,rec,selected_ids,guards)
    elif mode==APPROVED_AUTHOR:
        from world import continuity_authority as CA
        raw,_=CA.approved_author(live,c,rec,selected_ids,guards)
    elif mode=='source-continuity':
        plan=roles(live,ids,{'plan':'plan-2'})['plan'];d=CO.derive(WG.read(live.file(plan)));raw=CO.canon(d)
    elif mode=='continuity-compile':d=compile_selected(live,root,project,ids);raw=PW.canon(d)
    elif mode=='native-continuity-proof':
        from world import native_continuity_proof as NCP
        raw=PW.canon(NCP.derive_selected(live,root,project,ids))
    else:
        from world import continuity_adoption as CA
        raw=(CA.author_selected if mode=='continuity-authoring' else CA.directives_selected)(live,root,project,ids)
    def fresh():
        current,ctx,now=CW.selected_tree(live,root,project,selected_ids,guards);need(now==rec,'world continuity scope changed')
        if mode in SYMBOLIC_MODES:need(current.d['source']==live.d['source'],'current symbolic source grant changed')
        if mode in (SOURCE_REQUIREMENTS,*SYMBOLIC_MODES):CW.snapshot_same(live,c,rec,selected_ids,guards)
    name=declared['path'];fresh();W.atomic_output(p,{name:raw});f=p/name
    try:fresh();need(f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw),'continuity staged bytes changed')
    except Exception:
        if p.resolve()==p and f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    if mode==APPROVED_AUTHOR:live.keep_events()
    return dict(format=RULES,mode=mode,output=dict(id=declared['id'],kind=kind,path=name,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected_ids],guards=[PC.pin(rec[i][1]) for i in guards],production_release=False,production_eligible=False)
REGISTRY=[dict(id=i,family='continuity-record',purpose=p,applies_to=['studio'],inputs=['source-continuity-1','continuity-authoring-1','continuity-world-compile-1'],unit='item',tolerance='exact native/source and selected immutable replay',tolerance_source='independent source continuity ledger and actual native world compiler',department='world',severity='blocking',checker='world/continuity_record.py:'+fn,controls=['continuity_record:test_exact_registered_replay']+(['f6_continuity_directives:test_source_native_serialized_transition_roster_across_cuts'] if fn=='compile_gate' else []),faults=['continuity_record:test_wrong_or_guard_only_scope']+(['f6_continuity_directives:test_source_native_serialized_transition_roster_across_cuts'] if fn=='compile_gate' else [])) for i,p,fn in [('CONT-01','source world actor/prop continuity obligation replay','source'),('CONT-02','exact authored directive source binding','author'),('CONT-03','unverified world source/authoring/visual scopes remain HOLD','compile_gate'),('CONT-04','exact independently replayed native continuity compiler','compile_gate')]]
for _r in REGISTRY:
    if _r['id']=='CONT-04':
        _r['controls'].append('f6_continuity_channels:test_exact_compatible_source_channels_actual_native')
        _r['faults']+=['f6_continuity_channels:test_conflicting_or_unmeasured_channels_remain_held','f6_continuity_channels:test_conflicting_authored_priority_does_not_override_measured_composition']

def world_directives_source_proof(c):
    """Exact adopted diagnostic directives add independent replay; ordinary
    source-approved directives retain the unchanged WSP proof route."""
    from world import continuity_adoption as CA,source_proof as WSP
    need(CA.RULES==ADOPT_RULE,'continuity adoption rule drift')
    a=c.m.d['artifacts'][c.id]
    if any(c.m.d['artifacts'].get(x['id'],{}).get('kind')==COMPILE for x in a['parents']):
        return CA.gate(c)+WSP.gate(c)
    return WSP.gate(c)

REGISTRY.append(dict(id='CONT-SOURCE-01',family='continuity-record',purpose='exact approved symbolic source continuity obligations, not native physical proof',applies_to=['studio'],inputs=['plan-2',SOURCE_REQUIREMENTS],unit='item',tolerance='exact current registered approved plan and complete deterministic obligations replay',tolerance_source='approved source plan',department='world',severity='blocking',checker='world/continuity_record.py:requirements_gate',controls=['source_continuity_requirements:test_exact_metadata','source_continuity_requirements:test_registered_guarded_source_replay'],faults=['source_continuity_requirements:test_missing_approval_and_alias','source_continuity_requirements:test_registered_guarded_source_replay']))

REGISTRY.extend([dict(id=r,family='continuity-record',purpose=p,applies_to=['studio'],inputs=['plan-2',SOURCE_REQUIREMENTS,APPROVED_LEDGER,APPROVED_AUTHOR],unit='item',tolerance='exact independently scoped current immutable source/author replay; no physical, material, visual or release proof',tolerance_source='current source-approved symbolic obligations',department='world',severity='blocking',checker='world/continuity_record.py:'+fn,controls=['approved_symbolic_continuity:test_two_worlds_exact_symbolic'],faults=['approved_symbolic_continuity:test_draft_or_foreign_input','approved_symbolic_continuity:test_missing_review_or_wrong_packet']) for r,p,fn in [('CONT-SYMBOLIC-01','exact independently approved symbolic source ledger','symbolic_gate'),('CONT-SYMBOLIC-02','exact independently approved symbolic authoring bytes','symbolic_gate')]])
