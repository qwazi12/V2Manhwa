"""Independent whole-prop amodal/depth/contact proof family.

Evaluator receives anonymous actual flattened frame and current independently
authorized original source *views*, never prop RGBA, renderer alpha, ledger
labels, expected mask or target contact coordinates. A production observer
must be separately tested/enrolled; no enrollment or mock is production.
Visual contact is not measurement of force.
"""
import json,os,platform,signal,subprocess,sys,tempfile,time
from collections import Counter
from pathlib import Path
from types import MappingProxyType,SimpleNamespace as NS
import numpy as np
from finish import production_cels as PC,production_cel_worker as CW
from render import ordinary_prop_proof as PP,ordinary_prop_runtime as RT,ordinary_prop_readback as VIS,prop_raster_requests as PR,prop_render_work as PW,environment_visual as EV,raster_provenance as RPV,proof_on_record as RP
from world import environment_art_returns as EAR,prop_continuity as CONT,background_plan as BG,native_prop_contact_force as NF
from motion import preview_visual as PV,worker as W
from studio import media_authority as MA,semantic_witness as SW,source_review_identity as SRI
from assets import historical_character_archive as HA
import observer as OB
WORKER='render/ordinary_prop_amodal.py'
JOB='ordinary-prop-amodal-job';CAP='ordinary-prop-amodal-capability';ACQ='ordinary-prop-amodal-acquisition';PROOF='ordinary-prop-amodal-proof';ALL='ordinary-prop-amodal-complete'
RULES='ordinary-prop-amodal-3';MODES=(JOB,ACQ,PROOF,ALL);ANSWER='independent-prop-amodal-answer-1'
REVIEW='ordinary-prop-amodal-review';REVIEW_RULE=REVIEW+'-1';CAP_REVIEW='ordinary-prop-amodal-capability-review';CAP_REVIEW_RULE=CAP_REVIEW+'-1'
CAPS=('amodal-silhouette','hidden-pixel-association','metric-depth','visible-contact','whole-hand-finger-identity','independent-source-view')
ENROLLED=MappingProxyType({});LIVE={}
MAX_PIXELS=250000;MAX_PACKET=32*1024*1024
need=PC.need;wait=PC.wait;same=PC.same

