"""Questions only, for the one-scene stop before original continuity authoring.

No candidate author bytes, signatures, defaults, decisions or declarations.
Only an active signed preview may project registered records for display.
"""
from fractions import Fraction

from motion import stage as ST, worker as W
from plan import continuity_obligations as CO, schema
from studio import production_contract as PC
from world import continuity_record as CR, plan_world as PW

need = PC.need
FORMAT = 'typed-continuity-questions-1'
ROLES = ('plan','stage','ledger')


def _report(raw,pins):
    """Pure data projection. Neither caller-provided bytes nor this report confer authority."""
    need(set(raw)==set(pins)==set(ROLES) and all(PC.hash_ok(v) for v in pins.values()),
         'exact local continuity inputs required')
    plan,stage,ledger = (PW.pin(raw[k],pins[k],k) for k in ROLES)
    need(CO.verify(plan,raw['ledger']) and stage['format']==ST.FORMAT
         and stage['source']['plan_sha256']==plan['plan_sha256'],'foreign continuity stage')
    clock = ST.clock(stage)
    ratio = Fraction(clock.hz)/Fraction(*plan['timing']['hz'])
    need(ratio.denominator==1 and plan['timing']['frames']*ratio==clock.terminal_i,
         'foreign source/native interval')
    per = int(ratio)
    actors,props,objects = (set(PW.roster(stage[k],k)) for k in ('people','things','objects'))
    need(actors and actors==set(ledger['actors']) and props==set(ledger['props'])
         and len(actors|props|objects)==len(actors)+len(props)+len(objects),
         'missing, repeated or foreign continuity subject')
    view = schema.View(plan)
    terminal = view.state_at(view.N)
    scope = PC.digest([FORMAT,pins])
    def key(category,who):
        return PC.digest([scope,category,who])

    def actor_span(state,ticks,actions,*,last=False):
        # Preserve gaps, concurrent activities and a separate terminal sample.
        fields = []
        if state['present']:
            fields.extend(('source','condition','breathing'))
            if state['attention'] is None:
                fields.append('fallback_attention')
            if not actions:
                fields.extend(('idle_intent','still_reason'))
            candidates = [a for a in actions if a['verb'] not in ('wait','breathe')] or actions
            if len(candidates)>1:
                fields.append('independent_native_channel_compatibility')
        return dict(category='terminal' if last else 'interval',ticks=ticks,
                    lifecycle='present' if state['present'] else 'absent',
                    activity_count=len(actions),missing=fields)

    def prop_span(state,ticks,*,last=False):
        fields = ['actor','joint','offset_world_m'] if state['held_by'] is not None else []
        return dict(category='terminal' if last else 'interval',ticks=ticks,missing=fields)

    people,things,subjects = [],[],[]
    for who in sorted(actors):
        spans = []
        for seg in ledger['actors'][who]:
            a,b = seg['f']
            span = actor_span(seg['state'],(b-a)*per,seg['activity'])
            span['source_obligation_count'] = len(seg['obligations'])
            target = seg['state']['attention']
            if seg['present'] and (seg['attention_authority'].startswith('DEPARTED')
                                   or target is not None and target not in actors|props):
                span['missing'].append('source_attention_resolution')
            spans.append(span)
        active = [a for a in plan['actions'] if a['actor']==who and view.T[a['id']]['f'][1]==view.N]
        last = actor_span(terminal['people'][who],1,active,last=True)
        target = terminal['people'][who]['attention']
        if (terminal['people'][who]['present'] and target is not None and target not in props
                and (target not in actors or not terminal['people'][target]['present'])):
            last['missing'].append('source_attention_resolution')
        people.append(dict(subject=key('actor',who),intervals=[*spans,last]))
    for who in sorted(props):
        spans = [prop_span(seg['state'],(seg['f'][1]-seg['f'][0])*per)
                 for seg in ledger['props'][who]]
        spans.append(prop_span(terminal['things'][who],1,last=True))
        things.append(dict(subject=key('prop',who),missing=['source','max_speed_mps','attachments'],
                           intervals=spans))
    for category,roster in (('actor',actors),('prop',props),('object',objects)):
        for who in sorted(roster):
            subjects.append(dict(category=category,subject=key(category,who),
                                 missing=['source','effects'],if_empty=['none_reason']))
    # A missing wind declaration never means calm, nor does an empty material
    # inventory establish absence. Leave every AIR choice and proof open.
    air = dict(missing=['source','scope','entities','coverage','gravity_mps2','field'],
               subjects=subjects,per_effect=['source','source_sha256','kind','mode','anchor','material_source'],
               field_binding='exact_stage_field' if stage.get('wind') is not None else 'unresolved')
    if stage.get('wind') is None and any(a['actor']=='world' and a['verb'] in ('gust','calm')
                                         for a in plan['actions']):
        air['missing'].append('native_stage_field')
    counts = {k:len(ledger[k]) for k in ('source_holds','reactions','explicit_causal_reactions',
                                         'population','group_actions')}
    return dict(format=FORMAT,status='HELD',missing='continuity-author-source',
                scope_sha256=scope,sha256=dict(pins),native_samples=clock.terminal_i+1,
                actors=people,props=things,air=air,source_counts=counts,
                execution_authorized=False,production_ready=False,release_authorized=False)


