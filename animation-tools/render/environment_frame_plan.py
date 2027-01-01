"""Selected source assets -> exact per-native-frame environment work inputs.
No media writer, no artwork/geometry approval, no implicit fixed layer order.
Finite source observations and native world are independently verified before
per-frame projection. Visibility is not existence. Static set masks and hard
directional shadow proposals remain separate from source-painted background.
"""
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import signer as SG
from finish import background_observation as V,background_projection_preflight as BP,planar_shadow as S,production_cels as PC,production_cel_worker as CW
from world import background_plan as B,background_gate as G
from render import environment_recipe as ER,environment_visual as EV,native_raster_worker as W,raster_provenance as RPV,request as RQ
from motion import worker as MW
RULES='environment-frame-plan-1'
KIND='environment-frame-plan'
LIGHT='environment-light-design'
INTENT='environment-light-intent'
LIGHT_PATH='environment-light-design.json'
PATH='environment-frame-plan.json'
RULE='EFP-01';HOLD='EFP-02';LIGHT_RULE='EFP-LIGHT-01';INTENT_RULE='EFP-LIGHT-INTENT-01'
MAX_ROWS=150000
need=PC.need
keys=PC.keys
pin=PC.pin

def light_shape(d,lref,sref,layout):
    """Explicit source-backed author design, never infer light from RGB/weather."""
    from render import native_light_authoring as NL
    if d.get('format') in (NL.FORMAT,NL.LOCAL_FORMAT):
        fields='format layout sources states authority owner reviewer physical source_request'
        if d['format']==NL.LOCAL_FORMAT:
            fields+=' source_projection source_claims_sha256 source_claim_count'
            need(PC.hx(d['source_claims_sha256']) and type(d['source_claim_count']) is int and d['source_claim_count']>0 and d['source_projection']['source'] in sref,'missing exact local source/light state claims')
        keys(d,fields,'current native light design')
        for role in ('owner','reviewer'):
            keys(d[role],'signer key_id event evidence_sha256','current signed response reference')
        if d['physical'] is not None:
            from render import environment_light_calibration as C
            C.packet_shape(d['physical'])
    elif d.get('format')==LIGHT+'-2':
        from render import environment_light_calibration as C
        keys(d,'format layout sources states authority owner reviewer physical','environment light design')
        C.packet_shape(d['physical'])
    else:keys(d,'format layout sources states authority owner reviewer','environment light design')
    need(d['format'] in (LIGHT+'-1',LIGHT+'-2',NL.FORMAT,NL.LOCAL_FORMAT) and d['layout']==lref and d['sources']==sref and d['authority']=='AUTHOR_DECLARED_DIRECTIONAL_CANDIDATE','foreign light design or authority')
    states=d['states'];need(isinstance(states,list) and 0<len(states)<=10000,'invalid directional state roster')
    result={}
    for row in states:
        keys(row,'location state lighting toward_world opacity_u8 receivers casters','directional state')
        loc=row['location'];key=(loc,row['state'])
        need(loc in layout.locations and key not in result,'foreign/duplicate location light state')
        matches=[r for r in layout.locations[loc]['states'] if r['id']==row['state']]
        need(matches and all(r['lighting']==row['lighting'] for r in matches),'light state absent from native timeline')
        ids={sid for sid,x in layout.surfaces.items() if layout.roles[x['object']]['location']==loc}
        need(isinstance(row['casters'],dict) and set(row['casters'])==ids,'missing/foreign material caster opacity declaration')
        declared={}
        for sid,v in row['casters'].items():
            need(isinstance(v,dict) and set(v)=={'material','opacity'} and v['material']==layout.mat[sid] and v['opacity'] in ('opaque','nonblocking','unknown'),'caster material/opacity differs from native source')
            mat=v['material'];need(mat not in declared or declared[mat]==v['opacity'],'contradictory opacity for the same material/state')
            declared[mat]=v['opacity']
        rec=row['receivers'];need(isinstance(rec,list) and rec==sorted(set(rec)) and set(rec)<=ids and rec and
            all(layout.roles[layout.surfaces[sid]['object']]['role']!='prop' for sid in rec),'invalid finite background receiver roster')
        v=np.asarray(row['toward_world'],float)
        need(v.shape==(3,) and np.isfinite(v).all() and abs(np.linalg.norm(v)-1)<1e-8,'light direction must be an explicit unit vector')
        need(type(row['opacity_u8']) is int and 0<=row['opacity_u8']<=255,'invalid illustrative shadow opacity')
        result[key]=row
    return result

