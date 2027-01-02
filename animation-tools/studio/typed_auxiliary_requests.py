"""Current ordinary set, effect and shadow design sources and declarations.

Read registered JSON only. No inferred absence, paint, decoding, review or
renderer. Unknown depth and unsupported visible shadow consumers stay held.
"""
from pathlib import Path

from motion import worker as W
from render import ordinary_auxiliary as OA, native_raster_worker as NW
from studio import production_contract as PC, run as RUN

FIELD = 'typed_auxiliary_designs'
PREFIX = 'src-'+OA.DESIGN+'-'
need = PC.need
KINDS = ('shadow','set','effects')


def validate_spec(s):
    if FIELD not in s:
        return
    refs = s[FIELD]
    need(type(refs) is list and refs and s.get('source',{}).get('format')=='typed-text'
         and s.get('typed_scene_source_authority') is True and s.get('typed_scene_pipeline') is True
         and 'department_profile' in s and 'typed_scene_design_profile' in s,
         'original typed department profile and explicit auxiliary designs required')
    stems = set()
    for r in refs:
        need(type(r) is dict and set(r)=={'path','sha256'} and type(r['path']) is str
             and PC.hash_ok(r['sha256']),'exact auxiliary design path and digest required')
        p = Path(r['path'])
        need(p.is_absolute() and p.suffix=='.json' and PC.ident(p.stem)
             and p.stem.casefold() not in stems,'unsafe or aliased auxiliary design identity')
        stems.add(p.stem.casefold())


def verify_report(entry,spec):
    original = entry['factory']
    need((FIELD in original)==(FIELD in spec) and original.get(FIELD)==spec.get(FIELD),
         'changed original auxiliary design references')
    validate_spec(spec)


def _read(path,digest,home):
    p = Path(path)
    need(str(p)==path and p.suffix=='.json' and PC.ident(p.stem)
         and p.resolve(strict=True)==p and p.is_relative_to(Path(home).resolve())
         and p.is_file() and p.stat().st_nlink==1 and p.stat().st_size<=W.MAX_JSON_BYTES
         and not p.stat().st_mode & 0o111,'only exact project-local auxiliary design JSON')
    actual,raw = W.regular(path,OA.DESIGN,capture=True)
    need(actual==digest,'changed auxiliary design')
    return OA.design_shape(W.exact_json(raw,OA.DESIGN))


def _key(d):
    return d['shot'],d['i'],d['layer']


def attach(s,home,source_stage):
    validate_spec(s)
    seen = set()
    for n,ref in enumerate(s.get(FIELD,[]),1):
        key = _key(_read(ref['path'],ref['sha256'],home))
        need(key not in seen,'duplicate auxiliary layer and tick')
        seen.add(key)
        source_stage(OA.DESIGN+'-%06d'%n,ref,OA.DESIGN,given=True,department='compositing')


def _roots(graph,scope):
    by,out = graph[:2]
    sources = {}
    for sid,st in by.items():
        if sid.startswith(PREFIX) or any(x['kind']==OA.DESIGN for x in out[sid]):
            o, = out[sid]
            path = o['path']
            need(sid==PREFIX+'%06d'%(len(sources)+1) and sid in scope['auxiliary']
                 and o.get('source') and o['kind']==OA.DESIGN and PC.hash_ok(o['hash'])
                 and st==dict(id=sid,kind=OA.DESIGN,department='compositing',files=[path],
                     assets={path:{'sha256':o['hash'],'is':'exact caller-pinned '+sid[4:]}}),
                 'foreign, repeated or hidden auxiliary design')
            sources[o['id']] = dict(path=path,sha256=o['hash'])
    return sources


def _roster(q,F,debt):
    """Exactly one source per layer at each shared native tick across rates."""
    expected,groups = [],{}
    for item in NW.native(q,F).values():
        layer,e = item['layer'],item['entry']
        if layer['kind'] not in KINDS:
            continue
        u = dict(rate=e['rate'],n=e['n'],i=e['i'],shot=e['shot'],layer=layer['id'],drawn_i=None)
        expected.append(dict(u,kind=layer['kind']))
        groups.setdefault(_key(u),(layer,[]))[1].append(u)
    need(sorted(map(PC.canon,expected))==sorted(map(PC.canon,debt)),
         'missing, repeated or foreign native auxiliary layer use')
    for _,uses in groups.values():
        uses.sort(key=lambda u:int(u['rate']))
    return groups