def declaration(mode,id,clock=None,logical=None):
    need(mode in MODES and PC.AD.ident(id),'invalid prop evidence role')
    out=dict(id=id,kind=mode,path=id+'/'+mode+'.json')
    if mode!=ALL:
        need(type(clock) is dict and set(clock)=={'rate','n','i','shot'} and clock['rate'] in ('24','48','60') and type(clock['n']) is type(clock['i']) is int and clock['n']>=0 and clock['i']==clock['n']*(240//int(clock['rate'])) and isinstance(clock['shot'],str) and clock['shot'] and isinstance(logical,str) and logical.startswith('prop.'),'invalid exact prop evidence clock')
        out.update(fps=int(clock['rate']),shot=clock['shot'],frames=[clock['i'],clock['i']+1],frame=clock['n'],logical=logical)
    return out

def clock_of(o):
    return dict(rate=str(o['fps']),n=o['frame'],i=o['frames'][0],shot=o['shot'])

def declared(c,id,mode):
    o=HA.require_read_scope(c.m,c.project,id,WORKER,mode)
    need(o==declaration(mode,id,None if mode==ALL else clock_of(o),o.get('logical')),'foreign exact private prop evidence declaration')
    return o

def runs(r,canvas):
    return PV.runs_valid(r,canvas[0]*canvas[1])
def inds(r,N):
    a=np.zeros(N,bool)
    for i,n in r:a[i:i+n]=True
    return a

def source_views(source_refs,source):
    """Only original independently authorized source image, not a downstream
    full-canvas prop source (it is copied by the ordinary renderer)."""
    out=[p for p in source_refs if p['kind']=='panel']
    wait(out,'no separately authorized original visual source view; authored text/derived prop raster cannot supply amodal measurement')
    need(len({p['id'] for p in out})==len(out) and all(p['id']!=source['id'] and p['sha256']!=source['sha256'] and PC.hx(p['sha256']) for p in out),'source view aliases rendered prop or duplicate')
    return sorted(out,key=lambda p:p['id'])

def packet_shape(job,ans):
    PC.keys(ans,'format canvas logical material source_views prop_visible prop_amodal hidden_state depth contact pixel_samples','independent evaluator answer')
    need(ans['format']==ANSWER and ans['canvas']==job['canvas'] and ans['logical']==job['logical'] and ans['material']==job['material'] and ans['source_views']==job['allowed_inputs']['source_views'],'foreign prop identity/material/independent source views')
    r=ans['prop_amodal'];v=ans['prop_visible'];runs(r,job['canvas']);runs(v,job['canvas'])
    need(PV.area(r)>0 and PV.area(r)<=MAX_PIXELS and PV.area(PV.intersect(r,v))==PV.area(v),'invalid independent whole silhouette/visible subset')
    wait(ans['hidden_state'] in ('fully-resolved-independent','none-hidden'),'unresolved hidden prop silhouette')
    need((PV.area(r)>PV.area(v))==(ans['hidden_state']=='fully-resolved-independent'),'hidden-region classification contradicts actual independent masks')
    need(type(ans['depth']) is list and len(ans['depth'])==PV.area(r),'every amodal pixel needs independent metric depth, no sparse proxy')
    for z in ans['depth']:
        PC.keys(z,'pixel prop_m front','independent metric depth sample')
        need(type(z['pixel']) is int and type(z['prop_m']) in (float,int) and np.isfinite(z['prop_m']) and z['prop_m']>.05,'invalid independent prop metric depth')
        if z['front'] is not None:
            q=z['front'];PC.keys(q,'logical depth_m','independent occluder metric depth')
            need(isinstance(q['logical'],str) and type(q['depth_m']) in (float,int) and np.isfinite(q['depth_m']) and .05<q['depth_m']<z['prop_m'],'invalid independent foreground/hidden depth')
    c=ans['contact'];PC.keys(c,'mode actor side receiver state other_runs contact_pixels finger_states other_samples','independent actual prop support/grip')
    wait(c['state']=='OBSERVED','actual visible contact unknown')
    runs(c['other_runs'],job['canvas']);need(c['other_runs'] and type(c['contact_pixels']) is list and 1<=len(c['contact_pixels'])<=256 and len(set(c['contact_pixels']))==len(c['contact_pixels']) and all(type(x) is int and 0<=x<job['canvas'][0]*job['canvas'][1] for x in c['contact_pixels']),'independent actual contact mask/points missing')
    need(type(ans['pixel_samples']) is list and (bool(ans['pixel_samples'])==bool(PV.area(v))),'actual flattened visible color samples required; hidden cannot claim color')
    return ans

def verify(job,ans,expected,px):
    """Numeric independent comparison after acquisition; no renderer alpha.
    Source finite geometry is expected, raw evaluator mask is observed."""
    packet_shape(job,ans);w,h=job['canvas'];N=w*h
    need(isinstance(px,np.ndarray) and px.dtype==np.uint8 and px.shape==(h,w,3),'actual flattened BGR expected')
    am=inds(ans['prop_amodal'],N);vi=inds(ans['prop_visible'],N);want=expected['amodal'].reshape(-1);want_vis=expected['visible'].reshape(-1)
    need(want.dtype==want_vis.dtype==bool and len(want)==N==len(want_vis) and np.all(~want_vis|want),'invalid independently derived geometry/visible acquisition')
    wait(PV.iou(ans['prop_amodal'],PV.mask_runs(want.reshape(h,w)))>=.95 and PV.iou(ans['prop_visible'],PV.mask_runs(want_vis.reshape(h,w)))>=.95,'independent silhouette or visible region does not match current measured source')
    # Require exactly same current independently observed visible pixel roster,
    # not a hidden mask whose omission could be disguised by global IoU.
    need(np.array_equal(vi,want_vis),'independent visible association changed');wait(np.array_equal(am,want),'incomplete independently acquired whole source silhouette')
    pix=np.flatnonzero(am).tolist();need([z['pixel'] for z in ans['depth']]==pix,'missing/duplicate/reordered independent metric pixel roster')
    depths=expected['depth'].reshape(-1);front=expected['front']
    for z in ans['depth']:
        i=z['pixel'];wait(want[i] and np.isfinite(depths[i]) and abs(z['prop_m']-float(depths[i]))<=.005,'independent prop metric depth differs/unknown')
        if vi[i]:need(z['front'] is None,'visible prop pixel falsely occluded')
        else:
            q=z['front'];wait(q is not None and q['logical'] in front,'hidden pixel lacks independently allowed occluder')
            f=front[q['logical']];exact_depth=f.get('depth');wait(exact_depth is not None and f['mask'].reshape(-1)[i] and np.isfinite(exact_depth.reshape(-1)[i]) and abs(q['depth_m']-float(exact_depth.reshape(-1)[i]))<=.005 and f['near']-.005<=q['depth_m']<=f['far']+.005 and q['depth_m']<z['prop_m']-.005,'unresolved hidden pixel foreground region/depth')
    contact=ans['contact'];ec=expected['contact'];need(contact['mode']==ec['mode'] and contact['actor']==ec['actor'] and contact['side']==ec['side'] and contact['receiver']==ec['receiver'],'wrong owner actor/hand/receiver')
    other=inds(contact['other_runs'],N);need(not np.any(other&vi),'visible contact masks overlap impossibly')
    wait(np.all(~other|ec['mask'].reshape(-1)),'observed hand/support falls outside independently projected source region')
    if ec['mode']=='attached':
        wait(np.array_equal(other,ec['mask'].reshape(-1)),'independent complete current hand region differs from prior owner/side association')
    # Contact points must be within one pixel of BOTH independently observed
    # regions and the projected native contact neighborhood.
    def near(mask,i,r=1):
        y,x=divmod(i,w);return bool(np.any(mask.reshape(h,w)[max(y-r,0):min(y+r+1,h),max(x-r,0):min(x+r+1,w)]))
    wait(all(near(vi,i) and near(other,i) and near(ec['points'].reshape(-1),i,2) for i in contact['contact_pixels']),'actual projected hand/prop or support contact missing')
    if ec['mode']=='attached':
        fingers=contact['finger_states'];need(type(fingers) is dict and set(fingers)=={'thumb','index','middle','ring','little'},'missing whole-grip finger roster')
        want_fingers=ec.get('fingers');wait(type(want_fingers) is dict and set(want_fingers)==set(fingers),'separate exact independent actual whole-grip finger topology missing')
        tips=set();visible_fingers=0;tol=max(2.,.002*h)
        for name,r in fingers.items():
            PC.keys(r,'state joints','actual finger identity and articulation')
            wait(r['state'] in ('visible','independently-resolved-occluded'),'hidden grip/finger identity unresolved')
            j=r['joints'];g=want_fingers[name];need(type(j) is list and len(j)==len(g)==4 and all(type(i) is int and 0<=i<N for i in j),'missing actual per-finger joint landmarks')
            need(j[-1] not in tips,'duplicate actual fingertip identity');tips.add(j[-1])
            for k,z in zip(j,g):
                y,x=divmod(k,w);wait(np.hypot(x-z[0],y-z[1])<=tol,'actual finger landmark differs from same actor/side source projection')
                if r['state']=='visible':wait(near(other,k),'visible finger landmark outside actually observed hand')
                else:wait(vi[k] and depths[k]+.005<z[2],'hidden finger lacks independently observed foreground prop and expected depth')
            if r['state']=='visible':
                visible_fingers+=1
                for a,b in zip(j,j[1:]):
                    ay,ax=divmod(a,w);by,bx=divmod(b,w)
                    for t in np.linspace(0,1,max(abs(bx-ax),abs(by-ay))+1):
                        k=round(ay*(1-t)+by*t)*w+round(ax*(1-t)+bx*t)
                        wait(near(other,k),'detached actual independently observed finger segment')
        wait(visible_fingers>0,'all grip fingers hidden; independent actual grip topology remains unknown')
    else:need(contact['finger_states']=={},'rest support cannot claim hand/finger contact')
    contact_seen=set()
    need(type(contact['other_samples']) is list and contact['other_samples'],'actual independent contact-region color samples missing')
    for s in contact['other_samples']:
        PC.keys(s,'pixel rgb','actual independent contact-region color');i=s['pixel']
        need(type(i) is int and 0<=i<N and other[i] and i not in contact_seen and s['rgb']==[int(v) for v in px.reshape(N,3)[i][::-1]],'actual independent hand/support color differs')
        contact_seen.add(i)
    seen=set()
    for s in ans['pixel_samples']:
        PC.keys(s,'pixel rgb','actual observed flattened prop color')
        i=s['pixel'];need(type(i) is int and 0<=i<N and vi[i] and i not in seen and s['rgb']==[int(v) for v in px.reshape(N,3)[i][::-1]],'independent pixel color claim differs');seen.add(i)
    return dict(amodal_pixels=int(am.sum()),visible_pixels=int(vi.sum()),hidden_pixels=int((am&~vi).sum()),contact_pixels=contact['contact_pixels'],depth_samples=len(pix),force_authority=False,authority='INDEPENDENT_VISUAL_REGION_AND_CONTACT_NOT_FORCE')

def metadata(m,c,rec,selected,guards,o):
    by={}
    for i in selected:by.setdefault(rec[i][1]['kind'],[]).append(i)
    expected={'renderrequest',PR.KIND,PP.CANDIDATE,PP.PROOF,EAR.PROP_KIND}
    need(expected<=set(by)<=expected|{'panel'} and all(len(by[k])==1 for k in expected),'exact candidate/visible/source art/original source view roles required');wait(by.get('panel'),'no separately authorized original source view')
    PC.approved(c,m,[*selected,*guards]);qid,pid,cid,vid,aid=(by[k][0] for k in ('renderrequest',PR.KIND,PP.CANDIDATE,PP.PROOF,EAR.PROP_KIND))
    req=RPV.jd(rec,pid);D,rows=RT.read_current(c,m,rec,cid);v=VIS.replay(NS(m=m,project=c.project,root=c.root,id=vid,file=rec[vid][0]))
    need(v['candidate']==PC.pin(rec[cid][1]) and D['request']==PC.pin(rec[qid][1]) and D['prop_requests']==PC.pin(rec[pid][1]),'foreign current actual candidate or visible proof')
    clock=clock_of(o);f=[r for r in req['frames'] if r['clock']==clock];need(len(f)==1,'missing exact source prop frame')
    units=[u for u in f[0]['props'] if u['logical']==o['logical']];need(len(units)==1,'missing exact source prop unit');u=units[0];s=u['scope']
    need(s['source']==PC.pin(rec[aid][1]),'wrong current source prop view')
    art=EAR.native_prop_row(rec,aid,c,m);need(art['prop']['id']==s['prop'] and (art['use']['rate'],art['use']['frame'],art['use']['shot'],art['use']['i'])==(clock['rate'],clock['n'],clock['shot'],clock['i']),'same-view source not this exact prop use')
    refs=source_views(art['source_refs'],s['source']);need(set(by['panel'])=={p['id'] for p in refs} and all(p==PC.pin(rec[p['id']][1]) and p['id'] in m._upstream(aid) and not rec[p['id']][1].get('draft') for p in refs),'source panels not actual current selected authorized source ancestry')
    r=[x for x in rows if x['clock']['rate']==clock['rate'] and x['clock']['n']==clock['n'] and x['logical']==o['logical']];need(len(r)==1,'missing actual technical prop readback')
    vf=[x for x in v['frames'] if x['clock']['frame']==clock['n'] and x['clock']['fps']==[int(clock['rate']),1]]
    need(len(vf)==1,'missing actual independent visible frame');vr=[x for x in vf[0]['associated'] if x['logical']==o['logical']];need(len(vr)==1,'missing independently observed visible prop')
    fr=D['rates'][clock['rate']][clock['n']];need(vf[0]['image']['sha256']==fr['image_sha256'] and vf[0]['pixels_sha256']==fr['decoded_bgr_sha256'],'independent visible proof belongs to another actual frame')
    wi=req['inputs']['work']['id'];need(wi in m._upstream(pid),'foreign registered current native prop work');work=RPV.jd(rec,wi)
    r0=[z for z in work['rows'] if z['clock']==dict(rate=clock['rate'],frame=clock['n'],shot=clock['shot'],i=clock['i'],prop=s['prop'])];need(len(r0)==1,'missing exact source physical geometry')
    allowed=dict(candidate_frame=dict(sha256=fr['image_sha256'],decoded_bgr_sha256=fr['decoded_bgr_sha256']),source_views=refs,prop_identity=s['prop'],material=art['prop']['material'],world_vertices_m=r0[0]['world_vertices_m'],camera=s['camera'],canvas=s['canvas'])
    job=dict(format=RULES,kind=JOB,candidate=PC.pin(rec[cid][1]),visible=PC.pin(rec[vid][1]),request=PC.pin(rec[qid][1]),prop_requests=PC.pin(rec[pid][1]),source=PC.pin(rec[aid][1]),clock=clock,logical=o['logical'],canvas=s['canvas'],material=art['prop']['material'],scope_sha256=u['scope_sha256'],allowed_inputs=allowed,visibility_sha256=PC.digest(vr[0]),authority='BLIND_SOURCE_VIEW_AMODAL_JOB_NO_RENDERER_MASK',production_release=False)
    return job,dict(req=req,unit=u,work=work,row=r0[0],visible=vr[0],frame=fr,candidate=D,rec=rec,blind=vf[0]['observed']['parts'][0]['answer'],visible_observer=vf[0]['observed']['observer'])

def capsule_depth(camera,a,b,r,size):
    """Independent finite source capsule ray depth. AABB is not metric
    per-pixel occlusion; use actual segment+radius in native world metres."""
    w,h=size;M=np.asarray(camera,float);a,b=np.asarray(a,float),np.asarray(b,float)
    need(M.shape==(3,4) and a.shape==b.shape==(3,) and np.isfinite(M).all() and np.isfinite(a).all() and np.isfinite(b).all() and type(r) in (int,float) and np.isfinite(r) and r>0,'bad native source capsule')
    y,x=np.indices((h,w));uv=np.stack([x.ravel()+.5,y.ravel()+.5,np.ones(w*h)])
    D=np.linalg.solve(M[:,:3],uv).T;eye=np.linalg.solve(M[:,:3],-M[:,3]);ba=b-a;baba=float(ba@ba);roots=[]
    def quad(d,o,condition):
        qa=np.sum(d*d,axis=1);qb=2*(d@o);qc=float(o@o-r*r)
        disc=qb*qb-4*qa*qc
        for sign in (-1.,1.):
            with np.errstate(divide='ignore',invalid='ignore'):
                t=(-qb+sign*np.sqrt(np.maximum(0,disc)))/(2*qa)
            good=(qa>1e-15)&(disc>=0)&np.isfinite(t)&(t>.05)&condition(t)
            roots.append(np.where(good,t,np.inf))
    if baba>1e-15:
        o=eye-a;perp=D-(D@ba/baba)[:,None]*ba;op=o-(o@ba/baba)*ba
        def along(t):
            with np.errstate(invalid='ignore'):u=((o@ba)+t*(D@ba))/baba
            return (u>=0)&(u<=1)
        quad(perp,op,along)
    quad(D,eye-a,lambda t:np.ones(len(t),bool))
    if baba>1e-15:quad(D,eye-b,lambda t:np.ones(len(t),bool))
    return np.minimum.reduce(roots).reshape(h,w)

def observed_region(ob,canvas,mask,cls,side,*,rivals=(),whole=False):
    """Anonymous actual region association. A same-class/side rival actor
    covering >=75% of the same observation is plausible, even when the
    selected owner's source projection covers more. Role names and planned
    foreground/hidden flags do not independently identify the hand.
    No color or depth calibration is inferred to distinguish the rivals.
    """
    w,h=canvas;candidates=[]
    for z in ob:
        if z['part']==cls and z['side']==side:
            a=inds(z['runs'],w*h).reshape(h,w);area=int(a.sum())
            overlap=int(np.count_nonzero(a&mask))/max(area,1)
            if overlap>=.75:candidates.append((overlap,z['id'],a))
    candidates.sort(key=lambda v:v[:2],reverse=True)
    if not candidates or len(candidates)>1 and candidates[0][0]-candidates[1][0]<.15:return None
    a=candidates[0][2]
    if any(np.count_nonzero(a&g)/max(int(a.sum()),1)>=.75 for g in rivals):return None
    # A grip's independent whole hand may not be silently trimmed to a
    # convenient contact fragment. Where not entirely attributable, hold.
    if whole:return a if np.all(~a|mask) else None
    return a&mask

def expected_geometry(m,c,job,ctx):
    """Independent native finite ray planes, source held-part projection and
    actual prior anonymous region associations, not any renderer layer mask."""
    rec=ctx['rec'];work=ctx['work'];r=ctx['row'];u=ctx['unit'];s=u['scope'];clock=job['clock'];w,h=job['canvas'];q=RPV.jd(rec,job['request']['id'])
    F={k:RPV.jd(rec,q['inputs'][k]['id']) for k in PW.RQ.ROLES};M=F['movement'];L=RPV.jd(rec,work['inputs']['layout']['id'])
    R=BG.Layout(M,L,F['layerplan'],F['camera'],PW.MotionClock.from_motion(M),BG.export_rate(int(clock['rate'])),w,h)
    loc=R.shotloc[clock['shot']]['location'];geo=R.geometry(loc,clock['i']);own={k:v for k,v in geo.items() if v['role']=='prop' and v['object']==s['prop']}
    need(set(own)==set(s['faces']) and own,'foreign current prop closed faces')
    def ray(g):
        proxy=NS(w=w,h=h,cams=R.cams,shotloc=R.shotloc,locations={loc:{**R.locations[loc],'sky':None}},geometry=lambda *_:g)
        return EV.independent_depth(proxy,clock['shot'],clock['i'])
    D=ray(own);am=D['front']>=0;wait(am.any() and not np.any(D['tie']),'ambiguous independent projected prop geometry')
    vi=inds(ctx['visible']['runs'],w*h).reshape(h,w);wait(np.all(~vi|am),'actual independent visible prop outside current geometric shell')
    front={};ob=ctx['blind']['regions'];pic=F['layerplan'];layers={z['id']:z for z in pic['layers']}
    import rendered as RD
    plan=RD.Plan(pic,M,F['camera']);camera=np.asarray(s['camera'],float)
    # Exact current held actors, including potential rivals not themselves
    # ordered in front of the prop. Unknown competing geometry cannot be
    # treated as absence or excluded by a planned depth label.
    actor_rows={e['id']:e for e in r['order'] if e['kind']=='actor-part'}
    def actor_mask(lid):
        e=actor_rows[lid];actor=plan.actor[lid];J=M['samples'][e['drawn_i']]['actors'][actor]['joints'];g=plan.geometry(lid,camera,J)
        wait(not g.get('unknown'),'unknown competing source actor geometry')
        return np.zeros((h,w),bool) if g.get('out') else RD.stamp((h,w),g)
    def actor_rivals(lid,cls,side):
        return [actor_mask(k) for k in actor_rows if k in plan.parts and k!=lid and plan.parts[k].get('name',k)==cls and plan.parts[k].get('side','C')==side]
    def region(lid,mask,cls,side,*,actor=False,whole=False):
        return observed_region(ob,[w,h],mask,cls,side,rivals=actor_rivals(lid,cls,side) if actor else (),whole=whole)
    for e in r['order']:
        if e['relation']!='PROP_BEHIND' or e['bounds']['depth'] is None:continue
        lid=e['id'];mask=None;metric=None
        if e['kind']=='set-surface' and lid in geo:
            g=ray({lid:geo[lid]});metric=g['front_depth'];mask=region(lid,np.isfinite(metric),'set','C')
        elif e['kind']=='prop':
            oid=lid.removeprefix('prop.');g=ray({k:v for k,v in geo.items() if v['object']==oid});metric=g['front_depth'];mask=region(lid,np.isfinite(metric),'prop:'+oid,'C')
        elif e['kind']=='actor-part' and lid in plan.parts:
            actor=plan.actor[lid];J=M['samples'][e['drawn_i']]['actors'][actor]['joints'];g=plan.geometry(lid,camera,J)
            if not g.get('out') and not g.get('unknown'):
                p=plan.parts[lid];bone=p.get('bone',[]);wait(len(bone)==2,'source actor finite capsule absent');metric=capsule_depth(camera,J[bone[0]],J[bone[1]],p['width']/2,[w,h]);mask=region(lid,np.isfinite(metric),p.get('name',lid),p.get('side','C'),actor=True)
        if mask is not None:front[lid]=dict(mask=mask,depth=metric,near=e['bounds']['depth'][0],far=e['bounds']['depth'][1])
    V=np.asarray(r['world_vertices_m'],float);held=s['held_contact'];points=np.zeros((h,w),bool)
    def mark(v):
        a=np.asarray(v,float);xyz=camera@np.append(a,1);wait(np.isfinite(xyz).all() and xyz[2]>.05,'contact behind camera');xy=xyz[:2]/xyz[2];x,y=map(round,xy)
        if 0<=x<w and 0<=y<h:points[y,x]=True
    if held['mode']=='rest':
        static={k:(v['world'],v['normal']) for k,v in geo.items() if v['role']!='prop'};supports,penetrates=CONT.support(V,static);wait(len(supports)==1 and not penetrates,'finite rest support unknown or intersects receiver')
        sid=supports[0];g=ray({sid:geo[sid]});mask=region(sid,g['front']>=0,'set','C');wait(mask is not None,'independent actual support surface association unavailable')
        poly,n=static[sid];bottom=V[np.abs((V-poly[0])@n)<=CONT.EPS]
        for a in bottom:
            for b in bottom:
                for t in np.linspace(0,1,64):mark(a*(1-t)+b*t)
        contact=dict(mode='rest',actor=None,side=None,receiver=sid,mask=mask,points=points)
    else:
        actor=held['actor'];side=held['hand'][0];part=held['hand'];hits=[k for k,v in plan.parts.items() if plan.actor[k]==actor and v.get('side')==side and v.get('name') in ('hand',part)]
        wait(len(hits)==1 and held['hold'] is None,'exact current hand association/hold missing')
        lid=hits[0];J=M['samples'][held['held_drawn_i']]['actors'][actor]['joints'];g=plan.geometry(lid,camera,J);wait(not g.get('out') and not g.get('unknown'),'actual hand source projection unavailable')
        mask=region(lid,RD.stamp((h,w),g),plan.parts[lid].get('name',lid),side,actor=True,whole=True);wait(mask is not None,'independently observed actual hand region unavailable')
        mark(J[held['wrist']]);finger={}
        from character.skeleton import FINGERS
        for name in FINGERS:
            f=[]
            for x in range(1,5):
                j=side+name+str(x);wait(j in J,'exact current source finger rig unavailable')
                z=camera@np.append(np.array(J[j],float),1);wait(np.isfinite(z).all() and z[2]>.05,'finger projection outside camera')
                f.append([float(z[0]/z[2]),float(z[1]/z[2]),float(z[2])])
            finger[name]=f
        contact=dict(mode='attached',actor=actor,side=side,receiver=None,mask=mask,points=points,fingers=finger)
    wait(points.any(),'actual finite contact neighborhood offscreen')
    return dict(amodal=am,visible=vi,depth=D['front_depth'],front=front,contact=contact)

def capability(doc):
    PC.keys(doc,'format name version code interpreter sandbox_sha256 host tested_sha256 protocol capabilities resources','independent prop amodal capability')
    need(doc['format']==RULES and doc['protocol']==ANSWER and doc['capabilities']==list(CAPS) and doc['resources']==[],'incomplete independent hidden/contact/metric capability')
    en=OB.enrollment(doc['name']);entry=en['entry'];wait(en['origin']=='real' and entry is not None and doc['name'] not in getattr(OB,'_test',{}) and ENROLLED.get(doc['name'])==doc,'no independently tested local prop amodal observer enrolled')
    root=Path(__file__).resolve().parents[1];script=OB.script_of(entry)
    need(script.is_relative_to(root/'observer') and all(p.is_relative_to(root/'observer') for p in OB.files_of(script)) and entry.get('execution')=='local-no-provider' and entry['code']==doc['code'] and str(entry['version'])==doc['version'] and entry['command'][1:]==[],'foreign local independent evaluator')
    tests=entry.get('prop_amodal_tested');wait(type(tests) is dict and tests.get('code')==entry['code'] and PC.digest(tests)==doc['tested_sha256'],'actual capability-specific testing missing')
    for i in CAPS:
        for k in ('controls','faults'):
            rr=tests.get(i,{}).get(k,[]);need(len({x.get('id') for x in rr})>=2 and all(x.get('right') is True and PC.hx(x.get('picture')) and PC.hx(x.get('answer')) for x in rr),'missing independent actual observer control/fault calibration')
    py=Path(doc['interpreter']['path']);need(py==Path(sys.executable).resolve() and py.is_file() and W.sha(py.read_bytes())==doc['interpreter']['sha256'],'actual independent interpreter changed')
    need(doc['host']==dict(system=platform.system(),release=platform.release(),machine=platform.machine()) and platform.system()=='Darwin' and PV.SANDBOX.is_file() and W.sha(PV.SANDBOX.read_bytes())==doc['sandbox_sha256'],'actual isolated runtime changed')
    return entry

def cap_current(m,rec,id):
    a=rec[id][1];need(a['kind']==CAP and not a['draft'] and not PC.selected(a) and not PC.guarded(a),'exact given independent capability required')
    d=RPV.jd(rec,id);capability(d)
    from studio.art_terminal_verifier import signed
    v=signed(m,a,CAP_REVIEW,CAP_REVIEW_RULE,'reviewer');scope=dict(capability=PC.pin(a),descriptor=d,supervisor_sha256=W.sha(Path(__file__).read_bytes()),blind_scope='FLATTENED_SOURCE_AND_ORIGINAL_PANELS_NO_RENDERER_LAYERS')
    need(v['evidence']==[dict(rule=CAP_REVIEW,verdict='PASS',observed='independent actual prop observer capability',scope=scope)],'foreign capability review')
    from studio import signer as SG
    f=m._facts(action='verdict',i=id,gate=CAP_REVIEW,rule_version=CAP_REVIEW_RULE,finding='',decision='PASS',evidence=v['evidence'],who=v['by'],key=v['key_id'],event=v['event'],time=v['time'])
    need(SG.verify(f,v['sig'],m.trust,'reviewer')=='reviewer','owner cannot self-certify independent capability')
    return d,v['key_id']

def actual_inputs(job,ctx):
    rec=ctx['rec'];cid=job['candidate']['id'];f=ctx['frame'];p=rec[cid][0].parent/f['path']
    need(p.resolve()==p and p.is_file() and not p.is_symlink() and p.stat().st_nlink==1,'unsafe actual flattened frame')
    raw=RP.safe_bytes(p,RP.MAX_PNG);px=RP.decode_png(raw,job['canvas'],'frame');need(W.sha(raw)==job['allowed_inputs']['candidate_frame']['sha256'] and W.sha(px.tobytes())==job['allowed_inputs']['candidate_frame']['decoded_bgr_sha256'],'actual source candidate changed')
    src=[]
    for p in job['allowed_inputs']['source_views']:
        need(rec[p['id']][1]['kind']=='panel' and p==PC.pin(rec[p['id']][1]),'foreign actual original source panel')
        b=RPV.stable(rec,p['id'],RP.MAX_PNG);need(W.sha(b)==p['sha256'],'source view changed')
        src.append(b)
    return raw,px,src

def anonymous_source(raw):
    """Future signed-only source view conversion; strips metadata/alpha and
    checks bounded original PNG before decode. Never copies a source layer."""
    MA.active(ACQ,PROOF,ALL)
    import cv2
    wait(raw[:8]==b'\x89PNG\r\n\x1a\n' and len(raw)>=33 and raw[12:16]==b'IHDR','original independent source view is not bounded PNG')
    w,h=int.from_bytes(raw[16:20],'big'),int.from_bytes(raw[20:24],'big')
    wait(0<w<=3840 and 0<h<=2160 and raw[24]==8,'unsupported original source view dimensions or channels')
    px=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_COLOR)
    need(px is not None and px.dtype==np.uint8 and px.shape==(h,w,3),'original source RGB cannot decode exactly')
    ok,b=cv2.imencode('.png',px);need(ok,'anonymous independent source view encode failed')
    return b.tobytes()

def acquire(cap,job,pin,ctx):
    """Future actual fixed local evaluator. Only anonymous original source-view
    bytes, flattened RGB, and independent authored geometry reach subprocess.
    No renderer mask, source alpha, observed/expected masks or contact labels."""
    MA.active(ACQ);entry=capability(cap);raw,px,src=actual_inputs(job,ctx);ident=OB.begin(cap['name'])
    need(ident['code']==cap['code'] and ident['version']==cap['version'],'actual independent observer changed')
    import cv2
    with tempfile.TemporaryDirectory(prefix='prop-amodal-blind-') as tmp:
        root=Path(tmp).resolve();inp=root/'picture-only';inp.mkdir();private=root/'runtime';private.mkdir();(private/'home').mkdir();(private/'tmp').mkdir()
        p=inp/'picture.png';need(cv2.imwrite(str(p),px),'anonymous actual frame staging failed');p.chmod(0o400)
        files=[]
        for n,b in enumerate(src):
            f=inp/f'view-{n}.png';f.write_bytes(anonymous_source(b));f.chmod(0o400);files.append(f)
        # Do not disclose source IDs/paths, expectations, renderer labels or
        # the expected contact identity. Only current independent geometry.
        allowed={k:v for k,v in job['allowed_inputs'].items() if k not in ('source_views','candidate_frame')}
        manifest=inp/'source.json';manifest.write_bytes(W.canon(dict(**allowed,source_views=[dict(index=n,sha256=W.sha(b)) for n,b in enumerate(src)])));manifest.chmod(0o400)
        pol=PV.sandbox_profile(entry,cap,inp,private)+'\n(allow file-read* '+' '.join('(literal '+json.dumps(str(f))+')' for f in [*files,manifest])+')\n'
        policy=root/'observer.sb';policy.write_text(pol);policy.chmod(0o400);out=private/'seen.json'
        argv=[str(PV.SANDBOX),'-f',str(policy),cap['interpreter']['path'],'-I',ident['script'],str(inp),str(out)]
        known={f.name:W.sha(f.read_bytes()) for f in [p,*files,manifest]}
        MA.active(ACQ);capability(cap);need(all(hasattr(os,k) for k in ('waitid','WNOWAIT','WEXITED','WNOHANG','killpg')),'safe process supervision unavailable')
        proc=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,cwd=private,env={'PATH':'/usr/bin:/bin','HOME':str(private/'home'),'TMPDIR':str(private/'tmp'),'LANG':'C','PYTHONDONTWRITEBYTECODE':'1'},shell=False,start_new_session=True,close_fds=True)
        term=lambda:os.waitid(os.P_PID,proc.pid,os.WEXITED|os.WNOHANG|os.WNOWAIT);bad=False;start=time.monotonic_ns()
        try:
            end=time.monotonic()+600
            while term() is None:
                if time.monotonic()>end or out.exists() and out.stat().st_size>MAX_PACKET:bad=True;break
                time.sleep(.05)
        finally:
            try:os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            end=time.monotonic()+5
            while term() is None and time.monotonic()<end:time.sleep(.05)
            need(term() is not None,'independent actual group unreaped');exit=proc.wait(timeout=5)
            end=time.monotonic()+5
            while True:
                try:os.killpg(proc.pid,0)
                except ProcessLookupError:break
                need(time.monotonic()<end,'independent actual descendants unreaped');time.sleep(.05)
        need(not bad and exit==0 and out.is_file() and not out.is_symlink() and out.stat().st_nlink==1 and policy.read_text()==pol and {f.name:W.sha(f.read_bytes()) for f in [p,*files,manifest]}==known,'isolated independent output/input invalid')
        ans=RP.json_bytes(RP.safe_bytes(out,MAX_PACKET))
        # The anonymous evaluator reports source-view indices and hashes,
        # never supplied manifest IDs. Map only after the fresh process ends.
        need(ans.get('source_views')==[dict(index=n,sha256=W.sha(b)) for n,b in enumerate(src)],'anonymous source view roster differs')
        # The raw receipt retains the anonymous actual source output. Map
        # logical scope deterministically afterwards, never overwrite receipt.
        supervision=dict(profile_sha256=W.sha(pol.encode()),anonymous_inputs=known,argv_sha256=PC.digest(argv),start_ns=start,end_ns=time.monotonic_ns(),group_reaped=True,exit=exit)
    MA.active(ACQ);capability(cap)
    clock=dict(shot=job['clock']['shot'],frame=job['clock']['n'],i=job['clock']['i'],fps=[int(job['clock']['rate']),1]);parts=[dict(id='blind-prop-amodal-answer',answer=ans)];bound=dict(job=pin,source_views=job['allowed_inputs']['source_views'],candidate=job['candidate'])
    rec=OB.finish(ident,raw,px.tobytes(),clock,bound,[job['logical']],parts,proc.pid,exit);obs=dict(source='observer',observer=dict(name=cap['name'],version=cap['version']),parts=parts,receipt=rec,supervision=supervision)
    LIVE[PC.digest(obs)]=True
    return obs

