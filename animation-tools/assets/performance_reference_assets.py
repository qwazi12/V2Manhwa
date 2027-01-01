"""Source-first face/mouth supplements through the existing design transport.

No provider or media operation now. Future private observation checks actual
candidate bytes, current same-source signer and independent reviewer. Base
C2/C3/rig and source plan are immutable; this is not another asset pack.
"""
from collections import Counter
from contextlib import nullcontext
from pathlib import Path
from manifest import Manifest
from assets import scene_performance_work as P,design_dispatch as DD,design_returns as DR,design_adoption as DA,historical_character_archive as HA
from finish import production_cels as PC,production_cel_worker as CW,art_dispatch as AD,cel_review_identity as RI,mouth_calibration as MC
from studio import role_output as RO,media_authority as MA
from world import precipitation_coordinator as TREE,native_environment_intent as NEI
from motion import worker as W

WORKER='assets/performance_reference_assets.py'
REQUEST='performance-reference-request';JOBS='performance-reference-art-jobs';OBS='performance-reference-observation';APPROVED='approved-performance-reference';REUSE='performance-reference-reuse'
MODES=(REQUEST,JOBS,OBS,APPROVED,REUSE);RULES='performance-reference-assets-2'
INTENT_GATE='performance-reference-intent';INTENT_RULE=INTENT_GATE+'-1'
RAW_REVIEW='performance-reference-raw-review';RAW_RULE=RAW_REVIEW+'-1'
OWNER_GATE='performance-reference-owner';OWNER_RULE=OWNER_GATE+'-1'
TOOL=NEI.TOOL
need=PC.need;hold=PC.wait

def declaration(mode,id,job=None):
    need(mode in MODES and AD.ident(id),'exact performance reference identity')
    if mode==JOBS:return dict(id=id,kind=DD.JOB_KIND,path=RO.scoped(id,'design-art-jobs.json'))
    if mode==REQUEST:return dict(id=id,kind=mode,path=RO.scoped(id,mode+'.json'))
    need(W.ishex(job),'exact performance reference role job')
    return dict(id=id,kind=mode,path=RO.scoped(id,mode+'-'+job+'.json'),job=job)

def roles(mode,kinds):
    q=Counter(kinds)
    if mode==REQUEST:
        n=q.pop(P.KIND,0);return n>0 and q==Counter(TOOL)
    if mode==JOBS:
        q.pop(APPROVED,0);n=q.pop("design-view-materialized",0)+q.pop(DD.RAW_KIND,0);return n>0 and q==Counter({REQUEST:1})
    if mode==OBS:return q==Counter({DD.JOB_KIND:1,DR.PACK_KIND:1,DD.RAW_KIND:1})
    return (mode==APPROVED and q==Counter({OBS:1})) or (mode==REUSE and q==Counter({REQUEST:1,APPROVED:1}))

