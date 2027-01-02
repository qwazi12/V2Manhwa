"""Typed native prop declarations following independent lighting review.

No pixel access or rendering. Empty props require an explicit current source
roster, the same guarded physics proof and complete all-rate layer records.
"""
from pathlib import Path

from studio import chapter_environment_returns as E, chapter_light_requests as L
from studio import typed_render_requests as R

A,PC,RUN,need,FR,DS = R.A,R.PC,R.RUN,R.need,R.FR,R.DS
P = E.PROP
KEYS = ('prop_render_work','prop_layer_scope','prop_raster_requests')
CHECKS = ((P.PW.MODE,P.PW.RULES,['PRW-01','PRW-02']),
          (P.LS.MODE,P.LS.RULES,['PLS-01']),
          ('prop-raster-requests',P.PR.RULES,['PRRS-01']))


def _orders(graph,row,scene,profile,roles,z):
    """Resolve exact render guards and replay all three department orders."""
    by,out,_,_,selected,guards = graph
    owners = {o['id']:s for s,items in out.items() for o in items}
    def one(kind):
        i, = [o['id'] for items in out.values() for o in items if o['kind']==kind]
        return i
    R.TP._match_scene(row,scene,profile)
    rules = DS.contract(scene,profile)
    rq = z['render_request']
    rs = owners[rq]
    need(profile['source_mode']=='typed-text' and profile['render_mode']=='ordinary-prop'
         and profile['character_mode']=='native-generated' and profile['audio_mode']=='wordless'
         and profile['rates']==[24,48,60] and all(z[k]==row[k] for k in
             ('scene','plan','stage','motion','camera')) and rq==one(R.RP.KIND)
         and RUN.coordinator_mode(by[rs])==R.RP.MODE,'current typed ordinary render request required')
    chosen,protected = list(selected[rs]),list(guards[rs])
    from studio import typed_picture_requests as picture
    visual,proof = R.RP.roles(picture._records(graph),chosen,protected)
    kinds = ('prop-continuity-production','approved-native-state-join',R.T.P.KIND,
             R.T.R.KIND,'native-obligation-intent',R.C.P.RETURN_KIND,'background-observation')
    bound = {}
    for key,kind in zip(FR.GUARDS,kinds):
        bound[key], = [i for i,(_,o) in guards[rs].items() if o['kind']==kind]
    tracks,layout = z['actor_tracks'],z['background_layout']
    need(set(protected)==set(bound.values()) and bound['prop_proof']==proof
         and bound['source_performance']==R.T.local_stage(by)
         and bound['background_observation']==roles['background_observation']
         and chosen==[z['motion'],z['camera'],visual['xsheet'],z['picture'],*visual['designs']]
         and tracks==one('actor-state-tracks') and layout==one('background-layout')
         and {z[k] for k in ('plan','stage','motion','camera','actor_tracks')}<=selected[owners[proof]].keys()
         and {layout,z['environment_art_work']}<=selected[owners[bound['background_observation']]].keys(),
         'missing local render guard or stale layout, state or performance evidence')
    refs = sorted([one('story-source'),z['light_world_evidence']])
    need(z['light_world_evidence']==z['world_evidence']!=z['wind_evidence'],
         'substituted local lighting proof')
    for key,mode,ids in [('light_request',L.NL.REQUEST,[layout,*refs]),
                         ('light',L.E.LIGHT,[layout,z['light_request'],*refs])]:
        sid = owners[z[key]]
        need(z[key]==one(mode) and RUN.coordinator_mode(by[sid])==mode
             and list(selected[sid])==ids and not guards[sid], 'wrong current '+mode)
    art = sorted(roles['environment_props'])
    need(art==sorted(o['id'] for items in out.values() for o in items if o['kind']==E.EAR.PROP_KIND)
         and type(scene['props']) is list and len(set(scene['props']))==len(scene['props'])
         and bool(art)==bool(scene['props']),'missing prop evidence or unexpected isolated prop')
    values = {R.ROLE:[rq],'background-layout':[layout],'prop-continuity-production':[proof],
              'stage':[z['stage']],'actor-tracks':[tracks],'environment-props':art}
    result = dict(z,**bound,xsheet=visual['xsheet'],packs=visual['designs'],prop_count=len(scene['props']))
    positions = {s:n for n,s in enumerate(by)}
    qs = []
    for key,mode in zip(KEYS,P.MODES):
        order, = [o for o in scene['orders'] if o['role']==mode]
        deps = DS._active(order,rules,values)
        need(order['applicable'] and DS._mode(order)==mode and rules[mode].mode=='production'
             and deps['inputs']==list(rules[mode].direct) and not deps['guards'],
             'changed prop work order or hidden guard')
        ids = [i for k in deps['inputs'] for i in values[k]]
        parents = [owners[i] for i in ids]
        params = DS._params(order,scene)
        sid = params['output_id']
        hits = [s for s,st in by.items() if st.get('run',[None])[-1]==mode
                or any(o['kind']==mode for o in out[s])]
        need(hits==([sid] if sid in by else []) and (sid not in owners or owners[sid]==sid)
             and (sid not in by or positions[sid]>positions[owners[z['light']]])
             and len(set(parents))==len(ids) and all(len(out[s])==1 and not by[s].get('diagnostic')
                                                     for s in parents if s in by),
             'duplicate, premature or ambiguous '+mode)
        qs.append(dict(id=sid,mode=mode,inputs=ids,needs=parents,params=params))
        owners[sid],values[mode],result[key] = sid,[sid],sid
    return qs,result


