"""Unsigned, local intake only. Never run a stage or sign source rights."""
import json
import os
from pathlib import Path
import tempfile

from studio import production_desk as PD, signer as SG
from manifest import Manifest, _stable_source_sha

PC,RUN,need = PD.PC,PD.RUN,PD.need
FORMAT = 'typed-story-source-inventory-1'
NAME = 'manifest.json'


def collect(project,home,*,current=None,typed=False):
    """Resolve exact runner inputs once for typed intake or media preflight.

    No writes, runner execution, registration, signing or media decoding.
    The caller decides whether this is a fresh or an existing inventory.
    """
    src,_,paths,issues = PD.actual_paths(project,home)
    need(not issues,'Unresolved executable code in source inventory.')
    meta,hashes,physical = {},{},{}
    for st in project['stages']:
        for f in st.get('files',()):
            q = (RUN.R/f).resolve(strict=True)
            ids = [i for i in src[st['id']] if paths[i][0]==q]
            need(len(ids)==1,'Ambiguous local source registration.')
            i, = ids
            if typed:
                need(q==RUN.R/f and q.stat().st_nlink==1 and i not in meta
                     and paths[i][2]==st['assets'][f]['sha256'],
                     'Aliased, repeated or unpinned story source.')
            kind = paths[i][1]
            draft,draws = False,None
            if kind in RUN.PL.POLICY.get('given',()):
                # Match run.given's draft marker and drawing scope.
                if kind!=RUN.SUPPLIED_BACKGROUND_SOURCE:
                    try:draft = json.loads(q.read_text()).get('fixture') is True
                    except (ValueError,AttributeError,OSError,UnicodeError):draft = False
                draws = (st.get('assets',{}).get(f) or {}).get('draws')
            meta[i] = (draft,draws)
    for i,(q,kind,pin) in paths.items():
        _,hashes[i],physical[i] = _stable_source_sha(q)
        need(pin is None or hashes[i]==pin,'Declared source bytes differ.')
        if typed and i not in meta:
            need(kind=='code' and q.suffix=='.py' and q.is_relative_to(RUN.R)
                 and q.stat().st_nlink==1,'Unexpected executable closure input.')
        if current is not None and i in current.d['artifacts']:
            a = current.d['artifacts'][i]
            need(a['kind']==kind and current.file(i).resolve()==q,
                 'Existing registered input identity differs.')
    return paths,meta,hashes,physical


def _local(ref,home,suffixes=('.json',)):
    from studio import studio_app as APP
    need(type(ref) is dict and set(ref)=={'path','sha256'},'Exact reader input pin required.')
    p = Path(ref['path'])
    need(p.is_absolute() and p.is_relative_to(home) and p.suffix.lower() in suffixes
         and p.resolve(strict=True)==p and p.is_file() and p.stat().st_nlink==1
         and not p.stat().st_mode & 0o111,'Unique local reader metadata required.')
    return APP.ref(ref,home)


def _reader_graph(name,story,roster,home):
    """Same native prefix as a completed original entry, without any answers."""
    from series import original_source_record as OS
    from studio import studio_app as APP, reader_stage_requests as RS
    from studio import source_normalization as SN
    PF = APP.FACTORY
    text = _local(story,home,('.txt','.md','.json'))
    need(SN.source_mode(text)=='typed-text','Reader bootstrap requires original typed text.')
    _local(roster,home)
    raw = PF.canon(dict(format=PF.FORMAT,name=name,fps=[24,48,60],
                        source=dict(format='typed-text',ref=story),reader_roster=roster))
    report = PF.create(raw,PC.sha(raw),home)
    stages = report['project']['stages'][:4]
    need([s['id'] for s in stages]==['src-story','source-normalization','src-reader-roster',RS.RO.KIND]
         and report['production_blocking'] is True,'Unexpected factory reader prefix.')
    # Match reader_stage_requests._derive's exact factory declarations.
    # The live workers require signed permission and current approved inputs.
    for stage,mode,output in ((stages[1],'normalize-source','story-source'),
                              (stages[3],RS.RO.KIND,RS.RO.KIND)):
        worker,dept,makes = RS.DG.declaration(mode,stage['id'],dict(output_id=output))
        need(stage['run']==['{py}',worker,mode] and stage['department']==dept
             and stage['makes']==makes and RUN.coordinator_mode(stage)==mode,
             'Unexpected reader coordinator or output.')
        stage['diagnostic'] = False
    project = dict(name=name,fps=[24,48,60],render_mode='ordinary-prop',stages=stages,
                   source=dict(origin=OS.ORIGIN,note='Original reader preparation only. No rights granted.'))
    RS._structure(project,home)
    APP.verify_data_graph(project)
    return project


