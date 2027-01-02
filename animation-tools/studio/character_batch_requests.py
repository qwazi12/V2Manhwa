"""Next exact C2/C3 batches in the ordinary character graph.

Expand only the next role whose current predecessors are witnessed. No
reservation, delivery retrieval, pixel inspection, approval or worker run.
"""
from collections import Counter
from pathlib import Path

from assets import design_adoption as DA, design_dispatch as DD, design_returns as DR
from assets import component_catalog as CC, design_view_materialization as DV
from assets import historical_character_archive as HA, historical_character_observation as HO
from assets import historical_character_readoption as HR, generated_design_observation as GO
from finish import production_cels as CEL
from studio import production_contract as PC, department_graph as DG, run as RUN
from studio import character_stage_requests as CSR

need = PC.need
MODES = frozenset((*RUN.DESIGN_MEDIA, *RUN.DESIGN_METADATA, *RUN.GENERATED_PRIVATE_MODES,
                   *RUN.HISTORICAL_CHAR_MODES, *RUN.HISTORICAL_OBSERVATION_MODES, HR.KIND,
                   'design-art-jobs', DV.KIND, CC.MATERIALIZED_KIND))
BASE = ('source', 'character-source-context', 'plan', 'design-work-orders')
ERRORS = (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError, RUN.Invalid)


def _one(rows):
    need(len(rows) == 1, 'missing or ambiguous exact character input')
    return next(iter(rows))


def _roles(req):
    return (['turnaround:'+v for v in req['views']] + ['expression:'+v for v in req['expressions']]
            + ['hand:'+x['side']+':'+x['face'] for x in req['hand_views']]
            + ['foot:'+x['side']+':'+x['view'] for x in req['foot_views']])


def _order(order, source, design, typed):
    """A scene design token and a reviewed plan job have separate identities."""
    from assets import chapter_scene_design_dispatch as CSD
    subject = order['subject']
    j = _one([r for r in source['jobs'] if r['subject'] == subject])
    plan = _one([r for r in design['jobs'] if r['scope']['kind'] == 'character'
                 and r['scope']['canonical_entity'] == subject['canonical_entity']])
    need(plan['scope']['plan_subject'] == subject['source_entity']
         and plan['job_id'] == 'design:'+PC.digest({k:v for k,v in plan.items() if k != 'job_id'})
         and plan['dispatch_authorized'] is False and plan['source_spans']
         and design['plan_reviewed'] is design['source_authorized'] is True
         and design['jobs_sha256'] == PC.digest({k:v for k,v in design.items() if k != 'jobs_sha256'})
         and j['job_id'] == order['canonical_job'], 'foreign reviewed plan or canonical source job')
    token = 'scene-design:' if typed else 'chapter-scene-design:'
    need(j['job_id'] == token + PC.digest({k:v for k,v in j.items() if k != 'job_id'})
         and j['provider_authorized'] is j['production_ready'] is False, 'stale source character token')
    required = _roles(j['requirements'])
    need(required and len(required) == len(set(required)) and set(required) == set(_roles(plan['requirements'])),
         'unresolved difference between required source and plan roles')
    if typed:
        need(j['holds'] == order['holds'] and set(j['holds']) == {
            'EXPLICIT_OWNER_ORIGINAL_STYLE_SCALE_PALETTE_REQUIRED',
            'INDEPENDENT_SOURCE_DESIGN_AND_METRIC_CALIBRATION_REQUIRED'},
            'unresolved typed character identity or expression')
        local = {k:j[k] for k in ('source_identity','source_mentions','source_events','source_state_assertions',
                                  'source_traits','source_marks','requirements')}
        author = plan['requirements']['original_authoring']['subject']
        need(author['canonical_entity'] == subject['canonical_entity'], 'foreign typed choices')
        local['choices'] = {k:v for k,v in author.items() if k != 'canonical_entity'}
        state = author['state']
    else:
        row = _one([r for r in CSD.roster(source) if r['job'] == j['job_id']])
        need(row['holds'] == order['holds'] == [], 'unresolved chapter identity, panel, state or expression')
        local = dict(subject=subject, state=row['state'], source_panels=row['panels'],
                     required_roles=required, holds=row['holds'])
        state = row['state']['state']
    need(PC.digest(local) == order['order_sha256'], 'current source character work changed')
    return plan, state


