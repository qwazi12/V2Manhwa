"""Closed continuation recipe for current canonical chapter local world/state.

This only declares existing ordinary workers, not authoring, signatures,
calibration, source grants, media or physics. All supplied evidence pins are
resolved by the caller's exact registered/declared role verifier. Future
worker/gate/reviewer evidence remains required by the ordinary runner.
"""
GROUND_TURN_AUTHORITY='grounded-turn-force-authority'
WORLD_PROOF='world-source-evidence-adopt'
AIR_REQUEST='air-model-calibration-request'
AIR_CALIBRATION='air-model-calibration'
PROP_PROOF='prop-continuity-production'
STATE_JOIN='approved-native-state-join'

SINGLE={'continuity_author_source','continuity_author_review','world_directive_source','world_directive_review','wind_authoring_source','wind_review','air_review_packet','air_field_reference','prop_review_packet'}
SUPPORT_KINDS={'data','character-sheet','asset-catalog'}
LISTS={'world_directive_support':SUPPORT_KINDS,'wind_support':SUPPORT_KINDS,
       'air_material_references':{'data'},'prop_measurements':{'data'},
       'prop_art':{'asset-pack','environment-prop-rgba'}}
FIELDS=SINGLE|set(LISTS)|{'grounded_turn_authority'}

def need(ok,msg):
    if not ok:raise ValueError(msg)

