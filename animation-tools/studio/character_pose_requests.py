"""Next ordinary articulation declarations, from the current registered actor.

The source contract supplies the slot roster and dependencies. Only current
assembly, calibration and independent observer records supply job identities,
components and units. Requests authorize no execution, acquisition or review.
"""
from collections import Counter
from pathlib import Path

from studio import production_contract as PC, native_character_contract as NC
from studio import department_graph as DG, run as RUN
from assets import articulation_pipeline as AP, articulation_raster as PR
from assets import articulation_observer as AO, articulation_acquisition as ACQ
from assets import articulation_amodal_intake as AMI
from finish import production_cels as CEL

need = PC.need


def _unit(group):
    return '.'.join(group[k] for k in ('actor', 'side', 'part'))


def _suite(jobs, asset_actor):
    """Require the actual complete canonical set. Never recompute a job ID to fill a gap."""
    need(jobs['format'] == AP.JOBS_RULES and jobs['actor'] == asset_actor
         and jobs['articulation_ready'] is jobs['provider_authorized'] is jobs['production_release'] is False,
         'wrong actor or assembly authority')
    items = jobs['items']
    need(tuple(q['item'] for q in items) == NC.pose_slots()
         and len({q['job'] for q in items}) == len(items), 'missing, reordered or duplicate pose work')
    groups, roster = set(), {}
    for n, q in enumerate(items):
        need(q['job'] == AP.digest({k:v for k,v in q.items() if k != 'job'})
             and q['clock'] == dict(AP.AR.when(q), frame=n, i=n),
             'changed pose job or clock')
        parts = {}
        for g in q['layers']:
            unit = _unit(g)
            need(g['actor'] == asset_actor and g['pose'] == q['item'] and g['pose_binding'] == q['pose_binding']
                 and g['clock'] == q['clock'] and g['job'] == AP.digest({k:v for k,v in g.items() if k != 'job'})
                 and unit not in parts and g['job'] not in groups and g['source_components'],
                 'foreign or duplicate articulation group')
            groups.add(g['job'])
            parts[unit] = g
        need(parts and (not roster or parts.keys() == next(iter(roster.values()))[1].keys()),
             'incomplete per-pose actor roster')
        roster[q['item']] = (q, parts)
    return roster


def _request(rule, order, parents, guarded, extra):
    """Use exact role-selected graph edges, preserving the independent mask guard."""
    def flatten(names, mapping):
        need(set(mapping) == set(names) and all(mapping[n] for n in names),
             'missing or additional selected pose role')
        return [entry for name in names for entry in mapping[name]]

    direct = flatten(rule['direct'] + rule['any_direct'], parents)
    guards = flatten(rule['guard_direct'], guarded)
    all_inputs = direct + guards
    deps = [sid for sid, _ in all_inputs]
    need(len(deps) == len(set(deps)) == len({o['id'] for _, o in all_inputs}),
         'duplicate, guard-only or aliased pose input')
    counts = rule['exact_parent_kinds']
    if counts is not None:
        need(Counter(o['kind'] for _, o in direct) == Counter(dict(counts)), 'wrong pose parent counts')
    mode = rule['coordinator']
    if mode == AP.EVIDENCE:
        counts = Counter(o['kind'] for _,o in direct)
        need(guards and len(guards) == counts[AP.LAYER] == counts[AO.AMODAL]
             and not counts[PR.RENDER_MASK] and all(o['kind'] == PR.RENDER_MASK for _,o in guards),
             'one guard-only renderer mask and one independent amodal mask per group required')
    sid = 'char-' + PC.digest([rule['id'], order, extra, [o['id'] for _,o in all_inputs]])[:32]
    params = dict(extra, output_id=sid)
    worker, dept, makes = DG.declaration(mode, sid, params)
    need(worker in rule['workers'] and dept == rule['department'] == 'character-design'
         and Counter(o['kind'] for o in makes) == Counter(dict(rule['kinds'])),
         'pose worker or output differs from the current character contract')
    return dict(id=sid, mode=mode, needs=deps, inputs=[o['id'] for _,o in direct], params=params)