def actor_intent(doc,plan_id):
    """The native dispatch and a read-only cast projection owe the same plan check."""
    intent = DD.validate_intent(doc)
    need(intent['work_jobs'] == [plan_id], 'intent must select exactly this actor plan job')
    return intent


def _jobs(doc, subject, component, plan_id, state):
    need(doc['jobs'] and doc['provider_authorized'] is doc['art_approved'] is doc['production_release'] is False
         and doc['jobs_sha256'] == PC.digest({k:v for k,v in doc.items() if k != 'jobs_sha256'}),
         'invalid design job set or invented approval')
    jobs = {}
    for row in doc['jobs']:
        job = DR.job_for(doc,row['id'])
        s = job['subject']
        need(s['kind'] == 'character' and s['canonical_entity'] == subject['canonical_entity']
             and (s['actor'] == subject['asset_actor'] and job['state'] == state
                  and job['independent_component_art'] is True if component else
                  s['plan_subject'] == subject['source_entity'] and job['work_job'] == plan_id),
             'wrong actor, component or plan work order')
        jobs[job['id']] = DR.draws(job)
    need(state in {j['state'] for j in doc['jobs']}, 'missing current approved state')
    return jobs


def _matching(pins, hashes):
    """Unambiguous content selection, never the first file for a role."""
    need(hashes and all(PC.hash_ok(h) for h in hashes), 'exact reference hashes required')
    return [_one([p['id'] for p in pins if p['sha256'] == h]) for h in sorted(hashes)]


def _components(recipe, mouth):
    # Only the exact references used by component_jobs.recipe. Replay that
    # worker's own metadata derivation after selection to reject any difference.
    expressions = {'expression:neutral'}
    if mouth is not None:
        expressions.update('expression:'+x['expression'] for x in mouth)
    roles = {b['role'] for b in recipe['bindings']}
    need(expressions <= roles and len(roles) == len(recipe['bindings']), 'missing or duplicate observed reference')
    return {b['raw']['sha256'] for b in recipe['bindings']
            if not b['role'].startswith('expression:') or b['role'] in expressions}


def _members(recipe, component, actor, state, candidates):
    """Bind materializations to actual reviewed original pins, including reuse."""
    target = recipe['multiview'] if component else recipe
    need(target['actor'] == actor and target['state'] == state and
         recipe['format'] == (CC.RECIPE if component else DA.RECIPE) and
         recipe['art_approved'] is recipe['production_release'] is False,
         'foreign recipe or candidate approval substituted for owner review')
    seen, result = set(), []
    for entry in target['entries' if component else 'bindings']:
        raw, job = entry['raw'], entry['job']
        i = raw['id']
        need(i in candidates and candidates[i] == raw and i not in seen and PC.hash_ok(job),
             'absent, stale or repeated materialization input')
        seen.add(i)
        if component:
            need(entry['art']['file'] == CC.filename(dict(id=job))
                 and entry['art']['sha256'] == raw['sha256'], 'component identity changed')
            args = dict(job=job)
        else:
            DV.binding(recipe,entry['file'],raw)
            args = dict(role=entry['role'],scoped=True)
        result.append((i,args))
    need(result and len({PC.digest(args) for _,args in result}) == len(result), 'duplicate or empty materializations')
    return result


def _transfers(archive, entity, state, kind):
    need(archive['entity'] == entity and archive['state'] == state and kind in HA.SOURCE_KINDS,
         'foreign historical actor, state or role')
    result, seen = [], set()
    for row in archive['transfer']:
        x = HA.candidate_item(archive,row['item'])
        key = PC.digest(x['role'])
        need(key not in seen, 'duplicate historical character role')
        seen.add(key)
        if x['source']['kind'] == kind:
            result.append(x['item'])
    need(result, 'missing historical asset group')
    return sorted(result)


def _partition(jobs, groups):
    need(jobs and groups and all(groups.values()) and
         Counter(j for group in groups.values() for j in group) == Counter(list(jobs)),
         'settled attempts do not cover every exact job once')
    return [(k,sorted(groups[k])) for k in sorted(groups)]


