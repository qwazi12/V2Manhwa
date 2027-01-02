"""One typed scene into the ordinary guarded request. Metadata only.

Retain every source, actor, art and world guard, including prop continuity
when the exact prop roster is empty. Never invoke or authorize a renderer.
"""
from pathlib import Path

from render import request_production as RP
from studio import chapter_frame_requests as FR, chapter_registered_continuation as CRC
from studio import typed_cel_returns as C, typed_performance_requests as T
from studio import typed_wind_requests as TW

A,DS,PC,RUN,TP,need = C.A,C.C.DS,C.PC,C.RUN,C.C.TP,C.need
ROLE = 'render-request'
GUARDS = ('prop-continuity-production','cel-returns','background-observation',
          'approved-native-state-join','native-obligation-intent',T.P.KIND,T.R.KIND)


def request(graph,row,scene,profile,roles,perf,reaction):
    """Bind the ordinary order to the selected projection and no chapter alias."""
    by,out,_,anc,selected,guards = graph
    owners = {o['id']:s for s,items in out.items() for o in items}
    TP._match_scene(row,scene,profile)
    FR.clocks(scene)
    rules = DS.contract(scene,profile)
    order, = [o for o in scene['orders'] if o['role']==ROLE]
    need(profile['source_mode']=='typed-text' and profile['render_mode']=='ordinary-prop'
         and profile['character_mode']=='native-generated' and profile['audio_mode']=='wordless'
         and order['applicable'] and DS._mode(order)==RP.MODE and rules[ROLE].mode=='production'
         and roles['environment_props']==scene['props']==[],
         'exact typed ordinary scene and empty prop scope required')

    def one(kind):
        matches = [s for s,items in out.items() if any(o['kind']==kind for o in items)]
        need(len(matches)==1 and len(out[matches[0]])==1,'exactly one current '+kind+' required')
        return out[matches[0]][0]['id']

    def parents(i):
        return selected[owners[i]]

    p,s,m,c = (row[k] for k in ('plan','stage','motion','camera'))
    x,pic = one('xsheet'),one('picture-plan')
    sh,sound = one('shot-plan'),one('sound-plan')
    jobs,returns = one(C.P.JOB_KIND),one(C.P.RETURN_KIND)
    packs = [i for i,(_,o) in selected[row['stages']['actor_binding']].items()
             if o['kind']=='asset-pack']
    need(len(packs)==len(row['actors'])>0 and list(parents(x))==[m,sh,p]
         and list(parents(pic))[:3]==[m,c,x] and jobs in parents(returns)
         and {m,c,x,pic,sh,*packs}<=parents(jobs).keys()
         and [i for i,(_,o) in parents(jobs).items() if o['kind']=='asset-pack']==packs,
         'wrong projected drawing jobs, approved packs or picture')
    tracks,air = one('actor-state-tracks'),one('air-tracks')
    prop,join,noi = (one(k) for k in (GUARDS[0],GUARDS[3],GUARDS[4]))
    bg,plan = one('background-observation'),one('background-requests')
    need([bg,plan]==[roles['background_observation'],roles['background_requests']]
         and {m,c,pic}<=parents(plan).keys() and set(parents(bg))=={plan,*parents(plan)}
         and not guards[owners[bg]] and not guards[owners[plan]]
         and list(parents(noi))==[p,m,x,pic,sound]
         and {p,s,m,c,tracks,air}<=parents(prop).keys()
         and {p,s,m,c,tracks,air,prop}<=parents(join).keys(),
         'foreign measured plates, native obligations or state admission')
    need(perf==T.local_stage(by) and reaction==one(T.R.KIND)
         and RUN.coordinator_mode(by[owners[reaction]])==T.R.MODE
         and list(parents(perf))[0]==p and {p,s,m,tracks,perf}<=parents(reaction).keys()
         and reaction==T._identity(T.R.MODE,list(parents(reaction))),
         'exact projected performance and reaction guards required')

    values = dict(motion=m,camera=c,exposure=x,picture=pic)
    values.update({'asset-pack@'+a:i for a,i in zip(row['actors'],packs)})
    values.update(dict(zip(GUARDS,[prop,returns,bg,join,noi,perf,reaction])))
    values.update({'actor-tracks':tracks,'air-tracks':air})
    bound = {k:[owners[i]] for k,i in values.items()}
    edges = DS._active(order,rules,bound)
    inputs = [values[k] for k in edges['inputs']]
    protected = [values[k] for k in edges['guards']]
    from studio import typed_picture_requests as picture
    RP.roles(picture._records(graph),inputs,protected)
    deps = [owners[i] for i in inputs+protected]
    need(inputs==[m,c,x,pic,*packs] and edges['guards']==list(GUARDS)
         and edges['ancestors']==['actor-tracks','air-tracks']
         and len(set(deps))==len(deps) and all(len(out[d])==1 and not by[d].get('diagnostic')
                                               for d in deps),
         'missing or aliased render input or required guard')
    params = dict(DS._params(order,scene),scoped=True)
    sid = params['output_id']
    found = [s for s,st in by.items() if RP.WORKER in st.get('run',())
             or any(o['kind']==RP.KIND for o in out[s])]
    need(found==([sid] if sid in by else []) and (sid not in owners or owners[sid]==sid),
         'duplicate or substituted guarded render request')
    if found:
        need(list(selected[sid])==inputs and set(guards[sid])==set(protected)
             and {owners[tracks],owners[air]}<=anc[sid], 'changed guard or render ancestry')
    return dict(id=sid,mode=RP.MODE,inputs=inputs,needs=deps,params=params),protected


