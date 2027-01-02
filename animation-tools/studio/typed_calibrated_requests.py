"""Declare per-part posed camera, independent view and surface reference pairs.

A turnaround, rig or layer count supplies no viewpoint. Only original delivery
roots with current signed scopes may determine the requested view roster.
These proposals never acquire, open or authorize a picture.
"""
from pathlib import Path
import re

from studio import typed_cel_returns as C, typed_shadow_requests as S, typed_wind_requests as TW

PC,DS,OP,need = S.PC,S.DS,S.OP,S.need
CA,VR = OP.CA,OP.VR
DELIVERY = 'optical-calibrated-view-delivery'
ROLES = {
    CA.CAMERA_REQUEST: 'optical-camera-intent', CA.JOB: 'optical-calibrated-view-job',
    CA.VIEW_REQUEST: 'optical-calibrated-view-intent', CA.VIEW: 'optical-calibrated-pose-view',
    CA.REF_REQUEST: 'optical-calibrated-reference-intent', CA.REF: 'optical-actor-reference',
}
GATES = {
    CA.DELIVERY: ('calibrated-source-input','OCA-INPUT'),
    CA.CAMERA_REQUEST: ('calibrated-camera-request','OCA-CAMERA-REQUEST-01'),
    CA.VIEW_REQUEST: ('calibrated-view-request','OCA-VIEW-REQUEST-01'),
    CA.REF_REQUEST: ('calibrated-reference-request','OCA-REFERENCE-REQUEST-01'),
    CA.JOB: ('calibrated-view-job','OCA-REPLAY'),
    CA.VIEW: ('calibrated-source-acquisition','OCA-REPLAY'),
    CA.REF: ('calibrated-surface-proof','OCA-REPLAY'),
}
MISSING = ('Original independently permitted calibrated pose deliveries with signed viewpoints '
           'are required for every present actor part. No late delivery or inferred viewpoint.')
FIELD = 'typed_calibrated_deliveries'
PREFIX = 'typed-calibrated-delivery-'


def _refs(refs,home=None):
    """Only proposed source identities. No bytes, image parsing or approval."""
    need(type(refs) is list and len(refs)>=2,'at least two independent original views required')
    names,hashes = set(),set()
    for r in refs:
        PC.exact(r,'path sha256','calibrated delivery')
        need(type(r['path']) is str and PC.hash_ok(r['sha256']),'exact delivery path and digest required')
        p = Path(r['path'])
        need(p.is_absolute() and str(p)==r['path'] and '..' not in p.parts
             and p.suffix=='.png' and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._ -]{0,63}',p.stem)
             and p.stem.casefold() not in names and r['sha256'] not in hashes,
             'foreign, duplicate or aliased calibrated delivery')
        if home is not None:
            need(p.is_relative_to(home) and p.resolve()==p and '.store' not in p.relative_to(home).parts,
                 'independent original delivery must be project-local')
        names.add(p.stem.casefold())
        hashes.add(r['sha256'])


def validate_spec(s,home=None):
    if FIELD in s:
        need(s.get('source',{}).get('format')=='typed-text' and s.get('typed_scene_pipeline') is True
             and s.get('typed_scene_source_authority') is True and 'department_profile' in s
             and 'typed_scene_design_profile' in s and s.get('fps')==[24,48,60],
             'original typed scene with all native delivery clocks required')
        _refs(s[FIELD],home)


def verify_report(entry,spec):
    original = entry['factory']
    need((FIELD in original)==(FIELD in spec) and original.get(FIELD)==spec.get(FIELD),
         'calibrated delivery roster differs from the pinned entry')
    validate_spec(spec)


def declarations(project,home):
    """Replay only the factory's ordered declarations, never a supplied intent."""
    refs = []
    for st in project['stages']:
        if not (st['id'].startswith('src-'+PREFIX) or st.get('kind')==CA.DELIVERY):
            continue
        label = PREFIX+'%06d'%(len(refs)+1)
        need(type(st.get('files')) is list and len(st['files'])==1
             and type(st.get('assets')) is dict,'expected a single original calibrated source')
        path, = st['files']
        need(type(path) is str and type(st['assets'].get(path)) is dict,
             'missing exact calibrated source metadata')
        digest = st['assets'][path].get('sha256')
        need(st==dict(id='src-'+label,department='quality',kind=CA.DELIVERY,files=[path],
                      assets={path:{'sha256':digest,'is':'exact caller-pinned '+label}}),
             'foreign, reordered or derived calibrated delivery')
        refs.append(dict(path=path,sha256=digest))
    if refs:
        from series import original_source_record as OS
        need(project.get('source',{}).get('origin')==OS.ORIGIN and project.get('render_mode')=='ordinary-prop'
             and project.get('fps')==[24,48,60],'wrong calibrated source origin or render profile')
        _refs(refs,home)
    return refs


