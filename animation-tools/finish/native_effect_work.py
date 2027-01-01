"""Source-bound native secondary motion work orders, numeric only.

No new particle, costume geometry, optical brush, alpha, renderer or media.
Native point/segment projection and finite occlusion remain proxy evidence.
"""
import sys,math,re
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from finish import native_guides as NG, production_cels as PC,production_cel_worker as CW
from world import motion3_air as AIR,wind_worker as WW,source_state_effects as SSE,precipitation_record as PR,precipitation as PREC,precipitation_exposure as PPE,background_plan as B,background_gate as G
from gates import motion_camera as CAM
from render import raster_provenance as RPV,native_raster_worker as W,proof_on_record as P
from motion import worker as MW
RULES='native-effect-work-2';KIND='native-effect-work'
RULE='NEW-01';HOLD='NEW-02'
PATH='native-effect-work/'
need=PC.need
MAX_ROWS=200000
EPS=1e-7
ROLES=[NG.KIND,'picture-plan','air-spec','air-tracks','wind-field',SSE.KIND]
ROLE_SETS=(ROLES,ROLES+[PR.TRACK],ROLES+[PR.TRACK,PPE.KIND])

def checked_air(M,A,T,wind):
    fs=AIR.check(M,A,T)
    need(fs and all(x['verdict']=='PASS' for x in fs),'native AIR numerical replay missing or failed')
    need(AIR.digest(AIR.simulate(M,A))==AIR.digest(T),'native AIR track differs from exact replay')
    VV=[x['velocity_mps'] for x in A['field']['samples']]
    WW.same_field(VV,wind['samples'])
    return {r['id']:r for r in T['tracks']}

def scene(frame):
    polys={};caps={}
    for oid,obj in frame['objects'].items():
        for s in obj['surfaces']:
            sid=s['id'];need(sid not in polys,'duplicate finite world face')
            p,n=B.polygon(s['world_m'],sid);polys[sid]=(oid,p,n)
    for actor,z in frame['physical_actors'].items():
        if not z['present']:continue
        for r in z['parts']:
            pid=r['id'];need(pid not in caps,'duplicate actor part geometry')
            a,b=np.asarray(r['a_m'],float),np.asarray(r['b_m'],float);rad=r['radius_m']
            need(a.shape==b.shape==(3,) and np.isfinite(a).all() and np.isfinite(b).all() and type(rad) in (int,float) and math.isfinite(rad) and rad>0,'invalid native part capsule')
            caps[pid]=(actor,a,b,rad)
    return polys,caps

def project_point(cam,point,polys,caps,size):
    """Point-center geometry only. No full segment or silhouette coverage."""
    v=np.asarray(point,float);need(v.shape==(3,) and np.isfinite(v).all(),'invalid exact native point')
    q=cam['M']@np.r_[v,1.];depth=float(q[2])
    if depth<=CAM.NEAR:return dict(status='BEHIND_OR_NEAR_PLANE',depth_m=depth,pixel=None,finite_surface_hits=[],body_capsule_hits=[])
    xy=q[:2]/q[2];o=cam['eye'];ray=v-o;distance=float(np.linalg.norm(ray));need(distance>EPS,'point at camera');d=ray/distance
    fh=[];bh=[]
    for sid,(oid,poly,n) in polys.items():
        den=float(n@d)
        if abs(den)<=EPS:continue
        t=float(n@(poly[0]-o)/den)
        if EPS<t<=distance+EPS and B.inside(poly,n,o+t*d):fh.append(dict(surface=sid,object=oid,ray_m=t,relation='TIED_OR_CONTACT' if abs(t-distance)<=EPS else 'IN_FRONT_GEOMETRY'))
    for pid,(actor,a,b,r) in caps.items():
        t=NG.capsule_hit(o,d,a,b,r)
        if t is not None and t<=distance+EPS:bh.append(dict(part=pid,actor=actor,ray_m=t,relation='TIED_OR_INTERSECTING' if abs(t-distance)<=EPS else 'IN_FRONT_CAPSULE_PROXY'))
    off=xy[0]<0 or xy[1]<0 or xy[0]>=size[0] or xy[1]>=size[1]
    return dict(status='CENTER_OUTSIDE_VIEW' if off else 'CENTER_PROJECTED_OCCLUSION_REVIEW',pixel=xy.tolist(),depth_m=depth,finite_surface_hits=sorted(fh,key=lambda r:(r['ray_m'],r['surface'])),body_capsule_hits=sorted(bh,key=lambda r:(r['ray_m'],r['part'])))

