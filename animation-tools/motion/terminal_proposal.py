"""Exact draft source terminal footfall proposal -> separately pinned rebuild.

This adapter never edits a source plan/layout/stage or silently changes a
published rig/pose. Future material-anchor alternatives MUST be independently
supplied against the exact inspection. Inspection geometry is still planned
calibrated rig contact geometry, not production force/pressure evidence.
Rebuild is a separate wrapper; only this explicit diagnostic solver subclass
consumes its delta before native solving. No ordinary runner approval.
"""
from __future__ import annotations
import copy,hashlib,tempfile
from pathlib import Path
import numpy as np
from motion import solve as S,stage as ST,worker as W,locomotion_chain as LC,terminal_footfall as TF,terminal_balance as TB
from gates import temporal as T,support as SUP,grasp as GR
INSPECT='terminal-footfall-inspection-1';AUTHOR='terminal-footfall-author-1';PROPOSAL='terminal-footfall-proposal-1';REBUILD='terminal-footfall-rebuild-1';EFFECT_CANDIDATE='terminal-footfall-effect-candidate-1';PROOF='terminal-footfall-native-proof-1'
need=TB.need;finite=TB.finite;vector=TB.vector;seal=TB.seal
class MissingAuthor(TB.Refused):pass

def raw_sha(b):return hashlib.sha256(b).hexdigest()
def source(plan_raw,layout_raw,stage_raw,rigs):
    need(all(type(b) is bytes for b in (plan_raw,layout_raw,stage_raw)),'exact raw source artifact bytes required')
    p=W.exact_json(plan_raw,'terminal source plan');L=W.exact_json(layout_raw,'terminal metric layout');st=W.exact_json(stage_raw,'terminal source stage');need(all(type(x) is dict for x in (p,L,st)),'exact source plan/layout/stage object required')
    if L.get('format')==W.LAYOUT:
        need(L.get('plan_sha256')==raw_sha(plan_raw) and L.get('plan_semantic_sha256')==p.get('plan_sha256'),'stale exact metric-layout parent pin');layout=L['layout']
    else:layout=L # exact bare numeric fixture only; ordinary route must require registered metric-layout envelope
    need(not ST.problems(st) and TB.canon(ST.from_plan(p,layout))==TB.canon(st),'published source stage differs from exact plan/metric layout')
    heads=[(q,(q.get('params') or {}).get(LC.PARAM)) for q in st['requests'] if LC.PARAM in (q.get('params') or {})];need(len(heads)<=1 and len(st['people'])==1 and not st['things'],'bounded unloaded single-actor terminal proposal only')
    person=st['people'][0];who=person['id'];key=person['skeleton'];need(type(rigs) is dict and set(rigs)=={key},'exact selected source rig only');rig=Path(rigs[key]).resolve();rig_sha,data=W.regular(rig,'terminal selected rig',capture=True)
    if heads:
        q,r=heads[0];qs,ticks,_=LC.chain(st,r);LC.source(p,next(a for a in p['actions'] if a['id']==q['id']),r);need(who==r['actor'] and rig_sha==r['rig_sha256'],'stale or foreign calibrated continuous gait rig')
    else:
        # A distinct ordinary told forward walk->stop source, not a way to
        # waive the measured running witness of a continuous gait chain.
        acts=p['actions'];qs=st['requests'];need(len(acts)==len(qs)==2 and [a['verb'] for a in acts]==['walk','stop'] and [q['verb'] for q in qs]==['walk','stop'] and all(a['actor']==who and a['role']=='told' and a['prov']['kind']=='source' for a in acts) and [q['id'] for q in qs]==[a['id'] for a in acts] and 'forward' in acts[0]['manner'] and acts[0].get('target') is None,'only exact explicitly forward told walk then stop supports ordinary terminal proposal')
        q,stop=qs;target=q.get('target');need(type(target) is dict and set(target)=={'distance'} and finite(target['distance']) and target['distance']>0 and stop.get('target') is None and q['i'][1]==stop['i'][0] and not any(x.get('params') for x in qs),'exact unloaded metric walk/stop route, no action overrides')
        from grey3d.motion3_clock import rational,exact_index
        per=exact_index(rational(240)/rational(p['timing']['hz']),'ordinary source stop native clock');effect=p['timing']['actions'][acts[-1]['id']]['effect']*per;need(stop['i'][0]<effect<stop['i'][1] and stop['source_phases']['action'][1]==effect,'actual native source stop effect differs')
        sid=p['opening']['people'][who]['support'];need(person['surface']==sid,'ordinary walk metric support not exact source opening support');ticks=[q['i'][0],stop['i'][0],effect];r=dict(format='walk-stop-source-1',actor=who,actions=[x['id'] for x in qs],surface=sid,distances_m=[target['distance']],stop_effect_i=effect,rig_sha256=rig_sha)
    pins=dict(plan_raw_sha256=raw_sha(plan_raw),layout_raw_sha256=raw_sha(layout_raw),stage_raw_sha256=raw_sha(stage_raw),plan_semantic_sha256=p['plan_sha256'],stage_semantic_sha256=S.stage_sha(st),rig_sha256=raw_sha(data))
    return p,L,st,q,r,qs,ticks,who,key,rig,pins