def digest(x):return W.sha(W.canon(x))
def appearance(job,pack,refs,source_event):
    """Exact source-role appearance, not interchangeable by scene or name."""
    need(job['job']==digest({k:v for k,v in job.items() if k!='job'}) and job['asset_actor']==pack['actor']==DA.stable_actor(job['canonical_entity']) and job['state']==pack['active_state'] and job['sheet']['sha256']==pack['sheet']['sha256'] and job['rig']['sha256']==pack['skeleton']['sha256'],'foreign source performance job or actual base pack')
    prior=digest(dict(asset_actor=job['asset_actor'],state=job['state'],base_pack=job['base_pack'],rig=job['rig'],role=job['role']));need(job['reuse_role']==prior,'changed stable source role')
    sv=pack['source_views'];body=[x for x in pack['body'] if x['part']=='head' and x['side']=='C' and x['actor']==pack['actor']]
    need(len(body)==1 and body[0]['geometry']==job['head_geometry'] and body[0]['material'] in pack['materials'],'exact source approved head geometry/material required')
    mat=pack['materials'][body[0]['material']];need(mat['palette_key']=='head' and set(mat)>= {'palette_key','rgb_by_light'} and 'neutral' in mat['rgb_by_light'],'exact source approved head palette required')
    need(len(refs)==len(job['references']) and { (a['source']['id'],a['source']['sha256']) for a in refs }=={(a['id'],a['sha256']) for a in job['references']} and all(a['artifact']['sha256']==a['source']['sha256'] for a in refs),'exact approved source artwork references required')
    need(len({r['source']['id'] for r in refs})==len(refs) and len({r['artifact']['id'] for r in refs})==len(refs),'aliased source artwork reference')
    # Reference role is not interchangeable merely because the selected bytes
    # are in this actor's approved pack. Recompute the exact source direction
    # and expression role from the pack, including existing/repaint status.
    turn=sv['turnarounds'];expr=sv['expressions'];expression=job['expression']
    if job['role'].startswith('mouth:'):
        need(job['view'] in MC.VIEWS and job.get('existing_reference') is None and job['disposition']=='CALIBRATE_OR_ACQUIRE_EXACT_SOURCE_MOUTH_COMPONENT_WITHOUT_REPLACING_BASE_C3','foreign mouth reference disposition')
        expected=[turn[job['view']]]+([expr[expression]] if expression in expr else [])
    else:
        known=expr.get(expression);existing=P.role_ref(known,'design') if known is not None else None
        need(job.get('existing_reference')==existing and job['disposition']==('REUSE_APPROVED_BASE_EXPRESSION_REFERENCE_ONLY' if known is not None else 'NEW_INDEPENDENT_EXPRESSION_REFERENCE_REQUIRED'),'wrong exact base expression reuse or acquisition disposition')
        expected=[known] if known is not None else [expr['neutral'],*[turn[v] for v in ('front','side','back','threequarter')]]
    by_id={r['id']:r for r in expected}
    need(len(by_id)==len(expected) and len(refs)==len(expected) and {P.role_ref(r,'design')['id'] for r in expected}=={r['source']['id'] for r in refs},'wrong exact approved directional/expression source role')
    for r in refs:
        src=r['source'];want=by_id[src['id']]
        need(all(src.get(k)==v for k,v in want.items()),'foreign canonical view geometry, identity or artwork bytes')

    d={k:job[k] for k in ('source_entity','canonical_entity','asset_actor','state','sheet','rig','base_pack','adoption','head_geometry','base_geometry_sha256','role','expression','disposition')}
    d.update(source_event=source_event,source_refs=sorted(refs,key=lambda x:x['source']['id']),source_material=mat,existing_reference=job.get('existing_reference'))
    if job['role'].startswith('mouth:'):
        need(job['view'] in MC.VIEWS and job['role']=='mouth:'+job['view']+':'+job['expression']+':'+job['viseme'] and job['viseme'] in set(P.SP.PHONE.values()) and job['view_yaw']==sv['turnarounds'][job['view']]['yaw'] and job['mouth_geometry'] is None,'wrong exact source mouth role or invented geometry')
        d.update(view=job['view'],view_yaw=job['view_yaw'],viseme=job['viseme'])
    else:need(job['role']=='expression:'+job['expression'],'unknown requested performance reference role')
    return d

def group(work_rows,assets,source_event):
    """Re-use same exact appearance only, preserve all distinct local uses."""
    by={};seen=set();scenes=set()
    for wp,w in work_rows:
        need(wp['kind']==P.KIND and w['format']==P.RULES and w['source_event']==source_event and w['scene'] not in scenes and all(w[k] is False for k in ('base_asset_replacement','art_approved','provider_authorized','performance_verified','production_release')),'foreign/draft/duplicate scene work')
        scenes.add(w['scene'])
        jobs={j['job']:j for a in w['actors'] for j in a['jobs']};need(len(jobs)==sum(len(a['jobs']) for a in w['actors']),'duplicate local performance work job')
        for a in w['actors']:
            for j in a['jobs']:
                need(j['job'] not in seen and j['scene_scope']['scene']==w['scene'] and j['scene_scope']['source_event']==source_event and j['scene_scope']['review_sha256']==w['review_sha256'],'foreign local performance job source/timing scope');seen.add(j['job'])
                common=a['actor'];identity=('scene_scope','source_entity','canonical_entity','asset_actor','state','sheet','rig','base_pack','adoption','head_geometry','base_geometry_sha256')
                need(all(j[k]==common[k] for k in identity),'wrong source scene actor row, wardrobe state or approved geometry')
                k=j['base_pack']['id'];need(k in assets and assets[k]['pin']==j['base_pack'],'foreign current actor pack')
                a0=assets[k];refs=[a0['references'][r['id']] for r in j['references']]
                d=appearance(j,a0['pack'],refs,source_event)
                if j['role'].startswith('mouth:'):
                    need(len(j['needs'])==1 and j['needs'][0] in jobs,'missing exact source face work dependency');f=jobs[j['needs'][0]]
                    need(f['role']=='expression:'+j['expression'] and all(f[x]==j[x] for x in identity),'foreign source actor expression dependency')
                    d['face_reuse_role']=f['reuse_role']
                k=j['reuse_role'];row=by.setdefault(k,dict(reuse_role=k,appearance=d,appearance_sha256=digest(d),uses=[]))
                need(row['appearance']==d,'same reusable role but source appearance, view, material or identity differs')
                row['uses'].append(dict(work=wp,scene=w['scene'],job=j['job'],source_actions=j.get('source_actions',[]),source_events=j.get('source_events',[])))
    return [dict(r,uses=sorted(r['uses'],key=lambda x:(x['scene'],x['job']))) for _,r in sorted(by.items())]

