"""Distinct independent whole-prop scene media evidence; future signed private stages.
Actual full-frame visible pixels from blind acquisition, actor amodal only from
separately enrolled manual independent evaluator, prop amodal from current OPA
actual independent source-view proof. Empty plate only if independently approved
same-camera source contains no actor/prop and no other nonzero kept layers.
No actual execution is enabled by this module or its tests."""
from pathlib import Path
from finish import production_cels as PC,production_cel_worker as CW
from render import ordinary_prop_scene_bridge as B,native_render_media_worker as N,ordinary_prop_amodal as OPA,ordinary_prop_proof as PP,raster_provenance as RPV,native_layer_provenance as NL,proof_on_record as RP
from assets import historical_character_archive as HA
from motion import worker as W,preview_visual as PV
from studio import media_authority as MA
WORKER='render/ordinary_prop_scene_media.py';RULES='ordinary-prop-scene-media-1'
VISIBLE=B.VISIBLE;JOB=B.AMODAL_JOB;AMODAL=B.AMODAL;PLATE=B.PLATE
MODES=(VISIBLE,JOB,AMODAL,PLATE)
GATES={VISIBLE:'observer-delivery',JOB:'amodal-job',AMODAL:'independent-amodal',PLATE:'plate-replay'}
FINDINGS={VISIBLE:'OPSM-01',JOB:'OPSM-02',AMODAL:'OPSM-03',PLATE:'OPSM-04'}
REVIEW=N.REVIEW;REVIEW_RULE=N.REVIEW_RULE
need=PC.need;wait=PC.wait

def target_draws(d,scope,mode,logical):
    # JOB and AMODAL share logical domain but never artifact ID, path or hash.
    role='amodal' if mode in (JOB,AMODAL) else 'visible' if mode==VISIBLE else 'empty-plate'
    h=PC.digest(dict(format=RULES,candidate=d['candidate'],prop_complete=d['prop_complete'],clock=d['clock'],role=role,logical=logical))
    if mode==PLATE:need(logical=='empty-plate','foreign empty-plate logical');return dict(actor='set',side='C',part=logical,item=h)
    x=scope.get('nonactors',{}).get(logical) or scope['logical'].get(logical);need(x is not None,'unknown current logical part')
    return dict(actor=x.get('actor') or 'set',side=x.get('side') or 'C',part=x.get('part') or logical,item=h)

