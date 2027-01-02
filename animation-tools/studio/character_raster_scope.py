"""Identity checks for the four actor-scoped native raster declarations.

The contract role uses a source actor. Returned art uses the canonical
entity, including component work. Articulation uses the adopted asset actor.
No string alias, signed-looking project field or stage ID proves a receipt.
"""
from collections import Counter
from pathlib import Path

from assets import design_adoption as DA, design_jobs as DJ, original_authoring as OA
from assets import articulation_raster as PR
from finish import production_cels as CEL
from studio import production_contract as PC, native_character_contract as NC, run as RUN
from studio import character_stage_requests as CSR, character_batch_requests as B
from studio import character_pose_requests as P

need = PC.need


def _subjects(work):
    owners = {}
    for actor, order in work['actors'].items():
        s = order['subject']
        need(s['source_entity'] == actor and s['kind'] == 'character'
             and s['asset_actor'] == DA.stable_actor(s['canonical_entity']), 'foreign asset actor')
        for name in (actor, s['asset_actor'], s['canonical_entity']):
            need(owners.setdefault(name,actor) == actor, 'ambiguous cast identity')
        holds = {'EXPLICIT_OWNER_ORIGINAL_STYLE_SCALE_PALETTE_REQUIRED',
                 'INDEPENDENT_SOURCE_DESIGN_AND_METRIC_CALIBRATION_REQUIRED'}
        need(set(order['holds']) == (holds if work['source_mode']=='typed-text' else set()),
             'unresolved character scope')


def _actor(subject,kind):
    need(kind in NC.ART_DRAW_KINDS, 'unknown actor raster')
    return subject['canonical_entity' if kind in RUN.DESIGN_MEDIA else 'asset_actor']


def _edges(rule,sid,rules,bound,owners,outs,selected,guards):
    """Select by the bound producer and exact output, including alternatives."""
    def group(rows,names,variable):
        result = {k:[] for k in names}
        for i,(producer,o) in rows.items():
            if o['kind']=='code' and rows is guards[sid]:
                continue
            key = owners[producer]
            need(key in result and o['id']==i and o in outs[producer]
                 and o['kind'] in dict(rules[key]['kinds']), 'foreign direct character input')
            result[key].append((producer,o))
        for key,items in result.items():
            need(items and (rules[key]['many'] or len(bound[key])==1)
                 and (key in variable or {o['id'] for _,o in items} ==
                      {o['id'] for stage in bound[key] for o in outs[stage]}),
                 'missing or mixed direct character inputs')
        return result
    parents = group(selected[sid],rule['direct']+rule['any_direct'],rule['any_direct'])
    protected = group(guards[sid],rule['guard_direct'],())
    counts = rule['exact_parent_kinds']
    need(counts is None or Counter(o['kind'] for _,o in selected[sid].values()) == Counter(dict(counts)),
         'wrong character raster parent counts')
    return parents,protected


def _declaration(rule,order,st,o,parents,protected,static):
    """Replay the existing adapters. Only live receipts can support a renamed stage."""
    d = o['draws']
    need(RUN.design_draws(d) and d['actor']==_actor(order['subject'],o['kind'])
         and st['department']==rule['department'] and not st.get('diagnostic')
         and RUN.coordinator_mode(st)==rule['coordinator'] and st['makes']==[
             {k:v for k,v in o.items() if k!='fps'}], 'foreign actor or declaration')
    token = order['order_sha256']
    if o['kind'] in RUN.DESIGN_MEDIA:
        component = rule['id'].startswith('component-')
        need(d['part'].startswith(('component-','mouth:') if component else
                                  ('turnaround:','expression:','hand:','foot:')), 'wrong artwork lane')
        rows = {k:{x['id']:(sid,x['kind']) for sid,x in items} for k,items in parents.items()}
        req = B._request(rule,token,rows,{k:list(rows[k]) for k in rule['any_direct']},dict(draws=d))
    else:
        extra = dict(job=d['item'],actor=d['actor'],side=d['side'],part=d['part'])
        req = P._request(rule,token,parents,protected,extra)
    need((not static or st['id']==o['id']==req['id']) and
         st['inputs']==req['inputs'] and set(st['needs'])==set(req['needs']),
         'actor order, role or selected input changed')


