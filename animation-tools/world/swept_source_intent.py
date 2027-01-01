"""Non-cyclic source-root semantic motion intent binding.

An original documentary packet is registered before the owner source grant.
It may name the expected current derived plan and stage artifact identities,
versions, and CANONICAL semantic content, but cannot know their final graph
fingerprints: those depend on the very source event being authorized.

This helper verifies the current owner grant and original packet root,
reconstructs exact selected current plan/layout/stage ancestry and runs the
real adaptive stage replay. The returned full artifact pins are current
runtime evidence; the stable intent is not presented as a manifest pin.
It grants no source reviewer, physical, or production authority itself.
"""
from motion import worker as W
from finish import production_cels as PC

RULES='swept-source-semantic-intent-1'
need=PC.need;wait=PC.wait
def sha(d):return W.sha(W.canon(d))
def target(i,kind,version,data):
    need(isinstance(i,str) and bool(i) and kind in ('plan-2','stage') and type(version) is int and version>=1,'invalid exact future native target identity')
    return dict(id=i,kind=kind,version=version,semantic_sha256=sha(data))
def signing_target(intent):
    """Explicit stable signature subject. NOT a registered artifact pin.
    Caller's rule/version and source packet signed facts must state semantic
    intent; no old artifact-signed packet is silently migrated."""
    need(type(intent) is dict and set(intent)=={'id','kind','version','semantic_sha256'} and intent['kind']=='stage' and isinstance(intent['id'],str) and bool(intent['id']) and type(intent['version']) is int and intent['version']>=1 and PC.hx(intent['semantic_sha256']),'invalid exact semantic signing subject')
    return dict(id=intent['id'],version=intent['version'],sha256=intent['semantic_sha256'],fp=sha(intent))

def current_target(m,rec,direct,intent,kind):
    need(type(intent) is dict and set(intent)=={'id','kind','version','semantic_sha256'} and intent['kind']==kind and PC.hx(intent['semantic_sha256']) and type(intent['version']) is int,'malformed exact semantic native target')
    i=intent['id'];need(i in direct and i in rec,'expected semantic target not exact direct selected current role')
    path,a=rec[i];need(m.d['artifacts'].get(i)==a and a['id']==i and a['kind']==kind and a['draft'] is False and a['version']==intent['version'],'foreign/stale expected native target identity/version')
    raw=path.read_bytes();need(W.sha(raw)==a['sha256'],'registered semantic target bytes changed')
    d=W.exact_json(raw,'current semantic target '+i);need(target(i,kind,a['version'],d)==intent,'actual current semantic native target differs')
    return i,d,PC.pin(a)

def rig_target(i,version,raw):
    """Stable expected rig role and exact immutable skeleton BYTES. Unlike
    graph fingerprints, this raw content can be source-calibrated before
    the owner source event creates final adopted rig lineage."""
    need(isinstance(i,str) and bool(i) and type(version) is int and version>=1 and type(raw) is bytes,'invalid exact intended rig identity')
    return dict(id=i,kind='skeleton',version=version,sha256=W.sha(raw))

def current_rig(m,rec,direct,intent):
    need(type(intent) is dict and set(intent)=={'id','kind','version','sha256'} and intent['kind']=='skeleton' and isinstance(intent['id'],str) and bool(intent['id']) and type(intent['version']) is int and intent['version']>=1 and PC.hx(intent['sha256']),'malformed exact intended rig identity')
    i=intent['id'];need(i in direct and i in rec,'intended rig not exact direct selected current role')
    path,a=rec[i];need(m.d['artifacts'].get(i)==a and a['id']==i and a['kind']=='skeleton' and a['draft'] is False and a['version']==intent['version'],'foreign/stale expected rig identity/version')
    raw=path.read_bytes();need(rig_target(i,a['version'],raw)==intent and W.sha(raw)==a['sha256'],'actual exact selected source rig bytes changed')
    return i,raw,PC.pin(a)

def local_indicated(rec,p,l,s):
    from motion import scene_ordinary_geometry as G
    return any(rec[i][1]['kind']==kind for j,kind in ((p,G.RT.PLAN),(l,G.LM.RETURN),(s,G.RT.STAGE)) for i in PC.selected(rec[j][1]))

