"""Final composed-picture attachment evidence for active hair/costume.

Canonical source only identifies the attachment joint/body owner. It does not
calibrate garment edges, hair strand roots, or fabric dynamics. An independent
picture reviewer must measure visible attachment sites; actual independently
identified body mask is the support, never a renderer layer or predicted mark.
Unobservable anchors remain explicit, not complete visual/material proof.
"""
import math,hashlib,json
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
        V=mask(p['id'],'visible');A=mask(p['id'],'amodal')
        if v in ('visible','partial'):hold(V is not None and V.shape==(H,W) and V.any(),'actual independently visible attachment owner mask missing')
        else:
            need(V is None or not V.any(),'hidden/out attachment owner has actual visible paint')
            V=None
        if v=='out':need(A is None or not A.any(),'out attachment owner has actual amodal paint')
        # A projected socket covered by another actual visible part does
        # not independently establish that this attachment owner exists
        # beneath it. Require its own amodal support and actual occluder
        # coverage, never infer an unseen owner from expected depth alone.
        cover=None
        for q in expected.get('occluded_by',[]) if v in ('partial','occluded') else ():
            need(q!=p['id'],'attachment owner cannot occlude itself')
            z=mask(q,'visible')
            if z is not None:
                need(z.shape==(H,W),'foreign independent attachment occluder canvas');cover=z.copy() if cover is None else cover|z
        if A is not None:need(A.shape==(H,W),'foreign independent amodal attachment owner canvas')
        hidden_owner=v=='occluded' and A is not None and A.any() and cover is not None and np.all(~A|cover)
        anchor_hidden=(kind=='costume' and inframe and v in ('occluded','partial') and local(A,xy,0) and local(cover,xy,0) and not local(V,xy,0))
        if absent:
            required='source-absence-visible-owner' if V is not None else 'owner-not-observable' if hidden_owner or v=='out' else 'unresolved'
        elif kind=='hair' and V is not None:required='attached-visible'
        elif kind=='hair' and hidden_owner:required='owner-not-observable'
        elif anchor_hidden:required='anchor-occluded'
        elif kind=='costume' and inframe and V is not None and local(V,xy,0):required='attached-visible'
        elif v=='out' or (kind=='costume' and xy is not None and not inframe):required='anchor-out-of-frame'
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
    return dict(state=active['id'],owed=all_visible,projection_sha256=hashlib.sha256(json.dumps(M.tolist(),separators=(',',':'),allow_nan=False).encode()).hexdigest(),items=sorted(out,key=lambda x:x['id']),authority='CURRENT_APPROVED_SOURCE_ATTACHMENT_OWNER_AND_LOCAL_OBSERVATION_ONLY_NO_CLOTH_OR_HAIR_SIMULATION')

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


def measurements(actor,observation):
    """Called only after the actual signed raw packet passed verify/mask
    checks. Preserve the actual marks, not reconstructed expected geometry."""
    ap=actor['appearance'];need(ap['owed'] and type(actor['drawn_i']) is int and actor['drawn_i']>=0,'missing exact held source attachment scope')
    items={x['id']:x for x in ap['items']};z=observation['appearance'];need(set(items)=={x['id'] for x in z} and len(items)==len(z),'actual attachment measurement roster differs')
    visible=[]
    for x in z:
        e=items[x['id']]
        if x['state']=='attached-visible':
            need(x['owner']==e['owner'] and x['source_sha256']==e['source_sha256'] and e['required']=='attached-visible','foreign exact actual attachment unit')
            visible.append({**{k:x[k] for k in ('id','owner','source_sha256','point')},'kind':e['kind'],'anchor_px':e['anchor_px']})
    return dict(actor=actor['actor'],drawn_i=actor['drawn_i'],pose_sha256=actor['pose_sha256'],state=ap['state'],projection_sha256=ap['projection_sha256'],visible=sorted(visible,key=lambda z:z['id']))


