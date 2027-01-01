"""Typed source-driven environment depth layers and finite static shadow.
No renderer, pixel file writer or production approval. Existing rank raster
and provider gates do not admit this new source type automatically.
"""
import sys,re
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import signer as SG
from finish import background_observation as V,background_projection_preflight as BP,production_cels as PC,production_cel_worker as CW,planar_shadow as S,layers as LL
from world import background_plan as B,background_gate as G
from render import environment_frame_plan as EFP,environment_recipe as ER,environment_visual as EV,native_occlusion as O,native_occlusion_record as N,depth_rank_consumer as D,native_raster_worker as W,raster_provenance as RPV,proof_on_record as P,request as RQ
from motion import worker as MW
RULES='environment-rank-layers-1'
KIND='environment-rank-layer-plan'
RECEIVER='static-shadow-receiver-design'
PATH='environment-rank-plans/'
RULE='ERL-01';HOLD='ERL-02';RECEIVER_RULE='ERL-RECEIVER-01'
need=PC.need
keys=PC.keys
pin=PC.pin

def layer_hash(layer):
    return dict(rgba=V.digest(layer['rgba']),support=V.digest(layer['support']),alpha_known=V.digest(layer['alpha_known']),near=O.depth_hash(layer['near']),far=O.depth_hash(layer['far']))

def split_environment(geometry,expected,all_layers,set_ids):
    """Separate already observed static set surface pixels from the nearest
    background source, at the exact same depth. Do not duplicate the pixels
    or infer clean art behind the newly separated source surface."""
    env=O.env_layers(geometry,expected);shape=geometry['front'].shape
    need(set(env)<=set(all_layers) and all(layer_hash(v)==layer_hash(all_layers[k]) for k,v in env.items()),'NOC environment input differs from independent selected source')
    need(isinstance(set_ids,list) and len(set_ids)==len(set(set_ids)) and not (set(set_ids)&set(all_layers)),'set layer identity collides with existing source part/prop')
    out={k:{name:a.copy() for name,a in layer.items()} for k,layer in all_layers.items()}
    base=out[O.BACKGROUND];orig=env[O.BACKGROUND];assigned=np.zeros(shape,bool);rows=[]
    for sid in set_ids:
        g=geometry['geometry'].get(sid)
        if g is not None:need(g['role']=='set-static','LP set role must be actual static surface')
        mask=(geometry['bg']==geometry['ids'].index(sid))&~geometry['tie'] if g is not None else np.zeros(shape,bool)
        need(not np.any(assigned&mask),'overlapping static set source ownership');assigned|=mask
        a=np.zeros((*shape,4),np.uint8);a[mask]=orig['rgba'][mask]
        k=np.ones(shape,bool);k[mask]=orig['alpha_known'][mask]
        near=np.full(shape,np.nan);far=near.copy();near[mask]=orig['near'][mask];far[mask]=orig['far'][mask]
        layer=dict(rgba=a,support=mask,alpha_known=k,near=near,far=far)
        O.arrays(layer,shape);out[sid]=layer
        # Background support removed where static finite set is the actual
        # nearest environment receiver. Hidden art remains unknown, not an
        # opaque duplicated wall or transparent-clean plate promise.
        base['rgba'][mask]=0;base['support'][mask]=False;base['alpha_known'][mask]=True;base['near'][mask]=np.nan;base['far'][mask]=np.nan
        rows.append(dict(layer=sid,surface=sid,role='set',source='TRANSFERRED_EXACT_NEAREST_ENVIRONMENT_RECEIVER',
            supports=int(mask.sum()),known=int((mask&k).sum()),mask_sha256=V.digest(mask),source_layer_sha256=B.digest(layer_hash(layer)),
            hidden_underpaint_known=False))
    O.arrays(base,shape)
    need(np.array_equal((base['support']|assigned),orig['support']) and not np.any(base['support']&assigned),'source receiver ownership lost or duplicated')
    # Exact source paint conservation over every original BGRA pixel.
    reconstructed=base['rgba'].copy()
    for sid in set_ids:
        m=out[sid]['support'];reconstructed[m]=out[sid]['rgba'][m]
    need(np.array_equal(reconstructed,orig['rgba']),'split static set changed or duplicated source RGBA')
    return out,rows,assigned

