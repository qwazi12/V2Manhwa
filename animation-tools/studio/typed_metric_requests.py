"""Declare the private source-first actor, intrinsic and local metric workers.

Static continuation only. Never open an asset, grant a read, sign a choice,
or treat a candidate or a declaration as an approved runtime result.
"""
from copy import deepcopy
from pathlib import Path

from assets import scene_actor_intrinsic as A, scene_design_intent_worker as SI
from series import scene_asset_source as SAS
from studio import department_graph as DG, production_contract as PC, run as RUN
from studio import reader_commit_reveal as RC, reader_work_orders as RO, scene_pipeline_requests as SP
from studio.native_character_contract import pose_slots
from world import scene_prop_intrinsic as P

FIELDS = {'source_authority', 'source_work', 'owner_intent', 'adoptions'}
MODES = (A.MODE, SP.I.MODE, SP.M.MODE)
need = SP.need


def decode_inputs(q, decode):
    """Additional input shape for the same pinned continue-scene envelope."""
    d, pins = q['inputs'], q['current_pins']
    need(set(d) == FIELDS and type(d['adoptions']) is list, 'exact typed actor input documents required')
    packet = {k:decode(d[k]) for k in FIELDS - {'adoptions'}}
    packet['adoptions'] = [decode(x) for x in d['adoptions']]
    for role, kind in (('source_authority', SAS.SOURCE), ('source_work', SAS.WORK)):
        _, value = SP.document(packet[role], kind, pins)
        need(value['source_event'] == q['source_event'], 'current typed source grant event changed')
    return packet, pins


