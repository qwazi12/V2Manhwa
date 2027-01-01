"""Exact local rendered anatomical socket and consecutive seam evidence.
Reuses actual independently scoped RND parts, decoded picture and plate;
never observer invocation, renderer-label fallback or arbitrary overlap.
"""
import math
import numpy as np
import cv2
RULE='RND-16'
TOL=dict(socket_radius_width=.75,max_radius_px=64,min_radius_px=3,site_core_fraction=.35,site_core_min_px=1.5,dominant_fraction=.50,major_fragment_fraction=.25,temporal_px=2.,temporal_width=.25,drift_px=3.,drift_width=.5)
def need(ok,msg):
    if not ok:raise ValueError(msg)

def canonical_pairs(actor,parts):
    by={p['name']:i for i,p in parts.items() if i==actor+'.'+p['name']}
    spec=[('pelvis','torso','spine1'),('torso','neck','neck'),('neck','head','head')]
    for s in 'LR':
        spec += [('torso',s+'upperarm',s+'shoulder'),(s+'upperarm',s+'forearm',s+'elbow'),(s+'forearm',s+'hand',s+'wrist'),('pelvis',s+'thigh',s+'hip'),(s+'thigh',s+'shin',s+'knee'),(s+'shin',s+'foot',s+'ankle'),(s+'foot',s+'toes',s+'ball')]
    need(all(a in by and b in by for a,b,_ in spec),'canonical whole body part/socket roster incomplete')
    return [(by[a],by[b],j) for a,b,j in spec]

def project(M,p,w,h):
    q=M@np.r_[p,1.];need(q.shape==(3,) and np.isfinite(q).all(),'invalid exact source socket projection')
    if q[2]<=.05:return None
    xy=q[:2]/q[2]
    return xy if 0<=xy[0]<w and 0<=xy[1]<h else None

def local_window(site,radius,shape):
    h,w=shape;x,y=map(float,site);x0=max(0,int(math.floor(x-radius)));x1=min(w,int(math.ceil(x+radius))+1);y0=max(0,int(math.floor(y-radius)));y1=min(h,int(math.ceil(y+radius))+1)
    yy,xx=np.mgrid[y0:y1,x0:x1];circle=np.hypot(xx-x,yy-y)<=radius
    return np.s_[y0:y1,x0:x1],np.array([x0,y0]),circle

def support_components(mask):
    """Bounding-box connected components of the independent visible part.

    Computed once per part/frame, not once per joint. The renderer does not
    provide component labels. A missing or disconnected primary silhouette
    cannot be replaced by a tiny isolated fragment at a socket.
    """
    mask=np.asarray(mask);need(mask.ndim==2 and mask.dtype==np.bool_,'independent visible part mask required')
    x0,y0,w,h=cv2.boundingRect(mask.view(np.uint8))
    if not w or not h:return None
    n,labels,stats,_=cv2.connectedComponentsWithStats(mask[y0:y0+h,x0:x0+w].view(np.uint8),connectivity=4)
    area=stats[:,cv2.CC_STAT_AREA].astype(int);area[0]=0
    return dict(offset=np.array([x0,y0]),labels=labels,area=area,largest=int(area.max()))

def attached_support(component,points):
    if component is None or len(points)==0:return False,False
    xy=np.asarray(points,dtype=int)-component['offset'];labels=component['labels']
    valid=(xy[:,0]>=0)&(xy[:,1]>=0)&(xy[:,0]<labels.shape[1])&(xy[:,1]<labels.shape[0])
    if not valid.any():return False,False
    ids=set(labels[xy[valid,1],xy[valid,0]])-{0}
    if not ids:return False,False
    area=component['area'];largest=component['largest']
    # Only touching a substantial main visible component can establish an
    # actual attachment. Other sizeable disconnected islands require review
    # when the plan says the whole part is visible, not a false clean PASS.
    attached=max(area[list(ids)])>=TOL['dominant_fraction']*largest
    fragment=sum(a>=TOL['major_fragment_fraction']*largest for j,a in enumerate(area) if j)>1
    return bool(attached),bool(fragment)