def _poly(P):
    v=S.hull(np.asarray(P,float));need(len(v)>=3,'degenerate calibrated material support polygon');q=v.tolist();TB.polygon(q);return q

def _stance_geometry(solver,P,side,st,k,patch):
    if patch=='toe':
        need(P.rollmask[side][k] and P.roll_toes[side] is not None,'planned toe bearing missing calibrated material geometry');return np.asarray(P.roll_toes[side][k])[:,[0,2]]
    R=S.SK.root_matrix(P.fyaw[side][k]);return np.asarray([P.ankle[side][k]+R@np.asarray(v,float) for v in P.M['sole']])[:,[0,2]]

def inspect(plan_raw,layout_raw,stage_raw,rigs,phase=None):
    p,L,st,q,r,qs,ticks,who,key,rig,pins=source(plan_raw,layout_raw,stage_raw,rigs)
    solver=S.Solver(st,{key:rig});solver.plan();need(not solver.refused,'actual source gait planning refused: '+str(solver.refused)[:700]);P=solver.people[who];B=P.B
    if phase is not None:
        from motion import terminal_phase as PH
        prior=inspect(plan_raw,layout_raw,stage_raw,rigs);PH.apply(solver,prior,phase)
    need(not B.grips and not B.holds_me and not B.spans and B.loose_from is None,'terminal proposal cannot infer contact load or another action')
    need(not any(x['actor']==who and x['i'][0]>=ticks[-1] and x['id'] not in r['actions'] and x['verb'] not in ('idle','look','nod') for x in st['requests']),'terminal rest cannot overwrite later source action')
    solver.feet(P);solver.height(P);P.pulled=np.zeros((solver.n,2));P.hand={};solver.settle(P)
    a,b=ticks[-2:];horizon=solver.n-1;need(a>=2 and b<horizon+1 and horizon-a+1<=1441 and not P.air[a:horizon+1].any() and np.all(P.push[a:horizon+1]>0.),'exact source stop/held tail overlaps unsupported normal/flight or exceeds bounded terminal horizon')
    sid=r['surface'];surface=solver.W.surfaces[sid];mu=surface['mu'];need(surface['level'] and finite(mu) and mu>0,'exact finite calibrated horizontal support required')
    ext=B.ext[:,[0,2]]+P.pulled;need(np.max(np.abs(ext[a:horizon+1]))<1e-9,'unloaded terminal source has external force')
    groups=[];contacts=[];cover={i:{} for i in range(a,horizon+1)}
    for side in 'LR':
        for foot in B.stances[side]:
            lo,hi=max(a,foot['a']),min(horizon,foot['b'])
            if lo>hi:continue
            need(foot['surface']==sid and foot['mode']=='plant' and foot.get('path') is None,'terminal stance slides or changes finite support');gid=f'{side}:{foot["a"]}';nominal=np.asarray(foot['p'],float)[[0,2]];groups.append(dict(id=gid,foot=side,stance=[foot['a'],foot['b']],nominal_m=nominal.tolist(),yaw_deg=float(foot['yaw']),surface=sid,future=foot['a']>a))
            begin=lo
            while begin<=hi:
                patch='toe' if P.rollmask[side][begin] else 'sole';end=begin
                while end<hi and bool(P.rollmask[side][end+1])==(patch=='toe'):end+=1
                Q=np.asarray(_poly(_stance_geometry(solver,P,side,foot,begin,patch)))-nominal
                # The contact patch itself must remain fixed on the calibrated
                # material anchor; don't derive a freely moving support hull.
                for k in range(begin,end+1):need(np.max(np.linalg.norm(np.asarray(_poly(_stance_geometry(solver,P,side,foot,k,patch)))-nominal-Q,axis=1))<1e-7,'planned material support moves during planted lifecycle')
                c=dict(id=f'{gid}:{patch}:{begin}',anchor=gid,foot=side,surface=sid,patch=patch,yaw_deg=0.,i=[begin,end],local_polygon_xz_m=Q.tolist());contacts.append(c)
                for i in range(begin,end+1):need(side not in cover[i],'duplicate planned primary support');cover[i][side]=c
                begin=end+1
    need(all(cover[i] for i in cover),'terminal planned support missing native tick');seen=set();pairs=set()
    for c in sorted(contacts,key=lambda z:(z['i'][0],z['id'])):
        if c['anchor'] in seen:continue
        k=c['i'][0];other='R' if c['foot']=='L' else 'L';opp=cover[k].get(other) or cover.get(k-1,{}).get(other)
        if k>a or opp is not None:need(opp is not None,'new terminal anchor has no actual planned opposite support');pairs.add(tuple(sorted((c['anchor'],opp['anchor']))))
        seen.add(c['anchor'])
    need(set(v for x in pairs for v in x)=={g['id'] for g in groups},'terminal anchor reach scope unproved')
    C=P.C[:,[0,2]];pos=C[a];vel=(C[a]-C[a-1])*solver.hz;acc=(C[a]-2*C[a-1]+C[a-2])*solver.hz**2;person=next(x for x in st['people'] if x['id']==who);goal=np.asarray(person['at'])+LC.A.heading(person['facing'])[[0,2]]*sum(r['distances_m'])
    need(phase is not None or np.linalg.norm(P.cop[-1,[0,2]]-goal)<.002,'original nominal feet do not match source metric terminal route end')
    dynamics=dict(format=TB.FORMAT,hz=int(solver.hz),ticks=list(range(a,horizon+1)),support_plane_y_m=float(surface['y']),start=dict(position_m=pos.tolist(),velocity_mps=vel.tolist(),acceleration_mps2=acc.tolist()),terminal_position_m=goal.tolist(),samples=[dict(i=k,height_m=float(P.hgt[k]),normal_accel_mps2=float(P.push[k]),friction=mu,external_accel_xz_mps2=[0.,0.]) for k in range(a,horizon+1)],reference_position_m=C[a:horizon+1].tolist(),assumptions=dict(horizontal_common_plane=True,angular_momentum_rate_Nm_per_kg=[0.,0.,0.]))
    need(W.regular(rig,'terminal selected rig after inspection')[0]==pins['rig_sha256'] and P.sha==pins['rig_sha256'],'selected rig changed during terminal inspection')
    return dict(**({'phase_author_sha256':TB.sha(phase)} if phase is not None else {}),format=INSPECT,authority='PLANNED_CALIBRATED_RIG_GEOMETRY_ONLY',production_eligible=False,pins=pins,actor=who,source_actions=r['actions'],route_kind='WALK_STOP' if r['format']=='walk-stop-source-1' else 'WALK_RUN_STOP',support=sid,stop_effect_i=b,held_through_i=horizon,leg_length_m=float(P.M['leg']),groups=groups,contacts=contacts,reach_pairs=[list(pair) for pair in sorted(pairs)],surface=dict(id=sid,plane_y_m=float(surface['y']),polygon_xz_m=_poly(surface['poly']),friction=mu,source_sha256=TB.sha(next(s for s in st['surfaces'] if s['id']==sid))),terminal=dynamics)