def weather_exposure(precip,exposure,i):
    if exposure is None:return dict(status='HOLD',reason='no exact native actor/prop/receiver precipitation exposure proof')
    need(exposure['format']==PPE.FORMAT and exposure['production_eligible'] is False and exposure['transport_sha256']==AIR.digest(precip) and exposure['scope']==[0,len(precip['rows'])] and exposure['parents']==precip['parents'],'foreign precipitation exposure record')
    need(type(i) is int and 0<=i<len(precip['rows']),'foreign native weather exposure tick')
    return dict(status='HOLD_DIAGNOSTIC_EXPOSURE',possible_interceptions=[q for q in exposure['possible_interceptions'] if q['i']==i],receiver_contacts=[q for q in exposure['receiver_contacts'] if q['i']==i],holds=exposure['holds'])

def frame_work(frame,M,A,T,wind,source,picture,cam,size,*,precip=None,precip_exposure=None):
    i=frame['i'];need(0<=i<M['samples_n']-1 and size==picture['size'],'wrong current effect frame/canvas')
    polys,caps=scene(frame);tracks={t['id']:t for t in T['tracks']};ents={x['id']:x for x in A['entities']}
    need(len(tracks)==len(T['tracks']) and len(ents)==len(A['entities']) and set(tracks)==set(ents),'missing/foreign AIR entity')
    effects=[x['id'] for x in picture['layers'] if x['kind']=='effects'];need(len(effects)==len(set(effects)),'duplicate native effect layer')
    orders=[];holds=[]
    for eid,tr in sorted(tracks.items()):
        e=ents[eid];z=tr['samples'][i];need(z['i']==i and (e['kind'],e['mode'])==(tr['kind'],tr['mode']),'wrong native effect sample/entity')
        if tr['mode']=='rigid':
            orders.append(dict(id=eid,kind=tr['kind'],status='RIGID_NOT_EFFECT',state=z['state'],source=tr['provenance']));continue
        points=z['points_m'];vel=z['velocities_mps'];need(len(points)==len(vel)==(2 if tr['mode']=='tether' else 1),'missing native effect primitive')
        attach=None;support=None
        if tr['mode']=='tether':
            attach=tr['provenance']['anchor'];need(attach==e['anchor'],'native tether anchor differs')
            actor,j=attach['actor'],attach['joint'];a=frame['physical_actors'].get(actor);need(a is not None,'foreign native attachment actor')
            if not a['present']:
                holds.append(eid+': attachment actor absent but persistent AIR track retained; no draw')
                status='HOLD_ABSENT_ATTACHMENT_ACTOR'
            else:
                need(j in a['joints'] and points[0]==a['joints'][j]['world_m'],'effect root differs from exact current actor joint')
                status='HOLD_SOURCE_ART_AND_OCCLUSION'
        else:
            support=tr['provenance'].get('settle_surface')
            if support is not None:need(support in polys or support in {s['id'] for s in M['surfaces']},'foreign finite settling surface')
            status='HOLD_SOURCE_ART_AND_OCCLUSION'
        orders.append(dict(id=eid,kind=tr['kind'],mode=tr['mode'],source=tr['provenance'],state=z['state'],points_m=points,velocities_mps=vel,
            direction_m=(np.asarray(points[1])-points[0]).tolist() if len(points)==2 else None,attachment=attach,settle_surface=support,
            drawing_tick=frame['drawing_actors'][attach['actor']]['drawn_i'] if attach else None,
            previous_state=tr['samples'][i-1]['state'] if i else None,projected_centers=[project_point(cam,p,polys,caps,size) for p in points],status=status))
    # Keep source obligations intact even if there is no native geometry,
    # no source track association, or a contradictory source-state finding.
    obligations=source['compiled']['obligations']
    relevant=list(obligations) # preserve all source state/cause/ownership; no inferred cross-role omission
    weather=None
    if precip is not None:
        z=precip['rows'][i];need(z['i']==i,'wrong precipitation tick')
        births={x['id']:x for x in precip['births']};need(len(births)==len(precip['births']),'duplicate weighted parcel source')
        particles=[]
        for p in z['particles']:
            need(p['id'] in births and births[p['id']]['born_i']<=i and p['mass_kg']==births[p['id']]['mass_kg'],'foreign or invented weighted precipitation parcel')
            particles.append(dict(p,source_event=births[p['id']]['source_event'],born_i=births[p['id']]['born_i'],projected_center=project_point(cam,p['position_m'],polys,caps,size)))
        weather=dict(state={k:v for k,v in z.items() if k!='particles'},weighted_parcels=particles,collector_surface=precip['receiver_surface'],outlet_m=precip['outlet_m'],source_event_schedule=precip['event_schedule'],
            arrivals=[v for v in precip['collector_arrivals'] if v['step_i']==i],discharge=[v for v in precip['outlet_discharge'] if v['i'][0]==i],holds=precip['holds'],exposure=weather_exposure(precip,precip_exposure,i))
    elif any(r['field'] in ('precipitation','residual_water') for r in relevant):holds.append('source precipitation/residual water obligation without exact native transparent transport source')
    need(len(orders)+(len(weather['weighted_parcels']) if weather else 0)<=MAX_ROWS,'effect work-order resource cap')
    if not effects and (any(r['status']!='RIGID_NOT_EFFECT' for r in orders) or weather):holds.append('native picture plan has no effect layer; no layer auto-added')
    return dict(format=RULES,shot=frame['shot'],i=i,wind_velocity_mps=wind['samples'][i]['velocity_mps'],wind_events=T['wind_events'],effect_layer_ids=effects,orders=orders,
        precipitation=weather,source_obligations=relevant,all_source_obligations_sha256=B.digest(obligations),source_findings=source['findings'],
        production_eligible=False,authority='NATIVE_EFFECT_WORK_ORDERS_ONLY',holds=holds+['AIR particles/tethers are native numerical candidate points and segments, not observed costume topology, count or physical geometry','finite center-ray hits are not opaque artwork or complete segment/particle depth','source material, full apparent shape, optical color/alpha and draw order remain unproved','no wind-derived rain or source state override; no renderer or production release'])

