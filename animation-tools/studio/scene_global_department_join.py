"""Complete original source scene department join, diagnostic only.

No scene-local geometry is merged across cuts and no source-calibrated
physical, actual appearance, actual sound or delivery approval is inferred.
Each exact current local roster and whole-source department work remains held.
"""
from pathlib import Path
from collections import Counter
from manifest import Manifest
from plan import scene_metric_work as M,story_scene_assembly as SA
from motion import scene_runtime as RT,scene_global_physical_work as GP,worker as W
from assets import scene_actor_global_work as AG
from world import scene_environment_roster as ER
from studio import scene_department_join as J,media_authority as MA,role_output as RO
from finish import scene_runtime_sound_roster as SR,scene_runtime_acoustic_work as AC,production_cels as PC,production_cel_worker as CW
from world import precipitation_coordinator as TREE
WORKER='studio/scene_global_department_join.py';KIND=MODE='typed-scene-global-department-join';RULES=KIND+'-3'
ACTOR='typed-scene-global-actor-work-roster';ENV='typed-scene-local-environment-roster'
need=PC.need
def declaration(i):
    need(PC.AD.ident(i),'invalid global source department join identity');return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):
    q=Counter(kinds);n=q.pop(J.KIND,0)
    return n>=1 and q==Counter({M.KIND:1,SR.KIND:1,AC.KIND:1,ACTOR:1,ENV:1,GP.KIND:1})
