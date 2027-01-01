"""Ordinary Bloodshot fixed-order auxiliary layer provenance.
This is NOT the depth-ranked optical successor. Only explicitly supported
finite same-view set pixels and strictly foreground finite free dust are
eligible only with current independent source ownership and actor depth.
Present-actor capsule shadow is diagnostic geometry and cannot qualify. Every actual raster
requires distinct independent signed art review of its exact current pixels.
No diagnostic artifact can supply production authority.
"""
import math,re,sys
from pathlib import Path
import numpy as np
from finish import production_cels as PC,production_cel_worker as CW,native_effect_work as NW,native_effect_geometry as NEG,layerplan as LP,planar_shadow as PS
from render import proof_on_record as P,raster_provenance as RPV,request as RQ,native_optical_recipe as OPT,actor_shadow as ASG,native_occlusion_record as N,environment_visual as EV,environment_recipe as ER,source_shadow_proof as SSV
from gates import motion_camera as CAM
from world import background_plan as BG
from studio import media_authority as MA,role_output as RO
from film import mux_coordinator as MC
import rendered as RD
DESIGN='ordinary-auxiliary-design';RECIPE='ordinary-auxiliary-recipe';PAINT='ordinary-auxiliary-paint';MODES=(RECIPE,PAINT)
DESIGN_RULE=DESIGN+'-1';RECIPE_RULE=RECIPE+'-2';PAINT_RULE=PAINT+'-3'
OWNER='ordinary-auxiliary-authority';OWNER_RULE=OWNER+'-1';REVIEW='ordinary-auxiliary-design-review';REVIEW_RULE=REVIEW+'-1'
ART='ordinary-auxiliary-art-review';ART_RULE=ART+'-1'
WORKER='render/ordinary_auxiliary.py';EPS=1e-6
READ_MODES=(RECIPE,PAINT,'raster','ledger','candidate','ordinary-prop-ledger','observed-render','visual-video','native-render-visible-acquisition','native-render-frame-observation','native-render-visible-mask','native-render-amodal-job','native-render-amodal-mask','native-render-empty-plate','ordinary-prop-scene-frame-acquisition','ordinary-prop-rendered','ordinary-prop-scene-frame-proof','ordinary-prop-scene-visible-mask','ordinary-prop-scene-amodal-job','ordinary-prop-scene-amodal-mask','ordinary-prop-scene-empty-plate','ordinary-prop-actor-frame-semantics','ordinary-prop-actor-sequence-semantics','ordinary-prop-visual-story-jobs','ordinary-prop-visual-story-review')
PIXEL_MODES=tuple(x for x in READ_MODES if x!=RECIPE)
COMMON=('renderrequest','plan-2','stage','world-directives','air-roster','air-spec','air-tracks','wind-field',DESIGN)
class Hold(PC.Hold):pass
def need(ok,msg):
    if not ok:raise ValueError(msg)
def wait(ok,msg):
    if not ok:raise Hold(msg)
def sha(x):return P.sha(P.canonical(x))
def pin(a):return RPV.pin(a)
def rgba(x):return type(x) is list and len(x)==4 and all(type(v) is int and 0<=v<=255 for v in x) and x[3]>0
def design_shape(d):
    need(type(d) is dict and set(d)=={'format','layer','shot','i','style','source_note'} and d['format']==DESIGN_RULE and isinstance(d['layer'],str) and bool(d['layer']) and isinstance(d['shot'],str) and bool(d['shot']) and type(d['i']) is int and d['i']>=0 and type(d['source_note']) is str and d['source_note'].strip(),'exact authored auxiliary layer/tick design')
    s=d['style'];need(type(s) is dict and s.get('mode') in ('finite-foreground-dust','actor-absent','hard-directional-shadow','same-view-set'),'unsupported auxiliary design mode')
    mode=s['mode']
    if mode=='finite-foreground-dust':
        need(set(s)=={'mode','particles'} and type(s['particles']) is list and len(s['particles'])<=1024,'finite authored dust styles only')
        seen=set()
        for x in s['particles']:
            need(type(x) is dict and set(x) in ({'id','material_source','radius_m','rgba_u8'},{'id','material_source','radius_m','rgba_u8','visual_source','appearance_basis'}) and type(x['id']) is str and x['id'] not in seen and type(x['material_source']) is str and x['material_source'] and type(x['radius_m']) in (float,int) and math.isfinite(x['radius_m']) and EPS<x['radius_m']<=.5 and rgba(x['rgba_u8']),'invalid authored finite dust source/size/color');seen.add(x['id'])
            if 'visual_source' in x:
                from render import optical_metric_proof as MP
                MP.exact_pin(x['visual_source']);need(x['appearance_basis']=='AUTHOR_OPTICAL_STYLE_NOT_MEASURED_PARTICLE','unsupported authored dust appearance authority')
    elif mode=='hard-directional-shadow':
        need(set(s)=={'mode','receiver','toward_world','rgba_u8','baseline_excludes_actor_shadow','static_casters'} and type(s['receiver']) is str and s['baseline_excludes_actor_shadow'] is True and rgba(s['rgba_u8']) and s['rgba_u8'][:3]==[0,0,0] and isinstance(s['static_casters'],dict) and all(x in ('opaque','nonblocking') for x in s['static_casters'].values()),'exact source-authored hard shadow light/receiver, no implicit lighting')
        v=np.asarray(s['toward_world'],float);need(v.shape==(3,) and np.isfinite(v).all() and abs(np.linalg.norm(v)-1)<EPS,'invalid unit directional light')
    elif mode=='same-view-set':need(set(s)=={'mode','surface'} and type(s['surface']) is str and s['surface'],'exact finite static set surface')
    else:need(set(s)=={'mode'},'absent actor shadow must carry no fabricated paint')
    return d
