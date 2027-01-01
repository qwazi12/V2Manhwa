"""Independent source-bound distributed sole/body-angular model for a jump.

Finite-pressure LP feasibility on actual pinned native FK is a numerical
model result, NOT a biological pressure measurement, muscle/controller model,
continuous between-sample force guarantee, or visual/production approval.
No synthetic source calibration can gain registered independent authority.
"""
import math,re,tempfile
from pathlib import Path
import numpy as np
from motion import approved_native as AN,grounded_jump_motion as GJP,grounded_jump_authority as GJA,worker as W,layout_approved as AAG,stage as ST
from motion.supported_posture import accel
from world import body_parcels as BP,prop_calibration as PCAL,prop_transport as PT
from world import precipitation_coordinator as TREE
from finish import production_cels as PC,production_cel_worker as CW
from studio import role_output as RO
from studio.art_terminal_verifier import signed
from manifest import Manifest
WORKER='motion/grounded_jump_force.py';WORK='grounded-jump-force-work-order';REVIEW='grounded-jump-force-calibration-review';PROOF='grounded-jump-force-model-proof';MODES=(WORK,REVIEW,PROOF)
CAL='grounded-jump-force-calibration-1';MEASURE='grounded-jump-force-measurement-1';RULES='grounded-jump-force-model-1'
RG='grounded-jump-force-reviewer';OG='grounded-jump-force-owner';RR='grounded-jump-force-reviewer-1';OR='grounded-jump-force-owner-1'
W_GATE='force-work';R_GATE='force-calibration';P_GATE='force-model';MAX_TICKS=20000
FIELDS={'body_parcels':'m,kg','sole_pressure_Pa':'Pa','normal_capacity_N':'N','ground_friction':'dimensionless','sole_contact_m':'m'}
need=PC.need
def sha(x):return W.sha(W.canon(x))
def data(rec,i):return AAG.data(rec,i)
def pin(rec,i):return AAG.pin(rec,i)
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'exact grounded jump force record declaration')
    return dict(id=i,kind=mode,path=RO.scoped(i,mode+'.json'))
def recipe(P,S,geometry):
    """Stable semantic source work order. It contains no source-permission or
    current manifest digest which would circularly bind its own original
    measurement documents. The registered wrapper pins the live scope.
    """
    need(S['source']['plan_sha256']==P['plan_sha256'] and geometry['stage_sha256']==sha(S),'foreign sealed jump source/generation geometry')
    rows={}
    for q in S['requests']:
        if q['verb']!='grounded_jump':continue
        aid=q['id'];b=geometry['jumps'][aid];d=q['params']['grounded_jump']
        need(aid not in rows and b['actor']==q['actor'] and b['native_phases']==q['phases'] and b['measurement']=={k:v for k,v in d.items() if k!='evidence'},'current exact source jump force work scope differs')
        rows[aid]=dict(actor=q['actor'],action=aid,rig_sha256=d['rig_sha256'],native_i=q['i'],native_phases=q['phases'],ground=b['ground'],body_geometry_sha256=sha(b['body']),normal_capacity_N=d['normal_capacity_N'],source=b['source'],owed_fields=dict(FIELDS))
    need(rows and set(rows)==set(geometry['jumps']) and sum(v['native_i'][1]-v['native_i'][0]+1 for v in rows.values())<=MAX_TICKS,'missing or too large exact force work native scope')
    return dict(format='grounded-jump-force-recipe-1',plan_semantic_sha256=P['plan_sha256'],stage_semantic_sha256=sha(S),native_hz=S['hz'],samples_n=S['samples_n'],jumps=rows,missing_measurements=['independent local mass parcels on every body capsule','independent sole pressure and normal-force capacities','independent calibrated ground friction and sole gap/compression limits'],production_eligible=False)
def fields(cal):
    return {k:('m,kg',{x:v for x,v in cal[k].items() if x!='evidence'}) if k=='body_parcels' else (u,cal[k]) for k,u in FIELDS.items()}
