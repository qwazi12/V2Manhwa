"""Inventory existing one-scene C3 declarations after typed_actor_projection.

Only the ordered drawings and their declared package consumers are indexed.
Job hashes, actual coverage, receipts, pixels and independent approvals still
require the current signed typed_component_catalog.checked replay.
"""
from pathlib import Path

from studio import typed_actor_projection as actors, typed_component_catalog as catalog

R,TC,TA = catalog.returns,catalog.TC,catalog.TA
TR,TP,PC,need = R.TR,actors.TP,actors.PC,actors.need
PACKAGE = ('asset-catalog','asset-pack','multiview-link','design-adoption','assembly-jobs')


def _direction(draw,intent):
    """The wordless original lane has no mouth jobs or calibrated prop grips."""
    stem,*fields,view = draw['part'].split(':')
    side = draw['side']
    if stem=='component-foot':
        return fields==[side] and side in ('L','R') and view in ('sole','profile')
    if view not in intent['views']:
        return False
    if stem=='component-body' and len(fields)==1 and fields[0]:
        part = fields[0]
        return (side==TC.CJ.P.side_of(part) and TC.CJ.P.palette_name(part) in TC.CJ.SK.WIDTHS
                and (side=='C')==(part in ('head','neck','torso','pelvis')))
    if stem=='component-hair':
        return not fields and side=='C' and intent['hair']['status']=='present'
    return stem=='component-costume' and len(fields)>=2 and fields[-1]==side and all(fields)


def _groups(graph,work,selection,bound):
    """Rebuild native requests from the selected drawings, never a guessed job set."""
    by,out,_,_,selected,guards = graph
    groups = {k:[] for k in R.STEMS}
    roles = {}
    items = {o['draws']['item'] for _,o in selected[TR.BATCH].values()
             if o['kind']==TA.DD.RAW_KIND}
    for who,(_,ids) in selection.items():
        job = ids['job_set']
        batch = R.batch_id(who,job)
        order = work['actors'][who]
        subject = order['subject']
        intent_id = R.CB._one(bound[TC.ROLE+who])
        need(batch in by and job in selected[batch] and not guards[batch]
             and by[job]['needs'][3]==intent_id and subject['source_entity']==who,
             'missing component batch or mismatched actor intent')
        intent = TC.CJ.validate_intent(PC.strict(TC.DWI._root(by,out,R.TD._home(by),intent_id)))
        need(not intent['props'],'original component grip requires independent calibration')
        draws = []
        for i,(sid,o) in selected[batch].items():
            if o['kind']!=TA.DD.RAW_KIND:
                continue
            d = o.get('draws')
            need(i==sid and not guards[sid] and job in selected[sid]
                 and TA.RUN.design_draws(d) and d['actor']==subject['canonical_entity']
                 and ':' in d['part'] and _direction(d,intent),
                 'wrong component drawing, actor, direction or job')
            draws.append(d)
        units = [d['item'] for d in draws]
        need(units and units==sorted(set(units)) and items.isdisjoint(units)
             and len({d['part'] for d in draws})==len(draws),
             'empty, reused or reordered component drawings')
        items.update(units)
        requests = R.native_groups(work,who,ids,draws)
        for key,stem in R.STEMS.items():
            groups[key].extend(requests[key])
            roles[stem+'@'+who] = [q['id'] for q in requests[key]]
    declared = R._declared(graph,selection)
    need([s for s in by if s in declared]==[q['id'] for group in groups.values() for q in group]
         and TR.next_group(graph,groups,declared)==(None,[]),
         'hidden, missing or changed component return')
    return groups,roles