def declaration(mode,o):
    need(mode in MODES and RO.matches(o,dict(id=o.get('id'),kind=mode,path='ordinary-auxiliary-recipe.json' if mode==RECIPE else 'ordinary-auxiliary-paint.png')),'exact ordinary auxiliary stage output');return o
def role_set(kinds,mode):
    need(mode in MODES,'wrong auxiliary mode')
    core=[k for k in kinds if k not in (N.KIND,SSV.KIND)];n=kinds.count(N.KIND);shadow=kinds.count(SSV.KIND)
    want=set(COMMON) if mode==RECIPE else {'renderrequest',RECIPE}
    need(len(core)==len(set(core)) and (set(core) in (want,want|{'plate','background-plate-catalog'}) and n<=3 and shadow<=3 if mode==RECIPE else set(core)==want and n==shadow==0),'wrong exact selected auxiliary source role set')
def group(rec,ids,mode):
    kinds=[rec[i][1]['kind'] for i in ids];role_set(kinds,mode)
    by={k:i for k,i in zip(kinds,ids) if k not in (N.KIND,SSV.KIND)}
    for role in (N.KIND,SSV.KIND):
        evidence=[i for k,i in zip(kinds,ids) if k==role]
        if evidence:by[role]=evidence
    return by

def surface_mask(runs,n,surface):
    """Exact independent source ownership RLE; no actor or color inference."""
    need(isinstance(runs,list) and n>0,'invalid source ownership roster')
    out=np.zeros(n,bool);i=0
    for row in runs:
        need(isinstance(row,list) and len(row)==2 and type(row[0]) is int and row[0]>0 and i+row[0]<=n and isinstance(row[1],str) and bool(row[1]),'unobserved/foreign source surface or invalid RLE')
        if row[1]==surface:out[i:i+row[0]]=True
        i+=row[0]
    need(i==n,'source ownership mask incomplete');return out

def measured_order(set_mask,set_depth,actors):
    """Ordinary painter puts set BELOW actors. Do not assume a set piece
    is always behind the actor; hidden and crossing source support holds."""
    for support,near,far in actors:
        need(support.shape==near.shape==far.shape==set_mask.shape and support.dtype==bool,'actor metric support canvas differs')
        hit=set_mask&support
        wait(np.all(np.isfinite(near[hit])&np.isfinite(far[hit])&np.isfinite(set_depth[hit])),'unknown actor/set overlap depth')
        wait(np.all((near[hit]>EPS)&(far[hit]>=near[hit])&(far[hit]<set_depth[hit]-EPS)),'set in front of actor or tied depth; ordinary fixed order invalid')

def measured_foreground(primitives,cam,surfaces,actors):
    """Global conservative nearest depth from approved observed actor
    support/metric evidence, not capsules. Finite world bounds remain exact."""
    z=[]
    for pts in surfaces.values():z.extend((np.column_stack([pts,np.ones(len(pts))])@cam['M'].T)[:,2])
    for support,near,far in actors:
        wait(np.all(np.isfinite(near[support])&np.isfinite(far[support])),'unknown actor optical support/depth')
        need(np.all(near[support]>EPS) and np.all(far[support]>=near[support]),'invalid independent actor interval')
        z.extend(near[support])
    wait(z and min(z)>EPS,'finite scene crosses near plane or receiver unknown')
    for p in primitives:
        a=float(cam['M'][2]@np.r_[p['center'],1.]);wait(a-p['radius']>EPS and a+p['radius']<min(z)-EPS,'dust not completely before measured actor/receiver depth; use qualified optical depth ordering')

def exact_ref(rec,p,kind,parents):
    i=p.get('id');need(i in parents and i in rec and p==pin(rec[i][1]) and rec[i][1]['kind']==kind and not rec[i][1]['draft'],'foreign/stale or non-selected independent source role')
    return i

