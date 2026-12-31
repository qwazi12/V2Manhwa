"""Draft sampled articulated geometry diagnostic. No anatomy, force or release authority.

Each exact convex mesh piece is a closed, outward-wound convex polyhedron.
Decompose concave objects into a verified external union before calling this
kernel; a convex hull is not exact. Sphere bounds contain a guaranteed inner
sphere and a conservative outer sphere. They may coincide for an exact sphere.
Collision within one rigid feature's pieces is intentional; different features
are checked except independently declared adjacent same-actor joints.
"""
import itertools,math,re,hashlib,json
import numpy as np
RULES='articulated-collision-draft-1'
EPS=1e-4
SHA=re.compile(r'[0-9a-f]{64}\Z')
def require(test,msg):
    if not test:raise ValueError(msg)
def vector(v):
    a=np.asarray(v,dtype=float);require(a.shape==(3,) and np.isfinite(a).all(),'invalid vector');return a
def mesh(vertices,faces):
    v=np.asarray(vertices,dtype=float);require(v.ndim==2 and v.shape[1]==3 and len(v)>=4 and np.isfinite(v).all(),'invalid vertices')
    require(len({tuple(x) for x in v})==len(v),'duplicate vertices')
    c=v.mean(0);normals=[];edges=[];tri=[];counts={};used=set();volume=0.
    for f in faces:
        require(len(f)>=3 and len(set(f))==len(f) and all(type(i)==int and 0<=i<len(v) for i in f),'invalid face')
        used.update(f);a,b,d=v[f[:3]];n=np.cross(b-a,d-a);l=np.linalg.norm(n);require(l>1e-12,'degenerate face');n/=l
        require(np.max(np.abs((v[f]-a)@n))<1e-8,'nonplanar face')
        require((c-a)@n<-1e-10 and np.max((v-a)@n)<1e-8,'inward or nonconvex mesh')
        normals.append(n)
        for i,j in zip(f,f[1:]+f[:1]):
            counts[i,j]=counts.get((i,j),0)+1
            e=v[j]-v[i];edges.append(e/np.linalg.norm(e))
        # Convex face winding at every turn; catches bow-tie / malformed face.
        for i,j,k in zip(f,f[1:]+f[:1],f[2:]+f[:2]):
            require(np.cross(v[j]-v[i],v[k]-v[j])@n>1e-12,'nonconvex face or collinear edge')
        for k in range(1,len(f)-1):
            A,B,C=v[[f[0],f[k],f[k+1]]];tri.append([A,B,C]);volume+=(A-c)@np.cross(B-c,C-c)/6
    require(used==set(range(len(v))) and all(x==1 and counts.get((j,i))==1 for (i,j),x in counts.items()) and volume>1e-12,'open/nonmanifold/zero-volume mesh')
    return dict(v=v,n=np.array(normals),e=np.array(edges),tri=np.array(tri),volume=float(volume),lo=v.min(0),hi=v.max(0))
def sphere(center,inner,outer):
    c=vector(center);require(math.isfinite(inner) and math.isfinite(outer) and 0<=inner<=outer and outer>0,'invalid sphere bounds')
    return dict(c=c,inner=float(inner),outer=float(outer),lo=c-outer,hi=c+outer)
def gap_mesh(a,b):
    axes=np.concatenate([a['n'],b['n'],np.cross(a['e'][:,None,:],b['e'][None,:,:]).reshape(-1,3)])
    lengths=np.linalg.norm(axes,axis=1);axes=axes[lengths>1e-10]/lengths[lengths>1e-10,None]
    x=a['v']@axes.T;y=b['v']@axes.T
    return float(np.max(np.maximum(y.min(0)-x.max(0),x.min(0)-y.max(0))))
def distance_mesh(c,p,*,surface=False):
    if not surface and all((c-t[0])@n<=1e-10 for t,n in zip(_first_triangles(p),p['n'])):return 0.
    best=float('inf')
    for A,B,C in p['tri']:
        AB=B-A;AC=C-A;n=np.cross(AB,AC);n/=np.linalg.norm(n)
        d=(c-A)@n;AP=c-d*n-A
        x=AB@AB;y=AB@AC;z=AC@AC;det=x*z-y*y
        u=(z*(AP@AB)-y*(AP@AC))/det;w=(x*(AP@AC)-y*(AP@AB))/det
        if u>=0 and w>=0 and u+w<=1:best=min(best,abs(d))
        for a,b in ((A,B),(B,C),(C,A)):
            e=b-a;t=np.clip((c-a)@e/(e@e),0,1);best=min(best,np.linalg.norm(c-a-t*e))
    return float(best)
