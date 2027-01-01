"""Registered capability/demand probe, diagnostic only."""
import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from motion import worker as W
from world import state_gate as WG,record_worker as REC
RULES='capability-record-6';KIND='capability-preflight'
def need(x,msg):
    if not x:raise ValueError(msg)
def raw(E,i):
    need(i in E,'missing exact selected '+str(i));a=E[i];h,b=W.regular(a['path'],i,capture=True);need(h==a['sha256'],'selected bytes changed');return b
def derive(E,source,mode,plan=None,stage=None,readers=()):
    from studio import capability_preflight as CP
    need(mode in ('typed-text','chapter-package') and source in E and E[source]['kind']=='data','exact selected source input required')
    used={source}
    if plan:
        need(E[plan]['kind']=='plan-2','exact typed plan required');used.add(plan)
        # Original plan or retimed plan both have the exact raw source direct.
        need(source in {r['id'] for r in E[plan]['parents']},'plan lacks exact direct source')
    if stage:
        need(plan and E[stage]['kind']=='stage' and plan in {r['id'] for r in E[stage]['parents']},'stage lacks exact current selected plan');used.add(stage)
    pair=None;ph=None
    if readers:
        need(len(readers) in (3,4) and len(set(readers))==len(readers) and all(i in E and E[i]['kind']=='data' for i in readers),'exact independent reader pair and register needed')
        if plan:need(set(readers)<={r['id'] for r in E[plan]['parents']},'reader pair is not directly selected plan evidence')
        pair=dict(responses=[raw(E,i) for i in readers[:2]],register=CP.strict(raw(E,readers[2])));
        if len(readers)==4:pair['review']=CP.strict(raw(E,readers[3]))
        ph=CP.sha(CP.canonical(dict(responses=[CP.sha(x) for x in pair['responses']],register=pair['register'],**({'review':pair['review']} if 'review' in pair else {}))));used.update(readers)
    need(all(i in used or a['kind'] in ('code','report') for i,a in E.items()),'unrelated selected capability input')
    d=CP.probe(raw(E,source),E[source]['sha256'],mode,plan_raw=raw(E,plan) if plan else None,plan_sha256=E[plan]['sha256'] if plan else None,pair=pair,pair_sha256=ph,stage_raw=raw(E,stage) if stage else None,stage_sha256=E[stage]['sha256'] if stage else None)
    return dict(format=KIND+'-record-1',mode=mode,selected=dict(source=source,plan=plan,stage=stage,readers=list(readers)),parents={i:REC.pin(i,E) for i in sorted(used)},report=d)
def gate(c):
    def row(v,msg,kind):
        a=c.m.d['artifacts'][c.id];return dict(rule='CAP-01',verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact current capability inventory of source+native stage; no readiness or artistic claim',evidence=dict(kind=kind,source='independent replay on selected registered source/plan/stage and actual policy',checker='studio/capability_record.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a.get('draft') is True,'capability report diagnostic only');E={i:dict(path=p,kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],parents=b['parents'],draft=bool(b.get('draft')),draws=b.get('draws')) for z in a['parents'] for i in [z['id']] for b,p in [S[i]]}
        d=WG.read(c.file);want=derive(E,mode=d['mode'],**d['selected'])
        need(W.canon(d)==W.canon(want),'capability report differs from current source/plan/stage replay');need(WG.snapshot(c)[1]==S,'selected scope changed')
        return [row('PASS','exact obligation/unsupported route inventory reproduced; no physical proof','measured'),row('NEEDS REVIEW','static conditional inventory does not prove solver, art, provider, actual rendering or release','declared')]
    except (Exception,SystemExit) as e:return [row('FAIL',e,'measured')]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--source',required=True);p.add_argument('--mode',required=True);p.add_argument('--plan');p.add_argument('--stage');p.add_argument('--reader',action='append',default=[]);p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        need(a.diagnostic,'diagnostics only');path,h,E=W.snapshot(a.inputs);d=derive(E,a.source,a.mode,a.plan,a.stage,a.reader);W.fresh(path,h,E);W.atomic_output(Path(a.output),{'capability.json':W.canon(d)+b'\n'})
    except (Exception,SystemExit) as e:print('REFUSED:',str(e)[:300]);return 2
    return 0
REGISTRY=[dict(id='CAP-01',family='capability-record',purpose='exact independent source-dependent capability inventory',applies_to=['studio'],inputs=['source','plan-2','stage-1'],unit='item',tolerance='exact current selected independent reports and actual policy',tolerance_source='current native handlers and source requests',department='studio',severity='blocking',checker='studio/capability_record.py:gate',controls=['capability_record:test_worker_actual_gate','capability_record:test_registered_action_envelope_exact_stage_and_edited_report','capability_preflight:test_actual_ordinary_request_envelope_exact_phases_and_faults','adaptive_supported_surfaces:test_two_actual_source_supported_stages','action_specialization:test_two_actual_elevated_source_stage_bindings_and_false_proxy','action_specialization:test_two_actual_seat_cycle_source_stages_and_foreign_binding','action_specialization:test_two_actual_named_turn_stage_bindings_not_force_authority','action_specialization:test_exact_source_handoff_both_cast_and_rig_control','run_source:test_actual_source_run_sprint_native_nominal_and_force_refusal','source_location_state:test_two_exact_compared_source_location_transitions','source_location_state:test_actor_locations_not_inherited_from_other_actor_or_camera','source_location_state:test_capability_preflight_exact_symbolic_holds_no_native_plan','source_location_state:test_registered_location_scope_gate_reproduces_and_refuses_invented_support','run_source:test_two_exact_slip_scope_and_no_plant_proxy','action_specialization:test_actual_registered_specialized_report_replays_and_rejects_false_authority'],faults=['capability_record:test_foreign_or_tampered','capability_record:test_registered_action_envelope_exact_stage_and_edited_report','capability_preflight:test_actual_ordinary_request_envelope_exact_phases_and_faults','capability_preflight:test_diagnostic_handler_not_ordinary_source_capability','action_specialization:test_initial_seated_source_not_standing_idle_proxy','action_specialization:test_offer_is_not_handoff_two_source_worlds','action_specialization:test_exact_source_handoff_both_cast_and_rig_control','run_source:test_actual_source_run_sprint_native_nominal_and_force_refusal','source_location_state:test_two_exact_compared_source_location_transitions','source_location_state:test_actor_locations_not_inherited_from_other_actor_or_camera','source_location_state:test_capability_preflight_exact_symbolic_holds_no_native_plan','source_location_state:test_registered_location_scope_gate_reproduces_and_refuses_invented_support','run_source:test_two_exact_slip_scope_and_no_plant_proxy','action_specialization:test_two_actual_elevated_source_stage_bindings_and_false_proxy','action_specialization:test_actual_registered_specialized_report_replays_and_rejects_false_authority'])]
if __name__=='__main__':raise SystemExit(main())
