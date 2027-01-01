"""Final composed-picture attachment evidence for active hair/costume.

Canonical source only identifies the attachment joint/body owner. It does not
calibrate garment edges, hair strand roots, or fabric dynamics. An independent
picture reviewer must measure visible attachment sites; actual independently
identified body mask is the support, never a renderer layer or predicted mark.
Unobservable anchors remain explicit, not complete visual/material proof.
"""
import math
import numpy as np
from character import parts as PT
from finish import production_cels as PC

def need(v,msg):
    if not v:raise ValueError(msg)
def hold(v,msg):
    if not v:raise PC.Hold(msg)

def projected(M,p):
    q=M@np.r_[p,1.];need(q.shape==(3,) and np.isfinite(q).all(),'invalid source attachment projection')
    return q[:2]/q[2] if q[2]>.05 else None

def local(mask,xy,r=0):
    if mask is None or xy is None:return False
    x,y=map(round,xy);h,w=mask.shape
    return 0<=x<w and 0<=y<h and bool(mask[max(0,y-r):min(h,y+r+1),max(0,x-r):min(w,x+r+1)].any())

def scope(actor,rig,pack,J,M,frame,mask):
    from finish import layerplan as LP
    states=[x for x in pack['states'] if x['id']==pack['active_state']];need(len(states)==1,'actual wardrobe state ambiguous');active=states[0]
    P={x['name']:x for x in LP.parts_of(actor,rig)};E={x['id']:x for x in frame['expected']['parts'] if x['actor']==actor}
    need(set(x['id'] for x in P.values())==set(E),'actual appearance source body roster differs')
    W,H=frame['image']['width'],frame['image']['height'];M=np.asarray(M,float);need(M.shape==(3,4) and np.isfinite(M).all(),'wrong attachment camera')
    all_visible=any(x['state'] in ('visible','partial') for x in E.values());out=[];ids=set()
    def row(id,kind,source,anchor,owner,*,absent=False):
        need(id not in ids and anchor in J and owner in P,'duplicate/foreign exact active attachment');ids.add(id)
        p=P[owner];expected=E[p['id']];v=expected['state'];need(v in ('visible','partial','occluded','out'),'unknown actual source attachment owner visibility')
        xy=projected(M,J[anchor]);inframe=xy is not None and 0<=xy[0]<W and 0<=xy[1]<H
        centre=xy.tolist() if inframe else None
        # Hair root's exact local geometry is not calibrated. Only a directly
        # observed root on its head owner can be required here. Cloth's
        # declared joint has a conservative current projected socket region.
        depth=(M@np.r_[J[anchor],1.])[2];focal=np.sqrt(np.linalg.norm(np.cross(M[0,:3],M[2,:3]))*np.linalg.norm(np.cross(M[1,:3],M[2,:3])))
        radius=max(2.,float(p['width'])*focal/(2*depth)) if inframe and math.isfinite(focal) and depth>0 else None
        V=mask(p['id'],'visible') if v in ('visible','partial') else None
        if v in ('visible','partial'):hold(V is not None and V.shape==(H,W) and V.any(),'actual independently visible attachment owner mask missing')
        if absent:
            required='source-absence-visible-owner' if V is not None else 'owner-not-observable'
        elif kind=='hair' and V is not None:required='attached-visible'
        elif kind=='hair' and v=='occluded':required='owner-not-observable'
        elif kind=='costume' and inframe and V is not None and local(V,xy,max(2,math.ceil(radius))):required='attached-visible'
        elif v=='out' or (kind=='costume' and xy is not None and not inframe):required='anchor-out-of-frame'
        elif kind=='costume' and inframe and v in ('occluded','partial') and any(local(mask(q,'visible'),xy,0) for q in expected.get('occluded_by',[])):required='anchor-occluded'
        else:required='unresolved'
        out.append(dict(id=id,kind=kind,source_sha256=source,anchor=anchor,owner=p['id'],required=required,anchor_px=centre,radius_px=radius if kind=='costume' else None))
    for x in active['costume']:
        side=x['side'];need(side in ('L','R','C') and len(x['joins'])==len(set(x['joins'])) and x['joins'],'invalid active costume source joins')
        for joined in x['joins']:
            owner=joined if joined in PT.CENTRE else side+joined if side in ('L','R') and joined in PT.SIDED else None
            need(owner is not None,'foreign costume side/owner')
            row('costume:'+side+':'+x['name']+'/'+owner,'costume',x['art']['sha256'],x['anchor'],owner)
    h=active['hair'];need(h['status'] in ('present','absent') and h['anchor']=='head','unknown current source hair')
    row('hair/head','hair',h['art']['sha256'] if h['status']=='present' else None,'head','head',absent=h['status']=='absent')
    return dict(state=active['id'],owed=all_visible,items=sorted(out,key=lambda x:x['id']),authority='CURRENT_APPROVED_SOURCE_ATTACHMENT_OWNER_AND_LOCAL_OBSERVATION_ONLY_NO_CLOTH_OR_HAIR_SIMULATION')

def verify(appearance,observations,mask):
    """No automatic approval: signed picture-only human findings still owed.
    Raw marked actual visible join must lie on the exact independent body
    owner, and where source gives a costume joint, near that current socket.
    """
    items={x['id']:x for x in appearance['items']};need(len(items)==len(appearance['items']),'duplicate expected attachment units')
    need(type(observations) is list,'independent actual attachment roster missing')
    seen=set()
    for z in observations:
        need(type(z) is dict and set(z)=={'id','source_sha256','state','owner','point','observed'} and z['id'] in items and z['id'] not in seen,'foreign/duplicate independent actual appearance attachment')
        x=items[z['id']];seen.add(z['id']);need(z['source_sha256']==x['source_sha256'] and z['owner']==x['owner'],'foreign actual costume/hair source or opposite-side owner')
        hold(type(z['observed']) is str and len(z['observed'].strip())>=20,'missing independent actual attachment observation')
        hold(x['required']!='unresolved' and z['state']!='unresolved','actual hair/costume attachment visibility cannot be inferred')
        need(z['state']==x['required'],'actual independent source attachment/visibility state differs')
        if z['state']=='attached-visible':
            p=z['point'];need(type(p) is list and len(p)==2 and all(type(v) in (int,float) and math.isfinite(v) for v in p),'invalid independent attachment mark')
            hold(mask is not None,'independently segmented actual owner mask missing')
            need(local(mask(x['owner'],'visible'),p,0),'actual observed costume/hair attachment outside own independently observed body owner')
            if x['kind']=='costume':need(np.linalg.norm(np.asarray(p)-x['anchor_px'])<=x['radius_px'],'actual observed costume attachment detached from current projected source joint')
        else:need(z['point'] is None,'unobservable/absent attachment cannot certify an actual visible mark')
    hold(seen==set(items),'incomplete exact independently reviewed active wardrobe/hair attachment roster')
    return True
