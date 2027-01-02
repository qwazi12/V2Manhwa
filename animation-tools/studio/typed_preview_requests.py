"""Original typed preview sources and append-only continuation after numerical guides.

The factory reads only descriptor metadata. A current signed run must independently
verify every descriptor, scope, input and guard before preview proposals. This
module never runs preview workers, grants access or enrolls an observer.
"""
from pathlib import Path
import re

from motion import worker as W
from series.original_source_record import ORIGIN
from studio import production_contract as PC, department_stage_bindings as DB

FIELD = 'typed_preview_inputs'
BACKEND = 'preview-backend'
CAPABILITY = 'preview-observer-capability'
ROLES = {BACKEND:('layout',DB.T.BACKEND,DB.T.BACKEND_RULE),
         CAPABILITY:('visual-qc',DB.PV.CAP,DB.PV.CAP_RULE)}
ROOTS = {k:'src-'+k for k in ROLES}
KINDS = {kind for _,kind,_ in ROLES.values()}
need = PC.need


def validate_spec(s):
    if FIELD not in s:
        return
    refs = s[FIELD]
    need(s.get('typed_scene_source_authority') is True and s.get('typed_scene_pipeline') is True
         and type(s.get('source')) is dict and s['source'].get('format')=='typed-text'
         and 'typed_scene_design_profile' in s
         and 'department_profile' in s and s.get('preview_requests')
         and 'chapter_design_tools' not in s,'original typed native preview setup required')
    need(type(refs) is dict and refs and refs.keys()<=ROLES.keys(),'unknown or empty preview inputs')
    for k,r in refs.items():
        need(type(r) is dict and set(r)=={'path','sha256'} and type(r['path']) is str
             and PC.hash_ok(r['sha256']),'exact descriptor pin required for '+k)
    need(len({r['path'].casefold() for r in refs.values()})==len(refs),
         'duplicate original preview descriptor')


def verify_report(entry,spec):
    original = entry['factory']
    need((FIELD in original)==(FIELD in spec) and original.get(FIELD)==spec.get(FIELD),
         'preview inputs differ from original entry')
    if FIELD in spec:
        need(entry['mode']=='typed-text' and original.get('typed_scene_source_authority') is True,
             'preview inputs outside original typed source')
        validate_spec(spec)


def _descriptor(k,path,digest,home):
    p = Path(path)
    need(p.is_absolute() and str(p)==path and p.is_relative_to(Path(home).resolve())
         and p.resolve()==p and p.suffix=='.json' and p.is_file()
         and p.stat().st_nlink==1 and not p.stat().st_mode & 0o111
         and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._ -]{0,63}',p.stem),
         'unique local non-executable JSON descriptor required for '+k)
    actual,raw = W.regular(path,k,capture=True)
    doc = W.exact_json(raw,k)
    # Only identify the role. Executable and observer checks belong to
    # their existing independent runtime gates, never to static preparation.
    need(actual==digest and type(doc) is dict and doc.get('format')==ROLES[k][2],
         'changed or wrong preview descriptor for '+k)
    return p


def _role(k,roles):
    dept,kind,_ = ROLES[k]
    r = roles.get(k)
    need(r and r.mode=='source' and not r.many and r.department==dept
         and r.kinds==((kind,1),),'missing native preview contract for '+k)


def attach(spec,project,setup,home,source_stage):
    if FIELD not in spec:
        return
    validate_spec(spec)
    work = (setup or {}).get('character_work',{})
    need(work.get('status')=='WORK_ORDERS_ONLY' and work['source_mode']=='typed-text'
         and project['source']['origin']==ORIGIN and 'character_order_scope' in project,
         'current typed original character roster required for previews')
    roles = PC.requirements('typed-text',cast=sorted(work['actors']),rates=work['rates'],**work['profile'])
    for k,ref in sorted(spec[FIELD].items()):
        _role(k,roles)
        dept,kind,_ = ROLES[k]
        p = _descriptor(k,ref['path'],ref['sha256'],home)
        need(all(st['id']!=ROOTS[k] and st.get('kind')!=kind and
                 all(str((PC.ROOT/f).resolve()).casefold()!=str(p).casefold() for f in st.get('files',()))
                 for st in project['stages']),'aliased preview input or repeated source role')
        source_stage(k,ref,kind,given=True,department=dept)


