"""Read-only role references for one verified, settled typed cast.

Only checked() resolves production evidence. Nothing enters scope.bindings.
One table owns the shared receipts. Each actor references that table through
its independently replayed slice. A read-only plan intent additionally
requires both signed owner records. No C2 approval is inferred.
"""
from copy import deepcopy
from pathlib import Path

from studio import provider_readiness_stage as RD, provider_terminal_stage as PT
from studio import provider_settlement_stage as PBS, typed_actor_views as V

TR,TD,PC,need = V.TR,V.TD,V.PC,V.need


def _lane():
    """Use the existing shared provider labels through the pack, and no further."""
    return (TD.JOB,TD.ROLE,*RD.roles(TD.ROLE),*TD.POSITIONS,TD.PREFLIGHT,
            'scene-design-authorization','scene-design-started',
            *PT.roles(TD.ROLE),*PBS.roles(TD.ROLE),TR.SOURCE,TR.RAW,TR.BATCH,TR.PACK)


def _role(key,who):
    return key.removeprefix('scene-')+'@'+who


def evidence_ids(report,key):
    """Consumer edges only. Never register these as additional producers."""
    if report is None or key not in report['roles']:
        return set()
    from studio import typed_actor_intent as I
    if key.startswith(I.PREFIX):
        need(report['roles'][key]['evidence']==[], 'a derived intent cannot select a producer')
        return set()
    return set(report['roles'][key]['evidence'])


def _inventory(views,cast,rules,mapped,pins):
    """Index already verified metadata. This helper cannot verify live authority."""
    need(views and sorted(views)==sorted(cast),'exact single-scene cast required')
    lane = _lane()
    evidence,roles = {},{}
    for key in lane:
        ids = mapped.get(key)
        need(ids and (key in (TR.RAW,TR.SOURCE) or len(ids)==1),
             'missing or repeated shared provider evidence '+key)
        for i in ids:
            need(i not in evidence and V.SP.pin_shape(pins.get(i))['id']==i,
                 'repeated or unregistered shared evidence')
            evidence[i] = pins[i]
    need(mapped[TD.JOB]==[TD.JOB] and mapped[TR.BATCH]==[TR.BATCH] and mapped[TR.PACK]==[TR.PACK],
         'substituted cast job, batch or pack')
    source = dict(zip(mapped[TR.RAW],mapped[TR.SOURCE],strict=True))
    used = set()
    for who,view in views.items():
        need(view['format']==V.FORMAT and view['source_entity']==who
             and view['execution_authorized'] is view['provider_authorized'] is view['production_release'] is False
             and view['shared_job_set']==evidence[TD.JOB] and view['batch']==evidence[TR.BATCH]
             and view['shared_pack']==evidence[TR.PACK], 'different actor or shared acquisition')
        raw = [TR.raw_id(j) for j in view['jobs']]
        need(raw and len(set(raw))==len(raw) and used.isdisjoint(raw) and set(raw)<=source.keys()
             and view['raw']==[evidence[i] for i in raw]
             and all(evidence[i]['sha256']==evidence[source[i]]['sha256'] for i in raw),
             'missing, repeated or mismatched actor return')
        used.update(raw)
        slices = {TR.RAW:raw,TR.SOURCE:[source[i] for i in raw]}
        for key in lane:
            role = _role(key,who)
            rule = rules[role]
            ids = slices.get(key,mapped[key])
            need(role not in roles and role not in mapped and rule.id==role and not rule.optional
                 and rule.department==TD.DEPT and rule.mode=='production' and (rule.many or len(ids)==1)
                 and all(rule.kinds==((evidence[i]['kind'],1),) for i in ids),
                 'foreign or already bound design role '+role)
            roles[role] = dict(view=who,evidence=ids)
    need(used==source.keys(),'unclaimed cast return')
    return deepcopy(dict(views=views,roles=roles,evidence=evidence,
                         execution_authorized=False,provider_authorized=False,production_release=False))


