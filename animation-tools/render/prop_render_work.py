"""Exact native moving/resting prop work and conservative composition order.
Numerical only, no raster, mask, rendering or source approval. A full-canvas
isolated owner-approved prop view is linked at its own native rate/frame.
Overlapping projected depth intervals are explicitly unresolved, never a
guessed painter order. Actual registered independent pixels remain mandatory.
"""
import itertools
from pathlib import Path
import numpy as np
from finish import production_cels as PC,production_cel_worker as CW,cel_on_record as CEL
from world import prop_continuity as CONT,prop_production as PPP,background_plan as BG,environment_art_jobs as EJ,environment_art_returns as EAR
from motion import worker as W
from grey3d.motion3_clock import MotionClock
from gates import motion_camera as MC
from studio import media_authority as MA
from assets import historical_character_archive as HA
from render import raster_provenance as RPV,request as RQ
KIND=MODE='prop-render-work'
RULES='prop-render-work-2'
WORKER='render/prop_render_work.py'
EPS=1e-6
MAX_USES=150000
need=PC.need
wait=PC.wait
same=PC.same

def rows_by(rows,key,label):
    d={v[key]:v for v in rows};need(len(d)==len(rows),'duplicate '+label);return d

def projected(points,cam,size):
    V=np.asarray(points,float);need(V.ndim==2 and V.shape[1]==3 and len(V)>0 and np.isfinite(V).all(),'invalid finite prop/occluder geometry')
    # The perspective image of a convex hull entirely beyond near plane
    # is inside the projected convex hull of its vertices. AABB is a
    # conservative superset; never claim visually measured silhouette.
    Q=np.column_stack((V,np.ones(len(V))))@cam['M'].T;z=Q[:,2]
    if np.max(z)<=MC.NEAR:return dict(status='BEHIND_NEAR',bbox=None,depth=None)
    if np.min(z)<=MC.NEAR:return dict(status='NEAR_CLIP_UNKNOWN',bbox=None,depth=None)
    xy=Q[:,:2]/z[:,None];lo=xy.min(0);hi=xy.max(0);w,h=size
    bbox=[float(x) for x in [*lo,*hi]];depth=[float(z.min()),float(z.max())]
    if hi[0]<0 or hi[1]<0 or lo[0]>w or lo[1]>h:return dict(status='OUT',bbox=bbox,depth=depth)
    return dict(status='PROJECTED_CONSERVATIVE',bbox=bbox,depth=depth)

def capsule_box(a,b,r):
    V=np.asarray([a,b],float);need(V.shape==(2,3) and np.isfinite(V).all() and type(r) in (int,float) and np.isfinite(r) and r>0,'missing native actor capsule geometry')
    lo=V.min(0)-r;hi=V.max(0)+r
    return np.asarray(list(itertools.product(*zip(lo,hi))),float)

def order(a,b):
    # Whole-layer order is only established where conservative geometric
    # extents provably separate. Touching/rank-crossing requires independent
    # region-level depth/occlusion evidence.
    if any(d['status']=='NEAR_CLIP_UNKNOWN' for d in (a,b)):return 'UNKNOWN_NEAR_CLIP'
    if any(d['status'] in ('OUT','BEHIND_NEAR') for d in (a,b)):return 'DISJOINT'
    A,B=a['bbox'],b['bbox']
    if A[2]<B[0]-EPS or B[2]<A[0]-EPS or A[3]<B[1]-EPS or B[3]<A[1]-EPS:return 'DISJOINT'
    if a['depth'][1]<b['depth'][0]-EPS:return 'PROP_IN_FRONT'
    if b['depth'][1]<a['depth'][0]-EPS:return 'PROP_BEHIND'
    return 'UNKNOWN_OVERLAPPING_DEPTH'

def mesh(stage,motion):
    props=rows_by(stage['things'],'id','stage prop');objs=rows_by(motion['objects'],'id','native object')
    surfaces=rows_by(motion['surfaces'],'id','native surface');clock=MotionClock.from_motion(motion)
    out={}
    for pid,t in props.items():
        wait(t.get('material') not in (None,'not stated','unknown') and t.get('material_source') is not None,'unknown prop material source '+pid)
        need(t['shape']['kind'] in ('box','prism'),'unsupported native prop shape');need(pid in objs,'missing native prop transform '+pid);o=objs[pid]
        need(type(o['static']) is bool and len(o['transforms'])==(1 if o['static'] else clock.samples_n),'incomplete exact native per-tick prop transforms')
        faces=[f for f in surfaces.values() if f['object']==pid];V,_=CONT.hull_shape(t,faces)
        need(all(f.get('material')==t['material'] for f in faces),'native prop shell/material differs from stage')
        out[pid]=dict(prop=t,object=o,local=V,faces=sorted(f['id'] for f in faces))
    return out

