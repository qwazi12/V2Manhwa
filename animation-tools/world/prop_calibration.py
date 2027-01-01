"""Bounded independently calibrated upright prop/holder load work order.
The numerical checker models uniformly distributed sub-patch pressure, an
inscribed friction cone and a calibrated articulated point-mass body. It is
not pressure measurement from pixels, tissue deformation, muscle simulation,
or approval. No inferred material/capacity or unsupported angular/impact
motion. A separate live signed source calibration must precede native support.
"""
import sys,math
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'gates'),str(ROOT/'character'),str(ROOT/'grey3d')]
from world import prop_transport as PT,body_parcels as BP,rigid_angular as RA
from plan import schema as PS,approach
from finish import cel_on_record as CEL
FORMAT='straight-prop-force-calibration-1';REQUEST='straight-prop-force-work-order-1';REPORT='straight-prop-force-numeric-1';REVIEW='straight-prop-force-source-review-2';RULES='straight-prop-force-2'
class Invalid(ValueError):pass
class Hold(Invalid):pass
def need(ok,msg):
    if not ok:raise Invalid(msg)
def wait(ok,msg):
    if not ok:raise Hold(msg)
def same(a,b):return CEL.same(a,b)
def digest(a):return CEL.digest(a)
def keyed(rows):
    q={x['id']:x for x in rows};need(len(q)==len(rows),'duplicate source role');return q

def work_order(P,S,rig_sha):
    """Exact source-supported role plus physical measurement demand; no
    invented values, force, material, or native authority."""
    need(P['plan_sha256']==PS.sha({k:v for k,v in P.items() if k!='plan_sha256'}) and S['source']['plan_sha256']==P['plan_sha256'],'stale sealed source/stage')
    q=keyed(S['requests']);props=keyed(S['things']);actors=keyed(S['people']);surfaces=keyed(S['surfaces'])
    hits=[]
    for r in q.values():
        sc=r.get('params',{}).get('supported_contact') or {};w=sc.get('source_relation') or {}
        if w.get('format')!='supported-lift-source-1':continue
        v,_=approach.supported_lift(P,w['reach']);need(v is not None and same(v,w),'foreign source support witness')
        who,obj=w['actor'],w['target'];lift=q[w['lift']];place=q[w['put_down']];cal=lift['params']['load_calibration']
        need(w['grip']==r['id'] and r['actor']==who and r['part']==w['hand'][0] and cal['skeleton_sha256']==rig_sha[actors[who]['skeleton']],'native source/hand/rig differs')
        t=props[obj];dest=place['params']['destination_surface'];ground=actors[who]['surface']
        need(cal['object_mass_kg']==t['mass']['value'] and all(x in surfaces for x in (sc['surface'],dest,ground)),'native source mass/support differs')
        ids=[w[k] for k in ('grip','lift','put_down','release')]
        hz=S['hz'];per=(hz[0]/hz[1])/(P['timing']['hz'][0]/P['timing']['hz'][1]);need(per.is_integer(),'nonintegral source/native timing')
        hits.append(dict(plan_sha256=P['plan_sha256'],stage_sha256=digest(S),native_scope=[0,S['samples_n']-1],native_hz=S['hz'],grip='grip_'+r['id'],actor=who,object=obj,side=w['hand'][0],source_relation=w,rig_sha256=cal['skeleton_sha256'],shape=t['shape'],mass_kg=t['mass']['value'],material=t.get('material'),material_source=t.get('material_source'),calibration=cal,
            source_effects={i:int(P['timing']['actions'][i]['effect']*per) for i in ids},surfaces={j:surfaces[j] for j in {sc['surface'],dest,ground}},
            missing_measurements=['all anatomical material parcel masses and local geometry','per-digit calibrated normal and distributed safe pressure limit (N,Pa)','hand/prop friction lower bound','per-sole pressure and normal-force limits (Pa,N)','source/destination finite support pressure and normal-force limits','exact material/rig/prop measurement source provenance and independently reviewed validity range']))
    need(hits,'no supported straight source prop contact scope')
    return dict(format=REQUEST,plan_sha256=P['plan_sha256'],stage_sha256=digest(S),native_scope=[0,S['samples_n']-1],contacts=hits,numeric_only=True,production_eligible=False)