def source_measurements(c,m,rec,by,q,F,uses,mode,plate=None,surface=None):
    """Read only exact independently approved current observation metadata.
    No renderer alpha/depth output can substitute a selected NOC proof.
    Approval replays are upstream, under their own scopes; this consumer
    does not start a new image observer or decode source pixels."""
    from render import native_raster_worker as NRW
    ids=by.get(N.KIND,[]);want={u['rate']:u for u in uses};wait(len(ids)==len(want),'one current independent NOC proof per used native export rate required')
    entries=NRW.native(q,F);size=q['size'];shape=(size[1],size[0]);count=shape[0]*shape[1]
    qpin=pin(rec[by['renderrequest']][1]);seen=set();frames=[]
    for aid in ids:
        a=rec[aid][1];PC.approved(c,m,[aid])
        d=RPV.jd(rec,aid);PC.keys(d,'format request package environment_observation rate shot i actors authority'+(' prop_layers' if 'prop_layers' in d else ''),'independent NOC')
        r=d['rate'];need(r in want and r not in seen,'foreign/repeated native rate observation');seen.add(r);u=want[r]
        need(d['format']==N.FORMAT and d['authority']=='INDEPENDENT_OCCLUSION_MEASUREMENT_ONLY' and d['request']==qpin and (d['shot'],d['i'])==(u['shot'],u['i']) and a.get('frames')==[u['i'],u['i']] and a.get('shot')==u['shot'],'foreign current NOC frame/role')
        par=PC.selected(a);need(qpin['id'] in par,'NOC request not selected')
        pi=exact_ref(rec,d['package'],ER.KIND,par);ei=exact_ref(rec,d['environment_observation'],EV.KIND,par)
        ed=RPV.jd(rec,ei);need(ed['request']==qpin and ed['package']==d['package'] and (ed['rate'],ed['shot'],ed['i'])==(r,u['shot'],u['i']) and ed['authority']=='INDEPENDENT_MEASUREMENT_ONLY','foreign native receiver observation')
        ep=PC.selected(rec[ei][1]);need({qpin['id'],pi}<=set(ep),'receiver package/request not exact selected')
        bg=[x for x in ed['layers'] if x['surface']==EV.BACKGROUND];need(len(bg)==1,'independent background layer observation missing')
        bx=bg[0];bi=exact_ref(rec,bx['measurement'],EV.OBS_KIND,ep);br=exact_ref(rec,bx['raster'],EV.RAW_KIND,ep);bd=RPV.jd(rec,bi)
        need(bd['raster']==bx['raster'] and bd['request']==qpin and bd['package']==d['package'] and (bd['surface'],bd['rate'],bd['shot'],bd['i'])==(EV.BACKGROUND,r,u['shot'],u['i']),'foreign background source measurement')
        wantparts={k[2]:v for k,v in entries.items() if k[:2]==(r,u['n']) and v['layer']['kind']=='part'};rows={x['layer']:x for x in d['actors']};need(set(rows)==set(wantparts) and len(rows)==len(d['actors']),'omitted/duplicate exact native actor part observation')
        actor=[]
        for k,x in rows.items():
            e=wantparts[k];ri=exact_ref(rec,x['raster'],'bloodshot-raster',par);ci=exact_ref(rec,x['coverage'],N.COVER,par);di=exact_ref(rec,x['depth'],N.DEPTH,par)
            cd,dd=RPV.jd(rec,ci),RPV.jd(rec,di)
            for z in (cd,dd):need(z['request']==qpin and z['raster']==x['raster'] and (z['rate'],z['shot'],z['i'],z['layer'])==(r,u['shot'],u['i'],k),'foreign observed actor part/held frame')
            need(dd['coverage']==x['coverage'] and cd['expected_part_sha256']==BG.digest(e['part']),'actor support from another held drawing')
            support=N.binary(cd['support_runs'],shape).ravel();near=N.depth(dd['near_runs'],shape).ravel();far=N.depth(dd['far_runs'],shape).ravel()
            wait(not np.any(support&~N.binary(dd['observed_alpha_known_runs'],shape).ravel()),'actor source alpha ownership unknown')
            # Actual approved metric witness is mandatory on painted support;
            # raw independently observed current NOC gate is not a renderer label.
            if support.any():
                w=cd.get('independent_coverage_witness');v=dd.get('metric_depth_witness');wait(w is not None and v is not None,'actor calibrated metric witness missing')
                need(w['reference']==v['reference'],'actor support and depth use different physical reference')
                ex=exact_ref(rec,v['reference'],'optical-actor-metric-surface-reference',PC.selected(rec[di][1]));need(ex in PC.selected(rec[ci][1]),'actor physical reference not selected by both observations')
                PC.approved(c,m,[ex])
            actor.append((support,near,far))
        need(all(x['raster']['id'] in par for x in rows.values()),'foreign actor raster source')
        if mode=='same-view-set':
            pd=RPV.jd(rec,pi);need(pd['inputs']['background-plate-catalog']==plate['catalog'],'foreign approved source plate catalog')
            matches=[x for x in pd['observations'] if x['asset']==plate['plate']]
            need(len(matches)==1 and (matches[0]['shot'],matches[0]['i'])==(u['shot'],u['i']) and surface in matches[0]['surface_ids'],'source plate is not exact observed same-view material')
            x=matches[0];mask=surface_mask(x['runs'],count,surface);target=surface_mask(bd['geometry']['surface_runs'],count,surface)
            need(np.array_equal(mask,target),'independent source plate set mask differs from exact target ownership')
            depth=EV.unpack_depth(bd['geometry']['depth_runs'],count)
            measured_order(mask,depth,actor)
            frames.append(dict(rate=r,observation=pin(a),environment=d['environment_observation'],package=d['package'],actor_rasters={k:x['raster'] for k,x in rows.items()},mask_sha256=P.sha(mask.tobytes()),metric_depth_sha256=P.sha(EV.V.canonical_depth(depth).tobytes())))
        else:frames.append(dict(rate=r,observation=pin(a),environment=d['environment_observation'],package=d['package'],actor_rasters={k:x['raster'] for k,x in rows.items()},actors=actor))
    return frames

def use_scope(q,F,design):
    from render import native_raster_worker as NW0
    entries=NW0.native(q,F);uses=[]
    for k,x in entries.items():
        e,l=x['entry'],x['layer']
        if (l['id'],e['shot'],e['i'])==(design['layer'],design['shot'],design['i']):uses.append(dict(rate=e['rate'],n=e['n'],i=e['i'],shot=e['shot'],layer=l['id'],drawn_i=None))
    need(uses,'authored auxiliary scope not owed by exact request')
    l=next(x['layer'] for x in entries.values() if x['layer']['id']==design['layer']);style=design['style']['mode']
    need((l['kind']=='effects' and style=='finite-foreground-dust') or (l['kind']=='shadow' and style in ('actor-absent','hard-directional-shadow')) or (l['kind']=='set' and style=='same-view-set'),'foreign auxiliary layer role')
    return l,sorted(uses,key=lambda x:(int(x['rate']),x['n']))
