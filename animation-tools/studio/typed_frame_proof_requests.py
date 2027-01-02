"""Derive ordinary frame-proof declarations from signed single-scene observations.

This continuation reads registered metadata only. Actual pixels, independent
amodal review and frame evidence remain obligations of the original workers.
"""
from pathlib import Path

from render import ordinary_prop_scene_media as PM
from studio import chapter_frame_requests as FR, typed_cel_returns as C
from studio import typed_layer_requests as L, typed_plan_bindings as TP, typed_wind_requests as TW

A,PC,P,RUN,need = C.A,C.PC,C.P,C.RUN,C.need
SB = FR.SB
MODES = (*PM.MODES,SB.FRAME)


def targets(d,f,clock,ids,pins,image,pixels,skeleton):
    """Exact native parts. An out-of-view part never receives an invented mask."""
    expected = dict(fps=[int(clock['rate']),1],frame=clock['n'],i=clock['i'],shot=clock['shot'])
    bound = dict(motion=pins[ids[1]]['sha256'],camera=pins[ids[2]]['sha256'],
                 plan=pins[ids[3]]['sha256'],skeleton=skeleton,layers=f['layers'])
    need(d['format']==SB.RULES and d['kind']==SB.ACQ and d['production_release'] is False
         and d['authority']=='ACTUAL_BLIND_FULL_ACTOR_SCENE_PROP_ACQUISITION_NOT_AMODAL_OR_RELEASE'
         and d['candidate']==pins[ids[6]] and d['prop_complete']==pins[ids[7]]
         and PC.canon(d['clock'])==PC.canon(expected)
         and PC.canon({k:f[k] for k in clock})==PC.canon(clock)
         and PC.canon(d['bound_to'])==PC.canon(bound) and PC.canon(d['image'])==PC.canon(image)
         and d['pixels_sha256']==pixels and PC.hash_ok(pixels) and PC.hash_ok(image['sha256'])
         and PC.canon(d['canvas'])==PC.canon([image['width'],image['height']])
         and d['faults']==d['unknown']==[] and d['expected']['source']=='plan+projection',
         'different, stale or unresolved independent scene observation')
    parts = d['expected']['parts']
    native = {k:v for k,v in f['logical'].items() if v['kind']=='part' and v['state']!='absent'}
    aliases = f['nonactors']
    need(not f['prop_units'] and not any(x.get('unproven_role') or x['kind'] in ('prop','whole-prop')
         for x in (*f['logical'].values(),*aliases.values()))
         and set(native).isdisjoint(aliases) and len(parts)==len(d['owed'])==len(set(d['owed']))
         and set(d['owed'])=={p['id'] for p in parts}==set(native)|set(aliases),
         'omitted, duplicate or foreign scene part')
    visible,amodal = [],[]
    for part in parts:
        k,state = part['id'],part['state']
        owner = aliases[k] if k in aliases else native[k]
        need(state in ('out','visible','partial','occluded') and
             (part['actor'],part['side'])==(owner['actor'],owner['side']) and
             (state==owner['state'] and part['name']==owner['part'] if k in native else part['name']==k),
             'wrong scene actor, side or exposure')
        if state!='out':
            PM.target(d,f,k)
            amodal.append(k)
            if state!='occluded':
                visible.append(k)
    need(type(d['associated']) is dict and set(d['associated'])==set(visible)
         and all(d['associated'][k]['runs'] for k in visible)
         and len({d['associated'][k]['region'] for k in visible})==len(visible),
         'missing, repeated or unexpected associated region')
    return visible,amodal


