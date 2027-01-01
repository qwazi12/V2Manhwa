"""Bounded source-timed continuous walk -> run -> brake on one finite plane.
No source retiming, per-scene code, or permission to infer a route. Reuses the
articulated gait/airborne solver but has one continuous phase/footfall ledger.
Numeric speed/geometry authoring remains independent draft calibration.
"""
from __future__ import annotations
import math
import numpy as np
from motion import actions as A
from grey3d.motion3_clock import rational,exact_index
FORMAT='locomotion-chain-1';FORMAT2='locomotion-chain-2';PARAM='locomotion_chain'
KEYS={'format','plan_sha256','rig_sha256','actor','actions','surface','speed_mps','distances_m','stop_effect_i','first_foot','evidence','heel_roll'}
def need(x,msg):
    if not x:raise ValueError(msg)
def finite(x):return type(x) in (int,float) and math.isfinite(x)
def seal(x):return isinstance(x,str) and len(x)==64 and all(c in '0123456789abcdef' for c in x)
def validate(r):
    need(type(r) is dict and r.get('format') in (FORMAT,FORMAT2) and set(r)==KEYS|({'terminal_limits'} if r['format']==FORMAT2 else set()) and seal(r['plan_sha256']) and seal(r['rig_sha256']),'exact draft locomotion-chain contract required')
    need(all(isinstance(r[k],str) and r[k] for k in ('actor','surface')) and isinstance(r['first_foot'],str) and r['first_foot'] in 'LR' and len(r['first_foot'])==1,'exact actor, finite support and starting foot required')
    ids=r['actions'];v=r['speed_mps'];d=r['distances_m'];need(type(ids) is list and len(ids)>=3 and len(ids)<=32 and all(isinstance(x,str) and x for x in ids) and len(set(ids))==len(ids),'exact ordered walk/run/stop action roster required')
    need(type(v) is list and len(v)==len(ids)+1 and v[0]==v[-1]==0 and all(finite(x) for x in v) and all(x>0 for x in v[1:-1]),'continuous strictly nonzero internal speed knots, rest endpoints required')
    need(type(d) is list and len(d)==len(ids) and all(finite(x) and x>0 for x in d) and type(r['stop_effect_i']) is int,'exact calibrated distance and terminal stop effect required')
    roll=r['heel_roll'];need(type(roll) is dict and set(roll)=={'pitch_deg','rise_ticks','brake_hold_ticks','toe_capacity_N','normal_capacity_N'} and finite(roll['pitch_deg']) and 3<=roll['pitch_deg']<=35 and type(roll['rise_ticks']) is int and 29<=roll['rise_ticks']<=120 and type(roll['brake_hold_ticks']) is int and 0<=roll['brake_hold_ticks']<=120 and all(type(roll[k]) is dict and set(roll[k])=={'L','R'} and all(finite(v) and v>0 for v in roll[k].values()) for k in ('toe_capacity_N','normal_capacity_N')),'exact measured foot geometry, toe rise duration and normal capacity calibration required')
    if r['format']==FORMAT2:
        lim=r['terminal_limits'];need(type(lim) is dict and set(lim)=={'speed_mps','accel_mps2','jerk_mps3','support_margin_m'} and all(finite(v) and v>0 for v in lim.values()) and lim['accel_mps2']<=A.AMAX,'explicit bounded stop acceleration/jerk/support calibration required')
    e=r['evidence'];need(type(e) is dict and set(e)=={'kind','sha256','description'} and e['kind'] in ('synthetic-fixture','metric-draft') and seal(e['sha256']) and isinstance(e['description'],str) and e['description'].strip(),'independent calibration source required')
