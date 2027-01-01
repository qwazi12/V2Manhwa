"""Independent native final mask/empty-plate materialization.

Visible masks come only from current independent blind acquisition. Amodal
requires separately enrolled external evaluator + distinct reviewer, exact
approved geometry/design input roster, no rendered-layer alpha as source.
Empty plate is exact independently approved opaque background for this camera
and tick only, not a fabricated empty render. No model invocation here.
"""
from pathlib import Path
from types import MappingProxyType
import re
from render import native_render_assets as NA,native_layer_provenance as NL,raster_provenance as RPV,proof_on_record as P
from finish import production_cels as PC,production_cel_worker as CW,cel_visual_review as CVR,cel_on_record as CEL
from motion import worker as W,preview_visual as PV
from studio import media_authority as MA,signer as SG
from studio.art_terminal_verifier import signed
from manifest import Manifest
WORKER='render/native_render_media_worker.py'
ACQ='native-render-visible-acquisition';JOB='native-render-amodal-job';MODES=(NA.VISIBLE,JOB,NA.AMODAL,NA.PLATE)
VISIBLE_RULE='native-render-visible-delivery-2';JOB_RULE='native-render-amodal-job-2';AMODAL_RULE='native-render-independent-amodal-2';PLATE_RULE='native-render-empty-plate-replay-1'
REVIEW='native-amodal-packet-review';REVIEW_RULE=REVIEW+'-1';PACKET='native-independent-amodal-packet-2'
EVALUATORS=MappingProxyType({})
class Hold(ValueError):pass
def need(ok,msg):
    if not ok:raise ValueError(msg)
def wait(ok,msg):
    if not ok:raise Hold(msg)
def one(rec,ids,kind):
    h=[i for i in ids if rec[i][1]['kind']==kind];need(len(h)==1,'exact selected '+kind+' required');return h[0]
def read(rec,i):return RPV.jd(rec,i)
def declaration(mode,id,scope,logical):
    need(mode in MODES and PC.AD.ident(id) and scope['rate'] in ('24','48','60'),'exact native source evidence output')
    kind=NA.AMODAL if mode==JOB else mode;draws=NA.expected_draws(scope,kind,logical)
    return dict(id=id,kind=mode,path=mode+'-'+draws['item']+('.json' if mode==JOB else '.png'),draws=draws,shot=scope['shot'],frames=[scope['i'],scope['i']+1],fps=int(scope['rate']),frame=scope['n'],logical=logical)
def declaration_shape(mode,o):
    need(type(o) is dict and set(o)=={'id','kind','path','draws','shot','frames','fps','frame','logical'} and mode in MODES and o['kind']==mode and PC.AD.ident(o['id']) and type(o['fps']) is int and o['fps'] in (24,48,60) and type(o['frame']) is int and o['frame']>=0 and type(o['frames']) is list and len(o['frames'])==2 and type(o['frames'][0]) is int and o['frames'][0]>=0 and o['frames'][1]==o['frames'][0]+1 and type(o['logical']) is str and o['logical'] and type(o['shot']) is str and o['shot'],'exact native frame evidence declaration')
    d=o['draws'];need(type(d) is dict and set(d)=={'actor','side','part','item'} and d['side'] in ('L','R','C') and W.ishex(d['item']) and o['path']==mode+'-'+d['item']+('.json' if mode==JOB else '.png'),'wrong exact native frame evidence path')
    return o
def metadata_scope(c,m,rec,direct,o):
    non=[i for i in direct if rec[i][1]['kind']!='code'];kinds=('bloodshot-render-candidate','motion','camera','picture-plan','bloodshotlayers')
    ids={k:one(rec,non,k) for k in kinds}
    fn=getattr(NL,'live_scope',None);wait(callable(fn),'independent exact native frame scope unavailable')
    scopes=fn(c,m,rec,non,rec[ids['picture-plan']][0],rec[ids['motion']][0],rec[ids['camera']][0])
    scope=scopes.get((str(o['fps']),o['frame']));need(scope and scope['i']==o['frames'][0] and scope['shot']==o['shot'],'foreign current rate/frame/native tick')
    need(o==declaration(o['kind'],o['id'],scope,o['logical']),'wrong exact candidate-derived logical scope/role')
    return ids,scope
