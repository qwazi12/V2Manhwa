"""Read-only access to the existing Desk during an authenticated failed review.

The signed runner supplies the project, its output and the active stage.
Reconstruct private scope from the current signed project, never a caller's
role map. Opening the Desk also requires pinned files and a diagnosis request.
It never initializes a journal, signs evidence, grants a retry or runs a job.
"""
from pathlib import Path

from motion import worker as W
from studio import media_authority as MA, production_contract as PC
from studio import independent_reviewer as R, typed_review_retake as TR

need = PC.need


def _diagnosis(row,head):
    """Validate the private envelope only. RR rechecks the actual signature."""
    from studio import review_retake as RR
    R._exact(row,'category defect_sha256 diagnosis')
    category,key,d = row['category'],R._digest(row['defect_sha256']),row['diagnosis']
    need(type(category) is str and category in RR.CATS,'Unknown independent diagnosis category.')
    if d is None:
        return key  # Request the current signing challenge only.
    R._exact(d,'target reason signature')
    target,sig = d['target'],d['signature']
    R._exact(target,'target stage department draws shot native_frames fps held_source source_unit')
    pin = R._pin(target['target'])
    frames = target['native_frames']
    rate = target['fps']
    need(pin['kind'] in RR.CATS[category] and type(target['held_source']) is bool
         and all(type(target[k]) is str and target[k].strip() for k in ('stage','department','source_unit'))
         and (target['draws'] is None or type(target['draws']) is dict)
         and (target['shot'] is None or type(target['shot']) is str)
         and (rate is None or type(rate) is int and rate in PC.RATES)
         and (frames is None or type(frames) is list and len(frames)==2
              and all(type(x) is int for x in frames) and 0<=frames[0]<=frames[1])
         and type(d['reason']) is str and len(d['reason'].strip())>=20,
         'Expected an exact independently diagnosed producer and cause.')
    entity = TR.digest([TR.FORMAT,key,category,head])
    need(type(sig) is dict and set(sig)==set(R.SG.FORM)|{'sig'} and sig['ns']==R.SG.NS
         and sig['action']=='diagnose-current-reviewed-artifact-retake'
         and sig['rule_version']==RR.RULES and sig['gate']=='review-retake-diagnosis'
         and sig['rule']=='RETAKE-REVIEW-01' and sig['checker_version']==sig['finding']==''
         and all(type(sig[k]) is str and sig[k] for k in ('artifact','project'))
         and type(sig['shot']) is str and type(sig['version']) is int and sig['version']>0
         and PC.hash_ok(sig['fingerprint']) and PC.hash_ok(sig['sha256'])
         and sig['entity']==entity and sig['units']==[entity] and sig['unit']=='defect'
         and sig['decision']=='PASS' and PC.hash_ok(sig['evidence']),
         'Malformed diagnosis or different defect, category or Desk history.')
    R.signed(dict(by=sig['signer'],**{k:sig[k] for k in ('key_id','event','time','sig')}))
    return key


def validate(params):
    """No filesystem reads, prior reports, administrator flags or counters."""
    R._exact(params,'scope scope_sha256 config config_sha256 head diagnoses')
    for key in ('scope','config'):
        path = params[key]
        need(type(path) is str and path and not any(c in path for c in '\x00\r\n')
             and Path(path).is_absolute() and str(Path(path))==path
             and '..' not in Path(path).parts and Path(path).suffix=='.json'
             and PC.hash_ok(params[key+'_sha256']),'Exact local JSON path and independent pin required.')
    rows = params['diagnoses']
    need(params['scope']!=params['config'] and PC.hash_ok(params['head'])
         and type(rows) is list and rows,'Pinned Manager head and specific failed units required.')
    need(len({_diagnosis(row,params['head']) for row in rows})==len(rows),
         'Repeated failed unit.')
    return params


def _stamp(p,home):
    need(p.is_absolute() and p.is_relative_to(home) and p.suffix=='.json'
         and p.is_file() and p.resolve(strict=True)==p,'Missing, linked or outside project metadata.')
    st = p.stat()
    need(st.st_nlink==1 and not st.st_mode & 0o111 and 0<st.st_size<=W.MAX_JSON_BYTES,
         'Expected unique bounded non-executable metadata.')
    return st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns


