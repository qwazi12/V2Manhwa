"""Publish only the canonical request in a current signed pre-request decision.

The stage never launches an executor, supplies a price, activates a budget or
writes the provider journal. The structural source-record gate stays separate.
The decision is checked again at consumption against the current journal.
"""
from pathlib import Path
from contextlib import contextmanager
from contextvars import ContextVar
import re
from typing import NamedTuple

from studio import provider_guard as G, provider_tool_validation as V, role_output as RO
from studio import provider_source_record as PSR, provider_request_input as I

ROOT = Path(__file__).resolve().parents[1]
KIND = MODE = 'provider-request'
WORKER = 'studio/provider_request_stage.py'
GATE = 'provider-request-stage'
RULES = VERSION = GATE+'-1'
TOOLS = V.PDR.TOOL
need = I.need


class Profile(NamedTuple):
    department: str
    job: str
    kind: str
    tools: tuple


def profile(role):
    """The environment uses drawing's executable/config, never its command/model."""
    from studio.production_contract import ident
    from assets import design_dispatch as DD
    from finish import production_cels as CEL
    from studio import typed_design_requests as TD
    if role==TD.ROLE:return TD.profile()
    art = tuple('art-'+k for k in TOOLS)
    if role=='art-provider-request':
        return Profile('drawing','cel-jobs',CEL.JOB_KIND,art)
    if role=='environment-provider-request':
        mixed = art[:2]+tuple('environment-tool-'+k for k in TOOLS[2:])
        return Profile('background','environment-art-jobs',DD.JOB_KIND,mixed)
    need(type(role) is str,'provider request role required')
    name,_,actor = role.partition('@')
    need(name in ('design-provider-request','component-provider-request') and ident(actor),
         'unknown provider request role')
    return Profile('character-design',name.replace('provider-request','art-jobs')+'@'+actor,
                   DD.JOB_KIND,tuple('design-tool-'+k for k in TOOLS))


def declaration(output_id,role):
    profile(role)
    return dict(id=output_id,kind=KIND,path=RO.scoped(output_id,KIND+'.json'),role=role)


def dg_declaration(mode,sid,params):
    need(mode==MODE and type(params) is dict and set(params)=={'role','output_id'},
         'exact request output and role required')
    o = declaration(**params)
    return WORKER,profile(o['role']).department,[o]


def validate_stage(st):
    from studio.production_contract import ident
    makes = st.get('makes')
    need(type(makes) is list and len(makes)==1 and type(makes[0]) is dict,'one provider request required')
    o = makes[0]
    need(set(st)<={'id','department','run','cwd','diagnostic','needs','inputs','guard_inputs','makes','retries'}
         and o==declaration(o.get('id'),o.get('role')) and ident(st.get('id'))
         and st.get('department')==profile(o['role']).department
         and st.get('run')==['{py}',WORKER,MODE] and st.get('cwd','.')=='.'
         and st.get('diagnostic',False) is False and 'files' not in st,
         'wrong request command, department or output')
    for key in ('needs','inputs','guard_inputs'):
        row = st.get(key)
        need(type(row) is list and row and all(type(i) is str and i for i in row)
             and len(set(row))==len(row),'missing or repeated request '+key)
    ids,proofs = st['inputs'],st['guard_inputs']
    need(st['id'] not in st['needs'] and len(proofs)==len(TOOLS) and not set(ids).intersection(proofs)
         and o['id'] not in ids+proofs and len(ids)>=2+len(TOOLS)
         and all(re.fullmatch(k+r':[A-Za-z0-9][A-Za-z0-9._ -]{0,63}',i)
                 for k,i in zip(TOOLS,ids[-len(TOOLS):])),
         'expected job, selected sources, four original tools and four separate proof guards')
    return MODE


