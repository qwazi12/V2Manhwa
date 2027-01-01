"""Independent live selected-parent native loaded-turn author/replay gates."""
from motion import native_turn_worker as NW,worker as W
from world import state_gate as WG
RULES='native-turn-author-record-2';PROOF_RULES='native-turn-motion-replay-3'
AUTHOR=NW.AUTHOR;PROOF=NW.PROOF
def need(ok,msg):
    if not ok:raise ValueError(msg)
def entries_for(c):
    m,S=WG.snapshot(c);a=S[c.id][0]
    E={i:dict(path=f,kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],parents=b['parents'],draft=bool(b.get('draft')),draws=b.get('draws'),**({'guard_parents':b['guard_parents']} if b.get('guard_parents') else {})) for p in a['parents'] for i in [p['id']] for b,f in [S[i]]}
    return m,S,a,E
def stage_from_context(c,plan_id,layout_id):
    """Direct exact selected author input, or None for ordinary stage path."""
    _,S,a,E=entries_for(c);hits=[i for i,r in E.items() if r['kind']==AUTHOR]
    need(len(hits)<=1,'ambiguous native turn author')
    if not hits:return None
    need(a.get('draft') is True,'native turn stage must remain draft')
    out=NW.stage_from_record(E,plan_id,layout_id,hits[0],diagnostic=True)
    need(WG.snapshot(c)[1]==S,'source turn stage parents changed')
    return out
def gate(c,mode):
    kind,rule,version,f=(AUTHOR,'NTA-01',RULES,NW.author_build) if mode=='author' else (PROOF,'NTURN-REPLAY-01',PROOF_RULES,NW.proof_build)
    def row(v,why):
        a=c.m.d['artifacts'][c.id]
        return dict(rule=rule,verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:500],expected='exact registered source/calibration/diagnostic native replay; source authority and production remain held',evidence=dict(kind='measured',source='live direct data parents independent deterministic replay',checker='motion/native_turn_record.py',checker_version=version,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        _,S,a,E=entries_for(c);need(a['kind']==kind and a.get('draft') is True,'native angular author/replay must be draft')
        out=f(E,diagnostic=True);need(c.file.read_bytes()==W.canon(out)+b'\n','stored turn record differs from exact native replay')
        need(WG.snapshot(c)[1]==S,'selected live source changed during replay')
        return [row('PASS','exact native loaded turn '+mode+' reproduced; unverified source/calibration, no release authority')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
def author(c):return gate(c,'author')
def replay(c):return gate(c,'proof')
REGISTRY=[
 dict(id='NTA-01',family='native-turn-author-record',purpose='registered source and independent calibrated diagnostic turn contract replay',applies_to=['studio'],inputs=['plan-2','metric-layout-1','skeleton-1','native-turn-input-selection-1','native-turn-input-selection-2','native-turn-geometry-1','rigid-angular-calibration-1','articulated-body-parcel-calibration-1','loaded-turn-metric-intent-1','native-turn-foot-order-1'],unit='item',tolerance='exact selected bytes/role and deterministic replay',tolerance_source='source/geometry/rig calibration, not approval',department='layout',severity='blocking',checker='motion/native_turn_record.py:gate',controls=['f6_native_turn_runner:test_actual_turn_author_stage_motion_replay','f6_native_turn_effects:test_registered_typed_v2_author'],faults=['f6_native_turn_runner:test_wrong_selected_author_or_guard_refused','f6_native_turn_effects:test_old_layout_release_phase_mismatch_refused_without_retiming']),
 dict(id='NTURN-REPLAY-01',family='native-turn-motion-replay',purpose='actual registered native stage and source-bound articulated angular motion independently reproduced',applies_to=['studio'],inputs=['native-turn-authoring-record-1','stage-1','motion-3','skeleton-1'],unit='item',tolerance='exact full native replay',tolerance_source='actual source stage/rig plus original F3 rules',department='movement',severity='blocking',checker='motion/native_turn_record.py:gate',controls=['f6_native_turn_runner:test_actual_turn_author_stage_motion_replay','f6_native_turn_effects:test_actual_native_source_effects_two_unrelated_cases'],faults=['f6_native_turn_runner:test_wrong_selected_author_or_guard_refused','f6_native_turn_effects:test_old_layout_release_phase_mismatch_refused_without_retiming'])
]