def reader_prefix(project,home):
    """Replay only the two source pins. Never use a submitted command."""
    stages = project['stages']
    need(len(stages)==4,'Expected the exact pre-response reader prefix.')
    def root(st):
        need(st.get('kind')=='data' and len(st.get('files',()))==1,'Expected one reader root.')
        path, = st['files']
        return dict(path=path,sha256=st['assets'][path]['sha256'])
    expected = _reader_graph(project['name'],root(stages[0]),root(stages[2]),home)
    need(PC.canon(project)==PC.canon(expected),'Foreign or changed reader project.')
    return True


def reader_project(entry_spec,entry_sha256,report,home,*,resume=False):
    """Pin a source-only project before any independent return is supplied."""
    from studio import typed_story_advance as T
    E,PF = T.APP.ENTRY,T.APP.FACTORY
    need(home.resolve(strict=True)==home and Path(entry_spec).absolute().parent==home,
         'Reader setup must stay inside the original entry directory.')
    raw = _local(dict(path=str(Path(entry_spec).absolute()),sha256=entry_sha256),home)
    spec = E.parse(raw,'reader entry')
    E.exact(spec,'format name mode source reader_roster seconds factory','pre-response entry')
    E.exact(spec['source'],'ref','reader source')
    f,name,story = spec['factory'],spec['name'],spec['source']['ref']
    need(spec['format']==E.FORMAT and E.ID.fullmatch(name) and spec['mode']=='typed-text'
         and spec['seconds']=='natural' and f.get('typed_scene_source_authority') is True
         and f.get('typed_scene_pipeline',True) is True and PC.canon(f['fps'])==PC.canon([24,48,60]),
         'Natural original story at all three rates required.')
    row = E.parse(_local(report,home),'reader entry report')
    need(report['path']==str(home/(name+'-entry-report.json')) and row['name']==name
         and row['format']=='chapter-project-entry-report-1' and row['status']=='BLOCKED'
         and row['entry_spec_sha256']==entry_sha256 and row['project'] is None
         and row['production_blocking'] is True and set(row['outputs'])=={'reader-request.json'}
         and row['source']==dict(status='LOCAL_TYPED_DRAFT',sha256=story['sha256']),
         'Current pre-response entry report required.')
    q = row['outputs']['reader-request.json']
    text = _local(story,home,('.txt','.md','.json')).decode('utf8')
    need(q['path']==str(home/(name+'-reader-request.json')) and
         _local(q,home)==PF.canon(E.RD.request(text)),'Changed original reader request.')
    project = _reader_graph(name,story,spec['reader_roster'],home)
    body = PF.canon(project)
    pin = PC.sha(body)
    path = home/('reader-project-'+pin+'.json')
    if not resume and not path.exists():
        with tempfile.TemporaryDirectory(dir=home,prefix='.reader-prefix-') as tmp:
            p = Path(tmp)/'project.json'
            p.write_bytes(body)
            try:os.link(p,path,follow_symlinks=False)
            except FileExistsError:pass
    ref = E.stable_ref(path,body)
    need(_local(ref,home)==body,'Only the exact saved reader prefix can resume.')
    return project,dict(ref,requires_fresh_exact_scope=True)


def prepare_readers(entry_spec,entry_sha256,report,home,ref,target):
    """Assign the actual manifest identity before reader commitments exist."""
    args = (entry_spec,entry_sha256,report,home)
    initial,pin = reader_project(*args,resume=True)
    need(ref==pin,'Select the current saved reader project.')
    return _prepare(initial,home,ref,target,reader_args=args)


