"""Native chapter environment return declarations, never executor calls.

Consume only the registered approved environment work and its real signed
partition and delivery records. One plate addresses a shot/native tick shared
by all export rates. Isolated props retain each independent export use.
"""
from collections import defaultdict
from types import SimpleNamespace

from assets import design_dispatch as DD, design_returns as DR
from motion import worker as W
from studio import department_graph as DG, production_contract as CONTRACT, run as RUN
from studio import chapter_frame_requests as FR, chapter_prop_requests as PROP
from studio import department_stage_requests as DS, scene_pipeline_requests as SP
from world import environment_art_jobs as EJ, environment_art_returns as EAR
from world import native_environment_intent as NEI, environment_art_dispatch as ED
from world import environment_art_partition as EP, native_background_coverage as BG

need = CONTRACT.need
JOBS = 'design-art-jobs'
BATCH = 'design-candidate-batch'
PACK = 'design-candidate-pack'
GEO = PROP.ART_INPUTS[:4]


class _Batch:
    """Index exact output identities. A shared input set is not a frame key."""
    def __init__(self,project,home):
        self.project,self.home = project,home
        self.by,self.owners,self.selected,self.guards = FR._graph(project,home)
        self.existing,self.by_inputs = defaultdict(set),defaultdict(set)
        self.outputs,self.children = defaultdict(set),defaultdict(set)
        self.pending,self.used = [],set()
        for i,(sid,o) in self.owners.items():
            self.existing[o['kind'],o['path']].add(i)
            self.by_inputs[o['kind'],tuple(self.selected[sid])].add(i)
            self.outputs[sid].add(i)
            for parent in (*self.selected[sid],*self.guards[sid]):
                self.children[parent].add(i)

    def no_extras(self,kinds,anchors):
        for parent in anchors:
            for i in self.children[parent]-self.used:
                need(self.owners[i][1]['kind'] not in kinds,
                     'unmatched existing local environment declaration '+i)

    def add(self,mode,inputs,**params):
        need(inputs and len(inputs)==len(set(inputs)),'duplicate or missing environment predecessor')
        proofs = []
        if mode==NEI.REQUEST:
            from studio import provider_tool_inputs as PTI
            need(len(inputs)==1+len(NEI.TOOL),'exact environment tools required')
            for i,(kind,role) in zip(inputs[1:],PTI.environment_roles().items()):
                sid,tool = self.owners[i]
                need(sid==PTI.ROOTS[role] and tool.get('source') and tool['kind']==kind,
                     'wrong environment tool source '+role)
                proofs.append(self.add(PTI.V.MODE,[i],role=role))
        deps = list(dict.fromkeys(self.owners[i][0] for i in [*inputs,*proofs]))
        need(set(inputs+proofs)=={i for s in deps for i in self.outputs[s]},
             'unselected environment sibling or aliased stage')
        sid = 'env-'+CONTRACT.digest([mode,inputs,params])[:38]
        args = dict(params,output_id=sid)
        worker,dept,(o,) = DG.declaration(mode,sid,args)
        hits = set(self.existing[o['kind'],o['path']])
        if mode in (NEI.REQUEST,JOBS,BATCH,PACK,EAR.CATALOG,BG.PLAN,BG.OBS,RUN.PROVIDER_TOOL_MODE):
            hits.update(self.by_inputs[o['kind'],tuple(inputs)])
        need(len(hits)<=1,'ambiguous existing environment declaration '+mode)
        if hits:
            i, = hits
            old = self.owners[i][0]
            st = self.by[old]
            want = DG.declaration(mode,old,dict(params,output_id=i))[2]
            expected = dict(id=old,department=dept,needs=deps,inputs=inputs,guard_inputs=sorted(proofs),
                            run=['{py}',worker,mode],makes=want,retries=0)
            need((sid==i or sid not in self.owners) and (old==sid or sid not in self.by)
                 and st==expected and RUN.coordinator_mode(st)==mode and set(self.guards[old])==set(proofs),
                 'stale or foreign existing environment declaration '+mode)
        else:
            need(sid not in self.by and sid not in self.owners,'environment output collision')
            i = sid
            self.pending.append(dict(id=sid,mode=mode,needs=deps,inputs=inputs,params=args))
            self.owners[i] = (sid,o)
            self.outputs[sid].add(i)
        need(i not in self.used,'repeated environment resource')
        self.used.add(i)
        return i

    def finish(self):
        if not self.pending:return self.project
        return DG.extend(self.project,self.pending,self.home)['project']