def light_facts(project,d,layout,role):
    return SG.facts(action='review-environment-light-design',project=project,artifact=layout['id'],version=layout['version'],
        fingerprint=layout['fp'],sha256=layout['sha256'],gate='environment-light-'+role,rule=LIGHT_RULE,
        rule_version=RULES,entity=layout['id'],unit='environment-light-state',units=[x['location']+'/'+x['state'] for x in d['states']],
        decision='PASS',evidence=B.digest({k:v for k,v in d.items() if k not in ('owner','reviewer')}))

def intent_shape(d):
    """Standalone given signed declaration structure only; cannot certify
    signature, source or physical light before exact layout/source join."""
    if d.get('format')==LIGHT+'-2':
        from render import environment_light_calibration as C
        keys(d,'format layout sources states authority owner reviewer physical','environment light intent')
        C.packet_shape(d['physical'])
    else:keys(d,'format layout sources states authority owner reviewer','environment light intent')
    need(d['format'] in (LIGHT+'-1',LIGHT+'-2') and d['authority']=='AUTHOR_DECLARED_DIRECTIONAL_CANDIDATE','unsupported light intent authority')
    def ref(x):
        return isinstance(x,dict) and set(x)=={'id','kind','version','fp','sha256'} and isinstance(x['id'],str) and x['id'] and type(x['version']) is int and x['version']>0 and PC.hx(x['fp']) and PC.hx(x['sha256'])
    need(ref(d['layout']) and d['layout']['kind']=='background-layout','light intent exact layout pin missing')
    need(isinstance(d['sources'],list) and d['sources'] and all(ref(x) and x['kind'] in ('panel','data','world-source-evidence') for x in d['sources']) and [x['id'] for x in d['sources']]==sorted({x['id'] for x in d['sources']}),'light intent exact ordered source pins missing')
    need(isinstance(d['states'],list) and 0<len(d['states'])<=10000,'missing light state records')
    for r in d['states']:
        keys(r,'location state lighting toward_world opacity_u8 receivers casters','directional state')
    for role in ('owner','reviewer'):
        sig=d[role];PC.wait(isinstance(sig,dict) and set(sig)==set(SG.FORM)|{'sig'},'signed '+role+' declaration structure missing')
    return d

def verify_light_signatures(m,d,layout):
    signers=[]
    for role in ('owner','reviewer'):
        sig=d[role];PC.wait(sig is not None,'independent light '+role+' review missing')
        want=light_facts(m.project,d,layout,role)
        need(isinstance(sig,dict) and set(sig)==set(SG.FORM)|{'sig'} and all(sig.get(k)==v for k,v in want.items() if k not in ('signer','key_id','event','time')),'light design signature from different source/state')
        need(not SG.counts({k:sig[k] for k in SG.FORM},sig['sig'],m.trust,role,m.ledger()),'untrusted current light design review')
        signers.append((sig['key_id'],sig['signer']))
    need(signers[0][0]!=signers[1][0] and signers[0][1]!=signers[1][1],'light owner/design review must be independent')

