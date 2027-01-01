"""Registered-parent adapters for native plan, metric layout and world tracks.
These are technical/diagnostic contracts; uncertain or unbuilt semantic work
never becomes an artistic PASS. No rendering or external access.
"""
import json,sys,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for d in (ROOT,ROOT/'plan',ROOT/'motion',ROOT/'world',ROOT/'gates'):
    if str(d) not in sys.path:sys.path.append(str(d))
from manifest import sha
from rendered import finding, on_record
from motion import stage as ST, layout as ML
import schema as PLAN, story
import wind_adapter as WIND
from world import plan_world as PW
RULES='native-parents-7'; LAYOUT='metric-layout-1';
class Refused(ValueError): pass
class Missing(Refused): pass

def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def one(c,fmt,optional=False):
    out=[]; A=c.m.d['artifacts']
    for p in A[c.id]['parents']:
        a=A.get(p['id']);f=c.m.file(p['id']) if a else None
        if not a or not f.is_file() or (a['version'],a['fp'],a['sha256'])!=(p['version'],p['fp'],p['sha256']) or sha(f)!=a['sha256']:raise Refused('stale or missing registered parent '+p['id'])
        try:d=json.loads(f.read_text())
        except (ValueError,UnicodeError):continue
        if isinstance(d,dict) and d.get('format')==fmt:out.append((p['id'],f,d))
    if not out and optional:return None
    if not out:raise Missing('no registered direct '+fmt+' parent')
    if len(out)!=1:raise Refused('ambiguous registered '+fmt+' parent')
    return out[0]

def row(c,rule,v,msg,*,kind='measured',entity=None,units=None):
    e=entity or c.id
    return finding(rule,v,msg,'exact canonical registered parents and typed output',entity=e,units=units if units is not None else ([e] if v=='PASS' else []),required=[e] if units is None else units,unit='artifact',kind=kind,source='registered parent replay',checker=('studio/native_gates.py',RULES),artifact=on_record(c.m,c.id,c.file),fault='input' if v=='FAIL' else '')
def wrap(c,rule,fn):
    try:return fn()
    except Missing as x:return [row(c,rule,'NEEDS REVIEW',str(x),kind='declared')]
    except (Exception,SystemExit) as x:return [row(c,rule,'FAIL',f'{type(x).__name__}: {x}')]

def chapter_plan(c,d,q):
    """A natural chapter plan remains exact source-adaptive output. A
    reviewed narration successor is not another natural-time plan: replay
    its exact original source-adaptive plan and separately its authorized
    timing document, including the immutable current chapter coverage guard.
    """
    from plan import chapter_intent as CI
    from narration import reviewed_coordinator as RC,source_review as SR
    from studio import native_chapter_coverage as NC
    from motion import worker as W
    CI.verify_plan_context(d,q)
    m=c.m;A=m.d['artifacts'];a=A[c.id]
    ids=[r['id'] for r in a['parents'] if A[r['id']]['kind']!='code']
    ts=[i for i in ids if A[i]['kind']==SR.KIND]
    if not ts:
        if one(c,'reviewed-narration-timing-1',True):raise Refused('foreign noncanonical reviewed chapter timing parent')
        return CI.verify_adapted(d,q)
    timing=one(c,'reviewed-narration-timing-1')
    if len(ts)!=1 or timing[0]!=ts[0] or a.get('draft') is not False:raise Refused('exact non-draft reviewed chapter timing role required')
    st=[s for s in c.project.get('stages',[]) if any(o.get('id')==c.id for o in s.get('makes',[]))]
    guards=[r['id'] for r in a.get('guard_parents',[])]
    if len(st)!=1 or st[0].get('diagnostic') or st[0].get('run')!=['{py}',RC.COMMAND,'reviewed-narration-plan'] or set(st[0].get('inputs',[]))!=set(ids) or set(st[0].get('guard_inputs',[]))!={i for i in guards if A[i]['kind']!='code'}:raise Refused('wrong exact reviewed chapter plan producer')
    orig=NC.original_for_timing(m,'reviewed-narration-plan',ids)
    if orig==c.id or orig not in m._upstream(c.id) or A[orig]['kind']!='plan-2' or A[orig].get('draft') is not False:raise Refused('missing current original approved chapter plan')
    raw=m.file(orig).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=A[orig]['sha256']:raise Refused('original approved chapter plan bytes changed')
    original=W.exact_json(raw,'exact original canonical chapter plan')
    CI.verify_plan_context(original,q);CI.verify_adapted(original,q)
    want=RC.document(m,'reviewed-narration-plan',ids)
    if want!=d:raise Refused('reviewed chapter plan differs from exact current narration replay')
    NC.check_retime_guard(m,c,'reviewed-narration-plan',ids,guards,want)
    return want

