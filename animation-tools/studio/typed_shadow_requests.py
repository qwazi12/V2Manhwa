"""First source-bound prerequisites for visible ordinary actor shadows.

Declaration only. The caller replays current independent base-layer witnesses
and original designs. A source package cannot certify actor depth, physical
lighting, source-shadow visibility or approval of a painted shadow.
"""
from pathlib import Path

from render import native_environment_package as EP, native_raster_worker as NW
from render import ordinary_auxiliary as OA
from studio import chapter_environment_returns as ER, department_stage_requests as DS
from studio import optical_profile as OP, production_contract as PC, run as RUN

need = PC.need


def _targets(scene,groups,designs,F):
    """Use the original scene clock and current local movement, including shared ticks."""
    motion = F['movement']
    layers = [l for l in F['layerplan']['layers'] if l['kind']=='shadow']
    need(len(layers)==len({l['id'] for l in layers})==len({l['actor'] for l in layers})
         and {l['actor'] for l in layers}==set(scene['actors']),'wrong native shadow roster')
    expected = {}
    for rows in ER.FR.clocks(scene).values():
        for f in rows:
            for layer in layers:
                key = f['shot'],f['i'],layer['id']
                expected.setdefault(key,(layer,[]))[1].append(dict(f,layer=layer['id'],drawn_i=None))
    observed = {k:v for k,v in groups.items() if v[0]['kind']=='shadow'}
    need(PC.canon(sorted(observed.items()))==PC.canon(sorted(expected.items())),
         'missing, duplicate or changed native shadow use')
    holds,targets = [],{}
    geometry = None
    for key,(layer,uses) in sorted(expected.items()):
        shot,tick,lid = key
        actor = layer['actor']
        sample = motion['samples'][tick]
        states = [r['state'] for r in motion['presence'][actor] if r['i'][0]<=tick<=r['i'][1]]
        need(sample['i']==tick and states in (['absent'],['present'])
             and (actor in sample['actors'])==(states==['present']),'unknown current shadow caster')
        if states==['absent']:
            continue  # Already handled by the ordinary actor-absent recipe.
        if key not in designs:
            holds.append(dict(scope=scene['scene'],shot=shot,i=tick,layer=lid,
                              reason='A pinned hard-directional-shadow source design is required.'))
            continue
        i,d = designs[key]
        style = OA.design_shape(d)['style']
        need((d['shot'],d['i'],d['layer'])==key and style['mode']=='hard-directional-shadow'
             and i not in targets,'substituted or repeated present-actor shadow design')
        if geometry is None:
            geometry = OA.static_geometry(motion)
            need(len(geometry)==len(motion['surfaces']),'repeated source surface')
        receiver = style['receiver']
        need(set(style['static_casters'])==set(geometry)
             and style['static_casters'].get(receiver)=='opaque','missing or foreign receiver or caster')
        _,normal = OA.BG.polygon(geometry[receiver],receiver)
        need(normal @ style['toward_world']>OA.EPS,'receiver faces away from authored light')
        targets[i] = uses
    return targets,holds


