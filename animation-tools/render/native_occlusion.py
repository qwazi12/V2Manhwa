"""Actual bounded per-pixel native environment/actor interval compositor.

Geometry and observed alpha/depth must come from independent, registered
inputs in a future production gate. This memory core never infers anatomy,
fills unseen material, certifies visual art, or writes media. The caller
supplies the independently required actor/part roster and depth observations;
a missing witness remains an explicit unknown, not a guessed root depth.
"""
import numpy as np
from finish import background_observation as V,layers as L
from render import environment_visual as EV
from world import background_plan as B
from finish import production_cels as PC

RULES='native-occlusion-memory-1'
EPS=1e-6
MAX_PIXELS=2_100_000
MAX_LAYERS=256
BACKGROUND=EV.BACKGROUND

def need(x,msg):
    if not x:raise ValueError(msg)

def depth_hash(a):
    # NaN unknown and +inf known sky are distinct. No collapsed sentinel.
    return V.digest(np.where(np.isnan(a),-1,a).astype('<f8'))

def arrays(layer,shape):
    need(set(layer)=={'rgba','support','alpha_known','near','far'},'wrong layer input schema')
    a=layer['rgba'];support=layer['support'];k=layer['alpha_known'];near=layer['near'];far=layer['far']
    need(isinstance(a,np.ndarray) and a.shape==(*shape,4) and a.dtype==np.uint8,'wrong RGBA canvas')
    need(all(isinstance(x,np.ndarray) and x.shape==shape and x.dtype==bool for x in (support,k)),'wrong ownership support or observation mask')
    need(all(isinstance(x,np.ndarray) and x.shape==shape and x.dtype==np.float64 for x in (near,far)),'wrong per-pixel metric depth canvas')
    need(np.all(k|support) and not np.any(a[~k]) and not np.any(a[~support]),'paint outside observed support or unsupported alpha')
    need(not np.any((a[:,:,3]==0)&np.any(a[:,:,:3]!=0,axis=2)),'transparent pixel must be canonical zero')
    finite=np.isfinite(near)&np.isfinite(far)
    sky=np.isposinf(near)&np.isposinf(far)
    missing=np.isnan(near)&np.isnan(far)
    need(np.all(finite|sky|missing) and np.all(near[finite]>0) and np.all(near[finite]<=far[finite]),'invalid/nonmetric depth interval')
    active=support&((a[:,:,3]>0)|~k)
    need(not np.any(~active&~missing),'depth on absent or transparent observed support')
    return active,finite,sky

def actor_pin(unit,source,scope,layer):
    """Immutable exact observation binding, NOT an independent runtime
    signature or art approval; that remains the outer gate's responsibility."""
    active,finite,sky=arrays(layer,layer['support'].shape)
    need(not np.any(sky),'actor cannot own infinite sky depth')
    need(isinstance(source,dict) and set(source)=={'id','kind','version','fp','sha256'} and
         isinstance(unit,str) and unit and type(source['version']) is int and source['version']>0,'exact actor source pin required')
    return dict(format=RULES,unit=unit,source=source,scope_sha256=B.digest(scope),
        rgba_sha256=V.digest(layer['rgba']),support_sha256=V.digest(layer['support']),
        alpha_known_sha256=V.digest(layer['alpha_known']),near_sha256=depth_hash(layer['near']),
        far_sha256=depth_hash(layer['far']),authority='NUMERIC_OBSERVATION_BINDING_ONLY')

def env_layers(geometry,expected):
    """Convert independently measured environment geometry and mapped source
    art into the same interval representation, no flattened prop ordering."""
    shape=geometry['front'].shape;out={}
    need(BACKGROUND in expected,'missing environment background')
    for sid,e in expected.items():
        support=e['geometric'].copy()
        if sid==BACKGROUND:
            # Every frame pixel requires some background; absence of finite
            # geometry is unknown space, not proof of a transparent painting.
            support=np.ones(shape,bool)
        known=e['known'];a=e['rgba'];z=e['depth']
        need(np.array_equal(a[:,:,3]==255,known),'environment source RGBA/ownership mismatch')
        near=np.full(shape,np.nan);far=near.copy()
        # Known sky only where independently projected background ownership
        # is established. Unregistered space has no certified depth.
        valid=support&~geometry['tie']&np.isfinite(z)
        if sid==BACKGROUND:valid|=support&~geometry['tie']&np.isposinf(z)&(e['labels']>=0)
        near[valid]=z[valid];far[valid]=z[valid]
        out[sid]=dict(rgba=a.copy(),support=support,alpha_known=known|~support,near=near,far=far)
    return out

