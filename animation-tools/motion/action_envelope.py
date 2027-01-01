"""Independent source/action inventory for the *actual ordinary* native path.
No action-handler naming is a claim of physical or production authority.
"""
from fractions import Fraction
from motion import stage as ST,actions as ACT,approved_native as AN,action_specialization as SPECIAL
from plan import approach,schema as PS
from world import source_fixed_support as FS
from grey3d.motion3_clock import rational,exact_index

def source_transport(P):
    if P is None:return None,0
    candidates=[w for a in P['actions'] if a['verb']=='reach' for w,_ in [approach.supported_lift(P,a['id'])] if w is not None]
    return candidates[0] if len(candidates)==1 else None,len(candidates)

def roster(P,reading,S=None):
    events={e['id']:e for e in reading.get('events',[])}
    R=[];issues=[]
    if P is None:
        for e in events.values():
            R.append(dict(event=e['id'],action=None,source=e,ordinary_status='BLOCKED_PLAN_REQUIRED',why='no exact sealed source plan, native phase or geometry binding'))
        return dict(authority='DIAGNOSTIC_SOURCE_ACTION_ENVELOPE_ONLY',actions=R,issues=['exact source plan absent'],ordinary_stage_verified=False,physical_motion_verified=False,production_ready=False)
    actors={a['id'] for a in P['characters']};props={a['id'] for a in P['props']};acts={a['id']:a for a in P['actions']};V=PS.View(P)
    source_support,nc=source_transport(P);expected_support=AN.supported_action_map(source_support);actual_support=None
    if nc>1:issues.append('ordinary source adapter currently admits one exact straight source transport chain')
    req={};duplicates=set();clock=None;per=None
    if S is not None:
        try:
            if S['source']['plan_sha256']!=P['plan_sha256']:raise ValueError('foreign exact plan/stage seal')
            clock=ST.clock(S);per=exact_index(clock.hz/rational(P['timing']['hz']),'native samples per source frame')
            if clock.terminal_i!=P['timing']['frames']*per:raise ValueError('foreign exact source/native terminal')
            for q in S['requests']:
                if q['id'] in req:duplicates.add(q['id'])
                req[q['id']]=q
            if duplicates:issues.append('duplicate native requests '+','.join(sorted(duplicates)))
            issues.extend(ST.problems(S,ACT.VERBS))
            if S.get('unresolved'):issues.append('whole stage has unresolved source/metric bindings')
            if source_support:
                fixed=FS.derive(P,S)['fixed'];needed={source_support['source_support'],source_support['destination_support']}
                if set(fixed)==needed and all(PS.sha(q['source_relation'])==PS.sha(source_support) for q in fixed.values()):actual_support=source_support
                else:issues.append('exact fixed support geometry does not rederive the source transport')
        except (Exception,SystemExit) as e:issues.append('native stage/source validation: '+str(e)[:220]);clock=None
    for a in P['actions']:
        i=a['id'];t=P['timing']['actions'][i];e=events.get(a.get('event'));special=SPECIAL.source_role(P,V,a);native=special['expected_handler'] if special else expected_support.get(i,ST.VERB.get(a['verb']));r=req.get(i)
        family=AN.ordinary_action_family(dict(id=i,verb=native),expected_support,{})
        callable_handler=callable(ACT.VERBS.get(native))
        row=dict(action=i,event=a.get('event'),role=a['role'],source=e,planned={k:a.get(k) for k in ('verb','actor','target','target_part','hand','recipient','manner','prov')},source_timing=t,source_handler=native,diagnostic_callable=callable_handler,ordinary_family=family,actual_request=r,native_ticks=None,native_source_phases=None,actual_layout_authority_verified=False,actual_motion_verified=False)
        def finish(status,why):row.update(ordinary_status=status,why=why);R.append(row)
        try:
            declared_per=exact_index(rational(ST.HZ)/rational(P['timing']['hz']),'source native tick ratio')
            row.update(native_ticks=[exact_index(Fraction(x)*declared_per,'source frame to native tick') for x in t['f']],native_effect_tick=exact_index(Fraction(t['effect'])*declared_per,'source effect to native tick'),native_source_phases={k:[exact_index(Fraction(x)*declared_per,'source phase to native tick') for x in v] for k,v in t['phases'].items()})
        except (ValueError,TypeError,KeyError,ArithmeticError) as x:finish('BLOCKED_SOURCE_CLOCK',str(x));continue
        if a['role']=='told' and e is None:finish('BLOCKED_SOURCE_EVENT','exact independent source event missing');continue
        if e is not None and a['role']=='told':
            row['read_handler']=ST.VERB.get(e['read_as'])
            if e.get('actor')!=a['actor'] or e.get('target')!=a.get('target') or e.get('recipient')!=a.get('recipient'):
                finish('BLOCKED_SOURCE_EVENT_BINDING','exact source actor/target/recipient differs from planned action');continue
            if e['read_as']!=a['verb'] and row['read_handler']!=native and not (special and special['lane']=='supported-seat' and e['read_as']=='sit' and a['verb']=='wait'):
                finish('BLOCKED_SOURCE_PROXY','source verb changed to another native request; initial posture or exact source treatment remains owed');continue
        if a['actor'] not in actors:
            finish('BLOCKED_SEPARATE_WORLD_OR_VISUAL','not a body action; source world/visual execution remains separate');continue
        if a['role']!='told':finish('BLOCKED_INFERRED_ACTION','actual approved ordinary stage requires told source action');continue
        if special:
            q=SPECIAL.inspect(P,S,a,r if clock is not None and i not in duplicates else None,special,reading);row['specialized_source_diagnostic']=q;row['ordinary_family']=None
            finish('BLOCKED_SPECIALIZED_SOURCE_AUTHORITY',q['binding_reason']);continue
        if native=='grounded_jump':
            finish('BLOCKED_JUMP_AUTHORITY','exact pre-motion source-bound calibrated jump authority and independent downstream full force proof required');continue
        if family is None:
            finish('BLOCKED_OUTSIDE_ORDINARY_ENVELOPE' if callable_handler else 'BLOCKED_NO_NATIVE_HANDLER','diagnostic engine handler is not in actual approved ordinary stage admission' if callable_handler else 'source verb requires a separate exact implemented body/world action; no substitution');continue
        if not callable_handler:finish('BLOCKED_NO_NATIVE_HANDLER','source mapped native handler absent');continue
        if S is None or clock is None:finish('BLOCKED_STAGE_REQUIRED','no exact current native stage/source binding');continue
        try:
            want=[exact_index(Fraction(x)*per,'source frame to native tick') for x in t['f']]
            authored={k:[exact_index(Fraction(x)*per,'source phase to native tick') for x in v] for k,v in t['phases'].items()}
            row.update(native_ticks=want,native_effect_tick=exact_index(Fraction(t['effect'])*per,'source effect to native tick'),native_source_phases=authored)
            if not r or i in duplicates or (r['actor'],r['verb'],r['i'],r.get('source_phases'))!=(a['actor'],native,want,authored):raise ValueError('missing/foreign request ID, actor, handler, interval or source phase roster')
            if a.get('hand') in ('Lhand','Rhand') and r.get('part')!=a['hand'][0]:raise ValueError('native physical hand differs from exact source')
            target=a.get('target');bound=r.get('target') or {}
            if target in actors and bound.get('person')!=target or target in props and bound.get('thing')!=target:raise ValueError('native prop/person target differs from exact source')
            if r.get('recipient')!=a.get('recipient') and not (native=='prop_place' and r.get('recipient') is None and actual_support and a.get('recipient')==actual_support['destination_support']):raise ValueError('native recipient differs from exact source')
            if family=='supported-straight-transport' and actual_support is None:raise ValueError('exact independently rederived stage fixed-support source scope missing')
            if AN.validate_action_request(P,S,a,r,actual_support)!=family:raise ValueError('foreign actual approved action family')
            finish('CONDITIONAL_EXACT_REQUEST','actual ordinary native request/phase validator agrees; exact approved layout, actor/material/source review and physical motion gates are still required')
        except (Exception,SystemExit) as x:finish('BLOCKED_REQUEST_BINDING',str(x)[:250])
    for i in sorted(set(req)-set(acts)):issues.append('extra native request not in source plan '+i)
    for eid,e in events.items():
        if not any(a.get('event')==eid for a in acts.values()):R.append(dict(action=None,event=eid,source=e,ordinary_status='BLOCKED_MISSING_SOURCE_ACTION',why='exact read event not represented by planned action'))
    return dict(authority='DIAGNOSTIC_SOURCE_ACTION_ENVELOPE_ONLY',actions=R,issues=issues,ordinary_stage_verified=False,physical_motion_verified=False,production_ready=False)
