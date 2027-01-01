"""Register exact independent state/air obligations before judging native tracks.

The track kernels measure a limited model. This gate binds their input producer
and output to live manifest versions and independent source/scene inventories.
It is not evidence that a painted person or cloth actually looks right.
"""
from pathlib import Path
import hashlib,json,math,sys
ROOT=Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from world import actor_state as ACT, motion3_air as AIR
from grey3d.motion3_clock import MotionClock, exact_index, rational
VERSION=RULES='world-record-12'
ACT_KIND='actor-state-tracks'; AIR_KIND='air-tracks'
ACT_RULE_IDS=frozenset(('ACT-00','ACT-02','ACT-03','ACT-04','ACT-05','ACT-06','ACT-PROP','ACT-VIS'))
AIR_RULE_IDS=frozenset(('AIR3-00','AIR3-01','AIR3-03','AIR3-04','AIR3-05','AIR3-06'))
class Refused(ValueError):pass
def need(ok,why):
    if not ok:raise Refused(why)
def canonical(o):return json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def no_dupes(pairs):
    d={}
    for k,v in pairs:
        need(k not in d,'duplicate JSON field '+k); d[k]=v
    return d
def read(p):
    return json.loads(Path(p).read_text(),object_pairs_hook=no_dupes,parse_constant=lambda s:(_ for _ in ()).throw(Refused('nonfinite JSON '+s)))
def rows(o,k):
    L=o.get(k)
    need(isinstance(L,list) and all(isinstance(x,dict) and isinstance(x.get('id'),str) and x['id'].strip() for x in L),k+' must name every entity')
    ids=[x['id'] for x in L]; need(len(ids)==len(set(ids)),k+' has duplicate entity')
    return {x['id']:x for x in L}
def snapshot(c):
    """Check exact live identity/bytes across all ancestors, not current path aliases."""
    from manifest import Manifest,record_fingerprint,dependency_refs
    need(c.m is not None and c.id,'missing studio manifest context')
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust); seen={};active=set()
    def walk(i):
        need(i not in active,'manifest ancestry cycle')
        if i in seen:return
        a=m.d['artifacts'].get(i); need(isinstance(a,dict),'unregistered '+str(i))
        p=m.file(i); need(p.is_file() and not p.is_symlink(),'missing or symbolic registered file '+i)
        need(sha(p)==a['sha256'],'registered bytes changed '+i)
        need(record_fingerprint(a)==a['fp'],'registered identity changed '+i)
        seen[i]=(a,str(p.resolve()));active.add(i)
        for r in dependency_refs(a):
            walk(r['id']); b=seen[r['id']][0]
            need((r.get('version'),r.get('fp'),r.get('sha256'))==(b['version'],b['fp'],b['sha256']),'stale parent '+r['id'])
        active.remove(i)
    walk(c.id)
    need(Path(seen[c.id][1])==Path(c.file).resolve(),'registered track is not the judged file')
    return m,seen
def one(m,seen,a,kinds,fmt,optional=False):
    I=[r['id'] for r in a['parents'] if seen[r['id']][0]['kind'] in kinds]
    if optional and not I:return None
    need(len(I)==1,'exact one direct '+ '/'.join(kinds)+' expected; got '+str(len(I)))
    d=read(seen[I[0]][1]);need(isinstance(d,dict) and d.get('format')==fmt,'wrong format for '+I[0])
    return I[0],d
def exact_scope(a,clock):
    need(a.get('shot') in (None,'all') and a.get('frames') in (None,[0,clock.terminal_i]),'track artifact scope not full native samples')
def record(c,rule,v,who,why,units=(),kind='measured',unit='sample',**k):
    a=c.m.d['artifacts'].get(c.id,{}) if c.m else {}
    return dict(rule=rule,verdict=v,entity=str(who),shot=a.get('shot') or 'all',unit=unit,units=list(units) if v=='PASS' else [],
        missing_units=[] if v=='PASS' else list(units),observed=str(why),expected='native track data follows independent registered inputs',
        evidence=dict(kind=kind,source='current manifest parents and native track checks',checker='world/state_gate.py',checker_version=VERSION,artifact=c.id,version=a.get('version'),fingerprint=a.get('fp'),sha256=a.get('sha256')),**k)
