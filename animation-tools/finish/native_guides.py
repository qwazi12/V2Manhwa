"""Native numerical guides and Blender-compatible scene descriptions, no render.

Two poses are explicit: the physical native sample, and the exposure's held
drawing sample through that sample's camera. Actor capsule/finite polygon
depth queries are diagnostic only; no final silhouette/paint is inferred.
The legacy chapter-specific renderer is intentionally not a backend here.
"""
import math,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'gates'),str(ROOT/'finish')]
from manifest import Manifest
from finish import cel_on_record as CEL
from motion import stage as ST
from world import background_plan as BG
import motion_camera as MC,layerplan as LP,xsheet as XS,rendered as RD
from assets import pack_gate as PG
from grey3d.motion3_clock import MotionClock

RULES='native-guides-9'
FORMAT='native-guide-scene-1'
KIND='native-guides'
NUMERICAL_KIND='native-guide-numerical-record'
EPS=1e-7
NEAR=.05
# Proper active rotation, det +1: RH y-up metres to Blender z-up metres.
B2Z=np.array([[1,0,0],[0,0,-1],[0,1,0]],float)
MAX_SAMPLES=512 # bounded per request; larger scenes use explicit scoped ranges
MAX_BYTES=48*1024*1024
SCOPE='native-guide-scope-1'
GUIDE_CODE_FILES=(
    'finish/native_guides.py','finish/cel_on_record.py','finish/xsheet.py','finish/layerplan.py',
    'gates/motion_camera.py','gates/rendered.py','world/background_plan.py','assets/pack_gate.py',
    'motion/stage.py','motion/worker.py','grey3d/motion3_clock.py',
)
GRID=(12,7) # sparse depth queries, not pixel coverage

def guide_code_paths():
    # Same conservative static closure the ordinary runner registers, including
    # qualified modules and bare-name aliases. Recompute from actual current
    # code; explicit primary dependencies must still be present.
    from studio.code_closure import closure
    paths=closure(ROOT/'finish/native_guides.py',ROOT,{'out','archive','audit','projects'})
    required={(ROOT/x).resolve() for x in GUIDE_CODE_FILES}
    if not required<=paths:raise ValueError('native guide implementation closure omits primary module')
    return sorted(paths)

def need(ok,msg):
    if not ok:raise ValueError(msg)