def materialize(inspection,author):
    I=inspection;need(type(author) is dict and set(author)=={'format','inspection_sha256','pins','actor','source_actions','support','stop_effect_i','limits','footprint_margin_m','max_trials','future_anchors','reach','evidence'} and author['format']==AUTHOR and author['inspection_sha256']==TB.sha(I) and author['pins']==I['pins'] and all(author[k]==I[k] for k in ('actor','source_actions','support','stop_effect_i')),'stale or foreign independent terminal footfall author')
    need(type(author['future_anchors']) is list and all(type(a) is dict and set(a)=={'id','foot','nominal_m','candidates_m','admissible_polygon_xz_m','source_sha256'} for a in author['future_anchors']),'missing exact independently supplied future anchor candidates')
    future={a['id']:a for a in author['future_anchors']};required={g['id'] for g in I['groups'] if g['future']};need(set(future)<=required and len(future)==len(author['future_anchors']),'foreign/duplicate future author or attempt to alter fixed source support')
    if not required or set(future)!=required:raise MissingAuthor('no exact independently authored future anchor candidates for every required source stance')
    anchors=[]
    for g in I['groups']:
        if g['future']:
            v=future[g['id']];need(v['foot']==g['foot'] and v['nominal_m']==g['nominal_m'],'candidate anchor nominal source stance changed');anchors.append(copy.deepcopy(v))
        else:
            x,z=g['nominal_m'];d=.001;anchors.append(dict(id=g['id'],foot=g['foot'],nominal_m=[x,z],candidates_m=[[x,z]],admissible_polygon_xz_m=[[x-d,z-d],[x+d,z-d],[x+d,z+d],[x-d,z+d]],source_sha256=I['pins']['stage_raw_sha256']))
    reach=author['reach'];need(type(reach) is list and all(type(v) is dict and set(v)=={'a','b','max_distance_m','source_sha256'} and finite(v['max_distance_m']) and 0<v['max_distance_m']<=I['leg_length_m'] for v in reach) and sorted([sorted((v['a'],v['b'])) for v in reach])==I['reach_pairs'],'exact independently calibrated reach bound for every actual opposite material anchor required')
    return dict(format=TF.FORMAT,terminal=dict(I['terminal'],limits=author['limits'],evidence=author['evidence']),surfaces=[I['surface']],anchors=anchors,contacts=I['contacts'],reach=reach,max_trials=author['max_trials'],footprint_margin_m=author['footprint_margin_m'],evidence=author['evidence'])