def derive(m,root,project,selected,guards,rate,shot,i):
    from gateset import Ctx
    live,c,rec=CW.selected_tree(m,root,project,selected,guards);need(all(rec[x][1]['kind']=='code' for x in guards),'implementation guards only')
    roles=[rec[x][1]['kind'] for x in selected];need(roles in ROLE_SETS,'exact selected native guide/picture/AIR/wind/source-state roles')
    gi,pi,ai,ti,wi,si=selected[:6]
    child=lambda id:Ctx(root,project,rec[id][0],m=live,id=id)
    guide=NG.make(child(gi));need(PC.same(guide,RPV.jd(rec,gi)) and guide['inputs']['plan']==PC.pin(rec[pi][1]),'foreign/stale native guide picture plan')
    mi=guide['inputs']['motion']['id'];ci=guide['inputs']['camera']['id'];M=RPV.jd(rec,mi);camera=RPV.jd(rec,ci);picture=RPV.jd(rec,pi)
    A,T,wind=(RPV.jd(rec,x) for x in (ai,ti,wi))
    need({mi,ai}<=set(live._upstream(ti)) and {mi,ai}<=set(live._upstream(wi)),'AIR/wind lack current native ancestry')
    checked_air(M,A,T,wind)
    # Canonical wind worker independently replays exact raw/contract/pin.
    ww=WW.gate(child(wi));need(ww and not any(r['verdict']=='FAIL' for r in ww),'current native wind field failed replay')
    source=SSE.derive(child(si));need(PC.same(source,RPV.jd(rec,si)) and all(source['parents'].get(id)==PC.pin(rec[id][1]) for id in (mi,ai,ti)),'foreign/stale source-state-effects')
    matches=[f for f in guide['frames'] if f['shot']==shot and f['i']==i and any(u['rate']==rate for u in f['uses'])];need(len(matches)==1,'missing exact guide native tick/rate')
    frames=[f for f in camera['samples'][shot] if f['i']==i];need(len(frames)==1,'missing exact native camera tick')
    cam=CAM.read_projection(frames[0],*guide['canvas']);precip=None;exposure=None
    if len(selected)>=7:
        wid=selected[6];_,_,raw,pins=PR.context(child(wid),PR.TRACK);precip=RPV.jd(rec,wid)
        need(pins['motion']==PC.pin(rec[mi][1]) and pins['wind-field']==PC.pin(rec[wi][1]) and all(pins[r]==source['parents'].get(pins[r]['id']) for r in ('source','reading','plan')) and PREC.verify(raw,pins,precip)=='NEEDS REVIEW','foreign precipitation source/clock')
    if len(selected)==8:
        from gateset import witness_rows
        eid=selected[7];er=rec[eid][1];exposure=RPV.jd(rec,eid)
        need({wid,mi}<={p['id'] for p in er['parents']} and er.get('draft') is True and exposure['selected'].get(wid)==PC.pin(rec[wid][1]) and exposure['selected'].get(mi)==PC.pin(rec[mi][1]),'foreign exact native precipitation exposure')
        witness=witness_rows(live,eid,er['version'],er['fp'],'exposure',PPE.RULES)
        need(witness and any(x['rule']=='PPE-01' and x['verdict']=='PASS' for x in witness) and any(x['rule']=='PPE-02' and x['verdict']=='NEEDS REVIEW' for x in witness) and not any(x['verdict']=='FAIL' for x in witness),'missing current exact precipitation exposure replay')
    d=frame_work(matches[0],M,A,T,wind,source,picture,cam,guide['canvas'],precip=precip,precip_exposure=exposure)
    _,_,now=CW.selected_tree(live,root,project,selected,guards);need(now==rec,'native effect work source changed')
    return dict(d,rate=rate,frame=next(u['frame'] for u in matches[0]['uses'] if u['rate']==rate),selected=[PC.pin(rec[x][1]) for x in selected],native_motion=PC.pin(rec[mi][1]),native_camera=PC.pin(rec[ci][1]))