def validate(cal,order,sk,*,measured=False):
    PC.keys(cal,'format source_kind work_recipe_sha256 actor action rig_sha256 body_parcels sole_pressure_Pa normal_capacity_N ground_friction sole_contact_m','grounded jump force calibration')
    need(cal['format']==CAL and cal['source_kind'] in ('SYNTHETIC_NUMERIC','INDEPENDENT_MEASURED') and cal['work_recipe_sha256']==sha(order),'foreign exact jump force recipe')
    aid=cal['action'];need(aid in order['jumps'],'foreign calibrated jump source action');q=order['jumps'][aid]
    need(all(cal[k]==q[k] for k in ('actor','action','rig_sha256','normal_capacity_N')),'wrong exact source actor rig/normal capacity')
    BP.validate(cal['body_parcels'],sk,q['rig_sha256'],q['actor'])
    need(all(type(cal[k]) is dict and set(cal[k])=={'L','R'} for k in ('sole_pressure_Pa','normal_capacity_N','sole_contact_m')),'complete bilateral pressure, contact and normal capacity required')
    need(all(PT.num(v,True) for k in ('sole_pressure_Pa','normal_capacity_N') for v in cal[k].values()),'invalid calibrated bilateral pressure/capacity')
    mu=cal['ground_friction'];need(PT.num(mu,True) and mu<=2 and mu<=q['ground']['surface']['friction']['value'],'independent friction lower bound exceeds source material coefficient')
    for d in cal['sole_contact_m'].values():
        need(type(d) is dict and set(d)=={'max_gap_m','max_compression_m'} and all(PT.num(v) and v>=0 for v in d.values()) and d['max_gap_m']<=.006 and d['max_compression_m']<=.001,'unsupported calibrated sole contact compliance (existing bounds)')
    if measured:need(cal['source_kind']=='INDEPENDENT_MEASURED' and cal['body_parcels']['evidence']['kind']=='unverified-calibration','synthetic numerical calibration cannot establish source measurement authority')
    return q
def force_traces(native,c,who):
    """Existing calibrated body parcel FK + exact native central derivative.
    Derive a per-tick angular-momentum numerical rounding uncertainty from
    the actual material points, mass, finite derivative and serialized joint/
    quaternion precision; no free torque allowance or threshold relaxation.
    """
    fn=lambda m,p:accel(p,m.hz)
    C,A,H=BP.measure(native,c,who,fn)
    parcels=BP.validate(c,native.skeleton[who],native.data['skeletons'][who]['sha256'],who)
    err=np.zeros(native.n);inertia=np.zeros((native.n,3,3));epsj=math.sqrt(3)*float(native.q)/2
    for joint,points,mass in parcels:
        p=native.joint(who,joint)[:,None,:]+np.einsum('nij,kj->nki',native.turn[who][joint],points)
        a=np.stack([fn(native,p[:,j]) for j in range(p.shape[1])],1)
        r=p-C[:,None];inertia+=np.einsum('nk,k->n',np.sum(r*r,axis=2),mass)[:,None,None]*np.eye(3)-np.einsum('nki,nkj,k->nij',r,r,mass)
        # 9-decimal serialized local quaternions; worst-case accumulated
        # transform uncertainty over full canonical joint topology.
        epspos=epsj+4e-9*len(native.turn[who])*float(np.linalg.norm(points,axis=1).max())
        epsrel=2*epspos;epsacc=2*4*epspos*native.hz**2
        err+=np.sum((epsrel*np.linalg.norm(a-A[:,None],axis=2)+epsacc*np.linalg.norm(p-C[:,None],axis=2)+epsrel*epsacc)*mass[None,:],axis=1)
    need(np.isfinite(C).all() and np.isfinite(A).all() and np.isfinite(H).all() and np.isfinite(err).all() and np.isfinite(inertia).all(),'invalid actual source body parcel FK/acceleration/torque/inertia')
    principal=np.linalg.eigvalsh(inertia);need((principal>0).all(),'nonpositive actual articulated whole-body inertia tensor')
    return C,A,H,err,inertia,principal