def checked_job(c,m,rec,id):
    a=rec[id][1];need(a['kind']==JOB and not a['draft'],'wrong exact current independent amodal job')
    o=declared(NS(m=m,project=c.project),id,JOB);d,ctx=metadata(m,c,rec,PC.selected(a),PC.guarded(a),o)
    need(same(d,RPV.jd(rec,id)),'stale/edited independent amodal work order')
    return d,ctx

def measured(c,m,rec,selected,guards,o,record=None):
    by=RT.exact_roles(rec,selected,(JOB,CAP));PC.approved(c,m,[*selected,*guards]);ji,ci=(by[k] for k in (JOB,CAP))
    job,ctx=checked_job(c,m,rec,ji);pin=PC.pin(rec[ji][1]);need(clock_of(o)==job['clock'] and o['logical']==job['logical'],'foreign independent exact prop observation declaration')
    cap,key=cap_current(m,rec,ci);wait(cap['name']!=ctx['visible_observer']['name'],'amodal source evaluator must be distinct from initial blind visible observer')
    from studio.art_terminal_verifier import signed
    owner=signed(m,rec[job['source']['id']][1],EAR.OWNER,EAR.OWNER_RULE,'owner');SRI.apart(key,owner['key_id'])
    raw,px,src=actual_inputs(job,ctx);clock=dict(shot=job['clock']['shot'],frame=job['clock']['n'],i=job['clock']['i'],fps=[int(job['clock']['rate']),1]);bound=dict(job=pin,source_views=job['allowed_inputs']['source_views'],candidate=job['candidate'])
    if record is None:obs=acquire(cap,job,pin,ctx)
    else:
        obs=record['observed'];wait(LIVE.get(PC.digest(obs)) is True,'independent local source-view evaluator not actually observed in this coordinator')
        ok,why=SW.current_trust(obs,dict(picture_sha256=W.sha(raw),pixels_sha256=W.sha(px.tobytes())),clock,bound,[job['logical']]);wait(ok,why)
    need(obs['observer']==dict(name=cap['name'],version=cap['version']) and len(obs['parts'])==1 and obs['parts'][0]['id']=='blind-prop-amodal-answer','foreign actual independent prop evaluator')
    answer=obs['parts'][0]['answer'];need(answer['source_views']==[dict(index=n,sha256=W.sha(b)) for n,b in enumerate(src)],'actual anonymous acquired source views differ')
    known=obs['supervision']['anonymous_inputs'];need(all(known.get(f'view-{n}.png')==W.sha(anonymous_source(b)) for n,b in enumerate(src)),'actual evaluator anonymous source view bytes differ')
    # Exact post-association with authorized source artifact IDs; raw output
    # remains unchanged under the actual independently verified receipt.
    # Independent source must not be the same decoded isolated renderer
    # prop pixels under a different PNG wrapper. Compare only *after*
    # acquisition, never include this source RGBA in evaluator inputs.
    import cv2
    raster=RPV.decode_image(RPV.stable(rec,job['source']['id'],RP.MAX_PNG),job['canvas'],'raster')
    for b in src:
        a0=cv2.imdecode(np.frombuffer(anonymous_source(b),np.uint8),cv2.IMREAD_COLOR)
        wait(a0.shape!=raster[:,:,:3].shape or not np.array_equal(a0,raster[:,:,:3]),'independent source view pixel-aliases exact prop raster; hidden proof ambiguous')
    a=dict(answer,source_views=job['allowed_inputs']['source_views']);expected=expected_geometry(m,c,job,ctx);v=verify(job,a,expected,px)
    d=dict(format=RULES,kind=ACQ,job=pin,capability=PC.pin(rec[ci][1]),clock=job['clock'],logical=job['logical'],candidate=job['candidate'],scope_sha256=job['scope_sha256'],observed=obs,measurement=v,capability_reviewer_key=key,source_owner_key=owner['key_id'],authority='ACTUAL_INDEPENDENT_AMODAL_DEPTH_CONTACT_CAPTURE_NOT_FORCE',production_release=False)
    if record is not None:need(same(d,record),'edited/stale current independent acquisition')
    return d