def selected_light(c,m,rec,selected,layout):
    from render import native_light_authoring as NL
    lids=[i for i in selected if rec[i][1]['kind']=='background-layout']
    need(len(lids)==1,'exact selected light layout required')
    if NL.native_layout(rec,lids[0]):
        return NL.result(m,c,rec,selected,layout)
    need(not any(rec[i][1]['kind']==NL.REQUEST for i in selected),'legacy light intent cannot imitate native derived request')
    by={k:[i for i in selected if rec[i][1]['kind']==k] for k in ('background-layout',INTENT,'panel','data','world-source-evidence')}
    need(len(by['background-layout'])==len(by[INTENT])==1 and len(selected)==sum(map(len,by.values())),'exact selected light layout, signed intent and source refs required')
    lid,iid=by['background-layout'][0],by[INTENT][0];src=sorted(by['panel']+by['data']+by['world-source-evidence'])
    need(src and list(selected)==[lid,iid,*src] and all(not rec[i][1].get('draft') for i in selected),'light design role order/draft source differs')
    allowed=set(G.closure(m,lid,G.declared_paths(c)))
    need(set(src)<=allowed,'light evidence not in native layout source ancestry; foreign/later source')
    PC.approved(c,m,[lid,iid,*src])
    d=intent_shape(RPV.jd(rec,iid))
    states=light_shape(d,pin(rec[lid][1]),[pin(rec[i][1]) for i in src],layout)
    verify_light_signatures(m,d,rec[lid][1])
    return d,states,lid,iid

def checked_light(c,m,rec,lid,aid,layout):
    a=rec[aid][1];need(a['kind']==LIGHT and a.get('draft') is False,'light design must be exact typed declared source')
    d=RPV.jd(rec,aid);raw,states,selected_layout,iid=selected_light(c,m,rec,PC.noncode(a,rec),layout)
    need(selected_layout==lid and PC.same(d,raw),'light design differs from exact signed selected intent/current layout')
    return states

def stage_light(m,root,project,selected,guards,output,declared,*,code_only=True):
    """Canonical signed authored metadata import only, no new signatures.
    Source intent must be independently verified against its selected layout
    and sources. Consumer physical lighting remains explicitly unproven."""
    from studio import role_output as RO
    from world import source_proof as SP
    need(code_only is False,'code-only preview cannot write light metadata')
    need(isinstance(declared,dict) and set(declared)=={'id','kind','path'} and RO.matches(declared,dict(id=declared['id'],kind=LIGHT,path=LIGHT_PATH)),'wrong exact light design declaration')
    SP.require_local_scope(m,project,[*selected,*guards]);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    need(all(rec[i][1]['kind']=='code' for i in guards),'light implementation guard only')
    lids=[i for i in selected if rec[i][1]['kind']=='background-layout'];need(len(lids)==1,'exact selected native light layout required')
    from world import background_contracts as BC
    lp,la=rec[lids[0]];ids,data=BC.geometry(rec,la);L,_=BC.layout_data(rec,la,lp,ids,data)
    d,states,lid,iid=selected_light(c,live,rec,selected,L)
    raw=MW.canon(d)+b'\n';f=W.atomic_stage(live,p,declared['path'],raw)
    try:
        again,_,now=CW.selected_tree(live,root,project,selected,guards)
        need(now==rec,'signed light import source changed')
        check,_,_,_=selected_light(c,again,now,selected,L)
        need(PC.same(check,d) and f.resolve()==f and f.is_file() and not f.is_symlink() and B.sha(f.read_bytes())==B.sha(raw),'signed light content changed')
    except Exception:
        if f.resolve()==f and f.is_file() and not f.is_symlink() and B.sha(f.read_bytes())==B.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=LIGHT,output=dict(id=declared['id'],kind=LIGHT,path=declared['path'],sha256=B.sha(raw)),
        selected=[pin(rec[i][1]) for i in selected],guards=[pin(rec[i][1]) for i in guards],
        states=len(states),source_intent=pin(rec[iid][1]),physical_light_approved=False,production_eligible=False,authority='SIGNED_AUTHOR_LIGHT_DESIGN_ONLY')


def masks(g,sid):
    j=g['ids'].index(sid)
    background=(g['bg']==j)&~g['tie'];front=(g['front']==j)&~g['tie']
    return background,front

