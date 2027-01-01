"""Independent source-grounded whole visual-film review for exact ordinary
prop candidate and independently decoded visual-only clips. No final audio,
final MOV authority, observer invocation, signing, renderer or release.

A source-grounded human may judge visible storytelling, composition and
continuity while a separate blind observer measures actual part/mask evidence.
The human sees exact authorized source + actual playback, not renderer labels.
A signature is an attestation, not algorithmic proof of reviewer attention."""
from pathlib import Path
from types import MappingProxyType
from fractions import Fraction
from finish import production_cels as PC,production_cel_worker as CW
from render import ordinary_prop_scene_bridge as B,ordinary_prop_proof as PP,ordinary_prop_amodal as OPA,raster_provenance as RPV,proof_on_record as RP
from film import semantic_on_record as SO,ordinary_prop_visual_video as VV
from motion import worker as W
from studio import media_authority as MA,signer as SG
from assets import historical_character_archive as HA
from grey3d.motion3_clock import MotionClock
JOB='ordinary-prop-visual-story-jobs';REVIEW='ordinary-prop-visual-story-review'
RULES='ordinary-prop-visual-story-review-1';WORKER='render/ordinary_prop_visual_story_review.py'
HUMAN='ordinary-prop-whole-visual-review';HUMAN_RULE=HUMAN+'-1'
METHOD='INDEPENDENT_ACTUAL_VISUAL_PLAYBACK_AND_AUTHORIZED_SOURCE_COMPARISON'
MODES=(JOB,REVIEW);MAX_UNITS=250000;MAX_FRAMES=60000
# Only an independently qualified, explicitly shipped production human
# reviewer may attest actual artistic source/playback review. No test list,
# provider name, renderer self-certification or applicant-defined enrollment.
REVIEWERS=MappingProxyType({})
need=PC.need;wait=PC.wait
def declaration(mode,id):
    need(mode in MODES and PC.AD.ident(id),'foreign exact visual story declaration');return dict(id=id,kind=mode,path=id+'/'+mode+'.json')

def job_roles(rec,selected):
    g={}
    for i in selected:
        if rec[i][1]['kind']!='code':g.setdefault(rec[i][1]['kind'],[]).append(i)
    required=B.COMMON|{B.FRAME,VV.MODE,'plan-2','shot-plan'}
    need(set(g)==required and all(len(g[k])==1 for k in B.COMMON|{'plan-2','shot-plan'}) and g[B.FRAME] and len(g[VV.MODE])==3,'exact common source/candidate, complete all-rate scene frames/clips and original source plan/shot roles required')
    return g

