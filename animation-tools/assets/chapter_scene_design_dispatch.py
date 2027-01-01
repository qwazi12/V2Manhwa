"""Current canonical chapter work -> shared design candidate jobs, not a plan.
No provider invocation, generated artwork, source metric or design approval.
The independent reviewer must affirm the exact current panel occurrences and
wardrobe state; source uncertainty is never resolved by a signature alone.
"""
from contextlib import nullcontext
from pathlib import Path
from collections import Counter
from assets import design_dispatch as DD, historical_character_archive as HA
from series import chapter_scene_asset_source as C
from finish import production_cels as PC, cel_review_identity as RI, art_dispatch as AD, production_cel_worker as CW
from world import native_environment_intent as NI, precipitation_coordinator as TREE
from motion import worker as W
from studio import media_authority as MA, role_output as RO
from studio.art_terminal_verifier import signed
from manifest import Manifest
WORKER='assets/chapter_scene_design_dispatch.py'
REQUEST='chapter-scene-design-dispatch-request';JOBS='chapter-scene-design-art-jobs';MODES=(REQUEST,JOBS)
RULES='chapter-scene-design-dispatch-1'
OWNER='chapter-scene-design-intent-owner';REVIEW='chapter-scene-design-intent-review'
TOOL=NI.TOOL
need=PC.need

def rules(mode):return RULES
def declaration(mode,i):
    need(mode in MODES and AD.ident(i),'exact chapter design mode')
    return dict(id=i,kind=REQUEST if mode==REQUEST else DD.JOB_KIND,path=RO.scoped(i,mode+'.json'))
def kinds(rec,s):return [rec[i][1]['kind'] for i in s if rec[i][1]['kind']!='code']
def roles(mode,ks):
    n=Counter(ks)
    return n==Counter((C.WORK,*TOOL)) if mode==REQUEST else n.pop(REQUEST,0)==1 and bool(n) and set(n)<= {'data','panel'}
def read(rec,i):return C.read(rec,i)

def roster(work):
    need(work['format']==C.WORK_RULE and work['jobs']==C.jobs(work['scene_scope']),'foreign canonical chapter work roster')
    rows=[]
    for j in work['jobs']:
        s=j['subject'];state=j['source_state_candidate'];req=j['requirements'];panels=j['source_panels']
        holds=[]
        if s['kind']!='character':holds.append('SEPARATE_PROP_OR_ENVIRONMENT_SOURCE_DESIGN_REQUIRED')
        else:
            if not isinstance(state,dict) or not state.get('state'):holds.append('UNKNOWN_CURRENT_CANONICAL_STATE')
            if req['unresolved_expression_roles']:holds.append('UNRESOLVED_EXPRESSION')
            if not panels or any(not u['panels'] for u in j['scene_uses']):holds.append('MISSING_CURRENT_PANEL_OCCURRENCE')
            if j['identity_coverage']['unresolved']:holds.append('UNKNOWN_IDENTITY')
            allowed={'CURRENT_PANEL_BY_PANEL_WARDROBE_HAIR_PALETTE_REVIEW_REQUIRED','EXACT_INDEPENDENT_CURRENT_SOURCE_DESIGN_AND_ART_APPROVAL_REQUIRED','UNKNOWN_HIDDEN_GEOMETRY_OR_ART_REQUIRES_REVIEW'}
            if set(j['holds'])-allowed:holds.append('UNRESOLVED_CURRENT_SOURCE_FACT')
        rows.append(dict(job=j['job_id'],subject=s,canonical_scope=j['canonical_scope'],state=state,panels=panels,scene_uses=j['scene_uses'],requirements_sha256=C.sha(req),holds=holds))
    return rows

def packet_shape(packet,request,pin):
    need(type(packet) is dict and set(packet)=={'format','request','author','canvas','jobs'} and packet['format']==REQUEST+'-owner-1' and packet['request']==pin and type(packet['author']) is str and bool(packet['author'].strip()),'exact current owner chapter design intent')
    jobs=packet['jobs'];need(type(jobs) is list and jobs and len(jobs)<=len(request['jobs']),'nonempty exact authorized actor roster')
    by={x['job']:x for x in request['jobs']};seen=set()
    for j in jobs:
        need(type(j) is dict and set(j)=={'job','state','panel_occurrences','new_design_required'} and j['job'] in by and j['job'] not in seen,'foreign/duplicate chapter work identity')
        src=by[j['job']];need(not src['holds'] and src['subject']['kind']=='character' and j['new_design_required'] is True and j['state']==src['state'],'unresolved current canonical chapter state or exact new-design decision')
        want=[dict(scene=u['scene'],panel=p['panel'],crop_sha256=p['crop_sha256'],entity=p['entity'],index=p['index'],appearance='SAME_EXACT_CURRENT_STATE') for u in src['scene_uses'] for p in u['panels']]
        need(want and j['panel_occurrences']==want,'missing/foreign panel-by-panel appearance review')
        seen.add(j['job'])
    DD.validate_intent(dict(format=DD.INTENT,model=request['model'],canvas=packet['canvas'],work_jobs=sorted(seen)))
    return seen

