"""ONE RUNNER for any project.   python3 studio/run.py PROJECT.json [--out DIR] [--release FILE_ID DEST]
A project file lists its stages in order. A stage either names source files, or runs one command that makes files from the stages it needs.
The project file only says what to run. Nothing in it is authority: it cannot grant release permission, name a signer or lift a gate.

  0. VALID     the project file is checked before anything runs: plain unique stage ids, every need is a stage declared earlier (so no
               loops), one command per stage and it is this Python, outputs are relative paths of kinds the policy knows, no two outputs
               share a path (compared after tidying the path and ignoring case), none sits inside another, source files sit
               inside the tools or the project's own folder, and the output folder is not inside the tools' code. Anything else: exit 2.
  1. INPUTS    every file a stage reads is registered in the project's manifest: the stages it needs, every script its command names, and
               every script of these tools that those scripts import, followed all the way down. Edit any of them and what was made from
               them is made again. (Data files a script opens by itself are not found this way: list them as source files.)
     GIVEN     a file stage of a kind the policy lists under `given` (a model sheet, kind "design") is registered under its own id
               (design:FILE-NAME) and its gates are run like any made file's. The owner's signature on it is what approves it; until
               then whatever needs it is blocked. A sheet marked "fixture": true is registered as a DRAFT: stages that need it must
               be diagnostic, everything made from it is a draft, and none of it can be released, signed or not.
  2. BLOCKING  if an input is failed, unchecked, stale or a draft, the stage does not run. A stage marked "diagnostic" (a preview you need
               in order to see what is wrong) still runs. What a diagnostic stage makes is ALWAYS a DRAFT, clean inputs or not: a preview
               is never the film. A stage whose command failed blocks everything that needs it.
  3. RESUME    a stage is skipped only if its outputs are on record, unchanged, and were made by the same command, the same Python, under
               the same policy, from exactly the inputs now on record (same fingerprints and version numbers). Otherwise it runs.
  4. STAGING   every attempt writes into its own empty folder ({stage}). Outputs count only if THIS attempt wrote every one of them.
               A command that exits 0 without writing an output has failed. A file left by an earlier run is never mistaken for new.
     VERSIONS  nothing that was published is ever written over. Each successful attempt becomes its own read-only folder,
               OUT/.store/STAGE/VERSION/, by ONE rename, so a stage's whole set of files appears together or not at all; the manifest
               then names that version for every output in ONE write. If anything fails in between, the earlier version is still
               intact and still the one on record. OUT/<path> is a link to the version on record, kept for people and for {out} in
               commands; the manifest is the truth, and the links are checked before every stage and repaired by every run.
               Versions no record names any more are removed by a later run.
  5. RETRY     a failing command is tried again a bounded number of times ("retries", default 1) with a growing, jittered wait.
  6. COMMIT    under the manifest lock: the inputs are compared again with the snapshot taken before the command ran, by fingerprint AND
               version number, so an input changed and changed back in the meantime is caught. Only then is the version published
               and registered. On any failure nothing changes on record, the reason is in the report, and the run goes on to report.
               Two runners on the same project cannot publish over each other: the second finds the work done and discards its own.
  7. GATES     each file made is put through every gate the policy requires of its kind that has a check wired to it (studio/gateset.py),
               on every run. A verdict already on record is never taken on trust.
  8. RELEASE   --release FILE_ID DEST is the one way a file leaves a project. It happens only at the end of a run in which every stage
               completed and every gate was run again in this process and nothing blocks: a machine verdict is never believed from the
               record. The owner's signatures (release permission, playback) are verified at that moment. Otherwise nothing is copied.
  9. REPORT    OUT/gate-report.md and .json: what ran, what was skipped as current, what was blocked and by what, every verdict and finding.
Placeholders in a command: {py} this Python, {root} the tools, {out} the project's published files (read), {stage} this attempt's folder (write).
Exit code: 0 everything ran and nothing blocks a release; 3 everything ran but a release is blocked (the report says by what);
1 a stage failed or was blocked; 2 the project file is not valid and nothing was run."""
import sys,os,re,json,ast,subprocess,hashlib,time,random,uuid,datetime,shutil,unicodedata; from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/'studio')]
# A package caller and the historical CLI must share the exact same runner.
# Regression helper paths can otherwise shadow an unqualified 'run' import.
if __name__ in ('run','studio.run','__main__'):
    _runner_module=sys.modules[__name__]
    if __name__=='__main__' and __spec__ is None:
        # The registry's static import-closure resolver uses find_spec.
        # A direct CLI module otherwise has no spec, even though it is
        # already the exact aliased source module.
        import importlib.util
        __spec__=importlib.util.spec_from_file_location('studio.run',Path(__file__).resolve())
    for _runner_alias in ('run','studio.run'):
        if _runner_alias in sys.modules and sys.modules[_runner_alias] is not _runner_module:
            raise RuntimeError('duplicate studio runner module: '+_runner_alias)
        sys.modules[_runner_alias]=_runner_module
if __name__=='__main__':
    # Fresh CLI process must import the pinned checker sources, never stale
    # timestamp-valid caches written by an earlier edit. No cache is created.
    import tempfile
    sys.pycache_prefix=str(Path(tempfile.gettempdir())/('studio-no-pyc-'+uuid.uuid4().hex));sys.dont_write_bytecode=True
import policy as PL, gateset, obligations, bodies, conversion, voice; from manifest import Manifest,sha,Blocked,promote,dependency_refs,record_fingerprint
SKIP={'out','archive','audit','projects'}
MEDIA={'.png','.jpg','.jpeg','.webp','.gif','.exr','.tif','.tiff','.bmp','.heic','.heif','.avif','.mp4','.m4v','.mov','.mkv','.webm','.avi','.mpeg','.mpg','.ts','.mts','.m2ts','.wmv','.flv','.wav','.mp3','.aac','.m4a','.flac','.ogg','.opus','.aif','.aiff'}      # a file of these is a picture, a film or a sound, and is made as such: never as a raw kind, which no gate looks at
FINAL_SUFFIXES={'.mov','.mp4'}  # exact registered film kind and independently decoded gates are still required
def movie_signature(p):
    p=Path(p)
    with p.open('rb') as f:b=f.read(16)
    return len(b)>=8 and b[4:8] in (b'ftyp',b'moov',b'mdat',b'free',b'wide',b'skip',b'styp') and (int.from_bytes(b[:4],'big') in (0,1) or 8<=int.from_bytes(b[:4],'big')<=p.stat().st_size)
def media_signature(p):
    """Conservative byte-prefix detection, not a decoder or approval.
    Raw data outputs must not hide recognized media under another filename.
    An unrecognized signature never makes a file eligible for release.
    """
    p=Path(p)
    with p.open('rb') as f:b=f.read(64)
    if b.startswith((b'\x89PNG\r\n\x1a\n',b'\xff\xd8\xff',b'GIF87a',b'GIF89a',b'v/1\x01',b'II*\x00',b'MM\x00*',b'BM',b'\x1aE\xdf\xa3',b'fLaC',b'OggS',b'ID3',b'FLV',b'\x00\x00\x01\xba',b'\x00\x00\x01\xb3')):
        return True
    if len(b)>=12 and ((b[:4] in (b'RIFF',b'RF64') and b[8:12] in (b'WAVE',b'AVI ',b'WEBP')) or (b[:4]==b'FORM' and b[8:12] in (b'AIFF',b'AIFC'))):return True
    # ISO BMFF / QuickTime boxes, including an extensionless or renamed MP4/MOV.
    return movie_signature(p)

def modern_render_profile_required(P):
    # Old code-only historical projects may still be inspected, but any
    # actual modern raster/render/optical/master authorization is a distinct
    # explicit profile; removing the marker cannot downgrade its gates.
    modern={'renderrequest','bloodshot-raster','bloodshotlayers','bloodshot-backend','bloodshot-render-candidate','production-optical-source-proof','production-optical-render-execution','production-optical-mux-admission','final-mux-intent'}
    return any(not st.get('diagnostic') and any(o.get('kind') in modern for o in st.get('makes',[]) if isinstance(o,dict)) for st in P.get('stages',[]) if isinstance(st,dict))
def release_target(P,release,POL):
    """Reject undeclared, intermediate or diagnostic destinations before stages run."""
    i,dest=release
    matches=[(st,o) for st in P['stages'] for o in st.get('makes',[]) if o['id']==i]
    def issue(detail):return dict(code='NOT FINAL FILM',artifact=i,gate='playback',detail=detail)
    if len(matches)!=1:return issue('release target is not a unique declared stage output')
    st,o=matches[0]
    from studio import scene_global_publication as GP
    if why:=GP.decision(P):return issue(why)
    if P.get('render_mode')=='ordinary-prop':return issue('distinct prop-aware final decoded master needs separate owner release authority; generic film release is held')
    if modern_render_profile_required(P) and P.get('render_mode') not in ('bloodshot','optical'):return issue('modern final release requires explicit guarded render profile')
    if o['kind']!='film':return issue('only a declared final film can be released, never raw data or another intermediate kind')
    if st.get('diagnostic') or st.get('draft') or o.get('draft'):
        return issue('diagnostic or draft output is not a final film')
    film_gates=POL.get('gates',{}).get('film',{})
    if (POL.get('human',{}).get('playback')!='owner' or film_gates.get('playback')!='owner-playback-2'
        or any(not film_gates.get(k) or film_gates[k]=='not-built' for k in ('timeline','final-decoded','sequence','shot','continuity','audiovisual-review'))):
        return issue('final film policy is missing mandatory decoded-film, semantic or owner playback gates')
    suffix=Path(o['path']).suffix.lower()
    if suffix not in FINAL_SUFFIXES or Path(dest).suffix.lower()!=suffix:
        return issue('final output and release destination must use the same supported film container suffix')
    return None

def release_registered(m,i,POL,dest):
    """Second boundary on current registered bytes; low-level promote repeats it."""
    a=m.d['artifacts'].get(i,{})
    def issue(detail):return dict(code='NOT FINAL FILM',artifact=i,gate='playback',detail=detail)
    if a.get('kind')!='film' or a.get('draft'):return issue('registered output is not a non-draft final film')
    from studio import scene_global_publication as GP
    if why:=GP.manifest_decision(m,i):return issue(why)
    p=m.file(i)
    if p.suffix.lower() not in FINAL_SUFFIXES or p.suffix.lower()!=Path(dest).suffix.lower():
        return issue('registered film container suffix differs from the requested release container')
    try:
        if not movie_signature(p):return issue('registered film has no recognized container signature')
    except OSError:return issue('registered film bytes cannot be checked')
    rv=POL.get('gates',{}).get('film',{}).get('playback')
    v=m.verdict(i,'playback',rv)
    if (POL.get('human',{}).get('playback')!='owner' or rv!='owner-playback-2' or not v or v['verdict']!='PASS'
        or m._signed(v,'owner',action='verdict',i=i,gate='playback',rule_version=rv,finding='',decision=v['verdict'],evidence=v['evidence'])):
        return issue('owner-signed playback PASS for the exact registered final film is missing')
    from film import owner_playback as OP
    if why:=OP.validate_record(m,i,POL):return issue('current exact owner playback scope refused: '+why)
    return None
obligations.PART_OF.setdefault('motion','movement')          # motion-3 is the movement of a film as much as the older bake is
def closure(p,seen):
    """Exact script closure, one verified per-call filesystem probe cache."""
    if str(R) not in sys.path:sys.path.append(str(R))
    from studio.code_closure import FrozenClosure
    return FrozenClosure(R,SKIP).walk(p,seen,ignore_syntax=True)
now=lambda:datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def seal(g):
    """a published version is read-only, folders too: nothing in it can be written over, added or taken away by a later command"""
    for d,_,files in os.walk(g,topdown=False):
        for name in files:
            p=Path(d)/name
            if p.is_symlink():raise ValueError("symbolic link in staged output")
            os.chmod(p,0o444)
        os.chmod(d,0o555)
def rm(g):
    for d,_,_ in os.walk(g): os.chmod(d,0o755)
    shutil.rmtree(g,ignore_errors=True)
class Invalid(Exception): pass
inside=lambda p,roots:any(Path(p).resolve()==r.resolve() or r.resolve() in Path(p).resolve().parents for r in roots)
def stage_artifact_ids(st,home):
    """Exact IDs produced/given by a validated stage, before it runs."""
    if 'makes' in st:return [o['id'] for o in st['makes']]
    kind=st.get('kind','code')
    return [f'{kind}:{(R/f).stem}' if kind in PL.POLICY.get('given',[]) else 'src:'+(os.path.relpath((R/f).resolve(),R) if inside(R/f,(R,)) else os.path.relpath((R/f).resolve(),home)) for f in st.get('files',[])]
def articulation_construction(project,home,stage):
    """Recognize only native, source-bound inputs to an actor's pose proof.

    A bare coordinator name cannot identify a component request or establish
    which actor a catalog belongs to. Replay that binding before classifying
    these upstream records. All input, approval and lineage gates still run.
    """
    mode = coordinator_mode(stage)
    if mode not in (PROVIDER_REQUEST_MODE,GENERATED_OBSERVATION_MODES[1],DESIGN_ADOPTION[1]):
        return mode
    if 'character_order_scope' not in project:
        return None
    from studio import typed_component_catalog as catalog
    try:
        if catalog.construction(project,home,stage,mode):
            return ('typed-component',mode)
    except (ValueError,KeyError,TypeError,IndexError,AttributeError,OSError,Invalid):
        pass
    return None


def articulation_guard_worker(st):
    """Closed rig-consumer commands only. This enables separating exact
    guarded articulation from selected geometry; no general command privilege."""
    cmd=st.get('run') or [];kinds=[o.get('kind') for o in st.get('makes',[])];
    if len(cmd)<3 or cmd[0]!='{py}' or st.get('cwd','.')!='.' or 'inputs' not in st or 'guard_inputs' not in st:return None
    worker=cmd[1];args=cmd[2:];mode=None
    def opt(flag):
        if args.count(flag)!=1:return None
        vals=args[args.index(flag)+1:args.index(flag)+2];return vals[0] if vals else None
    def outdir():
        v=opt('--output');return v=='{stage}' or bool(v and v.startswith('{stage}/') and all(str(o.get('path','')).startswith(v[len('{stage}/'):].rstrip('/')+'/') for o in st['makes']))
    def fileout(index):return len(args)>index and args[index]=='{stage}/'+str(st['makes'][0].get('path',''))
    snapshot=opt('--inputs')=='{inputs}' and outdir()
    if worker=='motion/worker.py' and args.count('--mode')==1 and args[args.index('--mode')+1:args.index('--mode')+2]==['camera'] and snapshot:mode='camera'
    elif worker==APPROVED_NATIVE_WORKER and args==['approved-native-camera'] and coordinator_mode(st)=='approved-native-camera':mode=args[0]
    elif worker==SCENE_ORDINARY_MOTION_WORKER and args==[SCENE_ORDINARY_MOTION_MODES[1]] and coordinator_mode(st)==args[0]:mode=args[0]
    elif worker==GROUND_JUMP_FORCE_WORKER and args==[GROUND_JUMP_FORCE_MODES[0]] and coordinator_mode(st)==args[0]:mode=args[0]
    elif worker==GROUND_TURN_FORCE_WORKER and args==[GROUND_TURN_FORCE_MODES[1]] and coordinator_mode(st)==args[0]:mode=args[0]
    elif worker==GROUND_JUMP_AUTH_WORKER and args and tuple(args)==(args[0],) and coordinator_mode(st) in GROUND_JUMP_AUTH_MODES:mode=args[0]
    elif worker==METRIC_SOURCE_WORKER and args==[METRIC_SOURCE_MODES[1]] and coordinator_mode(st)==args[0]:mode=args[0]
    elif worker==APPROVED_LAYOUT_WORKER and args and tuple(args)==(args[0],) and coordinator_mode(st) in APPROVED_LAYOUT_MODES:mode=args[0]
    elif worker=='motion/layout.py' and snapshot and '--diagnostic' in args and st.get('diagnostic') is True:mode='layout'
    elif worker=='world/visibility_worker.py' and snapshot:mode='visibility'
    elif worker=='finish/native_picture_record.py' and len(kinds)==1:
        from finish import native_picture_record as NP
        o=st['makes'][0]
        i=o.get('id')
        prefix=['--mode',NP.MODES[1],'--inputs','{inputs}','--output','{stage}']
        scoped=args==prefix+['--output-id',i]
        if (args==prefix or scoped) and o==NP.declaration(NP.MODES[1],i,scoped) and st['guard_inputs']:
            mode='picture'
    elif worker=='finish/layerplan.py' and args[:1]==['build'] and fileout(4):mode='picture'
    elif worker==NATIVE_GUIDE_WORKER and args in ([NATIVE_GUIDE_MODE],[NATIVE_GUIDE_NUMERICAL]) and coordinator_mode(st) in NATIVE_GUIDE_MODES:mode='guides-numerical' if args==[NATIVE_GUIDE_NUMERICAL] else 'guides'
    elif worker=='finish/native_guides.py' and snapshot and '--diagnostic' in args and st.get('diagnostic') is True:mode='guides'
    elif worker=='finish/soundplan.py' and args[:1]==['build'] and fileout(3):mode='sound-plan'
    elif worker==SOUND_WORKER and args==['sound-stems'] and coordinator_mode(st)=='sound-stems':mode='sound-stems'
    # Exactly one typed principal output; expected report companions only.
    counts={**{x:1 for x in APPROVED_LAYOUT_MODES+GROUND_JUMP_AUTH_MODES+(GROUND_TURN_FORCE_MODES[1],GROUND_JUMP_FORCE_MODES[0],METRIC_SOURCE_MODES[1])},'approved-native-camera':1,'approved-scene-ordinary-camera':1,'layout':2,'camera':2,'visibility':1,'picture':1,'guides':1,'guides-numerical':1,'sound-plan':1,'sound-stems':5}
    if mode and len(kinds)==counts[mode] and set(kinds)==bodies.GUARDED_RIG_OUTPUTS[mode]:return mode
    return None

def selected_inputs(st,made):
    """Only declared direct dependency artifacts, never an arbitrary ID.
    Absent inputs preserves the original all-sibling behavior."""
    groups=[made[n] for n in st.get('needs',[])]
    available=list(dict.fromkeys(i for g in groups for i in g))
    if 'inputs' not in st:
        if 'guard_inputs' in st:raise ValueError('explicit guard_inputs requires exact selected inputs')
        return available
    chosen=st['inputs']
    if not isinstance(chosen,list) or any(not isinstance(i,str) for i in chosen) or len(set(chosen))!=len(chosen):
        raise ValueError('inputs must be an exact unique list of artifact IDs')
    if not set(chosen)<=set(available):raise ValueError('inputs must select only direct declared needs')
    if 'guard_inputs' in st:
        guards=st['guard_inputs']
        if (coordinator_mode(st) is None and articulation_guard_worker(st) is None) or not isinstance(guards,list) or any(not isinstance(i,str) for i in guards) or len(guards)!=len(set(guards)) or set(guards)!=set(available)-set(chosen):
            raise ValueError('trusted coordinator guard_inputs must exactly cover every omitted declared dependency artifact')
    elif any(not (set(g)&set(chosen)) for g in groups):
        raise ValueError('inputs must include one artifact from each dependency unless exact guard_inputs declared')
    return list(chosen)
def global_physical_work_inputs(st,stages,chosen):
    from motion import scene_global_physical_work as A
    by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};kinds=[]
    if len(st.get('needs',[]))!=len(chosen):raise ValueError('exact direct global physical work roles required')
    for sid in st['needs']:
        q=by[sid];mk=q.get('makes',[])
        if len(mk)!=1 or mk[0]['id'] not in chosen or mk[0]['kind'] not in (A.MW.KIND,A.Q.KIND,A.C.KIND) or coordinator_mode(q)!=mk[0]['kind'] or bool(q.get('diagnostic'))!=(mk[0]['kind'] in (A.Q.KIND,A.C.KIND)):raise ValueError('global physical work rejects generic, foreign or guard-only producer')
        kinds.append(mk[0]['kind'])
    if not A.roles(kinds):raise ValueError('global physical work requires one source metric and complete direct local work roster')
    return True

def native_layout_source_inputs(st,stages,chosen,home):
    from world import native_layout_authoring as NLA
    from series import scene_asset_source as SA
    from studio import scene_ordinary_plan as OP,chapter_scene_ordinary as CRO
    from series import chapter_scene_asset_source as CA
    from collections import Counter
    by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};out={}
    for sid in st.get('needs',[]):
        q=by[sid]
        for o in q.get('makes',[]):
            if o['id'] in chosen:out[o['id']]=(o['kind'],q)
    # Existing legacy layout request is separately gated by exact role
    # identities; only the new source-local authority branch is constrained
    # to exact local ordinary provenance here (no generic producer alias).
    if not any(k in (SA.SOURCE,CA.SOURCE) or k=='plan-2' and coordinator_mode(q) in (OP.MODE,CRO.PLAN) for k,q in out.values()):return True
    chapter=any(k==CA.SOURCE or k=='plan-2' and coordinator_mode(q)==CRO.PLAN for k,q in out.values())
    source_kind=CA.SOURCE if chapter else SA.SOURCE
    need_roles=Counter(NLA.CONTEXT_KINDS+(source_kind,))
    if len(out)!=len(chosen) or Counter(k for k,q in out.values())!=need_roles or st.get('guard_inputs'):raise ValueError('exact selected ordinary local NLA source/geometry roles')
    if any(q.get('diagnostic') for k,q in out.values()):raise ValueError('draft cannot supply source-local native layout')
    for k,mode in ((source_kind,source_kind),('plan-2',CRO.PLAN if chapter else OP.MODE),('stage',CRO.STAGE if chapter else SCENE_ORDINARY_GEOMETRY_MODES[1])):
        q=next(q for kk,q in out.values() if kk==k)
        if coordinator_mode(q)!=mode:raise ValueError('foreign current source-local native layout producer '+k)
    plan=next(i for i,(k,q) in out.items() if k=='plan-2');stage=next(q for k,q in out.values() if k=='stage')
    if plan not in stage.get('inputs',[]):raise ValueError('ordinary native layout stage belongs to another local plan')
    return True

def source_weather_inputs(st,stages,chosen,home):
    from world import source_weather_work as A
    by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};rows={}
    for j in st.get('needs',[]):
        p=by[j]
        if 'files' in p:
            if p.get('kind')!='data' or len(p['files'])!=1:raise ValueError('canonical weather package must be exact original data root')
            i=stage_artifact_ids(p,home)[0]
            if i in chosen:rows[i]=('data',p)
        for o in p.get('makes',[]):
            if o['id'] in chosen:
                if o['kind']=='data':raise ValueError('generated data cannot replace canonical chapter package')
                rows[o['id']]=(o['kind'],p)
    if len(rows)!=len(chosen) or not A.roles(k for k,p in rows.values()) or st.get('guard_inputs'):raise ValueError('exact selected source-weather roles')
    for k,p in rows.values():
        if bool(p.get('diagnostic'))!=(k=='plan-2'):raise ValueError('wrong source-weather parent draft authority')
        if k in ('story-source','story-reading') and coordinator_mode(p)!=('normalize-source' if k=='story-source' else 'normalize-reading'):raise ValueError('exact source normalization producer required')
        if k=='chapter-source-record' and coordinator_mode(p)!='chapter-current-source-replay':raise ValueError('exact canonical chapter source producer required')
    return True

def chapter_environment_inputs(st,stages,chosen):
    from world import chapter_environment_scope as A
    by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};kinds=[];work=None;metric=None
    if len(st.get('needs',[]))!=len(chosen) or len(chosen)!=2:raise ValueError('exact direct chapter environment roles required')
    for sid in st['needs']:
        q=by[sid];mk=q.get('makes',[])
        if len(mk)!=1 or mk[0]['id'] not in chosen or mk[0]['kind'] not in (A.C.WORK,A.B.KIND) or coordinator_mode(q)!=mk[0]['kind'] or bool(q.get('diagnostic'))!=(mk[0]['kind']==A.B.KIND):raise ValueError('chapter environment work rejects generic/foreign/draft/guard-only producer')
        kinds.append(mk[0]['kind'])
        if mk[0]['kind']==A.C.WORK:work=mk[0]['id']
        else:metric=q
    if not A.roles(kinds) or work not in metric.get('inputs',[]):raise ValueError('chapter environment requires same exact direct source work/metric scope')
    return True

def chapter_local_scope_inputs(st,stages,chosen):
    from plan import chapter_scene_metric_scope as A,chapter_native_record as NR
    from series import chapter_coverage_record as CC,chapter_scene_asset_source as C
    by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};kinds=[]
    if len(st.get('needs',[]))!=len(chosen) or len(chosen)!=3:raise ValueError('exact direct chapter metric scope roles required')
    for sid in st['needs']:
        q=by[sid];mk=q.get('makes',[])
        if len(mk)!=1 or mk[0]['id'] not in chosen or mk[0]['kind'] not in (C.WORK,NR.SCHEDULE,CC.KIND) or coordinator_mode(q)!=mk[0]['kind'] or bool(q.get('diagnostic'))!=(mk[0]['kind']!=C.WORK):raise ValueError('chapter local metric scope rejects wrong/draft/guard-only source roles')
        kinds.append(mk[0]['kind'])
    if not A.roles(kinds):raise ValueError('chapter local metric scope requires exact current source work/schedule/coverage')
    return True
def chapter_scene_asset_inputs(st,stages,chosen,home):
    from series import chapter_scene_asset_source as A
    mode=coordinator_mode(st);by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};roles=[]
    for sid in st.get('needs',[]):
        q=by[sid]
        if q.get('diagnostic'):raise ValueError('canonical chapter source cannot use draft predecessor')
        if 'files' in q:
            if mode!=A.SOURCE or q.get('kind')!='data' or len(q['files'])!=1 or stage_artifact_ids(q,home)[0] not in chosen:raise ValueError('canonical chapter package must be exact given data')
            roles.append('data');continue
        mk=q.get('makes',[])
        if len(mk)!=1 or mk[0]['id'] not in chosen:raise ValueError('canonical chapter source rejects missing/guard-only selected producer')
        k=mk[0]['kind'];expected={A.CSR_KIND:'chapter-current-source-replay',A.RR.KIND:SERIES_RESEARCH_MODE,A.SN.SOURCE:'normalize-source',A.SN.READING:'normalize-reading',A.SOURCE:A.SOURCE}
        if k not in expected or coordinator_mode(q)!=expected[k]:raise ValueError('canonical chapter source rejects generic or wrong typed producer')
        roles.append(k)
    if len(roles)!=len(chosen) or not A.roles(mode,roles):raise ValueError('canonical chapter source selected roles missing or wrong')
    return True
def chapter_environment_intrinsic_inputs(st,stages,chosen,home):
    from world import chapter_environment_intrinsic as A
    mode=coordinator_mode(st);by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};roles=[]
    expected=(A.C.WORK,'approved-chapter-scene-narration-timing') if mode==A.REVIEW else (A.REVIEW,)
    for sid in st.get('needs',[]):
        q=by[sid]
        if q.get('diagnostic'):raise ValueError('chapter environment intrinsic cannot use draft source')
        if 'files' in q:
            ids=stage_artifact_ids(q,home)
            if mode!=A.REVIEW or q.get('kind')!='data' or not ids or not set(ids)<=set(chosen):raise ValueError('chapter environment calibration must be exact independent given raw data')
            roles.extend(['data']*len(ids));continue
        mk=q.get('makes',[])
        if len(mk)!=1 or mk[0]['id'] not in chosen or mk[0]['kind'] not in expected or coordinator_mode(q)!=mk[0]['kind']:raise ValueError('chapter environment intrinsic rejects foreign, generic, or guard-only producer')
        roles.append(mk[0]['kind'])
    if len(roles)!=len(chosen) or not A.roles(mode,roles):raise ValueError('exact complete current chapter environment intrinsic calibration roles required')
    return True
def chapter_intrinsic_metric_inputs(st,stages,chosen):
    from plan import chapter_scene_intrinsic_metric_work as A
    by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};kinds=[]
    if len(st.get('needs',[]))!=len(chosen) or len(chosen) not in (3,4,5):raise ValueError('exact direct current chapter intrinsic metric procurement roles required')
    for sid in st['needs']:
        q=by[sid];mk=q.get('makes',[])
        if q.get('diagnostic') or len(mk)!=1 or mk[0]['id'] not in chosen or mk[0]['kind'] not in (A.C.WORK,A.A.BIND,A.P.BIND,A.E.BIND,'approved-chapter-scene-narration-timing') or coordinator_mode(q)!=mk[0]['kind']:raise ValueError('chapter intrinsic metric procurement rejects wrong/draft/guard-only source role')
        kinds.append(mk[0]['kind'])
    if not A.roles(kinds):raise ValueError('chapter intrinsic metric work exact current source/actor/environment and conditional prop roster required')
    return True
def chapter_local_audio_inputs(st,stages,chosen,home):
    from finish import chapter_local_audio_work as A
    by={q['id']:q for q in stages};roles={};owners={i:q for q in stages for i in stage_artifact_ids(q,home)}
    if len(st.get('needs',[]))!=len(chosen) or len(chosen) not in (3,4):raise ValueError('exact chapter local audio role roster required')
    for sid in st['needs']:
        q=by[sid];mk=q.get('makes',[])
        if q.get('diagnostic'):raise ValueError('chapter local audio rejects draft predecessor')
        if 'files' in q:
            ids=stage_artifact_ids(q,home)
            if q.get('kind')!='audio-intent' or len(ids)!=1 or ids[0] not in chosen:raise ValueError('exact original given audio intent required')
            k='audio-intent';i=ids[0]
        else:
            if len(mk)!=1 or mk[0]['id'] not in chosen:raise ValueError('foreign or guard-only chapter local audio role')
            k=mk[0]['kind'];i=mk[0]['id'];expect={A.C.KIND:A.C.MODE,'plan-2':A.C.OP.PLAN,A.N.NARRATOR:A.N.NARRATOR}
            if k not in expect or coordinator_mode(q)!=expect[k]:raise ValueError('wrong exact chapter local audio source producer')
        if k in roles:raise ValueError('ambiguous chapter local audio role')
        roles[k]=i
    if not A.roles(roles.keys()) or roles['plan-2'] not in owners[roles[A.C.KIND]].get('inputs',[]):raise ValueError('foreign chapter local plan in selected global source scope')
    if A.N.NARRATOR in roles:
        # The exact independently reviewed narrator request must have the same
        # original given intent and chapter design/source work ancestor.
        ns=owners[roles[A.N.NARRATOR]];nreq=[i for i in ns.get('inputs',[]) if i in owners and coordinator_mode(owners[i])==A.N.REQUEST]
        if len(nreq)!=1:raise ValueError('foreign exact chapter narrator request ancestry')
        rr=owners[nreq[0]];selected=rr.get('inputs',[])
        if roles['audio-intent'] not in selected:raise ValueError('foreign original audio intent in chapter narrator')
        ws=[i for i in selected if i in owners and coordinator_mode(owners[i])==A.N.C.WORK]
        cs=owners[roles[A.C.KIND]];ms=[i for i in cs.get('inputs',[]) if i in owners and coordinator_mode(owners[i])==A.C.M.MODE]
        if len(ws)!=1 or len(ms)!=1 or ws[0] not in owners[ms[0]].get('inputs',[]):raise ValueError('foreign original chapter narrator source work')
    return True

def global_audio_admission_inputs(st,stages,chosen,home):
    from finish import scene_global_audio_production as A,chapter_local_audio_intent as CI,scene_local_effects_master as LM
    from studio import chapter_global_source_scope as CG
    from narration import chapter_scene_narration_record as CN
    by={q['id']:q for q in stages};owners={i:q for q in stages for i in stage_artifact_ids(q,home)}
    selected=[owners[i] for i in chosen]
    kinds={i:next((o['kind'] for o in owners[i].get('makes',[]) if o['id']==i),owners[i].get('kind')) for i in chosen}
    if CG.KIND not in kinds.values():return True
    if not A.roles(kinds.values()) or len(selected)!=len(st.get('needs',[])) or {q['id'] for q in selected}!=set(st['needs']) or any(q.get('diagnostic') for q in selected):raise ValueError('exact current chapter audio admission roster required')
    expect={CG.KIND:CG.MODE,CI.KIND:CI.MODE,LM.KIND:LM.MODE,CN.NARRATOR:CN.NARRATOR}
    for i,k in kinds.items():
        q=owners[i]
        if k=='audio-intent':
            if 'files' not in q or len(stage_artifact_ids(q,home))!=1:raise ValueError('chapter global audio requires original given intent')
        elif coordinator_mode(q)!=expect[k]:raise ValueError('wrong current chapter global audio predecessor')
    cg=next(i for i,k in kinds.items() if k==CG.KIND);ai=next(i for i,k in kinds.items() if k=='audio-intent')
    local=[i for i,k in kinds.items() if k==CI.KIND];masters=[i for i,k in kinds.items() if k==LM.KIND]
    narrator=[i for i,k in kinds.items() if k==CN.NARRATOR]
    plans=[]
    for i in local:
        q=owners[i];chapter_local_audio_inputs(q,stages,q['inputs'],home)
        if not {cg,ai,*narrator}<=set(q['inputs']) or any(coordinator_mode(owners[j])==CN.NARRATOR for j in q['inputs'] if j not in narrator):raise ValueError('foreign chapter local narrator or source')
        plans.extend(j for j in q['inputs'] if coordinator_mode(owners[j])==CG.OP.PLAN)
    expected=[j for j in owners[cg]['inputs'] if coordinator_mode(owners[j])==CG.OP.PLAN]
    found=[j for i in masters for j in owners[i].get('inputs',[]) if j in local]
    if len(plans)!=len(set(plans)) or set(plans)!=set(expected) or len(found)!=len(set(found)) or set(found)!=set(local):raise ValueError('missing/duplicate/foreign chapter scene local effects')
    return True

def chapter_global_audio_inputs(st,stages,chosen,home):
    from finish import chapter_global_audio_work as A
    by={q['id']:q for q in stages};roles=[]
    if len(st.get('needs',[]))!=2 or len(chosen)!=2:raise ValueError('exact chapter global source and original given audio intent required')
    for sid in st['needs']:
        q=by[sid];mk=q.get('makes',[])
        if q.get('diagnostic'):raise ValueError('chapter acoustic work rejects draft predecessor')
        if 'files' in q:
            ids=stage_artifact_ids(q,home)
            if q.get('kind')!='audio-intent' or len(ids)!=1 or ids[0] not in chosen:raise ValueError('exact one original given audio intent required')
            roles.append('audio-intent')
        else:
            if len(mk)!=1 or mk[0]['id'] not in chosen or mk[0]['kind']!=A.C.KIND or coordinator_mode(q)!=A.C.MODE:raise ValueError('exact current canonical chapter source producer required')
            roles.append(A.C.KIND)
    if not A.roles(roles):raise ValueError('wrong exact chapter global audio work roles')
    return True
def chapter_global_source_inputs(st,stages,chosen):
    from studio import chapter_global_source_scope as A
    by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};kinds=[];ri=set();parents=[]
    want={A.M.KIND:A.M.MODE,A.RT.PLAN:A.RT.PLAN,'plan-2':A.OP.PLAN}
    for sid in st.get('needs',[]):
        q=by[sid];mk=q.get('makes',[])
        if q.get('diagnostic') or len(mk)!=1 or mk[0]['id'] not in chosen or mk[0]['kind'] not in want or coordinator_mode(q)!=want[mk[0]['kind']]:raise ValueError('canonical global chapter source rejects generic, draft or guard-only producer')
        kinds.append(mk[0]['kind'])
        if mk[0]['kind']==A.RT.PLAN:ri.add(mk[0]['id'])
        if mk[0]['kind']=='plan-2':
            if len(q.get('inputs',[]))!=1 or q.get('guard_inputs'):raise ValueError('chapter ordinary source plan must directly select exact runtime')
            parents.extend(q['inputs'])
    if len(kinds)!=len(chosen) or not A.roles(kinds) or len(parents)!=len(set(parents)) or set(parents)!=ri:raise ValueError('exact current ordinary plan/runtime roster needed for whole chapter source')
    return True

def chapter_scene_completion_inputs(st,stages,chosen,home):
    from studio import chapter_scene_completion as CSCO
    return CSCO.inputs(st,stages,chosen,home)

def chapter_global_state_inputs(st,stages,chosen):
    from world import chapter_global_state_admission as A
    by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};outputs=[(q,o) for q in by.values() for o in q.get('makes',[])];out={o['id']:(q,o) for q,o in outputs}
    if len(out)!=len(outputs):raise ValueError('duplicate exact output identity in chapter state source graph')
    kinds=[];cg=None;local=[]
    for sid in st.get('needs',[]):
        q=by[sid];mk=q.get('makes',[])
        if q.get('diagnostic') or len(mk)!=1 or mk[0]['id'] not in chosen or q.get('guard_inputs'):raise ValueError('chapter global state forbids draft/guard/multi-role producer')
        o=mk[0];kinds.append(o['kind'])
        if o['kind']==A.CG.KIND and coordinator_mode(q)==A.CG.MODE and o==A.CG.declaration(o['id']):cg=q
        elif o['kind']==A.J.KIND and coordinator_mode(q)==A.J.KIND and q.get('run')==['{py}',A.J.WORKER,A.J.KIND] and o in (A.J.declaration(o['id']),A.J.declaration(o['id'],scoped=True)):
            p=[i for i in q.get('inputs',[]) if i in out and out[i][1]['kind']=='plan-2']
            if len(p)!=1 or coordinator_mode(out[p[0]][0])!=A.CO.PLAN:raise ValueError('chapter state join must directly select its exact ordinary chapter plan')
            local.append(p[0])
        else:raise ValueError('foreign typed-original, diagnostic or generic chapter global state predecessor')
    if cg is None or len(kinds)!=len(chosen) or not A.roles(kinds):raise ValueError('exact current chapter global source plus every local state join required')
    expected={i for i in cg.get('inputs',[]) if i in out and out[i][1]['kind']=='plan-2'}
    if len(local)!=len(set(local)) or set(local)!=expected:raise ValueError('missing/duplicate chapter local state join for canonical whole-source plan roster')
    return True

def chapter_runtime_ordinary_inputs(st,stages,chosen):
    from motion import chapter_scene_runtime as R
    from studio import chapter_scene_ordinary as O
    mode=coordinator_mode(st);by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};kinds=[];module=R if mode in R.MODES else O
    want={R.L.RETURN:R.L.RETURN,R.REVIEW:R.REVIEW,R.PLAN:R.PLAN,R.STAGE:R.STAGE,'plan-2':O.PLAN,'metric-layout':O.LAYOUT}
    for sid in st.get('needs',[]):
        q=by[sid];mk=q.get('makes',[])
        if q.get('diagnostic') or len(mk)!=1 or mk[0]['id'] not in chosen or mk[0]['kind'] not in want or coordinator_mode(q)!=want[mk[0]['kind']]:raise ValueError('chapter source-local runtime/ordinary rejects generic, draft or guard-only producer')
        kinds.append(mk[0]['kind'])
    if len(kinds)!=len(chosen) or not module.roles(mode,kinds):raise ValueError('exact selected chapter source-local runtime/ordinary scope required')
    return True
def chapter_local_metric_inputs(st,stages,chosen,home):
    from motion import chapter_scene_local_metric as A
    mode=coordinator_mode(st);by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};roles=[]
    expected={A.M.KIND:A.M.MODE,A.E.BIND:A.E.BIND,'skeleton':'canonical-skeleton','articulation':'articulation-adopt'} if mode==A.REVIEW else {A.REVIEW:A.REVIEW}
    for sid in st.get('needs',[]):
        q=by[sid]
        if q.get('diagnostic'):raise ValueError('chapter local metric cannot use draft source')
        if 'files' in q:
            ids=stage_artifact_ids(q,home)
            if mode!=A.REVIEW or q.get('kind')!='data' or not ids or not set(ids)<=set(chosen):raise ValueError('chapter local metric calibration must be independently given source data')
            roles.extend(['data']*len(ids));continue
        mk=q.get('makes',[])
        if len(mk)!=1 or mk[0]['id'] not in chosen or mk[0]['kind'] not in expected or coordinator_mode(q)!=expected[mk[0]['kind']]:raise ValueError('chapter local metric rejects foreign/generic/guard-only source producer')
        roles.append(mk[0]['kind'])
    if len(roles)!=len(chosen) or not A.roles(mode,roles):raise ValueError('exact current source-local chapter metric documentary roles required')
    return True
def chapter_prop_intrinsic_inputs(st,stages,chosen,home):
    from world import chapter_scene_prop_intrinsic as A
    mode=coordinator_mode(st);by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};roles=[]
    expected=A.C.WORK if mode==A.REVIEW else A.REVIEW
    for sid in st.get('needs',[]):
        q=by[sid]
        if q.get('diagnostic'):raise ValueError('chapter prop intrinsic cannot use draft source')
        if 'files' in q:
            ids=stage_artifact_ids(q,home)
            if mode!=A.REVIEW or q.get('kind')!='data' or not ids or not set(ids)<=set(chosen):raise ValueError('chapter prop calibration must be exact independent given raw data')
            roles.extend(['data']*len(ids));continue
        mk=q.get('makes',[])
        if len(mk)!=1 or mk[0]['id'] not in chosen or mk[0]['kind']!=expected or coordinator_mode(q)!=expected:raise ValueError('chapter prop intrinsic rejects foreign, generic, or guard-only producer')
        roles.append(expected)
    if len(roles)!=len(chosen) or not A.roles(mode,roles):raise ValueError('exact complete current chapter prop intrinsic calibration roles required')
    return True
def global_visual_successor_inputs(st,stages,chosen,profile=None):
    from film import scene_global_visual_master as G,scene_global_visual_review as Q
    mode=coordinator_mode(st);by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};roles=[];rate=st['makes'][0]['fps']
    expected={G.V.KIND:G.V.MODE,'video':'visual-video',G.V.PROP_VIDEO:PROP_VISUAL_MODE,G.CLIP:G.CLIP,G.MASTER:G.MASTER}
    for sid in st.get('needs',[]):
        q=by[sid];mk=q.get('makes',[])
        if q.get('diagnostic') or len(mk)!=1 or mk[0]['id'] not in chosen or mk[0]['kind'] not in expected or coordinator_mode(q)!=expected[mk[0]['kind']] or mk[0]['kind']!=G.V.KIND and mk[0].get('fps')!=rate:raise ValueError('whole-source visual successor rejects generic, foreign rate, draft or guard-only predecessor')
        roles.append(mk[0]['kind'])
    if len(roles)!=len(chosen) or not (Q.roles(roles) if mode==Q.MODE else G.roles(mode,roles)):raise ValueError('exact current whole-source per-rate visual successor roles required')
    if mode==G.CLIP:
        if profile is not None and (G.V.PROP_VIDEO in roles)!=(profile=='ordinary-prop'):
            raise ValueError('global visual clip does not match renderer profile')
        if G.V.PROP_VIDEO in roles:G.prop_clip_inputs(stages,chosen,rate)
    return True
def global_final_playback_inputs(st,stages,chosen):
    from film import scene_global_final_review as A
    mode=coordinator_mode(st);by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};roles=[];rates=[]
    for sid in st.get('needs',[]):
        q=by[sid];mk=q.get('makes',[])
        if q.get('diagnostic') or len(mk)!=1 or mk[0]['id'] not in chosen or coordinator_mode(q)!=mk[0]['kind']:raise ValueError('global final playback rejects generic, draft, foreign or guard-only input')
        roles.append(mk[0]['kind']);rates.append(mk[0].get('fps'))
    if len(roles)!=len(chosen) or not A.roles(mode,roles) or (rates!=[st['makes'][0]['fps']]*3 if mode==A.REVIEW else set(rates)!={24,48,60}):raise ValueError('exact final mixed playback same-rate source or complete three-rate reviews required')
    return True
def scene_global_mux_inputs(st,stages,chosen):
    from film import scene_global_mux as A
    by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};roles=[];mode=coordinator_mode(st);rate=st['makes'][0]['fps']
    # Exact current typed producer for every whole-source role; no local
    # observed-render, global singleton plan or guard-only alias.
    rated={A.V_CLIP,A.V_MASTER,A.V_REVIEW,A.ADMISSION,A.OUTPUT}
    for sid in st.get('needs',[]):
        q=by[sid];mk=q.get('makes',[])
        if q.get('diagnostic') or len(mk)!=1 or mk[0]['id'] not in chosen or coordinator_mode(q)!=mk[0]['kind']:raise ValueError('whole-source AV mux rejects generic, draft, multi-output or guard-only input')
        k=mk[0]['kind']
        if k in rated and mk[0].get('fps')!=rate:raise ValueError('foreign rate of actual whole-source visual/mux input')
        roles.append(k)
    if len(roles)!=len(chosen) or not A.roles(mode,roles):raise ValueError('exact complete global AV source-state/visual/audio roles required')
    from studio import chapter_global_source_scope as CG
    outputs={o['id']:(o['kind'],q) for q in stages for o in q.get('makes',[])}
    selected_by_kind={outputs[i][0]:outputs[i][1] for i in chosen}
    def chapter_sources(kind):
        return [i for i in selected_by_kind[kind].get('inputs',[]) if i in outputs and outputs[i][0]==CG.KIND]
    av=chapter_sources(A.V_ADMISSION);au=chapter_sources(A.A.KIND)
    if A.CHAPTER_STATE in roles:
        state=chapter_sources(A.CHAPTER_STATE)
        if len(state)!=1 or state!=av or state!=au or coordinator_mode(outputs[state[0]][1])!=CG.MODE:raise ValueError('foreign exact chapter AV and state source cohort')
    elif av or au:raise ValueError('typed global state cannot accompany chapter-origin AV')
    return True
def scene_global_visual_admission_inputs(st,stages,chosen,profile=None):
    from film import scene_global_visual_admission as A
    by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};roles=[]
    # Every local visual role is a distinct current exact production stage.
    # The source-local motion/camera mode and native metric origin cannot
    # be substituted with an old global, generic or diagnostic artifact.
    from studio import chapter_scene_ordinary as COP
    chapter=any(o['kind']==A.CG.KIND and o['id'] in chosen for q in stages for o in q.get('makes',[]))
    allowed={(A.CG.KIND if chapter else A.M.KIND):(A.CG.MODE if chapter else A.M.MODE),'plan-2':COP.PLAN if chapter else A.OP.MODE,'motion':SCENE_ORDINARY_MOTION_MODES[0],'camera':SCENE_ORDINARY_MOTION_MODES[1],A.NOI.KIND:A.NOI.KIND,'rendered':'observed-render','video':'visual-video'}
    if not chapter:allowed.update({A.PROP_RENDERED:A.PROP_RENDERED,A.PROP_VIDEO:PROP_VISUAL_MODE})
    for sid in st.get('needs',[]):
        q=by[sid];mk=q.get('makes',[])
        if q.get('diagnostic') or len(mk)!=1 or mk[0]['id'] not in chosen:raise ValueError('whole-source visual admission rejects generic, draft, multi-output or guard-only source')
        k=mk[0]['kind']
        if k=='shot-plan':
            if not isinstance(q.get('run'),list) or q['run'][:2]!=['{py}','finish/shot_plan.py']:raise ValueError('exact ordinary shot compiler required')
        elif k not in allowed or coordinator_mode(q)!=allowed[k]:raise ValueError('exact ordinary source-local visual producer required')
        roles.append(k)
    if len(roles)!=len(chosen) or not A.roles(roles,profile):raise ValueError('complete exact whole-source visual role roster required')
    return True
def scene_ordinary_actor_inputs(st,stages,chosen):
    from assets import scene_ordinary_actor_binding as A
    by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};roles=[]
    expected={'plan-2':A.OP.MODE,'metric-layout':A.G.LAYOUT,'stage':A.G.STAGE,A.I.KIND:A.I.MODE,'character-sheet':'c2-sheet-approved','skeleton':'canonical-skeleton','asset-pack':'canonical-asset-pack',A.DA.ADOPT_KIND:'candidate-design-adoption',A.A.AP.FINAL:'articulation-adopt'}
    for sid in st.get('needs',[]):
        q=by[sid];mk=q.get('makes',[])
        if q.get('diagnostic') or len(mk)!=1 or mk[0]['id'] not in chosen or mk[0]['kind'] not in expected or coordinator_mode(q)!=expected[mk[0]['kind']]:raise ValueError('ordinary local actor rejects generic, draft or guard-only source package')
        roles.append(mk[0]['kind'])
    if len(roles)!=len(chosen) or not A.roles(roles):raise ValueError('exact current complete ordinary local actor package required')
    return True
def chapter_ordinary_motion_inputs(st,stages,chosen,home):
    """Additional origin-specific static fence for common ordinary motion/camera."""
    from motion import scene_ordinary_motion as A
    from studio import chapter_scene_ordinary as O
    mode=coordinator_mode(st);by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};roles={};producers={}
    for sid in st.get('needs',[]):
        q=by[sid]
        for i in stage_artifact_ids(q,home):
            if i not in chosen:continue
            if i in producers:raise ValueError('duplicate selected ordinary local native parent')
            producers[i]=q
            roles[i]=next((o['kind'] for o in q.get('makes',[]) if o['id']==i),q.get('kind'))
    if not any(k==A.CHAPTER_ACTOR or coordinator_mode(producers[i]) in O.MODES for i,k in roles.items()):return True
    expected={'plan-2':O.PLAN,'metric-layout':O.LAYOUT,'stage':O.STAGE,A.CHAPTER_ACTOR:CHAPTER_ORDINARY_ACTOR_MODE,'motion':A.MOTION,'skeleton':'canonical-skeleton','character-sheet':'c2-sheet-approved','articulation':'articulation-adopt'}
    if not A.roles(mode,roles.values()) or A.CHAPTER_ACTOR not in roles.values() or set(roles)!=set(chosen):raise ValueError('wrong complete chapter ordinary native source roles')
    for i,k in roles.items():
        q=producers[i]
        if q.get('diagnostic'):raise ValueError('draft chapter ordinary native input')
        if k=='data' and 'files' in q:continue # actual AN.motion checks exact shipped anatomical table path
        if k not in expected or coordinator_mode(q)!=expected[k]:raise ValueError('foreign-origin chapter ordinary native producer')
    return True
def chapter_ordinary_actor_inputs(st,stages,chosen):
    from assets import chapter_scene_ordinary_actor_binding as A
    by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};roles=[]
    expected={'plan-2':A.G.PLAN,'metric-layout':A.G.LAYOUT,'stage':A.G.STAGE,A.I.BIND:A.I.BIND,'character-sheet':'c2-sheet-approved','skeleton':'canonical-skeleton','asset-pack':'canonical-asset-pack',A.DA.ADOPT_KIND:'candidate-design-adoption',A.A.AP.FINAL:'articulation-adopt'}
    for sid in st.get('needs',[]):
        q=by[sid];mk=q.get('makes',[])
        if q.get('diagnostic') or len(mk)!=1 or mk[0]['id'] not in chosen or mk[0]['kind'] not in expected or coordinator_mode(q)!=expected[mk[0]['kind']]:raise ValueError('chapter ordinary actor rejects generic, foreign-origin, draft or guard-only package')
        roles.append(mk[0]['kind'])
    if len(roles)!=len(chosen) or not A.roles(roles):raise ValueError('exact current complete chapter local actor package required')
    return True
def chapter_actor_intrinsic_inputs(st,stages,chosen):
    from assets import chapter_scene_actor_intrinsic as A
    mode=coordinator_mode(st);by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};roles=[]
    expected={A.C.WORK:A.C.WORK,'character-sheet':'c2-sheet-approved','skeleton':'canonical-skeleton','asset-pack':'canonical-asset-pack',A.DA.ADOPT_KIND:'candidate-design-adoption',A.A.AP.FINAL:'articulation-adopt'} if mode==A.REVIEW else {A.REVIEW:A.REVIEW}
    for sid in st.get('needs',[]):
        q=by[sid];mk=q.get('makes',[])
        if q.get('diagnostic') or len(mk)!=1 or mk[0]['id'] not in chosen or mk[0]['kind'] not in expected or coordinator_mode(q)!=expected[mk[0]['kind']]:raise ValueError('chapter actor intrinsic rejects generic, draft or guard-only source package')
        roles.append(mk[0]['kind'])
    if len(roles)!=len(chosen) or not A.roles(mode,roles):raise ValueError('exact current complete chapter actor intrinsic package required')
    return True
def chapter_design_inputs(st,stages,chosen,home):
    from assets import chapter_scene_design_dispatch as A
    mode=coordinator_mode(st);by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};roles=[]
    for sid in st.get('needs',[]):
        q=by[sid]
        if q.get('diagnostic'):raise ValueError('chapter design cannot use draft source')
        if 'files' in q:
            k=q.get('kind');ids=stage_artifact_ids(q,home)
            if not ids or not set(ids)<=set(chosen) or k not in (A.TOOL if mode==A.REQUEST else ('panel','data')) or (mode==A.REQUEST and len(ids)!=1):raise ValueError('chapter design rejects missing/foreign original given role')
            roles.extend([k]*len(ids));continue
        mk=q.get('makes',[])
        expected=A.C.WORK if mode==A.REQUEST else A.REQUEST
        if len(mk)!=1 or mk[0]['id'] not in chosen or mk[0]['kind']!=expected or coordinator_mode(q)!=expected:raise ValueError('chapter design rejects generic/guard-only producer')
        roles.append(expected)
    if len(roles)!=len(chosen) or not A.roles(mode,roles):raise ValueError('exact chapter design selected source roles required')
    return True
def global_actor_work_inputs(st,stages,chosen):
    # Exact direct producers; scene content, source completeness and order
    # are rederived from the current non-draft metric document by the gate.
    by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};kinds=[]
    if len(st.get('needs',[]))!=len(chosen) or len(chosen)<2:raise ValueError('global actor work requires exact source metric and local view producers')
    for sid in st['needs']:
        q=by[sid];mk=q.get('makes',[])
        if len(mk)!=1 or mk[0]['id'] not in chosen or mk[0]['kind'] not in (SCENE_METRIC_WORK_MODE,SCENE_ACTOR_VIEW_WORK_MODE) or coordinator_mode(q)!=mk[0]['kind'] or bool(q.get('diagnostic'))!=(mk[0]['kind']==SCENE_ACTOR_VIEW_WORK_MODE):raise ValueError('global actor work rejects generic, wrong or guard-only source producer')
        kinds.append(mk[0]['kind'])
    if kinds.count(SCENE_METRIC_WORK_MODE)!=1 or kinds.count(SCENE_ACTOR_VIEW_WORK_MODE)!=len(chosen)-1:raise ValueError('global actor work requires one source metric and complete local view roster')
    return True
def actor_view_inputs(st,stages,chosen):
    # Structural validation in the ordinary runner, not only department
    # graph helper: exact two distinct typed, direct diagnostic producers.
    by={q['id']:q for q in stages if isinstance(q,dict) and 'id' in q};kinds=[]
    if len(st.get('needs',[]))!=2 or len(chosen)!=2:raise ValueError('actor view work requires exact direct actor drawing and camera candidates')
    for sid in st['needs']:
        q=by[sid];mk=q.get('makes',[])
        if len(mk)!=1 or mk[0]['id'] not in chosen or mk[0]['kind'] not in (SCENE_ACTOR_DRAWING_WORK_MODE,SCENE_RUNTIME_CAMERA_MODE) or coordinator_mode(q)!=mk[0]['kind'] or q.get('diagnostic') is not True:raise ValueError('actor view work rejects generic, wrong or guard-only candidate producer')
        kinds.append(mk[0]['kind'])
    if sorted(kinds)!=sorted((SCENE_ACTOR_DRAWING_WORK_MODE,SCENE_RUNTIME_CAMERA_MODE)):raise ValueError('actor view work candidate kinds must be distinct exact roles')
    return True
RASTER_WORKER='render/native_raster_worker.py'
CEL_WORKER='finish/production_cel_worker.py'
CEL_DELIVERY_WORKER='finish/production_cel_delivery.py'
NATIVE_RENDER_EVIDENCE_WORKER='render/native_render_media_worker.py'
NATIVE_RENDER_EVIDENCE_MODES=('native-render-visible-mask','native-render-amodal-job','native-render-amodal-mask','native-render-empty-plate')
CEL_OBSERVER_WORKER='finish/cel_independent_observer.py'
CEL_OBSERVER_MODES=('native-cel-picture-observation','native-cel-sequence-observation')
CEL_DELIVERY_MODES=('production-cel-raw','production-cel-delivery','production-cel-painted','production-cel-transparent')
CEL_PRIVATE_MODES=CEL_OBSERVER_MODES+CEL_DELIVERY_MODES+('returns',)
DESIGN_JOB_WORKER='assets/design_job_worker.py'
DESIGN_ART_WORKER='assets/design_dispatch.py'
FIXED_BACKEND_WORKER='render/isolated_backend.py'
FIXED_BACKEND_MODE='bloodshot-backend'
SOURCE_SHADOW_WORKER='render/source_shadow_proof.py'
SOURCE_SHADOW_MODE='source-shadow-visibility-proof'
OPTICAL_LIGHT_WORKER='render/optical_physical_light.py'
OPTICAL_LIGHT_MODE='optical-physical-light-proof'
SHADOW_REQUEST_MODE='source-shadow-visibility-request'
SHADOW_REQUEST_WORKER='render/source_shadow_request.py'
OPTICAL_LIGHT_REQUEST_MODE='optical-physical-light-request'
OPTICAL_LIGHT_REQUEST_WORKER='render/optical_light_request.py'
OPTICAL_REFERENCE_REQUEST_MODE='optical-calibrated-reference-request'
OPTICAL_REFERENCE_REQUEST_WORKER='render/optical_calibrated_reference_request.py'
OPTICAL_VIEW_REQUEST_MODE='optical-calibrated-view-request'
OPTICAL_VIEW_REQUEST_WORKER='render/optical_calibrated_view_request.py'
OPTICAL_CAMERA_REQUEST_MODE='optical-calibrated-camera-request'
OPTICAL_CAMERA_REQUEST_WORKER='render/optical_calibrated_camera_request.py'
OPTICAL_FRAME_REQUEST_MODE='production-optical-frame-attestation-request'
OPTICAL_FRAME_REQUEST_WORKER='render/optical_frame_attestation_request.py'
OPTICAL_METRIC_REQUEST_MODE='optical-metric-observation-request'
OPTICAL_METRIC_REQUEST_WORKER='render/optical_metric_request.py'
OPTICAL_CALIBRATION_WORKER='render/optical_calibrated_acquisition.py'
OPTICAL_CALIBRATION_MODES=('optical-calibrated-view-job','optical-calibrated-pose-view','optical-actor-metric-surface-reference')
OPTICAL_METRIC_WORKER='render/optical_metric_worker.py'
OPTICAL_METRIC_MODES=('environment-surface-package','environment-layer-rgba','environment-layer-measurement','environment-layer-observation','native-actor-coverage-observation','native-actor-depth-observation','native-occlusion-observation')
APPROVED_NATIVE_WORKER='motion/approved_native.py'
APPROVED_NATIVE_MODES=('approved-native-stage','approved-native-motion','approved-native-camera')
GROUND_JUMP_DIAG_WORKER='motion/grounded_jump_force_diagnostics.py'
GROUND_JUMP_DIAG_MODE='grounded-jump-force-diagnosis'
SEAT_FORCE_WORKER='motion/seat_cycle_force_work.py'
SEAT_FORCE_MODE='seat-cycle-force-work-order'
ELEVATED_FORCE_MODE='elevated-step-force-work-order'
ELEVATED_FORCE_WORKER='motion/elevated_step_force_work.py'
GROUND_TURN_FORCE_WORKER='motion/grounded_turn_force_authority.py'
GROUND_TURN_FORCE_MODES=('grounded-turn-force-diagnostic-work-order','grounded-turn-force-work-order','grounded-turn-force-source-review','grounded-turn-force-authority')
GROUND_JUMP_FORCE_WORKER='motion/grounded_jump_force.py'
GROUND_JUMP_FORCE_MODES=('grounded-jump-force-work-order','grounded-jump-force-calibration-review','grounded-jump-force-model-proof')
GROUND_JUMP_AUTH_WORKER='motion/grounded_jump_authority.py'
GROUND_JUMP_AUTH_MODES=('grounded-jump-calibration-review','grounded-jump-source-authority')
METRIC_SOURCE_WORKER='motion/layout_requirements_record.py'
METRIC_SOURCE_MODES=('metric-source-work-order','metric-source-candidate')
GENERATED_METRIC_MODE='adaptive-geometry-claims-generated'
GENERATED_METRIC_WORKER='motion/layout_input_claims.py'
APPROVED_LAYOUT_WORKER='motion/layout_approved.py'
APPROVED_LAYOUT_MODES=('adaptive-geometry-review','approved-adaptive-constraints','approved-adaptive-layout')
NATIVE_LAYOUT_AUTHOR_WORKER='world/native_layout_authoring.py'
NATIVE_LAYOUT_AUTHOR_MODES=('background-layout-authoring-request','background-layout-authoring-result')
NATIVE_ENV_INTENT_WORKER='world/native_environment_intent.py'
NATIVE_ENV_INTENT_MODES=('environment-art-intent-request','environment-art-dispatch-intent')
ENV_ART_JOBS_WORKER='world/environment_art_jobs.py'
ENV_ART_JOBS_MODES=('background-layout-adopt','environment-art-work-orders')
ENV_ART_RETURN_WORKER='world/environment_art_returns.py'
ENV_ART_RETURN_MODES=('environment-art-observation','environment-plate-materialize','environment-prop-materialize','environment-plate-catalog')
ENV_PACKAGE_WORKER='render/native_environment_package.py'
ENV_PACKAGE_MODE='native-environment-surface-package'
NATIVE_BG_WORKER='world/native_background_coverage.py'
NATIVE_BG_MODES=('native-background-requests','native-background-observation')
DESIGN_RETURN_WORKER='assets/design_returns.py'
DESIGN_ADOPTION_WORKER='assets/design_adoption.py'
COMPONENT_WORKER='assets/component_catalog.py'
DESIGN_VIEW_WORKER='assets/design_view_materialization.py'
COMPONENT_META=('component-catalog-recipe','multiview-component-catalog','approved-multiview-asset-pack')
ORIGINAL_SOURCE_WORKER='series/original_source_record.py'
CANDIDATE_WORKER='render/candidate_coordinator.py'
MUX_WORKER='film/mux_coordinator.py'
SOUND_WORKER='finish/sound_coordinator.py'
LOCAL_SFX_WORKER='finish/local_sfx_mix.py'
DUCK_WORKER='finish/local_sfx_ducking.py'
DUCK_MODE='local-sfx-duck-intent'
REVIEWED_SOUND_WORKER='finish/reviewed_sound.py'
SOUND_CREDIT_WORKER='finish/sound_delivery_credit.py'
RECURRING_STATE_WORKER='studio/recurring_state_work_record.py'
RECURRING_STATE_MODE='recurring-source-state-work'
PANEL_STATE_WORKER='studio/panel_state_work_record.py'
PANEL_STATE_MODE='chapter-panel-state-work'
POPULATION_WORKER='studio/population_work_record.py'
POPULATION_MODE='source-population-work-order'
NORMALIZATION_WORKER='studio/source_normalization.py'
NORMALIZATION_MODES=('normalize-source','normalize-reading','compile-plan','reader-work-orders')
SERIES_RESEARCH_WORKER='series/research_record.py'
READER_PROTOCOL_WORKER='studio/reader_commit_reveal.py'
READER_PROTOCOL_MODES=('reader-commitment-set','reader-reveal-set','reader-reveal-register','reader-reveal-comparison')
APPROVED_CHAPTER_COVERAGE_WORKER='series/approved_chapter_coverage.py'
APPROVED_CHAPTER_COVERAGE_MODE='approved-chapter-coverage'
SOURCE_INTEGRITY_WORKER='series/source_integrity.py'
SOURCE_INTEGRITY_MODE='chapter-source-integrity'
SERIES_RESEARCH_MODE='series-research'
SERIES_CONTINUITY_MODE='series-research-continuity'
RENDERER_ADVICE_MODE='renderer-profile-recommendation'
RENDERER_ADVICE_WORKER='studio/renderer_profile_advice.py'
DEPARTMENT_ROSTER_MODE='department-work-roster'
DEPARTMENT_ROSTER_WORKER='studio/department_work_roster_record.py'
TYPED_STORY_SCENE_MODE='typed-story-scene-assembly'
TYPED_STORY_SCENE_WORKER='plan/story_scene_record.py'
TYPED_STORY_JOBS_MODE='typed-story-scene-jobs'
TYPED_STORY_JOBS_WORKER='plan/story_scene_jobs_record.py'
TYPED_STORY_JOIN_MODE='typed-story-scene-join'
TYPED_STORY_JOIN_WORKER='plan/story_scene_join_record.py'
TYPED_STORY_SOUND_MODE='typed-story-scene-sound-work'
TYPED_STORY_SOUND_WORKER='finish/source_scene_sound_record.py'
SCENE_NARRATION_MODE='scene-narration-review-requirements'
SCENE_NARRATION_WORKER='narration/scene_narration_record.py'
SCENE_NARRATION_PRE_NATIVE_MODE='scene-narration-pre-native-requirements'
SCENE_NARRATION_PRE_NATIVE_WORKER='narration/scene_narration_pre_native.py'
SCENE_NARRATION_REVIEW_MODE='scene-narration-reviewed-global'
SCENE_NARRATION_REVIEW_WORKER='narration/scene_narration_review.py'
SCENE_LOCAL_NARRATION_MODE='scene-local-narration-timing'
SCENE_LOCAL_NARRATION_WORKER='narration/scene_local_timing.py'
TYPED_STORY_NATIVE_MODE='typed-story-native-candidate'
TYPED_STORY_NATIVE_WORKER='plan/story_scene_native_candidate.py'
TYPED_STORY_ASSET_MODE='typed-story-scene-asset-binding'
TYPED_STORY_ASSET_WORKER='plan/story_scene_asset_binding.py'
CHAPTER_RUNTIME_MODES=('chapter-scene-runtime-plan-review','approved-chapter-scene-runtime-plan','approved-chapter-scene-runtime-stage');CHAPTER_RUNTIME_WORKER='motion/chapter_scene_runtime.py'
CHAPTER_ORDINARY_MODES=('approved-chapter-scene-ordinary-plan','approved-chapter-scene-ordinary-layout','approved-chapter-scene-ordinary-stage');CHAPTER_ORDINARY_WORKER='studio/chapter_scene_ordinary.py'
CHAPTER_LOCAL_METRIC_MODES=('chapter-scene-local-metric-review','approved-chapter-scene-local-metric-return');CHAPTER_LOCAL_METRIC_WORKER='motion/chapter_scene_local_metric.py'
CHAPTER_INTRINSIC_METRIC_MODE='chapter-scene-local-metric-work-orders';CHAPTER_INTRINSIC_METRIC_WORKER='plan/chapter_scene_intrinsic_metric_work.py'
CHAPTER_ENV_INTRINSIC_MODES=('chapter-environment-documentary-review','approved-chapter-environment-documentary-binding');CHAPTER_ENV_INTRINSIC_WORKER='world/chapter_environment_intrinsic.py'
CHAPTER_PROP_INTRINSIC_MODES=('chapter-scene-prop-geometry-review','approved-chapter-scene-prop-intrinsic-binding');CHAPTER_PROP_INTRINSIC_WORKER='world/chapter_scene_prop_intrinsic.py'
CHAPTER_ACTOR_INTRINSIC_MODES=('chapter-scene-actor-intrinsic-review','approved-chapter-scene-actor-intrinsic-binding');CHAPTER_ACTOR_INTRINSIC_WORKER='assets/chapter_scene_actor_intrinsic.py'
CHAPTER_DESIGN_MODES=('chapter-scene-design-dispatch-request','chapter-scene-design-art-jobs');CHAPTER_DESIGN_WORKER='assets/chapter_scene_design_dispatch.py'
CHAPTER_ENVIRONMENT_MODE='chapter-local-environment-work';CHAPTER_ENVIRONMENT_WORKER='world/chapter_environment_scope.py'
SOURCE_WEATHER_WORK_MODE='source-weather-work-orders';SOURCE_WEATHER_WORKER='world/source_weather_work.py'
CHAPTER_LOCAL_SCOPE_MODE='chapter-local-metric-scope';CHAPTER_LOCAL_SCOPE_WORKER='plan/chapter_scene_metric_scope.py'
CHAPTER_SCENE_ASSET_MODES=('chapter-scene-asset-source-authority','chapter-scene-design-work-orders');CHAPTER_SCENE_ASSET_WORKER='series/chapter_scene_asset_source.py'
TYPED_SCENE_SOURCE_MODES=('typed-scene-asset-source-authority','typed-scene-design-work-orders')
TYPED_SCENE_SOURCE_WORKER='series/scene_asset_source.py'
TYPED_SCENE_PROP_MODES=('typed-scene-prop-geometry-review','approved-typed-scene-prop-intrinsic-binding')
TYPED_SCENE_PROP_WORKER='world/scene_prop_intrinsic.py'
SCENE_ACTOR_INTRINSIC_MODE='approved-typed-scene-actor-intrinsic-binding';SCENE_ACTOR_INTRINSIC_WORKER='assets/scene_actor_intrinsic.py'
SCENE_GLOBAL_PHYSICAL_WORK_MODE='typed-story-global-physical-work-roster'
SCENE_GLOBAL_PHYSICAL_WORK_WORKER='motion/scene_global_physical_work.py'
SCENE_GLOBAL_ACTOR_WORK_MODE='typed-scene-global-actor-work-roster';SCENE_GLOBAL_ACTOR_WORK_WORKER='assets/scene_actor_global_work.py'
SCENE_ACTOR_VIEW_WORK_MODE='typed-scene-runtime-actor-view-work';SCENE_ACTOR_VIEW_WORK_WORKER='assets/scene_actor_view_work.py'
SCENE_ACTOR_DRAWING_WORK_MODE='typed-scene-runtime-actor-drawing-work';SCENE_ACTOR_DRAWING_WORK_WORKER='assets/scene_actor_drawing_work.py'
SCENE_RUNTIME_CAMERA_MODE='typed-scene-runtime-camera-world-candidate'
SCENE_RUNTIME_CAMERA_WORKER='motion/scene_runtime_camera.py'
SCENE_RUNTIME_ACOUSTIC_WORK_MODE='typed-scene-runtime-acoustic-work'
SCENE_RUNTIME_ACOUSTIC_WORK_WORKER='finish/scene_runtime_acoustic_work.py'
SCENE_RUNTIME_SOUND_ROSTER_MODE='typed-scene-runtime-sound-roster'
SCENE_RUNTIME_SOUND_ROSTER_WORKER='finish/scene_runtime_sound_roster.py'
GLOBAL_NARRATOR_MODES=('approved-global-narrator-request','approved-global-original-narrator')
GLOBAL_NARRATOR_WORKER='narration/global_narrator_production.py'
CHAPTER_LOCAL_AUDIO_INTENT_MODE='approved-chapter-local-audio-intent'
CHAPTER_LOCAL_AUDIO_INTENT_WORKER='finish/chapter_local_audio_intent.py'
CHAPTER_LOCAL_AUDIO_WORK_MODE='chapter-local-audio-work'
CHAPTER_LOCAL_AUDIO_WORK_WORKER='finish/chapter_local_audio_work.py'
CHAPTER_GLOBAL_AUDIO_WORK_MODE='chapter-global-audio-work'
CHAPTER_GLOBAL_AUDIO_WORK_WORKER='finish/chapter_global_audio_work.py'
CHAPTER_NARRATOR_MODES=('chapter-scene-narration-timing-request','approved-chapter-scene-narration-timing')
CHAPTER_NARRATOR_WORKER='narration/chapter_scene_narration_record.py'
CHAPTER_SCENE_COMPLETION_MODE='approved-chapter-scene-completion'
CHAPTER_SCENE_COMPLETION_WORKER='studio/chapter_scene_completion.py'
CHAPTER_GLOBAL_STATE_MODE='approved-chapter-global-state-admission'
CHAPTER_GLOBAL_STATE_WORKER='world/chapter_global_state_admission.py'
CHAPTER_GLOBAL_SOURCE_MODE='approved-chapter-global-source-scope'
CHAPTER_GLOBAL_SOURCE_WORKER='studio/chapter_global_source_scope.py'
GLOBAL_STATE_ADMISSION_MODE='approved-scene-global-state-admission'
GLOBAL_STATE_ADMISSION_WORKER='world/scene_global_state_admission.py'
GLOBAL_AUDIO_ADMISSION_MODE='approved-scene-global-audio-admission'
GLOBAL_AUDIO_ADMISSION_WORKER='finish/scene_global_audio_production.py'
GLOBAL_AUDIO_MIX_MODES=('approved-scene-global-audio-pcm','approved-scene-global-audio-master')
GLOBAL_AUDIO_MIX_WORKER='finish/scene_global_audio_mix.py'
GLOBAL_VISUAL_MODES=('scene-global-visual-clip','approved-scene-global-visual-master','approved-scene-global-visual-review');GLOBAL_VISUAL_WORKER='film/scene_global_visual_master.py';GLOBAL_VISUAL_REVIEW_WORKER='film/scene_global_visual_review.py'
GLOBAL_MUX_MODES=('approved-scene-global-mux-admission','approved-scene-global-mux-output','approved-scene-global-mux-decoded')
GLOBAL_FINAL_PLAYBACK_MODES=('approved-scene-global-final-playback-review','approved-scene-global-final-playback-complete');GLOBAL_FINAL_PLAYBACK_WORKER='film/scene_global_final_review.py'
GLOBAL_MUX_WORKER='film/scene_global_mux.py'
SCENE_GLOBAL_VISUAL_ADMISSION_MODE='approved-scene-global-visual-admission';SCENE_GLOBAL_VISUAL_ADMISSION_WORKER='film/scene_global_visual_admission.py'
SCENE_GLOBAL_AUDIO_ASSEMBLY_MODE='typed-scene-global-audio-assembly'
SCENE_GLOBAL_AUDIO_ASSEMBLY_WORKER='finish/scene_global_audio_assembly.py'
SCENE_LOCAL_EFFECTS_MASTER_MODE='approved-scene-local-effects-master'
SCENE_LOCAL_EFFECTS_MASTER_WORKER='finish/scene_local_effects_master.py'
SCENE_LOCAL_AUDIO_INTENT_MODE='approved-scene-local-audio-intent'
SCENE_LOCAL_AUDIO_INTENT_WORKER='finish/scene_local_audio_intent.py'
SCENE_RUNTIME_SOUND_MODE='typed-scene-runtime-sound-work'
SCENE_RUNTIME_SOUND_WORKER='finish/scene_runtime_sound.py'
SCENE_DEPARTMENT_JOIN_MODE='typed-scene-runtime-department-join'
SCENE_DEPARTMENT_JOIN_WORKER='studio/scene_department_join.py'
SCENE_RUNTIME_CALIBRATION_MODE='typed-scene-runtime-physical-calibration-candidate'
SCENE_RUNTIME_CALIBRATION_WORKER='motion/scene_runtime_physical_intake.py'
SCENE_RUNTIME_PHYSICAL_MODE='typed-scene-runtime-physical-work-order'
SCENE_RUNTIME_PHYSICAL_WORKER='motion/scene_runtime_physical_work.py'
SCENE_RUNTIME_MOTION_MODE='typed-scene-runtime-motion-candidate'
SCENE_RUNTIME_MOTION_WORKER='motion/scene_runtime_motion.py'
SCENE_ENVIRONMENT_MODE='typed-scene-local-environment-input'
SCENE_ENVIRONMENT_WORKER='world/scene_environment_input.py'
SCENE_ENVIRONMENT_VIEW_MODE='typed-scene-local-environment-view-work'
SCENE_ENVIRONMENT_VIEW_WORKER='world/scene_environment_views.py'
CHAPTER_ORDINARY_ACTOR_MODE='approved-chapter-scene-ordinary-actor-binding';CHAPTER_ORDINARY_ACTOR_WORKER='assets/chapter_scene_ordinary_actor_binding.py'
SCENE_ORDINARY_ACTOR_MODE='approved-scene-ordinary-actor-binding';SCENE_ORDINARY_ACTOR_WORKER='assets/scene_ordinary_actor_binding.py'
SCENE_ORDINARY_MOTION_MODES=('approved-scene-ordinary-motion','approved-scene-ordinary-camera')
SCENE_ORDINARY_MOTION_WORKER='motion/scene_ordinary_motion.py'
SCENE_ORDINARY_GEOMETRY_MODES=('approved-scene-ordinary-layout','approved-scene-ordinary-stage')
SCENE_ORDINARY_GEOMETRY_WORKER='motion/scene_ordinary_geometry.py'
SCENE_ORDINARY_PLAN_MODE='approved-scene-ordinary-plan'
SCENE_ORDINARY_PLAN_WORKER='studio/scene_ordinary_plan.py'
SCENE_FINISHING_WORK_MODE='typed-scene-local-finishing-work'
SCENE_FINISHING_WORK_WORKER='finish/scene_finishing_work.py'
SCENE_GLOBAL_DEPARTMENT_JOIN_MODE='typed-scene-global-department-join'
SCENE_GLOBAL_DEPARTMENT_JOIN_WORKER='studio/scene_global_department_join.py'
SCENE_ENVIRONMENT_ROSTER_MODE='typed-scene-local-environment-roster'
SCENE_ENVIRONMENT_ROSTER_WORKER='world/scene_environment_roster.py'
SCENE_RUNTIME_MODES=('typed-scene-runtime-plan-review','approved-typed-scene-runtime-plan','approved-typed-scene-runtime-stage')
SCENE_RUNTIME_WORKER='motion/scene_runtime.py'
SCENE_LOCAL_METRIC_MODES=('typed-scene-local-metric-review','approved-typed-scene-local-metric-return')
SCENE_LOCAL_METRIC_WORKER='motion/scene_local_metric.py'
SCENE_PERFORMANCE_WORK_MODE='typed-scene-performance-asset-work-orders';SCENE_PERFORMANCE_WORKER='assets/scene_performance_work.py'
PERFORMANCE_REFERENCE_MODES=('performance-reference-request','performance-reference-art-jobs','performance-reference-observation','approved-performance-reference','performance-reference-reuse')
PERFORMANCE_REFERENCE_WORKER='assets/performance_reference_assets.py'
SCENE_METRIC_WORK_MODE='typed-scene-local-metric-work-orders'
SCENE_METRIC_WORKER='plan/scene_metric_work.py'
TYPED_SCENE_INTRINSIC_MODE='approved-typed-scene-intrinsic-asset-binding'
TYPED_SCENE_INTRINSIC_WORKER='plan/scene_intrinsic_binding.py'
PROVIDER_REQUEST_MODE='provider-request'
PROVIDER_POSITION_MODE='provider-position'
PROVIDER_PREFLIGHT_MODE='provider-preflight'
PROVIDER_READINESS_MODE='provider-readiness-stage'
PROVIDER_ELIGIBILITY_MODE='provider-eligibility'
PROVIDER_START_MODE='provider-start'
PROVIDER_TERMINAL_MODE='provider-terminal-stage'
PROVIDER_SETTLEMENT_MODE='provider-settlement-stage'
PROVIDER_ATTEST_MODE='provider-attestation'
PROVIDER_TOOL_MODE='provider-tool-validation'
PROVIDER_REQUEST_WORKER='studio/provider_request_stage.py'
PROVIDER_POSITION_WORKER='studio/provider_position.py'
PROVIDER_PREFLIGHT_WORKER='studio/provider_preflight_stage.py'
PROVIDER_READINESS_WORKER='studio/provider_readiness_stage.py'
PROVIDER_ELIGIBILITY_WORKER='finish/art_execution.py'
PROVIDER_START_WORKER='studio/art_executor_runtime.py'
PROVIDER_TERMINAL_WORKER='studio/provider_terminal_stage.py'
PROVIDER_SETTLEMENT_WORKER='studio/provider_settlement_stage.py'
PROVIDER_ATTEST_WORKER='studio/provider_attestation.py'
PROVIDER_TOOL_WORKER='studio/provider_tool_validation.py'
ORIGINAL_INTENT_MODE='original-design-intent';ORIGINAL_INTENT_WORKER='assets/original_design_intent_worker.py'
SCENE_DESIGN_INTENT_MODE='typed-scene-original-design-intent';SCENE_DESIGN_INTENT_WORKER='assets/scene_design_intent_worker.py'
BACKGROUND_SEED_MODE='background-layout-seed'
BACKGROUND_SEED_WORKER='world/environment_layout_seed.py'
FINITE_FRACTURE_MODE='finite-fracture-candidate'
FINITE_FRACTURE_WORKER='world/finite_fracture.py'
ENV_REUSE_WORKER='assets/environment_reuse_catalog.py'
ENV_REUSE_MODES=('historical-environment-source-proof','historical-environment-candidate','historical-environment-readoption')
NATIVE_TURN_AUTHORITY_WORKER='motion/native_turn_authority.py'
NATIVE_TURN_AUTHORITY_MODE='native-turn-source-authority'
NARRATOR_BODY_WORKER='motion/narrator_disposition.py'
NARRATOR_BODY_MODE='narrator-disposition'
NARRATOR_BODY_CANDIDATE='narrator-body-review'
NARRATION_WORKER='narration/reviewed_coordinator.py'
NARRATION_MODES=('narration-set','reviewed-narration-timing','reviewed-narration-plan')
DEPTH_RANK_WORKER='render/depth_rank_worker.py'
RANK_MODES=('depth-rank-raster','depth-rank-ledger')
RANK_PROVIDER_MODE='rank-provider'
ENVIRONMENT_WORKER='render/environment_frame_plan.py'
ENVIRONMENT_MODES=('environment-frame-plan','environment-light-design')
SUPPLIED_FRAME_PROOF='supplied-background-frame-proof'
SUPPLIED_FRAME_PROOF_WORKER='world/supplied_background_frame_proof.py'
SUPPLIED_PROJECTION_REQUEST='supplied-background-projection-request'
SUPPLIED_PROJECTION_MEDIA=('supplied-background-projection-candidate','supplied-background-projection-observation')
SUPPLIED_PROJECTION_WORKER='world/supplied_background_projection.py'
SUPPLIED_PROJECTION_PLATE='supplied-background-projected-plate-materialize'
SUPPLIED_BACKGROUND_REQUEST_MODE='supplied-background-adoption-request'
SUPPLIED_BACKGROUND_WORKER='world/supplied_background_adoption.py'
SUPPLIED_BACKGROUND_MEDIA_MODES=('supplied-background-source-observation','supplied-background-adoption')
SUPPLIED_BACKGROUND_PLATE_MODE='supplied-background-plate-materialize'
SUPPLIED_BACKGROUND_SOURCE='supplied-background-source'
NATIVE_LIGHT_MODE='environment-light-authoring-request'
NATIVE_LIGHT_WORKER='render/native_light_authoring.py'
ENV_RANK_WORKER='render/environment_rank_layers.py'
ENV_RANK_MODE='environment-rank-layer-plan'
ACTOR_SHADOW_WORKER='render/actor_shadow.py'
ACTOR_SHADOW_MODE='actor-shadow-geometry'
EFFECT_WORKER='finish/native_effect_work.py'
EFFECT_WORK_MODE='native-effect-work'
PRECIP_WORKER='world/precipitation_coordinator.py'
PRECIP_MODES=('precipitation-authoring','precipitation-spec','precipitation-tracks','precipitation-exposure')
EFFECT_GEOMETRY_WORKER='finish/native_effect_geometry.py'
EFFECT_GEOMETRY_MODES=('native-effect-style','native-effect-geometry')
ENV_RANK_CONSUMER='render/environment_rank_consumer.py'
ENV_RANK_MEDIA=('environment-rank-raster','environment-rank-ledger')
OPTICAL_RECIPE_WORKER='render/native_optical_recipe.py'
OPTICAL_RECIPE_MODE='native-optical-recipe'
OPTICAL_PROOF_WORKER='render/native_optical_proof.py'
OPTICAL_PROOF_MODES=('native-optical-style-proof','native-optical-receiver-proof')
OPTICAL_RASTER_WORKER='render/native_optical_consumer.py'
OPTICAL_RASTER_MODE='native-optical-raster'
OPTICAL_SUCCESSOR_WORKER='render/optical_successor.py'
OPTICAL_CANDIDATE_WORKER='render/optical_candidate.py'
OPTICAL_QUALIFICATION_WORKER='render/optical_qualification.py'
OPTICAL_PRODUCTION_WORKER='render/optical_production.py'
OPTICAL_REVIEW_WORKER='render/optical_review.py'
OPTICAL_PARTS_WORKER='render/optical_parts.py'
OPTICAL_PARTS_MODES=('production-optical-observed-mask','production-optical-part-observation','production-optical-empty-plate','production-optical-visual-video')
OPTICAL_MASTER_WORKER='film/optical_master.py'
OPTICAL_MASTER_MODES=('production-optical-master-intent','optical-master')
OPTICAL_REVIEW_MODES=('production-optical-independent-review','production-optical-mux-admission')
OPTICAL_PRODUCTION_MODES=('production-optical-source-frame','production-optical-source-proof','production-optical-render-execution')
OPTICAL_QUALIFICATION_MODE='production-optical-qualification'
OPTICAL_SUCCESSOR_MODES=('native-optical-pixel-review','optical-successor-provider','optical-candidate')
PRIVATE_SOURCE_READ_MODES=ENV_RANK_MEDIA+(OPTICAL_RECIPE_MODE,OPTICAL_RASTER_MODE)+OPTICAL_PROOF_MODES+OPTICAL_SUCCESSOR_MODES
C2_PACKAGE_WORKER='assets/c2_package.py'
TYPED_DIRECTIVE_MODE='typed-directive-review-intake'
TYPED_DIRECTIVE_WORKER='studio/typed_directive_intake.py'
TYPED_AIR_MODE='typed-air-review-intake'
TYPED_AIR_WORKER='studio/typed_air_intake.py'
TYPED_PROP_MODE='typed-prop-review-intake'
TYPED_PROP_WORKER='studio/typed_prop_intake.py'
TYPED_CONTINUITY_MODE='typed-continuity-review-intake'
TYPED_CONTINUITY_WORKER='studio/typed_continuity_intake.py'
TYPED_POSE_INTAKE_MODE='typed-pose-amodal-intake'
TYPED_POSE_INTAKE_WORKER='studio/typed_pose_intake.py'
AMODAL_INTAKE_WORKER='assets/articulation_amodal_intake.py'
AMODAL_INTAKE_MODES=('articulation-independent-amodal-source','articulation-pose-amodal-mask')
AMODAL_PACKET='articulation-amodal-review-packet'
POSE_ACQUISITION_WORKER='assets/articulation_acquisition.py'
POSE_ACQUISITION_MODES=('articulation-observer-acquisition','articulation-pose-visible-mask','articulation-observer-response-source')
POSE_OBSERVER_WORKER='assets/articulation_observer.py'
POSE_OBSERVER_MODES=('articulation-observer-job','articulation-observer-return','articulation-amodal-proof','articulation-pose-observation')
POSE_RASTER_WORKER='assets/articulation_raster.py'
POSE_RASTER_META=('articulation-component-calibration','articulation-pose-raster-plan')
POSE_RASTER_MEDIA=('articulation-pose-layer','articulation-pose-picture','articulation-renderer-mask')
POSE_RASTER_MODES=POSE_RASTER_META+POSE_RASTER_MEDIA
ARTICULATION_WORKER='assets/articulation_pipeline.py'
ARTICULATION_MODES=('articulation-assembly-jobs','articulation-pose-evidence','articulation-adopt')
VISUAL_VIDEO_WORKER='film/visual_video.py'
OBSERVED_RENDER_WORKER='render/observed_render.py'
VISUAL_FINISH_MODES=('visual-video','observed-render')
ORDINARY_AUX_WORKER='render/ordinary_auxiliary.py'
ORDINARY_AUX_MODES=('ordinary-auxiliary-recipe','ordinary-auxiliary-paint')
MOUTH_FRAME_WORKER='finish/mouth_frame_proof.py'
MOUTH_COVER_WORKER='finish/mouth_coverage.py'
MOUTH_SOURCE_WORKER='finish/mouth_source_requirements.py'
MOUTH_CAL_WORKER='finish/mouth_calibration.py'
MOUTH_MODES=('speech-mouth-frame-proof','speech-mouth-coverage','mouth-source-requirements','mouth-component-calibration')
NATIVE_OBS_WORKER='render/native_render_acquisition.py'
NATIVE_OBS_MODES=('native-render-visible-acquisition','native-render-frame-observation')
PREVIEW_VISUAL_WORKER='motion/preview_visual.py'
PREVIEW_VISUAL_MODES=('native-preview-visual-job','native-preview-visual-observation','native-preview-visual-judgement')
PREVIEW_EXEC_WORKER='motion/preview_execution.py'
PREVIEW_EXEC_MODES=('native-preview-render-execution','native-preview-rgba','native-preview-label-map','native-preview-depth-map','native-preview-joint-readback')
PREVIEW_TECH_WORKER='motion/preview_technical.py'
PREVIEW_TECH_MODES=('native-preview-technical-plan','native-preview-alignment','native-preview-acceptance')
PREVIEW_TECH_MEDIA=('native-preview-alignment',)
NATIVE_GUIDE_WORKER='finish/native_guide_worker.py'
NATIVE_GUIDE_MODE='native-guide-record'
GENERATED_OBSERVATION_WORKER='assets/generated_design_observation.py'
GENERATED_OBSERVATION_MODES=('generated-character-design-observation','generated-component-art-observation')
GENERATED_PRIVATE_MODES=GENERATED_OBSERVATION_MODES+('character-sheet-recipe','component-catalog-recipe')
HISTORICAL_OBSERVATION_WORKER='assets/historical_character_observation.py'
HISTORICAL_OBSERVATION_MODES=('historical-current-component-geometry','historical-character-asset-observation','historical-character-c2-observation','historical-character-c3-observation','historical-character-c2-recipe','historical-character-c3-recipe')
HISTORICAL_READOPT_WORKER='assets/historical_character_readoption.py'
HISTORICAL_READOPT_MODE='historical-character-readoption-jobs'
HISTORICAL_CHAR_WORKER='assets/historical_character_archive.py'
HISTORICAL_CHAR_MODES=('historical-character-archive','historical-character-asset-candidate')
NATIVE_GUIDE_NUMERICAL='native-guide-numerical-record'
NATIVE_GUIDE_MODES=(NATIVE_GUIDE_MODE,NATIVE_GUIDE_NUMERICAL)
CHAR_REUSE_WORKER='assets/native_character_reuse.py'
CHAR_REUSE_MODE='native-character-reuse-proof'
RIG_SUCCESSOR_WORKER='assets/rig_successors.py'
RIG_SUCCESSOR_MODES=('canonical-skeleton','articulation-work-orders','canonical-asset-catalog','canonical-asset-pack')
C2_METADATA_WORKER='assets/c2_metadata.py'
C2_METADATA_MODES=('c2-design-draft','c2-design-set','c2-model-sheet','c2-sheet-unsigned','c2-sheet-signature','c2-sheet-approved')
LOCAL_PACKAGE_WORKER='finish/local_sfx_package.py'
PERFORMANCE_WORKER='finish/performance_record.py'
CONTINUITY_WORKER='world/continuity_record.py'
APPROVED_CONTINUITY_COMPILE_WORKER='world/approved_continuity_compile.py'
APPROVED_CONTINUITY_COMPILE_MODE='approved-continuity-compile'
APPROVED_WORLD_WORKER='world/approved_world_compile.py'
APPROVED_WORLD_MODES=('approved-actor-state-plan','approved-air-roster','approved-air-spec','approved-world-compile')
APPROVED_WIND_WORKER='world/approved_wind.py'
APPROVED_WIND_MODES=('approved-wind-source','approved-wind-contract','approved-wind-pin','approved-wind-field')
STATE_JOIN_WORKER='world/approved_native_state_join.py'
STATE_JOIN_MODE='approved-native-state-join'
NATIVE_APERTURE_WORKER='world/native_aperture.py'
NATIVE_APERTURE_MODES=('aperture-kinematic-review','aperture-source-authority','native-aperture-state')
APERTURE_BRIDGE_WORKER='motion/aperture_joint_bridge.py'
APERTURE_BRIDGE_MODE='aperture-joint-bridge-candidate'
APERTURE_READY_WORKER='motion/aperture_ready_arm.py'
APERTURE_READY_MODE='aperture-ready-arm-candidate'
APERTURE_STANCE_WORKER='motion/aperture_stance.py'
APERTURE_STANCE_MODE='aperture-stance-candidate'
COUPLED_APERTURE_WORKER='motion/coupled_aperture.py'
COUPLED_APERTURE_MODE='coupled-aperture-candidate'
APERTURE_ADAPTER_WORKER='motion/aperture_adapter.py'
APERTURE_ADAPTER_MODE='aperture-motion-candidate'
APERTURE_WORKER='world/aperture_work.py'
APERTURE_MODE='aperture-work'
PRECIP_RETENTION_WORKER='world/precipitation_retention.py'
PRECIP_RETENTION_MODE='precipitation-retention-model'
QUAL_PRECIP_WORKER='finish/qualified_precipitation_work.py'
QUAL_PRECIP_MODE='qualified-precipitation-work'
PRECIP_MODEL_WORKER='world/precipitation_model_qualification.py'
PRECIP_MODEL_MODES=('precipitation-model-request','precipitation-model-qualification')
AIR_MODEL_WORKER='world/air_model_qualification.py'
AIR_MODEL_MODES=('air-model-calibration-request','air-model-calibration')
NATIVE_WSP_WORKER='world/source_proof.py'
NATIVE_WSP_MODE='world-source-evidence-adopt'
APPROVED_DIRECTIVES_WORKER='world/approved_world_directives.py'
APPROVED_DIRECTIVES_MODE='approved-world-directives'
PROP_RENDER_WORKER='render/prop_render_work.py'
PROP_RENDER_MODE='prop-render-work'
SOURCE_PERFORMANCE_WORKER='motion/source_performance.py'
SOURCE_PERFORMANCE_MODES=('source-performance-requirements','source-performance-treatment')
SOURCE_REACTION_MODE='source-reaction-scope'
SOURCE_REACTION_WORKER='world/source_reaction_scope.py'
ACTOR_PERCEPTION_WORKER='world/actor_perception.py'
ACTOR_PERCEPTION_MODE='actor-perception-envelope'
FINITE_OCCLUSION_WORKER='world/finite_occlusion.py'
FINITE_OCCLUSION_MODE='finite-world-occlusion-candidate'
WORLD_GEOMETRY_ROLE_MODE='world-geometry-role-candidate'
WORLD_GEOMETRY_ROLE_WORKER='world/geometry_roles.py'
PROP_PLAYBACK_WORKER='film/ordinary_prop_playback.py'
PROP_PLAYBACK_MODES=('ordinary-prop-playback-jobs','ordinary-prop-playback-review','ordinary-prop-owner-review-work-order')
PROP_MASTER_WORKER='film/ordinary_prop_master.py'
PROP_MASTER_MODES=('ordinary-prop-master-intent','ordinary-prop-mixed-master','ordinary-prop-master-decoded')
PROP_VISUAL_STORY_WORKER='render/ordinary_prop_visual_story_review.py'
PROP_VISUAL_STORY_MODES=('ordinary-prop-visual-story-jobs','ordinary-prop-visual-story-review')
PROP_ACTOR_SEMANTICS_WORKER='render/ordinary_prop_actor_semantics.py'
PROP_ACTOR_SEMANTICS_MODES=('ordinary-prop-actor-frame-semantics','ordinary-prop-actor-sequence-semantics')
PROP_SCENE_MEDIA_WORKER='render/ordinary_prop_scene_media.py'
PROP_SCENE_MEDIA_MODES=('ordinary-prop-scene-visible-mask','ordinary-prop-scene-amodal-job','ordinary-prop-scene-amodal-mask','ordinary-prop-scene-empty-plate')
PROP_SCENE_WORKER='render/ordinary_prop_scene_bridge.py'
PROP_SCENE_MODES=('ordinary-prop-scene-frame-acquisition','ordinary-prop-scene-frame-proof','ordinary-prop-rendered')
PROP_VISUAL_WORKER='film/ordinary_prop_visual_video.py'
PROP_VISUAL_MODE='ordinary-prop-visual-video'
NATIVE_OBLIGATION_WORKER='studio/native_obligation_intent.py'
NATIVE_OBLIGATION_MODE='native-obligation-intent'
NATIVE_PROP_FORCE_WORKER='world/native_prop_contact_force.py'
NATIVE_PROP_FORCE_MODE='native-prop-contact-force-proof'
ORDINARY_PROP_AMODAL_WORKER='render/ordinary_prop_amodal.py'
ORDINARY_PROP_AMODAL_MODES=('ordinary-prop-amodal-job','ordinary-prop-amodal-acquisition','ordinary-prop-amodal-proof','ordinary-prop-amodal-complete')
ORDINARY_PROP_PROOF_WORKER='render/ordinary_prop_proof.py'
ORDINARY_PROP_RUNTIME_WORKER='render/ordinary_prop_runtime.py'
ORDINARY_PROP_PROOF_MODES=('ordinary-prop-scene','ordinary-prop-render-readback')
ORDINARY_PROP_RUNTIME_MODES=('ordinary-prop-backend','ordinary-prop-render-candidate')
ORDINARY_PROP_RASTER_WORKER='render/ordinary_prop_raster.py'
ORDINARY_PROP_LEDGER_WORKER='render/ordinary_prop_ledger.py'
ORDINARY_PROP_RASTER_MODE='ordinary-prop-raster'
ORDINARY_PROP_LEDGER_MODE='ordinary-prop-ledger'
PROP_RASTER_REQUEST_WORKER='render/prop_raster_requests.py'
PROP_RASTER_REQUEST_MODE='prop-raster-request-set'
PROP_LAYER_WORKER='render/prop_layer_scope.py'
PROP_LAYER_MODE='prop-layer-scope'
CHAPTER_SCENE_WORKER='plan/chapter_scene_record.py'
CHAPTER_NATIVE_WORKER='plan/chapter_native_record.py'
CHAPTER_WORLD_WORKER='world/chapter_scene_world_record.py'
CHAPTER_WORLD_MODES=('chapter-native-scene-world','chapter-native-episode-world')
CHAPTER_NATIVE_MODES=('chapter-native-schedule','chapter-native-local-plan','chapter-native-scene-bundle','chapter-native-placement')
CHAPTER_COVERAGE_WORKER='series/chapter_coverage_record.py'
CHAPTER_COVERAGE_MODE='chapter-coverage'
CHAPTER_SCENE_MODES=('chapter-current-source-replay','chapter-scene-source-plan','chapter-scene-assembly')
CONTINUITY_APPROVED_MODES=('source-continuity-requirements','approved-source-continuity','approved-continuity-authoring',APPROVED_CONTINUITY_COMPILE_MODE)
CONTINUITY_MODES=CONTINUITY_APPROVED_MODES+('source-continuity','continuity-compile','continuity-authoring','continuity-directives','native-continuity-proof')
PERFORMANCE_MODES=('performance-exposure','performance-work-orders','speech-performance','speech-mouth-work')
DESIGN_MEDIA=('design-art-return-bytes','design-art-raw')
DESIGN_METADATA=('design-candidate-batch','design-candidate-pack')
DESIGN_ADOPTION=('character-sheet-recipe','candidate-design-adoption')
SEMANTIC_REVIEW_WORKER='film/semantic_jobs_record.py'
SEMANTIC_REVIEW_MODE='semantic-review-job-set'
OPTICAL_MOUTH_WORKER='finish/optical_mouth.py'
OPTICAL_MOUTH_MODE='optical-mouth-coverage'
OPTICAL_FACE_HAND_WORKER='finish/optical_face_hand.py'
OPTICAL_FACE_HAND_MODE='optical-face-hand-coverage'
FACE_HAND_FRAME_WORKER='finish/face_hand_proof.py'
FACE_HAND_COVER_WORKER='finish/face_hand_coverage.py'
FACE_HAND_MODES=('face-hand-frame-proof','face-hand-coverage')
APPROVED_RENDER_REQUEST_WORKER='render/request_production.py'
APPROVED_RENDER_REQUEST_MODE='approved-render-request'
CODE_GUARD_MODES=(TYPED_PROP_MODE,TYPED_AIR_MODE,TYPED_DIRECTIVE_MODE,TYPED_CONTINUITY_MODE,TYPED_POSE_INTAKE_MODE,'jobs',PROVIDER_REQUEST_MODE,PROVIDER_ATTEST_MODE,PROVIDER_SETTLEMENT_MODE,PROVIDER_TERMINAL_MODE,PROVIDER_START_MODE,PROVIDER_ELIGIBILITY_MODE,PROVIDER_READINESS_MODE,PROVIDER_PREFLIGHT_MODE,PROVIDER_POSITION_MODE,PROVIDER_TOOL_MODE,CHAPTER_LOCAL_AUDIO_INTENT_MODE,SOURCE_WEATHER_WORK_MODE,CHAPTER_LOCAL_AUDIO_WORK_MODE,CHAPTER_SCENE_COMPLETION_MODE,CHAPTER_GLOBAL_STATE_MODE,)+CHAPTER_NARRATOR_MODES+(CHAPTER_GLOBAL_AUDIO_WORK_MODE,CHAPTER_GLOBAL_SOURCE_MODE,)+(CHAPTER_ORDINARY_ACTOR_MODE,)+GLOBAL_FINAL_PLAYBACK_MODES+GLOBAL_MUX_MODES+GLOBAL_VISUAL_MODES+CHAPTER_RUNTIME_MODES+CHAPTER_ORDINARY_MODES+(GLOBAL_STATE_ADMISSION_MODE,)+CHAPTER_LOCAL_METRIC_MODES+(SCENE_GLOBAL_VISUAL_ADMISSION_MODE,CHAPTER_INTRINSIC_METRIC_MODE,)+SCENE_ORDINARY_MOTION_MODES+(SCENE_ORDINARY_ACTOR_MODE,)+CHAPTER_ENV_INTRINSIC_MODES +GLOBAL_NARRATOR_MODES+(GLOBAL_AUDIO_ADMISSION_MODE,)+GLOBAL_AUDIO_MIX_MODES+(SCENE_GLOBAL_AUDIO_ASSEMBLY_MODE,SCENE_LOCAL_EFFECTS_MASTER_MODE,SCENE_LOCAL_AUDIO_INTENT_MODE,)+SCENE_ORDINARY_GEOMETRY_MODES+(CHAPTER_ENVIRONMENT_MODE,)+(SCENE_ORDINARY_PLAN_MODE,)+CHAPTER_PROP_INTRINSIC_MODES+(SCENE_FINISHING_WORK_MODE,)+(CHAPTER_LOCAL_SCOPE_MODE,)+CHAPTER_ACTOR_INTRINSIC_MODES+CHAPTER_DESIGN_MODES+CHAPTER_SCENE_ASSET_MODES+(SCENE_GLOBAL_DEPARTMENT_JOIN_MODE,)+(SCENE_ENVIRONMENT_ROSTER_MODE,)+(SCENE_GLOBAL_PHYSICAL_WORK_MODE,)+(SCENE_GLOBAL_ACTOR_WORK_MODE,)+(SCENE_RUNTIME_CALIBRATION_MODE,)+(SCENE_RUNTIME_ACOUSTIC_WORK_MODE,)+(SCENE_DEPARTMENT_JOIN_MODE,)+(SCENE_ACTOR_VIEW_WORK_MODE,)+(SCENE_RUNTIME_SOUND_ROSTER_MODE,)+(RECURRING_STATE_MODE,)+(SCENE_RUNTIME_PHYSICAL_MODE,)+(SCENE_ACTOR_DRAWING_WORK_MODE,)+(SCENE_ENVIRONMENT_VIEW_MODE,)+(SCENE_RUNTIME_SOUND_MODE,)+(SCENE_RUNTIME_CAMERA_MODE,)+(SCENE_ENVIRONMENT_MODE,SCENE_RUNTIME_MOTION_MODE,)+SCENE_RUNTIME_MODES+PERFORMANCE_REFERENCE_MODES+(SCENE_LOCAL_NARRATION_MODE,)+(POPULATION_MODE,PANEL_STATE_MODE,)+(SCENE_PERFORMANCE_WORK_MODE,)+(SCENE_NARRATION_REVIEW_MODE,)+SCENE_LOCAL_METRIC_MODES+(SCENE_METRIC_WORK_MODE,TYPED_SCENE_INTRINSIC_MODE,)+(SUPPLIED_FRAME_PROOF,)+(SCENE_ACTOR_INTRINSIC_MODE,)+(SUPPLIED_PROJECTION_REQUEST,SUPPLIED_PROJECTION_PLATE)+SUPPLIED_PROJECTION_MEDIA+(SCENE_DESIGN_INTENT_MODE,ORIGINAL_INTENT_MODE)+TYPED_SCENE_PROP_MODES+TYPED_SCENE_SOURCE_MODES+(SUPPLIED_BACKGROUND_PLATE_MODE,)+SUPPLIED_BACKGROUND_MEDIA_MODES+(SUPPLIED_BACKGROUND_REQUEST_MODE,SEAT_FORCE_MODE,ELEVATED_FORCE_MODE,)+GROUND_TURN_FORCE_MODES+PROP_PLAYBACK_MODES+(RENDERER_ADVICE_MODE,DEPARTMENT_ROSTER_MODE,TYPED_STORY_SCENE_MODE,TYPED_STORY_JOBS_MODE,TYPED_STORY_JOIN_MODE,TYPED_STORY_NATIVE_MODE,TYPED_STORY_ASSET_MODE,TYPED_STORY_SOUND_MODE,SCENE_NARRATION_MODE,SCENE_NARRATION_PRE_NATIVE_MODE,BACKGROUND_SEED_MODE,FINITE_FRACTURE_MODE,)+PROP_MASTER_MODES+ENV_REUSE_MODES+(NATIVE_LIGHT_MODE,SHADOW_REQUEST_MODE,OPTICAL_LIGHT_REQUEST_MODE,OPTICAL_METRIC_REQUEST_MODE,OPTICAL_FRAME_REQUEST_MODE,OPTICAL_CAMERA_REQUEST_MODE,OPTICAL_VIEW_REQUEST_MODE,OPTICAL_REFERENCE_REQUEST_MODE,)+METRIC_SOURCE_MODES+(GENERATED_METRIC_MODE,ACTOR_PERCEPTION_MODE,FINITE_OCCLUSION_MODE,WORLD_GEOMETRY_ROLE_MODE,)+PROP_VISUAL_STORY_MODES+PROP_ACTOR_SEMANTICS_MODES+PROP_SCENE_MEDIA_MODES+PROP_SCENE_MODES+(PROP_VISUAL_MODE,)+SOURCE_PERFORMANCE_MODES+(SOURCE_REACTION_MODE,NATIVE_OBLIGATION_MODE,APERTURE_BRIDGE_MODE,APERTURE_READY_MODE,APERTURE_STANCE_MODE,COUPLED_APERTURE_MODE,)+(NATIVE_PROP_FORCE_MODE,)+ORDINARY_PROP_AMODAL_MODES+ORDINARY_PROP_PROOF_MODES+ORDINARY_PROP_RUNTIME_MODES+(APPROVED_CHAPTER_COVERAGE_MODE,ORDINARY_PROP_RASTER_MODE,ORDINARY_PROP_LEDGER_MODE,)+NATIVE_APERTURE_MODES+(APERTURE_ADAPTER_MODE,)+READER_PROTOCOL_MODES+(STATE_JOIN_MODE,PROP_RASTER_REQUEST_MODE,)+(APERTURE_MODE,SOURCE_INTEGRITY_MODE,PRECIP_RETENTION_MODE,QUAL_PRECIP_MODE,)+PRECIP_MODEL_MODES+(DUCK_MODE,)+AIR_MODEL_MODES+(PROP_LAYER_MODE,PROP_RENDER_MODE,NATIVE_WSP_MODE,APPROVED_DIRECTIVES_MODE)+APPROVED_WIND_MODES+APPROVED_WORLD_MODES+(OPTICAL_MOUTH_MODE,)+(OPTICAL_FACE_HAND_MODE,)+(FIXED_BACKEND_MODE,)+FACE_HAND_MODES+APPROVED_NATIVE_MODES+(APPROVED_RENDER_REQUEST_MODE,)+(SOURCE_SHADOW_MODE,)+(NATIVE_TURN_AUTHORITY_MODE,)+APPROVED_LAYOUT_MODES+GROUND_JUMP_AUTH_MODES+GROUND_JUMP_FORCE_MODES+(GROUND_JUMP_DIAG_MODE,)+MOUTH_MODES+NORMALIZATION_MODES+(OPTICAL_LIGHT_MODE,)+OPTICAL_CALIBRATION_MODES+PRECIP_MODES+CHAPTER_WORLD_MODES+NATIVE_ENV_INTENT_MODES+NATIVE_LAYOUT_AUTHOR_MODES+OPTICAL_METRIC_MODES+CHAPTER_NATIVE_MODES+NATIVE_BG_MODES+(ENV_PACKAGE_MODE,)+(SEMANTIC_REVIEW_MODE,)+ENV_ART_JOBS_MODES+ENV_ART_RETURN_MODES+ORDINARY_AUX_MODES+OPTICAL_PARTS_MODES+(CHAPTER_COVERAGE_MODE,)+NATIVE_RENDER_EVIDENCE_MODES+NATIVE_OBS_MODES+OPTICAL_MASTER_MODES+VISUAL_FINISH_MODES+CEL_OBSERVER_MODES+OPTICAL_REVIEW_MODES+CHAPTER_SCENE_MODES+(SERIES_RESEARCH_MODE,SERIES_CONTINUITY_MODE)+OPTICAL_PRODUCTION_MODES+PREVIEW_VISUAL_MODES+CEL_DELIVERY_MODES+(OPTICAL_QUALIFICATION_MODE,)+GENERATED_OBSERVATION_MODES+PREVIEW_EXEC_MODES+HISTORICAL_OBSERVATION_MODES+PREVIEW_TECH_MODES+NATIVE_GUIDE_MODES+(HISTORICAL_READOPT_MODE,)+HISTORICAL_CHAR_MODES+(NARRATOR_BODY_MODE,NARRATOR_BODY_CANDIDATE)+AMODAL_INTAKE_MODES+POSE_ACQUISITION_MODES+(CHAR_REUSE_MODE,)+NARRATION_MODES+POSE_OBSERVER_MODES+POSE_RASTER_MODES+ARTICULATION_MODES+RIG_SUCCESSOR_MODES+C2_METADATA_MODES+DESIGN_MEDIA+DESIGN_METADATA+DESIGN_ADOPTION+PERFORMANCE_MODES+CONTINUITY_MODES+COMPONENT_META+RANK_MODES+(RANK_PROVIDER_MODE,)+ENVIRONMENT_MODES+(ENV_RANK_MODE,ACTOR_SHADOW_MODE,EFFECT_WORK_MODE)+EFFECT_GEOMETRY_MODES+PRIVATE_SOURCE_READ_MODES+('c2-unsigned-package',)+('component-materialized','design-view-materialized')+('local-stems','local-master')+('original-source','local-sfx-plan','reviewed-sfx-binding','sound-stems','sound-master','sound-procurement','sound-delivery-credit-work','design-jobs','design-art-jobs','raster','ledger','candidate','intent','master')
MEDIA_MODES=(TYPED_PROP_MODE,TYPED_AIR_MODE,TYPED_DIRECTIVE_MODE,TYPED_CONTINUITY_MODE,TYPED_POSE_INTAKE_MODE,CHAPTER_LOCAL_AUDIO_INTENT_MODE,SOURCE_WEATHER_WORK_MODE,CHAPTER_LOCAL_AUDIO_WORK_MODE,CHAPTER_SCENE_COMPLETION_MODE,CHAPTER_GLOBAL_STATE_MODE,)+CHAPTER_NARRATOR_MODES+(CHAPTER_GLOBAL_AUDIO_WORK_MODE,CHAPTER_GLOBAL_SOURCE_MODE,)+(CHAPTER_ORDINARY_ACTOR_MODE,)+GLOBAL_FINAL_PLAYBACK_MODES+GLOBAL_MUX_MODES+GLOBAL_VISUAL_MODES+CHAPTER_RUNTIME_MODES+CHAPTER_ORDINARY_MODES+(GLOBAL_STATE_ADMISSION_MODE,)+CHAPTER_LOCAL_METRIC_MODES+(SCENE_GLOBAL_VISUAL_ADMISSION_MODE,CHAPTER_INTRINSIC_METRIC_MODE,)+SCENE_ORDINARY_MOTION_MODES+(SCENE_ORDINARY_ACTOR_MODE,)+CHAPTER_ENV_INTRINSIC_MODES +GLOBAL_NARRATOR_MODES+(GLOBAL_AUDIO_ADMISSION_MODE,)+GLOBAL_AUDIO_MIX_MODES+(SCENE_GLOBAL_AUDIO_ASSEMBLY_MODE,SCENE_LOCAL_EFFECTS_MASTER_MODE,SCENE_LOCAL_AUDIO_INTENT_MODE,)+SCENE_ORDINARY_GEOMETRY_MODES+(CHAPTER_ENVIRONMENT_MODE,)+(SCENE_ORDINARY_PLAN_MODE,)+CHAPTER_PROP_INTRINSIC_MODES+(SCENE_FINISHING_WORK_MODE,)+(CHAPTER_LOCAL_SCOPE_MODE,)+CHAPTER_ACTOR_INTRINSIC_MODES+CHAPTER_DESIGN_MODES+CHAPTER_SCENE_ASSET_MODES+(SCENE_GLOBAL_DEPARTMENT_JOIN_MODE,)+(SCENE_ENVIRONMENT_ROSTER_MODE,)+(SCENE_GLOBAL_PHYSICAL_WORK_MODE,)+(SCENE_GLOBAL_ACTOR_WORK_MODE,)+(SCENE_RUNTIME_CALIBRATION_MODE,)+(SCENE_RUNTIME_ACOUSTIC_WORK_MODE,)+(SCENE_DEPARTMENT_JOIN_MODE,)+(SCENE_ACTOR_VIEW_WORK_MODE,)+(SCENE_RUNTIME_SOUND_ROSTER_MODE,)+(SCENE_RUNTIME_PHYSICAL_MODE,)+(SCENE_ACTOR_DRAWING_WORK_MODE,)+(SCENE_ENVIRONMENT_VIEW_MODE,)+(SCENE_RUNTIME_SOUND_MODE,)+(SCENE_RUNTIME_CAMERA_MODE,)+(SCENE_ENVIRONMENT_MODE,SCENE_RUNTIME_MOTION_MODE,)+SCENE_RUNTIME_MODES+PERFORMANCE_REFERENCE_MODES+(SCENE_LOCAL_NARRATION_MODE,)+(SCENE_PERFORMANCE_WORK_MODE,)+(SCENE_NARRATION_REVIEW_MODE,)+SCENE_LOCAL_METRIC_MODES+(SCENE_METRIC_WORK_MODE,TYPED_SCENE_INTRINSIC_MODE,)+(SUPPLIED_FRAME_PROOF,)+(SCENE_ACTOR_INTRINSIC_MODE,)+(SUPPLIED_PROJECTION_PLATE,)+SUPPLIED_PROJECTION_MEDIA+(SUPPLIED_BACKGROUND_PLATE_MODE,)+SUPPLIED_BACKGROUND_MEDIA_MODES+PROP_PLAYBACK_MODES+PROP_MASTER_MODES+PROP_VISUAL_STORY_MODES+PROP_ACTOR_SEMANTICS_MODES+PROP_SCENE_MEDIA_MODES+PROP_SCENE_MODES+(PROP_VISUAL_MODE,NATIVE_PROP_FORCE_MODE,)+ORDINARY_PROP_AMODAL_MODES+ORDINARY_PROP_PROOF_MODES+ORDINARY_PROP_RUNTIME_MODES+(ORDINARY_PROP_RASTER_MODE,ORDINARY_PROP_LEDGER_MODE,)+(PROP_RASTER_REQUEST_MODE,)+(DUCK_MODE,)+(PROP_RENDER_MODE,PROP_LAYER_MODE,)+PERFORMANCE_MODES+(OPTICAL_MOUTH_MODE,)+(OPTICAL_FACE_HAND_MODE,)+(FIXED_BACKEND_MODE,)+FACE_HAND_MODES+(SOURCE_SHADOW_MODE,)+MOUTH_MODES+(OPTICAL_LIGHT_MODE,)+OPTICAL_CALIBRATION_MODES+OPTICAL_METRIC_MODES+NATIVE_BG_MODES+(ENV_PACKAGE_MODE,)+(SEMANTIC_REVIEW_MODE,)+ENV_ART_RETURN_MODES+ORDINARY_AUX_MODES+OPTICAL_PARTS_MODES+NATIVE_RENDER_EVIDENCE_MODES+NATIVE_OBS_MODES+OPTICAL_MASTER_MODES+VISUAL_FINISH_MODES+OPTICAL_REVIEW_MODES+OPTICAL_PRODUCTION_MODES+PREVIEW_VISUAL_MODES+CEL_PRIVATE_MODES+(OPTICAL_QUALIFICATION_MODE,)+GENERATED_PRIVATE_MODES+PREVIEW_EXEC_MODES+HISTORICAL_OBSERVATION_MODES+PREVIEW_TECH_MEDIA+(HISTORICAL_READOPT_MODE,)+HISTORICAL_CHAR_MODES+AMODAL_INTAKE_MODES+POSE_ACQUISITION_MODES+PRIVATE_SOURCE_READ_MODES+POSE_RASTER_MEDIA+DESIGN_MEDIA+('depth-rank-raster',)+('design-view-materialized','component-materialized','local-stems','sound-stems','raster','ledger','candidate','master')
PRIVATE_GATE_READ_MODES=(POSE_ACQUISITION_MODES[0],TYPED_PROP_MODE,TYPED_AIR_MODE,TYPED_DIRECTIVE_MODE,TYPED_CONTINUITY_MODE,TYPED_POSE_INTAKE_MODE,CHAPTER_LOCAL_AUDIO_INTENT_MODE,SOURCE_WEATHER_WORK_MODE,CHAPTER_LOCAL_AUDIO_WORK_MODE,CHAPTER_SCENE_COMPLETION_MODE,CHAPTER_GLOBAL_STATE_MODE,)+CHAPTER_NARRATOR_MODES+(CHAPTER_GLOBAL_AUDIO_WORK_MODE,CHAPTER_GLOBAL_SOURCE_MODE,)+(CHAPTER_ORDINARY_ACTOR_MODE,)+GLOBAL_FINAL_PLAYBACK_MODES+GLOBAL_MUX_MODES+GLOBAL_VISUAL_MODES+CHAPTER_RUNTIME_MODES+CHAPTER_ORDINARY_MODES+(GLOBAL_STATE_ADMISSION_MODE,)+CHAPTER_LOCAL_METRIC_MODES+(SCENE_GLOBAL_VISUAL_ADMISSION_MODE,CHAPTER_INTRINSIC_METRIC_MODE,)+SCENE_ORDINARY_MOTION_MODES+(SCENE_ORDINARY_ACTOR_MODE,)+CHAPTER_ENV_INTRINSIC_MODES +GLOBAL_NARRATOR_MODES+(GLOBAL_AUDIO_ADMISSION_MODE,)+GLOBAL_AUDIO_MIX_MODES+(SCENE_GLOBAL_AUDIO_ASSEMBLY_MODE,SCENE_LOCAL_EFFECTS_MASTER_MODE,SCENE_LOCAL_AUDIO_INTENT_MODE,)+SCENE_ORDINARY_GEOMETRY_MODES+(CHAPTER_ENVIRONMENT_MODE,)+(SCENE_ORDINARY_PLAN_MODE,)+CHAPTER_PROP_INTRINSIC_MODES+(SCENE_FINISHING_WORK_MODE,)+(CHAPTER_LOCAL_SCOPE_MODE,)+CHAPTER_ACTOR_INTRINSIC_MODES+CHAPTER_DESIGN_MODES+CHAPTER_SCENE_ASSET_MODES+(SCENE_GLOBAL_DEPARTMENT_JOIN_MODE,)+(SCENE_ENVIRONMENT_ROSTER_MODE,)+(SCENE_GLOBAL_PHYSICAL_WORK_MODE,)+(SCENE_GLOBAL_ACTOR_WORK_MODE,)+(SCENE_RUNTIME_CALIBRATION_MODE,)+(SCENE_RUNTIME_ACOUSTIC_WORK_MODE,)+(SCENE_DEPARTMENT_JOIN_MODE,)+(SCENE_ACTOR_VIEW_WORK_MODE,)+(SCENE_RUNTIME_SOUND_ROSTER_MODE,)+(SCENE_RUNTIME_PHYSICAL_MODE,)+(SCENE_ACTOR_DRAWING_WORK_MODE,)+(SCENE_ENVIRONMENT_VIEW_MODE,)+(SCENE_RUNTIME_SOUND_MODE,)+(SCENE_RUNTIME_CAMERA_MODE,)+(SCENE_ENVIRONMENT_MODE,SCENE_RUNTIME_MOTION_MODE,)+SCENE_RUNTIME_MODES+PERFORMANCE_REFERENCE_MODES+(SCENE_LOCAL_NARRATION_MODE,)+(SCENE_PERFORMANCE_WORK_MODE,)+(SCENE_NARRATION_REVIEW_MODE,)+SCENE_LOCAL_METRIC_MODES+(SCENE_METRIC_WORK_MODE,TYPED_SCENE_INTRINSIC_MODE,)+(SUPPLIED_FRAME_PROOF,)+(SCENE_ACTOR_INTRINSIC_MODE,)+(SUPPLIED_PROJECTION_PLATE,)+SUPPLIED_PROJECTION_MEDIA+(SUPPLIED_BACKGROUND_PLATE_MODE,)+SUPPLIED_BACKGROUND_MEDIA_MODES+PROP_PLAYBACK_MODES+PROP_MASTER_MODES+PROP_VISUAL_STORY_MODES+PROP_ACTOR_SEMANTICS_MODES+PROP_SCENE_MEDIA_MODES+PROP_SCENE_MODES+(PROP_VISUAL_MODE,NATIVE_PROP_FORCE_MODE,)+ORDINARY_PROP_AMODAL_MODES+ORDINARY_PROP_PROOF_MODES+ORDINARY_PROP_RUNTIME_MODES+(ORDINARY_PROP_RASTER_MODE,ORDINARY_PROP_LEDGER_MODE,)+(PROP_RASTER_REQUEST_MODE,)+(DUCK_MODE,)+(PROP_RENDER_MODE,PROP_LAYER_MODE,)+PERFORMANCE_MODES+(OPTICAL_MOUTH_MODE,)+(OPTICAL_FACE_HAND_MODE,)+(FIXED_BACKEND_MODE,)+FACE_HAND_MODES+(SOURCE_SHADOW_MODE,)+MOUTH_MODES+(OPTICAL_LIGHT_MODE,)+OPTICAL_CALIBRATION_MODES+OPTICAL_METRIC_MODES+NATIVE_BG_MODES+(ENV_PACKAGE_MODE,)+(SEMANTIC_REVIEW_MODE,)+ENV_ART_RETURN_MODES+ORDINARY_AUX_MODES+('raster','ledger','candidate')+OPTICAL_PARTS_MODES+NATIVE_RENDER_EVIDENCE_MODES+NATIVE_OBS_MODES+OPTICAL_MASTER_MODES+VISUAL_FINISH_MODES+OPTICAL_REVIEW_MODES+OPTICAL_PRODUCTION_MODES+PREVIEW_VISUAL_MODES+CEL_PRIVATE_MODES+(OPTICAL_QUALIFICATION_MODE,)+GENERATED_PRIVATE_MODES+PREVIEW_EXEC_MODES+PRIVATE_SOURCE_READ_MODES+PREVIEW_TECH_MEDIA+HISTORICAL_OBSERVATION_MODES+HISTORICAL_CHAR_MODES+(HISTORICAL_READOPT_MODE,)
def design_draws(d):
    role=lambda x:isinstance(x,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,127}',x) is not None
    return isinstance(d,dict) and set(d)=={'actor','side','part','item'} and role(d['actor']) and role(d['part']) and d['side'] in ('L','R','C') and isinstance(d['item'],str) and re.fullmatch(r'[a-f0-9]{64}',d['item']) is not None

from types import MappingProxyType as _ReadOnlyMapping
_COORDINATOR_MODES = _ReadOnlyMapping({PROVIDER_REQUEST_WORKER:(PROVIDER_REQUEST_MODE,),PROVIDER_ATTEST_WORKER:(PROVIDER_ATTEST_MODE,),PROVIDER_SETTLEMENT_WORKER:(PROVIDER_SETTLEMENT_MODE,),PROVIDER_TERMINAL_WORKER:(PROVIDER_TERMINAL_MODE,),PROVIDER_START_WORKER:(PROVIDER_START_MODE,),PROVIDER_ELIGIBILITY_WORKER:(PROVIDER_ELIGIBILITY_MODE,),PROVIDER_READINESS_WORKER:(PROVIDER_READINESS_MODE,),PROVIDER_PREFLIGHT_WORKER:(PROVIDER_PREFLIGHT_MODE,),PROVIDER_POSITION_WORKER:(PROVIDER_POSITION_MODE,),PROVIDER_TOOL_WORKER:(PROVIDER_TOOL_MODE,),CHAPTER_LOCAL_AUDIO_INTENT_WORKER:(CHAPTER_LOCAL_AUDIO_INTENT_MODE,),SOURCE_WEATHER_WORKER:(SOURCE_WEATHER_WORK_MODE,),CHAPTER_LOCAL_AUDIO_WORK_WORKER:(CHAPTER_LOCAL_AUDIO_WORK_MODE,),CHAPTER_SCENE_COMPLETION_WORKER:(CHAPTER_SCENE_COMPLETION_MODE,),CHAPTER_GLOBAL_STATE_WORKER:(CHAPTER_GLOBAL_STATE_MODE,),CHAPTER_NARRATOR_WORKER:CHAPTER_NARRATOR_MODES,CHAPTER_GLOBAL_AUDIO_WORK_WORKER:(CHAPTER_GLOBAL_AUDIO_WORK_MODE,),CHAPTER_GLOBAL_SOURCE_WORKER:(CHAPTER_GLOBAL_SOURCE_MODE,),CHAPTER_ORDINARY_ACTOR_WORKER:(CHAPTER_ORDINARY_ACTOR_MODE,),GLOBAL_FINAL_PLAYBACK_WORKER:GLOBAL_FINAL_PLAYBACK_MODES,GLOBAL_MUX_WORKER:GLOBAL_MUX_MODES,GLOBAL_VISUAL_WORKER:GLOBAL_VISUAL_MODES[:2],GLOBAL_VISUAL_REVIEW_WORKER:(GLOBAL_VISUAL_MODES[2],),CHAPTER_RUNTIME_WORKER:CHAPTER_RUNTIME_MODES,CHAPTER_ORDINARY_WORKER:CHAPTER_ORDINARY_MODES,GLOBAL_STATE_ADMISSION_WORKER:(GLOBAL_STATE_ADMISSION_MODE,),CHAPTER_LOCAL_METRIC_WORKER:CHAPTER_LOCAL_METRIC_MODES,SCENE_GLOBAL_VISUAL_ADMISSION_WORKER:(SCENE_GLOBAL_VISUAL_ADMISSION_MODE,),CHAPTER_INTRINSIC_METRIC_WORKER:(CHAPTER_INTRINSIC_METRIC_MODE,),GLOBAL_NARRATOR_WORKER:GLOBAL_NARRATOR_MODES,GLOBAL_AUDIO_ADMISSION_WORKER:(GLOBAL_AUDIO_ADMISSION_MODE,),GLOBAL_AUDIO_MIX_WORKER:GLOBAL_AUDIO_MIX_MODES,SCENE_GLOBAL_AUDIO_ASSEMBLY_WORKER:(SCENE_GLOBAL_AUDIO_ASSEMBLY_MODE,),SCENE_LOCAL_EFFECTS_MASTER_WORKER:(SCENE_LOCAL_EFFECTS_MASTER_MODE,),SCENE_ORDINARY_MOTION_WORKER:SCENE_ORDINARY_MOTION_MODES,SCENE_ORDINARY_ACTOR_WORKER:(SCENE_ORDINARY_ACTOR_MODE,),CHAPTER_ENV_INTRINSIC_WORKER:CHAPTER_ENV_INTRINSIC_MODES,SCENE_LOCAL_AUDIO_INTENT_WORKER:(SCENE_LOCAL_AUDIO_INTENT_MODE,),SCENE_ORDINARY_GEOMETRY_WORKER:SCENE_ORDINARY_GEOMETRY_MODES,CHAPTER_ENVIRONMENT_WORKER:(CHAPTER_ENVIRONMENT_MODE,),SCENE_ORDINARY_PLAN_WORKER:(SCENE_ORDINARY_PLAN_MODE,),CHAPTER_PROP_INTRINSIC_WORKER:CHAPTER_PROP_INTRINSIC_MODES,SCENE_FINISHING_WORK_WORKER:(SCENE_FINISHING_WORK_MODE,),CHAPTER_LOCAL_SCOPE_WORKER:(CHAPTER_LOCAL_SCOPE_MODE,),CHAPTER_ACTOR_INTRINSIC_WORKER:CHAPTER_ACTOR_INTRINSIC_MODES,CHAPTER_DESIGN_WORKER:CHAPTER_DESIGN_MODES,CHAPTER_SCENE_ASSET_WORKER:CHAPTER_SCENE_ASSET_MODES,SCENE_GLOBAL_DEPARTMENT_JOIN_WORKER:(SCENE_GLOBAL_DEPARTMENT_JOIN_MODE,),SCENE_ENVIRONMENT_ROSTER_WORKER:(SCENE_ENVIRONMENT_ROSTER_MODE,),SCENE_GLOBAL_PHYSICAL_WORK_WORKER:(SCENE_GLOBAL_PHYSICAL_WORK_MODE,),SCENE_GLOBAL_ACTOR_WORK_WORKER:(SCENE_GLOBAL_ACTOR_WORK_MODE,),SCENE_RUNTIME_CALIBRATION_WORKER:(SCENE_RUNTIME_CALIBRATION_MODE,),SCENE_RUNTIME_ACOUSTIC_WORK_WORKER:(SCENE_RUNTIME_ACOUSTIC_WORK_MODE,),SCENE_DEPARTMENT_JOIN_WORKER:(SCENE_DEPARTMENT_JOIN_MODE,),SCENE_ACTOR_VIEW_WORK_WORKER:(SCENE_ACTOR_VIEW_WORK_MODE,),SCENE_RUNTIME_SOUND_ROSTER_WORKER:(SCENE_RUNTIME_SOUND_ROSTER_MODE,),RECURRING_STATE_WORKER:(RECURRING_STATE_MODE,),SCENE_RUNTIME_PHYSICAL_WORKER:(SCENE_RUNTIME_PHYSICAL_MODE,),SCENE_ACTOR_DRAWING_WORK_WORKER:(SCENE_ACTOR_DRAWING_WORK_MODE,),SCENE_ENVIRONMENT_VIEW_WORKER:(SCENE_ENVIRONMENT_VIEW_MODE,),SCENE_RUNTIME_SOUND_WORKER:(SCENE_RUNTIME_SOUND_MODE,),SCENE_RUNTIME_CAMERA_WORKER:(SCENE_RUNTIME_CAMERA_MODE,),SCENE_ENVIRONMENT_WORKER:(SCENE_ENVIRONMENT_MODE,),SCENE_RUNTIME_MOTION_WORKER:(SCENE_RUNTIME_MOTION_MODE,),SCENE_RUNTIME_WORKER:SCENE_RUNTIME_MODES,PERFORMANCE_REFERENCE_WORKER:PERFORMANCE_REFERENCE_MODES,PANEL_STATE_WORKER:(PANEL_STATE_MODE,),POPULATION_WORKER:(POPULATION_MODE,),SCENE_PERFORMANCE_WORKER:(SCENE_PERFORMANCE_WORK_MODE,),SCENE_NARRATION_REVIEW_WORKER:(SCENE_NARRATION_REVIEW_MODE,),SCENE_LOCAL_NARRATION_WORKER:(SCENE_LOCAL_NARRATION_MODE,),SCENE_LOCAL_METRIC_WORKER:SCENE_LOCAL_METRIC_MODES,SCENE_METRIC_WORKER:(SCENE_METRIC_WORK_MODE,),TYPED_SCENE_INTRINSIC_WORKER:(TYPED_SCENE_INTRINSIC_MODE,),SUPPLIED_FRAME_PROOF_WORKER:(SUPPLIED_FRAME_PROOF,),SCENE_ACTOR_INTRINSIC_WORKER:(SCENE_ACTOR_INTRINSIC_MODE,),SUPPLIED_PROJECTION_WORKER:(SUPPLIED_PROJECTION_REQUEST,SUPPLIED_PROJECTION_PLATE)+SUPPLIED_PROJECTION_MEDIA,SUPPLIED_BACKGROUND_WORKER:(SUPPLIED_BACKGROUND_REQUEST_MODE,SUPPLIED_BACKGROUND_PLATE_MODE)+SUPPLIED_BACKGROUND_MEDIA_MODES,ELEVATED_FORCE_WORKER:(ELEVATED_FORCE_MODE,),SEAT_FORCE_WORKER:(SEAT_FORCE_MODE,),GROUND_TURN_FORCE_WORKER:GROUND_TURN_FORCE_MODES,RENDERER_ADVICE_WORKER:(RENDERER_ADVICE_MODE,),DEPARTMENT_ROSTER_WORKER:(DEPARTMENT_ROSTER_MODE,),PROP_PLAYBACK_WORKER:PROP_PLAYBACK_MODES,TYPED_STORY_JOBS_WORKER:(TYPED_STORY_JOBS_MODE,),TYPED_STORY_JOIN_WORKER:(TYPED_STORY_JOIN_MODE,),TYPED_STORY_NATIVE_WORKER:(TYPED_STORY_NATIVE_MODE,),ORIGINAL_INTENT_WORKER:(ORIGINAL_INTENT_MODE,),SCENE_DESIGN_INTENT_WORKER:(SCENE_DESIGN_INTENT_MODE,),TYPED_SCENE_SOURCE_WORKER:TYPED_SCENE_SOURCE_MODES,TYPED_SCENE_PROP_WORKER:TYPED_SCENE_PROP_MODES,TYPED_STORY_SOUND_WORKER:(TYPED_STORY_SOUND_MODE,),SCENE_NARRATION_WORKER:(SCENE_NARRATION_MODE,),SCENE_NARRATION_PRE_NATIVE_WORKER:(SCENE_NARRATION_PRE_NATIVE_MODE,),TYPED_STORY_ASSET_WORKER:(TYPED_STORY_ASSET_MODE,),BACKGROUND_SEED_WORKER:(BACKGROUND_SEED_MODE,),FINITE_FRACTURE_WORKER:(FINITE_FRACTURE_MODE,),TYPED_STORY_SCENE_WORKER:(TYPED_STORY_SCENE_MODE,),PROP_MASTER_WORKER:PROP_MASTER_MODES,ENV_REUSE_WORKER:ENV_REUSE_MODES,PROP_VISUAL_STORY_WORKER:PROP_VISUAL_STORY_MODES,WORLD_GEOMETRY_ROLE_WORKER:(WORLD_GEOMETRY_ROLE_MODE,),METRIC_SOURCE_WORKER:METRIC_SOURCE_MODES,GENERATED_METRIC_WORKER:(GENERATED_METRIC_MODE,),OPTICAL_MOUTH_WORKER:(OPTICAL_MOUTH_MODE,),OPTICAL_FACE_HAND_WORKER:(OPTICAL_FACE_HAND_MODE,),FIXED_BACKEND_WORKER:(FIXED_BACKEND_MODE,),FACE_HAND_FRAME_WORKER:(FACE_HAND_MODES[0],),FACE_HAND_COVER_WORKER:(FACE_HAND_MODES[1],),APPROVED_NATIVE_WORKER:APPROVED_NATIVE_MODES,APPROVED_RENDER_REQUEST_WORKER:(APPROVED_RENDER_REQUEST_MODE,),MOUTH_SOURCE_WORKER:(MOUTH_MODES[2],),MOUTH_CAL_WORKER:(MOUTH_MODES[3],),SOURCE_SHADOW_WORKER:(SOURCE_SHADOW_MODE,),NATIVE_TURN_AUTHORITY_WORKER:(NATIVE_TURN_AUTHORITY_MODE,),APPROVED_LAYOUT_WORKER:APPROVED_LAYOUT_MODES,GROUND_JUMP_AUTH_WORKER:GROUND_JUMP_AUTH_MODES,GROUND_JUMP_FORCE_WORKER:GROUND_JUMP_FORCE_MODES,GROUND_JUMP_DIAG_WORKER:(GROUND_JUMP_DIAG_MODE,),MOUTH_FRAME_WORKER:(MOUTH_MODES[0],),MOUTH_COVER_WORKER:(MOUTH_MODES[1],),NORMALIZATION_WORKER:NORMALIZATION_MODES,OPTICAL_LIGHT_WORKER:(OPTICAL_LIGHT_MODE,),SHADOW_REQUEST_WORKER:(SHADOW_REQUEST_MODE,),OPTICAL_LIGHT_REQUEST_WORKER:(OPTICAL_LIGHT_REQUEST_MODE,),OPTICAL_METRIC_REQUEST_WORKER:(OPTICAL_METRIC_REQUEST_MODE,),OPTICAL_FRAME_REQUEST_WORKER:(OPTICAL_FRAME_REQUEST_MODE,),OPTICAL_CAMERA_REQUEST_WORKER:(OPTICAL_CAMERA_REQUEST_MODE,),OPTICAL_VIEW_REQUEST_WORKER:(OPTICAL_VIEW_REQUEST_MODE,),OPTICAL_REFERENCE_REQUEST_WORKER:(OPTICAL_REFERENCE_REQUEST_MODE,),OPTICAL_CALIBRATION_WORKER:OPTICAL_CALIBRATION_MODES,PRECIP_WORKER:PRECIP_MODES,CHAPTER_WORLD_WORKER:CHAPTER_WORLD_MODES,NATIVE_ENV_INTENT_WORKER:NATIVE_ENV_INTENT_MODES,NATIVE_LAYOUT_AUTHOR_WORKER:NATIVE_LAYOUT_AUTHOR_MODES,SEMANTIC_REVIEW_WORKER:(SEMANTIC_REVIEW_MODE,),CHAPTER_SCENE_WORKER:CHAPTER_SCENE_MODES,SERIES_RESEARCH_WORKER:(SERIES_RESEARCH_MODE,SERIES_CONTINUITY_MODE),SOURCE_INTEGRITY_WORKER:(SOURCE_INTEGRITY_MODE,),APPROVED_CHAPTER_COVERAGE_WORKER:(APPROVED_CHAPTER_COVERAGE_MODE,),READER_PROTOCOL_WORKER:READER_PROTOCOL_MODES,OPTICAL_PRODUCTION_WORKER:OPTICAL_PRODUCTION_MODES,PREVIEW_VISUAL_WORKER:PREVIEW_VISUAL_MODES,CEL_DELIVERY_WORKER:CEL_DELIVERY_MODES,OPTICAL_QUALIFICATION_WORKER:(OPTICAL_QUALIFICATION_MODE,),GENERATED_OBSERVATION_WORKER:GENERATED_OBSERVATION_MODES,OPTICAL_CANDIDATE_WORKER:('optical-candidate',),PREVIEW_EXEC_WORKER:PREVIEW_EXEC_MODES,OPTICAL_SUCCESSOR_WORKER:tuple((x for x in OPTICAL_SUCCESSOR_MODES if x != 'optical-candidate')),HISTORICAL_OBSERVATION_WORKER:HISTORICAL_OBSERVATION_MODES,OPTICAL_RASTER_WORKER:(OPTICAL_RASTER_MODE,),OPTICAL_PROOF_WORKER:OPTICAL_PROOF_MODES,PREVIEW_TECH_WORKER:PREVIEW_TECH_MODES,HISTORICAL_READOPT_WORKER:(HISTORICAL_READOPT_MODE,),HISTORICAL_CHAR_WORKER:HISTORICAL_CHAR_MODES,OPTICAL_RECIPE_WORKER:(OPTICAL_RECIPE_MODE,),NARRATOR_BODY_WORKER:('build', 'candidate'),NATIVE_GUIDE_WORKER:NATIVE_GUIDE_MODES,TYPED_DIRECTIVE_WORKER:(TYPED_DIRECTIVE_MODE,),TYPED_AIR_WORKER:(TYPED_AIR_MODE,),TYPED_PROP_WORKER:(TYPED_PROP_MODE,),TYPED_CONTINUITY_WORKER:(TYPED_CONTINUITY_MODE,),TYPED_POSE_INTAKE_WORKER:(TYPED_POSE_INTAKE_MODE,),AMODAL_INTAKE_WORKER:AMODAL_INTAKE_MODES,EFFECT_GEOMETRY_WORKER:EFFECT_GEOMETRY_MODES,POSE_ACQUISITION_WORKER:POSE_ACQUISITION_MODES,CHAR_REUSE_WORKER:(CHAR_REUSE_MODE,),EFFECT_WORKER:(EFFECT_WORK_MODE,),POSE_OBSERVER_WORKER:POSE_OBSERVER_MODES,ACTOR_SHADOW_WORKER:(ACTOR_SHADOW_MODE,),ENV_RANK_CONSUMER:ENV_RANK_MEDIA,POSE_RASTER_WORKER:POSE_RASTER_MODES,ENV_RANK_WORKER:(ENV_RANK_MODE,),ENVIRONMENT_WORKER:ENVIRONMENT_MODES,NATIVE_LIGHT_WORKER:(NATIVE_LIGHT_MODE,),ARTICULATION_WORKER:ARTICULATION_MODES,NARRATION_WORKER:NARRATION_MODES,RIG_SUCCESSOR_WORKER:RIG_SUCCESSOR_MODES,C2_METADATA_WORKER:C2_METADATA_MODES,DEPTH_RANK_WORKER:RANK_MODES,C2_PACKAGE_WORKER:('c2-unsigned-package',),DESIGN_VIEW_WORKER:('design-view-materialized',),CONTINUITY_WORKER:tuple(x for x in CONTINUITY_MODES if x!=APPROVED_CONTINUITY_COMPILE_MODE),APPROVED_CONTINUITY_COMPILE_WORKER:(APPROVED_CONTINUITY_COMPILE_MODE,),APPROVED_WORLD_WORKER:APPROVED_WORLD_MODES,APPROVED_WIND_WORKER:APPROVED_WIND_MODES,AIR_MODEL_WORKER:AIR_MODEL_MODES,PRECIP_MODEL_WORKER:PRECIP_MODEL_MODES,QUAL_PRECIP_WORKER:(QUAL_PRECIP_MODE,),PRECIP_RETENTION_WORKER:(PRECIP_RETENTION_MODE,),APERTURE_WORKER:(APERTURE_MODE,),NATIVE_APERTURE_WORKER:NATIVE_APERTURE_MODES,APERTURE_ADAPTER_WORKER:(APERTURE_ADAPTER_MODE,),COUPLED_APERTURE_WORKER:(COUPLED_APERTURE_MODE,),APERTURE_STANCE_WORKER:(APERTURE_STANCE_MODE,),APERTURE_READY_WORKER:(APERTURE_READY_MODE,),APERTURE_BRIDGE_WORKER:(APERTURE_BRIDGE_MODE,),STATE_JOIN_WORKER:(STATE_JOIN_MODE,),NATIVE_WSP_WORKER:(NATIVE_WSP_MODE,),APPROVED_DIRECTIVES_WORKER:(APPROVED_DIRECTIVES_MODE,),PROP_RENDER_WORKER:(PROP_RENDER_MODE,),PROP_LAYER_WORKER:(PROP_LAYER_MODE,),PROP_RASTER_REQUEST_WORKER:(PROP_RASTER_REQUEST_MODE,),ORDINARY_PROP_RASTER_WORKER:(ORDINARY_PROP_RASTER_MODE,),ORDINARY_PROP_LEDGER_WORKER:(ORDINARY_PROP_LEDGER_MODE,),ACTOR_PERCEPTION_WORKER:(ACTOR_PERCEPTION_MODE,),FINITE_OCCLUSION_WORKER:(FINITE_OCCLUSION_MODE,),PROP_ACTOR_SEMANTICS_WORKER:PROP_ACTOR_SEMANTICS_MODES,PROP_SCENE_MEDIA_WORKER:PROP_SCENE_MEDIA_MODES,PROP_SCENE_WORKER:PROP_SCENE_MODES,PROP_VISUAL_WORKER:(PROP_VISUAL_MODE,),SOURCE_PERFORMANCE_WORKER:SOURCE_PERFORMANCE_MODES,SOURCE_REACTION_WORKER:(SOURCE_REACTION_MODE,),NATIVE_OBLIGATION_WORKER:(NATIVE_OBLIGATION_MODE,),NATIVE_PROP_FORCE_WORKER:(NATIVE_PROP_FORCE_MODE,),ORDINARY_PROP_AMODAL_WORKER:ORDINARY_PROP_AMODAL_MODES,ORDINARY_PROP_PROOF_WORKER:ORDINARY_PROP_PROOF_MODES,ORDINARY_PROP_RUNTIME_WORKER:ORDINARY_PROP_RUNTIME_MODES,REVIEWED_SOUND_WORKER:('build',),SOUND_CREDIT_WORKER:('sound-delivery-credit-work',),COMPONENT_WORKER:COMPONENT_META + ('component-materialized',),PERFORMANCE_WORKER:PERFORMANCE_MODES,LOCAL_PACKAGE_WORKER:('local-stems', 'local-master'),LOCAL_SFX_WORKER:('plan',),DUCK_WORKER:(DUCK_MODE,),ORIGINAL_SOURCE_WORKER:('original-source',),DESIGN_ADOPTION_WORKER:DESIGN_ADOPTION,DESIGN_RETURN_WORKER:DESIGN_MEDIA + DESIGN_METADATA,SOUND_WORKER:('sound-stems', 'sound-master', 'sound-procurement'),DESIGN_ART_WORKER:('design-art-jobs',),DESIGN_JOB_WORKER:('design-jobs',),CEL_WORKER:('jobs', 'returns'),RASTER_WORKER:('raster', 'ledger'),CANDIDATE_WORKER:('candidate', RANK_PROVIDER_MODE),MUX_WORKER:('intent', 'master'),OPTICAL_REVIEW_WORKER:OPTICAL_REVIEW_MODES,CEL_OBSERVER_WORKER:CEL_OBSERVER_MODES,VISUAL_VIDEO_WORKER:('visual-video',),OBSERVED_RENDER_WORKER:('observed-render',),OPTICAL_MASTER_WORKER:OPTICAL_MASTER_MODES,NATIVE_OBS_WORKER:NATIVE_OBS_MODES,NATIVE_RENDER_EVIDENCE_WORKER:NATIVE_RENDER_EVIDENCE_MODES,CHAPTER_COVERAGE_WORKER:(CHAPTER_COVERAGE_MODE,),OPTICAL_PARTS_WORKER:OPTICAL_PARTS_MODES,ORDINARY_AUX_WORKER:ORDINARY_AUX_MODES,ENV_ART_JOBS_WORKER:ENV_ART_JOBS_MODES,ENV_ART_RETURN_WORKER:ENV_ART_RETURN_MODES,NATIVE_BG_WORKER:NATIVE_BG_MODES,ENV_PACKAGE_WORKER:(ENV_PACKAGE_MODE,),CHAPTER_NATIVE_WORKER:CHAPTER_NATIVE_MODES,OPTICAL_METRIC_WORKER:OPTICAL_METRIC_MODES})


def coordinator_mode(st):
    """Closed in-process workers; no arbitrary Python callback."""
    from studio import role_output as RO
    cmd=st.get('run');workers=_COORDINATOR_MODES
    if not isinstance(cmd,list) or len(cmd)<2 or not isinstance(cmd[1],str) or cmd[1] not in workers:return None
    if cmd[1]==PROVIDER_REQUEST_WORKER:
        from studio import provider_request_stage as V
        return V.validate_stage(st)
    if cmd[1]==PROVIDER_POSITION_WORKER:
        from studio import provider_position as V
        return V.validate_stage(st)
    if cmd[1]==PROVIDER_PREFLIGHT_WORKER:
        from studio import provider_preflight_stage as V
        return V.validate_stage(st)
    if cmd[1]==PROVIDER_READINESS_WORKER:
        from studio import provider_readiness_stage as V
        return V.validate_stage(st)
    if cmd[1]==PROVIDER_ELIGIBILITY_WORKER:
        from finish import art_execution as V
        return V.validate_stage(st)
    if cmd[1]==PROVIDER_START_WORKER:
        from studio import art_executor_runtime as V
        return V.validate_stage(st)
    if cmd[1]==PROVIDER_TERMINAL_WORKER:
        from studio import provider_terminal_stage as V
        return V.validate_stage(st)
    if cmd[1]==PROVIDER_SETTLEMENT_WORKER:
        from studio import provider_settlement_stage as V
        return V.validate_stage(st)
    if cmd[1]==PROVIDER_ATTEST_WORKER:
        from studio import provider_attestation as V
        return V.validate_stage(st)
    if cmd[1]==PROVIDER_TOOL_WORKER:
        from studio import provider_tool_validation as V
        return V.validate_stage(st)
    path=cmd[1];modes=workers[path]
    if len(cmd)!=3 or cmd[0]!='{py}' or cmd[2] not in modes:raise ValueError('invalid trusted coordinator mode')
    mode='local-sfx-plan' if path==LOCAL_SFX_WORKER else 'reviewed-sfx-binding' if path==REVIEWED_SOUND_WORKER else (NARRATOR_BODY_MODE if cmd[2]=='build' else NARRATOR_BODY_CANDIDATE) if path==NARRATOR_BODY_WORKER else cmd[2];makes=st.get('makes')
    if mode in PRECIP_MODES:
        from world import precipitation_coordinator as PP
        from studio import role_output as RO
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        n=len(ins) if isinstance(ins,list) else 0
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(ins,list) or not all(isinstance(i,str) and i for i in ins) or len(set(ins))!=n or not (n==4 if mode==PP.AUTH else n==9 if mode in (PP.PR.SPEC,PP.PR.TRACK) else n>=12) or not isinstance(o,dict) or not RO.matches(o,PP.declaration(mode,o['id'])):raise ValueError('exact diagnostic precipitation source scope and fixed output declaration')
        return mode
    if mode==SEMANTIC_REVIEW_MODE:
        from film import semantic_jobs_record as SJR
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)!=1 or not isinstance(o,dict) or o!=SJR.declaration(o.get('id'),o.get('fps')):raise ValueError('exact private semantic review roster stage')
        return mode
    if mode in NATIVE_BG_MODES:
        from world import native_background_coverage as NB
        from studio import role_output as RO
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(set(ins))!=len(ins) or len(ins)!=(6 if mode==NB.PLAN else 7) or not isinstance(o,dict) or not RO.matches(o,NB.declaration(mode,o['id'])):raise ValueError('exact current native background coverage role declaration')
        return mode
    if mode==ENV_PACKAGE_MODE:
        from render import native_environment_package as EP
        from studio import role_output as RO
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(set(ins))!=len(ins) or len(ins)<4 or not isinstance(o,dict) or not RO.matches(o,EP.declaration(o['id'])):raise ValueError('exact current native environment package role declaration')
        return mode
    if mode==FIXED_BACKEND_MODE:
        from render import backend_qualification as BQ
        ins=st.get('inputs')
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)!=4 or len(set(ins))!=4 or not all(isinstance(i,str) for i in ins) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact fixed backend runtime/source declaration')
        BQ.declaration(makes[0]);return mode
    if mode==SOURCE_SHADOW_MODE:
        from render import source_shadow_proof as S
        ins=st.get("inputs")
        if st.get("diagnostic") or st.get("cwd",".")!="." or not isinstance(ins,list) or len(ins)!=4 or len(set(ins))!=4 or not all(isinstance(i,str) for i in ins) or not isinstance(makes,list) or len(makes)!=1:raise ValueError("exact independent source shadow scope")
        S.declaration(makes[0]);return mode
    if mode==OPTICAL_REFERENCE_REQUEST_MODE:
        from render import optical_calibrated_reference_request as RR
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or not 8<=len(n)<=22 or len(set(n))!=len(n) or not all(isinstance(i,str) and i for i in n) or not isinstance(o,dict):raise ValueError('exact native scoped calibrated reference request required')
        RR.check(o);return mode
    if mode==OPTICAL_VIEW_REQUEST_MODE:
        from render import optical_calibrated_view_request as VR
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=2 or len(set(n))!=2 or not all(isinstance(i,str) and i for i in n) or not isinstance(o,dict):raise ValueError('exact native scoped calibrated view request required')
        VR.check(o);return mode
    if mode==OPTICAL_CAMERA_REQUEST_MODE:
        from render import optical_calibrated_camera_request as CR
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=8 or len(set(n))!=8 or not all(isinstance(i,str) and i for i in n) or not isinstance(o,dict):raise ValueError('exact native scoped calibrated camera request required')
        CR.check(o);return mode
    if mode==OPTICAL_FRAME_REQUEST_MODE:
        from render import optical_frame_attestation_request as FR
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=8 or len(set(n))!=8 or not all(isinstance(i,str) and i for i in n) or not isinstance(o,dict):raise ValueError('exact native scoped optical frame attestation request required')
        FR.check(o);return mode
    if mode==OPTICAL_METRIC_REQUEST_MODE:
        from render import optical_metric_request as OMR
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or not 3<=len(n)<=5 or len(set(n))!=len(n) or not all(isinstance(i,str) and i for i in n) or not isinstance(o,dict):raise ValueError('exact current scoped native metric request required')
        OMR.check(o);return mode
    if mode==SHADOW_REQUEST_MODE:
        from render import source_shadow_request as SSR
        n=st.get('inputs')
        if (st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.'
                or not isinstance(n,list) or len(n)!=3 or not all(type(i) is str and i for i in n)
                or len(set(n))!=3 or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict)):
            raise ValueError('exact current scoped shadow visibility request required')
        SSR.check(makes[0])
        return mode
    if mode==OPTICAL_LIGHT_REQUEST_MODE:
        from render import optical_light_request as OLR
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or not 6<=len(n)<=10006 or len(set(n))!=len(n) or not isinstance(o,dict):raise ValueError('exact current scoped physical light measurement request required')
        OLR.check(o);return mode
    if mode==OPTICAL_LIGHT_MODE:
        from render import optical_physical_light as L
        ins=st.get("inputs")
        if st.get("diagnostic") or st.get("cwd",".")!="." or not isinstance(ins,list) or not 7<=len(ins)<=10007 or len(set(ins))!=len(ins) or not all(isinstance(i,str) for i in ins) or not isinstance(makes,list) or len(makes)!=1:raise ValueError("exact physical-light proof stage")
        L.declaration(makes[0]);return mode
    if mode in OPTICAL_CALIBRATION_MODES:
        from render import optical_calibrated_acquisition as CA
        ins=st.get('inputs')
        n=len(ins) if isinstance(ins,list) else 0
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or (n!=9 if mode==CA.JOB else n!=3 if mode==CA.VIEW else not 9<=n<=23) or len(set(ins))!=n or not all(isinstance(i,str) for i in ins) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact approved calibrated acquisition stage declaration')
        CA.declaration(mode,makes[0]);return mode
    if mode in OPTICAL_METRIC_MODES:
        from render import optical_metric_worker as OMW
        ins=st.get('inputs')
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or not ins or len(set(ins))!=len(ins) or not all(isinstance(i,str) for i in ins) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact approved optical metric stage declaration required')
        OMW.declaration(mode,makes[0]);return mode
    if mode in NATIVE_ENV_INTENT_MODES:
        from world import native_environment_intent as NEI
        from studio import role_output as RO
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(set(ins))!=len(ins) or len(ins)!=(5 if mode==NEI.REQUEST else 1) or not isinstance(o,dict) or not RO.matches(o,NEI.declaration(mode,o['id'],o.get('partition'))):raise ValueError('exact current typed environment intent roles')
        return mode
    if mode in APPROVED_NATIVE_MODES:
        from motion import approved_native as AN
        from studio import role_output as RO
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or not ins or len(set(ins))!=len(ins) or not isinstance(o,dict) or not RO.matches(o,AN.declaration(mode,o['id'])):raise ValueError('exact non-diagnostic approved native stage/motion/camera roles')
        return mode
    if mode==GROUND_JUMP_DIAG_MODE:
        from motion import grounded_jump_force_diagnostics as GD
        from studio import role_output as RO
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)!=4 or len(set(ins))!=4 or not isinstance(o,dict) or not RO.matches(o,GD.declaration(o['id'])):raise ValueError('exact diagnostic force failure localization scope')
        return mode
    if mode==ELEVATED_FORCE_MODE:
        from motion import elevated_step_force_work as EFW
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)<7 or len(set(ins))!=len(ins) or not isinstance(o,dict) or o!=EFW.declaration(o.get('id')):raise ValueError('exact draft-only elevated-step force procurement work declaration')
        return mode
    if mode==SEAT_FORCE_MODE:
        from motion import seat_cycle_force_work as SFW
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)<7 or len(set(ins))!=len(ins) or not isinstance(o,dict) or o!=SFW.declaration(o.get('id')):raise ValueError('exact draft-only seat force procurement work declaration')
        return mode
    if mode in GROUND_TURN_FORCE_MODES:
        from motion import grounded_turn_force_authority as GTRF
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if bool(st.get('diagnostic'))!=(mode==GTRF.DIAG_WORK) or st.get('cwd','.')!='.' or not isinstance(ins,list) or not ins or len(set(ins))!=len(ins) or not isinstance(o,dict) or o!=GTRF.declaration(mode,o.get('id')) or (mode not in (GTRF.WORK,GTRF.DIAG_WORK) and st.get('guard_inputs')):raise ValueError('exact source turn force metadata declaration; only closed work/diagnostics support exact typed nonsemantic guards')
        return mode
    if mode in GROUND_JUMP_FORCE_MODES:
        from motion import grounded_jump_force as GJF
        from studio import role_output as RO
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if bool(st.get('diagnostic'))!=(mode==GJF.PROOF) or st.get('cwd','.')!='.' or not isinstance(ins,list) or not ins or len(set(ins))!=len(ins) or not isinstance(o,dict) or not RO.matches(o,GJF.declaration(mode,o['id'])):raise ValueError('exact jump force source records or diagnostic model proof required')
        return mode
    if mode in GROUND_JUMP_AUTH_MODES:
        from motion import grounded_jump_authority as GJA
        from studio import role_output as RO
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or not ins or len(set(ins))!=len(ins) or not isinstance(o,dict) or not RO.matches(o,GJA.declaration(mode,o['id'])):raise ValueError('exact non-diagnostic grounded jump source calibration roles')
        return mode
    if mode==GENERATED_METRIC_MODE:
        from motion import layout_input_claims as IC
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<6 or len(set(n))!=len(n) or not isinstance(o,dict) or o!=IC.declaration(o.get('id')):raise ValueError('exact generated source calibration claim inputs required')
        return mode
    if mode in METRIC_SOURCE_MODES:
        from motion import layout_requirements_record as MR
        ins=st.get("inputs");o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        minimum=(2 if st.get("diagnostic") else 3) if mode==MR.REQUEST else 8
        if st.get("cwd",".")!="." or not isinstance(ins,list) or len(ins)<minimum or len(set(ins))!=len(ins) or not isinstance(o,dict) or o!=MR.declaration(mode,o.get("id")) or ((mode==MR.REQUEST or st.get("diagnostic")) and st.get("guard_inputs")):raise ValueError("exact metric source procurement scope")
        return mode
    if mode in APPROVED_LAYOUT_MODES:
        from motion import layout_approved as AAG
        from studio import role_output as RO
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or not ins or len(set(ins))!=len(ins) or not isinstance(o,dict) or not RO.matches(o,AAG.declaration(mode,o['id'])):raise ValueError('exact non-diagnostic approved adaptive geometry roles')
        return mode
    if mode in NATIVE_LAYOUT_AUTHOR_MODES:
        from world import native_layout_authoring as NLA
        from studio import role_output as RO
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(set(ins))!=len(ins) or len(ins)!=(8 if mode==NLA.REQUEST else 1) or not isinstance(o,dict) or not RO.matches(o,NLA.declaration(mode,o['id'])):raise ValueError('exact native layout current source authoring roles')
        return mode
    if mode in ENV_ART_JOBS_MODES+ENV_ART_RETURN_MODES:
        from world import environment_art_jobs as EJ, environment_art_returns as ER
        from studio import role_output as RO
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(set(ins))!=len(ins) or not isinstance(o,dict):raise ValueError('exact environment art stage')
        if mode in ENV_ART_JOBS_MODES:
            if len(ins) not in ((5,) if mode==EJ.LAYOUT_MODE else (5,7)) or not RO.matches(o,EJ.declaration(mode,o['id'])):raise ValueError('exact environment metadata selected roles')
        elif mode==ER.CATALOG:
            if len(ins)<5 or not RO.matches(o,ER.catalog_declaration(o['id'])):raise ValueError('exact owner-approved environment catalog roles')
        else:
            if (len(ins)!=4 if mode==ER.OBS else len(ins)<7):raise ValueError('exact returned environment art roles')
            ER.declaration_shape(mode,o)
        return mode
    if mode in NATIVE_RENDER_EVIDENCE_MODES:
        from render import native_render_media_worker as NM
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(set(ins))!=len(ins) or not isinstance(o,dict):raise ValueError('exact independent native evidence stage')
        if len(ins)!=(6 if mode==NM.JOB else 7 if mode==NM.NA.PLATE else 2):raise ValueError('wrong exact independent native evidence selected roles')
        NM.declaration_shape(mode,o);return mode
    if mode in CEL_OBSERVER_MODES:
        from finish import cel_independent_observer as IO
        from studio import role_output as RO
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(set(ins))!=len(ins) or not isinstance(o,dict):raise ValueError('exact private independent colored observation stage')
        if mode==IO.OBS:
            match=re.fullmatch(r'cel-observation-([a-f0-9]{64})\.json',o.get('path',''))
            if len(ins)!=4 or not match or o!=IO.declaration(mode,o['id'],match.group(1)):raise ValueError('exact colored observation four selected role declaration')
        elif len(ins)<2 or not RO.matches(o,IO.declaration(mode,o['id'])):raise ValueError('exact colored sequence role declaration')
        return mode
    if mode in CEL_DELIVERY_MODES:
        from finish import production_cel_delivery as CD
        from studio import role_output as RO
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(set(ins))!=len(ins) or not isinstance(o,dict):raise ValueError('exact signed native cel stage')
        n=len(ins)
        if not (n==6 if mode==CD.RAW else n>=7 if mode==CD.DELIVERY else n==3 if mode==CD.PAINT else n==1):raise ValueError('exact native cel return role count')
        want=CD.declaration(mode,o['id'],None if mode==CD.DELIVERY else CD.declared_job(o))
        if not (RO.matches(o,want) if mode==CD.DELIVERY else o==want):raise ValueError('wrong exact native cel stage output')
        return mode
    if mode in GENERATED_OBSERVATION_MODES:
        from assets import generated_design_observation as GO
        from studio import role_output as RO
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        counts = (4,5) if mode==GO.C2 else (4,)
        if mode==GO.C2 and isinstance(ins,list) and len(ins)==7:
            from studio import typed_actor_inputs as AI
            AI.extended_shape(st)
            counts = (7,)
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins) not in counts or len(set(ins))!=len(ins) or not isinstance(o,dict) or not RO.matches(o,GO.declaration(mode,o['id'])):raise ValueError('exact generated observation roles and declaration required')
        return mode
    if mode in HISTORICAL_OBSERVATION_MODES:
        from assets import historical_character_observation as HCO
        from studio import role_output as RO
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or not all(type(i) is str and i for i in ins) or len(set(ins))!=len(ins) or not isinstance(o,dict) or not HCO.DA.plain(o.get('id')):raise ValueError('exact historical observation selected inputs and signed output required')
        n=len(ins);ok=(n>=8 if mode==HCO.GEOM else n in (4,7) if mode==HCO.IND else n>=4 if mode==HCO.C2_MODE else n>=5 if mode==HCO.C3_MODE else n==1)
        if not ok:raise ValueError('historical observation exact direct role count required')
        if mode==HCO.IND:
            match=re.fullmatch(r'historical-observation-([a-f0-9]{64})\.json',o.get('path',''))
            if not match or o!=HCO.declaration(mode,o['id'],match.group(1)):raise ValueError('wrong exact historical individual observation declaration')
        else:
            want=HCO.declaration(mode,o['id']);want['path']=Path(want['path']).name
            if not RO.matches(o,want):raise ValueError('wrong exact historical observation output declaration')
        return mode
    if mode==HISTORICAL_READOPT_MODE:
        from assets import historical_character_readoption as HCR
        from studio import role_output as RO
        ins=st.get('inputs')
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or not all(type(i) is str and i for i in ins) or len(set(ins))!=len(ins) or len(ins)<4 or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or not HCR.DA.plain(makes[0].get('id')) or not RO.matches(makes[0],dict(id=makes[0]['id'],kind=mode,path='historical-character-readoption-jobs.json')):raise ValueError('exact current historical re-adoption roles and signed metadata output required')
        return mode
    if mode in HISTORICAL_CHAR_MODES:
        from assets import historical_character_archive as HCA
        from studio import role_output as RO
        ins=st.get('inputs')
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or not all(type(i) is str and i for i in ins) or len(set(ins))!=len(ins) or len(ins)!=(4 if mode==HCA.ARCHIVE else 1) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact historical archive selected inputs and signed media output required')
        o=makes[0]
        if type(o) is not dict or not HCA.DA.plain(o.get('id')):raise ValueError('wrong historical output id')
        if mode==HCA.ARCHIVE:
            if not RO.matches(o,dict(id=o.get('id'),kind=mode,path='historical-character-archive.json')):raise ValueError('wrong exact historical archive declaration')
        else:
            match=re.fullmatch(r'historical-asset-([a-f0-9]{64})\.png',o.get('path',''))
            if not match or o!=HCA.declaration(mode,o.get('id'),match.group(1)):raise ValueError('wrong exact historical candidate declaration')
        return mode
    if mode==TYPED_DIRECTIVE_MODE:
        from studio import typed_directive_intake as I
        ins,deps=st.get('inputs'),st.get('needs')
        if (cmd!=['{py}',I.WORKER,I.MODE] or st.get('department')!='world' or st.get('diagnostic')
                or st.get('cwd','.')!='.' or type(ins) is not list or len(ins)<6
                or type(deps) is not list or len(deps)!=len(ins)
                or not all(type(i) is str and i for i in ins+deps)
                or len(set(ins))!=len(ins) or len(set(deps))!=len(ins)
                or not I.dependencies(deps,ins) or st.get('guard_inputs')!=[]
                or type(st.get('retries')) is not int or st['retries']!=0
                or type(makes) is not list or len(makes)!=1 or type(makes[0]) is not dict
                or st.get('id')!=makes[0].get('id')):
            raise ValueError('exact derived world review, original target and ordered support required')
        I.validate_declaration(makes[0])
        return mode
    if mode==TYPED_AIR_MODE:
        from studio import typed_air_intake as I
        ins,deps=st.get('inputs'),st.get('needs')
        if (cmd!=['{py}',I.WORKER,I.MODE] or st.get('department')!='world' or st.get('diagnostic')
                or st.get('cwd','.')!='.' or type(ins) is not list or len(ins)<3
                or type(deps) is not list or len(deps)!=len(ins)
                or not all(type(i) is str and i for i in ins+deps)
                or len(set(ins))!=len(ins) or len(set(deps))!=len(ins)
                or not I.dependencies(deps,ins) or st.get('guard_inputs')!=[]
                or type(st.get('retries')) is not int or st['retries']!=0
                or type(makes) is not list or len(makes)!=1 or type(makes[0]) is not dict
                or st.get('id')!=makes[0].get('id')):
            raise ValueError('exact derived air review and original ordered inputs required')
        I.validate_declaration(makes[0])
        return mode
    if mode==TYPED_PROP_MODE:
        from studio import typed_prop_intake as I
        ins,deps=st.get('inputs'),st.get('needs')
        if (cmd!=['{py}',I.WORKER,I.MODE] or st.get('department')!='world' or st.get('diagnostic')
                or st.get('cwd','.')!='.' or type(ins) is not list or len(ins)!=11
                or type(deps) is not list or len(deps)!=len(ins)
                or not all(type(i) is str and i for i in ins+deps)
                or len(set(ins))!=len(ins) or len(set(deps))!=len(ins)
                or not I.dependencies(deps,ins) or st.get('guard_inputs')!=[]
                or type(st.get('retries')) is not int or st['retries']!=0
                or type(makes) is not list or len(makes)!=1 or type(makes[0]) is not dict
                or st.get('id')!=makes[0].get('id')):
            raise ValueError('exact derived prop review and original ordered inputs required')
        I.validate_declaration(makes[0])
        return mode
    if mode==TYPED_CONTINUITY_MODE:
        from studio import typed_continuity_intake as I
        ins=st.get('inputs')
        if (cmd!=['{py}',I.WORKER,I.MODE] or st.get('department')!='world' or st.get('diagnostic')
                or st.get('cwd','.')!='.' or type(ins) is not list or len(ins)!=4
                or not all(type(i) is str and i for i in ins) or len(set(ins))!=4
                or st.get('needs')!=ins[:3]+['src-continuity-author-source']
                or len(set(st['needs']))!=4 or st.get('guard_inputs')!=[]
                or type(st.get('retries')) is not int or st['retries']!=0
                or type(makes) is not list or len(makes)!=1 or type(makes[0]) is not dict
                or st.get('id')!=makes[0].get('id')):
            raise ValueError('exact derived continuity review, plan, stage, ledger and original source required')
        I.validate_declaration(makes[0])
        return mode
    if mode==TYPED_POSE_INTAKE_MODE:
        from studio import typed_pose_intake as I
        ins=st.get('inputs')
        if (cmd!=['{py}',I.WORKER,I.MODE] or st.get('department')!='character-design' or st.get('diagnostic')
                or st.get('cwd','.')!='.' or type(ins) is not list or len(ins)!=3
                or not all(type(i) is str and i for i in ins) or len(set(ins))!=3
                or st.get('needs')!=ins or st.get('guard_inputs',[])!=[]
                or type(st.get('retries')) is not int or st['retries']!=0
                or type(makes) is not list or len(makes)!=1 or type(makes[0]) is not dict
                or st.get('id')!=makes[0].get('id')):
            raise ValueError('exact derived pose packet, observer, layer and picture required')
        I.validate_declaration(makes[0])
        return mode
    if mode in AMODAL_INTAKE_MODES:
        from assets import articulation_amodal_intake as AMI
        ins=st.get('inputs')
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or not all(type(i) is str and i for i in ins) or len(set(ins))!=len(ins) or len(ins)!=(3 if mode==AMI.SOURCE else 4) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact independent amodal packet selected role set and signed output required')
        AMI.validate_declaration(mode,makes[0]);return mode
    if mode in ORDINARY_AUX_MODES:
        from render import ordinary_auxiliary as OA
        ins=st.get('inputs')
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)!=len(set(ins)) or not all(isinstance(x,str) for x in ins) or not isinstance(makes,list) or len(makes)!=1 or (not len(OA.COMMON)<=len(ins)<=len(OA.COMMON)+8 if mode==OA.RECIPE else len(ins)!=2):raise ValueError('exact signed ordinary auxiliary roles')
        OA.declaration(mode,makes[0]);return mode
    if mode==OPTICAL_MOUTH_MODE:
        from finish import optical_mouth as OM
        ins=st.get('inputs')
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)!=len(set(ins)) or not all(isinstance(x,str) for x in ins) or len(ins)<9 or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact signed optical mouth actual source roles')
        OM.declaration(makes[0]);return mode
    if mode==OPTICAL_FACE_HAND_MODE:
        from finish import optical_face_hand as FH
        ins=st.get('inputs')
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)!=len(set(ins)) or not all(isinstance(x,str) for x in ins) or len(ins)<8 or (len(ins)-6)%2 or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact signed optical face-hand actual source roles')
        FH.declaration(makes[0]);return mode
    if mode in FACE_HAND_MODES:
        from finish import face_hand_proof as F,face_hand_coverage as FC
        ins=st.get('inputs')
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)!=len(set(ins)) or not all(isinstance(x,str) for x in ins) or not isinstance(makes,list) or len(makes)!=1 or (len(ins)<8 or (len(ins)-6)%2 if mode==F.KIND else len(ins)<3):raise ValueError('exact signed face-hand frame and approved pack/rig roles')
        (F if mode==F.KIND else FC).declaration(makes[0]);return mode
    if mode in MOUTH_MODES:
        from finish import mouth_frame_proof as MP,mouth_coverage as MC,mouth_source_requirements as MS,mouth_calibration as CL
        ins=st.get('inputs')
        want={MP.KIND:9,MS.KIND:3,CL.KIND:4}
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)!=len(set(ins)) or not all(isinstance(x,str) for x in ins) or not isinstance(makes,list) or len(makes)!=1 or (len(ins)!=want[mode] if mode in want else len(ins)<6):raise ValueError('exact signed mouth source/render evidence roles')
        {q.KIND:q for q in (MP,MC,MS,CL)}[mode].declaration(makes[0]);return mode
    if mode in NATIVE_OBS_MODES:
        from render import native_render_acquisition as NRA
        ins=st.get('inputs')
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)!=len(set(ins)) or not all(isinstance(x,str) for x in ins) or not isinstance(makes,list) or len(makes)!=1 or (len(ins)!=6 if mode==NRA.ACQ else len(ins)<6):raise ValueError('exact signed independent native observation roles')
        NRA.declaration(mode,makes[0]);return mode
    if mode in VISUAL_FINISH_MODES:
        from film import visual_video as VV
        from render import observed_render as OR
        ins=st.get('inputs')
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)!=len(set(ins)) or not all(isinstance(i,str) for i in ins) or not isinstance(makes,list) or len(makes)!=1 or (len(ins)!=3 if mode=='visual-video' else len(ins)<7):raise ValueError('exact signed visual finish roles required')
        (VV if mode=='visual-video' else OR).declaration(makes[0]);return mode
    if mode in PREVIEW_VISUAL_MODES:
        from motion import preview_visual as PV
        ins=st.get('inputs');n={PV.JOB:4,PV.OBS:3,PV.JUDGE:6}[mode]
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)!=n or len(set(ins))!=n or not all(isinstance(i,str) for i in ins) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact signed image-only preview source roles required')
        PV.declaration(mode,makes[0]);return mode
    if mode in PREVIEW_EXEC_MODES:
        from motion import preview_execution as PVX
        ins=st.get('inputs')
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)!=2 or len(set(ins))!=2 or not all(isinstance(i,str) for i in ins) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact private preview execution/readback selected roles required')
        PVX.declaration(mode,makes[0]);return mode
    if mode in PREVIEW_TECH_MODES:
        from motion import preview_technical as PVT
        ins=st.get('inputs');n={'native-preview-technical-plan':3,'native-preview-alignment':6,'native-preview-acceptance':3}[mode]
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or (len(ins)<n if mode=='native-preview-acceptance' else len(ins)!=n) or len(ins)!=len(set(ins)) or not all(isinstance(i,str) for i in ins) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact preview technical metadata selected role roster required')
        PVT.output_declaration(mode,makes[0]);return mode
    if mode in NATIVE_GUIDE_MODES:
        from finish import native_guide_worker as NGW
        ins=st.get('inputs');gs=st.get('guard_inputs')
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)<6 or len(ins)!=len(set(ins)) or not all(isinstance(i,str) for i in ins) or not isinstance(gs,list) or not gs or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact non-diagnostic native guide selected geometry and articulation guards required')
        NGW.declaration(makes[0]);
        if makes[0]['kind']!=NGW.KINDS[mode]:raise ValueError('guide kind/mode mismatch')
        return mode
    if mode in POSE_ACQUISITION_MODES:
        from assets import articulation_acquisition as ACQ
        ins=st.get('inputs')
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or not all(type(i) is str and i for i in ins) or len(set(ins))!=len(ins) or len(ins)<2 or (mode!=ACQ.AO.RETURN_SOURCE and len(ins)!=2) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact non-diagnostic private acquisition source roles and one signed media output required')
        ACQ.validate_declaration(mode,makes[0]);return mode
    if mode in OPTICAL_MASTER_MODES:
        from film import optical_master as OM
        ins=st.get('inputs');n=2 if mode==OM.INTENT else 3
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)!=n or len(set(ins))!=n or not all(isinstance(i,str) for i in ins) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact approved optical master roles required')
        OM.declaration(mode,makes[0]);return mode
    if mode in OPTICAL_PARTS_MODES:
        from render import optical_parts as OPART
        ins=st.get('inputs');n=len(ins) if isinstance(ins,list) else 0
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(set(ins))!=n or not all(isinstance(i,str) for i in ins) or (mode==OPART.MASK and n!=4) or (mode==OPART.KIND and n<6) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact independent optical part observation roles required')
        if mode in (OPART.PLATE,OPART.VIDEO):
            from render import optical_auxiliary as AUX
            if n!=len(AUX.roles(mode)):raise ValueError('exact optical auxiliary input count')
            AUX.declaration(mode,makes[0])
        else:(OPART.mask_decl if mode==OPART.MASK else OPART.declaration)(makes[0])
        return mode
    if mode in OPTICAL_REVIEW_MODES:
        from render import optical_review as OR
        ins=st.get('inputs')
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)!=(7 if mode=='production-optical-mux-admission' else 6) or len(set(ins))!=len(ins) or not all(isinstance(i,str) for i in ins) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact approved optical independent review/admission roles required')
        OR.declaration(mode,makes[0]);return mode
    if mode in OPTICAL_PRODUCTION_MODES:
        from render import optical_production as OP
        ins=st.get('inputs');n=len(ins) if isinstance(ins,list) else 0
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(set(ins))!=n or not all(isinstance(i,str) for i in ins) or (mode==OP.RAW and n!=5) or (mode==OP.EXECUTION and n!=4) or (mode==OP.SOURCE and (n<8 or (n-5)%3)) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact approved-only optical production roles required')
        OP.declaration(mode,makes[0]);return mode
    if mode==OPTICAL_QUALIFICATION_MODE:
        from render import optical_qualification as OQ
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or len(st['inputs'])!=7 or len(set(st['inputs']))!=7 or not all(isinstance(i,str) for i in st['inputs']) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact approved-only optical qualification selected roles required')
        OQ.declaration(makes[0]);return mode
    if mode in OPTICAL_SUCCESSOR_MODES:
        from render import optical_successor as OSP
        if mode=='optical-candidate':
            from render import optical_candidate as OC
            if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or len(st['inputs'])!=5 or len(set(st['inputs']))!=5 or not all(isinstance(i,str) for i in st['inputs']) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact private optical candidate roles required')
            OC.declaration(makes[0]);return mode
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or len(st['inputs'])<5 or not all(isinstance(i,str) for i in st['inputs']) or len(set(st['inputs']))!=len(st['inputs']) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact independently reviewed optical successor metadata scope required')
        if mode==OSP.REVIEW:
            if len(st['inputs'])!=5:raise ValueError('exact optical pixel review source roles required')
            OSP.review_declaration(makes[0])
        else:OSP.declaration(makes[0])
        return mode
    if mode==OPTICAL_RASTER_MODE:
        from render import native_optical_consumer as NCR
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or len(st['inputs'])!=4 or not all(isinstance(i,str) for i in st['inputs']) or len(set(st['inputs']))!=4 or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact diagnostic optical raster and proof scope required')
        NCR.declaration(makes[0]);return mode
    if mode in OPTICAL_PROOF_MODES:
        from render import native_optical_proof as NOP
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or len(st['inputs'])<2 or not all(isinstance(i,str) for i in st['inputs']) or len(set(st['inputs']))!=len(st['inputs']) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact optical independent source proof declaration required')
        NOP.declaration(mode,makes[0]);return mode
    if mode==OPTICAL_RECIPE_MODE:
        from render import native_optical_recipe as NOR
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or len(st['inputs'])!=4 or not all(isinstance(i,str) for i in st['inputs']) or len(set(st['inputs']))!=4 or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact diagnostic optical receiver metadata stage required')
        NOR.declaration(makes[0]);return mode
    if mode in ENV_RANK_MEDIA:
        from render import environment_rank_consumer as ERC
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or not all(isinstance(i,str) for i in st['inputs']) or len(set(st['inputs']))!=len(st['inputs']) or len(st['inputs'])<(2 if mode==ERC.RASTER_MODE else 3) or mode==ERC.RASTER_MODE and len(st['inputs'])!=2 or not isinstance(makes,list) or len(makes)!=1:raise ValueError('environment rank consumer requires distinct exact diagnostic media stage')
        ERC.declaration(mode,makes[0]);return mode
    if mode in EFFECT_GEOMETRY_MODES:
        from finish import native_effect_geometry as NEG
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or len(st['inputs'])<3 or not all(isinstance(i,str) for i in st['inputs']) or len(set(st['inputs']))!=len(st['inputs']) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact diagnostic signed effect style/geometry metadata required')
        NEG.declaration(mode,makes[0]);return mode
    if mode==EFFECT_WORK_MODE:
        from finish import native_effect_work as NEW
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or len(st['inputs']) not in (6,7,8) or not all(isinstance(i,str) for i in st['inputs']) or len(set(st['inputs']))!=len(st['inputs']) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact diagnostic native effect source roster required')
        NEW.declaration(makes[0]);return mode
    if mode==ACTOR_SHADOW_MODE:
        from render import actor_shadow as ASG
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or len(st['inputs'])!=3 or not all(isinstance(i,str) for i in st['inputs']) or len(set(st['inputs']))!=3 or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact actor shadow diagnostic metadata stage and source roles required')
        ASG.declaration(makes[0]);return mode
    if mode==ENV_RANK_MODE:
        from render import environment_rank_layers as ERL
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or len(st['inputs']) not in (4,5) or len(set(st['inputs']))!=len(st['inputs']) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('environment rank source plan requires exact diagnostic metadata stage')
        ERL.declaration(makes[0]);return mode
    if mode==SUPPLIED_FRAME_PROOF:
        from world import supplied_background_frame_proof as SFP
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<len(SFP.BASE)+len(SFP.BS)+1 or not all(isinstance(i,str) for i in n) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=SFP.declaration(o.get('id')):raise ValueError('exact supplied source/frame proof media scope required')
        return mode
    if mode==SUPPLIED_PROJECTION_PLATE:
        from world import supplied_background_projection as SBP
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=len(SBP.PLATE_ROLES) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=SBP.plate_declaration(o.get('id'),o.get('job'),o.get('use')):raise ValueError('exact signed projected target plate required')
        return mode
    if mode in (SUPPLIED_PROJECTION_REQUEST,)+SUPPLIED_PROJECTION_MEDIA:
        from world import supplied_background_projection as SBP
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=len(SBP.ROLES[mode]) or not all(isinstance(i,str) for i in n) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=SBP.declaration(mode,o.get('id'),o.get('job'),o.get('use')):raise ValueError('exact supplied background projection stage required')
        return mode
    if mode==SUPPLIED_BACKGROUND_PLATE_MODE:
        from world import supplied_background_adoption as SBA
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=len(SBA.PLATE_ROLES) or not all(isinstance(i,str) for i in n) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=SBA.plate_declaration(o.get('id'),o.get('job'),o.get('use')):raise ValueError('exact signed supplied plate materialization required')
        return mode
    if mode in SUPPLIED_BACKGROUND_MEDIA_MODES:
        from world import supplied_background_adoption as SBA
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None;size=3 if mode==SBA.OBS else 4
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=size or not all(isinstance(i,str) for i in n) or len(set(n))!=size or not isinstance(o,dict) or o!=SBA.declaration(mode,o.get('id')):raise ValueError('exact signed supplied observation/adoption stage required')
        return mode
    if mode==SUPPLIED_BACKGROUND_REQUEST_MODE:
        from world import supplied_background_adoption as SBA
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=2 or not all(isinstance(i,str) for i in n) or len(set(n))!=2 or not isinstance(o,dict) or o!=SBA.declaration(mode,o.get('id'),o.get('job')):raise ValueError('exact non-draft supplied source metadata request only')
        return mode
    if mode==NATIVE_LIGHT_MODE:
        from render import native_light_authoring as NL
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<2 or len(set(n))!=len(n) or not isinstance(o,dict) or o!=NL.declaration(o.get('id')):raise ValueError('exact current non-draft native light authoring scope required')
        return mode
    if mode in ENVIRONMENT_MODES:
        from render import environment_frame_plan as EF
        if st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or len(set(st['inputs']))!=len(st['inputs']) or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict):raise ValueError('environment metadata requires exact selected roles and one output')
        if mode=='environment-frame-plan':
            if st.get('diagnostic') is not True or len(st['inputs']) not in (2,3):raise ValueError('environment frame plan is diagnostic only')
            EF.declaration(makes[0])
        else:
            if st.get('diagnostic') or len(st['inputs'])<3 or set(makes[0])!={'id','kind','path'} or not RO.matches(makes[0],dict(id=makes[0]['id'],kind=EF.LIGHT,path=EF.LIGHT_PATH)):raise ValueError('exact non-diagnostic signed author light design import required')
        return mode
    if mode==RANK_PROVIDER_MODE:
        from render import ranked_candidate as RC
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or len(st['inputs'])!=3 or len(set(st['inputs']))!=3 or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or set(makes[0])!={'id','kind','path'} or (makes[0]['kind'],makes[0]['path'])!=(RC.PROVIDER,RC.PROVIDER_PATH):raise ValueError('rank provider requires exact diagnostic metadata and three explicit selected source roles')
        return mode
    if mode in RANK_MODES:
        from render import depth_rank_worker as DR
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or not st['inputs'] or not isinstance(makes,list) or len(makes)!=1:raise ValueError('rank worker requires exact diagnostic stage')
        DR.declaration(mode,makes[0])
        return mode
    if mode==APPROVED_RENDER_REQUEST_MODE:
        from render import request_production as ARQ
        ins=st.get('inputs')
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)<5 or len(set(ins))!=len(ins) or not st.get('guard_inputs') or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact current approved render-request and guard roles required')
        ARQ.declaration(makes[0]);return mode
    if mode==RECURRING_STATE_MODE:
        from studio import recurring_state_work_record as RS
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)!=4 or len(ins)!=len(set(ins)) or not isinstance(o,dict) or o!=RS.declaration(o.get('id')):raise ValueError('exact draft recurring chapter state work roles required')
        return mode
    if mode==PANEL_STATE_MODE:
        from studio import panel_state_work_record as PS
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)!=2 or len(ins)!=len(set(ins)) or not isinstance(o,dict) or o!=PS.declaration(o.get('id')):raise ValueError('exact draft chapter panel-state work roles required')
        return mode
    if mode==POPULATION_MODE:
        from studio import population_work_record as PW
        ins=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins) not in (2,3,4) or len(ins)!=len(set(ins)) or not isinstance(o,dict) or o!=PW.declaration(o.get('id')):raise ValueError('exact draft source population work order roles required')
        return mode
    if mode in NORMALIZATION_MODES:
        from studio import source_normalization as SN
        ins=st.get('inputs')
        if st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins) not in {'normalize-source':(1,2),'normalize-reading':(5,6,7,8,10),'compile-plan':(6,7,8,9,10,11,12,14),'reader-work-orders':(3,4)}[mode] or len(ins)!=len(set(ins)) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact trusted normalization selected roles required')
        SN.declaration(mode,makes[0]);return mode
    if mode in READER_PROTOCOL_MODES:
        from studio import reader_commit_reveal as RC
        n=st.get("inputs");want=3 if mode==RC.COMMIT_SET else 5 if mode==RC.REVEAL_SET else 1
        if st.get("diagnostic") or st.get("guard_inputs") or st.get("cwd",".")!="." or not isinstance(n,list) or len(n)!=want or len(set(n))!=want or not isinstance(makes,list) or len(makes)!=1:raise ValueError("exact non-draft addressed reader commitment/reveal role roster required")
        RC.declaration(mode,makes[0]);return mode
    if mode==APPROVED_CHAPTER_COVERAGE_MODE:
        from series import approved_chapter_coverage as AC
        n=st.get("inputs")
        if st.get("diagnostic") or st.get("guard_inputs") or st.get("cwd",".")!="." or not isinstance(n,list) or len(n)!=5 or len(set(n))!=5 or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or makes[0]!=AC.declaration(makes[0].get("id")):raise ValueError("exact independent current original chapter/plan coverage required")
        return mode
    if mode==SOURCE_INTEGRITY_MODE:
        from series import source_integrity as SI
        ins=st.get("inputs")
        if st.get("diagnostic") is not True or st.get("guard_inputs") or st.get("cwd",".")!="." or not isinstance(ins,list) or len(ins)<3 or len(ins)!=len(set(ins)) or not isinstance(makes,list) or len(makes)!=1:raise ValueError("exact diagnostic direct original source integrity only")
        SI.declaration(makes[0]);return mode
    if mode in (SERIES_RESEARCH_MODE,SERIES_CONTINUITY_MODE):
        from series import research_record as SR,research_continuity as SH
        ins=st.get('inputs')
        if st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins) not in ((2,) if mode==SERIES_RESEARCH_MODE else (1,2)) or len(set(ins))!=len(ins) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact chapter source/package or consecutive research roles')
        (SR if mode==SERIES_RESEARCH_MODE else SH).declaration(makes[0]);return mode
    if mode==NATIVE_TURN_AUTHORITY_MODE:
        from motion import native_turn_authority as NTSA
        ins=st.get('inputs')
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)!=7 or len(set(ins))!=7 or not all(type(x) is str and x for x in ins) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact diagnostic native turn source authority seven selected roles required')
        NTSA.declaration(makes[0]);return mode
    if mode==NARRATOR_BODY_CANDIDATE:
        ins=st.get('inputs')
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)!=4 or len(set(ins))!=4 or not all(type(i) is str and i for i in ins) or not isinstance(makes,list) or len(makes)!=1 or set(makes[0])!={'id','kind','path'} or (makes[0]['kind'],makes[0]['path'])!=(NARRATOR_BODY_CANDIDATE,'narrator-body-review.json'):raise ValueError('exact independently authored narrator body review candidate requires four selected roles')
        return mode
    if mode==NARRATOR_BODY_MODE:
        ins=st.get('inputs')
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins)!=5 or len(set(ins))!=5 or not all(type(i) is str and i for i in ins) or not isinstance(makes,list) or len(makes)!=1 or set(makes[0])!={'id','kind','path'} or (makes[0]['kind'],makes[0]['path'])!=(NARRATOR_BODY_MODE,'narrator-disposition.json'):raise ValueError('exact diagnostic narrator disposition requires five selected roles')
        return mode
    if mode in CHAPTER_WORLD_MODES:
        from world import chapter_scene_world_record as CWR
        ins=st.get('inputs')
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(ins,list) or not ins or len(ins)!=len(set(ins)) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact diagnostic scene world roles required')
        CWR.declaration(mode,makes[0]);return mode
    if mode in CHAPTER_NATIVE_MODES:
        from plan import chapter_native_record as NR
        ins=st.get('inputs')
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(ins,list) or not ins or len(ins)!=len(set(ins)) or not isinstance(makes,list) or len(makes)!=1:raise ValueError('exact diagnostic native scene roles required')
        NR.declaration(mode,makes[0]);return mode
    if mode==CHAPTER_COVERAGE_MODE:
        from series import chapter_coverage_record as CC
        ins=st.get('inputs')
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(ins,list) or len(ins) not in (4,5) or len(ins)!=len(set(ins)) or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or set(makes[0])!={'id','kind','path'} or (makes[0]['kind'],makes[0]['path'])!=(CC.KIND,CC.PATH):raise ValueError('exact diagnostic chapter coverage roles required')
        return mode
    if mode in CHAPTER_SCENE_MODES:
        from plan import chapter_scene_record as worker
        k,p=worker.MODES[mode]
        if mode==worker.REPLAY and isinstance(makes,list) and len(makes)==1 and isinstance(makes[0],dict) and makes[0].get('id')=='prior-chapter-source-record':p='prior-chapter-source-record.json'
        if (mode!=worker.REPLAY and st.get('diagnostic') is not True) or st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or not st['inputs'] or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or set(makes[0])!={'id','kind','path'} or (makes[0]['kind'],makes[0]['path'])!=(k,p):raise ValueError('chapter scene coordinator must remain exact diagnostic metadata except approved current source replay')
        return mode
    if mode==ACTOR_PERCEPTION_MODE:
        from world import actor_perception as AP
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<8 or len(set(n))!=len(n) or not isinstance(o,dict) or o!=AP.declaration(o.get('id')):raise ValueError('exact diagnostic actor-relative source perception scope required')
        return mode
    if mode==WORLD_GEOMETRY_ROLE_MODE:
        from world import geometry_roles as WG
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=4 or len(set(n))!=4 or not isinstance(o,dict) or o!=WG.declaration(o.get('id')):raise ValueError('exact diagnostic source world geometry scope required')
        return mode
    if mode==RENDERER_ADVICE_MODE:
        from studio import renderer_profile_advice as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n) not in (4,5) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact diagnostic source renderer recommendation scope required')
        return mode
    if mode==DEPARTMENT_ROSTER_MODE:
        from studio import department_work_roster_record as DWR
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n) not in (2,4) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=DWR.declaration(o.get('id')):raise ValueError('exact diagnostic current source department work roster required')
        return mode
    if mode==BACKGROUND_SEED_MODE:
        from world import environment_layout_seed as ES
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=1 or not isinstance(o,dict) or o!=ES.declaration(o.get('id')):raise ValueError('exact diagnostic background authoring source request required')
        return mode
    if mode==SCENE_ACTOR_INTRINSIC_MODE:
        from assets import scene_actor_intrinsic as A
        n=st.get("inputs");o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get("diagnostic") or st.get("guard_inputs") or st.get("cwd",".")!="." or not isinstance(n,list) or len(n)<8 or (len(n)-3)%5 or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get("id")):raise ValueError("exact non-draft all-source actor intrinsic binding scope required")
        return mode
    if mode==CHAPTER_ORDINARY_ACTOR_MODE:
        from assets import chapter_scene_ordinary_actor_binding as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<9 or (len(n)-4)%5 or any(not isinstance(i,str) for i in n) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private non-draft chapter ordinary actor package required')
        return mode
    if mode==SCENE_ORDINARY_ACTOR_MODE:
        from assets import scene_ordinary_actor_binding as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<9 or (len(n)-4)%5 or any(not isinstance(i,str) for i in n) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private non-draft ordinary local actor asset scope required')
    if mode in SCENE_ORDINARY_MOTION_MODES:
        from motion import scene_ordinary_motion as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<(8 if mode==A.MOTION else 5) or (mode==A.MOTION and (len(n)-5)%3) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(mode,o.get('id')):raise ValueError('exact private non-draft same-source ordinary native scope required')
        if mode==A.CAMERA and (not isinstance(st.get('guard_inputs'),list) or len(st['guard_inputs']) not in (len(n)-4,len(n)-3)):raise ValueError('exact one selected rig articulation guard per local camera, optional conditional turn force only')
        return mode
    if mode in SCENE_ORDINARY_GEOMETRY_MODES:
        from motion import scene_ordinary_geometry as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=(2 if mode==A.LAYOUT else 3) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(mode,o.get('id')):raise ValueError('exact private non-draft same-source ordinary local geometry scope required')
        return mode
    if mode==SCENE_ORDINARY_PLAN_MODE:
        from studio import scene_ordinary_plan as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=1 or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private non-draft approved source-local ordinary plan scope required')
        return mode
    if mode==SCENE_FINISHING_WORK_MODE:
        from finish import scene_finishing_work as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=2 or len(set(n))!=2 or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private diagnostic local finishing work scope required')
        return mode
    if mode==SCENE_GLOBAL_DEPARTMENT_JOIN_MODE:
        from studio import scene_global_department_join as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<7 or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private diagnostic complete source-global department join required')
        return mode
    if mode==SCENE_ENVIRONMENT_ROSTER_MODE:
        from world import scene_environment_roster as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<3 or len(n)%2!=1 or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private diagnostic complete local environment roster required')
        return mode
    if mode==SCENE_ENVIRONMENT_VIEW_MODE:
        from world import scene_environment_views as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=2 or len(set(n))!=2 or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private diagnostic local environment view-work required')
        return mode
    if mode==SCENE_ENVIRONMENT_MODE:
        from world import scene_environment_input as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=3 or len(set(n))!=3 or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private diagnostic local environment input scope required')
        return mode
    if mode==SCENE_GLOBAL_PHYSICAL_WORK_MODE:
        from motion import scene_global_physical_work as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<2 or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private diagnostic source-global physical work roster scope required')
        return mode
    if mode==SCENE_GLOBAL_ACTOR_WORK_MODE:
        from assets import scene_actor_global_work as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<2 or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private diagnostic source-global actor work roster scope required')
        return mode
    if mode==SCENE_ACTOR_VIEW_WORK_MODE:
        from assets import scene_actor_view_work as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=2 or len(set(n))!=2 or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private diagnostic source-local actor view work scope required')
        return mode
    if mode==SCENE_ACTOR_DRAWING_WORK_MODE:
        from assets import scene_actor_drawing_work as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<6 or len(n)%2 or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private diagnostic source-local actor drawing work scope required')
        return mode
    if mode==SCENE_RUNTIME_CAMERA_MODE:
        from motion import scene_runtime_camera as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<5 or len(n)%2!=1 or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private diagnostic local runtime camera/world scope required')
        return mode
    if mode==SCENE_RUNTIME_ACOUSTIC_WORK_MODE:
        from finish import scene_runtime_acoustic_work as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=1 or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private diagnostic runtime acoustic work scope required')
        return mode
    if mode==SCENE_RUNTIME_SOUND_ROSTER_MODE:
        from finish import scene_runtime_sound_roster as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<1 or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private diagnostic runtime sound roster scope required')
        return mode
    if mode==CHAPTER_LOCAL_AUDIO_INTENT_MODE:
        from finish import chapter_local_audio_intent as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n) not in (3,4) or any(not isinstance(i,str) for i in n) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact approved chapter local audio intent declaration required')
        return mode
    if mode==CHAPTER_LOCAL_AUDIO_WORK_MODE:
        from finish import chapter_local_audio_work as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n) not in (3,4) or any(not isinstance(i,str) for i in n) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact diagnostic canonical chapter local audio work declaration required')
        return mode
    if mode==CHAPTER_GLOBAL_AUDIO_WORK_MODE:
        from finish import chapter_global_audio_work as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=2 or any(not isinstance(i,str) for i in n) or len(set(n))!=2 or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact diagnostic canonical chapter audio work declaration required')
        return mode
    if mode==CHAPTER_SCENE_COMPLETION_MODE:
        from studio import chapter_scene_completion as CSCO
        return CSCO.validate_stage(st)
    if mode==CHAPTER_GLOBAL_STATE_MODE:
        from world import chapter_global_state_admission as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<2 or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private chapter global state admission required')
        return mode
    if mode==CHAPTER_GLOBAL_SOURCE_MODE:
        from studio import chapter_global_source_scope as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<3 or len(n)%2!=1 or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact non-draft whole canonical chapter source roster required')
        return mode
    if mode==GLOBAL_STATE_ADMISSION_MODE:
        from world import scene_global_state_admission as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<2 or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact non-draft whole-source state admission required')
        return mode
    if mode in CHAPTER_NARRATOR_MODES:
        from narration import chapter_scene_narration_record as N
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=(3 if mode==N.REQUEST else 2) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=N.declaration(mode,o.get('id')):raise ValueError('exact non-draft chapter narrator timing stage required')
        return mode
    if mode in GLOBAL_NARRATOR_MODES+GLOBAL_AUDIO_MIX_MODES+(GLOBAL_AUDIO_ADMISSION_MODE,):
        from narration import global_narrator_production as N
        from finish import scene_global_audio_production as A,scene_global_audio_mix as M
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        want=(N.declaration(mode,o.get('id')) if mode in GLOBAL_NARRATOR_MODES else M.declaration(mode,o.get('id')) if mode in GLOBAL_AUDIO_MIX_MODES else A.declaration(o.get('id'))) if isinstance(o,dict) else None
        count_ok=isinstance(n,list) and (len(n)==4 if mode==N.REQUEST else len(n)==2 if mode in (N.NARRATOR,M.MASTER) else len(n)>=2 if mode==M.PCM else len(n)>=4)
        from studio import chapter_sound_requests as sound
        guard_ok = not st.get('guard_inputs') or (mode == M.PCM and sound.pcm_guard_shape(st))
        if st.get('diagnostic') or not guard_ok or st.get('cwd','.')!='.' or not count_ok or len(set(n))!=len(n) or o!=want:raise ValueError('exact non-draft whole-source global audio stage required')
        return mode
    if mode in GLOBAL_VISUAL_MODES:
        from film import scene_global_visual_master as G,scene_global_visual_review as Q
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or any(not isinstance(i,str) for i in n) or len(set(n))!=len(n) or (len(n)<2 if mode==G.CLIP else len(n)!=2 if mode==G.MASTER else len(n)!=3) or not isinstance(o,dict) or o!=(Q.declaration(o.get('id'),o.get('fps')) if mode==Q.MODE else G.declaration(mode,o.get('id'),o.get('fps'))):raise ValueError('exact signed whole-source visual per-rate scope required')
        return mode
    if mode in GLOBAL_FINAL_PLAYBACK_MODES:
        from film import scene_global_final_review as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=3 or any(not isinstance(i,str) for i in n) or len(set(n))!=3 or not isinstance(o,dict) or o!=A.declaration(mode,o.get('id'),o.get('fps')):raise ValueError('exact whole-source final mixed playback declaration required')
        return mode
    if mode in GLOBAL_MUX_MODES:
        from film import scene_global_mux as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=len(A.BASE)+GLOBAL_MUX_MODES.index(mode) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(mode,o.get('id'),o.get('fps')):raise ValueError('exact whole-source approved AV mux declaration required')
        return mode
    if mode==SCENE_GLOBAL_VISUAL_ADMISSION_MODE:
        from film import scene_global_visual_admission as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<10 or (len(n)-1)%9 or any(not isinstance(i,str) for i in n) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact signed whole-source ordinary visual admission source scope required')
        return mode
    if mode==SCENE_GLOBAL_AUDIO_ASSEMBLY_MODE:
        from finish import scene_global_audio_assembly as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<3 or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact diagnostic global audio assembly required')
        return mode
    if mode==SCENE_LOCAL_EFFECTS_MASTER_MODE:
        from finish import scene_local_effects_master as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=9 or len(set(n))!=9 or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact approved local effects master required')
        return mode
    if mode==SCENE_LOCAL_AUDIO_INTENT_MODE:
        from finish import scene_local_audio_intent as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=2 or len(set(n))!=2 or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact approved-source local audio intent required')
        return mode
    if mode==SCENE_RUNTIME_SOUND_MODE:
        from finish import scene_runtime_sound as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n) not in (3,4) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private diagnostic runtime sound scope required')
        return mode
    if mode==SCENE_DEPARTMENT_JOIN_MODE:
        from studio import scene_department_join as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=9 or len(set(n))!=9 or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private diagnostic all source-local department roles required')
        return mode
    if mode==SCENE_RUNTIME_CALIBRATION_MODE:
        from motion import scene_runtime_physical_intake as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=2 or len(set(n))!=2 or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private diagnostic local calibration work plus independent raw calibration scope required')
        return mode
    if mode==SCENE_RUNTIME_PHYSICAL_MODE:
        from motion import scene_runtime_physical_work as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=1 or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private diagnostic local physical work sole candidate required')
        return mode
    if mode==SCENE_RUNTIME_MOTION_MODE:
        from motion import scene_runtime_motion as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<5 or len(n)%2!=1 or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private diagnostic local runtime motion scope required')
        return mode
    if mode in SCENE_RUNTIME_MODES:
        from motion import scene_runtime as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=(2 if mode==A.STAGE else 1) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(mode,o.get('id')):raise ValueError('exact signed local runtime plan/stage scope required')
        return mode
    if mode in SCENE_LOCAL_METRIC_MODES:
        from motion import scene_local_metric as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or (len(n)!=1 if mode==A.RETURN else len(n)<8) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(mode,o.get('id')):raise ValueError('exact signed local metric review/return scope required')
        return mode
    if mode in PERFORMANCE_REFERENCE_MODES:
        from assets import performance_reference_assets as A
        n=st.get("inputs");o=makes[0] if isinstance(makes,list) and len(makes)==1 else None;g=st.get("guard_inputs",[])
        if st.get("diagnostic") or st.get("cwd",".")!="." or not isinstance(g,list) or len(set(g))!=len(g) or (mode!=A.JOBS and g) or not isinstance(n,list) or not all(isinstance(i,str) for i in n+g) or len(set(n))!=len(n) or set(n)&set(g) or not isinstance(o,dict) or o!=A.declaration(mode,o.get("id"),o.get("job")):raise ValueError("exact signed current performance reference roles required")
        if (mode==A.REQUEST and len(n)<5) or (mode==A.JOBS and len(n)<2) or (mode in (A.OBS,A.APPROVED,A.REUSE) and len(n)!={A.OBS:3,A.APPROVED:1,A.REUSE:2}[mode]):raise ValueError("incomplete current supplemental performance reference scope")
        return mode
    if mode==SCENE_PERFORMANCE_WORK_MODE:
        from assets import scene_performance_work as A
        n=st.get("inputs");o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get("diagnostic") or st.get("guard_inputs") or st.get("cwd",".")!="." or not isinstance(n,list) or len(n)!=len(A.ROLES) or not all(isinstance(i,str) for i in n) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get("id")):raise ValueError("exact signed source-local performance asset work and reviewed timing scope required")
        return mode
    if mode==SCENE_METRIC_WORK_MODE:
        from plan import scene_metric_work as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=3 or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact signed current scene-local metric work scope required')
        return mode
    if mode==TYPED_SCENE_INTRINSIC_MODE:
        from plan import scene_intrinsic_binding as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n) not in (2,3) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact signed current combined intrinsic actor/prop source scope required')
        return mode
    if mode in TYPED_SCENE_PROP_MODES:
        from world import scene_prop_intrinsic as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or (len(n)!=1 if mode==A.BIND else len(n)<4 or len(n)%2!=0) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(mode,o.get('id')):raise ValueError('exact non-draft current scene prop intrinsic review/binding scope required')
        return mode
    if mode in (ORIGINAL_INTENT_MODE,SCENE_DESIGN_INTENT_MODE):
        if mode==ORIGINAL_INTENT_MODE:from assets import original_design_intent_worker as A
        else:from assets import scene_design_intent_worker as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=4 or len(set(n))!=4 or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact non-draft original source-first owner choices scope required')
        return mode
    if mode in CHAPTER_RUNTIME_MODES+CHAPTER_ORDINARY_MODES:
        from motion import chapter_scene_runtime as R
        from studio import chapter_scene_ordinary as O
        A=R if mode in R.MODES else O
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        counts={R.REVIEW:1,R.PLAN:1,R.STAGE:2,O.PLAN:1,O.LAYOUT:2,O.STAGE:3}
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=counts[mode] or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(mode,o.get('id')):raise ValueError('exact private chapter source-local runtime/ordinary declaration required')
        return mode
    if mode in CHAPTER_LOCAL_METRIC_MODES:
        from motion import chapter_scene_local_metric as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or (len(n)!=1 if mode==A.RETURN else len(n)<9) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(mode,o.get('id')):raise ValueError('exact current non-draft chapter local metric review/return required')
        return mode
    if mode==CHAPTER_INTRINSIC_METRIC_MODE:
        from plan import chapter_scene_intrinsic_metric_work as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n) not in (3,4,5) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact current non-draft chapter intrinsic metric work source required')
        return mode
    if mode in CHAPTER_ENV_INTRINSIC_MODES:
        from world import chapter_environment_intrinsic as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or (len(n)!=1 if mode==A.BIND else len(n)<3) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(mode,o.get('id')):raise ValueError('exact current non-draft chapter environment documentary documentary scope required')
        return mode
    if mode in CHAPTER_PROP_INTRINSIC_MODES:
        from world import chapter_scene_prop_intrinsic as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or (len(n)!=1 if mode==A.BIND else len(n)<4 or len(n)%2!=0) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(mode,o.get('id')):raise ValueError('exact current non-draft chapter prop intrinsic documentary scope required')
        return mode
    if mode in CHAPTER_ACTOR_INTRINSIC_MODES:
        from assets import chapter_scene_actor_intrinsic as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or (len(n)!=1 if mode==A.BIND else len(n)<6 or (len(n)-1)%5!=0) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(mode,o.get('id')):raise ValueError('exact signed chapter actor intrinsic package/review required')
        return mode
    if mode in CHAPTER_DESIGN_MODES:
        from assets import chapter_scene_design_dispatch as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or (len(n)!=5 if mode==A.REQUEST else len(n)<2) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(mode,o.get('id')):raise ValueError('exact signed current chapter design request/job scope required')
    if mode==SOURCE_WEATHER_WORK_MODE:
        from world import source_weather_work as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n) not in (2,3,4,5) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private source-weather diagnostic work scope required')
        return mode
    if mode==CHAPTER_ENVIRONMENT_MODE:
        from world import chapter_environment_scope as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=2 or len(set(n))!=2 or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private diagnostic chapter environment work scope required')
        return mode
    if mode==CHAPTER_LOCAL_SCOPE_MODE:
        from plan import chapter_scene_metric_scope as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=3 or len(set(n))!=3 or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact private diagnostic canonical chapter metric scope required')
        return mode
    if mode in CHAPTER_SCENE_ASSET_MODES:
        from series import chapter_scene_asset_source as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=(5 if mode==A.SOURCE else 1) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(mode,o.get('id')):raise ValueError('exact current independently reviewed chapter-origin scene asset source/work required')
        return mode
    if mode in TYPED_SCENE_SOURCE_MODES:
        from series import scene_asset_source as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=(3 if mode==A.SOURCE else 1) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(mode,o.get('id')):raise ValueError('exact non-draft original scene source design metadata scope required')
        return mode
    if mode==TYPED_STORY_ASSET_MODE:
        from plan import story_scene_asset_binding as A
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<3 or len(set(n))!=len(n) or not isinstance(o,dict) or o!=A.declaration(o.get('id')):raise ValueError('exact diagnostic scene global asset binding inputs required')
        return mode
    if mode==SCENE_LOCAL_NARRATION_MODE:
        from narration import scene_local_timing as T
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=2 or len(set(n))!=2 or not isinstance(o,dict) or o!=T.declaration(o.get('id')):raise ValueError('exact private diagnostic local narrator timing scope required')
        return mode
    if mode==SCENE_NARRATION_REVIEW_MODE:
        from narration import scene_narration_review as T
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=2 or len(set(n))!=2 or not isinstance(o,dict) or o!=T.declaration(o.get('id')):raise ValueError('exact private diagnostic global narrator review scope required')
        return mode
    if mode==SCENE_NARRATION_PRE_NATIVE_MODE:
        from narration import scene_narration_pre_native as T
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=3 or len(set(n))!=3 or not isinstance(o,dict) or o!=T.declaration(o.get('id')):raise ValueError('exact pre-native source narrator requirements scope required')
        return mode
    if mode==SCENE_NARRATION_MODE:
        from narration import scene_narration_record as T
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=2 or len(set(n))!=2 or not isinstance(o,dict) or o!=T.declaration(o.get('id')):raise ValueError('exact diagnostic scene narrator metadata scope required')
        return mode
    if mode==TYPED_STORY_SOUND_MODE:
        from finish import source_scene_sound_record as T
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<4 or len(set(n))!=len(n) or not isinstance(o,dict) or o!=T.declaration(o.get('id')):raise ValueError('exact diagnostic local scene sound scope required')
        return mode
    if mode==TYPED_STORY_NATIVE_MODE:
        from plan import story_scene_native_candidate as T
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<5 or len(set(n))!=len(n) or not isinstance(o,dict) or o!=T.declaration(o.get('id')):raise ValueError('exact diagnostic scene-local native inputs required')
        return mode
    if mode in (TYPED_STORY_JOBS_MODE,TYPED_STORY_JOIN_MODE,FINITE_FRACTURE_MODE):
        from plan import story_scene_jobs_record as SJ,story_scene_join_record as SC
        from world import finite_fracture as FF
        u={TYPED_STORY_JOBS_MODE:SJ,TYPED_STORY_JOIN_MODE:SC,FINITE_FRACTURE_MODE:FF}[mode]
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None;count=5 if mode==FINITE_FRACTURE_MODE else 1
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=count or len(set(n))!=count or not isinstance(o,dict) or o!=u.declaration(o.get('id')):raise ValueError('exact diagnostic source-bound typed scene or finite environment scope required')
        return mode
    if mode==TYPED_STORY_SCENE_MODE:
        from plan import story_scene_record as SR
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=2 or len(set(n))!=2 or not isinstance(o,dict) or o!=SR.declaration(o.get('id')):raise ValueError('exact diagnostic separately scoped original story scenes required')
        return mode
    if mode in ENV_REUSE_MODES:
        from assets import environment_reuse_catalog as ER
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        count={ER.PRIOR:2,ER.CANDIDATE:4,ER.ADOPTION:1}[mode]
        if st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=count or len(set(n))!=count or not isinstance(o,dict) or o!=ER.declaration(mode,o.get('id')):raise ValueError('exact historical environment documentary scope required')
        return mode
    if mode==FINITE_OCCLUSION_MODE:
        from world import finite_occlusion as FO
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n) not in (5,6) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=FO.declaration(o.get('id')):raise ValueError('exact diagnostic source finite occlusion scope required')
        return mode
    if mode in PROP_ACTOR_SEMANTICS_MODES:
        from render import ordinary_prop_actor_semantics as AS
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<9 or len(set(n))!=len(n) or not isinstance(o,dict):raise ValueError('exact private prop actor semantic scope')
        clock=None if mode==AS.SEQUENCE else dict(shot=o['shot'],frame=o['frame'],i=o['frames'][0],fps=[o['fps'],1])
        if o!=AS.declaration(mode,o.get('id'),clock):raise ValueError('foreign native prop actor semantic declaration')
        return mode
    if mode in PROP_SCENE_MEDIA_MODES:
        from render import ordinary_prop_scene_media as PM
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None;count=2 if mode in (PM.VISIBLE,PM.JOB) else 3 if mode==PM.AMODAL else 4
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=count or len(set(n))!=count or not isinstance(o,dict):raise ValueError('exact private independent prop scene materialization scope')
        if set(o)!={'id','kind','path','draws','shot','frames','fps','frame','logical'} or o['kind']!=mode or not design_draws(o['draws']) or type(o['fps']) is not int or o['fps'] not in (24,48,60) or type(o['frame']) is not int or o['frame']<0 or o['frames']!=[o['frame']*(240//o['fps']),o['frame']*(240//o['fps'])+1] or not isinstance(o['logical'],str) or not o['logical'] or not isinstance(o['shot'],str) or not o['shot'] or o['path']!=o['id']+'/'+mode+'-'+o['draws']['item']+('.json' if mode==PM.JOB else '.png'):raise ValueError('foreign distinct prop scene native materialization declaration')
        return mode
    if mode in PROP_PLAYBACK_MODES:
        from film import ordinary_prop_playback as PB
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(set(n))!=len(n) or len(n) not in ({PB.JOB:(11,12),PB.REVIEW:(3,),PB.OWNER_JOB:(4,)}[mode]) or not isinstance(o,dict) or o!=PB.declaration(mode,o.get('id'),o.get('fps')):raise ValueError('exact signed distinct audiovisual playback and owner preparation scope required')
        return mode
    if mode in PROP_MASTER_MODES:
        from film import ordinary_prop_master as PM
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or len(st.get('guard_inputs',[])) not in (0,2,3) or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=10+PROP_MASTER_MODES.index(mode) or len(set(n))!=len(n) or not isinstance(o,dict) or o!=PM.declaration(mode,o.get('id'),o.get('fps')):raise ValueError('exact signed distinct prop mixed-master source and native rate required')
        return mode
    if mode in PROP_VISUAL_STORY_MODES:
        from render import ordinary_prop_visual_story_review as VS
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        ok=isinstance(n,list) and len(n)==len(set(n)) and (len(n)>=14 if mode==VS.JOB else len(n)==2)
        if st.get('diagnostic') or (len(st.get('guard_inputs',[]))!=1 if mode==VS.JOB else bool(st.get('guard_inputs'))) or st.get('cwd','.')!='.' or not ok or not isinstance(o,dict) or o!=VS.declaration(mode,o.get('id')):raise ValueError('exact private independent whole visual story scope required')
        return mode
    if mode in PROP_SCENE_MODES:
        from render import ordinary_prop_scene_bridge as SB
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        count_ok=isinstance(n,list) and len(n)==len(set(n)) and (len(n)==9 if mode==SB.ACQ else len(n)>=9 if mode==SB.FRAME else len(n)>=10)
        if st.get('diagnostic') or (len(st.get('guard_inputs',[]))!=2 if mode==SB.RENDERED else bool(st.get('guard_inputs'))) or st.get('cwd','.')!='.' or not count_ok or not isinstance(o,dict) or o!=SB.declaration(mode,o.get('id'),None if mode==SB.RENDERED else SB.clock(o)):raise ValueError('exact private distinct whole prop scene proof required')
        return mode
    if mode==PROP_VISUAL_MODE:
        from film import ordinary_prop_visual_video as PV
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=4 or len(set(n))!=4 or not isinstance(o,dict):raise ValueError('exact private distinct prop visual clip scope required')
        PV.declaration(o);return mode
    if mode==SOURCE_REACTION_MODE:
        from world import source_reaction_scope as SR
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)<11 or len(set(n))!=len(n) or not isinstance(o,dict) or o!=SR.declaration(o.get('id')):raise ValueError('exact current source/native reaction scope required')
        return mode
    if mode in SOURCE_PERFORMANCE_MODES:
        from motion import source_performance as SF
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        count=(4,) if mode==SF.KIND else (5,6,7,8)
        if bool(st.get('diagnostic'))!=(mode==SF.TREAT) or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n) not in count or len(set(n))!=len(n) or not isinstance(o,dict) or o!=SF.declaration(mode,o.get('id')):raise ValueError('exact independently read source performance intent required')
        return mode
    if mode==NATIVE_OBLIGATION_MODE:
        from studio import native_obligation_intent as NOI
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=5 or len(set(n))!=5 or not isinstance(o,dict) or not RO.matches(o,NOI.declaration(o.get('id'))):raise ValueError('exact non-draft native obligation intent required')
        return mode
    if mode==NATIVE_PROP_FORCE_MODE:
        from world import native_prop_contact_force as NF
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not isinstance(n,list) or len(n)!=5 or len(set(n))!=5 or not isinstance(o,dict) or o!=NF.declaration(o.get('id')):raise ValueError('exact current private native prop force scope required')
        return mode
    if mode in ORDINARY_PROP_AMODAL_MODES:
        from render import ordinary_prop_amodal as PA
        n=st.get('inputs');o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        length_ok=isinstance(n,list) and len(n)==len(set(n)) and (len(n)>=6 if mode==PA.JOB else len(n)>=4 if mode==PA.ALL else len(n)==2)
        if st.get('diagnostic') or st.get('guard_inputs') or st.get('cwd','.')!='.' or not length_ok or not isinstance(o,dict) or o!=PA.declaration(mode,o.get('id'),None if mode==PA.ALL else PA.clock_of(o),o.get('logical')):raise ValueError('exact private independent prop scope required')
        return mode
    if mode in ORDINARY_PROP_PROOF_MODES+ORDINARY_PROP_RUNTIME_MODES:
        from render import ordinary_prop_proof as PP,ordinary_prop_runtime as RT
        n=st.get("inputs");want=3 if mode==PP.SCENE else 5 if mode==PP.CANDIDATE else 6
        o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get("diagnostic") or st.get("guard_inputs") or st.get("cwd",".")!="." or not isinstance(n,list) or len(n)!=want or len(set(n))!=want or not isinstance(o,dict) or o!=(RT.backend_declaration(o.get("id")) if mode==RT.KIND else PP.declaration(mode,o.get("id"))):raise ValueError("exact signed future prop runtime/scene/readback roles required")
        return mode
    if mode in (ORDINARY_PROP_RASTER_MODE,ORDINARY_PROP_LEDGER_MODE):
        from render import prop_raster_requests as PR,ordinary_prop_ledger as OPL
        n=st.get("inputs");o=makes[0] if isinstance(makes,list) and len(makes)==1 else None
        if st.get("diagnostic") or st.get("guard_inputs") or st.get("cwd",".")!="." or not isinstance(n,list) or len(set(n))!=len(n) or not isinstance(o,dict):raise ValueError("exact signed future ordinary prop declaration")
        if mode==ORDINARY_PROP_RASTER_MODE:
            f=o.get("frames");need=isinstance(f,list) and len(f)==2 and type(f[0]) is int and f[0]>=0 and f[0]==f[1] and len(n)==3 and o.get("fps") in (24,48,60) and isinstance(o.get("shot"),str) and o["shot"] and isinstance(o.get("logical"),str) and o["logical"]
            if not need or o!=PR.output(PR.ORDINARY_RAW,o.get("id"),dict(rate=str(o["fps"]),shot=o["shot"],i=f[0]),o["logical"]):raise ValueError("exact scoped whole-prop raster declaration required")
        elif len(n)<4 or o!=OPL.declaration(o.get("id")):raise ValueError("exact complete ordinary prop ledger declaration required")
        return mode
    if mode==PROP_RASTER_REQUEST_MODE:
        from render import prop_raster_requests as PR
        n=st.get("inputs")
        if st.get("diagnostic") or st.get("guard_inputs") or st.get("cwd",".")!="." or not isinstance(n,list) or len(n)!=3 or len(set(n))!=3 or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or makes[0]!=PR.declaration(makes[0].get("id")):raise ValueError("exact approved prop raster request set required")
        return mode
    if mode==PROP_LAYER_MODE:
        from render import prop_layer_scope as PLS
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or len(st['inputs'])!=2 or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or makes[0]!=PLS.declaration(makes[0].get('id')):raise ValueError('exact native prop layer scope declaration required')
        return mode
    if mode==PROP_RENDER_MODE:
        from render import prop_render_work as PRW
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or len(st['inputs'])<5 or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or makes[0]!=PRW.declaration(makes[0].get('id')):raise ValueError('exact native approved prop render work scope required')
        return mode
    if mode in (NATIVE_WSP_MODE,APPROVED_DIRECTIVES_MODE):
        if mode==NATIVE_WSP_MODE:
            from world import source_proof as ws
            n=st.get('inputs');bad=not isinstance(n,list) or len(n)<6 or len(st.get('guard_inputs') or [])>1
        else:
            from world import approved_world_directives as ws
            n=st.get('inputs');bad=not isinstance(n,list) or len(n)!=5 or len(st.get('guard_inputs') or [])!=1
        if bad or st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or not RO.matches(makes[0],ws.declaration(mode,makes[0].get('id'))):raise ValueError('exact current native world source packet/directive declaration required')
        return mode
    if mode==STATE_JOIN_MODE:
        from world import approved_native_state_join as NJ
        n=st.get("inputs")
        if st.get("diagnostic") or st.get("guard_inputs") or st.get("cwd",".")!="." or not isinstance(n,list) or len(n)<=len(NJ.ROLES) or len(set(n))!=len(n) or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or not RO.matches(makes[0],NJ.declaration(makes[0].get("id"))):raise ValueError("exact approved native state/rig join required")
        return mode
    if mode in NATIVE_APERTURE_MODES:
        from world import native_aperture as NAP
        n=st.get("inputs");want=len(NAP.ROLE_REVIEW) if mode==NAP.REVIEW else 1
        if st.get("diagnostic") or st.get("guard_inputs") or st.get("cwd",".")!="." or not isinstance(n,list) or len(n)!=want or len(set(n))!=want or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or makes[0]!=NAP.declaration(mode,makes[0].get("id")):raise ValueError("exact independent non-draft finite aperture source role required")
        return mode
    if mode==APERTURE_BRIDGE_MODE:
        from motion import aperture_joint_bridge as CAP
        n=st.get("inputs")
        if st.get("diagnostic") is not True or st.get("guard_inputs") or st.get("cwd",".")!="." or not isinstance(n,list) or len(n)!=2 or len(set(n))!=len(n) or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or makes[0]!=CAP.declaration(makes[0].get("id")):raise ValueError("exact diagnostic source-bound bounded aperture continuous bridge candidate required")
        return mode
    if mode==APERTURE_READY_MODE:
        from motion import aperture_ready_arm as CAP
        n=st.get("inputs")
        if st.get("diagnostic") is not True or st.get("guard_inputs") or st.get("cwd",".")!="." or not isinstance(n,list) or len(n)!=2 or len(set(n))!=len(n) or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or makes[0]!=CAP.declaration(makes[0].get("id")):raise ValueError("exact diagnostic source-bound bounded aperture ready arm candidate required")
        return mode
    if mode==APERTURE_STANCE_MODE:
        from motion import aperture_stance as CAP
        n=st.get("inputs")
        if st.get("diagnostic") is not True or st.get("guard_inputs") or st.get("cwd",".")!="." or not isinstance(n,list) or len(n)<8 or len(set(n))!=len(n) or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or makes[0]!=CAP.declaration(makes[0].get("id")):raise ValueError("exact diagnostic source-bound bounded aperture stance candidate required")
        return mode
    if mode==COUPLED_APERTURE_MODE:
        from motion import coupled_aperture as CAP
        n=st.get("inputs")
        if st.get("diagnostic") is not True or st.get("guard_inputs") or st.get("cwd",".")!="." or not isinstance(n,list) or len(n)<7 or len(set(n))!=len(n) or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or makes[0]!=CAP.declaration(makes[0].get("id")):raise ValueError("exact diagnostic source-bound coupled aperture candidate required")
        return mode
    if mode==APERTURE_ADAPTER_MODE:
        from motion import aperture_adapter as AP
        n=st.get("inputs")
        if st.get("diagnostic") is not True or st.get("guard_inputs") or st.get("cwd",".")!="." or not isinstance(n,list) or len(n)<4 or len(set(n))!=len(n) or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or makes[0]!=AP.declaration(makes[0].get("id")):raise ValueError("exact diagnostic partial aperture motion candidate required")
        return mode
    if mode==APERTURE_MODE:
        from world import aperture_work as APW
        n=st.get("inputs")
        if st.get("diagnostic") is not True or st.get("guard_inputs") or st.get("cwd",".")!="." or not isinstance(n,list) or len(n)!=5 or len(set(n))!=5 or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or makes[0]!=APW.declaration(makes[0].get("id")):raise ValueError("exact diagnostic finite aperture work order required")
        return mode
    if mode==PRECIP_RETENTION_MODE:
        from world import precipitation_retention as PRM
        n=st.get("inputs")
        if st.get("diagnostic") is not True or st.get("guard_inputs") or st.get("cwd",".")!="." or not isinstance(n,list) or len(n)!=3 or len(set(n))!=3 or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or not RO.matches(makes[0],PRM.declaration(makes[0].get("id"))):raise ValueError("exact diagnostic conditional retention model role scope required")
        return mode
    if mode==QUAL_PRECIP_MODE:
        from finish import qualified_precipitation_work as QPW
        n=st.get("inputs")
        if st.get("diagnostic") is not True or st.get("guard_inputs") or st.get("cwd",".")!="." or not isinstance(n,list) or len(n)!=3 or len(set(n))!=3 or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or not RO.matches(makes[0],QPW.declaration(makes[0].get("id"))):raise ValueError("exact diagnostic qualified precipitation work scope required")
        return mode
    if mode in PRECIP_MODEL_MODES:
        from world import precipitation_model_qualification as PM
        n=st.get("inputs");bad=not isinstance(n,list) or len(n)!=len(set(n)) or (len(n)<=len(PM.BASE) if mode==PM.REQUEST else len(n)!=3)
        if bad or st.get("guard_inputs") or st.get("diagnostic") or st.get("cwd",".")!="." or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or not RO.matches(makes[0],PM.declaration(mode,makes[0].get("id"))):raise ValueError("exact non-draft precipitation documentary model role scope required")
        return mode
    if mode in AIR_MODEL_MODES:
        from world import air_model_qualification as AQ
        n=st.get('inputs');bad=not isinstance(n,list) or (len(n)!=len(AQ.ROLES) if mode==AQ.REQUEST else len(n)<3)
        if bad or st.get('guard_inputs') or st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or not RO.matches(makes[0],AQ.declaration(mode,makes[0].get('id'))):raise ValueError('exact current AIR material model request/calibration role scope required')
        return mode
    if mode in APPROVED_WIND_MODES:
        from world import approved_wind as aw
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or len(st['inputs'])!=len(aw.role_set(aw.KINDS[mode])) or st.get('guard_inputs') or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or not RO.matches(makes[0],aw.declaration(mode,makes[0].get('id'))):raise ValueError('exact current approved wind source/transition roles required')
        return mode
    if mode in APPROVED_WORLD_MODES:
        from world import approved_world_compile as awc
        if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or len(st['inputs'])!=(5 if mode=='approved-air-spec' else 4) or st.get('guard_inputs') or not isinstance(makes,list) or len(makes)!=1 or not RO.matches(makes[0],awc.declaration(mode,makes[0].get('id'))):raise ValueError('exact current approved world compiler roles required')
        return mode
    if mode in PERFORMANCE_MODES+CONTINUITY_MODES:
        if mode==APPROVED_CONTINUITY_COMPILE_MODE:
            from world import approved_continuity_compile as ac
            if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or len(st['inputs'])!=5 or len(st.get('guard_inputs') or [])>1 or not isinstance(makes,list) or len(makes)!=1 or set(makes[0])!={'id','kind','path'} or not RO.matches(makes[0],dict(id=makes[0]['id'],kind=ac.KIND,path=ac.PATH)):raise ValueError('exact approved source/native continuity compile roles')
            return mode
        if mode in CONTINUITY_MODES:
            from world import continuity_record as worker
        else:
            from finish import performance_record as worker
        k,p=worker.MODES[mode]
        if (bool(st.get('diagnostic')) if mode in CONTINUITY_APPROVED_MODES else st.get('diagnostic') is not True) or st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or not st['inputs'] or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or set(makes[0])!={'id','kind','path'} or not (RO.matches(makes[0],dict(id=makes[0]['id'],kind=k,path=p)) if mode in CONTINUITY_APPROVED_MODES else (makes[0]['kind'],makes[0]['path'])==(k,p)):raise ValueError('continuity/performance coordinator must remain exact metadata; only exact approved symbolic continuity metadata can be non-diagnostic')
        if mode=='source-continuity-requirements' and (len(st['inputs'])!=1 or len(st.get('guard_inputs') or [])>1):raise ValueError('exact approved source plan plus optional chapter coverage guard only')
        if mode=='approved-source-continuity' and (len(st['inputs'])!=2 or st.get('guard_inputs')):raise ValueError('exact current plan and source continuity requirements selected only')
        if mode=='approved-continuity-authoring' and (len(st['inputs'])!=4 or not isinstance(st.get('guard_inputs'),list) or len(st['guard_inputs'])!=1):raise ValueError('exact plan/stage/approved ledger/raw source plus one signed review guard required')
        return mode
    if mode in ('local-stems','local-master'):
        from finish import local_sfx_package as worker
        worker.declarations({'stages':[st]},mode,makes)
        if not st.get('inputs'):raise ValueError('local sound coordinator requires exact selected source roles')
        return mode
    if mode==DUCK_MODE:
        from finish import local_sfx_ducking as D
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or st.get('guard_inputs') or not isinstance(st.get('inputs'),list) or not st['inputs'] or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or set(makes[0])!={'id','kind','path'} or (makes[0]['kind'],makes[0]['path'])!=(D.KIND,D.PATH):raise ValueError('exact optional narration-protected duck diagnostic declaration required')
        return mode
    if mode=='sound-delivery-credit-work':
        from finish import sound_delivery_credit as SDC
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or not st['inputs'] or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or set(makes[0])!={'id','kind','path'} or (makes[0]['kind'],makes[0]['path'])!=(SDC.KIND,SDC.PATH):raise ValueError('delivery credit work requires exact diagnostic metadata')
        return mode
    if mode=='sound-procurement':
        from finish import sound_procurement as SPQ
        if st.get('diagnostic') is not True or st.get('cwd','.')!='.' or not isinstance(st.get('inputs'),list) or not st['inputs'] or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict) or set(makes[0])!={'id','kind','path'} or (makes[0]['kind'],makes[0]['path'])!=(SPQ.KIND,SPQ.PATH):raise ValueError('sound procurement requires exact diagnostic metadata')
        return mode
    if mode in ('sound-stems','sound-master'):
        from finish import sound_coordinator as worker
        worker.declaration(mode,{'stages':[st]},makes)
        if not st.get('inputs'):raise ValueError('sound coordinator requires explicit selected source roles')
        return mode
    if st.get('diagnostic') or st.get('cwd','.')!='.' or not isinstance(makes,list) or len(makes)!=1 or not isinstance(makes[0],dict):raise ValueError('coordinator requires exact non-diagnostic single typed output')
    o=makes[0];kind=o.get('kind');name=o.get('path');id=o.get('id')
    if mode in ('jobs','returns'):
        expected=('production-cel-job-set','production-cel-jobs.json') if mode=='jobs' else ('production-cel-return-set','production-cel-returns.json')
        from finish import production_cel_worker as PCW
        PCW.declaration(mode,o)
    else:
        if not isinstance(st.get('inputs'),list) or not st['inputs']:raise ValueError('coordinator needs explicit selected source roles')
        if mode in DESIGN_MEDIA:
            tag='design-return-' if mode=='design-art-return-bytes' else 'design-raw-'
            d=o.get('draws')
            if set(o)!={'id','kind','path','draws'} or kind!=mode or not design_draws(d) or name!=tag+d['item']+'.png':raise ValueError('wrong exact derived design raster declaration')
        if mode in DESIGN_METADATA:
            pair=('design-art-candidate-set','design-candidate-batch.json') if mode=='design-candidate-batch' else ('design-art-candidate-pack','design-candidate-pack.json')
            from studio import role_output as RO
            if not RO.matches(o,dict(id=id,kind=pair[0],path=pair[1])):raise ValueError('wrong exact design candidate metadata declaration')
        if mode=='design-view-materialized':
            from studio import role_output as RO
            base=Path(name).name if isinstance(name,str) else ''
            if not re.fullmatch(r'view-(turnaround|expression|hand|foot)-[A-Za-z0-9][A-Za-z0-9._-]{0,127}\.png',base) or not RO.matches(o,dict(id=id,kind=mode,path=base)):raise ValueError('wrong exact materialized design view declaration')
        if mode=='component-materialized' and (kind!=mode or set(o)!={'id','kind','path'} or not isinstance(name,str) or not re.fullmatch(r'component-[a-f0-9]{64}\.png',name)):raise ValueError('wrong exact materialized component declaration')
        if mode in COMPONENT_META:
            from studio import role_output as RO
            if not RO.matches(o,dict(id=id,kind=mode,path=mode+'.json')):raise ValueError('wrong exact scoped metadata declaration')
        if mode in POSE_OBSERVER_MODES:
            from assets import articulation_observer as AO
            job=AO.job_from_path(mode,name) if isinstance(name,str) else None
            if o!=AO.declaration(mode,id,job):raise ValueError('wrong exact independent observer metadata declaration')
        if mode in POSE_RASTER_MODES:
            from assets import articulation_raster as PR
            if mode in (PR.LAYER_MODE,PR.MASK_MODE):
                d=o.get('draws');job=d['item'] if design_draws(d) else None
                if job is None or o!=PR.declaration(mode,id,job,dict(job=job,actor=d['actor'],side=d['side'],part=d['part'])):raise ValueError('wrong exact pose group raster declaration')
            else:
                tag={PR.CAL_MODE:'component-calibration-',PR.PLAN_MODE:'pose-plan-',PR.PICTURE_MODE:'pose-picture-'}[mode];ext='.png' if mode==PR.PICTURE_MODE else '.json'
                match=re.fullmatch(re.escape(tag)+r'([a-f0-9]{64})'+re.escape(ext),name) if isinstance(name,str) else None
                if not match or o!=PR.declaration(mode,id,match.group(1)):raise ValueError('wrong exact pose recipe/picture declaration')
        if mode in ARTICULATION_MODES:
            from assets import articulation_pipeline as AP
            from studio import role_output as RO
            if not RO.matches(o,AP.declaration(mode,id)):raise ValueError('wrong exact articulation successor declaration')
        if mode==CHAR_REUSE_MODE:
            from assets import native_character_reuse as NCR
            from studio import role_output as RO
            if not RO.matches(o,NCR.declaration(id)):raise ValueError('wrong exact character reuse proof declaration')
        if mode in RIG_SUCCESSOR_MODES:
            from assets import rig_successors as RS
            from studio import role_output as RO
            if not RO.matches(o,RS.declaration(mode,id)):raise ValueError('wrong exact rig successor declaration')
        if mode in C2_METADATA_MODES:
            from assets import c2_metadata as CM
            from studio import role_output as RO
            if not RO.matches(o,CM.declaration(mode,id)):raise ValueError('wrong exact C2 successor declaration')
        if mode=='c2-unsigned-package':
            from studio import role_output as RO
            if not RO.matches(o,dict(id=id,kind='c2-unsigned-package',path='c2-unsigned-package.json')):raise ValueError('wrong exact unsigned C2 package declaration')
        if mode in NARRATION_MODES:
            from narration import reviewed_coordinator as NR
            NR.declaration(mode,o)
            gs=st.get('guard_inputs') or []
            if mode=='narration-set':
                if any(g not in NR.STATIC_TOOL_GUARDS for g in gs):raise ValueError('only exact immutable source tool table guards permitted; not semantic guard')
            elif len(gs)>1:raise ValueError('exact chapter-only approved original coverage guard required')
        if mode=='reviewed-sfx-binding' and ((kind,name)!=('reviewed-sfx-binding','sound/reviewed-bindings/reviewed-sfx-binding.json') or set(o)!={'id','kind','path'}):raise ValueError('wrong exact reviewed sound successor declaration')
        if mode=='local-sfx-plan' and ((kind,name)!=('local-sfx-mix-plan','sound/local-mix-plan/local-sfx-mix-plan.json') or set(o)!={'id','kind','path'}):raise ValueError('wrong exact local SFX metadata declaration')
        if mode=='original-source' and ((kind,name)!=('original-story-source-record','original-source-record.json') or set(o)!={'id','kind','path'}):raise ValueError('wrong exact original-story source declaration')
        if mode in DESIGN_ADOPTION:
            from studio import role_output as RO
            if not RO.matches(o,dict(id=id,kind=mode,path=mode+'.json')):raise ValueError('wrong exact scoped metadata declaration')
        if mode in ('design-jobs','design-art-jobs'):
            from studio import role_output as RO
            k='design-job-set' if mode=='design-jobs' else 'design-art-job-set'
            if not RO.matches(o,dict(id=id,kind=k,path=mode+'.json')):raise ValueError('wrong exact scoped design work-order declaration')
        if mode=='raster' and (kind!='bloodshot-raster' or not isinstance(id,str) or re.fullmatch(r'native-raster-[a-f0-9]{64}',id) is None or name!='rasters/'+id+'.png'):raise ValueError('wrong exact native raster declaration')
        if mode=='ledger':
            from studio import role_output as RO
            if not RO.matches(o,dict(id=id,kind='bloodshotlayers',path='native-layer-ledger.json')):raise ValueError('wrong exact native ledger declaration')
        if mode=='candidate':
            from render import candidate_coordinator as CC
            CC.declaration(o)
        if mode in ('intent','master'):
            rate=o.get('fps');expected=('final-mux-intent',f'mux-intents/{rate}/final-mux-intent.json') if mode=='intent' else ('film',f'masters/{rate}/master.mov')
            if type(rate) is not int or rate not in (24,48,60) or (kind,name)!=expected or set(o)!={'id','kind','path','fps'}:raise ValueError('wrong exact multirate mux declaration')
    return mode

NATIVE_RENDER_MEDIA=NATIVE_RENDER_EVIDENCE_MODES
MATERIAL_MEDIA_KINDS={CHAPTER_LOCAL_AUDIO_INTENT_MODE,SOURCE_WEATHER_WORK_MODE,CHAPTER_SCENE_COMPLETION_MODE,CHAPTER_GLOBAL_STATE_MODE,*CHAPTER_NARRATOR_MODES,CHAPTER_LOCAL_AUDIO_WORK_MODE,CHAPTER_GLOBAL_AUDIO_WORK_MODE,CHAPTER_GLOBAL_SOURCE_MODE,CHAPTER_ORDINARY_ACTOR_MODE,*GLOBAL_FINAL_PLAYBACK_MODES,*GLOBAL_MUX_MODES,*GLOBAL_VISUAL_MODES,*CHAPTER_RUNTIME_MODES,GLOBAL_STATE_ADMISSION_MODE,*CHAPTER_LOCAL_METRIC_MODES,SCENE_GLOBAL_VISUAL_ADMISSION_MODE,GLOBAL_AUDIO_ADMISSION_MODE,*GLOBAL_NARRATOR_MODES,*GLOBAL_AUDIO_MIX_MODES,CHAPTER_INTRINSIC_METRIC_MODE,SCENE_ORDINARY_ACTOR_MODE,*CHAPTER_ENV_INTRINSIC_MODES,CHAPTER_ENVIRONMENT_MODE,*CHAPTER_PROP_INTRINSIC_MODES,SCENE_FINISHING_WORK_MODE,CHAPTER_LOCAL_SCOPE_MODE,*CHAPTER_ACTOR_INTRINSIC_MODES,CHAPTER_DESIGN_MODES[0],*CHAPTER_SCENE_ASSET_MODES,SCENE_GLOBAL_PHYSICAL_WORK_MODE,SCENE_GLOBAL_DEPARTMENT_JOIN_MODE,SCENE_GLOBAL_ACTOR_WORK_MODE,SCENE_DEPARTMENT_JOIN_MODE,SCENE_ACTOR_VIEW_WORK_MODE,SCENE_ACTOR_DRAWING_WORK_MODE,SUPPLIED_FRAME_PROOF,*SUPPLIED_PROJECTION_MEDIA,*SUPPLIED_BACKGROUND_MEDIA_MODES,*PROP_PLAYBACK_MODES,*PROP_MASTER_MODES,*PROP_VISUAL_STORY_MODES,*PROP_ACTOR_SEMANTICS_MODES,*PROP_SCENE_MEDIA_MODES,*PROP_SCENE_MODES,PROP_VISUAL_MODE,NATIVE_PROP_FORCE_MODE,*ORDINARY_PROP_AMODAL_MODES,*ORDINARY_PROP_PROOF_MODES,*ORDINARY_PROP_RUNTIME_MODES,ORDINARY_PROP_LEDGER_MODE,PROP_RASTER_REQUEST_MODE,"prop-layer-rgba",OPTICAL_MOUTH_MODE,OPTICAL_FACE_HAND_MODE,FIXED_BACKEND_MODE,*FACE_HAND_MODES,*MOUTH_MODES,SOURCE_SHADOW_MODE,OPTICAL_LIGHT_MODE,*OPTICAL_CALIBRATION_MODES,'optical-calibrated-view-delivery','optical-calibrated-pose-view','optical-actor-metric-surface-reference',SEMANTIC_REVIEW_MODE,*OPTICAL_PRODUCTION_MODES,'production-optical-source-delivery',*PREVIEW_VISUAL_MODES,OPTICAL_QUALIFICATION_MODE,'production-optical-source-proof','production-optical-render-execution','production-optical-independent-review','historical-current-component-geometry','historical-character-asset-observation','native-preview-render-execution','native-preview-rgba','native-preview-label-map','native-preview-depth-map','native-preview-joint-readback',*PREVIEW_TECH_MEDIA,*NATIVE_RENDER_MEDIA,*HISTORICAL_CHAR_MODES,HISTORICAL_READOPT_MODE,*POSE_ACQUISITION_MODES,*AMODAL_INTAKE_MODES,AMODAL_PACKET,'film','video','bloodshot-raster','native-preview-frame','production-art-raw','production-cel','cel-candidate','cel','plate','sound-worker-pcm','narration-source-audio','local-sfx-source','local-sfx-stem-pcm','depth-ranked-raster','depth-ranked-render-candidate','environment-depth-ranked-raster','environment-depth-ranked-ledger','native-optical-recipe',OPTICAL_RASTER_MODE,*OPTICAL_PROOF_MODES,*OPTICAL_SUCCESSOR_MODES,'optical-render-candidate','component-materialized','design-view-materialized','environment-prop-rgba','environment-layer-rgba','articulation-pose-layer','articulation-pose-picture','articulation-pose-mask','articulation-pose-visible-mask','articulation-pose-amodal-mask','articulation-renderer-mask',*DESIGN_MEDIA,*OPTICAL_REVIEW_MODES,'rendered','native-render-frame-observation',*OPTICAL_MASTER_MODES,*NATIVE_OBS_MODES,*OPTICAL_PARTS_MODES,'production-optical-mask-delivery','production-optical-empty-plate','production-optical-visual-video',*ORDINARY_AUX_MODES,'environment-art-observation',*OPTICAL_METRIC_MODES}
def media_stage(st):
    """Any declared media materialization, even a legacy/direct command."""
    return coordinator_mode(st) in MEDIA_MODES or any(o.get('kind') in MATERIAL_MEDIA_KINDS or Path(o['path']).suffix.lower() in MEDIA for o in st.get('makes',[]))

def coordinator_execution(mode):
    if mode==TYPED_DIRECTIVE_MODE:return 'in-process-private-directive-review'
    if mode==TYPED_AIR_MODE:return 'in-process-private-air-review'
    if mode==TYPED_PROP_MODE:return 'in-process-private-prop-review'
    if mode==TYPED_CONTINUITY_MODE:return 'in-process-private-continuity-review'
    if mode==GLOBAL_VISUAL_MODES[0]:return 'in-process-visual-finish'
    if mode in GLOBAL_MUX_MODES:return 'in-process-global-av'
    if mode==PROVIDER_REQUEST_MODE:return 'in-process-metadata'
    if mode==PROVIDER_POSITION_MODE:return 'in-process-metadata'
    if mode==PROVIDER_PREFLIGHT_MODE:return 'in-process-metadata'
    if mode==PROVIDER_READINESS_MODE:return 'in-process-metadata'
    if mode==PROVIDER_ELIGIBILITY_MODE:return 'in-process-metadata'
    if mode==PROVIDER_START_MODE:return 'in-process-metadata'
    if mode==PROVIDER_TERMINAL_MODE:return 'in-process-metadata'
    if mode==PROVIDER_SETTLEMENT_MODE:return 'in-process-metadata'
    if mode==PROVIDER_ATTEST_MODE:return 'in-process-metadata'
    if mode==PROVIDER_TOOL_MODE:return 'in-process-metadata'
    if mode=='mouth-source-requirements':return 'in-process-metadata' # signed private source read; no delivered-render artifact
    if mode in PROP_PLAYBACK_MODES:return 'in-process-private-prop-playback'
    if mode in PROP_MASTER_MODES:return 'in-process-private-prop-mixed-master'
    if mode in (FIXED_BACKEND_MODE,SOURCE_SHADOW_MODE,OPTICAL_LIGHT_MODE) or mode in OPTICAL_CALIBRATION_MODES:return 'in-process-environment-metadata'
    if mode in OPTICAL_METRIC_MODES:return 'in-process-environment-metadata'
    if mode in ENV_ART_RETURN_MODES+NATIVE_BG_MODES or mode==ENV_PACKAGE_MODE:return 'in-process-private-environment-art'
    if mode==NATIVE_PROP_FORCE_MODE or mode in ORDINARY_PROP_AMODAL_MODES+PROP_VISUAL_STORY_MODES+PROP_ACTOR_SEMANTICS_MODES+PROP_SCENE_MEDIA_MODES+PROP_SCENE_MODES+(PROP_VISUAL_MODE,):return 'in-process-private-independent-prop-evidence'
    if mode in NATIVE_RENDER_EVIDENCE_MODES:return 'in-process-private-native-render-evidence'
    if mode in (OPTICAL_MOUTH_MODE,OPTICAL_FACE_HAND_MODE)+FACE_HAND_MODES+MOUTH_MODES+ORDINARY_AUX_MODES+NATIVE_OBS_MODES+VISUAL_FINISH_MODES:return 'in-process-visual-finish'
    if mode in PREVIEW_VISUAL_MODES:return 'in-process-preview-visual'
    if mode in CEL_PRIVATE_MODES:return 'in-process-private-cel-return'
    if mode in GENERATED_PRIVATE_MODES:return 'in-process-private-generated-observation'
    if mode in PREVIEW_EXEC_MODES:return 'in-process-preview-media'
    if mode in HISTORICAL_CHAR_MODES+HISTORICAL_OBSERVATION_MODES or mode==HISTORICAL_READOPT_MODE:return 'in-process-private-historical-source'
    if mode in POSE_ACQUISITION_MODES+AMODAL_INTAKE_MODES+(TYPED_POSE_INTAKE_MODE,):return 'in-process-private-observer-media'
    return {'native-optical-pixel-review':'in-process-environment-metadata','optical-successor-provider':'in-process-environment-metadata','optical-candidate':'in-process-render','production-optical-qualification':'in-process-environment-metadata','production-optical-independent-review':'in-process-environment-metadata','production-optical-mux-admission':'in-process-environment-metadata','production-optical-empty-plate':'in-process-environment-metadata','production-optical-visual-video':'in-process-environment-metadata','production-optical-observed-mask':'in-process-environment-metadata','production-optical-part-observation':'in-process-environment-metadata','production-optical-master-intent':'in-process-environment-metadata','optical-master':'in-process-mux','production-optical-source-frame':'in-process-environment-metadata','production-optical-source-proof':'in-process-environment-metadata','production-optical-render-execution':'in-process-render','native-optical-raster':'in-process-depth-rank','native-optical-style-proof':'in-process-environment-metadata','native-optical-receiver-proof':'in-process-environment-metadata','native-optical-recipe':'in-process-environment-metadata','native-effect-style':'in-process-environment-metadata','native-effect-geometry':'in-process-environment-metadata','native-effect-work':'in-process-environment-metadata','actor-shadow-geometry':'in-process-environment-metadata','environment-rank-raster':'in-process-depth-rank','environment-rank-ledger':'in-process-depth-rank','environment-rank-layer-plan':'in-process-environment-metadata','environment-frame-plan':'in-process-environment-metadata','environment-light-design':'in-process-environment-metadata','rank-provider':'in-process-depth-rank','depth-rank-raster':'in-process-depth-rank','depth-rank-ledger':'in-process-depth-rank','design-view-materialized':'in-process-design-view','component-materialized':'in-process-component-materialization','local-stems':'in-process-sound','local-master':'in-process-sound','design-art-return-bytes':'in-process-design-return','design-art-raw':'in-process-design-return','sound-stems':'in-process-sound','sound-master':'in-process-sound','raster':'in-process-raster','ledger':'in-process-raster','candidate':'in-process-render','master':'in-process-mux'}.get(mode,'in-process-metadata' if mode else 'subprocess')

def coordinator_call(mode,m,project,selected,guards,output,*,declared=None,approved_media=False,mux_tools=None,timeout=1800):
    if mode in MEDIA_MODES:
        if approved_media is not True:raise ValueError('code-only: real media worker execution not authorized')
        from studio import media_authority as MA
        with MA.stage_scope(m,project,mode,declared):
            return _coordinator_call(mode,m,project,selected,guards,output,declared=declared,approved_media=approved_media,mux_tools=mux_tools,timeout=timeout)
    return _coordinator_call(mode,m,project,selected,guards,output,declared=declared,approved_media=approved_media,mux_tools=mux_tools,timeout=timeout)

def _coordinator_call(mode,m,project,selected,guards,output,*,declared=None,approved_media=False,mux_tools=None,timeout=1800):
    if mode==PROVIDER_REQUEST_MODE:
        from studio import provider_request_stage as V
        return V.stage(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==PROVIDER_POSITION_MODE:
        from studio import provider_position as V
        return V.stage(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==PROVIDER_PREFLIGHT_MODE:
        from studio import provider_preflight_stage as V
        return V.stage(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==PROVIDER_READINESS_MODE:
        from studio import provider_readiness_stage as V
        return V.stage(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==PROVIDER_ELIGIBILITY_MODE:
        from finish import art_execution as V
        return V.stage(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==PROVIDER_START_MODE:
        from studio import art_executor_runtime as V
        return V.stage(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==PROVIDER_TERMINAL_MODE:
        from studio import provider_terminal_stage as V
        return V.stage(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==PROVIDER_SETTLEMENT_MODE:
        from studio import provider_settlement_stage as V
        return V.stage(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==PROVIDER_ATTEST_MODE:
        from studio import provider_attestation as V
        return V.stage(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==PROVIDER_TOOL_MODE:
        from studio import provider_tool_validation as V
        return V.stage(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in PRECIP_MODES:
        from world import precipitation_coordinator as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==SEMANTIC_REVIEW_MODE:
        from film import semantic_jobs_record as worker
        return worker.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode in NATIVE_BG_MODES:
        from world import native_background_coverage as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode==ENV_PACKAGE_MODE:
        from render import native_environment_package as worker
        return worker.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==FIXED_BACKEND_MODE:
        from render import isolated_backend as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode==SOURCE_SHADOW_MODE:
        from render import source_shadow_proof as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode==OPTICAL_REFERENCE_REQUEST_MODE:
        from render import optical_calibrated_reference_request as RR
        return RR.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==OPTICAL_VIEW_REQUEST_MODE:
        from render import optical_calibrated_view_request as VR
        return VR.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==OPTICAL_CAMERA_REQUEST_MODE:
        from render import optical_calibrated_camera_request as CR
        return CR.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==OPTICAL_FRAME_REQUEST_MODE:
        from render import optical_frame_attestation_request as FR
        return FR.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==OPTICAL_METRIC_REQUEST_MODE:
        from render import optical_metric_request as OMR
        return OMR.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==SHADOW_REQUEST_MODE:
        from render import source_shadow_request as SSR
        return SSR.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==OPTICAL_LIGHT_REQUEST_MODE:
        from render import optical_light_request as OLR
        return OLR.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==OPTICAL_LIGHT_MODE:
        from render import optical_physical_light as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in OPTICAL_CALIBRATION_MODES:
        from render import optical_calibrated_acquisition as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=True)
    if mode in OPTICAL_METRIC_MODES:
        from render import optical_metric_worker as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=True)
    if mode in NATIVE_ENV_INTENT_MODES:
        from world import native_environment_intent as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in APPROVED_NATIVE_MODES:
        from motion import approved_native as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==GROUND_JUMP_DIAG_MODE:
        from motion import grounded_jump_force_diagnostics as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,code_only=False)
    if mode==ELEVATED_FORCE_MODE:
        from motion import elevated_step_force_work as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==SEAT_FORCE_MODE:
        from motion import seat_cycle_force_work as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in GROUND_TURN_FORCE_MODES:
        from motion import grounded_turn_force_authority as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in GROUND_JUMP_FORCE_MODES:
        from motion import grounded_jump_force as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in GROUND_JUMP_AUTH_MODES:
        from motion import grounded_jump_authority as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==GENERATED_METRIC_MODE:
        from motion import layout_input_claims as IC
        return IC.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in METRIC_SOURCE_MODES:
        from motion import layout_requirements_record as worker
        stages=[q for q in project["stages"] if q.get("makes")==[declared] and q.get("run")==["{py}",METRIC_SOURCE_WORKER,mode]]
        if len(stages)!=1:raise ValueError("exact metric coordinator declaration required")
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,diagnostic=bool(stages[0].get("diagnostic")),code_only=False)
    if mode in APPROVED_LAYOUT_MODES:
        from motion import layout_approved as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in NATIVE_LAYOUT_AUTHOR_MODES:
        from world import native_layout_authoring as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in ENV_ART_JOBS_MODES:
        from world import environment_art_jobs as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in ENV_ART_RETURN_MODES:
        from world import environment_art_returns as worker
        if mode==worker.CATALOG:return worker.catalog_stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode=='design-art-jobs':
        from assets import design_dispatch as worker
        return worker.stage_jobs(m,R,project,selected,guards,output,declared=declared,code_only=False)
    if mode=='design-jobs':
        from assets import design_job_worker as worker
        return worker.run_jobs(m,R,project,selected,guards,output,declared=declared,code_only=False)
    if mode in NATIVE_RENDER_EVIDENCE_MODES:
        from render import native_render_media_worker as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in CEL_OBSERVER_MODES:
        from finish import cel_independent_observer as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in CEL_DELIVERY_MODES:
        from finish import production_cel_delivery as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in ('jobs','returns'):
        from finish import production_cel_worker as worker
        return (worker.run_jobs if mode=='jobs' else worker.run_returns)(m,R,project,selected,guards,output,code_only=False,declared=declared)
    if mode in MEDIA_MODES:
        if approved_media is not True:raise ValueError('code-only: real media worker execution not authorized')
        from studio import media_authority as MA
        MA.active(mode)
    if mode=='design-view-materialized':
        from assets import design_view_materialization as worker
        return worker.stage(m,R,project,selected,guards,output,declared,approved_media=True)
    if mode=='component-materialized' or mode in COMPONENT_META:
        from assets import component_catalog as worker
        if mode=='component-materialized':return worker.stage_materialized(m,R,project,selected,guards,output,declared,approved_media=True)
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in OPTICAL_MASTER_MODES:
        from film import optical_master as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=True,tools=mux_tools,timeout=timeout)
    if mode in OPTICAL_PARTS_MODES:
        from render import optical_parts as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=True)
    if mode in OPTICAL_REVIEW_MODES:
        from render import optical_review as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=True)
    if mode in OPTICAL_PRODUCTION_MODES:
        from render import optical_production as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=True)
    if mode==OPTICAL_QUALIFICATION_MODE:
        from render import optical_qualification as worker
        return worker.stage(m,R,project,selected,guards,output,declared,approved_media=True)
    if mode=='optical-candidate':
        from render import optical_candidate as worker
        return worker.stage(m,R,project,selected,guards,output,declared,approved_media=True)
    if mode in OPTICAL_SUCCESSOR_MODES:
        from render import optical_successor as worker
        return (worker.stage_review if mode==worker.REVIEW else worker.stage)(m,R,project,selected,guards,output,declared,approved_media=True)
    if mode==OPTICAL_RASTER_MODE:
        from render import native_optical_consumer as worker
        return worker.stage(m,R,project,selected,guards,output,declared,approved_media=True)
    if mode in OPTICAL_PROOF_MODES:
        from render import native_optical_proof as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=True)
    if mode==OPTICAL_RECIPE_MODE:
        from render import native_optical_recipe as worker
        return worker.stage(m,R,project,selected,guards,output,declared,approved_media=True)
    if mode in ENV_RANK_MEDIA:
        from render import environment_rank_consumer as worker
        return (worker.stage_raster if mode==worker.RASTER_MODE else worker.stage_ledger)(m,R,project,selected,guards,output,declared,approved_media=True)
    if mode in EFFECT_GEOMETRY_MODES:
        from finish import native_effect_geometry as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==EFFECT_WORK_MODE:
        from finish import native_effect_work as worker
        return worker.stage(m,R,project,selected,guards,output,declared,code_only=False)
    if mode==ACTOR_SHADOW_MODE:
        from render import actor_shadow as worker
        return worker.stage(m,R,project,selected,guards,output,declared,code_only=False)
    if mode==ENV_RANK_MODE:
        from render import environment_rank_layers as worker
        return worker.stage(m,R,project,selected,guards,output,declared,code_only=False)
    if mode==SUPPLIED_FRAME_PROOF:
        from world import supplied_background_frame_proof as SFP
        return SFP.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SUPPLIED_PROJECTION_PLATE:
        from world import supplied_background_projection as SBP
        return SBP.plate_stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode in (SUPPLIED_PROJECTION_REQUEST,)+SUPPLIED_PROJECTION_MEDIA:
        from world import supplied_background_projection as SBP
        return SBP.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SUPPLIED_BACKGROUND_PLATE_MODE:
        from world import supplied_background_adoption as SBA
        return SBA.plate_stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode in SUPPLIED_BACKGROUND_MEDIA_MODES:
        from world import supplied_background_adoption as SBA
        return SBA.stage_media(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode==SUPPLIED_BACKGROUND_REQUEST_MODE:
        from world import supplied_background_adoption as SBA
        return SBA.stage_metadata(m,R,project,selected,guards,output,declared)
    if mode==NATIVE_LIGHT_MODE:
        from render import native_light_authoring as NL
        return NL.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in ENVIRONMENT_MODES:
        from render import environment_frame_plan as worker
        call=worker.stage if mode=='environment-frame-plan' else worker.stage_light
        return call(m,R,project,selected,guards,output,declared,code_only=False)
    if mode==RANK_PROVIDER_MODE:
        from render import candidate_coordinator as worker
        return worker.staged_ranked_provider(m,R,project,selected,guards,output,declared,code_only=False)
    if mode in RANK_MODES:
        from render import depth_rank_worker as worker
        if mode=='depth-rank-raster':return worker.stage_raster(m,R,project,selected,guards,output,declared,approved_media=True)
        return worker.stage_ledger(m,R,project,selected,guards,output,declared,code_only=False)
    if mode in GENERATED_OBSERVATION_MODES:
        from assets import generated_design_observation as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in HISTORICAL_OBSERVATION_MODES:
        from assets import historical_character_observation as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode==HISTORICAL_READOPT_MODE:
        from assets import historical_character_readoption as worker
        return worker.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode in HISTORICAL_CHAR_MODES:
        from assets import historical_character_archive as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media,code_only=False)
    if mode==TYPED_DIRECTIVE_MODE:
        from studio import typed_directive_intake as worker
        return worker.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==TYPED_AIR_MODE:
        from studio import typed_air_intake as worker
        return worker.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==TYPED_PROP_MODE:
        from studio import typed_prop_intake as worker
        return worker.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==TYPED_CONTINUITY_MODE:
        from studio import typed_continuity_intake as worker
        return worker.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==TYPED_POSE_INTAKE_MODE:
        from studio import typed_pose_intake as worker
        return worker.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode in AMODAL_INTAKE_MODES:
        from assets import articulation_amodal_intake as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in POSE_ACQUISITION_MODES:
        from assets import articulation_acquisition as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in POSE_OBSERVER_MODES:
        from assets import articulation_observer as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in POSE_RASTER_MODES:
        from assets import articulation_raster as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,code_only=False,approved_media=approved_media)
    if mode in ARTICULATION_MODES:
        from assets import articulation_pipeline as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in ORDINARY_AUX_MODES:
        from render import ordinary_auxiliary as OA
        return OA.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode==OPTICAL_MOUTH_MODE:
        from finish import optical_mouth as OM
        return OM.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode==OPTICAL_FACE_HAND_MODE:
        from finish import optical_face_hand as FH
        return FH.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in FACE_HAND_MODES:
        from finish import face_hand_proof as F,face_hand_coverage as FC
        return (F if mode==F.KIND else FC).stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in MOUTH_MODES:
        from finish import mouth_frame_proof as MP,mouth_coverage as MC,mouth_source_requirements as MS,mouth_calibration as CL
        return {q.KIND:q for q in (MP,MC,MS,CL)}[mode].stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in NATIVE_OBS_MODES:
        from render import native_render_acquisition as NRA
        return NRA.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode=='visual-video':
        from film import visual_video as VV
        return VV.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media,timeout=timeout)
    if mode=='observed-render':
        from render import observed_render as OR
        return OR.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode in PREVIEW_VISUAL_MODES:
        from motion import preview_visual as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in PREVIEW_EXEC_MODES:
        from motion import preview_execution as worker
        return worker.stage_render(m,R,project,selected,guards,output,declared,approved_media=approved_media,timeout=timeout) if mode==worker.MODE else worker.stage_readback(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode in PREVIEW_TECH_MODES:
        from motion import preview_technical as worker
        return worker.stage_record(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in NATIVE_GUIDE_MODES:
        from finish import native_guide_worker as worker
        return worker.stage(m,R,project,selected,guards,output,declared,code_only=False)
    if mode==CHAR_REUSE_MODE:
        from assets import native_character_reuse as worker
        return worker.stage(m,R,project,selected,guards,output,declared,code_only=False)
    if mode in RIG_SUCCESSOR_MODES:
        from assets import rig_successors as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in C2_METADATA_MODES:
        from assets import c2_metadata as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode=='c2-unsigned-package':
        from assets import c2_package as worker
        return worker.stage(m,R,project,selected,guards,output,declared,code_only=False)
    if mode==APPROVED_RENDER_REQUEST_MODE:
        from render import request_production as ARQ
        return ARQ.stage(m,R,project,selected,guards,output,declared)
    if mode==RECURRING_STATE_MODE:
        from studio import recurring_state_work_record as RS
        return RS.stage_metadata(m,R,project,selected,guards,output,declared,code_only=False)
    if mode==PANEL_STATE_MODE:
        from studio import panel_state_work_record as PS
        return PS.stage_metadata(m,R,project,selected,guards,output,declared,code_only=False)
    if mode==POPULATION_MODE:
        from studio import population_work_record as PW
        return PW.stage_metadata(m,R,project,selected,guards,output,declared,code_only=False)
    if mode in NORMALIZATION_MODES:
        from studio import source_normalization as SN
        hit=[s for s in project['stages'] if s.get('makes')==[declared] and s.get('run')==['{py}',NORMALIZATION_WORKER,mode]]
        if len(hit)!=1:raise ValueError('exact normalized source stage missing')
        return SN.stage(m,R,project,selected,guards,output,declared,mode=mode,diagnostic=hit[0].get('diagnostic') is True)
    if mode in READER_PROTOCOL_MODES:
        from studio import reader_commit_reveal as RC
        return RC.stage(m,R,project,selected,guards,output,declared,mode=mode,diagnostic=False)
    if mode==APPROVED_CHAPTER_COVERAGE_MODE:
        from series import approved_chapter_coverage as AC
        return AC.stage_metadata(m,R,project,selected,guards,output,declared,code_only=False)
    if mode==SOURCE_INTEGRITY_MODE:
        from series import source_integrity as SI
        return SI.stage(m,R,project,selected,guards,output,declared,diagnostic=True)
    if mode in (SERIES_RESEARCH_MODE,SERIES_CONTINUITY_MODE):
        from series import research_record as SR,research_continuity as SH
        hit=[s for s in project['stages'] if s.get('makes')==[declared] and s.get('run')==['{py}',SERIES_RESEARCH_WORKER,mode]]
        if len(hit)!=1:raise ValueError('exact declared research stage missing')
        return (SR if mode==SERIES_RESEARCH_MODE else SH).stage(m,R,project,selected,guards,output,declared,diagnostic=hit[0].get('diagnostic') is True)
    if mode==NATIVE_TURN_AUTHORITY_MODE:
        from motion import native_turn_authority as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,code_only=False)
    if mode==NARRATOR_BODY_CANDIDATE:
        from motion import narrator_disposition as worker
        return worker.stage_body_candidate(m,R,project,selected,guards,output,declared,code_only=False)
    if mode==NARRATOR_BODY_MODE:
        from motion import narrator_disposition as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,code_only=False)
    if mode in CHAPTER_WORLD_MODES:
        from world import chapter_scene_world_record as CWR
        return CWR.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in CHAPTER_NATIVE_MODES:
        from plan import chapter_native_record as NR
        return NR.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==CHAPTER_COVERAGE_MODE:
        from series import chapter_coverage_record as CC
        return CC.stage_metadata(m,R,project,selected,guards,output,declared,code_only=False)
    if mode in CHAPTER_SCENE_MODES:
        from plan import chapter_scene_record as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==ACTOR_PERCEPTION_MODE:
        from world import actor_perception as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,code_only=False)
    if mode==WORLD_GEOMETRY_ROLE_MODE:
        from world import geometry_roles as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==RENDERER_ADVICE_MODE:
        from studio import renderer_profile_advice as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==DEPARTMENT_ROSTER_MODE:
        from studio import department_work_roster_record as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,diagnostic=True,code_only=False)
    if mode==BACKGROUND_SEED_MODE:
        from world import environment_layout_seed as ES
        return ES.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==SCENE_ACTOR_INTRINSIC_MODE:
        from assets import scene_actor_intrinsic as A
        return A.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==CHAPTER_ORDINARY_ACTOR_MODE:
        from assets import chapter_scene_ordinary_actor_binding as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SCENE_ORDINARY_ACTOR_MODE:
        from assets import scene_ordinary_actor_binding as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode in SCENE_ORDINARY_MOTION_MODES:
        from motion import scene_ordinary_motion as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in SCENE_ORDINARY_GEOMETRY_MODES:
        from motion import scene_ordinary_geometry as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode==SCENE_ORDINARY_PLAN_MODE:
        from studio import scene_ordinary_plan as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SCENE_FINISHING_WORK_MODE:
        from finish import scene_finishing_work as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SCENE_GLOBAL_DEPARTMENT_JOIN_MODE:
        from studio import scene_global_department_join as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SCENE_ENVIRONMENT_ROSTER_MODE:
        from world import scene_environment_roster as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SCENE_ENVIRONMENT_VIEW_MODE:
        from world import scene_environment_views as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SCENE_ENVIRONMENT_MODE:
        from world import scene_environment_input as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SCENE_GLOBAL_PHYSICAL_WORK_MODE:
        from motion import scene_global_physical_work as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SCENE_GLOBAL_ACTOR_WORK_MODE:
        from assets import scene_actor_global_work as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SCENE_ACTOR_VIEW_WORK_MODE:
        from assets import scene_actor_view_work as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SCENE_ACTOR_DRAWING_WORK_MODE:
        from assets import scene_actor_drawing_work as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SCENE_RUNTIME_CAMERA_MODE:
        from motion import scene_runtime_camera as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SCENE_RUNTIME_ACOUSTIC_WORK_MODE:
        from finish import scene_runtime_acoustic_work as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SCENE_RUNTIME_SOUND_ROSTER_MODE:
        from finish import scene_runtime_sound_roster as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode in CHAPTER_NARRATOR_MODES:
        from narration import chapter_scene_narration_record as N
        return N.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in GLOBAL_NARRATOR_MODES:
        from narration import global_narrator_production as N
        return N.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode==CHAPTER_LOCAL_AUDIO_INTENT_MODE:
        from finish import chapter_local_audio_intent as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==CHAPTER_LOCAL_AUDIO_WORK_MODE:
        from finish import chapter_local_audio_work as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==CHAPTER_GLOBAL_AUDIO_WORK_MODE:
        from finish import chapter_global_audio_work as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==CHAPTER_SCENE_COMPLETION_MODE:
        from studio import chapter_scene_completion as CSCO
        return CSCO.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==CHAPTER_GLOBAL_STATE_MODE:
        from world import chapter_global_state_admission as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==CHAPTER_GLOBAL_SOURCE_MODE:
        from studio import chapter_global_source_scope as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==GLOBAL_STATE_ADMISSION_MODE:
        from world import scene_global_state_admission as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==GLOBAL_AUDIO_ADMISSION_MODE:
        from finish import scene_global_audio_production as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode in GLOBAL_AUDIO_MIX_MODES:
        from finish import scene_global_audio_mix as M
        return M.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in GLOBAL_VISUAL_MODES:
        from film import scene_global_visual_master as G,scene_global_visual_review as Q
        fn=Q.stage_metadata if mode==Q.MODE else G.stage_metadata if mode==G.MASTER else G.stage_clip
        return fn(m,R,project,selected,guards,output,declared,approved_media=approved_media,**({'timeout':timeout} if mode==G.CLIP else {}))
    if mode in GLOBAL_FINAL_PLAYBACK_MODES:
        from film import scene_global_final_review as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in GLOBAL_MUX_MODES:
        from film import scene_global_mux as A
        return A.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media,timeout=timeout)
    if mode==SCENE_GLOBAL_VISUAL_ADMISSION_MODE:
        from film import scene_global_visual_admission as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SCENE_GLOBAL_AUDIO_ASSEMBLY_MODE:
        from finish import scene_global_audio_assembly as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SCENE_LOCAL_EFFECTS_MASTER_MODE:
        from finish import scene_local_effects_master as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SCENE_LOCAL_AUDIO_INTENT_MODE:
        from finish import scene_local_audio_intent as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SCENE_RUNTIME_SOUND_MODE:
        from finish import scene_runtime_sound as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SCENE_DEPARTMENT_JOIN_MODE:
        from studio import scene_department_join as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SCENE_RUNTIME_CALIBRATION_MODE:
        from motion import scene_runtime_physical_intake as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SCENE_RUNTIME_PHYSICAL_MODE:
        from motion import scene_runtime_physical_work as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SCENE_RUNTIME_MOTION_MODE:
        from motion import scene_runtime_motion as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode in SCENE_RUNTIME_MODES:
        from motion import scene_runtime as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in SCENE_LOCAL_METRIC_MODES:
        from motion import scene_local_metric as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in PERFORMANCE_REFERENCE_MODES:
        from assets import performance_reference_assets as A
        return A.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode==SCENE_PERFORMANCE_WORK_MODE:
        from assets import scene_performance_work as A
        return A.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SCENE_METRIC_WORK_MODE:
        from plan import scene_metric_work as A
        return A.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==TYPED_SCENE_INTRINSIC_MODE:
        from plan import scene_intrinsic_binding as A
        return A.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode in TYPED_SCENE_PROP_MODES:
        from world import scene_prop_intrinsic as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in (ORIGINAL_INTENT_MODE,SCENE_DESIGN_INTENT_MODE):
        if mode==ORIGINAL_INTENT_MODE:from assets import original_design_intent_worker as A
        else:from assets import scene_design_intent_worker as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,code_only=False)
    if mode in CHAPTER_RUNTIME_MODES+CHAPTER_ORDINARY_MODES:
        if mode in CHAPTER_RUNTIME_MODES:from motion import chapter_scene_runtime as A
        else:from studio import chapter_scene_ordinary as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in CHAPTER_LOCAL_METRIC_MODES:
        from motion import chapter_scene_local_metric as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode==CHAPTER_INTRINSIC_METRIC_MODE:
        from plan import chapter_scene_intrinsic_metric_work as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode in CHAPTER_ENV_INTRINSIC_MODES:
        from world import chapter_environment_intrinsic as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in CHAPTER_PROP_INTRINSIC_MODES:
        from world import chapter_scene_prop_intrinsic as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in CHAPTER_ACTOR_INTRINSIC_MODES:
        from assets import chapter_scene_actor_intrinsic as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in CHAPTER_DESIGN_MODES:
        from assets import chapter_scene_design_dispatch as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode==SOURCE_WEATHER_WORK_MODE:
        from world import source_weather_work as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==CHAPTER_ENVIRONMENT_MODE:
        from world import chapter_environment_scope as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==CHAPTER_LOCAL_SCOPE_MODE:
        from plan import chapter_scene_metric_scope as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode in CHAPTER_SCENE_ASSET_MODES:
        from series import chapter_scene_asset_source as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in TYPED_SCENE_SOURCE_MODES:
        from series import scene_asset_source as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==TYPED_STORY_ASSET_MODE:
        from plan import story_scene_asset_binding as A
        return A.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==SCENE_LOCAL_NARRATION_MODE:
        from narration import scene_local_timing as T
        return T.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==SCENE_NARRATION_REVIEW_MODE:
        from narration import scene_narration_review as T
        return T.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==SCENE_NARRATION_PRE_NATIVE_MODE:
        from narration import scene_narration_pre_native as T
        return T.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==SCENE_NARRATION_MODE:
        from narration import scene_narration_record as T
        return T.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==TYPED_STORY_SOUND_MODE:
        from finish import source_scene_sound_record as T
        return T.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==TYPED_STORY_NATIVE_MODE:
        from plan import story_scene_native_candidate as T
        return T.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in (TYPED_STORY_JOBS_MODE,TYPED_STORY_JOIN_MODE,FINITE_FRACTURE_MODE):
        from plan import story_scene_jobs_record as SJ,story_scene_join_record as SC
        from world import finite_fracture as FF
        u={TYPED_STORY_JOBS_MODE:SJ,TYPED_STORY_JOIN_MODE:SC,FINITE_FRACTURE_MODE:FF}[mode]
        return u.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==TYPED_STORY_SCENE_MODE:
        from plan import story_scene_record as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,diagnostic=True,code_only=False)
    if mode in ENV_REUSE_MODES:
        from assets import environment_reuse_catalog as worker
        stages=[q for q in project['stages'] if q.get('makes')==[declared] and q.get('run')==['{py}',ENV_REUSE_WORKER,mode]]
        if len(stages)!=1:raise ValueError('exact historical environment declaration required')
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,diagnostic=bool(stages[0].get('diagnostic')),code_only=False)
    if mode==FINITE_OCCLUSION_MODE:
        from world import finite_occlusion as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in PROP_ACTOR_SEMANTICS_MODES:
        from render import ordinary_prop_actor_semantics as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in PROP_SCENE_MEDIA_MODES:
        from render import ordinary_prop_scene_media as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in PROP_PLAYBACK_MODES:
        from film import ordinary_prop_playback as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in PROP_MASTER_MODES:
        from film import ordinary_prop_master as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media,timeout=timeout)
    if mode in PROP_VISUAL_STORY_MODES:
        from render import ordinary_prop_visual_story_review as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in PROP_SCENE_MODES:
        from render import ordinary_prop_scene_bridge as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode==PROP_VISUAL_MODE:
        from film import ordinary_prop_visual_video as worker
        return worker.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==SOURCE_REACTION_MODE:
        from world import source_reaction_scope as SR
        return SR.stage_metadata(m,R,project,selected,guards,output,declared,code_only=False)
    if mode in SOURCE_PERFORMANCE_MODES:
        from motion import source_performance as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==NATIVE_OBLIGATION_MODE:
        from studio import native_obligation_intent as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,code_only=False)
    if mode==NATIVE_PROP_FORCE_MODE:
        from world import native_prop_contact_force as worker
        return worker.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode in ORDINARY_PROP_AMODAL_MODES:
        from render import ordinary_prop_amodal as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in ORDINARY_PROP_PROOF_MODES:
        from render import ordinary_prop_proof as worker
        return worker.stage(m,R,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)
    if mode in ORDINARY_PROP_RUNTIME_MODES:
        from render import ordinary_prop_runtime as worker
        return (worker.backend_stage if mode==worker.KIND else worker.stage)(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==ORDINARY_PROP_RASTER_MODE:
        from render import ordinary_prop_raster as worker
        return worker.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==ORDINARY_PROP_LEDGER_MODE:
        from render import ordinary_prop_ledger as worker
        return worker.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==PROP_RASTER_REQUEST_MODE:
        from render import prop_raster_requests as worker
        return worker.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==PROP_LAYER_MODE:
        from render import prop_layer_scope as worker
        return worker.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==PROP_RENDER_MODE:
        from render import prop_render_work as worker
        return worker.stage(m,R,project,selected,guards,output,declared,approved_media=approved_media)
    if mode==NATIVE_WSP_MODE:
        from world import source_proof as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==APPROVED_DIRECTIVES_MODE:
        from world import approved_world_directives as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==STATE_JOIN_MODE:
        from world import approved_native_state_join as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,code_only=False)
    if mode in NATIVE_APERTURE_MODES:
        from world import native_aperture as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==APERTURE_BRIDGE_MODE:
        from motion import aperture_joint_bridge as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==APERTURE_READY_MODE:
        from motion import aperture_ready_arm as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==APERTURE_STANCE_MODE:
        from motion import aperture_stance as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==COUPLED_APERTURE_MODE:
        from motion import coupled_aperture as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==APERTURE_ADAPTER_MODE:
        from motion import aperture_adapter as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==APERTURE_MODE:
        from world import aperture_work as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==PRECIP_RETENTION_MODE:
        from world import precipitation_retention as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==QUAL_PRECIP_MODE:
        from finish import qualified_precipitation_work as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in PRECIP_MODEL_MODES:
        from world import precipitation_model_qualification as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in AIR_MODEL_MODES:
        from world import air_model_qualification as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in APPROVED_WIND_MODES:
        from world import approved_wind as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in APPROVED_WORLD_MODES:
        from world import approved_world_compile as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==APPROVED_CONTINUITY_COMPILE_MODE:
        from world import approved_continuity_compile as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,code_only=False)
    if mode in CONTINUITY_MODES:
        from world import continuity_record as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in PERFORMANCE_MODES:
        from finish import performance_record as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in ('local-stems','local-master'):
        from finish import local_sfx_package as worker
        if mode=='local-stems':return worker.run_stems(m,R,project,selected,guards,output,declared=declared,approved_media=True)
        return worker.run_master(m,R,project,selected,guards,output,declared=declared,code_only=False)
    if mode in NARRATION_MODES:
        from narration import reviewed_coordinator as NR
        return NR.stage(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode==DUCK_MODE:
        from finish import local_sfx_ducking as worker
        return worker.stage(m,R,project,selected,guards,output,declared,code_only=False)
    if mode=='reviewed-sfx-binding':
        from finish import reviewed_sound as worker
        return worker.run_reviewed(m,R,project,selected,guards,output,declared=declared,code_only=False)
    if mode=='local-sfx-plan':
        from finish import local_sfx_mix as worker
        return worker.run_plan(m,R,project,selected,guards,output,declared=declared,code_only=False)
    if mode=='original-source':
        from series import original_source_record as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in DESIGN_ADOPTION:
        from assets import design_adoption as worker
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode in DESIGN_MEDIA+DESIGN_METADATA:
        from assets import design_returns as worker
        if mode=='design-art-return-bytes':return worker.stage_original(m,R,project,selected,guards,output,declared,approved_media=True)
        if mode=='design-art-raw':return worker.stage_raw(m,R,project,selected,guards,output,declared,approved_media=True)
        return worker.stage_metadata(m,R,project,selected,guards,output,declared,mode=mode,code_only=False)
    if mode=='sound-delivery-credit-work':
        from finish import sound_delivery_credit as worker
        return worker.stage(m,R,project,selected,guards,output,declared,code_only=False)
    if mode=='sound-procurement':
        from finish import sound_coordinator as worker
        return worker.procurement_stage(m,R,project,selected,guards,output,declared,code_only=False)
    if mode in ('sound-stems','sound-master'):
        from finish import sound_coordinator as worker
        if mode=='sound-stems':return worker.run_stems(m,R,project,selected,guards,output,declared=declared,approved_media=True,tools=mux_tools,timeout=timeout)
        return worker.run_master(m,R,project,selected,guards,output,declared=declared,code_only=False)
    if mode in ('raster','ledger'):
        from render import native_raster_worker as worker
        return (worker.staged_recipe if mode=='raster' else worker.staged_ledger)(m,R,project,selected,guards,output,declared,code_only=False)
    if mode=='candidate':
        from render import candidate_coordinator as worker
        return worker.staged_candidate(m,R,project,selected,guards,output,declared,approved_media=True,timeout=timeout)
    if mode in ('intent','master'):
        from film import mux_coordinator as worker
        if mode=='intent':return worker.run_intent(m,R,project,selected,guards,output,declared=declared,code_only=False)
        return worker.run_master(m,R,project,selected,guards,output,declared=declared,approved_media=True,tools=mux_tools,timeout=timeout)
    raise ValueError('unrecognized trusted in-process worker')

def load(project,out,expected_project_sha=None):
    pf=Path(project).resolve(); home=pf.parent; bad=[]; POL=PL.POLICY; known=set(POL['gates'])|set(POL['raw'])
    try:
        raw=pf.read_bytes()
        if expected_project_sha is not None and hashlib.sha256(raw).hexdigest()!=expected_project_sha:raise Invalid(['exact project bytes changed before runner load'])
        P=json.loads(raw)
    except Invalid:raise
    except Exception as x: raise Invalid([f'the project file cannot be read: {type(x).__name__}'])
    tok=lambda x:isinstance(x,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._ -]{0,63}',x) is not None
    if not isinstance(P,dict) or not tok(P.get('name')): raise Invalid(['the project needs a short plain name'])
    S=P.get('stages'); seen=set(); made=set(); where={}; roster={}; RESERVED={'manifest.json','manifest.json.lock','gate-report.md','gate-report.json','repair-orders.json','dag-schedule.json','logs'}
    if not isinstance(S,list) or not S: raise Invalid(['the project lists no stages'])
    from studio import legacy_fence
    bad.extend(legacy_fence.issues(P,R))
    if 'render_mode' in P:
        from studio import optical_profile as OPT
        bad.extend(OPT.profile_issues(P))
    fps_=P.get('fps',24); fps_=fps_ if isinstance(fps_,list) else [fps_]
    if not fps_ or any(type(x) is not int or x not in bodies.timeline.RATES for x in fps_): bad.append(f"fps is one or more of {', '.join(map(str,sorted(bodies.timeline.RATES)))}")
    def draws(d,kind):
        if kind in ('depth-ranked-raster','environment-depth-ranked-raster'):return isinstance(d,dict) and set(d)=={'rate','n','i','rank'} and d['rate'] in ('24','48','60') and all(type(d[k]) is int and d[k]>=0 for k in ('n','i','rank'))
        if kind in DESIGN_MEDIA+NATIVE_RENDER_MEDIA+('production-optical-observed-mask','articulation-renderer-mask','articulation-pose-layer'):return design_draws(d)
        expected={'actor','side','part','item'} if kind in ('cel-candidate','production-cel','production-art-raw') else {'actor','side','part'}
        return (isinstance(d,dict) and set(d)==expected and tok(d['actor']) and tok(d['part']) and d['side'] in ('L','R','C')
                and ('item' not in expected or isinstance(d['item'],str) and re.fullmatch('[a-f0-9]{64}',d['item']) is not None))

    for st in S:
        sid=st.get('id') if isinstance(st,dict) else None
        if not tok(sid): bad.append('every stage needs a short plain id'); continue
        if sid in seen: bad.append(f'stage id {sid} is used twice')
        if 'department' in st and not tok(st['department']): bad.append(f'{sid}: department is a short plain name')
        A_=st.get('assets',{})
        if not isinstance(A_,dict) or any(not isinstance(v,dict) or not re.fullmatch('[0-9a-f]{64}',str(v.get('sha256',''))) or not str(v.get('is','')).strip() for v in A_.values()): bad.append(f'{sid}: assets names each file with its sha256 and what it is')
        elif set(A_)-set(st.get('files',[]) if isinstance(st.get('files',[]),list) else []): bad.append(f'{sid}: assets names a file this stage does not list')
        for z in list(A_.values() if isinstance(A_,dict) else [])+[o for o in st.get('makes') or [] if isinstance(o,dict)]:
            if isinstance(z,dict) and 'draws' in z and not draws(z['draws'],z.get('kind')): bad.append(f'{sid}: draws names exact actor, side and part; native cel candidates also require an exact 64-hex job item')
            if isinstance(z,dict) and z.get('kind') in ('cel-candidate','production-cel','production-art-raw',*NATIVE_RENDER_MEDIA) and ('draws' not in z or not tok(z.get('shot')) or not isinstance(z.get('frames'),list) or len(z['frames'])!=2 or any(type(v) is not int for v in z['frames']) or z['frames'][0]<0 or z['frames'][1]!=z['frames'][0]+1): bad.append(f'{sid}: native cel candidate requires exact draws, shot and one native tick')
        if ('files' in st)==('run' in st): bad.append(f'{sid}: a stage either lists source files or runs one command')
        elif 'files' in st:
            if 'inputs' in st or 'guard_inputs' in st:bad.append(f'{sid}: source stage cannot select command or guard inputs')
            if st.get('needs',[])!=[]:bad.append(f'{sid}: source stage cannot declare executable dependencies')
            if not isinstance(st['files'],list) or not st['files'] or any(not isinstance(f,str) or not inside(R/f,(R,home)) for f in st['files']): bad.append(f'{sid}: source files must sit inside the tools or the project\'s own folder')
            k_=st.get('kind','code'); GIV=POL.get('given',[])
            if k_ not in POL['raw'] and k_ not in GIV: bad.append(f"{sid}: files are registered as a raw kind ({', '.join(POL['raw'])}) or as a kind a project is given ({', '.join(GIV)})")
            if k_==SUPPLIED_BACKGROUND_SOURCE and (not isinstance(A_,dict) or not isinstance(st.get('files'),list) or not all(Path(f).suffix=='.png' and f in A_ for f in st.get('files',[]))):bad.append(f'{sid}: explicit supplied PNG source digest/description required')
            if k_ in GIV:
                for f in st['files'] if isinstance(st['files'],list) else []:
                    i_=f'{k_}:{Path(str(f)).stem}'
                    if not tok(Path(str(f)).stem) or i_ in made: bad.append(f'{sid}: every {k_} file needs a short plain name of its own, used once in the project ({Path(str(f)).name})')
                    made.add(i_)
        else:
            dependencies=st.get('needs',[])
            if not isinstance(dependencies,list) or any(not isinstance(n,str) for n in dependencies) or len(set(dependencies))!=len(dependencies):
                bad.append(f'{sid}: needs must be a unique list of earlier stage IDs');dependencies=[]
            for n in dependencies:
                if n not in seen: bad.append(f'{sid}: needs {n}, which is not a stage declared before it (undeclared, or a loop)')
            run=st['run']
            if not (isinstance(run,list) and len(run)>1 and all(isinstance(x,str) for x in run) and run[0]=='{py}'): bad.append(f'{sid}: the command is a list that starts with {{py}}; only this Python is run')
            if not inside(R/str(st.get('cwd','.')),(R,)): bad.append(f'{sid}: the working folder must be inside the tools')
            try:coordinator_mode(st)
            except (ValueError,TypeError,AttributeError) as e:bad.append(f'{sid}: {e}')
            mk=st.get('makes')
            if not isinstance(mk,list) or not mk: bad.append(f'{sid}: a command stage says what it makes')
            for o in mk if isinstance(mk,list) else []:
                if not isinstance(o,dict) or not (tok(o.get('id')) or o.get('kind')=='bloodshot-raster' and isinstance(o.get('id'),str) and re.fullmatch(r'native-raster-[a-f0-9]{64}',o['id']) or o.get('kind')=='depth-ranked-raster' and isinstance(o.get('id'),str) and re.fullmatch(r'depth-rank-[a-f0-9]{64}',o['id']) or o.get('kind')=='environment-depth-ranked-raster' and isinstance(o.get('id'),str) and re.fullmatch(r'environment-rank-[a-f0-9]{64}',o['id'])) or o['id'] in made: bad.append(f'{sid}: every output needs its own plain id, used once in the project'); continue
                made.add(o['id']); p=str(o.get('path',''))
                if not p or Path(p).is_absolute() or '..' in Path(p).parts or p.startswith('.'): bad.append(f"{sid}: output {o['id']} needs a relative path inside the output folder"); continue
                c=tuple(unicodedata.normalize('NFC',x).casefold() for x in Path(os.path.normpath(p)).parts)          # the path as the disk will see it
                if c[0] in RESERVED or any(x.startswith('.') for x in c): bad.append(f"{sid}: output {o['id']} would sit on a name the runner keeps for itself ({p})")
                for c2,o2 in where.items():
                    if c==c2: bad.append(f"{sid}: outputs {o2} and {o['id']} are the same file ({p})")
                    elif c[:len(c2)]==c2 or c2[:len(c)]==c: bad.append(f"{sid}: output {o['id']} ({p}) sits inside, or holds, output {o2}")
                where[c]=o['id']
                if o.get('kind') not in known: bad.append(f"{sid}: output {o['id']} is of a kind the policy does not know ({o.get('kind')})")
                elif o['kind']==AMODAL_PACKET and run!=['{py}',TYPED_POSE_INTAKE_WORKER,TYPED_POSE_INTAKE_MODE]:bad.append(f'{sid}: derived independent packet requires private pose intake')
                elif o['kind']==PROVIDER_REQUEST_MODE and run!=['{py}',PROVIDER_REQUEST_WORKER,PROVIDER_REQUEST_MODE]:bad.append(f'{sid}: generated provider request needs the registered validator')
                elif o['kind'] in (PL.PDR.DOC[0],PL.PDR.DOC[-1]) and run!=['{py}',PROVIDER_POSITION_WORKER,PROVIDER_POSITION_MODE]:bad.append(f'{sid}: generated provider position needs the registered validator')
                elif o['kind'] in ('provider-preflight',) and run!=['{py}',PROVIDER_PREFLIGHT_WORKER,PROVIDER_PREFLIGHT_MODE]:bad.append(f'{sid}: generated provider-preflight needs the registered validator')
                elif o['kind'] in ('provider-executor-attestation','studio-readiness','provider-readiness') and run!=['{py}',PROVIDER_READINESS_WORKER,PROVIDER_READINESS_MODE]:bad.append(f'{sid}: generated provider-readiness-stage needs the registered validator')
                elif o['kind'] in ('art-execution-authorization',) and run!=['{py}',PROVIDER_ELIGIBILITY_WORKER,PROVIDER_ELIGIBILITY_MODE]:bad.append(f'{sid}: generated provider-eligibility needs the registered validator')
                elif o['kind'] in ('provider-process-start-attestation',) and run!=['{py}',PROVIDER_START_WORKER,PROVIDER_START_MODE]:bad.append(f'{sid}: generated provider-start needs the registered validator')
                elif o['kind'] in ('provider-terminal-delivery-evidence','provider-terminal-attestation') and run!=['{py}',PROVIDER_TERMINAL_WORKER,PROVIDER_TERMINAL_MODE]:bad.append(f'{sid}: generated provider-terminal-stage needs the registered validator')
                elif o['kind'] in ('provider-billing-record','provider-charge-source','provider-charge-attestation','provider-settlement-attestation') and run!=['{py}',PROVIDER_SETTLEMENT_WORKER,PROVIDER_SETTLEMENT_MODE]:bad.append(f'{sid}: generated provider-settlement-stage needs the registered validator')
                elif o['kind'] in PL.PDR.EVIDENCE[:3] and run!=['{py}',PROVIDER_ATTEST_WORKER,PROVIDER_ATTEST_MODE]:bad.append(f'{sid}: generated provider attestation needs the registered validator')
                elif o['kind']==PROVIDER_TOOL_MODE and run!=['{py}',PROVIDER_TOOL_WORKER,PROVIDER_TOOL_MODE]:bad.append(f'{sid}: generated tool evidence needs the registered validator')
                elif o['kind']==SCENE_FINISHING_WORK_MODE and run!=['{py}',SCENE_FINISHING_WORK_WORKER,SCENE_FINISHING_WORK_MODE]:bad.append(f"{sid}: exact private diagnostic scene finishing work required")
                elif o['kind']==SCENE_GLOBAL_DEPARTMENT_JOIN_MODE and run!=['{py}',SCENE_GLOBAL_DEPARTMENT_JOIN_WORKER,SCENE_GLOBAL_DEPARTMENT_JOIN_MODE]:bad.append(f"{sid}: exact private diagnostic global source department join required")
                elif o['kind']==SCENE_ENVIRONMENT_ROSTER_MODE and run!=['{py}',SCENE_ENVIRONMENT_ROSTER_WORKER,SCENE_ENVIRONMENT_ROSTER_MODE]:bad.append(f"{sid}: exact private diagnostic global source-local environment roster required")
                elif o['kind']==SCENE_ENVIRONMENT_MODE and run!=['{py}',SCENE_ENVIRONMENT_WORKER,SCENE_ENVIRONMENT_MODE]:bad.append(f"{sid}: exact private diagnostic source-local environment input worker required")
                elif o['kind']==SCENE_ENVIRONMENT_VIEW_MODE and run!=['{py}',SCENE_ENVIRONMENT_VIEW_WORKER,SCENE_ENVIRONMENT_VIEW_MODE]:bad.append(f"{sid}: exact private diagnostic source-local environment view-work worker required")
                elif o['kind']==SCENE_RUNTIME_ACOUSTIC_WORK_MODE and run!=['{py}',SCENE_RUNTIME_ACOUSTIC_WORK_WORKER,SCENE_RUNTIME_ACOUSTIC_WORK_MODE]:bad.append(f"{sid}: exact private diagnostic runtime acoustic work worker required")
                elif o['kind']==SCENE_RUNTIME_SOUND_ROSTER_MODE and run!=['{py}',SCENE_RUNTIME_SOUND_ROSTER_WORKER,SCENE_RUNTIME_SOUND_ROSTER_MODE]:bad.append(f"{sid}: exact private diagnostic runtime sound roster worker required")
                elif o['kind'] in CHAPTER_NARRATOR_MODES and run!=['{py}',CHAPTER_NARRATOR_WORKER,o['kind']]:bad.append(f'{sid}: exact chapter narrator timing worker required')
                elif o['kind'] in GLOBAL_NARRATOR_MODES and run!=['{py}',GLOBAL_NARRATOR_WORKER,o['kind']]:bad.append(f"{sid}: exact approved global original narrator worker required")
                elif o['kind']==CHAPTER_LOCAL_AUDIO_INTENT_MODE and run!=['{py}',CHAPTER_LOCAL_AUDIO_INTENT_WORKER,CHAPTER_LOCAL_AUDIO_INTENT_MODE]:bad.append(f"{sid}: exact approved chapter-local audio intent worker required")
                elif o['kind']==CHAPTER_LOCAL_AUDIO_WORK_MODE and run!=['{py}',CHAPTER_LOCAL_AUDIO_WORK_WORKER,CHAPTER_LOCAL_AUDIO_WORK_MODE]:bad.append(f"{sid}: exact private canonical chapter-local acoustic work worker required")
                elif o['kind']==CHAPTER_GLOBAL_AUDIO_WORK_MODE and run!=['{py}',CHAPTER_GLOBAL_AUDIO_WORK_WORKER,CHAPTER_GLOBAL_AUDIO_WORK_MODE]:bad.append(f"{sid}: exact private canonical chapter acoustic work worker required")
                elif o['kind']==CHAPTER_SCENE_COMPLETION_MODE and run!=['{py}',CHAPTER_SCENE_COMPLETION_WORKER,CHAPTER_SCENE_COMPLETION_MODE]:bad.append(f"{sid}: exact private canonical chapter scene completion worker required")
                elif o['kind']==CHAPTER_GLOBAL_STATE_MODE and run!=['{py}',CHAPTER_GLOBAL_STATE_WORKER,CHAPTER_GLOBAL_STATE_MODE]:bad.append(f"{sid}: exact private canonical chapter global state worker required")
                elif o['kind']==CHAPTER_GLOBAL_SOURCE_MODE and run!=['{py}',CHAPTER_GLOBAL_SOURCE_WORKER,CHAPTER_GLOBAL_SOURCE_MODE]:bad.append(f"{sid}: exact private whole canonical chapter source worker required")
                elif o['kind']==GLOBAL_STATE_ADMISSION_MODE and run!=['{py}',GLOBAL_STATE_ADMISSION_WORKER,GLOBAL_STATE_ADMISSION_MODE]:bad.append(f"{sid}: exact approved source-global state admission worker required")
                elif o['kind']==GLOBAL_AUDIO_ADMISSION_MODE and run!=['{py}',GLOBAL_AUDIO_ADMISSION_WORKER,GLOBAL_AUDIO_ADMISSION_MODE]:bad.append(f"{sid}: exact approved source-global audio admission worker required")
                elif o['kind'] in GLOBAL_AUDIO_MIX_MODES and run!=['{py}',GLOBAL_AUDIO_MIX_WORKER,o['kind']]:bad.append(f"{sid}: exact approved global audio PCM/master worker required")
                elif o['kind'] in GLOBAL_VISUAL_MODES and run!=['{py}',GLOBAL_VISUAL_REVIEW_WORKER if o['kind']==GLOBAL_VISUAL_MODES[2] else GLOBAL_VISUAL_WORKER,o['kind']]:bad.append(f"{sid}: exact whole-source private visual per-rate worker required")
                elif o['kind'] in GLOBAL_FINAL_PLAYBACK_MODES and run!=['{py}',GLOBAL_FINAL_PLAYBACK_WORKER,o['kind']]:bad.append(f"{sid}: exact private whole-source final playback worker required")
                elif o['kind'] in GLOBAL_MUX_MODES and run!=['{py}',GLOBAL_MUX_WORKER,o['kind']]:bad.append(f"{sid}: exact approved whole-source AV mux worker required")
                elif o['kind']==SCENE_GLOBAL_VISUAL_ADMISSION_MODE and run!=['{py}',SCENE_GLOBAL_VISUAL_ADMISSION_WORKER,SCENE_GLOBAL_VISUAL_ADMISSION_MODE]:bad.append(f"{sid}: exact whole-source private visual admission worker required")
                elif o['kind']==SCENE_GLOBAL_AUDIO_ASSEMBLY_MODE and run!=['{py}',SCENE_GLOBAL_AUDIO_ASSEMBLY_WORKER,SCENE_GLOBAL_AUDIO_ASSEMBLY_MODE]:bad.append(f"{sid}: exact diagnostic global audio assembly worker required")
                elif o['kind']==SCENE_LOCAL_EFFECTS_MASTER_MODE and run!=['{py}',SCENE_LOCAL_EFFECTS_MASTER_WORKER,SCENE_LOCAL_EFFECTS_MASTER_MODE]:bad.append(f"{sid}: exact approved local effects master worker required")
                elif o['kind']==SCENE_LOCAL_AUDIO_INTENT_MODE and run!=['{py}',SCENE_LOCAL_AUDIO_INTENT_WORKER,SCENE_LOCAL_AUDIO_INTENT_MODE]:bad.append(f"{sid}: exact approved-source local audio intent worker required")
                elif o['kind']==SCENE_RUNTIME_SOUND_MODE and run!=['{py}',SCENE_RUNTIME_SOUND_WORKER,SCENE_RUNTIME_SOUND_MODE]:bad.append(f"{sid}: exact private diagnostic runtime sound worker required")
                elif o['kind']==SCENE_GLOBAL_PHYSICAL_WORK_MODE and run!=['{py}',SCENE_GLOBAL_PHYSICAL_WORK_WORKER,SCENE_GLOBAL_PHYSICAL_WORK_MODE]:bad.append(f"{sid}: exact private diagnostic source-global physical work worker required")
                elif o['kind']==CHAPTER_ORDINARY_ACTOR_MODE and run!=['{py}',CHAPTER_ORDINARY_ACTOR_WORKER,CHAPTER_ORDINARY_ACTOR_MODE]:bad.append(f'{sid}: exact chapter ordinary local actor producer required')
                elif o['kind'] in CHAPTER_RUNTIME_MODES and run!=['{py}',CHAPTER_RUNTIME_WORKER,o['kind']]:bad.append(f'{sid}: exact private chapter runtime producer required')
                elif o['kind'] in CHAPTER_LOCAL_METRIC_MODES and run!=['{py}',CHAPTER_LOCAL_METRIC_WORKER,o['kind']]:bad.append(f'{sid}: exact private chapter local metric producer required')
                elif o['kind']==CHAPTER_INTRINSIC_METRIC_MODE and run!=['{py}',CHAPTER_INTRINSIC_METRIC_WORKER,CHAPTER_INTRINSIC_METRIC_MODE]:bad.append(f"{sid}: exact private chapter intrinsic metric procurement worker required")
                elif o['kind'] in CHAPTER_ENV_INTRINSIC_MODES and run!=['{py}',CHAPTER_ENV_INTRINSIC_WORKER,o['kind']]:bad.append(f"{sid}: exact private chapter environment documentary producer required")
                elif o['kind'] in CHAPTER_PROP_INTRINSIC_MODES and run!=['{py}',CHAPTER_PROP_INTRINSIC_WORKER,o['kind']]:bad.append(f"{sid}: exact private approved chapter prop intrinsic producer required")
                elif o['kind'] in CHAPTER_ACTOR_INTRINSIC_MODES and run!=['{py}',CHAPTER_ACTOR_INTRINSIC_WORKER,o['kind']]:bad.append(f"{sid}: exact private approved chapter actor intrinsic producer required")
                elif o['kind']==CHAPTER_DESIGN_MODES[0] and run!=['{py}',CHAPTER_DESIGN_WORKER,CHAPTER_DESIGN_MODES[0]]:bad.append(f"{sid}: exact private chapter design request producer required")
                elif o['kind']==SOURCE_WEATHER_WORK_MODE and run!=['{py}',SOURCE_WEATHER_WORKER,SOURCE_WEATHER_WORK_MODE]:bad.append(f"{sid}: exact private source-weather work producer required")
                elif o['kind']==CHAPTER_ENVIRONMENT_MODE and run!=['{py}',CHAPTER_ENVIRONMENT_WORKER,CHAPTER_ENVIRONMENT_MODE]:bad.append(f"{sid}: exact private chapter environment work producer required")
                elif o['kind']==CHAPTER_LOCAL_SCOPE_MODE and run!=['{py}',CHAPTER_LOCAL_SCOPE_WORKER,CHAPTER_LOCAL_SCOPE_MODE]:bad.append(f"{sid}: exact private chapter local metric scope worker required")
                elif o['kind'] in CHAPTER_SCENE_ASSET_MODES and run!=['{py}',CHAPTER_SCENE_ASSET_WORKER,o['kind']]:bad.append(f"{sid}: exact private canonical chapter scene asset source/work producer required")
                elif o['kind']==SCENE_GLOBAL_ACTOR_WORK_MODE and run!=['{py}',SCENE_GLOBAL_ACTOR_WORK_WORKER,SCENE_GLOBAL_ACTOR_WORK_MODE]:bad.append(f"{sid}: exact private diagnostic source-global actor work worker required")
                elif o['kind']==SCENE_ACTOR_VIEW_WORK_MODE and run!=['{py}',SCENE_ACTOR_VIEW_WORK_WORKER,SCENE_ACTOR_VIEW_WORK_MODE]:bad.append(f"{sid}: exact private diagnostic source-local actor view worker required")
                elif o['kind']==SCENE_DEPARTMENT_JOIN_MODE and run!=['{py}',SCENE_DEPARTMENT_JOIN_WORKER,SCENE_DEPARTMENT_JOIN_MODE]:bad.append(f"{sid}: exact private diagnostic scene department join worker required")
                elif o['kind']==SCENE_ACTOR_DRAWING_WORK_MODE and run!=['{py}',SCENE_ACTOR_DRAWING_WORK_WORKER,SCENE_ACTOR_DRAWING_WORK_MODE]:bad.append(f"{sid}: exact private diagnostic source-local actor drawing worker required")
                elif o['kind']==SCENE_LOCAL_NARRATION_MODE and run!=['{py}',SCENE_LOCAL_NARRATION_WORKER,SCENE_LOCAL_NARRATION_MODE]:bad.append(f"{sid}: exact private diagnostic local narrator timing worker required")
                elif o['kind']==SCENE_NARRATION_REVIEW_MODE and run!=['{py}',SCENE_NARRATION_REVIEW_WORKER,SCENE_NARRATION_REVIEW_MODE]:bad.append(f"{sid}: exact private diagnostic global narrator review worker required")
                elif o['kind']==SUPPLIED_FRAME_PROOF and run!=['{py}',SUPPLIED_FRAME_PROOF_WORKER,SUPPLIED_FRAME_PROOF]:bad.append(f"{sid}: exact signed supplied frame proof worker required")
                elif o['kind'] in (SUPPLIED_PROJECTION_REQUEST,)+SUPPLIED_PROJECTION_MEDIA and run!=['{py}',SUPPLIED_PROJECTION_WORKER,o['kind']]:bad.append(f"{sid}: supplied projection must use exact trusted worker")
                elif o['kind']==SUPPLIED_BACKGROUND_SOURCE:bad.append(f"{sid}: supplied background source must be an original listed source root, never generated")
                elif o['kind'] in SUPPLIED_BACKGROUND_MEDIA_MODES and run!=['{py}',SUPPLIED_BACKGROUND_WORKER,o['kind']]:bad.append(f"{sid}: supplied background observation/adoption requires exact trusted signed media worker")
                elif o['kind']==SUPPLIED_BACKGROUND_REQUEST_MODE and run!=['{py}',SUPPLIED_BACKGROUND_WORKER,SUPPLIED_BACKGROUND_REQUEST_MODE]:bad.append(f"{sid}: supplied background adoption request requires exact trusted metadata worker")
                elif o['kind'] in POL['raw'] and Path(p).suffix.lower() in MEDIA: bad.append(f"{sid}: output {o['id']} is a picture, film or sound file, so it cannot be made as {o['kind']}, which no gate looks at")
                if 'fps' in o and (type(o['fps']) is not int or o['fps'] not in fps_): bad.append(f"{sid}: output {o['id']} is at a rate the project does not deliver")
            if not isinstance(st.get('retries',1),int) or not 0<=st.get('retries',1)<=5: bad.append(f'{sid}: retries is a whole number from 0 to 5')
        try:
            if 'run' in st and ('inputs' in st or 'guard_inputs' in st):
                chosen=selected_inputs(st,roster)
                if coordinator_mode(st)==CHAPTER_COVERAGE_MODE:
                    from series import chapter_coverage_record as CC
                    CC.graph_scope(st,S,home,R)
                if coordinator_mode(st)==PROVIDER_REQUEST_MODE:
                    from studio import provider_request_stage as V
                    V.validate_inputs(st,S,chosen,home)
                if coordinator_mode(st)==PROVIDER_POSITION_MODE:
                    from studio import provider_position as V
                    V.validate_inputs(st,S,chosen,home)
                if coordinator_mode(st)==PROVIDER_PREFLIGHT_MODE:
                    from studio import provider_preflight_stage as V
                    V.validate_inputs(st,S,chosen,home)
                if coordinator_mode(st)==PROVIDER_READINESS_MODE:
                    from studio import provider_readiness_stage as V
                    V.validate_inputs(st,S,chosen,home)
                if coordinator_mode(st)==PROVIDER_ELIGIBILITY_MODE:
                    from finish import art_execution as V
                    V.validate_inputs(st,S,chosen,home)
                if coordinator_mode(st)==PROVIDER_START_MODE:
                    from studio import art_executor_runtime as V
                    V.validate_inputs(st,S,chosen,home)
                if coordinator_mode(st)==PROVIDER_TERMINAL_MODE:
                    from studio import provider_terminal_stage as V
                    V.validate_inputs(st,S,chosen,home)
                if coordinator_mode(st)==PROVIDER_SETTLEMENT_MODE:
                    from studio import provider_settlement_stage as V
                    V.validate_inputs(st,S,chosen,home)
                if coordinator_mode(st)==PROVIDER_ATTEST_MODE:
                    from studio import provider_attestation as V
                    V.validate_inputs(st,S,chosen,home)
                if coordinator_mode(st)==PROVIDER_TOOL_MODE:
                    from studio import provider_tool_validation as V
                    V.validate_inputs(st,S,chosen,home)
                if coordinator_mode(st)==SCENE_ACTOR_VIEW_WORK_MODE:actor_view_inputs(st,S,chosen)
                if coordinator_mode(st)==NATIVE_LAYOUT_AUTHOR_MODES[0]:native_layout_source_inputs(st,S,chosen,home)
                if coordinator_mode(st)==CHAPTER_ENVIRONMENT_MODE:chapter_environment_inputs(st,S,chosen)
                if coordinator_mode(st)==SOURCE_WEATHER_WORK_MODE:source_weather_inputs(st,S,chosen,home)
                if coordinator_mode(st)==CHAPTER_LOCAL_SCOPE_MODE:chapter_local_scope_inputs(st,S,chosen)
                if coordinator_mode(st) in CHAPTER_SCENE_ASSET_MODES:chapter_scene_asset_inputs(st,S,chosen,home)
                if coordinator_mode(st) in CHAPTER_DESIGN_MODES:chapter_design_inputs(st,S,chosen,home)
                if coordinator_mode(st) in (CHAPTER_LOCAL_AUDIO_INTENT_MODE,CHAPTER_LOCAL_AUDIO_WORK_MODE):chapter_local_audio_inputs(st,S,chosen,home)
                if coordinator_mode(st)==GLOBAL_AUDIO_ADMISSION_MODE:global_audio_admission_inputs(st,S,chosen,home)
                if coordinator_mode(st)==GLOBAL_AUDIO_MIX_MODES[0] and st.get('guard_inputs'):
                    from studio import chapter_sound_requests as sound
                    sound.pcm_siblings(S,chosen,st['guard_inputs'])
                if coordinator_mode(st)==CHAPTER_GLOBAL_AUDIO_WORK_MODE:chapter_global_audio_inputs(st,S,chosen,home)
                if coordinator_mode(st)==CHAPTER_SCENE_COMPLETION_MODE:chapter_scene_completion_inputs(st,S,chosen,home)
                if coordinator_mode(st)==CHAPTER_GLOBAL_STATE_MODE:chapter_global_state_inputs(st,S,chosen)
                if coordinator_mode(st)==CHAPTER_GLOBAL_SOURCE_MODE:chapter_global_source_inputs(st,S,chosen)
                if coordinator_mode(st) in CHAPTER_RUNTIME_MODES+CHAPTER_ORDINARY_MODES:chapter_runtime_ordinary_inputs(st,S,chosen)
                if coordinator_mode(st) in CHAPTER_LOCAL_METRIC_MODES:chapter_local_metric_inputs(st,S,chosen,home)
                if coordinator_mode(st)==CHAPTER_INTRINSIC_METRIC_MODE:chapter_intrinsic_metric_inputs(st,S,chosen)
                if coordinator_mode(st) in CHAPTER_ENV_INTRINSIC_MODES:chapter_environment_intrinsic_inputs(st,S,chosen,home)
                if coordinator_mode(st) in CHAPTER_PROP_INTRINSIC_MODES:chapter_prop_intrinsic_inputs(st,S,chosen,home)
                if coordinator_mode(st) in GLOBAL_VISUAL_MODES:global_visual_successor_inputs(st,S,chosen,P.get('render_mode'))
                if coordinator_mode(st)==SCENE_GLOBAL_VISUAL_ADMISSION_MODE:scene_global_visual_admission_inputs(st,S,chosen,P.get('render_mode'))
                if coordinator_mode(st)in GLOBAL_FINAL_PLAYBACK_MODES:global_final_playback_inputs(st,S,chosen)
                if coordinator_mode(st)in GLOBAL_MUX_MODES:scene_global_mux_inputs(st,S,chosen)
                if coordinator_mode(st) in SCENE_ORDINARY_MOTION_MODES:chapter_ordinary_motion_inputs(st,S,chosen,home)
                if coordinator_mode(st)==CHAPTER_ORDINARY_ACTOR_MODE:chapter_ordinary_actor_inputs(st,S,chosen)
                if coordinator_mode(st)==SCENE_ORDINARY_ACTOR_MODE:scene_ordinary_actor_inputs(st,S,chosen)
                if coordinator_mode(st) in CHAPTER_ACTOR_INTRINSIC_MODES:chapter_actor_intrinsic_inputs(st,S,chosen)
                if coordinator_mode(st)==SCENE_GLOBAL_ACTOR_WORK_MODE:global_actor_work_inputs(st,S,chosen)
                if coordinator_mode(st)==SCENE_GLOBAL_PHYSICAL_WORK_MODE:global_physical_work_inputs(st,S,chosen)
                if not st.get('diagnostic') and coordinator_mode(st) is None and articulation_guard_worker(st) is None:bad.append(f'{sid}: selected direct inputs are diagnostic only except exact trusted isolated coordinator; other production selection still held')
            roster[sid]=stage_artifact_ids(st,home)
        except (KeyError,TypeError,ValueError,AttributeError) as e:bad.append(f'{sid}: invalid explicit inputs or artifact roster ({e})')
        seen.add(sid)
    out=Path(out or R/'out'/P['name']).resolve()
    if out==R or out in R.parents or (inside(out,(R,)) and not inside(out,(R/'out',))): bad.append('the output folder may not be inside the tools (only under their out/ folder) or contain them')
    if not bad:
        from plan import story_scene_graph as TSG
        try:
            TSG.validate(P,home,R)
            from studio import typed_actor_inputs as AI
            AI.validate_project(P)
        except (ValueError,TypeError,KeyError,AttributeError) as e:bad.append('typed scene graph: '+str(e))
    if bad: raise Invalid(bad)
    return P,home,out
def not_true(m,result,POL):
    """NOT APPLICABLE lines that the obligations contradict: the film has something the rule is owed on, and the gate said there was nothing"""
    if not result: return []
    owed={}; out=[]
    for o in result['obligations']:
        if o['rule'] and not o['entity'].startswith('none:') and o['state'] not in(obligations.MET,obligations.EXCUSED): owed.setdefault(o['rule'].rsplit('/',1)[-1],[]).append(o['entity'])
    for i,a in m.d['artifacts'].items():
        for g,rv in (POL['gates'].get(a['kind']) or {}).items():
            for e in (m.verdict(i,g,rv) or {}).get('evidence',[]):
                if e['verdict']=='NOT APPLICABLE' and e['entity']==i and e['rule'] in owed: out.append(dict(code='UNTRUE NOT APPLICABLE',artifact=i,gate=g,detail=f"{e['rule']} says there is nothing for it here; the film has {', '.join(owed[e['rule']][:4])}"))
    return out
def repair_orders(project,out,P,m,S,LN,rid):
    """OUT/repair-orders.json: one order for everything that failed in this run, for the department that can cure it. Orders only: nothing is carried out here.
    Carrying them out is studio/repair.py repair(judge, workers, ...), with workers handed in by whoever calls it"""
    import repair as RP
    F=[]
    for r in S:
        for i in r['makes']:
            if i not in m.d['artifacts']:continue
            a=m.d['artifacts'][i]
            for g,rv in (PL.POLICY['gates'].get(a['kind']) or {}).items():
                if g in PL.POLICY.get('human',{}):
                    v=m.verdict(i,g,rv)
                    E=v['evidence'] if v and not m._signed(v,PL.POLICY['human'][g],action='verdict',i=i,gate=g,rule_version=rv,finding='',decision=v['verdict'],evidence=v['evidence']) else []
                else:E=gateset.witness_rows(m,i,a['version'],a['fp'],g,rv) or []
                F += [dict(e,artifact=i,version=a['version'],gate=g,run=rid) for e in E if e['verdict']=='FAIL']
    F+=[dict(f,artifact=f.get('artifact') or f.get('entity')) for f in LN if f['verdict']=='FAIL']; O=[]
    if F:
        try: rules=(obligations._REGISTRY or [obligations.REG.Registry()])[0].rules; O=RP.orders(F,RP.Project(project,out),rules)
        except Exception as x: O=[dict(id='none',rule='REPAIR',entity='project',status='ESCALATED',observed='',why=f'the orders could not be worked out ({type(x).__name__}: {str(x)[:140]})',cause='unknown',department=None,artifact=None)]
    grouped={}
    for f in F:grouped.setdefault(RP.key(f),[]).append(f)
    for o in O:
        mine=grouped.get(o.get('key'),[]); o.update(unit=next((f.get('unit') for f in mine),None),units=[u for f in mine for u in (f.get('missing') or f.get('missing_units') or [])][:200],findings=[f.get('key') for f in mine][:50])
        if o['status']=='OPEN': o['status']='PLANNED'
    dep={st['id']:st.get('department') for st in P['stages']}
    O+=[dict(id=hashlib.sha256(f"{r['stage']}/run".encode()).hexdigest()[:12],key=f"stage/{r['stage']}",rule='RUN',entity=r['stage'],unit='stage',units=[r['stage']],artifact=None,stage=r['stage'],observed='; '.join(r['why'])[:400],cause='the command failed; see its log',department=dep.get(r['stage']),status='PLANNED' if dep.get(r['stage']) else 'ESCALATED',why='' if dep.get(r['stage']) else 'the stage names no department') for r in S if r['state']=='FAILED']
    (out/'repair-orders.json').write_text(json.dumps(dict(project=P['name'],runId=rid,time=now(),dry_run=True,orders=O),indent=1,default=str)); return O
def alive(pid):
    try: os.kill(pid,0); return True
    except Exception: return False
class DagFixture:
    # In-process diagnostic fixture injection, never a production worker.
    # No CLI enables this object; live backend enrollment is separate.
    def __init__(self,backend,clock=time.monotonic,sleep=time.sleep,budget_seconds=60,workers=1):
        self.backend=backend;self.clock=clock;self.sleep=sleep;self.budget_seconds=budget_seconds;self.workers=workers

def _calibrated_sources(project):
    return (isinstance(project,dict) and isinstance(project.get('stages'),list) and
            any(isinstance(st,dict) and 'files' in st and st.get('kind')=='optical-calibrated-view-delivery'
                for st in project['stages']))


def run(project,out=None,quiet=False,release=None,dag=None,approved_media=False,mux_tools=None,media_authorization=None,expected_project_sha=None,*,_blank_inventory_scope=None,chapter_continuation=False,_character_inventory_scope=None,review_request=None,review_ref=None):
    """Scope ALL downstream witness/replay calls to the same exact codec policy.
    Default code-only runs never launch a codec through the soundtrack gate.
    An authorized media run with pins has one bounded 30-minute codec scope;
    nested sound stages may tighten, never extend, that deadline.
    """
    from finish import sound_worker as SW
    from studio import media_authority as MA
    from contextlib import nullcontext
    from studio import signer as SG
    authctx=nullcontext();blank_frontier=None
    try:
        if review_ref is not None and (chapter_continuation is not True or review_request is not None
                or type(review_ref) is not tuple or len(review_ref)!=2 or not all(isinstance(x,str) and x for x in review_ref)):
            raise MA.Refused('review requires one pinned assignment path and exclusive authorized continuation')
        if review_request is not None and (chapter_continuation is not True or type(review_request) is not dict
                or set(review_request)!={'proof','reply'} or type(review_request['proof']) is not dict
                or (review_request['reply'] is not None and type(review_request['reply']) is not dict)):
            raise MA.Refused('review requires a pinned assignment and exclusive authorized continuation')
        if _character_inventory_scope is not None and (approved_media is not True or release is not None
                or dag is not None or not expected_project_sha or chapter_continuation or _blank_inventory_scope is not None):
            raise MA.Refused('character proof requires a pinned signed graph and exclusive inventory replay')
        if chapter_continuation and (approved_media is not True or not expected_project_sha or release is not None or dag is not None or _blank_inventory_scope is not None):
            raise MA.Refused('chapter advance requires exact signed current project, no publication, DAG or blank replay')
        # Private global narration review must not let routine raw given
        # source intake hash/parse audio before exact owner media authority.
        # Inspect project JSON only; no change to legacy single-plan NRW.
        try:
            private_raw=Path(project).read_bytes();private_graph=json.loads(private_raw)
        except (OSError,ValueError,TypeError):private_graph=None
        if _calibrated_sources(private_graph) and (approved_media is not True or
                not MA.ordinary_scene_stages(private_graph)):
            raise MA.Refused('calibrated deliveries require a signed private scene before source intake')
        if review_request is not None or review_ref is not None:
            # Inspect the declaration before loading project inputs. A
            # foreign request cannot trigger a source or review read.
            from studio import typed_review_handoff as H
            try:
                if H.is_preview(private_graph):
                    H.preview_frontier(private_graph)
                else:
                    H._last(private_graph,Path(project).absolute().parent)
                if not MA.ordinary_scene_stages(private_graph):
                    raise MA.Refused('missing private review')
            except (ValueError,KeyError,TypeError,AttributeError,IndexError,Invalid) as exc:
                raise MA.Refused('review requires an exact pending visual or playback stage or a complete preview roster') from exc
        if MA.ordinary_scene_stages(private_graph):
            if approved_media is not True:raise MA.Refused('code-only: private ordinary scene graph blocked before any source read')
            if expected_project_sha is not None and hashlib.sha256(private_raw).hexdigest()!=expected_project_sha:raise MA.Refused('private ordinary scene project changed before authorization')
            try:
                early=MA.ordinary_scene_graph_before_read(private_graph,private_raw,media_authorization,mux_tools,coordinator_mode,MEDIA_MODES)
                if (review_request is not None or review_ref is not None) and H.is_preview(private_graph):
                    H.preview_grant(private_graph,early)
            except (ValueError,KeyError,TypeError,AttributeError) as e:raise MA.Refused('private ordinary scene before-read scope blocked: '+str(e)) from e
            expected_project_sha=hashlib.sha256(private_raw).hexdigest()
        if isinstance(private_graph,dict) and isinstance(private_graph.get('stages'),list) and any(type(st) is dict and ((st.get('run') or [])[:2] in (['{py}',SCENE_NARRATION_REVIEW_WORKER],['{py}',SCENE_LOCAL_NARRATION_WORKER],['{py}',SCENE_RUNTIME_SOUND_WORKER],['{py}',GLOBAL_MUX_WORKER],['{py}',CHAPTER_NARRATOR_WORKER],['{py}',GLOBAL_NARRATOR_WORKER],['{py}',GLOBAL_AUDIO_ADMISSION_WORKER],['{py}',GLOBAL_AUDIO_MIX_WORKER],['{py}',SCENE_GLOBAL_AUDIO_ASSEMBLY_WORKER],['{py}',SCENE_LOCAL_EFFECTS_MASTER_WORKER],['{py}',SCENE_LOCAL_AUDIO_INTENT_WORKER],['{py}',SCENE_RUNTIME_SOUND_ROSTER_WORKER],['{py}',SCENE_RUNTIME_ACOUSTIC_WORK_WORKER]) or any(type(x) is dict and x.get('kind') in (SCENE_NARRATION_REVIEW_MODE,SCENE_LOCAL_NARRATION_MODE,SCENE_RUNTIME_SOUND_MODE,SCENE_RUNTIME_SOUND_ROSTER_MODE,SCENE_RUNTIME_ACOUSTIC_WORK_MODE,SCENE_LOCAL_AUDIO_INTENT_MODE,SCENE_LOCAL_EFFECTS_MASTER_MODE,SCENE_GLOBAL_AUDIO_ASSEMBLY_MODE,GLOBAL_AUDIO_ADMISSION_MODE,*CHAPTER_NARRATOR_MODES,*GLOBAL_NARRATOR_MODES,*GLOBAL_AUDIO_MIX_MODES,*GLOBAL_MUX_MODES) for x in st.get('makes',[]) or [])) for st in private_graph['stages']):
            if approved_media is not True:raise MA.Refused('code-only: private original narrator graph blocked before any source read')
            if expected_project_sha is not None and hashlib.sha256(private_raw).hexdigest()!=expected_project_sha:raise MA.Refused('private narrator project changed before authorization')
            try:MA.narrator_graph_before_read(private_graph,private_raw,media_authorization,mux_tools,coordinator_mode,MEDIA_MODES)
            except (ValueError,KeyError,TypeError,AttributeError) as e:raise MA.Refused('private narrator before-read scope blocked: '+str(e)) from e
            # Pin the same project bytes for every subsequent load.
            expected_project_sha=hashlib.sha256(private_raw).hexdigest()
        if isinstance(private_graph,dict) and isinstance(private_graph.get('stages'),list) and any(type(st) is dict and ((st.get('run') or [])[:2] in (['{py}',CHAPTER_LOCAL_AUDIO_INTENT_WORKER],['{py}',SOURCE_WEATHER_WORKER],['{py}',CHAPTER_LOCAL_AUDIO_WORK_WORKER],['{py}',CHAPTER_GLOBAL_AUDIO_WORK_WORKER],['{py}',CHAPTER_SCENE_COMPLETION_WORKER],['{py}',CHAPTER_GLOBAL_STATE_WORKER],['{py}',CHAPTER_GLOBAL_SOURCE_WORKER],['{py}',CHAPTER_ORDINARY_ACTOR_WORKER],['{py}',CHAPTER_RUNTIME_WORKER],['{py}',CHAPTER_ORDINARY_WORKER],['{py}',CHAPTER_LOCAL_METRIC_WORKER],['{py}',CHAPTER_INTRINSIC_METRIC_WORKER],['{py}',CHAPTER_ENV_INTRINSIC_WORKER],['{py}',CHAPTER_ENVIRONMENT_WORKER],['{py}',CHAPTER_PROP_INTRINSIC_WORKER],['{py}',CHAPTER_LOCAL_SCOPE_WORKER],['{py}',CHAPTER_SCENE_ASSET_WORKER],['{py}',CHAPTER_DESIGN_WORKER],['{py}',CHAPTER_ACTOR_INTRINSIC_WORKER]) or any(type(o) is dict and o.get('kind') in (CHAPTER_LOCAL_AUDIO_INTENT_MODE,SOURCE_WEATHER_WORK_MODE,CHAPTER_LOCAL_AUDIO_WORK_MODE,CHAPTER_GLOBAL_AUDIO_WORK_MODE,CHAPTER_SCENE_COMPLETION_MODE,CHAPTER_GLOBAL_STATE_MODE,CHAPTER_GLOBAL_SOURCE_MODE,CHAPTER_ORDINARY_ACTOR_MODE,)+CHAPTER_RUNTIME_MODES+CHAPTER_LOCAL_METRIC_MODES+(CHAPTER_INTRINSIC_METRIC_MODE,)+CHAPTER_ENV_INTRINSIC_MODES+CHAPTER_PROP_INTRINSIC_MODES+(CHAPTER_ENVIRONMENT_MODE,CHAPTER_LOCAL_SCOPE_MODE,)+CHAPTER_SCENE_ASSET_MODES+CHAPTER_ACTOR_INTRINSIC_MODES+(CHAPTER_DESIGN_MODES[0],) for o in st.get('makes',[]) or [])) for st in private_graph['stages']):
            if approved_media is not True:raise MA.Refused('code-only: canonical chapter scene asset graph blocked before any source read')
            if expected_project_sha is not None and hashlib.sha256(private_raw).hexdigest()!=expected_project_sha:raise MA.Refused('private canonical chapter project changed before authorization')
            try:MA.chapter_scene_graph_before_read(private_graph,private_raw,media_authorization,mux_tools,coordinator_mode,MEDIA_MODES)
            except (ValueError,KeyError,TypeError,AttributeError) as e:raise MA.Refused('private canonical chapter before-read scope blocked: '+str(e)) from e
            expected_project_sha=hashlib.sha256(private_raw).hexdigest()
        if _blank_inventory_scope is not None and (approved_media is not True or release or dag is not None):
            raise MA.Refused('blank inventory replay requires exact signed media scope and no release or DAG')
        if approved_media is True:
            if media_authorization is None:raise MA.Refused('media run requested without separate signed owner authorization')
            P,home,target=load(project,out,expected_project_sha)
            if modern_render_profile_required(P) and P.get('render_mode') not in ('bloodshot','optical','ordinary-prop'):raise MA.Refused('actual modern rendering requires explicit guarded render profile')
            mp=target/'manifest.json'
            if not mp.is_file():raise MA.Refused('prepare and sign the exact current project source before requesting media')
            raw=Path(project).read_bytes()
            live=Manifest(mp,project=P['name'],trust=SG.PINNED)
            grant=MA.verify(live,P,raw,media_authorization,mux_tools,coordinator_mode,MEDIA_MODES)
            if (review_request is not None or review_ref is not None) and H.is_preview(P):
                try:H.preview_grant(P,grant)
                except (ValueError,KeyError,TypeError) as exc:raise MA.Refused('preview review grant changed') from exc
            if review_ref is not None:
                from studio import typed_story_advance as T
                try:
                    review_request=T._review(*review_ref,home)
                    if 'diagnosis' in review_request:
                        # Never take project, output or manager objects from the reply.
                        review_request['retake']=(Path(project).absolute(),target,expected_project_sha,
                                                   review_request.pop('diagnosis'))
                except (OSError,ValueError,KeyError,TypeError,AttributeError,IndexError) as exc:
                    raise MA.Refused('missing, malformed or changed review request') from exc
            if _blank_inventory_scope is not None:
                from studio import blank_cel_contract as BC
                try:
                    sr,pin=_blank_inventory_scope
                    blank_frontier=BC.frontier(raw,sr,pin,P,R,home,PL.POLICY,gateset.ROUTES,grant)
                except (ValueError,TypeError,KeyError,OSError) as e:raise MA.Refused('blank inventory replay frontier invalid: '+str(e)) from e
            if _character_inventory_scope is not None:
                from studio import character_raster_scope as CRS
                try:
                    sr,pin=_character_inventory_scope
                    blank_frontier=CRS.frontier(raw,sr,pin,P,R,home,PL.POLICY,gateset.ROUTES,grant)
                    if not blank_frontier:raise ValueError('missing actor frontier')
                except (ValueError,TypeError,KeyError,OSError) as e:
                    raise MA.Refused('character inventory replay refused: '+str(e)) from e
            authctx=MA.scope(media_authorization,raw,mux_tools,coordinator_mode,MEDIA_MODES,Path(project).resolve())
        context=SW.ST.no_codec_scope() if approved_media is not True or mux_tools is None else SW.ST.codec_scope(mux_tools,time.monotonic()+1800)
        with authctx,context:
            if review_request is not None:
                from studio import typed_review_handoff as H
                try:
                    if H.R.QUALIFICATIONS:
                        # Existing inventory replay rejects stale outputs instead
                        # of launching the producer. Stored verdicts alone cannot
                        # fill this process's technical witness table.
                        prior=H.frontier(live,P,home,review_request['proof'])
                        replay,_=_run(project,out,quiet,None,None,True,mux_tools,expected_project_sha,
                                      blank_frontier=prior)
                        if (not prior or replay.get('frontier_complete') is not True or
                                replay.get('producer_invoked') is not False or replay.get('released') is not None):
                            raise MA.Refused('review requires current technical witnesses')
                        live=Manifest(mp,project=P['name'],trust=SG.PINNED)
                    if H.is_preview(P):
                        if not H.R.QUALIFICATIONS:raise MA.Refused('qualified preview assignment required')
                        handoff=H.exchange(live,P,home,**review_request,stages=replay['stages'],base_sha=expected_project_sha)
                    else:
                        handoff=H.exchange(live,P,home,**review_request)
                    if handoff['review'].get('status')=='RETAKE_REQUIRED':
                        from studio import typed_review_desk as RD
                        handoff=RD.with_scope(live,P,home,raw,handoff)
                except (ValueError,TypeError,AttributeError,IndexError,KeyError,OSError,MA.Refused) as exc:
                    raise MA.Refused('independent review lacks a current qualified assignment or exact stage evidence') from exc
                return dict(project=P['name'],stages=[],released=None,chapter_continuation=handoff,
                            release=dict(blocked=True,source_authorised=False,problems=[])),3
            return _run(project,out,quiet,release,dag,approved_media,mux_tools,expected_project_sha,**({'blank_frontier':blank_frontier} if blank_frontier is not None else {}),**({'chapter_continuation':True} if chapter_continuation else {}),**({'character_replay':True} if _character_inventory_scope is not None else {}))
    except (SW.ST.Bad,MA.Refused) as e:
        return dict(project=str(Path(project).name),stages=[],released=None,release=dict(blocked=True,source_authorised=False,problems=[dict(code='MEDIA_AUTHORITY_BLOCKED',artifact='project',gate=None,detail=str(e))])),3
    except Invalid as e:
        return dict(project=str(Path(project).name),invalid=e.args[0],stages=[],release=dict(blocked=True,source_authorised=False,problems=[])),2

def _run(project,out=None,quiet=False,release=None,dag=None,approved_media=False,mux_tools=None,expected_project_sha=None,*,blank_frontier=None,chapter_continuation=False,character_replay=False):
    try: P,home,out=load(project,out,expected_project_sha)
    except Invalid as x:
        if not quiet: [print('INVALID',b) for b in x.args[0]]
        return dict(project=str(Path(project).name),invalid=x.args[0],stages=[],release=dict(blocked=True,source_authorised=False,problems=[])),2
    def blocked(reason):
        return dict(project=P['name'],stages=[],released=None,release=dict(blocked=True,source_authorised=False,problems=[dict(code='DAG BLOCKED',artifact='project',gate=None,detail=reason)])),3
    from studio import implementation_tables as IT
    from studio import media_authority as MA
    if _calibrated_sources(P) and (approved_media is not True or not expected_project_sha or
            not MA.ordinary_scene_stages(P)):
        return blocked('private calibrated delivery source intake is not authorized')
    try: implementation_stages=IT.scope(P['stages'])
    except (ValueError,OSError) as exc:return blocked(str(exc))
    if implementation_stages and dag is not None:return blocked('typed setup requires the ordinary receipt runner')
    # Interrupted coordinator is not evidence that its children stopped.
    if any((d/'dag-unreconciled').is_file() for d in (out/'.staging').glob('*')):
        return blocked('prior DAG attempt has no proven terminal reconciliation; staging and immutable versions preserved')
    if dag is not None:
        if not isinstance(dag,DagFixture):
            return blocked('parallel backend is not enrolled and verified available; no unsandboxed fallback')
        if release:return blocked('diagnostic DAG fixture cannot release anything')
        if type(dag.workers) is not int or not 1<=dag.workers<=6:
            return blocked('diagnostic integration proof permits one to six fixture workers, never live production')
        if any((not st.get('diagnostic') or any(o['kind'] not in ('data','report') or Path(o['path']).suffix.lower() not in ('.json','.txt','.csv','.md') for o in st['makes'])) if 'run' in st else st.get('kind','code') not in ('code','data','report') for st in P['stages']):
            return blocked('fixture DAG accepts only explicit diagnostic command stages with data/report outputs and raw data/code inputs')
    if release:
        problem=release_target(P,release,PL.POLICY)
        if problem:
            if not quiet:print('NOT RELEASED',problem['detail'])
            return dict(project=P['name'],stages=[],released=None,release=dict(blocked=True,source_authorised=False,problems=[problem])),3
    (out/'logs').mkdir(parents=True,exist_ok=True); rid=uuid.uuid4().hex[:12]; POL=PL.POLICY
    import lineage                                              # here, because lineage reads this module
    def log(level,msg,**k):
        with open(out/'logs'/'run.jsonl','a') as f: f.write(json.dumps(dict(timestamp=now(),level=level,service='studio.run',runId=rid,project=P['name'],message=msg,**k))+'\n')
        if not quiet: print(f"{level:5} {msg}"+(''.join(f' {a}={b}' for a,b in k.items() if a in('stage','state'))),flush=True)
    for d in (() if blank_frontier is not None else (out/'.staging').glob('*')):                        # folders left by a runner that was killed; a live runner's folder is left alone
        try: dead=not alive(int(d.name.rsplit('-',1)[1]))
        except Exception: dead=True
        if dead: shutil.rmtree(d,ignore_errors=True)
    stg=out/'.staging'/f'{rid}-{os.getpid()}'; stg.mkdir(parents=True); store=out/'.store'
    if dag is not None:(stg/'dag-unreconciled').write_text('coordinator active or outcome uncertain; preserve until proven reaped')
    dag_uncertain=False
    schedule=None
    m=Manifest(out/'manifest.json',project=P['name']); gateset.reset_witness(m)
    from render import return_cache
    return_cache.clear(m);src=P.get('source',{})
    if blank_frontier is not None and (m.d['source'].get('origin')!=src.get('origin','') or not m.source_ok()):
        shutil.rmtree(stg,ignore_errors=True);return blocked('blank inventory replay requires unchanged registered signed source')
    if m.d['source'].get('origin')!=src.get('origin',''): m.source(src.get('origin',''),False,note=src.get('note',''))          # never True from a project file
    def views():
        """point OUT/<path> at the version on record for every published file; return the ones that could not be pointed"""
        bad_=[]
        with m._lock():
            m._load()
            for i,a in m.d['artifacts'].items():
                q=Path(a['path']).parts
                if q[:1]!=('.store',) or len(q)<4: continue
                v=out.joinpath(*q[3:]); t=m.file(i)
                try:
                    if v.is_symlink() and os.path.realpath(v)==os.path.realpath(t): continue
                    v.parent.mkdir(parents=True,exist_ok=True); tmp=v.with_name(f'.{v.name}.{rid}.link')
                    if tmp.is_symlink() or tmp.exists(): tmp.unlink()
                    os.symlink(os.path.relpath(t,v.parent),tmp); os.replace(tmp,v)
                except OSError as x: bad_.append(i)
        return bad_
    def sweep():
        """remove versions no record names. Under the lock: a version is published and recorded inside one hold of it, so none is in between."""
        with m._lock():
            if dag is not None or any(d!=stg for d in (out/'.staging').glob('*')):return
            m._load(); keep={Path(a['path']).parts[:3] for a in m.d['artifacts'].values()}
            for g in store.glob('*/*'):
                if ('.store',g.parent.name,g.name) not in keep: rm(g)
    lost=[] if blank_frontier is not None else views()
    if not lost and blank_frontier is None:sweep()
    rel=lambda p:os.path.relpath(p,out); fmt=lambda x,stage:x.replace('{py}',sys.executable).replace('{out}',str(out)).replace('{root}',str(R)).replace('{stage}',str(stage)).replace('{inputs}',str(stg/'inputs.json')); made={}; S=[]
    def worker_argv(args,stage):
        # A rapid same-size edit/revert can otherwise import a timestamp-based
        # stale .pyc even when manifest SHA/version correctly force a rerun.
        # Runner accepts only {py}; use a unique, nonexisting cache prefix and
        # disable writes. The Python script's own argv is unchanged.
        argv=[fmt(x,stage) for x in args]
        cache=stg/('unused-pycache-'+uuid.uuid4().hex)
        return [argv[0],'-B','-X','pycache_prefix='+str(cache),*argv[1:]]

    def given(f,kind,shows=None):                                          # a file the project is given that has gates of its own (a model sheet): registered under its own id, a fixture as a DRAFT
        p=(R/f).resolve(); i=f'{kind}:{p.stem}'; a=m.d['artifacts'].get(i)
        if kind==SUPPLIED_BACKGROUND_SOURCE:fx=False # opaque original source; no text or image decode
        else:
            try: fx=json.loads(p.read_text()).get('fixture') is True
            except Exception: fx=False
        if blank_frontier is not None:
            if not a or (a['kind'],a['path'],a['sha256'],bool(a.get('draft')),a.get('draws'))!=(kind,rel(p),sha(p),fx,shows) or a.get('parents') or a.get('guard_parents'):raise ValueError('blank inventory replay refuses stale/missing given source '+i)
            return i
        if not a or sha(p)!=a['sha256'] or bool(a.get('draft'))!=fx or a.get('draws')!=shows: m.register(i,kind,rel(p),draft=fx,draws=shows,note='given to the project'+(' as a FIXTURE: a draft, never releasable' if fx else ''))
        return i
    def sources(files,declared=None):
        rows=[]
        for f in files:
            p=(R/f).resolve(); i='src:'+(os.path.relpath(p,R) if inside(p,(R,)) else os.path.relpath(p,home))
            kind=declared if declared in ('panel','data','report') else 'code' if p.suffix=='.py' else 'data'
            rows.append((i,kind,rel(p)))
        if blank_frontier is not None:
            for i,k,p in rows:
                a=m.d['artifacts'].get(i)
                if not a or (a['kind'],a['path'],a['sha256'])!=(k,p,sha(m.root/p)) or a.get('parents') or a.get('guard_parents') or a.get('draft') or a.get('draws'):
                    raise ValueError('blank inventory replay refuses stale/missing source or implementation '+i)
            return list(dict.fromkeys(i for i,_,_ in rows))
        return m.register_source_batch(rows)
    def a_film(more=()): return bool(P.get('plan') or P.get('coverage')) or any(k not in POL['raw'] and k not in POL['parts'] for k in [a['kind'] for a in m.d['artifacts'].values()]+list(more))
    def above(ids): return list(dict.fromkeys([*ids,*sorted(set().union(*(m._all_upstream(i) for i in ids)))])) if ids else []
    def data_above(ids): return list(dict.fromkeys([*ids,*sorted(set().union(*(m._upstream(i) for i in ids)))])) if ids else []
    def whole_result():
        """everything the film owes, worked out from what is on record now"""
        if not a_film(): return None
        if worked.get('rev')!=m.d.get('rev'): worked.update(rev=m.d.get('rev'),result=obligations.run_problems(m,P,R,POL)[1])
        return worked['result']
    worked={}
    def on_the_side():
        """the plan and the coverage file say what the film owes, so they are files on record like any other: given by a stage, the coverage file as kind coverage"""
        out_=[]
        for what,kinds in(('plan',None),('coverage',('coverage',))):
            if P.get(what) and not any(st.get('kind','code') in (kinds or [st.get('kind','code')]) and (R/f).resolve()==(R/P[what]).resolve() for st in P['stages'] for f in st.get('files',[])): out_.append(dict(code='COVERAGE NOT ON RECORD',artifact=what,gate='coverage',detail=f'the project names a {what} file that no stage of it gives'+(' as kind coverage' if kinds else '')+': what the film owes cannot rest on a file read on the side'))
        return out_
    def confirms(i,g):
        """a gate that found nothing its rules apply to is believed only when what the film owes was worked out and owes none of those rules"""
        v=m.verdict(i,g,POL['gates'][m.d['artifacts'][i]['kind']][g]); r=whole_result(); owed={o['rule'].rsplit('/',1)[-1] for o in r['obligations'] if o['rule'] and not o['entity'].startswith('none:')} if r else None
        return owed is not None and not owed&{e['rule'] for e in v['evidence']}
    m.confirms=confirms
    def blockers(ins,makes,guards=(),rig_construction=None,trusted_construction=None,guarded_worker=None,trusted_declared=None,stage_id=None):
        """what keeps a stage from running: problems of its inputs, and whatever is still owed on ANY file they come from, however many stages back"""
        far=above(list(dict.fromkeys([*ins,*guards]))); selected=data_above(ins); kinds={m.d['artifacts'][i]['kind'] for i in selected}; more=bodies.not_ready(m,ins,makes,gateset.Ctx(R,P,out,None,m).found,trusted_construction=rig_construction,guards=guards,guarded_worker=guarded_worker)
        from motion import hand_wave_record as WAVE,standing_bow_record as BOW,hand_point_record as POINT,passive_support_record as PASSIVE
        more+=WAVE.production_hold(m,selected,makes)
        more+=BOW.production_hold(m,selected,makes)
        more+=POINT.production_hold(m,selected,makes)
        more+=PASSIVE.production_hold(m,selected,makes)
        from motion import elevated_step_record as ESTEP
        more+=ESTEP.production_hold(m,selected,makes)
        from motion import grounded_jump_record as GJUMP
        more+=GJUMP.production_hold(m,selected,makes)
        from motion import seat_cycle_record as SCYCLE
        more+=SCYCLE.production_hold(m,selected,makes)
        from motion import native_turn_authority as NTSA
        more+=NTSA.production_hold(m,selected,makes)
        from motion import grounded_turn_force_authority as GTRF
        own=GTRF.production_hold(m,selected,makes,qualification_scope=far)
        more += [b for b in own if not (trusted_declared is not None and GTRF.permits_prequalification_hold(m,ins,trusted_construction,trusted_declared,b))]
        if set(makes)&set(POL['picture']) and not kinds&{'bake','motion'}: more.append(dict(code='NO MOVEMENT',artifact='project',gate=None,detail='this stage makes pictures of a film and no movement is on record among what it is made from'))
        if 'motion' in kinds|set(makes) and kinds&set(POL['left_handed']): more.append(dict(code='MIXED HANDS',artifact='project',gate=None,detail='older left-handed data ('+', '.join(i for i in selected if m.d['artifacts'][i]['kind'] in POL['left_handed'])+') and motion-3, which is right-handed, meet in this stage: a character could be mirrored without anybody noticing. There is no accepted record of a conversion yet, so this is always refused'))
        if not a_film(makes): return m.problems(far,POL)+m.unwitnessed(far,POL,gateset.witness(m))+more
        more+=conversion.unconverted(m,ins,makes)
        if set(makes)&{'soundtrack','rendered','video','film'}: more+=voice.owed(m,P,True)
        direct_inputs=list(ins); ins=far; probs=m.problems(ins,POL)+m.unwitnessed(ins,POL,gateset.witness(m))+obligations.run_problems(m,P,R,POL,inputs=ins,construction=trusted_construction,direct_inputs=direct_inputs,direct_guards=list(guards),stage_id=stage_id)[0]; return probs+more+(on_the_side() if kinds&{'bake','motion'} or set(makes)&set(POL['picture']) else [])
    for st in P['stages']:
        if blank_frontier is not None and st['id'] not in blank_frontier:continue
        if dag is not None and 'run' in st:continue
        sid=st['id']; row=dict(stage=sid,state='',why=[],attempts=0,draft=False,makes=[],gates={}); S.append(row)
        try:
            if 'files' in st:
                if st.get('kind')==AMODAL_PACKET:
                    # Private material source: never parse/register in routine code-only run.
                    if approved_media is not True:row.update(state='BLOCKED',why=['private amodal packet is media source; explicit source intake and signed media scope required']);continue
                    from assets import articulation_amodal_intake as AMI
                    if len(st['files'])!=1:raise ValueError('exact one private amodal packet given')
                    i=AMI.registered_packet(m,(R/st['files'][0]).resolve());made[sid]=[i];row.update(state='REGISTERED',makes=[i],draft=False);row['gates'][i]=gateset.run_gates(m,i,POL,gateset.Ctx(R,P,m.file(i),None,m,i));continue
                miss=[f for f in st['files'] if not (R/f).is_file()]
                if miss: row.update(state='FAILED',why=[f'source file missing: {os.path.basename(f)}' for f in miss]); log('ERROR','source files missing',stage=sid,state='FAILED'); continue
                kind=st.get('kind','code')
                if kind in POL.get('given',[]):
                    made[sid]=[given(f,kind,((st.get('assets') or {}).get(f) or {}).get('draws')) for f in st['files']]; row.update(state='REGISTERED',makes=made[sid],draft=any(m.d['artifacts'][i].get('draft') for i in made[sid]))
                    for i in made[sid]: row['gates'][i]=gateset.run_gates(m,i,POL,gateset.Ctx(R,P,m.file(i),None,m,i))
                    log('INFO',f"{len(made[sid])} {kind} file(s) on record"+(' (FIXTURE: draft)' if row['draft'] else ''),stage=sid,state='REGISTERED'); continue
                made[sid]=sources(st['files'],kind); row.update(state='REGISTERED',makes=made[sid]); log('INFO',f"{len(made[sid])} source files on record",stage=sid,state='REGISTERED'); continue
            need=st.get('needs',[]); dead=[n for n in need if n not in made]
            if dead: row.update(state='BLOCKED',why=[f'needs stage {n}, which did not complete' for n in dead]); log('WARN','blocked',stage=sid,state='BLOCKED'); continue
            dependency_ids=list(dict.fromkeys(i for n in need for i in made[n]))
            mode=coordinator_mode(st)
            if approved_media is True and media_stage(st) and mode not in MEDIA_MODES:
                row.update(state='BLOCKED',why=['legacy or nontrusted media worker cannot run under a media authorization']);log('WARN','untrusted media worker',stage=sid,state='BLOCKED');continue
            if approved_media is not True and media_stage(st):
                row.update(state='BLOCKED',why=['code-only: actual media materialization requires explicit approved media run']);log('WARN','media authorization required',stage=sid,state='BLOCKED');continue
            if mode in PRIVATE_GATE_READ_MODES:
                from studio import media_authority as MA
                MA.require(m,P,mode,st['makes'][0])
            implementation=IT.snapshot(m) if sid in implementation_stages else None
            ins=selected_inputs(st,made); cwd=R/st.get('cwd','.')
            from studio import typed_audio_intent as TAI
            TAI.before_use(m,P,st,dependency_ids,made)
            scripts_to_register=[]
            for x in st['run'][1:]:                                 # every script the command names is an input too
                if '{out}' in x or '{stage}' in x: continue
                c=Path(fmt(x,'')); c=c if c.is_absolute() else cwd/c
                if c.suffix=='.py' and c.is_file() and inside(c,(R,home)): scripts_to_register.extend(closure(c,{}))
            if mode==ELEVATED_FORCE_MODE:
                from motion import elevated_step_force_work as EFW
                for cp in EFW.CODE:scripts_to_register.extend(closure(R/cp,{}))
            if mode==SEAT_FORCE_MODE:
                from motion import seat_cycle_force_work as SFW
                for cp in SFW.CODE:scripts_to_register.extend(closure(R/cp,{}))
            if mode in GROUND_TURN_FORCE_MODES:
                from motion import grounded_turn_force_authority as GTRF
                for cp in GTRF.required_code(mode):scripts_to_register.extend(closure(R/cp,{}))
            ins.extend(sources(dict.fromkeys(scripts_to_register)));ins=list(dict.fromkeys(ins));code_guards=[]
            if mode in CODE_GUARD_MODES:
                code_guards=[i for i in ins if m.d['artifacts'][i]['kind']=='code'];ins=[i for i in ins if i not in code_guards]
            if 'inputs' in st:
                aliases={os.path.normpath(o['path']):o['id'] for z in P['stages'] for o in z.get('makes',[])}
                given_paths={}
                for i,a in m.d['artifacts'].items():
                    if Path(a['path']).parts[:1]!=('.store',):given_paths.setdefault(m.file(i).resolve(),set()).add(i)
                scripts,reads=lineage.command_reads(st,home,aliases,given_paths)
                hidden=[what for what,i in reads if i not in ins]
                if hidden:
                    row.update(state='BLOCKED',why=['selected direct inputs omit command read: '+x for x in hidden]);log('WARN','undeclared direct input',stage=sid,state='BLOCKED');continue
            # All declared dependency artifacts are checked even if the command
            # needs only selected siblings as actual direct parents.
            guard_ids=list(dict.fromkeys(dependency_ids+ins+code_guards)); omitted=[i for i in guard_ids if i not in ins]
            probs=blockers(ins,[o['kind'] for o in st['makes']],omitted,rig_construction=articulation_construction(P,home,st),trusted_construction=coordinator_mode(st),guarded_worker=articulation_guard_worker(st),trusted_declared=st['makes'][0] if len(st['makes'])==1 else None,stage_id=st['id'])+lineage.unproven(m,guard_ids,P['stages']); diag=bool(st.get('diagnostic')); draft=diag or bool(probs); row['draft']=draft
            if probs and not diag:
                row.update(state='BLOCKED',why=sorted({f"{p['code']} {p['artifact']}"+(f" [{p['gate']}]" if p.get('gate') else '') for p in probs})); log('WARN','blocked by its inputs',stage=sid,state='BLOCKED'); continue
            snap=sorted((i,m.d['artifacts'][i]['fp'],m.d['artifacts'][i]['version']) for i in ins)
            guard_snap=sorted((i,m.d['artifacts'][i]['fp'],m.d['artifacts'][i]['version'],m.d['artifacts'][i]['sha256']) for i in omitted)
            # Every upstream input is rechecked at publication, not just the
            # immediate dependency records. Diagnostics can use failed gates,
            # not mutable or missing data.
            all_snap={i:(m.d['artifacts'][i]['fp'],m.d['artifacts'][i]['version'],m.d['artifacts'][i]['sha256']) for i in above(guard_ids)}
            def moved_inputs():
                A=m.d['artifacts'];bad=[]
                for i,(fp,version,h) in all_snap.items():
                    q=A.get(i)
                    if not q or (q['fp'],q['version'],q['sha256'])!=(fp,version,h) or not m.file(i).is_file() or sha(m.file(i))!=h:bad.append(i)
                return bad
            moved=moved_inputs()
            if moved:row.update(state='FAILED',why=[f'input {i} is not its registered bytes before the stage' for i in moved]);log('ERROR','input snapshot changed',stage=sid,state='FAILED');continue
            key=lineage.key_of(st,dict(draft=draft,parents=[dict(id=i,fp=fp,version=v) for i,fp,v in snap],guard_parents=[dict(id=i,fp=fp,version=v,sha256=h) for i,fp,v,h in guard_snap]))
            def current(o):
                A=m.d['artifacts']; a=A.get(o['id'])
                if not a or Path(a['path']).parts[:2]!=('.store',sid) or Path(*Path(a['path']).parts[3:])!=Path(os.path.normpath(o['path'])): return False
                f=m.file(o['id'])
                return a['kind']==o['kind'] and f.is_file() and not (o['kind'] in POL['raw'] and media_signature(f)) and sha(f)==a['sha256'] and a.get('note','').endswith('key '+key) and lineage.proven(m,o['id'],st,implementation=implementation is not None) and bool(a.get('draft'))==draft and sorted((p['id'],p['fp'],p['version']) for p in a['parents'])==snap and sorted((p['id'],p['fp'],p['version'],p['sha256']) for p in a.get('guard_parents',[]))==guard_snap and record_fingerprint(a)==a['fp']
            if all(current(o) for o in st['makes']): row['state']='CURRENT'; log('INFO','outputs are current, not run again',stage=sid,state='CURRENT')
            else:
                if blank_frontier is not None:
                    row.update(state='BLOCKED',why=['blank inventory replay refuses stale/missing output; no producer/provider was invoked']);continue
                lost=[i for i in views() if i in ins]
                if lost: row.update(state='FAILED',why=[f'OUT could not be pointed at the version of {i} on record, so this stage was not run on it' for i in lost]); log('ERROR','inputs could not be brought in line with the record',stage=sid,state='FAILED'); continue
                tries=1+int(st.get('retries',1)); ok=False; sd=None; why=''
                for k in range(tries):
                    row['attempts']=k+1; sd=stg/f'{sid}-{k+1}'; sd.mkdir(); began=now()
                    # A worker receives the runner's exact authorized direct
                    # inputs, not the writable manifest or guessed output links.
                    inputs={}
                    for i in ins:
                        a=m.d['artifacts'][i];inputs[i]=dict(version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],path=str(m.file(i).resolve()),kind=a['kind'],draft=bool(a.get('draft')),draws=a.get('draws'),parents=a['parents'],**(dict(guard_parents=a['guard_parents']) if a.get('guard_parents') else {}))
                    tmp=stg/f'inputs-{sid}-{k+1}.json';tmp.write_text(json.dumps(inputs,sort_keys=True));os.chmod(tmp,0o444);os.replace(tmp,stg/'inputs.json')
                    worker_proof=None
                    with open(out/'logs'/f'{sid}.log','a') as lf:
                        lf.write(f'--- {now()} run {rid} attempt {k+1}\n'); lf.flush()
                        try:
                            mode=coordinator_mode(st)
                            if mode:
                                r=coordinator_call(mode,m,P,ins,omitted,sd,declared=st['makes'] if mode in ('sound-stems','local-stems') else st['makes'][0],approved_media=approved_media,mux_tools=mux_tools,timeout=st.get('timeout',1800));worker_proof=r;lf.write('trusted in-process worker: '+json.dumps(r,sort_keys=True)+'\n');rc=0
                            else:rc=subprocess.run(worker_argv(st['run'],sd),cwd=cwd,stdout=lf,stderr=subprocess.STDOUT,timeout=st.get('timeout',3600)).returncode
                        except subprocess.TimeoutExpired: rc=-1; lf.write('timed out\n')
                        except (ValueError,OSError,KeyError,TypeError,SystemExit) as e:
                            if not coordinator_mode(st):raise
                            rc=2;lf.write('trusted metadata worker refused: '+str(e)[:300]+'\n')
                    lost=[o['id'] for o in st['makes'] if not ((sd/o['path']).is_file() and (sd/o['path']).stat().st_size>0)]
                    # Check actual raw output bytes, not only filename extensions.
                    # Never follow a staged symlink while classifying bytes.
                    for o in st['makes']:
                        p=sd/o['path']
                        if o['kind'] in POL['raw'] and p.is_file() and not any(q.is_symlink() for q in (p,*[x for x in p.parents if x!=sd and sd in x.parents])):
                            try:
                                if media_signature(p):lost.append(o['id']+' (media bytes disguised as raw data)')
                            except OSError:lost.append(o['id']+' (cannot classify raw output bytes)')
                    # Do not follow a generated symlink (including nested paths)
                    # or a hardlink to an external input when sealing output.
                    unsafe=[str(p.relative_to(sd)) for p in sd.rglob('*') if p.is_symlink() or (p.is_file() and p.stat().st_nlink>1)]
                    if unsafe:lost+=['unsafe staged file: '+p for p in unsafe]
                    if approved_media is not True and not unsafe:
                        for p in sd.rglob('*'):
                            if p.is_file() and (p.suffix.lower() in MEDIA or media_signature(p)):
                                lost.append('code-only media sidecar: '+str(p.relative_to(sd)))
                    ok=rc==0 and not lost; why=f'exit {rc}' if rc else f"the command exited 0 but this attempt did not write: {', '.join(lost)}"
                    if ok: break
                    shutil.rmtree(sd,ignore_errors=True); log('WARN',f'attempt {k+1} of {tries} failed ({why})',stage=sid)
                    if k+1<tries: time.sleep(min(20,.5*2**k)*(1+random.random()*.25))
                if not ok: row.update(state='FAILED',why=[f'failed {tries} time(s), last: {why}. Nothing was published; see logs/{sid}.log']); log('ERROR','failed',stage=sid,state='FAILED'); continue
                gen=store/sid/f'{key}-{rid}-{row["attempts"]}'
                try:
                  with m._tx():                                     # commit: inputs compared again, then the whole version published by one rename and recorded in one write
                    A=m.d['artifacts']; moved=moved_inputs()
                    if moved: row.update(state='FAILED',why=[f'input {i} changed while the stage was running (it is not the version this stage read); nothing was published' for i in moved])
                    elif all(current(o) for o in st['makes']): row['state']='CURRENT'; row['why']=['another run published the same work first; this run\'s copy was discarded']
                    else:
                        for o in st['makes']:
                            p=sd/o['path']
                            if o['kind'] in POL['raw'] and media_signature(p):
                                raise ValueError('media bytes disguised as raw output: '+o['id'])
                            os.chmod(p,0o444)
                        mode=coordinator_mode(st)
                        if mode in MEDIA_MODES:
                            from studio import media_authority as MA
                            MA.require(m,P,mode,st['makes'] if mode in ('sound-stems','local-stems') else st['makes'][0])
                        ran=['in-process',st['run'][1],mode] if mode else [fmt(x,sd) for x in st['run']]
                        slip=lineage.write_receipt(m,st,key,rid,row['attempts'],ins,sd,ran,began,guard_ids=omitted,execution=coordinator_execution(mode),worker_proof=worker_proof,implementation=implementation); gen.parent.mkdir(parents=True,exist_ok=True); os.rename(sd,gen); seal(gen)
                        for o in st['makes']: m.register(o['id'],o['kind'],os.path.relpath(gen/o['path'],out),parents=ins,shot=o.get('shot'),frames=o.get('frames'),draft=draft,note=f"stage {sid}; receipt {slip}; key {key}",draws=o.get('draws'),guard_parents=omitted)
                        row['state']='RAN'
                except Exception as x:                              # nothing was recorded: the earlier version is untouched and still the one on record
                    rm(gen); row.update(state='FAILED',why=[f'could not publish what the stage made ({type(x).__name__}: {str(x)[:120]}). Nothing changed on record; the earlier version, if any, is intact'])
                shutil.rmtree(sd,ignore_errors=True)
                if row['state']=='FAILED': log('ERROR',row['why'][0][:160],stage=sid,state='FAILED'); continue
                lost=[o['id'] for o in st['makes'] if o['id'] in views()]
                if lost: row['why']+=[f'published and on record, but OUT/{o["path"]} could not be pointed at it; the next run repairs the link' for o in st['makes'] if o['id'] in lost]; row['unlinked']=lost
                log('INFO',('ran' if row['state']=='RAN' else 'made by another run meanwhile')+(' (DRAFT: a diagnostic preview)' if diag else ' (DRAFT: its inputs are not clean)' if draft else ''),stage=sid,state=row['state'])
            made[sid]=[o['id'] for o in st['makes']]; row['makes']=made[sid]
            def rerun(t,st=st,cwd=cwd):
                subprocess.run(worker_argv(st['run'],t),cwd=cwd,capture_output=True); return Path(t)/st['makes'][0]['path']
            if mode in PRIVATE_GATE_READ_MODES:
                from studio import media_authority as MA
                with MA.stage_scope(m,P,mode,st['makes'][0]):
                    if mode==POSE_ACQUISITION_MODES[0] and blank_frontier is None and row['state']=='CURRENT':
                        from assets import articulation_acquisition as ACQ
                        o,=st['makes']
                        with ACQ.replay_scope(m,P,o):
                            row['gates'][o['id']]=gateset.run_gates(m,o['id'],POL,gateset.Ctx(R,P,m.file(o['id']),None,m,o['id']))
                    else:
                        for o in st['makes']: row['gates'][o['id']]=gateset.run_gates(m,o['id'],POL,gateset.Ctx(R,P,m.file(o['id']),None,m,o['id']))
            else:
                for o in st['makes']: row['gates'][o['id']]=gateset.run_gates(m,o['id'],POL,gateset.Ctx(R,P,m.file(o['id']),None if blank_frontier is not None or coordinator_mode(st) else rerun,m,o['id']))
        except Exception as x: row.update(state='FAILED',why=row['why']+[f'the runner could not finish this stage ({type(x).__name__}: {str(x)[:140]}). Nothing it made was recorded']); log('ERROR',row['why'][-1][:160],stage=sid,state='FAILED')
    if blank_frontier is not None:
        # Deliberately no downstream lineage/whole-film/release path. The
        # second phase consumes only fresh same-process gate witnesses.
        shutil.rmtree(stg,ignore_errors=True)
        m.keep_events();auth=m.source_ok()
        complete=auth and {r['stage'] for r in S}==set(blank_frontier) and all(r['state'] in ('CURRENT','REGISTERED') for r in S)
        return dict(project=P['name'],runId=rid,manifest_rev=m.d.get('rev'),stages=S,released=None,
                    blank_inventory_replay=not character_replay,character_inventory_replay=character_replay,
                    frontier_complete=complete,producer_invoked=False,
                    release=dict(blocked=True,source_authorised=auth,problems=[])),3
    if dag is not None:
        import dag_scheduler as D, dag_runner_adapter as A, manager as M
        # Register inputs before constructing the scheduler.
        rows={r['stage']:r for r in S}; raw=[z for z in P['stages'] if 'run' in z]
        code={}; requirements={}; stages=[]
        try:
            if any(r['state']=='FAILED' for r in S):raise ValueError('source registration failed before DAG dispatch')
            for z in raw:
                sid=z['id']; cwd=R/z.get('cwd','.')
                q=dict(department=z.get('department','data'),capabilities=['python-data'],resources={'cpu':1},quote_micro=0)
                requirements[sid]=q;code[sid]=[];scripts_to_register=[]
                for x in z['run'][1:]:
                    if any(marker in x for marker in ('{out}','{stage}','{inputs}')):continue
                    c=Path(fmt(x,''));c=c if c.is_absolute() else cwd/c
                    if c.suffix=='.py' and c.is_file() and inside(c,(R,home)):scripts_to_register.extend(closure(c,{}))
                code[sid]=sources(dict.fromkeys(scripts_to_register))
                stages.append(D.Stage(sid,tuple(n for n in z.get('needs',[]) if any(r['id']==n for r in raw)),tuple(D.Output(o['id'],o['path']) for o in z['makes']),tuple(q['resources'].items()),M.digest(dict(project=P['name'],stage=z,requirements=q)),1+z.get('retries',1),z.get('timeout',3600),bool(z.get('diagnostic'))))
                rows[sid]=dict(stage=sid,state='',why=[],attempts=0,draft=True,makes=[],gates={})
            def deps_of(z,deps):
                return {n:made[n] if n in made else [r.id for r in deps[n].outputs] for n in z.get('needs',[])}
            def direct(z,deps):
                return list(dict.fromkeys(selected_inputs(z,deps_of(z,deps))+code[z['id']]))
            def guard(z,deps,ids):
                return list(dict.fromkeys([i for g in deps_of(z,deps).values() for i in g]+list(ids)))
            def guard_block(ids,kinds,allids=()):
                return blockers(ids,kinds,[i for i in allids if i not in ids])+lineage.unproven(m,list(dict.fromkeys([*ids,*allids])),P['stages'])
            def gate(z,ids,p):
                # Only raw data/report. Fixture may not run a media/replay command.
                for i in ids:
                    rows[z['id']]['gates'][i]=gateset.run_gates(m,i,POL,gateset.Ctx(R,P,m.file(i),None,m,i))
            adapter=A.Adapter(manifest=m,project=P,home=home,out=out,staging=stg,run_id=rid,stages=stages,requirements=requirements,direct_inputs=direct,guard_inputs=guard,
                blockers=guard_block,gate_outputs=gate,guard_blockers=guard_block,views=views,log=log,backend=dag.backend,clock=dag.clock)
            cache_path=out/'dag-schedule.json';resume=[]
            if cache_path.is_file():
                try:resume=[D.Receipt.from_dict(x) for x in json.loads(cache_path.read_text())['receipts']]
                except (ValueError,KeyError,TypeError):resume=[]
            schedule=D.Scheduler(stages,{'workers':dag.workers,'cpu':dag.workers},adapter,clock=dag.clock,sleep=dag.sleep).run(resume=resume,budget_seconds=dag.budget_seconds)
            dag_uncertain=bool(schedule['fatal'] or adapter.active or adapter.prepared or any(schedule['held_resources'].values()) or any(x in ('LAUNCH_UNCERTAIN','PUBLISH_UNCERTAIN','CANCEL_FAILED','ABORTED') for x in schedule['states'].values()))
            for z in raw:
                sid=z['id'];state=schedule['states'][sid];receipt=schedule['receipts'].get(sid)
                row=rows[sid];row.update(state=state if state in ('RAN','CURRENT','BLOCKED') else 'FAILED',attempts=schedule['attempts'][sid],why=[schedule['reasons'].get(sid,'')],makes=[r.id for r in receipt.outputs] if receipt else [],draft=True,dag_state=state)
            if not dag_uncertain:
                tmp=stg/'dag-schedule.json';tmp.write_text(json.dumps(dict(format='diagnostic-dag-schedule-1',receipts=[r.record() for r in schedule['receipts'].values()],states=schedule['states']),sort_keys=True));os.replace(tmp,cache_path)
        except Exception as e:
            dag_uncertain=True
            for z in raw:
                row=rows.setdefault(z['id'],dict(stage=z['id'],why=[],attempts=0,draft=True,makes=[],gates={}))
                if not row.get('state'):row.update(state='FAILED',why=['DAG coordinator could not prove safe completion: '+str(e)[:240]])
        S=[rows[z['id']] for z in P['stages']]
        if dag_uncertain:
            log('ERROR','DAG coordinator state uncertain; retaining all staging and immutable versions',state='BLOCKED')
    if not dag_uncertain:shutil.rmtree(stg,ignore_errors=True)
    try: (out/'.staging').rmdir()
    except OSError: pass
    unlinked=[] if dag_uncertain else views()
    if not unlinked and not dag_uncertain: sweep()
    # ---- report
    outs=[i for r in S if r['state'] in('RAN','CURRENT') for i in r['makes']]; 
    checked=list(dict.fromkeys([i for r in S if r['state'] in ('RAN','CURRENT','REGISTERED') for i in r['makes']]))
    # Given designs are also real approval obligations. A stage-less artifact
    # is not allowed to make an otherwise blocked run look ready.
    probs=m.problems(checked,POL)+m.unwitnessed(checked,POL,gateset.witness(m)) if checked else []
    if a_film(): probs+=obligations.run_problems(m,P,R,POL)[0]; probs+=not_true(m,whole_result(),POL)
    probs=probs+on_the_side()+voice.owed(m,P,True)
    from studio import scene_global_publication as GP
    if why:=GP.decision(P):probs.append(dict(code='WHOLE SOURCE RELEASE HELD',artifact='whole-source',gate='playback',detail=why))
    if dag is not None:probs.append(dict(code='DAG FIXTURE ONLY',artifact='project',gate=None,detail='diagnostic backend is not a production capability or release authorisation'))
    if dag_uncertain:probs.append(dict(code='DAG UNCERTAIN',artifact='project',gate=None,detail='child/commit state not proven terminal; staging retained'))
    m.keep_events(); auth=m.source_ok()
    if not auth: probs.append(dict(code='NOT AUTHORISED',artifact='source',gate='source',detail='no current owner signature authorizes release of this source'))
    bad=[r for r in S if r['state'] in('FAILED','BLOCKED')]+([dict(stage='(links)')] if unlinked else [])
    try: LN=[f for f in lineage.check(project,out) if f['verdict'] not in('PASS','NOT APPLICABLE')]
    except Exception as x: LN=[dict(rule='LIN',verdict='FAIL',entity='project',observed=f'the lineage check itself failed ({type(x).__name__}: {str(x)[:140]})')]
    if any(f['verdict']=='FAIL' for f in LN): bad.append(dict(stage='(lineage)'))
    probs=probs+[dict(code='LINEAGE '+f['verdict'],artifact=str(f.get('entity','project')),gate=f['rule'],detail=str(f['observed'])) for f in LN]
    rep=dict(project=P['name'],runId=rid,time=now(),manifest_rev=m.d.get('rev'),stages=S,release=dict(blocked=bool(probs) or not auth or bool(bad),source_authorised=auth,problems=probs),unlinked=unlinked,files={i:dict(kind=a['kind'],version=a['version'],sha256=a['sha256'],draft=a['draft'],path=a['path']) for i,a in m.d['artifacts'].items() if not i.startswith('src:')})
    if chapter_continuation:
        from studio import chapter_advance as advance
        rep['chapter_continuation']=advance.after_run(m,P,home,project,expected_project_sha,S)
        # The next proposal and any remaining approval are not a release.
        rep['release']['blocked']=True
        rep['release']['problems'].append(dict(code='CHAPTER_ADVANCE_NOT_RELEASE',artifact='project',gate=None,detail='automatic continuation is a work declaration only; independent current review and separate publication remain required'))
    (out/'gate-report.json').write_text(json.dumps(rep,indent=1)); orders=repair_orders(project,out,P,m,S,LN,rid)
    L=[f"# Gate report: {P['name']}",'',P.get('about',''),'',f"Run {rid}, {rep['time']}. Manifest revision {rep['manifest_rev']}.",'','## Stages','| Stage | State | Tries | Made | Why |','|---|---|---|---|---|']
    L+=[f"| {r['stage']} | {r['state']}{' (DRAFT)' if r['draft'] and r['state'] in('RAN','CURRENT') else ''} | {r['attempts'] or ''} | {', '.join(i for i in r['makes'] if not i.startswith('src:')) or (str(len(r['makes']))+' source files' if r['makes'] else '')} | {'; '.join(r['why'][:6])} |" for r in S]
    if unlinked: L+=['',f"OUT could not be pointed at the version on record for: {', '.join(unlinked)}. The record and the versions are intact; the next run repairs the links."]
    L+=['','## Gates','| File | Gate | Verdict |','|---|---|---|']+[f"| {i} | {g} | {v} |" for r in S for i,G in r['gates'].items() for g,v in G.items()]
    L+=['','## Release',f"**{'BLOCKED' if rep['release']['blocked'] else 'CLEAR'}**"+('' if auth else '. No release permission signed by the owner is on record for the source.'),'']+[f"- {p['code']} {p['artifact']}"+(f" [{p['gate']}]" if p.get('gate') else '')+f": {p['detail'][:200]}" for p in probs[:60]]+([f'- and {len(probs)-60} more (see gate-report.json)'] if len(probs)>60 else [])
    L+=['','## Repair orders',f'{len(orders)} planned in repair-orders.json. Nothing is repaired by this run.' if orders else 'None: nothing failed.']
    code=1 if bad else 3 if rep['release']['blocked'] else 0
    if release:                                                 # the one way out: only after this run re-ran every gate and found nothing blocking
        i,dest=release; rep['released']=None
        if code: L+=['',f'## Release of {i}','**NOT RELEASED**: this run did not end clear.']; log('WARN',f'{i} not released: the run did not end clear',state='NOT RELEASED')
        elif i not in outs: code=3; rep['release']['blocked']=True; L+=['',f'## Release of {i}','**NOT RELEASED**: it is not a file a stage of this project made or confirmed in this run.']; log('WARN',f'{i} not released: not made or confirmed by this run',state='NOT RELEASED')
        else:
            try:
                last=Manifest(out/'manifest.json',project=P['name'],trust=m.trust); last.confirms=confirms
                problem=release_registered(last,i,POL,dest)
                if problem:raise Blocked([problem])
                promote(last,i,POL,dest,gateset.witness(m)); rep['released']=dict(artifact=i,dest=str(dest)); L+=['',f'## Release of {i}',f'**RELEASED** to {dest}']; log('INFO',f'{i} released',state='RELEASED')
            except Blocked as x: code=3; rep['release']['blocked']=True; rep['release']['problems']=x.problems; L+=['',f'## Release of {i}','**NOT RELEASED**']+[f"- {q['code']} {q['artifact']}: {q['detail'][:200]}" for q in x.problems[:40]]; log('WARN',f'{i} not released',state='NOT RELEASED')
        (out/'gate-report.json').write_text(json.dumps(rep,indent=1))
    (out/'gate-report.md').write_text('\n'.join(L)+'\n'); log('INFO','report written',state='BLOCKED' if rep['release']['blocked'] else 'CLEAR')
    return rep,code
if __name__=='__main__':
    a=sys.argv[1:]; out=a[a.index('--out')+1] if '--out' in a else None
    if not a or not Path(a[0]).is_file(): sys.exit('say which project: python3 studio/run.py projects/NAME.json [--out DIR]')
    rel=(a[a.index('--release')+1],a[a.index('--release')+2]) if '--release' in a and len(a)>a.index('--release')+2 else None
    if '--release' in a and not rel: sys.exit('say what to release and where: --release FILE_ID DEST')
    tools=None
    if '--mux-tools' in a:
        if '--approved-media-run' not in a or '--mux-tools-sha256' not in a:sys.exit('mux tool identity requires explicit approved media run and independent file hash')
        f=Path(a[a.index('--mux-tools')+1]);h=a[a.index('--mux-tools-sha256')+1];b=f.read_bytes()
        if hashlib.sha256(b).hexdigest()!=h:sys.exit('mux tool pins changed')
        tools=json.loads(b)
    auth=None
    if '--media-authorization' in a:
        if '--media-authorization-sha256' not in a:sys.exit('independent media authorization file pin required')
        f=Path(a[a.index('--media-authorization')+1]);b=f.read_bytes();h=a[a.index('--media-authorization-sha256')+1]
        if hashlib.sha256(b).hexdigest()!=h:sys.exit('media authorization bytes changed')
        auth=json.loads(b)
    rep,code=run(a[0],out,release=rel,dag=True if '--dag' in a else None,approved_media='--approved-media-run' in a,mux_tools=tools,media_authorization=auth)
    if code==2: print('\nthe project file is not valid; nothing was run'); sys.exit(2)
    if rel: print(f"{rel[0]}: {'RELEASED to '+rel[1] if rep.get('released') else 'NOT RELEASED'}")
    print(f"\n{rep['project']}: release {'BLOCKED' if rep['release']['blocked'] else 'CLEAR'}; report in {Path(out or R/'out'/rep['project'])/'gate-report.md'}"); sys.exit(code)