def local_geometry_identity(m,c,rec,p,l,s,direct,source_event):
    """Exact structural local rig identity, NOT signed authority.

    Source-local layout deliberately has no direct AAG.CONSTRAINT or rig.
    Its exact selected LM.RETURN descends from the same independent metric
    review that directly selected canonical intrinsic rigs. Bind that actual
    artifact identity rather than accepting a same-byte foreign skeleton.
    The live caller MUST additionally invoke SOG/SOM current signed gates.
    """
    from motion import scene_ordinary_geometry as G,scene_local_metric as LM,scene_runtime as RT
    from plan import scene_metric_work as MW,scene_intrinsic_binding as IN
    from character import skeleton as SK
    from studio import scene_ordinary_plan as OP
    from studio.manifest import record_fingerprint
    def exact_art(i,kind):
        f,a=rec[i];need(m.d['artifacts'].get(i)==a and a['id']==i and a['kind']==kind and a['draft'] is False and record_fingerprint(a)==a['fp'] and W.sha(f.read_bytes())==a['sha256'],'stale, foreign or draft exact local '+kind)
        return a
    def read(i,kind):
        exact_art(i,kind);return W.exact_json(rec[i][0].read_bytes(),'exact local physical '+kind)
    def sel(i):
        rows=rec[i][1]['parents'];need(len({q['id'] for q in rows})==len(rows),'duplicate local geometry dependency')
        for q in rows:
            a=rec[q['id']][1];need(all(a[k]==q[k] for k in ('id','version','fp','sha256')),'stale direct local geometry dependency')
        return {j for j in PC.selected(rec[i][1]) if rec[j][1]['kind']!='code'}
    def gov(i,kind):
        return [j for j in sel(i) if rec[j][1]['kind']==kind]
    def sole(i,kind):
        v=gov(i,kind);need(len(v)==1,'missing exact selected local '+kind);return v[0]
    def recpin(i):return PC.pin(rec[i][1])
    def pinned(q,kind):
        i=q['id'];exact_art(i,kind);need(q==recpin(i),'foreign exact current local '+kind+' pin');return i
    need({p,l,s}<=set(direct),'exact ordinary local plan/layout/stage must be directly selected')
    P=read(p,'plan-2');L=read(l,'metric-layout');S=read(s,'stage')
    G.producer(c,p,OP.MODE);G.producer(c,l,G.LAYOUT);G.producer(c,s,G.STAGE)
    ri=sole(p,RT.PLAN);mi=sole(l,LM.RETURN);sti=sole(s,RT.STAGE)
    need(sel(p)=={ri} and sel(l)=={p,mi} and sel(s)=={p,l,sti} and all(not [j for j in PC.guarded(rec[i][1]) if rec[j][1]['kind']!='code'] for i in (p,l,s)),'foreign or guard-only ordinary local geometry roles')
    runtime=read(ri,RT.PLAN);metric=read(mi,LM.RETURN);rst=read(sti,RT.STAGE);rs=runtime['scope']
    need(sel(sti)=={ri,mi} and rs['metric_return']==recpin(mi) and rst['metric_return']==recpin(mi) and rst['plan']==recpin(ri) and rs['source_event']==metric['source_event']==rst['source_event']==source_event,'foreign exact current local runtime metric/scene/source event')
    need(G.stage_scope(rec[p][0].read_bytes(),runtime,recpin(ri),metric,recpin(mi),L,rst)==S,'ordinary local plan/stage/metric data differs from exact rederive')
    rv=sole(mi,LM.REVIEW);need(sel(mi)=={rv} and metric['review']==recpin(rv),'missing exact selected local metric review predecessor')
    review=read(rv,LM.REVIEW);need(review['format']==LM.RR and review['authority']=='LOCAL_DOCUMENTARY_REVIEW_REQUEST_ONLY' and review['source_event']==source_event and review['proof']==metric['proof'],'foreign exact local metric review proof')
    wi=sole(rv,MW.KIND);work=read(wi,MW.KIND)
    need(review['work']==metric['work']==rs['work']==rst['work']==recpin(wi) and work['source_event']==source_event,'foreign local metric work source event/pin')
    C=metric['proof']['constraints'];scene=rs['scene'];jobs=[x for x in work['scenes'] if x['scene']==scene];need(len(jobs)==1,'foreign local metric scene')
    j=jobs[0];need(j['source_plan_sha256']==P['plan_sha256'] and metric['proof']['scene']==scene and metric['proof']['intent']==LM.intent(work,j),'foreign local metric documented actor scope')
    ib=pinned(work['intrinsic'],IN.KIND);need(ib in sel(wi),'guard-only or foreign intrinsic source binding')
    intrinsic=read(ib,IN.KIND);need(intrinsic['source_event']==source_event,'foreign source intrinsic event')
    expect={x['source_entity']:x for x in j['actor_intrinsics']};actual={x['source_entity']:x for x in intrinsic['actors'] if x['source_entity'] in expect}
    cast={x['id']:x for x in S['people']}
    need(len(expect)==len(j['actor_intrinsics']) and len(actual)==sum(x['source_entity'] in expect for x in intrinsic['actors']) and len(cast)==len(S['people']) and set(expect)==set(actual)==set(cast)==set(C['actors'])==set(P['presence'])==set(L['layout']['people']),'missing/foreign exact local actor roster')
    rigs=gov(rv,'skeleton');selected_rigs={i for i in direct if rec[i][1]['kind']=='skeleton'}
    need(len(rigs)==len(expect) and len(selected_rigs)==len(expect) and set(rigs)==selected_rigs=={x['rig']['id'] for x in expect.values()} and review['rigs']==[recpin(i) for i in sorted(rigs)],'foreign/missing exact direct local metric-review and motion skeleton identity')
    actors={}
    for who,source in expect.items():
        rid=pinned(source['rig'],'skeleton');a=actual[who];r=C['actors'][who];raw=rec[rid][0].read_bytes();sk=SK.Skeleton(W.exact_json(raw,'exact local documentary source rig'))
        need(a['rig']==source['rig'] and a['asset_actor']==source['asset_actor']==sk.character and a['canonical_entity']==source['canonical_entity'] and r['character_id']==sk.character and r['skeleton_sha256']==source['rig']['sha256'] and r['skeleton']==cast[who]['skeleton']==L['layout']['people'][who]['skeleton'],'foreign exact source-local actor-to-rig identity')
        actors[who]=dict(skeleton=r['skeleton'],skeleton_sha256=r['skeleton_sha256'],character_id=r['character_id'],rig=source['rig'],canonical_entity=source['canonical_entity'])
    need(len({r['skeleton'] for r in actors.values()})==len(actors),'aliased local actor logical skeleton')
    return dict(profile='SOURCE_LOCAL_ORDINARY_GEOMETRY',scene=scene,runtime_plan=recpin(ri),runtime_stage=recpin(sti),metric_return=recpin(mi),metric_review=recpin(rv),metric_work=recpin(wi),intrinsic=recpin(ib),actors=actors)