def coverage(project,scene,z,art,pins,docs):
    """Require current witnesses separately. Recheck the exact returned clocks."""
    work,layer,raster = docs
    refs = {k:pins[z[name]] for k,name in [('request','render_request'),('layout','background_layout'),
            ('physics','prop_proof'),('stage','stage'),('tracks','actor_tracks'),('motion','motion'),
            ('camera','camera'),('picture','picture'),('xsheet','xsheet')]}
    refs['art'] = [pins[i] for i in sorted(art)]
    need(work['format']==P.PW.RULES and work['inputs']==refs and work['holds']==[]
         and work['production_release'] is False and work['all_numeric_orders_known'] is True
         and work['authority']=='SOURCE_BOUND_NUMERIC_PROP_WORK_NO_RASTER'
         and sorted(r['id'] for r in work['prop_role_roster'])==sorted(scene['props'])
         and len(work['rows'])==len(art),'stale prop work, art, order or scope')
    scope = dict(request=refs['request'],work=pins[z['prop_render_work']])
    clock = [f for rows in FR.clocks(scene).values() for f in rows]
    need(layer['format']==P.LS.RULES and layer['production_release'] is False
         and layer['authority']=='PROP_LAYER_WORK_SCOPE_ONLY_NO_PIXEL_OR_RELEASE_APPROVAL'
         and all(layer[k]==v for k,v in scope.items())
         and PC.canon([{k:f[k] for k in clock[0]} for f in layer['frames']])==PC.canon(clock)
         and all(f['holds']==[] for f in layer['frames']),'foreign or incomplete native prop layers')
    need(raster['format']==P.PR.RULES and raster['profile']==P.PR.request_profile(project)
         and raster['authority']=='PROP_RASTER_REQUESTS_ONLY_NO_MEDIA_RENDER_OR_READBACK_APPROVAL'
         and raster['production_release'] is raster['provider_authorized'] is False
         and raster['inputs']==dict(scope,layer_scope=pins[z['prop_layer_scope']])
         and PC.canon([f['clock'] for f in raster['frames']])==PC.canon(clock)
         and all(f['ordinary_holds']==[] for f in raster['frames']),
         'foreign or unresolved native prop request scope')
    if not scene['props']:
        need(art==work['rows']==raster['declarations']==[]
             and all(f['units']==[] for f in layer['frames']) and all(
             f['props']==f['ordinary_deferred_auxiliary']==[] and f['base_order']
             and f['base_order']==f['ordinary_numeric_order'] for f in raster['frames']),
             'hidden prop or missing base layers in empty source scope')