def plan(c):
    def go():
        d=json.loads(c.file.read_text());src=one(c,'story-source-1')[2]
        if not isinstance(d,dict) or not isinstance(d.get('source'),dict) or canonical({k:v for k,v in d['source'].items() if k!='title'})!=canonical({k:v for k,v in src.items() if k!='title'}):raise Refused('plan embedded source units differ from independently registered story source')
        # schema.check uses a canonical semantic hash rather than raw bytes.
        c._c['verified_plan_sha']=PLAN.sha(d)
        F=PLAN.check(d)
        if (d.get('reader') or {}).get('worker')!='offline-rules':
            reading=one(c,story.READING,True)
            if reading is None:F.append(row(c,'NAT-PLAN','NEEDS REVIEW','non-offline reading must be a separately registered normalized reading-1 exact parent',kind='declared'))
            else:
                C=reading[2];bad=story.check_reading(C,src)
                if bad or C.get('source_sha256')!=src.get('sha256') or canonical(story.ledger(C))!=canonical(d['reader']['events']):raise Refused('registered external reading differs from embedded plan events or source: '+'; '.join(bad)[:180])
                from plan import planner
                issues=planner.validate_source_effects(d,C)
                if issues:raise Refused('normalized independent reading/source effects differ: '+'; '.join(issues)[:180])
                chapter=one(c,'chapter-reader-package-1',True)
                if chapter:
                    from plan import chapter_intent as CI
                    from series.source_text import source_text
                    _,q=source_text(chapter[1].read_bytes(),'chapter-package')
                    if d['reader'].get('relations')!=C.get('relations'):raise Refused('chapter plan reader relations differ from actual independent reading')
                    chapter_plan(c,d,q)
                elif any(r.get('type') in ('chapter-context','chapter-credit','corroboration') for r in d['reader'].get('relations',[])):
                    raise Refused('chapter-context relations lack exact direct canonical chapter source')
                if C.get('recorded_as')!='live' or not PLAN.reviewed(d)[0]:F.append(row(c,'NAT-PLAN','NEEDS REVIEW','normalized external reading replay matches; actual live independent signature still required',kind='declared'))
        if d['reader']['worker']=='offline-rules' and any(c.m.d['artifacts'][r['id']]['kind']=='story-source' for r in c.m.d['artifacts'][c.id]['parents']):F.append(row(c,'NAT-PLAN','NEEDS REVIEW','offline grammar only; actual independent source readers required for production',kind='declared'))
        F.append(row(c,'NAT-PLAN','PASS','registered story source matches the canonical plan input'))
        return F
    return wrap(c,'NAT-PLAN',go)