def _projection(jobs, rig, q, calibrations):
    """Only exact independently measured views accepted by the existing raster planner."""
    need(not q['numeric_faults'] and not q['solver_problem'], 'numerical pose fault prevents assembly')
    selected = {}
    for group in q['layers']:
        for src in group['source_components']:
            i = src['art']['id']
            if not src['role'].startswith('component-body:') or i not in calibrations:
                continue
            try:
                PR.projection(rig, q, src, calibrations[i]['doc'])
            except PR.Hold:
                continue  # never substitute a nearest or mirrored view
            selected[i] = calibrations[i]
    # Recheck uniqueness, unsupported surfaces and unused components.
    plan = PR.make_plan(jobs, rig, q['job'], selected)
    return plan, [selected[i]['pin']['id'] for i in sorted(selected)]


def _visible(job, observer_pin, acquisition):
    need(acquisition['format'] == ACQ.FORMAT and acquisition['job'] == observer_pin
         and acquisition['picture'] == job['picture'] and acquisition['amodal_available'] is False
         and acquisition['production_release'] is False, 'unrelated visible observer acquisition')
    parts = acquisition['observed']['parts']
    units = [p['id'] for p in parts]
    need(len(units) == len(set(units)) and set(units) <= set(job['units'])
         and all(p['amodal'] is None for p in parts), 'unknown or repeated observed unit')
    visible = {p['id']: p['visible'] for p in parts if p['visible'] is not None}
    need(visible and visible == {u:r['ref'] for u,r in acquisition['visible'].items()}
         and all(r['path'] == ACQ.mask_path(job['job'], u) for u,r in visible.items()),
         'missing or substituted independent visible unit')
    return sorted(visible)


def _original_owners(project,by,bound,actor,design,component,upstream,intents):
    """Identify the required approvals without granting any of them."""
    from studio import typed_actor_inputs as AI, typed_component_transport as TCT
    CI = AI.originals
    if AI.TD.JOB not in by:
        need(len(intents)==1, 'one original creative intent required')
        return None
    planned = CI.planned(by)
    if not planned:
        need(intents==[CI.SCENE[1]], 'one source-first original creative intent required')
        return None
    pair = CI.targets(by)
    need(len(planned)==len(pair)==2 and all(bound.get(k)==[sid]
         for k,sid in zip(CI.PLAN,planned,strict=True)) and
         len(intents)==len(set(intents))==2 and set(intents)=={CI.SCENE[1],pair[1]}
         and {*CI.SCENE,*pair}<=upstream, 'different or incomplete scene and plan owner intents')
    # Follow the observations selected by this actor's own sheet and assembly.
    # A second upstream intent alone cannot identify either producer.
    need(bound.get('design-observation@'+actor)==[design]
         and bound.get('component-observation@'+actor)==[component]
         and design in by and component in by and {design,component}<=upstream,
         'different actor design or component observation')
    AI.check_declaration(project,by[design])
    jobs = [i for i in by[component]['inputs'] if i in by
            and any(o['kind']==TCT.DD.JOB_KIND for o in by[i].get('makes',()))]
    need(len(jobs)==1 and jobs[0] in upstream, 'expected the observed component job')
    TCT._job(project,actor,by[jobs[0]])
    return pair,jobs[0]


def _approved_originals(live,c,rec,by,bound,actor,design,component,upstream):
    from assets import original_authoring as OA
    from studio import typed_actor_inputs as AI
    intents = [i for i in upstream if rec[i][1]['kind']==OA.KIND]
    owners = _original_owners(c.project,by,bound,actor,design,component,upstream,intents)
    if owners is None:
        need(OA.authorized(live,intents[0]), 'missing owner-approved original creative intent')
        return
    pair,job = owners
    for i in (design,job):
        need(CEL.noncode(rec[i][1],rec)==by[i]['inputs']
             and all(rec[g][1]['kind']=='code' for g in CEL.guarded(rec[i][1])),
             'different live scene or plan inputs to actor observation or component job')
    # The existing live context rechecks both owner signatures, the source
    # event, actor roster and exact agreement on subjects and story.
    si,ai,raw,_,observed = AI.context(live,c,rec,by[design]['inputs'])
    need((si,ai)==AI.SCENE and observed==pair and raw==by[job]['inputs'][5],
         'different approved design and component contexts')