def same(a,b):return CEL.same(a,b)
def index(rows,label):return MC.index(rows,label)
def exact_stage(S,M):
    bad=ST.problems(S,tuple(ST.VERB.values()))
    need(not bad,'unresolved/unsupported stage: '+'; '.join(bad[:5]))
    clock=ST.clock(S)
    mc=MotionClock.from_motion(M)
    need((clock.hz,clock.samples_n)==(mc.hz,mc.samples_n) and M.get('basis')=='rh-yup-m' and M.get('format')=='motion-3','native stage/motion clock/basis mismatch')
    need(M.get('parents',{}).get('stage')==MC.digest(S),'motion is not bound to this stage')
    people=index(S['people'],'stage people')
    need(set(people)==set(M['skeletons']),'stage/motion actor roster differs')
    need(type(M.get('samples_n')) is int and [q['i'] for q in M['samples']]==list(range(clock.samples_n)),'native sample gap')
    presence=M.get('presence',{})
    need(set(presence)==set(people),'missing/foreign actor presence track')
    for w,L in presence.items():
        nxt=0
        for r in L:
            z=r.get('i');need(isinstance(z,list) and len(z)==2 and all(type(k) is int for k in z)
                and z[0]==nxt and z[0]<=z[1]<clock.samples_n and r.get('state') in ('present','absent')
                and isinstance(r.get('reason'),str) and r['reason'].strip(),'invalid actor presence partition '+w)
            nxt=z[1]+1
        need(nxt==clock.samples_n,'incomplete actor presence partition '+w)
    for q in M['samples']:
        aa=q.get('actors',{});need(isinstance(aa,dict) and set(aa)<=set(people),'foreign native actor')
        for w,L in presence.items():
            r=next(r for r in L if r['i'][0]<=q['i']<=r['i'][1])
            need(r['state']=='absent' or w in aa,'present actor missing from native sample '+w)
    objects=index(M['objects'],'motion objects');stageobjs=index(S['objects'],'stage objects');props=index(S['things'],'stage props')
    need(set(objects)==set(stageobjs)|set(props),'missing or foreign world object')
    surfaces=index(M['surfaces'],'motion surfaces')
    expected=index(S['surfaces'],'stage surfaces')
    for sid,v in expected.items():need(surfaces.get(sid)==v,'static surface differs from current stage '+sid)
    for oid,o in objects.items():
        need(type(o.get('static')) is bool and len(o['transforms'])==(1 if o['static'] else clock.samples_n),'missing exact object transform track '+oid)
        for t in o['transforms']:
            MC.arr(t['p'],(3,),'object position');MC.rot(t['q'])
        if oid in stageobjs:
            p=stageobjs[oid];need(o['static'] and same(o['transforms'],[dict(p=p['p'],q=p['q'])]),'static world moved or geometry stale '+oid)
    # Actual solver's finite prism shape, not a guessed mesh or infinite plane.
    for oid,t in props.items():
        sh=t['shape']
        if sh['kind']=='box' and abs(sh['size'][0]-sh['size'][2])>1e-9:
            # Independent exact finite cuboid reconstruction, NOT a circular
            # approximation and NOT an acceptance of a manipulated rectangle.
            sx,h,sz=sh['size'];n=4;corners=((sx/2,sz/2),(-sx/2,sz/2),(-sx/2,-sz/2),(sx/2,-sz/2))
            need(objects[oid]['static'] and 'surface' in t['at'] and all(not (c.get('a',{}).get('object')==oid or c.get('b',{}).get('object')==oid) for c in M.get('contacts',[])),'rectangular passive prop contact or motion remains unsupported')
            def v(j,y):x,z=corners[j%n];return [x,y,z]
        else:
            if sh['kind']=='box':rc=math.hypot(sh['size'][0],sh['size'][2])/2;h=sh['size'][1];n=4
            else:rc,h,n=sh['radius'],sh['height'],sh['sides']
            def v(j,y):a=2*math.pi*(j+.5)/n;return [rc*math.cos(a),y,rc*math.sin(a)]
        polys={f'{oid}_side{j}':[v(j-1,0),v(j-1,h),v(j,h),v(j,0)] for j in range(n)}
        polys[f'{oid}_top']=[v(j,h) for j in range(n)][::-1];polys[f'{oid}_base']=[v(j,0) for j in range(n)]
        for sid,p in polys.items():
            need(sid in surfaces and surfaces[sid]['object']==oid and same(surfaces[sid]['local'],np.round(p,6).tolist()),'prop surface missing/changed '+sid)
            need(surfaces[sid]['material']==t.get('material','not stated'),'prop surface material changed '+sid)
            expected[sid]=surfaces[sid]
    need(set(expected)==set(surfaces),'unregistered world surface')
    for sid,x in surfaces.items():BG.polygon(x['local'],sid)
    return clock,people,objects,surfaces,props

def camera_description(row,w,h,sensor):
    v=MC.read_projection(row,w,h); M=v['M']
    need(type(sensor) in (int,float) and math.isfinite(sensor) and sensor>0,'invalid camera sensor')
    # Blender camera local axes right / up / backward, then native→Z-up.
    R=B2Z@np.column_stack((v['r'],-v['down'],-v['d']))
    need(np.max(abs(R.T@R-np.eye(3)))<1e-6 and abs(np.linalg.det(R)-1)<1e-6,'invalid Blender basis')
    T=np.eye(4);T[:3,:3]=R;T[:3,3]=B2Z@v['eye']
    lens=sensor*v['k']/w
    return v,dict(matrix_world=T.tolist(),lens_mm=lens,sensor_width_mm=sensor,sensor_fit='HORIZONTAL',
                  resolution=[w,h],pixel_aspect=[1,1],clip_start_m=NEAR,
                  projection_matrix=M.tolist(),basis='blender-rh-zup-m',clip_end_m=None)

def point(cam,p,w,h):
    q=cam['M']@np.r_[p,1.]
    if q[2]<=NEAR:return dict(depth_m=float(q[2]),pixel=None,state='behind_or_near_clip')
    uv=q[:2]/q[2];return dict(depth_m=float(q[2]),pixel=uv.tolist(),state='inside' if 0<=uv[0]<w and 0<=uv[1]<h else 'outside')