def _scope(scene,work):
    """Require the whole local clock even for repeated static camera guides."""
    clocks = FR.clocks(scene)
    roster = NEI.work_roster(work)
    need(work['version']==EJ.RULES and work['production_release'] is False
         and work['rates']==list(clocks),'foreign environment work profile')
    by = {j['id']:j for j in work['jobs']}
    plates,props = {},[]
    expected = {(r,c['n']):(c['shot'],c['i']) for r,rows in clocks.items() for c in rows}
    seen = set()
    for j in by.values():
        need(j['uses'],'empty environment use roster')
        for u in j['uses']:
            EAR.declaration(EAR.PLATE if j['scope']['role']=='background' else EAR.PROP,
                            j['id'],j['id'],u)
            key = (u['rate'],u['frame'])
            tick = (u['shot'],u['i'])
            need(expected.get(key)==tick,'foreign environment frame, rate, shot or tick')
            if j['scope']['role']=='prop':
                props.append((j['id'],u))
                continue
            need(key not in seen,'duplicate background export use')
            seen.add(key)
            old = plates.get(tick)
            need(not old or old[0]==j['id'],'ambiguous background view at shared native tick')
            if not old or int(u['rate'])<int(old[1]['rate']):
                plates[tick] = (j['id'],u)
    need(seen==set(expected) and work['uses_n']==len(seen)+len(props),
         'missing background export use or wrong source count')
    if scene['props']:
        PROP._roster(scene,clocks,work)
    else:
        need(not props and work['prop_role_roster']==[],'foreign prop in background-only scene')
    return roster,by,[plates[k] for k in sorted(plates,key=lambda v:v[1])],props


def _parts(batch,wi,req,wp,work,partitions):
    """One exact candidate job set per independently approved partition."""
    by = EP.work_shape(work)
    done,parts = set(),[]
    for part,items in sorted(partitions.items()):
        need(items and items==sorted(set(items)) and NEI.partition_id(wp,items)==part and
             set(items)<=set(by) and not done.intersection(items),'foreign or repeated environment partition')
        done.update(items)
        intent = batch.add(NEI.INTENT,[req],partition=part)
        refs = sorted({r['id'] for i in items for r in by[i]['scope']['source_refs']})
        jobs = batch.add(JOBS,[wi,intent,*refs],scoped=True)
        parts.append((part,items,intent,jobs))
    need(done==set(by),'incomplete environment work partition')
    batch.no_extras({NEI.REQUEST,NEI.INTENT,DD.JOB_KIND},{wi,req})
    return parts


def _pack(jobs,pack,ji,pi,pins,graph):
    """Replay the pure candidate roster validator against exact live edges."""
    by,owners,selected,guards = graph
    def parents(i,mode):
        sid,o = owners[i]
        need(RUN.coordinator_mode(by[sid])==mode and not guards[sid] and
             SP.exact_pin(pins,SP.pin_shape(pins[i],o['kind']))==i,
             'foreign or guarded environment return '+mode)
        return set(selected[sid])
    entries = {j['id']:j for j in jobs['jobs']}
    groups = defaultdict(list)
    for row in pack['items']:
        b = SP.exact_pin(pins,SP.pin_shape(row['batch'],DD.RETURN_KIND))
        r = SP.exact_pin(pins,SP.pin_shape(row['raw'],DD.RAW_KIND))
        job = entries[row['job']]
        need(ji in parents(r,DD.RAW_KIND) and
             by[owners[r][0]]['makes']==[DR.declaration(job,r)],
             'wrong environment raw job or drawing identity')
        groups[b].append((job,pins[r],row['measurement']))
    need(parents(pi,PACK)=={ji,*groups},'wrong selected candidate batches')
    batches = []
    for b,rows in groups.items():
        ids = parents(b,BATCH)
        raw = {i for i in ids if owners[i][1]['kind']==DD.RAW_KIND}
        need(ji in ids and raw=={p['id'] for _,p,_ in rows},'wrong selected raw candidate roster')
        batches.append((pins[b],rows))
    need(pack==DR.complete_document(pins[ji],jobs,batches),'changed environment candidate pack')
    return {j['work_job']:(ji,pi,row['raw']['id'],j) for row in pack['items']
            for j in [entries[row['job']]]}


