"""Source/phone-bound head-part work requests, not synthesized lips or body.

C2/C3 currently has no canonical independently measured mouth component.
These obligations cannot dispatch art: no neutral expression substitution,
no geometry inferred from head capsule, no lip sync on narration.
"""
from fractions import Fraction
import copy
from finish import speech_performance as SP
from motion import worker as W
from narration import source_review as SR
from studio.manifest import Manifest
from finish import sound_master as SM
FORMAT='speech-mouth-work-draft-3'
KIND='speech-mouth-work-draft';RULES=FORMAT


def need(ok,msg):
    if not ok:raise ValueError(msg)


def derive(speech,work,perf,guide):
    """Only consume independently replayed diagnostic inputs. Existing head
    destination is the sole destination; never add a floating mouth layer.
    A phoneme inside a held exposure demands reevaluation at export rate;
    no inferred mouth movement between exact measured native ticks.
    """
    from finish import performance_work_orders as PO
    need(speech['format']==SP.RULES and speech['production_eligible'] is False and speech['audio_authorized'] is False,'speech authority differs')
    need(work['format']==PO.FORMAT and work['production_eligible'] is False and work['art_approved'] is False and work['provider_authorized'] is False,'head work not diagnostic')
    need(work['performance_sha256']==PO.digest(perf) and work['guide_sha256']==PO.digest(guide) and work['scope']==guide['scope'],'stale exact head work scope')
    for k in ('plan','stage','motion'):
        need(speech['inputs'][k]['sha256']==perf['pins'][k],'source speech differs from head work '+k)
    need(guide['clock']==dict(hz=perf['hz'],samples_n=perf['samples_n']),'native clock differs')
    result=dict(format=FORMAT,authority='EXACT_HEAD_MOUTH_REQUIREMENTS_ONLY_NO_APPROVAL',speech_sha256=PO.digest(speech),head_work_sha256=PO.digest(work),scope=guide['scope'],jobs=[],holds=[],production_eligible=False,provider_authorized=False,art_approved=False,audio_authorized=False)
    mode=speech['treatment']['mode'];tracks=speech['tracks']
    if mode=='narrator_only':
        need(not tracks and speech['authority']=='NARRATOR_ONLY_NO_LIP_SYNC','narrator-only cannot request mouth animation')
        result['holds']=[dict(reason='narration is not actor speech; preserve existing source expression; no mouth work')];return result
    need(mode=='diegetic_dialogue' and speech['authority']=='DIAGNOSTIC_ORIGINAL_DIEGETIC_MOUTH_REQUESTS_ONLY','unsupported speech mode')
    need(speech['hz']==perf['hz'] and speech['samples_n']==perf['samples_n'],'speech/native clock mismatch')
    step=Fraction(48000,Fraction(*speech['hz']));need(step.denominator==1,'nonexact PCM native samples');step=step.numerator
    frames={(f['shot'],f['i']):f for f in guide['frames']};need(len(frames)==len(guide['frames']),'duplicate guide frame')
    identity=perf.get('actor_identity') or {};head={}
    for j in work['jobs']:
        if j['role']!='head':continue
        if identity:need(j['actor'] in identity and j.get('actor_binding')==identity[j['actor']] and j.get('asset_actor')==identity[j['actor']]['asset_actor'],'foreign adopted speech head identity')
        else:need('asset_actor' not in j and 'actor_binding' not in j,'unbound adopted speech head identity')
        k=(j['shot'],j['i'],j['actor']);need(k not in head and j['part']=='head' and j['side']=='C' and j['destination']==list(k)+['head'],'duplicate or wrong head destination');need(j['id']==PO.digest({k:v for k,v in j.items() if k!='id'}),'head work digest invalid');head[k]=j
    events={e['event']:e for e in speech['events']};seen=set()
    for eid,rows in tracks.items():
        e=events[eid];a=e['actor'];sid=e['shot'];phones=e['phones'];ticks={r['i']:r for r in rows}
        lo=phones[0]['samples'][0];hi=phones[-1]['samples'][1]
        need(list(ticks)==list(range(lo//step,min((hi+step-1)//step,speech['samples_n']-1))) and len(ticks)==len(rows),'missing, reordered or duplicate native speech tick')
        for r in rows:
            i=r['i'];sample=i*step;hits=[p for p in phones if p['samples'][0]<=sample<p['samples'][1]]
            need(r['actor']==a and r['event']==eid and r['sample']==sample and len(hits)<=1 and r['phone']==(hits[0] if hits else None) and r['viseme']==(hits[0]['viseme'] if hits else None),'foreign or stale phone/native tick')
        covered={}
        for (shot,i),f in sorted(frames.items()):
            if shot!=sid:continue
            t=i*step
            # Every exact delivery rate exposure gets its own covered phone
            # subsets, even if a short phone starts between represented frames.
            byrate=[]
            for u in f['uses']:
                rate=int(u['rate']);need(rate in (24,48,60) and 48000%rate==0 and u['frame']*48000==t*rate,'export frame sample mismatch')
                end=t+48000//rate
                overlaps=[dict(phone=p,intersection=[max(t,p['samples'][0]),min(end,p['samples'][1])]) for p in phones if max(t,p['samples'][0])<min(end,p['samples'][1])]
                if overlaps:byrate.append(dict(**u,sample_interval=[t,end],phones=overlaps))
            if not byrate:continue
            k=(shot,i,a);need(k not in seen,'overlapping source speech destinations');seen.add(k)
            j=head.get(k);st=perf['tracks'][a][i];r=ticks.get(i);need(st['i']==i,'foreign performance tick')
            for u in byrate:
                for x in u['phones']:covered.setdefault((int(u['rate']),tuple(x['phone']['samples'])),[]).append(x['intersection'])
            if not j or not st['present'] or not f['physical_actors'][a]['present']:
                result['holds'].append(dict(event=eid,actor=a,shot=shot,i=i,reason='missing exact present actor head destination'));continue
            need(j['uses']==f['uses'] and j['camera_sha256']==PO.digest(f['camera']) and j['expression']['role']==st['expression_role'],'head exposure or expression differs')
            need(j.get('mouth_policy')!='NO_DIEGETIC_LIP_SYNC_KEEP_SOURCE_EXPRESSION' and st.get('mouth_policy')!='NO_DIEGETIC_LIP_SYNC_KEEP_SOURCE_EXPRESSION','narrator head exposure cannot be reused for diegetic speech')
            view=(st.get('geometry') or {}).get('view');expression=st['expression_role'];visemes=sorted({x['phone']['viseme'] for u in byrate for x in u['phones']})
            # Exact current approved *expression* reference is not a viseme.
            # No component catalogue presently contains the latter, and
            # head capsule endpoints cannot locate mouth or prove occlusion.
            expr=j['reference_assets'].get(expression) if j['pack'] is not None else None
            roles=[dict(actor=a,component='mouth',side='C',view=view,expression=expression,viseme=v,required_role=('mouth:'+view+':'+expression+':'+v if view=='front' else None),role_template='mouth:<exact independently reviewed directional view>:'+expression+':'+v,component_ref=None,local_geometry=None,view_authority='HEAD_FACING_PROXY_ONLY_EXACT_SIGNED_CHARACTER_VIEW_REQUIRED',source_expression_reference=expr,required_geometry='independently observed actor-specific mouth landmarks, head-local anchors, scale, directional occlusion and pose compatibility') for v in visemes]
            row=dict(event=eid,source=e['source'],unit=e['unit'],action=e['action'],shot=shot,i=i,actor=a,destination=j['destination'],head_work=j['id'],head_pose_sha256=j['performance_pose_sha256'],camera_sha256=j['camera_sha256'],pack=j['pack'],expression_reference=expr,exact_native_phone=copy.deepcopy(r),required_components=roles,export_intersections=byrate,geometry=j['geometry'],geometry_authority='HEAD_PART_ONLY_NOT_MOUTH_OR_OCCLUSION',status='HOLD_MISSING_APPROVED_MOUTH_COMPONENT_AND_GEOMETRY',production_blocking=True)
            if j.get('asset_actor'):
                row['asset_actor']=j['asset_actor'];row['actor_binding']=copy.deepcopy(j['actor_binding'])
                for req in roles:req['asset_actor']=j['asset_actor']
            row['id']=PO.digest(row);result['jobs'].append(row);result['holds'].append(dict(job=row['id'],reason='exact independent mouth geometry and expression/view/viseme component missing; no generic fallback'))
        for p in phones:
            for rate in (24,48,60):
                lo,hi=p['samples'];cursor=lo;missing=[]
                for a0,b0 in sorted(covered.get((rate,(lo,hi)),[])):
                    if cursor<a0:missing.append([cursor,a0])
                    cursor=max(cursor,b0)
                if cursor<hi:missing.append([cursor,hi])
                if missing:result['holds'].append(dict(event=eid,actor=a,phone=p,rate=rate,uncovered_sample_ranges=missing,reason='current scoped guide lacks full exported phone coverage'))
    result['holds'].extend(copy.deepcopy(speech['holds']));return result


def prepare(m,speech_id,performance_id,guide_id,root,project,*,roles,numeric_id=None,calibration_ids=()):
    """Recompute exact registered speech, native geometry and head exposures.
    No new gate, provider, registration or work dispatch.
    """
    from finish import performance_work_orders as PO,adopted_performance as AP
    AP.require_native_read(m,[speech_id,performance_id,guide_id],'speech-mouth-work')
    if calibration_ids:
        from studio import media_authority as MA
        from finish import mouth_calibration as MC
        MA.active(MC.KIND,'speech-mouth-frame-proof','speech-mouth-work') # do not hash private calibration/asset bytes during a diagnostic run
    live=Manifest(m.path,project=m.project,trust=m.trust);need(live.d==m.d,'manifest changed before mouth work')
    A=live.d['artifacts'];a=A[speech_id];need(a['kind']==SP.KIND and a['draft'],'exact speech diagnostic required')
    SM.security_closure(live,[speech_id,performance_id,guide_id]+([numeric_id] if numeric_id else [])+list(calibration_ids))
    def doc(i):return W.exact_json(SM.read(live.file(i),A[i]['sha256']),'registered mouth work input')
    speech=SP.derive_registered(live,[p['id'] for p in a['parents'] if A[p['id']]['kind']!='code']);need(speech==doc(speech_id),'registered speech differs from independent replay')
    need(all(speech['inputs'][k]['id']==roles[k] for k in ('plan','stage','motion')),'exact speech/head registered role identity differs')
    work=PO.prepare(live,performance_id,guide_id,root,project,roles=roles,numeric_id=numeric_id)
    d=derive(speech,work,doc(performance_id),doc(guide_id));d['inputs']={i:SR.pin(live,i) for i in [speech_id,performance_id,guide_id]+([numeric_id] if numeric_id else [])+list(calibration_ids)}
    from finish import mouth_calibration as MC
    records={}
    for i in calibration_ids:
        z=MC.registered(live,i,project=project);k=(z['actor'],z['view'],z['expression'],z['viseme']);need(k not in records,'duplicate mouth calibration role');records[k]=(i,z)
    used=set()
    for row in d['jobs']:
        for req in row['required_components']:
            k=(req.get('asset_actor',req['actor']),req['view'],req['expression'],req['viseme']);hit=records.get(k)
            if not hit:continue
            i,z=hit;need(row['pack'] is not None and z['inputs']['pack']['id']==row['pack']['id'] and z['inputs']['pack']['sha256']==row['pack']['sha256'] and req['source_expression_reference'] is not None and z['source_expression']['sha256']==req['source_expression_reference']['sha256'],'calibrated mouth belongs to a different approved pack/expression')
            used.add(i);req['candidate_calibration']=SR.pin(live,i)
            req['calibration_authority']='INDEPENDENT_COMPONENT_RECORD_ONLY_NATIVE_VIEW_OCCLUSION_STILL_UNPROVED'
        old=row['id'];row['id']=PO.digest({k:v for k,v in row.items() if k!='id'})
        for h in d['holds']:
            if h.get('job')==old:h['job']=row['id']
    need(used==set(calibration_ids),'unused or ambiguous selected mouth calibration')
    need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'manifest changed during mouth work');return d


def selected(m,root,project,ids):
    from finish import performance_record as PR,mouth_calibration as MC
    A=m.d['artifacts'];s=[i for i in ids if A[i]['kind']!='code'];need(len(s)==len(set(s)),'duplicate mouth work input')
    def one(kinds,optional=False):
        q=[i for i in s if A[i]['kind'] in kinds];need(len(q)==1 or optional and not q,'missing/ambiguous mouth work role '+str(kinds));return q[0] if q else None
    sp=one((SP.KIND,));p=one((PR.EXPOSURE,));g=one(('native-guides',));n=one(('cel-job-set','production-cel-job-set'),True);cal=[i for i in s if A[i]['kind']==MC.KIND]
    need(set(s)=={sp,p,g,*([n] if n else []),*cal},'foreign mouth work role')
    pd=W.exact_json(SM.read(m.file(p),A[p]['sha256']),'performance input');r,want=PR.roles(m,pd)
    need({x['id'] for x in A[p]['parents'] if A[x['id']]['kind']!='code'}==want,'performance record lacks exact selected roles')
    return prepare(m,sp,p,g,root,project,roles=r,numeric_id=n,calibration_ids=cal)


def gate(c):
    from finish import performance_record as PR
    from world import state_gate as WG
    from finish.production_cels import Hold as NativeHold
    def row(v,msg,kind='measured'):
        r=PR.row(c,'MOUTH-WORK-01',v,msg,kind);r['evidence'].update(checker='finish/speech_mouth_work.py',checker_version=RULES);return r
    try:
        from finish import adopted_performance as AP
        AP.require_native_read(c.m,[c.id],'speech-mouth-work')
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a['draft'],'mouth work must remain diagnostic')
        ids=[x['id'] for x in a['parents'] if S[x['id']][0]['kind']!='code'];d=selected(m,c.root,c.project,ids)
        need(d==WG.read(c.file) and d['production_eligible'] is False and d['provider_authorized'] is False,'mouth work differs from independent replay or claims authority')
        need(WG.snapshot(c)[1]==S,'mouth work lineage changed')
        return [row('PASS','exact measured phone/exposure work replay; no narrator lip sync'),row('NEEDS REVIEW','native mouth visibility/art and exact independent C2 mouth roles not approved; no dispatch','declared')]
    except NativeHold as e:return [row('NEEDS REVIEW',e,'declared')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
REGISTRY=[dict(id='MOUTH-WORK-01',family='mouth-work',purpose='exact source-phone and existing head-work exposure replay, no artist/audio approval',applies_to=['studio'],inputs=[SP.KIND,'performance-exposure','native-guides',KIND],unit='item',tolerance='exact immutable role and sample/exposure scope',tolerance_source='independent supplied speaker and current registered native pose',department='finishing',severity='blocking',checker='finish/speech_mouth_work.py:gate',controls=['speech_mouth_work:test_signed_source_clock_into_explicit_mock_head_geometry'],faults=['speech_mouth_work:test_wrong_source_phone_head_and_camera','mouth_calibration:test_actual_missing_artwork_gate'])]