def _job_profile(role,mode,kinds):
    """Check the producer family before consulting any job bytes."""
    from studio import run as RUN
    from assets import original_authoring as OA
    from world import native_environment_intent as NEI, environment_art_jobs as EJ
    from collections import Counter
    count = Counter(kinds)
    need(count['data'] and not (set(count) & {*TOOLS,KIND,V.KIND,'code','design-art-job-set',
                                            'production-cel-job-set'}),'foreign request source or missing data')
    if role=='art-provider-request':
        match = mode=='jobs' and all(count[k]==1 for k in ('motion','camera','xsheet','picture-plan','shot-plan'))
    elif role=='environment-provider-request':
        match = mode=='design-art-jobs' and count[EJ.KIND]==count[NEI.INTENT]==1
    elif role.startswith('component-provider-request@'):
        match = mode=='design-art-jobs' and all(count[k]==1 for k in (
            'character-sheet','skeleton','character-sheet-recipe'))
    else:
        match = (mode=='design-art-jobs' and count['design-job-set']+count[OA.SCENE_WORK]==1
                 or mode==RUN.CHAPTER_DESIGN_MODES[1] and count[RUN.CHAPTER_DESIGN_MODES[0]]==1)
    need(match,'wrong job producer for request role')


def _inspect(st,stages,chosen,home,*,signed=None):
    """Validate the actual runner edges, including the selected parents of the job.

    The live runner has no project-home parameter. Match raw source IDs by
    the exact signed input path in that case, never by a basename.
    """
    from studio import run as RUN, production_contract as PC
    validate_stage(st)
    role = st['makes'][0]['role']
    p = profile(role)
    stages = list(stages.values() if isinstance(stages,dict) else stages)
    by = {s['id']:s for s in stages}
    need(len(stages)==len(by) and list(chosen)==st['inputs'] and set(st['needs'])<=by.keys(),
         'missing, duplicate or substituted request dependency')
    ids = st['inputs']
    job,parents,tools = ids[0],ids[1:-len(TOOLS)],ids[-len(TOOLS):]
    roots = {}
    if signed is not None:
        roots = {a['path']:a for a in signed}
        need(len(roots)==len(signed),'aliased original source paths')
    def outputs(sid):
        s = by[sid]
        if signed is None or 'files' not in s or s.get('kind') in RUN.PL.POLICY['given']:
            return PC.source_outputs(s,home,RUN.PL.POLICY,ROOT)
        result = []
        for f in s['files']:
            row = roots.get(str(ROOT/f))
            need(row and row['kind']==s['kind'],'wrong signed job source')
            result.append(row)
        return result
    out = {d:outputs(d) for d in st['needs']}
    owner = {x['id']:(d,x['kind']) for d,group in out.items() for x in group}
    need(len(owner)==sum(map(len,out.values())) and set(owner)==set(ids+st['guard_inputs'])
         and all(out.values()) and all(not by[d].get('diagnostic') for d in out),
         'wrong or draft selected job, source or validation guard')
    sid,kind = owner[job]
    producer = by[sid]
    need(kind==p.kind and len(out[sid])==1 and 'run' in producer
         and set(producer['needs'])<=by.keys(),'missing typed job declaration')
    made = {d:[x['id'] for x in (out[d] if d in out else outputs(d))] for d in producer['needs']}
    need(RUN.selected_inputs(producer,made)==parents and
         all(owner[i][0] in producer['needs'] for i in parents),'wrong or missing exact selected job parents')
    _job_profile(role,RUN.coordinator_mode(producer),[owner[i][1] for i in parents])
    proofs = {}
    for i in st['guard_inputs']:
        d,k = owner[i]
        v = by[d]
        need(k==V.KIND and RUN.coordinator_mode(v)==V.MODE,'missing generated validation guard')
        key = v['makes'][0]['role']
        need(key in p.tools and key not in proofs,'duplicate or foreign validation role')
        n = p.tools.index(key)
        src = owner[tools[n]][0]
        need(v['needs']==[src] and by[src]['department']==V.ROLES[key][0]
             and V.validate_inputs(v,stages,[tools[n]],home),'proof does not validate the selected original')
        proofs[key] = i
    need(set(proofs)==set(p.tools),'incomplete validation guards')
    for other in stages:
        if other['id']==st['id']:
            need(other==st,'changed provider request declaration')
            continue
        for x in other.get('makes',[]):
            if x['kind']==V.KIND and x.get('role') in proofs:
                need(proofs[x['role']]==x['id'],'duplicate validation producer for role')
            if x['kind']==KIND and job in other.get('inputs',[]):
                need(x.get('role')!=role,'duplicate provider request for this job and role')
    from studio import typed_design_requests as TD
    TD.validate_request(st,by,owner,proofs)
    return {proofs[k]:i for k,i in zip(p.tools,tools)}


