"""Exact ordinary-Bloodshot nonactor observation obligations.
No renderer label or alpha is an independent expectation. Scope derives from
approved auxiliary geometry, exact source object/material/track, current
native camera and held actor geometry. The blind observer never receives it.
"""
import numpy as np
import re
from pathlib import Path
from finish import production_cels as PC
from render import ordinary_auxiliary as OA,proof_on_record as RP,raster_provenance as RPV,native_optical_recipe as OPT
from motion import preview_visual as PV
from gates import motion_camera as CAM
from world import background_plan as BG
from studio import media_authority as MA
import rendered as RD
RULES='native-nonactor-observation-1';EPS=1e-6
MODES=('native-render-visible-acquisition','native-render-frame-observation','observed-render','native-render-visible-mask','native-render-amodal-job','native-render-amodal-mask','native-render-empty-plate','ordinary-prop-scene-frame-acquisition','ordinary-prop-rendered','ordinary-prop-scene-frame-proof','ordinary-prop-scene-visible-mask','ordinary-prop-scene-amodal-job','ordinary-prop-scene-amodal-mask','ordinary-prop-scene-empty-plate','ordinary-prop-actor-frame-semantics','ordinary-prop-actor-sequence-semantics','ordinary-prop-visual-story-jobs','ordinary-prop-visual-story-review')
class Hold(PC.Hold):pass
def need(ok,msg):
    if not ok:raise ValueError(msg)
def wait(ok,msg):
    if not ok:raise Hold(msg)
def exact(a,b):return RP.exact(a,b)
def digest(x):return RP.sha(RP.canonical(x))
def aliases(scope,rec):
    """Exact semantic subunits, not new raster IDs. Same effect raster can
    contain multiple independently owed individual source particles."""
    out={};source_props=set();source_names={};represented=set();seen_plan=None
    for lid,l in scope['logical'].items():
        if l['kind'] not in ('shadow','set','effects'):continue
        ri=l.get('auxiliary_recipe');paint=l.get('auxiliary_paint');need(ri and paint,'native auxiliary source proof unbound')
        rid=ri['id'];pr=rec[rid][1];pa=rec[paint['id']][1]
        need(pr['kind']==OA.RECIPE and pa['kind']==OA.PAINT and (pr['sha256'],pr['fp'],pr['version'])==(ri['sha256'],ri['fingerprint'],ri['version']) and (pa['sha256'],pa['fp'],pa['version'])==(paint['sha256'],paint['fingerprint'],paint['version']) and not pr.get('draft') and not pa.get('draft'),'stale independent auxiliary source')
        d=RPV.jd(rec,rid);want=dict(rate=scope['rate'],n=scope['n'],i=scope['i'],shot=scope['shot'],layer=lid,drawn_i=None)
        need(d['format']==OA.RECIPE_RULE and d['layer']['id']==lid and d['layer']['kind']==l['kind'] and want in d['uses'],'foreign exact auxiliary layer/frame')
        pins=d['input'];pp=pins['plan-2'];sp=pins['stage'];plan=RPV.jd(rec,pp['id']);stage=RPV.jd(rec,sp['id'])
        need(pp==RPV.pin(rec[pp['id']][1]) and sp==RPV.pin(rec[sp['id']][1]),'foreign source plan/stage')
        if seen_plan is None:seen_plan=pp;source_props={x['id'] for x in plan.get('props',[])};source_names={x['id']:x['name'] for x in plan.get('props',[])}
        else:need(seen_plan==pp,'mixed ordinary auxiliary source plan')
        base=dict(layer=lid,raster=l['raster'],recipe=ri,paint=paint,actor='set',side='C',source_plan=pp,source_stage=sp)
        mode=d['style']['mode'];g=d['geometry']
        if mode=='actor-absent':continue
        if mode=='same-view-set':
            s=next((x for x in stage['surfaces'] if x['id']==g['surface']),None);need(s is not None and g['surface']==lid,'static source surface differs')
            obj=s['object'];kind='prop' if obj in source_props else 'set'
            if kind=='prop':represented.add(obj)
            out[lid]=dict(base,id=lid,kind=kind,part=('prop:'+label(source_names[obj])) if kind=='prop' else 'set',source_object=obj,source_name=source_names.get(obj),source_material=s.get('material'),surface=g['surface'])
        elif mode=='hard-directional-shadow':
            s=next((x for x in stage['surfaces'] if x['id']==g['receiver']),None);need(s is not None,'shadow receiver source missing')
            out[lid]=dict(base,id=lid,kind='shadow',part='shadow',caster=g['actor'],source_object=s['object'],source_material=s.get('material'),surface=g['receiver'])
        elif mode=='finite-foreground-dust':
            styles={x['id']:x for x in d['style']['particles']}
            need(set(styles)=={x['id'] for x in g['primitives']},'exact particle style roster differs')
            for p in g['primitives']:
                aid='effect.'+digest(p['id'])[:32];need(aid not in out and aid not in scope['logical'],'duplicate semantic effect identity')
                out[aid]=dict(base,id=aid,kind='dust',part='dust',source_track=p['id'],source_material=styles[p['id']]['material_source'])
        else:raise Hold('ordinary auxiliary semantic role unsupported')
    # A source prop not independently represented by an exact static native
    # layer remains owed. Do not silently assume an authored background hides it.
    return out,['unrepresented-source-prop:'+p for p in sorted(source_props-represented)]
