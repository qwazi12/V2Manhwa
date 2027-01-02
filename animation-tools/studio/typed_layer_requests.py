"""Declare native plate and cel rasters after a verified empty prop roster.

Only current registered metadata and measured witness rows are read. No
artwork is opened. Missing auxiliary uses remain explicit debts, with no
inferred blank, prop substitution or ledger authorization.
"""
from pathlib import Path

from finish import cel_geometry_qc as CQ, cel_picture_observation as CO
from render import native_raster_plan as N, native_raster_worker as NW, prop_raster_requests as PR
from studio import typed_cel_returns as C, typed_wind_requests as TW, typed_plan_bindings as TP
from studio import chapter_frame_requests as FR
from world import environment_art_returns as EAR

A,PC,P,RUN,need = C.A,C.PC,C.P,C.RUN,C.need
RASTER = 'bloodshot-raster'


def _reviewed_digest(job,cel,rows,decision):
    """Compare the gate's complete measured and reviewed roster to one decision.

    Metadata check only. The caller must revalidate the signed decision and
    retrieve the current in-process witness, never a submitted row list.
    """
    event = decision.get('event')
    need(job['disposition']=='PAINT_CANDIDATE' and cel['kind']==P.CEL_KIND
         and event and decision['verdict']=='PASS','missing painted layer review')
    visual,geometry = [],[]
    for r in rows:
        e = r['evidence']
        need(r['verdict']=='PASS' and r['entity']==e['artifact']==cel['id']
             and r['unit']=='native-cel-visual' and e['checker']=='finish/cel_visual_review.py'
             and e['checker_version']==P.CVR.RULES
             and P.same((e['version'],e['fingerprint'],e['sha256']),(cel['version'],cel['fp'],cel['sha256']))
             and r['shot']==job['shot'] and P.same(r['frames'],[job['i'],job['i']+1])
             and r['units']==[r['unit_id']] and not r['missing_units'],
             'missing or foreign painted layer witness')
        if r['rule']=='CELV-01':
            need(e['kind']=='measured' and r['unit_id']==job['id'],'wrong technical drawing evidence')
        elif r['rule']=='CELV-07':
            need(e['kind']=='proxy' and r['unit_id']==job['id']+'/independent-picture',
                 'wrong independent drawing review')
        else:
            need(r['rule'] in ('CELV-02','CELV-04') and e['kind']=='proxy'
                 and r.get('review_event')==event and r.get('review_scope_sha256')==r['visual_scope_sha256'],
                 'unsigned or stale painted observation')
            (visual if r['rule']=='CELV-02' else geometry).append(r)
    need(visual and geometry and [r['rule'] for r in rows]==[
         'CELV-01',*(['CELV-02']*len(visual)),*(['CELV-04']*len(geometry)),'CELV-07'],
         'incomplete or reordered painted layer witnesses')
    measure = visual[0]['visual_scope']['decoded']
    digest = measure['decoded_bgra_sha256']
    need(PC.hash_ok(digest) and type(measure['visible_pixels']) is int
         and 0<=measure['visible_pixels']<=job['canvas'][0]*job['canvas'][1],
         'invalid current drawing measurement')
    P.keys(measure,'decoded_bgra_sha256 visible_pixels bbox','current drawing measurement')
    count,box = measure['visible_pixels'],measure['bbox']
    if count:
        need(type(box) is list and len(box)==4 and all(type(v) is int for v in box),
             'missing measured drawing bounds')
        x,y,x1,y1 = box
        need(0<=x<x1<=job['canvas'][0] and 0<=y<y1<=job['canvas'][1]
             and count<=(x1-x)*(y1-y) and (count!=1 or (x1-x,y1-y)==(1,1)),
             'impossible measured drawing bounds')
    else:
        need(box is None and job['state'] not in ('visible','partial'),'missing visible drawing')
    expected = P.CVR.unit_scope(job,cel,measure)
    need(P.same([(r['unit_id'],r['visual_scope_sha256'],r['visual_scope']) for r in visual],
                [(s['unit'],s['scope_sha256'],s['exact']) for s in expected]),
         'missing or foreign source, part or pose review')
    # CQ.measure emits one unresolved geometry question or the five
    # quantified questions. A hard measurement failure cannot become PASS.
    rules = [r['visual_scope']['finding']['rule'] for r in geometry]
    need(rules in (['CGQ-01'],['CGQ-02'],['CGQ-03','CGQ-04','CGQ-05','CGQ-06','CGQ-07'])
         and (rules==['CGQ-01'])==(measure['visible_pixels']==0),'incomplete painted geometry')
    metrics = geometry[0]['visual_scope']['metrics']
    for r in geometry:
        d = r['visual_scope']
        need(r['unit_id']==job['id']+'/'+d['finding']['rule']
             and d['finding']['verdict']=='NEEDS REVIEW' and d['actual_decoded']==digest
             and d['scope']==CQ.digest(CQ.scope(job)) and r['visual_scope_sha256']==P.CEL.digest(d)
             and P.same(d['metrics'],metrics) and P.same(metrics['paint_pixels'],measure['visible_pixels'])
             and PC.hash_ok(metrics['alpha_sha256']),'different measured geometry or decoded layer')
    reviewed = visual+geometry
    # Restore only the pending question roster for the original evidence
    # validator. Keep each inner machine finding and scope byte-for-byte.
    pending = [dict(r,verdict='NEEDS REVIEW') for r in reviewed]
    answers = [dict(unit=r['unit_id'],scope_sha256=r['visual_scope_sha256'],
                    verdict=r['verdict'],observed=r['observed']) for r in reviewed]
    need(P.same(CO.evidence(pending,answers),decision['evidence']),
         'changed independent drawing answers')
    return digest