def _request(rule, order, rows, choices, params):
    """Resolve each alternative against its own binding, with no implicit siblings."""
    need(set(choices) == set(rule['any_direct']) and not rule['any_ancestors'] and not rule['ancestors'],
         'missing or unaccounted batch dependency')
    def take(role):
        if role not in choices:
            return sorted(rows[role].items())
        return [(i,rows[role][i]) for i in choices[role]]
    selected, guards = [], []
    for group, keys in ((selected,rule['direct']+rule['any_direct']), (guards,rule['guard_direct'])):
        for k in keys:
            chosen = take(k)
            need(chosen, 'missing exact batch input')
            group.extend(chosen)
    deps = [owner for _,(owner,_) in selected+guards]
    ins = [i for i,_ in selected]
    need(ins and len(set(deps)) == len(deps) == len({i for i,_ in selected+guards}),
         'duplicate or aliased selected/guard stage')
    counts = rule['exact_parent_kinds']
    need(counts is None or Counter(kind for _,(_,kind) in selected) == Counter(dict(counts)),
         'wrong batch parent type or count')
    sid = 'char-'+PC.digest([rule['id'],order,params,[i for i,_ in selected+guards]])[:32]
    params = dict(params,output_id=sid)
    mode = rule['coordinator']
    worker, dept, makes = DG.declaration(mode,sid,params)
    need(mode in MODES and worker in rule['workers'] and dept == rule['department'] == 'character-design'
         and Counter(o['kind'] for o in makes) == Counter(dict(rule['kinds'])), 'foreign character worker')
    return dict(mode=mode,id=sid,needs=deps,inputs=ins,params=params)


