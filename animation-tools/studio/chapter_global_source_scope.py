"""Exact whole canonical chapter editorial source scope, not an AV admission.

Only ordinary current chapter-origin local source plans and their approved
metric/runtime source evidence are inputs. The independently reproduced
natural schedule is not a measured narrator clock or shared physical world.
Actual source panel authority belongs to the current registered CILM gate.
"""
from collections import Counter
from pathlib import Path
from manifest import Manifest
from motion import chapter_scene_runtime as RT,chapter_scene_local_metric as LM,worker as W
from plan import chapter_scene_intrinsic_metric_work as M,chapter_scene_native as CN,planner as PP,schema as X
from narration import chapter_scene_timing as NT,chapter_scene_narration_record as NR
from studio import chapter_scene_ordinary as OP,media_authority as MA,role_output as RO
from finish import production_cels as PC,production_cel_worker as CW
from world import precipitation_coordinator as TREE
MODE=KIND='approved-chapter-global-source-scope';RULES=KIND+'-1';WORKER='studio/chapter_global_source_scope.py'
need=PC.need
RATES=(24,48,60)
def declaration(i):
    need(PC.AD.ident(i),'invalid exact whole chapter source scope ID');return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):
    c=Counter(kinds);n=c.pop('plan-2',0)
    return n>=1 and c==Counter({M.KIND:1,RT.PLAN:n})
def pin(rec,i):return PC.pin(rec[i][1])
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact canonical chapter source role')
def docpin(d,p,k,lf=True):
    need(p['kind']==k and p['sha256']==W.sha(W.canon(d)+(b'\n' if lf else b'')),'stale or foreign exact chapter source role '+k)
def schedule_scope(q,source,reading,work):
    """Pure exact naturally scheduled or independently reviewed original
    narrator editorial clock. A record shape is not actual PCM/reviewer
    proof; live callers separately require current actual CNTR gate.
    """
    P=PP.make(source,reading=reading,delivery_rates=RATES)
    rec=work.get('narration_record')
    if rec is None:
        need('narration_timing' not in work and work['clock']['authority']=='NEW_NATURAL_LOCAL_PROPOSAL_NOT_MEASURED_NARRATION','foreign/missing natural chapter source clock')
        return P,CN.propose_schedule(P,reading,q),None
    pp=work['narration_timing'];docpin(rec,pp,NR.NARRATOR)
    need(rec['work']==work['source_work'] and rec['source_event']==work['source_event'] and work['clock']['authority']==NT.MEASURED,'foreign exact current chapter narrator source authority')
    sched=NT.schedule_from_reviewed(q,source,reading,rec)
    n=sched['new_frames'];t=rec['timing'];need(t['global_pcm_samples']==[0,n*2000] and t['global_native_range']==[0,n*10] and rec['original_pcm']['samples_per_channel']==n*2000,'foreign exact original narrator measured editorial endpoints')
    return P,sched,dict(pin=pp,timing_sha256=t['timing_sha256'],authority=NT.MEASURED,global_frames=[0,n],global_native_range=[0,10*n],global_pcm_samples=[0,2000*n],original_pcm=rec['original_pcm'],actual_local_audio_verified=False)