def lines(c,L,clock,expected):
    F=[]
    for x in L:
        need(x['rule'] in expected,'unregistered native kernel rule '+str(x['rule']))
        i=x.get('i'); v=x['verdict']
        # Contract unit intervals are half-open. A reported single tick covers
        # one sample. No scope reported by the kernel means no measured scope.
        if type(i) is int: scope=[[clock.sample_i(i),clock.sample_i(i)+1]]
        elif isinstance(i,list) and len(i)==2: scope=[[clock.sample_i(i[0]),clock.sample_i(i[1])+1]]
        else: scope=[]
        if v=='PASS' and not scope:
            v='NEEDS REVIEW'
        extra={}
        if scope and x['rule'] in ACT_RULE_IDS:extra['native_range_encoding']='half-open'
        if x['rule']=='ACT-03' and 'reaction_scope' in x:extra['reaction_scope']=x['reaction_scope']
        F.append(record(c,x['rule'],v,x['entity'],x['observed'],scope or [c.id],kind='measured' if scope else 'declared',unit='sample' if scope else 'item',**extra))
    need(bool(F),'kernel returned no evidence')
    return F
def source_actor_presence(m,S,artifact,story_id,story,stage,M,P,clock):
    """Independently replay exact source clock, never assign existence by view.

    A complete plan-2 carries the independently replayable symbolic state.
    When a selected continuity ledger is supplied, it must be the exact
    current plan's ledger too; a matching producer ledger is not enough.
    Legacy roster-only diagnostics lack this source proof.
    """
    from plan import continuity_obligations as CO,schema as X
    from world import continuity_record as CR
    upstream=m._upstream(artifact)
    ledgers=[(i,a,p) for i,(a,p) in S.items() if i in upstream and a['kind'] in (CR.LEDGER,CR.APPROVED_LEDGER,CR.SOURCE_REQUIREMENTS)]
    if not any(k in story for k in ('plan_sha256','source','timing','presence','opening')):
        need(not ledgers and S[artifact][0]['draft'],'source presence ledger/production track lacks exact sealed source plan')
        return False
    L=CO.derive(story)
    for i,a,p in ledgers:
        need(story_id in {r['id'] for r in a['parents']},'foreign selected actor source-continuity ledger '+i)
        d=read(p)
        if a['kind']==CR.SOURCE_REQUIREMENTS:
            from finish import production_cels as PC
            need(d==dict(format=CR.SOURCE_RULES,plan=PC.pin(S[story_id][0]),obligations=L,authority='SOURCE_WORLD_OBLIGATIONS_ONLY',production_release=False),'foreign/resealed selected source requirements '+i)
        else:
            need(CO.canon(d)==CO.canon(L),'selected actor source-continuity ledger differs from exact source plan '+i)
    per=exact_index(clock.hz/rational(story['timing']['hz'],'source hz',positive=True),'native ticks per source frame')
    need(per>0 and L['frames']*per==clock.terminal_i,'source/native actor presence clock mismatch')
    need(MotionClock(stage['hz'],stage['samples_n'])==clock and stage['source']['plan_sha256']==story['plan_sha256'] and M['parents']['stage']==ACT.digest(stage),'source actor presence stage or motion differs from current plan/clock')
    need([(q['id'],q['i']) for q in stage['shots']]==[(q['id'],[f*per for f in q['f']]) for q in story['shots']],'source actor presence shot clock differs')
    clock.require_ticks(M['samples'])
    cast=ACT.ids(P['cast'],'actor plan cast')
    need(set(cast)==set(L['actors'])==set(M['presence']),'source actor presence identity roster differs')
    terminal=X.View(story).state_at(L['frames'])['people']
    for who,intervals in L['actors'].items():
        expected=[];cursor=0
        for r in intervals:
            lo,hi=[x*per for x in r['f']]
            need(lo==cursor and lo<hi<=clock.terminal_i and type(r['present']) is bool,'malformed actor source partition '+who)
            expected.extend([r['present']]*(hi-lo));cursor=hi
        need(cursor==clock.terminal_i and type(terminal[who]['present']) is bool,'source actor terminal presence missing '+who)
        expected.append(terminal[who]['present'])
        authored=ACT.partition(clock,cast[who]['lifecycle'],who+' source-bound actor lifecycle')
        actual=ACT.partition(clock,M['presence'][who],who+' source-bound motion presence')
        for k,want in enumerate(expected):
            need(type(authored[k]['present']) is bool and authored[k]['present']==want and actual[k]['state']==('present' if want else 'absent') and (who in M['samples'][k]['actors'])==want,'source actor presence contradiction '+who+' native tick '+str(k))
    from world import source_actor_state_scope as SA
    semantic=SA.verify(story,L,stage,M,P,clock)
    need(semantic or S[artifact][0]['draft'],'current production actor-state lacks exact source/stage/native semantic scope')
    return True