def validate_inputs(st,stages,chosen,home):
    _inspect(st,stages,chosen,home)
    return True


def proposal(role,req,bound,graph,*,job_stage=None,output_id=None):
    """Static declaration only. For partitioned work call once per bound job stage."""
    from studio import production_contract as PC
    p = profile(role)
    r = req[role]
    need(r.kinds==((KIND,1),) and r.department==p.department and set(r.guard_direct)==set(p.tools)
         and {k+'-input' for k in p.tools}<=set(r.direct) and p.job in r.direct+r.any_direct,
         'request differs from current production profile')
    by,out,_,_,selected,_ = graph
    if job_stage is None:
        job_stage, = bound[p.job]
    need(job_stage in bound[p.job],'foreign bound job role')
    job, = out[job_stage]
    need(job['kind']==p.kind,'wrong bound request job')
    stages,inputs = [job_stage],[job['id']]
    for i,(sid,_) in selected[job_stage].items():
        stages.append(sid)
        inputs.append(i)
    for k in p.tools:
        sid, = bound[k+'-input']
        orig, = out[sid]
        stages.append(sid)
        inputs.append(orig['id'])
    for k in p.tools:
        sid, = bound[k]
        proof, = by[sid]['makes']
        need(proof.get('role')==k and proof['kind']==V.KIND,'wrong bound validation role')
        stages.append(sid)
    sid = 'request-'+PC.digest([role,inputs])[:32] if output_id is None else output_id
    return dict(id=sid,mode=MODE,needs=list(dict.fromkeys(stages)),inputs=inputs,
                params=dict(output_id=sid,role=role))


def validate_binding(role,st,req,bound,graph,home):
    """Align the actual request with the independent PC role-to-stage map."""
    validate_inputs(st,graph[0],graph[4][st['id']],home)
    job_stage = graph[4][st['id']][st['inputs'][0]][0]
    q = proposal(role,req,bound,graph,job_stage=job_stage,output_id=st['makes'][0]['id'])
    need(st['makes']==[declaration(**q['params'])] and st['inputs']==q['inputs']
         and set(st['needs'])==set(q['needs']),'wrong bound request, actor, job or tool profile')
    return True


def _subject(role,project,doc,jobs):
    """The signed subset must address the exact actor or environment lane."""
    from assets import design_adoption as DA
    if role=='art-provider-request':
        return  # I.verified already validates CEL.dispatch_scope and the paint subset.
    rows = [j for j in doc['jobs'] if j['id'] in jobs]
    need(rows and sorted(j['id'] for j in rows)==jobs,'foreign selected jobs')
    from studio import typed_design_requests as TD
    if role==TD.ROLE:return TD.subject(project,doc,jobs)
    if role=='environment-provider-request':
        need(doc['authority']=='ENVIRONMENT_CANDIDATE_WORK_ORDER_ONLY'
             and all(j.get('environment_art') is True for j in rows),'foreign environment jobs')
        return
    actor = role.split('@')[1]
    cast = project['character_order_scope']['actors']
    subject = cast[actor]['subject']
    entity = subject['canonical_entity']
    need(subject['source_entity']==actor and subject['kind']=='character'
         and subject['asset_actor']==DA.stable_actor(entity)
         and sum(x['subject']['canonical_entity']==entity for x in cast.values())==1,
         'missing or mixed source character identity')
    for j in rows:
        s = j['subject']
        need(s['kind']=='character' and s['canonical_entity']==entity,'wrong character entity')
        if role.startswith('component-'):
            need(s['actor']==subject['asset_actor'] and j.get('independent_component_art') is True,
                 'wrong component actor')
        else:
            need(s['plan_subject']==actor and 'independent_component_art' not in j,
                 'wrong design actor')