def pressure_cells(poly):
    """Convex actual clipped 3D contact patch -> uniform triangular cells.
    The force on each triangle is applied at its centroid (uniform pressure
    and tangential traction); no point-load peak pressure inference."""
    V=np.asarray(poly,float);need(V.ndim==2 and V.shape[1]==3 and len(V)>=3 and np.isfinite(V).all(),'missing actual contact polygon')
    ctr=V.mean(0);cells=[]
    for a,b in zip(V,np.roll(V,-1,axis=0)):
        area=float(np.linalg.norm(np.cross(a-ctr,b-ctr))/2)
        if area>1e-12:cells.append(dict(area_m2=area,center_m=(ctr+a+b)/3))
    need(cells,'zero actual pressure contact area')
    return cells

def distributed_wrench(patches,F,T,C):
    """Feasible conservative distributed pressure/friction wrench.
    Reuses existing PT friction cone convention, with additional per-cell
    normal-pressure and simultaneous per-pad shared force caps. Objective
    minimizes total normal force only; no inferred actual force distribution."""
    F=PT.vector([float(x) for x in F]);T=PT.vector([float(x) for x in T]);C=PT.vector([float(x) for x in C])
    if np.linalg.norm(np.r_[F,T])<1e-10 and not patches:return dict(group_normal_N={},group_force_N={},peak_pressure_Pa=0.,cells=0,residual=0.)
    cols=[];cells=[];groups={};owner=[];cellof=[];norms=[]
    for p in patches:
        n=np.asarray(p['normal'],float);mu=p['mu'];k=p['group'];cap=p['capacity_N'];pressure=p['pressure_Pa']
        need(n.shape==(3,) and abs(np.linalg.norm(n)-1)<1e-6 and all(PT.num(v,True) for v in (cap,pressure)) and PT.num(mu) and mu<=2,'invalid calibrated pressure/capacity/friction')
        need(k not in groups or groups[k]==cap,'contradictory shared force cap');groups[k]=cap
        ref=np.eye(3)[np.argmin(np.abs(n))];u=np.cross(n,ref);u/=np.linalg.norm(u);v=np.cross(n,u)
        for cell in pressure_cells(p['vertices']):
            cidx=len(cells);cells.append((pressure*cell['area_m2'],cell['area_m2'],k))
            for j in range(8):
                theta=2*np.pi*j/8;f=n+mu*(u*np.cos(theta)+v*np.sin(theta))
                cols.append(np.r_[f,np.cross(cell['center_m']-C,f)]);owner.append(k);cellof.append(cidx);norms.append(f)
    if not cols:return None
    A=np.asarray(cols).T;B=np.array([[int(v==j) for v in cellof] for j in range(len(cells))]+[[int(v==k) for v in owner] for k in groups],float)
    bounds=[c[0] for c in cells]+list(groups.values())
    sol=linprog(np.ones(A.shape[1]),A_ub=B,b_ub=bounds,A_eq=A,b_eq=np.r_[F,T],bounds=(0,None),method='highs')
    if not sol.success:return None
    residual=float(np.max(np.abs(A@sol.x-np.r_[F,T])))
    if residual>1e-5 or np.max(B@sol.x-bounds)>1e-6:return None
    loads=B@sol.x
    vectors={k:np.sum([np.asarray(n)*x for n,x,o in zip(norms,sol.x,owner) if o==k],axis=0).tolist() for k in groups}
    return dict(group_normal_N={k:float(v) for k,v in zip(groups,loads[len(cells):])},group_force_N=vectors,peak_pressure_Pa=max(float(loads[j])/c[1] for j,c in enumerate(cells)),cells=len(cells),residual=residual)