def checked_acq(c,m,rec,id):
    a=rec[id][1];need(a['kind']==ACQ and not a['draft'],'wrong exact current source-view acquisition')
    o=declared(NS(m=m,project=c.project),id,ACQ)
    return measured(c,m,rec,PC.selected(a),PC.guarded(a),o,record=RPV.jd(rec,id))

def review_evidence(acq):
    return [dict(rule=REVIEW,verdict='PASS',observed='independent actual amodal depth and visual-contact measurement checked; force not inferred',scope=dict(job=acq['job'],candidate=acq['candidate'],clock=acq['clock'],logical=acq['logical'],scope_sha256=acq['scope_sha256'],observed_sha256=PC.digest(acq['observed']),measurement_sha256=PC.digest(acq['measurement'])))]

def proof(m,c,rec,selected,guards,o):
    by=RT.exact_roles(rec,selected,(JOB,ACQ));PC.approved(c,m,[*selected,*guards]);ai,ji=by[ACQ],by[JOB]
    a=rec[ai][1];d=checked_acq(c,m,rec,ai);need(d['job']==PC.pin(rec[ji][1]) and d['clock']==clock_of(o) and d['logical']==o['logical'],'foreign actual per-frame amodal/contact proof')
    from studio.art_terminal_verifier import signed
    from studio import signer as SG
    v=signed(m,a,REVIEW,REVIEW_RULE,'reviewer')
    need(v['evidence']==review_evidence(d),'independent reviewer did not review exact raw acquisition and measurement')
    f=m._facts(action='verdict',i=ai,gate=REVIEW,rule_version=REVIEW_RULE,finding='',decision='PASS',evidence=v['evidence'],who=v['by'],key=v['key_id'],event=v['event'],time=v['time'])
    need(SG.verify(f,v['sig'],m.trust,'reviewer')=='reviewer','owner cannot substitute independent visual review')
    SRI.apart(v['key_id'],d['capability_reviewer_key'],d['source_owner_key'])
    return dict(format=RULES,kind=PROOF,job=d['job'],acquisition=PC.pin(a),candidate=d['candidate'],clock=d['clock'],logical=d['logical'],scope_sha256=d['scope_sha256'],measurement=d['measurement'],review=dict(event=v['event'],key_id=v['key_id'],evidence_sha256=PC.digest(v['evidence'])),authority='INDEPENDENTLY_REVIEWED_ACTUAL_VISIBLE_AMODAL_DEPTH_CONTACT_NOT_FORCE',production_release=False)