def sphere_hits(o,d,c,r):
    v=o-c; b=float(v@d); q=b*b-float(v@v)+r*r
    return [] if q<0 else [-b-math.sqrt(max(0,q)),-b+math.sqrt(max(0,q))]
def capsule_hit(o,d,a,b,r):
    """Nearest positive distance along unit ray through finite capsule."""
    ab=b-a; length=float(np.linalg.norm(ab));hits=[]
    if length<EPS: hits=sphere_hits(o,d,a,r)
    else:
        axis=ab/length;v=o-a; dp=d-axis*(d@axis);vp=v-axis*(v@axis)
        A=float(dp@dp);B=float(dp@vp);C=float(vp@vp)-r*r
        if A>EPS and B*B-A*C>=0:
            for t in ((-B-math.sqrt(max(0,B*B-A*C)))/A,(-B+math.sqrt(max(0,B*B-A*C)))/A):
                if 0<=float((v+t*d)@axis)<=length:hits.append(t)
        for c,side in ((a,-1),(b,1)):
            for t in sphere_hits(o,d,c,r):
                if side*float((o+t*d-c)@axis)>=-EPS:hits.append(t)
    return min((t for t in hits if t>EPS),default=None)

def world_at(objects,surfaces,props,i,cam,w,h):
    out={};mesh=[];polys={}
    for oid,o in objects.items():
        t=o['transforms'][0 if o['static'] else i];R=MC.rot(t['q']);p=np.array(t['p'],float)
        P=[]
        for sid,s in surfaces.items():
            if s['object']!=oid:continue
            local,normal=BG.polygon(s['local'],sid);world=local@R.T+p
            polys[sid]=(world,R@normal)
            row=dict(id=sid,material=s['material'],friction=s['friction'],local_m=s['local'],world_m=world.tolist(),projected=[point(cam,q,w,h) for q in world])
            P.append(row)
            mesh.append(dict(id=sid,object=oid,primitive='finite_polygon',vertices_blender_m=(world@B2Z.T).tolist(),face=list(range(len(world))),material=s['material']))
        need(P,'world object has no finite geometry '+oid)
        out[oid]=dict(static=o['static'],transform=t,surfaces=P,role='prop' if oid in props else 'set',
                      shape=props[oid]['shape'] if oid in props else None,mass=props[oid]['mass'] if oid in props else None)
    return out,mesh,polys

def actor_at(M,parts,i,shown,cam,w,h):
    physical={};guide={};caps=[];mesh=[];drawing_caps=[];drawing_mesh=[]
    for a,rows in parts.items():
        present=not any(q['state']=='absent' and q['i'][0]<=i<=q['i'][1] for q in M.get('presence',{}).get(a,[]))
        actual=M['samples'][i]['actors'].get(a)
        need(not present or actual is not None,'present actor missing native joints '+a)
        physical[a]=dict(present=present,joints=None,parts=[])
        guide[a]=dict(drawn_i=shown.get(a),joints=None,parts=[])
        if not present:
            need(shown.get(a) is None,'absent actor has an exposure')
            continue
        need(shown.get(a) is not None,'present actor missing exposure')
        for dest,k,isphysical in ((physical[a],i,True),(guide[a],shown[a],False)):
            row=M['samples'][k]['actors'].get(a);need(row is not None,'drawing sample missing actor')
            J={j:MC.arr(v,(3,),a+' joint '+j) for j,v in row['joints'].items()}
            dest['joints']={j:dict(world_m=v.tolist(),**point(cam,v,w,h)) for j,v in J.items()}
            for p in rows:
                need(all(j in J for j in p['bone']),'part lacks exact native joints '+p['id'])
                u,v=[J[j] for j in p['bone']];r=float(p['radius_exact'])
                need(math.isfinite(r) and r>0,'invalid capsule radius')
                pr=dict(id=p['id'],side=p['side'],part=p['name'],a_m=u.tolist(),b_m=v.tolist(),radius_m=r,
                        endpoint_pixels=[point(cam,u,w,h),point(cam,v,w,h)])
                dest['parts'].append(pr)
                target_mesh,target_caps=(mesh,caps) if isphysical else (drawing_mesh,drawing_caps)
                target_mesh.append(dict(id=p['id'],actor=a,primitive='capsule',a_blender_m=(B2Z@u).tolist(),b_blender_m=(B2Z@v).tolist(),radius_m=r))
                target_caps.append((p['id'],u,v,r))
    return physical,guide,mesh,caps,drawing_mesh,drawing_caps

