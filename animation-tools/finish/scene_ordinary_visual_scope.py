"""Exact source-local ordinary finishing input identity.

This does not approve pixels, create drawings or change exposure policy. A
local scene's accepted ordinary motion is never interchangeable with a
same-byte foreign camera, shot sheet, picture plan or canonical rig. Existing
global/legacy routes keep their separate exact source contract.
"""
from finish import production_cels as PC,cel_on_record as CEL
from assets import scene_ordinary_actor_binding as AB,chapter_scene_ordinary_actor_binding as CB
from motion import worker as W
need=PC.need

def direct(rec,i,kind):return CEL.direct(rec[i][1],rec,kind)
def exact(rec,i,kind,wanted):
    got=direct(rec,i,kind)
    need(len(got)==len(set(got)) and set(got)==set(wanted),'ordinary local '+rec[i][1]['kind']+' has foreign, missing, duplicate or guard-only '+kind+' identity')

def origin(rec,mid):
    from motion import chapter_scene_local_metric as CLM
    origins=set()
    for n,B in enumerate((AB,CB)):
        if direct(rec,mid,B.KIND):origins.add(n)
        lm=AB.G.LM.RETURN if n==0 else CLM.RETURN
        for k,prior in (('plan-2',B.RT.PLAN),('metric-layout',lm),('stage',B.RT.STAGE)):
            if any(direct(rec,i,prior) for i in direct(rec,mid,k)):origins.add(n)
    need(len(origins)<=1,'mixed ordinary original/chapter source visual origins')
    return next(iter(origins)) if origins else None
def is_local(rec,mid):return origin(rec,mid) is not None
def binding_module(rec,mid):return CB if origin(rec,mid)==1 else AB
def exposure_scope(rec,mid,xi):
    if not is_local(rec,mid):return None
    B=binding_module(rec,mid);pi=B.only(rec,PC.selected(rec[mid][1]),'plan-2');si=B.only(rec,PC.selected(rec[mid][1]),'stage');bi=B.only(rec,PC.selected(rec[mid][1]),B.KIND)
    need(not any(rec[i][1].get('draft') is not False for i in (mid,pi,si,bi,xi)),'draft ordinary source-local exposure ancestor')
    exact(rec,xi,'motion',[mid]);exact(rec,xi,'plan-2',[pi])
    shots=direct(rec,xi,'shot-plan');need(len(shots)==1,'exact typed local shot plan required for source-local exposure')
    sh=shots[0];need(rec[sh][1].get('draft') is False,'draft local shot plan refused')
    for k,i in (('plan-2',pi),('stage',si),('motion',mid)):exact(rec,sh,k,[i])
    return dict(plan=pi,stage=si,binding=bi,shots=sh)

def geometry_scope(rec,mid,ci,xi,pp):
    source=exposure_scope(rec,mid,xi)
    if source is None:return None
    pi,si,bi=(source[k] for k in ('plan','stage','binding'));rigs=direct(rec,mid,'skeleton')
    need(rigs and len(rigs)==len(set(rigs)) and all(rec[i][1].get('draft') is False for i in (ci,pp,*rigs)),'draft/duplicate local camera/picture/rig')
    for kind,ids in (('plan-2',[pi]),('stage',[si]),('motion',[mid]),(binding_module(rec,mid).KIND,[bi]),('skeleton',rigs)):
        exact(rec,ci,kind,ids)
    for kind,ids in (('motion',[mid]),('camera',[ci]),('xsheet',[xi]),('skeleton',rigs)):
        exact(rec,pp,kind,ids)
    return dict(source,rigs=rigs)

def verify(c,m,rec,mid,ci,xi,pp,M,identity=None):
    q=geometry_scope(rec,mid,ci,xi,pp)
    if q is None:return None
    need(m is not None,'registered source-local visual scope required')
    # Actor binding is current independently approved source asset metadata;
    # no motion or art approval is inferred from it.
    by=binding_module(rec,mid).consumer_scope(c,m,rec,mid,M)
    if identity is not None:need(by==identity,'visual actor identity differs from exact ordinary motion source')
    need({x['rig']['id'] for x in by.values()}==set(q['rigs']),'picture and camera rig selection differs from source actor binding')
    PC.approved(c,m,[mid,ci,xi,pp,q['shots']])
    return dict(actor_binding=PC.pin(rec[q['binding']][1]),plan=PC.pin(rec[q['plan']][1]),stage=PC.pin(rec[q['stage']][1]),shots=PC.pin(rec[q['shots']][1]),motion=PC.pin(rec[mid][1]),camera=PC.pin(rec[ci][1]),xsheet=PC.pin(rec[xi][1]),picture_plan=PC.pin(rec[pp][1]))