def effect_input(full,effect):
    """Exact source stop effect may precede the final support/settling tick.
    Freeze terminal COM at effect, verify every subsequent actual material
    support hull at that exact goal. No hidden shift of source stopping time.
    """
    P=TB.spec(full);ticks=full['ticks'];need(type(effect) is int and effect in ticks and effect-ticks[0]+1>=8,'source stop effect outside exact native support horizon');split=effect-ticks[0]+1;goal=np.asarray(full['terminal_position_m']);margin=full['limits']['support_margin_m'];post=[]
    for r,(_,n,b) in zip(full['samples'][split:],P[split:]):
        ext=np.asarray(r['external_accel_xz_mps2']);force=float(np.linalg.norm(ext));cop=goal+r['height_m']/r['normal_accel_mps2']*ext;d=float(np.min(b-n@cop));need(force<=r['friction']*r['normal_accel_mps2']+TB.VERIFY_EPS and d>=margin-TB.VERIFY_EPS,f'post-stop exact rest unsupported at native tick {r["i"]}')
        post.append(dict(i=r['i'],support_margin_m=d,normal_accel_mps2=r['normal_accel_mps2']))
    pre=dict(full,ticks=ticks[:split],samples=full['samples'][:split],reference_position_m=full['reference_position_m'][:split]);return pre,post

def effect_verify(s,effect,c):
    need(type(c) is dict and set(c)=={'format','spec_sha256','status','production_eligible','assignment','terminal_spec_sha256','pre_spec_sha256','post_hold_sha256','terminal_candidate','attempts','total_candidates'} and c['format']==EFFECT_CANDIDATE and c['spec_sha256']==TB.sha(s) and c['status']=='REDUCED_ORDER_FOOTFALL_CANDIDATE' and c['production_eligible'] is False,'stale/foreign exact-effect terminal footfall candidate')
    _,anchors,_=TF.validate(s);total=int(np.prod([len(a['candidates_m']) for a in anchors.values()]));need(type(c['total_candidates']) is int and c['total_candidates']==total and type(c['attempts']) is list and 1<=len(c['attempts'])<=min(total,s['max_trials']),'malformed advisory exact-effect search trace')
    for j,a in enumerate(c['attempts']):
        last=j==len(c['attempts'])-1;need(type(a) is dict and set(a)==({'assignment','status'} if last else {'assignment','status','reason'}) and (a['status']=='FEASIBLE_NUMERIC' if last else a['status'] in ('REFUSED','UNRESOLVED') and isinstance(a['reason'],str) and a['reason']) and type(a['assignment']) is dict and set(a['assignment'])==set(anchors) and all(vector(v) and v in anchors[k]['candidates_m'] for k,v in a['assignment'].items()),'malformed exact-effect advisory attempt')
    need(c['attempts'][-1]['assignment']==c['assignment'] and len({TB.sha(a['assignment']) for a in c['attempts']})==len(c['attempts']),'foreign/duplicate selected source anchor in attempt trace')
    full=TF.materialize(s,c['assignment']);pre,post=effect_input(full,effect);need(c['terminal_spec_sha256']==TB.sha(full) and c['pre_spec_sha256']==TB.sha(pre) and c['post_hold_sha256']==TB.sha(post),'exact source stop or post-stop support geometry differs');return TB.verify(pre,c['terminal_candidate'])

