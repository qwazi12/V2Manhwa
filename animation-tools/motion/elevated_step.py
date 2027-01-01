"""Source-calibrated one-foot elevation transfer, keeping opposite foot planted.

No inference of an extra step, stairs or material. The named source upper
surface must be a registered explicit finite horizontal top of a solid
vertical prism whose calibrated bottom is in the lower support plane.
"""
import math
import numpy as np
FORMAT='elevated-step-1';FORMAT2='elevated-step-2';FORMAT3='elevated-step-3';FORMAT4='elevated-step-4'
SEQUENCED=(FORMAT2,FORMAT3,FORMAT4);ROLLED=(FORMAT3,FORMAT4)
SEQUENCE_KEYS={'previous_action','other_surface','base_surface'}
KEYS={'format','plan_sha256','rig_sha256','action','actor','source_surface','destination_surface','foot','sole_center_m','base_local_y','normal_capacity_N','min_upper_load_bw','evidence'}
def need(x,msg):
    if not x:raise ValueError(msg)
def validate(r):
    need(type(r) is dict and r.get('format') in (FORMAT,*SEQUENCED) and set(r)==KEYS|(SEQUENCE_KEYS if r['format']!=FORMAT else set())|({'heel_roll'} if r['format'] in ROLLED else set())|({'opening_surface','terminal_roll'} if r['format']==FORMAT4 else set()),'exact elevated step metric record required')
    if r['format'] in SEQUENCED:
        need((r['previous_action'] is None or isinstance(r['previous_action'],str) and r['previous_action']) and all(isinstance(r[k],str) and r[k] for k in ('other_surface','base_surface')),'exact previous step and both support identities required')
    if r['format'] in ROLLED:
        h=r['heel_roll'];need(type(h) is dict and set(h)==({'start_i','pitch_deg','toe_capacity_N','min_toe_load_bw','raise_end_i'} if r['format']==FORMAT4 else {'start_i','pitch_deg','toe_capacity_N','min_toe_load_bw'}) and type(h['start_i']) is int and all(type(h[k]) in (int,float) and math.isfinite(h[k]) for k in ('pitch_deg','toe_capacity_N','min_toe_load_bw')) and 3<=h['pitch_deg']<=35 and h['toe_capacity_N']>0 and .03<=h['min_toe_load_bw']<=.5,'exact calibrated heel-off source subphase/capacity required')
    if r['format']==FORMAT4:
        need(type(h['raise_end_i']) is int and h['raise_end_i']>h['start_i'],'exact bounded heel rise endpoint required')
        t=r['terminal_roll'];need(t is None or type(t) is dict and set(t)==set(h) and type(t['start_i']) is int and type(t['raise_end_i']) is int and t['start_i']<t['raise_end_i'] and all(type(t[k]) in (int,float) and math.isfinite(t[k]) for k in ('pitch_deg','toe_capacity_N','min_toe_load_bw')) and 3<=t['pitch_deg']<=35 and t['toe_capacity_N']>0 and .03<=t['min_toe_load_bw']<=.5,'exact terminal supporting heel roll/hold calibration required')
        need(isinstance(r['opening_surface'],str) and r['opening_surface'] and r['base_surface']!=r['opening_surface'],'exact initial raised tread and distinct lower base required')
    need(all(isinstance(r[k],str) and r[k] for k in ('action','actor','source_surface','destination_surface')) and r['source_surface']!=r['destination_surface'] and r['foot'] in ('L','R'),'exact source/destination and authored single foot required')
    need(all(isinstance(r[k],str) and len(r[k])==64 and all(c in '0123456789abcdef' for c in r[k]) for k in ('plan_sha256','rig_sha256')),'invalid exact source plan/rig seal')
    p=r['sole_center_m'];need(type(p) is list and len(p)==3 and all(type(x) in (int,float) and math.isfinite(x) for x in p) and type(r['base_local_y']) in (int,float) and math.isfinite(r['base_local_y']),'exact finite metric sole center and solid base required')
    caps=r['normal_capacity_N'];need(type(caps) is dict and set(caps)=={'L','R'} and all(type(v) in (int,float) and math.isfinite(v) and v>0 for v in caps.values()),'explicit independent both-foot force-capacity calibration required')
    load=r['min_upper_load_bw'];need(type(load) in (int,float) and math.isfinite(load) and 0<load<=.5,'explicit positive bounded upper-foot terminal load required')
    e=r['evidence'];need(type(e) is dict and set(e)=={'kind','sha256','description'} and e['kind'] in ('synthetic-fixture','metric-draft') and isinstance(e['sha256'],str) and len(e['sha256'])==64 and all(c in '0123456789abcdef' for c in e['sha256']) and isinstance(e['description'],str) and e['description'].strip(),'explicit draft geometry/foot calibration provenance required')