def pending(m,project,home,graph,scope,orders,result):
    """Attach only to a current, already-held preview. Never replace a missing root."""
    from studio import media_authority as MA, typed_preview_acceptance as A
    from studio import typed_plan_bindings as TP, typed_wind_requests as TW
    from world import source_proof as SP
    from finish import production_cel_worker as CW, production_cels as CEL

    MA.active(A.MODE)
    _,target = A.D._target(project)
    grant = MA.require(m,project,A.MODE,target)
    need(m.source_ok() and scope['project_sha256']==PC.digest(project)
         and len(orders['scenes'])==len(scope[TP.FIELD])==1
         and graph==PC.project_structure(project,TP.RUN.PL.POLICY,PC.ROOT,home),
         'current original one-scene preview required')
    doc,requests,holds = result
    roots = TW.roots(graph,home)
    if requests or not holds or TW.RAW in roots:
        return None
    need(doc==project and TW.batch(project,home,graph,scope,orders)==result,
         'different current world stop')
    row, = scope[TP.FIELD]
    # A design ledger may precede this local plan. It cannot fill this slot.
    if not any(o['kind']==CR.APPROVED_LEDGER and row['plan'] in graph[4][sid]
               for sid,group in graph[1].items() for o in group):
        return None
    steps,waiting,_ = TW._plan(graph,[row],roots)
    ledger, = [q for q in steps if q['mode']==CR.APPROVED_LEDGER]
    ids = [row['plan'],row['stage'],ledger['id']]
    need(waiting==holds and all(q['id'] in graph[0] for q in steps)
         and ledger['id'] in scope['auxiliary'] and ledger['inputs'][0]==row['plan'],
         'wrong local ledger or incomplete world declarations')
    SP.require_local_scope(m,project,ids)
    TP.verify_scope(project,scope,home,graph,manifest=m)
    TP.TS._current(m,project,graph,ids)
    live,c,rec = CW.selected_tree(m,PC.ROOT,project,ids,[])
    record = rec[ids[2]][1]
    need(CEL.noncode(record,rec)==ledger['inputs'] and ids[0] in CEL.noncode(rec[ids[1]][1],rec),
         'different registered ledger or stage ancestry')
    expected = CR.approved_ledger(live,c,rec,CEL.selected(record),CEL.guarded(record))
    raw = {k:W.regular(rec[i][0],k,capture=True)[1] for k,i in zip(ROLES,ids,strict=True)}
    pins = {k:rec[i][1]['sha256'] for k,i in zip(ROLES,ids,strict=True)}
    need(raw['ledger']==expected,'changed registered source obligations')
    report = _report(raw,pins)
    fresh = CW.snapshot_same(live,c,rec,ids,[])
    MA.active(A.MODE)
    need(fresh.d==live.d==m.d and MA.require(fresh,project,A.MODE,target)==grant
         and row['native_range']==[0,report['native_samples']-1],
         'changed grant, local clock or continuity records')
    return report