def compile_units(plan,shots,request,motion,camera,picture,candidate,frame_rows,visuals,*,batch=12):
    """Pure exact source/shot/clock and composite-review questions. No actual
    reviewer or media witness inferred from this numerical roster."""
    need(type(batch) is int and 1<=batch<=24,'bounded review batch')
    need(candidate['kind']==PP.CANDIDATE and candidate['format']==PP.RULES and set(candidate['rates'])==set(request['rates'])==set(visuals)=={'24','48','60'},'distinct complete whole-prop candidate and exact visual rate roster required')
    need(picture['size']==request['size']==candidate['size'] and [dict(id=v['id'],i=v['i']) for v in picture['shots']]==[dict(id=v['id'],i=v['i']) for v in shots['shots']] and set(camera['samples'])=={s['id'] for s in shots['shots']},'foreign exact picture/camera/shot scope')
    clock=MotionClock.from_motion(motion);out=[];per={};seen_pins=set()
    for rate in (24,48,60):
        r=str(rate);ticks=list(clock.full_export(rate));need(0<len(ticks)<=MAX_FRAMES,'bounded complete native rate');a=candidate['rates'][r];q=request['rates'][r]['frames'];need(len(a)==len(q)==len(ticks),'missing actual candidate frames')
        records=[]
        for n,(v,z,i) in enumerate(zip(a,q,ticks)):
            need((v['n'],v['i'],v['shot'])==(n,i,z['shot']) and (z['n'],z['i'])==(n,i) and all(type(x) is int for x in (v['n'],v['i'],z['n'],z['i'])),'foreign native candidate clock/cut')
            need([v['width'],v['height']]==candidate['size'] and v['time']==[clock.time(i).numerator,clock.time(i).denominator] and PC.hx(v['image_sha256']) and PC.hx(v['decoded_bgr_sha256']),'foreign actual candidate frame identity')
            cam=[w for w in camera['samples'][z['shot']] if w['i']==i];need(len(cam)==1,'missing/duplicate exact current camera sample')
            f=frame_rows.get((r,n));need(f and f['clock']==dict(shot=z['shot'],frame=n,i=i,fps=[rate,1]) and f['image_sha256']==v['image_sha256'] and f['decoded_bgr_sha256']==v['decoded_bgr_sha256'] and f['camera_sha256']==PC.digest(cam[0]),'current independently measured full scene frame/camera differs')
            need(f['proof']['kind']==B.FRAME and f['proof']['id'] not in seen_pins,'foreign/duplicate independent frame proof');seen_pins.add(f['proof']['id'])
            records.append(dict(n=n,i=i,shot=z['shot'],image_sha256=v['image_sha256'],decoded_bgr_sha256=v['decoded_bgr_sha256'],frame_proof=f['proof'],camera_sha256=f['camera_sha256'],source_scope_sha256=f['source_scope_sha256']))
        clip=visuals[r];need(clip['kind']==VV.MODE,'foreign rate visual clip role')
        def unit(u):
            lo,hi=u['frames'];need(type(lo) is type(hi) is int and 0<=lo<hi<=len(records),'semantic unit native frame coverage outside current candidate')
            frame_ids=list(range(lo,hi));need(all(records[n]['shot']==u['shot'] for n in frame_ids),'source semantic unit crosses an undeclared cut')
            if u['kind']=='cut-continuity':
                need(lo>0 and records[lo-1]['shot']!=u['shot'],'cut-continuity lacks actual prior shot')
                frame_ids=[lo-1,*frame_ids]
            x=dict(u,id=f'{r}:{u["id"]}',visual_clip=clip,frame_ids=frame_ids,frame_roster_sha256=PC.digest([records[n] for n in frame_ids]))
            x['scope_sha256']=PC.digest(x);out.append(x);need(len(out)<=MAX_UNITS,'bounded complete whole visual review unit roster')
        for u in SO.scope(plan,shots,request,motion,rate):unit(u)
        # Separate complete composite review over every actual frame, including
        # background/prop ordering, occlusion, edges, color and intended hold.
        # No one screenshot can satisfy an entire shot or another rate.
        for sh in shots['shots']:
            a0,b0=sh['i'];start,end=a0//clock.export_step(rate),b0//clock.export_step(rate)
            for lo in range(start,end,batch):
                hi=min(end,lo+batch)
                unit(dict(id=f'{sh["id"]}/composite/{lo}-{hi}',kind='actual-composite',entity=sh['id'],shot=sh['id'],rate=rate,frames=[lo,hi],native=[records[lo]['i'],records[hi-1]['i']+clock.export_step(rate)],why='inspect every actual decoded frame for connected limbs/prop attachment, actor/prop/background identity, correct occlusion and depth ordering, palette/light, no holes, edge defects, missing props/objects, unwanted artifacts, camera and authored exposure continuity; review source and actual motion, never just renderer labels'))
        per[r]=dict(visual_clip=clip,frames=len(records),frame_roster_sha256=PC.digest(records),composite_batches=sum(u['kind']=='actual-composite' and u['rate']==rate for u in out))
    need(set(frame_rows)=={(r,n) for r,k in per.items() for n in range(k['frames'])},'unused or foreign actual scene frame evidence')
    need(len({u['id'] for u in out})==len(out),'duplicate exact semantic unit IDs')
    return dict(units=out,rates=per,source_seal=plan['plan_sha256'],canvas=candidate['size'],authority='EXPECTED_INDEPENDENT_SOURCE_GROUNDED_VISUAL_REVIEW_ROSTER_ONLY')