def depth_queries(cam,polys,caps,w,h):
    eye=cam['eye'];inv=np.linalg.inv(cam['M'][:,:3]);out=[]
    for yy in range(GRID[1]):
        for xx in range(GRID[0]):
            px=[(xx+.5)*w/GRID[0],(yy+.5)*h/GRID[1]]
            d=MC.unit(inv@np.array([*px,1.]))
            hits=[]
            for sid,(poly,n) in polys.items():
                den=float(n@d)
                if abs(den)<=EPS:continue
                t=float(n@(poly[0]-eye)/den)
                if t>EPS and BG.inside(poly,n,eye+t*d):hits.append((t,sid,'surface'))
            for pid,a,b,r in caps:
                t=capsule_hit(eye,d,a,b,r)
                if t is not None:hits.append((t,pid,'actor-part'))
            hits=sorted((float(t*(d@cam['d'])),s,k) for t,s,k in hits if t*(d@cam['d'])>NEAR)
            out.append(dict(pixel=px,hits=[dict(id=s,kind=k,depth_m=t) for t,s,k in hits],
                            nearest_ambiguous=len(hits)>1 and hits[1][0]-hits[0][0]<=EPS))
    return out

def derive(c,m,rec,a,documents=None):
    read_input=lambda i:documents[i] if documents is not None else CEL.read(rec[i][0])
    ids={k:CEL.one(a,rec,kind) for k,kind in {'stage':'stage','motion':'motion','camera':'camera','xsheet':'xsheet','plan':'picture-plan'}.items()}
    S,M,C,X,P=[read_input(ids[k]) for k in ('stage','motion','camera','xsheet','plan')]
    clock,people,objects,surfaces,props=exact_stage(S,M)
    CEL.require_parent(rec[ids['motion']][1],[ids['stage']],'movement')
    CEL.require_parent(rec[ids['camera']][1],[ids['stage'],ids['motion']],'camera')
    CEL.require_parent(rec[ids['xsheet']][1],[ids['motion']],'xsheet')
    CEL.require_parent(rec[ids['plan']][1],[ids[k] for k in ('motion','camera','xsheet')],'plan')
    if m is None:
        # The old immutable snapshot CLI is strictly diagnostic; it has no
        # manifest to witness canonical actor adoption. Only the existing
        # exact actor==skeleton-name numeric fixture path is permitted.
        from motion import layout_approved as AAG
        need(c is None and documents is not None and not any(x[1]['kind'] in ('metric-layout',AAG.CONSTRAINT,AAG.REVIEW,'asset-pack') for x in rec.values()),'canonical actor mapping needs actual live registered witness')
        identity={}
    else:identity=CEL.actor_scope(c,m,rec,ids['motion'],M)
    local=None
    if m is not None:
        from finish import scene_ordinary_visual_scope as OVS
        local=OVS.verify(c,m,rec,ids['motion'],ids['camera'],ids['xsheet'],ids['plan'],M,identity)
    skels={};skids={}
    for j in CEL.direct(a,rec,'skeleton'):
        d=read_input(j);matches=[w for w,x in M['skeletons'].items() if x['sha256']==rec[j][1]['sha256']]
        need(len(matches)==1 and matches[0] not in skels,'foreign/duplicate skeleton')
        w=matches[0];need(d.get('format')=='skeleton-1' and d.get('basis')=='rh-yup-m' and d.get('species')=='human' and d.get('character')==CEL.asset_actor(w,identity),'unsupported/wrong skeleton')
        if local is not None:need(identity[w]['rig']==CEL.pin(rec[j][1]),'guide selected foreign same-byte local actor rig')
        skels[w]=d;skids[w]=j
    need(set(skels)==set(people),'missing exact skeleton')
    CEL.require_parent(rec[ids['motion']][1],skids.values(),'motion skeleton')
    CEL.require_parent(rec[ids['plan']][1],skids.values(),'plan skeleton')
    pids=CEL.direct(a,rec,'asset-pack')
    packs=CEL.available_packs(c,m,a,rec,M,identity) if pids else {}
    hashes={k:rec[ids[k]][1]['sha256'] for k in ids};hashes['skeletons']={w:rec[j][1]['sha256'] for w,j in skids.items()}
    need(C.get('format')=='camera-1' and C.get('basis')=='rh-yup-m' and C.get('parents')==dict(stage_sha256=MC.digest(S),motion_sha256=MC.digest(M)),'camera semantic parent binding differs')
    W,H=P['size'];need(type(W) is int and type(H) is int and 16<=W<=3840 and 16<=H<=2160 and [C.get('width'),C.get('height')]==[W,H],'camera/canvas mismatch')
    shots={v['id']:v['i'] for v in S['shots']};need(set(C['samples'])==set(shots),'camera has foreign/missing shot')
    need(C.get('hz')==[clock.hz.numerator,clock.hz.denominator] and C.get('samples_n')==clock.samples_n,'camera native clock metadata differs')
    for sid,(lo,hi) in shots.items():
        for r in MC.ticks(C['samples'][sid],lo,hi):MC.read_projection(r,W,H)
    xs_source=None;xs_shots=S
    if 'source_semantics' in X:
        xrec=rec[ids['xsheet']][1];plans=CEL.direct(xrec,rec,'plan-2');shs=CEL.direct(xrec,rec,'shot-plan')
        need(len(plans)==len(shs)==1 and plans==CEL.direct(rec[ids['motion']][1],rec,'plan-2'),'exact selected semantic exposure source/shot lineage')
        xs_source=read_input(plans[0]);xs_shots=read_input(shs[0])
    F=XS.check(X,M,xs_shots,hashes['motion'],source_plan=xs_source);need(F and all(x['verdict']=='PASS' for x in F),'xsheet not exact native exposure')
    F=LP.check(P,M,C,X,skels,hashes);need(F and all(x['verdict']=='PASS' for x in F),'picture plan not exact native projection')
    parts={w:[dict(p,radius_exact=d['parts'][p['name']]['radius']) for p in LP.parts_of(w,d)] for w,d in skels.items()}
    required=set(ids.values())|set(skids.values())|set(pids)
    # Ordinary runner needs may include the exact co-produced diagnostic
    # motion worker receipt. It is never accepted merely by its filename.
    from motion import worker as MW
    reports={}
    for j in CEL.direct(a,rec,'report'):
        d=read_input(j);z=rec[j][1];mode=d.get('mode')
        need(set(d)=={'format','version','mode','diagnostic','production_approval','requires_runner_gates','source','clock','snapshot_sha256','inputs','stage_sha256','declared','unknown','outputs'} and MW.ishex(d.get('snapshot_sha256')) and isinstance(d.get('source'),dict) and isinstance(d.get('declared'),list) and isinstance(d.get('unknown'),list) and d.get('format')==MW.RECEIPT and d.get('version')==MW.VERSION and mode in ('stage','motion','camera') and mode not in reports,
             'unknown/duplicate guide report; only exact native worker siblings accepted')
        v=rec[ids[mode]][1]
        need(d.get('diagnostic') is True and d.get('production_approval') is False and d.get('requires_runner_gates') is True
             and d.get('outputs')=={mode+'.json':v['sha256']} and d.get('stage_sha256')==MW.sha(MW.canon(S)) and same(d.get('clock'),MW.pack(clock)),
             'native worker report does not bind exact diagnostic output/clock')
        need(same(sorted(z['parents'],key=lambda x:x['id']),sorted(v['parents'],key=lambda x:x['id'])),'native worker report is not exact output-parent sibling')
        inputs=d.get('inputs')
        refs={q['id']:q for q in v['parents']}
        need(isinstance(inputs,dict) and set(inputs)==set(refs),'native worker receipt input roster differs')
        for k,r in refs.items():
            got=inputs[k]
            need(isinstance(got,dict) and set(got)=={'kind','version','fingerprint','sha256','draws','draft','parents'} and
                 (got['version'],got['fingerprint'],got['sha256'])==(r['version'],r['fp'],r['sha256']),'native worker receipt input identity differs')
            if k in rec:
                live=rec[k][1]
                want=dict(kind=live['kind'],version=live['version'],fingerprint=live['fp'],sha256=live['sha256'],draws=live.get('draws'),draft=live.get('draft',False),parents=live['parents'])
                need(same(got,want),'native worker receipt current registered input differs')
        reports[mode]=j;required.add(j)
    codeids=CEL.direct(a,rec,'code')
    if codeids:
        expected_code=set(guide_code_paths())
        actual_code={rec[j][0].resolve() for j in codeids}
        need(len(codeids)==len(actual_code) and actual_code==expected_code,'missing/foreign registered guide implementation code')
        required.update(codeids)
    scope_ids=CEL.direct(a,rec,'data')
    scope=None
    if scope_ids:
        need(len(scope_ids)==1,'ambiguous scope input')
        scope_id=scope_ids[0];scope=read_input(scope_id);required.add(scope_id)
        need(isinstance(scope,dict) and set(scope)=={'format','ranges'} and scope['format']==SCOPE and isinstance(scope['ranges'],list) and scope['ranges'],'invalid typed guide scope')
        cursor=0
        for r in scope['ranges']:
            need(isinstance(r,dict) and set(r)=={'shot','i'} and r['shot'] in shots,'foreign guide scope shot')
            v=r['i'];lo,hi=shots[r['shot']]
            need(isinstance(v,list) and len(v)==2 and all(type(k) is int for k in v) and lo<=v[0]<v[1]<=hi and cursor<=v[0],'overlapping/outside guide scope')
            cursor=v[1]
    need(required=={v['id'] for v in a['parents']},'foreign guide parent')
    cameras={ (s,r['i']):r for s,L in C['samples'].items() for r in L}; rows={}
    for rate,E in sorted(X['rates'].items()):
        for f,p in zip(E['frames'],P['expected'][rate]):
            key=(f['shot'],f['i'])
            if scope and not any(r['shot']==key[0] and r['i'][0]<=key[1]<r['i'][1] for r in scope['ranges']):continue
            row=rows.setdefault(key,dict(shot=f['shot'],i=f['i'],uses=[],show=f['show'],expected_parts=p['parts']))
            need(same(row['show'],f['show']) and same(row['expected_parts'],p['parts']),'rates disagree on same native pose/matte expectation')
            row['uses'].append(dict(rate=rate,frame=f['n']))
    need(0<len(rows)<=MAX_SAMPLES,'empty scope or guide sample budget exceeded; supply smaller exact native ranges')
    if scope:
        need(all(any(r['shot']==k[0] and r['i'][0]<=k[1]<r['i'][1] for k in rows) for r in scope['ranges']),'scope range has no exported native sample')
    draws={d['id']:d['i'] for D in X['drawings'].values() for d in D}
    contacts=index(M.get('contacts',[]),'native contacts')
    contact_ranges={}
    for q in contacts.values():
        acquired,release,terminal_or_release=XS.Motion(M).contact_span(q)
        approach=q['i'].get('approach')
        contact_ranges[q['id']]=(acquired if approach is None else approach,terminal_or_release)
    events=index(M.get('events',[]),'native events')
    for q in events.values():
        t=q.get('i');need(isinstance(t,list) and len(t)==2 and all(type(v) is int for v in t)
            and 0<=t[0]<=t[1]<=clock.terminal_i,'invalid recorded event clock')
    limits=[]
    if not packs:limits.append('no approved source/art packs supplied; numeric guide only')
    if S.get('declared') or M.get('declared'):limits.append('declared staging is not observed metric truth')
    if M.get('unknown') or any(not ST.known(t['mass']) for t in props.values()) or any(not ST.known(p['friction']) for p in S['surfaces']):limits.append('native physical quantities remain unknown')
    size_budget=0
    for key,row in sorted(rows.items(),key=lambda x:x[0][1]):
        sid,i=key;cam,bc=camera_description(cameras[key],W,H,C['sensor_width_mm'])
        world,wm,polys=world_at(objects,surfaces,props,i,cam,W,H)
        shown={a:draws[d] if d is not None else None for a,d in row['show'].items()}
        physical,guide,am,caps,dm,dcaps=actor_at(M,parts,i,shown,cam,W,H)
        # Diagnostic far plane chosen beyond all actual geometry in this sample,
        # not a source fact or a guessed world boundary.
        depths=[float((v-cam['eye'])@cam['d']) for p,n in polys.values() for v in p]+[float((v-cam['eye'])@cam['d'])+r for _,a,b,r in caps+dcaps for v in (a,b)]
        bc['clip_end_m']=max(NEAR+1.,max(depths,default=0.)+1.)
        row.update(camera=bc,objects=world,physical_actors=physical,drawing_actors=guide,
                   recorded_contacts=[q for q in contacts.values() if contact_ranges[q['id']][0]<=i<=contact_ranges[q['id']][1]],
                   recorded_events=[q for q in events.values() if q['i'][0]<=i<=q['i'][1]],
                   depth_queries=depth_queries(cam,polys,caps,W,H),drawing_depth_queries=depth_queries(cam,polys,dcaps,W,H),
                   blender_objects=wm+am,blender_drawing_actor_objects=dm,
                   clip_uncertain=[pid for pid,a,b,r in caps+dcaps if min(float((v-cam['eye'])@cam['d']) for v in (a,b))-r<=NEAR
                                   and max(float((v-cam['eye'])@cam['d']) for v in (a,b))+r>=NEAR])
        size_budget+=len(CEL.canonical(row));need(size_budget<=MAX_BYTES,'guide output byte budget exceeded; supply smaller exact scope')
    return dict(format=FORMAT,version=RULES,inputs={k:CEL.pin(rec[i][1]) for k,i in ids.items()},
                **({'ordinary_scene_scope':local} if local is not None else {}),
                skeletons={w:CEL.pin(rec[j][1]) for w,j in skids.items()},packs={w:CEL.pin(rec[v[0]][1]) for w,v in packs.items()},
                code_inputs=[CEL.pin(rec[j][1]) for j in sorted(codeids)],worker_receipts={mode:CEL.pin(rec[j][1]) for mode,j in sorted(reports.items())},
                scope=dict(input=CEL.pin(rec[scope_ids[0]][1]) if scope else None,ranges=scope['ranges'] if scope else [dict(shot=k,i=v) for k,v in shots.items()],full_export_union=not bool(scope)),
                canvas=[W,H],basis='rh-yup-m',clock=dict(hz=[clock.hz.numerator,clock.hz.denominator],samples_n=clock.samples_n),
                frames=list(rows[k] for k in sorted(rows,key=lambda x:x[1])),depth_grid=list(GRID),
                scene_contract=dict(format='blender-numeric-proxy-scene-1',basis='blender-rh-zup-m',world_conversion=B2Z.tolist(),
                     adapter='NOT BUILT: no legacy chapter-specific renderer invocation',command=None,render_authorized=False),
                authority='NUMERICAL_GUIDE_ONLY',production_eligible=False,limitations=limits+['sparse finite-surface/capsule ray samples, not complete pixel occlusion','no hair/cloth/effect/photo/art/lighting inference; no renderer used'])