def acquired(c,m,rec,ai):
    from render import native_render_acquisition as AQ
    try:d=AQ.read_current(c,m,rec,ai)
    except AQ.Hold as e:raise Hold(str(e)) from e
    need(d['format']==AQ.ACQ_RULE,'wrong independent acquisition format')
    return d
def scope_from_acquisition(c,m,rec,ai,o):
    d=acquired(c,m,rec,ai);direct=PC.selected(rec[ai][1]);ids,scope=metadata_scope(c,m,rec,direct,o)
    need(d['clock']==dict(shot=scope['shot'],frame=scope['n'],i=scope['i'],fps=[int(scope['rate']),1]) and d['image']==scope['candidate_image'] and d['canvas']==[scope['candidate_image']['width'],scope['candidate_image']['height']],'actual independent acquisition clock/candidate mismatch')
    return d,ids,scope
def observed_runs(d,logical,canvas):
    x=d['associated'].get(logical)
    wait(type(x) is dict and isinstance(x.get('runs'),list) and bool(x['runs']),'logical visible region not independently resolved; no invented empty mask')
    return PV.runs_valid(x['runs'],canvas[0]*canvas[1])
def mask_png(runs,canvas,mode):
    MA.active(mode)
    import cv2,numpy as np
    w,h=canvas;need(type(w) is int and type(h) is int and 0<w<=3840 and 0<h<=2160,'bounded exact canvas')
    x=np.zeros(w*h,np.uint8)
    for start,n in PV.runs_valid(runs,w*h):x[start:start+n]=255
    ok,b=cv2.imencode('.png',x.reshape(h,w),[cv2.IMWRITE_PNG_COMPRESSION,9]);need(ok,'independent mask encoding refused')
    return b.tobytes()
def expected_source_views(m,rec,logical):
    # Independently locked C2 source viewpoints only; never final cel/raster.
    source=logical['source'];ri=logical['return_set']['id'];ca=rec[source['id']][1]
    jid=one(rec,PC.selected(rec[ri][1]),PC.JOB_KIND);jset=read(rec,jid);j=CVR.job_for(ca,PC.numeric_view(jset))
    dp=j['design'];pid=dp['id'];need(pid in rec and PC.pin(rec[pid][1])==dp,'foreign approved actor design pack')
    D=read(rec,pid);V=D['source_views'];rows=list(V['turnarounds'].values())+list(V['expressions'].values())+V['hands'];allowed=[]
    anc=m._upstream(pid)
    for r in rows:
        hits=[i for i in anc if i in rec and rec[i][1]['kind']=='design-view-materialized' and rec[i][1]['sha256']==r['sha256']]
        wait(len(hits)==1,'independent exact approved design viewpoint unavailable; no terminal layer source')
        allowed.append(PC.pin(rec[hits[0]][1]))
    need(len({p['id'] for p in allowed})==len(allowed),'same actual view duplicated across independent source roles')
    return dict(pack=dp,views=sorted(allowed,key=lambda p:p['id']))
def nonactor_shape(logical,doc,source):
    """Pure exact relevant source geometry, never paint/renderer alpha/masks.
    Source proof pins are independently replayed by nonactor_source_inputs."""
    kind=logical['kind'];style=doc['style'];g=doc['geometry']
    need(kind in ('set','prop','dust','shadow') and logical['id'] and logical['source_material'] not in (None,'unknown','not stated',''),'unknown exact nonactor source/material')
    out=dict(kind=kind,logical=logical['id'],material=logical['source_material'],source_plan=logical['source_plan'],source_stage=logical['source_stage'])
    if kind in ('set','prop'):
        need(style['mode']=='same-view-set' and g['surface']==logical['surface'] and g['surface'] in g['surfaces'],'wrong exact static source surface')
        wait(source is not None and logical['surface'] in source['surfaces'],'same-view independently approved source surface unavailable')
        if kind=='prop':
            wait(source.get('prop',{}).get('source_object')==logical['source_object'],'static narrative prop requires separately approved exact native prop source, not background pixels')
        out.update(source_object=logical['source_object'],surface=logical['surface'],geometry=dict(surface=g['surface'],finite_surface=g['surfaces'][g['surface']]),source_art=source)
    elif kind=='dust':
        need(style['mode']=='finite-foreground-dust' and source is None,'foreign exact dust source')
        p=[v for v in g['primitives'] if v['id']==logical['source_track']]
        styles=[v for v in style['particles'] if v['id']==logical['source_track']]
        need(len(p)==len(styles)==1 and styles[0]['material_source']==logical['source_material'],'wrong exact source dust track/material')
        out.update(source_track=logical['source_track'],geometry=dict(primitive='sphere',center=p[0]['center'],radius=p[0]['radius']),source_art=None)
    else:
        need(style['mode']=='hard-directional-shadow' and logical['caster']==g['actor'] and logical['surface']==g['receiver'] and g['receiver'] in g['surfaces'],'wrong exact source shadow caster/receiver')
        wait(source is not None and logical['surface'] in source['surfaces'],'independently approved shadow receiver source absent')
        out.update(caster=logical['caster'],source_object=logical['source_object'],surface=logical['surface'],geometry=dict(receiver=g['receiver'],surfaces=g['surfaces'],body=g['body'],style=style),source_art=source)
    return out