def validate(cal,order,sk):
    need(isinstance(cal,dict) and set(cal)=={'format','source_kind','work_order_sha256','rig_sha256','actor','object','side','material','material_source_sha256','transport_measurements','body_parcels','digit_pressure_Pa','sole_pressure_Pa','support_pressure_Pa','ground_friction','digit_contact_m','sole_contact_m'},'bad calibrated force schema')
    r=order
    need(cal['format']==FORMAT and cal['source_kind'] in ('SYNTHETIC_NUMERIC','INDEPENDENT_MEASURED') and cal['work_order_sha256']==digest(order),'stale exact work order')
    for k in ('rig_sha256','actor','object','side','material'):need(same(cal[k],r[k]),'calibration wrong '+k)
    mat=r['material_source']
    if cal['source_kind']=='INDEPENDENT_MEASURED':
        wait(mat is not None and cal['material_source_sha256']==mat['sha256'] and r['calibration']['evidence']['kind']=='calibration','independent current material/calibration source missing')
    need(same(cal['transport_measurements'],{k:v for k,v in r['calibration'].items() if k!='evidence'}),'native calibrated force fields changed')
    BP.validate(cal['body_parcels'],sk,r['rig_sha256'],r['actor'])
    need(set(cal['digit_pressure_Pa'])==set(PT.DIGITS) and set(cal['sole_pressure_Pa'])=={'L','R'},'incomplete calibrated digit/sole pressure scope')
    support=set(r['surfaces'])-set(cal['ground_friction'])
    need(len(cal['ground_friction'])==1,'one exact authored ground support required')
    need(set(cal['support_pressure_Pa'])==support and set(cal['ground_friction'])<=set(r['surfaces']),'calibrated source/destination/ground surfaces differ')
    need(all(PT.num(v,True) for d in (cal['digit_pressure_Pa'],cal['sole_pressure_Pa'],cal['support_pressure_Pa']) for v in d.values()) and all(PT.num(v,True) and v<=2 for v in cal['ground_friction'].values()),'nonpositive/invalid measured pressure/friction')
    for field,ids in [('digit_contact_m',set(PT.DIGITS)),('sole_contact_m',{'L','R'})]:
        need(set(cal[field])==ids,'incomplete measured pad compliance')
        for v in cal[field].values():
            need(isinstance(v,dict) and set(v)=={'max_gap_m','max_compression_m'} and PT.num(v['max_gap_m']) and PT.num(v['max_compression_m']) and v['max_gap_m']<=.006 and v['max_compression_m']<=.001,'unsupported calibrated contact gap/compression band')
    return cal

def contact_patch(M,K,support,who,patch,s,k,band):
    row=K.rows.get((who,patch,s.id))
    if row is None or not row['known'][k] or row.get('normal_dot',np.ones(M.n))[k]>=-1e-6:return None
    c=row['points'][k]
    for p,e in zip(s.points,s.edges):c=support.clip(c,-e,-e@p) if len(c) else c
    if len(c)<3:return None
    c=support.clip(c,-s.n,-s.points[0]@s.n+band['max_compression_m'])
    if len(c)<3:return None
    c=support.clip(c,s.n,s.points[0]@s.n+band['max_gap_m'])
    if len(c)<3:return None
    c=c-np.outer(s.height(c),s.n)
    if support.area_of(c)<1e-10:return None
    return K.world(s,k,c)

