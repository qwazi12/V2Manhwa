"""Independent current source/native world join, no media or visual approval.

Legacy diagnostic continuity packets cannot serve as approved inputs. This
replays complete current source event, actor presence, camera geometry, AIR,
and prop scope; numerical uncertainty is never waived. Precisely identified
condition/perception/force questions remain separately required downstream.
"""
from pathlib import Path
from studio import role_output as RO
from world import approved_continuity_compile as AC,approved_world_compile as AW,continuity_record as CR,source_state_effects as SSE,native_continuity_proof as NC,visibility_worker as VIS,actor_state as ACT,prop_production as PP,air_model_qualification as AQ,state_gate as WG
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from manifest import Manifest
KIND='approved-native-state-join';RULES=KIND+'-3';PATH=KIND+'.json';WORKER='world/approved_native_state_join.py'
ROLES={'source':'story-source','reading':'story-reading','plan':'plan-2','stage':'stage','motion':'motion','camera':'camera','ledger':'approved-source-continuity','continuity':AC.KIND,'world':'world-compile','directives':'world-directives','actor-plan':'actor-state-plan','actor-tracks':'actor-state-tracks','visibility':'actor-visibility','air-roster':'air-roster','air-spec':'air-spec','air-tracks':'air-tracks','air-calibration':AQ.KIND,'prop-proof':PP.KIND}
need=PC.need;wait=PC.wait
def declaration(i,scoped=False):
    need(PC.AD.ident(i),'exact approved state join output id');return dict(id=i,kind=KIND,path=RO.scoped(i,PATH) if scoped else PATH)
def h(x):return W.sha(W.canon(x))
def numeric(source,reading,plan,stage,motion,camera,ledger,actor_plan,actor_tracks,visibility,air_roster,air_spec,air_tracks,rigs):
    """Pure independent readback; no claim of enrolled source or visual authority."""
    need(PC.same(VIS.derive(motion,camera,rigs),visibility),'independent native camera/actor geometry differs')
    a=NC.scope(plan,motion,ledger,actor_tracks,visibility)
    rows=ACT.check(motion,actor_plan,actor_tracks,visibility)
    need(any(q['rule']=='ACT-00' and q['verdict']=='PASS' for q in rows) and not any(q['verdict']=='FAIL' for q in rows),'actual native actor lifecycle contradiction')
    # Reuse finite source/native coverage and force/material semantics; no
    # diagnostic SSE artifact is selected, trusted, or silently promoted.
    obligations=SSE.compile_obligations(source,plan,reading)
    need(obligations['source_reading_bound'],'exact independent source interpretation missing')
    f=SSE.native_check(source,plan,obligations,stage,motion,actor_plan,actor_tracks,air_roster,air_spec,air_tracks,V=visibility)
    need(len(f)==len(obligations['obligations']) and {q['id'] for q in f}=={q['id'] for q in obligations['obligations']},'missing exact native source obligation coverage')
    need(not any(q['status']=='FAIL' for q in f),'source/native state contradiction '+str([q for q in f if q['status']=='FAIL'][:3]))
    # No implicit generic waiver. Known explicit nonnumeric semantics are
    # carried to the separate physical/visual review queue; all other HOLDs
    # block this numerical join (including missing state implementation).
    separate=[]
    missing=[]
    allowed={
        'native state is metadata; geometric source posture observation required',
        'source seated posture matches declared native seat contact roster; independent geometry/source calibration still required',
        'actual force/load and surface contact not independently proved',
        'shared-grip load/role unproved',
    }
    by={q['id']:q for q in obligations['obligations']}
    for q in f:
        if q['status']=='PASS':continue
        need(q['status']=='HOLD','unknown source/native state result')
        key=q['id'];row=dict(finding=q,source_obligation=by[key],approved=False)
        if q['native_scope'] is not None and q['detail'] in allowed and not by[key].get('compiler_hold'):separate.append(row)
        else:missing.append(row)
    act=AC.numeric_review_scope({'world':{'tracks':{'actor_findings':rows}}})
    missing.extend(dict(actor_numeric_finding=q,approved=False) for q in act['numeric_coverage_holds'])
    return dict(actors=a,source_obligations_sha256=h(obligations),source_obligation_findings=f,numeric_holds=missing,separate_source_physical_visual_review=separate,actor_separate_review=act['separate_physical_semantic_visual_review'],physical_verified=False,visual_verified=False,production_release=False)
