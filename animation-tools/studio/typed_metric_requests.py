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


def _pose_roster(poses, actor, assembly, rig, component, views, owners, guards, pinned, child,
                 derived_packet):
    """Match native pose declarations only. Independent measurement is still required."""
    from studio.character_pose_requests import AP, PR, AO, ACQ, AMI, _unit
    def output(i):
        return owners[i][1]

    def kind(i):
        return output(i)['kind']

    def check(i,decl):
        need(all(output(i).get(k)==v for k,v in decl.items()),'wrong pose job, group or observer declaration')

    def inputs(i):
        return pinned(i,kind(i),kind(i))

    def exact(i,expected):
        need(inputs(i)==expected,'different selected pose parents for '+i)

    def group(ids,k):
        return [i for i in ids if kind(i)==k]

    available = inputs(views)
    materials = group(available,'component-materialized')
    observation = child(inputs(component),'component-art-observation')
    need(materials and available==[component,*materials],'changed directional component roster')
    seen, roster = set(), None
    for i in poses:
        masks = list(guards[owners[i][0]])
        ids = pinned(i,AP.EVIDENCE,AP.EVIDENCE,masks)
        picture,ob = child(ids,AP.PICTURE),child(ids,AP.OBS)
        layers,visible,amodal = (group(ids,k) for k in (AP.LAYER,AO.VISIBLE,AO.AMODAL))
        need(layers and visible and len(layers)==len(masks)==len(amodal)
             and ids==[assembly,picture,ob,*layers,*visible,*amodal],
             'one separate renderer guard and independent amodal witness per layer required')
        plan = child(inputs(picture),PR.PLAN)
        exact(picture,[assembly,plan,*layers])
        parents = inputs(plan)
        calibrations = group(parents,PR.CAL)
        need(calibrations and parents==[assembly,rig,*calibrations],'wrong assembly, rig or calibration set')
        calibrated = set()
        for calibration in calibrations:
            refs = inputs(calibration)
            art = child(refs,'component-materialized')
            need(refs==[assembly,observation,art] and art in materials
                 and inputs(art)==[component,child(inputs(art),'design-art-raw')]
                 and art not in calibrated,'foreign or repeated calibrated component')
            calibrated.add(art)
        job = output(plan)['path'].removeprefix('pose-plan-').removesuffix('.json')
        check(plan,PR.declaration(PR.PLAN_MODE,plan,job))
        check(picture,PR.declaration(PR.PICTURE_MODE,picture,job))
        check(ob,AO.declaration(AP.OBS,ob,job))
        need(job not in seen,'duplicate pose job')
        seen.add(job)
        units = set()
        for layer in layers:
            draws = output(layer)['draws']
            item = draws['item']
            unit = _unit(draws)
            check(layer,PR.declaration(PR.LAYER_MODE,layer,item,dict(draws,job=item)))
            parts = inputs(layer)
            need(draws['actor']==actor and item not in seen and unit not in units
                 and parts[:2]==[assembly,plan] and parts[2:] and set(parts[2:])<=calibrated,
                 'foreign or repeated pose layer, group or component')
            units.add(unit)
            seen.add(item)
        need(roster is None or roster==units,'different actor unit roster across poses')
        roster = units
        guarded = set()
        for mask in masks:
            parents = pinned(mask,PR.RENDER_MASK,PR.MASK_MODE)
            layer = child(parents,AP.LAYER)
            need(parents==[assembly,plan,picture,layer] and layer in layers and layer not in guarded,
                 'renderer guard exchanged or repeated a pose layer')
            draws = output(layer)['draws']
            check(mask,PR.declaration(PR.MASK_MODE,mask,draws['item'],dict(draws,job=draws['item'])))
            guarded.add(layer)
        obs = inputs(ob)
        observer,returned = child(obs,AO.JOB),child(obs,AO.RETURN)
        proofs = group(obs,AO.AMODAL_PROOF)
        need(obs==[observer,returned,*proofs] and len(proofs)==len(layers),
             'wrong independent pose observation roster')
        check(observer,AO.declaration(AO.JOB,observer,job))
        exact(observer,[assembly,picture,*layers])
        check(returned,AO.declaration(AO.RETURN,returned,job))
        response = child(inputs(returned),AO.RETURN_SOURCE)
        exact(returned,[observer,response,*visible])
        acq = child(inputs(response),ACQ.ACQUIRE)
        exact(response,[observer,acq,*visible])
        exact(acq,[observer,picture])
        for sid,k in ((response,AO.RETURN_SOURCE),(acq,ACQ.ACQUIRE)):
            check(sid,ACQ.declaration(k,sid,job))
        valid = {ACQ.mask_path(job,u) for u in units}
        for vis in visible:
            exact(vis,[observer,acq])
            path = output(vis)['path']
            need(path in valid,'unknown or duplicate observed pose unit')
            valid.remove(path)
        independent, covered = set(), set()
        for proof in proofs:
            parents = inputs(proof)
            layer,src,mask = (child(parents,k) for k in (AP.LAYER,AMI.SOURCE,AMI.MASK))
            need(layer in layers and layer not in covered and mask in amodal and mask not in independent
                 and parents==[observer,layer,src,mask],'wrong independent pose proof or exchanged mask')
            packet = child(inputs(src),AMI.PACKET)
            if output(packet).get('source'):
                need(not pinned(packet,AMI.PACKET) and packet not in seen,'repeated or unpinned independent packet')
            else:
                need(packet not in seen,'repeated independent packet')
                derived_packet(packet,observer,layer,picture)
            seen.add(packet)
            exact(src,[observer,layer,packet])
            exact(mask,[observer,layer,packet,src])
            item = output(layer)['draws']['item']
            check(src,AMI.declaration(AMI.SOURCE,src,item))
            check(mask,AMI.declaration(AMI.MASK,mask,item))
            check(proof,AO.declaration(AO.AMODAL_PROOF,proof,item))
            covered.add(layer)
            independent.add(mask)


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

    def derived_packet(i, observer, layer, picture):
        # Replay only the declaration. The signed route still requires
        # typed_pose_requests.checked and its registered evaluator receipt.
        from studio import typed_pose_intake as I
        ids = [observer,layer,picture]
        need(pinned(i,I.AMI.PACKET,I.MODE)==ids and owners[i][0]==i
             and all(owners[j][0]==j for j in ids),'foreign independent packet or selected pose parents')
        digest = I.scope_digest(project['name'],work['source_event'],*(current_pins[j] for j in ids))
        request = I.proposal(digest,current_pins[i]['sha256'],ids)
        worker,dept,makes = DG.declaration(I.MODE,request['id'],request['params'])
        need(type(by[i].get('retries')) is int and by[i]==dict(id=request['id'],department=dept,run=['{py}',worker,I.MODE],
                         inputs=ids,needs=ids,guard_inputs=[],makes=makes,retries=0),
             'independent packet identity, current inputs or digest changed')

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
        _pose_roster(poses,doc['actor'],assembly,rig,component,views,owners,guards,pinned,child,
                     derived_packet)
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