def approved_face(row,approved,rows):
    """Exact expression source used for this mouth role, never new base art."""
    face=rows.get(row['appearance']['face_reuse_role']);need(face is not None,'current exact face source not in complete work request')
    d=face['appearance'];need(d['role']=='expression:'+row['appearance']['expression'] and all(d[k]==row['appearance'][k] for k in ('source_entity','canonical_entity','asset_actor','state','base_pack','rig','sheet','adoption','base_geometry_sha256','head_geometry','source_material','source_event')),'wrong face source expression/actor/state/geometry')
    if d['existing_reference'] is not None:
        hit=[r for r in d['source_refs'] if r['source']['id']==d['existing_reference']['id'] and r['source']['sha256']==d['existing_reference']['sha256']]
        need(len(hit)==1,'missing reused base expression exact source');return hit[0],None
    hit=[x for x in approved if x['appearance_sha256']==face['appearance_sha256'] and x['appearance']==d]
    hold(len(hit)==1,'actual independently reviewed and owner approved supplemental face reference required before mouth acquisition')
    a=hit[0];return dict(source=a['source_reference'],artifact=a['raw']),a['pin']

def request_packet(req,pin,scope,canvas):
    need(type(canvas) is list and len(canvas)==2 and all(type(x) is int and 64<=x<=4096 for x in canvas),'exact bounded candidate canvas')
    need(type(scope) is list and scope and scope==sorted(set(scope)),'unique selected appearance IDs required')
    by={r['appearance_sha256']:r for r in req['rows']};need(len(by)==len(req['rows']) and set(scope)<=set(by),'foreign exact source appearance')
    need(all(by[x]['appearance']['existing_reference'] is None for x in scope),'no new art for existing independently approved base expression')
    return dict(format=INTENT_RULE,request=pin,appearance_ids=scope,canvas=canvas,provider_authorized=False,production_release=False)

def dispatch_recipe(req,rp,packet,approved):
    need(packet==request_packet(req,rp,packet['appearance_ids'],packet['canvas']),'wrong exact current supplemental request scope')
    by={r['appearance_sha256']:r for r in req['rows']};rows={r['reuse_role']:r for r in req['rows']};jobs=[];refs={};used=set()
    for h in packet['appearance_ids']:
        row=by[h];d=row['appearance'];need(not any(a['appearance_sha256']==h and a['appearance']==d for a in approved),'approved exact same-source reference must be reused, not regenerated')
        src=list(d['source_refs']);deps=[]
        if d['role'].startswith('mouth:'):
            face,ap=approved_face(row,approved,rows)
            if face not in src:src.append(face)
            if ap:deps.append(ap);used.add(ap['id'])
        sources=sorted((x['source'] for x in src),key=lambda x:x['id'])
        for x in src:refs[x['artifact']['id']]=x['artifact']
        for x in deps:refs[x['id']]=x
        detail=dict(geometry=d['head_geometry'],material=d['source_material'],source_roles=sources,appearance_sha256=h,appearance=d,uses=row['uses'],approved_face=deps)
        j=dict(work_job=h,subject=dict(kind='character',canonical_entity=d['canonical_entity'],actor=d['asset_actor'],plan_subject=d['source_entity']),source_spans=[],requirements_sha256=digest(detail),role=d['role'],state=d['state'],canvas=packet['canvas'],disposition='PAINT_CANDIDATE',side='C',view=d.get('view','front'),component=detail,independent_component_art=True,performance_reference=True)
        j['id']=AD.digest(j);jobs.append(j)
    need(used=={a['pin']['id'] for a in approved},'unused/foreign approved face reference selected')
    out=dict(format=DD.FORMAT,version=DD.RULES,authority='SOURCE_PERFORMANCE_CANDIDATE_WORK_ORDER_ONLY',work_order=rp,intent=rp,model=req['model'],references=sorted(refs.values(),key=lambda x:x['id']),jobs=sorted(jobs,key=lambda x:x['id']),provider_authorized=False,art_approved=False,production_release=False)
    out['jobs_sha256']=AD.digest(out);return out

def review_shape(j,raw,measured,packet):
    c=j['component'];d=c['appearance'];need(type(packet) is dict and set(packet)=={'job','appearance_sha256','raw','decoded_pixel_sha256','source_roles','source_material','identity_observed','role_observed','palette_observed','landmarks','mouth_plane'} and packet['job']==j['id'] and packet['appearance_sha256']==c['appearance_sha256'] and packet['raw']==raw and packet['decoded_pixel_sha256']==measured['decoded_pixel_sha256'] and packet['source_roles']==c['source_roles'] and packet['source_material']==d['source_material'],'foreign exact candidate/source appearance independent measurement')
    need(all(isinstance(packet[k],str) and len(packet[k].strip())>=20 for k in ('identity_observed','role_observed','palette_observed')),'specific independent identity, expression/viseme and source palette evidence required')
    if d['role'].startswith('mouth:'):
        need(measured['channels']==4 and set(packet['landmarks'])==set(MC.MARKS) and type(packet['mouth_plane']) is dict,'isolated mouth RGBA and independent calibrated landmarks required')
    else:
        need(packet['mouth_plane'] is None and set(packet['landmarks'])=={'left_eye','right_eye','mouth_center'},'independent complete expression landmark roster required')
    return packet