def _catalog(work,who,graph,bound,roles,package):
    """Replay the native requests and follow their exact consumer in the scene."""
    by,out,_,anc,selected,guards = graph
    def key(stem):
        return stem+'@'+who
    rows = {}
    for stem in ('character-sheet','skeleton','design-recipe','articulation-orders',
                 'component-art-jobs','component-pack','component-raw'):
        name = key(stem)
        ids = roles[name] if name in roles else bound[name]
        rows[name] = [(i,R.CB._one(out[i])) for i in ids]
    units = [item['draws']['item'] for _,item in rows[key('component-raw')]]
    requests = catalog.catalog_orders(work,who,rows,units)
    need(all(q['id'] in by for q in requests),'missing native catalog declaration')
    for stem in catalog.STEMS:
        roles[key(stem)] = [sid for sid,_ in rows[key(stem)]]

    # Bind the same native requests replayed below, never a second producer
    # inferred from output kind. Adoption remains a guard on assembly.
    downstream = TA._adoption_requests(work,who,rows)
    def one(stem):
        return R.CB._one(rows[key(stem)])[0]
    assembly = one('assembly-jobs')
    need([q['id'] for q in downstream]==[one(stem) for stem in PACKAGE]
         and all(q['id'] in by for q in downstream)
         and package['pack']==one('asset-pack') and package['adoption']==one('design-adoption')
         and list(guards[assembly])==[package['adoption']]
         and one('multiview') in selected[assembly] and assembly in anc[package['articulation']],
         'different catalog, adoption or assembly in local scene')
    for stem in PACKAGE:
        need(key(stem) not in roles,'duplicate package role')
        roles[key(stem)] = [one(stem)]
    return requests,downstream


def project(project,audit,home,graph,rules):
    """Return additive role-to-stage lists only. Inputs are the C2 audit outputs."""
    bound = audit['bindings']
    if len(audit.get(TP.FIELD,()))!=1 or R.TD.ROLE not in bound:
        return {}
    row, = audit[TP.FIELD]
    cast = sorted(audit['cast'])
    by,out,edges,_,selected,guards = graph
    local = TP.validate_shape(audit,project)
    need(project['stages']==list(by.values()) and R.TD._home(by)==Path(home).resolve()
         and audit['render_mode']=='ordinary-prop' and sorted(row['actors'])==cast,
         'foreign original scene or actor roster')
    work = TA.CSR._current(audit,project['character_order_scope'])
    need(all(R.TCT.ROLE+who in bound and 'component-settlement@'+who in bound
             for who in cast),'missing actor request or settlement declaration')
    selection = R._selection_for(graph,cast,bound)
    for who,(_,ids) in selection.items():
        R.TCT._job(project,who,by[ids['job_set']])
    _,roles = _groups(graph,work,selection,bound)
    packages = list(selected[row['stages']['actor_binding']])[4:]
    width = len(TP.TL.AB.ROLES)
    need(len(packages)==width*len(cast),'wrong scene package count')
    requests,consumers = [],[]
    for who in cast:
        offset = width*row['actors'].index(who)
        package = dict(zip(TP.TL.AB.ROLES,packages[offset:offset+width],strict=True))
        native,downstream = _catalog(work,who,graph,bound,roles,package)
        requests.extend(native)
        consumers.extend(downstream)
    requests.extend(consumers)
    ordered = [q['id'] for q in requests]
    seen = set(ordered)
    need([sid for sid in by if sid in seen]==ordered
         and TA._extend(project,home,requests)==(project,[]),'changed catalog or package declarations')
    used = local.union(*(set(ids) for ids in bound.values()))
    for name,ids in roles.items():
        rule = rules[name]
        stem,_,who = name.partition('@')
        protected = ('design-adoption@'+who,) if stem=='assembly-jobs' else ()
        expected = [i for k in protected for i in roles[k]]
        need(name not in bound and not rule.optional and rule.mode=='production'
             and rule.guard_direct==protected and ids and (rule.many or len(ids)==1),
             'wrong C3 role, guard or multiplicity')
        actors.DS._bound_role(name,rule,ids,graph,audit)
        for sid in ids:
            st = by[sid]
            need(sid not in used and audit['auxiliary'].count(sid)==1
                 and type(st['retries']) is int and st['retries']==0
                 and len(out[sid])==1 and out[sid][0]['id']==sid
                 and list(selected[sid])==st['inputs'] and list(guards[sid])==st['guard_inputs']==expected
                 and selected[sid].keys().isdisjoint(expected)
                 and edges[sid]==set(st['needs']),'hidden or substituted C3 declaration')
            used.add(sid)
    return roles