def _requirements(F,key,layer,design):
    _,tick,_ = key
    if layer['kind']=='shadow':
        actor = layer['actor']
        motion = F['movement']
        states = [s['state'] for s in motion.get('presence',{}).get(actor,[]) if s['i'][0]<=tick<=s['i'][1]]
        absent = states==['absent'] and motion['samples'][tick]['i']==tick
        if not absent or actor in motion['samples'][tick]['actors']:
            return 'Present actor requires calibrated occlusion and source-shadow visibility at each rate. The qualified shadow paint consumer is unavailable.'
    if design is None:
        return 'Missing pinned original '+OA.DESIGN+' in '+FIELD+'.'
    mode = design['style']['mode']
    need(_key(design)==key and mode==dict(shadow='actor-absent',set='same-view-set',
         effects='finite-foreground-dust')[layer['kind']], 'design does not match the exact owed layer')
    if mode=='same-view-set':
        need(design['style']['surface']==layer['id'],'set design names another surface')
    return None


def _request(mode,ids,owners,output=None):
    sid = 'tax-'+PC.digest([mode,ids,output])[:36]
    parents = [owners[i] for i in ids]
    need(len(set(parents))==len(ids),'aliased auxiliary input')
    return dict(id=sid,mode=mode,inputs=ids,needs=parents,params=dict(output_id=output or sid))


def raster_stages(graph,scope):
    """Identify only exact auxiliary triples for separate live raster replay."""
    by,out,_,_,selected,guards = graph
    owners = {o['id']:s for s,items in out.items() for o in items}
    found = set()
    for sid,items in out.items():
        if not any(o['kind']=='bloodshot-raster' for o in items):
            continue
        kinds = [o['kind'] for _,o in selected[sid].values()]
        if not set(kinds).intersection(OA.MODES):
            continue
        o, = items
        ids = list(selected[sid])
        need(kinds==['renderrequest',*OA.MODES] and not guards[sid]
             and sid in scope['auxiliary'] and RUN.coordinator_mode(by[sid])=='raster',
             'foreign layer raster or guard')
        q = _request('raster',ids,owners,o['id'])
        rq,recipe,paint = ids
        rs,ps = owners[recipe],owners[paint]
        ri = list(selected[rs])
        OA.role_set([o['kind'] for _,o in selected[rs].values()],OA.RECIPE)
        need(sid==q['id'] and by[sid]['needs']==q['needs'] and not guards[ps] and not guards[rs]
             and rs==recipe==_request(OA.RECIPE,ri,owners)['id']
             and ps==paint==_request(OA.PAINT,[rq,recipe],owners)['id']
             and RUN.coordinator_mode(by[ps])==OA.PAINT and RUN.coordinator_mode(by[rs])==OA.RECIPE
             and list(selected[ps])==[rq,recipe] and rq in selected[rs]
             and {ps,rs}<=set(scope['auxiliary']),'changed auxiliary raster parents')
        found.add(sid)
    return found