def review_geometry(j,packet,rgba,source_view,source_expression):
    import numpy as np
    d=j['component']['appearance']
    if d['role'].startswith('mouth:'):
        need(source_view is not None and source_expression is not None,'exact approved view/expression source sizes required')
        return MC.validate_geometry(dict(landmarks=packet['landmarks'],mouth_plane=packet['mouth_plane'],head_geometry=d['head_geometry'],source_view=source_view,source_expression=source_expression),rgba)
    marks=packet['landmarks'];need(all(DA.point(v,rgba.shape[1],rgba.shape[0]) for v in marks.values()) and len({tuple(v) for v in marks.values()})==3,'missing/duplicate actual expression landmarks')
    for v in marks.values():
        x,y=map(round,v);need(0<=x<rgba.shape[1] and 0<=y<rgba.shape[0] and (rgba.shape[2]==3 or rgba[y,x,3]>=128),'expression mark outside actual visible paint')
    return True

def approval_record(obs,op,raw,*,owner_event):
    need(obs['format']==OBS+'-1' and obs['raw']==raw and obs['art_approved'] is False and obs['production_release'] is False and owner_event and obs['appearance_sha256']==digest(obs['appearance']) and obs['measurement']['raw']==raw and obs['measurement']['appearance_sha256']==obs['appearance_sha256'] and obs['reviewer_event'],'current exact measured independent candidate receipt required')
    return dict(format=APPROVED+'-1',observation=op,raw=raw,appearance=obs['appearance'],appearance_sha256=obs['appearance_sha256'],source_reference=dict(id='performance:'+obs['appearance_sha256'],sha256=raw['sha256'],size=obs['canvas']),reviewer_event=obs['reviewer_event'],owner_event=owner_event,calibration=obs['measurement'],authority='INDEPENDENTLY_APPROVED_SUPPLEMENTAL_REFERENCE_ONLY_NO_BASE_C3_REPLACEMENT',base_asset_replacement=False,production_release=False)

def reuse(record,row):
    need(record['format']==APPROVED+'-1' and record['appearance_sha256']==row['appearance_sha256'] and record['appearance']==row['appearance'] and record['authority']=='INDEPENDENTLY_APPROVED_SUPPLEMENTAL_REFERENCE_ONLY_NO_BASE_C3_REPLACEMENT' and record['base_asset_replacement'] is record['production_release'] is False,'foreign/stale source appearance; no reusable supplemental asset')
    return dict(reference=record['source_reference'],raw=record['raw'],current_uses=row['uses'],appearance_sha256=row['appearance_sha256'],performance_verified=False)

def read(rec,i):return DA._read(rec,i)
def pin(rec,i):return PC.pin(rec[i][1])
def exact_role(rec,ids,kind):
    z=[i for i in ids if rec[i][1]['kind']==kind];need(len(z)==1,'exact selected '+kind+' required');return z[0]
def selected(rec,ids):return [i for i in ids if rec[i][1]['kind']!='code']
def exact_ancestor(m,rec,parent,ref,kind,gate):
    i=ref['id'];need(i in m._upstream(parent) and i in rec and ref==pin(rec,i) and rec[i][1]['kind']==kind and DA.approved_live(m,i,gate),'foreign or stale exact current '+kind+' source');return i
def raw_reference(m,rec,pi,ref):
    from assets.design_paths import resolve
    p=resolve(m.root,ref['file']);hits=[i for i in m._upstream(pi) if i in rec and rec[i][0]==p and rec[i][1]['sha256']==ref['sha256'] and rec[i][1]['kind']=='design-view-materialized']
    need(len(hits)==1 and DA.approved_live(m,hits[0],'view-materialized'),'exact current approved C2 reference bytes not independently registered')
    return dict(source=ref,artifact=pin(rec,hits[0]))

