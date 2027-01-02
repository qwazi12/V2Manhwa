"""Signed, metadata-only continuation from an empty-prop ledger.

Only the existing workers may compile, execute, observe and certify. Original
tool references are not enrollment, proof of isolation or permission to run.
"""
from collections import Counter
from pathlib import Path

from studio import typed_ledger_requests as L
from render import ordinary_prop_amodal as PA
from finish import cel_independent_observer as IO

PC,A,RUN,need,C = L.PC,L.A,L.RUN,L.need,L.C
RT,PP,NF,NRA = PA.RT,PA.PP,PA.NF,PA.VIS.NRA
FIELD = 'typed_candidate_inputs'
PREFIX = 'src-typed-candidate-'
EXE,RUNTIME,VISIBLE = 'renderer-executable','renderer-runtime-observation','native-observer-capability'
ROOTS = {EXE:(RT.IB.EXE_KIND,'render'),RUNTIME:(RT.BQ.KIND,'render'),
         VISIBLE:(NRA.CAP,'visual-qc'),PA.CAP:(PA.CAP,'visual-qc')}
# The drawing observer is independent of the later renderer observers.
# It can only enter with the original story, never on a continuation.
CEL_OBSERVER = 'cel-observer-capability'
DESCRIPTORS = {**ROOTS,CEL_OBSERVER:(IO.CAP,'drawing')}
CHECKS = {PP.SCENE:('prop-scene','OPPS-01'),NF.MODE:('contact-force','NPCF-01','NPCF-02'),
          RT.KIND:('prop-backend','OPRT-01'),PP.CANDIDATE:('prop-candidate','OPRT-02'),
          PP.PROOF:('prop-independent-readback','OPPV-01'),PA.ALL:('prop-amodal','OPA-04','OPL-02')}
SOURCES = {RT.KIND:(EXE,RUNTIME),PP.PROOF:(VISIBLE,),PA.ALL:(PA.CAP,)}


def _refs(refs):
    need(type(refs) is dict and refs and refs.keys()<=DESCRIPTORS.keys(),
         'closed original renderer and observer descriptors required')
    seen = set()
    for role,ref in refs.items():
        need(type(ref) is dict and set(ref)=={'path','sha256'} and PC.hash_ok(ref['sha256'])
             and type(ref['path']) is str,'exact renderer/observer path and digest required')
        p = Path(ref['path'])
        need(p.is_absolute() and str(p)==ref['path'] and '..' not in p.parts and PC.ident(p.stem)
             and (role==EXE or p.suffix=='.json') and str(p).casefold() not in seen,
             'unsafe or aliased candidate input')
        seen.add(str(p).casefold())


def validate_spec(s):
    if FIELD in s:
        need(s.get('source',{}).get('format')=='typed-text' and s.get('typed_scene_pipeline') is True
             and s.get('typed_scene_source_authority') is True and 'department_profile' in s
             and 'typed_scene_design_profile' in s,'original typed scene department profile required')
        _refs(s[FIELD])


def verify_report(entry,spec):
    original = entry['factory']
    need((FIELD in original)==(FIELD in spec) and original.get(FIELD)==spec.get(FIELD),
         'changed original renderer or independent observation references')
    validate_spec(spec)


def attach(s,source_stage):
    validate_spec(s)
    for role,(kind,dept) in DESCRIPTORS.items():
        if role in s.get(FIELD,{}):
            source_stage('typed-candidate-'+role,s[FIELD][role],kind,given=True,department=dept)


def _roots(graph,scope):
    by,out = graph[:2]
    kinds = {k for k,d in DESCRIPTORS.values()}
    found,refs = {},{}
    for sid,st in by.items():
        if not (sid.startswith(PREFIX) or any(o['kind'] in kinds for o in out[sid])):
            continue
        role = sid[len(PREFIX):]
        need(sid.startswith(PREFIX) and role in DESCRIPTORS and role not in found
             and sid in scope['auxiliary'] and role not in scope['bindings'],
             'foreign renderer or observer source')
        kind,dept = DESCRIPTORS[role]
        o, = out[sid]
        path = o['path']
        need(o.get('source') and o['kind']==kind and o['id']==kind+':'+Path(path).stem
             and st==dict(id=sid,kind=kind,department=dept,files=[path],
                 assets={path:{'sha256':o['hash'],'is':'exact caller-pinned '+sid[4:]}}),
             'candidate roots must be original pinned inputs')
        found[role] = o['id']
        refs[role] = dict(path=path,sha256=o['hash'])
    if refs:
        _refs(refs)
    return found