def runs(mask):return PV.mask_runs(mask)
def bits(r,n):
    a=np.zeros(n,bool)
    for x,z in PV.runs_valid(r,n):a[x:x+z]=True
    return a
def label(x):
    need(isinstance(x,str) and bool(x.strip()),'missing exact source label')
    y=re.sub(r'[^a-z0-9]+','-',x.casefold()).strip('-');need(y and len(y)<=110,'source label has no bounded independent semantic class');return y
def meaningful_material(x):return isinstance(x,str) and x.strip().lower() not in ('','unknown','not stated','unspecified','none')
def ray_body(P,M,i,drawn,cam,rays):
    out={}
    for actor,A in P['actors'].items():
        absent=any(x['state']=='absent' and x['i'][0]<=i<=x['i'][1] for x in M.get('presence',{}).get(actor,[]))
        if absent:continue
        need(actor in drawn and type(drawn[actor]) is int and 0<=drawn[actor]<=i,'missing actual held body pose')
        J=M['samples'][drawn[actor]]['actors'][actor]['joints']
        for p in A['parts']:
            a,b=[J[k] for k in p['bone']];out[p['id']]=dict(primitive='capsule',centers_m=[a,b],radius_m=p['width']/2)
    return out
def occluded_by_body(mask,depth,body,cam,rays):
    hidden=np.zeros(len(mask),bool);uncertain=hidden.copy();ids=[]
    idx=np.flatnonzero(mask)
    if not len(idx):return hidden,uncertain,ids
    for k,shape in body.items():
        v=OPT.intervals(cam['eye'],rays[idx],shape);dep=depth[idx]
        sure=v['hit']&~v['unknown']&(v['far']<dep-EPS)
        if sure.any():ids.append(k);hidden[idx]|=sure
        uncertain[idx]|=v['hit']&(v['unknown']|((v['near']<=dep+EPS)&(v['far']>=dep-EPS)))
    return hidden,uncertain,ids
def finite_polygon_out(M,points,w,h):
    """Continuous perspective bounding evidence; sampled zero rays alone never
    establish exclusion, including thin surfaces and grazing receivers."""
    M=np.asarray(M,float);P=np.asarray(points,float)
    if M.shape!=(3,4) or P.ndim!=2 or P.shape[1]!=3 or len(P)<3 or not np.isfinite(M).all() or not np.isfinite(P).all():return None
    Q=(M@np.c_[P,np.ones(len(P))].T).T;z=Q[:,2]
    if np.max(z)<.05:return dict(method='finite-polygon-behind-near-plane',depth_m=[float(np.min(z)),float(np.max(z))])
    if np.min(z)<=.05:return None
    uv=Q[:,:2]/z[:,None];lo=uv.min(0);hi=uv.max(0)
    if hi[0]<0 or lo[0]>w or hi[1]<0 or lo[1]>h:return dict(method='finite-polygon-projection-bound',bounds_px=[lo.tolist(),hi.tolist()])
    return None