def numeric(S,M,order,cals,base,*,measured=False):
    from gates import temporal as T,support as F
    need(sha(S)==order['stage_semantic_sha256'] and M['parents']['stage']==sha(S) and M['samples_n']==order['samples_n'] and M['hz']==order['native_hz'],'actual force model source stage/native clock mismatch')
    need(set(cals)==set(order['jumps']),'incomplete calibrated jump force actor/action roster')
    N=T.Motion(M,base);K=F.Contacts(N);surfs={x.id:x for x in K.good};out={};all_fail=[]
    for aid,q in sorted(order['jumps'].items()):
        who=q['actor'];cal=cals[aid];validate(cal,order,N.skeleton[who],measured=measured)
        need(M['skeletons'][who]['sha256']==q['rig_sha256'],'actual calibrated force rig SHA differs')
        i,j=q['native_i'];take,land=q['native_phases']['flight'];sid=q['ground']['surface']['id'];s=surfs[sid];mass=N.skeleton[who].mass
        # Keep exact source support transforms and existing actual source
        # geometry proof; no new contact claim can substitute.
        ground=q['ground'];o=ground['object']
        need(next(x for x in M['surfaces'] if x['id']==sid)==ground['surface'] and next(x for x in M['objects'] if x['id']==o['id'])==dict(id=o['id'],static=True,transforms=[dict(p=o['p'],q=o['q'])]),'actual jump force support geometry differs')
        plant={};auxiliary=[]
        for ct,a,b in F.ground_claims(N):
            if a.get('actor')!=who:continue
            lo,hi=ct['i']['hold']
            if max(lo,i)>min(hi,j):continue
            if ct['mode']=='touch' and a.get('patch') in {side+name for side in 'LR' for name in ('heel','ball','toe')} and b['surface']==sid and (ct.get('load') or {}).get('claim') is None:
                auxiliary.append((ct,a,b));continue
            need(ct['mode']=='plant' and a.get('patch') in ('Lsole','Rsole') and b['surface']==sid,'foreign non-sole or moving support in stationary jump model')
            side=a['patch'][0]
            for tick in range(max(lo,i),min(hi,j)+1):
                need((tick,side) not in plant,'duplicate native sole contact')
                plant[tick,side]=(ct,a,b)
        # Actual heel/ball/toe touch records duplicate geometry only, no
        # separately claimed force. Require exact overlapping primary sole
        # support for every tick; no extra load or flight support invented.
        for ct,a,b in auxiliary:
            lo,hi=ct['i']['hold'];side=a['patch'][0]
            need(all((k,side) in plant for k in range(max(lo,i),min(hi,j)+1)),'auxiliary ground touch outside exact primary sole bearing window')
        known_contacts={x[0]['id'] for x in plant.values()}|{x[0]['id'] for x in auxiliary}
        # No hidden hand/body or external force claim enters this stationary lane.
        for ct in M['contacts']:
            if not any(x.get('actor')==who for x in (ct['a'],ct['b'])):continue
            lo,hi=ct['i']['hold']
            if max(lo,i)<=min(hi,j):need(ct['id'] in known_contacts,'unexpected actor contact outside exact bilateral sole force model')
        expect={(tick,side) for tick in [*range(i,take+1),*range(land,j+1)] for side in 'LR'}
        need(set(plant)==expect,'actual jump load contact coverage differs from exact source takeoff/landing')
        C,A,H,E,I,principal=force_traces(N,cal['body_parcels'],who)
        fail=[];rows=[];peak=0.;normal_peak={};air_count=0;ground_count=0
        for k in range(i,j+1):
            f=mass*(A[k]+[0,PT.G,0]);moment=H[k];err=float(E[k])
            if take<k<land:
                # Existing ballistic limits, independent moment conservation
                # within only finite native serialization error. No synthetic
                # external force or torque allowance in the flight interval.
                av=abs(float(A[k][1])+PT.G);ah=float(np.linalg.norm(A[k][[0,2]]));torque=float(np.linalg.norm(moment))
                possible=av<=.5 and ah<=.5 and torque<=err+1e-9
                if not possible:fail.append(dict(i=k,reason='free-flight calibrated parcel force/angular conservation infeasible',vertical_accel_residual_mps2=av,horizontal_accel_mps2=ah,angular_momentum_rate_Nm=torque,serialization_uncertainty_Nm=err))
                rows.append(dict(i=k,kind='air',force_residual_N=float(np.linalg.norm(f)),angular_momentum_rate_Nm=torque,serialization_uncertainty_Nm=err,feasible=possible));air_count+=1;continue
            patches=[]
            for side in 'LR':
                ct,a,b=plant[k,side];z=PCAL.contact_patch(N,K,F,who,a['patch'],s,k,cal['sole_contact_m'][side])
                if z is None:fail.append(dict(i=k,side=side,reason='actual finite clipped calibrated sole contact missing'));continue
                load=ct.get('load') or {};claim=load.get('claim');unit=load.get('unit')
                need(PT.num(claim,True) and unit in ('N','BW'),'actual native sole declared normal load missing')
                declared=claim*(mass*PT.G if unit=='BW' else 1.)
                cap=min(cal['normal_capacity_N'][side],declared*(1+F.ROOM))
                patches.append(dict(group=ct['id'],vertices=z,normal=s.up(N)[k],capacity_N=cap,pressure_Pa=cal['sole_pressure_Pa'][side],mu=min(s.mu,cal['ground_friction'],F.AMAX/PT.G)))
            sol=PCAL.distributed_wrench(patches,f,moment,C[k]) if len(patches)==2 else None
            if sol is None:
                fail.append(dict(i=k,reason='full articulated calibrated ground force/moment and bilateral pressure-capacity infeasible'))
                rows.append(dict(i=k,kind='ground',feasible=False))
            else:
                peak=max(peak,sol['peak_pressure_Pa'])
                for key,value in sol['group_normal_N'].items():normal_peak[key]=max(normal_peak.get(key,0.),value)
                rows.append(dict(i=k,kind='ground',feasible=True,peak_model_pressure_Pa=sol['peak_pressure_Pa'],normal_N=sol['group_normal_N'],force_moment_residual=sol['residual'],cells=sol['cells']))
            ground_count+=1
        # Exact claimed peak load needs actual compatible witness, not only
        # feasible capacity. Unsupported or infeasible ticks cannot supply it.
        if not fail:
            for ct,_,_ in {v[0]['id']:v for v in plant.values()}.values():
                d=ct['load'];claim=d['claim']*(mass*PT.G if d['unit']=='BW' else 1.)
                if normal_peak.get(ct['id'],0.)<claim*(1-F.ROOM):fail.append(dict(i=max(i,ct['i']['hold'][0]),contact=ct['id'],reason='modeled compatible load peak does not substantiate actual native declared peak'))
        need(len(rows)==j-i+1 and [v['i'] for v in rows]==list(range(i,j+1)),'missing exact native model evaluation units')
        out[aid]=dict(actor=who,native_i=[i,j],ground_ticks=ground_count,air_ticks=air_count,body_com_sha256=sha(C[i:j+1].tolist()),body_angular_rate_sha256=sha(H[i:j+1].tolist()),whole_body_inertia_sha256=sha(I[i:j+1].tolist()),principal_inertia_min_kg_m2=principal[i:j+1].min(0).tolist(),principal_inertia_max_kg_m2=principal[i:j+1].max(0).tolist(),peak_model_pressure_Pa=peak,model_feasible=not fail,auxiliary_no_separate_load_contacts=sorted(x[0]['id'] for x in auxiliary),failures=fail,rows=rows)
        all_fail.extend(dict(action=aid,**v) for v in fail)
    return dict(format='grounded-jump-force-numeric-model-1',recipe_sha256=sha(order),source_kind={a:cals[a]['source_kind'] for a in sorted(cals)},model_calibration_sha256={a:sha(cals[a]) for a in sorted(cals)},motion_semantic_sha256=GJP.semantic_motion(M),jumps=out,failures=all_fail,model_feasible=not all_fail,full_numeric_coverage=True,pressure_measured=False,physical_force_approved=False,physiology_approved=False,visual_approval=False,production_release=False,limitation='calibrated articulated point-mass and finite uniform subpatch pressure model only; no measured dynamic pressure distribution, muscle/tissue model, between-tick or visual approval')
