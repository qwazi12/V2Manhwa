"""Source-approved native world compilation, not actual physical/art proof.

Trusted coordinator only. The material callback is derived from exact current
independently reviewed WSP field claims, not a submitter-supplied Boolean.
No model or media access, no external execution or approvals.
"""
from pathlib import Path
from world import plan_world as PW,source_proof as SP,motion3_air as AIR
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from studio import role_output as RO
RULES='approved-native-world-compile-2'
WORKER='world/approved_world_compile.py'
MODES={k:'approved-'+k for k in ('actor-state-plan','air-roster','air-spec','world-compile')}
OUTPUTS={v:k for k,v in MODES.items()}
need=PC.need;wait=PC.wait
def declaration(mode,i):
    need(mode in OUTPUTS and PC.AD.ident(i),'exact approved world output mode')
    k=OUTPUTS[mode]
    return dict(id=i,kind=k,path=k+'.json')

def material_verifier(D,source,records,clock):
    """Exact full scoped WSP claim roster and current independent material
    artifact identity. The material numbers are approved source descriptions
    or authored assumptions, NEVER an instrument measurement.
    The caller must already replay the actual signed registered source ledger.
    """
    wait(not source['missing'],'independent source/material field obligations unresolved')
    air=D.get('air');wait(type(air) is dict,'missing independently sourced AIR inventory')
    need(set(air)=={'source','scope','entities','coverage','gravity_mps2','field'},'invalid exact AIR envelope')
    scopes=PW.roster(air['scope'],'approved material scope');entities=PW.roster(air['entities'],'approved material entities');cover=PW.roster(air['coverage'],'approved effect subject coverage')
    wait(scopes and cover,'nonempty independently reviewed material and effect coverage required')
    need(set(scopes)==set(entities),'foreign/missing exact effect source entity')
    # Recompute all AIR source field leaves (including whole timed series)
    # independently from actual reviewed directive bytes, not supplied expected.
    projected={'format':D['format'],'plan_sha256':D['plan_sha256'],'stage_sha256':D['stage_sha256'],'actors':{},'props':{},'air':air}
    slots,_=SP.slots(projected,clock.terminal_i,{})
    paths={k:w for k,w in slots.items() if k.startswith('/air/')}
    actual={k:v for k,v in source['claims'].items() if k.startswith('/air/')}
    need(set(actual)==set(paths),'omitted/foreign independent AIR field claim')
    for k,w in paths.items():
        r=actual[k]
        need(r['path']==k and r['scope']==w['scope'] and r['value_sha256']==w['value_sha256'] and source['expected'].get(k)==w,'stale or wrong AIR field bytes/scope')
        ep=r['evidence']['artifact'];i=ep['id']
        need(i in records and PC.pin(records[i][1])==ep and records[i][1].get('draft') is False and i!=source['raw']['id'],'foreign, stale or draft independent AIR evidence')
        wait(r['relation'] in ('source-quote','panel-description','approved-design','engineering-assumption','artifact-hash'),'unsupported AIR source relation')
    owners={}
    for who,r in cover.items():
        need(r.get('fixture') is not True and type(r.get('effects')) is list and len(r['effects'])==len(set(r['effects'])) and PW.text(r.get('source')) and (r['effects'] or PW.text(r.get('none_reason'))),'invalid source effect coverage or synthetic fixture')
        for e in r['effects']:
            need(e in scopes and e not in owners,'duplicate/foreign effect subject ownership');owners[e]=who
    need(set(owners)==set(scopes),'effect inventory not wholly assigned to exact subject coverage')
    entity_indices={r['id']:i for i,r in enumerate(air['entities'])}
    for n,r in enumerate(air['scope']):
        eid=r['id'];e=entities[eid];j=entity_indices[eid]
        need(r.get('fixture') is not True and e.get('fixture') is not True and all(r.get(k)==e.get(k) for k in ('id','kind','mode','anchor')) and e.get('material_source')==r['source'],'foreign effect identity, fixture or material source')
        if r.get('anchor') is not None:
            need(r['anchor'].get('actor')==owners[eid],'effect material belongs to a different subject')
        claim=actual[f'/air/scope/{n}/source_sha256'];mat=claim['evidence']['artifact']
        need(claim['relation']=='artifact-hash' and mat['sha256']==r['source_sha256'] and mat['kind'] in ('data','character-sheet','asset-catalog'),'effect lacks exact independent registered material source hash')
        # A material hash alone is not evidence belonging to this effect.
        # Require the same independently approved evidence to actually support
        # at least one entity-specific authored fact beyond the hash. The
        # existing WSP ledger validates each quote/description/assumption.
        prefix=(f'/air/scope/{n}/',f'/air/entities/{j}/')
        wait(any(k.startswith(prefix) and k!=claim['path'] and z['evidence']['artifact']==mat and z['relation']!='artifact-hash' for k,z in actual.items()),'material artifact has no exact effect-specific reviewed field evidence')
    # These numerical validators check completeness, not actual measurement.
    AIR.vector(air['gravity_mps2'],'authored gravity')
    AIR.field(clock,air['field'])
    cov={k:W.canon(v) for k,v in cover.items()}
    pair={i:(W.canon(r),W.canon(entities[i])) for i,r in scopes.items()}
    def verify(r,e):
        i=r.get('id')
        return cov.get(i)==W.canon(r) if e is None else pair.get(i)==(W.canon(r),W.canon(e))
    return verify