def numeric(P,S,M,base,cal,*,rig_sha,limit_ticks=None):
    """Actually evaluate source-bound native 240 Hz (or exact declared clock)
    contact and force. Synthetic calibration may be examined but never
    authorized. Failures identify exact sample and body/prop/support cause."""
    import support,temporal,prop_transport_gate as PTG
    work=work_order(P,S,rig_sha);hits=[v for v in work['contacts'] if v['actor']==cal.get('actor') and v['object']==cal.get('object') and v['side']==cal.get('side')]
    need(len(hits)==1,'missing exact straight transport calibration scope')
    r=hits[0];who,obj,side=r['actor'],r['object'],r['side'];native=temporal.Motion(M,base);K=support.Contacts(native)
    validate(cal,r,native.skeleton[who]);need(M['parents']['stage']==digest(S),'stale native stage')
    g=M.get('supported_grips',{}).get(r['grip']);need(g is not None and same(g['support']['source_relation'],r['source_relation']) and g['actor']==who and g['object']==obj and g['side']==side,'exact native source grip absent')
    claims=[c for c in M['contacts'] if c['id']==r['grip']];need(len(claims)==1,'missing exact native grip claim')
    need(g['transport']['format']==PT.FORMAT and same(g['transport']['calibration'],r['calibration']),'native straight material calibration mismatch')
    events={q['kind']:q['i'] for q in M['things'][obj]['events'] if q.get('actor')==who and q.get('hand')==side}
    for e,k in [('grasp_acquired','grip'),('prop_lifted','lift'),('prop_placed','put_down'),('grasp_released','release')]:
        need(events.get(e)==r['source_effects'][r['source_relation'][k]],'native prop event contradicts exact source effect '+k)

    # Existing independent native contact/trajectory/load verifier stays
    # mandatory. This new witness does not replace its physical limits.
    existing=PTG.verify(native,K,claims[0],g,support=support)
    t=g['transport']
    from grey3d.motion3_clock import MotionClock
    clock=MotionClock.from_motion(M);tr=PT.trajectory(clock,t['source_m'],t['destination_m'],t['lift_height_m'],t['phases'],r['mass_kg'],route=t.get('route'))
    pos=tr['pos'];com=pos+np.asarray(r['calibration']['object_com_m']);mass=r['calibration']['holder_mass_kg']
    C,acc,moment=BP.measure(native,cal['body_parcels'],who,support.acceleration)
    actual=[(q,a,b) for q,a,b in support.ground_claims(native) if a['actor']==who]
    by={s.id:s for s in K.good};gclaims=[(q,a,b) for q,a,b in actual if q['mode'] in ('grip','touch') and q.get('contact_kind') is None and b['object']==obj]
    soles=[(q,a,b) for q,a,b in actual if q['mode']=='plant' and a['patch'] in ('Lsole','Rsole')]
    # Unsupported simultaneous body-person holds, slipping or other prop
    # forces are not silently omitted.
    wait(all(b.get('object')==obj or b.get('surface') in cal['ground_friction'] for q,a,b in actual),'unknown other body/prop/external force')
    wait(not any(x.get('mode')=='grip' and x.get('a',{}).get('actor')==who and 'actor' in x.get('b',{}) for x in M['contacts']),'unsupported simultaneous person load')
    wait(len(soles)>0 and all(q['load']['unit'] in ('N','BW') and PT.num(q['load']['claim'],True) for q,a,b in soles),'unknown declared ground load')
    by_sole={q['id']:q for q,a,b in soles};normal_max={k:0. for k in by_sole};pressure_max={'digit':0.,'sole':0.,'base':0.};checked=0
    support_planes={t['source_surface'],t['destination_surface']}
    base=[s for s in K.solids[obj].faces if np.linalg.norm(s.n+[0,1,0])<1e-6];need(len(base)==1,'actual prop base geometry missing');base=base[0]
    # Exact numeric scope optional bounded diagnostic slice, never full proof.
    n=native.n;begin,end=(0,n-1) if limit_ticks is None else limit_ticks
    need(type(begin)is int and type(end)is int and 0<=begin<=end<n,'invalid numeric review window')
    failures=[]
    for k in range(begin,end+1):
        F=tr['hand'][k];N=float(tr['base'][k]);hand=[];feet=[];bases=[]
        for q,a,b in gclaims:
            if not q['i']['hold'][0]<=k<=q['i']['hold'][1]:continue
            patch=a['patch'];digit='palm' if patch==side+'palm' else patch[1:].removesuffix('_pad')
            if digit not in PT.DIGITS:continue
            s=by[b['surface']];poly=contact_patch(native,K,support,who,patch,s,k,cal['digit_contact_m'][digit])
            if poly is not None:hand.append(dict(group=digit,vertices=poly,normal=-s.up(native)[k],capacity_N=r['calibration']['digit_normal_capacity_N'][digit],pressure_Pa=cal['digit_pressure_Pa'][digit],mu=r['calibration']['material_mu']))
        if np.linalg.norm(F)>1e-7 and len({x['group'] for x in hand})<3:
            failures.append(dict(i=k,reason='actual calibrated opposing material pad coverage missing'));break
        w=distributed_wrench(hand,F,[0,0,0],com[k])
        if w is None:failures.append(dict(i=k,reason='distributed calibrated digit/load pressure wrench infeasible'));break
        if N>1e-7:
            sid=t['source_surface'] if k<=t['phases']['raise'][0] else t['destination_surface']
            s=by[sid];verts=base.points+pos[k];v=(verts-s.p[0])@s.R[0]
            if np.max(abs(s.height(v)))>.001+2*native.q:failures.append(dict(i=k,reason='actual base outside calibrated support'));break
            for a,b in zip(s.points,s.edges):v=support.clip(v,-b,-b@a)
            if len(v)<3:failures.append(dict(i=k,reason='actual finite base area missing'));break
            cap=min(r['calibration']['source_support_capacity_N'],r['calibration']['destination_support_capacity_N']) if t['source_surface']==t['destination_surface'] else r['calibration']['source_support_capacity_N'] if sid==t['source_surface'] else r['calibration']['destination_support_capacity_N']
            bases=[dict(group=sid,vertices=K.world(s,k,v),normal=s.up(native)[k],capacity_N=cap,pressure_Pa=cal['support_pressure_Pa'][sid],mu=0.)]
        bw=distributed_wrench(bases,[0,N,0],[0,0,0],com[k])
        if bw is None:failures.append(dict(i=k,reason='distributed calibrated finite base load pressure infeasible'));break
        for q,a,b in soles:
            if not q['i']['hold'][0]<=k<=q['i']['hold'][1]:continue
            s=by[b['surface']];leg=a['patch'][0];poly=contact_patch(native,K,support,who,a['patch'],s,k,cal['sole_contact_m'][leg])
            if poly is None:continue
            declared=q['load']['claim']*(mass*PT.G if q['load']['unit']=='BW' else 1.)
            capacity=min(r['calibration']['ground_normal_capacity_N'][leg],declared*(1+support.ROOM))
            feet.append(dict(group=q['id'],vertices=poly,normal=s.up(native)[k],capacity_N=capacity,pressure_Pa=cal['sole_pressure_Pa'][leg],mu=min(s.mu,cal['ground_friction'][s.id],support.AMAX/PT.G)))
        if not feet:failures.append(dict(i=k,reason='actual calibrated sole contact absent'));break
        fw=distributed_wrench(feet,mass*(acc[k]+[0,PT.G,0])+F,moment[k]+np.cross(com[k]-C[k],F),C[k])
        if fw is None:failures.append(dict(i=k,reason='full articulated body angular/force balance infeasible under calibrated ground/declared load'));break
        for j,v in fw['group_normal_N'].items():normal_max[j]=max(normal_max[j],v)
        for label,x in [('digit',w),('sole',fw),('base',bw)]:pressure_max[label]=max(pressure_max[label],x['peak_pressure_Pa'])
        checked+=1
    # Claimed peak normal loads also need a compatible witnessed peak;
    # never infer from a successful capacity feasibility alone.
    if not failures and (begin,end)==(0,n-1):
        for j,q in by_sole.items():
            declared=q['load']['claim']*(mass*PT.G if q['load']['unit']=='BW' else 1.)
            if normal_max[j]<declared*(1-support.ROOM):failures.append(dict(i=q['i']['hold'][0],reason='measured feasible load witness does not substantiate declared contact peak',contact=j,verdict='NEEDS REVIEW'))
    return dict(format=REPORT,work_order_sha256=digest(r),calibration_sha256=digest(cal),scope=[begin,end],samples_n=n,checked=checked,failures=failures,pressure_peak_Pa=pressure_max,ground_peak_N=normal_max,existing_native_wrench=existing,
        source_kind=cal['source_kind'],full_numeric_coverage=not failures and (begin,end)==(0,n-1) and checked==n,production_eligible=False,
        limitation='feasible uniform subpatch load witness within exact supplied pressure/compliance, not actual biological pressure measurement or continuous between-tick force proof')