def nonactor_source_inputs(m,c,rec,logical,scope):
    from render import ordinary_auxiliary as OA
    rid=logical['recipe']['id'];a=rec[rid][1];need(a['kind']==OA.RECIPE and NL.pin(a)==logical['recipe'],'stale exact approved auxiliary recipe')
    doc=OA.current_recipe(c,m,rec,rid)
    need(doc['clock']==dict(shot=scope['shot'],i=scope['i']) and doc['size']==[scope['candidate_image']['width'],scope['candidate_image']['height']],'wrong native nonactor source clock/canvas')
    need(doc['input']['plan-2']==logical['source_plan'] and doc['input']['stage']==logical['source_stage'],'wrong current source plan/stage')
    source=None
    if doc['source'] is not None:
        from policy import POLICY
        pi=doc['source']['plate']['id'];ci=doc['source']['catalog']['id'];cat,_=RPV.plate_catalog(m,rec,ci,RPV.Context(c,POLICY))
        need(pi in cat and doc['source']['plate']==RPV.pin(rec[pi][1]) and doc['source']['catalog']==RPV.pin(rec[ci][1]),'foreign exact independent source plate')
        row=cat[pi];need((row['guide_shot'],row['guide_i'])==(scope['shot'],scope['i']) and row['actor_placeholders'] is False,'source not exact same-view actor-free plate')
        # A visible static prop cannot be assumed present in an explicitly
        # prop-free background. Require the exact source surface in current
        # independently approved catalog; true separately painted props
        # remain held until the auxiliary producer selects that typed role.
        wait(logical['surface'] in row['surfaces'],'exact independent nonactor source geometry is absent from same-view plate')
        source=dict(plate=PC.pin(rec[pi][1]),catalog=PC.pin(rec[ci][1]),surfaces=row['surfaces'])
        if logical['kind']=='prop':
            # Present OA recipe carries only actual source plate/catalog, so
            # this is an explicit HOLD until the auxiliary producer consumes
            # exact independent prop artwork. Do not reinterpret background.
            pr=doc['source'].get('prop');wait(pr is not None,'separately approved same-view native prop artwork is not selected by auxiliary producer')
            from world import environment_art_returns as EA
            aid=pr['id'];need(aid in PC.selected(a) and PC.pin(rec[aid][1])==pr,'foreign or guard-only prop source')
            prop=EA.native_prop_row(rec,aid,c,m)
            need(prop['prop']['id']==logical['source_object'] and logical['surface'] in prop['surface_ids'] and (prop['use']['shot'],prop['use']['i'])==(scope['shot'],scope['i']),'foreign independent prop source/clock')
            source['prop']=dict(source_object=logical['source_object'],asset=pr,approval=prop['approval'])
    out=nonactor_shape(logical,doc,source)
    allowed=('plan-2','stage','world-directives','air-roster','air-spec','air-tracks','wind-field',OA.DESIGN)
    # Exact source metadata only. Recipe digest identifies reviewed source
    # derivation, not an accessible recipe/raster/paint file. No alpha input.
    out['source_recipe_sha256']=a['sha256'];out['source_refs']={k:doc['input'][k] for k in allowed}
    return out