def bind_actors(shape,scope,required,observations,env_ids):
    """Each exact required actor/part gets exactly its own independently
    supplied observation, or a conservative unknown support declaration.
    Missing layer data is not invisibility. No source swapping or new layer."""
    need(isinstance(required,dict) and isinstance(observations,dict) and set(required)==set(observations),'missing or foreign actor/part observation')
    need(not (set(required)&set(env_ids)),'actor/environment layer identity collision')
    out={}
    for unit,spec in sorted(required.items()):
        need(set(spec)=={'source','support_sha256'} and isinstance(unit,str) and unit,'invalid required actor/part')
        entry=observations[unit]
        need(set(entry)=={'layer','receipt'} and entry['receipt']==actor_pin(unit,spec['source'],scope,entry['layer']),'actor observation stale/camera/source/alpha/depth mismatch')
        need(entry['receipt']['support_sha256']==spec['support_sha256'],'actor observed support differs from independently required coverage')
        arrays(entry['layer'],shape);out[unit]=entry['layer']
    return out

def compose(by_layer):
    """Bounded vectorized front-to-back interval proof, then deterministic
    reverse integer composition of the proven contributors. Pixels with
    overlapping depth intervals or unknown alpha/depth are withheld unless
    already hidden by a proven nearer opaque contributor. Each unresolved
    layer obligation is retained independently of visibility."""
    need(isinstance(by_layer,dict) and BACKGROUND in by_layer and 0<len(by_layer)<=MAX_LAYERS,'missing background or layer resource cap')
    ids=sorted(by_layer);shape=by_layer[BACKGROUND]['support'].shape
    need(len(shape)==2 and 0<np.prod(shape)<=MAX_PIXELS,'frame resource cap')
    N=len(ids);h,w=shape
    # Work is O(N² pixels); memory cap must not silently subsample.
    need(N*h*w<=30_000_000,'layer-pixel resource cap')
    active=[];near=[];far=[];unknown={};rgba=[];klist=[]
    for sid in ids:
        v=by_layer[sid];a,finite,sky=arrays(v,shape)
        active.append(a);near.append(v['near']);far.append(v['far']);rgba.append(v['rgba']);klist.append(v['alpha_known'])
        unknown[sid]=a&(~v['alpha_known']|~(finite|sky))
    active=np.stack(active);original=active.copy();near=np.stack(near);far=np.stack(far);rgba=np.stack(rgba);known=np.stack(klist)
    # Keep hidden depth ambiguities as independent obligations, even when a
    # nearer fully opaque object determines the displayed pixel.
    overlap={sid:np.zeros(shape,bool) for sid in ids}
    for j,sid in enumerate(ids):
        for k in range(j+1,N):
            with np.errstate(invalid='ignore'):
                ordered=(far[j]+EPS<near[k])|(far[k]+EPS<near[j])
            ambiguous=original[j]&original[k]&~ordered
            overlap[sid]|=ambiguous;overlap[ids[k]]|=ambiguous
    unresolved=np.ones(shape,bool);blocked=np.zeros(shape,bool);opaque=np.zeros(shape,bool)
    order=[];top=np.full(shape,-1,np.int32);contributed=np.zeros_like(active)
    # At each pixel, nearest candidate is chosen only if its farthest
    # possible depth lies strictly before every other active near bound.
    for _ in range(N):
        if not unresolved.any():break
        count=active.sum(axis=0);any_active=count>0
        # Unknown near bounds cannot be moved behind other layers.
        rank=np.where(active,np.where(np.isnan(near),-np.inf,near),np.inf)
        first=rank.argmin(axis=0)
        idx=np.indices(shape);ix=(first,idx[0],idx[1])
        # argmin on all +inf may choose an inactive layer; select the sole
        # remaining active sky deterministically.
        sole=(count==1)
        first=np.where(sole,np.argmax(active,axis=0),first);ix=(first,idx[0],idx[1])
        selected_far=far[ix];valid=unresolved&any_active&active[ix]&known[ix]&~np.isnan(selected_far)
        remaining=active.copy();remaining[ix]=False
        # No boundary crossing, no midpoint/priority tie-break.
        others_near=np.where(remaining,np.where(np.isnan(near),-np.inf,near),np.inf).min(axis=0)
        with np.errstate(invalid='ignore'):
            valid &= sole|(selected_far+EPS<others_near)
        # Infinite sky can only be terminal. Unknown depths need no guessed
        # order even if a single layer remains, since geometry is unproven.
        fail=unresolved&~valid;blocked|=fail;unresolved&=valid
        if not valid.any():break
        step=np.where(valid,first,-1).astype(np.int32);order.append(step)
        contributed[ix]|=valid
        top=np.where(valid&(top<0),first,top)
        alpha=rgba[ix][...,3]
        done=valid&(alpha==255);opaque|=done
        active[ix]&=~valid
        unresolved&=~done
    blocked|=unresolved|~opaque
    display=np.zeros((h,w,4),np.uint8);display[~blocked,3]=255
    # Reuse existing straight-alpha integer over on the known opaque bottom;
    # no approximate premultiplication or candidate depth from alpha value.
    yy,xx=np.indices(shape)
    for step in reversed(order):
        good=(step>=0)&~blocked
        if not good.any():continue
        src=rgba[np.maximum(step,0),yy,xx]
        display[good,:3]=L.over(display[:,:,:3],src)[good]
    top[blocked]=-1
    visible={sid:contributed[j]&~blocked for j,sid in enumerate(ids)}
    hidden={sid:original[j]&~contributed[j]&~blocked for j,sid in enumerate(ids)}
    return dict(rgba=display,display_known=~blocked,ambiguous_or_unknown=blocked,top_layer=top,layer_ids=ids,
        visible=visible,hidden=hidden,underlying_unknown=unknown,underlying_depth_overlap=overlap,production_eligible=False,
        authority='INTERVAL_OCCLUSION_MEMORY_ONLY')