def chain(stage,r):
    validate(r);R=stage['requests'];ids=r['actions'];qs=[q for x in ids for q in R if q['id']==x];need(len(qs)==len(ids) and [q['id'] for q in qs]==ids,'unknown/duplicated native action')
    vv=[q['verb'] for q in qs];i=vv.index('run') if 'run' in vv else -1
    need(i>=1 and vv[:i]==['walk']*i and vv[i:-1]==['run']*(len(vv)-i-1) and vv[-1]=='stop','only exact ordered continuous walk(s), run(s), stop is supported')
    need(all(q['actor']==r['actor'] for q in qs) and all(a['i'][1]==b['i'][0] for a,b in zip(qs,qs[1:])),'actor/tick gap or overlap in locomotion chain')
    need(stage.get('source',{}).get('plan_sha256')==r['plan_sha256'] and rational(stage['hz'])==240,'exact native source plan/clock required')
    a,b=qs[0]['i'][0],qs[-1]['i'][1];need(qs[-1]['i'][0]<r['stop_effect_i']<b and qs[-1].get('source_phases',{}).get('action',[None,None])[-1]==r['stop_effect_i'],'stop effect differs from exact source timing')
    need(not any(q['actor']==r['actor'] and q['id'] not in ids and max(q['i'][0],a)<min(q['i'][1],b) for q in R),'overlapping unidentified source action in continuous gait')
    if r['format']==FORMAT2:need(not any(q['actor']==r['actor'] and q['id'] not in ids and q['i'][0]>=b and q['verb'] not in ('idle','look','nod') for q in R),'terminal stand cannot overwrite later authored movement/load')
    person=next(p for p in stage['people'] if p['id']==r['actor']);need(person['surface']==r['surface'] and person['posture']=='standing','exact initial finite support and standing source condition required')
    need(len([s for s in stage['surfaces'] if s['id']==r['surface']])==1,'exact named support missing')
    for k,q in enumerate(qs):
        need((q.get('params') or {}).get(PARAM)==r if k==0 else PARAM not in (q.get('params') or {}),'multiple/unbound locomotion-chain author records')
        if k<len(qs)-1:
            need(q.get('target')=={'distance':r['distances_m'][k]},'exact declared collinear metric distance differs')
        else:need(q.get('target') is None,'stop cannot name unrelated route target')
        need(q.get('part') in (None,r['first_foot']) if k==0 else q.get('part') is None,'unbound foot forcing within continuous gait')
    ticks=[q['i'][0] for q in qs]+[r['stop_effect_i']]
    for k,d in enumerate(r['distances_m']):
        want=(ticks[k+1]-ticks[k])/240.*(r['speed_mps'][k]+r['speed_mps'][k+1])/2
        need(abs(d-want)<1e-9,'metric route distance differs from calibrated continuous speed integral')
    return qs,ticks,i

def source(plan,a,r):
    validate(r);need(a['id']==r['actions'][0] and a['actor']==r['actor'] and plan['plan_sha256']==r['plan_sha256'],'stale or foreign continuous gait source')
    qs=[q for x in r['actions'] for q in plan['actions'] if q['id']==x];need(len(qs)==len(r['actions']) and all(q['actor']==r['actor'] and q['role']=='told' and q['prov']['kind']=='source' for q in qs),'each gait action must be exact told source')
    need(all(q['verb'] in ('walk','run') and 'forward' in q['manner'] and q.get('target') is None for q in qs[:-1]) and qs[-1]['verb']=='stop','only explicitly forward continuous gait with told stop supported')
    need(plan['opening']['people'][r['actor']]['support']==r['surface'],'metric route not on exact source opening support')
    per=exact_index(rational(240)/rational(plan['timing']['hz']),'native source gait ratio');tim=plan['timing']['actions'];need(r['stop_effect_i']==per*tim[qs[-1]['id']]['effect'],'native stop effect must match exact source effect')
    return qs

