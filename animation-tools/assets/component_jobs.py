"""Exact C3 component candidate work orders from approved measured C2 rig.
The existing shared design transport handles all raster jobs. No crop,
mirror, repaint, media or provider invocation in this module.
"""
import math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'character')]
from assets import pack as P,design_jobs as DJ
from character import sheet as SH,skeleton as SK
from finish import production_cels as PC,art_dispatch as AD
from motion import worker as W
HISTORICAL_INTENT='historical-component-geometry-intent-1';HISTORICAL_FORMAT='historical-current-component-geometry-1'
DISPOSITION='PAINT_CANDIDATE'
AUTHORITY='C3_COMPONENT_CANDIDATE_WORK_ORDER_ONLY_NO_PACK_APPROVAL'
INTENT='component-dispatch-intent-1';VIEWS=('front','side','back','threequarter')
class Invalid(ValueError):pass
def need(ok,msg):
    if not ok:raise Invalid(msg)
def exact_model(m):
    need(type(m) is dict and set(m)=={'provider','model','version','adapter','tool','executable_sha256'} and all(AD.ident(m[k]) for k in ('provider','model','version','adapter','tool')) and W.ishex(m['executable_sha256']) and m['adapter'] not in ('dry_run','not_enrolled'),'exact supported future component author model/tool required')
def fact(asof,i,subject,field):
    found=[x for x in asof.get('facts',[]) if x.get('id')==i and x.get('subject')==subject and x.get('field')==field and x.get('kind')=='fact' and x.get('spans')]
    need(len(found)==1,'missing exact authorized component state/calibration fact');return found[0]
def validate_intent(d,*,historical=False):
    fields={'format','canvas','active_state','views','hair','props'}|({'model'} if not historical else set())
    need(type(d) is dict and set(d)==fields and d['format']==(HISTORICAL_INTENT if historical else INTENT),'exact component geometry/authoring intent required')
    if not historical:exact_model(d['model'])
    need(type(d['canvas']) is list and len(d['canvas'])==2 and all(type(v) is int and 64<=v<=4096 for v in d['canvas']),'explicit bounded component canvas')
    need(P.ID.fullmatch(str(d['active_state'])) and d['views']==list(VIEWS),'complete independent front/side/rear/threequarter component views required; no guessed camera coverage')
    need(type(d['hair']) is dict and set(d['hair'])=={'status','material','source_fact'} and d['hair']['status'] in ('present','absent'),'explicit source hair state required')
    need(type(d['props']) is list,'explicit prop attachment roster required')
    return d

