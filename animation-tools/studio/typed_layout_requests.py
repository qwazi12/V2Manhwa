"""Declare local metric reviews and returns from current typed scene evidence.

Only supplied JSON is inspected. No source registration, private asset read,
numeric layout execution, signature, or permission is issued here.
"""
from copy import deepcopy
from pathlib import Path

from assets import scene_actor_intrinsic as A, scene_design_intent_worker as SI
from motion import scene_local_metric as LM, worker as W
from series import scene_asset_source as SAS
from studio import department_graph as DG, production_contract as PC, run as RUN
from studio import scene_pipeline_requests as SP, typed_local_requests as TL
from world import scene_prop_intrinsic as P

FIELDS = {'normalized','reading','source_work','actor_binding','prop_binding',
          'prop_geometry','intrinsic','metric_work','metric_documents'}
need = SP.need


def decode_inputs(q, decode):
    d, pins = q['inputs'], q['current_pins']
    need(set(d)==FIELDS and type(d['metric_documents']) is list, 'exact typed local metric inputs required')
    inputs = {k:decode(v) for k,v in d.items() if k!='metric_documents'}
    inputs['metric_documents'] = [decode(v) for v in d['metric_documents']]
    _, work = SP.document(inputs['metric_work'],SP.M.KIND,pins)
    need(work['source_event']==q['source_event'], 'local metric grant event changed')
    return inputs, pins


def _local(work, job, scene, packet_id, docs, geometry):
    """Recover selected roots from the packet, not caller-supplied stage names."""
    packet = docs[packet_id][0]
    material = 'environment_materials' in packet
    LM.PC.keys(packet,'format intent kit binding claims calibrations'+
               (' environment_materials' if material else ''),'local metric packet')
    intent = LM.intent(work,job)
    need(packet['intent']==intent and scene['id']==job['scene']
         and type(packet['calibrations']) is list and packet['calibrations'],
         'wrong local metric scene, plan, assets or calibration roster')
    ids = [packet_id,packet['kit'],packet['binding'],packet['claims'],*packet['calibrations']]
    if material:
        ids.append(packet['environment_materials'])
    need(all(type(i) is str and i for i in ids) and len(ids)==len(set(ids)),
         'duplicate or malformed local documentary source')
    if not set(ids)<=docs.keys():
        raise SP.Missing('missing calibrated metric documents for '+job['scene'])
    kit, binding, claims = [docs[i][0] for i in ids[1:4]]
    LM.PC.keys(binding,'format bindings rig_sha256','local rig bindings')
    mapping = binding['bindings']
    expected = {a['source_entity']:a['rig']['sha256'] for a in job['actor_intrinsics']}
    need(binding['format']==LM.LA.LR.FORMAT and type(mapping) is dict and expected
         and all(type(v) is str and v for v in mapping.values())
         and set(mapping)==set(expected) and len(set(mapping.values()))==len(expected)
         and binding['rig_sha256']=={mapping[i]:h for i,h in expected.items()}, 'foreign local rig mapping')
    plan = scene['plan']
    surfaces = {s['id'] for p in plan['places'] for s in p['surfaces']}
    required = set('format source clearance_m objects surfaces anchors routes default_facing action_bindings'.split())
    need(required<=set(kit)<=required|{'supported_surfaces','passive_supports'}
         and kit.get('format')==LM.LA.LA.FORMAT and set(kit['surfaces'])==surfaces
         and set(kit['action_bindings'])<={a['id'] for a in plan['actions']}, 'foreign local kit')
    scoped = {p['source_entity']:geometry[p['source_entity']] for p in job['prop_intrinsics']}
    props = dict(format='metric-prop-geometry-1',props=scoped)
    clean = {}
    for i in packet['calibrations']:
        cal = docs[i][0]
        need(cal.get('scene_intent')==intent, 'foreign documentary scene calibration')
        clean[i] = {k:v for k,v in cal.items() if k!='scene_intent'}
    LM.LA.claim_scope(scene['source'],kit,binding,props,claims,clean)
    if material:
        _, env = docs[packet['environment_materials']]
        LM.Q.material_scope(job['metric_request'],plan,kit,(env['raw'],env['pin']),intent)
    elif any(f['field']=='material' for r in job['metric_request']['roles']
             if r['role'] in ('place','surface') for f in r['source_facts']):
        raise SP.Missing('independent local surface material required for '+job['scene'])
    return ids