def source(plan,a,r):
    validate(r);op=plan['opening']['people'][a['actor']];surfaces={s['id']:s for p in plan['places'] for s in p['surfaces']}
    need(r['plan_sha256']==plan['plan_sha256'] and r['actor']==a['actor'] and r['action']==a['id'] and r.get('opening_surface',r.get('base_surface',r['source_surface']))==op['support'] and r['destination_surface']==a['target'],'stale or foreign source/actor/support step')
    need(a['verb']=='step' and a['role']=='told' and a['prov']['kind']=='source' and ('down' if r['format']==FORMAT4 else 'up') in a['manner'] and ('up' if r['format']==FORMAT4 else 'down') not in a['manner'] and 'onto '+a['target'] in a['manner'] and a['target'] in surfaces and surfaces[a['target']]['prov']['kind']=='source','only exact told source step in calibrated direction onto named surface')
    if r['format'] in SEQUENCED:
        prior=[x for x in plan['actions'] if x['actor']==a['actor'] and x['verb']=='step' and x['role']=='told' and x['prov']['kind']=='source' and plan['timing']['actions'][x['id']]['f'][1]<=plan['timing']['actions'][a['id']]['f'][0]]
        prev=max(prior,key=lambda x:plan['timing']['actions'][x['id']]['f'][1]) if prior else None
        need(r['previous_action']==(prev['id'] if prev else None),'exact preceding source step differs')
        if prev:need(prev['target']==r['other_surface'],'opposite support differs from preceding source destination')
        else:need(r['source_surface']==r['other_surface']==r.get('opening_surface',r['base_surface']),'first sequence step starts with both feet on exact opening support')
        if r['format']==FORMAT4:
            import re
            place=next((p for p in plan['places'] if p['kind']=='raised' and p['prov']['kind']=='source' and r['opening_surface'] in {z['id'] for z in p['surfaces']}),None)
            need(place is not None and r['base_surface'] in {z['id'] for z in place['surfaces']} and r['base_surface']!=r['destination_surface'],'descent requires exact source raised place and independently calibrated lower reference plane')
            prov=place['prov'];unit=next(u for u in plan['source']['units'] if u['id']==prov['unit']);q=prov['quote'];pre=unit['text'][:prov['span'][0]]
            need(re.search(r'\bon\s*$',pre,re.I) and unit['text'][slice(*prov['span'])]==q,'source did not explicitly start on named raised place')
    ev=next(e for e in plan['reader']['events'] if e['id']==a['event']);need(ev['already'] is False and ev['target']==a['target'],'source step is not a new target contact')
    T=plan['timing']['actions'][a['id']];u,v=T['f'];lift=T['phases']['action'][0];land=T['effect']
    need(u<lift<land<v and T['phases']['action'][1]==land,'exact source step anticipation/swing/contact timing needed')
    if r['format'] in ROLLED:
        from grey3d.motion3_clock import rational,exact_index
        per=exact_index(rational(240)/rational(plan['timing']['hz']),'heel-off source ratio');start=r['heel_roll']['start_i'];earliest=u*per;end=lift*per
        if r['format']==FORMAT4:
            end=r['heel_roll']['raise_end_i']
            if prev is not None:earliest=plan['timing']['actions'][prev['id']]['phases']['action'][0]*per
        need(earliest<=start<end<=lift*per and (end-start)/240>=.12,'calibrated heel-off outside exact authored source support/anticipation')
        if r['format']==FORMAT4 and r['terminal_roll'] is not None:
            t=r['terminal_roll'];need(not any(x['actor']==a['actor'] and x['id']!=a['id'] and plan['timing']['actions'][x['id']]['f'][0]>=v for x in plan['actions']),'terminal toe support may only continue through last actual source action')
            need(lift*per<=t['start_i']<t['raise_end_i']<=v*per and (t['raise_end_i']-t['start_i'])/240>=.12,'terminal support heel rise must be inside actual final swing/landing')
    return dict(anticipate=[u,lift],swing=[lift,land],hold=[land,v])