def complete_roles(c):
    """A proof for each use, or a separately witnessed empty scope."""
    base=Counter((PP.CANDIDATE,PR.KIND,NF.KIND))
    if c.get(PROOF,0)>0:
        return c==base+Counter({PROOF:c[PROOF]})
    return c==base+Counter((PP.LED.KIND,PP.PROOF,CAP))


def _complete_read_scope(m,project,selected):
    """Check signed private reader permissions before opening ancestors."""
    by={}
    for i in selected:
        by.setdefault(m.d['artifacts'].get(i,{}).get('kind'),[]).append(i)
    need(complete_roles(Counter({k:len(v) for k,v in by.items()}))
         and len(set(selected))==len(selected),'exact selected prop evidence and force roster required')
    HA.require_read_scope(m,project,by[NF.KIND][0],NF.WORKER,NF.MODE)
    if PROOF not in by:
        li=by[PP.LED.KIND][0];vi=by[PP.PROOF][0]
        need(HA.require_read_scope(m,project,li,PP.LED.WORKER,PP.LED.MODE)==PP.LED.declaration(li)
             and HA.require_read_scope(m,project,vi,PP.WORKER,PP.PROOF)==PP.declaration(PP.PROOF,vi),
             'foreign ledger or independent prop readback producer')


def _empty_scope(req,candidate,force,*,pins,q,ledger,receipt,visible,amodal):
    """Numeric cross-check after live ledger, capability and observer replay."""
    kinds=dict(request='renderrequest',prop_requests=PR.KIND,ledger=PP.LED.KIND,
               readback=PP.PROOF,capability=CAP)
    need(set(pins)==set(kinds) and all(pins[k]['kind']==v for k,v in kinds.items())
         and candidate['kind']==PP.CANDIDATE and receipt['kind']==PP.CANDIDATE
         and receipt['format']==PP.RULES and visible['candidate']==candidate
         and receipt['ledger']==pins['ledger'] and req['inputs']['request']==pins['request']
         and all(ledger[k]==receipt[k]==pins[k] for k in ('request','prop_requests')),
         'foreign candidate, ledger, request, readback or amodal capability')
    need(ledger['format']==PP.LED.FORMAT and ledger['version']==PP.LED.RULES
         and ledger['prop_measurements']==req['declarations']==[]
         and all(f['props']==f['ordinary_holds']==f['ordinary_deferred_auxiliary']==[]
                 for f in req['frames']),'unresolved or nonempty prop evidence')
    need(force['scope']['props']=={} and force['force']==[],
         'native force obligations cannot be discharged by an empty visual roster')
    clock=force['scope']['clock']
    native=NF.ACT.MotionClock(clock['hz'],clock['samples_n'])
    roster=PP.native_roster(q)
    need(native.hz==240 and clock['terminal_i']==native.terminal_i
         and set(roster)==set(ledger['rates'])==set(receipt['rates'])=={'24','48','60'},
         'wrong empty native force or export clock')
    clocks=[];counts={}
    for r in sorted(roster,key=int):
        ticks=native.full_export(int(r));counts[r]=len(ticks)
        frames=[dict(rate=r,**e) for e in q['rates'][r]['frames']]
        need([e['i'] for e in frames]==list(ticks)
             and same(frames,[e['clock'] for e in ledger['rates'][r]])
             and same(roster[r],[{k:e[k] for k in ('n','i','shot','time','t_ns')}
                                 for e in receipt['rates'][r]]),
             'missing or wrong empty native ledger or candidate frame')
        clocks.extend(frames)
    need(same(clocks,[f['clock'] for f in req['frames']]),'wrong empty request clock')
    VIS.empty_readback(req,visible,candidate)
    for e,v in zip(clocks,visible['frames']):
        z=receipt['rates'][e['rate']][e['n']]
        need(all(v['bound_to'][k]==receipt[k] for k in ('request','ledger','prop_requests','scene'))
             and v['image']['sha256']==z['image_sha256'] and v['pixels_sha256']==z['decoded_bgr_sha256'],
             'empty observation belongs to another candidate frame or scene')
    wait(all(v['observed']['observer']['name']!=amodal['name'] for v in visible['frames']),
         'amodal evaluator must differ from the independent visible observer')
    return dict(pins,frame_counts=counts)