def verified_visual_witness(m,rec,clip):
    rows=B.live_gate(m,rec,clip['id'],'delivered',VV.RULES,['PVV-01'])
    need(all(x['evidence']['kind']=='measured' and x['evidence']['artifact']==clip['id'] and x['evidence']['sha256']==clip['sha256'] and x['evidence']['fingerprint']==clip['fp'] and x['evidence']['version']==clip['version'] for x in rows),'unbound/proxy visual-only actual decoded witness')
    return PC.digest(rows)

def derive_job(c,m,rec,selected,guards):
    MA.active(*MODES);g=job_roles(rec,selected);PC.approved(c,m,[*selected,*guards]);ids={k:g[k][0] for k in B.COMMON|{'plan-2','shot-plan'}}
    # Same exact current candidate/source frame/technical visual clip and
    # actor sequence boundary reused; no downstream RENDERED dependency.
    base=[i for i in selected if rec[i][1]['kind'] not in ('plan-2','shot-plan','code')]
    source=B.complete_sources(c,m,rec,base,guards)
    read=lambda k:RPV.jd(rec,ids[k]);plan,shots,request,motion,camera,picture,candidate=[read(k) for k in ('plan-2','shot-plan','renderrequest','motion','camera','picture-plan',PP.CANDIDATE)]
    need(ids['plan-2'] in m._upstream(ids['motion']) and ids['motion'] in PC.selected(rec[ids['shot-plan']][1]),'foreign original source plan/native shot lineage')
    frame_rows={};observer_names=set()
    for pin in source['frames']:
        i=pin['id'];d=RPV.jd(rec,i);clk=d['clock'];r=str(clk['fps'][0]);n=clk['frame'];cam=[v for v in camera['samples'][clk['shot']] if v['i']==clk['i']];need(len(cam)==1,'exact current actual source camera required')
        ai=d['acquisition']['id'];need(ai in PC.selected(rec[i][1]) and d['acquisition']==PC.pin(rec[ai][1]),'foreign current actual independent acquisition')
        acq=RPV.jd(rec,ai);observer_names.add(acq['observed']['observer']['name'])
        need(d['candidate']==PC.pin(rec[ids[PP.CANDIDATE]][1]) and d['prop_complete']==PC.pin(rec[ids[OPA.ALL]][1]) and d['bound_to']['camera']==rec[ids['camera']][1]['sha256'] and d['bound_to']['motion']==rec[ids['motion']][1]['sha256'] and d['bound_to']['plan']==rec[ids['picture-plan']][1]['sha256'],'foreign current reviewed full scene native source')
        frame_rows[r,n]=dict(clock=clk,image_sha256=d['image']['sha256'],decoded_bgr_sha256=d['pixels_sha256'],proof=pin,camera_sha256=PC.digest(cam[0]),source_scope_sha256=PC.digest(dict(expected=d['expected'],bound=d['bound_to'],prop_complete=d['prop_complete'],acquisition=d['acquisition'])))
    visuals={str(r):p for r,p in source['visuals'].items()}
    # Visual-only review depends on technical decoded RGB/PTS, never FIN
    # audio or final movie approval.
    witness={r:verified_visual_witness(m,rec,p) for r,p in visuals.items()}
    units=compile_units(plan,shots,request,motion,camera,picture,candidate,frame_rows,visuals)
    need(m.source_ok(),'current authorized source grant missing')
    return dict(format=RULES,kind=JOB,inputs={k:PC.pin(rec[v][1]) for k,v in sorted(ids.items())},actor_sequence=source['actor_sequence'],source_grant_sha256=PC.digest(m.d['source']),visual_witness_sha256=witness,blind_observers=sorted(observer_names),scope=units,authority='EXACT_CURRENT_VISUAL_ONLY_PLAYBACK_AND_SOURCE_REVIEW_WORK_ORDER',production_release=False,audio_verified=False)

