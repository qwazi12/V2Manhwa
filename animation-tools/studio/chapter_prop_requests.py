"""Declare the ordinary-prop render request and its source-bound work.

Declarations convey no media permission or approval. Materialized art is
selected only inside registered discovery, using exact environment jobs,
their independently witnessed observations and their current source pins.
"""
from collections import Counter

from studio import chapter_frame_requests as FR, department_stage_requests as DS
from studio import department_graph as DG, production_contract as PC, run as RUN
from studio import scene_pipeline_requests as SP
from world import environment_art_returns as EAR, environment_art_jobs as EJ
from render import request_production as RP, prop_render_work as PW
from render import prop_layer_scope as LS, prop_raster_requests as PR
from motion import worker as W

need = PC.need
MODES = (PW.MODE,LS.MODE,PR.MODE)
ART_INPUTS = ('background_layout','motion','camera','picture','stage','actor_tracks',
              'background_layout_result')


def _order(project,production,scene,z):
    need(project.get('render_mode')=='ordinary-prop' and production
         and production['render_mode']=='ordinary-prop','explicit pinned ordinary-prop profile required')
    need(scene and scene['scene']==z['scene'] and type(z.get('prop_count')) is int
         and z['prop_count']==len(set(scene['props']))==len(scene['props'])>0,
         'exact current local source prop roster required')
    profile = dict(production,source_mode='chapter-package',rates=PC.rates_of(project))
    DS.contract(scene,profile)
    need(all(r['applicable'] for r in scene['orders'] if r['role'] in ('render-request',*MODES)),
         'inapplicable chapter prop order')
    return FR.clocks(scene)


def _render_inputs(z,chapter,owners):
    ids = [z[k] for k in ('motion','camera','xsheet','picture')]+z['packs']
    protected = [z[k] for k in FR.GUARDS]+[chapter]
    need(len(set(ids+protected))==len(ids+protected),'aliased prop render inputs or guards')
    need([owners[i][1]['kind'] for i in ids]==['motion','camera','xsheet','picture-plan']+
         ['asset-pack']*len(z['packs']) and z['packs'] and
         [owners[i][1]['kind'] for i in protected]==['prop-continuity-production',
         'approved-native-state-join','source-performance-requirements','source-reaction-scope',
         'native-obligation-intent',EAR.PC.RETURN_KIND,'background-observation',
         'approved-chapter-global-source-scope'],'wrong selected or guarded chapter prop role')
    return ids,protected


