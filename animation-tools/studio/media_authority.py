"""Exact owner authorization for a bounded media execution request.

A command line flag is intent to run, not permission. Owner signature binds
exact current project bytes, current signed source scope, output-root identity,
specific fixed media stages and tool pins. No key enrollment or signature
creation is provided by this module.
"""
import contextvars,datetime,json,re,hashlib
from contextlib import contextmanager
from pathlib import Path
from studio import signer as SG
RULES='media-run-owner-1'
_CTX=contextvars.ContextVar('studio_media_run_scope',default=None)
_ACTIVE=contextvars.ContextVar('studio_verified_media_stage',default=None)
class Refused(ValueError):pass
def need(ok,msg):
    if not ok:raise Refused(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def timevalue(s):
    need(isinstance(s,str) and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ',s),'exact UTC authorization date required')
    return datetime.datetime.fromisoformat(s.replace('Z','+00:00'))
def roster(project,stage_ids,mode_fn,media_modes):
    stages={s['id']:s for s in project['stages'] if 'run' in s}
    need(isinstance(stage_ids,list) and stage_ids and len(stage_ids)==len(set(stage_ids)) and all(isinstance(i,str) and i in stages for i in stage_ids),'exact current media stage roster required')
    out=[]
    for i in sorted(stage_ids):
        s=stages[i];mode=mode_fn(s)
        need(mode in media_modes and (s.get('diagnostic') is True if mode in ('source-weather-work-orders','chapter-local-audio-work','chapter-global-audio-work','typed-scene-global-audio-assembly','typed-scene-local-finishing-work','chapter-local-environment-work','chapter-local-metric-scope','typed-story-global-physical-work-roster','typed-scene-global-department-join','typed-scene-local-environment-roster','typed-scene-global-actor-work-roster','typed-scene-runtime-physical-calibration-candidate','typed-scene-runtime-acoustic-work','typed-scene-runtime-department-join','typed-scene-runtime-actor-view-work','typed-scene-runtime-physical-work-order','typed-scene-runtime-actor-drawing-work','typed-scene-local-environment-view-work','typed-scene-runtime-sound-roster','typed-scene-runtime-sound-work','typed-scene-local-environment-input','typed-scene-runtime-camera-world-candidate','typed-scene-runtime-motion-candidate','scene-local-narration-timing','scene-narration-reviewed-global','depth-rank-raster','environment-rank-raster','environment-rank-ledger','native-optical-recipe','native-optical-style-proof','native-optical-receiver-proof','native-optical-raster','native-optical-pixel-review','optical-successor-provider','optical-candidate','semantic-review-job-set','performance-exposure','performance-work-orders','speech-performance','speech-mouth-work','local-sfx-duck-intent') else not s.get('diagnostic')),'only exact trusted media stage; rank and performance diagnostics must remain private draft')
        out.append(dict(id=i,mode=mode,declaration_sha256=SG.digest(s)))
    return out
def payload(m,project,project_raw,ids,tools,issued,expiry,mode_fn,media_modes):
    """Unsigned template; cannot launch or sign."""
    need(m.source_ok(),'current exact signed source scope required')
    i,e=timevalue(issued),timevalue(expiry);need(datetime.timedelta(0)<e-i<=datetime.timedelta(hours=24),'media authorization must be bounded to 24h or less')
    return dict(format=RULES,project=m.project,project_sha256=sha(project_raw),graph_sha256=SG.digest(project),source_scope_sha256=SG.digest(m.source_scope()),source_event=m.d['source']['event'],stages=roster(project,ids,mode_fn,media_modes),tools_sha256=SG.digest(tools) if tools is not None else None,issued_at=issued,expires_at=expiry)
def facts(p,d):
    return SG.facts(action='authorize-media-run',project=p['project'],artifact='media-run',sha256=p['project_sha256'],gate='media-run',rule_version=RULES,decision='authorized',evidence=p,signer=d['by'],key_id=d['key_id'],event=d['event'],time=d['time'])
def verify(m,project,project_raw,doc,tools,mode_fn,media_modes,*,now=None):
    need(type(doc) is dict and set(doc)=={'payload','by','key_id','event','time','sig'},'explicit separate signed media authorization required')
    p=doc['payload'];need(type(p) is dict and set(p)=={'format','project','project_sha256','graph_sha256','source_scope_sha256','source_event','stages','tools_sha256','issued_at','expires_at'},'invalid exact media authorization payload')
    need(isinstance(p['stages'],list) and all(type(x) is dict and set(x)=={'id','mode','declaration_sha256'} for x in p['stages']),'invalid signed stage scope')
    now=datetime.datetime.now(datetime.timezone.utc) if now is None else now
    need(timevalue(p['issued_at'])<=now<timevalue(p['expires_at']) and p['issued_at']==doc['time'],'media authorization expired or not currently valid')
    want=payload(m,project,project_raw,[x['id'] for x in p['stages']],tools,p['issued_at'],p['expires_at'],mode_fn,media_modes)
    need(p==want,'media authorization does not match exact current source, project, tools or stage scope')
    need(SG.counts(facts(p,doc),doc['sig'],m.trust,'owner',m.ledger())=='','owner media authorization signature/replay refused')
    m.keep_events()
    return p
def narrator_graph_before_read(project,project_raw,doc,tools,mode_fn,media_modes,*,now=None):
    """Signature-only early fence, before any private audio path or
    current source byte hash. The ordinary MA.verify still independently
    checks the actual current source grant later; this alone grants nothing."""
    modes=('chapter-scene-narration-timing-request','approved-chapter-scene-narration-timing','scene-narration-reviewed-global','scene-local-narration-timing','typed-scene-runtime-sound-work','typed-scene-runtime-sound-roster','typed-scene-runtime-acoustic-work','approved-scene-local-audio-intent','approved-scene-local-effects-master','typed-scene-global-audio-assembly','approved-global-narrator-request','approved-global-original-narrator','approved-scene-global-audio-admission','approved-scene-global-audio-pcm','approved-scene-global-audio-master','approved-scene-global-mux-admission','approved-scene-global-mux-output','approved-scene-global-mux-decoded');workers=(['{py}','narration/scene_narration_review.py'],['{py}','narration/scene_local_timing.py'],['{py}','finish/scene_runtime_sound.py'],['{py}','finish/scene_runtime_sound_roster.py'],['{py}','finish/scene_runtime_acoustic_work.py'],['{py}','finish/scene_local_audio_intent.py'],['{py}','finish/scene_local_effects_master.py'],['{py}','finish/scene_global_audio_assembly.py'],['{py}','narration/chapter_scene_narration_record.py'],['{py}','narration/global_narrator_production.py'],['{py}','finish/scene_global_audio_production.py'],['{py}','finish/scene_global_audio_mix.py'],['{py}','film/scene_global_mux.py'])
    ids=[s['id'] for s in project.get('stages',[]) if type(s) is dict and ((s.get('run') or [None,None])[:2] in workers or any(type(o) is dict and o.get('kind') in modes for o in s.get('makes',[])))]
    if not ids:return
    need(type(doc) is dict and set(doc)=={'payload','by','key_id','event','time','sig'},'private original narrator graph requires exact separate signed owner scope before any source read')
    p=doc['payload'];need(type(p) is dict and set(p)=={'format','project','project_sha256','graph_sha256','source_scope_sha256','source_event','stages','tools_sha256','issued_at','expires_at'},'wrong private original narrator media scope')
    need(p['format']==RULES and p['project']==project['name'] and p['project_sha256']==sha(project_raw) and p['graph_sha256']==SG.digest(project) and p['tools_sha256']==(SG.digest(tools) if tools is not None else None),'foreign private original narrator project/media scope')
    need(isinstance(p['source_scope_sha256'],str) and re.fullmatch('[a-f0-9]{64}',p['source_scope_sha256']) and isinstance(p['source_event'],str) and p['source_event'] and isinstance(doc['event'],str) and doc['event'] and doc['sig'],'missing exact source event/scope or owner signature')
    now=datetime.datetime.now(datetime.timezone.utc) if now is None else now
    i,e=timevalue(p['issued_at']),timevalue(p['expires_at'])
    need(i<=now<e and datetime.timedelta(0)<e-i<=datetime.timedelta(hours=24) and doc['time']==p['issued_at'],'private original narrator read scope expired or unbounded')
    need(isinstance(p['stages'],list) and all(type(x) is dict and set(x)=={'id','mode','declaration_sha256'} for x in p['stages']),'wrong private original narrator stage roster')
    need(p['stages']==roster(project,[x['id'] for x in p['stages']],mode_fn,media_modes) and all(any(x['id']==j and x['mode'] in modes for x in p['stages']) for j in ids),'private original narrator stage absent from exact owner scope')
    try:need(SG.verify(facts(p,doc),doc['sig'],SG.PINNED,'owner')=='owner','exact enrolled owner media signature required')
    except (SG.Refused,ValueError,TypeError) as ex:raise Refused('private original narrator signature before-read refused: '+str(ex)) from ex
    return p

def chapter_scene_graph_before_read(project,project_raw,doc,tools,mode_fn,media_modes,*,now=None):
    """Signature-only early fence, before any private chapter source path or
    current source byte hash. The ordinary MA.verify still independently
    checks the actual current source grant later; this alone grants nothing."""
    modes=('approved-chapter-local-audio-intent','source-weather-work-orders','chapter-local-audio-work','approved-chapter-scene-completion','approved-chapter-global-state-admission','chapter-global-audio-work','approved-chapter-global-source-scope','approved-chapter-scene-ordinary-actor-binding','chapter-scene-runtime-plan-review','approved-chapter-scene-runtime-plan','approved-chapter-scene-runtime-stage','approved-chapter-scene-ordinary-plan','approved-chapter-scene-ordinary-layout','approved-chapter-scene-ordinary-stage','chapter-scene-local-metric-review','approved-chapter-scene-local-metric-return','chapter-scene-local-metric-work-orders','chapter-environment-documentary-review','approved-chapter-environment-documentary-binding','chapter-local-environment-work','chapter-scene-prop-geometry-review','approved-chapter-scene-prop-intrinsic-binding','chapter-local-metric-scope','chapter-scene-asset-source-authority','chapter-scene-design-work-orders','chapter-scene-design-dispatch-request','chapter-scene-design-art-jobs','chapter-scene-actor-intrinsic-review','approved-chapter-scene-actor-intrinsic-binding');workers=(['{py}','finish/chapter_local_audio_intent.py'],['{py}','world/source_weather_work.py'],['{py}','finish/chapter_local_audio_work.py'],['{py}','finish/chapter_global_audio_work.py'],['{py}','studio/chapter_scene_completion.py'],['{py}','world/chapter_global_state_admission.py'],['{py}','studio/chapter_global_source_scope.py'],['{py}','assets/chapter_scene_ordinary_actor_binding.py'],['{py}','motion/chapter_scene_runtime.py'],['{py}','studio/chapter_scene_ordinary.py'],['{py}','motion/chapter_scene_local_metric.py'],['{py}','plan/chapter_scene_intrinsic_metric_work.py'],['{py}','world/chapter_environment_intrinsic.py'],['{py}','world/chapter_environment_scope.py'],['{py}','world/chapter_scene_prop_intrinsic.py'],['{py}','plan/chapter_scene_metric_scope.py'],['{py}','series/chapter_scene_asset_source.py'],['{py}','assets/chapter_scene_design_dispatch.py'],['{py}','assets/chapter_scene_actor_intrinsic.py'])
    ids=[s['id'] for s in project.get('stages',[]) if type(s) is dict and ((s.get('run') or [None,None])[:2] in workers or any(type(o) is dict and o.get('kind') in modes for o in s.get('makes',[])))]
    if not ids:return
    need(type(doc) is dict and set(doc)=={'payload','by','key_id','event','time','sig'},'private canonical chapter graph requires exact separate signed owner scope before any source read')
    p=doc['payload'];need(type(p) is dict and set(p)=={'format','project','project_sha256','graph_sha256','source_scope_sha256','source_event','stages','tools_sha256','issued_at','expires_at'},'wrong private canonical chapter media scope')
    need(p['format']==RULES and p['project']==project['name'] and p['project_sha256']==sha(project_raw) and p['graph_sha256']==SG.digest(project) and p['tools_sha256']==(SG.digest(tools) if tools is not None else None),'foreign private canonical chapter project/media scope')
    need(isinstance(p['source_scope_sha256'],str) and re.fullmatch('[a-f0-9]{64}',p['source_scope_sha256']) and isinstance(p['source_event'],str) and p['source_event'] and isinstance(doc['event'],str) and doc['event'] and doc['sig'],'missing exact source event/scope or owner signature')
    now=datetime.datetime.now(datetime.timezone.utc) if now is None else now
    i,e=timevalue(p['issued_at']),timevalue(p['expires_at'])
    need(i<=now<e and datetime.timedelta(0)<e-i<=datetime.timedelta(hours=24) and doc['time']==p['issued_at'],'private canonical chapter read scope expired or unbounded')
    need(isinstance(p['stages'],list) and all(type(x) is dict and set(x)=={'id','mode','declaration_sha256'} for x in p['stages']),'wrong private canonical chapter stage roster')
    need(p['stages']==roster(project,[x['id'] for x in p['stages']],mode_fn,media_modes) and all(any(x['id']==j and x['mode'] in modes for x in p['stages']) for j in ids),'private canonical chapter stage absent from exact owner scope')
    try:need(SG.verify(facts(p,doc),doc['sig'],SG.PINNED,'owner')=='owner','exact enrolled owner media signature required')
    except (SG.Refused,ValueError,TypeError) as ex:raise Refused('private canonical chapter signature before-read refused: '+str(ex)) from ex
    return p

# Ordinary source-local production reads actual approved C2/C3 source artwork,
# source-derived geometry/metric reviews, and private audio intent. These
# workers share a pre-registration fence; normal legacy plan/layout/motion
# output kinds alone do not opt a project into this private source profile.
# A return may be the first private stage, before a scene exists.
# The same worker also has two metadata-only modes.
_DESIGN_RETURN_WORKER='assets/design_returns.py'
_DESIGN_METADATA={'design-candidate-batch':'design-art-candidate-set',
                  'design-candidate-pack':'design-art-candidate-pack'}
ORDINARY_SCENE_PRIVATE={
    'typed-directive-review-intake':('studio/typed_directive_intake.py','typed-directive-review-intake'),
    'typed-air-review-intake':('studio/typed_air_intake.py','typed-air-review-intake'),
    'typed-prop-review-intake':('studio/typed_prop_intake.py','typed-prop-review-intake'),
    'typed-continuity-review-intake':('studio/typed_continuity_intake.py','typed-continuity-review-intake'),
    'typed-pose-amodal-intake':('studio/typed_pose_intake.py','articulation-amodal-review-packet'),
    'design-art-return-bytes':(_DESIGN_RETURN_WORKER,'design-art-return-bytes'),
    'design-art-raw':(_DESIGN_RETURN_WORKER,'design-art-raw'),
    'approved-chapter-scene-completion':('studio/chapter_scene_completion.py','approved-chapter-scene-completion'),
    'approved-chapter-global-state-admission':('world/chapter_global_state_admission.py','approved-chapter-global-state-admission'),
    'approved-scene-global-final-playback-review':('film/scene_global_final_review.py','approved-scene-global-final-playback-review'),
    'approved-scene-global-final-playback-complete':('film/scene_global_final_review.py','approved-scene-global-final-playback-complete'),
    'scene-global-visual-clip':('film/scene_global_visual_master.py','scene-global-visual-clip'),
    'approved-scene-global-visual-master':('film/scene_global_visual_master.py','approved-scene-global-visual-master'),
    'approved-scene-global-visual-review':('film/scene_global_visual_review.py','approved-scene-global-visual-review'),
    'approved-chapter-global-source-scope':('studio/chapter_global_source_scope.py','approved-chapter-global-source-scope'),
    'approved-scene-global-state-admission':('world/scene_global_state_admission.py','approved-scene-global-state-admission'),
    'approved-scene-global-visual-admission':('film/scene_global_visual_admission.py','approved-scene-global-visual-admission'),
    'approved-chapter-scene-ordinary-plan':('studio/chapter_scene_ordinary.py','plan-2'),
    'approved-chapter-scene-ordinary-layout':('studio/chapter_scene_ordinary.py','metric-layout'),
    'approved-chapter-scene-ordinary-stage':('studio/chapter_scene_ordinary.py','stage'),
    'approved-scene-ordinary-plan':('studio/scene_ordinary_plan.py','plan-2'),
    'approved-scene-ordinary-layout':('motion/scene_ordinary_geometry.py','metric-layout'),
    'approved-scene-ordinary-stage':('motion/scene_ordinary_geometry.py','stage'),
    'approved-chapter-scene-ordinary-actor-binding':('assets/chapter_scene_ordinary_actor_binding.py','approved-chapter-scene-ordinary-actor-binding'),
    'approved-scene-ordinary-actor-binding':('assets/scene_ordinary_actor_binding.py','approved-scene-ordinary-actor-binding'),
    'approved-scene-local-effects-master':('finish/scene_local_effects_master.py','approved-scene-local-effects-master'),
    'approved-scene-local-audio-intent':('finish/scene_local_audio_intent.py','approved-scene-local-audio-intent'),
    'approved-scene-ordinary-motion':('motion/scene_ordinary_motion.py','motion'),
    'approved-scene-ordinary-camera':('motion/scene_ordinary_motion.py','camera'),
}
def ordinary_scene_stages(project):
    if not isinstance(project,dict) or not isinstance(project.get('stages'),list):return []
    workers={v[0] for v in ORDINARY_SCENE_PRIVATE.values()};unique_kinds={k for k,v in ORDINARY_SCENE_PRIVATE.items() if v[1]==k} | {'articulation-amodal-review-packet'}
    out=[]
    for st in project['stages']:
        if not isinstance(st,dict):continue
        cmd=st.get('run');makes=st.get('makes')
        named=type(cmd) is list and ((len(cmd)>1 and isinstance(cmd[1],str) and cmd[1] in workers) or (len(cmd)>2 and isinstance(cmd[2],str) and cmd[2] in ORDINARY_SCENE_PRIVATE))
        typed=isinstance(makes,list) and any(isinstance(o,dict) and isinstance(o.get('kind'),str) and o['kind'] in unique_kinds for o in makes)
        if named and len(cmd)==3 and cmd[1]==_DESIGN_RETURN_WORKER and isinstance(cmd[2],str) and cmd[2] in _DESIGN_METADATA:
            # Only the two exact metadata declarations are exempt from
            # worker detection. A private mode or output still needs a grant.
            kind=_DESIGN_METADATA[cmd[2]]
            named=not (cmd[0]=='{py}' and type(makes) is list and len(makes)==1
                       and type(makes[0]) is dict and makes[0].get('kind')==kind)
        if named or typed:out.append(st)
    return out

def ordinary_scene_graph_before_read(project,project_raw,doc,tools,mode_fn,media_modes,*,now=None):
    """Signature-only pre-load fence. No source path, manifest, art/audio
    bytes or tools are read here. Ordinary MA.verify still checks current
    source grant, exact provenance and replay ledger after this early check.
    Never accepts a bare flag, malformed/draft worker or generic aliases."""
    stages=ordinary_scene_stages(project)
    if not stages:return
    need(type(doc) is dict and set(doc)=={'payload','by','key_id','event','time','sig'},'private ordinary scene graph requires exact separate signed owner scope before source read')
    p=doc['payload'];need(type(p) is dict and set(p)=={'format','project','project_sha256','graph_sha256','source_scope_sha256','source_event','stages','tools_sha256','issued_at','expires_at'},'wrong private ordinary scene media scope')
    need(p['format']==RULES and p['project']==project['name'] and p['project_sha256']==sha(project_raw) and p['graph_sha256']==SG.digest(project) and p['tools_sha256']==(SG.digest(tools) if tools is not None else None),'foreign private ordinary scene project/media scope')
    need(isinstance(p['source_scope_sha256'],str) and re.fullmatch('[a-f0-9]{64}',p['source_scope_sha256']) and isinstance(p['source_event'],str) and p['source_event'] and isinstance(doc['event'],str) and doc['event'] and doc['sig'],'missing exact current source event/scope or owner signature')
    now=datetime.datetime.now(datetime.timezone.utc) if now is None else now
    i,e=timevalue(p['issued_at']),timevalue(p['expires_at'])
    need(i<=now<e and datetime.timedelta(0)<e-i<=datetime.timedelta(hours=24) and doc['time']==p['issued_at'],'private ordinary scene source scope expired or unbounded')
    need(isinstance(p['stages'],list) and all(type(x) is dict and set(x)=={'id','mode','declaration_sha256'} for x in p['stages']),'wrong private ordinary scene stage roster')
    need(p['stages']==roster(project,[x['id'] for x in p['stages']],mode_fn,media_modes),'forged or stale private ordinary scene stage roster')
    for st in stages:
        m=mode_fn(st);need(m in ORDINARY_SCENE_PRIVATE and not st.get('diagnostic'),'private ordinary scene mode must be exact non-draft trusted producer')
        worker,kind=ORDINARY_SCENE_PRIVATE[m]
        need(st['run']==['{py}',worker,m] and len(st['makes'])==1 and st['makes'][0]['kind']==kind and any(x['id']==st['id'] and x['mode']==m for x in p['stages']),'private ordinary scene stage absent from exact owner scope or wrong worker/kind')
    try:need(SG.verify(facts(p,doc),doc['sig'],SG.PINNED,'owner')=='owner','exact enrolled owner media signature required')
    except (SG.Refused,ValueError,TypeError) as ex:raise Refused('private ordinary scene signature before-read refused: '+str(ex)) from ex
    return p

@contextmanager
def scope(doc,project_raw,tools,mode_fn,media_modes,project_path=None):
    token=_CTX.set((doc,project_raw,tools,mode_fn,media_modes,project_path))
    try:yield
    finally:_CTX.reset(token)
def require(m,project,mode,declared):
    ctx=_CTX.get();need(ctx is not None,'no independently signed media execution scope')
    doc,raw,tools,mode_fn,media_modes,project_path=ctx
    if project_path is not None:need(Path(project_path).read_bytes()==raw,'current project bytes changed after media authorization')
    p=verify(m,project,raw,doc,tools,mode_fn,media_modes)
    wants=declared if isinstance(declared,list) else [declared]
    hits=[s for s in project['stages'] if s.get('makes')==wants and mode_fn(s)==mode]
    need(len(hits)==1 and any(x['id']==hits[0]['id'] and x['mode']==mode and x['declaration_sha256']==SG.digest(hits[0]) for x in p['stages']),'requested media stage is outside exact owner authorization')
    return p

@contextmanager
def stage_scope(m,project,mode,declared):
    need(_CTX.get() is not None,'no independently signed media execution scope')
    need(Path(m.trust).resolve()==Path(SG.PINNED).resolve(),'actual media stage requires pinned enrolled production trust, never a caller fixture registry')
    require(m,project,mode,declared)
    token=_ACTIVE.set((mode,Path(m.path),m.project,project,declared))
    try:yield
    finally:_ACTIVE.reset(token)
def active(*modes):
    """Lower-level actual media code requires a currently verified stage token."""
    cur=_ACTIVE.get()
    need(cur is not None and cur[0] in modes,'actual media operation requires exact independently authorized current stage')
    from manifest import Manifest
    mode,path,project_name,project,declared=cur
    live=Manifest(path,project=project_name,trust=SG.PINNED)
    require(live,project,mode,declared)
    return mode

def isolated_child_scope(mode):
    """Export only the already verified signed scope to a private, read-only
    isolated child. The child independently verifies the same owner signature
    against pinned enrollment. No new authority, credentials or signing.
    """
    active(mode)
    import base64
    doc,raw,tools,mode_fn,media_modes,project_path=_CTX.get()
    current=_ACTIVE.get();_,path,project_name,project,declared=current
    from manifest import Manifest
    live=Manifest(path,project=project_name,trust=SG.PINNED);p=require(live,project,mode,declared)
    wants=declared if isinstance(declared,list) else [declared]
    st=[s for s in project['stages'] if s.get('makes')==wants and mode_fn(s)==mode]
    need(len(st)==1,'wrong isolated child stage scope')
    return dict(document=doc,project_raw_base64=base64.b64encode(raw).decode('ascii'),stage_id=st[0]['id'],stage_sha256=SG.digest(st[0]),tools=tools,source_scope_sha256=p['source_scope_sha256'],source_scope=live.source_scope())