MEASUREMENT='straight-prop-force-measurement-1'

def measured_fields(cal):
    """Every required independently measured field and unit. Body parcel
    values include each exact anatomical local point/mass, not a body weight
    alone. Native transport values use already typed calibrated units."""
    specs={'digit_pressure_Pa':'Pa','sole_pressure_Pa':'Pa','support_pressure_Pa':'Pa','ground_friction':'dimensionless',
           'digit_contact_m':'m','sole_contact_m':'m'}
    out={k:(u,cal[k]) for k,u in specs.items()}
    out['body_parcels']=('m,kg',{k:v for k,v in cal['body_parcels'].items() if k!='evidence'})
    # Existing native transport measurement source is an independently
    # supplied original calibration record, with its own exact values.
    out['transport_measurements']=('typed-PT-CAL',cal['transport_measurements'])
    return out

def source_observations(cal,records,refs,order):
    specs=measured_fields(cal);need(set(records)==set(refs)==set(specs),'incomplete or foreign independent force measurement roster')
    wait(cal['source_kind']=='INDEPENDENT_MEASURED' and cal['body_parcels']['evidence']['kind']=='unverified-calibration','synthetic or absent independently measured body calibration')
    for k,(u,v) in specs.items():
        x=records[k]
        if k=='transport_measurements':
            # Reuse exact native/prop-production calibration source bytes.
            need(x.get('format')=='prop-calibration-evidence-1' and x.get('prop')==order['object'] and x.get('measured') is True and same(x.get('transport_measurements'),v)
                 and order['calibration']['evidence']['sha256']==refs[k]['sha256'] and cal['material_source_sha256']==refs[k]['sha256']
                 and x.get('material')==cal['material'],'native transport/material calibration independent bytes differ')
            continue
        need(isinstance(x,dict) and set(x)=={'format','actor','object','side','rig_sha256','field','unit','value','instrument','source_identity'} and x['format']==MEASUREMENT and all(x[y]==cal[y] for y in ('actor','object','side','rig_sha256')) and x['field']==k,'foreign independent measurement source')
        need(x['unit']==u and same(x['value'],v),'independently measured field value/units differ')
        need(isinstance(x['instrument'],str) and x['instrument'].strip() and isinstance(x['source_identity'],str) and x['source_identity'].strip(),'measurement method/identity absent')
        if k=='body_parcels':need(cal['body_parcels']['evidence']['sha256']==refs[k]['sha256'],'body parcel source bytes differ')
    return True