def continuation(project, home, inputs, current_pins, *, root=SP.ROOT):
    """Discover the entire cast from one frozen source work roster, never stage IDs."""
    from studio.chapter_pipeline_requests import _reuse_lookup
    need(project.get('source', {}).get('origin') == SAS.OS.ORIGIN
         and type(inputs) is dict and set(inputs) == FIELDS and type(inputs['adoptions']) is list
         and type(current_pins) is dict and all(k == SP.pin_shape(p)['id'] for k,p in current_pins.items()),
         'original typed scene source, exact metadata envelopes and current pin roster required')
    home, root = Path(home).resolve(), Path(root).resolve()
    by, out, _, _, selected, guards = PC.project_structure(project, RUN.PL.POLICY, root, home)
    owners = {o['id']:(sid, o) for sid, outputs in out.items() for o in outputs}
    reuse = _reuse_lookup(project, home, root, selected, guards)
    requests = []

    def pinned(i, kind, mode=None, guard=()):
        if i not in owners or i not in current_pins:
            raise SP.Missing('missing current typed prerequisite '+i)
        sid, o = owners[i]
        p = SP.pin_shape(current_pins[i], kind)
        need(o['kind'] == kind and not by[sid].get('diagnostic') and set(guards[sid]) == set(guard),
             'wrong typed role, draft or unexpected guard '+i)
        if mode is None:
            need(o.get('source') and o.get('hash') == p['sha256'], 'foreign current source '+i)
        else:
            need(len(out[sid]) == 1 and RUN.coordinator_mode(by[sid]) == mode, 'wrong typed producer '+i)
        return list(selected[sid])

    def child(ids, kind):
        hits = [i for i in ids if owners[i][1]['kind']==kind]
        need(len(hits)==1, 'one exact selected '+kind+' required')
        return hits[0]

    def unique(kind, parents):
        hits = [i for i,(s,o) in owners.items() if o['kind']==kind and set(parents)<=set(selected[s])]
        if not hits:
            raise SP.Missing('missing current '+kind+' for exact selected source')
        need(len(hits)==1, 'ambiguous current '+kind)
        return hits[0]

    def add(mode, ids):
        sid = 'tm-' + PC.digest([project['name'], mode, ids])[:24]
        deps = [owners[i][0] for i in ids]
        need(len(deps)==len(set(deps)) and set(ids)=={o['id'] for s in deps for o in out[s]},
             'extra selected or guard-only typed input')
        request = dict(id=sid, mode=mode, needs=deps, inputs=ids, params=dict(output_id=sid))
        worker, _, makes = DG.declaration(mode, sid, request['params'])
        existing = reuse(request, worker, makes[0], [])
        actual = [s for s in by if any(o['kind']==mode for o in out[s])]
        if existing:
            need(actual == [existing['id']], 'duplicate typed intrinsic declaration')
            return existing['makes'][0]['id']
        need(not actual and sid not in by and sid not in owners, 'foreign typed intrinsic declaration')
        requests.append(request)
        out[sid], owners[sid] = makes, (sid, makes[0])
        return sid

    def package(env):
        p, doc = SP.document(env, A.DA.ADOPT_KIND, current_pins)
        who = doc['canonical_entity']
        need(who in expected and who not in packages, 'foreign or repeated adopted character')
        actor = expected[who]
        need(doc['format']==A.DA.ADOPT and doc['authority']=='LINK_ONLY_EXISTING_CURRENT_APPROVED_C2_C3_ASSETS'
             and doc['actor']==jobs[actor]['subject']['asset_actor'] and doc['state']==authors[actor]['state']
             and all(doc[k] is False for k in ('renderer_multiview_verified','provider_authorized','production_release')),
             'foreign source actor state or adoption authority')
        adoption = p['id']
        recipe, sheet, rig, pack, link = [SP.exact_pin(current_pins,doc[k]) for k in
                                        ('recipe','sheet','skeleton','asset_pack','multiview_pack')]
        need(set(pinned(adoption,A.DA.ADOPT_KIND,A.DA.ADOPT_KIND)) == {recipe,sheet,rig,pack,link},
             'changed adoption ancestry')
        design = pinned(recipe,A.DA.RECIPE_KIND,A.DA.RECIPE_KIND)
        dispatch = child(design,A.DD.JOB_KIND)
        need({authority,raw,intent} <= set(design)
             and {wi,raw,intent} <= set(pinned(dispatch,A.DD.JOB_KIND,'design-art-jobs'))
             and recipe in pinned(sheet,'character-sheet','c2-sheet-approved')
             and pinned(rig,'skeleton','canonical-skeleton') == [sheet],
             'wrong actor recipe, scene design work, sheet or rig')
        parts = pinned(pack,'asset-pack','canonical-asset-pack')
        catalog = child(parts,'asset-catalog')
        linked = pinned(link,A.CC.LINK_KIND,A.CC.LINK_KIND)
        views = child(linked,A.CC.MULTI_KIND)
        component = child(linked,A.CC.RECIPE_KIND)
        need(set(parts)=={sheet,rig,catalog} and set(linked)=={component,views,catalog,pack}
             and component in pinned(views,A.CC.MULTI_KIND,A.CC.MULTI_KIND)
             and {sheet,rig} <= set(pinned(component,A.CC.RECIPE_KIND,A.CC.RECIPE_KIND))
             and set(pinned(catalog,'asset-catalog','canonical-asset-catalog'))=={sheet,rig,views},
             'wrong actor component pack')
        art = unique(A.AP.FINAL,[sheet,rig])
        roster = pinned(art,A.AP.FINAL,A.AP.FINAL_MODE)
        assembly = child(roster,A.AP.JOBS)
        parts = pinned(assembly,A.AP.JOBS,A.AP.JOBS,[adoption])
        orders = child(parts,'articulation-work-orders')
        need(set(parts)=={sheet,rig,orders,pack,views,link}
             and set(pinned(orders,'articulation-work-orders','articulation-work-orders'))=={sheet,rig},
             'foreign articulation job set')
        poses = set(roster) - {sheet,rig,assembly}
        need(len(poses)==len(pose_slots()), 'missing or repeated pose evidence')
        masks = set()
        for i in poses:
            s = owners[i][0]
            mask = child(guards[s], 'articulation-renderer-mask')
            need(mask not in masks and assembly in pinned(i,A.AP.EVIDENCE,A.AP.EVIDENCE,[mask])
                 and assembly in pinned(mask,'articulation-renderer-mask','articulation-renderer-mask'),
                 'foreign assembly pose or repeated renderer guard')
            masks.add(mask)
        packages[who] = [sheet,rig,pack,adoption,art]

    flags = dict(can_execute=False, production_release=False, actual_source_grant_verified=False,
                 media_authorized=False, provider_authorized=False)
    try:
        ap, source = SP.document(inputs['source_authority'], SAS.SOURCE, current_pins)
        wp, work = SP.document(inputs['source_work'], SAS.WORK, current_pins)
        ip, owner = SP.document(inputs['owner_intent'], A.OA.KIND, current_pins)
        authority, wi, intent = ap['id'], wp['id'], ip['id']
        need(source['format']==SAS.SOURCE_RULE and work['format']==SAS.WORK_RULE
             and source['authority'] in ('ORIGINAL_TYPED_MULTISCENE_SOURCE_IDENTITY_AUTHORITY_ONLY',
                                         'ORIGINAL_TYPED_SINGLE_SCENE_SOURCE_IDENTITY_AUTHORITY_ONLY')
             and work['authority']=='SOURCE_BOUND_DESIGN_WORK_ORDERS_ONLY_NO_CURRENT_ART_OR_INTRINSIC_CALIBRATION'
             and work['source_authority']==ap and work['source_event']
             and all(work[k]==source[k] for k in ('source','normalized','reading','source_event'))
             and all(d[k] is False for d in (source,work) for k in
                     ('source_artwork','provider_authorized','art_approved','metric_calibrated','production_release'))
             and work['jobs']==SAS.design_jobs(source['source_scope']), 'foreign job roster or source authority')
        raw, norm, reading = [SP.exact_pin(current_pins,work[k]) for k in ('source','normalized','reading')]
        pinned(raw,'data')
        read = pinned(reading,'story-reading','normalize-reading')
        if len(read)!=10:
            raise SP.Missing('current native reader commitment and reveal required')
        first, second, review, attest, order, reveal, register, comparison = read[2:]
        addressed = pinned(order,RO.KIND,RO.KIND)
        revealed = pinned(reveal,RC.REVEAL_SET,RC.REVEAL_SET)
        need(len(addressed)==3 and len(revealed)==5, 'incomplete addressed reader pair')
        committed = pinned(revealed[0],RC.COMMIT_SET,RC.COMMIT_SET)
        roots = [raw, addressed[-1], first, second, review, attest, *revealed[1:3], *committed[1:]]
        need(read[:2]==[raw,norm] and pinned(norm,'story-source','normalize-source')==[raw]
             and len(committed)==3 and addressed[:2]==[raw,norm] and len(set(roots))==len(roots)==10
             and committed[0]==order and revealed[3:]==[first,second]
             and pinned(register,RC.REGISTER_KIND,RC.REGISTER_KIND)==[reveal]
             and pinned(comparison,RC.COMPARISON_KIND,RC.COMPARISON_KIND)==[reveal],
             'wrong original reader selection')
        for i in roots:
            pinned(i,'data')
        choice = owner['choices']['id']
        pinned(choice,'data')
        need(owner['choices']==A.auth(current_pins[choice]) and choice!=raw
             and set(pinned(authority,SAS.SOURCE,SAS.SOURCE))=={raw,norm,reading}
             and pinned(wi,SAS.WORK,SAS.WORK)==[authority]
             and set(pinned(intent,A.OA.KIND,SI.MODE))=={authority,wi,raw,choice},
             'stale owner choice or wrong scene work ancestry')
        A.OA.scene_validate(owner,work,A.auth(work['source']),A.auth(ap),A.auth(wp))
        jobs, authors = A.source_actors(work,owner)
        expected = {j['subject']['canonical_entity']:i for i,j in jobs.items()}
        packages = {}
        for doc in inputs['adoptions']:
            package(doc)
        if set(expected) != set(packages):
            raise SP.Missing('missing exact adopted source actor packages')
        assets = [i for who in sorted(packages) for i in packages[who]]
        need(len(set(assets))==len(assets), 'two actors share one package role')
        prop = []
        if any(j['subject']['kind']=='prop' for j in work['jobs']):
            review = unique(P.REVIEW,[wi])
            pinned(review,P.REVIEW,P.REVIEW)
            pi = unique(P.BIND,[review])
            need(pinned(pi,P.BIND,P.BIND)==[review], 'foreign intrinsic prop approval')
            prop.append(pi)
        actor = add(A.MODE, [authority,wi,intent,*assets])
        combined = add(SP.I.MODE, [wi,actor,*prop])
        metric = add(SP.M.MODE, [combined,norm,reading])
    except SP.Missing as e:
        return dict(format=SP.RULES, status='HOLD_MISSING_EXACT_PREREQUISITES', holds=[str(e)],
                    requests=[], project=None, **flags)
    doc = DG.extend(project,requests,home,root=root)['project'] if requests else deepcopy(project)
    return dict(format=SP.RULES, status='STATIC_CONTINUATION_REQUESTED_NO_EXECUTION', requests=requests,
                project=doc, actor_binding=actor, intrinsic=combined, metric_work=metric,
                holds=['Independent approvals, private read scope and local metric returns required.'], **flags)