def attach(spec,project,home,orders,source_stage):
    """Reserve original roots only. Actual scoped signed views are checked by current()."""
    validate_spec(spec,home)
    scene, = orders['scenes']
    profile = orders['profile']
    rule = DS.contract(scene,profile)[DELIVERY]
    need(profile['source_mode']=='typed-text' and profile['render_mode']=='ordinary-prop'
         and profile['character_mode']=='native-generated' and profile['rates']==[24,48,60]
         and rule.mode=='supplied' and rule.many and rule.department=='quality'
         and dict(rule.kinds)=={CA.DELIVERY:1},'wrong source-local calibrated delivery order')
    for n,ref in enumerate(spec[FIELD],1):
        source_stage(PREFIX+'%06d'%n,ref,CA.DELIVERY,given=True,department=rule.department)
    need(declarations(project,home)==spec[FIELD],'incomplete calibrated delivery declarations')


def _inventory(graph):
    by,out,_,_,selected,guards = graph
    roots,installed = {},[]
    for sid,items in out.items():
        for o in items:
            k = o['kind']
            need(k not in (CA.CAMERA_INTENT,CA.VIEW_INTENT,CA.REF_INTENT),
                 'supplied intentions cannot replace current native requests')
            if k not in GATES:
                continue
            st = by[sid]
            need(len(items)==1 and not st.get('diagnostic') and not guards[sid],
                 'ambiguous or guarded calibration stage')
            if k==CA.DELIVERY:
                need(o.get('source') and not selected[sid] and st['department']=='quality'
                     and st['files']==[o['path']] and Path(o['path']).suffix.lower()=='.png'
                     and PC.hash_ok(o['hash']),'independent original pinned delivery required')
                roots[o['id']] = o
            else:
                need(sid==o['id'] and S.RUN.coordinator_mode(st)==k,'foreign calibration producer')
                installed.append(sid)
    need(len({o['hash'] for o in roots.values()})==len(roots),'repeated calibrated delivery')
    return roots,installed


def _batches(graph,scene,profile,z,package,parts,actors,roots,scopes,pins):
    """Pure order derivation. Only current() obtains signed delivery scopes."""
    DS.contract(scene,profile)
    orders = {r['role']:r for r in scene['orders']}
    delivery = orders[DELIVERY]
    need(delivery['applicable'] and delivery['mode']=='supplied' and delivery['many']
         and scene['scene']==z['scene'] and profile['rates']==[24,48,60]
         and profile['character_mode']=='native-generated' and profile['render_mode']=='ordinary-prop'
         and parts and roots and roots.keys()==scopes.keys(),MISSING)
    by,out = graph[:2]
    owners = {o['id']:sid for sid,items in out.items() for o in items
              if len(items)==1 and not by[sid].get('diagnostic')}
    kinds = {i:out[s][0]['kind'] for i,s in owners.items()}
    packs = dict(zip(scene['actors'],z['packs'],strict=True))
    need(len(packs)==len(set(packs.values()))==len(z['packs'])
         and set(packs)==set(actors.values()),'wrong actor pack roster')
    sources = {}
    views = {key:{} for key in parts}
    for key,(raster,cel) in parts.items():
        who = actors[key[-1]]
        sources[key] = [z['render_request'],package,raster,cel,z['picture'],z['camera'],
                        packs[who],z['background_layout']]
    for i,d in scopes.items():
        key = d['fps'],d['shot'],d['i'],d['logical']
        view = d['view']
        need(type(d['fps']) is int and type(d['i']) is int and key in parts
             and type(view) is str and CA.PC.AD.ident(view) and view not in views[key],MISSING)
        fps,shot,tick,layer = key
        expected = dict(scene=scene['scene'],source_plan_sha256=scene['source_plan_sha256'],
                        actor=actors[layer],fps=fps,shot=shot,i=tick,logical=layer,view=view,
                        inputs=[pins[j] for j in sources[key]],delivery=pins[i])
        need(PC.canon(d)==PC.canon(expected) and pins[i]['id']==i
             and pins[i]['kind']==CA.DELIVERY and pins[i]['sha256']==roots[i]['hash'],
             'stale delivery, pose, source plan or actor')
        views[key][view] = i

    cameras,poses,refs = [],[],[]
    bound = {DELIVERY:[owners[i] for i in roots]}
    for who,i in packs.items():
        bound['asset-pack@'+who] = [owners[i]]

    def append(batch,mode,key,inputs,view=None):
        order = orders[ROLES[mode]]
        need(order['applicable'] and order['many'] and order['mode']=='production'
             and DS._mode(order)==mode and OP.exact_roles(order['role'],
             [kinds[i] for i in inputs],native=True),'wrong calibrated department or input')
        fps,shot,tick,logical = key
        params = dict(fps=fps,shot=shot,i=tick,logical=logical)
        if view is not None:
            params['view'] = view
        sid = 'tca-'+PC.digest([order['id'],order['order_sha256'],params,inputs])[:36]
        deps = [owners[i] for i in inputs]
        need(len(set(deps))==len(inputs) and (sid not in owners or
             (owners[sid]==sid and kinds[sid]==mode)),'aliased calibrated input or order')
        batch.append(dict(id=sid,mode=mode,params=dict(params,output_id=sid),
                          needs=deps,inputs=inputs))
        owners[sid],kinds[sid] = sid,mode
        bound.setdefault(order['role'],[]).append(sid)
        return sid

    for key in sorted(parts,key=lambda k:(k[0],k[2],k[1],k[3])):
        need(2<=len(views[key])<=16,MISSING)
        ids = sources[key]
        observed = []
        for view,delivery in sorted(views[key].items()):
            request = append(cameras,CA.CAMERA_REQUEST,key,ids,view)
            job = append(cameras,CA.JOB,key,[*ids,request],view)
            ask = append(poses,CA.VIEW_REQUEST,key,[job,delivery],view)
            observed.append(append(poses,CA.VIEW,key,[job,delivery,ask],view))
        base = [*ids[:6],*observed]
        request = append(refs,CA.REF_REQUEST,key,base)
        append(refs,CA.REF,key,[*base,request])
    return (cameras,poses,refs),bound