def author_facts(doc,project,stage):
    from studio import signer as SG
    return SG.facts(action='author-straight-prop-force-calibration',project=project,artifact=stage['id'],version=stage['version'],fingerprint=stage['fp'],sha256=stage['sha256'],gate='support',rule_version=RULES,unit='calibration-field',units=sorted(doc['observations']),decision='authored-exact-independent-measurement-roster',evidence=digest({k:v for k,v in doc.items() if k not in ('author_statement','approval')}))

def review_facts(doc,project,stage):
    from studio import signer as SG
    return SG.facts(action='review-straight-prop-force-calibration',project=project,artifact=stage['id'],version=stage['version'],fingerprint=stage['fp'],sha256=stage['sha256'],gate='support',rule_version=RULES,unit='calibration-field',units=sorted(doc['observations']),decision='independent-calibration-source-reviewed',evidence=digest({k:v for k,v in doc.items() if k!='approval'}))

def verify_signers(doc,project,stage,trust,ledger):
    from studio import signer as SG
    from character.common import signature_problem
    author=doc.get('author_statement');reviewer=doc.get('approval')
    wait(isinstance(author,dict),'missing signed accountable force-calibration author')
    wait(isinstance(reviewer,dict),'independent calibration reviewer missing')
    def checked(sig,f,label):
        need(set(sig)==set(SG.FORM)|{'sig'} and all(same(sig.get(k),v) for k,v in f.items() if k not in ('signer','key_id','event','time')),'stale/foreign '+label+' calibration facts')
        need(not signature_problem(sig,'reviewer',trust,ledger),'invalid independently enrolled '+label+' signature')
        return SG.verify({k:v for k,v in sig.items() if k!='sig'},sig['sig'],trust,'reviewer')
    checked(author,author_facts(doc,project,stage),'author')
    need(author['signer']==doc['author'],'signed force-calibration author differs')
    need(checked(reviewer,review_facts(doc,project,stage),'reviewer')=='reviewer','independent enrolled reviewer required, owner alone not substitute')
    need(reviewer['signer']!=author['signer'] and reviewer['key_id']!=author['key_id'] and reviewer['event']!=author['event'],'self-authored force calibration review or shared signing key')
    return True


def review_scope(m,rec,direct,guards,*,result_id=None,strict=False):
    """Exact pre-motion independent force packet, shared with live SUP11.
    Strict native coordinator requires every non-code guard be the exact
    v2 signed packet/calibration/measurement roster. It establishes source
    authority only, never actual motion/load feasibility or SUP11 clearance.
    Caller must supply the independently verified actual manifest closure.
    """
    from manifest import guard,Blocked
    direct=set(direct);guards=set(guards)
    need(not direct&guards and all(i in rec for i in direct|guards),'ambiguous or missing direct/guard calibration scope')
    noncode={i for i in guards if rec[i][1]['kind']!='code'}
    if strict:
        need(all(rec[i][1]['kind']=='data' and not rec[i][1]['draft'] for i in noncode),'unrecognized/draft native force calibration guard')
        need(all(not a.get('draft') for _,a in rec.values()),'draft ancestor cannot supply native force calibration')
    packets=[]
    for i in guards:
        p,b=rec[i]
        if b['kind']=='data' and p.suffix=='.json':
            x=CEL.read(p)
            if isinstance(x,dict) and x.get('format') in (REVIEW,'straight-prop-force-source-review-1'):packets.append((i,x))
    if not packets:
        need(not strict or not noncode,'unrecognized non-code native motion guard: exact independent force review packet required')
        return None
    need(len(packets)==1,'ambiguous independent straight calibration review')
    i,d=packets[0]
    need(d.get('format')==REVIEW and set(d)=={'format','project_identity','plan','stage','rig','calibration','observations','author','author_statement','approval'} and same(d['project_identity'],m.source_scope()['identity']),'wrong exact source calibration project scope')
    def pick(r,kind,where):
        j=r['id'];need(j in where and j in rec,'unselected independent calibration source')
        p,b=rec[j];need(b['kind']==kind and same(CEL.pin(b),r) and not b.get('draft'),'foreign/stale/draft independent calibration source')
        return p,b
    selected={}
    for role,kind in [('plan','plan-2'),('stage','stage'),('rig','skeleton')]:
        p,b=pick(d[role],kind,direct);selected[role]=(p,b)
    P,S=[CEL.read(selected[k][0]) for k in ('plan','stage')]
    rsha=selected['rig'][1]['sha256'];skeys={x['skeleton'] for x in S['people']}
    wait(len(skeys)==1 and len(S['people'])==1,'calibrated upright force route currently single exact actor')
    rigsha={next(iter(skeys)):rsha};work=work_order(P,S,rigsha)
    wait(len(work['contacts'])==1,'calibrated upright route requires one exact material transport')
    p,b=pick(d['calibration'],'data',guards);cal=CEL.read(p)
    records={}
    obsids=[]
    for k,v in d['observations'].items():
        ep,er=pick(v,'data',guards);need(er['id'] not in (i,b['id']) and (result_id is None or result_id not in m._all_upstream(er['id'])),'observation derives from result or aliases another role')
        records[k]=CEL.read(ep);obsids.append(er['id'])
    need(len(obsids)==len(set(obsids)),'duplicate calibration observation')
    if strict:
        need(i!=b['id'] and noncode=={i,b['id'],*obsids},'foreign, omitted or extra native pre-motion calibration guard role')
        need(all(result_id is None or result_id not in m._all_upstream(j) for j in noncode),'calibration proof derives from the motion it purports to authorize')
    source_observations(cal,records,d['observations'],work['contacts'][0])
    if strict:
        from character import skeleton as SK
        validate(cal,work['contacts'][0],SK.load(selected['rig'][0]))
        wait(m.source_ok(),'current owner-signed exact source scope required')
    need(isinstance(d['author'],str) and d['author'].strip(),'unknown calibration author')
    verify_signers(d,m.d['project'],selected['stage'][1],m.trust,m.ledger())
    from policy import POLICY
    from gateset import witness
    try:guard(m,[*[b['id'] for _,b in selected.values()],i,b['id'],*obsids],POLICY,'release',witness(m))
    except Blocked as e:raise Hold('current approved source/rig/calibration authority missing: '+str(e)[:120])
    return dict(plan=P,stage=S,rig_sha=rigsha,calibration=cal,review_sha256=rec[i][1]['sha256'],record_scope=rec,manifest=m)

