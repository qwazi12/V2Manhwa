"""Late native source layout authoring: exact derived request and independent
signed owner/reviewer response on that immutable request. Never adds a raw
source root or invents detached WSP signature. No image/provider operations."""
from pathlib import Path
from world import source_proof as SP,background_plan as B,background_gate as BG
from finish import production_cels as PC,production_cel_worker as CW,cel_on_record as CEL
from motion import worker as W
from studio import role_output as RO,media_authority as MA
from studio.art_terminal_verifier import signed
from manifest import Manifest
WORKER='world/native_layout_authoring.py';REQUEST='background-layout-authoring-request';RESULT='background-layout-authoring-result';MODES=(REQUEST,RESULT)
RULES='native-layout-authoring-5';PACKET='native-layout-authoring-packet-1';OWNER='layout-authoring-owner';REVIEW='layout-source-review';OWNER_RULE=OWNER+'-1';REVIEW_RULE=REVIEW+'-1'
CONTEXT_KINDS=('story-source','plan-2','stage','motion','camera','picture-plan','world-directives')
SOURCE_KINDS=('original-story-source-record','chapter-source-record','typed-scene-asset-source-authority','chapter-scene-asset-source-authority')
class Hold(ValueError):pass
def need(ok,msg):
    if not ok:raise ValueError(msg)
def wait(ok,msg):
    if not ok:raise Hold(msg)
def one(rec,ids,k):
    z=[i for i in ids if rec[i][1]['kind']==k];need(len(z)==1,'exact selected '+k+' required');return z[0]
def data(rec,i):return CEL.read(rec[i][0])
def declaration(mode,id):
    need(mode in MODES and PC.AD.ident(id),'exact native layout authoring request')
    return dict(id=id,kind=mode,path=RO.scoped(id,mode+'.json'))
def grant(m):
    wait(m.source_ok(),'current independent owner source grant required')
    d=m.d['source']
    return dict(event=d['event'],scope_sha256=W.sha(W.canon(d['scope'])),origin=d['origin'])
def context_ids(rec,selected):
    ids=[i for i in selected if rec[i][1]['kind']!='code']
    ctx={k:one(rec,ids,k) for k in CONTEXT_KINDS};sources=[i for i in ids if rec[i][1]['kind'] in SOURCE_KINDS]
    need(len(sources)==1 and set(ids)=={*ctx.values(),*sources},'exact source-rights and all native context roles')
    ctx['source-record']=sources[0];return ctx
def chapter_unit_panels(package,source,first):
    """Exact sentence-to-canonical-panel mapping already independently sealed
    in current authorized chapter reader package. Never guess panel by text."""
    from plan import readings as RD,story as ST
    need(package.get('format')=='chapter-reader-package-1','exact current chapter reader package required')
    q=package['request'];ctx=RD.chapter_contract(q,q['text'])
    need(package['request_sha256']==q['request_sha256'] and package['source_sha256']==q['source_sha256'] and source==ST.text_source(q['text'],'typed story'),'normalized story differs from exact chapter package')
    wait(not ctx['unresolved'],'current chapter panel source unresolved')
    mapping={r['unit']:r['panel'] for r in ctx['reader_unit_map']};panels={r['panel']:r for r in ctx['panels']};out={}
    for u in first:
        need(u in mapping and mapping[u] in panels,'missing exact chapter unit-to-panel source mapping')
        p=panels[mapping[u]]
        wait(not p['credit_only'] and W.ishex(p.get('analysis_sha256')) and W.ishex(p.get('crop_sha256')),'current visible chapter unit has no authorized analysis/crop source')
        out[u]=dict(panel_id=p['panel'],analysis_sha256=p['analysis_sha256'],crop_sha256=p['crop_sha256'])
    return out
def chapter_sources(m,rec,src,story,first):
    d=data(rec,src)
    def exact_registered(pin,kind):
        i=pin['id'];need(i in rec and i in m._upstream(src),'foreign/guard-only actual chapter source record')
        a=rec[i][1];need(a['kind']==kind and pin=={k:a[v] for k,v in (('id','id'),('version','version'),('fingerprint','fp'),('sha256','sha256'))},'stale exact chapter source record bytes/version')
        return i
    pi=exact_registered(d['package'],'data');package=data(rec,pi);rows=chapter_unit_panels(package,data(rec,story),first)
    allowed={r['id']:r for r in d['inputs']};out={}
    for unit,r in rows.items():
        aids=[i for i,p in allowed.items() if i in rec and rec[i][1]['kind']=='data' and p['sha256']==r['analysis_sha256']]
        cps=[i for i,p in allowed.items() if i in rec and rec[i][1]['kind']=='panel' and p['sha256']==r['crop_sha256']]
        wait(len(aids)==len(cps)==1,'exact authorized chapter analysis/crop source missing or ambiguous')
        i=exact_registered(allowed[aids[0]],'data');j=exact_registered(allowed[cps[0]],'panel')
        out[unit]=dict(panel_id=r['panel_id'],record=PC.pin(rec[i][1]),panel=PC.pin(rec[j][1]))
    return out