def effect_search(s,effect):
    # Finite independently authored candidate roster, no automatic grid or
    # changes to exact source-native contact windows. Check actual rest tail
    # first to prune candidates before expensive terminal COM optimization.
    import heapq,math
    _,anchors,_=TF.validate(s);ids=sorted(anchors);choices=[sorted(anchors[k]['candidates_m'],key=lambda p:(float(np.linalg.norm(np.asarray(p)-anchors[k]['nominal_m'])**2),tuple(p))) for k in ids];total=math.prod(len(x) for x in choices)
    def score(ix):return sum(float(np.linalg.norm(np.asarray(choices[j][n])-anchors[ids[j]]['nominal_m'])**2) for j,n in enumerate(ix))
    start=(0,)*len(ids);q=[(score(start),start)];seen={start};attempts=[]
    while q and len(attempts)<s['max_trials']:
        _,ix=heapq.heappop(q);assignment={k:list(choices[j][ix[j]]) for j,k in enumerate(ids)}
        for j in range(len(ix)):
            if ix[j]+1<len(choices[j]):
                n=tuple(x+(z==j) for z,x in enumerate(ix))
                if n not in seen:seen.add(n);heapq.heappush(q,(score(n),n))
        try:
            full=TF.materialize(s,assignment);pre,post=effect_input(full,effect);o=TB.solve(pre);c=dict(format=EFFECT_CANDIDATE,spec_sha256=TB.sha(s),status='REDUCED_ORDER_FOOTFALL_CANDIDATE',production_eligible=False,assignment=assignment,terminal_spec_sha256=TB.sha(full),pre_spec_sha256=TB.sha(pre),post_hold_sha256=TB.sha(post),terminal_candidate=o,attempts=attempts+[dict(assignment=assignment,status='FEASIBLE_NUMERIC')],total_candidates=total);effect_verify(s,effect,c);return c
        except TB.Refused as e:
            reason=str(e);uncertain=any(x in reason.lower() for x in ('time limit','not set','iteration limit','numerical difficulty','unknown model status','model_status is unknown','status code was not recognized'));attempts.append(dict(assignment=assignment,status='UNRESOLVED' if uncertain else 'REFUSED',reason=reason[:300]))
    status='HOLD_SEARCH_LIMIT' if q else 'HOLD_UNRESOLVED_NUMERICAL' if any(x['status']=='UNRESOLVED' for x in attempts) else 'HOLD_NO_FEASIBLE_AUTHORED_CANDIDATE';return dict(format=EFFECT_CANDIDATE,spec_sha256=TB.sha(s),status=status,production_eligible=False,attempts=attempts,total_candidates=total)

def propose(plan_raw,layout_raw,stage_raw,rigs,author,phase=None):
    I=inspect(plan_raw,layout_raw,stage_raw,rigs,phase)
    try:
        if author is None:raise MissingAuthor('source did not supply independent future terminal anchor author')
        s=materialize(I,author)
    except MissingAuthor as exc:return dict(format=PROPOSAL,status='HOLD_NO_AUTHORED_FUTURE_ANCHORS',production_eligible=False,pins=I['pins'],inspection_sha256=TB.sha(I),author_sha256=TB.sha(author) if author is not None else None,search_spec_sha256=None,candidate=None,reason=str(exc))
    c=effect_search(s,I['stop_effect_i'])
    # HiGHS status 15 has uncertain model feasibility despite a reported
    # primal status; never equate an unrecognized/unknown model with proved
    # infeasibility. This receipt normalization is not a physical waiver.
    if c['status']!='REDUCED_ORDER_FOOTFALL_CANDIDATE':
        for a in c['attempts']:
            reason=a.get('reason','').lower()
            if 'model_status is unknown' in reason or 'status code was not recognized' in reason:a['status']='UNRESOLVED'
        if c['status']=='HOLD_NO_FEASIBLE_AUTHORED_CANDIDATE' and any(a['status']=='UNRESOLVED' for a in c['attempts']):c['status']='HOLD_UNRESOLVED_NUMERICAL'
    return dict(format=PROPOSAL,status=c['status'],production_eligible=False,pins=I['pins'],inspection_sha256=TB.sha(I),author_sha256=TB.sha(author),search_spec_sha256=TB.sha(s),candidate=c)