def _returns(batch,z,scope,deliveries):
    """Bind reviewed design candidates to the existing EAR and BG workers."""
    _,work,plates,props = scope
    need(set(deliveries)==set(work),'missing or foreign returned environment job')
    geo = [z[key] for key in GEO]
    wi = z['environment_art_work']
    obs = {}
    for key,(ji,pi,raw,j) in sorted(deliveries.items()):
        need(j['work_job']==key and j['guide']==work[key]['scope'] and
             j['uses']==work[key]['uses'],'changed environment guide or use')
        obs[key] = batch.add(EAR.OBS,[ji,pi,raw,wi],job=j['id'])
    def materialize(mode,key,use):
        _,_,raw,j = deliveries[key]
        refs = [r['id'] for r in j['guide']['source_refs']]
        return batch.add(mode,[obs[key],raw,*geo,*refs],job=j['id'],use=use)
    background = [materialize(EAR.PLATE,k,u) for k,u in plates]
    isolated = [materialize(EAR.PROP,k,u) for k,u in props]
    catalog = batch.add(EAR.CATALOG,[*geo,*background])
    inputs = [*geo,catalog,wi]
    requests = batch.add(BG.PLAN,inputs)
    observation = batch.add(BG.OBS,[*inputs,requests])
    batch.no_extras({EAR.OBS,'plate',EAR.PROP_KIND,'background-plate-catalog',
                     'background-requests','background-observation'},{wi,*geo,*obs.values()})
    need(z.get('background_observation',observation)==observation,
         'chapter already has a different background observation')
    return dict(environment_observations=list(obs.values()),background_plates=background,
                environment_props=isolated,background_catalog=catalog,
                background_requests=requests,background_observation=observation)


def _settled(m,project,graph,pins,ji,jobs,envelope):
    """Only real completed deliveries can name return-byte declarations."""
    _,owners,selected,guards = graph
    def children(kind,ids):
        return sorted(i for i,(sid,o) in owners.items() if o['kind']==kind and
                      ids.intersection(set(selected[sid])|set(guards[sid])))
    auth = set(children(DR.EVIDENCE['authorization'],{ji}))
    settlements = children(DR.EVIDENCE['settlement_attestation'],auth)
    if not settlements:raise SP.Missing('completed independently settled design returns required')
    from studio import art_terminal_verifier as AT
    FR._authorized(m,project,graph,pins,[ji,*settlements],[],envelope)
    records = m.d['artifacts']
    attempts,claimed = {},set()
    c = SimpleNamespace(root=DG.ROOT,project=project)
    for si in settlements:
        sid = owners[si][0]
        ai, = auth.intersection(selected[sid])
        receipt = AT.read(m.file(si))
        a = AT.read(m.file(ai))
        AT.auth_current(m,a,ai)
        attempt = a['reservation']['attempt_id']
        need(attempt not in attempts and receipt['attempt_id']==attempt and a['job_set']==pins[ji]
             and receipt['project']==m.project and receipt['authorization_sha256']==a['authorization_sha256'],
             'foreign or repeated design settlement')
        ids = dict(job_set=ji,authorization=ai,settlement_attestation=si)
        for label in ('terminal_evidence','terminal_attestation','charge_evidence'):
            ids[label] = SP.exact_pin(pins,SP.pin_shape(receipt[label],DR.EVIDENCE[label]))
        need(not guards[sid] and set(selected[sid])==set(ids.values())-{ji,si} and
             ji in selected[owners[ai][0]],'foreign or guarded design settlement')
        # Reuse the real independent verifier, including the immutable
        # settlement journal. Never open any returned artwork here.
        live,_,_ = AT.design_delivery_context(m,a,ids)
        need(live.d==m.d,'design delivery changed during verification')
        inputs = [ids[k] for k in DR.EVIDENCE]
        rec = {i:(m.file(i),records[i]) for i in inputs}
        need(a['jobs'] and not claimed.intersection(a['jobs']),'empty or overlapping terminal return')
        DR.original_scope(m,c,rec,inputs,[],a['jobs'][0])
        term = AT.read(m.file(ids['terminal_evidence']))
        charge = AT.read(m.file(ids['charge_evidence']))
        draws = []
        for row in term['files']:
            j = DR.job_for(jobs,row['job'])
            raw = dict(kind=DD.RAW_KIND,draft=False,draws=DR.draws(j),sha256=row['sha256'])
            need(W.ishex(row['sha256']) and row['job'] not in claimed and
                 DR.byte_binding(raw,j,a,term,charge,row['bytes'])==row,'wrong actual design delivery')
            claimed.add(row['job'])
            draws.append(raw['draws'])
        attempts[attempt] = (inputs,draws)
    need(claimed=={j['id'] for j in jobs['jobs']},'incomplete independently settled artwork')
    return [attempts[k] for k in sorted(attempts)]