def declarations(project,home,graph,scene,ids,frames,outputs,records):
    """Build a topologically ordered batch. No declaration is an approval."""
    owners = {o['id']:(s,o) for s,group in graph[1].items() for o in group}
    rows = {}
    for mode in MODES:
        row, = [r for r in scene['orders'] if r['role']==mode]
        need(row['coordinator']==mode and row['many'] and row['applicable']
             and row['department']=='visual-qc' and dict(row['kinds'])=={mode:1}
             and PC.hash_ok(row['order_sha256']),'foreign frame materialization order')
        rows[mode] = row
    acq, = [r for r in scene['orders'] if r['role']==SB.ACQ]
    _,pending,actual = FR._declare(project,home,acq,ids,frames)
    need(scene['props']==[] and not pending and outputs==actual and set(outputs)==set(records)
         and PC.canon(frames)==PC.canon([f for group in FR.clocks(scene).values() for f in group]),
         'missing, foreign or out-of-order scene acquisitions')
    existing = {s for s,o in owners.values() if o['kind'] in MODES}
    proposals = []
    for clock,ai in zip(frames,outputs):
        d,f,visible,amodal,plate,catalog = records[ai]
        masks = []
        def propose(mode,parents,logical=None):
            row = rows[mode]
            sid = 'frame-'+PC.digest([row['id'],row['order_sha256'],parents,clock,logical])[:36]
            need(sid not in owners or owners[sid][0]==sid,'foreign frame output owner')
            params = dict(output_id=sid)
            if mode==SB.FRAME:
                SB.groups(owners,parents,mode)
                params['clock'] = clock
                o = SB.declaration(mode,sid,clock)
            else:
                o = PM.declaration(mode,sid,d,f,logical)
                params.update({k:o[k] for k in ('draws','shot','fps','frame','logical')})
                if mode!=PM.JOB:
                    masks.append((dict(id=sid,kind=mode),o))
            deps = [owners[i][0] for i in parents]
            need(len(set(deps))==len(deps),'aliased scene proof parent')
            proposals.append(dict(id=sid,mode=mode,needs=deps,inputs=parents,params=params))
            owners[sid] = sid,o
            return sid
        base = [ai,ids[6]]
        for k in visible:
            propose(PM.VISIBLE,base,k)
        for k in amodal:
            job = propose(PM.JOB,base,k)
            propose(PM.AMODAL,[*base,job],k)
        propose(PM.PLATE,[*base,plate,catalog],'empty-plate')
        PM.mask_roster(d,f,masks)
        propose(SB.FRAME,[*ids[:-1],ai,*(o['id'] for _,o in masks)])
    wanted = {q['id'] for q in proposals}
    need(len(wanted)==len(proposals) and existing==wanted.intersection(graph[0]),
         'omitted, duplicate or foreign frame materialization')
    return TW._replay(project,home,graph,proposals,[])


def frame(d,f,clock,ids,pins,image,pixels,skeleton,plates,ledger_row,props):
    visible,amodal = targets(d,f,clock,ids,pins,image,pixels,skeleton)
    bg, = [x for x in f['logical'].values() if x['kind']=='background']
    plate = plates[bg['source']['id']]
    pi,ci = plate['asset']['id'],plate['catalog']['id']
    need(plate['asset']==pins[pi] and plate['catalog']==pins[ci]
         and bg['source']==SB.NL.pin(pins[pi]) and bg['catalog']==SB.NL.pin(pins[ci])
         and PC.canon(ledger_row['clock'])==PC.canon(clock)
         and [r['id'] for r in ledger_row['layers']]==f['actual_order']
         and len(f['actual_order'])==len(f['logical']),'foreign current plate or ledger')
    PM.empty_plate_scope(d,dict(context=dict(req=props)),f,pins[pi],pins[ci],plate['plate'],ledger_row)
    return d,f,visible,amodal,pi,ci


def _records(m,scene,roles,z,ids,frames,outputs,pins,metadata):
    from finish.semantic_raster_binding import Exposure
    artifacts = m.d['artifacts']
    qi,mi,_,pi,li,ri,ci,oi,cap = ids
    q,motion,picture,ledger,props,candidate,complete,x = map(metadata,
        (qi,mi,pi,li,ri,ci,oi,z['xsheet']))
    need(ledger['prop_measurements']==props['declarations']==complete['units']==[]
         and FR._check_frames(scene,q,ledger,props,candidate,complete)==frames,
         'missing exact empty scene roster')
    ret = z['cel_returns']
    jobs = metadata(SB.RP.one(P.JOB_KIND,artifacts[ret],m))
    for role,key in [('motion','movement'),('camera','camera'),('xsheet','xsheet'),('plan','layerplan')]:
        need(jobs['inputs'][role]==pins[q['inputs'][key]['id']],'foreign cel work order')
    Exposure(x).workorder(q,jobs)
    def lookup(cid,returned):
        need(returned==ret and cid in pins,'foreign returned drawing')
        return SB.CVR.job_for(artifacts[cid],dict(format=SB.CEL.JOBS,jobs=jobs['jobs']))
    native = SB.NL.scopes(q,motion,x,picture,ledger,artifacts,li,qi,lookup,prop_ledger=True)
    need(set(native)=={(c['rate'],c['n']) for c in frames},'wrong native roster')
    plates = {p['asset']['id']:p for p in L._plates(scene,z,roles,pins,metadata(roles['background_catalog']))}
    skeleton = {a:x['sha256'] for a,x in motion['skeletons'].items()}
    # Only auxiliary recipes, stage and plan JSON can be opened by aliases.
    # Paint records supply pins, never paths or decoded samples.
    rec = {}
    for i,pin in pins.items():
        if pin['kind']==SB.NNO.OA.PAINT:
            rec[i] = None,artifacts[i]
        elif pin['kind'] in (SB.NNO.OA.RECIPE,'plan-2','stage',SB.NRA.CAP):
            path = m.file(i)
            need(path.suffix=='.json' and path.resolve()==path and path.is_relative_to(m.root)
                 and path.stat().st_nlink==1,'foreign registered JSON')
            rec[i] = path,artifacts[i]
    capability = SB.NRA.cap_scope(m,rec,cap)
    records = {}
    for clock,i in zip(frames,outputs):
        C._witness(m,i,'scene-acquisition','OPS-01')
        d = metadata(i)
        obs = d['observed']
        need(SB.NRA.digest(obs) in SB.NRA.LIVE
             and obs['observer']==dict(name=capability['name'],version=capability['version'])
             and SB.SW.current_trust(obs,dict(picture_sha256=d['image']['sha256'],
                 pixels_sha256=d['pixels_sha256']),d['clock'],d['bound_to'],d['owed'])[0],
             'current production observation required')
        r,n = clock['rate'],clock['n']
        f = native[r,n]
        f['nonactors'],holds = SB.NNO.aliases(f,rec)
        need(not holds,'unresolved auxiliary evidence')
        row = candidate['rates'][r][n]
        path = (m.file(ci).parent/row['path']).relative_to(m.root).as_posix()
        image = dict(path=path,sha256=row['image_sha256'],width=row['width'],height=row['height'])
        records[i] = frame(d,f,clock,ids,pins,image,row['decoded_bgr_sha256'],skeleton,
                           plates,ledger['rates'][r][n],props)
    return records