def recipe(S,K,D,observed,asof,intent,pins,refs,*,original=None,historical=False,mouth=None):
    from assets import design_dispatch as DD
    I=validate_intent(intent,historical=historical);need(not historical or original is None,'historical geometry only for chapter reuse');actor=S['character'];entity=observed['canonical_entity'];state=I['active_state']
    need(observed['actor']==actor==K['character']==D['subject'] and observed['state']==state and not observed['holds'] and not S['fixture'] and not K['fixture'],'wrong approved observed actor/state or unresolved geometry')
    need(W.ishex(pins['sheet']['sha256']) and K==SK.build(S,pins['sheet']['sha256'],K['version']) and not any(x['verdict']!='PASS' for x in SK.check_build(K,S,pins['sheet']['sha256'])),'canonical rig differs from observed C2')
    from assets.design_paths import normalized_design,normalized_sheet
    need(normalized_design(D)==observed['design_set'] and {k:v for k,v in normalized_sheet(S).items() if k not in ('design_set','model_sheet')}=={k:v for k,v in observed['character_sheet'].items() if k not in ('approval','design_set','model_sheet')},'approved sheet differs from exact observed candidate recipe')
    have=P.source_index(S,D);turn={}
    for v,r in SH.VIEWS.items():
        rows=[(k,z) for k,z in have.items() if z.get('role')==r];need(len(rows)==1,'missing or duplicate approved directional source role')
        turn[v]=rows[0][0]
    def approved(ids,kind,side=None,prop=None):
        need(ids and len(ids)==len(set(ids)),'component approved source roster missing')
        P.source_role_check(ids,have,'component candidate',kind,side,prop)
        return [dict(id=i,sha256=have[i]['sha256']) for i in ids]
    # Every component job binds exact source role(s) from the signed C2
    # design. No image path alone or inferred opposite-side identity.
    srcs={};jobs=[]
    mats={k:P.material(k,S) for k in S['palette']['neutral']}
    def emit(role,view,side,geom,material,source,extra=None):
        need(material in mats,'component palette material absent from approved sheet')
        need(side in ('L','R','C') and view in (*VIEWS,'sole','profile'),'wrong component direction/side')
        for r in source:srcs[r['id']]=r['sha256']
        detail=dict(geometry=geom,material=mats[material],source_roles=source,**(extra or {}))
        item=dict(work_job='component:'+actor+':'+state,subject=dict(kind='character',canonical_entity=entity,actor=actor),
                  source_spans=[],requirements_sha256=AD.digest(detail),role=role,state=state,canvas=I['canvas'],disposition=DISPOSITION,
                  side=side,view=view,component=detail,independent_component_art=True)
        item['id']=AD.digest(item);jobs.append(item)
    for part,g in sorted(K['parts'].items()):
        side=P.side_of(part);mat=P.palette_name(part);kind='hand' if mat=='hand' else 'head' if part=='head' else 'body'
        for v in VIEWS:
            ids=[turn[v]]
            if kind=='hand':
                face='back' if v=='back' else 'palm'
                h=[i for i,z in have.items() if i.startswith('hand:') and z.get('side')==side and z.get('face')==face]
                need(len(h)==1,'exact independent same-side hand reference missing')
                ids+=h
            if kind=='head':
                e=[i for i,z in have.items() if z.get('role')=='expression:neutral'];need(len(e)==1,'neutral approved head reference missing');ids+=e
            emit('component-body:'+part+':'+v,v,side,g,mat,approved(ids,kind,side),dict(part=part,socket=g['frame']))
    # Optional exact source-speaker role extension, determined before motion.
    # One role is reused across repeated phones/events; no second provider path.
    mouth_basis=None
    if mouth is not None:
        from finish import mouth_source_requirements as MS,speech_performance as SP
        need(type(mouth) is dict and mouth.get('format')==MS.RULES and mouth['provider_authorized'] is mouth['art_approved'] is mouth['production_release'] is False and W.ishex(pins['mouth_source']['sha256']),'current typed mouth source requirements needed')
        spec=mouth['requirements'];source_actor=actor
        if original is not None:
            from assets import design_adoption as DA
            # Plan-local source identity and reusable asset actor ID are not
            # interchangeable. Only exact current approved owner intent can
            # bind them; never match by name, shape or other nearby actor.
            hits=[x for x in original['subjects'] if x['kind']=='character' and x['canonical_entity']==entity and x['state']==state]
            need(len(hits)==1 and actor==DA.stable_actor(entity) and isinstance(hits[0].get('plan_subject'),str) and sum(x.get('plan_subject')==hits[0]['plan_subject'] for x in original['subjects'])==1,'ambiguous or foreign source actor design equivalence for speech')
            source_actor=hits[0]['plan_subject']
        need(spec['authority']=='SOURCE_MOUTH_WORK_ONLY_NOT_ART_GEOMETRY_OR_APPROVAL' and spec['views']==list(MS.VIEWS) and source_actor in spec['actors'],'foreign mouth source actor/view roster')
        rr=spec['actors'][source_actor];need(type(rr) is list and len(rr)==len({z['role'] for z in rr}),'duplicate exact source mouth role')
        need(spec['mode']=='diegetic_dialogue' or not rr,'narrator/no-source speech cannot acquire actor mouth components')
        mouth_basis=dict(requirements=pins['mouth_source'],source_actor=source_actor,roles=sorted(z['role'] for z in rr),authority='SOURCE_BOUND_COMPONENT_CANDIDATES_ONLY')
        for row in rr:
            need(set(row)=={'role','view','expression','viseme','events'} and row['view'] in MS.VIEWS and row['viseme'] in set(SP.PHONE.values()) and row['role']=='mouth:'+row['view']+':'+row['expression']+':'+row['viseme'] and row['events'] and len(row['events'])==len(set(row['events'])),'wrong exact required mouth component role')
            v=row['view'];ex=[i for i,z in have.items() if z.get('role')=='expression:'+row['expression']]
            need(len(ex)==1,'exact independently approved expression source absent for source mouth requirement')
            yaw=S.get('views',{}).get(v,{}).get('yaw')
            need(type(yaw) in (float,int) and math.isfinite(yaw) and -180<=yaw<=180,'exact independently approved directional source yaw absent')
            g=K['parts']['head'];need(g['frame']=='head','exact canonical head-local geometry required')
            emit(row['role'],v,'C',g,'head',approved([turn[v],*ex],'head','C'),dict(part='head',socket=g['frame'],mouth=dict(view=v,view_yaw=yaw,expression=row['expression'],viseme=row['viseme'],events=row['events'],palette_authority='APPROVED_HEAD_PALETTE_AND_EXACT_SOURCE_EXPRESSION_REFERENCE_NO_GUESSED_LIP_COLOUR',geometry_authority='APPROVED_HEAD_ENVELOPE_ONLY_NEW_INDEPENDENT_MOUTH_LANDMARK_CALIBRATION_REQUIRED')))
    for side in 'LR':
        for v in ('sole','profile'):
            q=[b for b in observed['bindings'] if b['role']=='foot:'+side+':'+v];need(len(q)==1,'exact independent observed foot reference missing')
            geom=K['parts'][side+'foot'];source=approved([turn['side' if v=='profile' else 'back']],'body',side)
            emit('component-foot:'+side+':'+v,v,side,geom,'foot',source,dict(part=side+'foot',socket=geom['frame'],observed_foot=q[0]['raw']))
    for x in S['costume']:
        need(x['anchor'] in SK.JOINTS and all(j in K['parts'] for j in x['joins']),'costume attachment incomplete')
        for v in VIEWS:
            emit('component-costume:'+x['name']+':'+x['side']+':'+v,v,x['side'],dict(anchor=x['anchor'],joins=x['joins']),x['name'],approved([turn[v]],'costume',x['side']))
    hair=I['hair']
    if original is not None:
        from assets import original_provenance as OP
        subject=OP.subject(original,entity,state);h=subject['hair'];mat='hair' if h['status']=='present' and 'hair' in subject['palette'] else None
        need(subject['palette']==S['palette']['neutral'] and subject['metric']['height_m']==S['height'] and hair['source_fact']==original['intent']['id'] and hair['status']==h['status'] and hair['material']==mat and (h['status']=='absent' or mat is not None),'exact original owner-authored hair status/palette material required')
        need(all(z.get('authored',{}).get('intent')==original['intent'] and z['authored'].get('source_record')==original['source_record'] for z in D['assets']+S['hands']),'original C2 view provenance differs from exact authorized actor intent')
        hf=dict(id=original['intent']['id'],value=dict(status=h['status'],material=mat));need(not I['props'],'original prop local grip needs separately approved calibration; no invented author fact')
    else:hf=fact(asof,hair['source_fact'],entity,'hair')
    need(hf['value']=={'status':hair['status'],'material':hair['material']},'hair appearance/material does not match authorized exact source state')
    if hair['status']=='present':
        for v in VIEWS:emit('component-hair:'+v,v,'C',dict(anchor='head'),hair['material'],approved([turn[v]],'hair'),dict(source_fact=hf['id']))
    else:need(hair['material'] is None,'absent hair cannot have material')
    registered={z['role'].split(':',1)[1]:i for i,z in have.items() if z.get('role','').startswith('prop:')}
    need(len(registered)==sum(z.get('role','').startswith('prop:') for z in have.values()),'duplicate approved prop source role')
    Pspec={x['id']:x for x in I['props']};need(set(Pspec)==set(registered) and len(Pspec)==len(I['props']),'every approved source prop needs exact attachment calibration; no extra prop')
    for id,x in sorted(Pspec.items()):
        need(set(x)=={'id','canonical_prop','side','material','source_fact','prop_grip_point'} and x['side'] in ('L','R') and type(x['prop_grip_point']) is list and len(x['prop_grip_point'])==3 and all(type(t) in (int,float) and math.isfinite(t) for t in x['prop_grip_point']),'independent prop local grip point required')
        f=fact(asof,x['source_fact'],x['canonical_prop'],'prop-grip-point')
        need(f['value']=={'side':x['side'],'point_m':x['prop_grip_point']} and have[registered[id]].get('attaches')==dict(subject=actor,joint=x['side']+'hand'),'prop attachment inconsistent with signed source')
        side=x['side'];patch=K['patches'][side+'palm']
        for v in VIEWS:emit('component-prop:'+id+':'+v,v,side,dict(socket=side+'wrist',grip_patch=side+'palm',hand_grip_point=patch['center'],prop_grip_point=x['prop_grip_point']),x['material'],approved([registered[id]],'prop',side,registered[id]),dict(source_fact=f['id'],prop=id))
    # Exact actual selected original C2 art file hash plus separately
    # observed foot references. Additional camera views remain candidates;
    # existing single-view C3 pack cannot silently substitute them.
    need(jobs and len({j['id'] for j in jobs})==len(jobs),'duplicate or empty component job inventory')
    expected=set(srcs.values())|{j['component']['observed_foot']['sha256'] for j in jobs if 'observed_foot' in j['component']}
    need(len(refs)==len(expected) and {r['sha256'] for r in refs}==expected and len({r['id'] for r in refs})==len(refs),'exact selected approved component reference images missing/extra/aliased')
    out=dict(format=HISTORICAL_FORMAT if historical else DD.FORMAT,version=HISTORICAL_FORMAT if historical else DD.RULES,authority='CURRENT_HISTORICAL_COMPONENT_GEOMETRY_ONLY_NO_PROVIDER_DISPATCH' if historical else AUTHORITY,
             work_order=pins['recipe'],intent=pins['intent'],model=None if historical else I['model'],references=sorted(refs,key=lambda x:x['id']),jobs=sorted(jobs,key=lambda x:x['id']),
             component_basis=dict(sheet=pins['sheet'],skeleton=pins['skeleton'],candidate_recipe=pins['recipe'],state=state,source_record=pins['source_record'],hair_source=hf['id'],hair_status=hair['status'],hair_material=hair['material'],active_views=list(VIEWS)),
             provider_authorized=False,art_approved=False,production_release=False)
    if original is not None:out['component_basis']['original_intent']=original['intent']
    if mouth_basis is not None:out['component_basis']['mouth_source']=mouth_basis
    out['jobs_sha256']=AD.digest(out);return out