def static_geometry(M):
    surf,moving=LP.surfaces_of(M)
    wait(not moving,'ordinary auxiliary renderer cannot establish moving/attached surface occlusion; use independently qualified depth-ranked optical route')
    need(surf and len({x[0] for x in surf})==len(surf),'complete finite static scene geometry required')
    owners={x['object'] for x in M['surfaces']};wait(all(x['id'] in owners for x in M['objects']),'current world object without independent finite surface geometry')
    for i,pts in surf:BG.polygon(pts,i)
    return {i:pts for i,pts in surf}
def body_capsules(Pic,M,i):
    out={}
    for a,body in Pic['actors'].items():
        absent=any(x['state']=='absent' and x['i'][0]<=i<=x['i'][1] for x in M.get('presence',{}).get(a,[]))
        if absent:out[a]=[];continue
        J=M['samples'][i]['actors'][a]['joints'];out[a]=[]
        for p in body['parts']:
            need(all(k in J for k in p['bone']) and type(p['width']) in (int,float) and p['width']>0,'native caster/capsule geometry missing')
            out[a].append(dict(id=p['id'],a=J[p['bone'][0]],b=J[p['bone'][1]],radius=p['width']/2))
    return out
def foreground(primitives,cam,surf,body):
    """Global conservative depth separation. Unknown/overlap is HOLD, not a
    per-ray alpha gate manufactured by the same effect renderer."""
    M=cam['M'];all_depth=[]
    for pts in surf.values():all_depth.extend((np.column_stack([pts,np.ones(len(pts))])@M.T)[:,2])
    for rows in body.values():
        for p in rows:all_depth.extend([float(M[2]@np.r_[x,1.])-p['radius'] for x in (p['a'],p['b'])])
    wait(all_depth and min(all_depth)>EPS,'scene geometry crosses camera or nearest receiver is unknown')
    if not primitives:return
    for p in primitives:
        z=float(M[2]@np.r_[p['center'],1.]);wait(z-p['radius']>EPS,'effect crosses the near plane')
        wait(z+p['radius']<min(all_depth)-EPS,'effect not wholly in front of every known scene/actor surface; ordinary order invalid')
def dust_primitives(design,tracks,entities,i,cam,size):
    styles={x['id']:x for x in design['style']['particles']};active={k:v for k,v in tracks.items() if v['mode']!='rigid'}
    wait(all(t['kind']=='dust' and t['mode']=='free' for t in active.values()),'unsupported native tether/cloth/leaf/rain or other optical geometry; ordinary raster held')
    need(set(styles)==set(active),'every exact free particle requires one authored source style')
    out=[]
    for k,t in sorted(active.items()):
        s=styles[k];z=t['samples'][i];need(z['i']==i and s['material_source']==t['provenance']['material_source'] and entities[k]['kind']=='dust' and len(z['points_m'])==1,'effect style/material/tick differs')
        p=dict(id=k,center=z['points_m'][0],radius=s['radius_m'],rgba=s['rgba_u8'])
        # Full finite sphere conservative box; a wholly outside sphere owes no
        # visible pixels. Near clip is never treated as outside.
        b=NEG.bounds(dict(primitive='sphere',centers_m=[p['center']],radius_m=p['radius']),cam,size)
        need(isinstance(b,dict),'finite effect projection missing')
        out.append(p)
    return out
def material_scope(c,m,rec,world_id,world,styles,i):
    """Join the already approved WSP exact asset-hash claim, not a free
    material name or arbitrary style source. Shape/color remain explicitly
    authored optical art and require separate owner and reviewer gates."""
    from world import source_proof as WSP
    ids=[j for j in PC.selected(rec[world_id][1]) if rec[j][1]['kind']==WSP.KIND]
    wait(len(ids)==1,'current independent world material ledger missing')
    j=ids[0];PC.approved(c,m,[j]);doc=RPV.jd(rec,j);scope=world['air']['scope'];by={x['id']:(k,x) for k,x in enumerate(scope)}
    need(len(by)==len(scope),'duplicate source material scope')
    claims={x['path']:x for x in doc['claims']};need(len(claims)==len(doc['claims']),'duplicate material claims')
    proof={}
    for s in styles:
        wait('visual_source' in s and s.get('appearance_basis')=='AUTHOR_OPTICAL_STYLE_NOT_MEASURED_PARTICLE','nonempty dust requires independently registered visual/material evidence, not source note or capsule proxy')
        need(s['id'] in by,'foreign native effect source');k,x=by[s['id']]
        path=f'/air/scope/{k}/source_sha256';claim=claims.get(path);wait(claim is not None,'current effect asset material hash claim missing')
        e=claim['evidence'];pin0=e['artifact']
        need(claim['relation']=='artifact-hash' and claim['value_sha256']==WSP.digest(x['source_sha256']) and claim['scope'][0]<=i<claim['scope'][1] and pin0==s['visual_source'] and pin0['sha256']==x['source_sha256'],'stale or foreign exact registered effect source material/visual basis')
        exact_ref(rec,pin0,pin0['kind'],PC.selected(rec[j][1]))
        proof[s['id']]=dict(ledger=pin(rec[j][1]),claim=path,source=pin0,appearance_basis=s['appearance_basis'])
    return proof

