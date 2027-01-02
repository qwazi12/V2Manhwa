"""Declare scoped independent prop-scene acquisitions, never observations.

Use the authorized current graph for discovery and the proposed graph only
for declaration. No image, mask, renderer, observer or approval is created.
"""
from studio import department_graph as DG, department_stage_requests as DS
from studio import production_contract as PC, policy as PL, run as RUN
from studio import scene_pipeline_requests as SP
from render import ordinary_prop_scene_bridge as SB, request_production as RP

need = PC.need
KINDS = ('renderrequest','motion','camera','picture-plan',SB.LED.KIND,SB.PR.KIND,
         SB.PP.CANDIDATE,SB.OPA.ALL,SB.NRA.CAP)
GUARDS = ('prop_proof','state_join','source_performance','source_reaction',
          'native_obligation_intent','cel_returns','background_observation')
LOCAL = ('motion','camera','xsheet','picture','packs',*GUARDS)


def _graph(project,home):
    by,out,_,_,selected,guards = PC.project_structure(project,PL.POLICY,DG.ROOT,home)
    owners = {o['id']:(sid,o) for sid,rows in out.items() for o in rows}
    return by,owners,selected,guards


def _parents(graph,z,chapter,capability,pins,records,*,typed_scene=None):
    """A shared pack, guard or observer cannot identify a scene."""
    by,owners,selected,guards = graph
    def current(i,kind):
        sid,o = owners[i]
        need(SP.exact_pin(pins,SP.pin_shape(pins[i],kind))==i and o['kind']==kind
             and not by[sid].get('diagnostic'),'wrong current '+kind)
        return i
    def find(kind,anchors,mode=None):
        hits = [(i,sid) for i,(sid,o) in owners.items() if o['kind']==kind
                and (set(selected[sid])|set(guards[sid])).intersection(anchors)]
        need(len(hits)==1,'one current local '+kind+' required')
        i,sid = hits[0]
        need(RUN.coordinator_mode(by[sid])==(mode or kind) and set(anchors)<=set(selected[sid])
             and (kind=='renderrequest' or not guards[sid]),'foreign or guard-only '+kind)
        return current(i,kind),sid

    if typed_scene is None:
        need(type(z['prop_count']) is int and z['prop_count']>0,'actual local source props required')
    else:
        need(chapter is None and typed_scene['scene']==z['scene'] and typed_scene['props']==[]
             and type(z['prop_count']) is int and z['prop_count']==0
             and not any(o['kind'] in ('approved-chapter-global-source-scope','approved-chapter-coverage')
                         for _,o in owners.values()),'original empty typed scene required')
    m,c,x,p = (current(z[key],kind) for key,kind in
               zip(('motion','camera','xsheet','picture'),('motion','camera','xsheet','picture-plan')))
    qi,qs = find('renderrequest',[m,c,x,p],RP.MODE)
    required = [z[k] for k in GUARDS]
    if typed_scene is None:
        required.append(chapter)
    else:
        need(qi==z['render_request'],'wrong original request')
    need(list(selected[qs])==[m,c,x,p,*z['packs']] and len(set(required))==len(required)
         and set(guards[qs])==set(required),'wrong current render inputs or guards')
    # Replay the existing selected/guard kind rules against actual records.
    RP.roles({i:(None,records[i]) for i in [*selected[qs],*required]},list(selected[qs]),required)
    ri,rs = find(SB.PR.KIND,[qi])
    li,ls = find(SB.LED.KIND,[qi,ri])
    ai,cs = find(SB.PP.CANDIDATE,[qi,ri,li])
    oi,os = find(SB.OPA.ALL,[ai,ri])
    need(capability is not None,'current signed native observer capability required')
    ci = current(SP.exact_pin(pins,capability),SB.NRA.CAP)
    root = owners[ci][1]
    need(root.get('source') and root['hash']==capability['sha256'],'wrong observer source')
    ids = [qi,m,c,p,li,ri,ai,oi,ci]
    SB.groups(owners,ids,SB.ACQ)
    return ids, (qs,rs,ls,cs,os)