def classify_numeric_reviews(out,motion):
    """Only named supported downstream observations may remain unapproved.
    Unknown geometry, missing samples/joints, unsupported conditions, and
    unexpected review reasons remain a blocking source/numeric hold.
    """
    clock=AIR.MotionClock.from_motion(motion);owed=[]
    allowed={
      ('ACT-05','inert-body external force/load is not independently verified here'):'external-force-and-load',
      ('ACT-05','condition has source record but is not independently diagnosed by joints'):'independent-condition-perception',
      ('ACT-05','action semantics not independently demonstrated by this module'):'independent-source-action-performance',
      ('ACT-PROP','ownership/anchor transition is recorded; actual hand/material contact and force not proved here'):'independent-prop-contact-load',
    }
    for lane in ('actor','air'):
        findings=out['tracks'].get(lane+'_findings')
        wait(findings,'actual native '+lane+' numerical replay missing')
        for f in findings:
            need(f.get('verdict') in ('PASS','FAIL','NEEDS REVIEW'),'unexpected native finding verdict')
            need(f['verdict']!='FAIL','actual native '+lane+' numerical contradiction')
            if f['verdict']=='PASS':continue
            scope=f.get('i');msg=f.get('observed','');r=f.get('rule');entity=f.get('entity');kind=allowed.get((r,msg)) if lane=='actor' else None
            if lane=='actor' and r=='ACT-04' and msg.endswith(' lifecycle transition explicit; entry/exit visual causality not witnessed'):kind='independent-entry-exit-visual-causality'
            if lane=='actor' and r=='ACT-03' and msg.endswith(' deliberate nonresponse has authored reason; causality not measured'):kind='independent-perception-causality'
            wait(kind is not None and type(scope) is list and len(scope)==2 and all(type(x) is int for x in scope) and 0<=scope[0]<=scope[1]<=clock.terminal_i and type(entity) is str and entity,'unresolved native '+lane+' numeric coverage: '+str(f)[:250])
            owed.append(dict(lane=lane,rule=r,entity=entity,i=list(scope),reason=msg,review_kind=kind,finding_sha256=W.sha(W.canon(f)),approved=False))
    return owed

def approved_output(raw,pins,source,records,kind,roster=None,*,return_review=False):
    """Pure numerical replay with already independently verified source.
    This function is not a manifest approval or a public worker entrypoint.
    """
    S=PW.pin(raw['stage'],pins['stage'],'stage');D=PW.pin(raw['directives'],pins['directives'],'directives')
    clock=AIR.MotionClock(S['hz'],S['samples_n'])
    verify=material_verifier(D,source,records,clock)
    out=PW.compile_world(raw['plan'],raw['stage'],raw['directives'],pins,motion_bytes=raw['motion'],diagnostic=False,material_verifier=verify)
    need(not out.get('native_prop_owner_conflicts'),'native prop ownership contradicts current source')
    need(not any(f['verdict']=='FAIL' for lane in ('actor','air') for f in out['tracks'].get(lane+'_findings',[])),'actual native world numerical contradiction')
    wait(out['status']!='BLOCKED','approved numeric world/material/source coverage unresolved '+str(out['unresolved'][:3]))
    need(all(out.get(k) is not None for k in ('actor_state_plan','air_roster','air_spec')),'incomplete approved source model')
    M=PW.pin(raw['motion'],pins['motion'],'motion')
    reviews=classify_numeric_reviews(out,M)
    out['downstream_review']=dict(rows=reviews,sha256=W.sha(W.canon(reviews)),approved=False,physical_visual_release=False)
    if kind=='air-spec':
        wait(roster is not None,'independently current typed roster required')
        pin,b=roster;need(W.sha(b)==pin['sha256'] and b==PW.canon(out['air_roster'])+b'\n','foreign/stale independently approved roster bytes')
        out['registered_roster']=dict(id=pin['id'],sha256=pin['sha256'],version=pin['version'],fingerprint=pin['fp'])
    else:need(roster is None,'foreign roster input')
    b=PW.serialized_outputs(out,kind)[kind+'.json'];return (b,out['downstream_review']) if return_review else b