class _Actor:
    """A snapshot of the already-approved, in-process runner witnesses."""
    def __init__(self, m, project, scope, work, actor, by, out, selected, guards):
        from manifest import Manifest
        from studio import signer as SG, lineage, media_authority as MA
        from world import precipitation_coordinator as tree
        from studio.art_terminal_verifier import signed

        self.actor, self.rules, self.order = actor, work['roles'], work['actors'][actor]
        self.project, self.by, self.selected, self.guards = project, by, selected, guards
        subject = self.order['subject']
        need(type(m) is Manifest and m.project == project['name'] and Path(m.trust).resolve() == SG.PINNED.resolve()
             and m.source_ok(), 'current signed actor source required')
        # Typed design orders retain both original obligations permanently.
        # Their live authorities are checked below, never inferred from the job.
        known = {'EXPLICIT_OWNER_ORIGINAL_STYLE_SCALE_PALETTE_REQUIRED',
                 'INDEPENDENT_SOURCE_DESIGN_AND_METRIC_CALIBRATION_REQUIRED'}
        need(set(self.order['holds']) <= (known if work['source_mode'] == 'typed-text' else set()),
             'unresolved source identity, expression or current panel facts')
        bound = scope['bindings']
        source, = bound['source']
        raw, = out[source]
        need(raw['kind'] == 'data' and raw.get('source') and raw['hash'] == scope['source_sha256']
             and m.d['artifacts'][raw['id']]['sha256'] == raw['hash'], 'wrong current source registration')
        self.rows, self.owner = {}, {}
        derived = set()
        names = {'assembly-jobs', 'character-sheet', 'skeleton', 'component-materialized',
                 'component-observation', 'articulation-orders', 'design-adoption', 'asset-pack',
                 'multiview', 'multiview-link', 'articulation'}
        for key, rule in self.rules.items():
            stem = key.split('@')[0]
            if rule['actor'] != actor or (not stem.startswith('pose-') and stem not in names):
                continue
            rows = []
            for sid in bound.get(key, []):
                st = by[sid]
                o, = out[sid]
                i = o['id']
                need(not st.get('diagnostic') and i not in self.owner and dict(rule['kinds']) == {o['kind']:1},
                     'wrong bound character pose input')
                if rule['mode'] == 'source':
                    if o.get('source'):
                        need(o['kind'] == AMI.PACKET and 'files' in st, 'independent supplied packet required')
                    else:
                        from studio import typed_pose_intake as I
                        need(work['source_mode']=='typed-text' and o['kind']==AMI.PACKET and sid==i
                             and RUN.coordinator_mode(st)==I.MODE, 'foreign derived packet producer')
                        I.validate_declaration(st['makes'][0])
                        derived.add(i)
                else:
                    need(st['run'][1] in rule['workers'] and RUN.coordinator_mode(st) == rule['coordinator'],
                         'foreign character pose coordinator')
                self.owner[i] = sid
                rows.append((sid, o))
            if rows:
                self.rows[key] = rows

        self.ids = [i for i in self.owner if i in m.d['artifacts']]
        need(self.ids, 'no current registered articulation records')
        # Acquisition records and independent packets may contain private
        # payloads. Never open or hash them from the static metadata CLI.
        for i in self.ids:
            a = m.d['artifacts'][i]
            if a['kind'] == ACQ.ACQUIRE:
                MA.require(m, project, ACQ.ACQUIRE, by[self.owner[i]]['makes'][0])
            if a['kind'] == AMI.PACKET:
                if i in derived:
                    need(I.registered(m,project,i)==i, 'unregistered derived packet')
                else:
                    need(AMI.registered_packet(m, m.file(i)) == i, 'unregistered independent packet')
                signed(m, a, AMI.PACKET_REVIEW, AMI.PACKET_REVIEW_RULE)
        from studio import character_code_guards as CG
        self.impl = CG.verify(m,self.ids,by,out,selected,guards)
        live, c, rec = tree.selected_tree(m, PC.ROOT, project, self.ids, [])
        need(m.d == live.d and set(rec)==self.impl.closure and not lineage.unproven(live, self.ids, project['stages']),
             'stale character snapshot or production receipt')
        CEL.approved(c, live, self.ids)
        self.live, self.c, self.rec = live, c, rec
        for key, rows in self.rows.items():
            for sid, o in rows:
                i = o['id']
                if i not in rec:
                    continue
                a = rec[i][1]
                def semantic(ids):
                    return {x for x in ids if rec[x][1]['kind'] != 'code'}
                need(a['kind'] == o['kind'] and a['draft'] is False
                     and semantic(CEL.selected(a)) == set(selected[sid])
                     and semantic(CEL.guarded(a)) == set(guards[sid]), 'changed pose parent or guard '+key)
                if o.get('source'):
                    need(o['hash'] == a['sha256'] and Path(o['path']) == rec[i][0], 'foreign packet root')
                else:
                    rel = Path(a['path'])
                    need(rel.parts[:2] == ('.store',sid) and rel.parts[3:] == Path(o['path']).parts,
                         'wrong registered pose producer path')
        self.ji = self.one('assembly-jobs')
        self.jobs = self.doc(self.ji)
        self.suite = _suite(self.jobs, subject['asset_actor'])
        pins = {k:self.pin(self.one(role)) for k,role in (
            ('sheet','character-sheet'), ('skeleton','skeleton'), ('orders','articulation-orders'),
            ('pack','asset-pack'), ('multiview','multiview'), ('link','multiview-link'))}
        adoption = self.one('design-adoption')
        adopted = self.doc(adoption)
        sid = self.owner[self.ji]
        need(self.jobs['roles'] == pins and set(selected[sid]) == {v['id'] for v in pins.values()}
             and set(guards[sid]) == {adoption} and raw['id'] in live._upstream(self.ji)
             and adopted['canonical_entity'] == subject['canonical_entity']
             and adopted['actor'] == self.jobs['actor'] and adopted['sheet'] == pins['sheet']
             and adopted['skeleton'] == pins['skeleton'] and adopted['asset_pack'] == pins['pack']
             and adopted['multiview_pack'] == pins['link'], 'actor, rig, component pack or adoption guard changed')
        need(AP.DA.approved_live(live,self.ji,'assembly-jobs'), 'current assembly gate missing')
        upstream = live._upstream(self.ji)
        observation = self.one('component-observation')
        design = [i for i in live._upstream(pins['sheet']['id'])
                  if rec[i][1]['kind'] == 'character-design-observation']
        need(len(design) == 1 and observation in upstream,
             'missing independent actor design and component observations')
        if work['source_mode'] == 'typed-text':
            _approved_originals(live,c,rec,by,bound,actor,design[0],observation,upstream)
        for i, gate in [(design[0],'design-observation-review'), (observation,'component-observation-review')]:
            a = rec[i][1]
            signed(live,a,gate,RUN.PL.POLICY['gates'][a['kind']][gate])
        self.rig = self.doc(pins['skeleton']['id'])
        self.calibrations, self.plans = {}, {}

    def fresh(self):
        from world import precipitation_coordinator as tree
        live, _, rec = tree.selected_tree(self.live, PC.ROOT, self.project, self.ids, [])
        need(live.d == self.live.d and rec == self.rec and live.source_ok(), 'changed approved pose records')
        self.impl.recheck()

    def pin(self, i):
        need(i in self.owner and i in self.rec, 'missing approved actor record '+i)
        return CEL.pin(self.rec[i][1])

    def doc(self, i):
        a = self.pin(i)
        raw = self.rec[i][0].read_bytes()
        need(PC.sha(raw) == a['sha256'], 'changed pose metadata')
        return PC.strict(raw)

    def one(self, stem):
        key = stem+'@'+self.actor
        need(len(self.rows.get(key, [])) == 1, 'missing unique current '+key)
        return self.rows[key][0][1]['id']

    def calibration(self):
        from studio.art_terminal_verifier import signed
        observation = self.one('component-observation')
        obs = self.doc(observation)
        v = signed(self.live, self.rec[observation][1], 'component-observation-review',
                   'component-observation-review-1')
        ids = {s['art']['id'] for q in self.jobs['items'] for g in q['layers']
               for s in g['source_components'] if s['role'].startswith('component-body:')}
        need(ids, 'no current directional source components')
        for i in sorted(ids):
            src = PR.exact_source(self.jobs, i)
            need(src['art'] == self.pin(i) and i in self.live._upstream(self.ji)
                 and observation in self.live._upstream(i), 'unrelated calibration component or observation')
            d = PR.reviewer_calibration(src, obs, v, self.pin(i), self.pin(observation))
            raw = d['raw']['id']
            need(raw in self.live._upstream(i) and d['raw'] == CEL.pin(self.rec[raw][1]),
                 'calibration references stale source material')
            self.measured[i] = d
            yield dict(job=d['source_job']), {'component-materialized':[i]}

    def variants(self, rule):
        """(DG params, exact members from each role with variable cardinality)."""
        mode = rule['coordinator']
        if mode == PR.CAL:
            yield from self.calibration()
            return
        if mode == AP.FINAL_MODE:
            yield dict(scoped=True), {}
            return
        q, groups = self.suite[rule['pose']]
        job = q['job']
        if mode == PR.PLAN:
            plan, ids = _projection(self.jobs, self.rig, q, self.calibrations)
            self.plans[job] = dict(plan, job_set=self.pin(self.ji))
            yield dict(job=job), {'pose-calibration':ids}
        elif mode in (PR.LAYER_MODE, PR.MASK_MODE):
            plan = self.plans[job]
            for unit, group in groups.items():
                params = {k:group[k] for k in ('job','actor','side','part')}
                if mode == PR.LAYER_MODE:
                    components = PR.group_spec(plan, group['job'])['components']
                    ids = [x['component']['id'] for x in components]
                    need(all(self.pin(i) == x['component'] for i,x in zip(ids,components)),
                         'foreign calibrated group component')
                    yield params, {'component-materialized':ids}
                else:
                    yield params, {'pose-layer':[self.member(rule,'pose-layer',unit)]}
        elif mode == AO.VISIBLE:
            observer = self.member(rule, 'pose-observer-job')
            declared = self.doc(observer)
            need(declared['job'] == job and declared['job_set'] == self.pin(self.ji)
                 and declared['units'] == sorted(groups), 'foreign observer job or units')
            record = self.doc(self.member(rule, 'pose-observer-acquisition'))
            for unit in _visible(declared, self.pin(observer), record):
                yield dict(job=job, unit=unit), {}
        elif mode in (*AMI.MODES, AO.AMODAL_PROOF):
            for unit, group in groups.items():
                extra = {k.split('@')[0]:[self.member(rule,k.split('@')[0],unit)]
                         for k in rule['any_direct']}
                yield dict(job=group['job']), extra
        elif mode == AP.EVIDENCE:
            yield dict(scoped=True), {}
        else:
            need(mode in (PR.PICTURE_MODE, AO.JOB, ACQ.ACQUIRE, AO.RETURN_SOURCE, AO.RETURN, AP.OBS),
                 'unrecognized dynamic pose worker')
            yield dict(job=job), {}

    def member(self, rule, stem, unit=None):
        keys = rule['direct'] + rule['any_direct']
        name, = [k for k in keys if k.split('@')[0] == stem]
        if unit is None:
            (_, o), = self.rows[name]
            return o['id']
        return self.units[name][unit]

    def packets(self, rule):
        from studio.art_terminal_verifier import signed
        pose = rule['pose']
        observer = self.by_pose[pose]['pose-observer-job']
        jid = self.rows[observer][0][1]['id']
        job = self.doc(jid)
        groups = self.suite[pose][1]
        layers = self.units[self.by_pose[pose]['pose-layer']]
        need(job['job'] == self.suite[pose][0]['job'] and job['job_set'] == self.pin(self.ji)
             and job['units'] == sorted(groups) and job['layers'] == [self.pin(i) for i in sorted(layers.values())],
             'wrong approved observer unit/pose roster')
        result = {}
        for _,o in self.rows[rule['id']]:
            i = o['id']
            d = self.doc(i)
            unit = d['unit']
            need(unit in groups and unit not in result and d['format'] == AMI.PACKET_FORMAT
                 and d['job'] == self.pin(jid) and d['picture'] == job['picture']
                 and d['layer'] == self.pin(layers[unit]) and d['annotation']['renderer_mask_used'] is False,
                 'duplicate or foreign independently reviewed packet')
            v = signed(self.live, self.rec[i][1], AMI.PACKET_REVIEW, AMI.PACKET_REVIEW_RULE)
            need(d['evaluator'] in AMI.EVALUATORS and d['evaluator'] != v['by'],
                 'no separate enrolled independent amodal evaluator')
            result[unit] = i
        need(result.keys() == groups.keys(), 'incomplete independent amodal packet roster')
        self.units[rule['id']] = result

    def requests(self, rule):
        def checked(key):
            rows = self.rows[key]
            for _,o in rows:
                self.pin(o['id'])
            return rows
        direct = {k:checked(k) for k in rule['direct']}
        guards = {k:checked(k) for k in rule['guard_direct']}
        requests = []
        for params, members in self.variants(rule):
            parents = dict(direct)
            need(set(members) == {k.split('@')[0] for k in rule['any_direct']},
                 'unexpected variable pose roles')
            for key in rule['any_direct']:
                choices = {o['id']:(sid,o) for sid,o in checked(key)}
                ids = members[key.split('@')[0]]
                need(ids and set(ids) <= set(choices), 'wrong exact component, calibration or unit')
                parents[key] = [choices[i] for i in ids]
            requests.append(_request(rule, self.order['order_sha256'], parents, guards, params))
        need(requests and (rule['many'] or len(requests) == 1)
             and len({r['id'] for r in requests}) == len(requests), 'duplicate or empty dynamic pose request')
        return requests

    def existing(self, rule, requests):
        """Match by actual job, edges and parameters. Binding order carries no authority."""
        key = rule['id']
        rows = self.rows[key]
        need(len(rows) == len(requests), 'incomplete current pose group or unit set')
        units = {}
        if rule['pose'] is not None:
            units = {g['job']:u for u,g in self.suite[rule['pose']][1].items()}
        remaining = {sid:o for sid,o in rows}
        for r in requests:
            mode = r['mode']
            matches = []
            for sid,o in remaining.items():
                st = self.by[sid]
                if (set(st['needs']) != set(r['needs']) or list(self.selected[sid]) != r['inputs']
                        or set(self.guards[sid]) != {a['id'] for g in rule['guard_direct'] for _,a in self.rows[g]}):
                    continue
                params = dict(r['params'], output_id=o['id'])
                if st['makes'] == DG.declaration(mode, sid, params)[2]:
                    matches.append(sid)
            need(len(matches) == 1, 'bound pose job, output, parent or guard changed')
            sid = matches[0]
            i = remaining.pop(sid)['id']
            pin = self.pin(i)
            for gate in PC.GATE_FLOOR[pin['kind']]:
                need(AP.DA.approved_live(self.live,i,gate), 'missing current independent pose gate '+gate)
            if mode == PR.CAL:
                doc = self.doc(i)
                component = doc['component']['id']
                need(doc == self.measured[component] and component in r['inputs'] and
                     component not in self.calibrations, 'duplicate or stale component calibration')
                self.calibrations[component] = dict(doc=doc, pin=pin)
            elif mode == PR.PLAN:
                need(self.doc(i) == self.plans[params['job']], 'pose plan changed since calibration')
            elif mode in (PR.LAYER_MODE, PR.MASK_MODE, *AMI.MODES, AO.AMODAL_PROOF):
                unit = units[params['job']]
                roster = self.units.setdefault(key,{})
                need(unit not in roster, 'repeated pose unit')
                roster[unit] = i
            elif mode == AP.EVIDENCE:
                doc = self.doc(i)
                need(doc['job_set'] == self.pin(self.ji) and doc['job'] == self.suite[rule['pose']][0]['job'],
                     'wrong approved pose evidence')