def context(m,c,rec,s,g):
    MA.active(REQUEST)
    ids=selected(rec,s);need(roles(REQUEST,(rec[i][1]['kind'] for i in ids)) and not selected(rec,g) and m.source_ok() and all(not a['draft'] for _,a in rec.values()),'exact current work and approved source tool records required')
    PC.approved(c,m,[*s,*g]);roots={a['id']:a for a in m.source_scope()['inputs']};tool={k:exact_role(rec,ids,k) for k in TOOL};tp={k:pin(rec,i) for k,i in tool.items()}
    for k,v in tp.items():need(v['id'] in roots and all(roots[v['id']][x]==v[x] for x in ('kind','version','fp','sha256')),'tool not already current source-authorized')
    model=NEI.model_scope(read(rec,tool['provider-model']),read(rec,tool['provider-command']),tp);assets={};works=[];event=m.d['source']['event']
    for i in ids:
        if rec[i][1]['kind']!=P.KIND:continue
        need(DA.approved_live(m,i,'performance-asset-work'),'actual source-local timing and actor performance work witness required')
        w=read(rec,i);need(w['source_event']==event,'foreign current source event');works.append((pin(rec,i),w))
        for a in w['actors']:
            j=a['actor'];pi=exact_ancestor(m,rec,i,j['base_pack'],'asset-pack','pack')
            need(DA.approved_live(m,pi,'visual-art'),'current independently reviewed base pack required')
            if pi in assets:continue
            pk=read(rec,pi);sv=pk['source_views'];R={}
            for r in [*sv['turnarounds'].values(),*sv['expressions'].values()]:
                need(r['id'] not in R,'duplicate exact source artwork role');R[r['id']]=raw_reference(m,rec,pi,r)
            assets[pi]=dict(pin=pin(rec,pi),pack=pk,references=R)
    rows=group(works,assets,event)
    return dict(format=REQUEST+'-1',works=sorted([p for p,_ in works],key=lambda x:x['id']),source_event=event,tools=tp,model=model,rows=rows,authority='EXACT_SHARED_SOURCE_APPEARANCE_WORK_ONLY',provider_authorized=False,production_release=False)

def verify_review_current(m,rec,obs):
    """Recheck both current independently signed packets before approval/reuse.
    Optional raw-review signatures are not covered by a file hash alone."""
    from studio.art_terminal_verifier import signed
    from assets import generated_design_observation as GO
    from assets.design_review_identity import independent_generated
    ji,ci,ri,sh=(obs['job_set']['id'],obs['candidate_pack']['id'],obs['raw']['id'],obs['appearance']['sheet']['id'])
    need(all(i in rec for i in (ji,ci,ri,sh)) and all(obs[k]==pin(rec,i) for k,i in [('job_set',ji),('candidate_pack',ci),('raw',ri)]) and obs['appearance']['sheet']==pin(rec,sh),'foreign current supplemental raw-review pins')
    J=read(rec,ji);C=read(rec,ci);iv=signed(m,rec[ci][1],GO.GATE,GO.RULES,'reviewer')
    need(iv['evidence']==intake_evidence(J,C,pin(rec,ji),pin(rec,ci)),'independent candidate intake changed')
    for item in J['jobs']:
        sp=item['component']['appearance']['sheet'];s0=exact_ancestor(m,rec,ji,sp,'character-sheet','character-sheet')
        independent_generated(m,iv,rec,[ji,s0],ji,sheet_id=s0)
    rv=signed(m,rec[ri][1],RAW_REVIEW,RAW_RULE,'reviewer')
    need(rv['event']==obs['reviewer_event'] and len(rv['evidence'])==1 and rv['evidence'][0].get('packet')==obs['measurement'],'raw independent source observation signature changed')
    independent_generated(m,rv,rec,[ji,sh],ji,sheet_id=sh)
    return rv

def current_approved(m,rec,i):
    a=rec[i][1];need(a['kind']==APPROVED and not a['draft'] and DA.approved_live(m,i,'approved-reference'),'actual independent current supplemental approval required')
    d=read(rec,i);need(d['appearance']['source_event']==m.d['source']['event'] and d['appearance_sha256']==digest(d['appearance']) and not d['base_asset_replacement'] and not d['production_release'],'stale supplemental source appearance')
    oi=exact_ancestor(m,rec,i,d['observation'],OBS,'reference-observation');obs=read(rec,oi)
    from assets.design_review_identity import source_owner
    v=source_owner(m,rec[oi][1],OWNER_GATE,OWNER_RULE);need(v['evidence']==owner_evidence(obs,pin(rec,oi)) and d==approval_record(obs,pin(rec,oi),obs['raw'],owner_event=v['event']),'current owner exact supplemental acceptance differs')
    need(d['raw']['id'] in m._upstream(oi) and d['raw']==pin(rec,d['raw']['id']),'stale exact approved raw reference')
    verify_review_current(m,rec,obs)
    return dict(d,pin=pin(rec,i))

def prior_guards(m,rec,g):
    ids=selected(rec,g)
    need(all(rec[i][1]['kind']==DD.JOB_KIND and any(m.d['artifacts'].get(p['id'],{}).get('kind')==REQUEST for p in rec[i][1]['parents']) for i in ids),'only current previous supplemental candidate jobset guard roles allowed')
    return ids