def _source_orders(work,design,normalized,reading,source):
    """Re-derive the source jobs from witnessed metadata, never a project roster."""
    from series import scene_asset_source as story, chapter_scene_asset_source as chapter, source_text
    typed = work['source_mode']=='typed-text'
    if typed:
        jobs = story.design_jobs(story.source_scope(normalized,reading,PC.sha(source)))
        current = dict(jobs=jobs)
    else:
        _,request = source_text.source_text(source,work['source_mode'])
        scene = chapter.source_scope(request,normalized,reading)
        current = dict(format=chapter.WORK_RULE,scene_scope=scene,jobs=chapter.jobs(scene))
    need(Counter(j['subject']['source_entity'] for j in current['jobs'] if j['subject']['kind']=='character')
         == Counter(list(work['actors'])), 'different current cast')
    return {actor:B._order(order,current,design,typed) for actor,order in work['actors'].items()}


class _Evidence:
    """One authorized snapshot of the actual registered parents, with no worker execution."""
    def __init__(self,m,project,scope,work,root,by,outs,selected,guards,bound,targets):
        from manifest import Manifest
        from studio import signer as SG, media_authority as MA, lineage
        from world import precipitation_coordinator as tree
        need(type(m) is Manifest and m.project==project['name'] and Path(m.trust).resolve()==SG.PINNED.resolve(),
             'current production trust required')
        def one(key):
            sid, = bound[key]
            o, = outs[sid]
            return o['id']
        self.one = one
        src,ctx,plan,wi = (one(k) for k in B.BASE)
        norm,reading = one('source-normalized'),one('reading-comparison')
        ids = {src,ctx,plan,wi,norm,reading}
        for _,sid,o in targets:
            ids.update(selected[sid])
            if o['id'] in m.d['artifacts']:
                ids.add(o['id'])
        # Verify the exact grant once before any private source or artifact
        # lookup. It binds every covered stage to the full current graph.
        first = by[targets[0][1]]
        grant = MA.require(m,project,RUN.coordinator_mode(first),first['makes'])
        approved = {x['id']:x for x in grant['stages']}
        from studio import character_code_guards as CG
        self.impl = CG.verify(m,ids,by,outs,selected,guards)
        index = {o['id']:(sid,o) for sid,rows in outs.items() for o in rows}
        for i in self.impl.semantic | {o['id'] for _,_,o in targets}:
            sid,_ = index[i]
            st = by[sid]
            if RUN.media_stage(st):
                need(approved[sid] == dict(id=sid,mode=RUN.coordinator_mode(st),declaration_sha256=SG.digest(st)),
                     'outside approved media scope')
        self.args = (m,root,project,sorted(ids),[])
        live,c,rec = tree.selected_tree(*self.args)
        need(live.d==m.d and live.source_ok() and set(rec)==self.impl.closure
             and not lineage.unproven(live,ids,project['stages']), 'stale production lineage')
        CEL.approved(c,live,sorted(ids))
        self.live,self.rec = live,rec
        for i,(path,a) in rec.items():
            if i in self.impl.code:continue
            sid,o = index[i]
            need(a['kind']==o['kind'] and a['draft'] is False and a.get('draws')==o.get('draws')
                 and set(CEL.noncode(a,rec))==set(selected[sid])
                 and {x for x in CEL.guarded(a) if rec[x][1]['kind']!='code'}==
                     {x for x,(_,v) in guards[sid].items() if v['kind']!='code'}, 'foreign registered raster parent')
            if o.get('source'):
                need(path==Path(o['path']) and o['hash']==a['sha256'], 'registered root changed')
            else:
                parts = Path(a['path']).parts
                need(parts[:2]==('.store',sid) and parts[3:]==Path(o['path']).parts, 'wrong producer path')
        design = self.doc(wi)
        need(self.pin(src)['sha256']==scope['source_sha256'] and design['source_mode']==work['source_mode']
             and design['format']==DJ.FORMAT and design['version']==DJ.RULES
             and design['roles']['source']==src and design['roles']['plan']==plan
             and design['roles']['source_record']==ctx and design['plan_sha256']==self.doc(plan)['plan_sha256']
             and {src,ctx,plan}<=live._upstream(wi) and {src,norm,reading}<=live._upstream(plan)
             and DA.approved_live(live,wi,'design-jobs') and DA.approved_live(live,plan,'plan')
             and DA.approved_live(live,ctx,'source-context'), 'unbound source, plan or work order')
        if work['source_mode']=='typed-text':
            ai = one('original-design-intent')
            need(design['roles']['original_intent']==ai and OA.authorized(live,ai),'unapproved original design')
        self.orders = _source_orders(work,design,self.doc(norm),self.doc(reading),self.raw(src))
        need(all(not job['holds'] for job,_ in self.orders.values()), 'unresolved design order')
        self.jobs,self.suites,self.plans = {},{},{}

    def raw(self,i):
        data = self.rec[i][0].read_bytes()
        need(PC.sha(data)==self.pin(i)['sha256'], 'changed metadata')
        return data

    def doc(self,i):
        return PC.strict(self.raw(i))

    def pin(self,i):
        return CEL.pin(self.rec[i][1])

    def check(self,rule,subject,o,parents):
        actor,d = rule['actor'],o['draws']
        def role(stem):
            return self.one(stem+'@'+actor)
        if o['kind'] in RUN.DESIGN_MEDIA:
            lane = rule['id'].split('-',1)[0]
            ji = role(lane+'-art-jobs')
            if ji not in self.jobs:
                plan,state = self.orders[actor]
                need(DA.approved_live(self.live,ji,'design-art-jobs'),'unapproved actor dispatch')
                self.jobs[ji] = B._jobs(self.doc(ji),subject,lane=='component',plan['job_id'],state)
            (_,auth), = parents[lane+'-authorization@'+actor]
            authorization = self.doc(auth['id'])
            need(self.jobs[ji][d['item']]==d and authorization['job_set']==self.pin(ji)
                 and d['item'] in authorization['jobs'], 'foreign delivery job or attempt')
            return
        ji = role('assembly-jobs')
        if ji not in self.suites:
            adoption = self.doc(role('design-adoption'))
            jobs = self.doc(ji)
            need(DA.approved_live(self.live,ji,'assembly-jobs')
                 and DA.approved_live(self.live,role('design-adoption'),'design-adoption')
                 and adoption['actor']==jobs['actor']
                 and adoption['canonical_entity']==subject['canonical_entity']
                 and all(adoption[a]==jobs['roles'][b]==self.pin(role(k)) for a,b,k in (
                     ('sheet','sheet','character-sheet'),('skeleton','skeleton','skeleton'),
                     ('asset_pack','pack','asset-pack'),('multiview_pack','link','multiview-link'))),
                 'foreign rig or adoption')
            self.suites[ji] = P._suite(jobs,subject['asset_actor'])
        pose,groups = self.suites[ji][rule['pose']]
        pi = self.one(next(k for k in parents if k.startswith('pose-plan@')))
        if pi not in self.plans:
            need(DA.approved_live(self.live,pi,'pose-raster-plan'),'missing pose plan witness')
            self.plans[pi] = self.doc(pi)
        plan = self.plans[pi]
        group = groups[P._unit(d)]
        projection = PR.group_spec(plan,d['item'])
        need(plan['job_set']==self.pin(ji) and plan['job']==pose['job']
             and group['job']==d['item'] and all(group[k]==projection[k]==d[k] for k in ('actor','side','part')),
             'foreign pose or group')
        if o['kind']==P.AP.LAYER:
            pins = [self.pin(x['id']) for _,x in parents['component-materialized@'+actor]]
            need(pins==[x['component'] for x in projection['components']], 'foreign calibrated component')

    def fresh(self):
        from world import precipitation_coordinator as tree
        live,c,rec = tree.selected_tree(*self.args)
        need(live.d==self.live.d and self.rec==rec and live.source_ok(), 'current actor records changed')
        CEL.approved(c,live,self.args[3])
        self.impl.recheck()