def derive_selected(m,c,rec,selected,guards,intent_id,I,*,historical=False):
    from assets import design_adoption as DA
    ids=[i for i in selected if rec[i][1]['kind']!='code']
    def one(kind):
        hits=[i for i in ids if rec[i][1]['kind']==kind];need(len(hits)==1,'exact selected '+kind+' required');return hits[0]
    si=one('character-sheet');ki=one('skeleton');ri=one(DA.RECIPE_KIND);original=None;extra=set();mouth=None
    from finish import mouth_source_requirements as MS
    mids=[i for i in ids if rec[i][1]['kind']==MS.KIND];need(len(mids)<=1,'ambiguous source mouth requirements')
    need(not any(rec[i][1]['kind']==MS.KIND for i in guards),'source mouth requirement must be exact selected, never guard-only')
    if any(m.d['artifacts'][i]['kind']=='narration' for i in m._upstream(ri)):need(len(mids)==1,'reviewed spoken C2 source requires exact selected source mouth requirements')
    from assets import original_authoring as OA
    if any(rec[i][1]['kind'] in OA.ORIGINAL_KINDS for i in ids):
        from assets import original_provenance as OP
        from studio import typed_component_inputs as TCI
        paired=TCI.live(m,c,rec,ids,guards,intent_id)
        if paired is None:
            ci=next(i for i in ids if rec[i][1]['kind'] in OA.ORIGINAL_KINDS);ai=one(OA.KIND);q=W.exact_json(rec[ci][0].read_bytes(),'current original typed source');pi,original=OA.original_context(m,c,rec,ci,ai);extra.add(ai)
        else:
            ci,ai,q,pi,original,plan_inputs=paired
            extra.update({ai,*plan_inputs})
    else:
        ci=one('chapter-source-record');q=W.exact_json(rec[ci][0].read_bytes(),'current original chapter source');pi=q['package']['id']
    need(pi in ids,'exact authorized source direct parent required')
    need(all(not a['draft'] for _,a in rec.values()) and DA.approved_live(m,si,'character-sheet') and DA.approved_live(m,ki,'skeleton') and DA.approved_live(m,ri,'design-recipe') and DA.approved_live(m,ci,'source-context'),'current independently approved C2/rig/recipe/source evidence required')
    PC.approved(c,m,[*selected,*guards])
    S=W.exact_json(rec[si][0].read_bytes(),'approved sheet');K=W.exact_json(rec[ki][0].read_bytes(),'approved rig');O=W.exact_json(rec[ri][0].read_bytes(),'observed sheet recipe')
    from assets.design_paths import scoped_base
    sheet_base=scoped_base(S,rec[si][0].parent,m.root)
    by=[(p,a) for p,a in rec.values() if p==(sheet_base/S['design_set']['file']).resolve() and a['sha256']==S['design_set']['sha256']]
    need(len(by)==1,'approved design-set source not exact registered ancestor');D=W.exact_json(by[0][0].read_bytes(),'approved design set')
    need(SH.approval_state(S,D,m.trust)[0]=='approved','owner-approved C2 exact sheet required')
    if original is not None:
        need(OP.current_context(c,si) is not None,'original C2 current actual source provenance absent');a={}
    else:
        a=W.exact_json(rec[pi][0].read_bytes(),'chapter package')['request']['chapter_context']['world_reference']['catalog_as_of']
        need(q['as_of_sha256']==a['answer_sha256'],'foreign authorized as-of evidence')
    if mids:
        mi=mids[0];extra.add(mi);need(DA.approved_live(m,mi,'mouth-source-requirements'),'current independently replayed exact source mouth roster required')
        mouth=W.exact_json(rec[mi][0].read_bytes(),'source mouth requirements');pl=mouth['inputs']['plan']['id']
        need(pl in rec and pi in m._upstream(pl) and (original is None or ('plan' in q and (q['plan']['id']==pl or q['plan']['id'] in m._upstream(pl))) or (rec[ci][1]['kind']==OA.SCENE_SOURCE and ci in m._upstream(pl))),'mouth source from a foreign source or retimed plan')
    refs=set(ids)-{si,ki,ri,ci,pi,intent_id}-extra
    need(refs and refs<=(m._all_upstream(si)|m._all_upstream(ri)),'reference image not independently approved C2/observed candidate ancestry')
    pins={k:PC.pin(rec[i][1]) for k,i in dict(sheet=si,skeleton=ki,recipe=ri,source_record=ci,intent=intent_id).items()}
    if mids:pins['mouth_source']=PC.pin(rec[mids[0]][1])
    return recipe(S,K,D,O,a,I,pins,[PC.pin(rec[i][1]) for i in sorted(refs)],original=original,historical=historical,mouth=mouth)