def _row(rule, status, message, missing=()):
    return dict(role=rule['id'], department=rule['department'], actor=rule['actor'], pose=rule['pose'],
                status=status, question=message, missing=list(missing), proposal=None,
                execution_authorized=False, media_authorized=False, provider_authorized=False,
                production_release=False)


def _propose(actor, rules, bound, live, reason):
    """Only advance past existing roles when their entire current roster matches."""
    ready, rows, requests = set(), {}, {}
    dynamic = {r['id'] for r in rules}
    if live:
        live.units, live.measured = {}, {}
        live.by_pose = {pose:{} for pose in NC.pose_slots()}
        for r in rules:
            if r['pose'] is not None:
                live.by_pose[r['pose']][r['id'].split('@')[0]] = r['id']
    for r in rules:
        key = r['id']
        required = r['direct'] + r['guard_direct'] + r['any_direct']
        missing = [k for k in required if not bound.get(k) or (k in dynamic and k not in ready)]
        assembly = 'assembly-jobs@' + actor
        if not bound.get(assembly) and assembly not in missing:
            missing.append(assembly)
        if r['mode'] == 'source' and key not in bound:
            rows[key] = _row(r,'SOURCE_OR_REVIEW_REQUIRED',
                             'Independent amodal packets and reviewer signatures required for every pose unit.', [key])
        elif missing:
            rows[key] = _row(r,'WAIT_DEPENDENCIES','Current approved pose predecessors required.', missing)
        elif live is None:
            rows[key] = _row(r,'WAIT_CURRENT_APPROVAL',reason,[assembly])
        else:
            try:
                if r['mode'] == 'source':
                    live.packets(r)
                    ready.add(key)
                    continue
                variants = live.requests(r)
                if key in bound:
                    live.existing(r, variants)
                    ready.add(key)
                else:
                    requests[key] = variants
            except (ValueError, KeyError, TypeError, IndexError, OSError, RUN.Invalid) as error:
                rows[key] = _row(r, 'EXACT_DECLARATION_HELD', str(error)[:180], [key])
    return rows, requests