def shadow_receipt_state(L,f,environment,light,actor_ids,efp_row):
    """Exact finite geometry and author-declared material/light from EFP,
    static set/prop blockers only; unsupported actors remain uncertain."""
    if light is None:
        need(efp_row['shadow'] is None,'false light receipt without source declaration');return None,None
    g=V.rays(L,f['shot'],f['i'])
    sh=S.shadow_geometry(g,environment['background_known'],np.asarray(light['toward_world'],float),light['receivers'],{sid:v['opacity'] for sid,v in light['casters'].items()},actor_ids)
    matte=S.illustrative_matte(sh,light['opacity_u8'])
    expected=efp_row['shadow']
    need(expected is not None and expected['light_state_sha256']==B.digest(light) and expected['shadow_sha256']==V.digest(sh['shadow']) and expected['unknown_sha256']==V.digest(sh['unknown']) and expected['matte_sha256']==V.digest(matte),'EFP directional shadow differs from independent source replay')
    return sh,matte

def receiver_facts(project,d,package,role):
    return SG.facts(action='review-static-shadow-receiver',project=project,artifact=package['id'],version=package['version'],
        fingerprint=package['fp'],sha256=package['sha256'],gate='static-shadow-receiver-'+role,rule=RECEIVER_RULE,rule_version=RULES,
        entity=package['id'],unit='receiver-source',units=[x['surface']+'/'+x['asset']['id'] for x in d['receivers']],
        decision='PASS',evidence=B.digest({k:v for k,v in d.items() if k not in ('owner','reviewer')}))

def receiver_shape(d,pref,lref,light,source_rows):
    """Unshadowed base is a separate reviewed author premise; painted panel
    lighting or palette is never automatically classified neutral."""
    keys(d,'format package light layout location state receivers authority owner reviewer','shadow receiver design')
    need(d['format']==RECEIVER+'-1' and d['package']==pref and d['light']==light and d['layout']==lref and d['authority']=='AUTHOR_DECLARED_UNSHADOWED_RECEIVER_FOR_STATIC_SHADOW_ONLY','foreign shadow receiver authority')
    by={r['asset']['id']:r for r in source_rows if r['asset']['kind']=='plate'}
    rows=d['receivers'];need(isinstance(rows,list) and rows,'missing separately observed unshadowed receiver source')
    declared={};seen=set()
    for x in rows:
        keys(x,'surface asset rgba_sha256 responsibility','shadow receiver source')
        sid=x['surface'];aid=x['asset']['id'];k=(sid,aid)
        need(k not in seen and aid in by and x['asset']==by[aid]['asset'] and sid in by[aid]['surface_ids'] and x['rgba_sha256']==by[aid]['rgba_sha256'] and x['responsibility']=='BASE_EXCLUDES_DECLARED_STATIC_CAST_SHADOW','unshadowed receiver not exact observed source art/role')
        need(by[aid]['location']==d['location'] and by[aid]['state']['id']==d['state'],'receiver light/location state differs')
        seen.add(k);declared.setdefault(sid,set()).add(aid)
    return declared

def apply_static_shadow(layers,geometry,plate_map,matte,approved_sources):
    """Apply an illustrative static matte as incident color on its exact
    opaque receiver at the same depth, NOT as a second coplanar occluder.
    Unknown/nondeclared or different source plate pixels remain untouched.
    Caller supplies separately verified signed receiver source responsibilities.
    """
    out={k:{n:a.copy() for n,a in v.items()} for k,v in layers.items()};shape=geometry['bg'].shape
    need(matte.shape==(*shape,4) and matte.dtype==np.uint8 and not np.any(matte[:,:,:3]),'static shadow matte must be alpha-only black')
    effect=matte[:,:,3]>0;applied=np.zeros(shape,bool);held=effect.copy()
    for sid,allowed in approved_sources.items():
        need(sid in geometry['ids'] and sid in geometry['geometry'] and geometry['geometry'][sid]['role']!='prop','foreign static shadow receiver')
        ids=plate_map['plate_ids'];need(set(allowed)<=set(ids),'foreign receiver painted source plate')
        choice=plate_map['which'];surface=(geometry['bg']==geometry['ids'].index(sid))
        own=effect&surface&np.isin(choice,[ids.index(p) for p in allowed])&~geometry['tie']
        # Split static set may own these source pixels; otherwise nearest BG.
        key=sid if sid in out else O.BACKGROUND;layer=out[key]
        use=own&layer['support']&layer['alpha_known']&(layer['rgba'][:,:,3]==255)
        need(not np.any(applied&use),'duplicate static illumination')
        layer['rgba'][use,:3]=LL.over(layer['rgba'][:,:,:3],matte)[use]
        applied|=use;held[use]=False
    return out,applied,held