def _package(graph,z,roles,scene,profile,pins):
    """Exact native source art parents. Never use the legacy detached package intent."""
    by,out,_,anc,selected,guards = graph
    owners = {o['id']:sid for sid,items in out.items() for o in items}
    def producer(i,mode):
        sid = owners[i]
        need(len(out[sid])==1 and not by[sid].get('diagnostic') and not guards[sid]
             and RUN.coordinator_mode(by[sid])==mode,'missing or foreign '+mode)
        return list(selected[sid])

    req = DS.contract(scene,profile)
    order, = [r for r in scene['orders'] if r['role']==EP.MODE]
    need(order['applicable'] and req[EP.MODE].mode=='production' and DS._mode(order)==EP.MODE
         and profile['source_mode']=='typed-text' and profile['render_mode']=='ordinary-prop'
         and profile['character_mode']=='native-generated' and profile['audio_mode']=='wordless'
         and scene['scene']==z['scene']
         and scene['props']==roles['environment_props']==[] and z['prop_count']==0,
         'exact typed ordinary empty-prop source order required')
    params = DS._params(order,scene)
    sid = params['output_id']
    raw, = out[DS.ROOTS['source']]
    story, = out['source-normalization']
    src,norm = raw['id'],story['id']
    need(raw.get('source') and raw['kind']=='data' and PC.hash_ok(raw['hash'])
         and pins[src]['sha256']==raw['hash'] and story['kind']=='story-source'
         and producer(norm,'normalize-source')==[src],'missing original typed story selection')
    rq,layout,catalog = z['render_request'],z['background_layout'],roles['background_catalog']
    geo = [z[k] for k in ER.GEO]
    plates = roles['background_plates']
    layout_inputs = producer(layout,ER.EJ.LAYOUT_MODE)
    local_request = layout_inputs[3]
    need(plates and len(set(plates))==len(plates)
         and producer(catalog,ER.EAR.CATALOG)==[*geo,*plates]
         and layout_inputs==[*geo[1:],local_request,z['background_layout_result']]
         and list(selected[owners[z['background_layout_result']]])==[local_request]
         and norm in selected[owners[local_request]] and owners[norm] in anc[owners[layout]]
         and RUN.coordinator_mode(by[owners[rq]])==ER.FR.RP.MODE
         and roles['background_observation']==z['background_observation']
         and set(guards[owners[rq]])=={z[k] for k in ER.FR.GUARDS}
         and catalog in selected[owners[roles['background_observation']]]
         and list(selected[owners[rq]])==[z['motion'],z['camera'],z['xsheet'],z['picture'],*z['packs']],
         'foreign camera, catalog or guarded native request')
    for plate in plates:
        obs,art,*parents = producer(plate,ER.EAR.PLATE)
        need(obs in roles['environment_observations'] and pins[art]['kind']==ER.DD.RAW_KIND
             and producer(obs,ER.EAR.OBS)[2:]==[art,z['environment_art_work']]
             and parents==[*geo,*sorted([src,norm])],'plate lacks exact local source and observation')
    values = {'render-request':rq,'background-layout':layout,'background-catalog':catalog,
              'source':src,'source-normalized':norm}
    deps = DS._active(order,req,values)
    need(deps['inputs']==list(values) and not deps['guards'],'changed environment source order')
    ids = list(values.values())
    deps = [owners[i] for i in ids]
    need(len(set(deps))==len(ids) and all(len(out[s])==1 and not by[s].get('diagnostic') for s in deps)
         and OP.exact_roles('optical-environment-package',[pins[i]['kind'] for i in ids],native=True),
         'ambiguous or unapproved source package inputs')
    existing = [s for s,items in out.items() if any(o['kind']==EP.E.KIND for o in items)]
    need(existing==([sid] if sid in by else []) and
         (sid not in owners or owners[sid]==sid) and
         (sid not in by or (producer(sid,EP.MODE)==ids and by[sid]['makes']==[EP.declaration(sid)])),
         'foreign, duplicate or changed native receiver package')
    return dict(id=sid,mode=EP.MODE,needs=deps,inputs=ids,params=params)


def _layers(graph,specs,z,roles,targets,F,pins):
    """All measured part/plate uses at each requested rate. Masks cannot replace these."""
    by,out,_,_,selected,guards = graph
    owners = {o['id']:s for s,items in out.items() for o in items}
    layers = {l['id']:l for l in F['layerplan']['layers'] if l['kind'] in ('background','part')}
    need({l['actor'] for l in layers.values() if l['kind']=='part'}==
         {l['actor'] for l in F['layerplan']['layers'] if l['kind']=='shadow'}
         and sum(l['kind']=='background' for l in layers.values())==1,'incomplete actor or plate roster')
    owed = {(u['rate'],u['shot'],u['n'],u['i'],lid)
            for uses in targets.values() for u in uses for lid in layers}
    seen = set()
    qi = z['render_request']
    for spec in specs:
        i = spec['id']
        sid = owners[i]
        src = spec['recipe']['source']
        parents = list(selected[sid])
        need(i in pins and pins[i]['kind']=='bloodshot-raster' and not guards[sid]
             and not by[sid].get('diagnostic')
             and RUN.coordinator_mode(by[sid])=='raster'
             and spec==NW.spec(pins[qi],spec['recipe'],spec['uses'])
             and PC.canon(spec['parents'])==PC.canon([pins[j] for j in parents]),'changed measured base layer or source')
        if src['kind']=='background':
            plate = src['plate']['id']
            need(plate in roles['background_plates'] and src['catalog']['id']==roles['background_catalog'],
                 'wrong measured receiver plate')
            guide, = by[owners[plate]]['makes']
        else:
            need(src['kind']=='part' and src['return_set']['id']==z['cel_returns'],
                 'wrong measured actor return')
        for u in spec['uses']:
            lid = u['layer']
            k = u['rate'],u['shot'],u['n'],u['i'],lid
            need(layers[lid]['kind']==src['kind'] and k not in seen,'foreign or repeated raster use')
            if src['kind']=='background':
                need(guide['shot']==u['shot'] and guide['frames']==[u['i'],u['i']],
                     'another native tick supplied the shadow receiver')
            seen.add(k)
    need(owed<=seen,'missing measured actor or receiver layer at an owed rate')