def surface_work(L,f,environment,source_receipt,plate_map,plan_layers,actor_ids,light=None):
    """Independent finite geometry + already mapped source buffers, metadata
    only; all visible surfaces and out-of-view persistent identities survive.
    No alpha-inference from candidate paint. No static occluder or shadow
    proxy may satisfy old fixed-role layer order."""
    g,expected=EV.expected(L,f['shot'],f['i'],environment);ids=g['ids'];shape=(L.h,L.w)
    need(plate_map['which'].shape==plate_map['texel'].shape==shape and np.array_equal(plate_map['which']>=0,environment['background_known']),'background texel map/known support differs')
    plate_ids=plate_map['plate_ids'];materials=f['surface_materials']
    surfaces=[];rows={}
    for sid in ids:
        bg,front=masks(g,sid);surface=g['geometry'].get(sid);role=surface['role'] if surface else 'sky'
        j=ids.index(sid)
        if role=='prop':
            a=environment['prop_rgba'].get(sid,np.zeros((*shape,4),np.uint8));known=(a[:,:,3]==255)&front
            choice=environment['prop_source_choice'].get(sid,np.full(shape,-1,np.int32));texel=environment['prop_texels'].get(sid,np.full(shape,-1,np.int64))
            need(np.array_equal(choice>=0,known) and np.array_equal(texel>=0,known),'prop texel source choice/ownership differs')
            source=dict(plate_sources=[],observation_sources=environment['source_observations'],
                source_choice_sha256=V.digest(choice.astype('<i4')),source_texel_sha256=V.digest(texel.astype('<i8')))
            visible=front;support=front
        else:
            known=bg&environment['background_known'];a=np.where(known[:,:,None],environment['background_rgba'],0).astype(np.uint8)
            choice=np.where(known,plate_map['which'],-1).astype(np.int32);texel=np.where(known,plate_map['texel'],-1).astype(np.int64)
            source=dict(plate_sources=[dict(id=p,pixels=int((choice==k).sum())) for k,p in enumerate(plate_ids) if np.any(choice==k)],
                observation_sources=[],source_choice_sha256=V.digest(choice),source_texel_sha256=V.digest(texel))
            # Infinite sky is geometric background; it may be seen when no
            # finite front surface hits. It has no fake metric depth.
            visible=(front if surface else bg&(g['front']<0));support=bg
        need(not np.any(known&~support),'paint outside independently expected surface')
        row=dict(surface=sid,object=surface['object'] if surface else None,role=role,material=materials.get(sid) if surface else L.locations[f['location']]['sky']['material'],
            visible_pixels=int(visible.sum()),receiver_pixels=int(support.sum()),known_pixels=int(known.sum()),
            unknown_pixels=int((support&~known).sum()),visible_mask_sha256=V.digest(visible),receiver_mask_sha256=V.digest(support),
            known_mask_sha256=V.digest(known),rgba_sha256=V.digest(a),source=source,
            depth_sha256=V.digest(V.canonical_depth(np.where(support,g['front_depth'] if role=='prop' else g['bg_depth'],np.inf))),
            disposition='SOURCE_MAPPED_CANDIDATE' if np.any(known) else 'HOLD_SOURCE_OR_OUT_OF_VIEW')
        surfaces.append(row);rows[sid]=row
    # Preserve exact persistent native object state even if outside this view
    # or location. No surface observed does not imply destruction.
    objects=[]
    for oid,r in sorted(f['object_ledger'].items()):
        ss=[x for x in surfaces if x['object']==oid]
        objects.append(dict(id=oid,state=r,visible_pixels=sum(x['visible_pixels'] for x in ss),surfaces=[x['surface'] for x in ss],
            disposition='VISIBLE_GEOMETRY' if any(x['visible_pixels'] for x in ss) else 'NO_VISIBLE_GEOMETRY_IN_THIS_VIEW'))
    layers=[];holds=[]
    for l in plan_layers:
        kind=l['kind'];lid=l['id']
        if kind=='part':continue # independently owned by native cel work
        if kind=='background':
            layers.append(dict(id=lid,role=kind,status='SOURCE_PROJECTION_CANDIDATE',rgba_sha256=V.digest(environment['background_rgba']),unknown_pixels=int(environment['unknown_background'].sum())))
        elif kind=='set':
            row=rows.get(lid)
            if row is None:layers.append(dict(id=lid,role=kind,status='HOLD_NO_CURRENT_RECEIVER_SURFACE'))
            else:
                need(row['role']=='set-static','non-static surface cannot become static LP set')
                layers.append(dict(id=lid,role=kind,status='HOLD_SEPARATE_OCCLUDER_AND_CLEAN_RECEIVER_REQUIRED',source_surface=lid,
                    visible_mask_sha256=row['visible_mask_sha256'],candidate_background_receiver_rgba_sha256=row['rgba_sha256'],
                    retained_in_background=True,independent_occluder_art=False))
            holds.append(lid+': legacy set layer cannot duplicate the same source surface/claim depth order')
        elif kind=='shadow':
            layers.append(dict(id=lid,role=kind,actor=l['actor'],status='HOLD_NO_INDEPENDENT_ACTOR_SHADOW_SILHOUETTE',
                present_in_native_tick=l['actor'] in actor_ids))
            holds.append(lid+': actual actor shadow geometry/lighting not measured')
        elif kind=='effects':
            layers.append(dict(id=lid,role=kind,status='HOLD_SEPARATE_NATIVE_AIR_EFFECT_PROVENANCE'))
            holds.append(lid+': distinct native effect worker evidence required')
        else:raise PC.Invalid('unknown native environment layer')
    shadow=None
    if light is not None:
        # Existing shadow kernel deliberately leaves unsupported actor
        # silhouettes uncertain; no actor capsule shadow or invented light.
        rays=V.rays(L,f['shot'],f['i'])
        sh=S.shadow_geometry(rays,environment['background_known'],np.asarray(light['toward_world'],float),light['receivers'],{sid:v['opacity'] for sid,v in light['casters'].items()},actor_ids)
        matte=S.illustrative_matte(sh,light['opacity_u8'])
        unsupported_receivers=[sid for sid in light['receivers'] if light['casters'][sid]['opacity']!='opaque']
        if unsupported_receivers:
            holds.append('nonopaque/unknown receiver material cannot qualify opaque directional shadow: '+','.join(sorted(unsupported_receivers)))
        shadow=dict(status='HARD_DIRECTIONAL_AUTHOR_CANDIDATE_ONLY',light_state_sha256=B.digest(light),shadow_pixels=int(sh['shadow'].sum()),
            unknown_pixels=int(sh['unknown'].sum()),shadow_sha256=V.digest(sh['shadow']),unknown_sha256=V.digest(sh['unknown']),
            matte_sha256=V.digest(matte),unsupported_actors=actor_ids,distinct_light_not_baked=True)
    else:holds.append('no source-bound directional light declaration for location/state')
    if any(x['unknown_pixels'] for x in surfaces) or environment['ambiguous'].any() or f['no_surface_objects']:holds.append('unresolved source/occlusion/finite geometry')
    if any(x['role']=='prop' and x['visible_pixels'] for x in surfaces):holds.append('moving prop surface art needs independent depth-rank consumer; not a legacy set layer')
    return dict(target=environment['target'],source_recipe_sha256=B.digest(source_receipt),surfaces=surfaces,objects=objects,
        layers=layers,shadow=shadow,holds=holds,production_eligible=False)