def actors(c):
    try:
        m,S=snapshot(c);a=S[c.id][0];need(a['kind']==ACT_KIND,'wrong track kind')
        motion_id,M=one(m,S,a,('motion',),'motion-3')
        plan_id,P=one(m,S,a,('actor-state-plan',),ACT.INPUT)
        story_id,story=one(m,S,a,('plan-2','story-plan','plan'),'plan-2')
        stage_id,stage=one(m,S,a,('stage','motion-stage'),'stage-1')
        vis=one(m,S,a,('actor-visibility',),ACT.VIS,True)
        if vis:
            import gateset as GS,policy as PL
            vi=vis[0];v=S[vi][0];rv=PL.POLICY['gates'].get('actor-visibility',{}).get('visibility')
            live=GS.witness_rows(m,vi,v['version'],v['fp'],'visibility',rv)
            need(bool(live) and any(x['rule']=='VIS-01' and x['verdict']=='PASS' for x in live) and not any(x['verdict']=='FAIL' for x in live),'visibility witness is not current independently rederived numeric geometry')

        # The independent upstream story and spatial plan decide the cast and
        # props. A producer cannot remove a person from both its data+ledger.
        source_people=set(rows(story,'characters'));source_props=set(rows(story,'props'))
        need(source_people==set(rows(P,'cast'))==set(rows(stage,'people')),'cast differs from independent story or stage')
        need(source_props==set(rows(P,'props'))==set(rows(stage,'things')),'props differ from independent story or stage')
        need(set(P.get('world_object_ids') or [])==set(rows(stage,'objects')),'world objects differ from metric stage')
        need(P.get('cuts')==[x['i'][0] for x in stage.get('shots',[])],'cuts differ from metric stage camera clock')
        need(story_id in m._upstream(plan_id) and stage_id in m._upstream(plan_id),'actor-state plan lacks story/stage lineage')
        need(stage_id in m._upstream(motion_id),'movement lacks exact stage lineage')
        clock=MotionClock(M['hz'],M['samples_n']);exact_scope(a,clock)
        bound=source_actor_presence(m,S,c.id,story_id,story,stage,M,P,clock)
        F=lines(c,ACT.check(M,P,read(c.file),vis[1] if vis else None),clock,ACT_RULE_IDS)
        if not any(f['verdict']=='FAIL' for f in F) and any(f['rule']=='ACT-00' and f['verdict']=='PASS' for f in F):
            n=clock.samples_n
            for e in sorted(source_people|source_props|set(P['world_object_ids'])):
                if e in source_people and not bound:
                    F.append(record(c,'WREC-ACT','NEEDS REVIEW',e,'legacy roster-only diagnostic lacks exact source presence clock',[[0,n]],kind='proxy',native_range_encoding='half-open'))
                else:
                    why=('independent source presence and known actor action/consciousness/actor-target state every native tick including terminal; exact state track bound' if 'requests' in stage and 'state' in M else 'legacy diagnostic independent source presence every native tick including terminal; state semantics not asserted') if e in source_people else 'independent story/stage roster and complete native state track bound'
                    F.append(record(c,'WREC-ACT','PASS',e,why,[[0,n]],native_range_encoding='half-open'))
            F.append(record(c,'WREC-ACTV','NEEDS REVIEW',c.id,'current bound actor state and geometry require independent story/performance review; approving this stage does not approve finished image pixels',[[0,n]],kind='proxy',native_range_encoding='half-open'))
        # Duplicate pre-art judgment can move to the exact mandatory
        # same-artifact actor-art successor only after current source,
        # visibility and actor geometry scope are independently complete.
        # No other finding changes; absence of this evidence stays REVIEW.
        if bound and vis:
            from world import actor_review_handoff as AH
            try:
                offer=AH.scope_offer(c,m,S,a,motion_id,story_id,plan_id,vis[0],M,story,P,read(c.file),vis[1],F)
                F=AH.replace(F,offer)
            except (ValueError,TypeError,KeyError,AttributeError,OSError):pass
        need(snapshot(c)[1]==S,'world inputs changed while actor gate ran')
        return F
    except (Refused,ValueError,TypeError,KeyError,AttributeError,ArithmeticError,OSError) as x:
        return [record(c,'WREC-ACT','FAIL',c.id,str(x),[c.id],unit='item')]