def _empty_current(m,c,rec,by,req,receipt,technical,force):
    """Reconstruct from selected current evidence. Zero per-use jobs alone
    never discharges hidden, offscreen or unresolved prop obligations.
    """
    from studio import lineage
    from policy import POLICY
    from gateset import witness_rows
    def pin(i):return PC.pin(rec[i][1])
    def measured(i,gate,version,rule):
        a=rec[i][1]
        need(POLICY['gates'][a['kind']][gate]==version,'foreign empty evidence gate')
        rows=witness_rows(m,i,a['version'],a['fp'],gate,version)
        wait(rows and len(rows)==1 and rows[0]['rule']==rule and rows[0]['verdict']=='PASS'
             and rows[0]['evidence']['kind']=='measured',
             'current independent '+gate+' witness required for empty prop scope')
        stages=[s for s in c.project['stages'] if any(o['id']==i for o in s.get('makes',[]))]
        wait(len(stages)==1 and lineage.proven(m,i,stages[0]),
             'current '+gate+' registered producer receipt required')
    li,vi,ai,ri=(by[k][0] for k in (PP.LED.KIND,PP.PROOF,CAP,PR.KIND))
    need(technical==[] and receipt['ledger']==pin(li),'nonempty technical scope or unselected ledger')
    measured(li,'prop-layer-ledger',PP.LED.RULES,'OPL-01')
    measured(vi,'prop-independent-readback',PP.RULES,'OPPV-01')
    amodal,reviewer=cap_current(m,rec,ai)
    SRI.apart(reviewer,m.d['source']['key_id'])
    selected=PC.selected(rec[li][1])
    qi,q,F=PP.LED.NW.request_scope(m,c,rec,selected)
    wi=req['inputs']['work']['id'];si=req['inputs']['layer_scope']['id']
    ledger=RPV.jd(rec,li);bases=ledger['base_measurements']
    need(bases and Counter(selected)==Counter([qi,ri,wi,si,*bases])
         and pin(wi)['kind']==PW.KIND and pin(si)['kind']==PR.PLS.KIND
         and all(pin(i)['kind']=='bloodshot-raster' and z['artifact']==pin(i)
                 for i,z in bases.items()),'wrong empty ledger direct work, layer scope or base raster')
    PP.LED.require_empty(m,c,rec,qi,ri,wi,si,q,F,req)
    need(same(ledger,PP.LED.combine(q,F,req,pin(qi),pin(ri),ledger['base'],bases,[])),
         'edited or nonempty current layer ledger')
    physics=RPV.jd(rec,force['roles'][NF.PPP.KIND]['id'])
    need(physics['roles']['plan']==force['roles']['plan-2'],'foreign native force plan')
    visible=VIS.replay(NS(m=m,project=c.project,root=c.root,id=vi,file=rec[vi][0]))
    pins=dict(request=pin(qi),prop_requests=pin(ri),ledger=pin(li),readback=pin(vi),capability=pin(ai))
    return dict(pins=pins,q=q,ledger=ledger,receipt=receipt,visible=visible,amodal=amodal)


