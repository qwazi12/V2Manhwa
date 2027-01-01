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
    return dict(format=RULES,packet=PC.pin(a),actual_plan=pp,actual_stage=sp,actual_layout=PC.pin(lr),semantic_plan_sha256=sha(P),semantic_stage_sha256=sha(S),source_event=m.d['source']['event'],production_release=False)
