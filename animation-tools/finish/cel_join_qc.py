"""Intermediate source-bound cel adjacency checks, not final rendered art QA.

Caller supplies the exact independently replayed current native job set and
registered decoded alpha arrays (no media writing here). Skeleton topology,
held native xyz, current camera and exact picture plan are independently
checked. A coincident projection is never enough to identify a shared joint.
"""
import hashlib,json,math,sys
from pathlib import Path
import numpy as np
import cv2
ROOT=Path(__file__).resolve().parents[1]
for p in (ROOT,ROOT/'gates',ROOT/'finish'):
    if str(p) not in sys.path:sys.path.insert(0,str(p))
import layerplan as LP,rendered as RD
RULES=VERSION='cel-join-qc-1'
MAX_CROP_PIXELS=16_000_000
EPS=1e-5
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x):return sha(canon(x))
def read(raw,fmt):
    need(isinstance(raw,bytes) and len(raw)<=128*1024*1024,'bounded exact registered bytes required')
    def pairs(rows):
        d={}
        for k,v in rows:need(k not in d,'duplicate metadata key');d[k]=v
        return d
    d=json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda s:(_ for _ in ()).throw(ValueError('nonfinite metadata')))
    need(d.get('format')==fmt,'wrong '+fmt);return d
def finite(x,shape,why):
    a=np.asarray(x,float);need(a.shape==shape and np.isfinite(a).all() and np.max(np.abs(a))<1e6,why);return a

def adjacency(actor,skel,planned):
    """Resolve actual rest endpoint and frame ownership, nearest parent owner.
    The foot anchors to ankle via frame, even though heel/ball are endpoints.
    First finger roots descend from wrist; use hand frame ownership instead
    of incorrectly joining each digit to the forearm. Ambiguity is explicit.
    """
    # Independent endpoint ownership, refuse coincident/ambiguous rest
    # joints rather than accepting a nearest-name tie from layer metadata.
    js={x['name']:x for x in skel['joints']};need(len(js)==len(skel['joints']),'duplicate joint name')
    rest={}
    def at(n,active=()):
        need(n in js and n not in active,'missing/cyclic joint')
        if n not in rest:
            q=js[n];rest[n]=finite(q['offset'],(3,),'joint offset')+(at(q['parent'],active+(n,)) if q.get('parent') else 0)
        return rest[n]
    for n in js:at(n)
    by={}
    for n,p in sorted(skel['parts'].items()):
        ends=[]
        for e in ('a','b'):
            v=at(p['frame'])+finite(p[e],(3,),'part local endpoint');hits=[j for j,q in rest.items() if np.linalg.norm(v-q)<=LP.TOL['rest']]
            need(len(hits)==1,'ambiguous/missing canonical rest endpoint '+n);ends.append(hits[0])
        radius=p['radius'];need(type(radius) in (int,float) and math.isfinite(radius) and radius>0,'invalid capsule radius')
        by[n]=dict(id=actor+'.'+n,name=n,side=n[0] if n[0] in 'LR' and n[1:2].islower() else 'C',bone=ends,width=round(2*radius,6))
    need(len(planned)==len(by) and {x['name'] for x in planned}==set(by),'layer plan canonical part roster differs')
    for p in planned:need(all(p[k]==by[p['name']][k] for k in ('id','side','bone','width')),'layer plan part/side/bone differs from exact skeleton')
    joints={j['name']:j.get('parent') for j in skel['joints']};need(len(joints)==len(skel['joints']),'duplicate skeleton joint')
    frames={p:skel['parts'][p]['frame'] for p in by}
    out=[];seen=set()
    for child in sorted(by):
        f=frames[child];need(f in joints,'unknown part frame')
        visited=set();anchor=f;parent=None
        while anchor is not None:
            need(anchor in joints and anchor not in visited,'invalid skeleton parent hierarchy');visited.add(anchor)
            own=[n for n in by if n!=child and frames[n]==anchor]
            ends=[n for n in by if n!=child and anchor in by[n]['bone'] and frames[n]!=anchor]
            # At child's own frame, a part using it as an endpoint is proximal
            # only if its frame is actually ancestral to the child's frame.
            ancestry=set();hop=joints[f]
            while hop is not None:
                need(hop in joints and hop not in ancestry,'invalid skeleton ancestor');ancestry.add(hop);hop=joints[hop]
            own=[n for n in own if frames[n] in ancestry]
            ends=[n for n in ends if frames[n] in ancestry]
            hits=own or ends
            if hits:
                if len(hits)!=1:
                    out.append(dict(child=child,parent=None,joint=f,owner_joint=anchor,kind='ambiguous-parent',candidates=sorted(hits)));break
                parent=hits[0];shared=set(by[child]['bone']+[f])&set(by[parent]['bone']+[frames[parent]])
                joint=anchor if anchor in shared else f
                # Torso/pelvis have shared spine endpoint; ankle anchor is
                # shared even when not a foot capsule endpoint.
                if len(shared)==1:joint=next(iter(shared))
                direct=joint in shared
                if by[child]['side'] in ('L','R') and by[parent]['side'] in ('L','R'):need(by[child]['side']==by[parent]['side'],'opposite-side canonical attachment')
                key=tuple(sorted((child,parent)));need(key not in seen,'duplicate adjacency');seen.add(key)
                out.append(dict(child=child,parent=parent,joint=joint,owner_joint=anchor,kind='shared-native-joint' if direct else 'ancestor-frame-attachment'))
                break
            anchor=joints[anchor]
        else:
            # Only an actual root-owned part can be an isolated root.
            if joints[f] is not None:out.append(dict(child=child,parent=None,joint=f,owner_joint=None,kind='unresolved-parent',candidates=[]))
    return out