class Profile:
    def __init__(self,ticks,speeds):
        self.t=np.asarray(ticks,dtype=float)/240.;self.v=np.asarray(speeds,float);self.d=np.r_[0.,np.cumsum(np.diff(self.t)*(self.v[:-1]+self.v[1:])*.5)]
    def _terms(self,t):
        t=np.asarray(t,float);i=np.clip(np.searchsorted(self.t,t,side='right')-1,0,len(self.t)-2);span=self.t[i+1]-self.t[i];u=np.clip((t-self.t[i])/span,0.,1.);return i,span,u
    def speed(self,t):
        i,T,u=self._terms(t);return self.v[i]+(self.v[i+1]-self.v[i])*A.ease(u)
    def dist(self,t):
        i,T,u=self._terms(t);return self.d[i]+T*(self.v[i]*u+(self.v[i+1]-self.v[i])*A.ease_area(u))
    def accel(self,t):
        i,T,u=self._terms(t);return (self.v[i+1]-self.v[i])/T*30*u*u*(1-u)**2

def author(B,W,stage,r):
    qs,ticks,ri=chain(stage,r);M=B.M;hz=B.hz;L=M['leg'];root=math.sqrt(L/A.G);a=ticks[0];b=qs[-1]['i'][1];end0=ticks[-1]/hz;T=(ticks[-1]-a)/hz
    need(getattr(B,'skeleton_sha256',None)==r['rig_sha256'] and getattr(B,'material_foot_envelopes',False),'exact current actor rig/material foot calibration missing')
    need(B.travel is None and not B.grips and not B.holds_me and not B.spans and B.loose_from is None and all(B.last(s)['mode']=='plant' and B.last(s)['surface']==r['surface'] and B.last(s)['b']>=b and B.last(s).get('path') is None for s in 'LR'),'continuous unloaded gait only from exact initial finite plants')
    mu=W.friction(r['surface']);need(finite(mu) and mu>0,'explicit finite support friction calibration required');cap=min(A.AMAX,mu*A.G)
    v=np.asarray(r['speed_mps']);duration=np.diff(ticks)/hz;need(np.max(1.875*abs(np.diff(v))/duration)<=cap,'continuous gait acceleration/braking exceeds calibrated support friction')
    vwalk=A.STEP_MAX*L/(1.2*root);stance=.72*root;flight_time=max(.10,.38*root);Tr=stance+flight_time;vrun=A.STANCE_RUN*L/stance
    need(np.max(v[:ri+1])<=vwalk and np.max(v)<=vrun and np.max(v[ri:len(v)-1])>.98*vwalk,'source gait speed outside bounded calibrated walk/run envelopes')
    P=Profile(ticks,v);t0=a/hz;run_start=ticks[ri]/hz;run_end=ticks[-2]/hz;fast=lambda t:run_start<=t<=run_end-root and P.speed(t)>.98*vwalk
    Tw=1.67*root;Tmin=1.2*root;swift=lambda t:P.speed(t)>.98*vwalk;period=lambda t:Tr if swift(t) else float(np.clip(A.STEP_MAX*L/max(float(P.speed(t)),1e-6),Tmin,Tw))
    # One continuous alternating contact chain. The two closing plants happen
    # before the source stop effect, not at the walk-to-run seam.
    end=end0-root/3;tau=[t0+.5*Tw]
    while tau[-1]<end:tau.append(tau[-1]+period(tau[-1]+.5*period(tau[-1])))
    tau=tau[:-1];K=len(tau)-1;need(K>=4,'insufficient authored time for supported walk/run transition')
    half=lambda k: (-flight_time/2 if fast(tau[k]) and 1<k<K-1 else (.08 if swift(tau[k]) else .15)*(tau[min(k+1,K)]-tau[max(k-1,0)])/(2 if 0<k<K else 1))
    o=[half(k) for k in range(K+1)];fit=(end+o[K]-tau[0])/(tau[K]-tau[0]);tau=[tau[0]+(x-tau[0])*fit for x in tau]
    o=[half(k) if tau[k]+(Tr-stance)/2<=run_end-root else abs(half(k)) for k in range(K+1)]
    first=r['first_foot'];psi=B.facing(a);W.declare('requests.'+qs[0]['id']+'.continuous_gait',dict(source_actions=r['actions'],speed_knots_mps=r['speed_mps'],native_ticks=ticks),'continuous numerical trajectory starts and stops once; real native footfall, dynamics and physical calibration must be checked')
    c0=B.centre();fwd,lft=A.heading(psi),A.left_of(psi);h=M['com_h'];at=lambda t:round(t*hz);D=P.d[-1]
    for k in range(1,K+1):
        side=first if k%2==1 else ('L' if first=='R' else 'R');closing=k>=K-1;mid=(tau[k]+tau[min(k+1,K)])/2;run_step=o[k]<0 or k<K and o[k+1]<0;along=D+(-.08 if k==K-1 else .08)*L if closing else float(P.dist(mid)-(1.-.75*float(A.ease((P.speed(mid)/vwalk-.85)/.15)))*h*P.accel(mid)/A.G);wide=M['hip_half']*(1. if closing else .35 if run_step else .65)
        if not closing:
            opposite='R' if side=='L' else 'L';last=float((B.ground(opposite)+fwd*M['sole_fwd']-c0)@fwd);landing_dist=float(P.dist(tau[k]-o[k]));along=min(along,landing_dist+.18*L,last+A.STEP_MAX*L+(float(P.speed(mid))*flight_time if run_step else 0.))
        p=c0*[1,0,1]+[0,B.ground(side)[1],0]+fwd*(along-M['sole_fwd'])+lft*wide*(1 if side=='L' else -1);owner=next((q for q in qs if q['i'][0]<=at(tau[k]-o[k])<=q['i'][1]),qs[-1]);lift=at(tau[k-1]+o[k-1]);land=at(tau[k]-o[k]);old=B.last(side);h0=r['heel_roll'];duration=h0['rise_ticks']+(h0['brake_hold_ticks'] if lift>=ticks[-2] else 0);start_roll=lift-duration;need(old['a']<start_roll and start_roll>=a,'calibrated heel rise cannot fit actual stance interval');old['heel_roll']=dict(start_i=start_roll,raise_end_i=start_roll+h0['rise_ticks'],end_i=lift,pitch_deg=h0['pitch_deg'],bearing_exact=True);s=B.step(owner,side,lift,land,p,psi,surface=r['surface'])
        if o[k-1]<0 or o[k]<0:s['run_swing']=True
        if o[k]<0:B.flights.append((at(tau[k]+o[k]),at(tau[k]-o[k])))
    need(any(ticks[ri]<=x<y<=ticks[-2] for x,y in B.flights),'no complete true planned running flight inside exact source run span')
    kk=np.arange(a,b+1);t=kk/hz;ph=np.interp(t,tau,np.arange(K+1))*math.pi;speed=P.speed(t);amp=np.minimum(1.,speed/vwalk)*(14+10*np.clip((speed-vwalk)/max(1e-6,vrun-vwalk),0,1));lead=1 if first=='L' else -1;active=np.clip(speed/vwalk,0.,1.)*A.ease((t-run_start)/max(.15,root))
    B.lean[kk]+=12.*active*(1-A.ease((t-run_end)/max(.2,root)))+.6*np.degrees(np.arctan(np.minimum(P.accel(t),0.)/A.G))
    # Bounded continuous flexion bias before/through true running contact.
    # This avoids asking the later reach-correction pass for abrupt crouch.
    B.crouch[kk]+=.03*L*A.ease((t-(run_start-.5))/.5)*(1-A.ease((t-end0)/max(.3,root)))
    for side,g in (('L',1),('R',-1)):
        B.arm[side]['flex'][kk]+=g*lead*amp*np.sin(ph);B.arm[side]['elbow'][kk]+=50*np.clip((speed-vwalk)/max(1e-6,vrun-vwalk),0,1)*A.ease((t-run_start)/max(.15,root))
    B.travel=dict(a=a,b=b,speed=float(v.max()),steps=K,flights=len(B.flights));B.locomotion_chain=dict(record=r,ticks=ticks,run_start=ticks[ri],heading_deg=psi,terminal_xz=(c0+fwd*D)[[0,2]].tolist())
    for q in qs:B.state(q,'continuous calibrated gait '+q['verb'],q.get('target'))
    return qs