def continuation(project, home, inputs, current_pins, *, root=SP.ROOT):
    from studio.chapter_pipeline_requests import _reuse_lookup
    need(project.get('source',{}).get('origin')==SAS.OS.ORIGIN and type(inputs) is dict
         and set(inputs)==FIELDS and type(inputs['metric_documents']) is list
         and type(current_pins) is dict and all(i==SP.pin_shape(p)['id'] for i,p in current_pins.items()),
         'exact original typed scene metric inputs required')
    home, root = Path(home).resolve(), Path(root).resolve()
    graph = PC.project_structure(project,RUN.PL.POLICY,root,home)
    by, out, _, ancestors, selected, guards = graph
    owners = {o['id']:(sid,o) for sid,items in out.items() for o in items}
    reuse = _reuse_lookup(project,home,root,selected,guards)
    requests, scenes, used, outputs = [], [], set(), set()
    flags = dict(format=SP.RULES, can_execute=False, media_authorized=False, production_release=False,
                 provider_authorized=False, actual_source_grant_verified=False)

    def parents(p, mode):
        i = SP.exact_pin(current_pins,p)
        need(i in owners, 'missing current metric producer '+i)
        sid,o = owners[i]
        need(o['kind']==p['kind'] and not by[sid].get('diagnostic') and not guards[sid],
             'wrong local producer kind, guard or draft')
        if mode is None:
            need(o.get('source') and o['kind']=='data' and o['hash']==p['sha256']
                 and not selected[sid], 'current direct metric source root required')
        else:
            need(len(out[sid])==1 and RUN.coordinator_mode(by[sid])==mode, 'foreign metric producer')
        return set(selected[sid])

    def add(scene, mode, ids):
        sid = 'layout-' + PC.digest([project['name'],wp['id'],scene,mode])[:24]
        deps = list(dict.fromkeys(owners[i][0] for i in ids))
        need(len(ids)==len(set(ids)) and set(ids)=={o['id'] for s in deps for o in out[s]},
             'foreign sibling, repeated or omitted local role')
        q = dict(id=sid,mode=mode,needs=deps,inputs=ids,params=dict(output_id=sid))
        old = reuse(q,LM.WORKER,LM.declaration(mode,sid),[])
        if old is not None:
            i = old['makes'][0]['id']
            need((sid not in by or old['id']==sid) and (sid not in owners or i==sid),
                 'conflicting local metric stage identity')
        else:
            need(sid not in by and sid not in owners, 'conflicting metric declaration')
            requests.append(q)
            i = sid
            out[sid] = [LM.declaration(mode,i)]
            owners[i] = (sid,out[sid][0])
        need(i not in outputs, 'duplicated local metric review or return')
        outputs.add(i)
        return i

    def doc(key, kind):
        return SP.document(inputs[key],kind,current_pins)

    try:
        sp, source = doc('normalized','story-source')
        rp, reading = doc('reading','story-reading')
        dp, design = doc('source_work',SAS.WORK)
        ap, actor = doc('actor_binding',A.KIND)
        ip, intrinsic = doc('intrinsic',SP.I.KIND)
        wp, work = doc('metric_work',SP.M.KIND)
        need(type(work['source_event']) is str and work['source_event']
             and reading['text_sha256']==design['source']['sha256']
             and design['source_artwork'] is design['production_release'] is False
             and parents(wp,SP.M.MODE)=={ip['id'],sp['id'],rp['id']}, 'foreign metric source or work')
        pp = prop = None
        geometry = {}
        combined = {dp['id'],ap['id']}
        if any(j['subject']['kind']=='prop' for j in design['jobs']):
            pp, prop = doc('prop_binding',P.BIND)
            gp, shapes = doc('prop_geometry','data')
            parents(gp,None)
            review = prop['review']
            need(prop['geometry']==gp and parents(pp,P.BIND)=={review['id']}
                 and {gp['id'],dp['id']}<=parents(review,P.REVIEW)
                 and shapes['format']=='metric-prop-geometry-1', 'foreign local prop geometry source')
            geometry = shapes['props']
            need({i:LM.sha(v) for i,v in geometry.items()}==
                 {r['entity']:r['intrinsic_sha256'] for r in prop['fields']}, 'intrinsic prop geometry changed')
            combined.add(pp['id'])
        else:
            need(inputs['prop_binding'] is None and inputs['prop_geometry'] is None, 'unowed prop source')
        need(parents(ip,SP.I.MODE)==combined and
             W.canon(intrinsic)==W.canon(SP.I.combine(design,dp,actor,ap,prop,pp)), 'foreign combined intrinsic')
        need(W.canon(work)==W.canon(SP.M.compile(source,reading,sp,rp,design,dp,intrinsic,ip)),
             'changed source-local metric scene or work order')
        cast = TL._inputs(graph,work,intrinsic,current_pins)
        raw_readers = list(selected[owners[rp['id']][0]])[2:4]
        need(sorted(current_pins[i]['sha256'] for i in raw_readers)==
             sorted(r['file_sha256'] for r in reading['readers']), 'different original reading pair')
        intent = actor['owner_intent']
        SP.pin_shape(intent,A.OA.KIND)
        need(intent['id'] in parents(ap,A.MODE) and {dp['id'],design['source_authority']['id'],
             design['source']['id']} <= parents(intent,SI.MODE), 'wrong source design intent')

        docs, packets = {}, {}
        for env in inputs['metric_documents']:
            p, value = SP.document(env,'data',current_pins)
            parents(p,None)
            i = p['id']
            need(i not in docs and owners[i][0] not in ancestors[owners[wp['id']][0]]
                 and type(value) is dict, 'repeated or unrelated metric root')
            docs[i] = (value,env)
            if value.get('format')==LM.PACKET:
                need(type(value.get('intent')) is dict and type(value['intent'].get('scene')) is str,
                     'missing metric scene identity')
                scene = value['intent']['scene']
                need(scene not in packets, 'duplicate local scene packet')
                packets[scene] = i
        from studio import typed_layout_inputs as TLI
        TLI.verify_selection(graph,docs)
        assembly = SP.SA.compile(source,reading)
        for job, local in zip(work['scenes'],assembly['scenes']):
            scene = job['scene']
            if scene not in packets:
                raise SP.Missing('missing exact local metric source packet for '+scene)
            ids = _local(work,job,local,packets[scene],docs,geometry)
            need(used.isdisjoint(ids), 'metric documents cannot be shared across scenes')
            used.update(ids)
            actors = [cast[a['source_entity']] for a in job['actor_intrinsics']]
            rig = [a['rig'] for a in actors]
            art = [a['articulation'] for a in actors]
            review = add(scene,LM.REVIEW,[wp['id'],*ids,*rig,*art])
            result = add(scene,LM.RETURN,[review])
            scenes.append(dict(scene=scene,metric_review=review,metric_return=result))
        need(used==set(docs) and scenes and len(scenes)==len(work['scenes'])==len(assembly['scenes']),
             'missing scene or foreign metric evidence')
        need(all(o['id'] in outputs for sid in by for o in out[sid] if o['kind'] in LM.MODES),
             'foreign existing local metric producer')
    except SP.Missing as e:
        return dict(status='HOLD_MISSING_EXACT_PREREQUISITES',holds=[str(e)],project=None,requests=[],**flags)
    doc_out = DG.extend(project,requests,home,root=root)['project'] if requests else deepcopy(project)
    return dict(status='STATIC_CONTINUATION_REQUESTED_NO_EXECUTION',project=doc_out,requests=requests,
                scene_bindings=scenes,holds=['Private source grant and separate local metric reviews required.'],
                **flags)
