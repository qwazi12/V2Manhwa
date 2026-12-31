"""Numeric localized geometry measures of existing decoded alpha arrays only.

This is not a part recognizer, anatomical observer or artist. The caller must
independently rederive the exact job and verify live inputs. Default geometric
interpretations are REVIEW. A *separate* exact current signed calibration for
a resolved, unobscured, simple segment is required before quantitative shape
bounds can fail; the module never grants that authorization. Widened cloth,
hair, short/end-on views and uncertain depth/occlusion remain REVIEW.
"""
import hashlib,json,math
import numpy as np
import cv2
RULES=VERSION='cel-geometry-qc-1'
CAL='native-cel-geometry-calibration-1'
# Conservative synthetic control rubric, not a universal source/artist standard.
LIMITS=dict(min_axis_px=24.,min_width_px=5.,max_depth_ratio=1.15,
            min_inside=.98,max_covered=.02,min_axis_width_ratio=2.5,
            end_axis_share=.12,offset_radius_share=.65,endpoint_radius_share=.65,
            min_gap_px=3.,min_disconnected_share=.05,min_outside_share=.04)

def need(ok,msg):
    if not ok:raise ValueError(msg)
def digest(v):
    return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def scope(j):
    return {k:j[k] for k in ('id','actor','side','part','shot','i','drawn_i','state','disposition','geometry','expected','canvas','design','part_art')}
def calibration_template(j):
    """Candidate to review outside this module. Not an approval token."""
    return dict(format=CAL,version=VERSION,scope_sha256=digest(scope(j)),kind='simple-segment-capsule-registration',limits=LIMITS.copy())
def authorized(j,calibration,verified_calibration_sha256):
    if calibration is None and verified_calibration_sha256 is None:return False
    need(calibration==calibration_template(j),'stale or altered exact geometry calibration')
    need(verified_calibration_sha256==digest(calibration),'calibration missing independently verified exact digest')
    # The caller must derive the digest only from an independently registered,
    # source/part-specific current approval. A hash supplied by the painter is
    # not authorization. No such production reviewer gate is built here.
    return True
def metric(v):
    return round(float(v),6)
def item(rule,status,why,**more):
    return dict(rule=rule,verdict=status,observed=why,**more)
def valid_alpha(j,a):
    w,h=j['canvas'];need(type(w) is int and type(h) is int and 1<=w<=3840 and 1<=h<=2160,'invalid bounded canvas')
    need(isinstance(a,np.ndarray) and a.dtype==np.uint8 and a.shape==(h,w),'expected exact decoded alpha plane uint8')
    return w,h
def geom(j):
    g=j['geometry']
    if g is None or g.get('out') or g.get('unknown'):return None
    need(set(g)=={'p','w','z'},'unsupported part projection geometry')
    P=np.asarray(g['p'],float);z=np.asarray(g['z'],float);w=g['w']
    need(P.shape==(2,2) and np.isfinite(P).all() and np.max(np.abs(P))<1e6 and z.shape==(2,) and np.isfinite(z).all() and np.all(z>.05) and type(w) in (int,float) and math.isfinite(w) and 0<w<1e6,'invalid geometry endpoints/depth/width')
    L=float(np.linalg.norm(P[1]-P[0]));u=(P[1]-P[0])/max(L,1e-12);return P,z,float(w)/2,L,u
def clear_scope(j,g):
    P,z,r,L,u=g;w,h=j['canvas'];e=j.get('expected') or {};p=j['part'].lower()
    # Actual compact defined geometry only; no calibrated shape claim for hair,
    # cloth, loose garments, hands/facial silhouette or prop occlusion.
    reason=[]
    if j['state']!='visible' or e.get('state')!=j['state']:reason.append('not fully visible')
    if not all(type(e.get(k)) in (int,float) and 0<=e[k]<=1 for k in ('inside','covered')):reason.append('missing exact coverage')
    elif e['inside']<LIMITS['min_inside'] or e['covered']>LIMITS['max_covered'] or e.get('occluded_by'):reason.append('clipped/occluded guide')
    if z.max()/z.min()>LIMITS['max_depth_ratio']:reason.append('strong depth foreshortening')
    depth=e.get('depth')
    if not isinstance(depth,list) or len(depth)!=2 or not np.allclose(sorted(z),depth,rtol=0,atol=1e-4):reason.append('depth interval inconsistent or absent')
    if L<LIMITS['min_axis_px'] or 2*r<LIMITS['min_width_px'] or L/(2*r)<LIMITS['min_axis_width_ratio']:reason.append('unresolved or end-on silhouette')
    margin=r+LIMITS['min_gap_px']
    if np.any(P.min(0)<margin) or np.any(P.max(0)>np.array([w-1,h-1])-margin):reason.append('near viewport boundary')
    if any(x in p for x in ('hair','cloth','robe','costume','fabric','cape','skirt','hand','face','head','eye','jaw','prop','sleeve','shoe')):reason.append('non-simple part silhouette')
    return reason