def geometry(scope,rec,plan,motion,camera):
    """Finite source geometry and source material. No candidate raster/labels
    read. Numeric expected masks derived independently of blind observation."""
    MA.active(*MODES);w,h=plan['size'];need(scope['candidate_image']['width']==w and scope['candidate_image']['height']==h,'exact nonactor canvas differs')
    present=scope.get('nonactors',{});rows=[z for z in camera['samples'][scope['shot']] if z['i']==scope['i']];need(len(rows)==1,'exact native nonactor camera')
    if not present:return {},{},list(scope.get('nonactor_holds',[]))
    cam=CAM.read_projection(rows[0],w,h);rays,_=OPT.ray_grid(cam,[w,h]);N=w*h
    body=ray_body(plan,motion,scope['i'],scope['drawn'],cam,rays)
    geo={};sources={};errs=list(scope.get('nonactor_holds',[]));dust=np.zeros(N,bool);dustids={}
    # Future actual full numeric ray projection, never observer input.
    for k,s in present.items():
        if s['kind']!='dust':continue
        d=RPV.jd(rec,s['recipe']['id']);p=next(x for x in d['geometry']['primitives'] if x['id']==s['source_track'])
        z=OPT.intervals(cam['eye'],rays,dict(primitive='sphere',centers_m=[p['center']],radius_m=p['radius']))
        mask=z['hit'];wait(not np.any(mask&dust),'overlapping exact dust sources ordinary semantic ownership unknown')
        dust|=mask;dustids[k]=mask
        g=dict(part='dust',side='C',joints={},runs=runs(mask),amodal=runs(mask),visible=runs(mask),state='visible' if mask.any() else 'out',occluded_by=[],unknown=None,colours=[list(reversed(p['rgba'][:3]))],source=s,material='dust',depth_m=[float(cam['M'][2]@np.r_[p['center'],1.])-p['radius'],float(cam['M'][2]@np.r_[p['center'],1.])+p['radius']])
        if g['state']=='out':g['out_geometry']=RD.proven_camera_outside(cam['M'],p['center'],p['center'],2*p['radius'],w,h)
        if z['unknown'].any() or p['rgba'][3]!=255 or not meaningful_material(s['source_material']):g['unknown']='dust depth/opacity/material not independently resolved'
        geo[k]=g
    set_masks={}
    for k,s in present.items():
        if s['kind'] not in ('set','prop'):continue
        d=RPV.jd(rec,s['recipe']['id']);surface=d['geometry']['surface'];surf=d['geometry']['surfaces']
        _,local_depth,local_owner,local_unknown=OA.ray_surfaces(cam['eye'],rays,{surface:surf[surface]})
        all_keys,all_depth,all_owner,all_unknown=OA.ray_surfaces(cam['eye'],rays,surf);am=local_owner==0
        base=am&(all_owner==all_keys.index(surface));set_masks[k]=base
        hidden,unknown,front=occluded_by_body(base,local_depth,body,cam,rays)
        visible=base&~hidden&~dust
        others=[x for x,v in dustids.items() if np.any(base&v)]
        uncertain=bool(np.any(am&(local_unknown|all_unknown|unknown))) or bool(np.any(am&~base)) # hidden by an unobserved static surface remains HOLD
        state='out' if not am.any() else 'occluded' if not visible.any() else 'visible' if np.array_equal(visible,am) else 'partial'
        g=dict(part=s['part'],side='C',joints={},runs=runs(visible),amodal=runs(am),visible=runs(visible),state=state,occluded_by=sorted(set(front+others)),unknown='static receiver/depth/hidden material unresolved' if uncertain or not meaningful_material(s['source_material']) else None,colours=[],source=s,material=label(s['source_material']) if meaningful_material(s['source_material']) else 'unknown')
        if state=='out':g['out_geometry']=finite_polygon_out(cam['M'],OA.BG.polygon(surf[surface],surface)[0],w,h)
        # Approved independent same-view source plate, not candidate paint.
        source=d.get('source');need(source and source['plate']==RPV.pin(rec[source['plate']['id']][1]),'foreign same-view source plate')
        sources[k]=RPV.decode_image(RPV.stable(rec,source['plate']['id'],RP.MAX_PNG),[w,h],'plate')[:,:,:3]
        geo[k]=g
    for k,s in present.items():
        if s['kind']!='shadow':continue
        d=RPV.jd(rec,s['recipe']['id']);style=d['style'];g0=d['geometry']
        am=OA.shadow_mask(cam['eye'],rays,g0,style)
        _,depth,_,unknown=OA.ray_surfaces(cam['eye'],rays,g0['surfaces'])
        hidden,uncertain,front=occluded_by_body(am,depth,body,cam,rays)
        setfront=[x for x,v in set_masks.items() if np.any(am&v)];others=[x for x,v in dustids.items() if np.any(am&v)]
        hide=hidden|dust
        for x in setfront:hide|=set_masks[x]
        visible=am&~hide
        state='out' if not am.any() else 'occluded' if not visible.any() else 'visible' if np.array_equal(visible,am) else 'partial'
        geo[k]=dict(part='shadow',side='C',joints={},runs=runs(visible),amodal=runs(am),visible=runs(visible),state=state,occluded_by=sorted(set(front+setfront+others)),unknown='shadow blend/depth/material not independently resolved' if np.any(am&(unknown|uncertain)) or style['rgba_u8'][3]!=255 or not meaningful_material(s['source_material']) else None,colours=[list(reversed(style['rgba_u8'][:3]))],source=s,material='shadow')
        if state=='out':geo[k]['out_geometry']=finite_polygon_out(cam['M'],OA.BG.polygon(g0['surfaces'][g0['receiver']],g0['receiver'])[0],w,h)
    # Geometry metadata itself stays separate from image/palette arrays.
    return geo,sources,errs