def amodal_raster_id(scope,logical):
    x=scope.get('nonactors',{}).get(logical) or scope['logical'].get(logical)
    need(x is not None and x.get('raster'),'unknown actual native layer for independent post-acquisition comparison')
    return x['raster']['id']

def amodal_job(m,c,rec,selected,guards,o):
    non=[i for i in selected if rec[i][1]['kind']!='code'];ai=one(rec,non,ACQ);PC.approved(c,m,[*selected,*guards])
    d,ids,scope=scope_from_acquisition(c,m,rec,ai,o)
    need(set(non)=={ai,*ids.values()},'wrong exact independent amodal geometry selected roles')
    target=o['logical'];nonactor=scope.get('nonactors',{}).get(target);logical=nonactor or scope['logical'].get(target)
    wait(logical is not None and (nonactor is not None or logical['kind']=='part') and logical.get('state') not in ('absent','out'),'only exact current present source unit; no unsupported hidden shape')
    # Evaluator sees only flattened candidate and exact approved independent
    # geometry/source art. Internal candidate ledger and alpha stay outside.
    allowed=dict(flattened_candidate=scope['candidate_image'],geometry={k:PC.pin(rec[ids[k]][1]) for k in ('motion','camera','picture-plan')})
    if nonactor is not None:
        wait(not d.get('faults') and not d.get('unknown'),'nonactor native source/actual observation unresolved')
        allowed['nonactor']=nonactor_source_inputs(m,c,rec,logical,scope)
    else:allowed['design']=expected_source_views(m,rec,logical)
    expected=[x for x in d['expected']['parts'] if x['id']==target];need(len(expected)==1,'exact independently derived current part visibility missing')
    e=expected[0];need(type(e.get('occluded_by')) is list and e['state'] in ('visible','partial','occluded'),'unknown native visibility/occlusion scope')
    return dict(format=JOB_RULE,clock=d['clock'],canvas=d['canvas'],candidate=PC.pin(rec[ids['bloodshot-render-candidate']][1]),acquisition=PC.pin(rec[ai][1]),logical=target,allowed_inputs=allowed,expected_visibility=dict(state=e['state'],occluded_by=e['occluded_by']),visible_runs=observed_runs(d,target,d['canvas']) if target in d['associated'] else [],hidden_region_resolution_required=True,authority='INDEPENDENT_EXPECTED_AMODAL_WORK_ORDER_ONLY_NO_RENDERER_ALPHA',production_release=False)
def packet_shape(job,pin,p):
    need(type(p) is dict and set(p)=={'format','job','logical','runs','method','hidden_regions','receipt'} and p['format']==PACKET and p['job']==pin and p['logical']==job['logical'] and p['method']=='manual-independent-expected-amodal','wrong exact independent amodal packet')
    wait(p['hidden_regions']=='fully-resolved-independent','hidden silhouette not independently resolved')
    r=p['receipt'];need(type(r) is dict and set(r)=={'evaluator','key_id','event','time','sig','inputs','isolation_sha256'} and r['inputs']==job['allowed_inputs'] and W.ishex(r['isolation_sha256']),'evaluator did not receive exact flattened/approved design/guide roles only')
    w,h=job['canvas'];runs=PV.runs_valid(p['runs'],w*h);need(runs,'amodal annotation empty')
    vis=job['visible_runs'];need(not vis or PV.area(PV.intersect(runs,vis))/PV.area(vis)>=.95,'independently observed visible region not covered by amodal annotation')
    return runs
def packet_evidence(p):
    need(len(W.canon(p))<=16*1024*1024,'bounded independent amodal submission required')
    return [dict(rule=REVIEW,verdict='PASS',observed='Independent reviewer checked separately acquired exact expected amodal annotation; not renderer alpha',packet=p)]
def evaluator_facts(m,job,pin,p):
    r=p['receipt'];return SG.facts('native-independent-amodal-acquisition',project=m.project,artifact=pin['id'],version=pin['version'],fingerprint=pin['fp'],sha256=pin['sha256'],gate=REVIEW,rule_version=PACKET,decision='observed',evidence=SG.digest(dict(job=pin,logical=p['logical'],runs_sha256=W.sha(W.canon(p['runs'])),inputs=r['inputs'],isolation_sha256=r['isolation_sha256'],hidden_regions=p['hidden_regions'])),signer=r['evaluator'],key_id=r['key_id'],event=r['event'],time=r['time'])