def prism(stage,r):
    validate(r);tops=[r['destination_surface']]
    if r['format']==FORMAT4 and r['previous_action'] is None:tops.append(r['opening_surface'])
    return [face for sid in tops for face in _prism(stage,r,sid)]
def _prism(stage,r,sid):
    s=next(s for s in stage['surfaces'] if s['id']==sid);g=next(s for s in stage['surfaces'] if s['id']==r.get('base_surface',r['source_surface']))
    need(s['object']!=g['object'],'upper and lower finite supports need distinct closed material object')
    P=np.asarray(s['local'],float);bottom=P.copy();bottom[:,1]=r['base_local_y']
    need(np.ptp(P[:,1])<1e-8 and P[0,1]-bottom[0,1]>0,'upper prism top/base must be level and upward')
    # Only upright objects and exact calibrated base on original floor plane.
    O={o['id']:o for o in stage['objects']};q=O[s['object']]['q'];qg=O[g['object']]['q'];need(abs(q[1])+abs(q[3])<1e-8 and abs(qg[1])+abs(qg[3])<1e-8,'tilted/nonvertical step solid unsupported')
    fy=O[g['object']]['p'][1]+g['local'][0][1];by=O[s['object']]['p'][1]+bottom[0,1]
    need(abs(fy-by)<1e-8,'solid base must lie on exact old floor plane')
    def row(id,pts):return dict(id=id,object=s['object'],material=s['material'],friction=s['friction'],local=np.asarray(pts,float).tolist())
    out=[row(s['id']+'_base',bottom[::-1])]
    for i in range(len(P)):
        j=(i+1)%len(P);out.append(row(s['id']+'_wall_'+str(i),[P[j],P[i],bottom[i],bottom[j]]))
    existing={x['id'] for x in stage['surfaces']};need(not existing&{x['id'] for x in out},'duplicate explicit step solid face')
    return out