def _orders(graph,scene,profile,z,roles,groups,designs,F):
    from studio import department_stage_requests as DS
    by,out,_,anc,selected,guards = graph
    owners = {o['id']:s for s,items in out.items() for o in items}
    rules = DS.contract(scene,profile)
    for mode in OA.MODES:
        order, = [o for o in scene['orders'] if o['role']==mode]
        need(order['applicable'] and rules[mode].mode=='production'
             and DS._mode(order)==mode and rules[mode].many,'missing auxiliary department order')
    def one(kind):
        i, = [o['id'] for items in out.values() for o in items if o['kind']==kind]
        return i
    common = [z['render_request'],z['plan'],z['stage'],*[one(k) for k in OA.COMMON[3:-1]]]
    rq,plan,stage,world,roster,air,tracks,wind = common
    need(owners[plan] in anc[owners[stage]] and owners[stage] in anc[owners[z['motion']]]
         and owners[world] in anc[owners[roster]] and owners[roster] in anc[owners[air]]
         and {z['motion'],air,roster}<=selected[owners[tracks]].keys()
         and owners[tracks] in anc[owners[wind]] and z['motion'] in selected[owners[rq]]
         and designs.keys()<=groups.keys(),'foreign world, AIR, motion or auxiliary source scope')
    recipes,paints,holds = [],[],[]
    for key,(layer,uses) in sorted(groups.items()):
        source,design = designs.get(key,(None,None))
        reason = _requirements(F,key,layer,design)
        ids = [*common,source]
        if not reason and (layer['kind']=='set' or design['style'].get('particles')):
            shot,tick,_ = key
            if layer['kind']=='set':
                plate, = [i for i in roles['background_plates'] if
                          by[owners[i]]['makes'][0]['shot']==shot and
                          by[owners[i]]['makes'][0]['frames']==[tick,tick]]
                ids.extend([plate,roles['background_catalog']])
            for u in uses:
                matches = [o['id'] for s,st in by.items() for o in st.get('makes',())
                           if o['kind']==OA.N.KIND and o.get('shot')==shot and o.get('frames')==[tick,tick]
                           and o.get('fps')==int(u['rate']) and rq in selected[s]]
                if not matches:
                    reason = 'Independent calibrated occlusion required at each native rate.'
                    break
                i, = matches
                ids.append(i)
        if reason:
            holds.append(dict(scope=scene['scene'],shot=key[0],i=key[1],layer=key[2],reason=reason))
            continue
        OA.role_set([out[owners[i]][0]['kind'] for i in ids],OA.RECIPE)
        recipe = _request(OA.RECIPE,ids,owners)
        sid = recipe['id']
        owners[sid] = sid
        recipes.append(recipe)
        paints.append(_request(OA.PAINT,[rq,sid],owners))
    return recipes,paints,holds


def _rasters(m,project,graph,pins,qid,recipes,paints,groups):
    """Use only the reviewed measurement that the independent paint gate checked."""
    from studio import typed_cel_returns as C
    by,out,_,_,selected,_ = graph
    records = m.d['artifacts']
    owners = {o['id']:s for s,items in out.items() for o in items}
    requests,specs = [],[]
    for r,p in zip(recipes,paints):
        rid,pid = r['id'],p['id']
        if pid not in by:
            continue
        C._witness(m,rid,OA.RECIPE,'OAR-02')
        C._witness(m,pid,OA.PAINT,'OAR-03')
        a = C.RI.current(m,rid,OA.RECIPE)
        need(OA.pin(a)==pins[rid] and m.file(rid).stat().st_nlink==1
             and m.file(rid).is_relative_to(Path(m.root).resolve()),'changed or linked recipe')
        with C.A.MA.stage_scope(m,project,OA.RECIPE,by[rid]['makes']):
            C.A.MA.active(OA.RECIPE)
            doc = C.RI.metadata(m,a)
        layer,uses = groups[doc['clock']['shot'],doc['clock']['i'],doc['layer']['id']]
        need(doc['request']==pins[qid] and doc['production_release'] is False
             and doc['input'][OA.DESIGN]==pins[r['inputs'][len(OA.COMMON)-1]]
             and doc['format']==OA.RECIPE_RULE and doc['layer']==layer
             and PC.canon(doc['uses'])==PC.canon(uses) and list(selected[pid])==[qid,rid],
             'changed auxiliary design or paint selection')
        v = m.verdict(pid,OA.ART,OA.ART_RULE)
        measured = v['evidence'][0]['scope']['actual']
        need(v['verdict']=='PASS' and measured['bytes_sha256']==pins[pid]['sha256']
             and PC.hash_ok(measured['decoded_bgra_sha256'])
             and type(measured['visible_pixels']) is int and measured['visible_pixels']>=0,
             'missing independently measured current art')
        OA.paint_review(m,pid,records[pid],rid,records[rid],doc,measured)
        source = dict(kind=layer['kind'],auxiliary_recipe=pins[rid],auxiliary_paint=pins[pid],
                      decoded_bgra_sha256=measured['decoded_bgra_sha256'])
        spec = NW.spec(pins[qid],dict(operation='COPY_APPROVED_AUXILIARY_RGBA',source=source),uses)
        specs.append(spec)
        requests.append(_request('raster',[qid,rid,pid],owners,spec['id']))
    return requests,specs