def terminal_candidate(solver,P,C,F,h,e,hull):
    """Use the generic reduced COM optimizer at exact source brake interval.
    Inputs here are planned calibrated rig contact geometry; actual FK/F3,
    measured dynamics and registered source/force proof still mandatory.
    """
    from motion import terminal_balance as TB
    c=P.B.locomotion_chain;r=c['record']
    if r['format']!=FORMAT2:return C
    a,b=c['ticks'][-2:];need(a>=2 and b<solver.n and np.max(np.abs(e[a:b+1]))<1e-9,'terminal source gait requires actual unloaded native boundary')
    need(not P.air[a:b+1].any() and np.all(F[a:b+1]>0),'terminal source stop overlaps flight/unsupported ground reaction')
    mu=solver.W.friction(r['surface']);rows=[]
    for k in range(a,b+1):
        poly=hull(solver.soles(P,k));need(len(poly)>=3,'terminal source stop has no finite calibrated planted support polygon')
        rows.append(dict(i=k,height_m=float(h[k]),normal_accel_mps2=float(F[k]),friction=float(mu),external_accel_xz_mps2=[0.,0.],support_polygon_xz_m=poly.tolist()))
    start=dict(position_m=C[a].tolist(),velocity_mps=((C[a]-C[a-1])*solver.hz).tolist(),acceleration_mps2=((C[a]-2*C[a-1]+C[a-2])*solver.hz**2).tolist());goal=c['terminal_xz'];need(np.linalg.norm(C[-1]-goal)<.001,'terminal physically authored foot support center differs from exact route end')
    s=dict(format=TB.FORMAT,hz=int(solver.hz),ticks=list(range(a,b+1)),support_plane_y_m=float(solver.W.surfaces[r['surface']]['y']),start=start,terminal_position_m=goal,limits=r['terminal_limits'],samples=rows,reference_position_m=C[a:b+1].tolist(),evidence=r['evidence'],assumptions=dict(horizontal_common_plane=True,angular_momentum_rate_Nm_per_kg=[0.,0.,0.]))
    o=TB.solve(s);C=C.copy();C[a:b+1]=np.asarray(o['position_m']);C[b+1:]=np.asarray(goal);P.terminal_com_candidate=o;return C

