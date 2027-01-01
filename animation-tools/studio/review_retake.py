"""Read-only bridge from exact independent failed visual/AV review to scoped
retake planning. No cause inferred from review prose, no verdict changes,
no retry, provider, raster, codec, actual owner signature or release.

A signed visible defect locates the symptom. A separately qualified signed
diagnosis picks the cause and exact current producer, not the smallest
department guessed by generic repair. Existing Project DAG defines atomic
stage and reverse selected+guard invalidation, including downstream masters.
"""
from pathlib import Path
from types import MappingProxyType
from finish import production_cels as PC
from film import ordinary_prop_playback as AV
from render import ordinary_prop_visual_story_review as VS
from studio import signer as SG,media_authority as MA
from assets import historical_character_archive as HA
from motion import worker as W
from manifest import dependency_refs,record_fingerprint
RULES='review-scoped-retake-1'
DIAGNOSERS=MappingProxyType({})
METHOD='INDEPENDENT_ROOT_CAUSE_DIAGNOSIS_OF_EXACT_OBSERVED_DEFECT'
MAX_CANDIDATES=10000
need=PC.need;wait=PC.wait
# Categories determine *candidate* producers only. Categories do not say
# whether the photograph, pose, renderer, camera, source or audio is wrong.
BODY={'production-cel','production-art-raw','bloodshot-raster','xsheet','motion','stage','native-guides'}
CAM={'camera','shot-plan','picture-plan','renderrequest','motion','stage'}
PROP={'prop-render-work','prop-layer-scope','prop-raster-request-set','prop-layer-rgba','environment-prop-rgba','motion','stage','picture-plan','ordinary-prop-ledger'}
SET={'background-layout','background-requests','background-observation','plate','environment-layer-rgba','environment-frame-plan','bloodshot-raster','ordinary-auxiliary-recipe','ordinary-auxiliary-paint','ordinary-prop-ledger','picture-plan'}
SOUND={'sound-plan','sound-worker-report','local-sfx-stem-report','sound-master','local-sfx-master','shot-plan','narration-plan-timing','motion'}
LIGHT={'environment-light-design','environment-light-intent','optical-physical-light-intent','optical-physical-light-proof','plate','bloodshot-raster','plan-2'}
WEATHER={'air-roster','air-spec','air-tracks','wind-field','precipitation-authoring','precipitation-spec','precipitation-tracks','precipitation-exposure','source-state-effects','native-effect-geometry','native-effect-style','plan-2'}
CATS={
 'anatomy':BODY,'identity':BODY|SET,'prop':PROP,'contact':BODY|PROP,'composition':CAM|SET,'camera':CAM,'continuity':BODY|PROP|CAM,'source-story':CAM|{'plan-2'},'environment':SET,'palette':BODY|SET,'effects':SET|SOUND,'exposure':BODY|CAM,'occlusion':BODY|PROP|SET,
 'identity-anatomy-attachments':BODY,'prop-world-continuity':PROP|SET,'source-story-camera-exposure':CAM|BODY|{'plan-2'},'narration-speech-sync':SOUND,'causal-effects-sync':SOUND|PROP,'audibility-quality-levels':SOUND,'unintended-silence-or-music':SOUND,'composite-continuity':BODY|CAM|PROP|SET,
 # the continuity units of the full playback review (film/ordinary_prop_playback.py CONTINUITY)
 **{k:BODY|PROP|SET|LIGHT|{'plan-2'} for k in ('planned-state-held','state-across-cut','state-on-return')},
 'planned-light-change':LIGHT,'planned-effects-weather':WEATHER|SOUND,'planned-occlusion':BODY|PROP|SET|{'ordinary-prop-scene-amodal-mask','ordinary-prop-amodal-complete'}}
def pin(a):return PC.pin(a)