def pin(rec,i):return PC.pin(rec[i][1])
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact current whole-source department role')
def sha(d):return W.sha(W.canon(d))
def scope(metric,metricpin,records,sound,soundpin,actor,actorpin,env,envpin,acoustic,acousticpin,physical,physicalpin):
    """Pure cross-scene exact scope verification, not authority issuance.
    records are ordered (join pin, join record, exact local plan pin, plan,
    exact nine local role documents, exact nine local role pins).
    Rebuild every full local join; never accept its own required work/hold claims.
    """
    need(metric['format']==M.RULES and metric==SA.seal({k:v for k,v in metric.items() if k!='work_sha256'},'work_sha256') and metric['authority']=='EXACT_SOURCE_INTRINSIC_TO_LOCAL_METRIC_PROCUREMENT_ONLY' and metric['production_release'] is False,'exact approved source-only metric work required')
    need(metricpin['kind']==M.KIND and soundpin['kind']==SR.KIND and actorpin['kind']==ACTOR and envpin['kind']==ENV and acousticpin['kind']==AC.KIND and physicalpin['kind']==GP.KIND,'foreign whole-source roster kind')
    need(len({q['id'] for q in [metricpin,soundpin,actorpin,envpin,acousticpin,physicalpin,*[r[0] for r in records]]})==6+len(records),'duplicate source department record')
    for doc,ref in ((metric,metricpin),(sound,soundpin),(actor,actorpin),(env,envpin),(acoustic,acousticpin),(physical,physicalpin)):
        need(ref['sha256']==W.sha(W.canon(doc)+b'\n'),'stale exact source-global role bytes')
    scenes=metric['scenes'];need(len(records)==len(scenes)>=1,'missing/extra canonical source scene')
    need(sound['format']==SR.RULES and actor['format']==AG.RULES and env['format']==ER.RULES and acoustic['format']==AC.RULES and physical['format']==GP.RULES,'wrong actual current global work format')
    for d in (sound,actor,env,acoustic,physical):
        need(d['source']==metric['source'] and d['reading']==metric['reading'] and d['source_event']==metric['source_event'] and d['production_release'] is False,'foreign original source/read/event or unsupported release')
    need(actor['metric_work']==env['metric_work']==physical['metric_work']==metricpin and actor['clock']==env['clock']==metric['clock'],'foreign exact current metric work/whole-source clock')
    need(actor['intrinsic']==metric['intrinsic'] and actor['source_assembly_sha256']==env['source_assembly_sha256']==metric['assembly_sha256'],'foreign current global actor intrinsic/assembly')
    need(all(actor[k] is False for k in ('asset_reuse_authorized','art_approved','provider_authorized','production_ready','production_release')) and actor['view_selection'] is None,'no authorized artwork/view reuse from source work')
    need(env['source_references_only'] is True and all(env[k] is False for k in ('cross_scene_material_or_geometry_reuse_verified','actual_plate_verified','actual_visibility_verified','physical_verified','visual_verified','provider_authorized','production_release')),'unapproved environment reuse/material/pixel state')
    need(sound['production_blocking'] is True and sound['actual_audio_verified'] is False and sound['automatic_mix'] is False and acoustic['source_roster']==soundpin and acoustic['source_event']==sound['source_event'] and acoustic['global_audio_intent']==sound['global_audio_intent'] and acoustic['local_narrator_timing']==sound['local_narrator_timing'] and acoustic['join_sha256']==sound['join_sha256'] and acoustic['global_samples']==sound['global_samples'] and acoustic['production_blocking'] is True and acoustic['actual_audio_verified'] is False and acoustic['media_authorized'] is False,'foreign original source acoustic work or actual audio authority')
    need(physical['assembly_sha256']==metric['assembly_sha256'] and physical['status']=='HOLD_ALL_REAL_SOURCE_PHYSICAL_CALIBRATION' and physical['authority']=='EXACT_COMPLETE_SOURCE_LOCAL_PHYSICAL_WORK_ROSTER_EDITORIAL_OFFSETS_ONLY' and physical['global_physical_world'] is None and all(physical[k] is False for k in ('actual_global_transport_verified','physical_measurements_verified','production_ready','production_release')),'global physical work cannot imply calibrated source or shared physical world')
    order=[q['scene'] for q in scenes];need(len(set(order))==len(order) and all([q['scene'] for q in d['scenes']]==order for d in (sound,actor,env,acoustic,physical)),'omitted/reordered/mixed whole-source scene roster')
    native_end=metric['clock']['native_samples']-1;global_frames=metric['clock']['plan_frames'];need(native_end==global_frames*10 and sound['sample_rate']==acoustic['sample_rate']==48000 and sound['global_samples']==[0,native_end*200] and physical['global_native_range']==[0,native_end],'whole-source native/audio clock differs')
    packets={q['work_id']:q for q in acoustic['packets']};need(len(packets)==len(acoustic['packets']),'duplicate exact acoustic work identity');seen_packets=set()
    cursor=0;global_units=[];global_events=[];out=[];all_rate={str(r):[] for r in (24,48,60)}
    for j,record,ar,er,sr,ac,ph in zip(scenes,records,actor['scenes'],env['scenes'],sound['scenes'],acoustic['scenes'],physical['scenes']):
        need(type(record) in (list,tuple) and len(record)==6,'exact local join and complete selected role documents required')
        jp,L,pp,P,docs,pins=record;sid=j['scene'];a,b=j['native_range'];gf=j['global_frames'];loc=j['source_location'];N=b-a
        need(jp['kind']==J.KIND and L['format']==J.RULES and L['authority']=='EXACT_DIAGNOSTIC_SCENE_DEPARTMENT_DEPENDENCY_ROSTER_ONLY' and not L['production_ready'] and not L['production_release'],'old eight-role or promoted local department work')
        need(jp['sha256']==W.sha(W.canon(L)+b'\n'),'stale exact local department join bytes')
        need(set(docs)==set(pins)==set(J.ROLES) and pins==L['roles'] and docs['plan']==P and pins['plan']==pp,'foreign or incomplete exact nine local role records')
        for k,kind in J.ROLES.items():
            need(pins[k]['kind']==kind and pins[k]['sha256']==W.sha(W.canon(docs[k])+b'\n'),'stale exact local department role bytes '+k)
        need(J.scope(docs,pins)==L,'local department required work, holds or role scope differs from exact independently reconstructed join')
        need(pp==L['roles']['plan'] and pp['kind']==RT.PLAN and P['format']==RT.rules(RT.PLAN) and P['scope']['work']==metricpin and P['scope']['scene']==sid and P['scope']['source_event']==metric['source_event'],'foreign exact current local runtime plan/metric work')
        need(L['source']==metric['source'] and L['reading']==metric['reading'] and L['source_event']==metric['source_event'] and L['scene']==sid and L['location']==loc and L['global_frames']==gf and L['global_native_range']==[cursor,b]==[a,b] and L['local_native_range']==[0,N] and L['source_units']==j['source_units'] and L['source_events']==j['source_events'],'foreign or incomplete local scene source/span')
        need(P['scope']['plan']['plan_sha256']==j['source_plan_sha256'] and P['scope']['source_units']==L['source_units'] and P['scope']['source_events']==L['source_events'],'foreign current local semantic source plan')
        need(set(L['roles'])=={'plan','stage','motion','camera_world','actor_drawing','actor_view','environment_views','sound','physical'} and L['actual_audio_verified'] is False and L['actual_visibility_verified'] is False and L['physical_state_verified'] is False and L['department_holds'] and all(q['state']=='HOLD_NOT_YET_APPROVED' for q in L['required_work']),'incomplete or authorized local department join')
        need(ar['source_location']==loc and ar['view_work']==L['roles']['actor_view'] and ar['drawing_work']==L['roles']['actor_drawing'] and ar['global_frames']==gf and ar['native_range']==[a,b] and sorted(ar['actors'])==L['actors'],'foreign global actor work use or exact actor identity')
        need(er['location']==loc and er['view_work']==L['roles']['environment_views'] and er['global_frames']==gf and er['global_native_range']==[a,b] and er['local_native_interval']==[0,N] and er['source_units']==j['source_units'] and er['source_events']==j['source_events'] and er['appearance_state'] is None and er['actual_weather'] is None and er['actual_lighting'] is None and er['previous_world_reused'] is False and er['production_ready'] is False,'foreign global environment work or assumed physical environment transfer')
        need(sr['location']==ac['location']==loc and sr['local_sound_work']==ac['sound_work']==L['roles']['sound'] and sr['global_samples']==ac['global_samples']==L['global_audio_samples']==[a*200,b*200] and sr['local_samples']==L['local_audio_samples']==[0,N*200] and sr['source_units']==j['source_units'] and {q['event'] for q in sr['source_events']}==set(j['source_events']) and len(sr['source_events'])==len(j['source_events']) and ac['actual_scene_silence'] is None and ac['work_ids'],'foreign local sound/acoustic work, source event or clock')
        need(ph['location']==loc and ph['physical_work']==L['roles']['physical'] and ph['plan']==L['roles']['plan'] and ph['stage']==L['roles']['stage'] and ph['candidate']==L['roles']['motion'] and ph['global_native_range']==[a,b] and ph['local_native_range']==[0,N] and ph['source_units']==j['source_units'] and ph['source_events']==j['source_events'] and set(ph['actor_scope'])==set(L['actors']),'foreign source-local physical work or actor/action clock')
        need(ph['global_physical_coordinates'] is None and all(ph[k] is False for k in ('physical_transfer_verified','source_physical_calibration_verified','production_release')),'local physical work cannot imply global transport or approved calibration')
        source_plan=P['scope']['plan'];action_map={q['id']:q for q in source_plan['actions']}
        need(len(action_map)==len(source_plan['actions']) and len(ph['actions'])==len(action_map) and {q['local_action'] for q in ph['actions']}==set(action_map),'incomplete global source physical action roster')
        for q in ph['actions']:
            r=action_map[q['local_action']];t=source_plan['timing']['actions'][r['id']];span=[i*10 for i in t['f']]
            need(q['id']==sid+':action:'+r['id'] and q['scene']==sid and q['source_event']==r['event'] and q['source_actor']==r['actor'] and q['source_verb']==r['verb'] and q['source_role']==r['role'] and q['source_anchor']==r.get('prov') and q['local_native_i']==span and q['global_editorial_i']==[a+i for i in span] and q['global_editorial_effect_i']==a+t['effect']*10 and q['physical_verified'] is False,'wrong exact source-local physical action, clock or authority')
        cal=ph['optional_numeric_calibration'];need(cal is None or (cal['actual_measurements_verified'] is False and cal['actual_review_approved'] is False),'optional numeric calibration cannot substitute actual measured source authority')
        ids=ac['work_ids'];need(len(set(ids))==len(ids) and not seen_packets&set(ids) and ids==[q['work_id'] for q in acoustic['packets'] if q['scene']==sid],'incomplete/duplicate scene-local acoustic work packet roster')
        for i in ids:
            z=packets[i];lo,hi=z['source_editorial_window']
            need(z['location']==loc and a*200<=lo<hi<=b*200 and z['local_editorial_window']==[lo-a*200,hi-a*200] and z['source_unit'] in [None,*j['source_units']] and set(z['related_source_events'])<=set(j['source_events']),'foreign source/acoustic evidence scope')
            need(z['status']=='HOLD_INDEPENDENT_SOURCE_ACOUSTIC_REVIEW' and z['metadata_only'] is True and z['actual_quiet_verified'] is False and z['provider_authorized'] is False and all(z[k] is None for k in ('actual_acoustic_onset_sample','actual_acoustic_end_sample','actual_emitter','actual_acoustic_receiver','actual_listener','actual_room_response','scheduled_cue','selected_sound_asset')),'acoustic work cannot claim scheduled/observed actual sound')
        seen_packets.update(ids)
        for r in (24,48,60):
            step=240//r;need(a%step==0 and b%step==0,'source scene cut off requested export grid')
            want=[a//step,b//step];d=L['delivery'][str(r)]
            need(d['global_frame_range']==ar['export_ranges'][str(r)]==want and d['frames']==N//step and d['local_native_ticks']==list(range(0,N,step)),'missing/foreign local delivery rate clock')
            all_rate[str(r)].append(dict(scene=sid,frames=want))
        cursor=b;global_units.extend(j['source_units']);global_events.extend(j['source_events'])
        out.append(dict(scene=sid,location=loc,join=jp,plan=pp,roles=L['roles'],source_units=L['source_units'],source_events=L['source_events'],global_frames=gf,global_native_range=[a,b],global_audio_samples=L['global_audio_samples'],delivery=L['delivery'],actor_roster_use=ar['view_work'],environment_roster_use=er['view_work'],sound_roster_use=sr['local_sound_work'],source_acoustic_work_ids=ac['work_ids'],physical_roster_use=ph['physical_work'],optional_numeric_calibration=cal,required_work=L['required_work'],production_ready=False))
    need(cursor==native_end and len(global_units)==len(set(global_units)) and len(global_events)==len(set(global_events)),'lost or duplicate global source occurrence')
    need(seen_packets==set(packets),'unbound source acoustic evidence packets')
    need(physical['actions']==[q for r in physical['scenes'] for q in r['actions']] and physical['contacts']==[q for r in physical['scenes'] for q in r['contacts']],'incomplete source-wide physical contact/action work partition')
    need(len({x['id'] for x in physical['actions']})==len(physical['actions']) and len({x['id'] for x in physical['contacts']})==len(physical['contacts']),'duplicate physical source contact/action identity')
    for ph in physical['scenes']:
        a,b=ph['global_native_range']
        for q in ph['contacts']:
            need(q['scene']==ph['scene'] and q['physical_work']==ph['physical_work'] and q['actual_force_verified'] is False and q['global_editorial_i']==[a+i for i in q['local_native_i']] and a<=q['global_editorial_i'][0]<=q['global_editorial_i'][1]<=b,'foreign or authorized physical source contact')
    actor_uses=[(u['scene'],r['identity']['source_entity'],u['view_work'],u['drawing_work']) for r in actor['assets'] for u in r['uses']]
    want_uses=[(r['scene'],i,r['roles']['actor_view'],r['roles']['actor_drawing']) for r,a in zip(out,actor['scenes']) for i in a['actors']]
    need(len(actor_uses)==len(want_uses) and all(x in actor_uses for x in want_uses) and all(u['view_selection'] is None and u['visibility'] is None for r in actor['assets'] for u in r['uses']),'incomplete or authorized shared actor reuse')
    for rate,rows in all_rate.items():
        need(rows[0]['frames'][0]==0 and rows[-1]['frames'][1]==metric['clock']['exports'][rate] and all(x['frames'][1]==y['frames'][0] for x,y in zip(rows,rows[1:])),'global export timeline gap/duplication')
    need(len(env['cuts'])==len(out)-1 and all(q['actual_elapsed_time'] is None and q['material_state_carry_authorized'] is False and q['lighting_weather_carry_authorized'] is False and q['prior_plate_reuse_authorized'] is False for q in env['cuts']),'unapproved environment scene reuse')
    cuts=[]
    need(len(sound['cuts'])==len(acoustic['cross_cut_review'])==len(physical['editorial_cuts'])==len(out)-1,'incomplete acoustic scene cut source review')
    for a,b,s,q,e,f in zip(out,out[1:],sound['cuts'],acoustic['cross_cut_review'],env['cuts'],physical['editorial_cuts']):
        need(f['from_scene']==a['scene'] and f['to_scene']==b['scene'] and f['editorial_native_tick']==a['global_native_range'][1] and f['physical_elapsed'] is None and f['actual_actor_prop_transport'] is None and f['global_position'] is None,'unverified physical scene transfer or elapsed time')
        need(e['from_scene']==a['scene'] and e['to_scene']==b['scene'] and e['from_location']==a['location'] and e['to_location']==b['location'] and e['global_native_i']==a['global_native_range'][1],'wrong global environment cut identity')
        need(s['cut']==q['cut'] and s['from_scene']==q['from_scene']==a['scene'] and s['to_scene']==q['to_scene']==b['scene'] and s['from_location']==q['from_location']==a['location'] and s['to_location']==q['to_location']==b['location'] and s['global_sample']==q['global_sample']==a['global_audio_samples'][1]==b['global_audio_samples'][0] and q['actual_acoustic_continuity'] is None and q['actual_tail'] is None and q['actual_transition'] is None and q['scheduled'] is False and s['tail_carry_authorized'] is False and s['previous_bed_reused'] is False,'unproved global acoustic or physical scene transition')
        cuts.append(dict(from_scene=a['scene'],to_scene=b['scene'],native_i=a['global_native_range'][1],global_audio_sample=q['global_sample'],physical_elapsed=None,physical_transfer=None,acoustic_carry=None,independent_review_required=True))
    return dict(format=RULES,authority='EXACT_GLOBAL_SOURCE_DEPARTMENT_WORK_ROSTER_ONLY',metric_work=metricpin,source=metric['source'],reading=metric['reading'],source_event=metric['source_event'],source_assembly_sha256=metric['assembly_sha256'],clock=metric['clock'],source_units=global_units,source_events=global_events,scenes=out,global_delivery=all_rate,global_audio_samples=sound['global_samples'],cuts=cuts,
        global_work=dict(actor=actorpin,environment=envpin,sound=soundpin,acoustic=acousticpin,physical=physicalpin),
        holds=['INDEPENDENT_ACTUAL_LOCAL_SOURCE_PHYSICAL_AND_NATIVE_MOVEMENT_APPROVAL','INDEPENDENT_CURRENT_ACTOR_AND_ENVIRONMENT_ART_VIEW_EXPOSURE_OCCLUSION_AND_EFFECTS','INDEPENDENT_ACTUAL_SOURCE_AUDIO_AND_ACOUSTIC_WORK_ASSETS_RIGHTS_MIX_LISTENING','INDEPENDENT_FINAL_ALL_RATE_RENDER_DECODE_SEMANTIC_AND_OWNER_RELEASE','NO_SHARED_METRIC_WORLD_OR_IMPLIED_ACOUSTIC_TRANSIT'],production_ready=False,production_release=False,physical_state_verified=False,actual_audio_verified=False,actual_visibility_verified=False)

def derive(m,c,rec,s,g):
    from gateset import Ctx
    from assets import scene_actor_global_work as AG
    from world import scene_environment_roster as ER
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code']
    need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'],'exact selected all canonical source-local joins and global rosters; no guard-only substitute')
    need(m.source_ok(),'current exact owner original source scope required')
    wi=next(i for i in ids if rec[i][1]['kind']==M.KIND);need(rec[wi][1]['draft'] is False,'current source metric work cannot be draft')
    PC.approved(c,m,[wi]);wo=M.declaration(wi);need(any(st.get('makes')==[wo] and st.get('run')==['{py}',M.WORKER,M.MODE] for st in c.project['stages']),'exact current source-local metric work producer required')
    with MA.stage_scope(m,c.project,M.MODE,wo):
        F0=M.gate(Ctx(c.root,c.project,rec[wi][0],m=m,id=wi));PC.wait([q['verdict'] for q in F0]==['PASS'],'current source metric work independently refused')
    MA.active(MODE);work=read(rec,wi);need(work['source_event']==m.d['source']['event'],'current original source event differs')
    def replay(i,mod,r1,r2):
        o=mod.declaration(i);ds=[q for st in c.project['stages'] if st.get('run')==['{py}',mod.WORKER,mod.MODE] for q in st.get('makes',[]) if q['id']==i]
        need(ds==[o] and rec[i][1]['draft'] is True,'exact current diagnostic predecessor required '+i)
        with MA.stage_scope(m,c.project,mod.MODE,o):
            rows=mod.gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i))
            PC.wait([(q['rule'],q['verdict']) for q in rows]==[(r1,'PASS'),(r2,'NEEDS REVIEW')],'current source department technical replay plus mandatory HOLD required '+i)
        MA.active(MODE)
    joints=[i for i in ids if rec[i][1]['kind']==J.KIND];records=[]
    for i in joints:
        replay(i,J,'TSDJ-01','TSDJ-02');d=read(rec,i);pi=d['roles']['plan']['id']
        need(pi in PC.selected(rec[i][1]) and d['roles']['plan']==pin(rec,pi),'foreign current local runtime plan record')
        p=read(rec,pi);need(p['scope']['work']==pin(rec,wi),'foreign current local plan metric work')
        lp=d['roles'];actual_selected=set(PC.selected(rec[i][1]));need(set(lp)==set(J.ROLES) and all(q['id'] in actual_selected and pin(rec,q['id'])==q for q in lp.values()),'local join role pin differs from actual direct selected current record')
        docs={k:read(rec,r['id']) for k,r in lp.items()};pins={k:pin(rec,r['id']) for k,r in lp.items()}
        records.append((pin(rec,i),d,pin(rec,pi),p,docs,pins))
    args=[]
    for mod,r1,r2 in ((SR,'TSRSR-01','TSRSR-02'),(AG,'TSAG-01','TSAG-02'),(ER,'TSER-01','TSER-02'),(AC,'TSRAW-01','TSRAW-02'),(GP,'TSGP-01','TSGP-02')):
        i=next(i for i in ids if rec[i][1]['kind']==mod.KIND)
        replay(i,mod,r1,r2);args.extend([read(rec,i),pin(rec,i)])
    return scope(work,pin(rec,wi),records,*args)