def make(c):
    kind=c.m.d['artifacts'][c.id]['kind'];need(kind in (KIND,NUMERICAL_KIND),'wrong native guide kind')
    m,rec,a=CEL.parent_scope(c,kind)
    # A producer marker is not proof. Re-derive from the exact registered
    # trusted stage and independent current approval scope.
    doc=CEL.read(c.file)
    if 'registered_scope' in doc or 'numerical_guide_approved_inputs' in doc:
        from finish import native_guide_worker as GW
        GW.stage_declared(c,a);out=GW.derive(c,m,rec,a)
    else:
        need(kind==KIND,'numerical guide successor requires exact approved source scope')
        out=derive(c,m,rec,a)
    CEL.unchanged(c,m,rec);return out

def prepare(m,parent_ids,root,project):
    """No stub registration or external invocation; same native parent replay."""
    from gateset import Ctx
    live=Manifest(m.path,project=m.project,trust=m.trust)
    ids=list(parent_ids);need(ids and len(ids)==len(set(ids)),'missing/duplicate parent IDs')
    c=Ctx(root,project,live.path,m=live,id=None); rec={}
    for i in ids:rec.update(PG._closure(live,i,PG._declared(c)))
    need(all(m.d['artifacts'].get(i)==a for i,(p,a) in rec.items()),'stale manifest snapshot')
    data=derive(c,live,rec,dict(parents=[dict(id=i) for i in ids]))
    again=Manifest(m.path,project=m.project,trust=m.trust); check={}
    for i in ids:check.update(PG._closure(again,i,PG._declared(c)))
    need(check==rec,'registered input changed')
    return data