def numeric_context(m,c,rec,selected,guards):
    ctx=context_ids(rec,selected);SP.require_local_scope(m,c.project,list(ctx.values()));grant(m);PC.approved(c,m,[*selected,*guards])
    story,plan,stage,motion,camera,picture=(ctx[k] for k in CONTEXT_KINDS[:6]);src=ctx['source-record'];wd=ctx['world-directives']
    # Real current approved source record must descend from exact normalized
    # story/plan where its kind supports it; chapter has exact source package
    # ancestor of both normalized story and current plan instead.
    a=rec[src][1];up=m._upstream(src)
    local=SP.local_plan_record(rec,plan);projection=None
    if local and a['kind']=='chapter-scene-asset-source-authority':
        from series import chapter_scene_asset_source as CA
        from studio import chapter_scene_ordinary as CRO
        from motion import chapter_scene_runtime as CRT
        from gateset import Ctx
        need(SP.local_runtime(rec,plan)[1]==CRT.PLAN and src in m._upstream(plan) and story in up and not a['draft'] and not [i for i in guards if rec[i][1]['kind']!='code'],'foreign or guard-only chapter scene asset authority')
        with MA.stage_scope(m,c.project,CA.SOURCE,CA.declaration(CA.SOURCE,src)):
            F=CA.gate(Ctx(c.root,c.project,rec[src][0],m=m,id=src));wait([x['verdict'] for x in F]==['PASS'],'current canonical chapter asset source held')
            d=data(rec,src)
        projection=SP.local_projection(c,m,rec,plan,story,d['reading']['id'])
        need(d['format']==CA.SOURCE_RULE and d['normalized']==projection['source'] and d['reading']==projection['reading'] and d['source']==projection['chapter_source'] and d['chapter_record']==projection['chapter_record'] and d['source_event']==projection['source_event']==m.d['source']['event'],'foreign current canonical chapter source/reader/asset authority')
        CRO.prior(c,m,rec,stage,CRO.STAGE)
        need(plan in PC.selected(rec[stage][1]),'foreign exact chapter local stage')
    elif local:
        from series import scene_asset_source as SA
        from gateset import Ctx
        wait(a['kind']==SA.SOURCE,'ordinary local source plan requires exact current original source scene authority, chapter ordinary route pending')
        need(src in m._upstream(plan) and story in up and a['draft'] is False and not [i for i in guards if rec[i][1]['kind']!='code'],'foreign or guard-only original source-local asset authority')
        F=SA.gate(Ctx(c.root,c.project,rec[src][0],m=m,id=src));wait([x['verdict'] for x in F]==['PASS'],'current exact source-local original asset authority held')
        d=data(rec,src);projection=SP.local_projection(c,m,rec,plan,story,d['reading']['id'])
        need(d['format']==SA.SOURCE_RULE and d['normalized']==projection['source'] and d['reading']==projection['reading'] and d['source_event']==projection['source_event']==m.d['source']['event'],'foreign exact current source/reader/asset authority')
        from motion import scene_ordinary_geometry as OG
        OG.producer(c,stage,OG.STAGE)
        need(rec[stage][1]['kind']=='stage' and plan in PC.selected(rec[stage][1]) and m.d['source']['origin']=='original-typed-story','foreign exact ordinary local stage or source origin')
    elif a['kind']=='original-story-source-record':
        need({story,plan}<=up,'foreign original-story source record')
    elif a['kind']=='chapter-source-record':need(src in m._upstream(story) and src in m._upstream(plan),'foreign current chapter source record')
    else:raise ValueError('scene asset authority is only valid for exact approved ordinary local plan')
    need({plan,stage}<=m._upstream(wd),'world directives differ from current plan/stage context')
    C={k:PC.pin(rec[i][1]) for k,i in (('story',story),('plan',plan),('stage',stage),('motion',motion))}
    # Existing context validates exact source story, source unit timing,
    # current plan/stage/motion identity and full native clock. Adapter
    # provides actual selected references only, no reconstructed raw record.
    refs={'parents':[dict(id=i) for i in ctx.values()]}
    values,clock,units,first,shots=(SP.local_context({'context':C},rec,refs,projection) if projection else SP.context({'context':C},rec,refs,native_story=True))
    if projection:values['source_projection']={k:v for k,v in projection.items() if k!='story'}
    M,Cam,Pic=(data(rec,i) for i in (motion,camera,picture))
    need(Cam['format']=='camera-1' and Pic['format']=='picture-plan-2' and M['format']=='motion-3' and motion in m._upstream(camera) and motion in m._upstream(picture) and camera in m._upstream(picture),'foreign native motion/camera/picture lineage')
    # Source analysis records must already be exact authorized ancestors,
    # not later generic files. One exact panel crop for each visible source.
    by=chapter_sources(m,rec,src,story,first) if a['kind']=='chapter-source-record' else {}
    if projection and projection.get('origin')=='canonical-chapter-panels':
        from motion import chapter_scene_runtime as CRT
        from world import chapter_environment_native_material as EM
        r=projection['chapter_record'];need(r['id'] in up and PC.pin(rec[r['id']][1])==r,'foreign current canonical chapter record')
        by=chapter_sources(m,rec,r['id'],story,first)
        roles={z['panel']:z for z in projection['source_panel_roles']}
        need(set(by)==set(first) and set(z['panel_id'] for z in by.values())==set(projection['source_panels']) and all(z['panel_id'] in roles and z['record']['sha256']==roles[z['panel_id']]['analysis_sha256'] and z['panel']['sha256']==roles[z['panel_id']]['crop_sha256'] for z in by.values()),'foreign/omitted source-local chapter panel crop or analysis')
        metric=CRT.read(rec,projection['metric_return']['id']);adoption=metric['proof']['environment_scope']
        need(SP.digest(adoption)==projection['environment_material_scope_sha256'],'foreign chapter documentary material scope')
        values['chapter_environment_materials']=EM.motion_material_scope(values['stage'],M,adoption)
    allowed=m._upstream(src)|m._upstream(story)
    for u in units.values():
        if u.get('kind')!='panel' or u['id'] not in first or u['id'] in by:continue
        matches=[i for i in allowed if i in rec and rec[i][1]['kind']=='data' and rec[i][1]['sha256']==u.get('record_sha256')]
        wait(len(matches)==1,'exact authorized source panel analysis missing')
        p=matches[0];panels=[i for i in m._upstream(p) if i in rec and rec[i][1]['kind']=='panel']
        wait(len(panels)==1,'exact authorized source panel crop missing')
        by[u['id']]=dict(record=PC.pin(rec[p][1]),panel=PC.pin(rec[panels[0]][1]))
    return ctx,C,values,clock,units,first,shots,M,Cam,Pic,by