def derive(m,root,project,s,g):
    from gateset import Ctx
    from world import source_proof as SP
    SP.require_local_scope(m,project,[*s,*g]);live,c,rec=CW.selected_tree(m,root,project,s,g)
    ids=[i for i in s if rec[i][1]['kind']!='code'];r=CR.roles(live,[i for i in ids if rec[i][1]['kind']!='skeleton'],ROLES)
    rigs=[i for i in ids if rec[i][1]['kind']=='skeleton']
    need(rigs and len(ids)==len(set(ids)) and all(rec[i][1]['kind']=='code' for i in g) and all(a.get('draft') is False for _,a in rec.values()),'exact non-draft selected current world join and implementation-only guards')
    wait(live.source_ok(),'current exact source permission required');PC.approved(c,live,[*s,*g])
    def d(k):return WG.read(rec[r[k]][0])
    def direct(k,*wanted):
        p={q['id'] for q in rec[r[k]][1]['parents']};need({r[k] for k in wanted}<=p,'missing exact selected current '+k+' ancestry')
        need(all(rec[i][1]['kind'] not in ROLES.values() or i in r.values() for i in p),'foreign current direct role in '+k)
    direkt={'plan':('source','reading'),'stage':('plan',),'motion':('plan','stage'),'camera':('plan','stage','motion'),'ledger':('plan',),'continuity':('plan','stage','motion','ledger'),'directives':('plan','stage','motion'),'world':('plan','stage','motion','directives'),'actor-plan':('plan','stage','motion','directives'),'actor-tracks':('plan','stage','motion','actor-plan','visibility'),'visibility':('motion','camera'),'air-roster':('plan','stage','motion','directives'),'air-spec':('plan','stage','motion','directives','air-roster'),'air-tracks':('motion','stage','air-roster','air-spec','air-calibration'),'prop-proof':('plan','stage','motion','camera','actor-plan','actor-tracks','visibility','air-roster','air-spec','air-tracks','directives')}
    local=SP.local_plan_record(rec,r['plan'])
    projection=None
    if local:
        source,reading,projection=SP.continuity_projection(c,live,rec,r['plan'],r['source'],r['reading'])
        del direkt['plan']
    else:
        source,reading=d('source'),d('reading')
    for k,v in direkt.items():direct(k,*v)
    # Exact approved ACC guard is separately selected here; cannot be replaced
    # by a same-shaped old world directive or diagnostic continuity record.
    need(r['continuity'] in PC.guarded(rec[r['directives']][1]),'current directives lack exact approved continuity guard')
    def w(k):return Ctx(root,project,rec[r[k]][0],m=live,id=r[k])
    f=AC.gate(w('continuity'));wait(f and all(q['verdict']=='PASS' for q in f),'independent approved continuity replay not clear')
    for k in ('world','actor-plan','air-roster','air-spec'):
        child=w(k);AW.approved_replay(child,live,PC.exact(live,child,r[k]),rec[r[k]][1],rec[r[k]][0])
    child=w('air-tracks');AQ.qualified_track(child,live,PC.exact(live,child,r['air-tracks']),rec[r['air-tracks']][1],rec[r['air-tracks']][0])
    f=PP.gate(w('prop-proof'));wait(f and any(q['verdict']=='PASS' for q in f) and all(q['verdict'] in ('PASS','NOT APPLICABLE') for q in f),'independent approved prop physical proof not clear')
    for k in ('motion','camera'):
        need(d('prop-proof')['roles'][k]==PC.pin(rec[r[k]][1]),'foreign approved prop proof '+k)
    # Actual current independent actor review cannot be satisfied by a
    # generic owner-as-reviewer resolution or a copied source scope.
    from world import actor_review_handoff as AH
    try:AH.reviewed(live,r['actor-tracks'])
    except ValueError as e:wait(False,'independent actor-art review unresolved: '+str(e))
    visrig={q['id'] for q in rec[r['visibility']][1]['parents'] if rec[q['id']][1]['kind']=='skeleton'}
    need(visrig==set(rigs),'visibility does not select exact same rig identities')
    rb={rec[i][1]['sha256']:Path(rec[i][0]).read_bytes() for i in rigs};need(len(rb)==len(rigs),'duplicate exact rig bytes')
    z=numeric(source,reading,*(d(k) for k in ('plan','stage','motion','camera','ledger','actor-plan','actor-tracks','visibility','air-roster','air-spec','air-tracks')),rb)
    after=CW.snapshot_same(live,c,rec,s,g);need(after.d['source']==live.d['source'],'source authorization changed during native state join')
    return dict(format=RULES,roles={k:PC.pin(rec[i][1]) for k,i in r.items()},rigs=sorted([PC.pin(rec[i][1]) for i in rigs],key=lambda x:x['id']),current_source_event=live.d['source']['event'],native=z,**({'source_projection':projection} if projection is not None else {}),authority='CURRENT_SOURCE_NATIVE_NUMERICAL_JOIN_ONLY',physical_verified=False,visual_verified=False,production_release=False)