def require_shadow_sources(c,m,rec,by,uses):
    want={u['rate']:u for u in uses};n=by.get(N.KIND,[]);s=by.get(SSV.KIND,[])
    wait(len(n)==len(s)==len(want),'present actor shadow needs one exact independently calibrated full source-shadow visibility and NOC proof per native export rate')
    rq=pin(rec[by['renderrequest']][1]);no={}
    for j in n:
        d=RPV.jd(rec,j);r=d['rate'];need(r in want and r not in no and (d['shot'],d['i'])==(want[r]['shot'],want[r]['i']) and d['request']==rq,'foreign independent actor/receiver shadow depth')
        no[r]=pin(rec[j][1])
    seen=set()
    for j in s:
        o=SSV.declared(c,j);r=str(o['fps']);need(r in no and r not in seen,'foreign/repeated independent source shadow rate');seen.add(r)
        u=want[r];SSV.require_frame(m,c,rec,j,rq,no[r],dict(rate=r,shot=u['shot'],i=u['i']))
    # Full geometry/visibility would still not prove encoded opacity, linear
    # radiometry, held source palette or a genuine approved ordinary raster.
    raise Hold('actual source-shadow visibility/light qualified paint consumer unavailable; no capsule-based shadow or invented opacity')

def exact_inputs(c,m,rec,ids,d):
    MA.active(*READ_MODES)
    from render import native_raster_worker as NRW
    by=group(rec,ids,RECIPE);qid,q,F=NRW.request_scope(m,c,rec,ids)
    M=F['movement'];Pic=F['layerplan'];C=F['camera']
    refs={k:([pin(rec[x][1]) for x in i] if k in (N.KIND,SSV.KIND) else pin(rec[i][1])) for k,i in by.items()}
    plan,stage,world,ro,air,tr,wind=[RPV.jd(rec,by[k]) for k in COMMON[1:-1]]
    need(by['plan-2'] in m._upstream(by['stage']) and by['stage'] in m._upstream(q['inputs']['movement']['id']) and by['world-directives'] in m._upstream(by['air-roster']) and by['air-roster'] in m._upstream(by['air-spec']) and {by['air-spec'],by['air-roster'],q['inputs']['movement']['id']}<=set(PC.selected(rec[by['air-tracks']][1])) and by['air-tracks'] in m._upstream(by['wind-field']),'world/air/plan lineage differs from approved current motion')
    wait(not any(x.get('physical_status')=='HOLD' for x in plan.get('reader',{}).get('source_effects',[])),'source effects remain physically unresolved')
    tracks=NW.checked_air(M,air,tr,wind)
    entities={x['id']:x for x in air['entities']};need(set(entities)==set(tracks)=={x['id'] for x in ro['entities']},'incomplete independent AIR roster')
    design=design_shape(RPV.jd(rec,by[DESIGN]));l,uses=use_scope(q,F,design);i=design['i'];style=design['style'];mode=style['mode']
    rows=[x for x in C['samples'][design['shot']] if x['i']==i];need(len(rows)==1,'exact native camera missing');cam=CAM.read_projection(rows[0],*q['size'])
    if mode=='hard-directional-shadow':require_shadow_sources(c,m,rec,by,uses)
    need(SSV.KIND not in by,'unused independent source-shadow proof in non-shadow recipe')
    if mode=='actor-absent':
        absent=any(x['state']=='absent' and x['i'][0]<=i<=x['i'][1] for x in M.get('presence',{}).get(l['actor'],[]))
        need(absent and N.KIND not in by,'present actor shadow cannot be omitted or foreign source supplied');geometry=dict(actor=l['actor']);source=None
    else:
        surf=static_geometry(M)
        if mode=='finite-foreground-dust':
            particles=dust_primitives(design,tracks,entities,i,cam,q['size']);proof=[];materials={}
            if particles:
                materials=material_scope(c,m,rec,by['world-directives'],world,style['particles'],i)
                for row in source_measurements(c,m,rec,by,q,F,uses,mode):
                    measured_foreground(particles,cam,surf,row['actors']);proof.append({k:v for k,v in row.items() if k!='actors'})
            else:need(N.KIND not in by,'unused independent effect depth source')
            geometry=dict(primitives=particles,surfaces=surf,independent_depth=proof,material_sources=materials);source=None
        else:
            need('plate' in by and 'background-plate-catalog' in by,'exact same-view authored plate and catalog required')
            from policy import POLICY
            pi,cat=by['plate'],by['background-plate-catalog'];catalog,inputs=RPV.plate_catalog(m,rec,cat,RPV.Context(c,POLICY))
            need(pi in catalog and (catalog[pi]['guide_shot'],catalog[pi]['guide_i'])==(design['shot'],i) and catalog[pi]['size']==q['size'] and catalog[pi]['role']=='background-only' and catalog[pi]['actor_placeholders'] is False and all(inputs[k]==q['inputs'][v]['id'] for k,v in [('motion','movement'),('camera','camera'),('plan','layerplan')]),'plate not exact approved actor-free same-view source')
            source=dict(plate=refs['plate'],catalog=refs['background-plate-catalog'])
            need(style['surface']==l['id'] and style['surface'] in surf,'foreign static set source')
            proof=source_measurements(c,m,rec,by,q,F,uses,mode,source,style['surface'])
            geometry=dict(surface=style['surface'],surfaces=surf,independent_depth=proof)
    need((source is not None)==('plate' in by),'unused/foreign selected plate source')
    return dict(format=RECIPE_RULE,authority='FINITE_SAME_VIEW_NUMERIC_AUXILIARY_DESIGN_NOT_ART_APPROVAL',input=refs,request=refs['renderrequest'],size=q['size'],layer=l,clock=dict(shot=design['shot'],i=i),uses=uses,style=style,geometry=geometry,camera=rows[0],source=source,production_release=False)