def finding(c,r,v,msg,units,kind='measured'):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=r,verdict=v,entity=c.id,unit='sample',units=units if v=='PASS' else [],missing=[] if v=='PASS' else units,shot='all',frames=None,
                observed=msg,expected='exact numerical guide and scene description, no execution or artistic approval',
                evidence=dict(kind=kind,source='registered replay of native projection',artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker='finish/native_guides.py',checker_version=RULES))
def gate(c):
    try:
        d=make(c);need(same(d,CEL.read(c.file)),'native guide differs from exact replay')
    except (Exception,SystemExit) as e:return [finding(c,'NGD-01','FAIL',str(e)[:300],[c.id])]
    F=[finding(c,'NGD-01','PASS',f"{len(d['frames'])} native export-union samples; exact projection, finite surfaces and sparse depth", [x['i'] for x in d['frames']])]
    if d.get('numerical_guide_approved_inputs') is True:
        # This proves only the signed and independently witnessed numerical
        # source scope. PVP-05 remains a separate non-waivable renderer hold.
        F.append(finding(c,'NGD-02','PASS','approved exact numerical input scope; no pixel, renderer, art or final release claim',[x['i'] for x in d['frames']]))
    else:F.append(finding(c,'NGD-02','NEEDS REVIEW','; '.join(d['limitations'])[:500],[c.id],'declared'))
    return F