def enrich(project, scope, home, rows, *, work=None, manifest=None):
    """After character_stage_requests.enrich, override dynamic pose rows only.

    The static CLI has no manifest or independent runner witnesses. It reports
    the exact missing dependencies. A live authorized runner can supply its
    Manifest in process. Never deserialize one from a project or scope field.
    """
    from studio import character_stage_requests as CSR
    binding = project.get('character_order_scope')
    if work is not None:
        wanted = CSR.bind(work, scope['source_sha256'] if scope['source_mode']=='chapter-package' else None)
        need(binding is None or binding == wanted, 'foreign character work')
        binding = wanted
    if binding is None:
        return rows
    work = CSR._current(scope,binding)
    if work['profile']['character_mode'] == 'supplied':
        return rows
    contract = PC.requirements(source_mode=work['source_mode'], cast=sorted(work['actors']),
                               rates=work['rates'], **work['profile'])
    bound = scope['bindings']
    by, out, _, _, selected, guards = PC.project_structure(project, RUN.PL.POLICY, PC.ROOT, Path(home))
    updates = {}
    for actor in work['actors']:
        # Replay the existing contract's dependency order, not sorted JSON.
        rules = [work['roles'][k] for k in contract if k in work['roles']
                 and work['roles'][k]['actor'] == actor and
                 (k.startswith('pose-') or k == 'articulation@'+actor)]
        need(tuple(r['pose'] for r in rules if r['coordinator'] == PR.PLAN) == NC.pose_slots(),
             'character order lost a required pose')
        live = None
        reason = 'Current signed assembly jobs, component approvals and live runner witnesses required.'
        if manifest is not None and bound.get('assembly-jobs@'+actor):
            try:
                live = _Actor(manifest,project,scope,work,actor,by,out,selected,guards)
            except (ValueError, KeyError, TypeError, IndexError, OSError, RUN.Invalid) as error:
                reason = str(error)[:180]
        blocked, proposed = _propose(actor,rules,bound,live,reason)
        updates.update(blocked)
        if not proposed:
            if live:
                live.fresh()
            continue
        # One graph check across the entire actor catches cross-pose collisions.
        batch = [q for requests in proposed.values() for q in requests]
        doc = DG.extend(project,batch,home,render_mode=work['profile']['render_mode'])['project']
        stages = {s['id']:s for s in doc['stages'][-len(batch):]}
        for key, requests in proposed.items():
            need(all(RUN.coordinator_mode(stages[q['id']]) == q['mode'] for q in requests),
                 'pose declaration did not survive the ordinary runner')
            media = any(RUN.media_stage(stages[q['id']]) for q in requests)
            if media:
                status = 'SIGNED_MEDIA_SCOPE_REQUIRED'
            elif len(requests) > 1:
                status = 'DECLARATION_SET_READY_NOT_APPROVED'
            else:
                status = 'DECLARATION_READY_NOT_APPROVED'
            row = _row(work['roles'][key],status,'Fresh independent checks are required before execution.')
            row['proposals'] = requests
            if not media and len(requests) == 1:
                row['proposal'] = requests[0]
            updates[key] = row
        live.fresh()
    result = [updates.pop(r['role'],r) for r in rows]
    # A previously bound pose with missing or changed evidence must still
    # block downstream work even though it is absent from the unbound list.
    return result + [v for k,v in updates.items() if k in bound]