def work(m,c,rec,selected,guards):
    AAG.approved_inputs(m,c,rec,selected,guards)
    ids=[i for i in selected if rec[i][1]['kind']!='code'];p,l,s,a=[AAG.one(rec,ids,k) for k in ('plan-2','metric-layout','stage',GJA.KIND)]
    rigs=[i for i in ids if rec[i][1]['kind']=='skeleton'];need(rigs and set(ids)=={p,l,s,a,*rigs},'exact selected source jump force work roles')
    S=AN.stage_context(m,c,rec,p,l,s);ctx=GJP.source_context(m,c,rec,p,l,s,S);need(ctx and ctx['id']==a,'force work authority not exact stage direct source authority')
    AAG.rig_guard(m,c,rec,rigs,guards)
    need(set(rigs)=={i for i in PC.selected(rec[l][1]) if rec[i][1]['kind']=='skeleton'},'foreign exact force work rig roster')
    r=recipe(data(rec,p),S,ctx['value']['scope'])
    return dict(format=WORK+'-1',recipe=r,roles={k:pin(rec,i) for k,i in [('plan',p),('layout',l),('stage',s),('authority',a)]},rigs={k:v for k,v in ctx['value']['scope']['rigs'].items()},guards=[pin(rec,i) for i in sorted(guards) if rec[i][1]['kind']!='code'],authority='EXACT_SOURCE_CALIBRATION_WORK_ORDER_ONLY',production_release=False)