def ray_surfaces(eye,rays,surfaces):
    """Exact nearest finite static ray-plane intersection (numeric only).
    Ties and grazing at polygons' edges are retained, never assigned a depth."""
    best=np.full(len(rays),np.inf);own=np.full(len(rays),-1,int);unknown=np.zeros(len(rays),bool);keys=sorted(surfaces)
    for n,k in enumerate(keys):
        p,norm=BG.polygon(surfaces[k],k);den=rays@norm;ok=np.abs(den)>EPS
        t=np.where(ok,float((p[0]-eye)@norm)/np.where(ok,den,1),np.inf)
        valid=ok&(t>EPS)&np.isfinite(t);pts=eye+rays*np.where(valid,t,0)[:,None];edge=np.zeros(len(rays),bool)
        for a,b in zip(p,np.roll(p,-1,axis=0)):
            v=np.cross(b-a,pts-a)@norm;valid&=v>=-EPS;edge|=abs(v)<=EPS
        front=valid&(t<best-EPS);tie=valid&np.isfinite(best)&(np.abs(np.where(valid,t,0)-np.where(np.isfinite(best),best,1e9))<=EPS)
        unknown[front]=edge[front];unknown|=tie;best[front]=t[front];own[front]=n
    return keys,best,own,unknown

def shadow_mask(eye,rays,geometry,style):
    wait(style['static_casters'].get(geometry['receiver'])=='opaque','nonopaque/unknown receiver material cannot qualify opaque directional shadow')
    keys,depth,own,unknown=ray_surfaces(eye,rays,geometry['surfaces']);receiver=keys.index(geometry['receiver'])
    ii=np.flatnonzero(own==receiver);mask=np.zeros(len(rays),bool)
    if not len(ii):return mask
    pts=eye+rays[ii]*depth[ii,None];v=np.asarray(style['toward_world'],float);p,norm=BG.polygon(geometry['surfaces'][geometry['receiver']],geometry['receiver'])
    wait(norm@v>EPS,'receiver is not lit by approved directional light')
    active={};edges={}
    for actor,parts in geometry['body'].items():
        h=np.zeros(len(ii),bool);edge=h.copy()
        for q in parts:
            a,b=np.array(q['a']),np.array(q['b']);r=q['radius'];far=np.maximum(0,np.maximum((a-pts)@v,(b-pts)@v)+r+EPS)
            hit,e=ASG.capsule_hits(pts,v,a,b,r,far);h|=hit&(far>EPS);edge|=e&(far>EPS)
        active[actor]=h;edges[actor]=edge
    hit=active[geometry['actor']];other=np.zeros(len(ii),bool)
    for k,h in active.items():
        if k!=geometry['actor']:other|=h|edges[k]
    wait(not np.any(hit&other),'overlapping actor shadows require independent optical rank/combine proof')
    block=np.zeros(len(ii),bool);uncertain=unknown[ii]|edges[geometry['actor']]
    for k,s in geometry['surfaces'].items():
        if k==geometry['receiver'] or style['static_casters'][k]=='nonblocking':continue
        p,n=BG.polygon(s,k);h,e=PS.hard_hits(pts,v,p,n);block|=h;uncertain|=e
    wait(not np.any(hit&uncertain),'shadow contact/grazing or unknown receiver overlap requires independent optical solution')
    mask[ii]=hit&~block;return mask

def paint_pixels(doc,plate=None):
    """Future actual renderer; no pixel buffers created in build tests."""
    MA.active(*PIXEL_MODES)
    w,h=doc['size'];cam=CAM.read_projection(doc['camera'],w,h);style=doc['style'];geometry=doc['geometry'];mode=style['mode']
    wait(mode!='hard-directional-shadow','unqualified capsule shadow cannot become production paint')
    need(mode=='actor-absent' or mode=='finite-foreground-dust' and (not geometry['primitives'] or geometry.get('independent_depth') and geometry.get('material_sources')) or mode=='same-view-set' and geometry.get('independent_depth'),'missing exact independent ordinary source depth commitments')
    out=np.zeros((h,w,4),np.uint8)
    if mode=='actor-absent':return out
    rays,_=OPT.ray_grid(cam,[w,h]);eye=cam['eye'];flat=out.reshape(-1,4)
    if mode=='finite-foreground-dust':
        # One exact finite sphere per actual native AIR free dust point; two
        # overlapping alpha surfaces need a distinct optical integration proof.
        used=np.zeros(len(rays),bool)
        for x in geometry['primitives']:
            r=OPT.intervals(eye,rays,dict(primitive='sphere',centers_m=[x['center']],radius_m=x['radius']))
            wait(not np.any(r['unknown']),'finite dust tangent/near-plane ambiguity')
            hit=r['hit'];wait(not np.any(used&hit),'overlapping dust spheres require qualified optical blend; no painter guess')
            c=x['rgba'];flat[hit]=[c[2],c[1],c[0],c[3]];used|=hit
    elif mode=='same-view-set':
        need(isinstance(plate,np.ndarray) and plate.shape==(h,w,4) and np.all(plate[:,:,3]==255),'actual opaque same-view source plate required')
        keys,_,own,unknown=ray_surfaces(eye,rays,geometry['surfaces'])
        sel=own==keys.index(geometry['surface']);wait(not np.any(sel&unknown),'actual finite set pixel depth/edge ties unknown')
        need(all(P.sha(sel.tobytes())==x['mask_sha256'] for x in geometry['independent_depth']),'set projection differs from independent source ownership')
        flat[sel]=plate.reshape(-1,4)[sel]
    else:
        need(isinstance(plate,np.ndarray) and plate.shape==(h,w,4),'current independently approved same-view shadow receiver plate')
        sel=shadow_mask(eye,rays,geometry,style);c=style['rgba_u8'];flat[sel]=[c[2],c[1],c[0],c[3]]
    return out

