"""Source-specific numerical action diagnostics, not ordinary production admission.
Existing source/stage validators are the only conditional binding authority.
No source signatures, actual dynamics approval or artwork inferred.
"""
from grey3d.motion3_clock import rational,exact_index
from motion import stage as ST
from plan import schema as PS

def need(ok,msg):
    if not ok:raise ValueError(msg)

def source_role(P,V,a):
    i=a['id'];v=a['verb'];who=a['actor'];target=a.get('target')
    if who not in V.people:return None
    before=V.before[i];after=V.after[i];posture=before['people'][who]['posture']
    if v in ('run','slip'):
        return dict(lane='source-run-slip',expected_handler=v,scope=dict(actor=who,target=target,surface=before['people'][who]['support'],source_manner=a['manner']),required=['exact independent source verb/metric route or support and native source phases','actual measured source-window flight (run) or finite slide (slip), no walk proxy','independently calibrated athletic gait, contact force/friction/material and visual authority; generic run is not a proved sprint'])
    if v=='step' and target is not None and ('up' in a['manner'] or 'down' in a['manner']) and 'onto '+target in a['manner']:
        return dict(lane='elevated-step',expected_handler='elevated_step',scope=dict(actor=who,surface=target,prior_support=before['people'][who]['support'],source_manner=a['manner']),required=['exact independently calibrated finite lower/upper solid geometry and foot envelope','actual sole/support/pressure and native force replay','independent source-authority qualification; draft elevated-step-proof cannot approve'])
    if v=='turn' and (target in V.props or target is None):
        return dict(lane='grounded-target-turn',expected_handler='turn',scope=dict(actor=who,target=target,surface=before['people'][who]['support'],source_manner=a['manner']),required=['explicit named stationary target, finite source support and calibrated rig geometry','actual source-timed unloaded bearing, contact and continuous clearance','independently measured whole-body torque/pressure/force authority; diagnostic bearing is not force proof'])
    if v=='sit' or v=='rise' and posture=='sitting' or v in ('wait','breathe') and posture=='sitting':
        native={'sit':'sit_down','rise':'stand_up','wait':'idle','breathe':'idle'}[v]
        chair=target if target in V.props else before['people'][who].get('near')
        return dict(lane='supported-seat',expected_handler=native,scope=dict(actor=who,chair=chair,opening_posture=P['opening']['people'][who]['posture'],before_posture=posture,after_posture=after['people'][who]['posture'],surface=before['people'][who]['support']),required=['exact named finite bearing seat, calibrated pelvis/sole/contact surfaces and source posture transition','actual bearing onset/unload, native whole-body force/pressure and continuous clearance','independent source-authority qualification; draft seat-cycle-proof cannot approve'])
    if target in V.props:
        owner=before['things'][target]['held_by'];future=after['things'][target]['held_by']
        if v in ('give','offer','refuse') or v=='take' and owner not in (None,who):
            def slots(state):
                return {n:[k for k,x in p['hands'].items() if x==target] for n,p in state['people'].items() if target in p['hands'].values()}
            completed=v in ('give','take')
            return dict(lane='completed-handoff' if completed else 'offer-or-refusal',expected_handler=ST.VERB.get(v),scope=dict(actor=who,prop=target,recipient=a.get('recipient'),initial_owner=owner,final_owner=future,source_effect_frame=P['timing']['actions'][i]['effect'],before_semantic_hand_slots=slots(before),after_semantic_hand_slots=slots(after),hand_slots_are_physical_proof=False),required=['exact actor/prop/current holder and recipient source ownership','independent physical side/grip and interaction target' if not completed else 'coupled recipient acquisition, both hands/contact overlap, giver release and exact source effect load transfer','actual native force/ownership/palette/visibility evidence; no offer/idle proxy can settle completed transfer'])
    return None