def work_current(m,c,rec,i):
    a=rec[i][1];need(a['kind']==WORK and not a['draft'],'current non-draft jump calibration work order required')
    d=work(m,c,rec,PC.selected(a),PC.guarded(a));need(d==data(rec,i),'stale exact source force work order')
    return d
def review(m,c,rec,selected,guards):
    from character import skeleton as SK
    AAG.approved_inputs(m,c,rec,selected,guards)
    ids=[i for i in selected if rec[i][1]['kind']!='code'];wi=AAG.one(rec,ids,WORK);raw=[i for i in ids if rec[i][1]['kind']=='data']
    need(raw and set(ids)=={wi,*raw} and not [i for i in guards if rec[i][1]['kind']!='code'],'exact selected original force calibration records and current work order only')
    w=work_current(m,c,rec,wi);order=w['recipe'];root={q['id']:q for q in m.d['source']['scope']['inputs']}
    cals={};obs={}
    for i in raw:
        p=pin(rec,i);d=data(rec,i);a=rec[i][1]
        need(i in root and all(root[i][k]==p[k] for k in ('sha256','fp','version')) and not a['parents'] and not a.get('guard_parents'),'independent force calibration evidence must be original currently owner-granted source bytes')
        aid=d.get('action');need(aid in order['jumps'],'foreign force evidence source action')
        if d.get('format')==CAL:need(aid not in cals,'duplicate exact force calibration');cals[aid]=(i,d)
        elif d.get('format')==MEASURE:
            f=d.get('field');need(f in FIELDS and (aid,f) not in obs,'foreign or duplicate force measurement field')
            PC.keys(d,'format actor action rig_sha256 field unit value instrument source_identity','independent jump force observation')
            need(all(d[k]==order['jumps'][aid][k] for k in ('actor','action','rig_sha256')) and isinstance(d['instrument'],str) and d['instrument'].strip() and isinstance(d['source_identity'],str) and d['source_identity'].strip(),'measurement wrong source identity/rig or missing method')
            obs[aid,f]=(i,d)
        else:raise ValueError('foreign force calibration source record')
    need(set(cals)==set(order['jumps']) and set(obs)=={(a,f) for a in cals for f in FIELDS},'missing exact independent original force calibration observation roster')
    result={}
    for aid,(i,d) in sorted(cals.items()):
        h=order['jumps'][aid]['rig_sha256'];rig=[v['id'] for v in w['rigs'].values() if v['sha256']==h];need(len(rig)==1,'ambiguous force calibration rig source')
        validate(d,order,SK.Skeleton(data(rec,rig[0])),measured=True);mrefs={}
        for f,(u,v) in fields(d).items():
            ri,x=obs[aid,f];q=pin(rec,ri);need(x['unit']==u and W.canon(x['value'])==W.canon(v),'actual independently measured calibration value/unit differs')
            if f=='body_parcels':need(d['body_parcels']['evidence']['sha256']==q['sha256'],'actual calibrated parcel source document hash differs')
            mrefs[f]=dict(pin=q,unit=u,value_sha256=sha(v),instrument=x['instrument'],source_identity=x['source_identity'])
        result[aid]=dict(calibration=pin(rec,i),observations=mrefs)
    return dict(format=REVIEW+'-1',work_order=pin(rec,wi),recipe_sha256=sha(order),source_permission_sha256=sha(m.d['source']),source_readers=data(rec,w['roles']['authority']['id'])['scope']['source_reader_names'],records=result,authority='EXACT_INDEPENDENT_FORCE_MODEL_CALIBRATION_REVIEW_SCOPE_ONLY',production_release=False)