class _Current:
    """Exact registered current source, plan, actor and receipt closure."""
    def __init__(self, manifest, project, scope, work, actor, rules, graph):
        from manifest import Manifest
        from series import chapter_scene_asset_source as chapter, scene_asset_source as story
        from studio import signer as SG, media_authority as MA, lineage
        from assets import original_authoring as OA, design_jobs as DJ
        from world import precipitation_coordinator as tree

        self.project, self.actor, self.order = project,actor,work['actors'][actor]
        self.rules = work['roles']
        self.subject = self.order['subject']
        self.typed = work['source_mode'] == 'typed-text'
        need(type(manifest) is Manifest and manifest.project == project['name']
             and Path(manifest.trust).resolve() == SG.PINNED.resolve(), 'current production manifest required')
        self.by,out,_,_,self.selected,self.guards = graph
        self.rows = {}
        contracts = work['roles'] | work['prerequisites']
        keys = set(BASE)
        for r in rules:
            keys.update([r['id'],*r['direct'],*r['any_direct'],*r['guard_direct']])
        wanted = set()
        for key in keys:
            r = contracts[key]
            self.rows[key] = {}
            for sid in scope['bindings'].get(key,[]):
                stage = self.by[sid]
                o = _one(out[sid])
                i = o['id']
                need(not stage.get('diagnostic') and dict(r['kinds']) == {o['kind']:1}
                     and stage['department'] == r['department'] and i not in wanted, 'foreign batch predecessor')
                if r['mode'] in ('source','supplied'):
                    need(o.get('source') and PC.hash_ok(o['hash']), 'exact given character input required')
                else:
                    need('run' in stage and (not r['workers'] or stage['run'][1] in r['workers'])
                         and (r['coordinator'] is None or RUN.coordinator_mode(stage) == r['coordinator']),
                         'wrong trusted worker for '+key)
                self.rows[key][i] = (sid,o['kind'])
                wanted.add(i)
        module = story if self.typed else chapter
        si = _one([o['id'] for sid,v in out.items() for o in v if o['kind'] == module.WORK
                   and RUN.coordinator_mode(self.by[sid]) == module.WORK])
        # Source-local dispatch and plan-local dispatch have incompatible
        # parent contracts. Never propose a second design acquisition when a
        # source-local stage exists. A mere project entry cannot authorize reuse.
        from assets import chapter_scene_design_dispatch as CSD
        self.source_dispatch = any(
            RUN.coordinator_mode(st) == CSD.JOBS or (si in self.selected[sid] and
            RUN.coordinator_mode(st) == 'design-art-jobs') for sid,st in self.by.items())
        self.ids = sorted((wanted & manifest.d['artifacts'].keys()) | {si})
        from studio import character_code_guards as CG
        self.impl = CG.verify(manifest,self.ids,self.by,out,self.selected,self.guards)
        closure = self.impl.closure
        # The caller must already be inside the owner's ordinary execution
        # scope. Never use a project field, receipt text or cached PASS for it.
        for st in self.by.values():
            if any(o['id'] in closure for o in st.get('makes',[])) and RUN.media_stage(st):
                mode = RUN.coordinator_mode(st)
                need(mode in RUN.MEDIA_MODES, 'missing exact media producer')
                MA.require(manifest,project,mode,st['makes'])
        need(manifest.source_ok(), 'current owner source approval missing')
        live,c,rec = tree.selected_tree(manifest,PC.ROOT,project,self.ids,[])
        need(manifest.d == live.d and set(rec)==closure and not lineage.unproven(live,self.ids,project['stages'])
             and all(not a['draft'] for _,a in rec.values()), 'missing or stale production receipts')
        CEL.approved(c,live,self.ids)
        self.live,self.c,self.rec = live,c,rec
        for key, rows in self.rows.items():
            for i,(sid,kind) in rows.items():
                if i not in rec:
                    continue
                path,a = rec[i]
                o = _one(out[sid])
                need(a['kind'] == kind and {x for x in CEL.selected(a) if rec[x][1]['kind']!='code'}
                     == set(self.selected[sid]) and {x for x in CEL.guarded(a) if rec[x][1]['kind']!='code'}
                     == {x for x in self.guards[sid] if rec[x][1]['kind']!='code'},
                     'changed actor parent or guard '+key)
                if o.get('source'):
                    need(Path(o['path']) == path and o['hash'] == a['sha256'], 'stale character root')
                else:
                    parts = Path(a['path']).parts
                    need(parts[:2] == ('.store',sid) and parts[3:] == Path(o['path']).parts
                         and o.get('draws') == a.get('draws'), 'wrong registered output')
        src,ctx,plan,wi = (self.one(k) for k in BASE)
        source,design = self.doc(si),self.doc(wi)
        need(self.pin(src)['sha256'] == scope['source_sha256'] and source['source'] == self.pin(src)
             and source['provider_authorized'] is source['production_release'] is False
             and src in live._upstream(si)
             and source['format'] == module.WORK_RULE and source['source_event'] == live.d['source']['event']
             and design['source_mode'] == work['source_mode'] and design['format'] == DJ.FORMAT
             and design['version'] == DJ.RULES and design['roles']['source_record'] == ctx
             and design['roles']['plan'] == plan and design['roles']['source'] == src
             and design['plan_sha256'] == self.doc(plan)['plan_sha256']
             and {plan,ctx,src} <= live._upstream(wi) and DA.approved_live(live,wi,'design-jobs')
             and DA.approved_live(live,plan,'plan') and DA.approved_live(live,ctx,'source-context'),
             'approved design work not from this plan and source')
        if self.typed:
            ai = self.one('original-design-intent')
            need(ai == design['roles']['original_intent'] and OA.authorized(live,ai),
                 'current owner-approved original choices required')
        else:
            need(source['chapter_record'] == self.pin(ctx), 'different chapter context')
        self.plan,self.state = _order(self.order,source,design,self.typed)
        self.attempts = {}

    def fresh(self):
        from world import precipitation_coordinator as tree
        live,c,rec = tree.selected_tree(self.live,PC.ROOT,self.project,self.ids,[])
        need(live.d == self.live.d and rec == self.rec and live.source_ok(), 'actor evidence changed')
        CEL.approved(c,live,self.ids)
        self.impl.recheck()

    def one(self,key):
        return _one(self.rows[key])

    def pin(self,i):
        return CEL.pin(self.rec[i][1])

    def doc(self,i):
        raw = self.rec[i][0].read_bytes()
        need(PC.sha(raw) == self.pin(i)['sha256'], 'stale registered metadata')
        return PC.strict(raw)

    def ref(self,stem):
        return stem+'@'+self.actor

    def inputs(self,r):
        return [i for key in r['direct'] for i in sorted(self.rows[key])]

    def dispatch(self,r):
        """Exact original references selected by content, verified by the existing worker."""
        mode, ids = r['coordinator'], self.inputs(r)
        component = r['id'] != self.ref('design-art-jobs')
        choices = {}
        if component:
            recipe = self.doc(self.one(self.ref('design-recipe')))
            mouth = None
            if 'mouth-source-requirements' in r['direct']:
                mouth = self.doc(self.one('mouth-source-requirements'))['requirements']['actors']
                mouth = mouth[self.actor if self.typed else self.subject['asset_actor']]
            wanted = _components(recipe,mouth)
        else:
            need(not self.source_dispatch, 'existing source-local dispatch requires exact cross-contract binding')
            actor_intent(self.doc(self.one(self.ref('design-dispatch-intent'))),self.plan['job_id'])
            wanted = {x['crop_sha256'] for x in self.plan['source_spans']} if not self.typed else set()
        if wanted:
            key = _one(r['any_direct'])
            choices[key] = _matching([self.pin(i) for i in self.rows[key]],wanted)
            ids.extend(choices[key])
        if mode == HO.GEOM:
            HO.geometry(self.live,self.c,self.rec,ids,[])
        else:
            doc = DD.derive_selected(self.live,self.c,self.rec,ids,[])
            _jobs(doc,self.subject,component,self.plan['job_id'],self.state)
        return [(choices,dict(scoped=True) if mode in DG.SINGLE else {})]

    def transport(self,r):
        """Partition only by signed completed settlements, never by job position."""
        from studio import art_terminal_verifier as AT
        lane = r['id'].split('-',1)[0]
        def key(s):
            return self.ref(lane+'-'+s)
        if lane not in self.attempts:
            ji = self.one(key('art-jobs'))
            job_set = self.doc(ji)
            jobs = _jobs(job_set,self.subject,lane=='component',self.plan['job_id'],self.state)
            groups, evidence = {}, {}
            keys = self._evidence(key)
            used = {k:set() for k in keys}
            for settlement in self.rows[key('settlement')]:
                signed = self.doc(settlement)
                direct = set(self.selected[self.rows[key('settlement')][settlement][0]])
                auth = _one(direct & self.rows[key('authorization')].keys())
                doc = self.doc(auth)
                AT.auth_current(self.live,doc,auth)
                need(doc['job_set'] == self.pin(ji) and signed['project'] == self.live.project
                     and signed['attempt_id'] == doc['reservation']['attempt_id']
                     and signed['authorization_sha256'] == doc['authorization_sha256'],
                     'different settlement or actor job')
                ids = dict(authorization=auth,settlement_attestation=settlement)
                for label in ('terminal_evidence','terminal_attestation','charge_evidence'):
                    i = signed[label]['id']
                    need(signed[label] == self.pin(i), 'stale settlement evidence')
                    ids[label] = i
                need(direct == set(ids.values())-{settlement}, 'wrong settlement parents')
                for label,gate in [('terminal_evidence','executor-delivery-content'),
                                   ('terminal_attestation','executor-terminal'),
                                   ('charge_evidence','provider-art-charge'),
                                   ('settlement_attestation','executor-settlement')]:
                    AT.signed(self.live,self.rec[ids[label]][1],gate,gate+'-1')
                mapping = {k:[ids[label]] for k,label in keys.items()}
                for k,(i,) in mapping.items():
                    need(i in self.rows[k] and i not in used[k], 'reused or cross-actor settlement evidence')
                    used[k].add(i)
                attempt = signed['attempt_id']
                need(attempt not in groups, 'repeated attempt')
                groups[attempt],evidence[attempt] = doc['jobs'],mapping
                # The actual runner still verifies durable settlement and the
                # private delivery. Never open a provider, journal or image here.
                need(doc['jobs'], 'empty settlement')
                # The shared standing check verifies the entire authorized
                # attempt. Then bind every individual receipt to that attempt.
                DR.original_scope(self.live,self.c,self.rec,[ji,*ids.values()],[],doc['jobs'][0])
                terminal = self.doc(ids['terminal_evidence'])
                charge = self.doc(ids['charge_evidence'])
                for row in terminal['files']:
                    job = DR.job_for(job_set,row['job'])
                    record = dict(kind=DD.RAW_KIND,draft=False,draws=jobs[job['id']],sha256=row['sha256'])
                    need(PC.hash_ok(row['sha256']) and
                         DR.byte_binding(record,job,doc,terminal,charge,row['bytes']) == row,
                         'foreign job, canvas or terminal file')
            need(all(used[k] == self.rows[k].keys() for k in keys), 'unmatched terminal evidence')
            self.attempts[lane] = (jobs,evidence,_partition(jobs,groups))
        jobs,evidence,groups = self.attempts[lane]
        mode = r['coordinator']
        parents = {}
        if mode != DR.SOURCE_KIND:
            prev = key('raw' if mode == 'design-candidate-batch' else 'return-bytes')
            for i in self.rows[prev]:
                draws = self.rec[i][1]['draws']
                j = draws['item']
                need(j not in parents and draws == jobs[j], 'duplicate or foreign returned candidate')
                parents[j] = i
            need(parents.keys() == jobs.keys(), 'incomplete returned candidate roster')
        result = []
        for attempt,items in groups:
            chosen = evidence[attempt]
            if mode == 'design-candidate-batch':
                result.append(({**chosen,prev:[parents[j] for j in items]},dict(scoped=True)))
            else:
                for j in items:
                    extra = {prev:[parents[j]]} if parents else {}
                    result.append(({**chosen,**extra},dict(draws=jobs[j])))
        return result

    def _evidence(self,key):
        roles = self.rules[key('return-bytes')]['any_direct']
        labels = {v:k for k,v in DR.EVIDENCE.items() if k != 'job_set'}
        by = {k:labels[_one(dict(self.rules[k]['kinds']))] for k in roles}
        need(set(by.values()) == set(labels.values()), 'wrong transport evidence roles')
        return by

    def historical(self,r):
        mode = r['coordinator']
        entity = self.subject['canonical_entity']
        if mode == HA.ARCHIVE:
            intent = HA.validate_intent(self.doc(self.one(self.ref('historical-transfer-intent'))))
            need(intent['entity'] == entity and intent['state'] == self.state and
                 intent['current_source'] == self.pin(self.one('character-source-context')),
                 'transfer is not for this character and chapter')
            choices = {}
            for role, field in [('historical-prior-manifests','prior_manifest'),
                                ('historical-prior-projects','prior_project')]:
                pin = intent[field]
                need(pin['id'] in self.rows[role] and pin == self.pin(pin['id']), 'wrong prior metadata')
                choices[role] = [pin['id']]
            return [(choices,{})]
        if mode == HA.CANDIDATE:
            doc = self.doc(self.one(self.ref('historical-character-archive')))
            kind = DV.KIND if r['id'] == self.ref('historical-design-candidate') else CC.MATERIALIZED_KIND
            return [({},dict(item=i)) for i in _transfers(doc,entity,self.state,kind)]
        if mode == HR.KIND:
            jobs = HR.derive(self.live,self.c,self.rec,self.inputs(r),[])
            need(not jobs['missing_current_roles'] and jobs['current_design_job'] == self.plan['job_id'],
                 'historical transfer lacks current required roles')
            return [({},{})]
        wi = self.one(self.ref('historical-readoption-jobs'))
        work,wp = self.doc(wi),self.pin(wi)
        need(work['current_design_job'] == self.plan['job_id'] and work['entity'] == entity
             and work['state'] == self.state and work['current_source'] == self.pin(self.one('character-source-context'))
             and work['art_approved'] is work['production_release'] is False and not work['missing_current_roles'],
             'stale or incomplete historical re-adoption')
        if mode == HO.IND:
            candidates,submissions = r['any_direct']
            offered = {}
            for i in self.rows[submissions]:
                packet = self.doc(i)
                need(packet['job'] not in offered, 'repeated historical observation submission')
                offered[packet['job']] = (i,packet)
            result = []
            for i in sorted(self.rows[candidates]):
                x = HO.job(work,self.pin(i))
                role = x['role']
                ii,packet = offered.pop(x['job'])
                component = None
                if role['kind'] == CC.MATERIALIZED_KIND:
                    ji = self.one(self.ref('historical-component-geometry'))
                    comp = _one([j for j in self.doc(ji)['jobs'] if j['subject']['canonical_entity'] == entity
                                 and all(j[k] == role[k] for k in ('role','view','side'))])
                    component = (self.pin(ji),comp)
                HO.input_shape(work,wp,x,packet,component)
                result.append(({candidates:[i],submissions:[ii]},dict(job=x['job'])))
            need(not offered, 'unexpected historical submission')
            return result
        if mode in (HO.C2_MODE,HO.C3_MODE):
            kind = DV.KIND if mode == HO.C2_MODE else CC.MATERIALIZED_KIND
            ids = [i for i in self.inputs(r) if self.pin(i)['kind'] == HO.IND]
            HO.individual_rows(self.live,self.rec,ids,work,wp,kind)
            if mode == HO.C2_MODE:
                doc = self.doc(self.one(self.ref('historical-C2-global-measurements')))
                need(doc['format'] == HO.GLOBAL and doc['work_orders'] == wp, 'wrong global C2 observations')
            return [({},{})]
        need(mode in (HO.C2_RECIPE_MODE,HO.C3_RECIPE_MODE), 'unknown historical mode')
        self.reviewed(_one(self.inputs(r)),mode == HO.C3_RECIPE_MODE)
        return [({},{})]

    def reviewed(self,i,component):
        from studio.art_terminal_verifier import signed
        gate = 'component-observation-review' if component else 'design-observation-review'
        a = self.rec[i][1]
        return signed(self.live,a,gate,RUN.PL.POLICY['gates'][a['kind']][gate])

    def variants(self,r):
        mode = r['coordinator']
        if mode in ('design-art-jobs', HO.GEOM):
            return self.dispatch(r)
        if mode in (*RUN.DESIGN_MEDIA,'design-candidate-batch'):
            return self.transport(r)
        if mode in (*HA.MODES,*HO.MODES,HR.KIND):
            return self.historical(r)
        ids = self.inputs(r)
        if mode == 'design-candidate-pack':
            DR.pack_document(self.live,self.c,self.rec,ids,[])
            return [({},dict(scoped=True))]
        if mode in RUN.GENERATED_OBSERVATION_MODES:
            GO.signed_packet(self.live,self.rec,ids,mode)
            return [({},{})]
        if mode in (DA.RECIPE_KIND,CC.RECIPE_KIND):
            component = mode == CC.RECIPE_KIND
            oi = self.one(self.ref('component-observation' if component else 'design-observation'))
            obs = self.doc(oi)
            verdict = self.reviewed(oi,component)
            params = {}
            if component and any('pose_calibrations' in e for e in verdict['evidence']):
                ji = CC.selected_kind(self.rec,ids,DD.JOB_KIND)
                ci = CC.selected_kind(self.rec,ids,DR.PACK_KIND)
                need(obs['job_set']==self.pin(ji) and obs['pack']==self.pin(ci),
                     'wrong selected calibration job or candidate pack')
                params['units'] = GO.calibration_units(self.doc(ji),self.doc(ci))
            GO.reviewed_observation(obs,verdict,**params)
            bare,_,bind,_ = GO.signed_packet(self.live,self.rec,[i for i in ids if i != oi],
                                             GO.C3 if component else GO.C2)
            need(obs == dict(bare,measurement_intake=bind), 'changed independent measurement')
            return [({},dict(scoped=True))]
        need(mode in (DV.KIND,CC.MATERIALIZED_KIND), 'no batch resolver')
        component = mode == CC.MATERIALIZED_KIND
        ri,key = _one(ids),_one(r['any_direct'])
        recipe = self.doc(ri)
        candidates = {i:self.pin(i) for i in self.rows[key]}
        result = []
        for i,args in _members(recipe,component,self.subject['asset_actor'],self.state,candidates):
            need(i in self.live._upstream(ri), 'materialization from another actor or receipt')
            if component:
                CC.materialized_inputs(self.live,self.c,self.rec,[ri,i],args['job'])
            else:
                DV.selected_inputs(self.live,self.c,self.rec,[ri,i],DA.viewfile(args['role']))
            result.append(({key:[i]},args))
        return result

    def requests(self,r):
        keys = r['direct'] + r['any_direct'] + r['guard_direct']
        need(all(self.rows[k] and all(i in self.rec for i in self.rows[k]) for k in keys),
             'required character records not yet registered')
        requests = [_request(r,self.order['order_sha256'],self.rows,choices,params)
                    for choices,params in self.variants(r)]
        need(requests and len({q['id'] for q in requests}) == len(requests)
             and (r['many'] or len(requests) == 1), 'duplicate or incomplete batch')
        return requests

    def existing(self,r,requests):
        remaining = dict(self.rows[r['id']])
        need(len(remaining) == len(requests), 'incomplete bound role batch')
        for q in requests:
            matches = []
            for i,(sid,_) in remaining.items():
                st = self.by[sid]
                if set(st['needs']) != set(q['needs']) or set(self.selected[sid]) != set(q['inputs']):
                    continue
                params = dict(q['params'],output_id=i)
                if st['makes'] == DG.declaration(q['mode'],sid,params)[2]:
                    matches.append(i)
            i = _one(matches)
            remaining.pop(i)
            self.pin(i)  # declared without a current receipt cannot unlock a successor