def declaration(mode,id,d,scope,logical):
    need(mode in MODES and PC.AD.ident(id),'foreign exact prop scene mask stage')
    z=target_draws(d,scope,mode,logical);c=d['clock'];r=c['fps'][0];i=c['i'];n=c['frame'];need(type(r) is type(i) is type(n) is int and r in (24,48,60) and c['fps']==[r,1] and i==n*(240//r),'foreign mask native clock')
    return dict(id=id,kind=mode,path=id+'/'+mode+'-'+z['item']+('.json' if mode==JOB else '.png'),draws=z,shot=c['shot'],frames=[i,i+1],fps=r,frame=n,logical=logical)

def current(c,m,rec,ai,o):
    d=B.read_current(c,m,rec,ai);a=rec[ai][1];ao=B.output_decl(c,ai,B.ACQ)
    selected=[i for i in PC.selected(a) if rec[i][1]['kind']!='code'];j=B.scope(c,m,rec,selected,PC.guarded(a),ao);scope=j['scope']
    need(o==declaration(o['kind'],o['id'],d,scope,o['logical']),'foreign exact prop scene materialization clock/logical/candidate')
    need(d['image']==j['image'] and d['clock']==j['clock'] and d['pixels_sha256']==j['pixels_sha256'],'actual independent full scene acquisition changed')
    wait(not d['faults'] and not d['unknown'],'whole-scene independent visible observation unresolved')
    return d,j,scope

def target(d,scope,logical):
    e=[x for x in d['expected']['parts'] if x['id']==logical];need(len(e)==1 and logical in d['owed'],'foreign independent expected part')
    l=scope.get('nonactors',{}).get(logical) or scope['logical'].get(logical);need(l is not None,'foreign actual logical scope')
    wait(e[0]['state'] in ('visible','partial','occluded'),'out/unknown part owes no fabricated visible or amodal pixels')
    return e[0],l

def actual_visible(d,scope,logical):
    e,l=target(d,scope,logical);runs=N.observed_runs(d,logical,d['canvas'])
    wait(e['state'] in ('visible','partial'),'occluded part cannot get invented visible mask')
    if l['kind']=='whole-prop':wait(PV.iou(runs,l['independent']['answer']['prop_visible'])>=.95,'whole scene blind prop region conflicts with independent source-view prop observation')
    return runs

def job_data(c,m,rec,d,j,scope,logical,ai):
    e,l=target(d,scope,logical);need(l['kind']!='whole-prop','whole-prop amodal must use separately acquired OPA proof, not redundant actor evaluator')
    ids=j['context']['ids'];allowed=dict(flattened_candidate=d['image'],geometry={k:PC.pin(rec[ids[k]][1]) for k in ('motion','camera','picture-plan')})
    # Independent source views and approved source geometry only. No candidate
    # layers, alpha, masks, observer regions or expected silhouette are inputs.
    if l['kind']=='part':allowed['design']=N.expected_source_views(m,rec,l)
    else:allowed['nonactor']=N.nonactor_source_inputs(m,c,rec,l,scope)
    return dict(format=RULES,kind=JOB,clock=d['clock'],canvas=d['canvas'],candidate=d['candidate'],prop_complete=d['prop_complete'],acquisition=PC.pin(rec[ai][1]),logical=logical,allowed_inputs=allowed,expected_visibility=dict(state=e['state'],occluded_by=e['occluded_by']),visible_runs=actual_visible(d,scope,logical) if logical in d['associated'] else [],hidden_region_resolution_required=True,authority='INDEPENDENT_EXPECTED_AMODAL_WORK_ORDER_ONLY_NO_RENDERER_ALPHA',production_release=False)

def prop_amodal(d,scope,logical,proof_pin):
    e,l=target(d,scope,logical);need(l['kind']=='whole-prop','whole-prop proof cannot supply actor or set amodal')
    a=l['independent'];need(a['proof']==proof_pin and proof_pin['kind']==OPA.PROOF,'foreign exact independent prop source-view proof')
    p=a['answer'];runs=PV.runs_valid(p['prop_amodal'],d['canvas'][0]*d['canvas'][1]);need(runs and PV.area(runs)==a['measured']['amodal_pixels'],'whole prop amodal independently measured roster differs')
    if logical in d['associated']:actual_visible(d,scope,logical)
    else:wait(e['state']=='occluded' and not p['prop_visible'],'missing actual independently visible prop region')
    return runs

def empty_plate_scope(d,j,scope,plate_pin,catalog_pin,plate,ledger_row):
    """Pure source selection; no erased final image or hidden prop assumption."""
    b=[l for l in scope['logical'].values() if l['kind']=='background'];need(len(b)==1,'exact only one approved actor/prop free background')
    bg=b[0];need(bg['source']['id']==plate_pin['id'] and bg['source']['sha256']==plate_pin['sha256'] and bg['catalog']['id']==catalog_pin['id'] and bg['catalog']['sha256']==catalog_pin['sha256'],'foreign exact source plate or catalog')
    need((plate['guide_shot'],plate['guide_i'])==(scope['shot'],scope['i']) and plate['role']=='background-only' and plate['actor_placeholders'] is False and plate['size']==d['canvas'],'wrong same-camera actor-free approval')
    # The actual whole-prop source faces are separately supplied. A background
    # which declares them is not an independently actor/prop-free source plate.
    faces={f for p in j['context']['req']['frames'] if p['clock']['rate']==scope['rate'] and p['clock']['n']==scope['n'] for u in p['props'] for f in u['scope']['faces']}
    wait(not faces.intersection(plate['surfaces']),'approved background already contains prop source geometry; not empty')
    layers={x['id']:x for x in ledger_row['layers']};need(set(layers)==set(scope['logical']),'exact actual ordered layers required')
    for k,l in scope['logical'].items():
        if l['kind'] not in ('background','part','prop'):
            wait(layers[k]['measurement']['all_zero'] is True,'independent composite of nonzero retained static set/shadow/effects not available; cannot pretend background alone is exact empty baseline')
    return bg

def derive(c,m,rec,selected,guards,o,mode):
    MA.active(*B.READ_MODES);PC.approved(c,m,[*selected,*guards]);by={}
    for i in selected:
        if rec[i][1]['kind']!='code':by.setdefault(rec[i][1]['kind'],[]).append(i)
    need(all(len(v)==1 for v in by.values()) and {B.ACQ,PP.CANDIDATE}<=set(by),'exact independent full prop scene ACQ+candidate required')
    ci=by[PP.CANDIDATE][0];ai=by[B.ACQ][0];d,j,scope=current(c,m,rec,ai,o)
    need(d['candidate']==PC.pin(rec[ci][1]),'foreign current actual prop candidate')
    logical=o['logical']
    if mode==VISIBLE:
        need(set(by)=={B.ACQ,PP.CANDIDATE},'wrong visible mask selected roles');return N.mask_png(actual_visible(d,scope,logical),d['canvas'],VISIBLE)
    if mode==JOB:
        need(set(by)=={B.ACQ,PP.CANDIDATE},'wrong independent actor amodal job scope');return W.canon(job_data(c,m,rec,d,j,scope,logical,ai))+b'\n'
    if mode==AMODAL:
        _,l=target(d,scope,logical)
        if l['kind']=='whole-prop':
            need(set(by)=={B.ACQ,PP.CANDIDATE,OPA.PROOF},'wrong exact whole-prop amodal selected roles');pi=by[OPA.PROOF][0]
            runs=prop_amodal(d,scope,logical,PC.pin(rec[pi][1]))
        else:
            need(set(by)=={B.ACQ,PP.CANDIDATE,JOB},'wrong exact independent actor amodal selected roles');ji=by[JOB][0];a=rec[ji][1]
            declared_for(c,m,ji,JOB);job=RPV.jd(rec,ji);need(PC.same(job,job_data(c,m,rec,d,j,scope,logical,ai)),'stale/foreign independently supplied actor/scene amodal work order')
            # Shared signed packet mechanism requires real enrolled distinct
            # evaluator and reviewer; candidate/job bytes explicitly bound.
            runs,_=N.approved_packet(m,job,a)
            v=N.signed(m,a,REVIEW,REVIEW_RULE,'reviewer');evaluator=v['evidence'][0]['packet']['receipt']['evaluator']
            wait(evaluator!=d['observed']['observer']['name'],'independent expected-amodal evaluator cannot be same actual flattened scene observer')
            N.copied_alpha(runs,N.actual_alpha_runs(rec,l['raster']['id'],d['canvas'],mode=AMODAL),job)
        return N.mask_png(runs,d['canvas'],AMODAL)
    need(mode==PLATE and set(by)=={B.ACQ,PP.CANDIDATE,'plate','background-plate-catalog'},'exact independently approved empty plate selected roles')
    pi,di=by['plate'][0],by['background-plate-catalog'][0]
    from policy import POLICY
    catalog,_=RPV.plate_catalog(m,rec,di,RPV.Context(c,POLICY));need(pi in catalog,'current exact independent plate missing from catalog')
    empty_plate_scope(d,j,scope,PC.pin(rec[pi][1]),PC.pin(rec[di][1]),catalog[pi],j['context']['ledger']['rates'][scope['rate']][scope['n']])
    return N.plate_pixels(rec,pi,scope,mode=PLATE)

def declared_for(c,m,i,mode):
    o=HA.require_read_scope(m,c.project,i,WORKER,mode)
    need(o['kind']==mode and mode in MODES,'foreign exact independent prop scene declaration');return o

def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(approved_media is True and mode in MODES,'explicit signed private materialization scope required');MA.active(mode);MA.require(m,project,mode,declared)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);raw=derive(c,live,rec,selected,guards,declared,mode)
    CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode);W.atomic_output(p,{declared['path']:raw})
    CW.snapshot_same(live,c,rec,selected,guards);need(W.sha((p/declared['path']).read_bytes())==W.sha(raw),'actual staged independent source changed')
    return dict(format=RULES,mode=mode,output={**declared,'sha256':W.sha(raw)},production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule=FINDINGS[mode]
    def f(v,msg):return [dict(rule=rule,verdict=v,entity=c.id,shot=a.get('shot') or 'all',frames=a.get('frames'),unit='independent-scene-media',units=[c.id] if v=='PASS' else [],missing=[c.id] if v!='PASS' else [],observed=str(msg)[:250],expected='exact current distinct prop scene independent acquisition and separately approved source evidence, no renderer mask substitution',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker=WORKER,checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))]
    try:
        MA.active(mode);o=declared_for(c,c.m,c.id,mode);full=PC.exact(c.m,c,c.id);rec={i:r for i,r in full.items() if i!=c.id}
        need(not a['draft'] and a['draws']==o['draws'] and a['shot']==o['shot'] and a['frames']==o['frames'],'registered prop scene scope changed')
        want=derive(c,c.m,rec,PC.selected(a),PC.guarded(a),o,mode);need(c.file.read_bytes()==want and PC.exact(c.m,c,c.id)==full,'registered exact prop scene mask bytes changed')
        return f('PASS','current exact independent source materialization only; no final artistic review')
    except (PC.Hold,N.Hold,HA.Hold,MA.Refused) as e:return f('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return f('FAIL',e)

def mask_roster(d,scope,rows):
    """Exact independently sourced part/rate/frame identity; no alias/copy."""
    visible={};amodal={};plate=None;seen=set()
    for pin,o in rows:
        k=o['kind'];logical=o['logical'];need(k in (VISIBLE,AMODAL,PLATE) and pin['kind']==k and pin['id']==o['id'] and o==declaration(k,o['id'],d,scope,logical) and pin['id'] not in seen,'foreign/duplicate distinct prop scene mask artifact')
        seen.add(pin['id'])
        if k==PLATE:
            need(plate is None,'duplicate same-camera independent empty plate');plate=pin
        else:
            out=visible if k==VISIBLE else amodal;need(logical not in out,'duplicate exact logical role');out[logical]=pin
    owed={x['id'] for x in d['expected']['parts'] if x['state'] in ('visible','partial','occluded')}
    need(set(visible)==set(d['associated']),'missing/extra independently observed visible part')
    wait(set(amodal)==owed and plate is not None,'missing complete independently sourced amodal and empty plate coverage')
    return visible,amodal,plate

def frame_record(c,m,rec,selected,guards,o):
    MA.active(B.FRAME);by=B.groups(rec,selected,B.FRAME);PC.approved(c,m,[*selected,*guards]);ai=by[B.ACQ][0];d=B.read_current(c,m,rec,ai)
    ao=B.output_decl(c,ai,B.ACQ);ac=rec[ai][1];j=B.scope(c,m,rec,[i for i in PC.selected(ac) if rec[i][1]['kind']!='code'],PC.guarded(ac),ao);scope=j['scope']
    need(o==B.declaration(B.FRAME,o['id'],B.clock(o)) and d['clock']==j['clock'] and d['clock']==dict(shot=o['shot'],frame=o['frame'],i=o['frames'][0],fps=[o['fps'],1]),'foreign current full frame evidence native scope')
    for k in B.COMMON:need(by[k]==[j['context']['ids'][k]],'foreign current prop frame source role '+k)
    wait(not d['faults'] and not d['unknown'],'independent actual full frame observation unresolved')
    entries=[]
    for t in (VISIBLE,AMODAL,PLATE):
        for i in by.get(t,[]):
            a=rec[i][1];dec=declared_for(c,m,i,t);B.live_gate(m,rec,i,GATES[t],RULES,[FINDINGS[t]])
            need(set((ai,j['context']['ids'][PP.CANDIDATE]))<=set(PC.selected(a)) and a['draws']==dec['draws'],'foreign candidate/acquisition selected mask source')
            entries.append((PC.pin(a),dec))
    vi,am,plate=mask_roster(d,scope,entries)
    def ref(pin):
        i=pin['id'];p,a=rec[i];need(pin==PC.pin(a) and p.resolve()==p and p.is_file() and m.root in p.parents and p.stat().st_nlink==1,'actual exact independent frame media path');return dict(path=p.relative_to(m.root).as_posix(),sha256=a['sha256'])
    vrefs={k:ref(p) for k,p in vi.items()};arefs={k:ref(p) for k,p in am.items()}
    p=m.root/d['image']['path'];raw=RP.safe_bytes(p,RP.MAX_PNG);px=RP.decode_png(raw,d['canvas'],'frame');need(W.sha(raw)==d['image']['sha256'] and W.sha(px.tobytes())==d['pixels_sha256'],'current actual candidate image changed')
    # Whole prop and finite nonactor source geometry/color checks use the
    # independent masks, not renderer alpha. Main actor topology/face/hand
    # final independent review remains separately required.
    from render import native_nonactor_observation as NNO
    non=NNO.check_masks(m.root,d['canvas'],j['nonactor_geometry'],vrefs,arefs,j['source_pixels'],px)
    return dict(format=B.RULES,kind=B.FRAME,clock=d['clock'],canvas=d['canvas'],image=d['image'],pixels_sha256=d['pixels_sha256'],candidate=d['candidate'],prop_complete=d['prop_complete'],acquisition=PC.pin(ac),bound_to=d['bound_to'],expected=d['expected'],visible=vi,amodal=am,plate=plate,visible_refs=vrefs,amodal_refs=arefs,plate_ref=ref(plate),nonactor_proof=non,authority='CURRENT_INDEPENDENT_FULL_SCENE_MASK_AND_SOURCE_SCOPE_ONLY_NOT_FINAL_ACTOR_SEMANTIC_APPROVAL',production_release=False)

REGISTRY=[dict(token='FINDINGS',id=r,family='ordinary-prop-scene-media',department='render',purpose=p,applies_to=['studio'],inputs=[B.ACQ,PP.CANDIDATE,VISIBLE,JOB,AMODAL,PLATE],unit='frame-evidence',tolerance='exact actual independent visible/amodal/empty plate scope, no renderer-derived mask accepted as independent',tolerance_source='current distinct observer source/job/spec and signed review',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual independently enrolled observer and authorized current source media not available',faults=['f_ordinary_prop_scene_media:test_foreign_duplicate_missing_mutation','f_ordinary_prop_scene_media:test_prop_masks_are_not_actor_masks','f_ordinary_prop_scene_media:test_hidden_prop_requires_actual_independent_evidence','f_ordinary_prop_scene_media:test_empty_plate_requires_actual_independent_source','f_ordinary_prop_scene_media:test_no_media_scope_never_reads']) for r,p in [('OPSM-01','exact independent observed visible unit mask'),('OPSM-02','distinct independently reviewed actual source amodal work'),('OPSM-03','actual independent amodal unit shape and depth evidence'),('OPSM-04','exact approved independent empty same-view plate, no erased render')]]