def snapshot_worker(inputs,output,*,diagnostic=False):
    """Runner immutable {inputs} → bounded native-guides.json. No media.
    Signed source packs need a fresh in-process C2/C3 witness, so the
    independent subprocess route is explicitly numeric-only.
    """
    from motion import worker as W
    need(diagnostic,'snapshot guide worker is numerical diagnostic only')
    sp,sh,entries=W.snapshot(inputs)
    need(not any(r['kind']=='asset-pack' for r in entries.values()),'signed pack guide requires in-process witnessed prepare, not snapshot assertion')
    W.registered_code(entries,*guide_code_paths())
    rec={}
    for i,r in entries.items():
        rec[i]=(Path(r['path']),dict(id=i,kind=r['kind'],version=r['version'],fp=r['fingerprint'],sha256=r['sha256'],
                                      path=r['path'],parents=r['parents'],draft=r['draft'],draws=r['draws']))
    a=dict(parents=[dict(id=i) for i in rec])
    # Pure numeric derive uses only exact pinned direct inputs. No fake
    # Manifest, pack witnesses, owner approvals or provider calls.
    documents={i:W.read_json(entries,i,{r['kind']})[0] for i,r in entries.items() if r['kind']!='code'}
    d=derive(None,None,rec,a,documents)
    W.fresh(sp,sh,entries)
    W.atomic_output(Path(output),{'native-guides.json':W.canon(d)+b'\n'})
    return d