def ledger_scope(doc,e,by,rec,parts):
    """Consumer must use the exact observed returned actor rasters and
    receiver source, not merely another valid raster at the same frame."""
    mode=doc['style']['mode']
    if mode=='actor-absent' or mode=='finite-foreground-dust' and not doc['geometry']['primitives']:return
    rows=[x for x in doc['geometry'].get('independent_depth',[]) if x['rate']==e['rate']]
    need(len(rows)==1,'missing independent ordinary layer proof for ledger rate')
    x=rows[0];actors={l['id']:pin(rec[by[l['id']]['raster']['id']][1]) for l in parts if l['kind']=='part'}
    need(x['actor_rasters']==actors,'actual ledger uses actor raster not independently measured for auxiliary order')
    bg=[l['id'] for l in parts if l['kind']=='background'];need(len(bg)==1,'exact native background role')
    ba=rec[by[bg[0]]['raster']['id']][1];parents=PC.selected(ba)
    plate=[i for i in parents if rec[i][1]['kind']=='plate'];catalog=[i for i in parents if rec[i][1]['kind']=='background-plate-catalog']
    need(len(plate)==len(catalog)==1,'actual ledger background source pair missing')
    pi=exact_ref(rec,x['package'],ER.KIND,[x['package']['id']]);pd=RPV.jd(rec,pi)
    need(pd['inputs']['background-plate-catalog']==pin(rec[catalog[0]][1]),'actual ledger background catalog differs from observed receiver')
    matches=[z for z in pd['observations'] if z['asset']==pin(rec[plate[0]][1]) and (z['shot'],z['i'])==(e['shot'],e['i'])]
    need(len(matches)==1,'actual ledger background plate not exact independently observed same-view source')
    if mode=='same-view-set':need(doc['source']==dict(plate=pin(rec[plate[0]][1]),catalog=pin(rec[catalog[0]][1])),'actual set source differs from independently observed background')
def reviewer_scope(a,doc,role,actual=None):
    return dict(artifact=pin(a),recipe_sha256=sha(doc),inputs=doc['input'],layer=doc['layer'],clock=doc['clock'],uses=doc['uses'],style=doc['style'],geometry_sha256=sha(doc['geometry']),source=doc['source'],actual=actual,authority=role)
def require_review(m,id,gate,rv,role,scope):
    v=m.verdict(id,gate,rv)
    wait(v and v['verdict']=='PASS' and not m._signed(v,role,action='verdict',i=id,gate=gate,rule_version=rv,finding='',decision='PASS',evidence=v['evidence']),'independent '+role+' exact auxiliary review absent')
    need(v['evidence']==[dict(rule=gate,verdict='PASS',observed='exact same-view auxiliary source scope reviewed',scope=scope)],'wrong auxiliary signed review scope')
    from studio import signer as SG
    f=m._facts(action='verdict',i=id,gate=gate,rule_version=rv,finding='',decision='PASS',evidence=v['evidence'],who=v['by'],key=v['key_id'],event=v['event'],time=v['time'])
    need(SG.verify(f,v['sig'],m.trust,role)==role,'wrong independent auxiliary approval role')
    return v['key_id']
def current_recipe(c,m,rec,id,*,review=True):
    MA.active(*READ_MODES)
    a=rec[id][1];need(a['kind']==RECIPE and not a.get('draft'),'exact non-diagnostic auxiliary recipe required')
    ids=PC.selected(a);PC.approved(c,m,[*ids,*PC.guarded(a)]);doc=exact_inputs(c,m,rec,ids,None);need(P.exact(doc,RPV.jd(rec,id)),'current recipe differs from independent world replay')
    if review:
        x=require_review(m,id,OWNER,OWNER_RULE,'owner',reviewer_scope(a,doc,'owner'))
        y=require_review(m,id,REVIEW,REVIEW_RULE,'reviewer',reviewer_scope(a,doc,'reviewer'))
        need(x!=y,'owner cannot substitute independent auxiliary design reviewer')
    return doc
def pixels_for(c,m,rec,recipe):
    MA.active(*PIXEL_MODES)
    plate=None
    if recipe['source']:
        r=recipe['source']['plate'];need(pin(rec[r['id']][1])==r,'stale exact receiver plate')
        plate=RPV.decode_image(RPV.stable(rec,r['id'],P.MAX_PNG),recipe['size'],'plate')
    return paint_pixels(recipe,plate)
def paint_review(m,id,a,recipe_id,recipe_artifact,doc,measured):
    from studio import source_review_identity as SRI
    owner=require_review(m,recipe_id,OWNER,OWNER_RULE,'owner',reviewer_scope(recipe_artifact,doc,'owner'))
    reviewer=require_review(m,id,ART,ART_RULE,'reviewer',reviewer_scope(a,doc,'reviewer',measured))
    return SRI.apart(reviewer,owner)

def paint_proof(c,m,rec,id,*,review=True):
    MA.active(*PIXEL_MODES)
    a=rec[id][1];ids=PC.selected(a);by=group(rec,ids,PAINT);PC.approved(c,m,[*ids,*PC.guarded(a)]);doc=current_recipe(c,m,rec,by[RECIPE]);need(doc['request']==pin(rec[by['renderrequest']][1]),'foreign auxiliary request')
    expected=pixels_for(c,m,rec,doc);actual=RPV.decode_image(RPV.stable(rec,id,P.MAX_PNG),doc['size'],'raster')
    need(np.array_equal(actual,expected),'actual auxiliary source pixels differ from exact current finite replay')
    measured=dict(decoded_bgra_sha256=P.sha(actual.tobytes()),visible_pixels=int(np.count_nonzero(actual[:,:,3])),bytes_sha256=a['sha256'])
    if review:paint_review(m,id,a,by[RECIPE],rec[by[RECIPE]][1],doc,measured)
    return doc,measured,actual

