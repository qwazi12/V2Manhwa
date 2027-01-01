"""Full-pixel background geometry and independent plate observation evidence.

No raster creation or renderer. A human's plate observation may establish what
they saw in the exact approved RGB, not establish missing source/world truth.
The gate replays E3 and finite ray geometry before consulting any observation.
"""
import hashlib, sys
from pathlib import Path
import cv2
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import signer as SG
from manifest import Manifest
from world import background_gate as G, background_plan as B
RULES='background-observation-2'
KIND='background-observation'
FORMAT='background-observation-1'
OBS='background-plate-observation-1'
REGISTRY=[dict(id='BVO-0'+str(i),family='world',department='background',purpose=p,
    applies_to=a,checker='finish/background_observation.py:gate',
    inputs=['background-requests','background-plate-catalog','plate','data'],
    unit='background-frame',tolerance='exact pixel centers and exact current records',
    tolerance_source='finite native camera ray intersection; integer pixel ownership',
    severity='blocking',controls=[c],faults=[f])
    for i,p,a,c,f in [
        (1,'current exact E3 and finite geometry/depth ledger',['studio','frame'],'background_observation:test_control','background_observation:test_changed_result'),
        (2,'full plate pixel observations independently bound, no inferred actor-free image',['environment','frame'],'background_observation:test_control','background_observation:test_bad_mask'),
        (3,'unknown source/art/lighting/depth remains unwaivable',['environment','material'],'background_observation:test_missing','background_observation:test_missing')]]
REGISTRY[1]['faults'] += ['source_review_identity:test_legacy_plate_scope','source_review_identity:test_native_plate_owner_event']
need=G.need