def request(m,c,rec,selected,guards):
    ctx,C,values,clock,units,first,shots,M,Cam,Pic,by=numeric_context(m,c,rec,selected,guards)
    g=grant(m);out=dict(format=REQUEST+'-2',inputs={k:PC.pin(rec[i][1]) for k,i in ctx.items()},context=C,source_grant=g,
        clock=dict(hz=M['hz'],samples_n=M['samples_n'],rates=Pic['fps'],size=Pic['size']),
        obligations=dict(lighting_transitions=source_light_transitions(values['plan'],clock),objects=[x['id'] for x in M['objects']],surfaces=[dict(id=x['id'],object=x['object'],material=x.get('material')) for x in M['surfaces']],shots=shots,units=[dict(id=i,first_native_i=first[i],panel_source=by.get(i)) for i in sorted(first)]),
        authority='CURRENT_AUTHORIZED_SOURCE_LAYOUT_AUTHORING_REQUEST_ONLY',production_release=False)
    if 'source_projection' in values:out['source_projection']=values['source_projection']
    if 'chapter_environment_materials' in values:out['chapter_environment_materials']=values['chapter_environment_materials']
    return out
def expected(layout,end,shots):
    """Compact state spans with actual whole exact per-tick typed values.
    Each span claims from its earliest tick; no later source event can
    justify earlier geometry/state. Legacy slots remain unchanged."""
    slim=dict(layout,locations=[{k:v for k,v in r.items() if k!='states'} for r in layout['locations']])
    wanted,missing=SP.slots(slim,end,shots);need(not missing,'incomplete native background layout fields')
    values={k:SP.pointer(slim,k) for k in wanted}
    for n,r in enumerate(layout['locations']):
        states=r['states'];need([q['i'] for q in states]==list(range(end+1)),'incomplete exact native location state track')
        wait(all(all(SP.text(q.get(k)) and q[k].strip().lower() not in ('unknown','not stated','unresolved') for k in ('id','weather','lighting')) for q in states),'unknown exact native location state/weather/light')
        lo=0
        while lo<=end:
            value={k:v for k,v in states[lo].items() if k!='i'};hi=lo
            while hi<end and {k:v for k,v in states[hi+1].items() if k!='i'}==value:hi+=1
            k=f'/locations/{n}/states/{lo}:{hi}';segment=states[lo:hi+1]
            need(len(wanted)<SP.MAX_FIELDS,'exact authored state coverage exceeds field budget')
            wanted[k]=dict(path=k,scope=[lo,hi],value_sha256=SP.digest(segment));values[k]=segment;lo=hi+1
    return wanted,values
