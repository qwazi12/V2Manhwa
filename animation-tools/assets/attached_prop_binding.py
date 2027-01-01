"""Exact C3-local prop alias -> source canonical entity -> local world prop.
No matching by name, adjacency, raster labels or guessed attachment. Current
registered C3 intent/job ancestry is authority; physical/visual gates remain.
"""
import numpy as np
from assets import component_jobs as CJ,component_catalog as CC,design_jobs as DJ
from finish import production_cels as PC,cel_on_record as CEL
from motion import worker as W
from character import skeleton as SK
from world import prop_continuity as CONT,background_plan as BG
from gates import grasp as GR
need=PC.need;hold=PC.wait

def aliases(pack,intent,jobs,entity):
    CJ.validate_intent(intent,historical=intent.get('format')==CJ.HISTORICAL_INTENT)
    need(pack.get('active_state')==intent['active_state'] and jobs['component_basis']['state']==intent['active_state'],'foreign current attachment state')
    props={p['id']:p for p in pack['props']};spec={p['id']:p for p in intent['props']};need(len(props)==len(pack['props']) and len(spec)==len(intent['props']) and set(props)==set(spec),'missing/duplicate exact current C3 prop alias roster')
    rows={}
    for alias,p in props.items():
        z=spec[alias];v=z['canonical_prop'];side=z['side'];need(isinstance(v,str) and v and v not in rows and side in ('L','R') and p['owner']==pack['actor'] and p['side']==side and p['socket']==side+'wrist' and p['grip_patch']==side+'palm' and p['prop_grip_point']==z['prop_grip_point'],'wrong current registered C3 prop alias, owner or grip side/socket')
        hit=[j for j in jobs['jobs'] if j['role']=='component-prop:'+alias+':front'];need(len(hit)==1,'missing exact front C3 source prop job');j=hit[0];d=j['component']
        need(j['subject']==dict(kind='character',canonical_entity=entity,actor=pack['actor']) and j['state']==pack['active_state'] and j['side']==side and d['prop']==alias and d['source_fact']==z['source_fact'] and d['source_roles']==[p['source']] and d['material']['palette_key']==z['material'] and d['geometry']=={k:p[k] for k in ('socket','grip_patch','hand_grip_point','prop_grip_point')},'foreign C3 source prop work, fact, material or calibration')
        rows[v]=dict(alias=alias,canonical_prop=v,side=side,owner=pack['actor'],socket=p['socket'],grip_patch=p['grip_patch'],hand_grip_point=p['hand_grip_point'],prop_grip_point=p['prop_grip_point'],source=p['source'],source_fact=z['source_fact'])
    return rows

def source_roster(plan,work,bindings):
    need(work['format']==DJ.FORMAT and work['plan_sha256']==plan['plan_sha256'] and work['source_authorized'] and work['plan_reviewed'],'foreign current independent source prop work-order roster')
    rows=[j for j in work['jobs'] if j['scope']['kind']=='prop'];local={j['scope']['plan_subject']:j['scope']['canonical_entity'] for j in rows}
    need(len(rows)==len(local) and set(local)=={z['id'] for z in plan['props']},'missing/duplicate source world prop roster')
    known={p for b in bindings.values() for p in b};seen=set()
    for j in rows:
        p=j['scope']['canonical_entity']
        if p in known:
            hold(not any(h in ('AMBIGUOUS_OR_UNKNOWN_CANONICAL_IDENTITY','CANONICAL_ENTITY_MULTI_SUBJECT_REVIEW','CANON_CONFLICT','MISSING_EXACT_SOURCE_ROLE') for h in j.get('holds',[])),'current source C3 prop identity has unresolved conflict')
            need(p not in seen,'one C3 canonical prop ambiguously names multiple current world prop instances');seen.add(p)
    return local