def select(m,root,project,selected,guards):
    live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    need(all(rec[i][1]['kind']=='code' for i in guards),'implementation guards only; light/source selected')
    by={rec[i][1]['kind']:i for i in selected};need(len(by)==len(selected) and set(by) in ({'renderrequest',ER.KIND},{'renderrequest',ER.KIND,LIGHT}),'exact request/environment package and optional light design roles')
    from gateset import Ctx
    qid,pid=by['renderrequest'],by[ER.KIND];need(list(selected)==[qid,pid]+([by[LIGHT]] if LIGHT in by else []),'exact selected environment role order differs');pc=Ctx(root,project,rec[pid][0],m=live,id=pid);loaded=ER.load(pc)
    need(qid in PC.selected(rec[pid][1]) and loaded[3]==RPV.jd(rec,qid),'environment package from other exact request')
    q,F=W.request_scope(live,c,rec,[qid])[1:];need(q==loaded[3],'native renderer request changed')
    return live,c,rec,by,pc,loaded,q,F

def scoped_keys(q,frame_keys,shot=None,frames=None):
    if shot in (None,'all'):
        need(frames is None,'whole scope cannot name a partial frame range');return frame_keys
    need(isinstance(shot,str) and isinstance(frames,list) and len(frames)==2 and all(type(i) is int and i>=0 for i in frames) and frames[0]<=frames[1],'exact inclusive native shot scope required')
    shot_ticks={i for _,_,s,i in frame_keys if s==shot}
    need(frames[0] in shot_ticks and frames[1] in shot_ticks,'scope endpoints not actual native export ticks of selected shot')
    return {k for k in frame_keys if k[2]==shot and frames[0]<=k[3]<=frames[1]}