def ref(a):return {k:a[k] for k in ('id','kind','version','fp','sha256')}
def digest(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()

def rays(L,shot,i):
    """Vectorized independent finite ray intersections for every pixel centre."""
    loc=L.shotloc[shot]['location'];geo=L.geometry(loc,i);cam=L.cams[shot][i]
    w,h=L.w,L.h
    yy,xx=np.mgrid[0:h,0:w];dirs=np.stack([xx+.5,yy+.5,np.ones_like(xx)],axis=-1)@cam[2].T
    origin=cam[1];sky=L.locations[loc]['sky']
    ids=sorted(geo);D=np.full((h,w),np.inf);F=D.copy()
    labels=np.full((h,w),-1,np.int32);front=labels.copy()
    tied=np.zeros((h,w),bool);ftied=tied.copy()
    for j,sid in enumerate(ids):
        o=geo[sid];poly=o['world'];n=o['normal']
        den=dirs@n
        with np.errstate(divide='ignore',invalid='ignore'):
            t=((poly[0]-origin)@n)/den
            pts=origin+dirs*t[...,None]
            ok=(abs(den)>B.EPS)&(t>B.EPS)&np.isfinite(t)
            for a,b in zip(poly,np.roll(poly,-1,axis=0)):
                ok &= (np.cross(b-a,pts-a)@n>=-B.EPS)
            for depths,labs,ties in [(F,front,ftied)]+([] if o['role']=='prop' else [(D,labels,tied)]):
                new=ok &(t<depths-B.EPS)
                eq=ok & (abs(t-depths)<=B.EPS)
                ties[new]=False;ties[eq]=True
                labs[new]=j;depths[new]=t[new]
    if sky:labels[labels<0]=len(ids);ids.append(sky['id'])
    return dict(ids=ids,labels=labels,depth=D,front=front,front_depth=F,tie=tied|ftied,dirs=dirs,geometry=geo,cam=cam)

def canonical_depth(x):
    # Use exact float64 little-endian canonical finite/unknown values.
    return np.where(np.isfinite(x),np.round(x,9),-1).astype('<f8')

def unpack(runs,n,allowed):
    need(isinstance(runs,list),'observation runs must be list')
    out=np.empty(n,np.int32);k=0
    for r in runs:
        need(isinstance(r,list) and len(r)==2 and type(r[0]) is int and r[0]>0 and k+r[0]<=n,'invalid/overflow pixel runs')
        need(r[1] is None or r[1] in allowed,'foreign observed surface')
        out[k:k+r[0]]= -1 if r[1] is None else allowed.index(r[1]);k+=r[0]
    need(k==n,'incomplete pixel observation')
    return out

def plate_facts(d,asset,project):
    return SG.facts(action='observe-background-plate',project=project,artifact=asset['id'],version=asset['version'],
        fingerprint=asset['fp'],sha256=asset['sha256'],shot=d['guide_shot'],gate='background-visual-observation',
        rule_version=RULES,entity=asset['id'],unit='plate',units=[asset['id']],decision='PASS',
        evidence=B.digest({k:v for k,v in d.items() if k!='signature'}))

def validate_observation(d,asset,plate,L,records,m,source_ancestors,obsparents,ledger):
    B.keys(d,{'format','asset','guide_shot','guide_i','size','rgb_sha256','surface_runs','surface_rgb','source_refs','source_and_state_review','signature'},'observation')
    need(d['format']==OBS and d['asset']==ref(asset),'wrong observed plate identity/version')
    need([d['guide_shot'],d['guide_i'],d['size']]==[plate['guide_shot'],plate['guide_i'],plate['size']],'wrong plate guide')
    raw=records[asset['id']][0].read_bytes();decoded=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_COLOR)
    need(decoded is not None and decoded.shape==(L.h,L.w,3),'decoded RGB shape')
    rgb=decoded[:,:,::-1].copy();need(d['rgb_sha256']==digest(rgb),'decoded RGB digest mismatch')
    g=rays(L,plate['guide_shot'],plate['guide_i'])
    labs=unpack(d['surface_runs'],L.w*L.h,g['ids']).reshape(L.h,L.w)
    known=labs>=0
    need(np.all((~known)|((labs==g['labels']) & ~g['tie'])),'observed surface contradicts finite guide/depth')
    need(isinstance(d['surface_rgb'],dict) and set(d['surface_rgb'])=={g['ids'][j] for j in np.unique(labs[known])},'observed RGB surface roster mismatch')
    for sid,v in d['surface_rgb'].items():
        mask=labs==g['ids'].index(sid)
        # Exact RGB per observed ownership; no guess from neutral material color.
        need(v=={'pixels':int(mask.sum()),'rgb_sha256':digest(rgb[mask])},'decoded observed material pixels mismatch')
    need(isinstance(d['source_refs'],list),'invalid independent source evidence refs')
    seen=set()
    for q in d['source_refs']:
        need(isinstance(q,dict) and q.get('id') in records,'unregistered observation source')
        j=q['id'];need(j not in seen and q==ref(records[j][1]) and j in obsparents and j in source_ancestors
            and records[j][1]['kind'] in ('panel','data'),'foreign/stale/self-described source evidence')
        seen.add(j)
    v=d['source_and_state_review'];need(isinstance(v,dict) and set(v)=={'source_material','palette_and_light','actor_prop_free','location_weather_damage'}
        and all(x in ('OBSERVED_MATCH','UNKNOWN','MISMATCH') for x in v.values()),'invalid visual review fields')
    need('MISMATCH' not in v.values(),'independent visual mismatch')
    sig=d['signature'];expected=plate_facts(d,asset,m.project)
    valid=isinstance(sig,dict) and set(sig)==set(SG.FORM)|{'sig'} and all(sig.get(k)==x for k,x in expected.items() if k not in ('signer','key_id','event','time'))
    need(sig is None or valid,'invalid signed observation facts')
    if valid:
        # Exact independent reviewer enrollment and distinct actual owner key.
        # The native catalog wrapper does not contain key_id.
        from studio import source_review_identity as SRI
        reviewer=SRI.role(m,sig,'reviewer',ledger)
        SRI.apart(reviewer,SRI.plate_owner(m,asset,plate))
    # Signed review proves the observer's claim, not unknown source/physical truth.
    return g,labs,valid and bool(seen) and all(x=='OBSERVED_MATCH' for x in v.values())