def layout_data(c,L,P,p):
    if set(L)!={'format','basis','unit','units','source','plan_sha256','plan_semantic_sha256','layout'} or L.get('format')!=LAYOUT or L.get('basis')!='rh-yup-m' or L.get('unit')!='m' or L.get('units')!={'position':'m','mass':'kg','facing':'deg','lens':'mm','friction':'dimensionless','quaternion':'wxyz'}:raise Refused('metric-layout-1 basis/units/fields differ')
    if not isinstance(L.get('source'),str) or not L['source'].strip() or not isinstance(L.get('layout'),dict):raise Refused('metric layout source/record missing')
    if L['plan_sha256']!=sha(p) or L['plan_semantic_sha256']!=P.get('plan_sha256'):raise Refused('metric layout is not bound to current exact plan bytes and semantic digest')
    return L['layout']

def narrator_input(c,P,p,L):
    from motion import narrator_disposition as ND
    a=c.m.d['artifacts'][c.id];A=c.m.d['artifacts'];ids=[q['id'] for q in a['parents'] if A[q['id']]['kind']==ND.KIND]
    marker=L.get('narrator_disposition_sha256')
    if len(ids)!=(1 if marker is not None else 0):raise Refused('exact direct typed narrator disposition required iff layout binds it')
    if not ids:return None
    aid=ids[0];entry=A[aid];raw=c.m.file(aid).read_bytes()
    if not a['draft'] or not entry['draft'] or ND.sha(raw)!=marker or entry['sha256']!=marker:raise Refused('narrator disposition scope or draft/hash changed')
    ND.validate(P,raw,plan_raw=p.read_bytes())
    if ND.canon(ND.selected(c.m,[q['id'] for q in entry['parents']]))!=raw:raise Refused('narrator disposition lacks exact current independently signed source/body review')
    return raw

def layout(c):
    from studio import chapter_scene_ordinary as Q
    if Q.applies(c,Q.LAYOUT):return Q.gate(c)
    from motion import scene_ordinary_geometry as SOG
    if SOG.applies(c,SOG.LAYOUT):return SOG.gate(c)
    # Source-local plan must not reach generic authored/diagnostic adoption.
    if c.m.d['artifacts'][c.id].get('draft') is False and any(q['kind']=='plan-2' and any(c.m.d['artifacts'][x['id']]['kind'] in (SOG.RT.PLAN,Q.RT.PLAN) for x in q['parents']) for q in (c.m.d['artifacts'][x['id']] for x in c.m.d['artifacts'][c.id]['parents'])):
        return [row(c,'NAT-LAYOUT','FAIL','approved local source plan requires exact corresponding local ordinary geometry producer')]
    def go():
        _,p,P=one(c,'plan-2');d=json.loads(c.file.read_text());L=layout_data(c,d,P,p);speech=narrator_input(c,P,p,L)
        from motion import layout_approved as AAG
        parents=[c.m.d['artifacts'][q['id']] for q in c.m.d['artifacts'][c.id]['parents']]
        if any(a['kind']==AAG.CONSTRAINT for a in parents):
            AAG.layout_context(c)
            return [row(c,'NAT-LAYOUT','PASS','exact current approved adaptive source/metric constraints and independently regenerated layout')]
        if not c.m.d['artifacts'][c.id]['draft'] and 'adaptive-layout-author-1' in d['source']:
            raise Refused('non-draft adaptive layout requires exact approved adaptive constraints, not diagnostic or generic source')
        contract=one(c,ML.CONTRACT,True)
        if contract:
            _,_,C=contract; by={}; A=c.m.d['artifacts']
            for r in A[c.id]['parents']:
                a=A[r['id']]
                if a['kind']=='skeleton':
                    if a['sha256'] in by:raise Refused('ambiguous skeleton parents with identical bytes')
                    raw=c.m.file(r['id']).read_bytes()
                    if hashlib.sha256(raw).hexdigest()!=a['sha256']:raise Refused('registered skeleton bytes changed')
                    by[a['sha256']]=raw
            rigs={}
            for k,v in C.get('actors',{}).items():
                key=v['skeleton'];h=v['skeleton_sha256']
                if h not in by:raise Missing('missing typed registered skeleton '+key)
                if key in rigs and rigs[key]!=by[h]:raise Refused('one skeleton name maps to two byte identities')
                rigs[key]=by[h]
            if set(by)!={v['skeleton_sha256'] for v in C['actors'].values()}:raise Refused('unrelated skeleton parents')
            exact=ML.generate(p.read_bytes(),C,rigs,narrator_disposition=speech)
            if canonical(d)!=canonical(exact):raise Refused('metric-layout differs from exact generated registered plan/regions/rig replay')
            return [row(c,'NAT-LAYOUT','PASS','metric-layout exactly rederived from registered plan, region contract and skeleton bytes')]
        if ML.VERSION in d['source'] or 'contract_sha256=' in d['source']:raise Missing('generated layout has no registered metric scene constraint contract')
        return [row(c,'NAT-LAYOUT','PASS','authored metric layout envelope and exact registered plan identity agree; independent review still required')]
    return wrap(c,'NAT-LAYOUT',go)