def rank_recipe(geometry,env_expected,all_layers,baseline,set_ids,prop_ids,shadow=None,plate_map=None,approved_receivers=None):
    """Actual source split and independent rank memory replay. Source and
    ownership conservation checked before optional separate illumination."""
    split,set_rows,hidden=split_environment(geometry,env_expected,all_layers,set_ids)
    need(set(prop_ids)<=set(split) and all(geometry['geometry'][i]['role']=='prop' for i in prop_ids),'foreign moving prop layer roster')
    result=O.compose(split)
    need(np.array_equal(result['rgba'],baseline['rgba']) and np.array_equal(result['display_known'],baseline['display_known']),'source set decomposition changes independent NOC pixels or visibility')
    applied=np.zeros(hidden.shape,bool);held=applied.copy()
    if shadow is not None:
        need(plate_map is not None,'missing exact shadow source plate map')
        split,applied,held=apply_static_shadow(split,geometry,plate_map,shadow,approved_receivers or {})
        result=O.compose(split)
    passes,owners=N.depth_passes(split,result)
    # DRC independent compositor consumes exact rank source arrays; never
    # use fixed painter order. This is a *new* typed source recipe, not NOC
    # rank ID and not an approved raster.
    expect=dict(layers=result['layer_ids'],display_known_sha256=V.digest(result['display_known']),rgba_sha256=V.digest(result['rgba']),
       unresolved_pixels=int(result['ambiguous_or_unknown'].sum()),passes=[dict(rank=i,rgba_sha256=V.digest(p),ownership_sha256=V.digest(o.astype('<i4'))) for i,(p,o) in enumerate(zip(passes,owners))])
    if passes:D.compose_passes(passes,owners,expect)
    return dict(set_layers=set_rows,prop_layers=[dict(surface=sid,source_layer_sha256=B.digest(layer_hash(split[sid]))) for sid in prop_ids],
        layers={sid:layer_hash(l) for sid,l in sorted(split.items())},
        hidden_clean_underpaint_unknown_sha256=V.digest(hidden),hidden_clean_underpaint_unknown_pixels=int(hidden.sum()),
        shadow_applied_sha256=V.digest(applied),shadow_applied_pixels=int(applied.sum()),shadow_withheld_sha256=V.digest(held),shadow_withheld_pixels=int(held.sum()),
        depth_rank_candidate=expect,production_eligible=False),passes,owners