def derive(c,outid):
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
    records=G.closure(m,outid,G.declared_paths(c));a=records[outid][1]
    need(all(c.m.d['artifacts'].get(j)==b for j,(_,b) in records.items()),'stale manifest snapshot')
    need(a.get('draft') is True,'background observation must remain diagnostic draft')
    need(a['kind']==KIND and Path(c.file).resolve()==records[outid][0],'wrong visual evidence record')
    direct=lambda kind:G.direct(a,records,kind)
    jj=direct('background-requests');need(len(jj)==1,'exact E3 request is required')
    rid=jj[0]
    from gateset import Ctx
    result=G.exact(Ctx(c.root,c.project,records[rid][0],m=m,id=rid))
    ra=records[rid][1]
    ids={k:G.direct(ra,records,kind)[0] for k,(kind,fmt) in G.KINDS.items()}
    data={k:B.read(records[j][0]) for k,j in ids.items()}
    motion,camera,plan,layout,cat=(data[k] for k in ('motion','camera','plan','layout','plates'))
    clock=B.MotionClock.from_motion(motion);fps=B.export_rate(result['fps']);w,h=plan['size']
    # Explicit resource cap: oversized runs must be split/streamed later, not sample silently.
    need(w*h<=2_100_000 and w*h*len(result['frames'])<=100_000_000,'full pixel verification resource bound; no sampled fallback')
    L=B.Layout(motion,layout,plan,camera,clock,fps,w,h)
    plates={p['id']:p for p in cat['plates'] if p['id'] in result['approved_plate_sources']}
    source_ancestors=set(G.closure(m,ids['plan'],G.declared_paths(c)))|set(G.closure(m,ids['layout'],G.declared_paths(c)))
    obs={};opins=[]
    for j in direct('data'):
        p,b=records[j]
        if p.suffix!='.json':continue
        d=B.read(p)
        if not isinstance(d,dict) or d.get('format')!=OBS:continue
        aid=d['asset']['id'];need(aid in plates and aid not in obs,'foreign/duplicate observation')
        parents={x['id'] for x in b['parents']}
        need({aid,rid}<=parents,'observation missing exact plate/request parents')
        obs[aid]=validate_observation(d,records[aid][1],plates[aid],L,records,m,source_ancestors,parents,c.m.ledger())
        opins.append(ref(b))
    frames=[]
    for f in result['frames']:
        shot,i=f['shot'],f['i'];g=rays(L,shot,i);labels=g['labels'];covered=np.zeros((h,w),bool)
        # Reproject every background pixel into the independently observed source
        # guide, checking both side and finite nearest surface at that exact UV.
        for aid,(gg,masks,valid) in obs.items():
            plate=plates[aid]
            if not valid or plate['location']!=f['location'] or plate['state']!=f['state']['id'] or not B.same_dynamic_set(g['geometry'],gg['geometry']):continue
            for sid in plate['surfaces']:
                if sid not in g['ids'] or sid not in gg['ids']:continue
                sel=(labels==g['ids'].index(sid))& ~g['tie'] & ~covered
                if not np.any(sel):continue
                d=g['dirs'][sel]
                if sid in g['geometry']:
                    cur=g['geometry'][sid];old=gg['geometry'][sid]
                    pt=g['cam'][1]+d*g['depth'][sel,None]
                    q=(pt-cur['p'])@cur['R']@old['R'].T+old['p']
                    z=q@gg['cam'][0][:,:3].T+gg['cam'][0][:,3]
                    ok=(d@cur['normal'])*((q-gg['cam'][1])@old['normal'])>0
                else:
                    z=d@gg['cam'][0][:,:3].T;ok=np.ones(len(d),bool)
                with np.errstate(invalid='ignore',divide='ignore'):
                    uv=z[:,:2]/z[:,2,None]
                ok &= (z[:,2]>B.EPS)& np.isfinite(uv).all(axis=1)&(uv[:,0]>=0)&(uv[:,0]<w)&(uv[:,1]>=0)&(uv[:,1]<h)
                # Source observed raster ownership and exact continuous guide ray,
                # not merely guide pixel centers. Boundary uncertainty withheld.
                out=np.zeros(len(d),bool)
                k=np.flatnonzero(ok)
                if len(k):
                    puv=uv[k]
                    ml=masks[puv[:,1].astype(int),puv[:,0].astype(int)]==gg['ids'].index(sid)
                    k=k[ml];puv=uv[k]
                    # Actual continuous guide-ray geometry vectorized; identical
                    # convex polygon/depth test, no sampled grid fallback.
                    dirs=np.c_[puv,np.ones(len(k))]@gg['cam'][2].T
                    depth=np.full(len(k),np.inf);lab=np.full(len(k),-1,int);ties=np.zeros(len(k),bool)
                    for j,t_id in enumerate(gg['ids']):
                        surface=gg['geometry'].get(t_id)
                        if surface is None or surface['role']=='prop':continue
                        n=surface['normal'];poly=surface['world'];den=dirs@n;eye=gg['cam'][1]
                        with np.errstate(invalid='ignore',divide='ignore'):
                            t=((poly[0]-eye)@n)/den;pts=eye+dirs*t[:,None]
                            inside=(abs(den)>B.EPS)&(t>B.EPS)&np.isfinite(t)
                            for v,v2 in zip(poly,np.roll(poly,-1,axis=0)):
                                inside &= np.cross(v2-v,pts-v)@n>=-B.EPS
                            new=inside&(t<depth-B.EPS);eq=inside&(abs(t-depth)<=B.EPS)
                        ties[new]=False;ties[eq]=True;depth[new]=t[new];lab[new]=j
                    if sid in gg['geometry']:
                        out[k]=(lab==gg['ids'].index(sid))&~ties&(abs(depth-z[k,2])<=1e-6)
                    else:out[k]=lab<0
                covered[sel]=out
        frames.append(dict(frame=f['frame'],shot=shot,i=i,location=f['location'],state=f['state'],
            camera_sha256=B.digest(f['camera_matrix']),materials_sha256=B.digest(f['surface_materials']),
            palette_sha256=B.digest(f['palette']),object_ledger_sha256=B.digest(f['object_ledger']),
            surface_ids=g['ids'],background_labels_sha256=digest(labels.astype('<i4')),
            background_depth_sha256=digest(canonical_depth(g['depth'])),front_labels_sha256=digest(g['front'].astype('<i4')),
            front_depth_sha256=digest(canonical_depth(g['front_depth'])),ambiguous=int(g['tie'].sum()),
            known=int(covered.sum()),unknown=w*h-int(covered.sum()),pixels=w*h,no_surface_objects=f['no_surface_objects']))
    need(a.get('shot') in (None,'all') and a.get('frames') in (None,[0,len(frames)-1]),'visual evidence scope mismatch')
    again=Manifest(m.path,project=m.project,trust=m.trust)
    need(G.closure(again,outid,G.declared_paths(c))==records,'current records changed')
    return dict(format=FORMAT,version=RULES,request=ref(ra),observations=sorted(opins,key=lambda v:v['id']),frames=frames,
        production_eligible=False,status='NEEDS REVIEW',
        limitations='Observation attribution and full pixel-center geometry only; source/metric/physical lighting, whole art and actor interaction remain separate')