def stage(c):
    from studio import chapter_scene_ordinary as Q
    if Q.applies(c,Q.STAGE):return Q.gate(c)
    from motion import scene_ordinary_geometry as SOG
    if SOG.applies(c,SOG.STAGE):return SOG.gate(c)
    # Source-local plan must not reach generic authored/diagnostic adoption.
    if c.m.d['artifacts'][c.id].get('draft') is False and any(q['kind']=='plan-2' and any(c.m.d['artifacts'][x['id']]['kind'] in (SOG.RT.PLAN,Q.RT.PLAN) for x in q['parents']) for q in (c.m.d['artifacts'][x['id']] for x in c.m.d['artifacts'][c.id]['parents'])):
        return [row(c,'NAT-STAGE','FAIL','approved local source plan requires exact corresponding local ordinary geometry producer')]
    def go():
        from motion import approved_native as AN
        if AN.is_adaptive(c):
            AN.rederive(c,AN.STAGE)
            return [row(c,'NAT-STAGE','PASS','exact reviewed source placement declarations preserved and native phases independently rederived; no added/default unknown')]
        pi,p,P=one(c,'plan-2');li,l,L=one(c,LAYOUT);d=json.loads(c.file.read_text());layout=layout_data(c,L,P,p);speech=narrator_input(c,P,p,layout)
        from motion import native_turn_record as NTR
        ex=NTR.stage_from_context(c,pi,li) if any(c.m.d['artifacts'][q['id']]['kind']==NTR.AUTHOR for q in c.m.d['artifacts'][c.id]['parents']) else None
        if ex is not None and speech is not None:raise Refused('combined native turn/narrator author not independently proved')
        if ex is None:ex=ST.from_plan(P,layout,narrator_disposition=speech)
        if canonical(d)!=canonical(ex):raise Refused('stage is not exact deterministic re-derivation of plan/layout')
        from motion import actions as AC
        probs=ST.problems(d,AC.VERBS if 'native_loaded_turn' in d or any(r.get('verb')=='elevated_step' for r in d.get('requests',[])) else tuple(ST.VERB.values())); F=[]
        if probs:F += [row(c,'NAT-STAGE','NEEDS REVIEW' if s.startswith('unresolved:') else 'FAIL',s,kind='declared' if s.startswith('unresolved:') else 'measured') for s in probs]
        else:F.append(row(c,'NAT-STAGE','PASS','stage replay and native geometry checks match the registered source'))
        if c.m.d['artifacts'][pi]['kind']!='plan-2' or c.m.d['artifacts'][li]['kind']!='metric-layout':F.append(row(c,'NAT-STAGE','NEEDS REVIEW','stage must use typed plan-2 and metric-layout, not raw stand-ins',kind='declared'))
        if d.get('declared'):F.append(row(c,'NAT-STAGE','NEEDS REVIEW','layout/motion has declared staging choices: independent review required',kind='proxy'))
        if any(q.get('field','').endswith('.weather_obligation') for q in d.get('declared',[])):F.append(row(c,'NAT-STAGE','NEEDS REVIEW','native cast geometry only: exact source weather physical execution remains unproved',kind='declared'))
        return F
    return wrap(c,'NAT-STAGE',go)