def observations(job,rows):
    """Pure exhaustive current per-unit reviewer answer validation.
    No signatures or actual reviewer enrollment inferred by this function."""
    E={u['id']:u for u in job['scope']['units']};seen={};fails=[];holds=[]
    need(type(rows) is list,'invalid independent actual visual reviewer roster')
    for o in rows:
        need(type(o) is dict and set(o)=={'id','scope_sha256','visual_clip','rate','shot','frame_ids','frame_roster_sha256','method','verdict','observed','defects'},'malformed actual visual review unit')
        id=o['id'];need(id in E and id not in seen,'duplicate/foreign actual visual review unit');u=E[id]
        need(all(o[k]==u[k] for k in ('scope_sha256','visual_clip','rate','shot','frame_ids','frame_roster_sha256')),'foreign source/candidate/clip/clock or incomplete actual reviewed frames')
        need(o['method']==METHOD and o['verdict'] in ('PASS','FAIL','NEEDS REVIEW') and isinstance(o['observed'],str) and len(o['observed'].strip())>=20 and isinstance(o['defects'],list),'actual independent source/playback observation absent')
        need((o['verdict']!='PASS' or not o['defects']) and (o['verdict']!='FAIL' or o['defects']),'verdict conflicts with actual defect')
        for d in o['defects']:
            need(type(d) is dict and set(d)=={'frame','category','observed'} and type(d['frame']) is int and d['frame'] in u['frame_ids'] and d['category'] in ('anatomy','identity','prop','contact','composition','camera','continuity','source-story','environment','palette','effects','exposure','occlusion','other') and isinstance(d['observed'],str) and d['observed'].strip(),'actual defect must name exact current frame and observation')
        if o['verdict']=='FAIL':fails.append(id)
        elif o['verdict']=='NEEDS REVIEW':holds.append(id)
        seen[id]=o
    return dict(covered=len(seen),required=len(E),missing=sorted(set(E)-set(seen)),failures=sorted(fails),holds=sorted(holds),observation_sha256=PC.digest([seen[k] for k in sorted(seen)]))

def reviewed(m,job_id,job):
    """Only the actual currently enrolled independent source/playback reviewer
    on exact current job/version can authorize visual semantic scope."""
    a=m.d['artifacts'][job_id];need(m.trust.resolve()==SG.PINNED.resolve(),'production independent visual review requires actual pinned trust')
    v=m.verdict(job_id,HUMAN,HUMAN_RULE)
    wait(v is not None,'current independent whole visual source/playback review missing')
    need(v['verdict'] in ('PASS','FAIL','NEEDS REVIEW') and not m._signed(v,'reviewer',action='verdict',i=job_id,gate=HUMAN,rule_version=HUMAN_RULE,finding='',decision=v['verdict'],evidence=v['evidence']),'stale/foreign independent actual visual reviewer signature')
    principal=v['by'];entry=REVIEWERS.get(principal)
    wait(entry is not None,'no independently qualified current actual whole-visual human reviewer enrolled')
    need(type(entry) is dict and set(entry)=={'key_id','qualification_sha256','method'} and entry['key_id']==v['key_id'] and PC.hx(entry['qualification_sha256']) and entry['method']==METHOD,'foreign actual visual reviewer qualification')
    from studio.art_terminal_verifier import read
    need(read(m.trust/'roles.json').get(principal)=='reviewer' and principal not in job['blind_observers'] and v['key_id']!=m.d['source'].get('key_id') and principal!=m.d['source'].get('by'),'reviewer must be distinct from actual source owner and blind observation worker')
    rows=[]
    for z in v['evidence']:
        # Manifest adds finding IDs to non-PASS lines; do not allow arbitrary
        # extra evidence fields, but preserve exact signed failure record.
        keys={'rule','verdict','observed','observation'}|({'finding'} if z['verdict'] in ('FAIL','NEEDS REVIEW') else set())
        need(type(z) is dict and set(z)==keys and z['rule']==HUMAN and z['verdict']==z['observation']['verdict'],'actual signed visual review line differs from observation')
        rows.append(z['observation'])
    result=observations(job,rows)
    if result['failures']:raise ValueError('independent observed whole visual story/composite defects: '+','.join(result['failures'][:5]))
    wait(not result['missing'] and not result['holds'] and v['verdict']=='PASS','whole visual source/playback review incomplete or unresolved')
    return dict(**result,reviewer=principal,key_id=v['key_id'],event=v['event'],qualification_sha256=entry['qualification_sha256'],signed_evidence_sha256=PC.digest(v['evidence']),authority='ACTUAL_INDEPENDENT_VISUAL_SOURCE_PLAYBACK_ATTESTATION_ONLY_NO_AUDIO_OR_RELEASE')