def issues(project,scope,by,outs,selected,guards,bound,*,root=PC.ROOT,current_manifest=None):
    """Call once from examine after it has rejected reused or unknown stage IDs."""
    if scope.get('character_mode') not in ('native-generated','native-reuse'):
        return []
    owners = {sid:k for k,stages in bound.items() for sid in stages}
    targets = [(k,sid,o) for sid,k in owners.items() if '@' in k
               for o in outs[sid] if o['kind'] in NC.ART_DRAW_KINDS]
    if not targets:
        return []

    def fault(key,sid,detail):
        return dict(code='FOREIGN_CHARACTER_SCOPE',role=key,stage=sid,detail=detail)
    try:
        work = CSR._current(scope,project['character_order_scope'])
        _subjects(work)
        rules = work['roles'] | work['prerequisites']
        if scope.get('local_plans') and len(scope['local_plans'])==1:
            from studio import typed_component_inputs as inputs
            for who in work['actors']:
                job = 'component-art-jobs@'+who
                if 'component-raw@'+who not in bound:
                    continue
                sid, = bound[job]
                need(inputs.references(by,by[sid]) and len(inputs.planned(by))==2
                     and all(bound.get(k)==[k] for k in inputs.SCENE)
                     and all(bound.get(k)==[i] for k,i in zip(inputs.PLAN,inputs.planned(by),strict=True)),
                     'incomplete scene and plan evidence for native actor')
                for name,kind in zip(inputs.SCENE,(inputs.SCENE[0],OA.KIND),strict=True):
                    need(name not in rules or rules[name]==dict(many=False,kinds={kind:1}),
                         'conflicting component evidence role')
                    rules[name] = dict(many=False,kinds={kind:1})
                rule = rules[job]
                need(set(inputs.PLAN)<=set(rule['direct']) and not set(inputs.SCENE).intersection(rule['direct']),
                     'different planned character inputs')
                rules[job] = dict(rule,direct=[*rule['direct'],*inputs.SCENE])
        source, = bound['source']
        raw, = outs[source]
        need(not by[source].get('diagnostic') and raw.get('source') and raw['kind']=='data'
             and raw['hash']==scope['source_sha256'], 'unpinned source actor')
        proof = None
        if current_manifest is not None:
            proof = _Evidence(current_manifest,project,scope,work,root,by,outs,selected,guards,bound,targets)

    except (Exception,SystemExit):
        return [fault(k,i,'Current source, exact actor orders or registered raster evidence unavailable.')
                for k,i,_ in targets]

    def edges(sid):
        role = owners[sid]
        rule = rules[role]
        st = by[sid]
        need(not st.get('diagnostic') and st['department']==rule['department']
             and (rule['coordinator'] is None or RUN.coordinator_mode(st)==rule['coordinator']),
             'wrong character producer')
        return _edges(rule,sid,rules,bound,owners,outs,selected,guards)

    faults,seen = [],set()
    # Keep the chapter evidence fault alongside any static input faults.
    if proof is None and work['source_mode']!='typed-text':
        faults.extend(fault(k,i,CHAPTER_REQUIRED) for k,i,_ in targets)
    for key,sid,o in targets:
        try:
            rule = rules[key]
            order = work['actors'][NC.actor_of(key)]
            need(rule['actor']==order['subject']['source_entity'] and dict(rule['kinds'])=={o['kind']:1}
                 and outs[sid]==[o], 'foreign actor role or output')
            parents,protected = edges(sid)
            _declaration(rule,order,by[sid],o,parents,protected,proof is None)
            for name,items in parents.items():
                stem = name.partition('@')[0]
                if stem in ('design-art-jobs','component-art-jobs','assembly-jobs','pose-plan','pose-picture'):
                    edges(items[0][0])
                if stem in ('design-settlement','component-settlement'):
                    settlement = items[0][0]
                    links,_ = edges(settlement)
                    need(all(rows==parents[k] for k,rows in links.items()),'mixed delivery attempts')
                if stem in ('design-return-bytes','component-return-bytes','pose-layer'):
                    (parent,item), = items
                    need(item['draws']==o['draws'],'wrong exact prior raster')
                    if stem!='pose-layer':
                        need(set(selected[parent])==set(selected[sid])-{item['id']},
                             'different return and raw attempt')
            token = key,o['draws']['item']
            need(token not in seen,'duplicate raster job')
            seen.add(token)
            if proof is not None:
                proof.check(rule,order['subject'],o,parents)
        except (Exception,SystemExit):
            faults.append(fault(key,sid,'Wrong native raster actor, order, direct evidence or guard.'))
    if proof is not None:
        try:
            proof.fresh()
        except (Exception,SystemExit):
            return [fault(k,i,'Registered raster evidence changed on replay.') for k,i,_ in targets]
    elif not faults:
        faults.append(dict(code='LIVE_CHARACTER_RASTER_UNPROVEN',role='design-work-orders',
                           detail='Typed actor derivation only. Current job and receipt gates still required.',
                           hold=True))
    return faults