def owner_evidence(p):return [dict(rule=OWNER,verdict='PASS',observed='Owner requests new character design candidates for exact current chapter panel/state scope, not provider budget or artwork approval',packet=p)]
def reviewer_evidence(p):return [dict(rule=REVIEW,verdict='PASS',observed='Independent reviewer confirmed every exact current panel occurrence and same source wardrobe/hair/palette state; no unseen art or scale approved',packet_sha256=C.sha(p))]

def recipe(work,wp,request,rp,packet,references):
    need(request['work_order']==wp and request['jobs']==roster(work),'foreign exact canonical chapter work request')
    selected=packet_shape(packet,request,rp);by={j['job_id']:j for j in work['jobs']};out=[];wanted=set()
    import re
    for i in sorted(selected):
        j=by[i];s=j['subject'];req=j['requirements'];state=j['source_state_candidate']['state'];need(re.fullmatch(r'[A-Za-z0-9_-]+',state) is not None,'unmapped current state identity')
        rs=[f'turnaround:{x}' for x in req['views']]+[f'expression:{x}' for x in req['expressions']]+[f"hand:{x['side']}:{x['face']}" for x in req['hand_views']]+[f"foot:{x['side']}:{x['view']}" for x in req['foot_views']]
        need(rs and len(rs)==len(set(rs)),'incomplete/duplicate source role')
        for p in j['source_panels']:
            need(p['entity']==s['canonical_entity'] and W.ishex(p['crop_sha256']),'foreign current panel role');wanted.add(p['crop_sha256'])
        for role in rs:
            need(re.fullmatch(r'[A-Za-z0-9_-]+(?::[A-Za-z0-9_-]+)*',role) is not None,'unmapped exact design role')
            row=dict(work_job=i,subject=dict(plan_subject=s['source_entity'],canonical_entity=s['canonical_entity'],kind='character'),source_spans=j['source_panels'],requirements_sha256=C.sha(dict(requirements=req,state=j['source_state_candidate'],source_scene_scope=j['scene_uses'])),role=role,state=state,canvas=packet['canvas'],disposition='PAINT_CANDIDATE')
            out.append(dict(row,id=AD.digest(row)))
    need(wanted and len(references)==len(wanted) and {r['sha256'] for r in references}==wanted and len({r['id'] for r in references})==len(wanted) and all(r['kind'] in ('panel','data') for r in references),'exact complete unique selected original panel crop roster required')
    result=dict(format=DD.FORMAT,version=DD.RULES,authority='CHAPTER_SCENE_DESIGN_CANDIDATE_WORK_ORDER_ONLY',work_order=wp,intent=rp,model=request['model'],references=sorted(references,key=lambda r:r['id']),jobs=sorted(out,key=lambda j:j['id']),provider_authorized=False,art_approved=False,production_release=False)
    result['jobs_sha256']=AD.digest(result);return result

def request(m,c,rec,s,g):
    MA.active(REQUEST);ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(REQUEST,kinds(rec,s)) and not kinds(rec,g) and m.source_ok() and all(not a['draft'] for _,a in rec.values()),'exact current authorized chapter work and four tools')
    PC.approved(c,m,ids);by={rec[i][1]['kind']:i for i in ids};wi=by[C.WORK];a=rec[wi][1]
    from gateset import Ctx
    with MA.stage_scope(m,c.project,C.WORK,C.declaration(C.WORK,wi)):
        need([x['verdict'] for x in C.gate(Ctx(c.root,c.project,rec[wi][0],m=m,id=wi))]==['PASS'],'fresh exact chapter work independently replayed')
    MA.active(REQUEST);work=read(rec,wi);need(work['source_event']==m.d['source']['event'],'source owner grant changed')
    roots={p['id']:p for p in m.d['source']['scope']['inputs']};pins={k:PC.pin(rec[by[k]][1]) for k in TOOL}
    for p in pins.values():need(p['id'] in roots and all(p[k]==roots[p['id']][k] for k in ('id','kind','version','fp','sha256')),'tool absent from exact preauthorized source root')
    model=NI.model_scope(read(rec,by['provider-model']),read(rec,by['provider-command']),pins)
    return dict(format=REQUEST+'-1',work_order=PC.pin(a),source_event=work['source_event'],tools=pins,model=model,jobs=roster(work),authority='CURRENT_CANONICAL_CHAPTER_DESIGN_INTENT_REQUEST_ONLY',provider_authorized=False,art_approved=False,production_release=False)