def scope(q,source,reading,work,wp,locals):
    """Pure independent numeric scope. A pure result never verifies a live
    source grant or independent human/art/narration evidence.
    """
    docpin(work,wp,M.KIND)
    need(work['format']==M.RULES and work['origin']=='canonical-chapter-panels' and work['production_release'] is False and work['metric_placement'] is False and work['physical_verified'] is False and work['scope_sha256']==X.sha({k:v for k,v in work.items() if k!='scope_sha256'}),'foreign exact canonical chapter source work')
    need(q['request_sha256']==work['request_sha256'],'foreign canonical chapter request')
    P,sched,narration=schedule_scope(q,source,reading,work)
    ordered=[s['scene'] for s in sched['scenes']]
    need(ordered and len(set(ordered))==len(ordered) and not sched['unresolved'] and work['schedule_sha256']==sched['schedule_sha256'] and work['source_plan_sha256']==P['plan_sha256'] and [j['scene'] for j in work['scenes']]==ordered,'incomplete/foreign canonical chapter schedule')
    need(work['clock']==dict(plan_fps=24,native_hz=[240,1],new_plan_frames=sched['new_frames'],exports=sched['exports'],authority=NT.MEASURED if narration is not None else 'NEW_NATURAL_LOCAL_PROPOSAL_NOT_MEASURED_NARRATION'),'foreign exact chapter global source clock')
    need([x['scene'] for x in locals]==ordered and len(ordered)==len(locals),'missing, duplicated or reordered ordinary canonical chapter local plan')
    rows=[];units=[];panels=[];events=[];cursor=0;pins=set()
    for i,(x,n) in enumerate(zip(locals,sched['scenes'])):
        need(set(x)=={'scene','runtime','runtime_pin','metric','metric_pin','plan','plan_pin'},'foreign local chapter role shape')
        r,rp,m,mp,p,pp=[x[k] for k in ('runtime','runtime_pin','metric','metric_pin','plan','plan_pin')]
        docpin(r,rp,RT.PLAN);docpin(m,mp,LM.RETURN);docpin(p,pp,'plan-2',False)
        need(not pins&{rp['id'],mp['id'],pp['id']} and len({rp['id'],mp['id'],pp['id']})==3,'duplicate ordinary local source role');pins|={rp['id'],mp['id'],pp['id']}
        j,l=LM.local_scope(q,source,reading,work,x['scene'])
        need(p==OP.plan_scope(q,source,reading,work,wp,m,mp,r,rp,work['source_event'])==l['plan'],'ordinary current chapter plan is not exact independently replayed local source projection')
        a,b=j['global_frames'];need(a==cursor<b and j['local_native_range']==[0,(b-a)*10] and p['timing']['frames']==b-a and all(a*k%24==b*k%24==0 for k in RATES),'wrong global editorial or local native clock')
        binding=r['scope'].get('narration_clock_binding')
        if narration is None:need(binding is None,'natural local chapter plan cannot carry timed narration binding')
        else:need(binding==dict(pin=narration['pin'],timing_sha256=narration['timing_sha256'],authority=NT.MEASURED,global_frames=j['global_frames'],local_native_range=j['local_native_range'],actual_local_audio_verified=False),'foreign current timed chapter local runtime binding')
        cursor=b;units+=j['source_units'];panels+=j['source_panels'];events+=j['source_events']
        rows.append(dict(**({'narration_clock_binding':binding} if narration is not None else {}),scene=j['scene'],canonical_location=j['canonical_location'],location_source_entity=j['location_source_entity'],source_units=j['source_units'],source_events=j['source_events'],source_panels=j['source_panels'],source_panel_roles=j['source_panel_roles'],source_action_map=j['source_action_map'],source_shots=j['shots'],source_occurrences=l['identity'],plan=pp,runtime=rp,metric_return=mp,local_plan_sha256=p['plan_sha256'],original_global_frames=j['original_global_frames'],global_frames=[a,b],global_native_range=[10*a,10*b],local_native_range=[0,10*(b-a)],local_native_samples=10*(b-a)+1,local_terminal_i=10*(b-a),exports={str(k):[a*k//24,b*k//24] for k in RATES},global_samples=[2000*a,2000*b],local_samples=[0,2000*(b-a)],physical_transport=None,visual_verified=False,narration_timing_verified=False))
    need(cursor==sched['new_frames'] and len(set(units))==len(units) and len(set(events))==len(events) and len(set(panels))==len(panels),'duplicate/overlap chapter source units/events/panels')
    wanted=[x['panel'] for x in q['chapter_context']['panels'] if not x['credit_only']]
    excluded=[x['panel'] for x in q['chapter_context']['panels'] if x['credit_only']]
    need(panels==wanted and set(panels).isdisjoint(excluded),'missing, reordered or non-story canonical source panel')
    need(units==[x['unit'] for x in q['chapter_context']['reader_unit_map'] if x['panel'] in wanted],'canonical reader unit-to-story-panel mapping omitted or reordered')
    need(events==[x['event'] for x in P['actions'] if x['role']=='told'],'chapter source event inventory omitted or reordered')
    cross=[]
    for e in sched['edits']:
        need(e['diegetic_elapsed'] is None and e['transport'] is None,'natural schedule cannot assert physical or temporal transit')
        cross.append(dict(e,global_native_i=e['at_frame']*10,global_sample=e['at_frame']*2000,actual_transition_verified=False))
    return CN.sealed(dict(**({'narration_timing':narration['pin'],'narration_clock_binding':narration,'original_narrator_clock_verified':False} if narration is not None else {}),format=RULES,origin='canonical-chapter-panels',authority='EXACT_CANONICAL_CHAPTER_EDITORIAL_SOURCE_ONLY_NOT_NARRATOR_OR_AV_APPROVAL',source_work=wp,source=work['source'],normalized=work['normalized'],reading=work['reading'],chapter_record=work['chapter_record'],source_event=work['source_event'],series=work['series'],chapter=work['chapter'],request_sha256=q['request_sha256'],source_scene_scope_sha256=work['source_scene_scope_sha256'],schedule_sha256=sched['schedule_sha256'],clock=work['clock'],global_frames=[0,cursor],global_native_range=[0,10*cursor],global_samples=[0,2000*cursor],exports=sched['exports'],canonical_panels=panels,credit_only_panels=excluded,source_units=units,source_events=events,scenes=rows,cuts=cross,current_source_scope_verified=False,source_panel_coverage_verified=False,upstream_panel_coverage_claim=work['actual_source_coverage_verified'],narration_timing_verified=False,physical_verified=False,visual_verified=False,production_release=False,separate_required=['CURRENT_INDEPENDENT_MEASURED_NARRATOR_TIMING_OR_EXACT_WORDLESS_SOURCE','CURRENT_LOCAL_PHYSICAL_AND_WORLD_STATE_PLUS_CROSS_CUT_REVIEW','CURRENT_INDEPENDENT_LOCAL_AND_WHOLE_SOURCE_VISUAL_AUDIO_AND_FINAL_PLAYBACK']),'scope_sha256')
def selected(rec,i):return {j for j in PC.selected(rec[i][1]) if rec[j][1]['kind']!='code'}
def producer(c,i,worker,mode,o):
    hits=[s for s in c.project['stages'] if s.get('run')==['{py}',worker,mode] and s.get('makes')==[o] and not s.get('diagnostic')]
    need(len(hits)==1 and o['id']==i,'wrong exact current chapter source producer '+i);return hits[0]
def derive(m,c,rec,s,g):
    from gateset import Ctx
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code']
    need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and all(a['draft'] is False for _,a in rec.values()),'exact non-draft canonical chapter work and every local runtime/ordinary plan directly selected')
    need(m.source_ok(),'current exact chapter source grant required');PC.approved(c,m,ids)
    wi=next(i for i in ids if rec[i][1]['kind']==M.KIND);o=M.declaration(wi);producer(c,wi,M.WORKER,M.MODE,o)
    with MA.stage_scope(m,c.project,M.MODE,o):
        PC.wait([f['verdict'] for f in M.gate(Ctx(c.root,c.project,rec[wi][0],m=m,id=wi))]==['PASS'],'current independent canonical chapter source panel work gate held')
        work=read(rec,wi)
    MA.active(MODE);need(work['source_event']==m.d['source']['event'] and work['actual_source_coverage_verified'] is True,'current actual canonical source panel coverage missing')
    if 'narration_record' in work:
        np=work['narration_timing'];ni=np['id'];need(ni in selected(rec,wi) and pin(rec,ni)==np,'missing exact direct current approved original chapter narrator input')
        no=NR.declaration(NR.NARRATOR,ni);producer(c,ni,NR.WORKER,NR.NARRATOR,no)
        with MA.stage_scope(m,c.project,NR.NARRATOR,no):
            PC.wait([f['verdict'] for f in NR.gate(Ctx(c.root,c.project,rec[ni][0],m=m,id=ni))]==['PASS'],'current independent original chapter narrator clock gate held')
            need(read(rec,ni)==work['narration_record'],'foreign exact current original chapter narrator timing')
        MA.active(MODE)
    for k in ('source','normalized','reading','chapter_record'):
        p=work[k];need(p['id'] in rec and p['id'] in m._upstream(wi) and pin(rec,p['id'])==p,'foreign current chapter cohort '+k)
    q=read(rec,work['source']['id'])['request'];S=read(rec,work['normalized']['id']);R=read(rec,work['reading']['id'])
    rtids={i for i in ids if rec[i][1]['kind']==RT.PLAN};by={}
    for pi in [i for i in ids if rec[i][1]['kind']=='plan-2']:
        parents=selected(rec,pi);need(len(parents)==1,'ordinary chapter plan must directly select exact runtime')
        ri=next(iter(parents));need(ri in rtids,'chapter ordinary plan uses guard-only or foreign runtime')
        producer(c,pi,OP.WORKER,OP.PLAN,OP.declaration(OP.PLAN,pi));OP.prior(c,m,rec,pi,OP.PLAN)
        RT.prior_gate(c,m,rec,ri,RT,RT.PLAN)
        MA.active(MODE);r=read(rec,ri);mi=r['scope']['metric_return']['id'];need(mi in rec and mi in m._upstream(ri) and pin(rec,mi)==r['scope']['metric_return'] and r['scope']['work']==pin(rec,wi),'foreign exact chapter runtime metric/work ancestor')
        sid=r['scope']['scene'];need(sid not in by,'duplicate chapter local ordinary source lane')
        by[sid]=dict(scene=sid,runtime=r,runtime_pin=pin(rec,ri),metric=read(rec,mi),metric_pin=pin(rec,mi),plan=read(rec,pi),plan_pin=pin(rec,pi))
    want=[j['scene'] for j in work['scenes']];need(set(by)==set(want) and {x['runtime_pin']['id'] for x in by.values()}==rtids,'missing/extra canonical chapter scene or runtime proof')
    d=scope(q,S,R,work,pin(rec,wi),[by[i] for i in want])
    extra={'original_narrator_clock_verified':True} if 'narration_record' in work else {}
    return CN.sealed(dict({k:v for k,v in d.items() if k!='scope_sha256'},current_source_scope_verified=True,source_panel_coverage_verified=True,**extra),'scope_sha256')
def declared_scope(project,o,s,g,rec):
    hits=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,MODE] and st.get('makes')==[o] and not st.get('diagnostic')]
    need(o==declaration(o['id']) and len(hits)==1 and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact canonical chapter global source declaration')
    return hits[0]
def stage_metadata(m,root,project,s,g,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit separately signed private chapter source read required');MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,s,g);declared_scope(project,declared,s,g,rec)
    d=derive(live,c,rec,s,g);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,s,g);need(re==rec and derive(n,ct,re,s,g)==d and n.d==live.d,'current canonical chapter global source scope changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'global chapter metadata bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as REC
    return REC.build(MODE,False,declared,b,rec,s,g)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,why):return [dict(rule='CGSS-01',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:250],expected='exact independent current canonical chapter panel/event local ordinary source and common editorial clock, no narration/physical/visual/release',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='current independently reviewed canonical source work and every local plan',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(a['kind']==KIND and a['draft'] is False,'exact non-draft global chapter source scope required');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec)
        rel=Path(a['path']);need(rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==Path(o['path']).parts and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'foreign exact current global chapter output path')
        d=derive(m,c,{i:r for i,r in rec.items() if i!=c.id},s,g)
        need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'current canonical chapter source scope changed')
        return row('PASS','exact current whole canonical chapter source and local editorial plan clock; independent measured narration/world/visual/final evidence separate')
    except (PC.Hold,MA.Refused) as e:return row('NEEDS REVIEW',e)
    except Exception as e:return row('FAIL',e)
REGISTRY=[dict(id='CGSS-01',family='chapter-global-source-scope',department='director',purpose='exact canonical current chapter panel/event and all local ordinary source editorial clock; no AV or physical approval',applies_to=['studio'],checker=WORKER+':gate',inputs=[M.KIND,RT.PLAN,'plan-2'],unit='artifact',tolerance='exact',tolerance_source='current approved source panel mapping and independently reviewed source-local plans',severity='blocking',controls=[],no_control_reason='actual independently approved current chapter art/metric/local source gates and scoped approval not available; numeric fixtures are not source authority',faults=['chapter_global_source_scope:test_two_canonical_source_clocks_and_faults','chapter_global_source_scope:test_private_scope_refuses_before_read'])]