def _transport(batch,ji,attempts):
    batches = []
    for inputs,draws in attempts:
        need(draws and inputs[0]==ji and [batch.owners[i][1]['kind'] for i in inputs]
             ==list(DR.EVIDENCE.values()),'incomplete or wrong design delivery roles')
        raws = []
        for drawing in draws:
            src = batch.add(DR.SOURCE_KIND,inputs,draws=drawing)
            raws.append(batch.add(DD.RAW_KIND,[*inputs,src],draws=drawing))
        batches.append(batch.add(BATCH,[*inputs,*raws],scoped=True))
    need(batches,'missing design delivery')
    pi = batch.add(PACK,[ji,*batches],scoped=True)
    batch.no_extras({DR.SOURCE_KIND,DD.RAW_KIND,DD.RETURN_KIND,DR.PACK_KIND},{ji})
    return pi


def _consent(m,req,ref,wp,roster,tools):
    from studio.reader_attestation import principal_identity
    need(req['format']==NEI.REQUEST+'-1' and req['work_order']==wp and req['jobs']==roster
         and req['tools']==tools and req['source_grant']==NEI.NLA.grant(m) and
         req['provider_authorized'] is False and req['production_release'] is False,
         'foreign environment intent request')
    a = m.d['artifacts'][ref['id']]
    owner = NEI.signed(m,a,NEI.OWNER,NEI.OWNER_RULE,'owner')
    review = NEI.signed(m,a,NEI.REVIEW,NEI.REVIEW_RULE,'reviewer')
    packet = owner['evidence'][0]['packet']
    need(owner['evidence']==NEI.owner_evidence(packet) and review['evidence']==NEI.reviewer_evidence(packet)
         and owner['by']==packet['author'] and owner['key_id']!=review['key_id'] and
         principal_identity(owner['by'])!=principal_identity(review['by']),
         'environment partition needs independent owner and reviewer signatures')
    return NEI.partitions(packet,req,ref),dict(owner_event=owner['event'],
            reviewer_event=review['event'],packet_sha256=W.sha(W.canon(packet)))


def _registered_scene(batch,m,project,graph,z,scene,pins,envelope,unique_source,*,defer_transport=False):
    """Check every approved partition before typed provider procurement.

    Procurement cannot create returns. A subsequent full replay must still
    check every settlement, delivery and review before returning scene roles.
    """
    need(type(defer_transport) is bool,'invalid environment transport mode')
    by,owners,selected,guards = graph
    def packet(i,kind,mode):
        if i not in pins:
            raise SP.Missing('current approved '+kind+' required')
        sid,o = owners[i]
        need(o['kind']==kind and RUN.coordinator_mode(by[sid])==mode,'wrong current '+kind+' producer')
        # Receipt replay and metadata access require all private ancestors
        # to be covered in the current independent grant first.
        private = mode in RUN.MEDIA_MODES
        docs = FR._authorized(m,project,graph,pins,[i],[sid] if private else [],envelope)
        if private:return docs[0]
        e,d = envelope(i,kind,mode)
        ref,doc = SP.document(e,kind,pins)
        need(ref==pins[i] and doc==d,'foreign current environment envelope')
        return doc

    wi = z['environment_art_work']
    work = packet(wi,EJ.KIND,EJ.KIND)
    sid = owners[wi][0]
    geometry = [z[k] for k in PROP.ART_INPUTS]
    need(list(selected[sid])==geometry and not guards[sid] and
         work['inputs']=={owners[i][1]['kind']:pins[i] for i in geometry},
         'wrong local environment layout, scene or state track')
    scope = _scope(scene,work)
    ancestors = m._upstream(wi)
    for row in scope[0]:
        for ref in row['source_refs']:
            need(SP.exact_pin(pins,ref) in ancestors,'guard-only or foreign environment source')
    tools = {k:unique_source(k) for k in NEI.TOOL}
    for k,t in tools.items():
        need(t is not None,'one exact authorized environment tool required '+k)
        i = SP.exact_pin(pins,SP.pin_shape(t,k))
        need(owners[i][1].get('source') and owners[i][1]['hash']==t['sha256'],
             'foreign environment tool root')
    ri = batch.add(NEI.REQUEST,[wi,*(p['id'] for p in tools.values())])
    batch.no_extras({NEI.REQUEST},{wi})
    req = packet(ri,NEI.REQUEST,NEI.REQUEST)
    partitions,consent = _consent(m,req,pins[ri],pins[wi],scope[0],tools)
    parts = _parts(batch,wi,ri,pins[wi],work,partitions)
    deliveries = {}
    missing = []
    for part,items,ii,ji in parts:
        try:
            intent = packet(ii,NEI.INTENT,NEI.INTENT)
            jobs = packet(ji,DD.JOB_KIND,JOBS)
            need(intent['format']==NEI.INTENT+'-2' and intent['tools']==tools and
                 intent['source_grant']==req['source_grant'] and
                 all(intent[k]==v for k,v in consent.items()) and
                 intent['provider_authorized'] is False and intent['production_release'] is False and
                 intent['partition']==part and intent['work_order']==pins[wi] and
                 intent['request']==pins[ri] and intent['intent']['work_jobs']==items and
                 intent['intent']['model']==req['model'] and
                 jobs==ED.recipe(work,pins[wi],intent['intent'],pins[ii],jobs['references']),
                 'foreign design candidate jobs or partition')
            EP.rows(work,jobs['jobs'])
            if defer_transport:
                batch.no_extras({DR.SOURCE_KIND,DD.RAW_KIND,DD.RETURN_KIND,DR.PACK_KIND},{ji})
                continue
            attempts = _settled(m,project,graph,pins,ji,jobs,envelope)
            pi = _transport(batch,ji,attempts)
            pack = packet(pi,DR.PACK_KIND,PACK)
            actual = _pack(jobs,pack,ji,pi,pins,graph)
            records = m.d['artifacts']
            reviewed,_ = EAR.signed_packet(m,{i:(m.file(i),records[i]) for i in (pi,ji)},
                                           pi,ji,{j['id']:j for j in jobs['jobs']})
            need(not set(actual).intersection(deliveries) and all(
                 reviewed[j['id']]['raw']==pins[raw] for _,_,raw,j in actual.values()),
                 'duplicate partition or mismatched independently observed artwork')
            deliveries.update(actual)
        except SP.Missing as error:
            missing.append(str(error))
    if missing:raise SP.Missing(', '.join(sorted(set(missing))))
    if defer_transport:
        need(parts and not deliveries and not batch.pending,'complete environment jobs required')
        return None
    return _returns(batch,z,scope,deliveries)