# The ordinary runner can refresh earlier registered inputs under the same
# exact signed graph. Static metadata cannot grant access to those records.
CHAPTER_REQUIRED = 'Current signed chapter identity and reviewed design orders required.'


def needs_replay(report):
    """Recognize only the specific unresolved identity check. Nothing else."""
    return any(r['code']=='LIVE_CHARACTER_RASTER_UNPROVEN' for r in report['holds']) or any(
        r['code']=='FOREIGN_CHARACTER_SCOPE' and r['detail']==CHAPTER_REQUIRED
        for r in report['structural_faults'])


def _roster(project,scope,report):
    """Select only canonical parent stages. Other static faults stop before any replay."""
    pending = report['structural_faults']
    need(needs_replay(report) and scope['character_mode']=='native-generated' and
         all(r['code']=='FOREIGN_CHARACTER_SCOPE' and r['detail']==CHAPTER_REQUIRED for r in pending),
         'only current native character evidence can be replayed')
    by = {s['id']:s for s in project['stages']}
    binding = scope['bindings']
    targets = {(key,sid) for key,stages in binding.items() if '@' in key
               for sid in stages if any(o['kind'] in NC.ART_DRAW_KINDS for o in by[sid].get('makes',[]))}
    need(targets and len(by)==len(project['stages']) and len(targets)==len({s for _,s in targets}),
         'empty, missing or duplicated character raster stage')
    if scope['source_mode']=='chapter-package':
        need(len(pending)==len(targets) and {(r['role'],r['stage']) for r in pending}==targets,
             'different chapter identity proof required')
    else:
        need(scope['source_mode']=='typed-text' and not pending and report['shape_complete'] is True
             and report['contract'] is not None,'incomplete typed character contract')
    expected = {s for _,s in targets}
    need(expected=={sid for sid,st in by.items() if any(o['kind'] in NC.ART_DRAW_KINDS
                                                       for o in st.get('makes',[]))},
         'unbound character raster declaration')
    return expected