def derive(m,c,rec,selected,guards,kind):
    from gateset import Ctx
    from world import approved_continuity_compile as ACC
    need(kind in MODES,'wrong approved world output')
    s=[i for i in selected if rec[i][1]['kind']!='code'];roles={'plan':'plan-2','stage':'stage','motion':'motion','directives':'world-directives'}
    if kind=='air-spec':roles['roster']='air-roster'
    ids={k:next((i for i in s if rec[i][1]['kind']==v),None) for k,v in roles.items()}
    need(None not in ids.values() and len(set(s))==len(s)==len(roles) and set(ids.values())==set(s),'exact approved world selected roles required')
    need(not [i for i in guards if rec[i][1]['kind']!='code'],'noncode guard cannot replace selected world input')
    need(all(a.get('draft') is False for _,a in rec.values()),'draft ancestry cannot supply approved world source')
    wait(m.source_ok(),'current owner source authorization required')
    PC.approved(c,m,[*selected,*guards])
    p,b=rec[ids['directives']]
    source=SP.authored(Ctx(c.root,c.project,p,m=m,id=b['id']),m,rec,b,p)
    wait(not source['missing'],'independent current WSP material/source evidence incomplete')
    ctx=source['ledger']['context']
    need(all(ctx[k]==PC.pin(rec[ids[k]][1]) for k in ('plan','stage')) and ('motion' not in ctx or ctx['motion']==PC.pin(rec[ids['motion']][1])),'foreign exact current WSP plan/stage/motion')
    need(ids['stage'] in PC.selected(rec[ids['motion']][1]) and ids['plan'] in PC.selected(rec[ids['stage']][1]),'native stage/motion detached from source')
    co=[i for i in PC.guarded(b) if rec[i][1]['kind']==ACC.KIND]
    if source['ledger'].get('format')==SP.NATIVE_FORMAT:wait(len(co)==1,'native approved world requires exact approved continuity compile guard')
    if co:
        need(len(co)==1 and SP.CEL.read(rec[co[0]][0])['roles']['motion']==PC.pin(rec[ids['motion']][1]),'approved continuity directives derived from another native motion')
    raw={k:Path(rec[i][0]).read_bytes() for k,i in ids.items() if k!='roster'}
    pins={k:rec[ids[k]][1]['sha256'] for k in raw}
    need(all(W.sha(b)==pins[k] for k,b in raw.items()),'registered world source bytes changed')
    roster=None
    if 'roster' in ids:
        rp,ra=rec[ids['roster']];need(set(i for i in PC.selected(ra) if rec[i][1]['kind']!='code')=={ids[k] for k in ('plan','stage','motion','directives')},'roster has foreign selected source scope')
        roster=(PC.pin(ra),Path(rp).read_bytes())
    result,review=approved_output(raw,pins,source,rec,kind,roster,return_review=True)
    return result,{**source,'numeric_review':review}

def stage_declared(c,a,kind):
    hits=[s for s in c.project['stages'] if a['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(hits)==1 and hits[0].get('diagnostic',False) is False and hits[0].get('run')==['{py}',WORKER,MODES[kind]] and len(hits[0].get('makes',[]))==1 and RO.matches(hits[0]['makes'][0],declaration(MODES[kind],a['id'])),'exact trusted approved world coordinator required')
    return hits[0]

def approved_replay(c,m,rec,a,p):
    kind=a['kind'];need(kind in MODES and a.get('draft') is False,'draft or foreign approved world kind')
    st=stage_declared(c,a,kind);s=PC.selected(a);g=PC.guarded(a)
    need(set(st['inputs'])=={i for i in s if rec[i][1]['kind']!='code'},'declared world input differs from actual selected scope')
    raw,source=derive(m,c,rec,s,g,kind)
    need(Path(p).read_bytes()==raw,'approved world output differs from exact independent replay')
    from manifest import Manifest
    now=Manifest(m.path,project=m.project,trust=m.trust)
    wait(now.source_ok() and now.d['source']==m.d['source'],'current world source grant changed during replay')
    PC.approved(c,now,[*s,*g])
    return source

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    need(mode in OUTPUTS and type(code_only) is bool,'exact approved world mode')
    if code_only:
        need(output is None,'code-only cannot write approved world output');return dict(mode=mode,production_release=False)
    kind=OUTPUTS[mode];need(RO.matches(declared,declaration(mode,declared['id'])),'wrong approved world declaration')
    SP.require_local_scope(m,project,[*selected,*guards]);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    st=stage_declared(c,declared,kind);need(set(st['inputs'])=={i for i in selected if rec[i][1]['kind']!='code'},'world stage input mismatch')
    raw,_=derive(live,c,rec,selected,guards,kind)
    CW.snapshot_same(live,c,rec,selected,guards);W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==W.sha(raw),'staged approved world changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=mode,output={**declared,'sha256':W.sha(raw)},physical_verified=False,visual_verified=False,production_release=False)