def rederive(plan_raw,layout_raw,stage_raw,rigs,author,proposal,phase=None):
    I=inspect(plan_raw,layout_raw,stage_raw,rigs,phase);s=materialize(I,author);need(type(proposal) is dict and set(proposal)=={'format','status','production_eligible','pins','inspection_sha256','author_sha256','search_spec_sha256','candidate'} and proposal['format']==PROPOSAL and proposal['production_eligible'] is False and proposal['pins']==I['pins'] and proposal['inspection_sha256']==TB.sha(I) and proposal['author_sha256']==TB.sha(author) and proposal['search_spec_sha256']==TB.sha(s) and proposal['status']=='REDUCED_ORDER_FOOTFALL_CANDIDATE','no exact current feasible terminal footfall proposal')
    effect_verify(s,I['stop_effect_i'],proposal['candidate']);return I,s

def rebuild(plan_raw,layout_raw,stage_raw,rigs,author,proposal,phase=None):
    I,s=rederive(plan_raw,layout_raw,stage_raw,rigs,author,proposal,phase);assignment=proposal['candidate']['assignment'];changes=[]
    for g in I['groups']:
        target=assignment[g['id']]
        if g['future']:changes.append(dict(id=g['id'],foot=g['foot'],stance=g['stance'],surface=g['surface'],yaw_deg=g['yaw_deg'],nominal_m=g['nominal_m'],selected_m=target))
        else:need(target==g['nominal_m'],'fixed prior support changed')
    need(changes,'no independently authored future source anchor choices')
    return dict(**({'phase_author_sha256':TB.sha(phase)} if phase is not None else {}),format=REBUILD,status='EXPLICIT_DRAFT_NATIVE_REBUILD_ONLY',production_eligible=False,pins=I['pins'],inspection_sha256=TB.sha(I),author_sha256=TB.sha(author),proposal_sha256=TB.sha(proposal),source_actions=I['source_actions'],actor=I['actor'],stop_effect_i=I['stop_effect_i'],changes=changes)

