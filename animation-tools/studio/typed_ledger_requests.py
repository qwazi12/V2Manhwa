"""One typed ordinary scene. Require the *measured* all-rate raster roster.

This continuation only proposes the existing ledger worker. It reads registered
JSON and live witness rows. Pixel replay stays with the independent ledger gate.
"""
from pathlib import Path

from studio import typed_prop_render_requests as T, typed_cel_returns as C
from render import ordinary_prop_ledger as LED, native_layer_provenance as NLP

PC,A,RUN,need,DS = T.PC,T.A,T.RUN,T.need,T.DS
NW,PR,TW = LED.NW,LED.PR,T.R.TW
RASTER = 'bloodshot-raster'


def request(project,home,graph,row,scene,profile,roles,z,specs):
    """Rebuild the scene order. Never infer empty scope from missing copies."""
    by,out,_,_,selected,guards = graph
    owners = {o['id']:s for s,items in out.items() for o in items}
    prior,bound = T._orders(graph,row,scene,profile,roles,z)
    need(bound==z and type(z['prop_count']) is int and z['prop_count']==0
         and scene['props']==roles['environment_props']==[]
         and project['render_mode']=='ordinary-prop' and project['fps']==[24,48,60]
         and all(r['id'] in by for r in prior),'exact empty ordinary prop declarations required')
    TW._replay(project,home,graph,prior,[])
    rule = DS.contract(scene,profile)[LED.MODE]
    order, = [o for o in scene['orders'] if o['role']==LED.MODE]
    need(order['applicable'] and DS._mode(order)==LED.MODE and rule.mode=='production'
         and not rule.many,'missing ordinary ledger work order')
    params = DS._params(order,scene)
    sid = params['output_id']
    hits = [s for s,st in by.items() if LED.WORKER in st.get('run',())
            or any(o['kind'] in (LED.KIND,'bloodshotlayers') for o in out[s])]
    need(hits==([sid] if sid in by else []) and (sid not in owners or owners[sid]==sid),
         'foreign, duplicate or alternate ledger')
    actual = [o['id'] for items in out.values() for o in items if o['kind']==RASTER]
    expected = sorted(s['id'] for s in specs)
    need(actual and sorted(actual)==expected and not any(
         o['kind']==PR.ORDINARY_RAW for items in out.values() for o in items),
         'missing, repeated or extra native raster or hidden prop')
    qi,pi,wi,li = [z[k] for k in ('render_request','prop_raster_requests','prop_render_work','prop_layer_scope')]
    for spec in specs:
        stage = owners[spec['id']]
        ids = [p['id'] for p in spec['parents']]
        need(spec['uses'] and len(ids)==3 and ids[0]==qi and list(selected[stage])==ids and not guards[stage]
             and RUN.coordinator_mode(by[stage])=='raster'
             and tuple(o['kind'] for _,o in selected[stage].values()) in LED.NRS.ROLES,
             'wrong selected native raster sources')
    chosen = [qi,pi,wi,li,*expected]
    parents = [owners[i] for i in chosen]
    need(len(set(parents))==len(chosen) and all(len(out[s])==1 and not by[s].get('diagnostic')
         for s in parents),'aliased or diagnostic ledger input')
    return dict(id=sid,mode=LED.MODE,inputs=chosen,needs=parents,params=params)


def coverage(q,F,request_pin,specs,pins,records):
    """Every layer on every native frame, including all cross-rate uses."""
    bound = []
    for spec in specs:
        i = spec['id']
        a = records[i]
        parents = [pins[j] for j in LED.PC.selected(a)]
        need(NW.pin(a)==pins[i] and parents==spec['parents']
             and a['parents']==[{k:p[k] for k in ('id','version','fp','sha256')} for p in parents]
             and PC.canon(spec)==PC.canon(NW.spec(request_pin,spec['recipe'],spec['uses']))
             and spec['uses'],'stale or substituted materialization')
        bound.append((spec,a))
    return NW.ledger_recipe(q,F,bound)[0]