def sequence(stage):
    """Exact ordered v2 material support ledger, independently of solver."""
    who={p['id']:p for p in stage['people']};rows={}
    for rq in sorted(stage['requests'],key=lambda v:(v['i'][0],v['id'])):
        if rq['verb']!='elevated_step':continue
        r=rq['params']['elevated_step'];validate(r)
        if r['format']==FORMAT:continue
        a=r['actor'];side=r['foot'];other='R' if side=='L' else 'L';initial=who[a]['surface']
        q=rows.setdefault(a,dict(support={'L':initial,'R':initial},previous=None,foot=None,used={initial},last=-1))
        need(r.get('opening_surface',r['base_surface'])==initial and r['previous_action']==q['previous'] and rq['i'][0]>=q['last'] and side!=q['foot'],'exact alternating ordered source sequence required')
        need(r['source_surface']==q['support'][side] and r['other_surface']==q['support'][other] and r['destination_surface'] not in q['used'],'step support ledger changed, repeated or foreign surface')
        q['support'][side]=r['destination_surface'];q['previous']=rq['id'];q['foot']=side;q['used'].add(r['destination_surface']);q['last']=rq['i'][1];q.setdefault('direction',r['format']==FORMAT4);q.setdefault('base',r['base_surface']);need(q['direction']==(r['format']==FORMAT4) and q['base']==r['base_surface'],'mixed direction sequence requires independently solved transition')
    for a,q in rows.items():
        need(len(q['used'])>=3 and all(x['params']['elevated_step']['format'] in SEQUENCED for x in stage['requests'] if x['verb']=='elevated_step' and x['actor']==a),'v2 requires at least two distinct actual source steps')
    # All raised treads share a root base plane, hence their closed
    # vertical solids cannot overlap in positive horizontal area.
    by={x['id']:x for x in stage['surfaces']};objs={x['id']:x for x in stage['objects']}
    from motion.posture_stage import rotation
    def poly(sid):
        z=by[sid];o=objs[z['object']];return (np.asarray(z['local'])@rotation(o['q']).T+o['p'])[:,[0,2]]
    def overlap(p,q):
        for a in (p,q):
            for e in np.roll(a,-1,axis=0)-a:
                n=np.array([-e[1],e[0]]);m=np.linalg.norm(n);need(m>1e-8,'degenerate tread edge');n/=m;x,y=p@n,q@n
                if min(float(x.max()),float(y.max()))-max(float(x.min()),float(y.min()))<=1e-8:return False
        return True
    for a,q in rows.items():
        named=sorted(q['used'] if q['direction'] else q['used']-{who[a]['surface']});pairs=[(x,y) for i,x in enumerate(named) for y in named[i+1:]]
        need(all(not overlap(poly(x),poly(y)) for x,y in pairs),'closed source raised treads intersect in positive area')
    return rows

def native(B,W,rq):
    r=rq['params']['elevated_step'];validate(r);need(r['actor']==B.id and r['action']==rq['id'],'foreign step actor/action')
    a,b=rq['i'];lift,land=rq['phases']['swing'];s=r['foot'];o='R' if s=='L' else 'L';M=B.M
    need(getattr(B,'material_foot_envelopes',False),'exact calibrated material foot/toes envelope absent; old joint-centered proxy cannot prove closed solid contact')
    need(getattr(B,'skeleton_sha256',None)==r['rig_sha256'],'material step geometry/capacity not bound to actual exact rig bytes')
    need(not B.grips and not B.holds_me and not B.spans and B.loose_from is None,'only an unloaded supported one-foot step solved')
    for side in 'LR':
        st=B.stance(side,a);need(st is not None and st['b']>=b and st['surface']==(r['source_surface'] if side==s else r.get('other_surface',r['source_surface'])) and st['mode']=='plant' and st.get('path') is None,'both old feet must be initially planted on exact source floor')
    src=W.surfaces[r['source_surface']];opp=W.surfaces[r.get('other_surface',r['source_surface'])];dst=W.surfaces[r['destination_surface']];delta=dst['y']-src['y']
    need(src['mu'] is not None and opp['mu'] is not None and dst['mu'] is not None,'material friction absent')
    if r['format']==FORMAT4:need(.015<=-delta<=.22*M['leg'] and dst['y']<opp['y']-.014,'downward step outside bounded body-specific range or not below opposite foot')
    else:need(.015<=delta<=.22*M['leg'] and dst['y']>opp['y']+.014,'raised step outside bounded body-specific range or not upward relative to opposite foot')
    target=np.asarray(r['sole_center_m'],float);need(abs(target[1]-dst['y'])<1e-8,'target sole center not on exact destination plane')
    yaw=B.facing(a);from motion import actions as A
    p=target-A.heading(yaw)*M['sole_fwd'];far=np.linalg.norm((p-B.ground(o))*[1,0,1]);need(.04<=far<=.5*M['leg'],'step target too far from grounded opposite foot')
    need((target-B.centre())@A.heading(yaw)>0,'step must be ahead on exact source facing')
    need((land-lift)/B.hz>=1.2*M['t_swing'],'insufficient source swing time')
    return r,p,yaw,delta