def after_layers(m,project,home,base_sha,stages,graph,scope,orders,roles,z,q,F,specs,debt):
    """Signed continuation only. Never invoke a paint or raster worker."""
    from studio import typed_cel_returns as C, typed_performance_requests as TP
    from studio import typed_wind_requests as TW
    A = C.A
    phase = 'Current signed native layer records and measured base rasters required.'
    try:
        A.MA.active(A.MODE)
        home = Path(home).resolve()
        need(type(m) is A.D.Manifest and m.trust==A.MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha)
             and PC.digest(project)==scope['project_sha256']
             and graph==PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home),phase)
        by,out = graph[:2]
        scene, = orders['scenes']
        row, = scope[TW.TP.FIELD]
        TW.TP._match_scene(row,scene,orders['profile'])
        need(scene['props']==[] and scene['scene']==z['scene']
             and all(row[k]==z[k] for k in ('plan','stage','motion','camera')),phase)
        groups = _roster(q,F,debt)
        sources = _roots(graph,scope)
        base = [s['id'] for s in specs]
        rasters = raster_stages(graph,scope)
        existing = {s for s,items in out.items() if any(o['kind'] in OA.MODES for o in items)}
        need(existing<=set(scope['auxiliary']) and all(len(out[s])==1 for s in existing)
             and existing=={s for s,st in by.items() if OA.WORKER in st.get('run',())}
             and set(base)=={o['id'] for s,items in out.items() for o in items
                             if o['kind']=='bloodshot-raster' and s not in rasters},phase)
        qid = z['render_request']
        ids = [qid,z['prop_raster_requests'],z['light'],*base,*sources,
               *[out[s][0]['id'] for s in sorted(existing|rasters)]]
        pins = A._current(m,project,base_sha,stages,graph,ids)
        need(all(A.NRS.witness_default(m,out[s][0]['id'],g) for s in rasters
                 for g in ('bloodshot-raster','raster-source-evidence')),phase)
        phase = 'Exact approved original auxiliary designs and independent geometry required.'
        designs = {}
        for i,ref in sources.items():
            TP._witness(m,i,OA.DESIGN,OA.DESIGN_RULE,['OAR-01'])
            d = _read(ref['path'],ref['sha256'],home)
            key = _key(d)
            need(key not in designs and pins[i]['sha256']==ref['sha256'],phase)
            designs[key] = (i,d)
        recipes,paints,holds = _orders(graph,scene,orders['profile'],z,roles,groups,designs,F)
        need(existing=={r['id'] for r in recipes+paints if r['id'] in by},phase)
        support = sorted({i for r in recipes for i in r['inputs']}-set(ids))
        ids.extend(support)
        full = A._current(m,project,base_sha,stages,graph,ids)
        need(all(full[i]==p for i,p in pins.items()),phase)
        pins = full
        phase = 'Current reviewed auxiliary recipes and independently observed paint required.'
        doc,pending = project,[]
        for batch in (recipes,paints):
            if pending:
                need(not any(r['id'] in by for r in batch),'premature paint declaration')
                break
            for r in batch:
                if r['id'] in by:
                    gate,rule = (OA.RECIPE,'OAR-02') if r['mode']==OA.RECIPE else (OA.PAINT,'OAR-03')
                    C._witness(m,r['id'],gate,rule)
            doc,pending,_ = TW._replay(project,home,graph,batch,[])
        if pending:
            need(not rasters,'premature auxiliary raster')
        else:
            requests,extra = _rasters(m,project,graph,pins,qid,recipes,paints,groups)
            need(rasters=={r['id'] for r in requests if r['id'] in by},'stale auxiliary raster')
            doc,pending,_ = TW._replay(project,home,graph,requests,[])
        need(A._current(m,project,base_sha,stages,graph,ids)==pins,phase)
        A.MA.active(A.MODE)
        if not pending and holds:
            from studio import typed_shadow_requests as TS
            return TS.after_base(m,project,home,base_sha,stages,graph,scope,orders,roles,z,F,
                                 specs,groups,designs,ids,pins,holds)
        if not pending and not holds:
            from studio import typed_ledger_requests as ledger
            return ledger.after_auxiliary(m,project,home,base_sha,stages,graph,scope,orders,
                                          roles,z,q,F,specs+extra)
        return doc,pending,holds or [dict(scope=scene['scene'],reason=phase)]
    except (ValueError,TypeError,IndexError,KeyError,AttributeError,OSError,A.D.Blocked,
            RUN.Invalid,A.D.CEL.Hold,A.MA.Refused):
        return project,[],[dict(scope='typed-auxiliary',reason=phase)]