def _layer_digest(m,jobset,job,cel):
    """Only live witnesses and the original signed review can admit paint."""
    need(m is not None and jobset is not None,'current signed drawing scope required')
    rows = C._witness(m,cel['id'],'visual-art','CELV-01')
    if job['disposition']=='TRANSPARENT_ONLY':
        return _decoded(job,cel,rows)
    need(job['disposition']=='PAINT_CANDIDATE' and RUN.PL.POLICY['human'].get(CO.GATE)=='reviewer',
         'independent current painted layer review required')
    a = C.RI.current(m,cel['id'],P.CEL_KIND)
    need(P.pin(a)==cel and P.pin(C.RI.only(m,a,P.JOB_KIND))==jobset,
         'changed painted layer or job set')
    decision = C.RI.review(m,a,CO.GATE,CO.RULES,job_set=jobset,job=job)
    need(decision==m.verdict(cel['id'],CO.GATE),'superseded independent drawing review')
    return _reviewed_digest(job,cel,rows,decision)


def _decoded(job,cel,rows):
    """Only transparent layers have an unconditionally measured geometry PASS."""
    need(job['disposition']=='TRANSPARENT_ONLY','independent current painted layer review required')
    hashes = set()
    for r in rows:
        if r['rule']!='CELV-04':
            continue
        e,d = r['evidence'],r['visual_scope']
        need(r['verdict']=='PASS' and r['unit_id']==job['id']+'/'+d['finding']['rule']
             and r['visual_scope_sha256']==P.CEL.digest(d)
             and d['scope']==CQ.digest(CQ.scope(job)) and PC.hash_ok(d['actual_decoded'])
             and d['finding']['verdict']=='PASS' and e['kind']=='measured' and e['artifact']==cel['id']
             and (e['version'],e['fingerprint'],e['sha256'])==(cel['version'],cel['fp'],cel['sha256']),
             'wrong measured drawing scope')
        hashes.add(d['actual_decoded'])
    digest, = hashes
    return digest


def _plates(scene,z,roles,pins,catalog):
    wanted = roles['background_plates']
    rows = catalog['plates']
    need(catalog['format']==EAR.B.PLATES and [r['id'] for r in rows]==sorted(set(wanted))
         and len(wanted)==len(rows)>0,'missing or duplicate current native plate')
    parents = {k:EAR.BC.G.pin(pins[z[v]]) for k,v in (
        ('motion','motion'),('camera','camera'),('plan','picture'),('layout','background_layout'))}
    out = []
    for r in rows:
        asset = pins[r['id']]
        approval = r['approval']
        i = approval['reviewer_observation']['id']
        need(r['parents']==parents and r['scene']==scene['scene'] and type(r['guide_i']) is int
             and r['asset']==EAR.BC.G.pin(asset) and r['version']==asset['version']
             and approval['format']==EAR.NATIVE_OWNER and approval['artifact']==asset
             and i in roles['environment_observations'] and pins[i]==approval['reviewer_observation'],
             'foreign layout, plate or independent source review')
        out.append(dict(asset=asset,catalog=pins[roles['background_catalog']],plate=r))
    return out