def derive(m,root,project,selected,guards=(),*,shot=None,frames_scope=None):
    live,c,rec,by,pc,loaded,q,F=select(m,root,project,selected,guards)
    cat,ob=loaded[6],loaded[7];qref=pin(rec[by['renderrequest']][1]);pref=pin(rec[by[ER.KIND]][1]);lights={};light_ref=None
    if LIGHT in by:
        lid=RPV.jd(rec,pref['id'])['inputs']['background-layout']['id'];light_ref=pin(rec[by[LIGHT]][1])
        lights=checked_light(c,live,rec,lid,by[LIGHT],loaded[4](next(iter(q['rates']))))
    # Stream full native roster; only metadata retained, no image tree.
    frames=[];count=0
    roster=W.native(q,F);frame_keys={(v['entry']['rate'],v['entry']['n'],v['entry']['shot'],v['entry']['i']) for v in roster.values()}
    scoped=scoped_keys(q,frame_keys,shot,frames_scope);need(scoped,'empty exact environment scope')
    for rate,rr in sorted(q['rates'].items(),key=lambda x:int(x[0])):
        L=loaded[4](rate)
        for row in rr['frames']:
            sid,i=row['shot'],row['i'];need((rate,row['n'],sid,i) in frame_keys,'missing independently derived native frame')
            if (rate,row['n'],sid,i) not in scoped:continue
            env,receipt=ER.expected_memory(pc,loaded,rate,sid,i);f=ER.frame_record(L,sid,i)
            # Existing exact registered BPP source map; no new raster art.
            mp=BP.registration(L,f,cat,ob);actor_ids=sorted(F['movement']['samples'][i]['actors'])
            work=surface_work(L,f,env,receipt,mp,F['layerplan']['layers'],actor_ids,lights.get((f['location'],f['state']['id'])))
            frames.append(dict(rate=rate,n=row['n'],i=i,shot=sid,**work));count+=len(work['surfaces'])+len(work['objects'])+len(work['layers']);need(count<=MAX_ROWS,'full environment work roster cap; no sampled fallback')
    need(len(frames)==len(scoped),'environment native frame coverage differs')
    ER.fresh(pc,loaded[0],loaded[1]);again,_,now=CW.selected_tree(live,root,project,selected,guards);need(now==rec,'environment source changed')
    W.request_scope(again,c,rec,[by['renderrequest']])
    return dict(format=RULES,request=qref,package=pref,light=light_ref,scope=dict(shot=shot,frames=frames_scope,full=shot in (None,'all')),frames=frames,source_rows=count,
        production_eligible=False,authority='NATIVE_SOURCE_ENVIRONMENT_WORK_INPUT_ONLY',
        holds=['no production plate/set/actor shadow/effect visual approval or byte materialization'])