def local_contact(site,radius,paint_a,paint_b,vis_a,vis_b,whole_a,whole_b,occluder,*,states,supports=None,frame_offset=None,check_support=(True,True)):
    """Pure local arrays; painted support comes from decoded actual picture."""
    arrays=[np.asarray(x) for x in (paint_a,paint_b,vis_a,vis_b,whole_a,whole_b,occluder)];shape=arrays[0].shape
    need(len(shape)==2 and all(x.shape==shape and x.dtype==np.bool_ for x in arrays),'wrong local actual mask evidence')
    if site is None:return dict(state='out',why='source socket outside projected frame')
    w,offset,circle=local_window(site,radius,shape);A,B,U,V,GA,GB,O=[x[w]&circle for x in arrays]
    need(not (A&~U).any() and not (B&~V).any() and not (U&V).any(),'actual local paint claims unsupported/doubly owned part')
    need(not (U&~GA).any() and not (V&~GB).any(),'visible part not inside its own independent whole-part evidence')
    site_local=np.array(site)-offset;cx,cy=map(round,site_local)
    if not (0<=cy<circle.shape[0] and 0<=cx<circle.shape[1]):return dict(state='out',why='exact projected socket outside frame')
    K=cv2.getStructuringElement(cv2.MORPH_CROSS,(3,3));dil=lambda x:cv2.dilate(x.astype(np.uint8),K).astype(bool)
    touchA=A&dil(B);touchB=B&dil(A)
    yy,xx=np.mgrid[:circle.shape[0],:circle.shape[1]]
    core_radius=max(TOL['site_core_min_px'],radius*TOL['site_core_fraction'])
    dist=np.hypot(xx-site_local[0],yy-site_local[1]);core=(dist<=core_radius)&circle
    # Direct amodal adjacency at the canonical socket, actually obscured
    # by independently observed occluder pixels. A single isolated speck
    # or a merely dilated cross-gap is not reliable physical seam proof.
    hidden_confirmed=False
    if any(x in ('partial','occluded') for x in states):
        amodal_contact=(GA&dil(GB))|(GB&dil(GA))
        local_hidden=O&amodal_contact&core&((GA&~U)|(GB&~V))
        if local_hidden.any():
            _,_,hidden_stats,_=cv2.connectedComponentsWithStats(local_hidden.astype(np.uint8),connectivity=4)
            hidden_confirmed=len(hidden_stats)>1 and int(hidden_stats[1:,cv2.CC_STAT_AREA].max())>=2
    hidden_result=dict(state='hidden',why='actual independent occluder covers direct amodal contact at local socket')
    if touchA.any() and touchB.any():
        # Never average disjoint touches. Two contacts on opposite edges of
        # a detached joint can have a perfect mean at the socket.
        n,labels=cv2.connectedComponents((touchA|touchB).astype(np.uint8),connectivity=4)
        real=[]
        for j in range(1,n):
            connected=labels==j;near=connected&core
            if near.any() and (connected&touchA).any() and (connected&touchB).any():
                real.append((float(dist[near].min()),j,near))
        if not real:
            if hidden_confirmed:return hidden_result
            return dict(state='fail' if all(x=='visible' for x in states) else 'unknown',why='no actual painted contact at the canonical socket; separated contacts cannot average into an attachment')
        supplied=supports if supports is not None else tuple(support_components(x) if enabled else None for x,enabled in zip(arrays[2:4],check_support))
        origin=np.zeros(2,dtype=int) if frame_offset is None else np.asarray(frame_offset,dtype=int)
        rejected=[]
        for _,j,near in sorted(real,key=lambda z:(z[0],z[1])):
            connected=labels==j;ok=True;fragment=False
            for side,(touch,enabled) in enumerate(zip((touchA,touchB),check_support)):
                if not enabled:continue
                y,x=np.nonzero(connected&touch);pts=np.column_stack((x,y))+offset+origin
                primary,other=attached_support(supplied[side],pts)
                if not primary:
                    rejected.append('fail' if states[side]=='visible' else 'unknown');ok=False;break
                if other and states[side]=='visible':fragment=True
            if not ok:continue
            if fragment:
                rejected.append('unknown');continue
            y,x=np.nonzero(near);pts=np.column_stack((x,y))+offset;center=pts.mean(axis=0);residual=center-site
            return dict(state='visible',residual=residual.tolist(),center=center.tolist(),radius=float(radius),core_radius=float(core_radius),contact_points=pts.tolist())
        if hidden_confirmed:return hidden_result
        return dict(state='unknown' if 'unknown' in rejected else 'fail',why='local contact is attached only to an isolated mask fragment, or a separate sizeable visible fragment remains unresolved')
    if hidden_confirmed:return hidden_result
    if U.any() and V.any() or all(x=='visible' for x in states):return dict(state='fail',why='actual visible decoded paint detached at canonical joint/patch')
    return dict(state='unknown',why='local socket visibility or independent paint unresolved')