def main(argv=None):
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--diagnostic',action='store_true')
    a=p.parse_args(argv)
    try:
        d=snapshot_worker(a.inputs,a.output,diagnostic=a.diagnostic)
        print(f"native numerical guide written: {len(d['frames'])} samples; no render")
        return 0
    except (Exception,SystemExit) as e:
        print('NATIVE GUIDE REFUSED: '+str(e)[:500],file=sys.stderr);return 2

REGISTRY=[
 dict(id='NGD-01',family='native-guide',purpose='exact native projection and finite scene guide replay',applies_to=['studio'],inputs=['stage','motion','camera','xsheet','picture-plan','skeleton','native-guides'],unit='sample',tolerance='exact native inputs and numerical validation',tolerance_source='motion camera decomposition and finite geometry',department='layout',severity='blocking',controls=['native_guides:test_two_numeric_stories'],faults=['native_guides:test_world_shape_mutation','native_guides:test_artifact_tamper'],checker='finish/native_guides.py:gate'),
 dict(id='NGD-02',family='native-guide',purpose='sparse numeric diagnostic not verified visual art or execution',applies_to=['studio'],inputs=['native-guides'],unit='sample',tolerance='no visual claim',tolerance_source='independent renderer and art review absent',department='layout',severity='blocking',controls=['native_guides:test_two_numeric_stories','native_guide_production:test_two_actual_numeric_replays_with_simulated_input_approval'],faults=['native_guide_production:test_unapproved_missing_foreign_draft_and_stale_guards'],checker='finish/native_guides.py:gate',note='Only numerical registered source scope may pass NGD-02. Actual independent renderer proof PVP-05 remains held; mock approval controls do not claim production visual standing.')]

if __name__=='__main__':raise SystemExit(main())