def live_review(c):
    """Find independently signed guard-only pre-motion calibration on the
    actual current motion. Absence leaves historical SUP11 unchanged."""
    from manifest import Manifest
    from world import background_gate as G
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);a=m.d['artifacts'][c.id]
    guards={x['id'] for x in a.get('guard_parents',[])};direct={x['id'] for x in a['parents']}
    if not any(m.d['artifacts'].get(i,{}).get('kind')=='data' for i in guards):return None
    rec=G.closure(m,c.id,G.declared_paths(c))
    need(all(c.m.d['artifacts'].get(i)==r for i,(_,r) in rec.items()),'stale exact motion context')
    # Closed approved-native path rechecks the same strict guard set.
    strict=any(rec[i][1]['kind']=='metric-layout' and any(rec[j['id']][1]['kind']=='approved-adaptive-constraints' for j in rec[i][1]['parents']) for i in direct)
    from world import swept_body_authority as SBA,swept_world_authority as SWA
    return review_scope(m,rec,direct,guards-SBA.guard_roster(rec,guards)-SWA.guard_roster(rec,guards),result_id=c.id,strict=strict)

def adjudicate(c,data,base,rows,authority):
    """Only fresh actual numeric measurements may answer old missing scoped
    SUP11 rows. Every other finding is preserved, including all FAILs.
    No generic REVIEW resolution or unsigned boolean acceptance."""
    import temporal,support
    from manifest import Manifest
    from world import background_gate as G
    need(not any(x['verdict']=='FAIL' for x in rows),'cannot answer a failed support gate')
    current=live_review(c);wait(current is not None and current['review_sha256']==authority['review_sha256'] and current['record_scope']==authority['record_scope'],'no current independently signed calibration authority')
    authority=current;cal=authority['calibration'];wait(cal['source_kind']=='INDEPENDENT_MEASURED','synthetic calibration is not production');out=numeric(authority['plan'],authority['stage'],data,base,cal,rig_sha=authority['rig_sha'])
    m=authority['manifest'];rec=authority['record_scope']
    need(G.closure(Manifest(m.path,project=m.project,trust=m.trust),c.id,G.declared_paths(c))==rec,'calibration/native inputs changed during proof')
    M=temporal.Motion(data,base);who=cal['actor'];obj=cal['object']
    if not out['full_numeric_coverage']:
        f=out['failures'][0] if out['failures'] else {'i':0,'reason':'incomplete native calibrated coverage'}
        return rows+[temporal.finding(M,'SUP-11',f.get('verdict','FAIL'),who+'|'+obj,'full exact independently calibrated distributed pressure/angular and declared load feasibility',f['reason'],None,M.need[who],at=(f['i'],f['i']),about='independent calibrated native wrench',source='calibrated contact patches and articulated body parcels')]
    work=work_order(authority['plan'],authority['stage'],authority['rig_sha']);gid=work['contacts'][0]['grip'];g=data['supported_grips'][gid]
    contacts={x['id']:x for x in data['contacts']};proof=digest(out);result=[]
    for f in rows:
        lane=f.get('calibration_lane');cid=f.get('calibration_contact')
        if not (f['rule']=='SUP-11' and f['verdict']=='NEEDS REVIEW' and f.get('missing') and f.get('evidence',{}).get('kind')=='proxy'):
            result.append(f);continue
        if lane in ('rigid-prop-pressure','straight-transport-angular') and cid==gid and f['entity']==who+'|'+obj:
            scope=g['hold'] if lane=='rigid-prop-pressure' else [0,M.n-1]
            # Transport legacy required mask refers to actor presence; use
            # exact absent/present native mask, not any fabricated frame.
            mask=np.zeros(M.n,bool);mask[scope[0]:scope[1]+1]=True;mask &= M.need[who]
        elif lane=='sole-ground-load' and cid in out['ground_peak_N'] and contacts[cid]['a']['actor']==who and f['entity']==who+'|'+contacts[cid]['b']['surface']:
            a,b=contacts[cid]['i']['hold'];mask=np.zeros(M.n,bool);mask[a:b+1]=True
            # Existing ground row's unit is a named contact, not native
            # tick count; preserve that unit and independently measured scope.
            need(f['unit']=='contact' and f['missing']==[cid],'unexpected prior sole scope')
            result.append(temporal.finding(M,'SUP-11','PASS',f['entity'],f['expected'],'actual calibrated body torque/sole pressure/load peak feasible; '+proof[:16],[cid],[cid],'contact',at=(a,b),about='independent calibrated '+cid,source='current signed calibration '+authority['review_sha256']));continue
        else:result.append(f);continue
        need(f['unit']=='sample' and same(f['missing'],[list(x) for x in temporal.runs(mask)]),'unexpected prior calibrated prop sample scope')
        result.append(temporal.finding(M,'SUP-11','PASS',f['entity'],f['expected'],'actual calibrated material/whole-body wrench feasible at all required native ticks; '+proof[:16],mask,mask,about='independent calibrated '+lane,source='current signed calibration '+authority['review_sha256']))
    return result