def compare_runs(g,visible,amodal,canvas):
    n=canvas[0]*canvas[1];v=PV.runs_valid(visible,n);a=PV.runs_valid(amodal,n)
    need(PV.area(PV.intersect(v,a))==PV.area(v),'observed visible mask outside independently annotated amodal')
    if g.get('unknown'):return 'NEEDS REVIEW','unresolved source material/geometry/depth'
    # These source finite shapes have exact numeric masks and source reviewed
    # color. Do not force artist silhouettes to match a proxy as fact.
    if v!=g['visible'] or a!=g['amodal']:return 'NEEDS REVIEW','independent mask disagrees with source finite projection or coverage'
    return 'PASS','independent visible/amodal region matches exact source geometry'
def colour_samples(g,samples,source,w):
    if not samples:return False
    if source is not None:
        return all([int(x) for x in source[y,x,:3][::-1]]==r['rgb'] for r in samples for x,y in [r['pixel']])
    return bool(g['colours']) and all(min(max(abs(a-b) for a,b in zip(r['rgb'],list(reversed(c)))) for c in g['colours'])<=RD.TOL['palette'] for r in samples)

def check_masks(root,canvas,geo,visible,amodal,sources,pixels,*,require_actual_colour=True):
    """Read exact independent mask bytes only under signed current source-read
    scope, compare full finite projected geometry and opaque source RGB.
    The source picture can never be the observed candidate itself."""
    MA.active(*MODES);w,h=canvas
    from render import native_render_assets as NA
    import cv2
    def mask(ref):
        if ref is None:return []
        p=NA.path_ref(root,ref['path'],ref['sha256']);b=RP.safe_bytes(p,RP.MAX_PNG);need(RP.sha(b)==ref['sha256'],'nonactor independent mask bytes changed')
        need(b[:8]==b'\x89PNG\r\n\x1a\n' and int.from_bytes(b[16:20],'big')==w and int.from_bytes(b[20:24],'big')==h,'nonactor mask exact canvas required')
        a=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_UNCHANGED);need(a is not None and a.shape==(h,w) and a.dtype==np.uint8 and np.all((a==0)|(a==255)),'binary independent visible/amodal mask required')
        return runs(a==255)
    out={}
    for k,g in geo.items():
        v,a=mask(visible.get(k)),mask(amodal.get(k))
        if g['state']=='out':
            need(not v and not a,'nonactor declared outside has actual observed mask')
            wait(not g.get('unknown'),'outside source geometry/material unresolved')
            v0,a0='PASS','exact source outside and no independently observed pixels'
        else:
            v0,a0=compare_runs(g,v,a,canvas);wait(v0=='PASS',k+': '+a0)
        if require_actual_colour and v:
            need(isinstance(pixels,np.ndarray) and pixels.shape==(h,w,3),'current candidate actual BGR pixels required')
            choose=bits(v,w*h).reshape(h,w)
            if k in sources:
                want=sources[k];need(want.shape==pixels.shape,'independent source color canvas mismatch')
                wait(np.array_equal(pixels[choose],want[choose]),k+': actual visible set/prop not exact independently approved same-view source colors')
            else:
                need(len(g['colours'])==1,'opaque source palette ambiguity')
                wait(np.all(pixels[choose]==np.uint8(g['colours'][0])),k+': actual visible effect/shadow not exact approved opaque color')
        out[k]=dict(source=g['source'],state=g['state'],visible_pixels=PV.area(v),amodal_pixels=PV.area(a),geometry_sha256=digest(g),expected=g,measured_colour=bool(require_actual_colour and v),verdict='PASS')
    return out