def current(c,m,rec,packs,identity,plan,plan_id,frame_id):
    if not any(p.get('props') for _,p in packs.values()):return {},{}
    hold(identity,'C3 prop alias needs exact independent current actor adoption; no fallback name matching')
    def a(i):return rec[i][1]
    def read(i):return W.exact_json(rec[i][0].read_bytes(),'current registered attached prop source data')
    def one(i,kind):
        h=[j for j in PC.selected(a(i)) if j in rec and a(j)['kind']==kind];hold(len(h)==1,'missing exact selected C3 prop ancestry '+kind);return h[0]
    result={};inputs=[];sources=[]
    for actor,(pid,p) in packs.items():
        if not p['props']:continue
        need(p['actor']==CEL.asset_actor(actor,identity),'foreign adopted C3 attachment owner')
        cat=one(pid,'asset-catalog');multi=one(cat,CC.MULTI_KIND);recipe=one(multi,CC.RECIPE_KIND);d=read(recipe);md=read(multi);jp=d['multiview']['job_set'];ji=jp['id']
        need(ji in m._upstream(recipe) and ji in rec and jp==PC.pin(a(ji)) and md['job_set']==jp and a(ji)['kind'] in ('design-art-job-set','historical-current-component-geometry'),'foreign selected C3 prop work-order pin')
        jobs=read(ji);ip=jobs['intent'];ii=ip['id'];need(ii in PC.selected(a(ji)) and ii in rec and ip==PC.pin(a(ii)) and a(ii)['kind']=='data','foreign or guard-only current C3 prop alias intent')
        sr=jobs['component_basis']['source_record'];sid=sr['id'];need(sid in PC.selected(a(ji)) and sid in rec and sr==PC.pin(a(sid)),'foreign exact current C3 source-record pin')
        sources.append(sr);result[actor]=aliases(p,read(ii),jobs,identity[actor]['canonical_entity']);inputs.extend((pid,cat,multi,recipe,ji,ii))
    choices=[]
    for i in m._upstream(frame_id):
        if i in rec and a(i)['kind']==DJ.KIND:
            d=read(i)
            if d['roles']['plan']==plan_id and d['plan_sha256']==plan['plan_sha256'] and plan_id in PC.selected(a(i)):choices.append((i,d))
    hold(len(choices)==1,'current canonical source prop work-order identity unavailable or ambiguous')
    j,d=choices[0];sid=d['roles']['source_record'];hold(sid in rec and all(x==PC.pin(a(sid)) for x in sources),'C3 prop aliases require exact current authorized source-record scope, not historical bare reuse');PC.approved(c,m,[*inputs,j]);return source_roster(plan,d,result),result

def check_frame(local,bindings,motion,i,states,skels):
    if not bindings:return []
    known={p for b in bindings.values() for p in b};out=[]
    objects={o['id']:o for o in motion['objects']};surfaces={s['id']:s for s in motion['surfaces']}
    for actor,st in states.items():
        for hand,pid in st['hands'].items():
            if pid is None or pid not in local:continue # no current world prop (e.g. person contact)
            canonical=local[pid];hold(canonical is not None,'current held world prop canonical identity unresolved against C3 actor prop inventory')
            if canonical not in known:continue # independent generic world prop route
            spec=bindings.get(actor,{}).get(canonical);hold(spec is not None,'current holder lacks independently approved exact C3 prop alias/attachment')
            need(hand==spec['side']+'hand','current source holder uses wrong C3 approved socket/hand side')
            contacts=[]
            for c in motion['contacts']:
                if c['mode']!='grip' or not c['i']['hold'][0]<=i<=c['i']['hold'][1]:continue
                for a,b in ((c['a'],c['b']),(c['b'],c['a'])):
                    if a.get('actor')==actor and a.get('part')==hand and b.get('object')==pid:contacts.append((c,a,b))
            hold(len(contacts)==1,'exact current native prop grip instance absent or ambiguous')
            c,a,b=contacts[0];need(a['patch']==spec['grip_patch'] and b['surface'] in surfaces and surfaces[b['surface']]['object']==pid and pid in objects,'wrong actual C3 palm or source object surface')
            sk=skels[actor];row=motion['samples'][i]['actors'][actor];J,A=sk.fk_local(row['root'],row['local'],frames=True);need(all(np.linalg.norm(J[k]-row['joints'][k])<=SK.FK_TOL for k in J),'actual source pose differs from approved C3 rig')
            patch=sk.patches[spec['grip_patch']];need(patch['frame']==spec['socket'] and patch['center']==spec['hand_grip_point'],'wrong exact canonical local palm calibration')
            v,n=BG.polygon(surfaces[b['surface']]['local'],b['surface']);point=np.array(spec['prop_grip_point'],float)
            need(abs(float((point-v[0])@n))<=CONT.EPS and BG.inside(v,n,point),'actual native contacted face does not contain approved exact local prop grip point')
            R,pos=CONT.transform(objects[pid],i);target=R@point+pos;actual=sk.patch(spec['grip_patch'],J,A)['center'];gap=float(np.linalg.norm(target-actual));hold(gap<=GR.GAP,'native actual palm differs from approved local C3 prop grip point')
            out.append(dict(actor=actor,world_prop=pid,canonical_prop=canonical,alias=spec['alias'],side=spec['side'],socket=spec['socket'],contact=c['id'],source=spec['source'],source_fact=spec['source_fact'],gap_m=gap,authority='SOURCE_ALIAS_AND_CALIBRATED_NATIVE_GRIP_ONLY_NO_VISUAL_OR_FORCE_APPROVAL'))
    active={(x['actor'],x['world_prop'],x['side']+'hand') for x in out}
    for c in motion['contacts']:
        if c['mode']!='grip' or not c['i']['hold'][0]<=i<=c['i']['hold'][1]:continue
        for a,b in ((c['a'],c['b']),(c['b'],c['a'])):
            if local.get(b.get('object')) in known:need((a.get('actor'),b['object'],a.get('part')) in active,'actual native C3 prop contact lacks current source holder/alias')
    return sorted(out,key=lambda x:(x['actor'],x['world_prop']))