def decision(role,d):
    need(role in (RG,OG),'wrong exact jump force calibration signoff')
    return [dict(rule=role,verdict='PASS',observed='Exact original body/sole/ground calibration evidence reviewed; model feasibility and actual dynamic pressure/physical/visual proof remain separate',scope_sha256=sha(d),recipe_sha256=d['recipe_sha256'],records_sha256=sha(d['records']))]
def review_current(m,c,rec,i):
    a=rec[i][1];need(a['kind']==REVIEW and not a['draft'],'exact non-draft independent force calibration review required')
    d=review(m,c,rec,PC.selected(a),PC.guarded(a));need(d==data(rec,i),'stale exact jump force calibration review')
    r=signed(m,a,RG,RR,'reviewer');o=signed(m,a,OG,OR,'owner')
    norm=lambda x:re.sub(r'\W+','',str(x).casefold())
    authors={norm(v['source_identity']) for q in d['records'].values() for v in q['observations'].values()}
    need(r['by']!=o['by'] and r['key_id']!=o['key_id'] and norm(r['by']) not in authors|{norm(x) for x in d['source_readers']},'independent calibration reviewer cannot be owner, measurement author or source reader')
    need(r['evidence']==decision(RG,d) and o['evidence']==decision(OG,d),'exact force model calibration reviewer/owner evidence differs')
    return d,dict(reviewer=sha(r),owner=sha(o))
def numeric_witness(m,mi):
    import gateset as GS
    from gates import bodies
    a=m.d['artifacts'][mi];bound=GS.witness_rows(m,mi,a['version'],a['fp'],'bound',bodies.RULES)
    need(bound and any(q['rule']=='GJP-01' and q['verdict']=='PASS' for q in bound) and any(q['rule']=='GJP-02' and q['verdict']=='NEEDS REVIEW' and q.get('missing_units') for q in bound) and not any(q['verdict']=='FAIL' for q in bound),'current independent native numeric motion witness missing or failed')