def after_acquisitions(m,project,home,base_sha,stages,graph,scope,orders,roles,z,ids,frames,outputs):
    """Only after typed_frame_requests has replayed the current acquisition batch."""
    phase = 'Current signed independent frame acquisitions required before scene masks.'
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
             and orders['profile']['source_mode']=='typed-text'
             and scene['props']==roles['environment_props']==[],phase)
        TP._match_scene(row,scene,orders['profile'])
        FR.DS.contract(scene,orders['profile'])
        local = FR._graph(project,home)
        by,owners,selected,guards = local
        existing = [i for i,(_,o) in owners.items() if o['kind'] in MODES]
        need({i for i,(_,o) in owners.items() if o['kind']==SB.ACQ}==set(outputs)
             and all(owners[i][0] in scope['auxiliary'] for i in [*outputs,*existing]),phase)
        checked = [*outputs,*existing]
        pins = A._current(m,project,base_sha,stages,graph,checked)
        need(FR._parents(local,z,None,pins[ids[-1]],pins,m.d['artifacts'],typed_scene=scene)[0]==ids,phase)
        def metadata(i):
            sid,o = owners[i]
            mode = RUN.coordinator_mode(by[sid])
            a = C.RI.current(m,i,o['kind'])
            need(P.pin(a)==pins[i] and m.file(i).stat().st_nlink==1
                 and m.file(i).is_relative_to(m.root),'changed or linked metadata')
            if mode in RUN.MEDIA_MODES:
                with A.MA.stage_scope(m,project,mode,by[sid]['makes']):
                    A.MA.active(mode)
                    return C.RI.metadata(m,a)
            return C.RI.metadata(m,a)
        phase = 'Current full-frame observations, exact native parts and approved same-camera plates required.'
        records = _records(m,scene,roles,z,ids,frames,outputs,pins,metadata)
        phase = 'Exact independent visible, amodal and empty-plate evidence and scene frame proofs required.'
        doc,pending,_ = declarations(project,home,graph,scene,ids,frames,outputs,records)
        for i in existing:
            mode = owners[i][1]['kind']
            if mode==SB.FRAME:
                C._witness(m,i,'scene-frame','OPS-02')
            else:
                C._witness(m,i,PM.GATES[mode],PM.FINDINGS[mode])
        need(A._current(m,project,base_sha,stages,graph,checked)==pins,phase)
        A.MA.active(A.MODE)
        if not pending:
            from studio import typed_scene_clip_requests as clips
            return clips.after_frames(m,project,home,base_sha,stages,graph,scope,
                                      orders,roles,z,ids,frames,outputs)
        return doc,pending,[dict(scope=scene['scene'],reason=phase)]
    except P.Hold as error:
        if 'nonzero retained' in str(error):
            phase = 'Independent empty composite retaining nonzero set, shadow or effects required.'
    except (ValueError,TypeError,IndexError,KeyError,AttributeError,OSError,A.D.Blocked,
            RUN.Invalid,A.D.CEL.Hold,A.MA.Refused):
        pass
    return project,[],[dict(scope='typed-frame-proof',reason=phase)]