def _receipt(o,h,body_digest,inputs,guards):
    return dict(format=RULES,mode=MODE,output=dict(o,sha256=h),input_sha256=body_digest,
                selected=inputs,guards=sorted(guards,key=lambda x:x['id']),
                provider_authorized=False,production_release=False)


def receipt_matches(st,proof,files,inputs,guards):
    """Lineage sorts stored input pins. The worker also preserves declaration order."""
    try:
        validate_stage(st)
        o, = st['makes']
        h = files[o['path']]['sha256']
        pins = inputs+guards
        by = {a['id']:a for a in inputs}
        ids = st['inputs']
        need(len({a['id'] for a in pins})==len(pins) and set(by)==set(ids)
             and all(set(a)==set(V.PIN) and G.integer(a['version'],1) and G.hash_ok(a['fp'])
                     and G.hash_ok(a['sha256']) for a in pins),'invalid receipt pins')
        ordered = [by[i] for i in ids]
        need(ordered[0]['kind']==profile(o['role']).kind and
             tuple(a['kind'] for a in ordered[-len(TOOLS):])==TOOLS and
             all(a['kind'] not in (*TOOLS,V.KIND,KIND,'code') for a in ordered[1:-len(TOOLS)]),
             'wrong receipt selected roles')
        codes = {a['id'] for a in guards if a['kind']=='code' and a['id'].startswith('src:')}
        evidence = {a['id'] for a in guards if a['kind']==V.KIND}
        need('src:'+WORKER in codes and evidence==set(st['guard_inputs'])
             and len(codes)+len(evidence)==len(guards),'wrong receipt guards')
        digest = proof['input_sha256']
        return (G.hash_ok(h) and G.hash_ok(digest) and set(files)=={o['path']}
                and G.canon(proof)==G.canon(_receipt(o,h,digest,ordered,guards)))
    except (ValueError,KeyError,TypeError,AttributeError,IndexError):
        return False


def _check_replay(raw,output,proof,recorded):
    """Byte identity including canonical serialization, decision and every guarded pin."""
    need(type(raw) is bytes and raw==output and G.sha(raw)==proof['output']['sha256']
         and G.canon(recorded)==G.canon(proof),'different request bytes, signed decision or input pins')


# A new issue, reservation or start always uses the current position.
# Only an existing record's gate may validate an issued job against
# its immutable pre-reservation position.
_READBACK = ContextVar('provider_published_check',default=None)


@contextmanager
def _published_check(m,project):
    token = _READBACK.set((m.path,project))
    try:
        yield
    finally:
        _READBACK.reset(token)


def _pre_request(live,project,job,selected,o,published):
    from studio import typed_design_requests as TD
    scope = _READBACK.get()
    actor = (o['role'].startswith('component-provider-request@') and TD.SAS.SOURCE in selected)
    from studio import typed_cel_settlement as TCS
    from studio import typed_plate_settlement as TPS
    if published and scope is not None and (
            o['role']==TD.ROLE or actor or TCS.applies(project,o) or TPS.applies(project,o)):
        need(scope[0]==live.path and scope[1] is project,'different published request scope')
        if TCS.applies(project,o) or TPS.applies(project,o):
            from studio import provider_quote_input as Q
            need(Q.prior(live,job)['gate']==Q.GATE,'published drawing or environment replay requires its independent quote')
        return I._verified(live,project,job,selected,published_request=o['id'])
    return I.verified(live,project,job,selected)