def _reader_hold(m,project,home):
    from studio import reader_attestation as RA, reader_stage_requests as RS
    identity = RA.scope(m)
    code = 'READER_WORK_ORDERS_REQUIRED'
    for stage in project['stages']:
        if stage['id']!='src-'+RS.GROUPS['commitments']:continue
        ids = RUN.stage_artifact_ids(stage,home)
        need(len(ids)==2 and len(set(ids))==2,'Exact reader commitment pair required.')
        code = 'CURRENT_READER_PROTOCOL_REQUIRED'
        for i in ids:
            pin = RA.pin(m,i)
            raw = m.file(i).read_bytes()
            need(PC.sha(raw)==pin['sha256'],'Changed reader commitment.')
            if PC.canon(PC.strict(raw).get('scope'))!=PC.canon(identity):
                code = 'READER_SCOPE_MISMATCH'
    return dict(scope_sha256=SG.digest(identity),code=code,protocol_verified=False,
                reader_dispatch_authorized=False)


def _check_graph(project,home,ref,target,*,readers=False):
    from studio import typed_story_advance as T, provider_tool_inputs as PTI
    from studio import typed_preview_requests as PV, typed_auxiliary_requests as AX
    from studio import typed_candidate_requests as CA
    path,raw = T.L.pinned(ref['path'],ref['sha256'],home)
    need(path.parent==home and path.stat().st_nlink==1 and raw==T.APP.FACTORY.canon(project)
         and (reader_prefix(project,home) if readers else T.TR.applies(project))
         and project['render_mode']=='ordinary-prop'
         and not any(RUN.media_stage(s) for s in project['stages'] if 'run' in s),
         'Only the exact initial metadata project can prepare source rights.')
    T.APP.verify_data_graph(project)
    from studio import typed_source_continuity as C
    tool_ids,holds = (set(),[]) if readers else C.inspect(project,home,target)
    kinds = {'data','audio-intent',*PTI.KINDS,*PV.KINDS,AX.OA.DESIGN,
             *(kind for role,(kind,_) in CA.DESCRIPTORS.items() if role!=CA.EXE)}
    for s in project['stages']:
        if 'files' not in s or s['id'] in tool_ids:continue
        need(s['kind'] in kinds and set(s['files'])==set(s['assets']),
             'Only explicitly pinned story metadata sources are supported.')
        for f in s['files']:
            p = Path(f)
            need(p.is_absolute() and (p.is_relative_to(home) or p.is_relative_to(RUN.R))
                 and not p.is_relative_to(target) and p.suffix.lower() in ('.txt','.md','.json','.csv')
                 and p.resolve(strict=True)==p and p.is_file() and p.stat().st_nlink==1
                 and not p.stat().st_mode & 0o111,'Expected a unique local metadata file.')
    loaded,base,out = RUN.load(path,target,expected_project_sha=ref['sha256'])
    need(base==home and out==target and loaded==project,'Changed story project or output.')
    return path,_stable_source_sha(path),holds


def _note(project,ref,scope,target):
    st = target.stat()
    # The staging transaction uses a private sibling. The owner will review
    # the final manifest's actual physical identity and complete current scope.
    identity = dict(format=FORMAT,project_sha256=ref['sha256'],project=project['name'],
                    target=str(target),device=st.st_dev,inode=st.st_ino,
                    scope_id=scope['identity']['scope_id'],inputs=scope['inputs'])
    return FORMAT+' unsigned '+SG.digest(identity)


def _inspect(m,project,ref,target,inventory):
    paths,meta,hashes,physical = inventory
    d = m.d
    need(set(d)=={'schema','rev','project','scope_id','source','artifacts','verdicts','resolutions','releases'}
         and d['project']==project['name'] and type(d['rev']) is int and d['rev']==1
         and d['verdicts']==d['resolutions']==d['releases']==[]
         and d['source'].get('authorised') is False and d['source'].get('by')==''
         and d['source']['origin']==project['source']['origin']
         and set(d['source'])=={'origin','authorised','date','note','by'}
         and set(d['artifacts'])==set(paths),'Refusing to replace an existing or signed inventory.')
    for i,(q,kind,_) in paths.items():
        a = d['artifacts'][i]
        draft,draws = meta.get(i,(False,None))
        need(a['kind']==kind and a['path']==os.path.relpath(q,target)
             and a['version']==1 and a['sha256']==hashes[i] and a['draft'] is draft
             and a.get('draws')==draws and not a['parents'] and not a.get('guard_parents'),
             'Changed root or source identity. Existing inventory left untouched.')
    actual = m.source_scope()
    need(all(r['filesystem']==physical[r['id']] for r in actual['inputs'])
         and d['source']['note']==_note(project,ref,actual,target),
         'Source files, project or output changed since intake.')
    return actual