def claims(packet,req,values,clock,units,first,shots,panel_docs):
    need(type(packet) is dict and set(packet)=={'format','request','author','layout','claims'} and packet['format']==PACKET and isinstance(packet['author'],str) and packet['author'].strip(),'invalid exact authored response packet')
    layout=packet['layout'];wanted,typed=expected(layout,clock.terminal_i,shots);out={}
    for row in packet['claims']:
        need(type(row) is dict and set(row)=={'path','scope','value_sha256','relation','evidence'} and row['path'] in wanted and row['path'] not in out,'foreign/duplicate authored layout field claim')
        k=row['path'];w=wanted[k];v=typed[k];e=row['evidence'];unit=e.get('unit')
        need(row['scope']==w['scope'] and row['value_sha256']==w['value_sha256'] and unit in first and first[unit]<=w['scope'][0],'stale field or future/excluded source provenance')
        relation=row['relation']
        if relation=='source-quote':
            need(set(e)=={'artifact','unit','span','quote'} and e['artifact']==req['context']['story'],'wrong exact source quote record')
            SP.quote(values,first,units,unit,e['span'],e['quote'],w['scope']);need(SP.literal(v,e['quote']),'source quote does not literally support authored value')
        elif relation=='panel-description':
            need(set(e)=={'artifact','unit','pointer'} and unit in panel_docs and e['artifact']==panel_docs[unit]['pin'] and unit in units,'foreign source panel record')
            need(SP.same(SP.pointer(panel_docs[unit]['data'],e['pointer']),v),'source panel description differs')
        elif relation=='engineering-assumption':
            # Explicitly owner-approved authored design assumption, never a
            # fabricated raw assumption artifact or source-confirmed fact.
            need(set(e)=={'artifact','unit','span','quote','method','units','reason'} and e['artifact']==req['context']['story'] and e['method'] in ('engineering-model','author-choice') and e['units']==SP.field_units(k,v) and SP.text(e['reason']),'invalid explicit owner authored scope/units/assumption')
            SP.quote(values,first,units,unit,e['span'],e['quote'],w['scope'])
        else:raise ValueError('unsupported independent layout claim relation')
        # Explicit no-sky is allowed only as an authored/verified absence.
        # All unknown strings/nulls otherwise hold (including state span contents).
        wait((v is not None or k.endswith('/sky')) and (not isinstance(v,str) or (SP.text(v) and v.strip().lower() not in ('unknown','not stated','unresolved'))),'unknown layout authored value')
        out[k]=row
    wait(set(out)==set(wanted),'incomplete exact independent layout field coverage')
    return wanted,out
def owner_evidence(packet):
    need(len(W.canon(packet))<=64*1024*1024,'bounded exact authored layout packet')
    return [dict(rule=OWNER,verdict='PASS',observed='Owner approved exact authored source-layout response and explicitly marked assumptions; no new source grant or art release',packet=packet)]
def reviewer_evidence(packet):
    return [dict(rule=REVIEW,verdict='PASS',observed='Independent reviewer verified exact current authored layout claim evidence and all native source state scopes',packet_sha256=W.sha(W.canon(packet)))]