def held_actor_bounds(P,M,X,frame,cam):
    need(set(frame['show'])==set(P['actors']) and {a for a,v in frame['show'].items() if v is not None}==set(M['samples'][frame['i']]['actors']),'missing native actor exposure/presence for prop occlusion')
    out={}
    for actor,draw in frame['show'].items():
        if draw is None:continue
        rows=[r for r in X['drawings'][actor] if r['id']==draw and r['shot']==frame['shot'] and r['i']<=frame['i']<r['until']]
        need(len(rows)==1,'foreign current held actor drawing')
        i=rows[0]['i'];J=M['samples'][i]['actors'][actor]['joints']
        for p in P['actors'][actor]['parts']:
            bounds=projected(capsule_box(J[p['bone'][0]],J[p['bone'][1]],p['width']/2),cam,P['size'])
            need(p['id'] not in out,'duplicate native actor part')
            out[p['id']]=dict(kind='actor-part',actor=actor,drawn_i=i,bounds=bounds)
    return out

def artwork(art,expected,face_ids,guide,parents):
    # Metadata from EAR.native_prop_row + independently current reviewed
    # observation guide. No source labels from a renderer are accepted.
    row=art['row'];pin=art['asset'];need(row['role']=='independent-prop' and pin['kind']==EAR.PROP_KIND and same(row['asset'],{k:pin[k] for k in ('id','version','sha256')}) and same(row['parents'],parents),'foreign source prop art parents')
    need(row['approval']['format']==EAR.NATIVE_OWNER and same(row['approval']['artifact'],pin) and PC.hx(row['approval']['evidence_sha256']) and row['source_refs'],'missing scoped approved prop art identity')
    need(same(row['use'],expected) and same(row['prop'],guide['prop']) and row['scene']==guide['scene'] and row['location']==guide['location'] and same(row['state'],guide['state']),'source prop art belongs to another native use, owner, grip, shape or material')
    need(set(row['surface_ids']) and set(row['surface_ids'])<=set(face_ids) and len(row['surface_ids'])==len(set(row['surface_ids'])),'wrong isolated prop visible face roster')
    need(same(art['guide'],guide),'source prop artwork guide camera/transform/geometry/location/material changed')
    need(same(row['source_refs'],guide['source_refs']),'foreign source reference roster')
    return dict(asset=pin,approval=row['approval'],observed_surface_ids=row['surface_ids'],source_refs=row['source_refs'])