def declared_for(c,m,id,mode):
    o=HA.require_read_scope(m,c.project,id,WORKER,mode);need(o==declaration(mode,id),'foreign exact signed visual source review stage');return o

def derive_review(c,m,rec,selected,guards):
    MA.active(REVIEW);non=[i for i in selected if rec[i][1]['kind']!='code'];by={rec[i][1]['kind']:i for i in non}
    need(len(non)==len(by)==2 and set(by)=={JOB,PP.CANDIDATE},'exact independently scoped visual story job and candidate selected')
    ji=by[JOB];a=rec[ji][1];declared_for(c,m,ji,JOB);PC.approved(c,m,[*selected,*guards]);old=RPV.jd(rec,ji)
    chosen=[i for i in PC.selected(a) if rec[i][1]['kind']!='code'];job=derive_job(c,m,rec,chosen,PC.guarded(a));need(PC.same(job,old) and job['inputs'][PP.CANDIDATE]==PC.pin(rec[by[PP.CANDIDATE]][1]),'foreign/stale exact independently scoped visual source/playback job')
    z=reviewed(m,ji,job)
    return dict(format=RULES,kind=REVIEW,job=PC.pin(a),candidate=job['inputs'][PP.CANDIDATE],actor_sequence=job['actor_sequence'],source_grant_sha256=job['source_grant_sha256'],source_scope_sha256=PC.digest(job['scope']),visuals={r:v['visual_clip'] for r,v in job['scope']['rates'].items()},coverage=z,production_release=False,audio_verified=False)

def guard_id(m,a):
    from gateset import witness_rows
    A=m.d['artifacts'];need(not any(A[i]['kind']==REVIEW for i in PC.selected(a)),'independent visual story review must be separate exact guard, not picture alias')
    refs=[x for x in a.get('guard_parents',[]) if A[x['id']]['kind']==REVIEW];wait(len(refs)==1,'current independent whole visual story/composite review guard missing')
    x=refs[0];v=A[x['id']];need(not v.get('draft') and all(x[k]==v[k] for k in ('version','fp','sha256')),'foreign/stale independent visual story review guard')
    rows=witness_rows(m,x['id'],v['version'],v['fp'],'visual-story-review',RULES)
    wait(rows and {r['rule'] for r in rows if r['verdict']=='PASS'}=={'OVS-02'} and all(r['verdict']=='PASS' for r in rows),'current independent actual visual story/composite witness missing')
    return x['id']