def frontier(raw,sraw,scope_sha,project,root,home,policy,routes,grant):
    """Compute the actor-only replay from pinned declarations, never a caller stage list."""
    from studio import media_authority as MA
    need(PC.strict(raw)==project and grant['project_sha256']==PC.sha(raw),
         'stale character replay project')
    scope = PC.scope_data(sraw,scope_sha,raw,project)
    report = PC.examine(raw,sraw,scope_sha,policy=policy,routes=routes,root=root,home=home)
    targets = _roster(project,scope,report)
    by,out,_,anc,selected,guards = PC.project_structure(project,policy,root,home)
    # Include all the actual registered design deliveries, layers and masks.
    # They must already exist. No producer is allowed to repair a stale stage here.
    visited = targets | set().union(*(anc[i] for i in targets))
    need(all(len(scope['bindings'].get(k,[]))==1 and scope['bindings'][k][0] in visited
             for k in (*B.BASE,'source-normalized','reading-comparison')),
         'raster ancestry missing source, plan or design work')
    from studio import character_code_guards as CG
    for i in visited:
        st = by[i]
        need(not st.get('diagnostic'),'draft character replay is forbidden')
        if 'run' in st:
            CG._worker(st)
    covered = {s['id']:s for s in grant['stages']}
    private = [i for i in visited if 'run' in by[i] and RUN.media_stage(by[i])]
    want = MA.roster(project,private,RUN.coordinator_mode,RUN.MEDIA_MODES)
    need(len(covered)==len(grant['stages']) and all(covered.get(s['id'])==s for s in want),
         'private actor proof outside current authorized stages')
    return frozenset(visited)


def require_replayed(report,code,expected):
    """A replay deliberately stops with release blocked. Require exact terminal rows."""
    rows = report['stages']
    need(code==3 and report.get('character_inventory_replay') is True
         and report.get('blank_inventory_replay') is False and report.get('frontier_complete') is True
         and report.get('producer_invoked') is False and 'released' in report and report['released'] is None
         and report['release']['blocked'] is True and report['release']['source_authorised'] is True
         and report['release']['problems']==[] and expected and len(rows)==len(expected)
         and {r['stage'] for r in rows}==set(expected)
         and all(r['state'] in ('CURRENT','REGISTERED') and not r['draft'] and r['attempts']==0
                 and not r['why'] for r in rows),'incomplete or stale current character evidence replay')
