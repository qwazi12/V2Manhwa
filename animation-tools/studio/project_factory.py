"""Generic project graph factory for the native data-only studio.

Input is an independently pinned project-factory-1 JSON authoring bundle.
Source story/chapter, sealed plan, independent reader evidence, metric
constraints/layout, rig/design, world and wind directives, and explicit audio
intent are separate exact byte files. Missing/unsupported inputs are HOLDS,
not an invented pose, region, timing, neutral wind, approval, or dummy stage.
No provider, art/sound generation, render, release or scene-specific Python.
All executable stages emitted here are diagnostic/draft only. The actual
runner and its gates remain the authority; production approval is NOT emitted.

The generic "adopt" command copies an exact independently pinned registered
candidate into its typed diagnostic artifact after checking actual parent
bytes and relevant schema/source bindings. It cannot bless arbitrary bytes
or rewrite authored source hashes. Unknown inputs remain blocked. Existing
workers then run the same native plan/layout/motion/camera/world/finishing
contracts used by the rest of the studio. Factory output includes explicit
downstream holds instead of a fake release/production command.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import re
import sys
ROOT=Path(__file__).resolve().parents[1]
for d in (ROOT,ROOT/'studio',ROOT/'motion'):
    if str(d) not in sys.path:sys.path.insert(0,str(d))
from motion import worker as W,layout as ML,stage as ST
from plan import schema as X,story as STORY,readings as RD,planner as PP
from character import skeleton as SK
from studio import run as RUN
from world import plan_world as PW
from grey3d.motion3_clock import MotionClock

FORMAT='project-factory-1'
HEX=re.compile('[0-9a-f]{64}\\Z');ID=re.compile('[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\\Z')
class FactoryError(ValueError):pass
def need(ok,msg):
    if not ok:raise FactoryError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(o):return W.canon(o)+b'\n'
def pin(raw,h):need(isinstance(raw,bytes) and isinstance(h,str) and HEX.fullmatch(h) and sha(raw)==h,'independent factory spec byte pin differs');return W.exact_json(raw,'factory spec')
def inside(p,r):return p==r or r in p.parents
def ref_bytes(r,home,label,*,capture=True):
    need(type(r) is dict and set(r)=={'path','sha256'},label+' exact path/hash reference required')
    p=Path(r['path']);need(p.is_absolute() and p.resolve()==p and p.is_file() and (inside(p,home) or inside(p,ROOT)),label+' source outside declared project/tool root or unsafe path')
    h,b=W.regular(str(p),label,capture=capture);need(h==r['sha256'] and HEX.fullmatch(h),label+' changed exact source bytes')
    return b

def source_text(raw,mode):
    from series.source_text import source_text as exact
    try:return exact(raw,mode)
    except (ValueError,TypeError,KeyError) as e:raise FactoryError(str(e)) from e

def validate_plan(raw,source_raw,source_mode,pair=None):
    p=W.exact_json(raw,'plan');need(p.get('format')=='plan-2' and p.get('plan_sha256')==X.sha({k:v for k,v in p.items() if k!='plan_sha256'}),'sealed plan-2 required')
    text,q=source_text(source_raw,source_mode);source=STORY.text_source(text,'typed story')
    need(bool(text.strip()) and all(p['source'].get(k)==source[k] for k in ('kind','units','sha256')),'plan source is not the exact frozen source')
    if pair is not None:
        C=RD.compare(text,pair['responses'],pair['register'],review=pair.get('review'),chapter_request=q)
        reading=C['reading'];need(p['reader'].get('events')==STORY.ledger(reading) and p['reader'].get('readers')==reading['readers'] and p['reader'].get('review')==reading.get('review') and (q is None or p['reader'].get('relations')==reading.get('relations')),'plan did not use this exact independent reader pair/review')
    elif p['reader'].get('worker')=='offline-rules':
        reading=STORY.OfflineReader().read(source);need(p['reader'].get('events')==STORY.ledger(reading),'frozen offline plan diverges from deterministic source reading')
    if q is not None:
        from plan import chapter_intent as CI
        need(pair is not None,'chapter source adaptation requires exact independent sealed reader pair')
        CI.verify_plan_context(p,q);CI.verify_adapted(p,q)
    return p

def rig(raw):
    d=W.exact_json(raw,'skeleton');errors=SK.problems(d);need(not errors,'invalid skeleton: '+'; '.join(errors[:5]));return d

from studio import typed_audio_intent as TAI
NAMES={TAI.KIND:TAI.KIND+'.json','plan-2':'plan.json','skeleton':'skeleton.json','articulation':'articulation.json','metric-constraints':'constraints.json','metric-layout':'layout.json',
       'world-directives':'world-directives.json','wind-authoring':'wind-authoring.json','audio-intent':'audio-intent.json','narration':'narration.json'}
FORMATS={'articulation':'articulation-1','metric-constraints':ML.CONTRACT,'metric-layout':W.LAYOUT,'world-directives':PW.FORMAT,
         'wind-authoring':'wind-authoring-1','audio-intent':'audio-intent-1','narration':'narration-set-1'}

def json_candidate(kind,raw):
    d=W.exact_json(raw,kind);need(isinstance(d,dict) and d.get('format')==FORMATS[kind],kind+' wrong format')
    if kind=='metric-constraints':need(d.get('basis')=='rh-yup-m' and d.get('unit')=='m','metric constraints lack exact SI basis')
    if kind=='metric-layout':need(d.get('basis')=='rh-yup-m' and d.get('unit')=='m' and d.get('units')==W.UNITS,'metric layout lacks exact SI basis')
    if kind=='audio-intent':need(d.get('narration') in ('spoken','wordless') and d.get('effects') is True and isinstance(d.get('reason'),str) and d['reason'].strip(),'explicit audio intent absent')
    if kind=='audio-intent' and 'mix_requirements' in d:
        from finish import mix_requirements as MIX
        try:need(MIX.declared(d['mix_requirements']) is not None,'explicit mix requirements cannot be null')
        except ValueError as e:raise FactoryError(str(e)) from e
    if kind=='narration':need(set(d)=={'format','text','audio','words','scope','plan'} and all(isinstance(d[k],str) and HEX.fullmatch(d[k]) for k in ('text','audio','words','scope','plan')),'exact narration parent hashes required')
    return d

def adopt(inputs,source_id,sha256,kind,output,*,bound=(),source_mode=None,story_id=None,pair_ids=(),review_id=None):
    """Existing registered snapshot; exact bytes only. No arbitrary file copy."""
    need(kind in NAMES,'unsupported typed adoption')
    path,h,E=W.snapshot(inputs)
    def get(i,expected=None):
        need(i in E,'missing exact registered input '+i);r=E[i]
        if expected is not None:need(r['sha256']==expected,'registered bytes differ from factory source pin '+i)
        need(r['draws'] is None,'unexpected raster provenance')
        a,b=W.regular(r['path'],i,capture=True);need(a==r['sha256'],'source changed in adoption');return b
    need(len({i for i,_ in bound})==len(bound),'duplicate bound source reference')
    for i,v in bound:get(i,v)
    b=get(source_id,sha256)
    if kind==TAI.KIND:b=TAI.adopt(E,source_id,b,bound,get)
    elif kind=='plan-2':
        need(story_id is not None and source_mode in ('typed-text','chapter-package'),'plan adoption needs exact source binding')
        p=None
        if pair_ids:
            need(len(pair_ids)==3,'exact two readers and their register required')
            p=dict(responses=[get(i) for i in pair_ids[:2]],register=W.exact_json(get(pair_ids[2]),'reading register'),review=W.exact_json(get(review_id),'reading review') if review_id else None)
        validate_plan(b,get(story_id),source_mode,pair=p)
    elif kind=='skeleton':
        s=rig(b)
        if not s['fixture']:
            sheets=[(i,r) for i,r in E.items() if r['kind']=='character-sheet' and r['sha256']==s['sheet']['sha256']]
            need(len(sheets)==1,'nonfixture skeleton must name exact registered character sheet')
            i,_=sheets[0];sheet=W.exact_json(get(i),'character sheet');need(sheet.get('character')==s['character'],'skeleton character identity differs from sheet')
            need(not any(x.get('verdict')=='FAIL' for x in SK.check_build(s,sheet,s['sheet']['sha256'])),'skeleton does not match exact source sheet')
    else:
        d=json_candidate(kind,b)
        if kind=='articulation':
            sheets=[r for r in E.values() if r['kind']=='character-sheet'];skels=[r for r in E.values() if r['kind']=='skeleton'];need(len(sheets)==len(skels)==1,'articulation requires exact typed sheet and rig parents')
        if kind=='narration':
            for key in ('text','audio','words','scope','plan'):
                need(sum(r['sha256']==d[key] for r in E.values())==1,'narration exact parent missing or ambiguous '+key)
    W.fresh(path,h,E);W.atomic_output(Path(output),{NAMES[kind]:b});return dict(format='factory-adoption-1',kind=kind,source=source_id,sha256=sha(b),diagnostic=True)

def create(spec_bytes,spec_sha256,home):
    s=pin(spec_bytes,spec_sha256);home=Path(home).resolve();need(home.is_dir(),'explicit project directory required')
    fields={'format','name','source','plan','derive_plan','scene_plan','scene_native_plan','chapter_scene_pipeline','chapter_scene_source_authority','scene_native_metrics','scene_native_world','scene_native_transition','typed_scene_assets','typed_scene_pipeline','typed_scene_source_authority','typed_scene_design_choices','typed_scene_design_dispatch','chapter_coverage','reader_pair','reading_review','reader_attestations','reader_roster','reader_protocol','chapter_source','source_integrity_only','population_work_orders','panel_state_work_orders','recurring_state_work_orders','prior_chapter','metric_constraints','metric_layout','adaptive_layout','skeletons','world_directives','wind_authoring','precipitation_authoring','audio_intent','narration','retime_narration','width','height','sensor_width_mm','fps'}
    from studio import provider_tool_inputs as PTI
    from studio import typed_component_requests as TCO
    from studio import typed_preview_requests as TPV, typed_wind_requests as TW
    from studio import typed_cel_requests as TCE, typed_state_requests as TST, typed_auxiliary_requests as TAX, typed_candidate_requests as TCA
    from studio import typed_layout_inputs as TLI, typed_prop_requests as TPR, typed_world_inputs as TWI
    from studio import typed_calibrated_requests as TCAL
    fields.add(TCAL.FIELD)
    fields.update({'reader_prefix',PTI.FIELD,TWI.FIELD,TLI.FIELD,TPR.FIELD,TPV.FIELD,TCO.FIELD,TW.FIELD,TCE.FIELD,TST.FIELD,TAX.FIELD,TCA.FIELD,'design_work_inputs','chapter_design_tools','typed_scene_design_profile','department_profile','preview_requests'})
    need('preview_requests' not in s or 'department_profile' in s,'preview requests require current department orders')
    need(type(s) is dict and set(s)<=fields and s.get('format')==FORMAT and isinstance(s.get('name'),str) and ID.fullmatch(s['name']),'invalid factory spec/name')
    PTI.validate_spec(s)
    TPV.validate_spec(s)
    TCE.validate_spec(s)
    TAX.validate_spec(s)
    TCA.validate_spec(s)
    TCAL.validate_spec(s,home)
    TWI.validate_spec(s)
    if TW.FIELD in s or TST.FIELD in s:
        need(s.get('typed_scene_source_authority') is True and s.get('typed_scene_pipeline') is True
             and s.get('source',{}).get('format')=='typed-text' and 'department_profile' in s
             and 'typed_scene_design_profile' in s and 'wind_authoring' not in s,
             'scoped world inputs require an original typed departmental plan')
    need(TCO.FIELD not in s or (s.get('typed_scene_source_authority') is True
         and s.get('typed_scene_pipeline') is True and s.get('source',{}).get('format')=='typed-text'
         and all(s.get(k) is not None for k in ('typed_scene_design_profile','typed_scene_design_choices',
                 'typed_scene_design_dispatch'))),'component inputs require a complete original design setup')
    TLI.check_spec(s)
    TPR.check_spec(s)
    if 'reader_prefix' in s:
        need('reader_protocol' in s and s.get('reader_pair') and s.get('reading_review')
             and s.get('reader_attestations') and s.get('typed_scene_design_profile')
             and s.get('fps')==[24,48,60] and not s.get('source_integrity_only'),
             'Complete reader protocol and original character setup required.')
    if 'reader_protocol' in s:
        from studio import reader_stage_requests as RS
        need(s.get('typed_scene_source_authority') is True and s.get('typed_scene_pipeline') is True
             and s.get('reader_roster') is not None and s.get('source',{}).get('format')=='typed-text',
             'reader protocol requires typed source authority and exact roster')
        RS.protocol_refs(s['reader_protocol'])
    need('design_work_inputs' not in s or (s.get('typed_scene_source_authority') is True
         and s.get('typed_scene_pipeline') is True and 'typed_scene_design_profile' in s),
         'design work inputs require original typed character setup')
    need('typed_scene_design_profile' not in s or s.get('typed_scene_source_authority') is True,'typed design profile requires exact original source authority route')
    fps=s.get('fps');need(type(fps) is list and bool(fps) and len(set(fps))==len(fps) and all(type(x) is int and x in (24,48,60) for x in fps),'explicit export rates required')
    holds=[];stages=[];inputs={};raws={};ids={};st_ids=set();source_paths=set()
    def hold(stage,why,author='source/production owner'):
        holds.append(dict(stage=stage,reason=why,required_from=author))
    def source_stage(label,r,kind='data',*,given=False,department='intake'):
        # Only hash the provider tool roots. Verification of their contents
        # belongs to the registered gates under the exact signed graph.
        if kind==TCAL.CA.DELIVERY:
            # Descriptor only. Never open a private delivery for data-only
            # preparation. Signed private intake still owes every byte check.
            need(given and department=='quality' and label.startswith(TCAL.PREFIX),
                 'original calibrated delivery declaration required')
            b=None
        else:
            b=ref_bytes(r,home,label,capture=not given or kind=='audio-intent')
        p=Path(r['path']);i='src:'+__import__('os').path.relpath(p,ROOT if inside(p,ROOT) else home)
        if given:
            need(kind in RUN.PL.POLICY['given'],'unregistered given source role')
            i=RUN.stage_artifact_ids(dict(kind=kind,files=[str(p)]),home)[0]
        need(i not in raws and p not in source_paths,'same path cannot serve multiple distinct source roles')
        source_paths.add(p)
        sid='src-'+label;need(ID.fullmatch(sid),'source role unsafe')
        ref=dict(path=str(p),sha256=r['sha256'],id=i,stage=sid);raws[i]=b;inputs[label]=ref
        stages.append(dict(id=sid,department=department,kind=kind,files=[str(p)],assets={str(p):{'sha256':r['sha256'],'is':'exact caller-pinned '+label}}));st_ids.add(sid);return ref
    def output(i,k,p):return dict(id=i,kind=k,path=p)
    def stage(i,dept,needs,cmd,outputs):
        need(i not in st_ids and set(needs)<=st_ids,'factory dependency absent or duplicate')
        stages.append(dict(id=i,department=dept,needs=list(dict.fromkeys(needs)),diagnostic=True,run=['{py}',*cmd],makes=outputs));st_ids.add(i)
    adoption=['studio/project_factory.py','adopt','--inputs','{inputs}']
    def typed(i,dept,kind,rawref,outkind=None,extra=(),bound=(),flags=()):
        dst='typed-'+i;N=rawref
        deps=[N['stage'],*[r['stage'] for r in bound],*extra]
        args=[*adoption,'--source',N['id'],'--sha256',N['sha256'],'--kind',kind,'--output','{stage}/'+dst,*flags]
        for r in bound:args+=['--bound',r['id']+'='+r['sha256']]
        stage(i,dept,deps,args,[output(i,outkind or kind,dst+'/'+NAMES[kind])]);ids[i]=i
        return '{out}/'+dst+'/'+NAMES[kind]
    src=s.get('source')
    if type(src) is not dict or set(src)!={'format','ref'}:raise FactoryError('exact source mode and supplied source file required')
    sr=source_stage('story',src['ref']);text,q=source_text(raws[sr['id']],src['format'])
    if q and (q.get('chapter_context') or {}).get('unresolved'):hold('source','chapter context contains unresolved source evidence')
    from plan import source_population_work as PQ
    from studio import population_work_record as PW
    want_population=s.get('population_work_orders',False);need(type(want_population) is bool,'population work-order flag must be boolean')
    preview_population=PQ.from_source_artifacts(raws[sr['id']],PQ.canon(STORY.text_source(text,'typed story')))
    want_population=want_population or any(j['expected_count'] is None for j in preview_population['jobs'])
    def population_stage(norm,chapter_stage=None,chapter_kind=None):
        deps=[sr['stage']]+([norm] if norm else [])+([chapter_stage] if chapter_stage else []);o=PW.declaration(PW.KIND)
        stage(PW.KIND,'intake',deps,[PW.WORKER,PW.MODE],[o]);stages[-1]['inputs']=[sr['id']]+(['story-source'] if norm else [])+([chapter_kind] if chapter_kind else [])
        hold(PW.KIND,'current source-only crowd work; exact count/member/action evidence and independent review remain owed; no provider or source approval')
    from series import panel_state_scope as PSS
    from studio import panel_state_work_record as PS
    want_state=s.get('panel_state_work_orders',False);need(type(want_state) is bool,'panel state work-order flag must be boolean')
    need(not want_state or q is not None and s.get('chapter_source') is not None,'panel state work requires exact chapter package and source replay')
    if q is not None and s.get('chapter_source') is not None:
        preview_state=PSS.scope(PQ.canon(q));want_state=want_state or any(r['panel_claims'] or r['other_scope_references'] for r in preview_state['occurrences'])
    def state_work(chapter_stage,chapter_kind):
        stage(PS.KIND,'intake',[sr['stage'],chapter_stage],[PS.WORKER,PS.MODE],[PS.declaration(PS.KIND)]);stages[-1]['inputs']=[sr['id'],chapter_kind]
        hold(PS.KIND,'current source-only panel state work; exact identity/state and independent visual continuity review remain owed; no state reuse or source approval')
    from studio import recurring_state_work_record as RSW
    want_recurring=s.get('recurring_state_work_orders',False);need(type(want_recurring) is bool,'recurring state work flag must be boolean')
    need(not want_recurring or (q is not None and s.get('chapter_source') is not None and s.get('prior_chapter') is not None and not s.get('source_integrity_only')),'explicit recurring state work needs current and exact preceding chapter source scopes')
    integrity=s.get('source_integrity_only',False);need(type(integrity) is bool,'explicit source integrity only flag')
    if integrity:
        from series import source_integrity as SI
        need(q is not None and src['format']=='chapter-package' and s.get('chapter_source') is not None,'source-integrity-only needs exact chapter package/replay evidence')
        allowed={'format','name','source','fps','chapter_source','source_integrity_only','reader_roster','population_work_orders','panel_state_work_orders'}
        need(set(s)<=allowed,'source integrity only cannot include plan/production/art/narration/retime roles')
        cs=s['chapter_source'];need(type(cs) is dict and set(cs)=={'spec','original_refs'} and type(cs['original_refs']) is list and cs['original_refs'],'exact original chapter replay scope')
        sp=source_stage('chapter-replay-spec',cs['spec']);rr=[]
        for i,r in enumerate(cs['original_refs']):rr.append(source_stage('chapter-original-'+str(i),r,'panel' if Path(r['path']).suffix.lower() in ('.png','.jpg','.jpeg','.webp') else 'data'))
        stage(SI.KIND,'intake',[sr['stage'],sp['stage'],*[r['stage'] for r in rr]],[RUN.SOURCE_INTEGRITY_WORKER,SI.MODE],[output(SI.KIND,SI.KIND,SI.PATH)]);stages[-1]['inputs']=[sr['id'],sp['id'],*[r['id'] for r in rr]]
        if want_population:population_stage(None,SI.KIND,SI.KIND)
        if want_state:state_work(SI.KIND,SI.KIND)
        stage('source-normalization','intake',[sr['stage'],SI.KIND],['studio/source_normalization.py','normalize-source'],[output('story-source','story-source','story-source.json')]);stages[-1]['inputs']=[sr['id'],SI.KIND]
        if s.get('reader_roster') is not None:
            from studio import reader_work_orders as RO
            r=source_stage('reader-roster',s['reader_roster']);RO.roster(W.exact_json(raws[r['id']],'explicit reader roster'))
            stage(RO.KIND,'intake',[sr['stage'],'source-normalization',r['stage'],SI.KIND],['studio/source_normalization.py',RO.KIND],[output(RO.KIND,RO.KIND,RO.PATH)]);stages[-1]['inputs']=[sr['id'],'story-source',r['id'],SI.KIND]
        hold('source-integrity','actual independently permission-reviewed original source bytes must still pass')
        hold('production','source-integrity diagnostic cannot authorize history, semantics, design, audio, provider, plan, motion or release')
        project=dict(name=s['name'],fps=fps,source=dict(origin='caller-pinned factory source '+sr['sha256'],note='source integrity diagnostic only; no release permission granted'),stages=stages)
        return dict(format='project-factory-report-1',spec_sha256=spec_sha256,production_blocking=True,status='DIAGNOSTIC_GRAPH_ONLY',project=project,capability=dict(authority='SOURCE_INTEGRITY_READER_PREPARATION_ONLY',production_eligible=False),holds=holds,inputs=inputs,stage_ids=[r['id'] for r in stages])
    chapter_pipeline=s.get('chapter_scene_pipeline',False);need(type(chapter_pipeline) is bool,'chapter_scene_pipeline must be boolean')
    chapter_authority=s.get('chapter_scene_source_authority',False);need(type(chapter_authority) is bool and (not chapter_authority or chapter_pipeline),'chapter source work requires exact explicit canonical chapter scene pipeline')
    need(type(s.get('chapter_coverage',False)) is bool,'chapter coverage flag must be explicit boolean')
    need(s.get('chapter_design_tools') is None or chapter_authority,'chapter design tools require the signed chapter source route')
    if chapter_pipeline:
        need(q is not None and not any(s.get(k) is not None for k in ('plan','scene_plan','scene_native_plan','metric_layout','metric_constraints','adaptive_layout','world_directives','narration')) and not s.get('derive_plan') and not s.get('retime_narration'),'chapter source-local opt-in excludes supplied global plan, layout, world or narration; independent local evidence required')
        need(s.get('audio_intent') is None or chapter_authority,'chapter audio intent requires the signed chapter source route')
    source_replay=None;chapter_cov=s.get('chapter_coverage',False) or chapter_pipeline;scene_native=s.get('scene_native_plan') is not None or chapter_pipeline;derive_plan=s.get('derive_plan',False);need(type(derive_plan) is bool and not (derive_plan and (s.get('plan') is not None or s.get('scene_plan') is not None)),'derive_plan excludes supplied candidate or multi-scene route')
    need(not scene_native or (q is not None and s.get('chapter_source') is not None and s.get('reader_pair') is not None and s.get('plan') is None and not s.get('retime_narration')),'native scene natural source requires canonical multi-location chapter with independent reading and no fixed retime')
    need(all(s.get(k) is None or scene_native for k in ('scene_native_metrics','scene_native_world','scene_native_transition')),'scene metrics/world/transition inputs need exact native scene source schedule')
    need(type(chapter_cov) is bool,'chapter coverage flag must be explicit boolean')
    if chapter_cov:need(q is not None and s.get('chapter_source') is not None and s.get('reader_pair') is not None and (s.get('plan') is not None or s.get('scene_plan') is not None or derive_plan or chapter_pipeline) and not (s.get('scene_plan') is not None and s.get('retime_narration') is True),'chapter coverage requires exact current chapter, independent reading, and original source plan; multi-scene retime remains held')
    need(not (s.get('scene_plan') is not None and s.get('plan') is not None),'scene-only candidate cannot also be ordinary plan-2')
    if s.get('chapter_source') is not None:
        need(src['format']=='chapter-package','chapter replay supplied for non-chapter source')
        cs=s['chapter_source'];need(type(cs) is dict and set(cs)=={'spec','original_refs'} and type(cs['original_refs']) is list,'exact chapter replay spec/original roster required')
        csref=source_stage('chapter-replay-spec',cs['spec'])
        raws_refs=[]
        for i,r in enumerate(cs['original_refs']):
            kind='panel' if Path(r['path']).suffix.lower() in ('.png','.jpg','.jpeg','.webp') else 'data'
            raws_refs.append(source_stage('chapter-original-'+str(i),r,kind))
        if (want_population or want_state or want_recurring) and q['chapter_context']['unresolved']:
            # Exact original integrity can publish an evidence work list even
            # when full source semantics/normalization remain held. This is
            # a separate diagnostic branch, not replacement chapter authority.
            from series import source_integrity as SI
            stage(SI.KIND,'intake',[sr['stage'],csref['stage'],*[r['stage'] for r in raws_refs]],[RUN.SOURCE_INTEGRITY_WORKER,SI.MODE],[output(SI.KIND,SI.KIND,SI.PATH)]);stages[-1]['inputs']=[sr['id'],csref['id'],*[r['id'] for r in raws_refs]]
            if want_population:population_stage(None,SI.KIND,SI.KIND)
            if want_state:state_work(SI.KIND,SI.KIND)
        if s.get('scene_plan') is not None or chapter_cov or scene_native or derive_plan or s.get('reader_roster') is not None or s.get('prior_chapter') is not None:
            stage('chapter-source','intake',[sr['stage'],csref['stage'],*[r['stage'] for r in raws_refs]],['plan/chapter_scene_record.py','chapter-current-source-replay'],[output('chapter-source-record','chapter-source-record','chapter-source-record.json')]);stages[-1]['inputs']=[sr['id'],csref['id'],*[r['id'] for r in raws_refs]]
        else:stage('chapter-source','intake',[sr['stage'],csref['stage'],*[r['stage'] for r in raws_refs]],['series/chapter_source_record.py','--inputs','{inputs}','--spec',csref['id'],'--package',sr['id'],'--output','{stage}/chapter-source'],[output('chapter-source-record','chapter-source-record','chapter-source/chapter-source-record.json')])
        source_replay='chapter-source'
        if want_state and PS.KIND not in st_ids:state_work(source_replay,'chapter-source-record')
        if chapter_cov or scene_native or derive_plan or s.get('prior_chapter') is not None or s.get('reader_roster') is not None:
            stage('series-research','intake',[sr['stage'],source_replay],['series/research_record.py','series-research'],[output('series-research','series-research','series-research.json')]);stages[-1]['inputs']=[sr['id'],'chapter-source-record']
    elif src['format']=='chapter-package':hold('chapter-source','no independently registered current source replay spec and original bytes')
    history_stage=None
    if q is not None and (derive_plan or s.get('prior_chapter') is not None or s.get('reader_roster') is not None):
        from series import research_continuity as SH
        need(source_replay and 'series-research' in st_ids,'episode history requires exact current original source and research')
        deps=['series-research'];selected=['series-research'];prior=s.get('prior_chapter')
        if prior is not None:
            need(type(prior) is dict and set(prior)=={'source','chapter_source'},'exact prior chapter package and original replay references required')
            pr=source_stage('prior-story',prior['source']);_,pq=source_text(raws[pr['id']],'chapter-package');now=q['chapter_context'];old=pq['chapter_context'];need(old['series_id']==now['series_id'] and old['edition']==now['edition'] and old['variant']==now['variant'] and old['chapter']+1==now['chapter'],'foreign, future or nonconsecutive prior chapter')
            cs=prior['chapter_source'];need(type(cs) is dict and set(cs)=={'spec','original_refs'} and type(cs['original_refs']) is list and cs['original_refs'],'exact prior original source replay specification and inventory required');sp=source_stage('prior-chapter-replay-spec',cs['spec']);rr=[]
            # Current source replay may already select the exact same historical
            # raw item. Reuse that registered root strictly by path/hash/kind;
            # do not manufacture a second role or altered copy of old evidence.
            for n,z in enumerate(cs['original_refs']):
                kind='panel' if Path(z['path']).suffix.lower() in ('.png','.jpg','.jpeg','.webp') else 'data';matches=[v for v in inputs.values() if v['path']==z['path']]
                if matches:
                    v=matches[0];need(len(matches)==1 and v['sha256']==z['sha256'] and next(st for st in stages if st['id']==v['stage'])['kind']==kind,'shared historical raw source changed hash/kind');rr.append(v)
                else:rr.append(source_stage('prior-original-'+str(n),z,kind))
            stage('prior-chapter-source','intake',[pr['stage'],sp['stage'],*[v['stage'] for v in rr]],['plan/chapter_scene_record.py','chapter-current-source-replay'],[output('prior-chapter-source-record','chapter-source-record','prior-chapter-source-record.json')]);stages[-1]['inputs']=[pr['id'],sp['id'],*[v['id'] for v in rr]]
            stage('prior-series-research','intake',[pr['stage'],'prior-chapter-source'],['series/research_record.py','series-research'],[output('prior-series-research','series-research','prior-series-research.json')]);stages[-1]['inputs']=[pr['id'],'prior-chapter-source-record'];deps.append('prior-series-research');selected.append('prior-series-research')
            if want_recurring:
                # Explicit request for independently verified source metadata
                # only; existing normal owner source/permission gates remain.
                # Never treat earlier default-draft context as approved.
                for st in stages:
                    if st['id'] in ('prior-chapter-source','prior-series-research'):st['diagnostic']=False
                from series import source_integrity as SI
                current_stage=SI.KIND if SI.KIND in st_ids else source_replay
                current_role=SI.KIND if current_stage==SI.KIND else 'chapter-source-record'
                stage(RSW.KIND,'intake',[sr['stage'],current_stage,pr['stage'],'prior-series-research'],[RSW.WORKER,RSW.MODE],[RSW.declaration(RSW.KIND)]);stages[-1]['inputs']=[sr['id'],current_role,pr['id'],'prior-series-research']
                hold(RSW.KIND,'requested independent prior source-context replay and current panel-specific state resolution; no historical state or visual approval transfer')
        elif q['chapter_context']['chapter']!=1:hold('series-history','later chapter requires exact immediate prior independently replayed source research; no invented predecessor')
        history_stage=SH.KIND;stage(history_stage,'intake',deps,['series/research_record.py',SH.MODE],[output(SH.KIND,SH.KIND,SH.PATH)]);stages[-1]['inputs']=selected
    elif s.get('prior_chapter') is not None:raise FactoryError('prior chapter supplied without canonical current chapter')
    sdeps=[sr['stage']]+([source_replay] if source_replay else [])
    stage('source-normalization','intake',sdeps,['studio/source_normalization.py','normalize-source'],[output('story-source','story-source','story-source.json')]);stages[-1]['inputs']=[sr['id']]+(['chapter-source-record'] if source_replay else [])
    if want_population and PW.KIND not in st_ids:
        if q is None or source_replay:population_stage('source-normalization',source_replay,'chapter-source-record' if source_replay else None)
        else:hold(PW.KIND,'exact original chapter source or diagnostic chapter-integrity replay is required before population work orders')
    work_order_stage=None
    if s.get('reader_roster') is not None:
        from studio import reader_work_orders as RO
        rr=source_stage('reader-roster',s['reader_roster']);RO.roster(W.exact_json(raws[rr['id']],'explicit reader roster'));need(q is None or source_replay,'chapter work orders require current exact original source replay')
        deps=[sr['stage'],'source-normalization',rr['stage']]+([source_replay,history_stage] if q is not None else [])
        stage(RO.KIND,'intake',deps,['studio/source_normalization.py',RO.KIND],[output(RO.KIND,RO.KIND,RO.PATH)]);work_order_stage=RO.KIND;stages[-1]['inputs']=[sr['id'],'story-source',rr['id']]+(['chapter-source-record'] if q is not None else [])
        if q is not None:stages[-1]['guard_inputs']=[history_stage]
        hold('reader-work-orders','current signed source scope and separately accountable reader dispatch/returns/review required; no provider invoked')
    pair=None;pairrefs=[];reviewref=None;attestref=None
    if s.get('reader_pair') is not None:
        r=s['reader_pair'];need(type(r) is dict and set(r)=={'first','second','register'},'exact reader pair and register refs required')
        pairrefs=[source_stage('reader-'+k,r[k]) for k in ('first','second','register')]
        pair=dict(responses=[raws[r['id']] for r in pairrefs[:2]],register=W.exact_json(raws[pairrefs[2]['id']],'reader register'))
        if s.get('reading_review') is not None:
            reviewref=source_stage('reading-review',s['reading_review']);pair['review']=W.exact_json(raws[reviewref['id']],'reading review')
        if s.get('reader_attestations') is not None:
            from studio import reader_attestation as RA
            need(reviewref is not None,'reader accountability requires exact semantic review')
            attestref=source_stage('reader-attestations',s['reader_attestations']);need(W.exact_json(raws[attestref['id']],'reader accountability').get('format')==RA.FORMAT,'wrong reader accountability source format')
        comparison=RD.compare(text,pair['responses'],pair['register'],review=pair.get('review'),chapter_request=q)
        flags=['studio/source_normalization.py','--inputs','{inputs}','--source',sr['id'],'--normalize','story-source','--reader',pairrefs[0]['id'],'--reader',pairrefs[1]['id'],'--register',pairrefs[2]['id'],'--output','{stage}/reading-normalization','--diagnostic']
        if reviewref:flags+=['--review',reviewref['id']]
        stage('reading-normalization','planning',[sr['stage'],'source-normalization',*[r['stage'] for r in pairrefs]]+([reviewref['stage']] if reviewref else [])+([attestref['stage']] if attestref else [])+([work_order_stage] if work_order_stage else []),['studio/source_normalization.py','normalize-reading'],[output('story-reading','story-reading','story-reading.json')]);stages[-1]['inputs']=[sr['id'],'story-source',*[r['id'] for r in pairrefs]]+([reviewref['id']] if reviewref else [])+([attestref['id']] if attestref else [])+([work_order_stage] if work_order_stage else [])
        if not attestref:hold('reader-accountability','production requires two separate enrolled reader signatures and independent reviewer over exact registered project/source scope')
        if comparison['reading']['unresolved'] or comparison['disagreements'] or comparison['ungrounded']:hold('reading','independent reading remains unresolved')
    else:
        need(s.get('reading_review') is None and s.get('reader_attestations') is None,'review/accountability supplied without independent reader pair')
        hold('reading','no independent source reader pair supplied; offline or frozen plan only')
    # Default single-world behavior remains, but a caller may explicitly
    # request the very same source-local scene chain for one named location.
    # Never fall back to an ordinary plan when that exact source is held.
    scene_opt=s.get('typed_scene_pipeline',False);need(type(scene_opt) is bool,'typed scene pipeline opt-in must be boolean')
    department=None
    order_hash=None
    if 'department_profile' in s:
        from studio import chapter_department_orders as DO
        need(pair is not None and (scene_opt or chapter_authority),'department profile requires current source-local route')
        department=source_stage('department-profile',s['department_profile'],department='planning')
        prepared_profile=W.exact_json(raws[department['id']],'current department profile')
        prepared_orders=DO.prepare(text,comparison,prepared_profile,chapter=q)
        need(prepared_orders['profile']==prepared_profile and prepared_profile['rates']==sorted(fps),
             'department profile differs from current source or delivery')
        order_hash=sha(canon(prepared_orders))
        if 'preview_requests' in s:
            from studio import department_stage_bindings as DB
            need(prepared_orders['scenes'] and prepared_profile['character_mode']!='supplied',
                 'preview roster requires current native scene orders')
            expected=DB.preview_roster(prepared_orders['scenes'][0],prepared_profile)['source_requests']
            refs=s['preview_requests']
            need(type(refs) is list and len(refs)==len(expected),'missing or repeated preview request')
            for n,(ref,request) in enumerate(zip(refs,expected.values())):
                raw=source_stage('preview-request-'+str(n),ref,department='layout')
                need(raws[raw['id']]==canon(request),'preview request differs from ordered rate and pose')
    need(not scene_opt or (q is None and src['format']=='typed-text' and pair is not None),'typed scene pipeline opt-in requires exact original typed source and independent reader pair')
    if q is None and src['format']=='typed-text' and pair is not None:
        from plan import story_scene_assembly as SA
        R=comparison['reading']
        if SA.requires_scene_assembly(R) or scene_opt:
            from plan import story_scene_record as TA,story_scene_jobs_record as TJ,story_scene_join_record as TC
            need(s.get('scene_plan') is None and not scene_native and not chapter_cov,'typed original scene route cannot use canonical chapter scene inputs')
            need(type(s.get('retime_narration',False)) is bool,'retime_narration must be explicit boolean')
            complete=not (comparison['disagreements'] or comparison['ungrounded'] or R['unresolved'])
            accountable=bool(complete and reviewref and attestref)
            if accountable:
                # This requests the existing approved-only source/reading
                # workers. Current owner source grant, separate signatures and
                # actual gates remain mandatory at runtime. No stamp is made
                # by the factory and every scene-derived output stays draft.
                for st in stages:
                    if st['id'] in ('source-normalization','reading-normalization',work_order_stage):st['diagnostic']=False
            else:hold('scene-source-authority','exact current independently reviewed/accountable original source required; draft source or reading cannot authorize local scene planning')
            setup=None
            source_authority=s.get('typed_scene_source_authority',False);need(type(source_authority) is bool,'explicit original scene source authority boolean required')
            if source_authority:
                from series import scene_asset_source as SAS,original_source_record as OS
                need(accountable,'exact independent source and reader accountability required before source-only design work')
                stage(SAS.SOURCE,'planning',[sr['stage'],'source-normalization','reading-normalization'],[SAS.WORKER,SAS.SOURCE],[SAS.declaration(SAS.SOURCE,SAS.SOURCE)])
                stages[-1]['diagnostic']=False;stages[-1]['inputs']=[sr['id'],'story-source','story-reading']
                stage(SAS.WORK,'planning',[SAS.SOURCE],[SAS.WORKER,SAS.WORK],[SAS.declaration(SAS.WORK,SAS.WORK)])
                stages[-1]['diagnostic']=False;stages[-1]['inputs']=[SAS.SOURCE]
                raw=None
                if s.get('typed_scene_design_choices') is not None:
                    from assets import scene_design_intent_worker as SI,design_dispatch as DD
                    from studio import role_output as RO
                    ch=source_stage('scene-design-choices',s['typed_scene_design_choices']);raw=W.exact_json(raws[ch['id']],'explicit source-first owner creative choices');need(raw.get('format')==SI.CHOICES and raw.get('source_sha256')==sr['sha256'],'foreign source-first creative choices')
                    stage(SI.MODE,'character-design',[SAS.SOURCE,SAS.WORK,sr['stage'],ch['stage']],[SI.WORKER,SI.MODE],[SI.declaration(SI.MODE)])
                    stages[-1]['diagnostic']=False;stages[-1]['inputs']=[SAS.SOURCE,SAS.WORK,sr['id'],ch['id']]
                dispatch=None
                if s.get('typed_scene_design_dispatch') is not None:
                    need(raw is not None,'source-first candidate work requires exact authored choices')
                    di=source_stage('scene-design-dispatch',s['typed_scene_design_dispatch'])
                    dispatch=DD.validate_intent(W.exact_json(raws[di['id']],'exact source-first candidate dispatch intent'))
                if 'typed_scene_design_profile' in s:
                    # Recompute at prepare and resume. A changed profile or a
                    # hand-edited job list cannot replace the source roster.
                    from studio import character_setup as CS
                    profile=W.exact_json(ref_bytes(s['typed_scene_design_profile'],home,'typed design profile'),'typed design profile')
                    need(type(profile) is dict,'typed design profile object required')
                    setup,expected=CS.typed(text,sr['sha256'],R,raw,profile,rates=fps)
                    need(dispatch==expected,'candidate work differs from the exact derived character roster')
                    if TCO.FIELD in s:TCO.attach(setup,dispatch,s[TCO.FIELD],source_stage,home)
                if dispatch is not None:
                    stage('scene-design-art-jobs','character-design',[SAS.WORK,SI.MODE,sr['stage'],di['stage']],['assets/design_dispatch.py','design-art-jobs'],[dict(id='scene-design-art-jobs',kind=DD.JOB_KIND,path=RO.scoped('scene-design-art-jobs','design-art-jobs.json'))]);stages[-1]['diagnostic']=False;stages[-1]['inputs']=[SAS.WORK,SI.MODE,sr['id'],di['id']]
                hold(SAS.WORK,'source authority only after actual owner-signed original typed source grant and current independent reader evidence; actual owner creative intent, design/rig and prop material calibration required')
            else:need(s.get('typed_scene_design_choices') is None and s.get('typed_scene_design_dispatch') is None,'source-first design choices require actual approved source authority stage')
            scene_prediction=None
            if complete:
                try:scene_prediction=SA.compile(STORY.text_source(text,'typed story'),R)
                except (ValueError,TypeError,KeyError) as ex:hold(TA.KIND,'exact local source partition remains unresolved: '+str(ex)[:300])
            else:hold(TA.KIND,'independent source disagreement or unresolved meaning; no single-world fallback')
            for m,deps,selected in [(TA,['source-normalization','reading-normalization'],['story-source','story-reading']),(TJ,[TA.KIND],[TA.KIND]),(TC,[TJ.KIND],[TJ.KIND])]:
                stage(m.KIND,'planning',deps,[m.WORKER,m.MODE],[m.declaration(m.KIND)]);stages[-1]['inputs']=selected
            from plan import story_scene_jobs as SJ,story_scene_asset_binding as AB
            asset_requirements=None
            if scene_prediction is not None:
                predicted_jobs=SJ.compile(STORY.text_source(text,'typed story'),R,scene_prediction)
                asset_requirements=AB.requirements(predicted_jobs)
            given_assets=s.get('typed_scene_assets')
            if given_assets is not None:
                need(accountable and asset_requirements is not None,'exact current independently compared scene source required before asset binding')
                need(type(given_assets) is dict and set(given_assets)=={'rigs','props'} and type(given_assets['rigs']) is dict and set(given_assets['rigs'])=={a['entity'] for a in asset_requirements['actors']},'exact global source-identity keyed scene rig references required')
                refs={};rig_outputs=[]
                for i,r in sorted(given_assets['rigs'].items()):
                    need(ID.fullmatch(i),'unsafe source actor identity');rr=source_stage('scene-rig-'+i,r);b=raws[rr['id']];d=rig(b)
                    need(d.get('fixture') is True and d.get('character')==i,'exact source-character numeric fixture rig required; actual source design/calibration separately held')
                    refs[i]=b;rid='scene-rig-'+i;typed(rid,'character-design','skeleton',rr);rig_outputs.append(rid)
                pp=source_stage('scene-intrinsic-props',given_assets['props'])
                AB.pure_binding(predicted_jobs,refs,W.exact_json(raws[pp['id']],'exact all-source intrinsic prop geometry'))
                stage(AB.KIND,'planning',[TJ.KIND,pp['stage'],*rig_outputs],[AB.WORKER,AB.MODE],[AB.declaration(AB.KIND)]);stages[-1]['inputs']=[TJ.KIND,pp['id'],*rig_outputs]
            else:hold('scene-global-assets','exact all-source identity rig and intrinsic prop geometry inputs required; see source asset procurement requirements')
            # Preserve caller intent explicitly without binding a foreign
            # global layout/audio retime to local plans. References are not
            # consumed or registered as scene inputs; caller must provide exact
            # local-scoped successors after independent scene planning.
            from studio import typed_narration_requests as TNR
            applied=TAI.attach(s,home,source_stage,typed,stages,department,sr)
            unapplied={}
            for key in ('plan','metric_constraints','metric_layout','adaptive_layout','skeletons','world_directives','wind_authoring','precipitation_authoring','audio_intent','narration','retime_narration','width','height','sensor_width_mm'):
                if applied and key=='audio_intent':continue
                if key=='narration' and TNR.requested(s):continue
                if key in s and s[key] is not None:
                    reason=('global supplied plan cannot replace independent local scene plans' if key=='plan' else 'exact scene-local metric/world or editorial narration successor required; supplied single-world input not consumed')
                    unapplied[key]=dict(value=copy.deepcopy(s[key]),reason=reason);hold('typed-scene-'+key,reason)
            for lane,why in [('scene-metrics','independent exact per-location source metric regions, rig and asset calibration'),('scene-native','local source-matched native stage/action/physics/camera/world inputs'),('scene-continuity','exact cross-cut elapsed, transport, lifecycle and actor/prop state evidence' if scene_prediction is None or len(scene_prediction['scenes'])>1 else 'exact source-local lifecycle, actor/prop states and actual native world evidence'),('scene-narration','independent measured words, silence and source meaning on shared editorial clock; no global retime'),('design','approved source-based character/prop/background art and animation assets'),('visual-qc','actual independently observed animation/film frames'),('render','authorized exact layers and renderer'),('audio-master','authorized audio and listening review'),('final','all actual film, source, owner review and release obligations')]:hold(lane,why)
            project=dict(name=s['name'],fps=fps,source=dict(origin=OS.ORIGIN if source_authority else 'caller-pinned factory source '+sr['sha256'],note='typed separate-source-scenes; source design authority only if exact original source signed, no release permission granted'),stages=stages)
            if setup and setup['character_work']['status']=='WORK_ORDERS_ONLY':
                from studio import character_stage_requests
                project['character_order_scope']=character_stage_requests.bind(setup['character_work'])
                project['render_mode']=setup['character_work']['profile']['render_mode']
                project['environment_mode']=setup['character_work']['profile']['environment_mode']
            if department is not None:
                from studio import department_graph as DG
                request=DO.typed_roster_request(project,home,department['id'],raws[department['id']])
                if request:
                    project=DG.extend(project,[request],home)['project']
                    stages=project['stages']
            if source_authority and work_order_stage:
                from studio import reader_stage_requests as RS
                if 'reader_prefix' in s:project['reader_prefix']=s['reader_prefix']
                native=RS.attach(project,home,s.get('reader_protocol'))
                project=native['project']
                stages=project['stages']
                inputs.update(native['inputs'])
                if native['missing']:hold('reader-protocol','pending '+native['missing'])
                hold('reader-protocol',native['hold'])
            from studio import design_work_inputs as DWI
            PTI.attach(s,project,setup,home,source_stage)
            TPV.attach(s,project,setup,home,source_stage)
            if TWI.FIELD in s:
                TWI.attach(s,prepared_orders,home,source_stage)
            if TW.FIELD in s:
                TW.attach(s[TW.FIELD],source_stage)
            if TST.FIELD in s:
                TST.attach(s[TST.FIELD],source_stage)
            TCE.attach(s,source_stage)
            TAX.attach(s,home,source_stage)
            TCA.attach(s,source_stage)
            DWI.attach(s,project,setup,home,source_stage)
            TLI.attach(s,project,home,source_stage,raws,scene_prediction,predicted_jobs if scene_prediction else None)
            # Materialize the model only after layout verification. Its five
            # implementation roots must register before the first setup job.
            from studio import typed_scene_discovery as TSD
            count = len(stages)
            TSD.attach_model(s,source_stage)
            if len(stages)>count:
                before = next(n for n,st in enumerate(stages) if st['id']==SAS.SOURCE)
                roots = stages[count:]
                del stages[count:]
                stages[before:before] = roots
            TNR.attach(s,project,home,source_stage,inputs,hold,text,R)
            TPR.attach(s,project,home,source_stage,raws,hold,text,R)
            if TCAL.FIELD in s:
                TCAL.attach(s,project,home,prepared_orders,source_stage)
                hold(TCAL.FIELD,'Calibrated deliveries declared only. Private intake and independent signed evidence required.')
            return dict(format='project-factory-report-1',spec_sha256=spec_sha256,production_blocking=True,status='DIAGNOSTIC_GRAPH_ONLY',project=project,department_orders_sha256=order_hash,capability=dict(authority='TYPED_SEPARATE_SCENE_SOURCE_PLANNING_ONLY',production_eligible=False,scene_count=len(scene_prediction['scenes']) if scene_prediction else None,all_rate_editorial_clock=scene_prediction['clock'] if scene_prediction else None,source_asset_requirements=asset_requirements,source_asset_binding_stage=AB.KIND if given_assets is not None else None,source_design_work_stage=SAS.WORK if source_authority else None),holds=holds,inputs=inputs,unapplied_inputs=unapplied,stage_ids=[r['id'] for r in stages])
    need((s.get('typed_scene_source_authority') is None or s.get('typed_scene_source_authority') is False) and s.get('typed_scene_design_choices') is None and s.get('typed_scene_design_dispatch') is None,'typed scene source authority only for exact source-local original story scene route')
    need(s.get('typed_scene_assets') is None,'typed scene assets only supported for independently compared original source scene route')
    plan=None;pr=None;plan_path=None
    if s.get('scene_plan') is not None or chapter_pipeline:
        from plan import chapter_scene_record as CSR
        need(q is not None and source_replay and pair is not None and not comparison['disagreements'] and not comparison['ungrounded'] and not comparison['reading']['unresolved'],'multi-location scene plan requires current source replay and independent reader agreement')
        sc=None if chapter_pipeline else source_stage('scene-plan',s['scene_plan']);P=PP.make(STORY.text_source(text,'typed story'),reading=comparison['reading'],delivery_rates=(24,48,60)) if chapter_pipeline else W.exact_json(raws[sc['id']],'scene source candidate');CSR.validated_plan(P,q,comparison['reading'],STORY.text_source(text,'typed story'))
        stage(CSR.SOURCE,'planning',[sr['stage'],*([sc['stage']] if sc else []),source_replay,'source-normalization','reading-normalization'],['plan/chapter_scene_record.py',CSR.SOURCE],[output(CSR.SOURCE,CSR.SOURCE,'chapter-scene-source-plan.json')]);stages[-1]['inputs']=[sr['id'],*([sc['id']] if sc else []),'chapter-source-record','story-source','story-reading']
        if chapter_cov:stages[-1]['needs'].append('series-research');stages[-1]['guard_inputs']=['series-research']
        stage(CSR.KIND,'planning',[sr['stage'],source_replay,CSR.SOURCE],['plan/chapter_scene_record.py',CSR.KIND],[output(CSR.KIND,CSR.KIND,'chapter-scene-assembly.json')]);stages[-1]['inputs']=[sr['id'],'chapter-source-record',CSR.SOURCE]
        hold('scene-assembly','independent metric layouts, cross-location state/transport and measured narration still required; assembly is diagnostic only')
    if derive_plan:
        from studio import plan_compilation as AP
        need(pair is not None and comparison is not None and not comparison['disagreements'] and not comparison['ungrounded'],'derive-plan requires exact independent reviewed semantic reader pair')
        need(q is None or source_replay,'canonical chapter derive-plan requires actual current source replay')
        plan=AP.compile_semantics(STORY.text_source(text,'typed story'),comparison['reading'],dict(fps=fps),q)
        # Predict the exact deterministic bytes for independent metric authoring.
        # Never register this prediction as a supplied plan candidate.
        raw=W.canon(plan,ascii=False)+b'\n';pr=dict(id='compiled-plan-prediction',sha256=sha(raw));raws[pr['id']]=raw
        pstage='original-plan' if s.get('retime_narration') is True else 'plan';plan_path='{out}/plan.json'
        deps=[sr['stage'],'source-normalization','reading-normalization',*[r['stage'] for r in pairrefs]]+([reviewref['stage']] if reviewref else [])+([attestref['stage']] if attestref else [])+([work_order_stage] if work_order_stage else [])+([source_replay,'series-research'] if q is not None else [])+([history_stage] if history_stage else [])
        selected=[sr['id'],'story-source','story-reading',*[r['id'] for r in pairrefs]]+([reviewref['id']] if reviewref else [])+([attestref['id']] if attestref else [])+([work_order_stage] if work_order_stage else [])+(['chapter-source-record','series-research'] if q is not None else [])+([history_stage] if history_stage else [])
        stage(pstage,'planning',deps,['studio/source_normalization.py','compile-plan'],[output(pstage,'plan-2','plan.json')]);stages[-1]['inputs']=selected
        hold('plan-review','compiled source plan remains diagnostic; independent source approval and physical/visual checks separate')
    elif s.get('plan') is None:hold('plan','no sealed single-world plan-2; native metric chain remains held')
    else:
        pr=source_stage('plan',s['plan']);plan=validate_plan(raws[pr['id']],raws[sr['id']],src['format'],pair)
        flags=['--story',sr['id'],'--source-mode',src['format']]
        for r in pairrefs:flags+=['--reader',r['id']]
        if reviewref:flags+=['--reading-review',reviewref['id']]
        plan_path=typed('original-plan' if s.get('retime_narration') is True else 'plan','planning','plan-2',pr,bound=[sr,*pairrefs]+([reviewref] if reviewref else []),flags=flags,extra=['source-normalization']+(['reading-normalization'] if pair else [])+([source_replay] if source_replay else [])+(['series-research'] if chapter_cov else []))
        if plan.get('unresolved'):hold('plan','frozen plan contains unresolved semantic obligations')
    if chapter_cov:
        from series import chapter_coverage_record as COV
        multi=s.get('scene_plan') is not None or chapter_pipeline;original='original-plan' if s.get('retime_narration') is True else 'plan';deps=[sr['stage'],source_replay,'series-research']+(['chapter-scene-source-plan','chapter-scene-assembly'] if multi else [original])
        stage(COV.KIND,'planning',deps,['series/chapter_coverage_record.py',COV.KIND],[output(COV.KIND,COV.KIND,COV.PATH)]);stages[-1]['inputs']=[sr['id'],'chapter-source-record','series-research']+(['chapter-scene-source-plan','chapter-scene-assembly'] if multi else [original])
        hold('chapter-coverage','exact catalog coverage is diagnostic; source visual and narration checks still required')
    schedule=None
    if scene_native:
        from plan import chapter_scene_native as CN,chapter_native_record as CNR
        need(pair is not None and not comparison['disagreements'] and not comparison['ungrounded'] and not comparison['reading']['unresolved'],'native separately timed scene source requires exact independent reader agreement')
        candidate=None if chapter_pipeline else source_stage('native-scene-source',s['scene_native_plan']);Rv=comparison['reading'];Pv=PP.make(STORY.text_source(text,'typed story'),reading=Rv,delivery_rates=(24,48,60)) if chapter_pipeline else W.exact_json(raws[candidate['id']],'native scene source plan candidate');need(PP.make(STORY.text_source(text,'typed story'),reading=Rv,delivery_rates=(24,48,60))==Pv,'native scene candidate is not original independent natural plan')
        schedule=CN.propose_schedule(Pv,Rv,q);need(schedule['status']=='NEEDS REVIEW','native scene schedule has unresolved semantics')
        k=CNR.SCHEDULE;scene_selected=[sr['id'],*([candidate['id']] if candidate else [CSR.SOURCE,COV.KIND]),'chapter-source-record','story-source','story-reading','series-research'];stage(k,'planning',[sr['stage'],*([candidate['stage']] if candidate else [CSR.SOURCE,COV.KIND]),source_replay,'source-normalization','reading-normalization','series-research'],['plan/chapter_native_record.py',k],[output(k,k,k+'.json')]);stages[-1]['inputs']=scene_selected
        for local in schedule['scenes']:
            i=CNR.out_id(CNR.LOCAL,local['scene']);stage(i,'planning',[k],['plan/chapter_native_record.py',CNR.LOCAL],[output(i,CNR.LOCAL,i+'.json')]);stages[-1]['inputs']=[k]
        hold('scene-native-schedule','native scene plans use a new natural duration proposal, not measured narration or approved chapter timeline')
        if chapter_authority:
            from series import chapter_scene_asset_source as CAS
            from plan import chapter_scene_metric_scope as CLMS
            from assets import chapter_scene_design_dispatch as CSD
            need(chapter_pipeline and reviewref is not None and attestref is not None and Rv.get('recorded_as')=='live' and Rv.get('review') and not Rv['unresolved'],'current independently reviewed/accountable canonical chapter reading required before private source authority work')
            tools=s.get('chapter_design_tools')
            if tools is None:
                hold('design-tools','The chapter design request needs exact registered tool roots for '+', '.join(CSD.TOOL),'studio')
            else:
                PTI.attach_chapter(tools,home,source_stage)
            for st in stages:
                if st['id'] in (source_replay,'series-research','source-normalization','reading-normalization',work_order_stage,'series-research-continuity'):st['diagnostic']=False
            stage(CAS.SOURCE,'character-design',[sr['stage'],source_replay,'series-research','source-normalization','reading-normalization'],[CAS.WORKER,CAS.SOURCE],[CAS.declaration(CAS.SOURCE,CAS.SOURCE)]);stages[-1]['inputs']=[sr['id'],'chapter-source-record','series-research','story-source','story-reading'];stages[-1]['diagnostic']=False
            stage(CAS.WORK,'character-design',[CAS.SOURCE],[CAS.WORKER,CAS.WORK],[CAS.declaration(CAS.WORK,CAS.WORK)]);stages[-1]['inputs']=[CAS.SOURCE];stages[-1]['diagnostic']=False
            stage(CLMS.KIND,'planning',[CAS.WORK,CNR.SCHEDULE,COV.KIND],[CLMS.WORKER,CLMS.MODE],[CLMS.declaration(CLMS.KIND)]);stages[-1]['inputs']=[CAS.WORK,CNR.SCHEDULE,COV.KIND]
            hold(CLMS.KIND,'private current authorized canonical source, independent reader and actual source work gates; exact local intrinsic, metric calibration, measured narration and physical review separately required')

    # Existing narration bytes are staged before motion only when explicitly
    # requested. No synthesis, alignment inference or stale metric rebinding.
    intent=None; narration_ready=False; rr=[];nr=None
    if chapter_authority and s.get('audio_intent') is not None:
        # Continuation consumes one immutable given root. A diagnostic
        # adoption would be a different, derived artifact and cannot qualify.
        ar=source_stage('audio-intent',s['audio_intent'],'audio-intent',given=True)
        intent=json_candidate('audio-intent',raws[ar['id']])
    elif s.get('audio_intent') is not None:
        ar=source_stage('audio-intent',s['audio_intent']);intent=json_candidate('audio-intent',raws[ar['id']]);typed('audio-intent','sound','audio-intent',ar)
    else:hold('audio-intent','explicit spoken/wordless decision with effects required')
    if intent and intent['narration']=='spoken':
        n=s.get('narration')
        if type(n) is dict and set(n)=={'set','text','audio','words','scope','plan'}:
            from narration import timing_record as NTR
            nr=source_stage('narration-set',n['set']);doc=json_candidate('narration',raws[nr['id']]);rr=[]
            for k in ('text','audio','words','scope','plan'):
                r=source_stage('narration-'+k,n[k],NTR.AUDIO if k=='audio' else 'data')
                if k=='audio':
                    old=r['id'];r['id']=NTR.AUDIO+':'+Path(r['path']).stem;raws[r['id']]=raws.pop(old)
                rr.append(r)
            need(all(doc[k]==r['sha256'] for k,r in zip(('text','audio','words','scope','plan'),rr)),'narration-set hashes differ from explicit supplied source files')
            typed('narration','sound','narration',nr,bound=rr);narration_ready=True;hold('narration-review','actual independently verified word-time/transcription witness required')
        else:hold('narration','spoken intent lacks exact text/audio/word spans/scope/plan')
    elif s.get('narration') is not None:raise FactoryError('narration source supplied without explicit spoken intent')
    need(s.get('retime_narration') in (None,True,False) and type(s.get('retime_narration',False)) is bool,'retime_narration must be explicit boolean')
    if s.get('retime_narration') is True:
        if src['format']=='chapter-package':
            hold('retiming','chapter retiming requires independently rederived exact source-informed shot/visual mapping after narration; cannot silently retime the approved source plan')
            plan=None
        elif plan is None or not narration_ready:
            hold('retiming','exact source plan and original narration source set required');plan=None
        else:
            from narration import timing_record as NTR
            plan,new=NTR.rederive(raws[pr['id']],raws[sr['id']],raws[nr['id']],{k:raws[r['id']] for k,r in zip(('text','audio','words','scope','plan'),rr)})
            deps=['original-plan','narration',sr['stage'],*[r['stage'] for r in rr]]
            stage('narration-timing','planning',deps,['narration/timing_record.py','--inputs','{inputs}','--plan','original-plan','--source',sr['id'],'--narration','narration','--output','{stage}/timing','--diagnostic'],[output('narration-timing','narration-plan-timing','timing/timing.json')])
            stage('plan','planning',['narration-timing',sr['stage'],'source-normalization',*[r['stage'] for r in pairrefs]]+(['reading-normalization'] if pair else [])+([source_replay] if source_replay else []),['narration/timing_record.py','--inputs','{inputs}','--adopt','narration-timing','--output','{stage}/retimed','--diagnostic'],[output('plan','plan-2','retimed/plan.json')])
            raw=X.canon(plan).encode();pr=dict(pr,id='retimed-prediction',sha256=sha(raw));raws[pr['id']]=raw;plan_path='{out}/retimed/plan.json';hold('retiming-review','native timing is replayable, actual semantic and word-time witness still required')
    common_plan=plan is not None and all(type(x) is int and x%2==0 for x in [plan['timing']['frames']]+[i for shot in plan['shots'] for i in shot['f']])
    if plan is not None and not common_plan:hold('common-clock','frozen plan contains a terminal/cut outside shared 24/48/60 grid; replan explicitly, never silently round or rebind')
    skels={};skbytes={};rig_stages=[];rig_paths=[]
    for key,v in sorted((s.get('skeletons') or {}).items()):
        need(ID.fullmatch(key) and type(v) is dict and set(v)<={'rig','sheet','articulation'} and 'rig' in v,'invalid skeleton role/refs')
        rr=source_stage('rig-'+key,v['rig']);b=raws[rr['id']];d=rig(b);extra=[];bound=[]
        if not d['fixture']:
            if v.get('sheet') is None or v.get('articulation') is None:
                hold('rig-'+key,'nonfixture rig lacks exact approved sheet and articulation parents');continue
            # A given sheet is still independently gated by the runner; no
            # signature or approval claimed by this factory.
            sheet_ref=source_stage('sheet-'+key,v['sheet'],'character-sheet')
            need(sheet_ref['sha256']==d['sheet']['sha256'],'sheet digest differs from rig')
            sheet_ref['id']='character-sheet:'+Path(sheet_ref['path']).stem;extra=[sheet_ref['stage']]
        else:hold('rig-'+key,'numeric fixture rig is diagnostic, not approved character design')
        rid='rig-'+key;rp=typed(rid,'character-design','skeleton',rr,extra=extra)
        skels[key]=rid;skbytes[key]=b;rig_stages.append(rid);rig_paths.append(rp)
        if not d['fixture']:
            ar=source_stage('articulation-'+key,v['articulation']);typed('articulation-'+key,'character-design','articulation',ar,extra=[rid,*extra]);rig_stages.append('articulation-'+key)
    if schedule:
        from plan import chapter_native_record as CNR
        mm=s.get('scene_native_metrics') or {};need(type(mm) is dict and set(mm)<={v['scene'] for v in schedule['scenes']},'unknown or malformed native scene metric roster');bundles=[]
        from world import chapter_scene_world_record as CWR,continuity_directives as CD
        wm=s.get('scene_native_world') or {};need(type(wm) is dict and set(wm)<={v['scene'] for v in schedule['scenes']},'unknown or malformed scene-world author roster');worlds=[]
        for local in schedule['scenes']:
            sid=local['scene'];v=mm.get(sid)
            if v is None:hold(sid+'-native','independent exact scene metric constraints and rig references are missing');continue
            mr=source_stage('metric-'+sid,v);d=W.exact_json(raws[mr['id']],'native scene metric input');need(d.get('format')==ML.CONTRACT,'wrong native scene metric constraint format')
            keys=sorted({a['skeleton'] for a in d['actors'].values()});need(keys and set(keys)<=set(skels),'native scene metric references missing independently registered rigs')
            l=CNR.out_id(CNR.LOCAL,sid);b=CNR.out_id(CNR.BUNDLE,sid);stage(b,'animation',[l,mr['stage'],*[skels[k] for k in keys]],['plan/chapter_native_record.py',CNR.BUNDLE],[output(b,CNR.BUNDLE,b+'.json')]);stages[-1]['inputs']=[l,mr['id'],*[skels[k] for k in keys]];bundles.append(b)
            w=wm.get(sid)
            if w is None:hold(sid+'-world','independent exact local actor state/prop/air authoring missing');continue
            need(type(w) is dict and set(w)<={'author','audio_intent','alignment'} and 'author' in w and ('alignment' not in w or 'audio_intent' in w),'exact independent world authoring role and optional audio intent/alignment only')
            ar=source_stage('world-'+sid,w['author']);a=W.exact_json(raws[ar['id']],'scene world author');need(a.get('format')==CD.FORMAT and a.get('plan_sha256')==PW.raw_sha(PW.canon(local['plan'])),'world authoring not from exact scene-local plan')
            rr=[ar]
            for key in ('audio_intent','alignment'):
                if key in w:rr.append(source_stage(sid+'-'+key.replace('_','-'),w[key]))
            wid=CWR.out_id(sid);stage(wid,'world',[b,*[x['stage'] for x in rr]],['world/chapter_scene_world_record.py',CWR.WORLD],[output(wid,CWR.WORLD,wid+'.json')]);stages[-1]['inputs']=[b,*[x['id'] for x in rr]];worlds.append(wid)
        if len(bundles)==len(schedule['scenes']):
            k=CNR.PLACEMENT;stage(k,'planning',[CNR.SCHEDULE,*bundles],['plan/chapter_native_record.py',k],[output(k,k,k+'.json')]);stages[-1]['inputs']=[CNR.SCHEDULE,*bundles]
            if len(worlds)==len(schedule['scenes']):
                extra=[]
                if s.get('scene_native_transition') is not None:extra.append(source_stage('scene-transition',s['scene_native_transition']))
                e=CWR.EPISODE;stage(e,'world',[CNR.SCHEDULE,k,*worlds,*[r['stage'] for r in extra]],['world/chapter_scene_world_record.py',e],[output(e,e,e+'.json')]);stages[-1]['inputs']=[CNR.SCHEDULE,k,*worlds,*[r['id'] for r in extra]]
                hold('episode-world','source elapsed/transport state, measured narration and final visual review remain required; never synthesize inter-scene physical positions')
            else:hold('episode-world','all exact separate scene world authorings required')
        else:hold('native-scene-placement','all independent scene metric inputs and native bundles required')
    metric=None;layout_doc=None;layout_path=None
    need(sum(s.get(k) is not None for k in ('metric_constraints','metric_layout','adaptive_layout'))<=1,'choose one metric authoring mode, never multiple')
    speech_pending=bool(plan and any(a.get('verb') in ('speak','shout') for a in plan.get('actions',[])))
    if speech_pending:
        hold('source-speech-body','source speech needs exact independently reviewed body/visual treatment or a supported diegetic plan; diagnostic factory cannot accept raw disposition or erase dialogue. Continue on the registered narrator-body-review and narrator-disposition roles after current reviewed narration timing.')
    if common_plan and skels and not speech_pending:
        if s.get('adaptive_layout') is not None:
            from motion import layout_author as LA,layout_author_record as LAR
            spec=s['adaptive_layout'];need(type(spec) is dict and set(spec)=={'kit','props','rig_bindings'},'exact adaptive kit/prop/role roster refs required')
            refs={k:source_stage('adaptive-'+k,spec[k]) for k in sorted(spec)}
            def take(k):return raws[refs[k]['id']]
            pgeo=W.exact_json(take('props'),'prop geometry')
            need(type(pgeo) is dict and set(pgeo)=={'format','props'} and pgeo['format']=='metric-prop-geometry-1','invalid pinned prop geometry roster')
            binding=LAR.bindings(take('rig_bindings'),skbytes)
            metric,layout_doc,_=LA.compile(raws[pr['id']],take('kit'),pins=dict(plan=pr['sha256'],kit=refs['kit']['sha256']),skeletons=skbytes,rig_bindings=binding,prop_assets=pgeo['props'])
            args=['motion/layout_author.py','--inputs','{inputs}','--plan','plan','--kit',refs['kit']['id'],'--props',refs['props']['id'],'--output','{stage}/adaptive','--diagnostic']
            for actor,key in sorted(binding.items()):args+=['--rig',actor+'='+key+'='+skels[key]]
            stage('adaptive-constraints','layout',['plan',*rig_stages,*[v['stage'] for v in refs.values()]],args,[output('constraints','adaptive-constraints','adaptive/constraints.json'),output('adaptive-layout-proof','report','adaptive/layout.json'),output('adaptive-evidence','report','adaptive/receipt.json')])
            args=['motion/layout.py','--inputs','{inputs}','--plan','plan','--constraints','constraints','--output','{stage}/layout','--diagnostic']
            for k,i in sorted(skels.items()):args+=['--skeleton',k+'='+i]
            stage('layout','layout',['plan','adaptive-constraints',*rig_stages],args,[output('metric-layout','metric-layout','layout/layout.json'),output('layout-evidence','report','layout/receipt.json')]);layout_path='{out}/layout/layout.json'
            hold('adaptive-source','finite source-role placement is a numeric draft; independent geometry/source review required')
        elif s.get('metric_constraints') is not None:
            mr=source_stage('constraints',s['metric_constraints']);metric=json_candidate('metric-constraints',raws[mr['id']]);need(metric['plan_sha256']==pr['sha256'] and metric['plan_semantic_sha256']==plan['plan_sha256'],'stale metric constraints; factory never rebinds')
            layout_doc=ML.generate(raws[pr['id']],metric,skbytes)
            cp=typed('constraints','layout','metric-constraints',mr,outkind='data')
            args=['motion/layout.py','--inputs','{inputs}','--plan','plan','--constraints','constraints','--output','{stage}/layout','--diagnostic']
            for k,i in sorted(skels.items()):args+=['--skeleton',k+'='+i]
            stage('layout','layout',['plan','constraints',*rig_stages],args,[output('metric-layout','metric-layout','layout/layout.json'),output('layout-evidence','report','layout/receipt.json')]);layout_path='{out}/layout/layout.json'
        elif s.get('metric_layout') is not None:
            mr=source_stage('layout',s['metric_layout']);layout_doc=json_candidate('metric-layout',raws[mr['id']]);need(layout_doc['plan_sha256']==pr['sha256'] and layout_doc['plan_semantic_sha256']==plan['plan_sha256'],'stale metric layout; factory never rebinds')
            layout_path=typed('metric-layout','layout','metric-layout',mr,extra=['plan',*rig_stages])
        else:hold('layout','no exact authored metric regions, prop shapes, surfaces, positions or layout')
    else:hold('layout','missing sealed plan or complete explicit rig roster')
    stage_doc=None;motion_ready=False;elevated_steps=[];grounded_jumps=[];seat_cycles=[]
    if layout_doc is not None:
        actor_keys={p['skeleton'] for p in layout_doc['layout']['people'].values()};need(actor_keys==set(skels),'metric actor/rig roster differs')
        stage_doc=ST.from_plan(plan,layout_doc['layout'])
        if stage_doc['unresolved']:hold('motion','metric stage has unresolved geometry/actions: '+str(stage_doc['unresolved'][:6]))
        else:
            layout_sid='layout' if 'layout' in st_ids else 'metric-layout'
            worker=['motion/worker.py','--inputs','{inputs}','--diagnostic']
            stage('stage','layout',['plan',layout_sid],worker+['--mode','stage','--plan','plan','--layout','metric-layout','--output','{stage}/stage'],[output('metric-stage','stage','stage/stage.json'),output('stage-evidence','report','stage/receipt.json')])
            model=W.MODEL.resolve();model_ref=source_stage('segment-model',dict(path=str(model),sha256=sha(model.read_bytes())))
            args=worker+['--mode','motion','--plan','plan','--layout','metric-layout','--stage','metric-stage','--model',model_ref['id'],'--output','{stage}/motion']
            for k,i in sorted(skels.items()):args+=['--skeleton',k+'='+i]
            stage('motion','motion',['plan',layout_sid,'stage',*rig_stages,model_ref['stage']],args,[output('motion','motion','motion/motion.json'),output('motion-evidence','report','motion/receipt.json')]);motion_ready=True
            # Only the supported source head proxy is diagnosed; exact
            # eyes/physiology/visual and physical authority remain held.
            from motion import head_action_record as HEAD
            if any(a.get('verb') in ('look','notice','nod') for a in plan.get('actions',[])):
                try:HEAD.source_actions(plan,stage_doc)
                except (ValueError,KeyError,TypeError) as e:hold('head-action-proof','source head gesture unresolved: '+str(e)[:190])
                else:
                    stage('head-action-proof','motion',['plan',layout_sid,'stage','motion',*rig_stages,model_ref['stage']],['motion/head_action_record.py','--inputs','{inputs}','--output','{stage}/head-action','--diagnostic'],[output('head-action-proof','head-action-proof','head-action/proof.json')])
                    stages[-1]['inputs']=['plan','metric-layout','metric-stage','motion',*skels.values(),model_ref['id']]
                    hold('head-action-proof','diagnostic numerical head geometry only; actual eye/perception/physiology and visual source remain independent')

            from motion import passive_support as PSUP
            if PSUP.claims(plan):
                try:
                    need(PSUP.scope(plan,stage_doc.get(PSUP.PARAM,{})),'exact passive source support roster required')
                    PSUP.stage_record(stage_doc)
                except (ValueError,KeyError,TypeError,StopIteration) as e:hold('passive-support-proof','source passive support unresolved: '+str(e)[:190])
                else:
                    stage('passive-support-proof','motion',['plan',layout_sid,'stage','motion',*rig_stages,model_ref['stage']],['motion/passive_support_record.py','--inputs','{inputs}','--output','{stage}/passive-support','--diagnostic'],[output('passive-support-proof','passive-support-proof','passive-support/proof.json')])
                    stages[-1]['inputs']=['plan','metric-layout','metric-stage','motion',*skels.values(),model_ref['id']]
                    hold('passive-support-proof','draft exact finite static source geometry only; actual independent structural capacity/material/pressure/source and visual occlusion held')

            if any(a.get('verb')=='point' for a in plan.get('actions',[])):
                from motion import hand_point as HP
                try:
                    requests=[r for r in stage_doc['requests'] if r['verb']=='point']
                    need({r['id'] for r in requests}=={a['id'] for a in plan['actions'] if a['verb']=='point'},'exact source indicative point roster required')
                    for r in requests:HP.stage_record(stage_doc,r)
                except (ValueError,KeyError,TypeError,StopIteration) as e:hold('hand-point-proof','source fixture point unresolved: '+str(e)[:190])
                else:
                    stage('hand-point-proof','motion',['plan',layout_sid,'stage','motion',*rig_stages,model_ref['stage']],['motion/hand_point_record.py','--inputs','{inputs}','--output','{stage}/hand-point','--diagnostic'],[output('hand-point-proof','hand-point-proof','hand-point/proof.json')])
                    stages[-1]['inputs']=['plan','metric-layout','metric-stage','motion',*skels.values(),model_ref['id']]
                    hold('hand-point-proof','exact numerical noncontact indicative gesture to named benign fixture only; actual body/digit/material/source/visual authority remains held')

            if any(a.get('verb')=='bow' for a in plan.get('actions',[])):
                from motion import standing_bow as SB
                try:
                    requests=[r for r in stage_doc['requests'] if r['verb']=='bow']
                    need({r['id'] for r in requests}=={a['id'] for a in plan['actions'] if a['verb']=='bow'},'exact source standing bow roster required')
                    for r in requests:SB.stage_record(stage_doc,r)
                except (ValueError,KeyError,TypeError,StopIteration) as e:hold('standing-bow-proof','source standing bow unresolved: '+str(e)[:190])
                else:
                    stage('standing-bow-proof','motion',['plan',layout_sid,'stage','motion',*rig_stages,model_ref['stage']],['motion/standing_bow_record.py','--inputs','{inputs}','--output','{stage}/standing-bow','--diagnostic'],[output('standing-bow-proof','standing-bow-proof','standing-bow/proof.json')])
                    stages[-1]['inputs']=['plan','metric-layout','metric-stage','motion',*skels.values(),model_ref['id']]
                    hold('standing-bow-proof','exact diagnostic standing torso bow geometry only; independently calibrated inertia/torque/pressure and source visual performance remain held')

            if any(a.get('verb')=='wave' for a in plan.get('actions',[])):
                from motion import hand_wave as HW
                try:
                    requests=[r for r in stage_doc['requests'] if r['verb']=='wave']
                    need({r['id'] for r in requests}=={a['id'] for a in plan['actions'] if a['verb']=='wave'},'exact source wave roster required')
                    for r in requests:HW.stage_record(stage_doc,r)
                except (ValueError,KeyError,TypeError,StopIteration) as e:hold('hand-wave-proof','source hand wave unresolved: '+str(e)[:190])
                else:
                    stage('hand-wave-proof','motion',['plan',layout_sid,'stage','motion',*rig_stages,model_ref['stage']],['motion/hand_wave_record.py','--inputs','{inputs}','--output','{stage}/hand-wave','--diagnostic'],[output('hand-wave-proof','hand-wave-proof','hand-wave/proof.json')])
                    stages[-1]['inputs']=['plan','metric-layout','metric-stage','motion',*skels.values(),model_ref['id']]
                    hold('hand-wave-proof','exact diagnostic hand wave geometry only; independently calibrated force/material and source visual performance remain held')

            if any(r.get('verb')=='elevated_step' for r in stage_doc['requests']):
                stage('elevated-step-proof','motion',['plan',layout_sid,'stage','motion',*rig_stages,model_ref['stage']],['motion/elevated_step_record.py','--inputs','{inputs}','--output','{stage}/elevated-step','--diagnostic'],[output('elevated-step-proof','elevated-step-proof','elevated-step/proof.json')])
                stages[-1]['inputs']=['plan','metric-layout','metric-stage','motion',*skels.values(),model_ref['id']]
                from motion import elevated_step_force_work as EFW
                stage(EFW.KIND,'motion',['plan',layout_sid,'stage','motion',*rig_stages,model_ref['stage'],'elevated-step-proof'],[EFW.WORKER,EFW.KIND],[EFW.declaration(EFW.KIND)])
                stages[-1]['inputs']=['plan','metric-layout','metric-stage','motion',*skels.values(),model_ref['id'],'elevated-step-proof']
                hold(EFW.KIND,'exact draft contact pressure/force procurement only; independent source measurement and calibration remain owed')
                elevated_steps=['elevated-step-proof'];hold('elevated-step-proof','independent exact native solid/contact wrench is a diagnostic proof only; actual material/rig calibration and owner production authorization remain missing')

            if any(r.get('verb')=='grounded_jump' for r in stage_doc['requests']):
                stage('grounded-jump-proof','motion',['plan',layout_sid,'stage','motion',*rig_stages,model_ref['stage']],['motion/grounded_jump_record.py','--inputs','{inputs}','--output','{stage}/grounded-jump','--diagnostic'],[output('grounded-jump-proof','grounded-jump-proof','grounded-jump/proof.json')])
                grounded_jumps=['grounded-jump-proof'];hold('grounded-jump-proof','independent actual jump/contact/wrench proof is diagnostic only; owner physical calibration remains missing')

            if stage_doc.get('supported_posture',{}).get('spec',{}).get('mode')=='stand_sit_stand':
                stage('seat-cycle-proof','motion',['plan',layout_sid,'stage','motion',*rig_stages,model_ref['stage']],['motion/seat_cycle_record.py','--inputs','{inputs}','--output','{stage}/seat-cycle','--diagnostic'],[output('seat-cycle-proof','seat-cycle-proof','seat-cycle/proof.json')])
                seat_cycles=['seat-cycle-proof'];hold('seat-cycle-proof','independent complete seat cycle support/wrench is diagnostic only; actual chair volume and owner full force calibration remain held')

    width,height,sw=s.get('width'),s.get('height'),s.get('sensor_width_mm');camera_ready=False
    if motion_ready and type(width) is int and width>0 and type(height) is int and height>0 and type(sw) in (int,float) and math.isfinite(sw) and sw>0:
        stage('camera','camera',['plan','stage','motion',*rig_stages,*elevated_steps,*grounded_jumps,*seat_cycles],['motion/worker.py','--inputs','{inputs}','--mode','camera','--stage','metric-stage','--motion','motion','--output','{stage}/camera','--width',str(width),'--height',str(height),'--sensor-width-mm',str(sw),'--diagnostic'],[output('camera','camera','camera/camera.json'),output('camera-evidence','report','camera/receipt.json')]);camera_ready=True
    else:hold('camera','motion or explicit resolution/sensor metrics missing')
    if motion_ready and s.get('world_directives') is not None:
        wr=source_stage('world-directives',s['world_directives']);d=json_candidate('world-directives',raws[wr['id']])
        need(d['plan_sha256']==pr['sha256'] and d['stage_sha256']==sha(W.canon(stage_doc)+b'\n'),'world directives bound to different plan/stage; no rebind')
        typed('world-directives','world','world-directives',wr,outkind='data',extra=['plan','stage','motion'])
        base=['world/plan_world.py','--inputs','{inputs}','--plan','plan','--stage','metric-stage','--motion','motion','--directives','world-directives','--diagnostic']
        parents=['plan','stage','motion','world-directives',*elevated_steps]
        for sid,kind in [('actor-plan','actor-state-plan'),('air-roster','air-roster'),('air-spec','air-spec')]:
            extra=['air-roster'] if sid=='air-spec' else [];flag=['--roster','air-roster'] if extra else []
            stage(sid,'world',parents+extra,base+flag+['--emit',kind,'--output','{stage}/'+sid],[output(sid,kind,sid+'/'+kind+'.json')])
        for sid,mode,deps,kind in [('actor-tracks','actors',['plan','stage','motion','actor-plan'],'actor-state-tracks'),('air-tracks','air',['stage','motion','air-roster','air-spec'],'air-tracks')]:
            stage(sid,'world',deps,['world/track_worker.py','--inputs','{inputs}','--mode',mode,'--output','{stage}/'+sid],[output(sid,kind,sid+'/'+kind+'.json')])
        if camera_ready:
            deps=['plan','stage','motion','camera','actor-plan','actor-tracks','air-roster','air-spec','air-tracks']
            stage('prop-continuity','world',deps,['world/record_worker.py','--inputs','{inputs}','--mode','props','--output','{stage}/prop-continuity','--diagnostic'],[output('prop-continuity','prop-continuity','prop-continuity/prop-continuity.json')])
            stages[-1]['inputs']=['plan','metric-stage','motion','camera','actor-plan','actor-tracks','air-roster','air-spec','air-tracks']
        else:hold('prop-continuity','exact native camera or world state unavailable; no offscreen prop transfer assumption')
        hold('world-source-proof','independent signed source/material evidence required; supplied directives are not approved')
    else:hold('world','no exact authored actor condition/intent, prop handling, material/exposure and world-event directives')
    if 'air-spec' in st_ids and s.get('wind_authoring') is not None:
        w=source_stage('wind-authoring',s['wind_authoring']);wind=json_candidate('wind-authoring',raws[w['id']])
        from world import wind_adapter
        need(wind.get('field_sha256')==wind_adapter.digest(d['air']['field']) and isinstance(wind.get('motion_sha256'),str) and HEX.fullmatch(wind['motion_sha256']),'wind source is not bound to exact supplied native field and measured motion')
        typed('wind-authoring','world','wind-authoring',w,outkind='data',extra=['motion','air-spec'])
        for sid,name,extra in [('wind-source','wind.json',[]),('wind-contract','wind-contract.json',['wind-source']),('wind-pin','wind-pin.json',['wind-source','wind-contract']),('wind-field','wind-field.json',['air-tracks','wind-source','wind-contract','wind-pin'])]:
            stage(sid,'world',['motion','air-spec','wind-authoring',*extra],['world/wind_worker.py','--inputs','{inputs}','--emit',sid,'--output','{stage}/'+sid],[output(sid,sid,sid+'/'+name)])
    else:hold('wind','no explicit motion/field-bound wind authoring; never infer calm or a gust')
    if s.get('precipitation_authoring') is not None:
        from world import precipitation_coordinator as PPA
        wr=source_stage('precipitation-author-source',s['precipitation_authoring'])
        if plan is None or pair is None:
            hold('precipitation-authoring','exact independently registered source reading and sealed plan required for weather authoring')
        else:
            PPA.author(W.canon(plan['source'],ascii=False),W.canon(comparison['reading'],ascii=False),raws[pr['id']],raws[wr['id']])
            stage(PPA.AUTH,'world',[wr['stage'],'source-normalization','reading-normalization','plan'],[PPA.WORKER,PPA.AUTH],[PPA.declaration(PPA.AUTH,PPA.AUTH)])
            stages[-1]['inputs']=[wr['id'],'story-source','story-reading','plan']
            if motion_ready and 'wind-field' in st_ids:
                deps=['source-normalization','reading-normalization','plan','motion','wind-source','wind-contract','wind-pin','wind-field']
                select=['story-source','story-reading','plan','motion','wind-source','wind-contract','wind-pin','wind-field']
                for mode,last in [(PPA.PR.SPEC,PPA.AUTH),(PPA.PR.TRACK,PPA.PR.SPEC)]:
                    stage(mode,'world',deps+[last],[PPA.WORKER,mode],[PPA.declaration(mode,mode)])
                    stages[-1]['inputs']=select+[last]
                mode=PPA.PPE.KIND
                stage(mode,'world',deps+[PPA.PR.SPEC,PPA.PR.TRACK,'stage',*skels.values()],[PPA.WORKER,mode],[PPA.declaration(mode,mode)])
                stages[-1]['inputs']=select+[PPA.PR.SPEC,PPA.PR.TRACK,'metric-stage',*skels.values()]
                hold(mode,'exact numeric weather transport/exposure is diagnostic; actual finite interception/wetting/material dynamics, environmental camera, source and optical evidence remain unproved')
                stage('weather-source-state-effects','world',['source-normalization','reading-normalization','plan',PPA.PR.TRACK,PPA.PPE.KIND],['world/record_worker.py','--inputs','{inputs}','--mode','source-state','--output','{stage}/weather-source-state','--diagnostic'],[output('weather-source-state-effects','source-state-effects','weather-source-state/source-state-effects.json')])
                stages[-1]['inputs']=['story-source','story-reading','plan',PPA.PR.TRACK,PPA.PPE.KIND]

            else:hold('precipitation-tracks','exact current native motion and authored canonical wind chain required; no guessed wind or water')
    elif plan and any(e.get('field') in ('precipitation','residual_water') for e in plan.get('reader',{}).get('source_effects',[])):
        hold('precipitation-authoring','source weather requires explicit finite collector/material/flux author input; no guessed rain or runoff')
    if motion_ready and intent and (intent['narration']=='wordless' or narration_ready):
        deps=['plan','stage','motion','audio-intent']+(['narration'] if narration_ready else [])
        if narration_ready:deps += [r['stage'] for r in rr] # exact narration parents independently visible to shot worker
        stage('shots','planning',deps,['finish/shot_plan.py','--inputs','{inputs}','--output','{stage}/shot-plan'],[output('shots','shot-plan','shot-plan/shots.json')])
        stage('exposure','animation',['motion','shots','plan'],['finish/xsheet.py','build-native','{out}/motion/motion.json','{out}/shot-plan/shots.json',plan_path,'{stage}/xsheet.json'],[output('xsheet','xsheet','xsheet.json')]);stages[-1]['inputs']=['motion','shots','plan']
    else:hold('shots','motion or explicit exact narration/wordless intent missing')
    if camera_ready and 'exposure' in st_ids:
        stage('picture','compositing',['motion','camera','exposure',*rig_stages],['finish/layerplan.py','build','{out}/motion/motion.json','{out}/camera/camera.json','{out}/xsheet.json','{stage}/layerplan.json',str(width),str(height),*rig_paths],[output('layerplan','picture-plan','layerplan.json')])
    else:hold('picture','camera or exposure plan missing')
    if 'shots' in st_ids:
        # Diagnostic metadata planning can proceed without authored wind.
        # The soundplan's SP-03 still holds missing wind; never infer calm.
        # The production contract continues requiring all four wind roles.
        wind_roles=['wind-source','wind-contract','wind-pin','wind-field'] if 'wind-field' in st_ids else []
        wind_args=['{out}/wind-source/wind.json','{out}/wind-pin/wind-pin.json','{out}/wind-contract/wind-contract.json'] if wind_roles else []
        stage('sound','sound',['motion','shots',*rig_stages,*wind_roles],['finish/soundplan.py','build','{out}/motion/motion.json','{out}/shot-plan/shots.json','{stage}/soundplan.json',*wind_args,*rig_paths],[output('soundplan','sound-plan','soundplan.json')])
        if not wind_roles:
            hold('sound-wind-input','diagnostic contact and narration cue metadata only; no independent wind field, calm, silence, environmental acoustic placement or production sound inferred')
        # A native sound plan alone cannot inventory source dialogue, quiet
        # actions, room/air, material obligations, or missing causal foley.
        # Existing editorial worker is independently replayed and draft-only.
        # Offline source rederive works only for an offline-rules plan.
        if plan is not None and (pair is not None or plan['reader']['worker']=='offline-rules'):
            eddeps=['source-normalization','plan','stage','motion','shots','audio-intent','sound',*wind_roles,*skels.values()]
            edinputs=['story-source','plan','metric-stage','motion','shots','audio-intent','soundplan',*wind_roles,*skels.values()]
            if pair is not None:eddeps.append('reading-normalization');edinputs.append('story-reading')
            stage('sound-editorial','sound',eddeps,['finish/sound_editorial.py','--inputs','{inputs}','--output','{stage}/sound-editorial','--diagnostic'],[output('sound-editorial','sound-editorial','sound-editorial/sound-editorial.json')])
            stages[-1]['inputs']=edinputs
            hold('sound-editorial-review','actual source acoustic, foley/material, ambience and speaker evidence remains independent; diagnostic does not establish audible cues')
        else:hold('sound-editorial','source reader and native sound plan cannot establish exact source event ledger')
    else:
        hold('sound','exact native shot plan unavailable')
        hold('sound-editorial','exact native sound plan/clock unavailable; source dialogue and acoustic obligations remain unresolved')
    for dept,why in [('design','approved source-linked character/prop/environment sheets, articulation and palettes'),('background','approved location layout/plates and world source evidence'),('drawing','approved typed asset pack, guides, drawing jobs and independent image returns'),('visual-qc','independent observers/reviewer for actual frame anatomy, geometry, continuity and art'),('render','authorized renderer and approved exact layer stack'),('audio-master','authorized sound cue assets, listening proof and approved narration'),('final','verified film assembly, sequence/shot gates and owner playback/source/release signatures')]:
        hold(dept,why)
    # Actual registered capability/demand roster runs from current exact
    # source/plan/stage and independent reader pair (if supplied).
    capdeps=[sr['stage']];capargs=['studio/capability_record.py','--inputs','{inputs}','--source',sr['id'],'--mode',src['format'],'--output','{stage}/capability','--diagnostic']
    if plan is not None and 'plan' in st_ids:capdeps+=['plan'];capargs+=['--plan','plan']
    if 'stage' in st_ids:capdeps+=['stage'];capargs+=['--stage','metric-stage']
    for r in pairrefs+([reviewref] if reviewref else []):capdeps.append(r['stage']);capargs+=['--reader',r['id']]
    stage('capability','planning',capdeps,capargs,[output('capability','capability-preflight','capability/capability.json')])
    from studio import capability_preflight as CP
    pair_sha=CP.sha(CP.canonical(dict(responses=[CP.sha(x) for x in pair['responses']],register=pair['register'],**({'review':pair['review']} if 'review' in pair else {})))) if pair else None
    cap=CP.probe(raws[sr['id']],sr['sha256'],src['format'],plan_raw=raws[pr['id']] if plan else None,plan_sha256=pr['sha256'] if plan else None,pair=pair,pair_sha256=pair_sha,stage_raw=W.canon(stage_doc)+b'\n' if stage_doc else None,stage_sha256=CP.sha(W.canon(stage_doc)+b'\n') if stage_doc else None)
    project=dict(name=s['name'],fps=fps,source=dict(origin='caller-pinned factory source '+sr['sha256'],note='diagnostic only; no release permission granted'),stages=stages)
    return dict(format='project-factory-report-1',spec_sha256=spec_sha256,production_blocking=True,status='DIAGNOSTIC_GRAPH_ONLY',project=project,department_orders_sha256=order_hash,capability=cap,holds=holds,inputs=inputs,stage_ids=[r['id'] for r in stages])

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='cmd',required=True)
    c=sub.add_parser('create');c.add_argument('--spec',type=Path,required=True);c.add_argument('--spec-sha256',required=True);c.add_argument('--project-out',type=Path,required=True);c.add_argument('--report-out',type=Path,required=True)
    a=sub.add_parser('adopt');a.add_argument('--inputs',required=True);a.add_argument('--source',required=True);a.add_argument('--sha256',required=True);a.add_argument('--kind',required=True);a.add_argument('--output',required=True);a.add_argument('--bound',action='append',default=[]);a.add_argument('--story');a.add_argument('--source-mode');a.add_argument('--reader',action='append',default=[]);a.add_argument('--reading-review')
    ns=p.parse_args(argv)
    try:
        if ns.cmd=='adopt':
            bound=[tuple(x.split('=',1)) for x in ns.bound];adopt(ns.inputs,ns.source,ns.sha256,ns.kind,ns.output,bound=bound,source_mode=ns.source_mode,story_id=ns.story,pair_ids=ns.reader,review_id=ns.reading_review);return 0
        po=ns.project_out.resolve();ro=ns.report_out.resolve();need(po!=ro and po.parent==ro.parent and not po.exists() and not ro.exists(),'output paths must be distinct new files in same project folder')
        report=create(ns.spec.read_bytes(),ns.spec_sha256,po.parent);created=[]
        try:
            with po.open('xb') as f:f.write(canon(report['project']));created.append(po)
            RUN.load(po,None)
            with ro.open('xb') as f:f.write(canon(report));created.append(ro)
        except BaseException:
            for p in created:p.unlink(missing_ok=True)
            raise
        return 0
    except (ValueError,TypeError,KeyError,AttributeError,OSError,RUN.Invalid) as e:print('REFUSED:',e,file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