def approved_packet(m,job,a):
    pin=PC.pin(a);v=signed(m,a,REVIEW,REVIEW_RULE,'reviewer');e=v['evidence']
    need(type(e) is list and len(e)==1 and 'packet' in e[0] and e==packet_evidence(e[0]['packet']),'exact independently reviewed packet absent')
    p=e[0]['packet'];runs=packet_shape(job,pin,p);r=p['receipt'];entry=EVALUATORS.get(r['evaluator'])
    wait(entry is not None,'no separately enrolled independent native amodal evaluator')
    need(m.trust.resolve()==SG.PINNED.resolve() and entry==dict(key_id=r['key_id'],isolation_sha256=r['isolation_sha256'],method=p['method']) and v['by']!=r['evaluator'] and v['key_id']!=r['key_id'],'evaluator/reviewer not distinct independent enrolled production identities')
    f=evaluator_facts(m,job,pin,p);need(SG.verify(f,r['sig'],m.trust,'reviewer')=='reviewer' and not SG.counts(f,r['sig'],m.trust,'reviewer',m.ledger()),'invalid current independent evaluator receipt');m.keep_events()
    return runs,dict(event=v['event'],packet_sha256=W.sha(W.canon(p)))
def copied_alpha(runs,alpha_runs,job=None):
    if runs!=alpha_runs:return
    # Exact *independently observed visible* silhouette may coincide with
    # renderer alpha only when current independent source geometry resolves
    # no occlusion; never use that equality to prove hidden shape.
    wait(job is not None and job.get('expected_visibility')=={'state':'visible','occluded_by':[]} and job.get('visible_runs')==runs,'amodal annotation pixel-identical to rendered layer alpha; independent hidden evidence ambiguous')
def plate_source(scope):
    # Non-optical baseline only: approved source background plate already
    # represents this exact camera/tick and complete empty environment.
    b=[l for l in scope['logical'].values() if l['kind']=='background']
    wait(len(b)==1 and all(l['kind'] in ('background','part') for l in scope['logical'].values()),'multiple/unsupported background, effects, prop or shadow source; cannot claim exact empty baseline')
    bg=b[0];need('source' in bg and 'catalog' in bg,'exact independently approved source plate/catalog absent')
    return bg
def empty_plate_record(scope,ids,rec,plate_pin):
    bg=plate_source(scope);removed=[l['raster']['id'] for l in scope['logical'].values() if l['kind']=='part'];kept=[bg['raster']]
    return dict(path=plate_pin['path'],sha256=plate_pin['sha256'],made_from=dict(format=PLATE_RULE,rate=scope['rate'],shot=scope['shot'],frame=scope['n'],i=scope['i'],candidate=scope['candidate'],ledger=NL.pin(rec[ids['bloodshotlayers']][1]),motion=NL.pin(rec[ids['motion']][1]),camera=NL.pin(rec[ids['camera']][1]),plan=NL.pin(rec[ids['picture-plan']][1]),source_plate=bg['source'],source_catalog=bg['catalog'],layers=kept),removed=sorted(removed))
def plate_inputs(c,m,rec,selected,guards,o):
    non=[i for i in selected if rec[i][1]['kind']!='code'];PC.approved(c,m,[*selected,*guards])
    ids,scope=metadata_scope(c,m,rec,non,o);bg=plate_source(scope);pi=one(rec,non,'plate');ci=one(rec,non,'background-plate-catalog')
    need(set(non)=={*ids.values(),pi,ci} and bg['source']==NL.pin(rec[pi][1]) and bg['catalog']==NL.pin(rec[ci][1]),'foreign/missing exact approved actor-free source roles')
    from policy import POLICY
    catalog,_=RPV.plate_catalog(m,rec,ci,RPV.Context(c,POLICY));plate=catalog[pi]
    need(plate['guide_shot']==scope['shot'] and plate['guide_i']==scope['i'] and plate['role']=='background-only' and plate['actor_placeholders'] is False and plate['size']==[scope['candidate_image']['width'],scope['candidate_image']['height']],'approved exact camera/tick actor-free plate absent')
    return ids,scope,pi