def temporal(previous,current,*,before,after):
    if previous is None or before+1!=after or previous['state']!=current['state'] or current['state']!='visible':return None
    jump=float(np.linalg.norm(np.array(current['residual'])-previous['residual']));limit=max(TOL['temporal_px'],TOL['temporal_width']*min(previous['radius'],current['radius']))
    drift=float(np.linalg.norm(np.array(current['residual'])-previous.get('baseline',previous['residual'])));drift_limit=max(TOL['drift_px'],TOL['drift_width']*min(previous.get('baseline_radius',previous['radius']),current['radius']))
    return dict(jump=jump,limit=limit,fault=jump>limit,drift=drift,drift_limit=drift_limit,drift_fault=drift>drift_limit)

def projected_patch(site,points,M,radius):
    """Actual approved local target geometry, never a hand-center stand-in."""
    if site is None:return True
    xy=[]
    for p in points:
        q=M@np.r_[p,1.]
        if not np.isfinite(q).all() or q[2]<=.05:return None
        xy.append(q[:2]/q[2])
    if len(xy)<3:return None
    hull=cv2.convexHull(np.asarray(xy,dtype=np.float32))
    if len(hull)<3 or cv2.contourArea(hull)<2:return None
    return cv2.pointPolygonTest(hull,tuple(map(float,site)),True)>=-radius

def registered_skeletons(m,records,mi,motion,*,c=None):
    from assets import design_adoption as DA
    from render import raster_provenance as RPV
    from character import skeleton as SK
    from finish import production_cels as PC,cel_on_record as CEL
    identity=CEL.actor_scope(c,m,records,mi,motion) if c is not None else {}
    A=m.d['artifacts'];anc=m._upstream(mi);out={}
    for a,ref in motion['skeletons'].items():
        hits=[i for i in anc if i in records and A[i]['kind']=='skeleton' and A[i]['sha256']==ref['sha256'] and not A[i]['draft']]
        PC.wait(len(hits)==1,'exact current registered skeleton for grip patch missing')
        i=hits[0];PC.wait(DA.approved_live(m,i,'skeleton'),'current independent skeleton gate needed for actual rendered grip')
        asset=CEL.asset_actor(a,identity)
        if identity:need(identity[a]['rig']==PC.pin(A[i]),'foreign exact reviewed grip rig')
        d=RPV.jd(records,i);need(d['character']==asset and SK.Skeleton(d).character==asset and ref.get('character',asset)==asset,'foreign registered grip source rig');out[a]=d
    return out

