"""Shared strict adapter for performance consumers of canonical actor adoption.
Plan actor is a shot/motion destination, asset_actor is an immutable C2/C3
identity. Only the actual CEL reviewed mapping may bridge the two. No art
relabel, inferred identity, renderer claim or new approval.
"""
from finish import cel_on_record as CEL,production_cels as PC
from character import skeleton as SK
from motion import worker as W
need=PC.need

def plan_actor(asset,identity,motion):
    found=[a for a in motion['skeletons'] if CEL.asset_actor(a,identity)==asset]
    need(len(found)==1,'foreign/ambiguous source asset actor in current plan cast');return found[0]

def rig_rows(m,rec,mid,motion,sids,identity,read):
    by={}
    for j in sids:
        x=read(j);actor=plan_actor(x['character'],identity,motion)
        need(actor not in by and j in m._upstream(mid) and motion['skeletons'][actor]['sha256']==rec[j][1]['sha256'],'foreign/duplicate current actor rig or native pose')
        if identity:need(identity[actor]['rig']==PC.pin(rec[j][1]),'actor rig differs from exact reviewed stable adoption')
        by[actor]=(j,SK.Skeleton(x))
    need(set(by)==set(motion['skeletons']),'missing exact current actor rig roster');return by

def match_pack(m,rec,actor,identity,pack_id,pack,motion,read):
    need(pack.get('actor')==CEL.asset_actor(actor,identity) and pack['skeleton']['sha256']==motion['skeletons'][actor]['sha256'],'foreign actor approved source package')
    if identity:
        r=identity[actor];a=r['adoption']['id'];need(a in rec and pack_id in rec,'exact reviewed adopted actor package missing')
        CEL.match_adopted_pack(actor,identity,pack,PC.pin(rec[pack_id][1]),r['rig'],read(a))
    return True

def pack_rows(m,rec,mid,motion,frame_id,pids,identity,read):
    by={}
    for j in pids:
        x=read(j);actor=plan_actor(x['actor'],identity,motion)
        need(actor not in by and j in m._upstream(frame_id),'foreign/duplicate current observed frame actor pack')
        match_pack(m,rec,actor,identity,j,x,motion,read);by[actor]=(j,x)
    need(set(by)==set(motion['skeletons']),'missing exact current approved source actor pack roster');return by

def require_native_read(m,ids,*modes):
    from studio import media_authority as MA
    from motion import layout_approved as AA
    A=m.d['artifacts'];native=any(A[j]['kind'] in (AA.REVIEW,AA.CONSTRAINT) for i in ids for j in ({i}|m._all_upstream(i)))
    if native:
        try:MA.active(*modes)
        except MA.Refused as e:raise PC.Hold('current signed native performance source/art read authority absent') from e
    return native

def diagnostic_scope(m,mid,motion,root,project):
    """Native diagnostic metadata must not hash real source/art closure unless
    the current private read stage is explicitly authorized. Legacy direct
    name diagnostics contain no adoption map; never synthesize one.
    """
    if not require_native_read(m,[mid],'performance-exposure','performance-work-orders','speech-mouth-work'):return {},{}
    PC.wait(root is not None and project is not None,'current registered native performance review context required')
    from gateset import Ctx
    c=Ctx(root,project,m.file(mid),m=m,id=mid);rec=PC.exact(m,c,mid);identity=CEL.actor_scope(c,m,rec,mid,motion)
    PC.wait(identity,'exact current selected canonical actor mapping absent');return identity,rec