def path_for(id,rate,i):
    need(isinstance(id,str) and re.fullmatch('[A-Za-z0-9][A-Za-z0-9._ -]{0,63}',id) and rate in ('24','48','60') and type(i) is int and i>=0,'invalid effect work identity/rate/tick')
    return f'{PATH}{id}-{rate}-{i}.json'

def declaration(o):
    need(isinstance(o,dict) and set(o)=={'id','kind','path','shot','frames','fps'} and o['kind']==KIND and type(o['fps']) is int and o['fps'] in (24,48,60) and isinstance(o['frames'],list) and len(o['frames'])==2 and type(o['frames'][0]) is int and o['frames'][0]==o['frames'][1] and isinstance(o['shot'],str) and o['shot'] and o['shot']!='all','exact one-native-tick effect work scope required')
    need(o['path']==path_for(o['id'],str(o['fps']),o['frames'][0]),'wrong effect work path');return o

def stage(m,root,project,selected,guards,output,declared,*,code_only=True):
    need(code_only is False,'code-only preview cannot write effect work metadata')
    o=declaration(declared);p=CW.attempt_folder(m,output)
    d=derive(m,root,project,selected,guards,str(o['fps']),o['shot'],o['frames'][0]);raw=MW.canon(d)+b'\n';f=W.atomic_stage(m,p,o['path'],raw)
    try:
        again=derive(m,root,project,selected,guards,str(o['fps']),o['shot'],o['frames'][0]);need(PC.same(d,again) and f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==P.sha(raw),'effect work source changed')
    except Exception:
        if f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==P.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=KIND,output=dict(id=o['id'],kind=KIND,path=o['path'],sha256=P.sha(raw)),scope=dict(rate=str(o['fps']),shot=o['shot'],frames=o['frames']),selected=[PC.pin(m.d['artifacts'][i]) for i in selected],guards=[PC.pin(m.d['artifacts'][i]) for i in guards],must_register_draft=True,production_eligible=False,authority='PRIVATE_NATIVE_EFFECT_WORK_METADATA_ONLY')