def prepare(jobset,motion_bytes,camera_bytes,plan_bytes,skeleton_bytes_by_actor):
    need(jobset.get('format')=='native-cel-jobs-1','expected exact replayed native job set')
    for role,raw in (('motion',motion_bytes),('camera',camera_bytes),('plan',plan_bytes)):
        need(jobset['inputs'][role]['sha256']==sha(raw),'stale job '+role+' bytes')
    m=read(motion_bytes,'motion-3');c=read(camera_bytes,'camera-1');p=read(plan_bytes,'picture-plan-2')
    need(set(skeleton_bytes_by_actor)==set(m['skeletons'])==set(p['actors']),'skeleton/actor roster mismatch')
    mapping={};roster={};adj={}
    for a,raw in skeleton_bytes_by_actor.items():
        need(sha(raw)==m['skeletons'][a]['sha256']==p['skeletons'][a]['sha256'],'stale skeleton '+a)
        s=read(raw,'skeleton-1');roster[a]={q['name']:q for q in p['actors'][a]['parts']}
        adj[a]=adjacency(a,s,p['actors'][a]['parts']);mapping[a]=sha(raw)
    frames={};ids=set();expected={}
    for rate,rows in p['expected'].items():
        for row in rows:
            key=(str(rate),row['shot'],row['i']);need(key not in expected,'duplicate layer frame');expected[key]=row
    jobs=jobset['jobs'];need(jobs,'empty native jobs')
    for j in jobs:
        need(j['id'] not in ids,'duplicate job ID');ids.add(j['id']);a=j['actor'];name=j['part']
        need(name in roster[a] and j['side']==roster[a][name]['side'] and j['layer']==roster[a][name]['id'] and j['canvas']==p['size'],'job wrong actor/side/part/layer')
        need(j['design']==jobset['packs'][a],'job wrong exact actor design pack')
        for u in j['uses']:
            key=(str(u['rate']),u['shot'],u['i']);need(u['i']==j['i'] and u['shot']==j['shot'] and key in expected and u['frame']==expected[key]['n'],'job use wrong native/rate frame')
            group=frames.setdefault(key,{});q=(a,name);need(q not in group,'two candidates for exact actor/part/frame');group[q]=j
    need(set(frames)==set(expected),'missing job frame roster')
    want={(a,n) for a in roster for n in roster[a]}
    for key,group in frames.items():need(set(group)==want,'missing/foreign frame part jobs')
    return dict(jobset_digest=digest(jobset),motion=m,plan=p,camera=c,projection=RD.Plan(p,m,c),skeleton_sha=mapping,adjacency=adj,roster=roster,frames=frames,expected=expected)

def crop(alpha,j):
    W,H=j['canvas'];need(isinstance(alpha,np.ndarray) and alpha.dtype==np.uint8 and alpha.shape==(H,W),'wrong decoded alpha canvas')
    # Read only the bounding crop, preserving actual full alpha hash.
    mask=alpha>0;ys=np.flatnonzero(mask.any(1));xs=np.flatnonzero(mask.any(0))
    h=sha(np.ascontiguousarray(alpha).tobytes())
    if not len(xs):return dict(bbox=None,alpha=None,sha256=h,n=0)
    x0,x1,y0,y1=int(xs.min()),int(xs.max()+1),int(ys.min()),int(ys.max()+1)
    n=int(mask.sum());return dict(bbox=[x0,y0,x1,y1],alpha=alpha[y0:y1,x0:x1].copy(),sha256=h,n=n)
def local(c,box):
    x0,y0,x1,y1=box;m=np.zeros((y1-y0,x1-x0),np.uint8)
    if c['bbox'] is None:return m
    a,b,d,e=c['bbox'];l,t,r,u=max(a,x0),max(b,y0),min(d,x1),min(e,y1)
    if l<r and t<u:m[t-y0:u-y0,l-x0:r-x0]=c['alpha'][t-b:u-b,l-a:r-a]
    return m