def derive(m,root,project,selected,guards,shot_scope,tick_scope):
    """Exact current EFP, NOC and ranked ledger source, optional signed
    receiver design. Independent rederive; no candidate self-certification."""
    from gateset import Ctx
    m,c,rec=CW.selected_tree(m,root,project,selected,guards)
    need(all(rec[i][1]['kind']=='code' for i in guards),'implementation guards only')
    by={rec[i][1]['kind']:i for i in selected};need(len(by)==len(selected) and set(by) in ({'renderrequest',EFP.KIND,N.KIND,D.KIND},{'renderrequest',EFP.KIND,N.KIND,D.KIND,RECEIVER}),'exact request/EFP/NOC/DRC and optional receiver source required')
    qid,eid,nid,did=(by[k] for k in ('renderrequest',EFP.KIND,N.KIND,D.KIND));need(list(selected)==[qid,eid,nid,did]+([by[RECEIVER]] if RECEIVER in by else []),'environment rank selected role order differs');q,F=D.verified_request(m,c,rec,qid)
    nc=Ctx(c.root,c.project,rec[nid][0],m=m,id=nid);baseline,all_layers,holds,source=N.inputs(nc)
    nd=RPV.jd(rec,nid);rate,shot,i=nd['rate'],nd['shot'],nd['i']
    need(source['request']==pin(rec[qid][1]) and shot_scope==shot and tick_scope==[i,i],'environment rank plan native scope differs')
    pid=source['package']['id'];pc=Ctx(c.root,c.project,rec[pid][0],m=m,id=pid);loaded=ER.load(pc)
    env,env_receipt=ER.expected_memory(pc,loaded,rate,shot,i);L=loaded[4](rate);f=ER.frame_record(L,shot,i)
    geometry,expected=EV.expected(L,shot,i,env);plate_map=BP.registration(L,f,loaded[6],loaded[7])
    # Exact EFP frame row must be in current independently replayed source
    # work-plan scope; no detached metadata or unregistered frame lookup.
    ea=rec[eid][1];ed=RPV.jd(rec,eid)
    need(ea.get('draft') is True and ed['request']==source['request'] and ed['package']==source['package'],'EFP from other environment source')
    current=EFP.derive(m,c.root,c.project,PC.selected(ea),PC.guarded(ea),shot=ea.get('shot'),frames_scope=ea.get('frames'))
    need(PC.same(current,ed),'EFP source work plan differs from exact replay')
    matches=[r for r in ed['frames'] if (r['rate'],r['shot'],r['i'])==(rate,shot,i)];need(len(matches)==1,'EFP missing exact native frame')
    efrow=matches[0];need(efrow['target']==env['target'] and efrow['source_recipe_sha256']==B.digest(env_receipt),'EFP independently projected environment source differs')
    # Registered DRC proves original rank bytes on every selected frame. New
    # set split is a distinct candidate recipe, not replacement of that proof.
    dc=Ctx(c.root,c.project,rec[did][0],m=m,id=did);mapping,rows=D.inspect(dc)
    old=rows[rate,efrow['n']];need(old['observation']==pin(rec[nid][1]) and old['rgba_sha256']==V.digest(baseline['rgba']),'DRC source frame differs from independent NOC')
    light=None;receiver_decl={}
    if ed['light'] is not None:
        lid=RPV.jd(rec,pid)['inputs']['background-layout']['id'];li=ed['light']['id'];need(li in PC.selected(ea) and ed['light']==pin(rec[li][1]),'foreign EFP light source')
        lights=EFP.checked_light(c,m,rec,lid,li,L);light=lights.get((f['location'],f['state']['id']))
    _,matte=shadow_receipt_state(L,f,env,light,sorted(F['movement']['samples'][i]['actors']),efrow)
    if RECEIVER in by:
        need(light is not None,'receiver design without current signed directional light')
        raw=RPV.jd(rec,by[RECEIVER]);need((raw['location'],raw['state'])==(f['location'],f['state']['id']),'shadow receiver from other current environment state')
        receiver_decl=checked_receiver(c,m,rec,by[RECEIVER],source['package'],ed['light'],RPV.jd(rec,pid)['inputs']['background-layout'],loaded[5])
    set_ids=[l['id'] for l in F['layerplan']['layers'] if l['kind']=='set'];prop_ids=sorted(k for k in expected if k!=EV.BACKGROUND)
    d,passes,owners=rank_recipe(geometry,expected,all_layers,baseline,set_ids,prop_ids,matte,plate_map,receiver_decl)
    # Roster explicitly represents set/props through depth; per-actor
    # shadow/effects have independent unresolved obligations.
    unresolved=[l['id'] for l in F['layerplan']['layers'] if l['kind'] in ('shadow','effects')]
    if d['shadow_withheld_pixels']:holds.append('static shadow receiver already-lit/unknown source; no new illumination')
    holds += ['native actor shadow and effect artwork unsupported: '+str(unresolved),'new environment-rank source not admitted by current DRC ranked raster grammar']
    now,_,check=CW.selected_tree(m,root,project,selected,guards);need(check==rec,'environment rank ancestry changed')
    return dict(format=RULES,request=source['request'],efp=pin(ea),noc=pin(rec[nid][1]),drc=pin(rec[did][1]),source=source,rate=rate,shot=shot,i=i,
        original_rank_recipe_sha256=old['expected_recipe_sha256'],environment=d,
        native_layer_roster=[dict(id=l['id'],role=l['kind'],status='HELD_SEPARATE_ART_OR_EFFECT' if l['id'] in unresolved else 'DEPTH_RANK_CANDIDATE_SOURCE') for l in F['layerplan']['layers']],
        additional_prop_surfaces=prop_ids,unresolved_native_layers=unresolved,holds=holds,
        production_eligible=False,authority='DISTINCT_ENVIRONMENT_RANK_CANDIDATE_ONLY'),passes,owners

