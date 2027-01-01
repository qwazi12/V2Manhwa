"""Ordinary Bloodshot fixed-order auxiliary layer provenance.
This is NOT the depth-ranked optical successor. Only explicitly supported
finite same-view set pixels, hard directional capsule shadow design, and
strictly foreground finite free dust are eligible. Every actual raster
requires distinct independent signed art review of its exact current pixels.
No diagnostic artifact can supply production authority.
"""
import math,re,sys
from pathlib import Path
import numpy as np
from finish import production_cels as PC,production_cel_worker as CW,native_effect_work as NW,native_effect_geometry as NEG,layerplan as LP,planar_shadow as PS
from render import proof_on_record as P,raster_provenance as RPV,request as RQ,native_optical_recipe as OPT,actor_shadow as ASG
from gates import motion_camera as CAM
from world import background_plan as BG
from studio import media_authority as MA,role_output as RO
from film import mux_coordinator as MC
import rendered as RD
DESIGN='ordinary-auxiliary-design';RECIPE='ordinary-auxiliary-recipe';PAINT='ordinary-auxiliary-paint';MODES=(RECIPE,PAINT)
DESIGN_RULE=DESIGN+'-1';RECIPE_RULE=RECIPE+'-1';PAINT_RULE=PAINT+'-1'
OWNER='ordinary-auxiliary-authority';OWNER_RULE=OWNER+'-1';REVIEW='ordinary-auxiliary-design-review';REVIEW_RULE=REVIEW+'-1'
ART='ordinary-auxiliary-art-review';ART_RULE=ART+'-1'
WORKER='render/ordinary_auxiliary.py';EPS=1e-6
READ_MODES=(RECIPE,PAINT,'raster','ledger','candidate','observed-render','visual-video','native-render-visible-acquisition','native-render-frame-observation','native-render-visible-mask','native-render-amodal-job','native-render-amodal-mask','native-render-empty-plate')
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
            need(type(x) is dict and set(x)=={'id','material_source','radius_m','rgba_u8'} and type(x['id']) is str and x['id'] not in seen and type(x['material_source']) is str and x['material_source'] and type(x['radius_m']) in (float,int) and math.isfinite(x['radius_m']) and EPS<x['radius_m']<=.5 and rgba(x['rgba_u8']),'invalid authored finite dust source/size/color');seen.add(x['id'])
    elif mode=='hard-directional-shadow':
        need(set(s)=={'mode','receiver','toward_world','rgba_u8','baseline_excludes_actor_shadow','static_casters'} and type(s['receiver']) is str and s['baseline_excludes_actor_shadow'] is True and rgba(s['rgba_u8']) and s['rgba_u8'][:3]==[0,0,0] and isinstance(s['static_casters'],dict) and all(x in ('opaque','nonblocking') for x in s['static_casters'].values()),'exact source-authored hard shadow light/receiver, no implicit lighting')
        v=np.asarray(s['toward_world'],float);need(v.shape==(3,) and np.isfinite(v).all() and abs(np.linalg.norm(v)-1)<EPS,'invalid unit directional light')
    elif mode=='same-view-set':need(set(s)=={'mode','surface'} and type(s['surface']) is str and s['surface'],'exact finite static set surface')
    else:need(set(s)=={'mode'},'absent actor shadow must carry no fabricated paint')
    return d
def declaration(mode,o):
    need(mode in MODES and RO.matches(o,dict(id=o.get('id'),kind=mode,path='ordinary-auxiliary-recipe.json' if mode==RECIPE else 'ordinary-auxiliary-paint.png')),'exact ordinary auxiliary stage output');return o
