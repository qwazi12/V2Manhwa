"""Independent pixel-only controlled silhouette triage. Not an anatomy model.
No fixtures, expected labels, masks, renderer transforms, or coordinates are read.
Input is decoded final 8-bit BGR or PNG filename. Returned observations are review leads.
"""
import cv2
import numpy as np
VERSION='pixel-silhouette-observer-0.2'
def runs(a):
    x=np.flatnonzero(np.diff(np.r_[False,a,False].astype(int)))
    return [(int(s),int(e)) for s,e in zip(x[::2],x[1::2])]
def observe(img):
    if not isinstance(img,np.ndarray) or img.dtype!=np.uint8 or img.ndim!=3 or img.shape[2]!=3 or min(img.shape[:2])<16:
        raise ValueError('diagnostics require final decoded 8-bit BGR pixels, minimum 16x16')
    h,w=img.shape[:2]
    a=img.astype(np.float32)
    border=np.concatenate([a[:4].reshape(-1,3),a[-4:].reshape(-1,3),a[:,:4].reshape(-1,3),a[:,-4:].reshape(-1,3)])
    bg=np.median(border,axis=0); bd=np.linalg.norm(border-bg,axis=1)
    p95=float(np.percentile(bd,95))
    out={'method':VERSION,'shape':[h,w],'background_estimate_bgr':bg.tolist(),'border_distance_p95':round(p95,2),'observations':[]}
    def finish(status, reason):
        out.update(triage=status,reason=reason,review_required=True,approval=False)
        return out
    if p95>24: return finish('UNCERTAIN','background border is not sufficiently uniform; foreground segmentation untrusted')
    dist=np.linalg.norm(a-bg,axis=2)
    threshold=max(28,min(50,p95*2+8))
    m=(dist>threshold).astype(np.uint8)
    n,l,stats,_=cv2.connectedComponentsWithStats(m,8)
    ids=[i for i in range(1,n) if stats[i,cv2.CC_STAT_AREA]>=max(25,h*w*.001)]
    out['threshold']=round(threshold,2);out['components']=len(ids)
    if not ids:return finish('UNCERTAIN','no reliable foreground')
    ids.sort(key=lambda i:stats[i,cv2.CC_STAT_AREA],reverse=True)
    x,y,bw,bh,area=map(int,stats[ids[0]])
    out['largest_bbox']=[x,y,bw,bh];out['largest_area']=area
    if area<h*w*.045 or bh<h*.35:return finish('UNCERTAIN','foreground too small for the controlled silhouette task')
    if x<=3 or y<=3 or x+bw>=w-3 or y+bh>=h-3:return finish('UNCERTAIN','foreground meets frame edge; external occlusion/crop not disambiguated')
    if len(ids)>1:
        dt=cv2.distanceTransform((l!=ids[0]).astype(np.uint8),cv2.DIST_L2,cv2.DIST_MASK_PRECISE)
        out['observations'].append({'type':'separate_foreground_component','component_bboxes':[stats[i,:4].astype(int).tolist() for i in ids[1:]],'area_px':[int(stats[i,cv2.CC_STAT_AREA]) for i in ids[1:]],'nearest_component_pixel_center_distance':[round(float(dt[l==i].min()),3) for i in ids[1:]]})
        return finish('FLAG','detached component or separate object; not proof of an anatomical gap')
    body=(l[y:y+bh,x:x+bw]==ids[0])
    # holes are only visual topological observations
    bg2=np.pad((~body).astype(np.uint8),1,constant_values=1)
    nn,ll,ss,_=cv2.connectedComponentsWithStats(bg2,8)
    holes=[int(ss[i,cv2.CC_STAT_AREA]) for i in range(1,nn) if i!=ll[0,0] and ss[i,cv2.CC_STAT_AREA]>bh*bh*.002]
    out['enclosed_holes_px']=holes
    # Only a controlled isolated upright front/T-pose silhouette. Head-band center
    # and distal protrusion runs inferred from image bounds, no expected guide.
    top=body[:max(2,int(bh*.17))]
    yy,xx=np.nonzero(top)
    if not len(xx):return finish('UNCERTAIN','head-band estimate unavailable')
    cx=float(np.median(xx));out['head_band_center_x_px']=round(cx+x,1)
    if abs(cx-bw/2)>bw*.38:return finish('UNCERTAIN','silhouette not consistent with upright centered model')
    # count distinct horizontal protrusions on each side of head center
    arm_lo,arm_hi=int(bh*.21),int(bh*.68)
    arm=body[arm_lo:arm_hi]
    L=max(0,int(cx-bh*.20));R=min(bw,int(cx+bh*.20))
    left=arm[:,:L].any(axis=1) if L>0 else np.zeros(len(arm),bool)
    right=arm[:,R:].any(axis=1) if R<bw else np.zeros(len(arm),bool)
    left_runs=[r for r in runs(left) if r[1]-r[0]>=max(3,bh*.025)]
    right_runs=[r for r in runs(right) if r[1]-r[0]>=max(3,bh*.025)]
    # bottom band counts vertical leg ends robustly across several rows
    bottom=body[int(bh*.86):int(bh*.96)]
    foot_runs=[r for r in runs(bottom.mean(axis=0)>.35) if r[1]-r[0]>=max(3,bh*.025)]
    out['protrusions']={'left':left_runs,'right':right_runs,'bottom':foot_runs}
    if holes:return finish('FLAG','enclosed silhouette hole; could be intentional negative space')
    if (len(left_runs),len(right_runs),len(foot_runs))!=(1,1,2):
        out['observations'].append({'type':'silhouette_branch_count_outlier','counts':[len(left_runs),len(right_runs),len(foot_runs)]})
        return finish('FLAG','visible silhouette differs from isolated upright-spread control; pose/occlusion can explain it')
    return finish('CONTROL_MATCH','pixel silhouette matches limited control; anatomy, contacts, identity and internal seams remain unverified')