def checked_receiver(c,m,rec,aid,pref,light,lref,rows):
    a=rec[aid][1];d=RPV.jd(rec,aid);need(a['kind']==RECEIVER and a.get('draft') is False,'wrong shadow receiver declaration kind')
    expected={pref['id'],light['id'],lref['id']}|{r['asset']['id'] for r in d['receivers']}
    need(set(PC.noncode(a,rec))==expected,'shadow receiver lacks exact selected source/lighting/geometry')
    decl=receiver_shape(d,pref,lref,light,rows)
    signers=[]
    for role in ('owner','reviewer'):
        sig=d[role];PC.wait(sig is not None,'shadow receiver independent review missing')
        want=receiver_facts(m.project,d,rec[pref['id']][1],role)
        need(isinstance(sig,dict) and set(sig)==set(SG.FORM)|{'sig'} and all(sig.get(k)==v for k,v in want.items() if k not in ('signer','key_id','event','time')),'shadow receiver review wrong source scope')
        need(not SG.counts({k:sig[k] for k in SG.FORM},sig['sig'],m.trust,role,m.ledger()),'shadow receiver independent signature invalid')
        signers.append(sig['key_id'])
    need(signers[0]!=signers[1],'shadow receiver approval must be independent')
    return decl


def path_for(i):
    need(isinstance(i,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._ -]{0,63}',i) is not None,'invalid derived environment rank plan id')
    return PATH+i+'.json'

def declaration(o):
    need(isinstance(o,dict) and set(o)=={'id','kind','path','shot','frames'} and isinstance(o['id'],str) and o['id'] and o['kind']==KIND and o['path']==path_for(o['id']) and isinstance(o['shot'],str) and o['shot'] and o['shot']!='all' and isinstance(o['frames'],list) and len(o['frames'])==2 and type(o['frames'][0]) is int and o['frames'][0]>=0 and o['frames'][0]==o['frames'][1],'wrong exact native one-tick environment rank declaration')
    return o

def stage(m,root,project,selected,guards,output,declared,*,code_only=True):
    need(code_only is False,'code-only preview cannot write environment rank metadata')
    declaration(declared);p=CW.attempt_folder(m,output)
    d,_,_=derive(m,root,project,selected,guards,declared['shot'],declared['frames'])
    raw=MW.canon(d)+b'\n';f=W.atomic_stage(m,p,declared['path'],raw)
    try:
        again,_,_=derive(m,root,project,selected,guards,declared['shot'],declared['frames'])
        need(PC.same(d,again) and f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==P.sha(raw),'environment rank metadata changed')
    except Exception:
        if f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==P.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=KIND,output=dict(id=declared['id'],kind=KIND,path=declared['path'],sha256=P.sha(raw)),
       scope=dict(shot=declared['shot'],frames=declared['frames']),selected=[pin(m.d['artifacts'][i]) for i in selected],
       guards=[pin(m.d['artifacts'][i]) for i in guards],must_register_draft=True,production_eligible=False,authority='PRIVATE_ENVIRONMENT_RANK_METADATA_ONLY')

def row(c,rule,v,msg):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=rule,verdict=v,entity=c.id,unit='environment-frame',shot=a.get('shot') or 'all',frames=a.get('frames'),
        units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,
        expected='exact source-driven independent environment rank layer and distinct shadow responsibility; no renderer approval',
        evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',source='exact registered EFP/NOC/DRC source and independent numeric recomposition',
            artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker='render/environment_rank_layers.py',checker_version=RULES))