def completeness(req,candidate,proof_rows,force=None,force_pin=None,*,empty=None):
    need(req['format']==PR.RULES and req['profile']=='bloodshot','foreign prop request profile')
    owed={(f['clock']['rate'],f['clock']['n'],u['logical']):(f['clock'],u['scope_sha256']) for f in req['frames'] for u in f['props']}
    need(len(owed)==sum(len(f['props']) for f in req['frames']),'duplicate current source prop use')
    actual={}
    for pin,d in proof_rows:
        need(pin['kind']==PROOF and d['format']==RULES and d['kind']==PROOF and d['candidate']==candidate and d['measurement']['force_authority'] is False,'foreign/current candidate proof or fabricated force')
        key=(d['clock']['rate'],d['clock']['n'],d['logical']);need(key not in actual and owed.get(key)==(d['clock'],d['scope_sha256']),'duplicate/foreign prop per-frame proof')
        actual[key]=pin
    wait(set(owed)==set(actual),'missing exact all-rate per-use independent prop evidence')
    need((bool(owed) and empty is None) or
         (not owed and empty is not None and force is not None),
         'empty prop roster requires exact current ledger, independent readback, capability and force')
    holds=[];checked=[]
    if force is None:holds.append('current independently qualified native prop contact/load transfer proof missing; 2D pictures cannot measure newtons')
    else:
        need(force_pin is not None and force_pin['kind']==NF.KIND and force['format']==NF.RULES and force['authority']=='ACTOR_PROP_FORCE_OBLIGATION_AND_CALIBRATED_NATIVE_FEASIBILITY_ONLY' and force['visual_verified'] is False and force['production_release'] is False,'foreign force record/authority')
        wait(force['status']=='PASS' and not force['holds'] and not force['scope']['holds'],'current source-native actor prop force qualification incomplete')
        rows=force['scope']['props'];qualified={x['prop']:x for x in force['force']};need(len(qualified)==len(force['force']),'duplicate native calibrated prop force role')
        for f in req['frames']:
            for u in f['props']:
                k=u['scope']['prop'];i=f['clock']['i'];row=rows.get(k);need(row is not None and 0<=i<=force['scope']['clock']['terminal_i'],'force proof missing native prop/tick')
                active=any(a<=i<=b for a,b in row['attached_spans']);mode=u['scope']['held_contact']['mode']
                need((mode=='attached')==active and mode in ('rest','attached'),'force proof attached/rest state differs from visual scope')
                if row['unmeasured_actor_force']:
                    d=qualified.get(k);wait(d is not None and d['native_samples']==[0,force['scope']['clock']['terminal_i']],'independent actual calibrated actor/prop force missing')
                    need(d['authority']=='CURRENT_INDEPENDENT_SOURCE_CALIBRATED_NUMERICAL_WRENCH_FEASIBILITY_NOT_OBSERVED_TISSUE_PRESSURE','visual pressure substituted for independent calibrated force')
                else:need(row['mode']=='PASSIVE_REST_NO_ACTOR_CONTACT_FORCE_OWED' and not row['contact_spans'] and not active and k not in qualified,'actor-contact prop falsely exempted as passive')
                checked.append(dict(rate=f['clock']['rate'],n=f['clock']['n'],prop=k,actor_force_owed=row['unmeasured_actor_force']))
    out=dict(format=RULES,kind=ALL,candidate=candidate,units=[dict(clock=owed[k][0],logical=k[2],scope_sha256=owed[k][1],proof=actual[k]) for k in sorted(actual)],force_proof=force_pin,force_coverage=checked,authority='COMPLETE_INDEPENDENT_PROP_VISUAL_AND_REQUIRED_NATIVE_FORCE_SCOPE_NOT_WHOLE_FILM',holds=holds,whole_final_semantic_review_required=True,production_release=False)
    if empty is not None:out['empty_scope']=_empty_scope(req,candidate,force,**empty)
    return out