def plate_pixels(rec,pi,scope,*,mode=NA.PLATE):
    need(mode in (NA.PLATE,'ordinary-prop-scene-empty-plate'),'foreign exact plate mode');MA.active(mode)
    import cv2,numpy as np
    import rendered as RD
    raw=RPV.stable(rec,pi,P.MAX_PNG);x=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED)
    w,h=scope['candidate_image']['width'],scope['candidate_image']['height'];need(x is not None and x.dtype==np.uint8 and x.ndim==3 and x.shape[:2]==(h,w) and x.shape[2] in (3,4),'wrong independently approved source plate canvas')
    if x.shape[2]==4:need(np.all(x[:,:,3]==255),'approved empty source plate not opaque')
    base=rec[scope['candidate']['id']][0].parent;frame=base/scope['rate']/('f'+str(scope['n'])+'.png')
    candidate=P.safe_bytes(frame,P.MAX_PNG);need(P.sha(candidate)==scope['candidate_image']['sha256'],'candidate frame changed')
    src_space=RD.space(raw);dst_space=RD.space(candidate);wait(src_space is not None and dst_space is not None,'approved source/candidate exact PNG color space unavailable')
    if src_space==dst_space:return raw # exact already-approved actor-free PNG
    # Changing RGB/RGBA channels does not authorize a color/profile change.
    wait(src_space[1:]==dst_space[1:] and not src_space[1:],'different or explicit color profile needs independently approved empty plate encoding')
    header=dst_space[0][1];wait(dst_space[0][0]==b'IHDR' and len(header)==13 and header[8]==8 and header[9] in (2,6),'unsupported exact native empty plate PNG format')
    out=x[:,:,:3] if header[9]==2 else x if x.shape[2]==4 else cv2.cvtColor(x,cv2.COLOR_BGR2BGRA)
    ok,b=cv2.imencode('.png',out,[cv2.IMWRITE_PNG_COMPRESSION,9]);need(ok,'independent actor-free plate encoding refused');encoded=b.tobytes()
    wait(RD.space(encoded)==dst_space,'encoded actor-free plate color/profile differs; no fallback')
    return encoded

def actual_alpha_runs(rec,i,canvas,*,mode=NA.AMODAL):
    # Post-acquisition comparison only: never a source supplied to evaluator.
    need(mode in (NA.AMODAL,'ordinary-prop-scene-amodal-mask'),'foreign exact amodal mode');MA.active(mode)
    import cv2,numpy as np
    raw=RPV.stable(rec,i,P.MAX_PNG);x=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED);w,h=canvas
    need(x is not None and x.dtype==np.uint8 and x.shape==(h,w,4),'actual registered layer RGBA missing for copied-mask ambiguity check')
    return PV.mask_runs(x[:,:,3]>=128)
def derive(m,c,rec,selected,guards,o,mode):
    declaration_shape(mode,o);non=[i for i in selected if rec[i][1]['kind']!='code'];PC.approved(c,m,[*selected,*guards])
    if mode==JOB:return W.canon(amodal_job(m,c,rec,selected,guards,o))+b'\n'
    if mode==NA.VISIBLE:
        ai=one(rec,non,ACQ);ci=one(rec,non,'bloodshot-render-candidate');need(set(non)=={ci,ai},'exact candidate+independent actual acquisition only')
        d,ids,scope=scope_from_acquisition(c,m,rec,ai,o);need(ids['bloodshot-render-candidate']==ci,'foreign independent candidate')
        return mask_png(observed_runs(d,o['logical'],d['canvas']),d['canvas'],mode)
    if mode==NA.AMODAL:
        ji=one(rec,non,JOB);ci=one(rec,non,'bloodshot-render-candidate');need(set(non)=={ci,ji},'exact candidate+independent reviewed amodal job only')
        job=read(rec,ji);a=rec[ji][1];old=declared_for(c,m,ji,JOB)
        need(job==amodal_job(m,c,rec,PC.selected(a),PC.guarded(a),old),'stale current independently scoped amodal work order')
        ai=job['acquisition']['id'];d,ids,scope=scope_from_acquisition(c,m,rec,ai,o)
        need(ids['bloodshot-render-candidate']==ci and job['logical']==o['logical'],'foreign current amodal frame/logical part')
        runs,_=approved_packet(m,job,a)
        copied_alpha(runs,actual_alpha_runs(rec,amodal_raster_id(scope,o['logical']),job['canvas']),job)
        return mask_png(runs,job['canvas'],mode)
    ids,scope,pi=plate_inputs(c,m,rec,selected,guards,o)
    return plate_pixels(rec,pi,scope)