def frame(s,f,previous,*,whole_prop_contact=None):
    from gates import rendered as RD
    from character import skeleton as SK
    P=s.P;shape=(P.h,P.w);zero=np.zeros(shape,bool);E={x['id']:x for x in f.d.get('expected',{}).get('parts',[])};current={};support_cache={}
    def support(id,mask):
        if id not in support_cache:support_cache[id]=support_components(mask)
        return support_cache[id]
    def report(ent,result):
        state=result['state'];prev=previous.get(ent)
        if state in ('hidden','out'):
            s.none[RULE,f.r,ent,f.shot,state].append(f.n);return
        f.tick(RULE,ent,state in ('visible','fail'))
        if state=='fail':f.say(RULE,'FAIL','local-attachment',ent,result['why']);return
        if state=='unknown':f.say(RULE,'NEEDS REVIEW','local-evidence',ent,result['why'],'declared');return
        if prev is not None:
            tr=temporal(prev[1],result,before=prev[0],after=f.n)
            if tr and tr['fault']:f.say(RULE,'NEEDS REVIEW','socket-residual-jump',ent,f"actual local seam moved {tr['jump']:.2f}px beyond source socket/camera in adjacent frames; engineering limit {tr['limit']:.2f}px")
            if tr and tr['drift_fault']:f.say(RULE,'NEEDS REVIEW','socket-residual-drift',ent,f"visible local seam residual accumulated {tr['drift']:.2f}px from initial comparable frame; engineering limit {tr['drift_limit']:.2f}px")
            if tr:result['baseline']=prev[1].get('baseline',prev[1]['residual']);result['baseline_radius']=prev[1].get('baseline_radius',prev[1]['radius'])
        current[ent]=(f.n,result)
    def check(ent,a,b,site,radius,joint=None,*,prop=False):
        if not f.seen:return report(ent,dict(state='unknown',why='current actual independent composed-frame observer missing'))
        if site is None:return report(ent,dict(state='out',why='exact projected socket out of frame'))
        if a not in E or b not in E:return report(ent,dict(state='unknown',why='exact independent rendered source part/prop roster missing'))
        ca,cb=P.colours(a,f.i),P.colours(b,f.i) if b in P.parts else None
        measured_prop=prop and b in f.ordinary and f.ordinary[b]['verdict']=='PASS' and f.ordinary[b]['measured_colour']
        if f.plate is None or not ca or not cb and not measured_prop:return report(ent,dict(state='unknown',why='actual independent empty plate or approved source paint unavailable at socket'))
        A,B=f.vis.get(a,zero),f.vis.get(b,zero);GA,GB=f.whole.get(a,zero),f.whole.get(b,zero)
        window,off,_=local_window(site,radius,shape);im=f.im[window];bare=RD.spread(im,f.plate[window])<=RD.TOL['background']
        pa=A[window]&(RD.off_palette(im,ca)<=RD.TOL['palette'])&~bare
        pb=B[window] if measured_prop else B[window]&(RD.off_palette(im,cb)<=RD.TOL['palette'])&(np.ones_like(bare) if prop else ~bare)
        O=np.zeros(pa.shape,bool)
        for id in set(E[a].get('occluded_by',[])+E[b].get('occluded_by',[])):
            if id in f.vis:O|=f.vis[id][window]
        res=local_contact(np.array(site)-off,radius,pa,pb,A[window],B[window],GA[window],GB[window],O,states=(E[a]['state'],E[b]['state']),
                          supports=(support(a,A),support(b,B) if not prop else None),frame_offset=off,check_support=(True,not prop))
        if res['state']=='visible' and joint is not None:
            for id in (a,b):
                if joint not in P.parts[id].get('bone',[]):continue
                mark=f.obs.get(id,{}).get('landmarks',{}).get(joint)
                if mark is None:return report(ent,dict(state='unknown',why='expected visible joint lacks current independent actual landmark'))
                xy=np.array(mark,float)
                if xy.shape!=(2,) or not np.isfinite(xy).all() or np.linalg.norm(xy-site)>RD.landmark_limit(joint,P.h):return report(ent,dict(state='fail',why='independently observed joint diverges from exact approved drawn socket'))
                if float(np.linalg.norm(np.asarray(res['contact_points'])-(xy-off),axis=1).min())>res['core_radius']+1.:return report(ent,dict(state='fail',why='actual independent landmark not on the real local painted contact component'))
        res.pop('contact_points',None);report(ent,res)
    if not f.drawn:s.none[RULE,f.r,'film',f.shot,'absent'].append(f.n)
    for actor,i in sorted(f.drawn.items()):
        joints=P.S[i]['actors'][actor]['joints']
        try:pairs=canonical_pairs(actor,P.parts)
        except ValueError as e:
            f.tick(RULE,actor,False);f.say(RULE,'NEEDS REVIEW','topology-source',actor,str(e),'declared');continue
        for a,b,j in pairs:
            ent=f'{actor}:{j}:{a}|{b}'
            if j not in joints:report(ent,dict(state='unknown',why='canonical source socket joint missing'));continue
            site=project(f.M,joints[j],P.w,P.h);widths=[f.G.get(id,{}).get('w') for id in (a,b)]
            if any(not isinstance(v,(int,float)) or not math.isfinite(v) for v in widths):
                report(ent,dict(state='out' if site is None else 'unknown',why='exact source part projection unavailable'));continue
            radius=max(TOL['min_radius_px'],min(TOL['max_radius_px'],TOL['socket_radius_width']*min(widths)));check(ent,a,b,site,radius,j)
    rigs=(s.native_assets or {}).get('skeletons',{});surfaces={z['id']:z for z in P.m.get('surfaces',[])}
    for c in P.m.get('contacts',[]):
        hold=c.get('i',{}).get('hold')
        if c.get('mode')!='grip' or not hold or not hold[0]<=f.i<=hold[1]:continue
        a,b=c['a'],c['b'];actor=a.get('actor');ent='grip:'+c['id'];part=actor+'.'+a.get('part','') if actor else None
        if actor not in f.drawn or actor not in rigs or part not in P.parts:
            report(ent,dict(state='unknown',why='current exact visible grip actor/approved skeleton patch missing'));continue
        sk=SK.Skeleton(rigs[actor]);p=sk.patches.get(a.get('patch'))
        if p is None or p['part']!=a['part']:
            report(ent,dict(state='unknown',why='no exact approved palm/contact patch; no whole hand proxy'));continue
        pose=P.S[f.drawn[actor]]['actors'][actor];J,M=sk.fk_local(pose['root'],pose['local'],frames=True);site=project(f.M,J[p['frame']]+M[p['frame']]@np.array(p['center'],float),P.w,P.h);width=f.G.get(part,{}).get('w')
        if not isinstance(width,(int,float)) or not math.isfinite(width):
            report(ent,dict(state='out' if site is None else 'unknown',why='actual grip patch projection unavailable'));continue
        radius=max(TOL['min_radius_px'],min(TOL['max_radius_px'],TOL['socket_radius_width']*width))
        if 'actor' in b:
            target=b['actor'];other=target+'.'+b.get('part','')
            if target not in rigs or target not in f.drawn or other not in P.parts or b.get('patch') not in SK.Skeleton(rigs[target]).patches:
                report(ent,dict(state='unknown',why='actual held actor exact target patch missing'));continue
            target_sk=SK.Skeleton(rigs[target]);tp=target_sk.patches[b['patch']]
            if tp['part']!=b['part']:
                report(ent,dict(state='unknown',why='foreign actual held actor patch identity'));continue
            target_pose=P.S[f.drawn[target]]['actors'][target];Q,R=target_sk.fk_local(target_pose['root'],target_pose['local'],frames=True)
            support=projected_patch(site,[Q[tp['frame']]+R[tp['frame']]@np.array(x,float) for x in tp['points']],f.M,radius)
            if support is not True:
                report(ent,dict(state='unknown' if support is None else 'fail',why='actual source palm site does not have exact projected target patch support'));continue
            check(ent,part,other,site,radius)
        else:
            surface=surfaces.get(b.get('surface'));obj=b.get('object')
            if surface is None or surface.get('object')!=obj:
                report(ent,dict(state='unknown',why='exact source held object/surface missing'));continue
            hits=[id for id,z in f.ordinary.items() if z['source'].get('kind')=='prop' and z['source'].get('source_object')==obj and z['source'].get('surface')==b['surface']]
            if not hits and s.optical and b['surface'] in P.parts and P.actor[b['surface']]=='set':hits=[b['surface']]
            if not hits and whole_prop_contact is not None:
                # Distinct whole-prop route must independently bind this exact
                # current source contact/owner/surface/force through its own
                # observer record. It cannot masquerade as ordinary static
                # source art or waive the finite surface+painted seam checks.
                lid=whole_prop_contact(c,f)
                if lid is not None:
                    source=f.ordinary.get(lid,{}).get('source',{})
                    need(source.get('kind')=='whole-prop' and lid in f.obs and lid in f.vis and lid in f.whole,'foreign exact actual whole-prop contact region')
                    hits=[lid]
            if len(hits)!=1:
                report(ent,dict(state='unknown',why='actual independently scoped rendered prop/surface absent; no incidental overlap proxy'));continue
            object_rows=[x for x in P.m.get('objects',[]) if x['id']==obj]
            if len(object_rows)!=1:
                report(ent,dict(state='unknown',why='exact source prop world geometry missing'));continue
            ts=object_rows[0].get('transforms');ts=[ts] if isinstance(ts,dict) else ts
            if not ts or (len(ts)!=1 and f.i>=len(ts)):
                report(ent,dict(state='unknown',why='exact source prop transform missing'));continue
            t=ts[0] if len(ts)==1 else ts[f.i]
            if 'q' not in t or 'p' not in t:
                report(ent,dict(state='unknown',why='exact current prop orientation absent'));continue
            rot=SK.from_quaternion(t['q']);pos=np.array(t['p'],float)
            support=projected_patch(site,[rot@np.array(x,float)+pos for x in surface['local']],f.M,radius)
            if support is not True:
                report(ent,dict(state='unknown' if support is None else 'fail',why='actual source palm site does not have exact projected prop surface support'));continue
            check(ent,part,hits[0],site,radius,prop=True)
    previous.clear();previous.update(current)