def extend_local_requests(add,z,chapter,scene,production,project,by,owners,selected,guards,
                          requests,supplied):
    """Run after chapter picture, background, state and return roles resolve."""
    def result(reason=None,**roles):
        return dict(roles=roles,holds=[reason] if reason else [],can_execute=False,production_release=False)
    if project.get('render_mode')!='ordinary-prop' and (production or {}).get('render_mode')!='ordinary-prop':
        return result()
    if not production or not scene or not z.get('prop_count'):
        return result('ordinary-prop requires the exact chapter profile, metric orders and source props')
    _order(project,production,scene,z)
    missing = [k for k in (*FR.LOCAL,'plan','stage','actor_tracks','background_layout',
                           'shot_plan','sound_plan','articulations','rigs') if not z.get(k)]
    if missing:
        return result('missing chapter prop render roles: '+', '.join(missing))
    ids,protected = _render_inputs(z,chapter,owners)
    pending = {q['id']:q for q in requests}
    def parents(i):
        sid,_ = owners[i]
        if sid in by:
            need(not by[sid].get('diagnostic'),'diagnostic prop render dependency')
            return list(selected[sid]),set(guards[sid])
        q = pending[sid]
        need(q['params']['output_id']==i,'foreign pending prop dependency')
        dep = set(q['needs'])
        return q['inputs'],{j for j,(s,_) in owners.items() if s in dep and j not in q['inputs']}

    plan,stage,m,c,x,p,t = (z[k] for k in ('plan','stage','motion','camera','xsheet','picture','actor_tracks'))
    need(plan in parents(chapter)[0] and len(z['articulations'])==len(z['rigs'])==len(z['packs']) and
         parents(x)==([plan,m,z['shot_plan']],set()) and
         parents(p)==([m,c,x,*z['rigs']],set(z['articulations'])) and
         parents(z['native_obligation_intent'])==([plan,m,x,p,z['sound_plan']],set()),
         'foreign chapter exposure, picture, rig guard or native obligation')
    for name,required in (
            ('motion',[plan,stage]),('camera',[plan,stage,m]),('actor_tracks',[plan,stage,m]),
            ('prop_proof',[plan,stage,m,c,t]),('state_join',[plan,stage,m,c,t,z['prop_proof']]),
            ('source_performance',[plan]),('source_reaction',[plan,stage,m,t,z['source_performance']]),
            ('background_layout',[m,c,p]),('background_observation',[m,c,p,z['background_layout']])):
        need(set(required)<=set(parents(z[name])[0]),'foreign or guard-only chapter '+name)
    jobs = [i for i in parents(z['cel_returns'])[0] if owners[i][1]['kind']==EAR.PC.JOB_KIND]
    need(len(jobs)==1 and set([m,c,x,p,z['shot_plan'],*z['packs']])<=set(parents(jobs[0])[0]),
         'wrong chapter drawing return scope')
    hits = [i for i,(sid,o) in owners.items() if o['kind']==RP.KIND and sid in by and
            set(ids[:4]).intersection(set(selected[sid])|set(guards[sid]))]
    need(len(hits)<=1 and (not hits or parents(hits[0])==(ids,set(protected))),
         'ambiguous or mismatched existing chapter render request')
    qi = add(z['scene'],'render-request',RP.MODE,ids,protected,params=dict(scoped=True))
    need((not hits or hits==[qi]) and z.get('render_request',qi)==qi and
         ('render_request' not in supplied or supplied['render_request']['id']==qi),
         'conflicting registered chapter render request')
    return result(render_request=qi)


def _roster(scene,clocks,work):
    """Cover every prop in the shot's actual location, at every native use."""
    need(work['format']==EJ.FORMAT and work['version']==EJ.RULES and
         work['production_release'] is False and work['rates']==list(clocks) and
         work['jobs_sha256']==W.sha(W.canon({k:v for k,v in work.items() if k!='jobs_sha256'})),
         'stale or foreign environment work')
    roster = {p['id']:p for p in work['prop_role_roster']}
    need(len(roster)==len(work['prop_role_roster']) and set(roster)==set(scene['props']),
         'wrong source prop identities')
    expected = {(r,v['n']):v for r,rows in clocks.items() for v in rows}
    locations,owed,actual = {},{},set()
    for job in work['jobs']:
        guide,h = job['scope'],job['scope_sha256']
        need(h==W.sha(W.canon(guide)) and job['uses'] and
             job['id']==W.sha(W.canon(dict(scope=guide,scope_sha256=h,uses=job['uses']))),
             'wrong environment job or guide')
        for u in job['uses']:
            key = (u['rate'],u['frame'])
            need(PC.canon(expected.get(key))==PC.canon(dict(rate=u['rate'],n=u['frame'],
                 i=u['i'],shot=u['shot'])) and W.ishex(u['source_claims_sha256']),
                 'foreign chapter shot, tick, frame or source claim')
            if guide['role']=='background':
                need(key not in locations and guide['identity']==guide['location'],
                     'ambiguous shot location')
                locations[key] = guide['location']
            else:
                pid = guide['identity']
                item = (*key,pid)
                need(guide['role']=='prop' and guide['prop']['id']==pid and
                     roster[pid]['location']==guide['location'] and item not in actual,
                     'wrong identity, location or repeated prop artwork')
                actual.add(item)
                owed[h,PC.canon(u)] = job
    need(set(locations)==set(expected) and work['uses_n']==len(locations)+len(actual),
         'incomplete native environment clock')
    per_shot = {}
    for key,loc in locations.items():
        need(per_shot.setdefault(expected[key]['shot'],loc)==loc,'shot moved between locations')
    want = {(*key,pid) for key,loc in locations.items() for pid,p in roster.items() if p['location']==loc}
    count = Counter(k[2] for k in want)
    need(actual==want and len(owed)==len(want) and all(v['uses']==count[i] for i,v in roster.items()),
         'missing, repeated or foreign same-location source prop use')
    need(owed,'no current in-shot independent prop artwork required by the source')
    return owed