def descent_contacts(stage,req,m):
    """Independent exact primary support ledger at every source native tick.

    Any next-step pre-roll of the opposite foot is authorized by exact
    adjacent source action/metric record, and stays anchored to that material.
    No auxiliary touching record earns load or counts as primary support.
    """
    r=req['params']['elevated_step'];need(r['format']==FORMAT4,'descent contact ledger requires exact v4')
    a,b=req['i'];lift,land=req['phases']['swing'];who=r['actor'];side=r['foot'];other='L' if side=='R' else 'R';h=r['heel_roll'];src=r['source_surface'];opp=r['other_surface'];dst=r['destination_surface']
    next_roll=[(q,d) for q in stage['requests'] if q['verb']=='elevated_step' for d in [q['params']['elevated_step']] if d['format']==FORMAT4 and d['actor']==who and d['previous_action']==r['action']]
    need(len(next_roll)<=1,'ambiguous next descent support transition')
    follow=None
    if r['terminal_roll'] is not None:
        need(not next_roll,'terminal supporting rise cannot coexist with next action roll');follow=r['terminal_roll']['start_i'];b=m['samples_n']-1
    if next_roll:
        q,d=next_roll[0];need(d['foot']==other and d['source_surface']==opp and q['i'][0]==b,'foreign/nonadjacent next descent support transition');follow=d['heel_roll']['start_i']
    actual={};needed_patch={side+'sole',side+'toe',other+'sole',other+'toe'}
    for c in m['contacts']:
        if c['mode']!='plant' or c['a'].get('actor')!=who or c['a'].get('patch') not in needed_patch:continue
        for i in range(max(a,c['i']['hold'][0]),min(b,c['i']['hold'][1])+1):
            k=(i,c['a']['patch'][0]);need(k not in actual,'simultaneous competing primary foot contact');actual[k]=(c['a']['patch'],c['b']['surface'])
    expected={}
    for i in range(a,b+1):
        expected[i,other]=(other+('toe' if follow is not None and i>follow else 'sole'),opp)
        if i<=lift:expected[i,side]=(side+('toe' if i>h['start_i'] else 'sole'),src)
        elif i>=land:expected[i,side]=(side+'sole',dst)
    need(actual==expected,'actual descent primary support, swing or landing differs from exact source native contact ledger')
    return expected

def roll_profiles(stage,req):
    r=req['params']['elevated_step']
    if r['format'] not in ROLLED:return []
    out=[(r['foot'],r['source_surface'],r['heel_roll'],req['phases']['swing'][0],False)]
    if r['format']==FORMAT4 and r['terminal_roll'] is not None:
        out.append(('L' if r['foot']=='R' else 'R',r['other_surface'],r['terminal_roll'],stage['samples_n']-1,True))
    return out