def proof(m,c,rec,selected,guards):
    from gateset import Ctx
    ids=[i for i in selected if rec[i][1]['kind']!='code'];mi,wi,ri=[AAG.one(rec,ids,k) for k in ('motion',WORK,REVIEW)]
    need(set(ids)=={mi,wi,ri} and not [i for i in guards if rec[i][1]['kind']!='code'],'exact current non-draft motion/work order and source review selected only')
    # Actual motion deliberately remains physically held. Do not require
    # an impossible whole-motion PASS or use draft ancestry as approved.
    need(not rec[mi][1]['draft'] and m.source_ok(),'current non-draft measured native numeric motion/source permission required')
    PC.approved(c,m,[wi,ri]);w=work_current(m,c,rec,wi);r,signs=review_current(m,c,rec,ri);need(r['work_order']==pin(rec,wi),'force review belongs to another exact current source work order')
    numeric_witness(m,mi)
    # Re-read independently bound actual native movement. No receipt-only
    # standing, no rerender or new input synthesis.
    f=GJP.bound(Ctx(c.root,c.project,rec[mi][0],m=m,id=mi))
    need(any(q['rule']=='GJP-01' and q['verdict']=='PASS' for q in f) and not any(q['verdict']=='FAIL' for q in f),'actual independent source native movement remeasurement failed')
    roles=w['roles'];M=data(rec,mi);S=data(rec,roles['stage']['id']);d=M['solver'][GJP.RECEIPT]
    need(all(d[k]==roles[k] for k in ('stage','plan','layout')) and d['source_authority']==roles['authority'],'actual force source calibration belongs to another native movement scope')
    cals={a:data(rec,q['calibration']['id']) for a,q in r['records'].items()}
    props={pin['sha256']:pin['id'] for pin in w['rigs'].values()};need(set(props)=={q['sha256'] for q in M['skeletons'].values()},'exact source parcel rig bytes differ')
    with tempfile.TemporaryDirectory(prefix='jump-force-model-readback-') as t:
        base=Path(t)
        for q in M['skeletons'].values():
            path=rec[props[q['sha256']]][0];need(path.name==q['path'],'actual registered model rig filename differs');dest=base/path.name;raw=path.read_bytes()
            need(not dest.exists() or dest.read_bytes()==raw,'foreign source force rig alias');dest.write_bytes(raw)
        model=numeric(S,M,w['recipe'],cals,base,measured=True)
    return dict(format=PROOF+'-1',motion=pin(rec,mi),work_order=pin(rec,wi),review=pin(rec,ri),signed_source_calibration=signs,report=model,authority='INDEPENDENT_NUMERICAL_MODEL_ONLY',production_release=False)
def derive(m,c,rec,selected,guards,mode):
    return {WORK:work,REVIEW:review,PROOF:proof}[mode](m,c,rec,selected,guards)