def after_light(m,project,home,base_sha,stages,graph,scope,orders,roles,z):
    """Only after the signed guarded request and complete physical light replay."""
    phase = 'Current signed typed scene, render request and calibrated lighting required.'
    try:
        A.MA.active(A.MODE)
        home = Path(home).resolve()
        need(type(m) is A.D.Manifest and m.trust==A.MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha)
             and scope['project_sha256']==PC.digest(project) and project['render_mode']=='ordinary-prop'
             and graph==PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home),phase)
        scene, = orders['scenes']
        row, = scope[R.TP.FIELD]
        qs,z = _orders(graph,row,scene,orders['profile'],roles,z)
        existing = [q['id'] for q in qs if q['id'] in graph[0]]
        need(not set(P.MODES).intersection(scope['bindings']) and set(existing)<=set(scope['auxiliary']),
             'hidden or globally bound prop batch')
        doc,pending,_ = R.TW._replay(project,home,graph,qs,[])
        art = sorted(roles['environment_props'])
        wi = z['environment_art_work']
        ids = [z['render_request'],z['light'],z['light_request'],wi,*art,*existing]
        pins = A._current(m,project,base_sha,stages,graph,ids)
        need(all(A.NRS.witness_default(m,z[k],g) for k,g in (
             ('light_request','light-authoring-request'),('light','light-design'),
             ('light','physical-light'),('render_request','request'))),phase)
        phase = 'Current reviewed native prop scope, layout and isolated artwork required.'
        local = FR._graph(project,home)
        def envelope(i,kind,mode):
            sid,o = local[1][i]
            f = m.file(i)
            need(pins[i]['kind']==kind==o['kind'] and RUN.coordinator_mode(local[0][sid])==mode
                 and f.suffix.lower()=='.json' and f.is_relative_to(Path(m.root).resolve())
                 and f.stat().st_nlink==1 and f.stat().st_size<=R.CRC.MAX_JSON,phase)
            digest,raw = E.W.regular(str(f),'prop metadata',capture=True)
            need(digest==pins[i]['sha256'],phase)
            return dict(pin=pins[i],raw=raw),E.W.exact_json(raw,'prop metadata')
        _,work = envelope(wi,E.EJ.KIND,E.EJ.KIND)
        E._scope(scene,work)
        if art:
            sources = P._artwork(local,z,pins)
            obs = sorted(set(sources.values()))
            docs = FR._authorized(m,project,local,pins,[wi,*art],[local[1][i][0] for i in obs],envelope)
            owed = P._roster(scene,FR.clocks(scene),work)
            need(art==P._match(local,z,pins,work,owed,sources,dict(zip(obs,docs))),phase)
        phase = 'Current independently verified prop work, layers and all-rate raster requests required.'
        for i,(gate,version,rules) in zip(existing,CHECKS):
            R.T._witness(m,i,gate,version,rules)
        if not pending:
            docs = FR._authorized(m,project,local,pins,existing,existing,envelope)
            coverage(project,scene,z,art,pins,docs)
        need(A._current(m,project,base_sha,stages,graph,ids)==pins,phase)
        A.MA.active(A.MODE)
        if not pending and not scene['props']:
            from studio import typed_layer_requests as layers
            return layers.after_props(m,project,home,base_sha,stages,graph,scope,orders,roles,z)
        if not pending:
            phase = 'All native base layer and auxiliary source evidence required.'
        return doc,pending,[dict(scope=row['scene'],reason=phase)]
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,OSError,A.D.Blocked,
            RUN.Invalid,A.D.CEL.Hold,A.MA.Refused):
        return project,[],[dict(scope='typed-prop-render',reason=phase)]