def clocks(scene):
    """Use native scene-local ticks across cuts, preserving editorial offsets."""
    clock = scene['clock']
    need(PC.canon(clock['rates'])==PC.canon(PC.RATES) and
         type(clock['editorial_offset_native']) is int and clock['editorial_offset_native']>=0 and
         type(clock['native_samples']) is int,'ordinary prop scene requires all native rates')
    shots = scene['shots']
    need(len({s['id'] for s in shots})==len(shots) and
         all(isinstance(s['id'],str) and s['id'] and
             all(type(t) is int for t in s['native_range']+s['editorial_native_range']) and
             set(s['exports'])==set(map(str,PC.RATES)) and
             all(type(n) is int for pair in s['exports'].values() for n in pair) for s in shots),
         'duplicate shot or invalid native clock')
    out = {str(r):[] for r in PC.RATES}
    for part in DS.frame_scopes(scene):
        rate,step = str(part['fps']),part['step']
        for tick in range(part['start'],part['stop'],step):
            out[rate].append(dict(rate=rate,n=tick//step,i=tick,shot=part['shot']))
    return out


def _check_frames(scene,q,ledger,raster,candidate,complete):
    """Match every cut, clock and per-use prop across independently pinned packets."""
    expected = clocks(scene)
    roster = SB.PP.native_roster(q)
    need(set(expected)==set(roster)==set(ledger['rates'])==set(candidate['rates']),
         'missing or foreign prop export rate')
    for rate,frames in expected.items():
        block = q['rates'][rate]
        need(PC.canon(block['fps'])==PC.canon([int(rate),1]) and
             type(block['frames_n']) is int and block['frames_n']==len(frames) and
             PC.canon([dict(rate=rate,**e) for e in block['frames']])==PC.canon(frames) and
             PC.canon([e['clock'] for e in ledger['rates'][rate]])==PC.canon(frames),
             'wrong render request or ledger shot, tick or rate')
        rows = candidate['rates'][rate]
        need(len(rows)==len(frames),'incomplete candidate frame roster')
        for e,row in zip(roster[rate],rows):
            need(PC.canon({k:row[k] for k in e})==PC.canon(e) and
                 row['path']==rate+'/f'+str(e['n'])+'.png' and
                 all(PC.hash_ok(row[k]) for k in ('image_sha256','decoded_bgr_sha256')),
                 'wrong candidate shot, frame, time or evidence')
    frames = [f for part in expected.values() for f in part]
    need(PC.canon([f['clock'] for f in raster['frames']])==PC.canon(frames),
         'wrong raster shot, frame or rate')
    owed = {}
    for f in raster['frames']:
        clock = f['clock']
        for unit in f['props']:
            h,scope = unit['scope_sha256'],unit['scope']
            k = (clock['rate'],clock['n'],unit['logical'])
            need(k not in owed and h==SB.PC.digest(scope) and scope['logical']==k[2] and
                 PC.canon(scope['clock'])==PC.canon(clock) and
                 all(scope[key]==value for key,value in raster['inputs'].items()),
                 'duplicate or foreign prop unit')
            owed[k] = dict(clock=clock,logical=k[2],scope_sha256=h)
    if not owed:
        need(scene.get('props')==[] and complete.get('units')==[] and complete.get('force_coverage')==[]
             and raster.get('declarations')==[] and ledger.get('prop_measurements')==[]
             and all(f['props']==f['ordinary_holds']==f['ordinary_deferred_auxiliary']==[]
                     for f in raster['frames'])
             and PC.canon(complete.get('empty_scope',{}).get('frame_counts'))==PC.canon(
                 {r:len(group) for r,group in expected.items()}),
             'empty prop evidence must cover every scene clock')
    else:
        need('empty_scope' not in complete,'empty proof cannot cover a prop use')
    need(PC.canon([{k:u[k] for k in ('clock','logical','scope_sha256')}
                            for u in complete['units']])==PC.canon([owed[k] for k in sorted(owed)]),
         'missing or wrong independent prop use')
    return frames


def _packets(scene,graph,ids,stages,pins,documents):
    by,owners,selected,_ = graph
    qs,rs,ls,cs,os = stages
    qi,m,c,p,li,ri,ai,_,_ = ids
    q,raster,ledger,candidate,complete = documents
    def pin(ref,kind):
        return SP.exact_pin(pins,SP.pin_shape(ref,kind))
    def named(i):
        ref = dict(pins[i])
        ref['fingerprint'] = ref.pop('fp')
        return ref
    _,_,x,_,*packs = selected[qs]
    actual = dict(movement=named(m),camera=named(c),xsheet=named(x),
                  layerplan=named(p),designs=[named(i) for i in packs])
    need(q['format']==SB.RQ.FORMAT and q['version']==SB.RQ.VERSION and q['inputs']==actual
         and q['id']==SB.RQ.digest({k:v for k,v in q.items() if k not in ('id','manifest_rev')})[:24],
         'render request differs from current movement, design, exposure or camera')
    refs = raster['inputs']
    need(raster['format']==SB.PR.RULES and raster['profile']=='bloodshot'
         and raster['production_release'] is False and raster['provider_authorized'] is False
         and set(refs)=={'request','work','layer_scope'} and refs['request']==pins[qi]
         and set(selected[rs])=={qi,pin(refs['work'],SB.PR.PW.KIND),
                                    pin(refs['layer_scope'],SB.PR.PLS.KIND)},
         'current exact ordinary raster request required')
    empty = 'empty_scope' in complete
    layer_kinds = {'renderrequest',SB.PR.KIND,'bloodshot-raster'}
    layer_kinds.update({SB.PR.PW.KIND,SB.PR.PLS.KIND} if empty else {SB.PR.ORDINARY_RAW})
    need(ledger['format']==SB.LED.FORMAT and ledger['version']==SB.LED.RULES
         and ledger['production_release'] is False and ledger['inputs']==actual
         and ledger['request']==pins[qi] and ledger['prop_requests']==pins[ri]
         and {qi,ri}<=set(selected[ls]) and ledger['size']==q['size']
         and {o['kind'] for _,o in selected[ls].values()}==layer_kinds,
         'foreign ordinary prop ledger')
    need(candidate['format']==SB.PP.RULES and candidate['kind']==SB.PP.CANDIDATE
         and candidate['authority']==SB.RT.AUTHORITY
         and candidate['size']==q['size'] and candidate['request']==pins[qi]
         and candidate['prop_requests']==pins[ri] and candidate['ledger']==pins[li]
         and set(selected[cs])=={qi,ri,li,pin(candidate['scene'],SB.PP.SCENE),
                                    pin(candidate['backend'],SB.RT.KIND)},
         'foreign ordinary prop candidate')
    need(complete['format']==SB.OPA.RULES and complete['kind']==SB.OPA.ALL
         and complete['candidate']==pins[ai] and complete['holds']==[]
         and complete['production_release'] is False,'missing independent prop proof')
    children = [ai,ri,pin(complete['force_proof'],SB.OPA.NF.KIND)]
    if empty:
        e = complete['empty_scope']
        need(set(e)=={'request','ledger','prop_requests','readback','capability','frame_counts'}
             and e['request']==pins[qi] and e['ledger']==pins[li] and e['prop_requests']==pins[ri]
             and complete['units']==[] and scene.get('props')==[]
             and {i for i,(_,o) in selected[ls].items() if o['kind']!='bloodshot-raster'}==set(selected[rs])|{ri},
             'foreign empty ledger or scope')
        vi = pin(e['readback'],SB.PP.PROOF)
        vs = owners[vi][0]
        need(RUN.coordinator_mode(by[vs])==SB.PP.PROOF and not graph[3][vs]
             and set(selected[vs])=={qi,ri,li,candidate['scene']['id'],ai,ids[-1]}
             and not by[vs].get('diagnostic'),'candidate or independent observer changed')
        children.extend([li,vi,pin(e['capability'],SB.OPA.CAP)])
    for u in complete['units']:
        i = pin(u['proof'],SB.OPA.PROOF)
        st = by[owners[i][0]]
        need(RUN.coordinator_mode(st)==SB.OPA.PROOF and st['makes']==[
             SB.OPA.declaration(SB.OPA.PROOF,i,u['clock'],u['logical'])],
             'foreign independent prop proof scope')
        children.append(i)
    need(len(set(children))==len(children) and set(selected[os])==set(children),
         'missing, repeated or foreign prop proof, force or candidate edge')
    return _check_frames(scene,q,ledger,raster,candidate,complete)


def _declare(project,home,row,ids,frames):
    """Resume by exact local frame, never by a shared candidate and rate."""
    by,owners,selected,guards = _graph(project,home)
    need(project.get('render_mode')=='ordinary-prop' and PC.rates_of(project)==list(PC.RATES)
         and row['role']==row['coordinator']==SB.ACQ and row['many'] and row['applicable']
         and row['department']=='visual-qc' and dict(row['kinds'])=={SB.ACQ:1}
         and PC.hash_ok(row['order_sha256']),'wrong prop acquisition order')
    need([owners[i][1]['kind'] for i in ids]==list(KINDS),'wrong acquisition parent roles')
    deps = [owners[i][0] for i in ids]
    need(len(set(deps))==len(deps),'aliased acquisition producer')
    expected = {PC.canon(c) for c in frames}
    need(expected and len(expected)==len(frames),'empty or repeated acquisition clock')
    existing = {}
    for i,(sid,o) in owners.items():
        if o['kind']!=SB.ACQ or not (set(selected[sid])|set(guards[sid])).intersection(ids[:-1]):
            continue
        st = by[sid]
        clock = SB.clock(st['makes'][0])
        key = PC.canon(clock)
        need(key in expected and key not in existing and list(selected[sid])==ids and not guards[sid]
             and st['needs']==deps and st['department']==row['department']
             and RUN.coordinator_mode(st)==SB.ACQ and st['run']==['{py}',SB.WORKER,SB.ACQ]
             and PC.canon(st['makes'])==PC.canon([SB.declaration(SB.ACQ,i,clock)]),
             'duplicate or mismatched existing prop scene acquisition')
        existing[key] = i
    pending,outputs = [],[]
    for clock in frames:
        key = PC.canon(clock)
        if key in existing:
            outputs.append(existing[key])
            continue
        sid = 'prop-frame-'+PC.digest([row['id'],row['order_sha256'],ids,clock])[:36]
        pending.append(dict(id=sid,mode=SB.ACQ,needs=list(deps),inputs=list(ids),
                            params=dict(output_id=sid,clock=clock)))
        outputs.append(sid)
    doc = DG.extend(project,pending,home)['project'] if pending else project
    return doc,pending,outputs


def _authorized(m,project,graph,pins,ids,stages,envelope):
    """Exact signed roster before any receipt replay or authorized JSON read."""
    from studio import chapter_registered_continuation as CRC
    from studio import media_authority as MA, lineage as LN
    from finish import production_cels as CEL
    by,owners,selected,guards = graph
    products = CRC.visual_lineage(ids,m.d['artifacts'],pins,owners,by,selected,guards)
    private = sorted(s for s in {owners[i][0] for i in products}
                     if RUN.coordinator_mode(by[s]) in RUN.MEDIA_MODES)
    need(private,'missing signed private prop producer roster')
    st = by[private[0]]
    grant = MA.require(m,project,RUN.coordinator_mode(st),st['makes'])
    covered = {r['id']:r for r in grant['stages']}
    required = MA.roster(project,private,RUN.coordinator_mode,RUN.MEDIA_MODES)
    need(all(covered.get(r['id'])==r for r in required),'private prop dependency outside signed scope')
    for i in products:
        need(LN.proven(m,i,by[owners[i][0]]),'current prop producer receipt missing '+i)
    CEL.approved(None,m,ids)
    result = []
    for sid in stages:
        st = by[sid]
        mode = RUN.coordinator_mode(st)
        o, = st['makes']
        def read_current():
            e,d = envelope(o['id'],o['kind'],mode)
            ref,doc = SP.document(e,o['kind'],pins)
            need(ref==pins[o['id']] and doc==d,'foreign current prop metadata')
            return doc
        if mode==RP.MODE and mode not in RUN.MEDIA_MODES:
            # The independently guarded request is coordinator metadata.
            # Its private predecessors still require the signed roster above.
            need(o['kind']==RP.KIND and st['run']==['{py}',RP.WORKER,RP.MODE],
                 'wrong independent render request producer')
            RP.declaration(o)
            result.append(read_current())
        else:
            need(mode in RUN.MEDIA_MODES,'unrecognized private prop metadata mode')
            with MA.stage_scope(m,project,mode,o):
                MA.active(mode)
                result.append(read_current())
    return result


def registered(m,project,continuation,home,pins,envelope,unique_source):
    """Only for registered chapter discovery within its existing signed scope."""
    from studio import media_authority as MA
    from finish import production_cels as CEL
    need(continuation['can_execute'] is False and continuation['production_release'] is False,
         'static chapter continuation required')
    orders,production = continuation.get('department_orders'),continuation.get('production_profile')
    if not orders or not production or production['render_mode']!='ordinary-prop':
        return continuation
    doc = continuation['project']
    profile = dict(production,source_mode='chapter-package',rates=PC.rates_of(project))
    graph = _graph(project,home)
    scenes = {s['scene']:s for s in continuation['scenes']}
    need(len(scenes)==len(continuation['scenes']),'repeated chapter scene')
    pending,holds,reports = [],[],{}
    for key,scene in orders.items():
        report = reports[key] = dict(status='HELD',production_release=False)
        try:
            need(key==scene['scene'] and key in scenes,'missing or foreign local prop scene')
            need(project.get('render_mode')==profile['render_mode'],'explicit ordinary-prop profile required')
            DS.contract(scene,profile)
            row, = [r for r in scene['orders'] if r['role']==SB.ACQ]
            z = scenes[key]
            missing = [k for k in LOCAL if not z.get(k)]
            need(not missing,'missing current local '+', '.join(missing))
            chapter = continuation['global_roles']['source_scope']
            ids,stages = _parents(graph,z,chapter,unique_source(SB.NRA.CAP),pins,m.d['artifacts'])
            docs = _authorized(m,project,graph,pins,ids,stages,envelope)
            frames = _packets(scene,graph,ids,stages,pins,docs)
            doc,new,outputs = _declare(doc,home,row,ids,frames)
            pending.extend(new)
            report.update(status='DECLARED_NOT_APPROVED',candidate=ids[6],acquisitions=outputs,
                          declaration_count=len(new),reused=len(outputs)-len(new))
            if any(i not in pins for i in outputs):
                holds.append(dict(scope=key,reason='independent scene acquisitions required before masks, empty plates and frame proofs'))
        except (ValueError,TypeError,KeyError,IndexError,AttributeError,OSError,MA.Refused,CEL.Hold) as error:
            report['reason'] = str(error)[:200]
            holds.append(dict(scope=key,reason='prop scene acquisition held: '+report['reason']))
    return dict(continuation,project=doc,requests=continuation['requests']+pending,
                holds=continuation['holds']+holds,prop_frame_setup=reports)