def declaration(o):
    need(isinstance(o,dict) and set(o) in ({'id','kind','path'},{'id','kind','path','shot','frames'}) and o['kind']==KIND and o['path']==PATH and isinstance(o['id'],str) and o['id'],'wrong exact environment metadata declaration')
    if 'shot' in o:need(isinstance(o['shot'],str) and o['shot'] not in ('','all') and isinstance(o['frames'],list) and len(o['frames'])==2 and all(type(i) is int and i>=0 for i in o['frames']) and o['frames'][0]<=o['frames'][1],'exact inclusive native environment shot scope')
    return o

def stage(m,root,project,selected,guards,output,declared,*,code_only=True):
    need(code_only is False,'code-only preview cannot write environment metadata')
    declaration(declared)
    p=CW.attempt_folder(m,output);d=derive(m,root,project,selected,guards,shot=declared.get('shot'),frames_scope=declared.get('frames'))
    raw=MW.canon(d)+b'\n';f=W.atomic_stage(m,p,PATH,raw)
    try:
        again=derive(m,root,project,selected,guards,shot=declared.get('shot'),frames_scope=declared.get('frames'))
        need(PC.same(d,again) and f.resolve()==f and f.is_file() and not f.is_symlink() and B.sha(f.read_bytes())==B.sha(raw),'environment metadata/source changed')
    except Exception:
        if f.resolve()==f and f.is_file() and not f.is_symlink() and B.sha(f.read_bytes())==B.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode='environment-frame-plan',output=dict(id=declared['id'],kind=KIND,path=PATH,sha256=B.sha(raw)),frames=len(d['frames']),
        scope=d['scope'],selected=[pin(m.d['artifacts'][i]) for i in selected],guards=[pin(m.d['artifacts'][i]) for i in guards],
        must_register_draft=True,production_eligible=False,authority='PRIVATE_ENVIRONMENT_WORK_METADATA_ONLY')

def row(c,rule,v,msg):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=rule,verdict=v,entity=c.id,unit='environment-frame',shot=a.get('shot') or 'all',frames=a.get('frames'),
        units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,
        expected='exact source environment world/light and native candidate use, not visual approval',
        evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',source='registered native source observation and finite geometry',
            artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker='render/environment_frame_plan.py',checker_version=RULES))