def dispatch(m,c,rec,s,g):
    MA.active(JOBS);ids=selected(rec,s);need(roles(JOBS,(rec[i][1]['kind'] for i in ids)) and all(not a['draft'] for _,a in rec.values()),'exact current supplemental jobs roles');prior_guards(m,rec,g)
    ri=exact_role(rec,ids,REQUEST);req=read(rec,ri);need(DA.approved_live(m,ri,'reference-request') and req['source_event']==m.d['source']['event'],'current exact supplemental request missing');PC.approved(c,m,[*s,*g])
    from assets.design_review_identity import source_owner
    v=source_owner(m,rec[ri][1],INTENT_GATE,INTENT_RULE);e=v['evidence'];need(len(e)==1 and set(e[0])=={'rule','verdict','observed','packet'} and e[0]['rule']==INTENT_GATE and e[0]['verdict']=='PASS' and isinstance(e[0]['observed'],str) and len(e[0]['observed'])>=8,'exact actual source owner supplemental scope missing')
    approved=[current_approved(m,rec,i) for i in ids if rec[i][1]['kind']==APPROVED];d=dispatch_recipe(req,pin(rec,ri),e[0]['packet'],approved)
    need(set(ids)=={ri,*[r['id'] for r in d['references']]},'exact selected source-reference artwork and approved face dependency required')
    # An enrolled provider is not implied. Any repeated candidate across a
    # different currently registered job set is refused, even if scenes change.
    for i,a in m.d['artifacts'].items():
        if i==getattr(c,'id',None) or a['kind']!=DD.JOB_KIND or a['draft'] or not any(m.d['artifacts'].get(p['id'],{}).get('kind')==REQUEST for p in a['parents']):continue
        # Reading a prior unrelated private jobset is not authorized by this
        # scope. Hold rather than hash it or authorize duplicate work.
        if i not in rec:raise PC.Hold('other supplemental candidate work on record: require explicit current reuse/retake reconciliation before dispatch')
        other=read(rec,i);need(not {x['work_job'] for x in other['jobs']} & {x['work_job'] for x in d['jobs']},'duplicate supplemental source appearance candidate work')
    return d

def job_scope(m,project,i):
    a=m.d['artifacts'].get(i,{});ids=PC.selected(a) if a.get('parents') is not None else []
    if not any(m.d['artifacts'].get(j,{}).get('kind')==REQUEST for j in ids):return nullcontext()
    o=HA.producer(m,project,i,WORKER,JOBS)
    return MA.stage_scope(m,project,JOBS,o)

def owner_evidence(obs,op):
    return [dict(rule=OWNER_GATE,verdict='PASS',observed='Owner approved exact independently observed supplemental reference; not base design or performance approval',scope=dict(observation=op,appearance_sha256=obs['appearance_sha256'],raw=obs['raw'],reviewer_event=obs['reviewer_event']))]

def intake_evidence(jobs,pack,jobpin,packpin):
    """Exact metadata roster for the existing independent candidate pack intake
    signature. No copied C2/C3 draft observation or artwork approval."""
    from assets import generated_design_observation as GO
    need(jobs['authority']=='SOURCE_PERFORMANCE_CANDIDATE_WORK_ORDER_ONLY' and pack['format']==DR.PACK_FORMAT and pack['job_set']==jobpin and pack['art_approved'] is False and pack['production_release'] is False,'foreign exact supplemental candidate intake')
    J={j['id']:j for j in jobs['jobs']};C={r['job']:r for r in pack['items']}
    need(J and set(J)==set(C) and len(J)==len(jobs['jobs'])==len(pack['items']),'incomplete exact supplemental candidate intake roster')
    rows=[]
    for i,j in sorted(J.items()):
        r=C[i];need(r['role']==j['role'] and r['subject']==j['subject'] and r['state']==j['state'] and r['raw']['kind']==DD.RAW_KIND and r['raw']['sha256']==r['measurement']['sha256'],'foreign candidate role/identity/raw at intake')
        rows.append(dict(job=i,appearance_sha256=j['work_job'],raw=r['raw'],role=j['role'],subject=j['subject'],state=j['state'],canvas=r['measurement']['canvas'],decoded_pixel_sha256=r['measurement']['decoded_pixel_sha256']))
    need(len({r['raw']['id'] for r in rows})==len(rows) and len({r['decoded_pixel_sha256'] for r in rows})==len(rows),'candidate role alias at intake')
    return [dict(rule=GO.GATE,verdict='PASS',observed='Independent reviewer accepted exact complete supplemental candidate intake roster for separate raw measurements, not artwork approval',scope=dict(job_set=jobpin,candidate_pack=packpin,rows=rows,authority='PERFORMANCE_REFERENCE_INTAKE_ONLY'))]