def inspect(P,S,a,r,role,reading=None):
    """Verify only the exact source-bound stage metadata. No solve/execution."""
    lane=role['lane'];out={**role,'ordinary_authority':False,'physical_motion_verified':False,'source_calibration_verified':False,'production_ready':False}
    def ret(status,why,**more):return dict(out,binding_status=status,binding_reason=str(why)[:350],**more)
    if lane=='source-run-slip':
        from motion import run_source as RS
        try:
            proof=RS.derive(P,reading,S,a)
            return ret('SOURCE_OR_STAGE_UNRESOLVED' if proof.get('source_or_stage_unresolved') else 'EXACT_DIAGNOSTIC_STAGE_BINDING' if S is not None else 'MISSING_EXACT_STAGE_BINDING','exact source run/slip request only; actual native flight/slide, athletic scope and calibrated force/material remain held',source_binding=proof)
        except (Exception,SystemExit) as e:return ret('INVALID_EXACT_STAGE_BINDING',e)
    if lane in ('completed-handoff','offer-or-refusal'):
        from motion import handoff_source as HS
        try:
            proof=HS.derive(P,reading,a,S)
            status='PHYSICAL_HANDOFF_NOT_IMPLEMENTED' if lane=='completed-handoff' else 'SEMANTIC_ONLY'
            return ret(status,'exact independently replayed source holder/recipient and event clock; no coupled acquisition/contact/load/release proof' if lane=='completed-handoff' else 'exact source addressed offer/refusal retains owner; no native acquisition or transfer authorized',source_binding=proof)
        except (Exception,SystemExit) as e:
            return ret('INVALID_EXACT_STAGE_BINDING',e)
    if S is None or r is None:return ret('MISSING_EXACT_STAGE_BINDING','no independent source-bound diagnostic stage request for this exact action')
    try:
        clock=ST.clock(S);per=exact_index(clock.hz/rational(P['timing']['hz']),'source native tick ratio');t=P['timing']['actions'][a['id']]
        want=[x*per for x in t['f']];phases={k:[x*per for x in v] for k,v in t['phases'].items()}
        need(S['source']['plan_sha256']==P['plan_sha256'] and (r['id'],r['actor'],r['verb'],r['i'],r.get('source_phases'))==(a['id'],a['actor'],role['expected_handler'],want,phases),'foreign exact source stage/action/actor/handler/native timing or source phase')
        if lane=='elevated-step':
            from motion import elevated_step as ES
            need(set(r['params'])=={'elevated_step'} and r.get('target') is None and r.get('part') is None,'elevated step carries a foreign target/part or params override')
            metric=r['params']['elevated_step'];p=ES.source(P,a,metric)
            need(r['phases']=={k:[x*per for x in v] for k,v in p.items()},'exact source step swing/landing/hold phases differ')
            solid=ES.prism(S,metric);ES.sequence(S)
            return ret('EXACT_DIAGNOSTIC_STAGE_BINDING','exact source target and material support stage geometry rederived; actual rig bytes, force/pressure and independent source qualification not proved',source_binding=dict(metric=metric,solid_faces=[q['id'] for q in solid],native_effect=r['phases']['swing'][1]))
        if lane=='grounded-target-turn':
            from motion import grounded_turn as GT
            metric,start,end=GT.stage_record(S,r)
            layout=dict(people={p['id']:p for p in S['people']},things={p['id']:p for p in S['things']})
            bounds=GT.source(P,a,metric,r['target'],layout);need([x*per for x in bounds]==[start,end],'actual turn source anticipation/effect differs')
            return ret('EXACT_DIAGNOSTIC_STAGE_BINDING','exact stationary named target and native source turn bounds rederived; actual measured torque/pressure/support and enrolled source qualification not proved',source_binding=dict(metric=metric,turn_i=[start,end]))
        if lane=='supported-seat':
            from motion import posture_stage as SEAT
            b=S['supported_posture']['binding'];want=SEAT.from_plan(P,S,b);need(want==S['supported_posture'] and SEAT.validate(S)==want['spec'],'foreign exact source/calibrated seat posture binding')
            spec=want['spec'];need(spec['actor']==a['actor'] and (role['scope']['chair'] is None or b['chair']==role['scope']['chair']),'foreign source seat identity')
            # Source posture adapter independently rederives exact bearing
            # onset and rise source effect; a wait remains a seat interval.
            return ret('EXACT_DIAGNOSTIC_STAGE_BINDING','actual named seat source/finite geometry and posture timeline rederived; independent source calibration/pressure and physical pose not proved',source_binding=dict(binding=b,mode=spec['mode'],phases=spec['phases'],seat_surface=spec['seat_surface'],floor_surface=spec['floor_surface']))
        raise ValueError('unknown specialized diagnostic lane')
    except (Exception,SystemExit) as e:return ret('INVALID_EXACT_STAGE_BINDING',e)