class _RebuildSolver(S.Solver):
    """Only constructed by native_proof after exact proposal verification."""
    def __init__(self,stage,rigs,I,author,rebuild_record,phase=None,prior=None):
        derived=copy.deepcopy(stage);derived['terminal_footfall_rebuild']={'role':REBUILD,'sha256':TB.sha(rebuild_record),'base_stage_semantic_sha256':I['pins']['stage_semantic_sha256'],'production_eligible':False}
        super().__init__(derived,rigs);self.stage_sha=S.stage_sha(derived);self.I=I;self.author_record=author;self.rebuild_record=rebuild_record;self.final_terminal_candidate=None;self.phase=phase;self.phase_prior=prior
    def plan(self):
        super().plan()
        if self.refused:return
        if self.phase is not None:
            from motion import terminal_phase as PH
            PH.apply(self,self.phase_prior,self.phase)
        B=self.people[self.I['actor']].B;prior={g['id']:g for g in self.I['groups']}
        for delta in self.rebuild_record['changes']:
            g=prior[delta['id']];matches=[st for st in B.stances[g['foot']] if st['a']==g['stance'][0]];need(len(matches)==1 and g['future'] and g['stance'][0]>self.I['terminal']['ticks'][0],'candidate can alter only exact future planted anchor')
            st=matches[0];need([st['a'],st['b']]==g['stance'] and st['surface']==g['surface'] and float(st['yaw'])==g['yaw_deg'] and np.asarray(st['p'])[[0,2]].tolist()==g['nominal_m'],'rebuilt source nominal stance/time/geometry differs')
            v=np.asarray(st['p']).copy();v[[0,2]]=delta['selected_m'];need(self.W.footing(B,dict(id=delta['id']),g['foot'],v,st['yaw'],required=st['surface'])==st['surface'],'selected future sole does not fit exact finite support');st['p']=v
    def com(self,P):
        super().com(P)
        if P.B.id!=self.I['actor']:return
        a,b=self.I['terminal']['ticks'][0],self.I['stop_effect_i'];horizon=self.I['held_through_i'];need(not P.air[a:horizon+1].any() and np.all(P.push[a:horizon+1]>0.),'rebuilt actual terminal source overlaps unsupported normal/flight interval')
        C=P.C[:,[0,2]].copy();e=P.B.ext[:,[0,2]]+P.pulled;need(np.max(np.abs(e[a:horizon+1]))<1e-9,'rebuilt terminal unloaded source external force')
        terminal=dict(self.I['terminal'],limits=self.author_record['limits'],evidence=self.author_record['evidence'],start=dict(position_m=C[a].tolist(),velocity_mps=((C[a]-C[a-1])*self.hz).tolist(),acceleration_mps2=((C[a]-2*C[a-1]+C[a-2])*self.hz**2).tolist()),samples=[],reference_position_m=C[a:horizon+1].tolist())
        for k in range(a,horizon+1):
            poly=_poly(self.soles(P,k));terminal['samples'].append(dict(i=k,height_m=float(P.hgt[k]),normal_accel_mps2=float(P.push[k]),friction=float(self.W.friction(self.I['support'])),external_accel_xz_mps2=[0.,0.],support_polygon_xz_m=poly))
        pre,post=effect_input(terminal,b);result=TB.solve(pre);C[a:b+1]=np.asarray(result['position_m']);C[b+1:]=np.asarray(terminal['terminal_position_m']);acc=np.zeros_like(C);acc[1:-1]=(C[2:]-2*C[1:-1]+C[:-2])*self.hz**2
        p=P.cop[:,[0,2]];F=P.push;h=P.hgt;P.C=np.stack([C[:,0],P.Y,C[:,1]],1);P.lack=F[:,None]*p-(F[:,None]*C-h[:,None]*acc)-e;P.lack[[0,-1]]=0.;P.lack[P.air|(F<.05*S.G)]=0.;self.final_terminal_candidate=dict(pre=result,source_stop_effect_i=b,post_hold_sha256=TB.sha(post),held_through_i=horizon)