def observed(m,c,rec,s,g,job):
    MA.active(OBS);ids=selected(rec,s);need(roles(OBS,(rec[i][1]['kind'] for i in ids)) and not selected(rec,g),'exact independent candidate receipt/raw roles')
    ji,ci,ri=[exact_role(rec,ids,k) for k in (DD.JOB_KIND,DR.PACK_KIND,DD.RAW_KIND)]
    PC.approved(c,m,[*s,*g]);need(DA.approved_live(m,ji,DD.GATE) and DA.approved_live(m,ci,'design-candidate-pack') and DA.approved_live(m,ri,'raw-provenance'),'current exact candidate transport witnesses missing')
    J=read(rec,ji);C=read(rec,ci);need(J['authority']=='SOURCE_PERFORMANCE_CANDIDATE_WORK_ORDER_ONLY' and C['job_set']==pin(rec,ji) and ji in m._upstream(ci) and ri in m._upstream(ci),'foreign performance candidate return')
    j=DR.job_for(J,job);hit=[x for x in C['items'] if x['job']==job];need(len(hit)==1 and hit[0]['raw']==pin(rec,ri) and hit[0]['role']==j['role'] and rec[ri][1]['draws']==DR.draws(j),'foreign exact candidate job/role/raw')
    from studio.art_terminal_verifier import signed
    from assets import generated_design_observation as GO
    from assets.design_review_identity import independent_generated
    iv=signed(m,rec[ci][1],GO.GATE,GO.RULES,'reviewer')
    need(iv['evidence']==intake_evidence(J,C,pin(rec,ji),pin(rec,ci)),'foreign or incomplete independent supplemental candidate intake signature')
    for item in J['jobs']:
        sp=item['component']['appearance']['sheet'];sh=exact_ancestor(m,rec,ji,sp,'character-sheet','character-sheet')
        independent_generated(m,iv,rec,[ji,sh],ji,sheet_id=sh)
    v=signed(m,rec[ri][1],RAW_REVIEW,RAW_RULE,'reviewer');d=j['component']['appearance'];sheet=d['sheet']['id'];need(sheet in rec and sheet in m._upstream(ji) and pin(rec,sheet)==d['sheet'],'foreign exact approved current base sheet')
    from assets.design_review_identity import independent_generated
    independent_generated(m,v,rec,[*ids,sheet],ji,sheet_id=sheet);e=v['evidence'];need(len(e)==1 and set(e[0])=={'rule','verdict','observed','packet'} and e[0]['rule']==RAW_REVIEW and e[0]['verdict']=='PASS','independent current exact raw observation required')
    measured,b=DR.measure_png(rec[ri][0],j);need(measured==hit[0]['measurement'],'actual candidate measurement changed');DR.component_distinct(rec,j,measured,b)
    packet=review_shape(j,pin(rec,ri),measured,e[0]['packet'])
    import cv2,numpy as np
    rgba=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_UNCHANGED);need(rgba is not None,'candidate image decode refused')
    refs=j['component']['source_roles'];sv=None;sx=None
    if d['role'].startswith('mouth:'):
        pp=d['base_pack']['id'];need(pp in m._upstream(ji) and pin(rec,pp)==d['base_pack'],'missing exact base actor approval');pk=read(rec,pp);sv=pk['source_views']['turnarounds'][d['view']]
        matches=[r for r in refs if r['id']!=sv['id']];need(len(matches)==1,'exact directional and expression source references required');sx=matches[0]
        need({'id','sha256','size'}<=set(sx),'exact independent expression source dimensions missing')
    review_geometry(j,packet,rgba,sv,sx)
    return dict(format=OBS+'-1',job_set=pin(rec,ji),candidate_pack=pin(rec,ci),job=job,raw=pin(rec,ri),appearance=d,appearance_sha256=j['work_job'],canvas=j['canvas'],measurement=packet,reviewer_event=v['event'],art_approved=False,production_release=False)

def approve(m,c,rec,s,g,job):
    MA.active(APPROVED);ids=selected(rec,s);need(roles(APPROVED,(rec[i][1]['kind'] for i in ids)) and not selected(rec,g),'exact approved observation role')
    oi=ids[0];obs=read(rec,oi);need(obs['job']==job and obs['appearance']['source_event']==m.d['source']['event'] and DA.approved_live(m,oi,'reference-observation'),'current independent measured supplemental source observation required')
    PC.approved(c,m,[*s,*g])
    from assets.design_review_identity import source_owner
    v=source_owner(m,rec[oi][1],OWNER_GATE,OWNER_RULE);need(v['evidence']==owner_evidence(obs,pin(rec,oi)),'owner decision not exact independent current observation');verify_review_current(m,rec,obs);return approval_record(obs,pin(rec,oi),obs['raw'],owner_event=v['event'])