def gate(c):
    try:
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id]
        need(a['kind']==KIND and a.get('draft') is True and p==Path(c.file).resolve() and all(c.m.d['artifacts'].get(i)==b for i,(_,b) in rec.items()),'wrong/stale draft environment rank plan')
        d,_,_=derive(m,c.root,c.project,PC.selected(a),PC.guarded(a),a.get('shot'),a.get('frames'))
        need(PC.same(d,RPV.jd(rec,c.id)) and G.closure(G.Manifest(m.path,project=m.project,trust=m.trust),c.id,G.declared_paths(c))==rec,'environment rank plan differs from current source')
        return [row(c,RULE,'PASS','exact source-conserving finite set/prop split and rank recomposition'),row(c,HOLD,'NEEDS REVIEW','; '.join(d['holds'])[:500])]
    except PC.Hold as e:return [row(c,HOLD,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [row(c,RULE,'FAIL',str(e)[:300])]

def receiver_gate(c):
    """Independent signed source declaration, not proof of actual neutral or
    physically measured receiver illumination."""
    try:
        from gateset import Ctx
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id]
        need(a['kind']==RECEIVER and a.get('draft') is False and p==Path(c.file).resolve() and all(c.m.d['artifacts'].get(i)==b for i,(_,b) in rec.items()),'wrong/stale shadow receiver source')
        by={k:G.direct(a,rec,k) for k in (ER.KIND,EFP.LIGHT,'background-layout')}
        need(all(len(v)==1 for v in by.values()),'exact selected package/light/layout required')
        pid,light,lid=(by[k][0] for k in (ER.KIND,EFP.LIGHT,'background-layout'))
        pc=Ctx(c.root,c.project,rec[pid][0],m=m,id=pid);loaded=ER.load(pc)
        need(RPV.jd(rec,pid)['inputs']['background-layout']==pin(rec[lid][1]),'shadow receiver from foreign layout')
        L=loaded[4](next(iter(loaded[3]['rates'])))
        EFP.checked_light(c,m,rec,lid,light,L)
        checked_receiver(c,m,rec,c.id,pin(rec[pid][1]),pin(rec[light][1]),pin(rec[lid][1]),loaded[5])
        ER.fresh(pc,loaded[0],loaded[1])
        return [row(c,RECEIVER_RULE,'PASS','independently signed authored receiver shadow responsibility only; no observed physical illumination')]
    except PC.Hold as e:return [row(c,RECEIVER_RULE,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [row(c,RECEIVER_RULE,'FAIL',str(e)[:300])]


REGISTRY=[
 dict(id=RULE,token='RULE',family='world',department='compositing',purpose='exact source-conserving static set/prop split and independent depth-ranked composition',
      applies_to=['environment','frame'],checker='render/environment_rank_layers.py:gate',inputs=[KIND,EFP.KIND,N.KIND,D.KIND,'renderrequest'],unit='environment-frame',
      tolerance='exact source pixel conservation, finite ownership and rank reconstruction',tolerance_source='registered EFP/NOC/DRC native source and independently derived environment geometry',severity='blocking',
      controls=['environment_rank_layers:test_exact_split_two_layouts','environment_rank_layers:test_no_duplicate_static_source'],
      faults=['environment_rank_layers:test_foreign_noc_source','environment_rank_layers:test_prop_cannot_be_static_set','environment_rank_layers:test_registered_missing_roles']),
 dict(id=HOLD,token='HOLD',family='world',department='compositing',purpose='hidden clean receiver, missing independent static illumination, actor shadows/effects and rank consumer unresolved',
      applies_to=['environment','frame'],checker='render/environment_rank_layers.py:gate',inputs=[KIND,RECEIVER],unit='environment-frame',
      tolerance='no duplicate lighting or inferred hidden source',tolerance_source='independent source observation and authored shadow responsibility',severity='blocking',
      controls=['environment_rank_layers:test_unshadowed_responsibility_required'],faults=['environment_rank_layers:test_exact_efp_shadow_replay']),
 dict(id=RECEIVER_RULE,token='RECEIVER_RULE',family='world',department='lighting',purpose='separate independently signed unshadowed receiver source responsibility, not physical illumination',
      applies_to=['environment','material'],checker='render/environment_rank_layers.py:receiver_gate',inputs=[RECEIVER,ER.KIND,EFP.LIGHT,'plate'],unit='environment-frame',
      tolerance='exact selected source RGBA/receiver/state and independent signature',tolerance_source='registered observed source art and author declared responsibility',severity='blocking',
      controls=['environment_rank_layers:test_shadow_receiver_exact_source','environment_rank_layers:test_receiver_signature_exactness'],faults=['environment_rank_layers:test_receiver_signature_exactness'])]
