"""Static ordinary-scene preview declarations from pinned department inputs.

The registered caller supplies current, independently witnessed metadata.
Nothing here opens a source file, approves a guide, enrols an observer, or
executes a stage. The actual technical, isolation, observation and media
authority gates still apply to every original worker.
"""
from collections import Counter
from pathlib import Path

from studio import department_graph as DG, department_stage_requests as DS
from studio import chapter_department_orders as DO, department_work_roster as DW
from studio import production_contract as PC, policy as PL, run as RUN
from studio import scene_pipeline_requests as SP
from finish import native_guide_worker as GW, scene_ordinary_visual_scope as OVS
from motion import preview_execution as PX, preview_visual as PV
from plan import schema as X

BP, T = PX.BP, PX.T
need = PC.need
FORMAT = 'department-stage-bindings-1'
MODES = frozenset((*PX.MODES, *T.MODES, *PV.MODES))


def preview_documents(rates):
    return {f'preview-request@{rate}:{pose}':dict(format=BP.REQUEST, rate=rate,
            pose=pose, engine='CYCLES_CPU') for rate in rates for pose in sorted(BP.POSES)}


def prepared_bindings(by, out, rates, home):
    """Re-open only the factory's exact, unapproved, local request metadata."""
    from studio import project_factory as PF
    from motion import worker as W
    available = {i for i in by if i.startswith('src-preview-request-')}
    if not available:
        return {}
    docs = preview_documents(rates)
    ids = ['src-preview-request-'+str(n) for n in range(len(docs))]
    need(set(ids)==available, 'incomplete or foreign preview source set')
    result = {}
    for sid,(key,expected) in zip(ids, docs.items()):
        st = by[sid]
        need(len(out[sid])==1 and st.get('department')=='layout' and not st.get('diagnostic')
             and st.get('kind')=='data', 'wrong preview source department or type')
        o = out[sid][0]
        path = Path(o['path'])
        need(o.get('source') and o['kind']=='data' and path.is_relative_to(Path(home).resolve())
             and path.suffix=='.json' and st.get('files')==[str(path)],
             'untrusted preview request path')
        digest, raw = W.regular(str(path),'preview request',capture=True)
        need(digest==o['hash'] and raw==PF.canon(expected),'changed or exchanged preview source')
        result[key] = [sid]
    return result


def preview_roster(scene, profile):
    """The existing private execution worker supports only Cycles CPU.
    These are required request documents, never authority to use a backend.
    """
    rules = DS.contract(scene, profile)
    need('preview-backend' in rules and 'preview-observer-capability' in rules,
         'ordinary native preview roles required')
    sources = preview_documents(profile['rates'])
    for role in sources:
        need(role in rules and rules[role].mode=='source' and rules[role].department=='layout',
             'missing preview request role')
    counts = Counter()
    for part in DS.frame_scopes(scene):
        counts[part['fps']] += (part['stop']-part['start']) // part['step']
    jobs = {}
    for row in scene['orders']:
        k = row['role']
        if not k.startswith('preview-') or rules[k].mode == 'source':
            continue
        need(row['applicable'] and row['coordinator'] in MODES and row['rate'] in counts
             and rules[k].mode == 'production', 'unsupported native preview role '+k)
        jobs[k] = counts[row['rate']] if rules[k].many else 1
    return dict(source_requests=sources, instances=jobs, frame_counts=dict(counts),
                required_roots=['guides','preview-backend','preview-observer-capability',*sources],
                execution_authorized=False, media_authorized=False, production_release=False)