def world_compile(c):
    """Independently rederive all world compiler products from registered inputs.
    Compiler remains diagnostic until signed material/directive authority is
    implemented. Exact technical replay does not clear that missing proof.
    """
    if c.m.d['artifacts'][c.id].get('draft') is False:
        from world import source_proof as SP,approved_world_compile as AWC
        from finish import production_cels as PC
        try:
            m,rec,a,p=SP.assert_live(c)
            proof=AWC.approved_replay(c,m,rec,a,p);SP.unchanged(c,m,rec)
            f=row(c,'NAT-WORLD-COMPILE','PASS','exact current independent source-approved actual numeric world replay; physical material and visual evidence remain separately required');f['evidence']['downstream_review']=proof['numeric_review'];return [f]
        except (PC.Hold,SP.Hold) as e:return [row(c,'NAT-WORLD-COMPILE','NEEDS REVIEW',str(e),kind='declared')]
        except (Exception,SystemExit) as e:return [row(c,'NAT-WORLD-COMPILE','FAIL',str(e))]
    def go():
        selected={k:one(c,fmt,optional=(k=='motion')) for k,fmt in [('plan','plan-2'),('stage','stage-1'),('directives',PW.FORMAT),('motion','motion-3')]}
        raw={k:v[1].read_bytes() for k,v in selected.items() if v};pins={k:PW.raw_sha(b) for k,b in raw.items()}
        kinds={k:c.m.d['artifacts'][v[0]]['kind'] for k,v in selected.items() if v}
        if kinds['plan']!='plan-2' or kinds['stage']!='stage' or kinds['directives'] not in ('world-directives','data') or kinds.get('motion','motion')!='motion':raise Refused('wrong registered world compiler parent types')
        out=PW.compile_world(raw['plan'],raw['stage'],raw['directives'],pins,motion_bytes=raw.get('motion'),diagnostic=True)
        kind=c.m.d['artifacts'][c.id]['kind']
        if kind=='air-spec':
            ri,rp,_=one(c,'air-roster-1')
            if c.m.d['artifacts'][ri]['kind']!='air-roster' or rp.read_bytes()!=PW.canon(out['air_roster'])+b'\n':raise Refused('air spec lacks exact independently registered roster replay')
            a=c.m.d['artifacts'][ri];out['registered_roster']=dict(id=ri,sha256=a['sha256'],version=a['version'],fingerprint=a['fp'])
        outputs=PW.serialized_outputs(out,kind);key=kind+'.json'
        if c.file.read_bytes()!=outputs[key]:raise Refused('world compiler output differs from exact registered independent replay')
        F=[row(c,'NAT-WORLD-COMPILE','PASS','exact diagnostic '+kind+' lane rederived from current plan, stage, directives and motion if supplied; no approval of sibling world lanes')]
        for conflict in out.get('native_prop_owner_conflicts',[]):
            q=row(c,'NAT-WORLD-COMPILE','FAIL',f"native grip/support state contradicts sealed source: {conflict}",entity=conflict['prop'])
            q.update(unit='sample',units=[],missing_units=[[conflict['i'][0],conflict['i'][1]+1]],native_scope=conflict['i']);F.append(q)
        F.append(row(c,'NAT-WORLD-COMPILE','NEEDS REVIEW','diagnostic compiler only: independently source-approved directives/material inventory not on record',kind='declared'))
        return F
    return wrap(c,'NAT-WORLD-COMPILE',go)