def registered(m,project,continuation,home,pins,envelope,unique_source):
    """Called only during the signed chapter discovery, before prop setup."""
    from studio import media_authority as MA
    need(continuation['can_execute'] is False and continuation['production_release'] is False,
         'static chapter continuation required')
    prod = continuation.get('production_profile')
    if not prod or prod['character_mode']=='supplied' or prod['environment_mode']!='native-generated':
        return continuation
    profile = dict(prod,source_mode='chapter-package',rates=CONTRACT.rates_of(project))
    graph = FR._graph(project,home)
    doc = continuation['project']
    scenes,holds,pending,reports = [],[],[],{}
    for old in continuation['scenes']:
        z = dict(old)
        scenes.append(z)
        key = z['scene']
        need(key not in reports,'duplicate environment scene')
        report = reports[key] = dict(status='HELD',production_release=False)
        try:
            scene = continuation['department_orders'][key]
            need(scene['scene']==key and z.get('environment_art_work'),
                 'local environment art order and background layout required')
            DS.contract(scene,profile)
            batch = _Batch(doc,home)
            try:
                roles = _registered_scene(batch,m,project,graph,z,scene,pins,envelope,unique_source)
            except SP.Missing as error:
                # Keep independently ready declarations up to the first
                # unavailable real input. A malformed record never commits a batch.
                report['reason'] = str(error)[:200]
                roles = {}
            if roles:
                required = [roles['background_observation'],*roles['environment_props']]
                if all(i in pins for i in required):
                    FR._authorized(m,project,graph,pins,required,[],envelope)
                else:
                    report['reason'] = ('owner-approved plates, props and current all-rate '
                                        'background observation required')
            doc = batch.finish()
            pending.extend(batch.pending)
            report['declaration_count'] = len(batch.pending)
            report['reused'] = len(batch.used) - len(batch.pending)
            if roles:
                z.update(roles)
                report.update(status='DECLARED_NOT_APPROVED',roles=roles)
        except (ValueError,TypeError,KeyError,IndexError,AttributeError,OSError,MA.Refused) as error:
            report['reason'] = str(error)[:200]
        if 'reason' in report:
            holds.append(dict(scope=key,reason='environment returns held: '+report['reason']))
    return dict(continuation,project=doc,scenes=scenes,requests=continuation['requests']+pending,
                holds=continuation['holds']+holds,environment_return_setup=reports)