def capsule(g,xy):
    P=finite(g['p'],(2,2),'invalid projected endpoints');r=float(g['w'])/2;d=P[1]-P[0];D=xy-P[0]
    t=np.clip(D@d/max(float(d@d),1e-12),0,1);return np.linalg.norm(D-t[...,None]*d,axis=-1)<=r
def dist(A,B):
    if not A.any() or not B.any():return None
    return float(cv2.distanceTransform((~B).astype(np.uint8),cv2.DIST_L2,cv2.DIST_MASK_PRECISE)[A].min())
def issue(v,key,why,metrics=None,scope=None):
    return dict(rule='CJQ-01' if v=='FAIL' else 'CJQ-02',verdict=v,entity=key,observed=why,metrics=metrics or {},exact=scope or {})

def audit_frame(prep,shot,i,get_alpha,rate=None):
    keys=[k for k in prep['frames'] if k[1:]==(shot,i) and (rate is None or k[0]==str(rate))]
    need(keys,'no registered native frame')
    # Multiple rates may reuse exact jobs, not assume they do.
    group=prep['frames'][keys[0]];need(all({a:j['id'] for a,j in prep['frames'][k].items()}=={a:j['id'] for a,j in group.items()} for k in keys),'different per-rate jobs; specify rate')
    row=prep['expected'][keys[0]];expected={x['id']:x for x in row['parts']};need(len(expected)==len(row['parts']),'duplicate expected part')
    plan=prep['plan'];motion=prep['motion'];proj=prep['projection'];M=proj.camera(proj.shot(i),i)
    W,H=plan['size'];chunks={};geos={};F=[];budget=0;missing_jobs=[];join_count=0;measured_count=0
    for (a,n),j in group.items():
        need(j['shot']==shot and j['i']==i and np.array_equal(finite(j['camera'],(3,4),'bad job camera'),M),'job camera/tick stale')
        p=prep['roster'][a][n];e=expected.get(p['id']);need(j['expected']==e,'job visibility differs from exact layer frame')
        if e is None:need(j['state']=='absent' and j['disposition']=='TRANSPARENT_ONLY' and j['drawn_i'] is None,'absent expected part mismatch')
        else:
            need(j['state']==e['state'] and j['drawn_i']==e['drawn_i'],'job exposure/visibility stale')
            J=motion['samples'][j['drawn_i']]['actors'][a]['joints'];g=proj.geometry(p['id'],M,J)
            g={k:np.asarray(v).tolist() if k in ('p','z','poly') else v for k,v in g.items()};need(canon(g)==canon(j['geometry']),'job geometry differs from exact held native joints');geos[(a,n)]=g
        raw=get_alpha(j['id'])
        if raw is None:
            missing_jobs.append(j['id']);F.append(issue('FAIL',j['id'],'required actual cel missing',scope={'job':j['id']}));continue
        ch=crop(raw,j);budget+=0 if ch['alpha'] is None else ch['alpha'].size
        if budget>MAX_CROP_PIXELS:return dict(version=VERSION,shot=shot,i=i,rates=[k[0] for k in keys],jobset_sha256=prep['jobset_digest'],coverage_complete=False,missing_job_ids=missing_jobs,findings=F+[issue('NEEDS REVIEW','frame-budget','bounded frame crop budget exceeded; no whole-frame join coverage asserted')])
        chunks[(a,n)]=ch
        if j['disposition']=='TRANSPARENT_ONLY' and ch['n'] or j['state'] in ('visible','partial') and not ch['n']:
            F.append(issue('FAIL',j['id'],'paint contradicts required visible/transparent cel',scope={'job':j['id'],'alpha_sha256':ch['sha256']}))
    for a,edges in prep['adjacency'].items():
        for edge in edges:
            u,v=edge['child'],edge['parent'];key=a+':'+u+':'+str(v)+':'+edge['joint']
            j=group[(a,u)]
            if j['state']=='absent':continue
            join_count+=1
            if v is None:
                F.append(issue('NEEDS REVIEW',key,'ambiguous or unresolved actual skeletal parent',scope=edge));continue
            k=group[(a,v)]
            scope=dict(edge=edge,actor=a,shot=shot,i=i,skeleton_sha256=prep['skeleton_sha'][a],jobs=[j['id'],k['id']],drawn_i=j['drawn_i'])
            need(j['drawn_i']==k['drawn_i'] and j['drawing']==k['drawing'],'same actor join mixes drawing exposure')
            if (a,u) not in chunks or (a,v) not in chunks:continue # missing already hard failed
            A,B=chunks[(a,u)],chunks[(a,v)];scope['alpha_sha256']=[A['sha256'],B['sha256']]
            g,h=geos.get((a,u)),geos.get((a,v))
            if not g or not h or 'p' not in g or 'p' not in h:
                F.append(issue('NEEDS REVIEW',key,'projected connector unavailable',scope=scope));continue
            J=motion['samples'][j['drawn_i']]['actors'][a]['joints'];q=M@np.r_[finite(J[edge['joint']],(3,),'native joint missing'),1.]
            if q[2]<=.05:F.append(issue('NEEDS REVIEW',key,'connector near camera plane',scope=scope));continue
            center=q[:2]/q[2];r,R=float(g['w'])/2,float(h['w'])/2;radius=max(r,R)*2+3
            scope.update(joint_world_m=J[edge['joint']],joint_pixel=center.tolist(),joint_depth_m=float(q[2]))
            x0,y0=np.maximum([0,0],np.floor(center-radius).astype(int));x1,y1=np.minimum([W,H],np.ceil(center+radius).astype(int)+1)
            if x1<=x0 or y1<=y0 or (x1-x0)*(y1-y0)>1_000_000:
                F.append(issue('NEEDS REVIEW',key,'offscreen or unbounded connector area',scope=scope));continue
            box=[int(x0),int(y0),int(x1),int(y1)];yy,xx=np.mgrid[y0:y1,x0:x1]+.5;xy=np.stack([xx,yy],axis=-1)
            disk=np.linalg.norm(xy-center,axis=-1)<=radius;G=capsule(g,xy)&disk;K=capsule(h,xy)&disk;bridge=G&K
            l=local(A,box);t=local(B,box);pa=(l>0)&disk;pb=(t>0)&disk;sa=(l>=128)&disk;sb=(t>=128)&disk
            gap=dist(pa,pb);strong_gap=dist(sa,sb);expected_gap=dist(G,K)
            # Other actual actor cels in the expected bridge may legitimately
            # cover a seam. A missing or dubious layer cannot waive it.
            others=np.zeros(bridge.shape,bool)
            for (oa,on),ch in chunks.items():
                if (oa,on) not in ((a,u),(a,v)):others|=local(ch,box)>0
            actual_cover=int(np.count_nonzero(pa&pb));bridge_count=int(bridge.sum())
            radial=np.linalg.norm(xy-center,axis=-1)
            def near(mask):return float(radial[mask].min()) if mask.any() else None
            expected_near=[near(G),near(K)];actual_near=[near(pa),near(pb)]
            uncovered=bridge&~(pa|pb|others);uncovered_share=float(uncovered.sum()/max(1,bridge_count))
            measured_count+=1
            metrics=dict(gap_px=gap,strong_gap_px=strong_gap,expected_gap_px=expected_gap,actual_overlap_px=actual_cover,expected_overlap_px=bridge_count,uncovered_expected_bridge_share=round(uncovered_share,6),third_part_bridge_pixels=int(np.count_nonzero(others&bridge)),local_a_pixels=int(pa.sum()),local_b_pixels=int(pb.sum()),expected_joint_nearest_px=expected_near,actual_joint_nearest_px=actual_near)
            eligible=edge['kind']=='shared-native-joint' and all(x['state']=='visible' and x['expected']['inside']>=.98 and x['expected']['covered']<=.02 and not x['expected']['occluded_by'] for x in (j,k))
            eligible=eligible and not (plan.get('not_planned') or {}).get('moving_surfaces') and min(r,R)>=2.5 and np.all(center-radius>=0) and np.all(center+radius<=[W,H]) and bridge_count>=12 and expected_gap==0
            # No source/depth claim for unlike shape/foreshortening or an
            # unresolved local actor occluder. Feet may use their frame (=ankle).
            eligible=eligible and all(max(x['z'])/min(x['z'])<=1.2 for x in (g,h)) and not np.any(others&bridge) and not any(x in (u+v).lower() for x in ('hair','cloth','cape','robe','skirt','prop','costume'))
            threshold=max(4.,.6*min(r,R));metrics.update(gap_limit_px=threshold,eligible_geometric_failure=bool(eligible))
            connector_lost=all(y is not None and (x is None or x-y>threshold) for x,y in zip(actual_near,expected_near))
            metrics['both_connector_centres_lost']=bool(connector_lost)
            fault=eligible and bridge_count>=12 and uncovered_share>=.8 and (gap is None or gap>threshold or connector_lost)
            if fault:F.append(issue('FAIL',key,'visible exact native joint bridge has gross empty gap between required local part cels; not an artistic seam judgment',metrics,scope))
            else:F.append(issue('NEEDS REVIEW',key,'local join geometry observed; source texture, contour, depth/occlusion and artistic seam remain independent review',metrics,scope))
    return dict(version=VERSION,shot=shot,i=i,rates=[k[0] for k in keys],jobset_sha256=prep['jobset_digest'],coverage_complete=not missing_jobs,missing_job_ids=missing_jobs,required_join_count=join_count,measured_join_count=measured_count,findings=F)