def continue_state(add,z,scene,source_id,reading_id,rigs,arts,evidence,terminal_i,hold,role,*,prop_count=None):
    """Return local role proposal, appending only prerequisite-complete steps.

    z exact current/pending local plan/stage/motion/camera declarations.
    source_id,reading_id original current canonical chapter normalized roles,
    not the local projected reader as a new root. rig/art lists canonical
    source identities for this location. Evidence is the exact per-scene
    independently supplied registered pin map; absence is a reportable input
    hold, never fabricated source or a future approval.
    """
    need(type(z) is dict and z.get('scene')==scene and type(terminal_i) is int and terminal_i>0 and type(rigs) is list and type(arts) is list and len(rigs)==len(set(rigs))==len(arts)==len(set(arts))>0,'exact local world state scene/rig/native terminal required')
    need(prop_count is None or type(prop_count) is int and prop_count>=0,'exact known canonical prop count required if supplied')
    need(type(evidence) is dict and set(evidence)<=FIELDS,'unknown local physical/documentary evidence role')
    need(all(type(evidence[k]) is list for k in LISTS if k in evidence),'exact supplied evidence list required')
    for k in SINGLE|{'grounded_turn_authority'}:
        if k in evidence:need(type(evidence[k]) is dict,'exact supplied evidence pin: '+k)
    def single(k):
        if k not in evidence:return None
        p=evidence[k];kind=GROUND_TURN_AUTHORITY if k=='grounded_turn_authority' else 'data'
        i=role(p,kind,source=k!='grounded_turn_authority')
        return i
    def multiple(k):
        refs=evidence.get(k,[]);ids=[]
        for p in refs:
            kind=p.get('kind') if type(p) is dict else None
            # World source proofs can cite exact approved design facts.
            # The registered adapter checks their current witnesses, and
            # source_proof checks each claim against its selected parent.
            need(kind in LISTS[k],'foreign local evidence source role '+k)
            i=role(p,kind,source=kind=='data')
            need(i not in ids,'duplicate local evidence role '+k);ids.append(i)
        return ids
    # Validate every supplied pin, even for a later held stage. An unrelated
    # wrong/stale supplied artifact cannot vanish just because execution waits.
    D={k:single(k) for k in sorted(SINGLE|{'grounded_turn_authority'})};D.update({k:multiple(k) for k in sorted(LISTS)})
    local=dict(z)
    def report(stage,fields):
        missing=[k for k in fields if D[k] is None or D[k]==[]]
        if missing:hold(scene,stage+' requires current exact '+', '.join(missing))
        return not missing
    def a(rolekey,mode,ids,guards=(),**params):
        need(rolekey not in local,'duplicate continuation role '+rolekey)
        local[rolekey]=add(scene,rolekey.replace('_','-'),mode,list(ids),list(guards),dict(scoped=True,**params))
        return local[rolekey]
    if not all(local.get(k) for k in ('plan','stage','motion','camera')):
        hold(scene,'current exact ordinary plan, metric stage, native motion and camera declarations required before world/actor/air');return local
    p,s,m,c=(local[k] for k in ('plan','stage','motion','camera'));turn=[D['grounded_turn_authority']] if D['grounded_turn_authority'] else []
    req=a('continuity_requirements','source-continuity-requirements',[p]);ledger=a('continuity_ledger','approved-source-continuity',[p,req])
    vis=a('actor_visibility','actor-visibility',[m,c,*rigs],arts)
    author=compile_id=None
    if report('symbolic/native continuity authoring',['continuity_author_source','continuity_author_review']):
        author=a('continuity_author','approved-continuity-authoring',[p,s,ledger,D['continuity_author_source']],[D['continuity_author_review']])
        compile_id=a('continuity_compile','approved-continuity-compile',[p,s,m,ledger,author],turn)
    world_proof=None
    if report('world source evidence',['world_directive_source','world_directive_review']):
        world_proof=a('world_evidence',WORLD_PROOF,[source_id,reading_id,p,s,m,D['world_directive_source'],D['world_directive_review'],*D['world_directive_support']],turn)
    if compile_id and world_proof:
        wd=a('world_directives','approved-world-directives',[p,s,m,D['world_directive_source'],world_proof],[compile_id])
        common=[p,s,m,wd]
        world=a('world_compile','approved-world-compile',common)
        ap=a('actor_plan','approved-actor-state-plan',common)
        at=a('actor_tracks','actor-state-tracks',[p,s,m,ap,vis])
        ar=a('air_roster','approved-air-roster',common)
        spec=a('air_spec','approved-air-spec',[*common,ar])
    else:
        hold(scene,'world directives and approved continuity source evidence precede actor/air compilation');wd=None
    wind_ok=report('wind transition evidence',['wind_authoring_source','wind_review'])
    air_ok=report('independent AIR model calibration',['air_review_packet','air_field_reference','air_material_references'])
    prop_ok=report('independent prop source/native review packet',['prop_review_packet'])
    if prop_count is not None and prop_count>0:
        prop_ok=report('independent source prop measurement, visual asset and material evidence',['prop_measurements','prop_art']) and prop_ok
    if prop_count==0:need(not D['prop_measurements'] and not D['prop_art'],'foreign prop evidence in exact no-prop scene')
    if wd and wind_ok:
        we=a('wind_evidence',WORLD_PROOF,[source_id,reading_id,p,s,m,D['wind_authoring_source'],D['wind_review'],*D['wind_support']],turn)
        winputs=[m,spec,D['wind_authoring_source'],we]
        ws=a('wind_source','approved-wind-source',winputs)
        wc=a('wind_contract','approved-wind-contract',[*winputs,ws])
        wp=a('wind_pin','approved-wind-pin',[*winputs,ws,wc])
        aq=a('air_calibration_request',AIR_REQUEST,[m,s,spec,ar,ws,wc,wp])
        if air_ok:
            ac=a('air_calibration',AIR_CALIBRATION,[aq,D['air_review_packet'],D['air_field_reference'],*D['air_material_references']])
            air=a('air_tracks','air-tracks',[m,s,spec,ar,ac])
            a('wind_field','approved-wind-field',[*winputs,ws,wc,wp,air])
            if prop_ok:
                pp=a('prop_proof',PROP_PROOF,[p,s,m,c,ap,at,vis,ar,spec,air,wd,D['prop_review_packet'],*D['prop_measurements'],*D['prop_art']],terminal_i=terminal_i)
                a('state_join',STATE_JOIN,[source_id,reading_id,p,s,m,c,ledger,compile_id,world,wd,ap,at,vis,ar,spec,air,ac,pp,*rigs])
    if 'state_join' not in local:hold(scene,'complete ordinary current actor/world/AIR and independent prop proofs required before state admission')
    return local