def declared_scope(project,i,selected,artifacts):
    hits=[x for x in project.get('stages',[]) if i in [o['id'] for o in x.get('makes',[])]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and hits[0].get('run')==['{py}',WORKER,KIND] and len(hits[0]['makes'])==1 and RO.matches(hits[0]['makes'][0],declaration(i)),'exact current native state join producer required')
    need(set(hits[0].get('inputs',[]))=={j for j in selected if artifacts[j]['kind']!='code'} and not hits[0].get('guard_inputs'),'foreign native state join declared selected role scope')
    return hits[0]
def gate(c):
    def row(v,o):
        a=c.m.d['artifacts'][c.id];return [dict(rule='NATIVE-STATE-JOIN-01',verdict=v,shot='all',entity=c.id,unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(o)[:300],expected='exact current numerical world and source state continuity; required visual/force proof separate',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='approved current source, world and native geometry readback',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        from world import source_proof as SP
        SP.require_local_scope(c.m,c.project,[c.id]);m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a.get('draft') is False,'distinct non-draft numerical world join required')
        declared_scope(c.project,c.id,PC.selected(a),m.d['artifacts']);want=derive(m,c.root,c.project,PC.selected(a),PC.guarded(a));need(PC.same(want,WG.read(c.file)) and WG.snapshot(c)[1]==S,'current native world join changed')
        if want['native']['numeric_holds']:return row('NEEDS REVIEW',want['native']['numeric_holds'][:3])
        return row('PASS','exact current source/native actor, finite geometry, AIR and independent prop scope; actual visual/force review separate')
    except PC.Hold as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
def stage_metadata(m,root,project,s,g,output,declared,*,code_only=True):
    if code_only:need(output is None,'code-only declaration has no output');return dict(format=RULES,production_release=False)
    need(RO.matches(declared,declaration(declared['id'])),'exact approved numerical join declaration')
    hits=[q for q in project['stages'] if q.get('makes')==[declared] and q.get('run')==['{py}',WORKER,KIND] and not q.get('diagnostic')]
    need(len(hits)==1,'exact current non-draft world join stage')
    declared_scope(project,declared['id'],s,m.d['artifacts']);p=CW.attempt_folder(m,output);d=derive(m,root,project,s,g);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:need(W.canon(derive(m,root,project,s,g))+b'\n'==raw and f.read_bytes()==raw,'current exact join changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(format=RULES,output={**declared,'sha256':W.sha(raw)},physical_verified=False,visual_verified=False,production_release=False)

REGISTRY=[dict(id='NATIVE-STATE-JOIN-01',family='world',department='world',purpose='exact current approved source, native actor presence, camera geometry, calibrated AIR and independent prop state join; unsupported numeric state blocks',applies_to=['studio'],inputs=list(ROLES.values()),unit='artifact',tolerance='exact current source/native scope with no unresolved numerical coverage',tolerance_source='independent registered current source and native geometry/track proofs',severity='blocking',checker=WORKER+':gate',controls=['approved_native_state_join:test_two_long_quiet_actual_native_controls'],faults=['approved_native_state_join:test_two_actual_native_state_scopes','approved_native_state_join:test_wrong_camera_presence_and_source'])]