def gate(c):
    try:
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id]
        need(a['kind']==KIND and a.get('draft') is True and Path(c.file).resolve()==p and all(c.m.d['artifacts'].get(i)==b for i,(_,b) in rec.items()),'exact current draft environment metadata')
        d=derive(m,c.root,c.project,PC.selected(a),PC.guarded(a),shot=a.get('shot'),frames_scope=a.get('frames'))
        need(PC.same(d,RPV.jd(rec,c.id)) and G.closure(G.Manifest(m.path,project=m.project,trust=m.trust),c.id,G.declared_paths(c))==rec,'environment work recipe or source differs from live replay')
        return [row(c,RULE,'PASS',f"{len(d['frames'])} exact native environment frame recipes"),row(c,HOLD,'NEEDS REVIEW','independent visual/source depth/set/shadow/effect consumer unresolved')]
    except PC.Hold as e:return [row(c,HOLD,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [row(c,RULE,'FAIL',str(e)[:300])]

def intent_gate(c):
    try:
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id]
        need(a['kind']==INTENT and not a.get('draft') and not PC.selected(a) and not PC.guarded(a) and p==Path(c.file).resolve() and m.d['artifacts'][c.id]==c.m.d['artifacts'][c.id],'wrong registered given light intent')
        intent_shape(RPV.jd(rec,c.id))
        return [row(c,INTENT_RULE,'PASS','exact declared signed metadata structure only; typed light import independently verifies actual source and signatures')]
    except PC.Hold as e:return [row(c,INTENT_RULE,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [row(c,INTENT_RULE,'FAIL',str(e)[:300])]

def light_gate(c):
    """Typed authored light-design metadata; no physical light observation."""
    try:
        from world import source_proof as SP
        SP.require_local_scope(c.m,c.project,[c.id]);m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id]
        need(a['kind']==LIGHT and not a.get('draft') and p==Path(c.file).resolve() and all(c.m.d['artifacts'].get(j)==b for j,(_,b) in rec.items()),'wrong/stale exact light design')
        ids=G.direct(a,rec,'background-layout');need(len(ids)==1,'exact selected light layout required');lid=ids[0]
        from world import background_contracts as BC
        lp,la=rec[lid];ids,data=BC.geometry(rec,la);L,_=BC.layout_data(rec,la,lp,ids,data)
        states=checked_light(c,m,rec,lid,c.id,L)
        need(G.closure(G.Manifest(m.path,project=m.project,trust=m.trust),c.id,G.declared_paths(c))==rec,'light source changed')
        return [row(c,LIGHT_RULE,'PASS',f'{len(states)} independently signed authored directional state candidate declarations, not measured physical light')]
    except PC.Hold as e:return [row(c,LIGHT_RULE,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [row(c,LIGHT_RULE,'FAIL',str(e)[:300])]


REGISTRY=[
 dict(id=RULE,token='RULE',family='world',department='background',purpose='exact source environment projection candidate and persistent asset/occlusion work per native frame',
      applies_to=['environment','frame'],checker='render/environment_frame_plan.py:gate',inputs=[KIND,ER.KIND,'renderrequest',LIGHT],unit='environment-frame',
      tolerance='exact finite source map, geometry/clock/material and persistent identity',tolerance_source='independent registered environment source observations and native world',severity='blocking',
      controls=['environment_frame_plan:test_two_layouts_source_and_occluder','environment_frame_plan:test_persistent_offview_prop'],
      faults=['environment_frame_plan:test_registered_missing','environment_frame_plan:test_native_scope_not_omission']),
 dict(id=HOLD,token='HOLD',family='world',department='background',purpose='unknown light/actor shadow/independent set and effect art not credited',
      applies_to=['environment','frame'],checker='render/environment_frame_plan.py:gate',inputs=[KIND,LIGHT],unit='environment-frame',
      tolerance='independent source and physical/visual evidence required',tolerance_source='exact current world/actor and source design evidence',severity='blocking',
      controls=['environment_frame_plan:test_two_layouts_source_and_occluder'],faults=['environment_frame_plan:test_missing_light','environment_frame_plan:test_nonopaque_receiver_is_not_hard_shadow_surface']),
 dict(id=LIGHT_RULE,token='LIGHT_RULE',family='world',department='lighting',purpose='independent signed authored directional state and material opacity, no physical light inference',
      applies_to=['environment','material'],checker='render/environment_frame_plan.py:light_gate',inputs=[LIGHT,'background-layout','world-source-evidence'],unit='environment-frame',
      tolerance='exact source refs, native state/material and signed author declaration',tolerance_source='independent owner/reviewer scope of authored light and source material',severity='blocking',
      controls=['environment_frame_plan:test_light_source_state_material','environment_light_route:test_signature_exactness'],faults=['environment_frame_plan:test_light_missing_layout','environment_light_route:test_light_intent_source_swap']),
 dict(id=INTENT_RULE,token='INTENT_RULE',family='world',department='lighting',purpose='given exact light intent metadata structure, not approval',
      applies_to=['studio','environment'],checker='render/environment_frame_plan.py:intent_gate',inputs=[INTENT],unit='environment-frame',
      tolerance='strict typed declaration and independent signature structure',tolerance_source='registered given author light intent',severity='blocking',
      controls=['environment_light_route:test_given_intent_structure'],faults=['environment_light_route:test_given_intent_missing_signature'])]