def source_locations(P,M,L,units,first,clock):
    """Exact symbolic room identity constraints, not physical navigation.

    A signed author may resolve unknown design choices, not contradict an
    already independently grounded source location. The current layout has
    one location per object and per shot; genuine multi-room transitions
    require a different native world/location trajectory, not disappearance.
    """
    from plan import schema as PS
    from grey3d.motion3_clock import exact_index,rational
    step=exact_index(clock.hz/rational(P['timing']['hz'],positive=True),'source/native frame')
    V=PS.View(P);known={};surfaces={}
    for place in P['places']:
        p=place['prov'];u=p.get('unit')
        if p.get('kind')=='source' and u in first:
            need(u in units and type(p['span']) is list and len(p['span'])==2 and 0<=p['span'][0]<p['span'][1]<=len(units[u]['text']) and units[u]['text'][slice(*p['span'])]==p['quote'],'invalid exact source location anchor')
            known[place['id']]=first[u]
        for face in place['surfaces']:
            need(face['id'] not in surfaces,'ambiguous source surface location')
            surfaces[face['id']]=place['id']
    declared={x['id']:x['location'] for x in L['objects']};shots={x['id']:x['location'] for x in L['shots']}
    fixed={}
    for o in M['objects']:
        oid=o['id']
        if oid in V.props:continue
        locs={surfaces[f['id']] for f in M['surfaces'] if f['object']==oid and surfaces.get(f['id']) in known}
        wait(len(locs)<=1,'multi-location source set requires separate exact native scene geometry '+oid)
        if locs:
            loc=next(iter(locs));need(declared[oid]==loc,'source set surface assigned to contradictory location '+oid)
            fixed[oid]=loc
    def locate(state,id,tick,seen=frozenset()):
        if not isinstance(id,str) or id in seen:return set()
        seen=seen|{id};location=surfaces.get(id,id if id in known else fixed.get(id))
        if location in known:return {location} if known[location]<=tick else set()
        if id in state['people']:
            q=state['people'][id]
            return locate(state,q.get('support'),tick,seen) if q['present'] else set()
        if id in state['things']:
            q=state['things'][id];return locate(state,q.get('at'),tick,seen)|locate(state,q.get('held_by'),tick,seen)
        return set()
    # An explicit source transition may not yet update the symbolic
    # support track (e.g. entering another named room). Do not keep using
    # the old room or assert arrival from a target alone: hold unsupported
    # transitions until the actual native location trajectory is resolved.
    for i in V.order:
        a=V.A[i];t=V.T[i]['effect']*step;target=a.get('target')
        if a.get('role')=='told' and a.get('verb') in ('walk','run','enter') and target in known and known[target]<=t:
            before=locate(V.before[i],a['actor'],t)
            if before and target not in before:
                after=locate(V.after[i],a['actor'],t)
                wait(after=={target},'source cross-location transition lacks resolved native destination support '+i)
    moments=sorted({0,V.N,*[V.T[i]['effect'] for i in V.order],*[x['f'][0] for x in P['shots']],*[t//step+(t%step!=0) for t in known.values()]})
    trajectories={i:set() for i in V.props}
    for k in moments:
        if not 0<=k<=V.N:continue
        state=V.state_at(k);tick=k*step
        for id,locs in trajectories.items():locs.update(locate(state,id,tick))
    for id,locs in trajectories.items():
        wait(len(locs)<=1,'source prop moves across locations; current layout has no native location trajectory '+id)
        if locs:need(declared[id]==next(iter(locs)),'source prop assigned to contradictory location '+id)
    for shot in P['shots']:
        lo,hi=shot['f'];locs=set()
        for k in moments:
            if lo<=k<hi:
                state=V.state_at(k)
                for id in [shot['focus'],*shot.get('extra',[])]:locs.update(locate(state,id,k*step))
        wait(len(locs)<=1,'source shot subjects span locations; current layout cannot represent cross-room view '+shot['id'])
        if locs:need(shots[shot['id']]==next(iter(locs)),'source shot subjects assigned to contradictory location '+shot['id'])

def opening_environment_continuation(P,unit):
    """Only an opening source unit can scope an already-active environment
    to the opening image. The planner may backdate 'already' to frame zero
    for choreography; a later unit is not evidence of environmental prehistory.
    """
    units=P['source']['units']
    wait(bool(units) and unit==units[0]['id'],'later source continuing environment needs independent prehistory/scene scope; cannot backdate to opening')

def source_weather(P,L,clock):
    """Preserve explicit source precipitation state at the native effect
    clock; do not infer weather from wind/calm, color, wetness or sky.
    This is a symbolic artwork state obligation, not a material simulation.
    Current single-location weather label cannot represent simultaneous
    precipitation types or spatial weather transfers without new authority.
    """
    from grey3d.motion3_clock import exact_index,rational
    events=[e for e in P['reader'].get('source_effects',[]) if e.get('field')=='precipitation']
    if not events:return
    step=exact_index(clock.hz/rational(P['timing']['hz'],positive=True),'source/native weather frame')
    need(clock.terminal_i==P['timing']['frames']*step,'source/native weather duration differs')
    actions={a['event']:a for a in P['actions'] if a['role']=='told'}
    source={r['id']:r for r in P['reader']['events']}
    need(len({r['event'] for r in events})==len(events),'duplicate source precipitation state event')
    active_locs={s['location'] for s in L['shots']}
    wait(len(P['places'])==len(active_locs)==1,'source weather requires explicit spatial scope for multi-location native layout')
    loc=next(iter(active_locs));states=[r for r in L['locations'] if r['id']==loc]
    need(len(states)==1,'foreign active source weather location')
    weather=states[0]['states'];need(len(weather)==clock.samples_n and all(r['i']==i for i,r in enumerate(weather)),'incomplete exact native weather state clock')
    transitions=[]
    for e in events:
        j=e['event'];a=actions.get(j);r=source.get(j)
        need(a is not None and r is not None and e['actor']==a['actor']==r['actor']=='world' and e['verb']==a['verb']==r['verb'] and e['target']==a['target']==r['target'] and e['source']==a['prov'],'foreign exact source precipitation event/quote')
        wait(e['target'] is None,'spatial precipitation event requires explicit receiver/location scope')
        value={'rain':'rain','snow':'snow','rain_stop':'off'}.get(e['verb'])
        wait(value is not None,'unsupported exact source precipitation transition')
        need(e['value']==value and e['phase']==('initial/continuing' if r['already'] else 'transition'),'foreign precipitation state/phase')
        t=P['timing']['actions'][a['id']]['effect']*step
        if e['phase']=='initial/continuing':
            wait(value!='off','source rain cessation lacks explicit initial state')
            opening_environment_continuation(P,r['unit']);t=0
        need(0<=t<=clock.terminal_i,'source precipitation effect outside native clock')
        transitions.append((t,value,j,e['phase']))
    need(all(x[0]<y[0] for x,y in zip(transitions,transitions[1:])),'overlapping/reversed exact source precipitation effects')
    labels={'rain':'rain','snow':'snow','precipitation-off':'off','no-precipitation':'off'}
    prior=None
    for at,value,j,phase in transitions:
        wait(not (prior=='snow' and value=='off') and not (prior in ('rain','snow') and value in ('rain','snow') and prior!=value),'current source weather model cannot resolve simultaneous/switching precipitation '+j)
        prior=value
    # Source prehistory is unknown; do not invent dry/clear state. If the
    # source explicitly places onset later, claiming active rain earlier
    # is an unsupported early emission/state claim, not a palette choice.
    t0,value,j,phase=transitions[0]
    if phase=='transition' and value in ('rain','snow'):
        wait(not any(labels.get(r['weather']) in ('rain','snow') for r in weather[:t0]),'authored precipitation begins before exact source onset '+j)
    for n,(at,value,j,phase) in enumerate(transitions):
        end=transitions[n+1][0] if n+1<len(transitions) else clock.samples_n
        for row in weather[at:end]:
            label=labels.get(row['weather'])
            wait(label is not None,'explicit precipitation state required after source event '+j)
            need(label==value,'authored precipitation state contradicts exact source effect '+j+' at native tick '+str(row['i']))

def source_light_transitions(P,clock):
    """Exact told world darkening obligations from the frozen reader/action
    and world-fact ledger (not a guess from camera color or time of day).
    The source language's `darken` expresses a relative change, not an
    absolute night state, radiometric threshold, light emitter or material.
    Native plan timing is a proposal clock, not measured from real footage.
    """
    from grey3d.motion3_clock import exact_index,rational
    events=[r for r in P['reader']['events'] if r['verb']=='darken']
    acts=[a for a in P['actions'] if a['role']=='told' and (a['verb']=='darken' or a.get('read_as')=='darken')]
    facts=[f for f in P['world']['facts'] if f['what']=='weather or light changes' and f['value']=='darken']
    wanted={r['id'] for r in events};need(len(wanted)==len(events)==len(acts)==len(facts) and {a['event'] for a in acts}==wanted and {f['id'] for f in facts}=={'fact_'+e for e in wanted},'missing/duplicate/foreign exact source darkening event/action/fact roster')
    if not events:return []
    step=exact_index(clock.hz/rational(P['timing']['hz'],positive=True),'source/native lighting frame')
    need(clock.terminal_i==P['timing']['frames']*step,'source/native lighting duration differs')
    units={r['id']:r for r in P['source']['units']};need(len(units)==len(P['source']['units']),'duplicate exact source unit')
    by={a['event']:a for a in acts};fb={f['id']:f for f in facts};out=[]
    for r in events:
        a=by[r['id']];f=fb['fact_'+r['id']];p=a['prov'];unit=units.get(r['unit']);span=p.get('span')
        need(r['actor']==a['actor']=='world' and r['verb']==a['verb']==a.get('read_as')=='darken' and r['target']==a['target'] and p==f['prov'] and p.get('kind')=='source' and p.get('unit')==r['unit'] and p.get('quote')==r['quote'],'foreign exact darkening event/action/source fact')
        wait(r['target'] is None,'source light transition needs explicit spatial/receiver scope')
        wait(unit is not None and isinstance(unit.get('text'),str) and isinstance(span,list) and len(span)==2 and all(type(i) is int for i in span),'exact documentary lighting source unit/span unavailable')
        need(0<=span[0]<span[1]<=len(unit['text']) and unit['text'][span[0]:span[1]]==p['quote'],'source lighting quote/span differs')
        t=P['timing']['actions'][a['id']];f0,f1=t['f'];effect=t['effect']
        need(all(type(i) is int for i in (f0,f1,effect)) and 0<=f0<effect<=f1<=P['timing']['frames'],'invalid exact source light action/effect time')
        if r['already']:
            opening_environment_continuation(P,r['unit'])
            wait(f0==0,'source ongoing darkening prehistory is not independently scoped')
        h=W.sha(W.canon(dict(event=r['id'],action=a['id'],source=p)))
        out.append(dict(event=r['id'],action=a['id'],source=p,start_i=f0*step,effect_i=effect*step,darkening='source-darkening:'+h,darkened_relative='source-darkened:'+h,authority='SYMBOLIC_RELATIVE_SOURCE_CHANGE_ONLY'))
    wait(all(a['effect_i']<b['start_i'] for a,b in zip(out,out[1:])),'overlapping/reversed or unobservable separate source light transitions require an independent time/space disposition')
    return out

def source_lighting(P,L,clock):
    """Keep relative source darkening live through later cuts/terminal tick.
    A reviewed author may mark the relative state, but this is not a light
    quantity, proof of scene-wide darkness or physical material change.
    """
    rows=source_light_transitions(P,clock);prefix=('source-darkening:','source-darkened:')
    def reserved(r):return isinstance(r.get('lighting'),str) and r['lighting'].startswith(prefix)
    if not rows:
        # Non-source lighting remains independently authored, not inferred
        # from source absence. Only reserved source claims need a real event.
        need(not any(reserved(r) for x in L['locations'] for r in x['states']),'phantom source lighting transition without exact reader event');return rows
    locs={s['location'] for s in L['shots']};wait(len(P['places'])==len(locs)==1,'source lighting change needs explicit spatial scope for multi-location native layout')
    loc=next(iter(locs));z=[r for r in L['locations'] if r['id']==loc];need(len(z)==1,'foreign active source lighting location')
    need(not any(reserved(r) for x in L['locations'] if x['id']!=loc for r in x['states']),'source lighting transition assigned to unrelated location')
    states=z[0]['states'];need(len(states)==clock.samples_n and all(r['i']==i for i,r in enumerate(states)),'incomplete exact native source lighting state clock')
    need(not any(reserved(r) for r in states[:rows[0]['start_i']]),'source darkening state begins before exact action')
    for i,r in enumerate(rows):
        end=rows[i+1]['start_i'] if i+1<len(rows) else clock.samples_n
        for q in states[r['start_i']:end]:
            want=r['darkening'] if q['i']<r['effect_i'] else r['darkened_relative']
            wait(reserved(q),'explicit source-relative darkening state required at native tick '+str(q['i']))
            need(q['lighting']==want,'authored lighting state contradicts exact source darkening event/clock at native tick '+str(q['i']))
    return rows

def source_lighting_claims(L,transitions,claims):
    """Reserved event-specific light spans must cite the actual source
    event's exact text, not a generic earlier source/palette author choice.
    The state timeline is still an explicit engineering/author assumption;
    neither a quote nor these metadata labels measure illumination."""
    by={v:r for r in transitions for v in (r['darkening'],r['darkened_relative'])}
    for path,row in claims.items():
        parts=path.split('/')
        if len(parts)!=5 or parts[1]!='locations' or parts[3]!='states':continue
        lo,hi=row['scope'];z=L['locations'][int(parts[2])]['states'][lo]['lighting'];r=by.get(z)
        if r is None:continue
        e=row['evidence'];p=r['source']
        need(row['relation']=='engineering-assumption' and all(e.get(k)==p[k] for k in ('unit','span','quote')),'source-relative lighting span must cite its exact current darkening event as authored timing, not unrelated source')

def approved_response(m,c,rec,request_id):
    a=rec[request_id][1];need(a['kind']==REQUEST,'exact typed layout authoring request required')
    req=data(rec,request_id);s=PC.selected(a);g=PC.guarded(a)
    # Replay independently prior to using owner packet; no downstream result
    # is required to sign or validate the request.
    want=request(m,c,rec,s,g);need(req==want,'current native authoring request differs')
    ov=signed(m,a,OWNER,OWNER_RULE,'owner');rv=signed(m,a,REVIEW,REVIEW_RULE,'reviewer');e=ov['evidence']
    need(type(e) is list and len(e)==1 and 'packet' in e[0] and e==owner_evidence(e[0]['packet']),'exact owner-approved response packet absent')
    p=e[0]['packet'];need(p['request']==PC.pin(a) and p['author']==ov['by'] and rv['evidence']==reviewer_evidence(p) and rv['key_id']!=ov['key_id'] and rv['by']!=ov['by'],'reviewer must be independent of exact owner/author and packet scope')
    ctx,C,values,clock,units,first,shots,M,Cam,Pic,by=numeric_context(m,c,rec,s,g)
    L=p['layout'];parents={k:BG.pin(rec[ctx[v]][1]) for k,v in (('motion','motion'),('camera','camera'),('plan','picture-plan'))}
    need(L.get('format')==B.LAYOUT and L['parents']==parents,'stale exact layout geometry source pins')
    for rate in Pic['fps']:B.Layout(M,L,Pic,Cam,clock,B.export_rate(rate),*Pic['size'])
    if 'source_projection' in values:
        from studio.reader_attestation import principal_identity
        need(principal_identity(ov['by'])==principal_identity(m.d['source']['by']) and ov['key_id']==m.d['source']['key_id'] and principal_identity(ov['by'])!=principal_identity(rv['by']),'source-local layout owner must be current source-grant owner, with distinct independent reviewer')
        loc=values['plan']['places'];need(len(loc)==1 and L['scene']==values['source_projection']['scene'] and {x['id'] for x in L['locations']}=={loc[0]['id']} and all(x['location']==loc[0]['id'] for x in L['objects']+L['shots']),'local native layout changed exact source scene/location')
    if 'chapter_environment_materials' in values:
        from world import chapter_environment_native_material as EM
        EM.background_material_scope(L,values['plan']['places'][0]['id'],M,values['chapter_environment_materials'])
    source_locations(values['plan'],M,L,units,first,clock)
    source_weather(values['plan'],L,clock)
    light_transitions=source_lighting(values['plan'],L,clock)
    panel_docs={u:dict(pin=r['record'],data=data(rec,r['record']['id'])) for u,r in by.items()}
    expected_,rows=claims(p,req,values,clock,units,first,shots,panel_docs)
    source_lighting_claims(L,light_transitions,rows)
    out=dict(format=RESULT+'-2',request=PC.pin(a),context=C,source_grant=req['source_grant'],layout=L,panel_units=by,claims=[rows[k] for k in sorted(rows)],owner_event=ov['event'],reviewer_event=rv['event'],packet_sha256=W.sha(W.canon(p)),authority='CURRENT_OWNER_AND_DISTINCT_REVIEWER_AUTHORED_LAYOUT_SOURCE_PROOF_ONLY',production_release=False)
    if 'source_projection' in values:out['source_projection']=values['source_projection']
    if 'chapter_environment_materials' in values:out['chapter_environment_materials']=values['chapter_environment_materials']
    return out
def result(m,c,rec,selected,guards):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];ri=one(rec,ids,REQUEST);need(set(ids)=={ri},'exact selected current layout request only')
    PC.approved(c,m,[*selected,*guards]);return approved_response(m,c,rec,ri)
def proof(c,m,rec,i):
    a=rec[i][1];need(a['kind']==RESULT,'wrong typed layout source result')
    want=result(m,c,rec,PC.selected(a),PC.guarded(a));need(data(rec,i)==want,'stale current independent layout source result')
    return dict(ledger=want,raw=a,expected={r['path']:{k:r[k] for k in ('path','scope','value_sha256')} for r in want['claims']},claims={r['path']:r for r in want['claims']},missing=[])
def authored(c,m,rec,a,p):
    i=one(rec,PC.selected(a),RESULT);out=proof(c,m,rec,i);d=out['ledger']
    r=d['request']['id'];need(r in PC.selected(a),'current exact layout request missing from adopted layout direct scope')
    need(p.read_bytes()==B.canon(d['layout']),'layout is not exact byte-identical reviewed canonical result')
    for role,kind in (('motion','motion'),('camera','camera'),('plan','picture-plan')):
        j=one(rec,PC.selected(a),kind);need(d['layout']['parents'][role]==BG.pin(rec[j][1]),'adopted native layout geometry differs')
    return out
def stage(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    need(mode in MODES and type(code_only) is bool,'wrong native layout metadata mode')
    if code_only:need(output is None,'code-only preview must not publish');return dict(mode=mode,authority='CODE_ONLY_NO_LAYOUT_PUBLICATION')
    need(RO.matches(declared,declaration(mode,declared['id'])),'wrong exact layout authoring declaration')
    SP.require_local_scope(m,project,selected);grant(m);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    d=(request if mode==REQUEST else result)(live,c,rec,selected,guards)
    CW.snapshot_same(live,c,rec,selected,guards);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==W.sha(raw),'staged native layout metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(mode=mode,output={**declared,'sha256':W.sha(raw)},provider_authorized=False,production_release=False)
def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='NLA-01' if mode==REQUEST else 'NLA-02'
    def row(v,msg):return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='exact current authorized source and native context, independent current owner/reviewer response only',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current authorized source geometry and signed scoped authoring response',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        SP.require_local_scope(c.m,c.project,[c.id]);grant(c.m);m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);d=(request if mode==REQUEST else result)(m,c,rec,PC.selected(a),PC.guarded(a));need(d==CEL.read(c.file),'current exact native layout authoring record differs')
        need(rec==PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id),'native layout source changed')
        return row('PASS','exact typed native layout authoring '+('request; actual owner/reviewer response independently required' if mode==REQUEST else 'result; no visual or provider approval'))
    except (Hold,PC.Hold,SP.Hold,MA.Refused) as e:return row('NEEDS REVIEW',str(e)[:240])
    except Exception as e:return row('FAIL',str(e)[:240])

REGISTRY=[dict(id=r,family='native-layout-authoring',department='background',purpose=p,applies_to=['studio'],checker=WORKER+':gate',inputs=list(CONTEXT_KINDS),unit='artifact',tolerance='exact current source permission and all authored native state/geometry claims; distinct owner/reviewer',tolerance_source='current registered immutable source and native request scope',severity='blocking',controls=[],no_control_reason='actual signed source and independent actual owner/reviewer not authorized; data-only controls not live evidence',faults=f) for r,p,f in [('NLA-01','exact current layout authoring request no source root renewal',['f_native_layout_authoring:test_native_profile_closed_mode_no_late_raw','f_native_layout_authoring:test_existing_source_scope_does_not_expand_with_derived_metadata','native_layout_local_source:test_two_actual_local_numeric_source_contexts','native_layout_local_source:test_exact_static_local_layout_roles','native_layout_local_source:test_no_local_scope_before_tree','chapter_local_world_source:test_static_chapter_layout_roles','chapter_local_world_source:test_two_chapter_numeric_scopes']),('NLA-02','exact signed current source layout response, complete scoped native field coverage',['f_native_layout_authoring:test_unknown_duplicate_and_omitted_claim','f_native_layout_authoring:test_native_state_span_future_and_gaps','f_native_layout_authoring:test_response_exact_review_identity_and_digest','f_native_layout_authoring:test_chapter_sentence_panel_exact_mapping','f_native_layout_authoring:test_chapter_panel_source_refs_bound','native_light_authoring:test_two_native_layouts_source_grant_lifecycle','native_light_authoring:test_named_room_transition_unresolved','native_layout_weather:test_two_source_weather_layout_states','native_layout_weather:test_opening_continuation_not_late_source_backdated_weather_or_light','native_layout_lighting:test_two_explicit_source_transitions_and_claims'])]]
