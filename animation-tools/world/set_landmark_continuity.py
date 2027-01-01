"""Source-linked, independently measured persistent set/prop feature anchors.

Expected positions come from registered world-space surface-local anchors and
the exact camera, never a candidate raster. This detects painted features
slipping within an otherwise correct per-surface mask. It is a geometric
correspondence test, not source identity, physical or final compositing proof.
"""
import math,hashlib
import numpy as np
from world import background_plan as B,source_proof as SP
from finish import production_cels as PC
RULES='set-landmark-continuity-1'
TOLERANCE_PX=2.0
PATCH_RADIUS=1
need=PC.need;wait=PC.wait
def claims_for(layout,proof,anchor,i):
    n=[j for j,a in enumerate(layout['anchors']) if a['id']==anchor['id']]
    need(len(n)==1,'foreign persistent anchor identity')
    out=[]
    for k in ('id','surface','local'):
        path=f'/anchors/{n[0]}/{k}';v=proof['claims'].get(path)
        wait(v is not None,'independent persistent landmark source claim missing '+path)
        need(v['scope'][0]<=i<=v['scope'][1] and v['value_sha256']==SP.digest(anchor[k]),'stale or foreign exact landmark source claim')
        e=v['evidence'];out.append(dict(path=path,relation=v['relation'],value_sha256=v['value_sha256'],source=e['artifact'],unit=e['unit']))
    return out
def expected(L,layout,proof,shot,i,objects,*,role):
    """Same immutable local anchor across all cameras/rates, including hidden
    and offscreen anchors. Background source plate excludes props/actors;
    prop isolated source ignores other occupants. Never infer final occlusion."""
    loc=L.shotloc[shot]['location'];cam=L.cams[shot][i];g=L.geometry(loc,i);obj=set(objects)
    need(role in ('background','prop') and obj<=set(L.roles) and all(L.roles[k]['location']==loc and (L.roles[k]['role']=='prop')==(role=='prop') for k in obj) and (role!='prop' or len(obj)==1),'foreign landmark role/location')
    rows=[];surfaces={k:v for k,v in g.items() if v['object'] in obj}
    for aid,a in sorted(L.anchors.items()):
        if a['surface'] not in surfaces:continue
        s=surfaces[a['surface']];pt=s['R']@np.array(a['local'],float)+s['p'];projection=B.project(cam,pt)
        status='BEHIND_CAMERA';pixel=None;depth=None
        if projection is not None:
            x,y,z=projection;pixel=B.pointlist([x,y]);depth=round(z,9)
            if not (0<=x<L.w and 0<=y<L.h):status='OUT_OF_FRAME'
            else:
                hits=B.hits(cam,x,y,surfaces)
                if B.depth_tie(hits):status='AMBIGUOUS'
                elif not hits:status='AMBIGUOUS'
                elif hits[0][1]!=a['surface'] or abs(hits[0][0]-z)>1e-6:status='OCCLUDED'
                elif x<PATCH_RADIUS or y<PATCH_RADIUS or x>=L.w-PATCH_RADIUS or y>=L.h-PATCH_RADIUS:status='EDGE_UNMEASURABLE'
                else:status='VISIBLE'
        rows.append(dict(id=aid,object=s['object'],surface=a['surface'],location=loc,local=list(a['local']),world=B.pointlist(pt),pixel=pixel,depth_m=depth,status=status,claims=claims_for(layout,proof,a,i)))
    return rows

def patch_bounds(pixel,size):
    need(type(pixel) is list and len(pixel)==2 and all(type(x) in (float,int) and math.isfinite(x) for x in pixel),'nonfinite independently measured anchor pixel')
    x,y=map(math.floor,pixel);w,h=size;r=PATCH_RADIUS
    need(r<=x<w-r and r<=y<h-r,'independent landmark patch outside canvas')
    return x-r,y-r,x+r+1,y+r+1

def check(guide,observations,visible_surfaces=None):
    """Metadata-only exact scope and projection correspondence. An independent
    signed reviewer supplies actual visual feature identity/position and patch
    hash; never auto-generate measurements from the expected location."""
    want=guide.get('landmark_checks');wait(isinstance(want,list),'source work order lacks exact persistent landmark expectations')
    wait(type(observations) is list,'independent set/prop landmark observations missing')
    by={r.get('id'):r for r in observations};exp={r['id']:r for r in want}
    need(len(exp)==len(want) and len(by)==len(observations) and set(by)==set(exp),'omitted, duplicate or foreign landmark observations')
    measured={};unresolved=[]
    for k,e in exp.items():
        r=by[k];need(type(r) is dict and set(r)=={'id','object','surface','status','pixel','patch_sha256','claims_sha256'},'wrong independently observed landmark fields')
        need(r['object']==e['object'] and r['surface']==e['surface'] and r['claims_sha256']==SP.digest(e['claims']),'foreign/stale persistent surface feature identity')
        if e['status']=='VISIBLE':
            if r['status']=='UNKNOWN':
                need(r['pixel'] is None and r['patch_sha256'] is None,'unknown landmark cannot claim paint');unresolved.append(k);continue
            need(r['status']=='OBSERVED_MATCH' and PC.hx(r['patch_sha256']),'visible source landmark observation absent or contradicted')
            box=patch_bounds(r['pixel'],guide['canvas']);delta=math.dist(r['pixel'],e['pixel'])
            need(delta<=TOLERANCE_PX,'independently measured set/prop landmark differs from projected world position')
            measured[k]=dict(object=e['object'],surface=e['surface'],pixel=r['pixel'],projected=e['pixel'],residual_px=delta,patch=box,patch_sha256=r['patch_sha256'])
        elif e['status'] in ('AMBIGUOUS','EDGE_UNMEASURABLE'):
            need(r['status']=='UNKNOWN' and r['pixel'] is None and r['patch_sha256'] is None,'ambiguous landmark must not claim visual measurement');unresolved.append(k)
        else:
            need(e['status'] in ('BEHIND_CAMERA','OUT_OF_FRAME','OCCLUDED') and r['status']=='NOT_VISIBLE' and r['pixel'] is None and r['patch_sha256'] is None,'hidden/offscreen landmark cannot claim observed pixel')
    if visible_surfaces is not None:
        # Actual isolated surface ownership is checked by existing EAR visual
        # gate. Every visible object needs at least one observed feature;
        # a featureless/unobserved object stays explicitly held, not approved
        # merely by correct alpha or surface material hash.
        needed={r['object'] for r in guide['surfaces'] if r['id'] in visible_surfaces}
        unresolved.extend(sorted(needed-{r['object'] for r in measured.values()}))
    wait(not unresolved,'independent persistent landmark visibility/source correspondence unresolved '+str(unresolved[:8]))
    return measured