def roll_profiles(m,stage):
    """Reconstruct exact native alternating sole/toe phases from raw contacts.
    No producer heel labels may substitute for the independently checked foot
    geometry and direct source chain calibration. Missing toe contact fails.
    """
    out=[]
    for q in stage['requests']:
        r=(q.get('params') or {}).get(PARAM)
        if r is None:continue
        qs,ticks,_=chain(stage,r);w=r['actor'];sid=r['surface'];h=r['heel_roll']
        for side in 'LR':
            c=[x for x in m['contacts'] if x['a'].get('actor')==w and x['mode']=='plant' and x['a'].get('patch') in (side+'sole',side+'toe') and x['b'].get('surface')==sid];sole=sorted((x for x in c if x['a']['patch']==side+'sole'),key=lambda x:x['i']['hold'][0]);toes=[x for x in c if x['a']['patch']==side+'toe'];need(len(sole)>=2 and len(toes)==len(sole)-1,'each released gait sole requires exact calibrated toe-bearing before swing')
            for old,new in zip(sole,sole[1:]):
                a=old['i']['hold'][1];match=[x for x in toes if x['i']['hold'][0]==a+1 and x['i']['hold'][1]-a==h['rise_ticks']+(h['brake_hold_ticks'] if x['i']['hold'][1]>=ticks[-2] else 0)];need(len(match)==1 and ticks[0]<=a<match[0]['i']['hold'][1]<new['i']['hold'][0]<=qs[-1]['i'][1],'missing exact source gait heel-off / subsequent landing');parent=match[0];b=parent['i']['hold'][1];request=next(z['id'] for z in reversed(qs) if z['i'][0]<=b<=z['i'][1]);out.append(dict(actor=w,side=side,surface=sid,request=request,start_i=a,lift_i=b,raise_end_i=a+h['rise_ticks'],pitch_deg=h['pitch_deg'],toe_contact=parent['id'],gait_actions=r['actions']))
    return out