def _frames(scene, guide, counts):
    need(guide.get('format') == GW.NG.FORMAT and guide.get('version') == GW.NG.RULES
         and guide.get('authority') == GW.AUTH
         and guide.get('production_eligible') is False
         and guide.get('numerical_guide_approved_inputs') is True
         and guide.get('scope', {}).get('full_export_union') is True
         and guide.get('scope', {}).get('input') is None
         and guide.get('scope', {}).get('ranges')==[
             dict(shot=s['id'],i=s['native_range']) for s in scene['shots']],
         'full current numerical guide required')
    clock = dict(hz=[240,1], samples_n=scene['clock']['native_samples'])
    need(PC.canon(guide.get('clock')) == PC.canon(clock), 'wrong guide clock')
    w,h = guide['canvas']
    need(type(w) is int and type(h) is int and 16 <= w <= 3840 and 16 <= h <= 2160
         and w*h <= min(PX.PA.MAX_PIXELS, PV.MAX_PIXELS), 'unsupported preview canvas')
    for rate, count in counts.items():
        need(0 < count <= BP.MAX_FRAMES and count*(w*h*16+2*1024*1024) <= PX.MAX_OUTPUT,
             f'{rate} fps exceeds the existing preview frame or byte limit')
    expected = {}
    frames = {rate:[] for rate in counts}
    for part in DS.frame_scopes(scene):
        rate = part['fps']
        for i in range(part['start'], part['stop'], part['step']):
            n, shot = i//part['step'], part['shot']
            frames[rate].append(dict(n=n, i=i, shot=shot))
            row = expected.setdefault(i, dict(i=i, shot=shot, uses=[]))
            row['uses'].append(dict(rate=str(rate), frame=n))
    actual = [{k:f[k] for k in ('i','shot','uses')} for f in guide['frames']]
    need(0 < len(actual) <= GW.NG.MAX_SAMPLES and
         PC.canon(actual) == PC.canon([expected[i] for i in sorted(expected)]),
         'wrong, repeated or missing numerical guide shot, tick or rate')
    return frames