def _snapshot(m,project,selected,guards,o,*,published):
    from studio import manifest as M, signer as SG, lineage as LN, policy as PL, gateset as GS
    from studio import character_code_guards as CG
    from finish import production_cels as CEL
    need(type(m) is M.Manifest and m.trust==SG.PINNED.resolve() and not m._held
         and m.path==m.root/'manifest.json'==m.path.resolve() and m.path.is_file()
         and m.path.stat().st_nlink==1 and m.project==project['name']==m.d['project'],
         'ordinary current manifest required')
    need(o==RO.declared_output(project,o['id'],KIND),'different request declaration')
    st, = [s for s in project['stages'] if o in s.get('makes',[])]
    policy = PL.POLICY
    need(KIND in policy['internal'] and KIND not in policy['given'] and KIND not in policy['raw']
         and policy['gates'][KIND]['source-record']==PSR.RULES and GS.routed(KIND,'source-record')[0] is PSR.request_gate
         and policy['gates'][KIND][GATE]==RULES and GS.routed(KIND,GATE)[0] is gate
         and policy['gates'][V.KIND][V.GATE]==V.RULES and GS.routed(V.KIND,V.GATE)[0] is V.gate,
         'required request and validation gates missing')
    live = M.Manifest(m.path,m.project,trust=SG.PINNED)
    need(live.d==m.d and live.d['source']['authorised'] is True,'missing current source approval')
    records = live.d['artifacts']
    proofs = _inspect(st,project['stages'],selected,None,signed=live.d['source']['scope']['inputs'])
    worker = CG._worker(st)
    edge = {o['id']:(KIND,worker,selected,set(proofs),{})}
    scan,pins,required = CG._scripts(edge,{})
    need(set(guards)==set(proofs)|set(pins) and len(set(guards))==len(guards),
         'wrong request guard or implementation closure')
    CG._match(records,live.root,edge if published else {},pins,required)
    job = selected[0]
    need(CEL.selected(records[job])==selected[1:-len(TOOLS)] and
         all(CEL.selected(records[i])==[src] for i,src in proofs.items()),
         'different live job parents or tool guard inputs')
    need(not LN.unproven(live,guards,project['stages']),'unproven tool validation receipt')
    CEL.approved(None,live,guards)
    for i,src in proofs.items():
        v,a = records[i],records[src]
        need(v['kind']==V.KIND and a['kind'] in TOOLS
             and GS.routed(a['kind'],'source-record')[0] is V.PDR.source
             and policy['gates'][a['kind']]['source-record']==V.PDR.RULES,'wrong tool gate')
        V._witness(a,GS.witness_rows(live,src,a['version'],a['fp'],'source-record',V.PDR.RULES))
        row, = GS.witness_rows(live,i,v['version'],v['fp'],V.GATE,V.RULES) or []
        need(row['rule']=='PTV-01' and row['verdict']=='PASS' and row['units']==[i]
             and row['evidence']['kind']=='measured' and not row.get('missing_units'),
             'unverified current tool guard')
    body = _pre_request(live,project,job,selected,o,published)
    a = records[job]
    if o['role']!='art-provider-request':
        doc = G.parse(live.file(job).read_bytes(),a['sha256'],'approved job')
        _subject(o['role'],project,doc,body['jobs'])
        from studio import typed_design_requests as TD
        if o['role']==TD.ROLE:TD.require_source_cast(live,project)
        if o['role'].startswith('component-provider-request@') and TD.SAS.SOURCE in selected:
            from studio import typed_component_transport as TCT
            TD.require_source_cast(live,project)
            TCT.complete(o['role'],project,doc,body['jobs'],selected,{i:CEL.pin(records[i]) for i in selected})
    raw = G.canon(body['request'])
    need(0<len(raw)<=PSR.MAX_BILLING_BYTES,'request exceeds structural record limit')
    from studio import provider_quote_input as Q
    proof = _receipt(o,G.sha(raw),Q.input_digest(live,body),[V._pin(records[i]) for i in selected],
                     [V._pin(records[i]) for i in guards])
    if published:
        i = o['id']
        a = records[i]
        parts = Path(a['path']).parts
        folder = live.root.joinpath(*parts[:3])
        f,r = folder/o['path'],folder/LN.RECEIPT
        need(parts[:2]==('.store',st['id']) and parts[3:]==Path(o['path']).parts
             and parts[2].startswith(LN.key_of(st,a)+'-') and all(
                 p==p.resolve() and p.is_file() and p.stat().st_nlink==1 for p in (f,r))
             and f==live.file(i) and f.stat().st_size==len(raw)
             and G.sha(raw)==a['sha256'] and LN.proven(live,i,st),'stale request or receipt')
        receipt = G.parse(r.read_bytes(),LN.NOTE.fullmatch(a['note'])[2],'request receipt')
        _check_replay(raw,f.read_bytes(),proof,receipt['worker_proof'])
    scan.verify()
    need(M.Manifest(m.path,m.project,trust=SG.PINNED).d==live.d,'manifest changed during request replay')
    return body,raw,proof