def air(c):
    try:
        m,S=snapshot(c);a=S[c.id][0];need(a['kind']==AIR_KIND,'wrong air track kind')
        motion_id,M=one(m,S,a,('motion',),'motion-3')
        spec_id,sp=one(m,S,a,('air-spec',),AIR.INPUT)
        roster_id,ro=one(m,S,a,('air-roster',),'air-roster-1')
        stage_id,stage=one(m,S,a,('stage','motion-stage'),'stage-1')
        need(stage_id in m._upstream(roster_id),'air roster lacks exact metric stage lineage')
        need(roster_id in m._upstream(spec_id),'air spec lacks independent effect roster lineage')
        need(stage_id in m._upstream(motion_id),'movement lacks exact metric stage lineage')
        E=rows(sp,'entities');R=rows(ro,'entities');need(set(E)==set(R),'air spec omits or adds entities relative to independent roster')
        for i,r in R.items():
            need(r.get('kind')==E[i].get('kind') and r.get('mode')==E[i].get('mode') and r.get('anchor')==E[i].get('anchor'),'air entity identity/anchor differs '+i)
            AIR.text(r.get('source'),'air roster source '+i)
        clock=MotionClock(M['hz'],M['samples_n']);exact_scope(a,clock)
        F=lines(c,AIR.check(M,sp,read(c.file)),clock,AIR_RULE_IDS)
        if not any(f['verdict']=='FAIL' for f in F) and {f['entity'] for f in F if f['rule']=='AIR3-03' and f['verdict']=='PASS'}==set(R) and bool(R):
            for e in sorted(R):F.append(record(c,'WREC-AIR','PASS',e,'independent roster and native sampled material model bound',[[0,clock.samples_n]]))
            from world import air_model_qualification as AQ
            model=[x['id'] for x in a['parents'] if S[x['id']][0]['kind']==AQ.KIND]
            if model and a.get('draft') is False:
                from finish import production_cels as PC
                try:
                    d=AQ.qualified_track(c,m,PC.exact(m,c,c.id),a,c.file)
                    line=record(c,'WREC-AIRV','PASS',c.id,'exact independent documented AIR model calibration and current numerical track; no real force/material topology or visual approval',[[0,clock.samples_n]])
                    line['evidence']['model_calibration']=dict(sha256=d['calibration']['review_scope_sha256'],physical_instrument_verified=False,visual_verified=False)
                    F.append(line)
                except (PC.Hold,AQ.SP.Hold) as e:F.append(record(c,'WREC-AIRV','NEEDS REVIEW',c.id,str(e),[[0,clock.samples_n]],kind='declared'))
            else:F.append(record(c,'WREC-AIRV','NEEDS REVIEW',c.id,'current bound physical model and authored material assumptions require independent stage review; visible hair/cloth/particle pixels are judged downstream',[[0,clock.samples_n]],kind='proxy'))
        if not R:F.append(record(c,'WREC-AIR','NEEDS REVIEW',c.id,'empty independent effect roster needs explicit scope evidence; no air coverage asserted',[c.id],kind='declared',unit='item'))
        need(snapshot(c)[1]==S,'world inputs changed while air gate ran')
        return F
    except (Refused,ValueError,TypeError,KeyError,AttributeError,ArithmeticError,OSError) as x:
        return [record(c,'WREC-AIR','FAIL',c.id,str(x),[c.id],unit='item')]