def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong exact global source department join declaration')
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,MODE]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact diagnostic global source department join candidate declaration required')
    return hits[0]
def stage_metadata(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit signed private global source department join source read required')
    MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec,'current local native source changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'global source department join candidate changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as RR
    return RR.build(MODE,True,declared,b,rec,selected,guards)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact independently replayed actual global source department join candidate, no physical/visual production qualification',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current complete source-local joins and independently rederived global actor/environment/sound/acoustic work',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'],'native local candidate must remain draft')
        MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale global source department join candidate')
        s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'wrong local native output path')
        # Prior diagnostic work remains draft and must be independently replayed.
        # Do not substitute this output for an input.
        q={i:r for i,r in rec.items() if i!=c.id}
        d=derive(m,c,q,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','global source department join candidate differs from actual independent replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'current local native source ancestry changed')
        return [row('TSGD-01','PASS','exact complete original source department and all-rate clocks'),row('TSGD-02','NEEDS REVIEW',d['holds'])]
    except (PC.Hold,MA.Refused) as e:return [row('TSGD-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('TSGD-01','FAIL',e)]
REGISTRY=[dict(id=i,family='typed-scene-global-department-work',department='planning',purpose=p,applies_to=['studio'],inputs=[M.KIND,J.KIND,SR.KIND,AC.KIND,ACTOR,ENV,GP.KIND,KIND],unit='artifact',tolerance='exact complete same-source ordered scene and global department scope 24/48/60 and original 48k editorial clock; no actual production authority',tolerance_source='current independently witnessed original source and exact diagnostic roles',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual enrolled private source and independently approved art/physical/audio unavailable; pure actual numerical source controls not live production authority',faults=['scene_global_department_join:test_two_complete_source_contexts','scene_global_department_join:test_private_read_refused']) for i,p in [('TSGD-01','exact complete original source department work roster'),('TSGD-02','independent physical art audio render and owner release held')]]