def recipes(scene,qref,q,F,jobs,returned,ret,plates,props):
    """Native layer and prop clocks must agree across every shot and export."""
    clocks = FR.clocks(scene)
    frames = [f for group in clocks.values() for f in group]
    need(scene['props']==[] and props['profile']=='bloodshot' and props['format']==PR.RULES
         and props['production_release'] is props['provider_authorized'] is False
         and props['inputs']['request']==qref and props['declarations']==[]
         and PC.canon([f['clock'] for f in props['frames']])==PC.canon(frames)
         and all(r['props']==r['ordinary_holds']==r['ordinary_deferred_auxiliary']==[]
                 and r['ordinary_numeric_order']==r['base_order'] for r in props['frames']),
         'nonempty, incomplete or held prop frame roster')
    ticks = {(x['shot'],x['i']) for x in frames}
    need(set(clocks)==set(q['rates']) and len(ticks)==len(plates)
         and ticks=={(p['plate']['guide_shot'],p['plate']['guide_i']) for p in plates},
         'incomplete or ambiguous background views')
    plan = N.compile_recipe(q,F['movement'],F['xsheet'],F['layerplan'],F['camera'],
                            jobs,returned,ret,plates,{})
    need(plan['raster_execution_verified'] is plan['production_eligible'] is False,
         'non-authorizing native layer roster required')
    uses,blocked = {},[]
    for x in props['frames']:
        clock = x['clock']
        r = plan['rates'][clock['rate']][clock['n']]
        need(r['order']==x['base_order'] and all(r[k]==clock[k] for k in ('n','shot','i')),
             'foreign or reordered native layer or frame')
        for layer in r['layers']:
            use = dict(clock,layer=layer['id'],drawn_i=layer['drawn_i'])
            if layer['status']=='BLOCKED':
                need(layer['kind'] in ('set','effects','shadow') and layer['source'] is None,
                     'required drawing or plate is missing')
                blocked.append(dict(use,kind=layer['kind']))
                continue
            h = layer['materialization_id']
            need(layer['status']=='SOURCE_IDENTIFIED' and h==P.digest(layer['materialization'])
                 and layer['materialization']==plan['materializations'][h],'changed native recipe')
            uses.setdefault(h,[]).append(use)
    need(len(blocked)==plan['blocked_uses'] and uses.keys()==plan['materializations'].keys()
         and len(blocked)+sum(map(len,uses.values()))==plan['uses_n'] and uses,
         'unaccounted native layer use')
    return [NW.spec(qref,plan['materializations'][h],uses[h]) for h in sorted(uses)],blocked


def _batch(project,home,graph,specs,*,auxiliary=frozenset()):
    by,out,_,_,selected,guards = graph
    owners = {o['id']:(s,o) for s,items in out.items() for o in items}
    expected = {}
    for spec in specs:
        i = spec['id']
        sid = 'tl-'+PC.digest(i)[:38]
        ids = [p['id'] for p in spec['parents']]
        deps = [owners[j][0] for j in ids]
        need(sid not in expected and len(set(deps))==len(ids)==3 and all(
            len(out[s])==1 and not by[s].get('diagnostic') for s in deps)
            and [owners[j][1]['kind'] for j in ids]==[p['kind'] for p in spec['parents']]
            and (i not in owners or owners[i][0]==sid),'wrong native layer sources')
        expected[sid] = dict(id=sid,mode='raster',inputs=ids,needs=deps,params=dict(output_id=i))
    existing = {s for s,items in out.items() if any(o['kind'] in (RASTER,PR.ORDINARY_RAW) for o in items)}
    need(auxiliary<=existing and auxiliary.isdisjoint(expected)
         and existing-auxiliary==set(expected).intersection(by) and all(
         list(selected[s])==expected[s]['inputs'] and not guards[s]
         and RUN.coordinator_mode(by[s])=='raster' for s in existing-auxiliary),
         'foreign, repeated or unguarded layer raster')
    return TW._replay(project,home,graph,list(expected.values()),[])