def finding(c,rule,v,msg):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=rule,verdict=v,entity=c.id,unit='environment-frame',shot=a.get('shot') or 'all',frames=a.get('frames'),units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='exact source-bound AIR/precipitation native points and effect work roles only',evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',source='independent native guide, source-state-effects, wind and AIR replay',artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker='finish/native_effect_work.py',checker_version=RULES))

def gate(c):
    try:
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id]
        need(a['kind']==KIND and a.get('draft') is True and p==Path(c.file).resolve() and all(c.m.d['artifacts'].get(i)==z for i,(_,z) in rec.items()),'stale/non-diagnostic effect work')
        hits=[o for s in c.project['stages'] if s.get('diagnostic') is True for o in s.get('makes',[]) if o['id']==c.id]
        need(len(hits)==1,'exact original effect work declaration missing');o=declaration(hits[0]);need(a.get('shot')==o['shot'] and a.get('frames')==o['frames'],'effect work registered native scope differs')
        d=derive(m,c.root,c.project,PC.selected(a),PC.guarded(a),str(o['fps']),o['shot'],o['frames'][0])
        need(PC.same(d,RPV.jd(rec,c.id)) and G.closure(G.Manifest(m.path,project=m.project,trust=m.trust),c.id,G.declared_paths(c))==rec,'effect work differs from independent source replay')
        # Exact work-order math may pass; real source findings are not erased.
        return [finding(c,RULE,'PASS','exact current numeric effect entities, direction, attachment and finite center geometry'),finding(c,HOLD,'FAIL' if any(r.get('verdict')=='FAIL' for r in d['source_findings']) else 'NEEDS REVIEW','; '.join(d['holds'])[:500])]
    except PC.Hold as e:return [finding(c,HOLD,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [finding(c,RULE,'FAIL',str(e)[:300])]
REGISTRY=[
 dict(id=RULE,token='RULE',family='world',department='effects',purpose='exact native effect secondary motion work orders and source phase',applies_to=['environment','frame','character'],checker='finish/native_effect_work.py:gate',inputs=[KIND,*ROLES,PR.TRACK,PPE.KIND],unit='environment-frame',tolerance='exact native air/wind, source state, projection and persistent identities',tolerance_source='native guide and independent AIR/precipitation source replay',severity='blocking',controls=['native_effect_work:test_two_stories'],faults=['native_effect_work:test_wrong_track','native_effect_work:test_wrong_attachment','native_effect_work:test_registered_missing']),
 dict(id=HOLD,token='HOLD',family='world',department='effects',purpose='separate unresolved precipitation, materials, complete visual geometry and optical depth',applies_to=['environment','frame'],checker='finish/native_effect_work.py:gate',inputs=[KIND],unit='environment-frame',tolerance='no invented optical style/particle geometry or physical approval',tolerance_source='source-state and native exact point/segment constraints',severity='blocking',controls=['native_effect_work:test_two_stories'],faults=['native_effect_work:test_missing_precipitation','native_effect_work:test_registered_missing'])]