def group(rec,ids,mode):
    by={rec[i][1]['kind']:i for i in ids};need(len(by)==len(ids),'duplicate selected auxiliary source')
    want=set(COMMON) if mode==RECIPE else {'renderrequest',RECIPE}
    need(set(by) in (want,want|{'plate','background-plate-catalog'}) if mode==RECIPE else set(by)==want,'wrong exact selected auxiliary source role set')
    return by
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
def exact_inputs(c,m,rec,ids,d):
    MA.active(*READ_MODES)
    from render import native_raster_worker as NRW
    by=group(rec,ids,RECIPE);qid,q,F=NRW.request_scope(m,c,rec,ids)
    M=F['movement'];Pic=F['layerplan'];C=F['camera']
    refs={k:pin(rec[i][1]) for k,i in by.items()}
    plan,stage,world,ro,air,tr,wind=[RPV.jd(rec,by[k]) for k in COMMON[1:-1]]
    need(by['plan-2'] in m._upstream(by['stage']) and by['stage'] in m._upstream(q['inputs']['movement']['id']) and by['world-directives'] in m._upstream(by['air-roster']) and by['air-roster'] in m._upstream(by['air-spec']) and {by['air-spec'],by['air-roster'],q['inputs']['movement']['id']}<=set(PC.selected(rec[by['air-tracks']][1])) and by['air-tracks'] in m._upstream(by['wind-field']),'world/air/plan lineage differs from approved current motion')
    wait(not any(x.get('physical_status')=='HOLD' for x in plan.get('reader',{}).get('source_effects',[])),'source effects remain physically unresolved')
    tracks=NW.checked_air(M,air,tr,wind)
    entities={x['id']:x for x in air['entities']};need(set(entities)==set(tracks)=={x['id'] for x in ro['entities']},'incomplete independent AIR roster')
    design=design_shape(RPV.jd(rec,by[DESIGN]));l,uses=use_scope(q,F,design);i=design['i'];style=design['style'];mode=style['mode']
    rows=[x for x in C['samples'][design['shot']] if x['i']==i];need(len(rows)==1,'exact native camera missing');cam=CAM.read_projection(rows[0],*q['size'])
    body=body_capsules(Pic,M,i)
    if mode=='actor-absent':
        need(not body[l['actor']],'present actor shadow cannot be omitted');geometry=dict(actor=l['actor']);source=None
    else:
        surf=static_geometry(M)
        if mode=='finite-foreground-dust':
            particles=dust_primitives(design,tracks,entities,i,cam,q['size']);foreground(particles,cam,surf,body)
            geometry=dict(primitives=particles,surfaces=surf,body=body);source=None
        else:
            need('plate' in by and 'background-plate-catalog' in by,'exact same-view authored plate and catalog required')
            from policy import POLICY
            pi,cat=by['plate'],by['background-plate-catalog'];catalog,inputs=RPV.plate_catalog(m,rec,cat,RPV.Context(c,POLICY))
            need(pi in catalog and (catalog[pi]['guide_shot'],catalog[pi]['guide_i'])==(design['shot'],i) and catalog[pi]['size']==q['size'] and catalog[pi]['role']=='background-only' and catalog[pi]['actor_placeholders'] is False and all(inputs[k]==q['inputs'][v]['id'] for k,v in [('motion','movement'),('camera','camera'),('plan','layerplan')]),'plate not exact approved actor-free same-view source')
            source=dict(plate=refs['plate'],catalog=refs['background-plate-catalog'])
            if mode=='same-view-set':
                need(style['surface']==l['id'] and style['surface'] in surf,'foreign static set source');geometry=dict(surface=style['surface'],surfaces=surf)
            else:
                need(body[l['actor']] and style['receiver'] in surf and set(style['static_casters'])==set(surf),'present shadow missing complete finite receiver/light/caster geometry')
                for u in uses:
                    z=next(x for x in Pic['expected'][u['rate']][u['n']]['parts'] if x['actor']==l['actor'])
                    drawn=z['drawn_i'];wait(all(M['samples'][drawn]['actors'][l['actor']]['joints'][k]==v for k,v in M['samples'][i]['actors'][l['actor']]['joints'].items()),'held actor drawing differs from physical shadow pose')
                geometry=dict(actor=l['actor'],receiver=style['receiver'],surfaces=surf,body=body)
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
        flat[sel]=plate.reshape(-1,4)[sel]
    else:
        need(isinstance(plate,np.ndarray) and plate.shape==(h,w,4),'current independently approved same-view shadow receiver plate')
        sel=shadow_mask(eye,rays,geometry,style);c=style['rgba_u8'];flat[sel]=[c[2],c[1],c[0],c[3]]
    return out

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
def paint_proof(c,m,rec,id,*,review=True):
    MA.active(*PIXEL_MODES)
    a=rec[id][1];ids=PC.selected(a);by=group(rec,ids,PAINT);PC.approved(c,m,[*ids,*PC.guarded(a)]);doc=current_recipe(c,m,rec,by[RECIPE]);need(doc['request']==pin(rec[by['renderrequest']][1]),'foreign auxiliary request')
    expected=pixels_for(c,m,rec,doc);actual=RPV.decode_image(RPV.stable(rec,id,P.MAX_PNG),doc['size'],'raster')
    need(np.array_equal(actual,expected),'actual auxiliary source pixels differ from exact current finite replay')
    measured=dict(decoded_bgra_sha256=P.sha(actual.tobytes()),visible_pixels=int(np.count_nonzero(actual[:,:,3])),bytes_sha256=a['sha256'])
    if review:require_review(m,id,ART,ART_RULE,'reviewer',reviewer_scope(a,doc,'reviewer',measured))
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
REGISTRY=[dict(id=i,family='ordinary-auxiliary',purpose=v,applies_to=['studio'],inputs=['exact current auxiliary source'],unit='record',tolerance='exact native frame/finite geometry and reviewed source pixel equality',tolerance_source='native geometry and independent exact signed source scope',department='compositing',severity='blocking',checker=WORKER+':'+fn,controls=['ordinary_auxiliary:test_design_and_foreground','ordinary_auxiliary:test_ordinary_runner_given_design'] if i=='OAR-01' else [],no_control_reason='actual reviewed media and independent approval pending owner authorization',faults=['ordinary_auxiliary:test_foreground_hold','ordinary_auxiliary:test_no_authority']) for i,v,fn in [('OAR-01','authored supported finite auxiliary design only','design_gate'),('OAR-02','actual approved source native auxiliary geometry and reviewed intent','recipe_gate'),('OAR-03','actual independent source raster pixel replay and art review','paint_gate')]]
if __name__=='__main__':raise SystemExit('trusted signed ordinary runner only')