def _orders(project,home,graph,scope,orders,roles,z,sid,specs):
    row, = scope[L.T.R.TP.FIELD]
    scene, = orders['scenes']
    profile = orders['profile']
    by,out = graph[:2]
    owners = {o['id']:s for s,items in out.items() for o in items}
    ledger = L.request(project,home,graph,row,scene,profile,roles,z,specs)
    need(ledger['id']==sid and sid in by and sid in scope['auxiliary'],'missing current typed ledger')
    L.TW._replay(project,home,graph,[ledger],[])
    supplied = {k:i for k,i in _roots(graph,scope).items() if k in ROOTS}
    rules = L.DS.contract(scene,profile)
    for role,(kind,dept) in ROOTS.items():
        need(rules[role].mode=='supplied' and rules[role].department==dept
             and dict(rules[role].kinds)=={kind:1},
             'wrong candidate supply role')
    values = {'render-request':z['render_request'],L.PR.KIND:z['prop_raster_requests'],
              L.LED.KIND:sid,'actor-tracks':z['actor_tracks'],NF.PPP.KIND:z['prop_proof'],
              **{k:z[k] for k in ('plan','stage','motion')},**supplied}
    proposals,missing = [],[]
    for mode in CHECKS:
        order, = [r for r in scene['orders'] if r['role']==mode]
        rule = rules[mode]
        need(order['applicable'] and L.DS._mode(order)==mode and rule.mode=='production'
             and not rule.many and not rule.guard_direct,'changed candidate order')
        missing = [k for k in SOURCES.get(mode,()) if k not in supplied]
        if missing:
            break
        # An empty scope cannot submit a fabricated per-use amodal proof.
        # Its separate six-parent source set is closed by the real worker.
        deps = rule.direct if mode!=PA.ALL else (PP.CANDIDATE,L.PR.KIND,NF.KIND,L.LED.KIND,PP.PROOF,PA.CAP)
        inputs = [values[k] for k in deps]
        if mode==PA.ALL:
            need(len(inputs)==6 and PA.complete_roles(Counter(deps)),'wrong empty completion roster')
        parents = [owners[i] for i in inputs]
        need(len(set(parents))==len(inputs) and all(len(out[s])==1 and not by[s].get('diagnostic')
             for s in parents if s in by),'foreign, aliased or diagnostic parent')
        params = L.DS._params(order,scene)
        i = params['output_id']
        need((i not in owners or owners[i]==i) and mode not in scope['bindings'],
             'aliased or globally bound local candidate role')
        owners[i] = values[mode] = i
        proposals.append(dict(id=i,mode=mode,inputs=inputs,needs=parents,params=params))
    existing = [r for r in proposals if r['id'] in by]
    workers = {PP.WORKER,RT.WORKER,NF.WORKER,PA.WORKER}
    kinds = set(CHECKS)|{PA.JOB,PA.ACQ,PA.PROOF}
    hits = [s for s,st in by.items() if workers.intersection(st.get('run',()))
            or any(o['kind'] in kinds for o in out[s])]
    need(hits==[r['id'] for r in existing] and set(hits)<=set(scope['auxiliary'])
         and existing==proposals[:len(existing)],'missing, reordered or unexpected candidate stage')
    if existing:
        L.TW._replay(project,home,graph,existing,[])
    return proposals,len(existing),missing,supplied


def _checked(m,i,gate,*rules):
    rows = C._witness(m,i,gate,rules[0])
    need(sorted(r['rule'] for r in rows)==sorted(rules) and all(
         r['evidence']['kind']=='measured' for r in rows),'missing independent '+gate+' evidence')