def bindings(project,by,out,home,roles=None):
    """Keep original pins in the graph. Never resolve a tool named by the file."""
    declared = {sid for sid,st in by.items() if sid in ROOTS.values() or st.get('kind') in KINDS}
    if not declared:
        return {}
    need(project.get('source',{}).get('origin')==ORIGIN and 'character_order_scope' in project
         and declared<=set(ROOTS.values()) and DB.prepared_bindings(by,out,PC.rates_of(project),home),
         'original typed preview requests and exact sources required')
    result = {}
    for k,sid in ROOTS.items():
        if sid not in declared:
            continue
        if roles is not None:
            _role(k,roles)
        dept,kind,_ = ROLES[k]
        o, = out[sid]
        need(o.get('source') and o['kind']==kind and PC.hash_ok(o['hash']),
             'wrong preview source kind or pin')
        path = o['path']
        p = _descriptor(k,path,o['hash'],home)
        need(o['id']==kind+':'+p.stem and by[sid]==dict(id=sid,department=dept,kind=kind,
             files=[path],assets={path:{'sha256':o['hash'],'is':'exact caller-pinned '+k}})
             and sum(x['path'].casefold()==path.casefold() for items in out.values() for x in items)==1,
             'untrusted, aliased or draft preview root')
        result[k] = [sid]
    return result


def verify(project,scope,by,out,home,req):
    if scope['source_mode']!='typed-text' or (set(ROOTS.values()).isdisjoint(by)
                                             and 'character_order_scope' not in project):
        return
    expected = bindings(project,by,out,home,req)
    need({k:v for k,v in scope['bindings'].items() if k in ROLES}==expected,
         'missing, hidden or exchanged typed preview role')


def guide_ids(graph,rows):
    """Resolve the already proposed local guides by selected geometry, never by name."""
    by,out,_,anc,selected,guards = graph
    candidates = {s for s,items in out.items() if any(
        o['kind'] in (DB.GW.NUMERICAL_KIND,DB.GW.KIND) for o in items)}
    need(len(candidates)==len(rows)>0,'one numerical guide per original typed scene required')
    if len(rows)==1:
        from studio import typed_single_design as SD
        need(SD._stages(by)['plan']!=rows[0]['stages']['plan'],
             'design plan cannot substitute for an ordinary guide')
    result = []
    for row in rows:
        camera = row['stages']['camera']
        s, = [sid for sid in candidates if list(selected[sid])[:3]==
              [row['stage'],row['motion'],row['camera']]]
        o, = out[s]
        rigs = [i for i,(_,item) in selected[camera].items() if item['kind']=='skeleton']
        need(DB.RUN.coordinator_mode(by[s])==DB.GW.NUMERICAL_MODE and not by[s].get('diagnostic')
             and o['kind']==DB.GW.NUMERICAL_KIND and row['stages']['plan'] in anc[s]
             and list(selected[s])[5:]==rigs and len(rigs)==len(row['actors'])
             and set(guards[s])==set(guards[camera]) and len(guards[s])==len(rigs),
             'wrong ordinary guide, actor pin or articulation guard')
        candidates.remove(s)
        result.append(o['id'])
    return result


def sources(project,home,graph,scope):
    by,out = graph[:2]
    request = DB.prepared_bindings(by,out,scope['rates'],home)
    roots = bindings(project,by,out,home)
    missing = (ROLES.keys() | DB.preview_documents(scope['rates']).keys()) - (roots.keys() | request.keys())
    if missing:
        raise DB.SP.Missing('Missing original preview inputs for '+', '.join(sorted(missing)))
    all_roots = {**roots,**request}
    need(scope['source_mode']=='typed-text' and PC.rates_of(project)==scope['rates']
         and {k:v for k,v in scope['bindings'].items()
              if k in ROLES or k.startswith('preview-request@')}==all_roots,
         'foreign, changed or hidden original preview roots')
    return {k:out[sid][0]['id'] for k,(sid,) in all_roots.items()}


def _source_roster(graph,target,stages,grant):
    """Bind both descriptor registrations to the private metric work for this run."""
    from studio import typed_layout_discovery as D
    sources = set(ROOTS.values())
    need(target not in sources and D.RUN.coordinator_mode(graph[0][target])==D.SP.M.MODE,
         'current typed metric work required for preview sources')
    D._roster(graph,sources | {target},stages,grant)
    return sources


def _approved(m,project,base_sha,stages,graph,rows,roots,guides):
    from studio import typed_scene_successor as TS
    D = TS.D
    TS.MA.active(TS.SP.M.MODE)
    sid,target = D._target(project)
    grant = TS.MA.require(m,project,TS.SP.M.MODE,target)
    fields,_ = D.selection(graph,sid)
    checked = TS._proof(m,project,base_sha,stages,graph,fields,rows)
    need(set(guides)<=checked.keys(),'numerical guides outside current scene proof')
    ids = [roots[k] for k in ROLES]
    sids = _source_roster(graph,sid,stages,grant)
    checked_roots,products,_ = D._records_for(graph,sids,ids,m.d['artifacts'],m.d['source'])
    need(not products and set(checked_roots)==set(ids)
         and set(roots.values())<=checked.keys() | checked_roots.keys(),
         'ungranted preview source, guide or request')
    TS.CEL.approved(None,m,ids)
    return {i:TS.CEL.pin(a) for i,a in m.d['artifacts'].items()}