def coverage(scene,document,project_name,inputs,pins):
    """The registered request must preserve every local frame on every clock."""
    def reference(i):
        p = pins[i]
        return dict(id=i,kind=p['kind'],version=p['version'],fingerprint=p['fp'],sha256=p['sha256'])
    refs = {k:reference(i) for k,i in zip(('movement','camera','xsheet','layerplan'),inputs)}
    refs['designs'] = [reference(i) for i in inputs[4:]]
    clocks = FR.clocks(scene)
    rates = {r:dict(fps=[int(r),1],frames_n=len(rows),
             frames=[dict(n=f['n'],i=f['i'],shot=f['shot']) for f in rows]) for r,rows in clocks.items()}
    need(document['format']==RP.RQ.FORMAT and document['version']==RP.RQ.VERSION
         and document['project']==project_name and document['may']==RP.RQ.MAY
         and document['may_not']==RP.RQ.MAY_NOT
         and PC.canon(document['inputs'])==PC.canon(refs)
         and PC.canon(document['rates'])==PC.canon(rates),
         'missing, reordered or stale request frames or inputs')


def after_performance(m,project,home,base_sha,stages,graph,scope,orders,roles,perf,reaction):
    """Called only after the live plate, cel, performance and reaction checks."""
    phase = 'Current signed typed source, production graph and private roster required.'
    try:
        A.MA.active(A.MODE)
        home = Path(home).resolve()
        need(type(m) is A.D.Manifest and m.trust==A.MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha)
             and PC.digest(project)==scope['project_sha256']
             and graph==PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home),phase)
        row, = scope[TP.FIELD]
        scene, = orders['scenes']
        phase = 'Exact local state, measured plates and drawing returns required for the render request.'
        TP.verify_scope(project,scope,home,graph)
        need(project['render_mode']==scope['render_mode']==orders['profile']['render_mode']
             and ROLE not in scope['bindings'],phase)
        q,protected = request(graph,row,scene,orders['profile'],roles,perf,reaction)
        sid = q['id']
        need(sid not in graph[0] or sid in scope['auxiliary'],'hidden local render request')
        doc,pending,_ = TW._replay(project,home,graph,[q],[])
        inputs = q['inputs']
        ids = [*inputs,*protected]
        phase = 'Current signed design, state, projection and art witnesses required.'
        if not pending:
            phase = 'Current independent RQ-01 and ARQ-01 evidence and signed render approval required.'
            ids.append(sid)
        pins = A._current(m,project,base_sha,stages,graph,ids)
        RP.roles({i:(None,m.d['artifacts'][i]) for i in ids},inputs,protected)
        T._witness(m,perf,'source-performance',T.P.RULES,['SPREQ-01'])
        T._witness(m,reaction,'reaction-scope',T.R.RULES,['REACT-SCOPE-01','REACT-SCOPE-02'])
        if not pending:
            T._witness(m,sid,'request',RP.RQ.RULES,['ARQ-01','RQ-01'])
            f = m.file(sid)
            need(f.suffix=='.json' and f.resolve()==f and f.is_relative_to(Path(m.root).resolve())
                 and f.stat().st_nlink==1 and f.stat().st_size<=CRC.MAX_JSON,phase)
            digest,raw = RP.W.regular(str(f),'approved render metadata',capture=True)
            need(digest==pins[sid]['sha256'],phase)
            coverage(scene,RP.W.exact_json(raw,'approved render metadata'),project['name'],inputs,pins)
        need(A._current(m,project,base_sha,stages,graph,ids)==pins,phase)
        A.MA.active(A.MODE)
        if not pending:
            from studio import typed_light_requests as light
            return light.after_request(m,project,home,base_sha,stages,graph,scope,orders,
                                       dict(roles,render_request=sid))
        reason = 'Current independent request checks and signed render approval required.'
        return doc,pending,[dict(scope=row['scene'],reason=reason)]
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,OSError,A.D.Blocked,
            RUN.Invalid,A.D.CEL.Hold,A.MA.Refused):
        return project,[],[dict(scope='typed-render-request',reason=phase)]