def frame(L,shot,i,environment,scope,required,observations):
    """Actual native geometry + source-derived environment + independent
    actor part alpha/depth input. Expected scope is separate and exact."""
    need(scope==environment['target'],'actor observation expected target scope differs')
    geometry,expect=EV.expected(L,shot,i,environment)
    env=env_layers(geometry,expect)
    act=bind_actors(geometry['front'].shape,scope,required,observations,env)
    out=compose({**env,**act});out['scope']=scope
    out['geometry_unknown']=list(environment.get('no_surface_objects',[]))
    out['underlying_environment_unknown']=environment['unknown_background']|environment['unknown_foreground']|geometry['tie']
    return out


def native_required(qref,q,F,rate,shot,i,specs,supports):
    """Adapter to exact native_raster_worker recipe/use roster. Pure metadata
    comparison, not registry approval; a production caller obtains specs
    from current W.prepare_recipe and supports from independent observation.
    No arbitrary source ID, absent actor silently dropped, or pose extrapolation.
    """
    from render import native_raster_worker as W
    rate=str(rate);entries=W.native(q,F)
    expected={k[2]:v for k,v in entries.items() if k[0]==rate and
        (v['entry']['shot'],v['entry']['i'])==(shot,i) and v['layer']['kind']=='part'}
    need(set(supports)==set(expected),'independent support roster missing/foreign native actor layer')
    chosen={}
    for s in specs:
        recipe=s['recipe'];z=recipe['source']
        if z['kind']!='part':continue
        need(PC.same(s,W.spec(qref,recipe,s['uses'])),'stale native materialization recipe identity')
        for u in s['uses']:
            if (u['rate'],u['shot'],u['i'])!=(rate,shot,i):continue
            k=u['layer'];need(k in expected and k not in chosen,'foreign/repeated native actor use')
            e=expected[k];p=e['part'];state=p['state'] if p else 'absent'
            want=dict(rate=rate,n=e['entry']['n'],i=i,shot=shot,layer=k,drawn_i=p['drawn_i'] if p else None)
            need(PC.same(u,want),'native part use clock/held drawing differs')
            m=supports[k]
            need(isinstance(m,np.ndarray) and m.dtype==bool and m.shape==(q['size'][1],q['size'][0]),'independent support canvas differs')
            if state=='out' or p is None:need(not m.any(),'absent/out actor has nonempty support')
            if state in ('visible','partial'):need(m.any(),'visible actor missing independent support')
            # Occluded part may have unknown support; no amodal inference.
            chosen[k]=dict(source=z['cel'],support_sha256=V.digest(m))
    need(set(chosen)==set(expected),'required native actor source recipe missing')
    return chosen