def after_guides(m,project,home,project_path,base_sha,stages,graph,scope,orders,*,review=None):
    """Only after TSS has consumed every local shot, picture and guide declaration."""
    from studio import typed_scene_discovery as D, typed_plan_bindings as TP, scene_ordinary_plan as OP
    CA,MA,SP = D.CA,D.MA,D.SP
    phase = 'Current signed typed preview scope required.'
    try:
        MA.active(SP.M.MODE)
        need(type(m) is D.Manifest and m.trust==MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha),phase)
        home = Path(home).resolve()
        need(graph==PC.project_structure(project,DB.PL.POLICY,PC.ROOT,home),phase)
        phase = 'Exact original preview descriptors and rate and pose requests required.'
        try:
            roots = sources(project,home,graph,scope)
        except SP.Missing as error:
            return CA.held(str(error))
        phase = 'Current approved local plans, guide geometry and independent preview reviews required.'
        rows = scope[TP.FIELD]
        scenes = orders['scenes']
        need([r['scene'] for r in rows]==[s['scene'] for s in scenes],phase)
        guides = guide_ids(graph,rows)
        pins = _approved(m,project,base_sha,stages,graph,rows,roots,guides)
        TP.verify_scope(project,scope,home,graph,manifest=m)
        phase = 'Local preview plan, guide or current frame roster differs.'
        requests = [D._read(m,i,pins[i],SP.M.MODE) for k,i in roots.items() if k not in ROLES]
        pending,planned,batches = [],set(),[]
        current_scope = (PC.canon(scope),PC.digest(scope))
        # Each proposal uses the identical current project. Never bind the
        # next scene against a graph or approval invented by an earlier one.
        for scene,row,g in zip(scenes,rows,guides):
            i = row['plan']
            with MA.stage_scope(m,project,OP.MODE,OP.declaration(i)):
                plan = D._read(m,i,pins[i],OP.MODE)
            batch = DB.preview(project,home,orders['profile'],scene,pins,
                plan=plan,guide=D._read(m,g,pins[g],SP.M.MODE),request_roots=requests,
                backend=pins[roots[BACKEND]],capability=pins[roots[CAPABILITY]],scope=current_scope)
            local = [sid for ids in batch['bindings'].values() for sid in ids]
            need(batch['base_project_sha256']==PC.digest(project) and batch['scene']==row['scene']
                 and len(local)==len(set(local))==batch['declaration_count'] and planned.isdisjoint(local)
                 and all(batch[k] is False for k in ('can_execute','media_authorized','provider_authorized',
                         'production_ready','production_release')),phase)
            batches.append(batch)
            planned.update(local)
            pending.extend(batch['requests'])
        existing = {s for s,items in graph[1].items() if any(o['kind'] in DB.MODES for o in items)}
        need(existing<=planned and planned-existing=={q['id'] for q in pending}
             and len(planned)==len(existing)+len(pending),'unmatched preview stage')
        if not pending:
            from studio import typed_preview_acceptance as A
            return A.after_previews(m,project,home,base_sha,stages,graph,scope,orders,batches,project_path=project_path,review=review)
        phase = 'Conflicting, repeated or unscoped local preview declarations.'
        doc = DB.DG.extend(project,pending,home,render_mode=orders['profile']['render_mode'])['project']
        new = doc['stages'][len(project['stages']):]
        need([st['id'] for st in new]==[q['id'] for q in pending]
             and all(not st.get('diagnostic') and DB.RUN.coordinator_mode(st)==q['mode']
                     and q['mode'] in DB.MODES for st,q in zip(new,pending)),phase)
        phase = 'Original graph, witness or signed preview scope changed before storage.'
        need(_approved(m,project,base_sha,stages,graph,rows,roots,guides)==pins,phase)
        MA.active(SP.M.MODE)
        need(review is None,'review cannot write any successor')
        path = CA.store_next(project_path,dict(project,stages=doc['stages']),base_sha)
        return dict(format=CA.FORMAT,status='NEXT_EXACT_GRAPH_PREPARED_NOT_EXECUTED',
                    holds=[dict(scope='typed-previews',reason='Fresh exact authorization and independent checks required.')],
                    request_count=len(pending),next_project=path,local_plans=rows,
                    execution_authorized=False,media_authorized=False,provider_authorized=False,
                    production_ready=False,release_authorized=False,executed_next_graph=False)
    except (ValueError,KeyError,TypeError,AttributeError,IndexError,OSError,D.Blocked,D.RUN.Invalid,D.CEL.Hold):
        return CA.held(phase)