def after_ledger(m,project,home,base_sha,stages,graph,scope,orders,roles,z,sid,specs):
    phase = 'Signed current empty-prop ledger with all native clocks and measured OPL-01 required.'
    try:
        A.MA.active(A.MODE)
        home = Path(home).resolve()
        need(type(m) is A.D.Manifest and m.trust==A.MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha)
             and PC.digest(project)==scope['project_sha256']
             and graph==PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home),phase)
        qs,n,missing,roots = _orders(project,home,graph,scope,orders,roles,z,sid,specs)
        limit = min(len(qs),max(2,n+1))
        current = {r['mode']:r['id'] for r in qs[:n]}
        used = {k for r in qs[:limit] for k in SOURCES.get(r['mode'],())}
        ids = [sid,*current.values(),*[roots[k] for k in sorted(used)]]
        by = graph[0]
        phase = 'Current signed evidence for '+', '.join(
            [*current,*sorted(used)] or [L.LED.KIND])+' required.'
        pins = A._current(m,project,base_sha,stages,graph,ids)
        records = m.d['artifacts']
        rec = {i:(m.file(i),records[i]) for i in pins}
        def context(i):
            return A.Ctx(PC.ROOT,project,m.file(i),m=m,id=i)
        def metadata(i):
            producer = next(s for s,v in graph[1].items() if any(o['id']==i for o in v))
            mode = RUN.coordinator_mode(by[producer])
            a = C.RI.current(m,i,pins[i]['kind'])
            need(PA.PC.pin(a)==pins[i] and m.file(i).is_relative_to(Path(m.root).resolve())
                 and m.file(i).stat().st_nlink==1,'wrong candidate metadata')
            if mode in RUN.MEDIA_MODES:
                with A.MA.stage_scope(m,project,mode,by[producer]['makes']):
                    A.MA.active(mode)
                    return C.RI.metadata(m,a)
            return C.RI.metadata(m,a)
        _checked(m,sid,'prop-layer-ledger','OPL-01')
        qi,pi = z['render_request'],z['prop_raster_requests']
        ledger = metadata(sid)
        need(L.NLP.empty_parents(records,sid,qi,pi,ledger)=={z['prop_render_work'],z['prop_layer_scope']}
             and ledger['request']==pins[qi] and ledger['prop_requests']==pins[pi],phase)
        for mode,i in current.items():
            _checked(m,i,*CHECKS[mode])
        if EXE in used:
            phase = 'Independently enrolled renderer with exact executable and current runtime probes required.'
            exe,runtime = roots[EXE],roots[RUNTIME]
            _checked(m,exe,'source-record','BSE-01')
            _checked(m,runtime,'runtime-qualification','BRQ-01')
            observation,_ = RT.BQ.require_current(m,context(runtime),rec,runtime,pins[exe])
            need(RT.ENROLLED.get(observation['capability'])==dict(transport_sha256=RT.transport_hash(),
                 executable_sha256=pins[exe]['sha256'],host=RT.IB.host()),phase)
        if RT.KIND in current:
            phase = 'Current isolated backend, independent isolation review and owner render authorization required.'
            i = current[RT.KIND]
            with A.MA.stage_scope(m,project,RT.KIND,by[i]['makes']):
                RT.authorize(context(i))
        if VISIBLE in used:
            phase = 'Independent enrolled visible observer and exact capability review required.'
            i = roots[VISIBLE]
            _checked(m,i,'native-render-capability','NRA-01')
            cap = NRA.cap_scope(m,rec,i)
            need(PA.VIS.REQUIRED<=set(cap['capabilities']),phase)
        if PA.CAP in used:
            phase = 'Independent all-rate absence, native force and separate enrolled amodal evaluator required.'
            i = roots[PA.CAP]
            _checked(m,i,'prop-amodal','OPA-00')
            amodal,reviewer = PA.cap_current(m,rec,i)
            PA.SRI.apart(reviewer,m.d['source']['key_id'])
            vi,ci,fi = [current[k] for k in (PP.PROOF,PP.CANDIDATE,NF.MODE)]
            visible,receipt,force = [metadata(j) for j in (vi,ci,fi)]
            need(visible['capability']==pins[roots[VISIBLE]] and receipt['backend']==pins[current[RT.KIND]]
                 and receipt['scene']==pins[current[PP.SCENE]] and force['roles']['plan-2']==pins[z['plan']]
                 and force['roles'][NF.PPP.KIND]==pins[z['prop_proof']],phase)
            empty = dict(pins=dict(request=pins[qi],prop_requests=pins[pi],ledger=pins[sid],
                                   readback=pins[vi],capability=pins[i]),q=metadata(qi),ledger=ledger,
                         receipt=receipt,visible=visible,amodal=amodal)
            wanted = PA.completeness(metadata(pi),pins[ci],[],force,pins[fi],empty=empty)
            need(not wanted['holds'] and (PA.ALL not in current or
                 PA.same(metadata(current[PA.ALL]),wanted)),phase)
        doc,pending,_ = L.TW._replay(project,home,graph,qs[:limit],[])
        need(A._current(m,project,base_sha,stages,graph,ids)==pins,phase)
        A.MA.active(A.MODE)
        if pending:
            phase = 'Current independent evidence required for '+', '.join(r['mode'] for r in pending)+'.'
        elif missing:
            phase = 'Missing original '+FIELD+' references for '+', '.join(missing)+'.'
        else:
            from studio import typed_frame_requests as FR
            return FR.after_complete(m,project,home,base_sha,stages,graph,scope,orders,roles,z)
        return doc,pending,[dict(scope=z['scene'],reason=phase)]
    except (ValueError,TypeError,AttributeError,KeyError,IndexError,OSError,A.D.Blocked,
            RUN.Invalid,A.D.CEL.Hold,A.MA.Refused):
        return project,[],[dict(scope='typed-candidate',reason=phase)]
