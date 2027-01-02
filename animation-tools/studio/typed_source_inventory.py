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


def _check_graph(project,home,ref,target):
    from studio import typed_story_advance as T, provider_tool_inputs as PTI
    from studio import typed_preview_requests as PV, typed_auxiliary_requests as AX
    from studio import typed_candidate_requests as CA
    path,raw = T.L.pinned(ref['path'],ref['sha256'],home)
    need(path.parent==home and path.stat().st_nlink==1 and raw==T.APP.FACTORY.canon(project)
         and T.TR.applies(project) and project['render_mode']=='ordinary-prop'
         and not any(RUN.media_stage(s) for s in project['stages'] if 'run' in s),
         'Only the exact initial metadata project can prepare source rights.')
    T.APP.verify_data_graph(project)
    from studio import typed_source_continuity as C
    tool_ids,holds = C.inspect(project,home,target)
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
        path,stamp,holds = _check_graph(initial,home,ref,target)
        inventory = collect(initial,home,typed=True)
        need(stamp[1]==ref['sha256'],'Changed story project bytes.')
        def stable():
            need(C.inspect(initial,home,target)[1]==holds and collect(initial,home,typed=True)==inventory and _stable_source_sha(path)==stamp,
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
        need(C.inspect(initial,home,target)[1]==holds and _stable_source_sha(p)==before
             and _stable_source_sha(path)==stamp,'Inventory changed.')
        check([NAME])
        return dict(format=FORMAT,project=initial['name'],project_sha256=ref['sha256'],
                    manifest_sha256=before[1],scope_sha256=SG.digest(scope),
                    tool_holds=holds,registered_roots=len(scope['inputs']),origin=initial['source']['origin'],
                    source_authorization_required=True,source_on_record=False,
                    provider_authorized=False,execution_authorized=False,media_authorized=False,
                    release_authorized=False,authority='UNSIGNED_SOURCE_INVENTORY_ONLY')
    finally:
        os.close(fd)