# The lower-level rule IDs are retained in every live finding. Controls and
# faults are the actual kernel and on-record tests, not a claim of visual proof.
def _r(i,p,applies,control,fault,source):
    return dict(id=i,family='world',purpose=p,applies_to=applies,inputs=['motion-3','independent world plan','current registered tracks'],
                unit='sample',tolerance='exact source scope or documented physical kernel bound',tolerance_source=source,
                department='world',severity='blocking',controls=[control],faults=[fault],
                checker='world/state_gate.py:'+('actors' if i.startswith(('ACT-','WREC-ACT')) else 'air'),
                token='ACT_RULE_IDS' if i.startswith('ACT-') else 'AIR_RULE_IDS' if i.startswith('AIR3-') else i)
REGISTRY=[
    _r('WREC-ACT','bind the independent cast, props, world objects and native cuts to state tracks',['studio'],'f6_world_on_record:test_actor_control','f6_world_on_record:test_other_cast','manifest, story and metric stage'),
    _r('WREC-ACTV','withhold actor intent and appearance until independently visually inspected',['character','narrative-state'],'f6_world_on_record:test_actor_control','f6_world_on_record:test_stale_actor_track','scoped stage review; not final pixels'),
    _r('WREC-AIR','bind all secondary effects to independent world roster and sampled motion',['studio'],'f6_world_on_record:test_air_control','f6_world_on_record:test_air_missing_from_spec','manifest, roster and metric stage'),
    _r('WREC-AIRV','withhold visual and material proof of secondary motion',['wind','particles','costume','material'],'f6_world_on_record:test_air_control','f6_world_on_record:test_air_forged_track','scoped stage review; not final pixels'),
    _r('ACT-00','every existing actor and world object has a current native track',['character','prop'],'f6_actor_state:test_native_coverage_and_calm_distinct','f6_world_on_record:test_stale_actor_track','exact native kernel'),
    _r('ACT-02','conscious background characters are not frozen without observed stillness/breathing proxies',['character','physical-state'],'f6_actor_state:test_native_coverage_and_calm_distinct','f6_actor_state:test_background_missing_state_and_frozen','world/actor_state.py measured proxy'),
    _r('ACT-03','affected actors show a registered event response',['reaction'],'f6_actor_state:test_event_response_and_omission','f6_actor_state:test_event_claim_without_motion','world/actor_state.py native response proxy'),
    _r('ACT-04','no unexplained existence, root or joint jump through a cut',['character','cut'],'f6_actor_state:test_native_coverage_and_calm_distinct','f6_actor_state:test_root_cut_and_body_relative_jump','world/actor_state.py native threshold'),
    _r('ACT-05','body condition and action agree with declared story states',['physical-state','action'],'f6_actor_state:test_native_coverage_and_calm_distinct','f6_actor_state:test_death_injury_condition_causality','world/actor_state.py native conditions'),
    _r('ACT-06','co-present characters do not clone unrelated locomotion',['character'],'f6_actor_state:test_native_coverage_and_calm_distinct','f6_actor_state:test_cloned_motion_rejected','world/actor_state.py exact root-relative and inverse-rigid-frame full local pose motion'),
    _r('ACT-PROP','prop inventory, ownership and attachment stay continuous',['prop','attachment'],'f6_actor_state:test_native_coverage_and_calm_distinct','f6_actor_state:test_prop_stale_position_and_inventory','world/actor_state.py native proxy'),
    _r('ACT-VIS','offscreen presence does not erase actor state and visibility evidence remains review',['character','frame'],'f6_actor_state:test_appearance_disappearance_and_offscreen','f6_actor_state:test_explicit_leave_event_and_no_witness_review','independent visibility required'),
    _r('AIR3-00','native secondary-motion artifact complete and bound',['wind','particles'],'f6_air:test_dust_persists_lands_and_rigid_fixed','f6_air:test_bad_output_coverage_and_stale','exact artifact replay'),
    _r('AIR3-01','material, native clock and field inputs described with real bounds',['wind','material'],'f6_air:test_gust_direction_mass_shelter_settle','f6_air:test_invalid_inputs_and_missing_material_review','SI model inputs'),
    _r('AIR3-03','secondary track follows shared sampled field at every native tick',['wind','particles'],'f6_air:test_gust_direction_mass_shelter_settle','f6_air:test_bad_output_coverage_and_stale','deterministic air replay'),
    _r('AIR3-04','rigid objects are not moved by air model',['environment'],'f6_air:test_dust_persists_lands_and_rigid_fixed','f6_air:test_bad_output_coverage_and_stale','rigid model invariant'),
    _r('AIR3-05','hair/cloth tether root stays attached to actual joint and length is fixed',['costume','attachment'],'f6_air:test_moving_anchor_and_length','f6_world_on_record:test_air_forged_track','wholly numerical constraint'),
    _r('AIR3-06','settled dust has finite support or remains in flight',['particles','support'],'f6_air:test_finite_support_no_infinite_floor','f6_air:test_bad_output_coverage_and_stale','finite support model'),
]

