"""Independent exact source/stage/native action continuity roster.

Serialized state rows are claims, not actual force or anatomy witnesses.
Never replace missing source action/unsupported overlap by a generic idle.
Native terminal is inclusive; source/display segments are half-open.
"""
from motion import stage as ST,actions as A
from grey3d.motion3_clock import MotionClock,rational,exact_index
from plan import schema as PS

def need(ok,msg):
    if not ok:raise ValueError(msg)

def unique(rows,key,label):
    need(isinstance(rows,list),label+' roster absent')
    out={}
    for r in rows:
        i=r.get(key);need(isinstance(i,str) and i and i not in out,'duplicate/invalid '+label+' identity')
        out[i]=r
    return out

def scope(P,S,M):
    from motion.solve import stage_sha
    need(P['plan_sha256']==PS.sha({k:v for k,v in P.items() if k!='plan_sha256'}),'stale source plan seal')
    need(S['source']['plan_sha256']==P['plan_sha256'] and M['parents']['stage']==stage_sha(S),'foreign source/stage/native parent')
    clk=MotionClock.from_motion(M);sc=ST.clock(S);n=clk.terminal_i
    per=exact_index(clk.hz/rational(P['timing']['hz']),'source native ratio')
    need((clk.hz,clk.samples_n)==(sc.hz,sc.samples_n) and n==P['timing']['frames']*per,'foreign source/stage/native clock')
    clk.require_ticks(M['samples'])
    actors=unique(P['characters'],'id','source actor');stage_actors=unique(S['people'],'id','stage actor')
    need(set(actors)==set(stage_actors)==set(M['state'])==set(M['presence'])==set(M['skeletons']),'native action-state actor roster differs')
    actions=unique(P['actions'],'id','source action');requests=unique(S['requests'],'id','stage request')
    shots=unique(P['shots'],'id','source shot');ss=unique(S['shots'],'id','stage shot')
    need(list(shots)==list(ss) and all(ss[i]['i']==[x*per for x in q['f']] for i,q in shots.items()),'source/stage shot native cut timing differs')
    need(not ST.problems(S,A.VERBS),'invalid/unresolved native stage requests')
    for i,q in requests.items():
        need(i in actions and q['actor'] in actors,'foreign native stage request')
        a=actions[i];t=P['timing']['actions'][i]
        need(q['actor']==a['actor'] and q['i']==[x*per for x in t['f']] and q.get('source_phases')=={k:[x*per for x in v] for k,v in t['phases'].items()},'native source request actor/time/phases differ '+i)
    missing=[a['id'] for a in actions.values() if a['actor'] in actors and a['id'] not in requests]
    need(not missing,'source actor actions absent from native stage '+','.join(missing))
    posture=None
    if 'supported_posture' in S:
        from motion import posture_stage as SEAT
        posture=SEAT.validate(S)
    result={}
    cuts={q['i'][0] for q in ss.values()}|{n}
    for w in actors:
        own={i:q for i,q in requests.items() if q['actor']==w}
        state=M['state'][w];need(isinstance(state,list),'native state rows absent '+w)
        accepted={};idle=[]
        for r in state:
            i=r.get('request');span=r.get('i')
            need(isinstance(span,list) and len(span)==2 and all(type(x) is int for x in span) and 0<=span[0]<=span[1]<=n,'invalid serialized native state window '+w)
            if i is None:
                need(posture is None and r.get('action')=='idle' and r.get('attention') is None,'unsupported/unclaimed native state is not explicit idle '+w);idle.append(span);continue
            need(i in own and i not in accepted,'foreign or duplicate serialized native request '+str(i))
            q=own[i];need(span==q['i'],'serialized native request window differs '+i)
            if posture is not None:
                if q['verb']=='idle':
                    label=('seated' if posture['phases']['seat_touch_i']<=q['i'][0]<posture['phases']['rise_start_i'] else 'standing') if posture['mode']=='stand_sit_stand' else ('standing' if posture['mode']=='stand_to_sit' else 'seated')
                else:label='stand-to-sit' if q['verb']=='sit_down' else 'sit-to-stand'
                need(r.get('state')==label and set(r)=={'request','i','state'},'foreign specialized posture state '+i)
            else:need(r.get('action')==q['verb'],'serialized native action differs '+i)
            accepted[i]=r
        need(set(accepted)==set(own),'native state omitted source request '+w)
        # Match solver inclusive state rows (shared boundary ticks legal),
        # while source action coverage is half-open until the native terminal.
        if posture is None:
            busy=[False]*(n+1)
            for q in own.values():
                lo,hi=q['i'];busy[lo:hi+1]=[True]*(hi-lo+1)
            gaps=[];start=None
            for k,b in enumerate(busy+[True]):
                if not b and start is None:start=k
                if b and start is not None:gaps.append([start,k-1]);start=None
            need(sorted(idle)==gaps,'unplanned native idle roster differs exact action complement '+w)
        B=sorted(cuts|{x for q in own.values() for x in q['i']}|{P['timing']['actions'][i]['effect']*per for i in own})
        rows=[]
        for lo,hi in zip(B,B[1:]):
            active=sorted(i for i,q in own.items() if q['i'][0]<=lo<q['i'][1])
            rows.append(dict(i=[lo,hi],actions=active,source_effects=[i for i in sorted(own) if P['timing']['actions'][i]['effect']*per==lo],camera_cut=lo in cuts,unknown_idle=not active))
        result[w]=dict(intervals=rows,terminal=dict(i=n,actions=sorted(i for i,q in own.items() if q['i'][1]==n),source_effects=[i for i in sorted(own) if P['timing']['actions'][i]['effect']*per==n]),serialized_request_roster=sorted(accepted),unplanned_idle=idle)
    return dict(authority='EXACT_SERIALIZED_SOURCE_NATIVE_ACTION_SCOPE_ONLY',native_terminal_i=n,actors=result,physical_motion_verified=False,production_ready=False)