def derive(m,c,rec,selected,guards,o,mode,*,record=None):
    need(o==declaration(mode,o['id'],None if mode==ALL else clock_of(o),o.get('logical')),'foreign prop evidence declaration')
    if mode==JOB:return metadata(m,c,rec,selected,guards,o)[0]
    if mode==ACQ:return measured(c,m,rec,selected,guards,o,record=record)
    if mode==PROOF:return proof(m,c,rec,selected,guards,o)
    by={}
    for i in selected:by.setdefault(rec[i][1]['kind'],[]).append(i)
    need(complete_roles(Counter(rec[i][1]['kind'] for i in selected)) and len(selected)==len(set(selected)),'exact complete prop candidate/request, native force and independently reviewed proof roster')
    PC.approved(c,m,[*selected,*guards]);ci,ri=(by[k][0] for k in (PP.CANDIDATE,PR.KIND));candidate,technical=RT.read_current(c,m,rec,ci);need(candidate['prop_requests']==PC.pin(rec[ri][1]),'foreign prop completeness request')
    rows=[]
    for i in by.get(PROOF,[]):
        a=rec[i][1];d=proof(m,c,rec,PC.selected(a),PC.guarded(a),declared(NS(m=m,project=c.project),i,PROOF));need(same(d,RPV.jd(rec,i)),'stale actual independently reviewed per-use prop proof');rows.append((PC.pin(a),d))
    fi=by[NF.KIND][0];a=rec[fi][1];HA.require_read_scope(m,c.project,fi,NF.WORKER,NF.MODE)
    from policy import POLICY
    from gateset import witness_rows
    rv=POLICY['gates'].get(NF.KIND,{}).get('contact-force');need(rv==NF.RULES,'current native prop contact force gate not wired')
    evidence=witness_rows(m,fi,a['version'],a['fp'],'contact-force',rv);wait(evidence and {x['rule'] for x in evidence if x['verdict']=='PASS'}=={'NPCF-01','NPCF-02'} and all(x['verdict']=='PASS' for x in evidence),'current independent native force proof missing')
    force=RPV.jd(rec,fi);req=RPV.jd(rec,ri);wi=req['inputs']['work']['id'];need(wi in m._upstream(ri),'foreign native prop work')
    work=RPV.jd(rec,wi)
    need(all(force['roles'][k]==work['inputs'][j] for k,j in [('motion','motion'),('stage','stage'),('actor-state-tracks','tracks'),(NF.PPP.KIND,'physics')]),'native force source motion/prop physics differs from actual visual candidate')
    empty=None if PROOF in by else _empty_current(m,c,rec,by,req,candidate,technical,force)
    return completeness(req,PC.pin(rec[ci][1]),rows,force,PC.pin(a),empty=empty)

def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(approved_media is True,'explicit signed exact private prop amodal source/evidence scope required');MA.active(mode);MA.require(m,project,mode,declared)
    if mode==ALL:_complete_read_scope(m,project,selected)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);d=derive(live,c,rec,selected,guards,declared,mode);CW.snapshot_same(live,c,rec,selected,guards)
    raw=W.canon(d)+b'\n';need(len(raw)<=MAX_PACKET,'bounded exact private independent amodal evidence packet');W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(f.read_bytes()==raw,'actual independent evidence changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(format=RULES,mode=mode,output={**declared,'sha256':W.sha(raw)},production_release=False)

def finding(c,rule,v,msg):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=rule,verdict=v,entity=c.id,unit='prop-amodal-contact',shot=a.get('shot') or 'all',frames=a.get('frames'),units=[c.id] if v=='PASS' else [],missing=[c.id] if v!='PASS' else [],observed=str(msg)[:300],expected='actual independently acquired whole silhouette/depth/visual contact scoped to exact original source and current native frame; missing physical force held',evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',checker=WORKER,checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule={CAP:'OPA-00',JOB:'OPA-01',ACQ:'OPA-02',PROOF:'OPA-03',ALL:'OPA-04'}[mode]
    try:
        if mode==CAP:
            # No private bytes; given capability metadata exact actual enrolled.
            rec=PC.exact(c.m,c,c.id);need(not a['draft'] and not PC.selected(a) and not PC.guarded(a),'exact given independent capability record');capability(RPV.jd(rec,c.id))
        else:
            MA.active(mode);o=declared(c,c.id,mode)
            if mode==ALL:_complete_read_scope(c.m,c.project,PC.selected(a))
            rec=PC.exact(c.m,c,c.id);record=RPV.jd(rec,c.id)
            d=derive(c.m,c,rec,PC.selected(a),PC.guarded(a),o,mode,record=record if mode==ACQ else None)
            need(same(d,record) and PC.exact(c.m,c,c.id)==rec,'edited/stale actual current prop independent evidence')
        out=[finding(c,rule,'PASS','actual independent source/measurement scope current; no force/release approval')]
        if mode==ALL:out.append(finding(c,'OPL-02','NEEDS REVIEW' if d['holds'] else 'PASS',str(d['holds'])[:250] if d['holds'] else 'complete actual independent prop region/contact scope and current source-qualified required native actor force; passive props owe no actor load; not final film approval'))
        return out
    except (PC.Hold,MA.Refused,HA.Hold,EAR.Hold) as e:return [finding(c,rule,'NEEDS REVIEW',e)]
    except Exception as e:
        from render.native_render_acquisition import Hold as VisibleHold
        return [finding(c,rule,'NEEDS REVIEW' if isinstance(e,VisibleHold) else 'FAIL',e)]

REGISTRY=[dict(id=r,family='ordinary-prop-amodal',department='render',purpose=p,applies_to=['prop','frame','contact'],checker=WORKER+':gate',inputs=[JOB,CAP,ACQ,PROOF,ALL,PP.CANDIDATE,PP.PROOF,PP.LED.KIND,PR.KIND,NF.KIND],unit='prop-amodal-contact',tolerance='exact native identity/source and full silhouette/depth; no unknown hidden or contact/force pass',tolerance_source='independent actual observer, approved original source geometry, actual current frame and independent reviewer',severity='blocking',controls=[],no_control_reason='no actual enrolled observer/production source/media or independently qualified native force in code-only build',faults=['f_ordinary_prop_amodal:test_hidden_depth_and_unknown','f_ordinary_prop_amodal:test_contact_wrong_actor_hand_and_missing_fingers','f_ordinary_prop_amodal:test_owner_region_rivals_across_two_contexts', 'f_ordinary_prop_amodal:test_whole_grip_numeric_topology_and_hidden_contact','f_ordinary_prop_amodal:test_source_alpha_and_no_enrollment','f_ordinary_prop_amodal:test_all_rate_completeness']) for r,p in [('OPA-00','actual independently enrolled full prop amodal/contact observer qualification'),('OPA-01','independent actual anonymous source-view job exact native frame scope'),('OPA-02','independently captured whole silhouette/depth/contact actual local observation'),('OPA-03','separate independent current reviewer approval of exact actual capture'),('OPA-04','exact all-rate complete independently observed prop scope'),('OPL-02','complete actual prop visual contact and independently qualified required native force, or explicit HOLD')]]