def _artwork(graph,z,pins):
    """Follow local selected geometry to the exact independent observations."""
    by,owners,selected,guards = graph
    wi = z['environment_art_work']
    ws = owners[wi][0]
    geometry = [z[k] for k in ART_INPUTS]
    need(RUN.coordinator_mode(by[ws])==EJ.KIND and list(selected[ws])==geometry and not guards[ws],
         'wrong local environment work or omitted stage/track input')
    result = {}
    for i,(sid,o) in owners.items():
        if o['kind']!=EAR.PROP_KIND or not set(geometry[:4]).intersection(
                set(selected[sid])|set(guards[sid])):
            continue
        st = by[sid]
        need(i in pins and RUN.coordinator_mode(st)==EAR.PROP and not guards[sid]
             and set(geometry[:4])<=set(selected[sid]),'wrong or pending current isolated prop use')
        oi, = [j for j,(_,a) in selected[sid].items() if a['kind']==EAR.OBS]
        os = owners[oi][0]
        need(RUN.coordinator_mode(by[os])==EAR.OBS and wi in selected[os] and not guards[os],
             'foreign or guard-only prop observation or environment work')
        result[i] = oi
    need(result,'missing independently approved local environment-prop-rgba uses')
    return result


def _match(graph,z,pins,work,owed,art,observations):
    by,owners,selected,_ = graph
    wi = z['environment_art_work']
    need(work['inputs']=={owners[z[k]][1]['kind']:pins[z[k]] for k in ART_INPUTS},
         'environment art work belongs to different source geometry')
    used = set()
    for i,oi in art.items():
        sid = owners[i][0]
        o, = by[sid]['makes']
        d = observations[oi]
        key = (W.sha(W.canon(d['guide'])),PC.canon(o['use']))
        need(key in owed and key not in used and d['format']==EAR.RULES
             and d['production_release'] is False and d['work_orders']==pins[wi]
             and d['job']==o['job'] and d['uses']==owed[key]['uses']
             and d['guide']==owed[key]['scope'],'wrong or repeated prop guide, job or use')
        os = owners[oi][0]
        refs = {SP.exact_pin(pins,SP.pin_shape(d[k],kind)) for k,kind in
                [('raw',EAR.DD.RAW_KIND),('candidate_pack',EAR.DR.PACK_KIND),('job_set',EAR.DD.JOB_KIND)]}
        need(set(selected[os])=={wi,*refs} and by[os]['makes']==[EAR.declaration(EAR.OBS,oi,d['job'])],
             'foreign candidate pack or source material')
        expected = {oi,d['raw']['id'],*(z[k] for k in ART_INPUTS[:4]),
                    *(SP.exact_pin(pins,p) for p in d['guide']['source_refs'])}
        need(set(selected[sid])==expected and pins[i]['sha256']==d['raw']['sha256'],
             'isolated prop materialization differs from observed raw source or geometry')
        used.add(key)
    need(used==set(owed),'missing independently approved per-use artwork')
    return sorted(art)