def stage(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    """Write one private JSON request to the runner's empty staging folder."""
    need(mode==MODE and Path(root)==ROOT and type(code_only) is bool and type(declared) is dict
         and declared==declaration(declared.get('id'),declared.get('role')),'wrong provider request mode')
    if code_only:
        need(output is None,'preview cannot stage a request')
        return dict(mode=MODE,authority='CODE_ONLY_NO_REQUEST',provider_authorized=False,production_release=False)
    from finish import production_cel_worker as CW
    from motion import worker as W
    tmp = CW.attempt_folder(m,output)
    snapshot = _snapshot(m,project,selected,guards,declared,published=False)
    _,raw,proof = snapshot
    W.atomic_output(tmp,{declared['path']:raw})
    f = tmp/declared['path']
    try:
        need(f==f.resolve() and f.is_file() and f.stat().st_nlink==1 and f.stat().st_size==len(raw)
             and f.read_bytes()==raw and snapshot==_snapshot(m,project,selected,guards,declared,published=False),
             'request changed before staging completed')
    except (Exception,SystemExit):
        if f==f.resolve() and f.is_file() and f.stat().st_nlink==1 and f.stat().st_size==len(raw) and f.read_bytes()==raw:
            f.unlink()
        raise
    return proof


def _published(m,project,i):
    from finish import production_cels as CEL
    o = RO.declared_output(project,i,KIND)
    a = m.d['artifacts'][i]
    return _snapshot(m,project,CEL.selected(a),CEL.guarded(a),o,published=True)[0]


def verified(m,project,request_id):
    """Consumers require both live witnesses plus a fresh decision and ledger replay."""
    from finish import production_cels as CEL
    from studio import gateset as GS
    body = _published(m,project,request_id)
    a = m.d['artifacts'][request_id]
    CEL.approved(None,m,[request_id])
    for name,rv,rule in (('source-record',PSR.RULES,'PRS-01'),(GATE,RULES,'PRQ-01')):
        row, = GS.witness_rows(m,request_id,a['version'],a['fp'],name,rv) or []
        need(row['rule']==rule and row['verdict']=='PASS' and row['evidence']['kind']=='measured'
             and not row.get('missing_units'),'missing current provider request checks')
    return body


def gate(c):
    """Replay the published output against the signed decision, separately from PRS-01."""
    a = c.m.d['artifacts'][c.id]
    try:
        need(Path(c.root)==ROOT and Path(c.file)==c.m.file(c.id),'wrong request path')
        with _published_check(c.m,c.project):
            _published(c.m,c.project,c.id)
        verdict,why = 'PASS','Verified current decision, selected job, original tools, guards and receipt.'
    except (Exception,SystemExit):
        verdict,why = 'FAIL','Missing or changed decision, current ledger position, job, tool proof or receipt.'
    ok = verdict=='PASS'
    return [dict(rule='PRQ-01',verdict=verdict,entity=c.id,shot='all',frames=None,unit='artifact',
                 units=[c.id] if ok else [],missing_units=[] if ok else [c.id],observed=why,
                 expected='Canonical bytes of the independently authorized pre-request only',
                 evidence=dict(kind='measured',source='Current job and exact provider request replay',
                               checker=WORKER,checker_version=RULES,artifact=c.id,version=a.get('version'),
                               fingerprint=a.get('fp'),sha256=a.get('sha256')))]


REGISTRY = [dict(id='PRQ-01',family='provider-request-stage',department='studio',severity='blocking',
                 purpose='Provider request matches the current signed job input and validated tool roots',
                 applies_to=['studio'],checker=WORKER+':gate',inputs=[KIND,V.KIND,*TOOLS],unit='artifact',
                 tolerance='exact',tolerance_source='Approved job, four proofs, selected parents and signed decision',
                 controls=[],no_control_reason='No live job, owner signature or journal is used in data-only tests.',
                 faults=['provider_request_stage:test_wrong_parent_refused',
                         'provider_request_stage:test_substituted_guards_refused',
                         'provider_request_stage:test_unverified_request_refused'])]