def _first_triangles(p):
    # Find a point on each support plane; choose maximal projection.
    return [[p['v'][np.argmax(p['v']@n)]] for n in p['n']]
def overlap(a,b):
    if 'sample_spheres' in a or 'sample_spheres' in b:
        if np.any(a['hi']<b['lo']-EPS) or np.any(b['hi']<a['lo']-EPS):return -1.,-1.
        aa=a.get('sample_spheres',[a]);bb=b.get('sample_spheres',[b])
        low=max(overlap(x,y)[0] for x in aa for y in bb)
        # Outer AABB overlap alone is only a possible bound; magnitude is
        # AABB axis overlap, not a physical penetration depth.
        high=float(np.min(np.minimum(a['hi']-b['lo'],b['hi']-a['lo'])))
        return low,high
    if np.any(a['hi']<b['lo']-EPS) or np.any(b['hi']<a['lo']-EPS):return (-1.,-1.)
    if 'v' in a and 'v' in b:
        g=-gap_mesh(a,b);return g,g
    if 'v' in a:a,b=b,a
    if 'v' in b:
        d=distance_mesh(a['c'],b);return a['inner']-d,a['outer']-d
    d=np.linalg.norm(a['c']-b['c']);return a['inner']+b['inner']-d,a['outer']+b['outer']-d