def native_proof(plan_raw,layout_raw,stage_raw,rigs,author,proposal,rebuild_record,phase=None):
    """Rerun actual native articulated source against exact selected proposal.

    Never returns deliverable motion. Even a numerically good result remains
    HOLD until independent calibrated per-sample force and source authority.
    """
    I,s=rederive(plan_raw,layout_raw,stage_raw,rigs,author,proposal,phase);expected=rebuild(plan_raw,layout_raw,stage_raw,rigs,author,proposal,phase);need(rebuild_record==expected,'foreign/stale or modified explicit terminal rebuild wrapper');st=W.exact_json(stage_raw,'terminal rebuild base stage');need(not any(q['actor']==I['actor'] and q['i'][0]>=I['stop_effect_i'] and q['id'] not in I['source_actions'] and q['verb'] not in ('idle','look','nod') for q in st['requests']),'terminal rest cannot overwrite later source motion')
    proof=dict(format=PROOF,status='HOLD_NATIVE_REBUILD',production_eligible=False,pins=I['pins'],proposal_sha256=TB.sha(proposal),rebuild_sha256=TB.sha(rebuild_record),native_motion_semantic_sha256=None,original_f3_failures=[],material_foot_witness=[],actual_flight_witness=[],source_stop_witness=None,source_authority='UNVERIFIED',force_authority='HOLD_CALIBRATED_PER_TICK_ACTUAL_ARTICULATED_WRENCH_AND_PRESSURE',reason=None)
    try:
        native=_RebuildSolver(st,rigs,I,author,rebuild_record,phase,inspect(plan_raw,layout_raw,stage_raw,rigs) if phase is not None else None);m=native.run();need(m is not None,'actual source rebuild native FK refused: '+str(native.refused)[:1500]);need(native.final_terminal_candidate is not None,'actual rebuilt terminal physical solver missing');proof['recomputed_terminal_com_sha256']=TB.sha(native.final_terminal_candidate)
        for w,P in native.people.items():
            if P.sk.data.get('fixture') is False:m['skeletons'][w]['character']=P.sk.character
        with tempfile.TemporaryDirectory(prefix='terminal-proposal-native-') as d:
            root=Path(d)
            for P in native.people.values():
                f=root/P.path.name;need(not f.exists(),'rig basename collision');f.write_bytes(P.path.read_bytes())
            from motion import foot_roll as FR
            FR.attach_transitions(m,native.stage,root);findings=[]
            for gate in (T.check,SUP.check,GR.check):findings.extend(gate(m,base=root))
            bad=[dict(rule=v['rule'],observed=v.get('observed'),entity=v.get('entity'),at=v.get('at')) for v in findings if v['verdict']=='FAIL'];proof['original_f3_failures']=bad[:100];proof['material_foot_witness']=[dict(verdict=v['verdict'],observed=v['observed'],entity=v['entity'],units=v['units'],missing=v['missing']) for v in findings if v['rule']=='SUP-12'];proof['native_motion_semantic_sha256']=TB.sha(m);from grey3d.motion3_clock import MotionClock
            clock=MotionClock.from_motion(m);need(clock.samples_n==st['samples_n'],'rebuilt native source clock differs');proof['export_frame_counts']={str(fps):len(clock.full_export(fps)) for fps in (24,48,60)};need(not bad,'original independent native F3 refuses rebuilt candidate');need(all(v['verdict'] in ('PASS','NOT APPLICABLE') for v in proof['material_foot_witness']) and any(v['verdict']=='PASS' for v in proof['material_foot_witness']),'exact calibrated material bilateral support clearance remains unresolved')
            obs=T.Motion(m,root);K=SUP.Contacts(obs);U=SUP.Units(obs,K);w=I['actor'];under,known=U.under((w,));air=known & ~np.array([bool(q) for q in under]);C=U.centre((w,))
            for a,b in native.people[w].B.flights:
                spans=[(x+a,y+a) for x,y in SUP.runs(air[a:b+1])];x,y=max(spans,key=lambda q:q[1]-q[0],default=(a,a));need((y-x)/obs.hz>=.04,f'actual rebuilt planned run flight has no sustained measured wholly airborne interval at {a}');vy,side,u=SUP.free_fall(obs,C,x,y);need(abs(vy+SUP.G)<=.5 and side<=.5,'rebuilt actual native flight not ballistic');proof['actual_flight_witness'].append(dict(planned=[a,b],measured=[x,y],vertical_mps2=float(vy),side_mps2=float(side)))
            if I['route_kind']=='WALK_RUN_STOP':proof['source_stop_witness']=LC.measure(m,native.stage,root)
            else:
                need(not native.people[w].B.flights,'ordinary walking unexpectedly planned running flight');walk,stop=native.stage['requests'];start=walk['i'][0];effect=I['stop_effect_i'];end=stop['i'][1];need(not any((b-a)/obs.hz>=.04 for a,b in SUP.runs(air[start:end+1])),'ordinary walking contains unplanned sustained airborne interval')
                v=np.linalg.norm(np.gradient(C[:,[0,2]],1/obs.hz,axis=0),axis=1);peak=float(np.max(v[effect:end+1]));need(v[effect]<.15 and peak<.18,f'actual source ordinary stop still moving: {float(v[effect]):.6f} m/s, subsequent max {peak:.6f} m/s');fwd=LC.A.heading(next(x['facing'] for x in native.stage['people'] if x['id']==w));dist=float((C[end]-C[start])@fwd);need(abs(dist-walk['target']['distance'])<=.12,'actual ordinary walk terminal metric route differs');proof['source_stop_witness']=dict(format='ordinary-walk-stop-witness-1',status='PROVISIONAL_NUMERIC_REMEASUREMENT_FORCE_HELD',production_eligible=False,source_actions=I['source_actions'],stop_effect_i=effect,actual_stop_speed_mps=float(v[effect]),actual_max_followthrough_speed_mps=peak,actual_terminal_distance_m=dist,actual_running_flight_claim=False)
        for P in native.people.values():need(W.regular(P.path.resolve(),'terminal selected rig after native rebuild')[0]==I['pins']['rig_sha256'] and P.sha==I['pins']['rig_sha256'],'selected rig changed during native proof')
        proof['status']='HOLD_ACTUAL_CALIBRATED_WRENCH_SOURCE_AUTHORITY';proof['reason']='actual source-native/F3/flight/stop only; independent calibrated per-tick actual articulated pressure/force and source authorization absent'
    except (TB.Refused,S.Refused,ValueError,TypeError,KeyError,ArithmeticError,IndexError) as exc:proof['reason']=str(exc)[:1600]
    return proof