def verify_patch_hash(sha,raw):
    need(type(raw) is bytes and len(raw)==(2*PATCH_RADIUS+1)**2*4 and PC.hx(sha) and hashlib.sha256(raw).hexdigest()==sha,'independent observed landmark patch differs from exact actual artwork')

def verify_pixels(guide,observations,rgba,visible_surfaces,labels,surface_ids):
    measured=check(guide,observations,visible_surfaces)
    for row in measured.values():
        px,py=map(math.floor,row['pixel']);need(row['surface'] in surface_ids and labels[py,px]==surface_ids.index(row['surface']),'independently measured landmark lies outside its observed surface')
        x,y,x2,y2=row['patch'];patch=np.ascontiguousarray(rgba[y:y2,x:x2])
        need(patch.shape==(2*PATCH_RADIUS+1,2*PATCH_RADIUS+1,4),'invalid actual landmark patch shape')
        verify_patch_hash(row['patch_sha256'],patch.tobytes())
    return measured

def sequence_summary(rows):
    """Actual independent landmark displacement across all native export uses,
    not a same-pixel/camera hold. Offscreen intervals retain identity and
    compare reappearance to the last separately observed view.
    """
    anchor_identity={};latest={};rate_stats={};seen=set();witness=hashlib.sha256();count=0
    for use,expected_rows,measured in sorted(rows,key=lambda x:(int(x[0]['rate']),x[0]['i'])):
        r=use['rate'];i=use['i'];shot=use['shot'];key=(r,i)
        need(key not in seen,'duplicate native set continuity use');seen.add(key)
        st=rate_stats.setdefault(r,dict(uses=0,visible=0,unobserved=0,pairs=0,cross_cut_pairs=0,reappearance_pairs=0,max_displacement_residual_px=0.,worst=None));st['uses']+=1
        by={a['id']:a for a in expected_rows};need(len(by)==len(expected_rows) and set(measured)<=set(by),'foreign duplicate sequence landmark')
        count+=len(by);wait(count<=2_000_000,'set landmark continuity metadata budget exceeded')
        witness.update(SP.digest(dict(use=use,expected=expected_rows,measured=measured)).encode())
        for aid,e in by.items():
            ident={k:e[k] for k in ('object','surface','location','local','claims')}
            need(anchor_identity.setdefault(aid,ident)==ident,'persistent set feature changes identity or local geometry across cuts')
            if aid not in measured:st['unobserved']+=1;continue
            q=measured[aid];need(q['object']==e['object'] and q['surface']==e['surface'] and q['projected']==e['pixel'] and e['status']=='VISIBLE','foreign measured persistent landmark projection')
            st['visible']+=1;k=(r,aid);old=latest.get(k)
            if old:
                a,prior=old
                obs=np.asarray(q['pixel'])-np.asarray(prior['pixel']);pred=np.asarray(q['projected'])-np.asarray(prior['projected'])
                residual=float(np.linalg.norm(obs-pred));need(residual<=2*TOLERANCE_PX+1e-8,'observed set landmark displacement contradicts persistent camera/world projection')
                st['pairs']+=1;st['cross_cut_pairs']+=int(a['shot']!=shot);st['reappearance_pairs']+=int(a['ordinal']+1<st['uses'])
                if st['worst'] is None or residual>st['max_displacement_residual_px']:
                    st['max_displacement_residual_px']=residual;st['worst']=dict(anchor=aid,from_shot=a['shot'],from_i=a['i'],to_shot=shot,to_i=i,observed_delta_px=B.pointlist(obs),projected_delta_px=B.pointlist(pred))
            latest[k]=(dict(shot=shot,i=i,ordinal=st['uses']),q)
    return dict(format=RULES,rates=rate_stats,identity_count=len(anchor_identity),source_scope_sha256=witness.hexdigest(),authority='INDEPENDENT_SOURCE_LANDMARK_CORRESPONDENCE_NOT_FINAL_COMPOSITE')