def current_local_geometry(m,c,rec,p,l,s,direct):
    from motion import scene_ordinary_motion as SOM
    SOM.MA.active(*SOM.MODES)
    out=local_geometry_identity(m,c,rec,p,l,s,direct,m.d['source']['event'])
    # Existing ordinary actor gate independently replays full approved local
    # intrinsic/adoption/articulation source records under its signed scope.
    # This returns exact role association only, never physics clearance.
    kinds={k:[i for i in direct if rec[i][1]['kind']==k] for k in ('skeleton','character-sheet','articulation')}
    i,mapping=SOM.actor_scope(m,c,rec,p,l,s,direct,kinds['skeleton'],kinds['character-sheet'],kinds['articulation'])
    need(mapping=={x['skeleton']:x['rig']['id'] for x in out['actors'].values()},'independent ordinary actor binding differs from exact local metric review')
    out['actor_binding']=PC.pin(rec[i][1]);return out

def same_target(a,b):
    """Compare current semantic scope, not each distinct source packet."""
    keys=('actual_plan','actual_stage','actual_layout','source_event')
    return all(k in a and k in b and a[k]==b[k] for k in keys) and a.get('local_geometry')==b.get('local_geometry')

def bind(m,c,rec,direct,guards,packet_id,*,expected_format,result_id=None):
    """Re-bind exact selected actual current stage full pins, never source
    packet's hypothetical pre-grant graph fingerprint. A consumer must
    independently verify its exact enrolled author/reviewer signatures on
    the original source packet and bind actual motion commitment separately.
    """
    from world import swept_body_authority as SBA
    from motion import approved_native as AN
    need(packet_id in guards and packet_id not in direct and packet_id in rec and not set(direct)&set(guards),'semantic intent packet must be a distinct guard-only original source')
    wait(m.source_ok(),'current exact owner source permission absent')
    SBA.approved_source_root(m,rec,packet_id)
    need(result_id is None or result_id not in m._all_upstream(packet_id),'cyclic semantic intent source')
    path,a=rec[packet_id];need(m.d['artifacts'].get(packet_id)==a,'current semantic intent packet record changed')
    raw=path.read_bytes();need(W.sha(raw)==a['sha256'],'current semantic intent packet bytes changed')
    d=W.exact_json(raw,'original semantic source intent')
    need(d.get('format')==expected_format and W.canon(d.get('project_identity'))==W.canon(m.source_scope()['identity']),'foreign semantic source intent type/project')
    p,P,pp=current_target(m,rec,direct,d['plan'], 'plan-2')
    s,S,sp=current_target(m,rec,direct,d['stage'], 'stage')
    stage=rec[s][1];selected=PC.selected(stage)
    lay=[i for i in selected if rec[i][1]['kind']=='metric-layout']
    need(len(lay)==1 and p in selected and lay[0] in direct,'actual expected stage lacks exact current selected plan/layout')
    l=lay[0];lr=rec[l][1]
    need(m.d['artifacts'].get(l)==lr and not lr['draft'],'actual current layout not selected/approved')
    need(all(m.d['artifacts'].get(i)==rec[i][1] for i in rec),'semantic source registered closure changed')
    # Full mandatory independent current adaptive stage replay, including
    # exact source event and current metric candidate. Same bytes copied
    # into a foreign stage or fake upstream graph are insufficient.
    R=AN.stage_context(m,c,rec,p,l,s)
    need(W.canon(R)==W.canon(S),'actual independently rederived stage semantic content differs')
    local=current_local_geometry(m,c,rec,p,l,s,direct) if local_indicated(rec,p,l,s) else None
    out=dict(format=RULES,packet=PC.pin(a),actual_plan=pp,actual_stage=sp,actual_layout=PC.pin(lr),semantic_plan_sha256=sha(P),semantic_stage_sha256=sha(S),source_event=m.d['source']['event'],production_release=False)
    if local is not None:out['local_geometry']=local
    return out