def _inputs(path,target,params):
    home = path.parent
    need(target!=home and target.is_relative_to(home) and target.is_dir()
         and target.resolve(strict=True)==target,'Existing dedicated private output required.')
    files = (path,target/'manifest.json',target/'manager.json',Path(params['scope']),Path(params['config']))
    stamps = [_stamp(p,home) for p in files]
    need(len({s[:2] for s in stamps})==len(files),'Aliased Desk input.')
    return stamps


def _read(path,pin,label):
    actual,raw = W.regular(path,label,capture=True)
    need(actual==pin,'Changed pinned '+label+'.')
    return raw


def _declarations(project,raw,home,graph):
    """Static shape only. The signed review must still verify live evidence."""
    from studio import typed_actor_requests as TA, typed_plan_bindings as TP
    base = TA.runtime_scope(project,home)
    _,_,assembly = TP._original(project,home,graph,base)
    rows = TP._rows(graph,assembly,project)
    local = {sid for row in rows for sid in row['stages'].values()}
    need(local and local<=set(base['auxiliary']),'Missing or reassigned original local stage.')
    scope = dict(base,project_sha256=PC.sha(raw),local_plans=rows,
                 auxiliary=[sid for sid in base['auxiliary'] if sid not in local])
    need(scope['source_mode']=='typed-text' and scope.get('character_mode')=='native-generated'
         and scope['audio_mode']=='wordless' and scope.get('sound_mode')=='procedural'
         and scope['rates']==list(PC.RATES) and scope.get('render_mode')=='ordinary-prop'
         and len(scope.get(TP.FIELD,()))==1 and sorted(scope['cast'])==sorted(scope[TP.FIELD][0]['actors']),
         'Expected the single original wordless story at every native rate.')
    encoded = PC.canon(scope)
    return PC.scope_data(encoded,PC.sha(encoded),raw,project),local


def _active(path,target,expected,m):
    """Bind to the actual signed review before touching request-supplied files."""
    context,active = MA._CTX.get(),MA._ACTIVE.get()
    need(context and active,'Current signed private review required before Desk access.')
    from manifest import Manifest
    from studio import typed_review_handoff as H, typed_layout_discovery as D
    doc,raw,_,_,_,project_path = context
    mode,manifest,name,project,declared = active
    need(type(m) is Manifest and m.trust==MA.SG.PINNED.resolve()
         and m.project==name==project['name'] and project_path==path
         and m.path==manifest==target/'manifest.json' and PC.sha(raw)==expected
         and PC.strict(raw)==project and mode in (*H.MODES,D.SP.M.MODE)
         and m.d['source'].get('authorised') is True
         and project['source']['origin']==m.d['source']['origin']==H.TF.S.TP.SAS.OS.ORIGIN,
         'Foreign private review or unsigned original.')
    _stamp(path,path.parent)
    _stamp(manifest,path.parent)
    live = Manifest(manifest,project=name,trust=MA.SG.PINNED)
    events = live.d.get('events',{})
    # MA.require persists newly verified events. Only an already committed
    # grant and approved source may be replayed during this read-only step.
    need(live.d==m.d and events.get(doc['event'])==R.SG.digest(MA.facts(doc['payload'],doc))
         and live.source_ok() and live.ledger()==events,'Stale source, manifest or grant.')
    MA.active(mode)
    grant = MA.require(live,project,mode,declared)
    need(grant['project_sha256']==expected and MA.ordinary_scene_stages(project),
         'Different private project or missing ordinary scene.')
    if H.is_preview(project):
        H.preview_frontier(project)
        H.preview_grant(project,grant)
        need(mode==D.SP.M.MODE and declared==D._target(project)[1],
             'Foreign private preview stage.')
    else:
        output,q,_ = H._last(project,path.parent)
        need(declared==output and mode==q['mode'],'Foreign global review stage.')
    return project,raw