def validate(doc,expected):
    """expected is trusted externally pinned contract, never read from doc."""
    findings=[];pairs=[]
    def add(status,code,**kw):findings.append(dict(status=status,code=code,**kw))
    try:
        for k in ('native_sha256','geometry_sha256','source_sha256','model_sha256'):
            require(isinstance(expected[k],str) and SHA.fullmatch(expected[k]) and doc.get(k)==expected[k],'binding mismatch '+k)
        require(doc.get('schema')==expected.get('schema')=='articulated-collision-1','schema mismatch')
        payload=hashlib.sha256(json.dumps(doc['frames'],sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
        require(payload==expected['frame_payload_sha256'],'frame payload hash mismatch')
        frames=expected['frames'];require(type(frames)==list and frames==list(range(frames[0],frames[-1]+1)),'noncontiguous expected frames')
        require([x['frame'] for x in doc['frames']]==frames,'missing/duplicate frame')
        features=expected['features'];require(features and len(features)==len(set(features)),'invalid feature registry')
        for fid,f in features.items():
            require(fid==f['actor']+':'+f['feature'] and type(f['joints'])==list and len(set(f['joints']))==len(f['joints']),'invalid feature identity')
        exclusions=set()
        for x in expected.get('adjacent',[]):
            a,b,j=x;require(a!=b and a in features and b in features and features[a]['actor']==features[b]['actor'] and j in features[a]['joints'] and j in features[b]['joints'],'invalid adjacent joint')
            key=tuple(sorted((a,b)));require(key not in exclusions,'duplicate adjacency');exclusions.add(key)
        # All frame features and geometry are bound; no self-declared ignored pairs.
        previous=None
        for row in doc['frames']:
            n=row['frame'];by={};joint_map=row['joints']
            require(set(joint_map)=={f['actor'] for f in features.values()},'actor universe differs')
            for fid,f in features.items():
                require(all(j in joint_map[f['actor']] for j in f['joints']),'missing feature joint')
            for raw in row['geometry']:
                fid=raw['id'];require(fid in features and fid not in by,'unknown/duplicate geometry')
                f=features[fid];require(raw['kind']==f['kind'],'geometry kind mismatch')
                if raw['kind']=='mesh':
                    require(len(raw['pieces'])==f['pieces'] and f['pieces']>0,'missing mesh pieces')
                    vals=[mesh(q['vertices'],q['faces']) for q in raw['pieces']]
                elif raw['kind']=='sphere':
                    require(raw['inner']==f['inner'] and raw['outer']==f['outer'],'sphere radius mismatch')
                    vals=[sphere(raw['center'],raw['inner'],raw['outer'])]
                elif raw['kind']=='bounded_samples':
                    require(len(raw['centers'])==len(raw['radii'])==f['samples'] and f['samples']>0,'bounded samples mismatch')
                    lo=vector(raw['lo']);hi=vector(raw['hi']);require(np.all(lo<hi),'invalid enclosing bounds')
                    ss=[sphere(c,r,r) for c,r in zip(raw['centers'],raw['radii'])]
                    require(all(np.all(x['lo']>=lo-1e-9) and np.all(x['hi']<=hi+1e-9) for x in ss),'inner sample outside bound')
                    vals=[dict(sample_spheres=ss,lo=lo,hi=hi)]
                elif raw['kind']=='sphere_union':
                    require(len(raw['centers'])==f['samples'] and raw['inner']==f['inner'] and raw['outer']==f['outer'],'sphere union mismatch')
                    vals=[sphere(c,raw['inner'],raw['outer']) for c in raw['centers']]
                else:raise ValueError('unknown geometry kind')
                by[fid]=vals
                min_y=min(x['lo'][1] for x in vals)
                if min_y<expected['floor_m']-EPS:
                    guaranteed=min((min(q['lo'][1] for q in x['sample_spheres']) if 'sample_spheres' in x else x['c'][1]-x['inner'] if 'c' in x else x['lo'][1]) for x in vals)
                    add('FAIL' if guaranteed<expected['floor_m']-EPS else 'NEEDS_REVIEW','FLOOR',frame=n,feature=fid,inner_bottom=guaranteed,outer_bottom=float(min_y))
            require(set(by)==set(features),'missing frame feature')
            for a,b in itertools.combinations(sorted(by),2):
                if (a,b) in exclusions:continue
                gaps=[overlap(x,y) for x in by[a] for y in by[b]]
                low=max(x[0] for x in gaps);high=max(x[1] for x in gaps)
                if high>EPS:
                    add('FAIL' if low>EPS else 'NEEDS_REVIEW','COLLISION',frame=n,features=[a,b],inner_overlap=float(low),outer_overlap=float(high))
            for spec in expected.get('segments',[]):
                a=spec['actor'];p,q=(vector(joint_map[a][j]) for j in spec['joints']);error=abs(np.linalg.norm(q-p)-spec['length_m'])
                if error>spec['tolerance_m']:add('FAIL','POSTURE_SEGMENT',frame=n,actor=a,joints=spec['joints'],error_m=float(error))
            for spec in expected.get('motion_limits',[]):
                require(float(expected.get('fps',0))>0 and math.isfinite(float(expected['fps'])),'missing clock')
                a=spec['actor'];joint=spec['joint'];cur=vector(joint_map[a][joint])
                if previous is not None:
                    speed=float(np.linalg.norm(cur-vector(previous['joints'][a][joint]))*expected['fps'])
                    if speed>spec['max_speed_m_s']+EPS:add('FAIL','POSTURE_SPEED',frame=n,actor=a,joint=joint,speed_m_s=speed)
            previous=row
            anchors=row.get('anchors',{})
            want={s['id']:s for s in expected.get('anchors',[]) if n in s['frames']}
            require(set(anchors)==set(want),'missing/extra anchor evidence')
            for aid,spec in want.items():
                p=vector(anchors[aid]);target=vector(spec['world']);require(spec['feature'] in by,'anchor feature absent')
                if np.linalg.norm(p-target)>spec['tolerance_m']:add('FAIL','ANCHOR_DRIFT',frame=n,anchor=aid)
                # Verified actual surface/geometry contact, not merely copied coordinates.
                vals=by[spec['feature']];require(all('sample_spheres' not in v for v in vals),'anchor needs exact surface not proxy');surface=min(distance_mesh(p,v,surface=True) if 'v' in v else abs(np.linalg.norm(p-v['c'])-v['outer']) for v in vals)
                if surface>spec['tolerance_m']:add('FAIL','ANCHOR_OFF_GEOMETRY',frame=n,anchor=aid,error_m=float(surface))
        # Endpoint boundary coverage requires trusted neighboring frame contract;
        # sampled geometry still cannot establish continuous swept intersection.
        add('FAIL' if expected.get('require_bound_boundary',False) else 'NEEDS_REVIEW','UNBOUND_BOUNDARY') # No swept or adjacent external mesh witness consumed by this kernel.
        add('NEEDS_REVIEW','SWEPT_CLEARANCE_AND_LOAD_UNKNOWN')
    except (KeyError,ValueError,TypeError,IndexError,OverflowError,AttributeError) as e:
        add('FAIL','INVALID_CONTRACT',detail=str(e))
    return {'rules':RULES,'status':'FAIL' if any(x['status']=='FAIL' for x in findings) else 'NEEDS_REVIEW','findings':findings,'release_authority':False}