def _replay(project,home,graph,installed,batches,bound):
    complete,pending = [],[]
    for batch in batches:
        ids = [r['id'] for r in batch]
        if any(i in graph[0] for i in ids):
            need(not pending and all(i in graph[0] for i in ids),'partial or premature calibration')
            doc,missing,_ = TW._replay(project,home,graph,batch,[])
            need(doc==project and not missing,'altered calibrated acquisition declarations')
            complete.extend(ids)
        elif not pending:
            pending = batch
    need(complete==installed,'hidden or reordered calibrated acquisition')
    doc = TW.DG.extend(project,pending,home)['project'] if pending else project
    g = PC.project_structure(doc,S.RUN.PL.POLICY,PC.ROOT,home) if pending else graph
    mapped = {role:[i for i in sids if i in g[0]] for role,sids in bound.items()}
    for links in (PC.native_camera_request_links,PC.native_view_request_links,
                  PC.native_reference_request_links):
        need(not links(g[0],g[4],mapped),'foreign native calibrated request consumer')
    return doc,pending


def current(m,project,home,base_sha,stages,graph,scope,scene,profile,z,package,parts,actors,ids,pins):
    """Called only during private receiver replay, before consuming any reference."""
    A = C.A
    A.MA.active(A.MODE)
    need(type(m) is A.D.Manifest and m.trust==A.MA.SG.PINNED.resolve()
         and m.project==project['name'] and PC.hash_ok(base_sha)
         and PC.digest(project)==scope['project_sha256']
         and graph==PC.project_structure(project,S.RUN.PL.POLICY,PC.ROOT,home),
         'current pinned typed project and registered inputs required')
    roots,installed = _inventory(graph)
    need(roots and declarations(project,home)==[dict(path=o['path'],sha256=o['hash']) for o in roots.values()]
         and {s for s,items in graph[1].items() if any(o['kind'] in GATES for o in items)}
         <=set(scope['auxiliary']),MISSING)
    required = list(dict.fromkeys([*ids,*roots,*installed]))
    full = A._current(m,project,base_sha,stages,graph,required)
    need(all(full[i]==p for i,p in pins.items()),'changed receiver inputs')
    for i in (*roots,*installed):
        C._witness(m,i,*GATES[full[i]['kind']])
    scopes = {}
    for i in roots:
        a = m.d['artifacts'][i]
        v = VR.signed(m,a,VR.DELIVERY_OWNER,VR.DELIVERY_RULE,'owner')
        row, = v['evidence']
        need(all(v[k]==m.d['source'][k] for k in ('by','key_id'))
             and row['rule']==VR.DELIVERY_OWNER and row['verdict']=='PASS'
             and set(row)=={'rule','observed','scope','verdict'} and row['observed'].strip(),MISSING)
        scopes[i] = row['scope']
    batches,bound = _batches(graph,scene,profile,z,package,parts,actors,roots,scopes,full)
    doc,pending = _replay(project,home,graph,installed,batches,bound)
    need(A._current(m,project,base_sha,stages,graph,required)==full,'changed calibration evidence')
    return doc,pending