def row(c,rule,verdict,message,units):
    a=c.m.d['artifacts'].get(c.id,{})
    return dict(rule=rule,verdict=verdict,entity=c.id,unit='background-frame',shot=a.get('shot') or 'all',frames=a.get('frames'),
        units=units if verdict=='PASS' else [],missing=units if verdict!='PASS' else [],observed=message,
        expected='full native pixel coverage and independent exact source-linked observations',
        evidence=dict(kind='measured' if verdict!='NEEDS REVIEW' else 'declared',source='exact E3 geometry/approved raster and independently signed observation',artifact=c.id,version=a.get('version'),sha256=a.get('sha256'),fingerprint=a.get('fp'),checker='finish/background_observation.py',checker_version=RULES))
def gate(c):
    try:
        d=derive(c,c.id);need(B.same(d,B.read(c.file)),'visual observation ledger differs from exact replay')
    except (Exception,SystemExit) as e:return [row(c,'BVO-01','FAIL',str(e)[:250],[c.id])]
    frames=[f['frame'] for f in d['frames']]
    bad=[f['frame'] for f in d['frames'] if f['unknown'] or f['ambiguous'] or f['no_surface_objects']]
    out=[row(c,'BVO-01','PASS',f'{len(frames)} full pixel-center geometry/depth/prop/state rows exact',frames)]
    out.append(row(c,'BVO-02','NEEDS REVIEW' if bad else 'PASS','unwaivable missing/ambiguous independently observed pixel coverage' if bad else 'all pixel centers reproject to independently signed observed plate ownership',bad or frames))
    out.append(row(c,'BVO-03','NEEDS REVIEW','source visual truth, physical lighting/actor interaction and actual final plate art remain unapproved',frames))
    return out