def declarations(project,home,scope,rules,graph,mapped):
    """Replay original producers and actor membership without crediting evidence."""
    from studio import department_stage_requests as DS
    need(list(graph[0].values())==project['stages'] and TD._home(graph[0])==Path(home).resolve(),
         'different cast graph or source directory')
    expected,_ = PBS._groups(rules,scope['bindings'],graph,scope)
    need(all(mapped[k]==expected[k] for k in _lane()),'changed provider or return mapping')
    TR._selection(project,graph)
    by,out,_,anc,selected,_ = graph
    seen = set()
    for key in _lane():
        for sid in mapped[key]:
            o, = out[sid]
            stage = by[sid]
            need(sid==o['id'] and (sid==TR.PACK or sid in anc[TR.PACK])
                 and stage['department']==TD.DEPT and not stage.get('diagnostic')
                 and ((key==TD.JOB and 'retries' not in stage)
                      or (type(stage.get('retries')) is int and stage['retries']==0)),
                 'wrong shared evidence producer')
            if key==TR.RAW:
                need(list(selected[sid])[-1] in mapped[TR.SOURCE],
                     'missing selected candidate source')
            elif key not in (TD.JOB,TD.ROLE,TR.SOURCE,TR.BATCH,TR.PACK):
                item, = stage['makes']
                rid, = mapped[TD.ROLE]
                need(item['request_role']==TD.ROLE and item.get('request_id',rid)==rid,
                     'foreign provider request or actor')
            need(sid not in seen,'reused shared evidence')
            seen.add(sid)
    need([list(selected[sid])[-1] for sid in mapped[TR.RAW]]==mapped[TR.SOURCE]
         and [i for i in selected[TR.BATCH] if i in seen and out[i][0]['kind']==TR.DD.RAW_KIND]==mapped[TR.RAW],
         'missing or reordered shared return stages')
    cast = TD._cast(project)
    owners = {}
    for sid in mapped[TR.RAW]:
        src = list(selected[sid])[-1]
        need(out[sid][0]['draws']==out[src][0]['draws'],'different actor or job on selected raw')
    for who,subject in cast.items():
        for stage in scope['bindings']['design-view@'+who]:
            recipe,raw = selected[stage]
            need(recipe in mapped['design-recipe@'+who] and raw in mapped[TR.RAW] and raw not in owners
                 and out[raw][0]['draws']['actor']==subject['subject']['canonical_entity'],
                 'foreign, repeated or unbound character candidate')
            owners[raw] = who
        for key in _lane():
            role = _role(key,who)
            DS._bound_role(role,rules[role],mapped[key],graph,scope)
    need(set(owners)==set(mapped[TR.RAW]),'missing actor view for shared candidate')


def shared_producers(project,scope,rules,graph,mapped):
    """Separate typed provider producers from untyped auxiliary inputs.

    Keep the original declarations in scope for all provider validators.
    Only the live caller may use this index to account for verified evidence.
    """
    from studio import provider_attestation as PA, department_stage_requests as DS
    by,out,_,anc,selected,guards = graph
    bound = scope['bindings']
    reserved = {sid for ids in bound.values() for sid in ids}
    request, = mapped[TD.ROLE]
    producers,tools = {},{}
    expected = (*RD.roles(TD.ROLE),'scene-design-authorization','scene-design-started',
                *PT.roles(TD.ROLE),*PBS.roles(TD.ROLE))
    original,_ = PBS._groups(rules,bound,graph,scope)
    for key in expected:
        sid, = mapped[key]
        o, = out[sid]
        need(original[key]==[sid] and sid not in reserved and sid not in producers
             and scope['auxiliary'].count(sid)==1 and sid in anc[TR.PACK]
             and request in anc[sid] and o['id']==sid and not by[sid].get('diagnostic')
             and by[sid]['makes'][0]['request_role']==TD.ROLE,
             'foreign or repeated cast provider evidence')
        producers[sid] = key
    for kind in PA.KINDS:
        key = TD.PREFIX+kind
        role = 'design-tool-'+kind
        sid, = mapped[key]
        rule = rules[role]
        need(role not in bound and rule.many and not rule.optional and rule.kinds==((kind,1),)
             and bound[key]==[sid] and sid in anc[TR.PACK] and sid not in scope['auxiliary']
             and list(selected[sid])==[request] and not guards[sid]
             and TD.verify_declaration(project,by[sid]),'foreign cast tool observation')
        DS._bound_role(role,rule,[sid],graph,scope)
        tools[role] = dict(request=request,evidence=[sid])
    return producers,tools