def after_props(m,project,home,base_sha,stages,graph,scope,orders,roles,z):
    """Only after the guarded request, lighting and prop evidence replays."""
    phase = 'Current signed empty prop scope and complete independent layer inputs required.'
    try:
        A.MA.active(A.MODE)
        home = Path(home).resolve()
        scene, = orders['scenes']
        row, = scope[TP.FIELD]
        need(type(m) is A.D.Manifest and m.trust==A.MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha)
             and PC.digest(project)==scope['project_sha256']
             and graph==PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home)
             and project['render_mode']==orders['profile']['render_mode']=='ordinary-prop'
             and scene['props']==roles['environment_props']==[] and type(z['prop_count']) is int
             and z['prop_count']==0 and row['scene']==scene['scene']==z['scene'],phase)
        TP._match_scene(row,scene,orders['profile'])
        by,owners,selected,guards = FR._graph(project,home)
        qi,ri,li = [z[k] for k in ('render_request','prop_raster_requests','light')]
        req = owners[qi][0]
        protected = [z[k] for k in FR.GUARDS]
        need(len(set(protected))==len(protected) and set(guards[req])==set(protected)
             and list(selected[req])==[z['motion'],z['camera'],z['xsheet'],z['picture'],*z['packs']]
             and list(selected[owners[ri][0]])==[qi,z['prop_render_work'],z['prop_layer_scope']]
             and not guards[owners[ri][0]] and z['light_request'] in selected[owners[li][0]],phase)
        existing = [i for i,(s,o) in owners.items() if o['kind']==RASTER]
        positions = {s:n for n,s in enumerate(by)}
        need(all(owners[i][0] in scope['auxiliary'] and
                 positions[owners[i][0]]>positions[owners[ri][0]] for i in existing),phase)
        ids = [qi,ri,li,*existing]
        pins = A._current(m,project,base_sha,stages,graph,ids)
        need(all(A.NRS.witness_default(m,i,gate) for i,gate in (
             (qi,'request'),(ri,'prop-raster-requests'),(li,'light-design'),(li,'physical-light'))),phase)
        need(all(A.NRS.witness_default(m,i,g) for i in existing
                 for g in ('bloodshot-raster','raster-source-evidence')),phase)
        def metadata(i):
            sid,o = owners[i]
            mode = RUN.coordinator_mode(by[sid])
            a = C.RI.current(m,i,o['kind'])
            need(P.pin(a)==pins[i] and m.file(i).stat().st_nlink==1
                 and m.file(i).is_relative_to(Path(m.root).resolve()),'changed or linked metadata')
            if mode in RUN.MEDIA_MODES:
                with A.MA.stage_scope(m,project,mode,by[sid]['makes']):
                    A.MA.active(mode)
                    return C.RI.metadata(m,a)
            return C.RI.metadata(m,a)
        phase = 'Exact shot clocks, owner-approved plate catalog and measured cel hashes required.'
        q,props = metadata(qi),metadata(ri)
        need(props['inputs']==dict(request=pins[qi],work=pins[z['prop_render_work']],
                                   layer_scope=pins[z['prop_layer_scope']]),phase)
        expected = dict(movement=z['motion'],camera=z['camera'],xsheet=z['xsheet'],layerplan=z['picture'])
        need(all(N.norm(q['inputs'][k])==pins[i] for k,i in expected.items())
             and [N.norm(p) for p in q['inputs']['designs']]==[pins[i] for i in z['packs']],phase)
        F = {k:metadata(i) for k,i in expected.items()}
        ret = z['cel_returns']
        jid, = [i for i,(_,o) in selected[owners[ret][0]].items() if o['kind']==P.JOB_KIND]
        jobs = metadata(jid)
        found = C.selection(graph,jid,C.coverage(scene,jobs,F['layerplan']))
        need(found['returns']==ret and A.NRS.witness_default(m,ret,'visual-art'),phase)
        returned = []
        for job in jobs['jobs']:
            i = found['cels'][job['id']]
            digest = _layer_digest(m,pins[jid],job,pins[i])
            returned.append(dict(job=job['id'],cel=pins[i],measurements=dict(decoded_bgra_sha256=digest)))
        plates = _plates(scene,z,roles,pins,metadata(roles['background_catalog']))
        specs,debt = recipes(scene,pins[qi],q,F,jobs,returned,pins[ret],plates,props)
        phase = 'Current native plate and drawing raster declarations and independent observations required.'
        from studio import typed_auxiliary_requests as aux
        other = aux.raster_stages(graph,scope)
        doc,pending,_ = _batch(project,home,graph,specs,auxiliary=other)
        need(not (pending and other),'premature auxiliary raster')
        need(A._current(m,project,base_sha,stages,graph,ids)==pins,phase)
        A.MA.active(A.MODE)
        if not pending:
            return aux.after_layers(m,project,home,base_sha,stages,graph,scope,orders,
                                    roles,z,q,F,specs,debt)
        if debt:
            kinds = ', '.join(sorted({d['kind'] for d in debt}))
            phase = f'Independent approved auxiliary artwork required for {len(debt)} layer uses ({kinds}).'
        return doc,pending,[dict(scope=scene['scene'],reason=phase)]
    except (ValueError,TypeError,IndexError,KeyError,AttributeError,OSError,A.D.Blocked,
            RUN.Invalid,A.D.CEL.Hold,A.MA.Refused):
        return project,[],[dict(scope='typed-layers',reason=phase)]