def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(approved_media is True and mode in MODES,'explicit current signed independent media materialization required')
    MA.active(mode);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    raw=derive(live,c,rec,selected,guards,declared,mode);CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode)
    W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==W.sha(raw),'staged independent mask/plate bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(mode=mode,output={**declared,'sha256':W.sha(raw)},provider_authorized=False,production_release=False)
def declared_for(c,m,i,mode):
    from assets import historical_character_archive as HA
    try:o=HA.require_read_scope(m,c.project,i,WORKER,mode)
    except HA.Hold as e:raise Hold('current signed independent native source evidence permission absent') from e
    return declaration_shape(mode,o)
def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule,version={NA.VISIBLE:('NRM-01',VISIBLE_RULE),JOB:('NRM-02',JOB_RULE),NA.AMODAL:('NRM-03',AMODAL_RULE),NA.PLATE:('NRM-04',PLATE_RULE)}[mode]
    def row(v,msg):return [dict(rule=rule,verdict=v,entity=c.id,shot=a.get('shot') or 'all',frames=a.get('frames'),unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=msg,expected='exact independent current acquisition, reviewed hidden scope, or actor-free same-camera approved source plate only',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='independent exact native final source scope',checker=WORKER,checker_version=version,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))]
    try:
        # Before PC.exact or any private path/hash/decode.
        o=declared_for(c,c.m,c.id,mode);MA.active(mode)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);full=PC.exact(m,c,c.id);a=full[c.id][1];rec={i:r for i,r in full.items() if i!=c.id}
        need(not a['draft'] and a['draws']==o['draws'] and a['shot']==o['shot'] and a['frames']==o['frames'],'registered native output scope changed')
        want=derive(m,c,rec,PC.selected(a),PC.guarded(a),o,mode)
        need(c.file.read_bytes()==want and full==PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id),'registered exact independent native source bytes differ')
        return row('PASS','current exact independent source materialization; no final semantic approval')
    except (Hold,PC.Hold,NL.Hold,RPV.Hold,MA.Refused) as e:return row('NEEDS REVIEW',str(e)[:250])
    except (Exception,SystemExit) as e:return row('FAIL',str(e)[:250])
def plate_reference(c,m,rec,plate_id,scope,j):
    """Current exact certified native plate reference for frame aggregation."""
    from gateset import witness
    a=rec[plate_id][1];o=declared_for(c,m,plate_id,NA.PLATE)
    need(o==declaration(NA.PLATE,plate_id,scope,'empty-plate'),'foreign exact native frame plate')
    wait(witness(m)(plate_id,a['version'],a['fp'],'plate-replay',PLATE_RULE)=='PASS','current independent empty-plate source replay missing')
    ids,s,pi=plate_inputs(c,m,rec,PC.selected(a),PC.guarded(a),o)
    need(s==scope,'plate exact native scope differs')
    return empty_plate_record(scope,ids,rec,dict(path=rec[plate_id][0].relative_to(m.root).as_posix(),sha256=a['sha256']))
REGISTRY=[dict(id=i,family='native-independent-render-media',purpose=p,applies_to=['studio'],inputs=[NA.VISIBLE,JOB,NA.AMODAL,NA.PLATE],unit='item',tolerance='exact independent source role, clock, byte identity',tolerance_source='current blind actual acquisition or separately enrolled expected silhouette and approved actor-free source',department='visual-qc',severity='blocking',checker=WORKER+':gate',controls=[],faults=['f_native_render_media_worker:test_scope_and_roles' if i=='NRM-01' else 'f_native_render_media_worker:test_amodal_packet' if i in ('NRM-02','NRM-03') else 'f_native_render_media_worker:test_plate_scope'],note='No current enrolled independent actual observer/evaluator or authorized media execution; data-only control is not live acceptance') for i,p in [('NRM-01','current blind visible mask bytes'),('NRM-02','exact independently scoped expected amodal job'),('NRM-03','separately signed expected amodal annotation'),('NRM-04','independent identical camera and tick actor-free source plate')]]