def checked(m,project,home,scope,rules):
    """Call from the contract audit after typed_actor_projection.project.

    Only the full approved pack may resolve roles. The observation request's
    earlier packet exception is intentionally unavailable here.
    """
    from manifest import Manifest
    from studio import signer as SG, department_stage_requests as DS
    need(type(m) is Manifest and m.trust==SG.PINNED.resolve() and m.project==project['name']
         and scope['source_mode']=='typed-text' and scope['character_mode']=='native-generated'
         and scope['render_mode']=='ordinary-prop' and scope['audio_mode']=='wordless'
         and scope['rates']==list(PC.RATES) and len(scope.get('local_plans',()))==1,
         'verified current original one-scene scope required')
    graph = TR._graph(project,home)
    by,out,_,anc,selected,_ = graph
    cast = scope['local_plans'][0]['actors']
    need(sorted(cast)==sorted(scope['cast'])==sorted(TD._cast(project))
         and out[TD.STORY][0]['hash']==scope['source_sha256'], 'different scene, source or actor roster')
    mapped,_ = PBS._groups(rules,scope['bindings'],graph,scope)
    views = {}
    role,pending,jobs,pack = TR._live(m,project,graph,actor_views=views)
    need(not role and not pending and pack and views,'whole current cast settlement and pack required')
    declarations(project,home,scope,rules,graph,mapped)
    pins = {sid:TR.CEL.pin(m.d['artifacts'][sid]) for key in _lane() for sid in mapped[key]}
    report = _inventory(views,cast,rules,mapped,pins)
    for key,row in report['roles'].items():
        DS._bound_role(key,rules[key],row['evidence'],graph,scope)
    producers,tools = shared_producers(project,scope,rules,graph,mapped)
    need(producers.keys()<=pins.keys() and not tools.keys() & report['roles'].keys(),
         'unverified producer or duplicate tool role')
    for item in tools.values():
        i, = item['evidence']
        pin = TR.CEL.pin(m.d['artifacts'][i])
        need(pin['id']==i and pin['kind']==out[i][0]['kind'] and i not in pins,
             'wrong attestation pin')
        pins[i] = pin
        report['evidence'][i] = pin
    report['roles'].update(tools)
    report['shared_producers'] = producers
    TR.CEL.approved(None,m,list(pins))
    # _live has already checked the complete settlement and signed actor
    # views, including both independent original branches. Resolve the
    # non-executable source views separately from graph-backed evidence.
    from studio import typed_actor_intent as I
    current = {i:TR.CEL.pin(a) for i,a in m.d['artifacts'].items() if a['kind']!='code'}
    def read(i,kind):
        return V.TA.RI.metadata(m,V.TA.RI.current(m,i,kind))
    did, = [i for i,pin in current.items() if pin['kind']==V.SD.DJ.KIND]
    design = read(did,V.SD.DJ.KIND)
    pair = (TD.SI.MODE,design['roles']['original_intent'])
    need(len(set(pair))==2 and all(TD.OA.authorized(m,i) for i in pair),
         'both current signed original owner records required')
    originals = {i:read(i,TD.OA.KIND) for i in pair}
    intents = I.derive(views,TD._cast(project),read(TD.SAS.WORK,TD.SAS.WORK),design,
                       read(jobs['intent']['id'],'data'),current,originals)
    for key in intents:
        rule = rules[key]
        need(key not in report['roles'] and key not in scope['bindings'] and key not in mapped
             and rule.id==key and rule.department==TD.DEPT and rule.mode=='source'
             and rule.kinds==(('data',1),) and not rule.optional and not rule.many,
             'substituted actor intent or duplicate source binding')
    report['roles'].update(intents)
    need(Manifest(m.path,m.project,trust=SG.PINNED).d==m.d and m.source_ok(),
         'source or cast evidence changed during role replay')
    return report