def _diagnostic(c,rule,fn):
    def go():
        d=json.loads(c.file.read_text());E=fn(d)
        F=[]
        # Preserve actual module findings, but its diagnostic summary does not
        # establish every film obligation's units. Never invent measured units.
        for e in E:
            f=dict(e);f.setdefault('shot','all');f.setdefault('frames',None)
            f['evidence']=dict(kind='proxy',source='diagnostic model replay',checker='studio/native_gates.py',checker_version=RULES);f.setdefault('unit','sample');f['units']=[];F.append(f)
        F.append(row(c,rule,'NEEDS REVIEW','diagnostic technical simulation/track is not independently validated rendered or physical production evidence',kind='declared'))
        return F
    return wrap(c,rule,go)

def wind(c):
    from world import approved_wind as AW,source_proof as SP
    if c.m.d['artifacts'][c.id].get('draft') is False and AW.field_source_present(c,c.m.d['artifacts'][c.id]):
        from finish import production_cels as PC
        try:
            SP.require_local_scope(c.m,c.project,[c.id]);m,rec,a,p=SP.assert_live(c);AW.field_replay(c,m,rec,a,p);SP.unchanged(c,m,rec)
            return [row(c,'NAT-WIND','PASS','exact current source model and native numeric AIR replay; independent physical-wind review remains required')]
        except (PC.Hold,SP.Hold) as e:return [row(c,'NAT-WIND','NEEDS REVIEW',str(e),kind='declared')]
        except (Exception,SystemExit) as e:return [row(c,'NAT-WIND','FAIL',str(e))]
    def run(d):
        M=one(c,'motion-3')[2];_,p,_=one(c,'wind-1');pin=one(c,'wind-adapter-pin-1')[2];contract=one(c,WIND.CONTRACT)[2]
        return WIND.check(M,p.read_bytes(),pin['pin'],contract,d)
    return _diagnostic(c,'NAT-WIND',run)

# These are studio-record safeguards. They do not claim to cover every actor,
# action or film frame merely because the input contract was verified.
def _rule(id,purpose,fn,unit,controls,faults):
    return dict(id=id,family='record',purpose=purpose,applies_to=['studio'],inputs=['manifest.json','registered typed parents'],unit=unit,tolerance='exact',tolerance_source='canonical input/output replay',department='production-record',severity='block',controls=controls,faults=faults,checker=f'studio/native_gates.py:{fn}')
_TEST='f_routes:test_native_plan_layout_stage_real_registered_parent_replay'
REGISTRY=[_rule('NAT-PLAN','exact registered story source and independent reading boundary','plan','artifacts',[_TEST],[_TEST]),_rule('NAT-LAYOUT','explicit metric-layout contract and registered plan hashes; generated region replay','layout','artifacts',[_TEST,'f_routes:test_generated_metric_layout_exact_registered_replay'],[_TEST,'f_routes:test_generated_metric_layout_exact_registered_replay']),_rule('NAT-STAGE','exact rederived native stage from typed plan and layout','stage','artifacts',[_TEST,'adaptive_supported_surfaces:test_registered_independent_source_review_then_stage','grounded_jump_authority:test_two_current_source_calibration_review_and_stage'],[_TEST,'adaptive_supported_surfaces:test_foreign_support_wrong_destination_and_manual_coordinates_refused','grounded_jump_authority:test_missing_wrong_stale_and_synthetic_scope_refused']),_rule('NAT-WIND','diagnostic wind replay, no production physical or visual approval','wind','artifacts',['f_routes:test_actual_wind_route_stays_diagnostic'],['f_routes:test_actual_wind_route_stays_diagnostic'])]

REGISTRY.append(_rule('NAT-WORLD-COMPILE','exact registered world compiler replay with nonwaivable independent source/material hold','world_compile','artifacts',['f_routes:test_world_compiler_registered_replay','f6_plan_world:test_source_fixed_support_bridge_and_release_fault','approved_world_compile:test_actual_two_numeric_worlds'],['f_routes:test_world_compiler_registered_replay','f6_plan_world:test_source_fixed_support_bridge_and_release_fault','approved_world_compile:test_wrong_declared_scope_before_source_approval']))