def after_auxiliary(m,project,home,base_sha,stages,graph,scope,orders,roles,z,q,F,specs):
    phase = 'Current signed typed scene and complete reviewed layer declarations required.'
    try:
        A.MA.active(A.MODE)
        home = Path(home).resolve()
        need(type(m) is A.D.Manifest and m.trust==A.MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha)
             and PC.digest(project)==scope['project_sha256']
             and graph==PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home),phase)
        row, = scope[T.R.TP.FIELD]
        scene, = orders['scenes']
        req = request(project,home,graph,row,scene,orders['profile'],roles,z,specs)
        sid = req['id']
        by,owners,selected,_ = T.FR._graph(project,home)
        need(LED.MODE not in scope['bindings'] and (sid not in by or sid in scope['auxiliary'])
             and set(req['needs'])<=set(scope['auxiliary']),phase)
        qi,pi,wi,li = req['inputs'][:4]
        ids = [*req['inputs'],z['light']]+([sid] if sid in by else [])
        pins = A._current(m,project,base_sha,stages,graph,ids)
        records = m.d['artifacts']

        def metadata(i):
            producer,o = owners[i]
            a = C.RI.current(m,i,o['kind'])
            need(NW.pin(a)==pins[i] and m.file(i).is_relative_to(Path(m.root).resolve())
                 and m.file(i).stat().st_nlink==1,'changed or aliased ledger metadata')
            mode = RUN.coordinator_mode(by[producer])
            if mode in RUN.MEDIA_MODES:
                with A.MA.stage_scope(m,project,mode,by[producer]['makes']):
                    A.MA.active(mode)
                    return C.RI.metadata(m,a)
            return C.RI.metadata(m,a)

        phase = 'Exact independently checked physics, prop work, scope and request clocks required.'
        need(A.NRS.witness_default(m,qi,'request') and A.NRS.witness_default(m,z['light'],'physical-light')
             and PC.canon(metadata(qi))==PC.canon(q),phase)
        T.R.coverage(scene,q,project['name'],list(selected[owners[qi][0]]),pins)
        for label,key in [('movement','motion'),('camera','camera'),('xsheet','xsheet'),('layerplan','picture')]:
            need(PC.canon(metadata(z[key]))==PC.canon(F[label]),phase)
        docs = [metadata(i) for i in (wi,li,pi)]
        T.coverage(project,scene,z,[],pins,docs)
        packet = docs[2]
        rec = {i:(m.file(i),records[i]) for i in pins}
        for key in ('background_layout','prop_proof','stage','actor_tracks'):
            metadata(z[key])
        ctx = A.Ctx(PC.ROOT,project,m.file(pi),m=m,id=pi)
        LED.require_empty(m,ctx,rec,qi,pi,wi,li,q,F,packet)

        phase = 'Every native layer use needs a current independently measured raster.'
        base = coverage(q,F,pins[qi],specs,pins,records)
        for spec in specs:
            i = spec['id']
            need(A.NRS.witness_default(m,i,RASTER),phase)
            result, = C._witness(m,i,'raster-source-evidence','NRS-01')
            uses = [f"{u['rate']}:{u['n']}:{u['layer']}" for u in spec['uses']]
            need(result['rule']=='NRS-01' and sorted(result['units'])==sorted(uses)
                 and result['missing_units']==[],phase)
        doc,pending,_ = TW._replay(project,home,graph,[req],[])
        phase = 'Current ordinary prop ledger and independent measured OPL-01 required.'
        if not pending:
            C._witness(m,sid,'prop-layer-ledger','OPL-01')
            ledger = metadata(sid)
            measured = ledger['base_measurements']
            need(NLP.empty_parents(records,sid,qi,pi,ledger)=={wi,li}
                 and set(measured)==set(req['inputs'][4:])
                 and all(v['artifact']==pins[i] for i,v in measured.items())
                 and LED.same(ledger,LED.combine(q,F,packet,pins[qi],pins[pi],base,measured,[])),phase)
            phase = 'Current ordinary prop scene and independent scene proof required.'
        need(A._current(m,project,base_sha,stages,graph,ids)==pins,phase)
        A.MA.active(A.MODE)
        if not pending:
            from studio import typed_candidate_requests as candidate
            return candidate.after_ledger(m,project,home,base_sha,stages,graph,scope,orders,
                                          roles,z,sid,specs)
        return doc,pending,[dict(scope=scene['scene'],reason=phase)]
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,OSError,A.D.Blocked,
            RUN.Invalid,A.D.CEL.Hold,A.MA.Refused):
        return project,[],[dict(scope='typed-ledger',reason=phase)]