def extract(job,rows,profile):
    checker=AV if profile==AV.JOB else VS if profile==VS.JOB else None
    need(checker is not None and job['kind']==profile,'unknown reviewed job profile')
    checker.observations(job,rows) # validates every delivered symptom, no signoff
    units={u['id']:u for u in job['scope']['units']};out=[]
    for row in rows:
        if row['verdict']!='FAIL':continue
        u=units[row['id']]
        for index,d in enumerate(row['defects']):
            n=d['frame'];rate=u['rate'];need(type(rate) is int and rate in (24,48,60),'foreign defect delivery rate')
            # AV cut/cue/speech units may span cuts. The shot must be
            # independently resolved later if not a single declared shot.
            shot=u.get('shot')
            if (profile==AV.JOB and u['kind'] not in ('playback','finished-state') and not u['kind'].startswith('duty-')) or (profile==VS.JOB and u['kind']=='cut-continuity'):shot=None
            x=dict(profile=profile,unit=u['id'],unit_scope_sha256=u['scope_sha256'],index=index,rate=rate,frame=n,native_i=n*(240//rate),sample=d.get('sample'),shot=shot,category=d['category'],observed=d['observed'],source_unit=u.get('source'),source_kind=u['kind'])
            x['defect_sha256']=PC.digest(x);out.append(x)
    need(len({x['defect_sha256'] for x in out})==len(out),'duplicate review defect identity')
    return out

def current_graph(A,root):
    """Record-only closure validation. Actual authorized media is not opened.
    Caller must hold current reviewed job machine witness and source scope."""
    seen=set();active=set()
    def visit(i):
        need(i in A and i not in active,'missing artifact or dependency cycle')
        if i in seen:return
        a=A[i];need(a['id']==i and record_fingerprint(a)==a['fp'] and not a.get('draft'),'stale/foreign/draft recorded current input')
        active.add(i)
        for p in dependency_refs(a):
            j=p['id'];need(j in A and all(A[j][k]==p[k] for k in ('version','fp','sha256')),'stale current review ancestry')
            visit(j)
        active.remove(i);seen.add(i)
    visit(root);return seen

def declaration(G,i):
    q=G.need.get(i,{});sid=q.get('stage');st=G.stages.get(sid,{})
    o=[z for z in st.get('makes',[]) if z['id']==i]
    if not sid or len(o)!=1 or not st.get('run') or st.get('diagnostic') or q['kind']!=o[0]['kind']:return None
    return sid,o[0]
def candidate_scope(A,G,root,defect):
    """Candidate stages only, no guessed cause. Scope current source selected
    ancestry. Guard-only evidence invalidates downstream but isn't a creative
    source target. A held cel can match via its exact selected raster tick.
    """
    allowed=CATS.get(defect['category'],set());up=set();todo=[root]
    while todo:
        i=todo.pop()
        for p in A[i]['parents']:
            j=p['id']
            if j not in up:up.add(j);todo.append(j)
    native=defect['native_i'];shot=defect['shot'];rate=defect['rate']
    def matches(o):
        f=o.get('frames');s=o.get('shot');r=o.get('fps')
        if s is not None and shot is not None and s!=shot:return False
        if r is not None and r!=rate:return False
        if f is not None:
            if not (type(f) is list and len(f)==2 and all(type(x) is int for x in f)):return False
            # Single tick and half-open native declarations, never use a
            # delivery frame number as a native tick.
            if not (f[0]==native if f[0]==f[1] else f[0]<=native<f[1]):return False
        return True
    raster_sources=set()
    for i in sorted(up):
        decl=declaration(G,i)
        if A[i]['kind'] in ('bloodshot-raster','prop-layer-rgba') and decl and matches(decl[1]) and decl[1].get('frames') is not None:
            # Scoped raster can use a previously drawn held cel, not another
            # actor/part or random earlier frame from its full guard ancestry.
            for p in A[i]['parents']:
                j=p['id']
                if A[j]['kind'] in ('production-cel','environment-prop-rgba','plate'):raster_sources.add(j)
    for j in list(raster_sources):
        raster_sources.update(p['id'] for p in A[j]['parents'] if A[p['id']]['kind']=='production-art-raw')
    candidates=[]
    for i in sorted(up):
        a=A[i]
        if a['kind'] not in allowed:continue
        decl=declaration(G,i)
        if decl is None:continue
        sid,o=decl
        if not matches(o) and i not in raster_sources:continue
        # Declarations are authority for scope; check immutable manifest
        # agrees on its recorded draws/shot/native frame fields.
        need(all(a.get(k)==o.get(k) for k in ('draws','shot','frames')),'producer/recorded scope differs')
        candidates.append(dict(target=pin(a),stage=sid,department=G.stages[sid].get('department'),draws=o.get('draws'),shot=o.get('shot'),native_frames=o.get('frames'),fps=o.get('fps'),held_source=i in raster_sources and not matches(o),source_unit=defect['source_unit']))
        need(len(candidates)<=MAX_CANDIDATES,'bounded candidate producer scope exceeded')
    return candidates

def impact(A,G,source,root):
    sid=source['stage'];ids=set(G.made[sid]);need(source['target']['id'] in ids and ids<=set(G.need),'foreign target atomic stage')
    invalid=ids|G.below(ids)
    need(root in invalid,'chosen producer is not an upstream cause of reviewed artifact')
    live={i for i in invalid if i in A}
    return dict(atomic_output_ids=sorted(ids),invalidates=sorted(invalid),current_artifact_pins=[pin(A[i]) for i in sorted(live)],affected_stages=sorted({G.need[i]['stage'] for i in invalid if i in G.need and G.need[i]['stage']}),prospective=True)

def draft_orders(A,G,root,job,rows):
    need(root in A and A[root]['kind']==job['kind'],'foreign reviewed artifact')
    closure=current_graph(A,root)
    def check_pins(value):
        if isinstance(value,dict):
            if set(value)=={'id','kind','version','fp','sha256'}:
                i=value['id'];need(i in closure and value==pin(A[i]),'review source pin outside current ancestry')
            else:
                for v in value.values():check_pins(v)
        elif isinstance(value,list):
            for v in value:check_pins(v)
    check_pins(job)
    if job['kind']==AV.JOB:
        need({p['id'] for p in job['inputs'].values()}=={r['id'] for r in A[root]['parents'] if A[r['id']]['kind']!='code'},'exact reviewed AV source role selection differs')
    # Exact graph selection (non-code) for immutable current ancestry.
    for i in closure:
        if i not in G.need or G.need[i]['kind']=='code':continue
        a=A[i];q=G.need[i]
        for name,field in [('inputs','parents'),('guards','guard_parents')]:
            actual={p['id'] for p in a.get(field,[]) if A[p['id']]['kind']!='code'}
            expected={j for j in q.get(name,set()) if j in G.need and G.need[j]['kind']!='code'}
            need(actual==expected,'recorded current source differs from exact project dependency graph')
    defects=extract(job,rows,A[root]['kind'])
    return [dict(defect=d,job=pin(A[root]),candidates=candidate_scope(A,G,root,d),status='NEEDS REVIEW',reason='independent root-cause diagnosis required; no symptom-to-producer guess',actionable=False,authority='PROSPECTIVE_RETAKE_CANDIDATES_ONLY') for d in defects]

def diagnosis_facts(m,order,target,reason):
    a=order['job'];d=order['defect'];need(PC.hx(order.get('review_verdict_sha256','')),'current original signed failed review digest required')
    return SG.facts(action='diagnose-current-reviewed-artifact-retake',project=m.project,artifact=a['id'],shot=d['shot'] or '',version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],gate='review-retake-diagnosis',rule='RETAKE-REVIEW-01',rule_version=RULES,entity=d['defect_sha256'],unit='defect',units=[d['defect_sha256']],decision='PASS',evidence=PC.digest(dict(source_scope=m.d['source'],target=target,reason=reason,method=METHOD,scope_id=m.d['scope_id'],review_verdict_sha256=order['review_verdict_sha256'])))

def selected_order(A,G,m,row,diagnosis,observed_by):
    """Verify exact independent diagnosis; produce repair-compatible scope.
    Never actionable: authorized manager must separately reserve/reconcile and
    re-run all affected gates, including signed source/owner review.
    """
    PC.keys(diagnosis,'target reason signature','independent root cause diagnosis')
    target=diagnosis['target'];need(target in row['candidates'],'foreign current producer diagnosis, actor/part/source scope differs')
    reason=diagnosis['reason'];need(isinstance(reason,str) and len(reason.strip())>=20,'specific independent cause required')
    sig=diagnosis['signature'];need(isinstance(sig,dict) and set(sig)==set(SG.FORM)|{'sig'},'missing exact independent root cause signature')
    want=diagnosis_facts(m,row,target,reason)
    need(all(sig[k]==v for k,v in want.items() if k not in ('signer','key_id','event','time')),'foreign source/defect/producer root cause signature')
    wait(m.trust.resolve()==SG.PINNED.resolve(),'actual independent diagnosis requires production pinned trust')
    enrolled=DIAGNOSERS.get(sig['signer']);wait(enrolled is not None,'independent root cause diagnostician not enrolled')
    need(set(enrolled)=={'key_id','qualification_sha256','method'} and enrolled['key_id']==sig['key_id'] and enrolled['method']==METHOD and PC.hx(enrolled['qualification_sha256']),'foreign actual diagnostician qualification')
    need(all(sig['signer']!=x['principal'] and sig['key_id']!=x['key_id'] for x in observed_by),'diagnostician must be independent of original source owner/defect reviewer')
    need(not SG.counts({k:sig[k] for k in SG.FORM},sig['sig'],m.trust,'reviewer',m.ledger()),'untrusted current root cause diagnosis')
    im=impact(A,G,target,row['job']['id'])
    from studio.policy import POLICY
    from studio import lineage as LN
    gates=sorted(f"{i}:{g}" for i in im['invalidates'] if i in G.need for g in POLICY['gates'].get(G.need[i]['kind'],{}))
    voids=sorted({f'{i}:{g}' for i,g,_,_ in LN.approvals(m) if i in im['invalidates']})
    # Retain precise work item and atomic stage scope; changing selected art
    # requires new independently approved bytes, not rerunning a stale copy.
    return dict(row,status='NEEDS REVIEW',reason='independently diagnosed candidate; separate bounded manager/owner media reservation and exact source repair required')|dict(selected=target,diagnosis=diagnosis,source=im['atomic_output_ids'],stage=target['stage'],department=target['department'],invalidates=im['invalidates'],voids=voids,gates=gates,scope=im,work_item=target['draws'],why=reason,authority='SCOPED_REPAIR_ORDER_PROPOSAL_ONLY_NO_EXECUTION')

def actual_observed(m,ji,job):
    """Verify the current signed failed review without demanding PASS. Same
    enrolled identity and exact observation parser as the original review."""
    checker=AV if job['kind']==AV.JOB else VS if job['kind']==VS.JOB else None
    need(checker is not None,'foreign source review job')
    a=m.d['artifacts'][ji]
    need(m.trust.resolve()==SG.PINNED.resolve(),'production independent reviewer trust required')
    v=m.verdict(ji,checker.HUMAN,checker.HUMAN_RULE)
    wait(v is not None and v['verdict']=='FAIL','current actual signed failed review required')
    need(not m._signed(v,'reviewer',action='verdict',i=ji,gate=checker.HUMAN,rule_version=checker.HUMAN_RULE,finding='',decision=v['verdict'],evidence=v['evidence']),'stale or foreign actual failed review signature')
    e=checker.REVIEWERS.get(v['by']);wait(e is not None,'actual independent original playback reviewer not enrolled')
    need(set(e)=={'key_id','qualification_sha256','method'} and e['key_id']==v['key_id'] and e['method']==checker.METHOD and PC.hx(e['qualification_sha256']),'foreign original reviewer qualification')
    from studio.art_terminal_verifier import read
    need(read(m.trust/'roles.json').get(v['by'])=='reviewer','wrong actual original signer role')
    source=m.d['source'];excluded=[dict(principal=source['by'],key_id=source['key_id'])]
    if checker==AV:excluded+=job['excluded_reviewers']
    else:need(v['by'] not in job['blind_observers'],'review source must be independent of actual blind observer')
    need(all(v['by']!=z['principal'] and v['key_id']!=z['key_id'] for z in excluded),'foreign independent playback reviewer identity')
    rows=[]
    for z in v['evidence']:
        keys={'rule','verdict','observed','observation'}|({'finding'} if z['verdict'] in ('FAIL','NEEDS REVIEW') else set())
        need(set(z)==keys and z['rule']==checker.HUMAN and z['verdict']==z['observation']['verdict'],'malformed signed failed review evidence')
        rows.append(z['observation'])
    result=checker.observations(job,rows);need(bool(result['failures']),'failed verdict has no actual reviewed defects')
    return rows,dict(principal=v['by'],key_id=v['key_id']),PC.digest(v)

def plan_current(G,m,ji,diagnoses=()):
    """Future actual signed private review scope only, read-only. No media
    decode/render or new worker. Never attach a user signature automatically.
    A stale recorded graph/receipt means no usable repair order."""
    a=m.d['artifacts'][ji];checker=AV if a['kind']==AV.JOB else VS if a['kind']==VS.JOB else None
    need(checker is not None,'foreign review artifact')
    MA.active(checker.JOB);HA.require_read_scope(m,G.P,ji,checker.WORKER,checker.JOB)
    need(G.graph_current() and m.source_ok(),'current exact project and authorized source required')
    # Machine work order proof in current same-process witness, not human PASS.
    from gateset import witness_rows
    gate=AV.GATES[AV.JOB] if checker==AV else 'visual-story-jobs';rule=AV.RULE[AV.JOB] if checker==AV else 'OVS-01'
    f=witness_rows(m,ji,a['version'],a['fp'],gate,checker.RULES)
    wait(f and all(x['verdict']=='PASS' for x in f) and rule in {x['rule'] for x in f},'current exact live review work-order witness unavailable')
    path=m.file(ji);need(path.resolve()==path and path.is_file() and not path.is_symlink() and path.suffix=='.json','exact registered metadata work order required')
    raw=path.read_bytes();need(len(raw)<=128*1024*1024 and W.sha(raw)==a['sha256'],'actual current review work order changed')
    from studio.production_contract import strict
    job=strict(raw);need(job['kind']==a['kind'] and job['source_grant_sha256']==PC.digest(m.d['source']),'foreign source work order grant')
    rows,observed,verdict=actual_observed(m,ji,job)
    out=[dict(x,review_verdict_sha256=verdict) for x in draft_orders(m.d['artifacts'],G,ji,job,rows)]
    by={x['defect']['defect_sha256']:x for x in out};seen=set()
    for z in diagnoses:
        PC.keys(z,'defect_sha256 diagnosis','exact retake diagnosis request');k=z['defect_sha256'];need(k in by and k not in seen,'foreign or duplicate observed defect diagnosis');seen.add(k)
        row=by[k];source=m.d['source'];excluded=[observed,dict(principal=source['by'],key_id=source['key_id'])]
        try:by[k]=selected_order(m.d['artifacts'],G,m,row,z['diagnosis'],excluded)
        except PC.Hold as e:by[k]=dict(row,reason=str(e))
    now=G.record();need(G.graph_current() and now is not None and now.d==m.d and W.sha(path.read_bytes())==a['sha256'],'project/review changed during scoped planning')
    return dict(format=RULES,job=pin(a),original_signed_review_sha256=verdict,orders=[by[k] for k in sorted(by)],authority='REVIEW_TO_SCOPED_RETAKE_PROPOSAL_ONLY',release_authorized=False,worker_invoked=False)