def _stage(folder,project,ref,target,inventory):
    paths,meta,_,_ = inventory
    m = Manifest(folder/NAME,project=project['name'],trust=SG.PINNED)
    with m._tx():
        batch = []
        for i,(p,kind,_) in sorted(paths.items()):
            relative = os.path.relpath(p,target)
            need(relative==os.path.relpath(p,folder),'Source overlaps inventory output.')
            if i.startswith('src:'):
                batch.append((i,kind,relative))
            else:
                draft,draws = meta[i]
                m.register(i,kind,relative,draft=draft,draws=draws)
        m.register_source_batch(batch)
        m.source(project['source']['origin'],False,note=_note(project,ref,m.source_scope(),target))
    _inspect(m,project,ref,target,inventory)
    return m


def prepare(initial,home,ref,target):
    """Called only after advance-story rebuilt setup from the pinned entry.

    Publish one complete inventory by exclusive link. Re-checking the same
    unsigned inventory makes no changes. Never repair or extend a user tree.
    """
    return _prepare(initial,home,ref,target)


def _prepare(initial,home,ref,target,*,reader_args=None):
    need(home.resolve(strict=True)==home and target.resolve(strict=True)==target
         and target.is_relative_to(home) and home!=target and target.is_dir(),
         'Dedicated local story output required.')
    fd = os.open(target,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        def check(names):
            need(target.resolve(strict=True)==target and os.path.samestat(os.fstat(fd),target.stat())
                 and sorted(os.listdir(fd))==names,'Changed or occupied inventory destination.')
        names = sorted(os.listdir(fd))
        need(names in ([],[NAME]),'Expected a dedicated empty source inventory directory.')
        check(names)
        p = target/NAME
        prior = None
        if names:
            need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_nlink==1,
                 'Unsafe existing inventory.')
            prior = _stable_source_sha(p)
            saved = PC.strict(p.read_bytes())
            need(saved.get('source',{}).get('authorised') is False and
                 saved['source']['note'].startswith(FORMAT+' unsigned '),
                 'Refusing to replace an existing or signed inventory.')
        from studio import typed_source_continuity as C
        path,stamp,holds = _check_graph(initial,home,ref,target,readers=reader_args is not None)
        def unchanged():
            if reader_args is not None:
                return reader_project(*reader_args,resume=True)==(initial,ref)
            return C.inspect(initial,home,target)[1]==holds
        inventory = collect(initial,home,typed=True)
        need(stamp[1]==ref['sha256'],'Changed story project bytes.')
        def stable():
            need(unchanged() and collect(initial,home,typed=True)==inventory and _stable_source_sha(path)==stamp,
                 'Changed source, code or project during intake.')
            check(names)
        if not names:
            with tempfile.TemporaryDirectory(dir=target.parent,prefix='.story-intake-') as tmp:
                staged = _stage(Path(tmp),initial,ref,target,inventory)
                stable()
                need(staged.path.resolve(strict=True)==staged.path and staged.path.stat().st_nlink==1
                     and PC.strict(staged.path.read_bytes())==staged.d,'Staged inventory changed.')
                # Atomic, same filesystem and no replace, including racing links.
                os.link(staged.path,NAME,dst_dir_fd=fd,follow_symlinks=False)
        else:
            stable()
        check([NAME])
        need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_nlink==1,
             'Unsafe inventory file.')
        before = _stable_source_sha(p)
        need(prior is None or prior==before,'Existing source inventory changed during recheck.')
        live = Manifest(p,project=initial['name'],trust=SG.PINNED)
        need(PC.strict(p.read_bytes())==live.d,'Changed inventory bytes.')
        scope = _inspect(live,initial,ref,target,inventory)
        reader = _reader_hold(live,initial,home)
        need(unchanged() and _stable_source_sha(p)==before
             and _stable_source_sha(path)==stamp,'Inventory changed.')
        check([NAME])
        return dict(format=FORMAT,project=initial['name'],project_sha256=ref['sha256'],
                    manifest_sha256=before[1],scope_sha256=SG.digest(scope),
                    reader_hold=reader,tool_holds=holds,registered_roots=len(scope['inputs']),origin=initial['source']['origin'],
                    source_authorization_required=True,source_on_record=False,
                    provider_authorized=False,execution_authorized=False,media_authorized=False,
                    release_authorized=False,authority='UNSIGNED_SOURCE_INVENTORY_ONLY')
    finally:
        os.close(fd)