for _row in REGISTRY:
    if _row['id']=='WREC-ACT':
        _row['controls'].append('source_actor_state_scope:test_actual_two_offcamera_source_actor_state_gate')
        _row['faults'].append('source_actor_state_scope:test_actual_two_offcamera_source_actor_state_gate')
    if _row['id']=='ACT-02':
        _row['controls'].append('f6_living_freeze:test_source_actor_nod_then_off_camera_has_distinct_native_living_idle')
        _row['faults']+=['f6_living_freeze:test_omitted_source_living_scope_actual_551_tick_freeze_blocks','f6_living_freeze:test_near_static_jitter_and_intentional_claim_do_not_bypass_native_freeze','f6_living_freeze:test_foreign_or_stale_physiology_binding_refused']

# Source-clock absence is not permission to reset medical state.
next(r for r in REGISTRY if r['id']=='ACT-05')['faults'] += ['actor_condition_continuity:test_condition_persists_or_explicit_hold','actor_condition_continuity:test_dead_cannot_reset_at_reentry']

# Exact independent source clock replays (legacy roster-only remains held).
next(r for r in REGISTRY if r['id']=='WREC-ACT')['controls'].append('actor_source_presence:test_source_presence_actual_gate')
next(r for r in REGISTRY if r['id']=='WREC-ACT')['faults'].append('actor_source_presence:test_source_presence_mutual_forgery')

# Actual source known-cardinality dual controls include off-camera retained
# individuality and constant-frame rotated copied native animation.
for _rule in REGISTRY:
    if _rule['id']=='ACT-06':
        _case='f6_population_native:test_actual_distinct_native_group_members_and_offscreen_rotated_copy'
        _rule['controls'].append(_case);_rule['faults'].append(_case)

# Exact source-clock same-world exit/return displacement lower-bound proof.
for _row in REGISTRY:
    if _row['id']=='ACT-04':
        _row['controls'].append('offscreen_transit:test_native_exact_source_absence_lower_bound')
        _row['faults']+=['offscreen_transit:test_native_exact_source_absence_lower_bound','offscreen_transit:test_live_registered_source_return_scope']

for _row in REGISTRY:
    if _row['id']=='ACT-PROP':
        _row['controls'].append('prop_rest_anchor:test_actual_two_source_cut_rest_pose');_row['faults'].append('prop_rest_anchor:test_actual_two_source_cut_rest_pose')