def build_work_order(entries):
    """Ordinary code-only diagnostic worker over exact selected source/stage/
    skeleton bytes. No source approval, signer invocation, or fabricated data."""
    from world import record_worker as RW
    pi,P=RW.pick(entries,('plan-2',),('plan-2',));si,S=RW.pick(entries,('stage',),('stage-1',));RW.require_ancestors(entries,si,[pi])
    people=keyed(S['people']);mapping={};used={pi,si}
    for req in S['requests']:
        w=((req.get('params',{}).get('supported_contact') or {}).get('source_relation') or {})
        if w.get('format')!='supported-lift-source-1':continue
        lift=next(q for q in S['requests'] if q['id']==w['lift'])
        sha=lift['params']['load_calibration']['skeleton_sha256'];key=people[w['actor']]['skeleton']
        hits=[i for i,e in entries.items() if e['kind']=='skeleton' and e['sha256']==sha]
        need(len(hits)==1 and (key not in mapping or mapping[key]==sha),'missing/ambiguous exact calibrated rig bytes')
        mapping[key]=sha;used.add(hits[0])
    out=work_order(P,S,mapping)
    need(all(i in used or e['kind'] in ('code','report') for i,e in entries.items()),'foreign selected work-order input')
    out['parents']={i:RW.pin(i,entries) for i in sorted(used)}
    return out

def main():
    import argparse
    from motion import worker as W
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--diagnostic',action='store_true');q=p.parse_args()
    try:
        need(q.diagnostic,'force work-order worker is diagnostic only')
        path,h,E=W.snapshot(q.inputs);d=build_work_order(E);W.fresh(path,h,E);W.atomic_output(Path(q.output),{'prop-force-work-order.json':W.canon(d)+b'\n'})
    except (ValueError,TypeError,KeyError,AttributeError,OSError,ArithmeticError) as e:print('REFUSED:',str(e)[:300]);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
