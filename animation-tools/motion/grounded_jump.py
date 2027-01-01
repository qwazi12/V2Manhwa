"""Exact, bounded diagnostic two-foot stationary jump and same-plane landing.
No traveling jump, elevation change, loaded body, acrobatics, or physical
source approval. Original native FK/contact/temporal gates remain mandatory.
"""
import math
import numpy as np
FORMAT='grounded-jump-1'
KEYS={'format','plan_sha256','rig_sha256','actor','action','surface','flight_frames','transition_frames','compression_m','normal_capacity_N','evidence'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(v):return isinstance(v,str) and len(v)==64 and all(x in '0123456789abcdef' for x in v)
def validate(r):
    need(type(r) is dict and set(r)==KEYS and r['format']==FORMAT,'exact stationary jump calibration required')
    need(all(sha(r[x]) for x in ('plan_sha256','rig_sha256')),'exact source/rig hash required')
    need(all(isinstance(r[x],str) and r[x] for x in ('actor','action','surface')),'source actor/action/support required')
    need(all(type(r[k]) is int and r[k]>0 for k in ('flight_frames','transition_frames')),'positive exact integer source-frame flight/ground transition length required')
    need(type(r['compression_m']) in (int,float) and math.isfinite(r['compression_m']) and r['compression_m']>0,'bounded calibrated compression required')
    c=r['normal_capacity_N'];need(type(c) is dict and set(c)=={'L','R'} and all(type(x) in (int,float) and math.isfinite(x) and x>0 for x in c.values()),'explicit both-foot capacity required')
    e=r['evidence'];need(type(e) is dict and set(e)=={'kind','sha256','description'} and e['kind'] in ('synthetic-fixture','metric-draft') and sha(e['sha256']) and isinstance(e['description'],str) and bool(e['description'].strip()),'independent draft metric calibration provenance required')
def source(plan,a,r):
    validate(r);op=plan['opening']['people'][a['actor']]
    need(r['plan_sha256']==plan['plan_sha256'] and r['actor']==a['actor'] and r['action']==a['id'] and r['surface']==op['support'],'stale/foreign stationary jump source')
    need(a['verb']=='jump' and a['role']=='told' and a['prov']['kind']=='source' and a['target'] is None and a.get('recipient') is None and set(a['manner'])<= {'up'},'only exact untargeted jump or jump up, no travel inferred')
    e=next(e for e in plan['reader']['events'] if e['id']==a['event']);need(e['already'] is False and e['verb']=='jump' and e['actor']==a['actor'] and str(e.get('quote')).lower() in ('jump','jumps','jumped','jumping'),'jump is not a new source event')
    need(op['posture']=='standing' and op['balance']=='steady' and all(v is None for v in op['hands'].values()),'jump requires initially unloaded, standing actor')
    T=plan['timing']['actions'][a['id']];a0,b=T['f'];land=T['effect'];take=land-r['flight_frames']
    need(a0<T['phases']['action'][0]<=take<land<b and T['phases']['action'][1]==land,'flight and landing must fit exact source action windows')
    for q in plan['actions']:
        if q['actor']!=a['actor'] or q['id']==a['id']:continue
        u,v=plan['timing']['actions'][q['id']]['f']
        if max(a0,u)<min(b,v):need(q['verb'] in ('wait','breathe'),'overlapping jump body/hand action unsupported')
    trans=r['transition_frames'];need(a0<take-trans and land+trans<b,'ground reaction transition not inside exact source window')
    return dict(prepare=[a0,take-trans],takeoff=[take-trans,take],flight=[take,land],absorb=[land,land+trans],settle=[land+trans,b])
def native(B,W,rq):
    r=rq['params']['grounded_jump'];validate(r);M=B.M;a,b=rq['i'];take,land=rq['phases']['flight']
    need(r['actor']==B.id and r['action']==rq['id'] and r['rig_sha256']==getattr(B,'skeleton_sha256',None),'exact source-calibrated jump rig mismatch')
    need(getattr(B,'material_foot_envelopes',False),'exact calibrated material foot envelope required')
    need(not B.grips and not B.holds_me and not B.spans and B.loose_from is None and not B.flights,'unloaded stationary jump only')
    for side in 'LR':
        st=B.stance(side,a);need(st is not None and st['b']>=b and st['surface']==r['surface'] and st['mode']=='plant' and st.get('path') is None,'both feet need exact stationary same-surface plants')
    S=W.surfaces[r['surface']];need(S['mu'] is not None,'independent finite ground friction required')
    d=r['compression_m'];T=(land-take)/B.hz
    need(.12<=T<=.25 and .02*M['leg']<=d<=.12*M['leg'],'jump is outside bounded short-hop morphology or flight limit')
    S0=take-rq['phases']['takeoff'][0];need(.25<=S0/B.hz<=.65 and rq['phases']['absorb'][1]-land==S0,'bounded explicit takeoff/landing reaction time required');need(take-a>S0 and b-land>S0,'source window too short for compression')
    # Constant requested compression through flight boundary; physical
    # ground reaction is solved independently by existing height bridge.
    from motion import actions as A
    A.ramp(B.crouch,a,take-S0,d);A.ramp(B.crouch,land+S0,b,-d)
    for side in 'LR':
        st=B.step(rq,side,take,land,B.ground(side),B.facing(a),surface=r['surface'])
        st['jump_swing']=True
    B.flights.append((take,land));B.jump_transition={(take,land):S0};B.state(rq,'jumps up and lands on same support')
    W.declare(f"requests.{rq['id']}.grounded_jump",dict(takeoff_i=take,landing_i=land,compression_m=d),'source-bound unloaded same-plane jump; exact native FK/contact/flight force proof still mandatory')
def measure(m,stage,base):
    from gates import temporal as T,support as S
    from motion.supported_posture import accel
    from world import contact_wrench as CW
    M=T.Motion(m,base);K=S.Contacts(M);U=S.Units(M,K);out={}
    for rq in stage['requests']:
        if rq['verb']!='grounded_jump':continue
        r=rq['params']['grounded_jump'];who=r['actor'];take,land=rq['phases']['flight']
        mass=M.skeleton[who].mass;need(mass is not None and mass>0 and m['skeletons'][who]['sha256']==r['rig_sha256'],'actual mass/rig authority absent')
        C=U.centre((who,));under,known=U.under((who,));air=known & ~np.array([bool(x) for x in under])
        spans=S.runs(air[take:land+1]);need(len(spans)==1,'actual jump lacks one uninterrupted measured free flight');a,b=(spans[0][0]+take,spans[0][1]+take)
        need((b-a)/M.hz>=.08,'actual measured airborne interval too short')
        vy,side,uncertainty=S.free_fall(M,C,a,b);need(abs(vy+S.G)<.5 and side<.5,'actual COM does not follow ballistic jump')
        need(float(C[a:b+1,1].max()-max(C[take,1],C[land,1]))>.005,'actual COM did not rise above launch/landing')
        A=accel(C,M.hz);surface=next(x for x in K.good if x.id==r['surface']);plant={}
        for c,x,y in S.ground_claims(M):
            if x.get('actor')!=who or c['mode']!='plant' or x.get('patch') not in ('Lsole','Rsole'):continue
            need(y['surface']==r['surface'],'foreign jump support')
            for i in range(c['i']['hold'][0],c['i']['hold'][1]+1):
                need((i,x['patch'][0]) not in plant,'duplicate same-foot material claim')
                plant[i,x['patch'][0]]=True
        for side0 in 'LR':
            need(all((i,side0) in plant for i in (take,land)) and all((i,side0) not in plant for i in range(take+1,land)),'actual exact simultaneous two-foot takeoff/landing claim mismatch')
        for side0 in 'LR':
            pp=M.patch(who,side0+'sole');trace=M.place(who,pp,pp['points'])
            need(float(np.max(np.linalg.norm(trace[land]-trace[take],axis=1)))<=S.DRIFT[0],'stationary jump lands at a different material sole location')
        # Independently test physically possible contact wrench outside
        # flight; no calibrated body angular inertia/pressure certification.
        ev=dict(status='PROVISIONAL',refs=[dict(path='exact native FK and fixture calibration',sha256=r['evidence']['sha256'])]);rows=[]
        for i in range(rq['i'][0],rq['i'][1]+1):
            support=[]
            for side0 in 'LR':
                if (i,side0) not in plant:continue
                patch=side0+'sole';z=K.rows[who,patch,surface.id]
                need(z['on'][i]>=.2 and z['normal_dot'][i]<-.99 and np.max(np.abs(z['height'][i]))<=max(1e-5,3*M.q),'jump planted sole lacks measured bearing')
                poly=S.K_world(M,surface,i,z['outline'][i]);q=S.hull(poly[:,[0,2]]);need(len(q)>=3,'degenerate sole polygon')
                pts=np.column_stack((q[:,0],np.full(len(q),poly[:,1].mean()),q[:,1]))
                support.append(dict(mode='FIXED',feature=patch,phase_id=surface.id,observed_vertices_m=pts.tolist(),anchor_vertices_m=pts.tolist(),normal_world=[0.,1.,0.],mu=min(surface.mu,S.AMAX/S.G),normal_load_N=[0.,r['normal_capacity_N'][side0]],geometry_evidence=ev,load_evidence=ev))
            box=[[-mass*S.G*.05,mass*S.G*.05]]*3
            if not support:continue # verified measured ballistic interval separately
            f=dict(frame=i,actual_com_world_m=C[i].tolist(),com_accel_world_mps2=A[i].tolist(),gravity_world_mps2=[0.,-S.G,0.],external_accel_world_mps2=[0.,0.,0.],angular_momentum_rate_world_Nm=box,external_torque_world_Nm=[[0.,0.]]*3,supports=support,com_evidence=ev,external_force_evidence=ev,angular_momentum_evidence=ev,external_torque_evidence=ev)
            ans=CW.evaluate_frame(f,dict(mass_kg=[mass,mass],principal_inertia_kg_m2=[[.001*mass,mass]]*3,mass_evidence=ev,inertia_evidence=ev),max_lp_calls=1)
            v=ans.get('existential_witness',{});need(v.get('feasible') is True,f'actual jump ground wrench infeasible tick {i}: {ans.get("mathematical_status")}')
            rows.append(dict(i=i,normal_N=sum(p['normal_N'] for p in v['contact_witnesses']),force_residual_N=v['force_residual_N'],moment_residual_Nm=v['moment_residual_Nm']))
        out[rq['id']]=dict(status='PROVISIONAL_NUMERIC_JUMP',production_eligible=False,takeoff_i=take,landing_i=land,measured_air_i=[a,b],vertical_mps2=float(vy),side_mps2=float(side),uncertainty_mps2=float(uncertainty),support_wrench=rows)
    return out