def reuse_current(m,c,rec,s,g,job):
    MA.active(REUSE);ids=selected(rec,s);need(roles(REUSE,(rec[i][1]['kind'] for i in ids)) and not selected(rec,g),'exact current source request and approved supplemental reference required')
    PC.approved(c,m,[*s,*g]);ri=exact_role(rec,ids,REQUEST);ai=exact_role(rec,ids,APPROVED);req=read(rec,ri);need(DA.approved_live(m,ri,'reference-request') and req['source_event']==m.d['source']['event'],'current source appearance request not verified');hits=[r for r in req['rows'] if r['appearance_sha256']==job];need(len(hits)==1,'foreign current source appearance role');a=current_approved(m,rec,ai)
    return dict(format=REUSE+'-1',request=pin(rec,ri),approved=pin(rec,ai),**reuse({k:v for k,v in a.items() if k!='pin'},hits[0]),provider_authorized=False,production_release=False)

def derive(m,c,rec,s,g,mode,job=None):
    need(m.source_ok() and all(not a['draft'] for _,a in rec.values()),'exact current owner source and non-draft evidence required')
    return context(m,c,rec,s,g) if mode==REQUEST else dispatch(m,c,rec,s,g) if mode==JOBS else observed(m,c,rec,s,g,job) if mode==OBS else approve(m,c,rec,s,g,job) if mode==APPROVED else reuse_current(m,c,rec,s,g,job)

def declared_scope(project,o,s,g,rec,mode):
    hits=[a for a in project['stages'] if a.get('run')==['{py}',WORKER,mode] and a.get('makes')==[o]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])==set(selected(rec,s)) and set(hits[0].get('guard_inputs',[]))==set(selected(rec,g)) and (mode==JOBS or not selected(rec,g)),'exact selected current supplemental producer scope')
    return hits[0]

def stage(m,root,project,s,g,output,declared,*,mode,approved_media=False):
    need(approved_media is True,'explicit signed private source/reference read required')
    MA.active(mode);MA.require(m,project,mode,declared);need(declared==declaration(mode,declared['id'],declared.get('job')),'wrong exact scoped reference output')
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,s,g);declared_scope(project,declared,s,g,rec,mode);c.id=declared['id'];d=derive(live,c,rec,s,g,mode,declared.get('job'))
    b=W.canon(d)+b'\n';CW.snapshot_same(live,c,rec,s,g);W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:
        n=CW.snapshot_same(live,c,rec,s,g);need(derive(n,c,rec,s,g,mode,declared.get('job'))==d and f.read_bytes()==b,'actual reference metadata or signed decision changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return dict(format=RULES,mode=mode,output=dict(declared,sha256=W.sha(b)),selected=[pin(rec,i) for i in s],guards=[pin(rec,i) for i in g],provider_authorized=False,production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule={REQUEST:'PRA-01',OBS:'PRA-02',APPROVED:'PRA-03',REUSE:'PRA-04'}.get(mode,'PRA-01')
    def row(v,msg):return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact source appearance, current candidate independent review and owner approval; no base pack change',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current source-local performance work, approved base and shared design candidate lineage',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(mode in (REQUEST,OBS,APPROVED,REUSE) and not a['draft'],'diagnostic supplemental reference not current')
        MA.active(mode);o=HA.require_read_scope(c.m,c.project,c.id,WORKER,mode);m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec,mode)
        rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(rec[c.id][1]==a and o==declaration(mode,c.id,o.get('job')) and scoped and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'foreign supplemental reference output path')
        d=derive(m,c,rec,s,g,mode,o.get('job'));need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'stale reference metadata')
        return row('PASS','exact current supplemental source-reference scope only; no base C3 change or actual performance/release')
    except (PC.Hold,MA.Refused,HA.Hold) as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)

REGISTRY=[dict(id=i,family='source-performance-reference',department='character-design',purpose=p,applies_to=['studio'],inputs=list(MODES)+[DD.JOB_KIND,DD.RAW_KIND,DR.PACK_KIND],unit='artifact',tolerance='exact current source appearance and separately approved reference',tolerance_source='current independent local source work, shared design terminal/raw evidence and owner approval',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual provider/observer/reference media and independent approval not authorized',faults=['performance_reference_assets:test_two_source_groups','performance_reference_assets:test_no_private_scope','performance_reference_assets:test_actual_route_and_optional_intent_never_bypasses']) for i,p in [('PRA-01','exact scene work grouping by approved source appearance'),('PRA-02','exact independently observed candidate artwork and local measurement'),('PRA-03','exact owner approved independent supplemental reference'),('PRA-04','exact independently approved same appearance reuse across source scenes')]]
