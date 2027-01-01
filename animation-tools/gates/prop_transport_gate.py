"""Independent actual native prop transport wrench/geometry validation."""
import sys
from pathlib import Path
import numpy as np
from motion3_clock import MotionClock
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'world'))
import prop_transport as P

def verify(M,K,grip,record,*,support):
    t=record['transport'];who=grip['a']['actor'];obj=grip['b']['object'];side=record['side'];solid=K.solids[obj];hold=grip['i']['hold']
    keys={'format','phases','source_surface','destination_surface','source_m','destination_m','lift_height_m','calibration','lift_request','place_request'}
    route=t.get('route');P.need(set(t)==keys|({'route','carry_request'} if route is not None else set()) and t['format']==P.FORMAT,'invalid prop transport record')
    by={s.id:s for s in K.good};src=by.get(t['source_surface']);dst=by.get(t['destination_surface']);P.need(src is not None and dst is not None and src.id==record['support']['surface'],'wrong finite transport support identity')
    for s in (src,dst):P.need(len(s.p)==1 and np.linalg.norm(s.up(M)[0]-[0,1,0])<1e-6,'transport requires static upward support')
    skeleton=M.skeleton[who];c=P.calibration(t['calibration'],M.data['things'][obj]['mass_kg'],skeleton.mass,M.data['skeletons'][who]['sha256'],P.geom_sha([(s.id,s.points) for s in solid.faces]))
    com_local=np.asarray(c['object_com_m']);P.need(np.max(com_local@solid.normals.T-solid.offsets)<.001,'calibrated COM outside actual prop volume')
    clock=MotionClock.from_motion(M.data);tr=P.trajectory(clock,t['source_m'],t['destination_m'],t['lift_height_m'],t['phases'],c['object_mass_kg'],route=route)
    load=M.data['things'][obj].get('transport_load_track')
    P.need(isinstance(load,list) and len(load)==M.n,'native load ledger missing tick coverage')
    for i,q in enumerate(load):
        P.need(isinstance(q,dict) and set(q)=={'i','hand_on_prop_N','prop_on_hand_N','support_normal_N','prop_accel_mps2'} and type(q['i'])is int and q['i']==i and P.num(q['support_normal_N']),'malformed native load ledger')
        hand=P.vector(q['hand_on_prop_N']);reaction=P.vector(q['prop_on_hand_N']);acc=P.vector(q['prop_accel_mps2'])
        P.need(np.max(np.abs(hand-tr['hand'][i]))<1e-8 and np.max(np.abs(hand+reaction))<1e-8 and abs(q['support_normal_N']-tr['base'][i])<1e-8 and np.max(np.abs(acc-tr['acc'][i]))<1e-8,'native force ledger differs from actual verified trajectory or equal/opposite reaction')
    face=solid.faces[0];pos=face.at(M,face.p);R=face.at(M,face.R)
    P.need(np.max(np.abs(pos-tr['pos']))<=.000003 and np.max(np.abs(R-np.eye(3)))<=1e-6,'actual prop motion differs from continuous upright transport')
    ph=t['phases'];first=ph['take_load'][0];last=ph['unload'][1];lift=ph['raise'][0];touch=ph['lower'][1]
    P.need(hold[0]<=first<lift<touch<last<=hold[1],'load transfer outside exact material grip')
    events=M.data['things'][obj].get('events') or []
    for kind,i,s in [('prop_load_taken',lift,src.id),('prop_lifted',lift+1,None),('prop_placed',touch,dst.id),('prop_load_released',last,dst.id)]:
        P.need(dict(kind=kind,i=i,actor=who,hand=side,support=s) in events,'actual transport event missing '+kind)
    # Exact source action identity and native phase coverage.
    states=M.data.get('state',{}).get(who,[])
    for key,verb,it in [('lift_request','prop_lift',[first,ph['raise'][1]]),('place_request','prop_place',[ph['lower'][0],last])]:
        P.need(any(v.get('request')==t[key] and v.get('action')==verb and v.get('i')==it for v in states),'actual source action phase identity missing '+verb)
    rel=record['support'].get('source_relation')
    if rel and rel.get('format')=='supported-lift-source-1':
        P.need(rel['lift']==t['lift_request'] and rel['put_down']==t['place_request'] and rel['source_support']==src.object and rel['destination_support']==dst.object,'source pickup/place relation mismatched')
        if route is not None:P.need(rel.get('carry')==t['carry_request']==route['request'],'exact source carry route identity mismatched')
    carry=None
    if route is not None:
        carry=ph['carry'];a,b=carry
        P.need(any(v.get('request')==t['carry_request'] and v.get('action')=='prop_carry' and v.get('i')==carry for v in states),'native carry source action missing')
        foot_ground=by.get(route['ground_surface'])
        P.need(foot_ground is not None and len(foot_ground.p)==1 and np.linalg.norm(foot_ground.up(M)[0]-[0,1,0])<1e-6,'loaded route requires exact finite level ground')
        delta=np.asarray(route['goal_xz'])-np.asarray(route['origin_xz'])
        starts=np.mean([M.joint(who,s+'ankle')[a,[0,2]] for s in 'LR'],axis=0)
        ends=np.mean([M.joint(who,s+'ankle')[b,[0,2]] for s in 'LR'],axis=0)
        P.need(np.linalg.norm(ends-starts-delta)<.005,'actual holder foot route displacement differs from authored goal')
        for kind,i in [('prop_carry_started',a),('prop_carry_ended',b)]:
            P.need(dict(kind=kind,i=i,actor=who,hand=side,support=None) in events,'actual carry lifecycle event missing '+kind)
        # Actual grip plus anatomical relative displacement of the load
        # and holder, not just equal planned endpoints.
        actual_com=support.mass_centre(lambda j:M.joint(who,j))[a:b+1]
        relative=pos[a:b+1,[0,2]]-actual_com[:,[0,2]]
        arm=np.linalg.norm(skeleton.offsets[side+'elbow'])+np.linalg.norm(skeleton.offsets[side+'wrist'])
        P.need(np.max(np.linalg.norm(relative-relative[0],axis=1))<.5*arm,'load path detached from actual walking holder')
        foot_states=[(q,x,y) for q,x,y in support.ground_claims(M) if x['actor']==who and q['mode']=='plant' and x.get('patch') in ('Lsole','Rsole') and q['i']['hold'][0]<=b and q['i']['hold'][1]>=a]
        P.need(all(y['surface']==route['ground_surface'] for q,x,y in foot_states) and sum(q['i']['hold'][0]>a for q,x,y in foot_states)>=2,'actual loaded walking lacks measured plant sequence on authored ground')

    bases=[s for s in solid.faces if np.linalg.norm(s.n+[0,1,0])<1e-6];P.need(len(bases)==1,'actual object base missing');base=bases[0]
    for k,s in [(0,src),(M.n-1,dst)]:
        pts=base.points@R[k].T+pos[k];q=(pts-s.p[0])@s.R[0]
        P.need(np.max(np.abs(s.height(q)))<=.001+2*M.q,'actual base not on support')
        clip=q
        for p,e in zip(s.points,s.edges):clip=support.clip(clip,-e,-e@p)
        P.need(len(clip)>=3 and support.area_of(clip)>=.5*support.area_of(q),'actual base lacks finite support')
        # Center of mass projects into actual supported base polygon; no
        # unsupported edge balancing claim.
        C=(pos[k]+com_local-s.p[0])@s.R[0];C-=s.height(C)*s.n
        P.need(support.within(np.array([C]),clip,s.n,.001),'object COM not borne by actual base polygon')
    P.need(np.max(tr['base'][:lift+1])<=c['source_support_capacity_N']+1e-8 and np.max(tr['base'][touch:])<=c['destination_support_capacity_N']+1e-8,'base support capacity exceeded')
    # No prop passes below an upward support it overlaps along this
    # authored transport. Underneath unrelated surfaces is not inferred.
    for s in K.good:
        if s.object==obj or len(s.p)!=1 or np.linalg.norm(s.up(M)[0]-[0,1,0])>=1e-6:continue
        pts=np.einsum('nij,kj->nki',R,base.points)+pos[:,None];q=s.into(M,pts);h=s.height(q)
        for k in range(M.n):
            if h[k].min()>=-.001-2*M.q:continue
            clip=q[k]
            for p,e in zip(s.points,s.edges):clip=support.clip(clip,-e,-e@p)
            if support.area_of(clip)>1e-7 and (s.id in (src.id,dst.id) or h[:k+1].max()>=0):
                raise ValueError(f'actual transported prop crosses finite surface {s.id} at {k}')
    # General object-object collision/rotation is not represented by this
    # bounded primitive. Conservative native AABB overlap with another
    # closed solid refuses, rather than treating the other prop as absent.
    own=np.einsum('nij,kj->nki',R,solid.vertices)+pos[:,None]
    for other_id,other in K.solids.items():
        if other_id==obj:continue
        q=other.faces[0];v=np.einsum('nij,kj->nki',q.at(M,q.R),other.vertices)+q.at(M,q.p)[:,None]
        overlap=((own.max(1)>=v.min(1)) & (v.max(1)>=own.min(1))).all(1)
        P.need(not overlap.any(),f'unsupported transported prop/object collision proximity: {other_id}')
    # Actual material contact and true articulated ground support; no
    # producer label or nominal pressure accepted. Solve both coupled
    # wrenches at each loaded native tick with exact force balance.
    grip_contacts=[(q,a,b) for q,a,b in support.ground_claims(M) if a['actor']==who and b['object']==obj and q.get('contact_kind') is None and q['mode'] in ('grip','touch')]
    ground=[(q,a,b) for q,a,b in support.ground_claims(M) if a['actor']==who and q['mode']=='plant' and a.get('patch') in (side+'sole',('L' if side=='R' else 'R')+'sole')]
    C=support.mass_centre(lambda j:M.joint(who,j));acc=support.acceleration(M,C);hand_force=tr['hand'];max_control=0.;max_ground=0.;checks=0
    for k in range(first,last+1):
        F=hand_force[k]
        if np.linalg.norm(F)<1e-7:continue
        actual=[]
        for q,a,b in grip_contacts:
            if not q['i']['hold'][0]<=k<=q['i']['hold'][1]:continue
            row=K.rows.get((who,a['patch'],b['surface']));s=by.get(b['surface'])
            if row is None or s is None or row['on'][k]<support.ON[0] or k not in row['outline']:continue
            digit='palm' if a['patch']==side+'palm' else a['patch'][1:].removesuffix('_pad')
            if digit not in P.DIGITS:continue
            vertices=K.world(s,k,row['outline'][k])
            actual.append(dict(group=digit,vertices=vertices,normal=-s.up(M)[k],mu=c['material_mu'],capacity_N=c['digit_normal_capacity_N'][digit]))
        com=pos[k]+com_local;w=P.wrench(actual,F,[0,0,0],com)
        P.need(w is not None,f'actual digit/material friction or capacity cannot carry prop wrench at {k}')
        cap=[]
        for q,a,b in ground:
            if not q['i']['hold'][0]<=k<=q['i']['hold'][1]:continue
            row=K.rows.get((who,a['patch'],b['surface']));s=by.get(b['surface'])
            if row is None or s is None or k not in row['outline'] or row['on'][k]<.5 or s.mu is None:continue
            leg=a['patch'][0];vertices=K.world(s,k,row['outline'][k])
            cap.append(dict(group=leg,vertices=vertices,normal=s.up(M)[k],mu=min(s.mu,support.AMAX/P.G),capacity_N=c['ground_normal_capacity_N'][leg]))
        needed=1 if carry is not None and carry[0]<=k<=carry[1] else 2
        P.need(len({v['group'] for v in cap})>=needed,'actual fixed foot support missing during prop transport')
        force=c['holder_mass_kg']*(acc[k]+[0,P.G,0])+F;moment=np.cross(com-C[k],F)
        hw=P.wrench(cap,force,moment,C[k])
        P.need(hw is not None,f'actual holder support cannot balance coupled prop load at {k}')
        max_control=max(max_control,sum(w.values()));max_ground=max(max_ground,sum(hw.values()));checks+=1
    P.need(checks>0,'no actual nonzero load transition proved')
    return dict(ticks=checks,max_digit_normal_N=max_control,max_ground_normal_N=max_ground,max_hand_force_N=float(np.linalg.norm(hand_force,axis=1).max()),carry_route=route is not None)