def _row(r,status,reason,missing=()):
    return dict(CSR._row(r['id'],status,reason,missing),actor=r['actor'],media_authorized=False,
                production_release=False,provider_authorized=False)


def _proposals(project,home,profile,rules,pending):
    batch = [q for requests in pending.values() for q in requests]
    if not batch:
        return {}
    doc = DG.extend(project,batch,home,render_mode=profile['render_mode'])['project']
    stages = {st['id']:st for st in doc['stages'][-len(batch):]}
    updates = {}
    for key,requests in pending.items():
        need(all(RUN.coordinator_mode(stages[q['id']]) == q['mode'] for q in requests),
             'runner refused exact batch coordinator')
        media = any(RUN.media_stage(stages[q['id']]) for q in requests)
        status = ('SIGNED_MEDIA_SCOPE_REQUIRED' if media else 'DECLARATION_SET_READY_NOT_APPROVED'
                  if len(requests)>1 else 'DECLARATION_READY_NOT_APPROVED')
        row = _row(rules[key],status,'Current independent approvals and runner checks required.')
        row['proposals'] = requests
        if not media and len(requests) == 1:
            row['proposal'] = requests[0]
        updates[key] = row
    return updates


def enrich(project, scope, home, rows, *, work=None, manifest=None):
    """Apply after character_stage_requests. Never load authority from the project."""
    binding = project.get('character_order_scope')
    if work is not None:
        current = CSR.bind(work,scope['source_sha256'] if scope['source_mode']=='chapter-package' else None)
        need(binding is None or binding == current, 'foreign character work')
        binding = current
    if binding is None:
        return rows
    work = CSR._current(scope,binding)
    if work['profile']['character_mode'] == 'supplied':
        return rows
    graph = PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,Path(home))
    contract = PC.requirements(source_mode=work['source_mode'],cast=sorted(work['actors']),
                               rates=work['rates'],**work['profile'])
    bound,updates,pending = scope['bindings'],{},{}
    for actor in work['actors']:
        rules = [work['roles'][k] for k in contract if k in work['roles'] and work['roles'][k]['actor'] == actor
                 and work['roles'][k]['coordinator'] in MODES]
        live = None
        reason = 'Current signed source, reviewed plan, exact actor job and live production receipts required.'
        if manifest is not None and all(bound.get(k) for k in BASE):
            try:
                live = _Current(manifest,project,scope,work,actor,rules,graph)
            except ERRORS:
                reason = 'Current source work, approved plan, exact actor order or runner approval unavailable.'
        managed = {r['id'] for r in rules}
        verified = set()
        for k in contract:
            r = work['roles'].get(k)
            if not r or r['actor'] != actor or r['pose'] is not None:
                continue
            if k not in managed:
                # A previously bound partial batch cannot unlock a singleton
                # simply because the generic static planner sees its stage ID.
                blocked = [j for j in r['direct']+r['guard_direct'] if j in updates and j in bound]
                if blocked:
                    updates[k] = _row(r,'WAIT_DEPENDENCIES','Unverified bound character inputs.',blocked)
                continue
            dependencies = dict.fromkeys([*BASE,*r['direct'],*r['any_direct'],*r['guard_direct']])
            missing = [j for j in dependencies if not bound.get(j) or j in updates or
                       (j in managed and j not in verified)]
            if missing:
                updates[k] = _row(r,'WAIT_DEPENDENCIES','Exact approved batch predecessors required.',missing)
            elif live is None:
                updates[k] = _row(r,'WAIT_CURRENT_APPROVAL',reason,BASE)
            else:
                try:
                    requests = live.requests(r)
                    if k in bound:
                        live.existing(r,requests)
                        verified.add(k)
                    else:
                        pending[k] = requests
                except ERRORS as error:
                    message = str(error)[:160] if isinstance(error,PC.ContractError) else 'Exact current evidence required.'
                    updates[k] = _row(r,'EXACT_DECLARATION_HELD',message,[k])
        if live is not None:
            live.fresh()
    updates.update(_proposals(project,home,work['profile'],work['roles'],pending))
    result = [updates.pop(row['role'],row) for row in rows]
    return result + [v for k,v in updates.items() if k in bound]