def pixels(mask):
    y,x=np.nonzero(mask);return np.column_stack((x+.5,y+.5))
def point_metrics(Q,P,u,L):
    d=Q-P[0];along=d@u;perp=d@np.array([-u[1],u[0]])
    t=np.clip(along,0,L);dist=np.linalg.norm(d-t[:,None]*u,axis=1)
    return along,perp,dist
def measure(j,alpha,calibration=None,verified_calibration_sha256=None):
    w,h=valid_alpha(j,alpha);cal=authorized(j,calibration,verified_calibration_sha256)
    full=alpha>0;strong=alpha>=128;n=int(full.sum());s=int(strong.sum());metrics=dict(alpha_sha256=hashlib.sha256(np.ascontiguousarray(alpha)).hexdigest(),paint_pixels=n,strong_pixels=s,calibration_sha256=verified_calibration_sha256)
    F=[]
    if j['disposition']=='TRANSPARENT_ONLY':
        F.append(item('CGQ-01','FAIL' if n else 'PASS','absent/out part contains paint' if n else 'exact transparent absent/out part'))
        return dict(version=VERSION,scope_sha256=digest(scope(j)),metrics=metrics,findings=F)
    if not n:
        F.append(item('CGQ-01','FAIL' if j['state'] in ('visible','partial') else 'NEEDS REVIEW','expected visible/partial part has no paint' if j['state'] in ('visible','partial') else 'occluded/unknown transparency does not prove visibility or ownership'))
        return dict(version=VERSION,scope_sha256=digest(scope(j)),metrics=metrics,findings=F)
    if n>1_000_000:
        F.append(item('CGQ-02','NEEDS REVIEW','paint exceeds bounded million-pixel quantitative comparison; independently inspect entire layer'))
        return dict(version=VERSION,scope_sha256=digest(scope(j)),metrics=metrics,findings=F)
    g=geom(j)
    if g is None or g[3]<1e-6:
        F.append(item('CGQ-02','NEEDS REVIEW','no resolved axial projection; no quantitative shape judgment'))
        return dict(version=VERSION,scope_sha256=digest(scope(j)),metrics=metrics,findings=F)
    P,z,r,L,u=g;reasons=clear_scope(j,g);strict=cal and not reasons
    metrics.update(projected_axis_px=metric(L),projected_width_px=metric(2*r),depth_m=list(map(metric,z)),calibrated_scope=strict,scope_limitations=reasons)
    # Full support, not just >128: anti-aliased art near connector remains
    # actual evidence. Half-pixel tolerance handles stamp convention.
    Q=pixels(full);_,_,D=point_metrics(Q,P,u,L)
    if not np.any(D<=r+1.5) and j['state'] in ('visible','partial'):
        F.append(item('CGQ-01','FAIL','all decoded paint is detached from independent projected capsule'))
        return dict(version=VERSION,scope_sha256=digest(scope(j)),metrics=metrics,findings=F)
    if s<max(4,math.ceil(.02*max(1,n))):
        F.append(item('CGQ-02','NEEDS REVIEW','too little strong alpha for stable extent/connectivity measurement'))
        return dict(version=VERSION,scope_sha256=digest(scope(j)),metrics=metrics,findings=F)
    Q=pixels(strong);t,p,d=point_metrics(Q,P,u,L)
    lo,hi=np.quantile(t,[.01,.99]);perp=float(np.median(p));dist=[float(np.min(np.linalg.norm(Q-q,axis=1))) for q in P]
    outside=float(np.mean(d>r+max(2.,.2*r)));endtol=max(LIMITS['min_gap_px'],LIMITS['end_axis_share']*L,.4*r)
    endgap=max(LIMITS['min_gap_px'],LIMITS['endpoint_radius_share']*r)
    x,y=Q.T;bounds=[float(x.min()),float(y.min()),float(x.max()),float(y.max())]
    num,lab,st,cen=cv2.connectedComponentsWithStats(strong.astype(np.uint8),connectivity=8)
    sizes=sorted((int(v) for v in st[1:,cv2.CC_STAT_AREA]),reverse=True)
    extra=sum(v for v in sizes[1:] if v>=max(4,math.ceil(s*LIMITS['min_disconnected_share'])))
    endpoint_overlap=[]
    for q in P: endpoint_overlap.append(int(np.count_nonzero(np.linalg.norm(Q-q,axis=1)<=max(2.,.5*r))))
    metrics.update(axial_quantile_px=[metric(lo),metric(hi)],axis_excess_px=[metric(max(0,-r-lo)),metric(max(0,hi-L-r))],median_cross_offset_px=metric(perp),endpoint_nearest_px=list(map(metric,dist)),endpoint_core_pixels=endpoint_overlap,outside_capsule_share=metric(outside),component_sizes=sizes,major_detached_share=metric(extra/s),strong_bounds_px=list(map(metric,bounds)))
    def check(rule,bad,why):
        F.append(item(rule,'FAIL' if strict and bad else 'NEEDS REVIEW',why if bad else 'no gross anomaly under proxy measure; independent art review still required',triggered=bool(bad),calibrated_scope=strict))
    check('CGQ-03',(max(-r-lo,hi-L-r)>endtol and outside>=LIMITS['min_outside_share']) or (lo>r+endtol or hi<L-r-endtol),'axial extent exceeds/shortens independent endpoint bounds')
    check('CGQ-04',abs(perp)>max(2.,LIMITS['offset_radius_share']*r),'systematic cross-axis offset from projected part')
    check('CGQ-05',max(dist)>endgap,'strong silhouette separated from expected endpoint / joint connector')
    check('CGQ-06',extra/s>=LIMITS['min_disconnected_share'],'significant disconnected strong-alpha component (possible detached part)')
    check('CGQ-07',outside>=.25 and (x.min()<1 or y.min()<1 or x.max()>w-1 or y.max()>h-1),'significant silhouette outside guide reaches viewport edge')
    return dict(version=VERSION,scope_sha256=digest(scope(j)),metrics=metrics,findings=F)