def private_scope(m,project,home,raw):
    """Return the current scope within a signed review. Never persist a plan."""
    context,active = MA._CTX.get(),MA._ACTIVE.get()
    need(context and active,'Current signed private review required before scope access.')
    path,manifest = context[-1],active[1]
    home = Path(home)
    need(isinstance(path,Path) and path.parent==home and type(raw) is bytes
         and raw==context[1] and isinstance(manifest,Path) and manifest!=path
         and manifest.parent!=home and manifest.is_relative_to(home),
         'Foreign private review project or output.')
    target,pin = manifest.parent,PC.sha(raw)
    signed,saved = _active(path,target,pin,m)
    from studio import production_desk as PD, typed_story_advance as T, typed_plan_bindings as TP
    need(saved==raw==T.APP.FACTORY.canon(project)==T.APP.FACTORY.canon(signed),
         'Changed private project.')
    stamps = [_stamp(p,home) for p in (path,manifest)]
    live = T._data_manifest(signed,home,target)
    need(live.d==m.d and live.trust==m.trust and m.ledger()==live.d['events'],
         'Stale registered source inventory or uncommitted event.')
    graph = PC.project_structure(signed,PD.PL.POLICY,PC.ROOT,home)
    scope,local = _declarations(signed,raw,home,graph)
    need(local==TP.verify_scope(signed,scope,home,graph,manifest=m),
         'Role map differs from the current original and local plan replay.')
    need(_active(path,target,pin,m)==(signed,raw) and live.d==m.d
         and stamps==[_stamp(p,home) for p in (path,manifest)],
         'Private project, source or grant changed during scope reconstruction.')
    return scope


def with_scope(m,project,home,raw,handoff):
    """Owner-side continuation only, never part of the blind reviewer packet."""
    review = handoff['review']
    need(handoff.get('status')=='HELD' and handoff.get('next_project') is None
         and handoff['production_ready'] is handoff['provider_authorized']
         is handoff['execution_authorized'] is handoff['release_authorized'] is False
         and review.get('status')=='RETAKE_REQUIRED' and review.get('approved') is False
         and review.get('release') is False and review.get('provider_authorized') is False
         and review.get('retake',{}).get('actionable') is False
         and PC.hash_ok(review.get('reply_sha256')) and review['retake']['defects'],
         'Only a held, signed negative response can carry a retake scope.')
    from studio import typed_review_handoff as H, typed_layout_discovery as D
    if H.is_preview(project):
        mode,declared = D.SP.M.MODE,D._target(project)[1]
    else:
        declared,q,_ = H._last(project,home)
        mode = q['mode']
    with MA.stage_scope(m,project,mode,declared):
        scope = private_scope(m,project,home,raw)
    return dict(handoff,retake_scope=scope,retake_scope_sha256=PC.digest(scope))


def open_current(project_path,target,expected_project_sha,m,params):
    """Call only after check_answer reports a signed failure, still in stage_scope."""
    validate(params)
    need(PC.hash_ok(expected_project_sha),'Exact original project digest required.')
    path,target = Path(project_path).absolute(),Path(target).absolute()
    project,raw = _active(path,target,expected_project_sha,m)
    from studio import production_desk as PD, typed_story_advance as T
    pinned = PC.digest(params)
    home,head = path.parent,params['head']
    before = _inputs(path,target,params)
    need(raw==_read(path,expected_project_sha,'current project')
         and raw==T.APP.FACTORY.canon(project),'Changed private project.')
    scope,config = Path(params['scope']),Path(params['config'])
    sr = _read(scope,params['scope_sha256'],'production scope')
    cr = _read(config,params['config_sha256'],'Desk configuration')
    PD.configuration(project,params['scope_sha256'],raw,PC.strict(cr))
    supplied = PC.scope_data(sr,params['scope_sha256'],raw,project)
    need(PC.canon(supplied)==PC.canon(private_scope(m,project,home,raw)),
         'Role map differs from the current original and local plan replay.')
    desk = PD.Desk(path,target,scope,params['scope_sha256'],config,params['config_sha256'],head=head)
    need(desk.project_raw==raw and desk.P==project and desk.home==home and desk.out==target
         and desk.manifest_path==m.path and desk.journal==target/'manager.json'
         and desk.scope_raw==sr and desk.config_raw==cr and desk.manager.trusted_head==head,
         'Different project, Manager or production scope.')
    q,current = desk._record()
    need(q['head']==head and current.d==m.d and current.trust==m.trust and current.source_ok()
         and _active(path,target,expected_project_sha,m)==(project,raw)
         and PC.digest(params)==pinned and _inputs(path,target,params)==before,
         'Private project, review inputs or history changed while opening the Desk.')
    return desk