def temporal(frames):
    """Only exact comparable held art: adjacent actual frames, same source
    draw/pose/state and camera. No inferred 3D hair/garment anchor, no
    comparison of legitimate new source drawings or arbitrary view angles.
    Cross-view held appearance cannot establish persistence sans calibrated
    source attachment geometry. Raw independent observations remain signed.
    """
    previous={};baseline={};common={};seen=set();checked=0;cross_rate=0;unobserved=0;new=0;cross_view_joint=0
    def delta(a,b):return float(np.linalg.norm(np.asarray(a,float)-np.asarray(b,float)))
    for f in sorted(frames,key=lambda z:(z['clock']['fps'][0],z['clock']['frame'])):
        q=f['clock'];r=q['fps'][0];n=q['frame'];i=q['i'];shot=q['shot'];actors=f['actors'];need(type(n) is int and type(i) is int and len({a['actor'] for a in actors})==len(actors),'duplicate attachment frame actor/clock')
        need((r,n) not in seen and q['fps']==[r,1] and r in (24,48,60),'duplicate or unsupported actual attachment frame rate/clock');seen.add((r,n));old=previous.get(r);now={};nextbase={}
        for a in actors:
            who=a['actor'];old_a=old[1].get(who) if old and old[0]+1==n and old[2]==shot else None
            key=(a['drawn_i'],a['pose_sha256'],a['state']);need(type(key[0]) is int and 0<=key[0]<=i and all(isinstance(v,str) and v for v in (a['pose_sha256'],a['state'],a['projection_sha256'])),'invalid exact attachment held pose/source scope')
            same=old_a is not None and key==(old_a['drawn_i'],old_a['pose_sha256'],old_a['state'])
            if old_a is not None and old_a['drawn_i']==a['drawn_i']:need(same,'same actual held drawing changes source pose or approved wardrobe state')
            B={z['id']:z for z in a['visible']};need(len(B)==len(a['visible']) and all(set(z)=={'id','owner','source_sha256','point','kind','anchor_px'} and np.shape(z['point'])==(2,) and np.isfinite(z['point']).all() for z in B.values()),'duplicate/malformed actual visible attachment measurement')
            C={z['id']:z for z in old_a['visible']} if old_a else {};both=set(B)&set(C)
            if same:
                same_view=a['projection_sha256']==old_a['projection_sha256']
                for k in sorted(both):
                    x,y=B[k],C[k];need((x['owner'],x['source_sha256'])==(y['owner'],y['source_sha256']),'actual held source attachment changes owner/art identity')
                    if not same_view:
                        # An exact costume joint itself is an independently
                        # projected physical point under either camera. Only
                        # actual marks on that joint can transport without
                        # a calibrated component-local anchor offset. Hair
                        # roots are not calibrated and cannot do this.
                        hold(x['kind']==y['kind']=='costume' and x['anchor_px'] is not None and y['anchor_px'] is not None and delta(x['point'],x['anchor_px'])<=1. and delta(y['point'],y['anchor_px'])<=1.,'actual held hair/costume attachment across a changed camera requires independently calibrated directional/local root geometry; no inferred strand or garment persistence')
                        cross_view_joint+=1;continue
                    oldbase=baseline.get((r,who,k),y['point']);hold(delta(x['point'],y['point'])<=2. and delta(x['point'],oldbase)<=3.,'independently observed actual held attachment point jumps/drifts across unchanged source/camera: '+who+'/'+k)
                    nextbase[r,who,k]=oldbase;checked+=1
                unobserved+=len(set(B)^set(C))
            elif old_a is not None:new+=1
            for k,x in B.items():
                nextbase.setdefault((r,who,k),x['point'])
                # Exact same native tick/image/source pose across independent
                # rates must not acquire incompatible actual attachment marks.
                ck=(i,shot,f['image_sha256'],who,key,a['projection_sha256'],k,x['owner'],x['source_sha256']);z=common.get(ck)
                if z is not None:hold(delta(x['point'],z)<=2.,'incompatible independent actual attachment marks on same native image across delivery rates');cross_rate+=1
                else:common[ck]=x['point']
            now[who]=a
        baseline={k:v for k,v in baseline.items() if k[0]!=r};baseline.update(nextbase);previous[r]=(n,now,shot)
    return dict(comparable_held_transitions=checked,cross_view_exact_source_joint_transitions=cross_view_joint,same_image_cross_rate_comparisons=cross_rate,visibility_changes_not_compared=unobserved,new_source_drawings_not_compared=new,authority='EXACT_COMPARABLE_ACTUAL_ATTACHMENT_PERSISTENCE_ONLY_NO_MATERIAL_HAIR_STRAND_OR_CLOTH_SIMULATION')