def plan(S,M,C,X,P,T,L,art_rows,parents,refs):
    clock=MotionClock.from_motion(M);clock.require_ticks(M['samples'])
    need(C['parents']==dict(stage_sha256=MC.digest(S),motion_sha256=MC.digest(M)) and M['parents']['stage']==MC.digest(S),'foreign native stage/motion/camera identity')
    need(C['samples_n']==M['samples_n']==T['samples_n'] and C['hz']==M['hz']==T['hz'],'native prop/actor/camera clock mismatch')
    need(T['inputs']['motion_sha256']==W.sha(W.canon(M)),'stale native prop owner/attachment tracks')
    # Independently exact source stage, native solver, persistent ownership
    # and layout roles. A pair of mutually omitted stage/track rows cannot
    # silently turn an actual source prop into a no-props picture answer.
    source_props=EJ.prop_role_roster(M,L,S,T,require_native=True)
    props=mesh(S,M);need(set(props)==set(source_props),'foreign/missing source prop geometry roster')
    rates=P.get('fps');need(type(rates) is list and rates and all(type(r) is int for r in rates) and len(rates)==len(set(rates)) and set(X['rates'])=={str(r) for r in rates},'missing exact requested native prop artwork rate roster')
    need(P['shots']==X['shots'] and [dict(id=v['id'],i=v['i']) for v in C['shots']]==X['shots'],'foreign native camera/held drawing shot partition')
    art_index={}
    for art in art_rows:
        r=art['row'];u=r['use'];key=(u['rate'],u['frame'],u['shot'],u['i'],r['prop']['id']);need(key not in art_index,'ambiguous exact per-use prop artwork');art_index[key]=art
    spent=set();result=[];holds=[]
    for rate in sorted(X['rates'],key=int):
        R=BG.Layout(M,L,P,C,clock,BG.export_rate(int(rate)),*P['size']);step=clock.export_step(int(rate))
        camera={(sid,x['i']):x for sid,rs in C['samples'].items() for x in rs}
        expected=[(s['id'],i) for s in X['shots'] for i in range(*s['i'],step)]
        entries=X['rates'][rate]['frames'];need([(e['shot'],e['i']) for e in entries]==expected,'missing native prop export coverage')
        for n,e in enumerate(entries):
            i,s=e['i'],e['shot'];need(e['n']==n==i//step,'foreign prop export frame index')
            cam=MC.read_projection(camera[s,i],*P['size']);loc=R.shotloc[s]['location'];world=R.geometry(loc,i)
            actor=held_actor_bounds(P,M,X,e,cam)
            visible={};shape={}
            for pid,v in props.items():
                need(pid in R.roles and R.roles[pid]['role']=='prop','prop missing exact registered world location/role')
                if R.roles[pid]['location']!=loc:continue
                rot,pos=CONT.transform(v['object'],i);V=v['local']@rot.T+pos;faces={k:world[k] for k in v['faces']}
                need(set(faces)==set(v['faces']) and all(f['object']==pid and f['role']=='prop' for f in faces.values()),'foreign exact world prop face')
                for k,f in faces.items():
                    local=next(z['local'] for z in M['surfaces'] if z['id']==k)
                    need(np.allclose(np.asarray(local)@rot.T+pos,f['world'],atol=1e-9,rtol=0),'native layout prop face transform differs')
                shape[pid]=projected(V,cam,P['size']);visible[pid]=(V,faces)
            unknown_objects=[o for o,r in R.roles.items() if r['location']==loc and not any(f['object']==o for f in world.values())]
            static={k:dict(kind='set-surface',bounds=projected(f['world'],cam,P['size'])) for k,f in world.items() if f['role']!='prop'}
            for pid,(V,faces) in visible.items():
                need(len(result)<MAX_USES,'prop render work exceeds bounded per-use scope; partition')
                prop=EJ.prop_data(S,T,pid,i,faces);v=props[pid];bound=shape[pid]
                need(prop['mode'] in ('rest','attached'),'unproved free-flight/prop motion not accepted by ordinary prop work')
                u=art_index[(rate,n,s,i,pid)]['row']['use'] if (rate,n,s,i,pid) in art_index else None
                akey=(rate,n,s,i,pid);source=None
                if akey in art_index:
                    # Merge exactly the common fields in the independently
                    # checked original guide; do not invent a new source view.
                    art=art_index[akey];g=art['guide'];state=R.state(loc,i)
                    guide=dict(g,role='prop',identity=pid,scene=R.scene,location=loc,state={k:state[k] for k in ('id','weather','lighting')},camera=cam['M'].tolist(),canvas=P['size'],surfaces=[EJ.surface_row(R,k,f) for k,f in sorted(faces.items())],prop=prop,palette=R.locations[loc]['palette'],actor_placeholders=False,transparent_outside_prop=True)
                    source=artwork(art,u,v['faces'],guide,parents);spent.add(akey)
                occluders={**static,**actor,**{'prop.'+k:dict(kind='prop',bounds=x) for k,x in shape.items() if k!=pid}}
                order_rows=[dict(id=k,kind=z['kind'],relation=order(bound,z['bounds']),bounds=z['bounds'],**({'drawn_i':z['drawn_i']} if 'drawn_i' in z else {})) for k,z in sorted(occluders.items())]
                reasons=[x['id']+':'+x['relation'] for x in order_rows if x['relation'].startswith('UNKNOWN')]+[o+':UNKNOWN_WORLD_GEOMETRY' for o in unknown_objects]
                if bound['status']!='PROJECTED_CONSERVATIVE':reasons.append(bound['status']+': explicit clip/transparent sentinel or independently observed region contract required')
                if source is None:reasons.append('missing independently approved exact isolated prop source view')
                key=dict(rate=rate,frame=n,shot=s,i=i,prop=pid)
                r=dict(clock=key,source=source,owner_state=prop,transform=R.ledger(i)[pid],world_vertices_m=V.tolist(),surface_ids=v['faces'],bounds=bound,order=order_rows,holds=reasons,authority='CONSERVATIVE_NUMERIC_PROP_WORK_ONLY_NO_PIXEL_OR_ART_APPROVAL')
                r['job']=PC.digest(r);result.append(r)
                if reasons:holds.append(dict(clock=key,reasons=reasons))
    need(spent==set(art_index),'unused/foreign prop source-art view')
    # Preserve even known offscreen persistent props. No art is owed here
    # for locations outside ALL current shot locations, but their existence
    # must not be mistaken for a source with no props at all.
    loc={v['id']:v['location'] for v in L['objects']};shot_locations={v['location'] for v in L['shots']}
    from collections import Counter
    uses=Counter(r['clock']['prop'] for r in result)
    expected=Counter()
    for rate in rates:
        step=clock.export_step(rate)
        for shot in P['shots']:
            at=next(v['location'] for v in L['shots'] if v['id']==shot['id'])
            for pid in source_props:
                if loc[pid]==at:expected[pid]+=len(range(*shot['i'],step))
    need(uses==expected and all(uses[pid]>0 if loc[pid] in shot_locations else uses[pid]==0 for pid in source_props),'missing or foreign exact native source prop render use roster')
    roster=[dict(id=pid,location=loc[pid],uses=uses[pid],disposition='SEPARATE_PROP_ART_WORK_REQUIRED' if uses[pid] else 'OUTSIDE_ALL_CURRENT_SHOT_LOCATIONS_NO_PAINT_APPROVAL') for pid in source_props]
    return dict(format=RULES,inputs=refs,rows=result,holds=holds,prop_role_roster=roster,all_numeric_orders_known=not holds,production_release=False,authority='SOURCE_BOUND_NUMERIC_PROP_WORK_NO_RASTER')

def declaration(id):
    need(PC.AD.ident(id),'invalid prop render work ID')
    return dict(id=id,kind=KIND,path=id+'/prop-render-work.json')

def derive(m,c,rec,selected,guards):
    # Callable only through actual registered signed scope; no test seam
    # accepts caller-provided approval dictionaries.
    MA.active(MODE)
    from policy import POLICY
    ids=[i for i in selected if rec[i][1]['kind']!='code']
    roles={k:CEL.one(dict(parents=[{'id':i} for i in ids]),rec,t) for k,t in [('request','renderrequest'),('layout','background-layout'),('physics',PPP.KIND),('stage','stage'),('tracks','actor-state-tracks')]}
    arts=[i for i in ids if rec[i][1]['kind']==EAR.PROP_KIND]
    need(set(ids)=={*roles.values(),*arts},'foreign or missing exact selected prop render sources')
    PC.approved(c,m,[*selected,*guards])
    refs={k:PC.pin(rec[i][1]) for k,i in roles.items()}
    q=RPV.jd(rec,roles['request']);need(not RQ.verify(m,POLICY,q) and not RQ.permitted(m,POLICY,roles['request']),'stale/unapproved current native render request')
    phy=RPV.jd(rec,roles['physics']);need(phy['format']==PPP.FORMAT,'wrong prop physical production scope')
    picked={k:q['inputs'][r]['id'] for k,r in [('motion','movement'),('camera','camera'),('picture','layerplan'),('xsheet','xsheet')]}
    need(set(picked.values())<=m._upstream(roles['request']),'guard-only native geometry from render request')
    for k,i in [('motion',picked['motion']),('camera',picked['camera']),('stage',roles['stage']),('actor_tracks',roles['tracks'])]:
        need(i in PC.selected(rec[roles['physics']][1]) and same(phy['roles'][k],PC.pin(rec[i][1])),'foreign approved prop physical scope '+k)
    need(roles['physics'] in m._all_upstream(roles['request']),'prop physical proof is not exact current request guard')
    F={k:RPV.jd(rec,i) for k,i in picked.items()}
    S,T,L=(RPV.jd(rec,roles[k]) for k in ('stage','tracks','layout'))
    parents={k:EAR.BC.G.pin(rec[i][1]) for k,i in [('motion',picked['motion']),('camera',picked['camera']),('plan',picked['picture']),('layout',roles['layout'])]}
    rows=[]
    for i in arts:
        MA.active(MODE)
        row=EAR.native_prop_row(rec,i,c,m)
        oi=EAR.one(rec,PC.selected(rec[i][1]),EAR.OBS);d=EAR.data(rec,oi)
        need(d['guide']['role']=='prop' and row['source_refs']==d['guide']['source_refs'] and row['asset']==EAR.BC.G.pin(rec[i][1]),'foreign current independently reviewed prop artwork')
        rows.append(dict(row=row,asset=PC.pin(rec[i][1]),guide=d['guide']))
    refs.update({k:PC.pin(rec[i][1]) for k,i in picked.items()});refs['art']=sorted([PC.pin(rec[i][1]) for i in arts],key=lambda x:x['id'])
    return plan(S,F['motion'],F['camera'],F['xsheet'],F['picture'],T,L,rows,parents,refs)

def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'signed prop source read required; code-only mode cannot access private art')
    MA.active(MODE);MA.require(m,project,MODE,declared)
    need(declared==declaration(declared['id']),'wrong exact prop work declaration')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    d=derive(live,c,rec,selected,guards);CW.snapshot_same(live,c,rec,selected,guards)
    raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw})
    f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(f.read_bytes()==raw,'prop work output changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(format=RULES,mode=MODE,output={**declared,'sha256':W.sha(raw)},production_release=False,provider_authorized=False)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def line(rule,v,msg,units):
        return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='native-prop-use',units=units if v=='PASS' else [],missing=units if v!='PASS' else [],observed=msg,expected='current source-approved exact native prop transform, owner, same-view art and conservative composition interval; no actual visual approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        # Before PC.exact or any input/art read.
        MA.active(MODE);HA.require_read_scope(c.m,c.project,c.id,WORKER,MODE)
        m,ctx,rec=CW.selected_tree(c.m,c.root,c.project,PC.selected(a),PC.guarded(a))
        want=derive(m,ctx,rec,PC.selected(a),PC.guarded(a));need(Path(c.file).resolve()==m.file(c.id).resolve() and W.sha(Path(c.file).read_bytes())==a['sha256'] and same(want,CEL.read(c.file)),'edited/stale exact numeric prop work roster')
        CW.snapshot_same(m,ctx,rec,PC.selected(a),PC.guarded(a))
        units=[r['job'] for r in want['rows']]+['out-of-shot:'+r['id'] for r in want['prop_role_roster'] if r['uses']==0] or ['no-props']
        out=[line('PRW-01','PASS',str(len(want['rows']))+' native prop render work uses exactly replayed; no pixels approved',units)]
        if want['holds']:out.append(line('PRW-02','NEEDS REVIEW','unresolved actual layer/depth/art/clip proof; no inferred painter order',[PC.digest(r['clock']) for r in want['holds']]))
        else:out.append(line('PRW-02','PASS','all numerical pair orders or projected disjointness established; actual art/raster/compositor proof still required',units))
        return out
    except (PC.Hold,MA.Refused,HA.Hold,EAR.Hold,EJ.Hold) as e:return [line('PRW-01','NEEDS REVIEW',str(e)[:250],[c.id])]
    except (Exception,SystemExit) as e:return [line('PRW-01','FAIL',str(e)[:250],[c.id])]

REGISTRY=[dict(id=r,family='prop-render',department='render',purpose=p,applies_to=['prop','frame'],checker=WORKER+':gate',inputs=[PPP.KIND,'renderrequest','background-layout','stage','actor-state-tracks',EAR.PROP_KIND],unit='native-prop-use',tolerance='exact native source, finite conservative projected depth extents; unknown holds',tolerance_source='current independently approved world/source geometry and art view',severity='blocking',controls=['f_prop_render_work:test_two_shapes_native_rates','f_prop_render_work:test_known_empty_offscreen_and_missing_source_prop_art'],faults=['f_prop_render_work:test_mutated_geometry_and_source','f_prop_render_work:test_unknown_overlap_and_hold','f_prop_render_work:test_native_role_omission_cannot_claim_empty','f_prop_render_work:test_missing_independent_prop_owner_and_reviewer_remain_blocked','f_prop_render_work:test_code_only_refusal']) for r,p in [('PRW-01','complete exact native prop source work'),('PRW-02','conservative nonoverlapping or ordered composition proof; ambiguous holds')]]