def output(c,mode):
    a=c.m.d['artifacts'][c.id];hits=[s for s in c.project['stages'] if len(s.get('makes',[]))==1 and s['makes'][0]['id']==c.id]
    need(len(hits)==1 and hits[0].get('run')==['{py}',WORKER,mode] and not hits[0].get('diagnostic'),'exact ordinary auxiliary in-process stage')
    return declaration(mode,hits[0]['makes'][0])
def row(c,rule,v,msg,rv,kind='measured'):
    a=c.m.d['artifacts'][c.id];return RD.finding(rule,v,str(msg)[:400],'current exact ordinary auxiliary role, proof and independent art scope',entity=c.id,units=[c.id] if v=='PASS' else [],required=[c.id],unit='record',artifact=(c.id,a['sha256'],a['version'],a['fp']),checker=(WORKER,rv),kind=kind)
def design_gate(c):
    try:
        rec=PC.exact(c.m,c,c.id);a=rec[c.id][1];need(not a['parents'] and not a.get('guard_parents'),'authored auxiliary design is explicit given source')
        design_shape(RPV.jd(rec,c.id));return [row(c,'OAR-01','PASS','exact finite authored design declaration, no artwork authority',DESIGN_RULE)]
    except Exception as e:return [row(c,'OAR-01','FAIL',e,DESIGN_RULE)]
def recipe_gate(c):
    try:
        MA.active(RECIPE);output(c,RECIPE);rec=PC.exact(c.m,c,c.id);current_recipe(c,c.m,rec,c.id)
        return [row(c,'OAR-02','PASS','current exact source/geometry and independent owner/reviewer signed design',RECIPE_RULE)]
    except (Hold,PC.Hold) as e:return [row(c,'OAR-02','NEEDS REVIEW',e,RECIPE_RULE,'declared')]
    except Exception as e:return [row(c,'OAR-02','FAIL',e,RECIPE_RULE)]
def paint_gate(c):
    try:
        MA.active(PAINT);output(c,PAINT);rec=PC.exact(c.m,c,c.id);paint_proof(c,c.m,rec,c.id)
        return [row(c,'OAR-03','PASS','actual exact independent decoded finite auxiliary raster and independent reviewer scope',PAINT_RULE)]
    except (Hold,PC.Hold) as e:return [row(c,'OAR-03','NEEDS REVIEW',e,PAINT_RULE,'declared')]
    except Exception as e:return [row(c,'OAR-03','FAIL',e,PAINT_RULE)]
def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    MA.active(mode);need(approved_media is True,'code-only hold');d=declaration(mode,declared);p=CW.attempt_folder(m,output)
    live,c,rec=CW.selected_tree(m,root,project,selected,guards);PC.approved(c,live,[*selected,*guards]);need(all(rec[i][1]['kind']=='code' for i in guards),'only exact implementation guards accepted')
    if mode==RECIPE:doc=exact_inputs(c,live,rec,selected,None);raw=P.canonical(doc)
    else:
        by=group(rec,selected,PAINT);doc=current_recipe(c,live,rec,by[RECIPE]);need(doc['request']==pin(rec[by['renderrequest']][1]),'wrong exact paint request')
        arr=pixels_for(c,live,rec,doc)
        import cv2
        ok,enc=cv2.imencode('.png',arr,[cv2.IMWRITE_PNG_COMPRESSION,3]);need(ok,'actual auxiliary lossless encoding failed')
        raw=enc.tobytes();need(len(raw)<=P.MAX_PNG and np.array_equal(RPV.decode_image(raw,doc['size'],'raster'),arr),'staged decoded pixels differ')
    CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode);q=MC.target(p,d);MC.create_parent(p,q)
    with q.open('xb') as f:f.write(raw)
    MC.assert_only(p,q)
    return dict(format=RECIPE_RULE if mode==RECIPE else PAINT_RULE,mode=mode,release=False,provider_authorized=False,selected=MC.selected_pins(rec,selected),guards=MC.selected_pins(rec,guards),output=dict(d,sha256=P.sha(raw),bytes=len(raw)))
REGISTRY=[dict(id=i,family='ordinary-auxiliary',purpose=v,applies_to=['studio'],inputs=['exact current auxiliary source'],unit='record',tolerance='exact native frame/finite geometry and reviewed source pixel equality',tolerance_source='native geometry and independent exact signed source scope',department='compositing',severity='blocking',checker=WORKER+':'+fn,controls=['ordinary_auxiliary:test_design_and_foreground','ordinary_auxiliary:test_ordinary_runner_given_design'] if i=='OAR-01' else [],no_control_reason='actual reviewed media and independent approval pending owner authorization',faults=['ordinary_auxiliary:test_foreground_hold','ordinary_auxiliary:test_no_authority','ordinary_auxiliary:test_independent_metric_foreground_and_set_order','ordinary_auxiliary:test_ledger_exact_source_swap']) for i,v,fn in [('OAR-01','authored supported finite auxiliary design only','design_gate'),('OAR-02','actual approved source native auxiliary geometry and reviewed intent','recipe_gate'),('OAR-03','actual independent source raster pixel replay and art review','paint_gate')]]
REGISTRY[-1]['faults'] += ['source_review_identity:test_aux_paint_distinct_owner']
if __name__=='__main__':raise SystemExit('trusted signed ordinary runner only')