def require_guard(c,m,rec,selected,guards,source):
    MA.active(B.RENDERED)
    a=dict(parents=[dict(id=i) for i in selected],guard_parents=[{k:rec[i][1][k] for k in ('id','version','fp','sha256')} for i in guards])
    i=guard_id(m,a);declared_for(c,m,i,REVIEW);d=RPV.jd(rec,i);r=rec[i][1];need(d['format']==RULES and d['kind']==REVIEW and d['actor_sequence']==source['actor_sequence'] and d['visuals']=={str(k):p for k,p in source['visuals'].items()} and d['source_grant_sha256']==PC.digest(m.d['source']) and d['production_release'] is False and d['audio_verified'] is False,'foreign actual visual story guard/source scope')
    ci=[j for j in selected if rec[j][1]['kind']==PP.CANDIDATE];need(len(ci)==1 and d['candidate']==PC.pin(rec[ci[0]][1]),'foreign candidate of actual visual review')
    ji=d['job']['id'];need(ji in PC.selected(r) and d['job']==PC.pin(rec[ji][1]),'foreign reviewed source job lineage')
    job=RPV.jd(rec,ji);need(d['source_scope_sha256']==PC.digest(job['scope']) and d['coverage']['required']==len(job['scope']['units'])==d['coverage']['covered'] and not d['coverage']['missing'] and not d['coverage']['failures'] and not d['coverage']['holds'],'actual visual review scope incomplete')
    # Exact selected frame/visual roster in current source work order. Do
    # not use an independently signed review of a similar prior movie.
    frameids={x['id'] for x in source['frames']};need(frameids=={j for j in PC.selected(rec[ji][1]) if rec[j][1]['kind']==B.FRAME},'visual story review does not cover exact current independent scene frames')
    actual={rec[j][1]['kind']:PC.pin(rec[j][1]) for j in selected if rec[j][1]['kind'] in B.COMMON}
    need(set(actual)==B.COMMON and all(job['inputs'][k]==p for k,p in actual.items()),'visual story job source roles differ from actual current rendered inputs')
    return PC.pin(r)

def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(approved_media is True and mode in MODES,'explicit signed private actual visual source review required');MA.active(mode);MA.require(m,project,mode,declared);need(declared==declaration(mode,declared['id']),'foreign exact visual story output')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    d=derive_job(c,live,rec,selected,guards) if mode==JOB else derive_review(c,live,rec,selected,guards)
    CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode);raw=W.canon(d)+b'\n';need(len(raw)<=128*1024*1024,'bounded visual review work-order/result size');W.atomic_output(p,{declared['path']:raw});CW.snapshot_same(live,c,rec,selected,guards)
    need(W.sha((p/declared['path']).read_bytes())==W.sha(raw),'actual reviewed visual record changed')
    return dict(format=RULES,mode=mode,output={**declared,'sha256':W.sha(raw)},production_release=False,audio_verified=False)

def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='OVS-01' if mode==JOB else 'OVS-02'
    def f(v,msg):
        return [dict(rule=rule,verdict=v,entity=c.id,unit='actual-visual-story',units=[c.id] if v=='PASS' else [],missing=[c.id] if v!='PASS' else [],observed=str(msg)[:300],expected='current exact independent source/whole-scene visual playback, composite/clock/camera/continuity and actual signed reviewer; no final audio or release',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker=WORKER,checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))]
    try:
        MA.active(mode);declared_for(c,c.m,c.id,mode);full=PC.exact(c.m,c,c.id);rec={i:r for i,r in full.items() if i!=c.id}
        d=(derive_job if mode==JOB else derive_review)(c,c.m,rec,PC.selected(a),PC.guarded(a))
        need(not a['draft'] and PC.same(d,RPV.jd(full,c.id)) and PC.exact(c.m,c,c.id)==full,'actual current visual story review record changed')
        return f('PASS','complete exact current expected visual review scope only' if mode==JOB else 'actual independently reviewed current complete visual-only source/story/camera/composite; final audible/decoded master and owner release not claimed')
    except (PC.Hold,HA.Hold,MA.Refused) as e:return f('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return f('FAIL',e)

REGISTRY=[dict(id=r,family='ordinary-prop-whole-visual',department='render',purpose=p,applies_to=['studio'],inputs=[JOB,REVIEW],unit='actual-visual-story',tolerance='exact complete current source/decoded native visual evidence, independent qualified enrolled reviewer',tolerance_source='actual independent visual playback and authorized source',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='real current private observed scene and qualified enrolled visual reviewer unavailable',faults=['f_ordinary_prop_visual_story_review:test_corrupt_source_or_frame_or_clip_refused','f_ordinary_prop_visual_story_review:test_observed_partial_foreign_scope_and_defect','f_ordinary_prop_visual_story_review:test_guard_missing_stale_no_authority','f_ordinary_prop_visual_story_review:test_no_source_read_or_review_enrollment']) for r,p in [('OVS-01','exact full whole-story/composite source review roster'),('OVS-02','independent current full visual-only actual reviewer evidence')]]