def joint_pair(j,a,k,b,*,calibration_a=None,verified_a=None,calibration_b=None,verified_b=None):
    """Shared projected connector gap only. Caller must independently establish
    the actual common native joint ownership (not coincident screen points).
    Both exact scopes and their registered joint identity are separate review.
    No assembled pixel/pose approval is issued.
    """
    valid_alpha(j,a);valid_alpha(k,b)
    need(j['actor']==k['actor'] and j['shot']==k['shot'] and j['i']==k['i'] and j['drawn_i']==k['drawn_i'] and j['canvas']==k['canvas'] and j['part']!=k['part'],'pair scope differs')
    g,h=geom(j),geom(k)
    if g is None or h is None:return item('CGQ-08','NEEDS REVIEW','unresolved connector projection')
    P,z,r,L,u=g;Q,zz,R,M,v=h
    candidates=[(i,l) for i,p in enumerate(P) for l,q in enumerate(Q) if np.linalg.norm(p-q)<1e-5 and abs(z[i]-zz[l])<1e-5]
    if len(candidates)!=1:return item('CGQ-08','NEEDS REVIEW','no unique shared projected endpoint/depth')
    i,l=candidates[0];q=P[i];rad=max(r,R)*2+3
    if np.count_nonzero(a>=128)>1_000_000 or np.count_nonzero(b>=128)>1_000_000:return item('CGQ-08','NEEDS REVIEW','connector input exceeds bounded pixel budget')
    A=pixels(a>=128);B=pixels(b>=128)
    A=A[np.linalg.norm(A-q,axis=1)<=rad];B=B[np.linalg.norm(B-q,axis=1)<=rad]
    if not len(A) or not len(B):return item('CGQ-08','NEEDS REVIEW','one local connector has insufficient strong alpha support')
    # Bounded local pixel distance transform rather than quadratic pairs.
    x0,y0=np.floor(np.minimum(A.min(0),B.min(0))).astype(int);x1,y1=np.ceil(np.maximum(A.max(0),B.max(0))).astype(int)
    if (x1-x0+1)*(y1-y0+1)>1_000_000:return item('CGQ-08','NEEDS REVIEW','connector comparison too broad')
    A=np.floor(A).astype(int)-[x0,y0];B=np.floor(B).astype(int)-[x0,y0]
    mask=np.ones((y1-y0+1,x1-x0+1),np.uint8);mask[B[:,1],B[:,0]]=0
    gap=float(cv2.distanceTransform(mask,cv2.DIST_L2,cv2.DIST_MASK_PRECISE)[A[:,1],A[:,0]].min())
    cal=authorized(j,calibration_a,verified_a) and authorized(k,calibration_b,verified_b) and not clear_scope(j,g) and not clear_scope(k,h)
    # Even two calibrated separate parts do not authorize declaring a seam
    # failure without registered common joint identity; keep pair REVIEW.
    bad=gap>max(3.,.35*min(r,R))
    return item('CGQ-08','NEEDS REVIEW','possible disconnected joint/seam' if bad else 'no gross local gap; true join ordering/ownership needs separate review',gap_px=metric(gap),triggered=bool(bad),both_individual_calibrated=bool(cal),endpoint_px=list(map(metric,q)),endpoint_depth_m=metric(z[i]))