def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    need(mode in MODES and type(code_only) is bool,'invalid jump force metadata mode')
    if code_only:need(output is None,'code-only no output');return dict(mode=mode,authority='CODE_ONLY_NO_OUTPUT')
    need(RO.matches(declared,declaration(mode,declared['id'])),'wrong exact grounded jump force record declaration')
    hits=[s for s in project['stages'] if s.get('makes')==[declared] and s.get('run')==['{py}',WORKER,mode]]
    need(len(hits)==1 and bool(hits[0].get('diagnostic'))==(mode==PROOF) and set(hits[0]['inputs'])==set(selected),'force model must be exact diagnostic proof, source records non-draft metadata')
    p=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards)
    source_grant=sha(live.d['source']);d=derive(live,c,rec,selected,guards,mode);raw=W.canon(d)+b'\n'
    def fresh():
        fm,fc,now=TREE.selected_tree(live,root,project,selected,guards);need(now==rec and fm.source_ok() and sha(fm.d['source'])==source_grant,'current force model input/source changed')
        if mode==PROOF:
            _,sig=review_current(fm,fc,now,d['review']['id']);need(sig==d['signed_source_calibration'],'current independent calibration signatures changed')
            numeric_witness(fm,d['motion']['id'])
    fresh();W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:fresh();need(f.read_bytes()==raw,'staged force model record changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(mode=mode,output={**declared,'sha256':W.sha(raw)},production_release=False)
def gate(c):
    from gates import rendered as RD
    a=c.m.d['artifacts'][c.id];mode=a['kind']
    def row(rule,v,why,unit='artifact',units=(),required=None,kind='measured',**kw):
        return RD.finding(rule,v,why,'exact independently calibrated numerical model scope, not real physical pressure/physiology/visual approval',entity=c.id,unit=unit,units=units,required=required,kind=kind,source='current signed source geometry, original calibration evidence and actual native model',artifact=RD.on_record(c.m,c.id,c.file),checker=(WORKER,RULES),**kw)
    rule='GJF-WORK-01' if mode==WORK else 'GJF-CAL-01' if mode==REVIEW else 'GJF-MODEL-01'
    try:
        need(mode in MODES and bool(a['draft'])==(mode==PROOF),'wrong exact force source/diagnostic scope')
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(a==rec[c.id][1],'stale force model record')
        # The draft proof itself is not an input to its upstream approved
        # source calibration rederive; every selected ancestor remains exact.
        d=derive(m,c,{i:v for i,v in rec.items() if i!=c.id},PC.selected(a),PC.guarded(a),mode);need(c.file.read_bytes()==W.canon(d)+b'\n','exact independent calibration/model replay differs')
        fm=Manifest(m.path,project=m.project,trust=m.trust);now=PC.exact(fm,c,c.id)
        need(rec==now and fm.source_ok() and sha(fm.d['source'])==sha(m.d['source']),'force scope changed')
        if mode==PROOF:
            _,sig=review_current(fm,c,{i:v for i,v in now.items() if i!=c.id},d['review']['id']);need(sig==d['signed_source_calibration'],'current independently signed force calibration changed')
            numeric_witness(fm,d['motion']['id'])
        F=[row(rule,'PASS','exact current independent source force work/review/model record rederived',units=[c.id])]
        if mode==PROOF:
            report=d['report']
            for aid,x in sorted(report['jumps'].items()):
                units=[f'{aid}/{k}' for k in range(x['native_i'][0],x['native_i'][1]+1)]
                fail=[f'{aid}/{q["i"]}' for q in x['failures']]
                F.append(row('GJF-MODEL-02','FAIL' if fail else 'PASS','actual full native calibrated angular/pressure model infeasible: '+str(x['failures'][:3]) if fail else 'actual numerical calibrated body angular/finite pressure capacity model feasible; not measured pressure',unit='item',units=[v for v in units if v not in fail],required=units,model_action=aid))
            F.append(row('GJF-MODEL-03','NEEDS REVIEW','actual dynamic pressure, tissue/physiology and independent source performance/art approval not established',unit='item',units=[],required=['actual-dynamic-distributed-pressure','physiology','independent-source-performance-art'],kind='declared'))
        return F
    except PC.Hold as e:return [row(rule,'NEEDS REVIEW',str(e),required=[c.id],kind='declared')]
    except (Exception,SystemExit) as e:return [row(rule,'FAIL',str(e),required=[c.id])]
REGISTRY=[dict(id=r,family='grounded-jump-force-model',purpose=p,applies_to=['studio'],inputs=[WORK,REVIEW,PROOF,'motion','stage',GJA.KIND,CAL,MEASURE],unit='artifact' if r in ('GJF-WORK-01','GJF-CAL-01','GJF-MODEL-01') else 'item',tolerance='exact current source/rig/measurement records, actual native model force/pressure and quantization-only angular uncertainty',tolerance_source='existing full calibrated body parcel FK and distributed finite pressure/friction LP; actual dynamic pressure separate',department='movement',severity='blocking',checker=WORKER+':gate',controls=['grounded_jump_force:test_distributed_contact_model_analytic_control'] if r=='GJF-MODEL-02' else ['grounded_jump_force:test_two_actual_native_model_scopes'],faults=['grounded_jump_force:test_exact_source_measurement_and_model_faults']) for r,p in [('GJF-WORK-01','exact source force calibration work order'),('GJF-CAL-01','exact original independent force calibration review scope'),('GJF-MODEL-01','independent exact native force model receipt replay'),('GJF-MODEL-02','measured numerical model viability or explicit infeasible units (analytic contact core positive; full source jump model positive not established)'),('GJF-MODEL-03','unwaivable absent actual physical pressure/physiology/source visual proof')]]