def dispatch(m,c,rec,s,g):
    MA.active(JOBS);ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(JOBS,kinds(rec,s)) and not kinds(rec,g) and m.source_ok() and all(not a['draft'] for _,a in rec.values()),'exact signed chapter design request and selected panel crops')
    ri=next(i for i in ids if rec[i][1]['kind']==REQUEST);a=rec[ri][1];PC.approved(c,m,ids);d=read(rec,ri)
    with MA.stage_scope(m,c.project,REQUEST,declaration(REQUEST,ri)):
        need(d==request(m,c,rec,PC.selected(a),PC.guarded(a)),'stale exact current chapter design request')
    MA.active(JOBS);ov=signed(m,a,OWNER,OWNER+'-1','owner');rv=signed(m,a,REVIEW,REVIEW+'-1','reviewer');need((ov['by'],ov['key_id'])==RI.source_owner(m),'exact current source owner design intent required');RI.distinct(m,rv,[RI.source_owner(m)])
    e=ov['evidence'];need(len(e)==1 and 'packet' in e[0] and e==owner_evidence(e[0]['packet']),'exact signed chapter design intent packet required');p=e[0]['packet'];need(p['author']==ov['by'] and rv['evidence']==reviewer_evidence(p),'independent exact current panel/state review required')
    wi=d['work_order']['id'];work=read(rec,wi);need(d['work_order']==PC.pin(rec[wi][1]),'foreign chapter work pin')
    ci=work['chapter_record']['id'];need(ci in m._upstream(wi),'foreign/guard-only chapter authority')
    refs=[i for i in ids if i!=ri];need(set(refs)<=m._upstream(ci),'foreign/guard-only original crop reference')
    given={p['id']:p for p in m.d['source']['scope']['inputs']}
    need(all(i in given and all(PC.pin(rec[i][1])[k]==given[i][k] for k in ('id','kind','version','fp','sha256')) for i in refs),'original crop not in exact user-authorized local source root')
    result=recipe(work,d['work_order'],d,PC.pin(a),p,[PC.pin(rec[i][1]) for i in refs])
    # Never pay twice for the same canonical source job across unrelated dispatch sets.
    for i,x in m.d['artifacts'].items():
        if i==getattr(c,'id',None) or x['kind']!=DD.JOB_KIND or x['draft']:continue
        if not any(m.d['artifacts'].get(z['id'],{}).get('kind')==REQUEST for z in x['parents']):continue
        if i not in rec:raise PC.Hold('other chapter design dispatch on record; reconcile current reuse/retake before further work')
        need(not {j['work_job'] for j in read(rec,i)['jobs']}&{j['work_job'] for j in result['jobs']},'duplicate canonical chapter design dispatch')
    return result

def job_scope(m,project,i):
    a=m.d['artifacts'].get(i,{});ids=PC.selected(a) if 'parents' in a else []
    if not any(m.d['artifacts'].get(j,{}).get('kind')==REQUEST for j in ids):return nullcontext()
    o=HA.producer(m,project,i,WORKER,JOBS);return MA.stage_scope(m,project,JOBS,o)

def stage_metadata(m,root,project,s,g,output,declared,*,mode,approved_media=False):
    need(approved_media is True,'signed chapter design private source read scope required');MA.active(mode);MA.require(m,project,mode,declared);need(declared==declaration(mode,declared['id']),'exact typed stage declaration')
    tmp=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,s,g);d=(request if mode==REQUEST else dispatch)(live,c,rec,s,g)
    raw=W.canon(d)+b'\n';CW.snapshot_same(live,c,rec,s,g);W.atomic_output(tmp,{declared['path']:raw});f=tmp/declared['path']
    try:CW.snapshot_same(live,c,rec,s,g);need(Manifest(live.path,project=live.project,trust=live.trust).d==live.d and f.read_bytes()==raw,'source/approval/receipt changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    from studio import scene_runtime_receipts as REC
    return REC.build(mode,False,declared,raw,rec,s,g)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,why):return [dict(rule='CSD-01',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:240],expected='exact current source chapter design request, no art/provider approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current chapter source work and tool replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        MA.active(REQUEST);need(a['kind']==REQUEST and not a['draft'],'exact non-draft request');o=HA.producer(c.m,c.project,c.id,WORKER,REQUEST);MA.require(c.m,c.project,REQUEST,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);d=request(m,c,rec,PC.selected(a),PC.guarded(a));need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'stale chapter design intent request');return row('PASS','current scope request only')
    except (MA.Refused,PC.Hold) as e:return row('NEEDS REVIEW',e)
    except Exception as e:return row('FAIL',e)

REGISTRY=[dict(id='CSD-01',family='chapter-scene-design-dispatch',department='character-design',purpose='current canonical chapter source work and exact typed design tool request',applies_to=['studio'],checker=WORKER+':gate',inputs=[C.WORK,*TOOL,REQUEST],unit='artifact',tolerance='exact current source scope, typed model and current work roster',tolerance_source='current owner-authorized source and independently reviewed canonical source identity',severity='blocking',controls=[],no_control_reason='actual owner/source/reviewer and approved artwork unavailable; inert data-only fixtures are not live evidence',faults=['chapter_scene_design_dispatch:test_two_canonical_chapter_rosters','chapter_scene_design_dispatch:test_private_scope_before_source'])]