def force(m,stage,base):
    """Independent actual native FK/finite solid/contact wrench feasibility.

    Calibrated normal force capacity and friction are exact supplied inputs;
    angular momentum allowance remains the existing provisional numeric box,
    never production pressure/neuromuscular certification.
    """
    from gates import temporal as T,support as S
    from world import contact_wrench as CW
    from motion.supported_posture import accel
    M=T.Motion(m,base);K=S.Contacts(M);out={}
    all_rolls=[(q,q['params']['elevated_step'],side,sid,h,end,terminal) for q in stage['requests'] if q['verb']=='elevated_step' for side,sid,h,end,terminal in roll_profiles(stage,q)]
    for req in stage['requests']:
        if req['verb']!='elevated_step':continue
        r=req['params']['elevated_step'];w=r['actor'];dst=r['destination_surface'];upper=next(s for s in K.good if s.id==dst);need(upper.object in K.solids,'independent closed step solid verification absent')
        if r['format']==FORMAT4:
            descent_contacts(stage,req,m)
            for sid in (r['source_surface'],r['other_surface']):need(next(s for s in K.good if s.id==sid).object in K.solids,'descent source/opposite closed tread boundary absent')
        mass=M.skeleton[w].mass;need(mass is not None and mass>0 and m['skeletons'][w]['sha256']==r['rig_sha256'],'exact calibrated body mass and rig bytes required')
        C=S.mass_centre(lambda j:M.joint(w,j));A=accel(C,M.hz)
        ev=dict(status='PROVISIONAL',refs=[dict(path='exact native FK, calibrated numeric support source',sha256=r['evidence']['sha256'])])
        rows=[];land=req['phases']['swing'][1];settle=req['i'][1];roll=None
        if r['format'] in ROLLED:
            from motion.foot_roll import measured_roll_scope
            h=r['heel_roll'];match=[v for v in m.get('heel_roll_transitions',[]) if v.get('request')==req['id'] and v.get('side')==r['foot']]
            need(len(match)==1,'actual exact source heel-off record missing');z=match[0]
            need(all(z.get(k)==v for k,v in dict(actor=w,side=r['foot'],surface=r['source_surface'],start_i=h['start_i'],lift_i=req['phases']['swing'][0],pitch_deg=h['pitch_deg']).items()),'actual heel-off differs from source calibration')
            if r['format']==FORMAT4:need(z.get('previous_request')==r['previous_action'] and z.get('raise_end_i')==h['raise_end_i'],'actual descent heel rise/adjacent source binding differs')
            measured_roll_scope(M,K,z);roll=z
            if r['format']==FORMAT4 and r['terminal_roll'] is not None:
                side0,sid,h0,end0,_=roll_profiles(stage,req)[1];match=[v for v in m.get('heel_roll_transitions',[]) if v.get('request')==req['id'] and v.get('side')==side0];need(len(match)==1,'actual terminal toe support missing');q0=match[0]
                need(all(q0.get(k)==v for k,v in dict(terminal_hold=True,actor=w,side=side0,surface=sid,start_i=h0['start_i'],raise_end_i=h0['raise_end_i'],lift_i=end0,pitch_deg=h0['pitch_deg']).items()),'actual terminal toe support calibration differs');measured_roll_scope(M,K,q0)
        plant={}
        for c,a,b in S.ground_claims(M):
            if a.get('actor')!=w or c['mode']!='plant' or a.get('patch') not in ('Lsole','Rsole','Ltoe','Rtoe'):continue
            side=a['patch'][0]
            for i in range(c['i']['hold'][0],c['i']['hold'][1]+1):
                need((i,side) not in plant,'ambiguous simultaneous same-foot support')
                plant[i,side]=(b['surface'],a['patch'])
        start,end=(req['i'] if r['format']!=FORMAT else (0,M.n-1))
        if r['format']==FORMAT4 and r['terminal_roll'] is not None:end=M.n-1
        for i in range(start,end+1):
            supports=[]
            for side in 'LR':
                if (i,side) not in plant:continue
                sid,patch=plant[i,side];surface=next(s for s in K.good if s.id==sid);z=K.rows[w,patch,sid]
                need(surface.mu is not None and z['on'][i]>=.2 and z['normal_dot'][i]<-.99 and np.max(np.abs(z['height'][i]))<=max(1e-5,3*M.q),'force claim lacks actual finite flat bearing')
                poly=S.K_world(M,surface,i,z['outline'][i]);q=S.hull(poly[:,[0,2]]);need(len(q)>=3,'degenerate observed bearing polygon')
                points=np.column_stack((q[:,0],np.full(len(q),poly[:,1].mean()),q[:,1]))
                minimum=0.;capacity=r['normal_capacity_N'][side]
                if patch.endswith('toe'):
                    candidates=[(qq,rr,hh,lift,terminal) for qq,rr,ss,surface_id,hh,lift,terminal in all_rolls if rr['actor']==w and ss==side and surface_id==sid and hh['start_i']<i<=lift];need(len(candidates)==1,'unbound toe-off support')
                    qq,rr,h,lift,terminal=candidates[0];need(rr['action']==r['action'] or r['format']==FORMAT4 and rr['format']==FORMAT4 and rr['previous_action']==r['action'],'toe bearing not part of exact source action or next descending support transition')
                    t=(i-h['start_i'])/((h['raise_end_i'] if terminal else lift)-h['start_i']);capacity=h['toe_capacity_N'];weight=min(1.,t) if terminal else 4*t*(1-t);minimum=h['min_toe_load_bw']*mass*S.G*weight
                if side==r['foot'] and sid==dst:
                    u=np.clip((i-land)/max(1,settle-land),0.,1.);minimum=r['min_upper_load_bw']*mass*S.G*(u**3*(10-15*u+6*u*u))
                supports.append(dict(mode='FIXED',feature=patch,phase_id=sid,observed_vertices_m=points.tolist(),anchor_vertices_m=points.tolist(),normal_world=[0.,1.,0.],mu=min(surface.mu,S.AMAX/S.G),normal_load_N=[float(minimum),capacity],geometry_evidence=ev,load_evidence=ev))
            box=[[-mass*S.G*.05,mass*S.G*.05]]*3
            f=dict(frame=i,actual_com_world_m=C[i].tolist(),com_accel_world_mps2=A[i].tolist(),gravity_world_mps2=[0.,-S.G,0.],external_accel_world_mps2=[0.,0.,0.],angular_momentum_rate_world_Nm=box,external_torque_world_Nm=[[0.,0.]]*3,supports=supports,com_evidence=ev,external_force_evidence=ev,angular_momentum_evidence=ev,external_torque_evidence=ev)
            ans=CW.evaluate_frame(f,dict(mass_kg=[mass,mass],principal_inertia_kg_m2=[[.001*mass,mass]]*3,mass_evidence=ev,inertia_evidence=ev),max_lp_calls=1)
            v=ans.get('existential_witness',{});need(v.get('feasible') is True,f'actual split-elevation support wrench impossible at tick {i}: {ans.get("mathematical_status")}')
            loads={p['feature']:p['normal_N'] for p in v['contact_witnesses']}
            row=dict(i=i,L_N=loads.get('Lsole',0.)+loads.get('Ltoe',0.),R_N=loads.get('Rsole',0.)+loads.get('Rtoe',0.),upper_N=loads.get(r['foot']+'sole',0.) if plant.get((i,r['foot']))==(dst,r['foot']+'sole') else 0.,force_residual_N=v['force_residual_N'],moment_residual_Nm=v['moment_residual_Nm'])
            if roll:row['toe_N']=loads.get(r['foot']+'toe',0.)
            if r['format']==FORMAT4:row['destination_N']=row['upper_N'];row['terminal_toe_N']=loads.get(('L' if r['foot']=='R' else 'R')+'toe',0.) if r['terminal_roll'] else 0.
            rows.append(row)
        need(all(v['upper_N']==0 for v in rows if v['i']<land) and rows[-1]['upper_N']>0,'actual staged upper load transfer absent')
        out[req['id']]=dict(status='PROVISIONAL_NUMERIC_WRENCH',production_eligible=False,landing_i=land,loads=rows,solid=upper.object,calibration=r['evidence'])
        if r['format']==FORMAT4:
            out[req['id']]['direction']='down'
            if r['terminal_roll'] is not None:need(rows[-1]['terminal_toe_N']>0.,'actual positive terminal toe bearing absent')
        if roll:
            need(max(v['toe_N'] for v in rows)>0 and all(v['toe_N']==0 for v in rows if not roll['start_i']<v['i']<=roll['lift_i']),'actual positive toe load not confined to verified roll phase')
            out[req['id']]['heel_roll']=dict(roll,max_toe_load_N=max(v['toe_N'] for v in rows))
    return out