def _local_inputs(graph, owners, scene, profile, plan, guide, current, panel_roles):
    by,out,_,anc,selected,guards = graph
    pp,P = SP.document(plan, 'plan-2', current)
    gp,g = SP.document(guide, GW.NUMERICAL_KIND, current)
    need(P['status']=='COMPLETE' and not P['unresolved'] and
         P['plan_sha256']==scene['source_plan_sha256']==X.sha({k:v for k,v in P.items() if k!='plan_sha256'})
         and not any(x['verdict']=='FAIL' for x in X.check(P)), 'foreign or unresolved local plan')
    offset = scene['clock']['editorial_offset_native']
    chapter = profile['source_mode']=='chapter-package'
    need(type(offset) is int and offset>=0 and offset%10==0 and bool(panel_roles)==chapter,
         'exact local scene offset and chapter panel evidence required')
    local = DW.local(P, profile, scene['scene'], {}, offset=offset//10, projected=True)
    need(PC.digest(DO._scene(local, P, profile, panel_roles))==PC.digest(scene),
         'source scene or order digest differs from local plan')
    def stage(p,kind):
        SP.pin_shape(p,kind)
        i = SP.exact_pin(current,p)
        need(i in owners and owners[i][1]['kind']==kind, 'undeclared or foreign local pin '+i)
        return owners[i][0]
    ps = stage(pp,'plan-2')
    gs = stage(gp,GW.NUMERICAL_KIND)
    mode = RUN.CHAPTER_ORDINARY_MODES[0] if chapter else RUN.SCENE_ORDINARY_PLAN_MODE
    need(RUN.coordinator_mode(by[ps])==mode and RUN.coordinator_mode(by[gs])==GW.NUMERICAL_MODE
         and ps in anc[gs] and not any(by[s].get('diagnostic') for s in anc[gs]),
         'wrong local plan or numerical guide producer or draft ancestry')
    scope = g['ordinary_scene_scope']
    kinds = dict(plan='plan-2', stage='stage', motion='motion', camera='camera', xsheet='xsheet',
                 picture_plan='picture-plan', shots='shot-plan',
                 actor_binding=(OVS.CB if chapter else OVS.AB).KIND)
    need(set(scope)==set(kinds) and scope['plan']==pp, 'foreign guide plan or actor scope')
    for key,kind in kinds.items():
        need(stage(scope[key],kind) in anc[gs], 'missing guide ancestor '+key)
    need(g['inputs']=={k:scope['picture_plan' if k=='plan' else k]
                       for k in ('stage','motion','camera','xsheet','plan')},
         'foreign numerical guide selected geometry')
    skeletons = g['skeletons']
    need(set(skeletons)==set(scene['actors']), 'missing or foreign guide actor')
    for p in skeletons.values():
        stage(p,'skeleton')
    # Reuse the ordinary consumer's binding check against actual declared
    # selections. No runtime gates or asset bytes are read by geometry_scope.
    rec = {i:(None,dict(kind=o['kind'], draft=bool(by[s].get('diagnostic')),
                        parents=[dict(id=j) for j in selected[s]]))
           for i,(s,o) in owners.items() if s in anc[gs]}
    ids = {k:p['id'] for k,p in scope.items()}
    geom = OVS.geometry_scope(rec, ids['motion'], ids['camera'], ids['xsheet'], ids['picture_plan'])
    need(geom and all(geom[k]==ids[name] for k,name in
         [('plan','plan'),('stage','stage'),('shots','shots'),('binding','actor_binding')])
         and set(geom['rigs'])=={p['id'] for p in skeletons.values()},
         'foreign local guide geometry or rig binding')
    chosen = [*g['inputs'].values(), *skeletons.values()]
    roster = g['registered_scope']
    need(roster['selected']==sorted(chosen,key=lambda p:p['id'])
         and set(selected[gs])=={p['id'] for p in chosen}, 'wrong guide selection')
    # The ordinary runner adds automatic code guards in addition to the
    # explicitly declared articulations. Verify both sets against live pins.
    arts = []
    seen = set()
    for p in roster['guards']:
        i = SP.exact_pin(current,p)
        need(i not in seen, 'repeated guide guard')
        seen.add(i)
        if p['kind']=='code':
            continue
        s = stage(p,'articulation')
        rigs = [j for j,(_,o) in selected[s].items() if o['kind']=='skeleton']
        need(len(rigs)==1, 'wrong same-rig articulation guard')
        arts.append(rigs[0])
    need(Counter(arts)==Counter(geom['rigs']) and set(guards[gs])<=seen
         and all(p['kind']=='code' or p['id'] in guards[gs] for p in roster['guards']),
         'missing or foreign guide articulation guard')
    return gp,g


def preview(project, home, profile, scene, current_pins, *, plan, guide, request_roots,
            backend, capability, panel_roles=(), scope=None):
    """Batch closed DG proposals for one exact registered local scene.

    plan, guide and request_roots use SP.document envelopes. backend and
    capability are exact source pins. The caller must supply the live current
    pins including automatically registered implementation guards.
    """
    home = Path(home).resolve()
    need(PC.rates_of(project)==profile['rates'] and
         project.get('render_mode',profile['render_mode'])==profile['render_mode'],
         'foreign delivery rates or project profile')
    roster = preview_roster(scene,profile)
    rules = DS.contract(scene,profile)
    graph = PC.project_structure(project, PL.POLICY, DG.ROOT, home)
    by,out,_,anc,_,_ = graph
    owners = {o['id']:(s,o) for s,outputs in out.items() for o in outputs}
    gp,g = _local_inputs(graph,owners,scene,profile,plan,guide,current_pins,panel_roles)
    from studio import typed_plan_bindings as TP
    TP.preview_binding(project,home,graph,profile,scene,current_pins,plan,g,scope=scope)
    frames = _frames(scene,g,roster['frame_counts'])
    roots = {'guides':gp}
    def source(k,p):
        if p is None:
            raise SP.Missing('current authorized source required for '+k)
        SP.pin_shape(p)
        i = SP.exact_pin(current_pins,p)
        need(i in owners and dict(rules[k].kinds)=={p['kind']:1}, 'wrong typed source for '+k)
        s,o = owners[i]
        need(o.get('source') is True and o['kind']==p['kind'] and o['hash']==p['sha256']
             and len(out[s])==1 and not by[s].get('diagnostic'),
             'exact single independently pinned source required for '+k)
        need(k not in roots, 'repeated source for '+k)
        roots[k] = p

    source('preview-backend',backend)
    source('preview-observer-capability',capability)
    expected = {PC.canon(d):k for k,d in roster['source_requests'].items()}
    need(isinstance(request_roots,(list,tuple)), 'current preview request roots required')
    for envelope in request_roots:
        p,d = SP.document(envelope,'data',current_pins)
        k = expected.get(PC.canon(d))
        need(k is not None, 'wrong native preview request rate, pose, engine or format')
        source(k,p)
    missing = [k for k in expected.values() if k not in roots]
    if missing:
        raise SP.Missing('missing exact source requests '+', '.join(missing))
    need(len({p['id'] for p in roots.values()})==len(roots), 'aliased native preview roots')
    stage = owners[gp['id']][0]
    old = {s for s in by if stage in anc[s] and any(o['kind'] in MODES for o in out[s])}
    bound = {k:[p['id']] for k,p in roots.items()}
    proposed, bindings, planned = [], {}, set()
    for row in scene['orders']:
        role = row['role']
        if role not in roster['instances']:
            continue
        r,mode = rules[role],row['coordinator']
        need(not (r.guard_direct or r.ancestors or r.any_ancestors)
             and all(k in bound for k in r.direct+r.any_direct),
             'unresolved preview prerequisite for '+role)
        # A scoped predecessor must name the exact same frame and pose.
        # Acceptance instead selects every alignment and visual judgement.
        direct = [i for k in r.direct for i in bound[k]]
        need(all(r.many and rules[k].many and rules[k].rate==r.rate
                 and len(bound[k])==len(frames[r.rate]) for k in r.any_direct),
             'partial scoped evidence for '+role)
        bound[role] = bindings[role] = []
        for f in (frames[r.rate] if r.many else [None]):
            ids = direct + [bound[k][f['n']] for k in r.any_direct]
            deps = [owners[i][0] for i in ids]
            kinds = Counter(owners[i][1]['kind'] for i in ids)
            if r.exact_parent_kinds is not None:
                need(kinds==Counter(dict(r.exact_parent_kinds)), 'wrong frame parents for '+role)
            need(len(deps)==len(set(deps)), 'aliased preview dependencies for '+role)
            stamp = [roots[k] for k in r.direct if k in roots]
            sid = 'pv-'+PC.digest([row['id'],row['order_sha256'],f,ids,stamp])[:40]
            params = dict(output_id=sid,fps=r.rate)
            if f and mode!=T.ALIGN:
                params.update(shot=f['shot'],frame=f['n'])
            worker,dept,makes = DG.declaration(mode,sid,params)
            need(worker in r.workers and dept==r.department and len(makes)==1
                 and dict(r.kinds)=={makes[0]['kind']:1} and makes[0]['fps']==r.rate
                 and makes[0]['id']==sid and mode==makes[0]['kind'],
                 'preview declaration differs from production contract for '+role)
            need(sid not in planned, 'repeated preview job '+role)
            planned.add(sid)
            if sid in by:
                exact = dict(id=sid,department=dept,needs=deps,inputs=ids,guard_inputs=[],
                             run=['{py}',worker,mode],makes=makes,retries=0)
                need(PC.canon(by[sid])==PC.canon(exact) and RUN.coordinator_mode(by[sid])==mode,
                     'changed registered preview job '+role)
            else:
                need(sid not in owners, 'preview output identity collision')
                proposed.append(dict(id=sid,mode=mode,needs=deps,inputs=ids,params=params))
                owners[sid]=(sid,makes[0])
            bound[role].append(sid)
    need(old<=planned, 'extra, repeated or stale preview declaration for this guide')
    need({k:len(v) for k,v in bindings.items()}==roster['instances'], 'incomplete preview roster')
    from studio import optical_profile as OPT
    need(not OPT.profile_issues(dict(project,render_mode=profile['render_mode'])),
         'mixed finishing profiles in preview base graph')
    doc = project
    if proposed:
        checked = DG.extend(project,proposed,home,render_mode=profile['render_mode'])['project']
        # Preserve the original header for exact replay by the continuation.
        doc = dict(project,stages=checked['stages'])
    # Independent execution worker verifies its complete four-readback roster
    # against the actual composed graph without opening an output.
    for k,d in roster['source_requests'].items():
        tag = k[len('preview-request'):]
        pid = bound['preview-technical-plan'+tag][0]
        eid = bound['preview-render-execution'+tag][0]
        PX.plan_roster(doc,pid,eid,dict(rate=d['rate'],frames=frames[d['rate']]))
    accepts = [bound[k][0] for k in rules['cel-jobs'].guard_direct if k.startswith('preview-acceptance@')]
    need(len(accepts)==len(set(accepts))==len(expected), 'missing exact drawing guards')
    return dict(format=FORMAT, scene=scene['scene'], source_plan_sha256=scene['source_plan_sha256'],
                base_project_sha256=PC.digest(project), project=doc, requests=proposed,
                roots=roots, bindings=bindings, acceptance_guard_ids=accepts,
                frame_counts=roster['frame_counts'], repeated_roles=sum(rules[k].many for k in bindings),
                declaration_count=len(planned), can_execute=False, provider_authorized=False,
                media_authorized=False, production_ready=False, production_release=False)


def registered(continuation, home, work, pins, json_roots, records, envelope, unique_source):
    """Call inside chapter_registered_continuation's existing MA scope.

    Reuse that caller's exact same-process gate/lineage envelope lookup and
    authorized source-root discovery. Proposed acceptances are never placed
    in visual_evidence: only actual later independently approved pins qualify.
    """
    from manifest import record_fingerprint
    from finish import production_cels as CEL
    need(continuation['can_execute'] is False and continuation['production_release'] is False,
         'static chapter continuation required')
    orders = continuation.get('department_orders')
    if not orders:
        return continuation
    doc = continuation['project']
    profile = dict(continuation['production_profile'], source_mode='chapter-package',
                   rates=PC.rates_of(doc))
    scenes = {s['scene']:s for s in continuation['scenes']}
    sources = {s['scene']:s for s in work['scene_scope']['scenes']}
    need(len(scenes)==len(continuation['scenes']) and len(sources)==len(work['scene_scope']['scenes']),
         'repeated local scene')
    pending, holds, reports = [], [], {}
    for key,scene in orders.items():
        if profile['character_mode']=='supplied':
            continue
        report = reports[key] = dict(status='HELD', bindings={}, acceptance_guard_ids=[])
        try:
            need(key==scene['scene'] and key in sources, 'foreign registered local scene')
            local = scenes.get(key,{})
            report['roster'] = preview_roster(scene,profile)
            for label in ('plan','guide'):
                if local.get(label) not in pins:
                    raise SP.Missing('missing current approved local '+label)
            plan,_ = envelope(local['plan'],'plan-2',RUN.CHAPTER_ORDINARY_MODES[0])
            guide,g = envelope(local['guide'],GW.NUMERICAL_KIND,GW.NUMERICAL_MODE)
            need(plan['pin']['id']==local['plan'] and guide['pin']['id']==local['guide'],
                 'foreign registered scene document')
            scope = g['ordinary_scene_scope']
            for name,alias in (('stage','stage'),('motion','motion'),('camera','camera'),
                               ('xsheet','xsheet'),('picture_plan','picture'),('shots','shot_plan'),
                               ('actor_binding','actor_binding')):
                need(scope[name]['id']==local[alias],'wrong current guide '+name)
            guard_pins = g['registered_scope']['guards']
            need(sorted(p['id'] for p in guard_pins if p['kind']=='articulation')==sorted(local['articulations'])
                 and sorted(p['id'] for p in g['skeletons'].values())==sorted(local['rigs']),
                 'wrong registered rig or guard roster')
            current = dict(pins)
            for p in guard_pins:
                if p['kind']=='code':
                    a = records[p['id']]
                    need(a['kind']=='code' and a['draft'] is False and a['fp']==record_fingerprint(a),
                         'stale numerical guide code guard')
                    current[p['id']] = GW.PC.pin(a)
            requests = [envelope(i,'data')[0] for i,d in json_roots.items()
                        if d.get('format')==BP.REQUEST]
            batch = preview(doc,home,profile,scene,current,plan=plan,guide=guide,
                            request_roots=requests,backend=unique_source(T.BACKEND),
                            capability=unique_source(PV.CAP),panel_roles=sources[key]['panel_roles'])
            doc = batch['project']
            pending.extend(batch['requests'])
            report.update(status='DECLARED_NOT_APPROVED', **{k:batch[k] for k in
                          ('bindings','acceptance_guard_ids','declaration_count','repeated_roles')})
        except (ValueError,TypeError,KeyError,AttributeError,OSError,CEL.Hold) as e:
            report['reason'] = str(e)[:200]
            holds.append(dict(scope=key,reason='native preview declarations held: '+report['reason']))
    return dict(continuation, project=doc, requests=continuation['requests']+pending,
                holds=continuation['holds']+holds, preview_stage_setup=reports)