def shadow_requests(graph,z,roles,groups,designs,*,scene,profile,F,specs,pins):
    """Pure declarations only, after signed after_layers checks. Retain all prior holds."""
    targets,holds = _targets(scene,groups,designs,F)
    if not targets:
        need(not any(o['kind']==EP.E.KIND for items in graph[1].values() for o in items),
             'stale shadow source package without a present authored caster')
        return [],holds
    by,out = graph[:2]
    roots = {o['id']:o for items in out.values() for o in items if o.get('source')}
    need(all(roots[i]['kind']==OA.DESIGN and pins[i]['sha256']==roots[i]['hash']
             for i in targets),'missing pinned approved shadow source')
    _layers(graph,specs,z,roles,targets,F,pins)
    q = _package(graph,z,roles,scene,profile,pins)
    if q['id'] not in by:
        holds.append(dict(scope=scene['scene'],reason='Current reviewed source package and '
                          'independently measured actor and receiver layers required.'))
    holds.append(dict(scope=scene['scene'],reason='Each rate requires calibrated actor and receiver '
                      'depth, native occlusion, an independent physical-light instrument and a signed '
                      'source-shadow visibility intent. No qualified shadow paint consumer is available.'))
    return [q],holds


def after_base(m,project,home,base_sha,stages,graph,scope,orders,roles,z,F,specs,groups,designs,ids,pins,holds):
    """Only from the signed one-scene continuation. Keep every auxiliary hold."""
    from studio import typed_auxiliary_requests as TA, typed_cel_returns as C
    from studio import typed_wind_requests as TW, typed_performance_requests as TP
    A = C.A
    phase = 'A current signed one-scene source and independently approved native layers are required.'
    try:
        A.MA.active(A.MODE)
        home = Path(home).resolve()
        need(type(m) is A.D.Manifest and m.trust==A.MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha)
             and PC.digest(project)==scope['project_sha256']
             and graph==PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home)
             and project['render_mode']=='ordinary-prop' and holds,phase)
        scene, = orders['scenes']
        row, = scope[TW.TP.FIELD]
        TW.TP._match_scene(row,scene,orders['profile'])
        need(row['scene']==scene['scene']==z['scene'] and all(row[k]==z[k] for k in
             ('plan','stage','motion','camera')),phase)
        base = {s['id'] for s in specs}
        sources = TA._roots(graph,scope)
        evidence = base|sources.keys()|{z['render_request'],z['light'],z['prop_raster_requests']}
        need(base and len(base)==len(specs) and evidence<=set(ids)
             and A._current(m,project,base_sha,stages,graph,ids)==pins
             and all(A.NRS.witness_default(m,i,g) for i in base
                     for g in ('bloodshot-raster','raster-source-evidence')),phase)
        phase = 'Current pinned auxiliary designs and exact local caster, receiver and source geometry required.'
        current = {}
        for i,ref in sources.items():
            TP._witness(m,i,OA.DESIGN,OA.DESIGN_RULE,['OAR-01'])
            d = TA._read(ref['path'],ref['sha256'],home)
            key = TA._key(d)
            need(key not in current and pins[i]['sha256']==ref['sha256'],phase)
            current[key] = i,d
        need(current==designs and current.keys()<=groups.keys(),phase)
        proposals,extra = shadow_requests(graph,z,roles,groups,current,scene=scene,
                                          profile=orders['profile'],F=F,specs=specs,pins=pins)
        phase = 'The exact current environment package needs independent source and visual checks.'
        existing = [r['id'] for r in proposals if r['id'] in graph[0]]
        required = list(dict.fromkeys([*ids,*existing,*(i for r in proposals for i in r['inputs'])]))
        full = pins if required==ids else A._current(m,project,base_sha,stages,graph,required)
        need(all(full[i]==p for i,p in pins.items()) and set(existing)<=set(scope['auxiliary']),phase)
        for i in existing:
            C._witness(m,i,'optical-metric-writer','OMW-WRITER')
            C._witness(m,i,'environment-source',EP.E.RULE)
            C._witness(m,i,'production-visual','OMP-SOURCE')
        doc,pending,_ = TW._replay(project,home,graph,proposals,[])
        need(A._current(m,project,base_sha,stages,graph,required)==full,phase)
        A.MA.active(A.MODE)
        if existing:
            from studio import typed_receiver_requests as TR
            return TR.after_package(m,project,home,base_sha,stages,graph,scope,orders,roles,z,F,specs,
                                    groups,current,required,full,existing[0],[*holds,*extra])
        return doc,pending,[*holds,*extra]
    except (ValueError,TypeError,IndexError,KeyError,AttributeError,OSError,A.D.Blocked,
            RUN.Invalid,A.D.CEL.Hold,A.MA.Refused):
        return project,[],[*holds,dict(scope='typed-shadow',reason=phase)]