def measure(m,stage,base):
    """Read actual quantized FK/contact data, never certify own speed plan."""
    from gates import temporal as T,support as S
    from motion.supported_posture import accel
    M=T.Motion(m,base);K=S.Contacts(M);U=S.Units(M,K);out={}
    for rq in stage['requests']:
        r=(rq.get('params') or {}).get(PARAM)
        if r is None:continue
        qs,ticks,ri=chain(stage,r);w=r['actor'];C=S.mass_centre(lambda j:M.joint(w,j));A0=accel(C,M.hz);fwd=A.heading(next(p['facing'] for p in stage['people'] if p['id']==w));x=(C-C[ticks[0]])@fwd;speed=np.gradient(x,1/M.hz);under,known=U.under((w,));air=known&~np.array([bool(q) for q in under]);start=ticks[ri];end=ticks[-2];stop=ticks[-1]
        actual=[(max(a,start),min(b,end)) for a,b in S.runs(air) if max(a,start)<min(b,end)]
        need(any((b-a)/M.hz>=.04 for a,b in actual),'actual source run contains no sustained airborne interval')
        for a,b in actual:
            if (b-a)/M.hz<.04:continue
            vy,side,_=S.free_fall(M,C,a,b);need(abs(vy+S.G)<.5 and side<.5,'actual source running flight not ballistic')
        seams={str(t):float(np.min(speed[max(0,t-12):min(M.n,t+13)])) for t in ticks[1:-1]}
        # Native speed witness must show motion across every internal source
        # boundary (not a hidden halt/restart) and preserve forward progress.
        for j,t in enumerate(ticks[1:-1],1):need(seams[str(t)]>=max(.15,r['speed_mps'][j]*.35),'actual internal gait boundary stalls or reverses')
        need(abs(float(speed[stop]))<.15 and float(np.max(np.abs(speed[stop:qs[-1]['i'][1]+1])))<.18,f'actual source stop effect still moving: {float(speed[stop]):.6f} m/s, subsequent max {float(np.max(np.abs(speed[stop:qs[-1]["i"][1]+1]))):.6f} m/s')
        need(abs(float(x[qs[-1]['i'][1]])-sum(r['distances_m']))<=.12,'actual terminal route distance differs from calibrated metric route')
        # Independent actual friction limit during grounded intervals;
        # original F3 still judges all contacts and airborne dynamics.
        surface=next(q for q in K.good if q.id==r['surface']);need(surface.mu is not None and surface.mu>0,'actual contact friction lacks exact calibration')
        grounded=np.array([bool(q) for q in under]);use=np.arange(ticks[0],qs[-1]['i'][1]+1);idx=use[grounded[use]];actual_peak=float(np.max(np.linalg.norm(A0[idx][:,[0,2]],axis=1))) if len(idx) else float('inf')
        need(actual_peak<=min(A.AMAX,surface.mu*A.G),'actual grounded acceleration exceeds declared friction bound')
        out[w]=dict(format='locomotion-chain-witness-1',production_eligible=False,status='PROVISIONAL_NUMERIC_REMEASUREMENT_FORCE_HELD',source_actions=r['actions'],source_ticks=ticks,actual_minimum_seam_speed_mps=seams,actual_run_airborne=actual,actual_stop_speed_mps=float(speed[stop]),actual_terminal_distance_m=float(x[qs[-1]['i'][1]]),measured_peak_grounded_horizontal_acceleration_mps2=actual_peak)
    return out