def _chain(doc,home,z,chapter,art):
    """Submit a complete batch, reusing only exact chapter declarations."""
    from studio import chapter_pipeline_requests as CP
    graph = FR._graph(doc,home)
    by,owners,selected,guards = graph
    reuse = CP._reuse_lookup(doc,home,DG.ROOT,selected,guards)
    qi = z['render_request']
    qs = owners[qi][0]
    ids,protected = _render_inputs(z,chapter,owners)
    need(RUN.coordinator_mode(by[qs])==RP.MODE and list(selected[qs])==ids
         and set(guards[qs])==set(protected),'changed selected render parents or guard roster')
    need(art and art==sorted(set(art)) and all(owners[i][1]['kind']==EAR.PROP_KIND for i in art),
         'missing or aliased current isolated prop art')
    pending,roles = [],{}
    def add(key,mode,inputs):
        hits = [i for i,(sid,o) in owners.items() if sid in by and o['kind']==mode
                and set(inputs).intersection(set(selected[sid])|set(guards[sid]))]
        need(len(hits)<=1 and (not hits or (list(selected[owners[hits[0]][0]])==inputs
             and not guards[owners[hits[0]][0]])),'conflicting or stale '+mode)
        deps = [owners[i][0] for i in inputs]
        sid = 'prop-'+PC.digest([z['scene'],mode,inputs])[:36]
        q = dict(id=sid,mode=mode,needs=deps,inputs=inputs,params=dict(output_id=sid))
        worker,_,outputs = DG.declaration(mode,sid,q['params'])
        old = reuse(q,worker,outputs[0],[])
        if old:
            i = old['makes'][0]['id']
            need(hits==[i] and (sid not in owners or sid==i),'ambiguous current '+mode)
        else:
            need(not hits and sid not in by and sid not in owners,'existing prop declaration collision')
            i = sid
            owners[i] = (sid,outputs[0])
            pending.append(q)
        need(z.get(key,i)==i,'foreign chapter '+key)
        roles[key] = i
        return i
    pw = add('prop_render_work',PW.MODE,[qi,z['background_layout'],z['prop_proof'],
                                       z['stage'],z['actor_tracks'],*art])
    ls = add('prop_layer_scope',LS.MODE,[qi,pw])
    add('prop_raster_requests',PR.MODE,[qi,pw,ls])
    return (DG.extend(doc,pending,home)['project'] if pending else doc),pending,roles


def registered(m,project,continuation,home,pins,envelope):
    """Discover current approved art only in the existing signed scope."""
    from studio import media_authority as MA
    need(continuation['can_execute'] is False and continuation['production_release'] is False,
         'static chapter continuation required')
    if project.get('render_mode')!='ordinary-prop':
        return continuation
    graph = FR._graph(project,home)
    doc = continuation['project']
    holds,reports,pending,scenes = [],{},[],[]
    for old in continuation['scenes']:
        z = dict(old)
        scenes.append(z)
        key = z['scene']
        need(key not in reports,'duplicate chapter scene')
        report = reports[key] = dict(status='HELD',production_release=False)
        try:
            need(z.get('render_request'),'missing current chapter prop render declaration')
            scene = continuation['department_orders'][key]
            clocks = _order(project,continuation['production_profile'],scene,z)
            wi = z.get('environment_art_work')
            need(wi in pins,'current approved environment art work required')
            art = _artwork(graph,z,pins)
            obs = sorted(set(art.values()))
            stages = [graph[1][i][0] for i in obs]
            # Reuse signed private stage checks before any receipt replay or
            # bounded metadata reads. No observed pixels are read here.
            docs = FR._authorized(m,project,graph,pins,[wi,*art],stages,envelope)
            e,d = envelope(wi,EJ.KIND,EJ.KIND)
            ref,work = SP.document(e,EJ.KIND,pins)
            need(ref==pins[wi] and d==work,'foreign environment work')
            owed = _roster(scene,clocks,work)
            ids = _match(graph,z,pins,work,owed,art,dict(zip(obs,docs)))
            doc,new,roles = _chain(doc,home,z,continuation['global_roles']['source_scope'],ids)
            z.update(roles)
            pending.extend(new)
            report.update(status='DECLARED_NOT_APPROVED',roles=roles,uses=len(ids),
                          declaration_count=len(new),reused=len(roles)-len(new))
        except (KeyError,IndexError,ValueError,TypeError,AttributeError,OSError,MA.Refused) as error:
            report['reason'] = str(error)[:200]
            holds.append(dict(scope=key,reason='ordinary prop render work held: '+report['reason']))
    return dict(continuation,project=doc,scenes=scenes,requests=continuation['requests']+pending,
                holds=continuation['holds']+holds,prop_render_setup=reports)
