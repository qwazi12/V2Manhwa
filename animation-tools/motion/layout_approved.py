"""Source-reviewed adaptive metric geometry and layout successor.

No rendering, no inferred metre scale, no copied diagnostic constraint or
approval. Documentary calibration is reviewed by a separately enrolled
reviewer, with exact current owner authority; numeric replay is not evidence
of source truth or actual physical/visual calibration.
"""
from pathlib import Path
from motion import layout_author as LA,layout_author_record as LR,layout as ML,worker as W
from world import source_proof as SP,precipitation_coordinator as TREE
from finish import production_cels as PC,production_cel_worker as CW,cel_on_record as CEL
from studio import role_output as RO
from studio.art_terminal_verifier import signed
from manifest import Manifest
WORKER='motion/layout_approved.py'; REVIEW='adaptive-geometry-review'; CONSTRAINT='approved-adaptive-constraints'; LAYOUT='approved-adaptive-layout'
MODES=(REVIEW,CONSTRAINT,LAYOUT); RULES='approved-adaptive-metric-3'; SRC_RULE='adaptive-metric-source-review-1'; OWNER_RULE='adaptive-metric-owner-1'
OWNER='adaptive-metric-owner'; REVIEWER='adaptive-metric-source-review'; CLAIMS='adaptive-geometry-claims-1'; CAL='metric-geometry-calibration-1'
SOURCE_KINDS=('original-story-source-record','chapter-source-record')
need=PC.need
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'exact approved adaptive output')
    return dict(id=i,kind='metric-layout' if mode==LAYOUT else mode,path=RO.scoped(i,mode+'.json'))
def data(rec,i):return CEL.read(rec[i][0])
def one(rec,ids,k):
    z=[i for i in ids if rec[i][1]['kind']==k];need(len(z)==1,'exact selected '+k);return z[0]
def pick(rec,ids,fmt):
    kinds={'data','adaptive-geometry-claims-generated'} if fmt==CLAIMS else {'data'}
    z=[i for i in ids if rec[i][1]['kind'] in kinds and rec[i][0].suffix=='.json' and data(rec,i).get('format')==fmt]
    need(len(z)==1,'exact selected '+fmt);return z[0]
def pin(rec,i):return PC.pin(rec[i][1])
def sha(d):return W.sha(W.canon(d))
def leaves(d,p=''):
    # Empty structural lists/maps are claims too; cannot omit geometry absence.
    if isinstance(d,dict) and d:
        for k,v in sorted(d.items()):
            if not p and k=='format':continue
            yield from leaves(v,p+'/'+SP.esc(k))
    elif isinstance(d,list) and d:
        for i,v in enumerate(d):yield from leaves(v,p+'/'+str(i))
    else:yield p,d

def claim_scope(story,kit,binding,props,claims,calibrations):
    """Every leaf is tied to a distinct registered calibration document and
    actual story quote. A transcription may be an approved design decision,
    but metric quantities must be independently calibrated, never guessed."""
    PC.keys(claims,'format fields','adaptive geometry claims')
    need(claims['format']==CLAIMS and isinstance(claims['fields'],list),'invalid exact claim ledger')
    targets={('kit',p):v for p,v in leaves(kit)}
    targets.update({('bindings',p):v for p,v in leaves(binding)})
    targets.update({('props',p):v for p,v in leaves(props)})
    need(len(targets)<=20000 and targets,'bounded exhaustive design fields')
    units={x['id']:x for x in story['units']}; found={}; used=set()
    for i,C in calibrations.items():
        PC.keys(C,'format origin basis units source_unit quote span method values','calibration source')
        need(C['format']==CAL and C['basis']=='rh-yup-m' and C['units']==W.UNITS and isinstance(C['origin'],str) and C['origin'].strip(),'independent calibration origin, SI units and basis required')
        need(C['method'] in ('surveyed-metric','calibrated-reference','source-bound-design-intent'),'unknown calibration method')
        q=C['source_unit'];sp=C['span'];quote=C['quote']
        need(q in units and type(sp) is list and len(sp)==2 and all(type(k) is int for k in sp) and isinstance(quote,str) and quote.strip() and 0<=sp[0]<sp[1]<=len(units[q]['text']) and units[q]['text'][sp[0]:sp[1]]==quote,'calibration does not bind exact current source text span')
        need(type(C['values']) is dict and C['values'],'empty calibration values')
    for x in claims['fields']:
        PC.keys(x,'role path calibration measurement','geometry claim')
        key=(x['role'],x['path']);need(key in targets and key not in found,'foreign or duplicated geometry field')
        ic=x['calibration'];k=x['measurement'];need(ic in calibrations and isinstance(k,str) and k in calibrations[ic]['values'],'missing exact independently registered calibration value')
        C=calibrations[ic];v=targets[key];need(W.canon(C['values'][k])==W.canon(v),'calibrated metric/source field contradicts exact authored field')
        # Geometry dimensions, mass, friction, coordinates, clearance, and
        # region polygons require actual calibrated documentary values.
        if type(v) in (int,float) and not (x['role']=='kit' and (x['path'].startswith('/default_facing/') or (x['path'].startswith('/action_bindings/') and len(x['path'].split('/'))>=5 and x['path'].split('/')[3]=='motion_phases'))):
            need(C['method'] in ('surveyed-metric','calibrated-reference'),'numeric metric geometry cannot be a source-design assumption')
        found[key]=dict(role=x['role'],path=x['path'],value_sha256=sha(v),calibration=ic,measurement=k,method=C['method']);used.add(ic)
    need(set(found)==set(targets) and used==set(calibrations),'omitted geometry field or unconsumed calibration evidence')
    return [found[k] for k in sorted(found)]

def approved_inputs(m,c,rec,selected,guards):
    need(all(a.get('draft') is False for _,a in rec.values()),'draft ancestor cannot supply production metric geometry')
    PC.wait(m.source_ok(),'current exact owner source scope required')
    PC.approved(c,m,[*selected,*guards])
def rig_guard(m,c,rec,rigs,guards):
    from gates import bodies as BND
    from gateset import Ctx
    actual=[i for i in guards if rec[i][1]['kind']!='code']
    need(len(actual)==len(rigs) and all(rec[i][1]['kind']=='articulation' for i in actual),'requires exact one current independent articulation guard per selected skeleton')
    ctx=Ctx(c.root,c.project,c.file,m=m,id=None)
    need(all(BND.guarded_articulation(m,i,actual,ctx.found) for i in rigs),'current exact rig articulation guard failed')

def current_actor_bindings(m,rec,P,plan_id,source_id,job_id,adopts,rigs,mapping,rig_sha):
    """Bind each plan-local actor to the current canonical source entity,
    actual adopted asset actor, and exact selected rig bytes. A layout may
    not choose two perfectly valid approved rigs by metric shape alone.
    No aliases, labels, renderer declarations or geometry can confer identity.
    """
    from assets import design_jobs as DJ,design_adoption as DA,design_dispatch as DD,historical_character_readoption as HCR
    def exact_ref(ref,kind,parent):
        i=ref.get('id') if type(ref) is dict else None
        need(i in rec and rec[i][1]['kind']==kind and pin(rec,i)==ref and not rec[i][1]['draft'] and i in m._upstream(parent),'foreign/stale or guard-only adopted actor role')
        return i
    J=data(rec,job_id);need(J.get('format')==DJ.FORMAT and J.get('version')==DJ.RULES and J.get('jobs_sha256')==sha({k:v for k,v in J.items() if k!='jobs_sha256'}) and J.get('source_authorized') is True and J.get('plan_reviewed') is True and J.get('plan_sha256')==P['plan_sha256'] and J['roles']['plan']==plan_id and J['roles']['source_record']==source_id and {plan_id,source_id}<=m._upstream(job_id),'current canonical design work order not tied to this exact plan/source')
    PC.wait(DA.approved_live(m,job_id,'design-jobs'),'current independent canonical design-work-order witness missing')
    cast={a['id'] for a in P['characters']};jobs=[j for j in J['jobs'] if j['scope']['kind']=='character']
    need(len(jobs)==len(cast) and {j['scope']['plan_subject'] for j in jobs}==cast and set(mapping)==cast and set(mapping.values())==set(rig_sha) and len(set(mapping.values()))==len(cast),'exact one canonical source character and rig per plan actor')
    ents={j['scope']['canonical_entity'] for j in jobs};need(None not in ents and len(ents)==len(cast),'unresolved or duplicate canonical entity')
    by={}
    for i in adopts:
        A=data(rec,i);entity=A.get('canonical_entity');need(entity in ents and entity not in by and A.get('format')==DA.ADOPT and A.get('authority')=='LINK_ONLY_EXISTING_CURRENT_APPROVED_C2_C3_ASSETS' and A.get('actor')==DA.stable_actor(entity) and A.get('production_release') is False,'foreign or duplicate canonical character adoption')
        PC.wait(DA.approved_live(m,i,'design-adoption'),'current independently approved exact actor adoption missing')
        by[entity]=(i,A)
    need(set(by)==ents,'missing exact current adopted actor roster')
    hashes={rec[i][1]['sha256']:i for i in rigs};need(len(hashes)==len(rigs)==len(cast) and set(hashes)==set(rig_sha.values()),'exact selected canonical skeleton roster mismatch')
    out=[]
    for j in sorted(jobs,key=lambda j:j['scope']['plan_subject']):
        o=j['scope'];who=o['plan_subject'];entity=o['canonical_entity'];key=mapping[who];ri=hashes[rig_sha[key]];ai,A=by[entity]
        need(j['job_id']=='design:'+sha({k:v for k,v in j.items() if k!='job_id'}) and j.get('dispatch_authorized') is False and j.get('source_spans') and set(j['holds'])<={'NO_UNIQUE_CURRENT_APPROVED_PACK','STATE_OR_AUTHORIZED_PACK_UNKNOWN','FUTURE_AUTHORING_TOOL_MODEL_NOT_PINNED'},'current canonical entity/wardrobe/source obligations unresolved')
        need(A['skeleton']==pin(rec,ri) and ri in m._upstream(ai),'plan actor bound to another approved character skeleton')
        K=data(rec,ri);need(K.get('format')=='skeleton-1' and K.get('fixture') is False and K.get('character')==A['actor'],'selected rig is not this exact adopted asset actor')
        sh=exact_ref(A['sheet'],'character-sheet',ai);need(K['sheet']['sha256']==rec[sh][1]['sha256'] and sh in m._upstream(ri),'adopted skeleton not tied to exact selected character sheet')
        rp=exact_ref(A['recipe'],'character-sheet-recipe',ai);R=data(rec,rp)
        need(R.get('format')==DA.RECIPE and R.get('canonical_entity')==entity and R.get('actor')==A['actor'] and R.get('state')==A['state'] and R.get('holds')==[],'foreign current C2 source recipe actor or wardrobe')
        PC.wait(DA.approved_live(m,rp,'design-recipe'),'current independently observed exact design recipe missing')
        jp=R['job_set'];kind=jp.get('kind');need(kind in (DD.JOB_KIND,HCR.KIND),'unrecognized adopted character source job type')
        ji=exact_ref(jp,kind,rp);Q=data(rec,ji);variants=j['requirements']['costume_variants'];state=A['state'];values={v['value_sha256'] for v in variants}
        need(variants and len(values)==1,'current wardrobe changes/uncertainty require explicit per-shot asset state; cannot choose one arbitrarily')
        if kind==DD.JOB_KIND:
            need(Q.get('format')==DD.FORMAT and Q.get('version')==DD.RULES and Q.get('work_order')==pin(rec,job_id) and job_id in m._upstream(ji),'adopted design was produced from a foreign current canonical work order')
            rows=[x for x in Q['jobs'] if x['work_job']==j['job_id'] and x['state']==state]
            need(rows and state in {v['fact_id'] for v in variants} and all(x['subject']==o and x['requirements_sha256']==sha(j['requirements']) for x in rows),'adopted state/subject belongs to another current source work job')
            PC.wait(DA.approved_live(m,ji,'design-art-jobs'),'current exact generated design job witness missing')
        else:
            need(Q.get('format')==HCR.RULES and Q.get('current_design_jobs')==pin(rec,job_id) and Q.get('current_design_job')==j['job_id'] and Q.get('current_source')==pin(rec,source_id) and Q.get('entity')==entity and Q.get('state')==state and sha(state) in values and job_id in m._upstream(ji),'historical candidate belongs to another current actor/wardrobe/source')
            PC.wait(DA.approved_live(m,ji,'historical-readoption-jobs'),'current exact historical re-adoption job witness missing')
        out.append(dict(plan_actor=who,canonical_entity=entity,asset_actor=A['actor'],state=state,work_job=j['job_id'],rig_key=key,rig=pin(rec,ri),adoption=pin(rec,ai),recipe=pin(rec,rp),source_job=pin(rec,ji)))
    return out

def request(m,c,rec,selected,guards):
    approved_inputs(m,c,rec,selected,guards)
    ids=[i for i in selected if rec[i][1]['kind']!='code'];p=one(rec,ids,'plan-2');s=one(rec,ids,'story-source')
    z=[i for i in ids if rec[i][1]['kind'] in SOURCE_KINDS];need(len(z)==1,'exact current source authority record');src=z[0]
    if rec[src][1]['kind']=='original-story-source-record':need({p,s}<=m._upstream(src),'wrong current original-story scope')
    else:need(src in m._upstream(p) and src in m._upstream(s),'wrong current chapter-source scope')
    need(s in m._upstream(p),'plan lacks exact selected story')
    k=pick(rec,ids,LA.FORMAT);b=pick(rec,ids,LR.FORMAT);pr=pick(rec,ids,'metric-prop-geometry-1');cl=pick(rec,ids,CLAIMS)
    rigs=[i for i in ids if rec[i][1]['kind']=='skeleton'];dj=one(rec,ids,'design-job-set');adopts=[i for i in ids if rec[i][1]['kind']=='candidate-design-adoption'];cals=[i for i in ids if rec[i][1]['kind']=='data' and rec[i][0].suffix=='.json' and data(rec,i).get('format')==CAL]
    need(rigs and cals and set(ids)=={p,s,src,k,b,pr,cl,dj,*adopts,*rigs,*cals} and len(adopts)==len(rigs),'extra or missing selected source geometry inputs')
    # The calibration source cannot have been produced by the draft geometry
    # optimizer or selected kit/prop/binding data it pretends to corroborate.
    for i in cals:need(not ({k,b,pr,cl}&m._all_upstream(i)),'calibration derived from target geometry instead of independent source')
    rig_guard(m,c,rec,rigs,guards)
    P=data(rec,p);story=data(rec,s);K=data(rec,k);B=data(rec,b);Pr=data(rec,pr)
    need(P['source']==story,'exact plan/story scope differs')
    from motion import layout_input_claims as IC
    IC.verify_consumer(m,c,rec,cl,{p,s,k,b,pr,*cals})
    scope=claim_scope(story,K,B,Pr,data(rec,cl),{i:data(rec,i) for i in cals})
    by={rec[i][1]['sha256']:rec[i][0].read_bytes() for i in rigs};need(len(by)==len(rigs),'ambiguous exact skeleton identity')
    need(set(by)==set(B['rig_sha256'].values()),'missing/unrelated selected rig geometry')
    raw={j:by[h] for j,h in B['rig_sha256'].items()}
    mapping=LR.bindings(rec[b][0].read_bytes(),raw)
    actor_bindings=current_actor_bindings(m,rec,P,p,src,dj,adopts,rigs,mapping,B['rig_sha256'])
    PC.keys(Pr,'format props','prop asset roster')
    C,L,_=LA.compile(rec[p][0].read_bytes(),rec[k][0].read_bytes(),pins=dict(plan=rec[p][1]['sha256'],kit=rec[k][1]['sha256']),skeletons=raw,rig_bindings=mapping,prop_assets=Pr['props'])
    out=dict(format=REVIEW+'-1',source_event=m.d['source']['event'],roles={j:pin(rec,i) for j,i in [('plan',p),('story',s),('source',src),('kit',k),('bindings',b),('props',pr),('claims',cl),('design_jobs',dj)]},actor_bindings=actor_bindings,rigs=[pin(rec,i) for i in sorted(rigs)],calibrations=[pin(rec,i) for i in sorted(cals)],guards=[pin(rec,i) for i in sorted(guards) if rec[i][1]['kind']!='code'],fields=scope,constraints_sha256=sha(C),layout_sha256=sha(L),authority='EXACT_DOCUMENTARY_GEOMETRY_REVIEW_REQUEST',production_release=False)
    return out,C,L

def decision(role,d):
    need(role in (OWNER,REVIEWER),'unknown geometry review role')
    return [dict(rule=role,verdict='PASS',observed='Exact documentary source/metric calibration, source-specific geometry and every field reviewed; no physical/visual or release approval',scope_sha256=sha(d),geometry_constraints_sha256=d['constraints_sha256'],geometry_layout_sha256=d['layout_sha256'],fields_sha256=sha(d['fields']))]
def verify_reviews(m,a,d):
    v=signed(m,a,OWNER,OWNER_RULE,'owner');r=signed(m,a,REVIEWER,SRC_RULE,'reviewer')
    need(v['by']!=r['by'] and v['key_id']!=r['key_id'] and v['evidence']==decision(OWNER,d) and r['evidence']==decision(REVIEWER,d),'generic, shared, foreign or incomplete geometry review refused')

def constraints(m,c,rec,selected,guards):
    approved_inputs(m,c,rec,selected,guards)
    ids=[i for i in selected if rec[i][1]['kind']!='code'];ri=one(rec,ids,REVIEW);p=one(rec,ids,'plan-2');rigs=[i for i in ids if rec[i][1]['kind']=='skeleton']
    need(set(ids)=={ri,p,*rigs},'exact selected reviewed geometry, plan and skeleton inputs')
    d,C,L=request(m,c,rec,PC.selected(rec[ri][1]),PC.guarded(rec[ri][1]))
    need(d==data(rec,ri) and d['roles']['plan']==pin(rec,p) and d['rigs']==[pin(rec,i) for i in sorted(rigs)],'current reviewed source geometry, plan/rig identity differs')
    rig_guard(m,c,rec,rigs,guards);need(d['guards']==[pin(rec,i) for i in sorted(guards) if rec[i][1]['kind']!='code'],'articulation scope differs from reviewed geometry')
    verify_reviews(m,rec[ri][1],d)
    return C,L

def layout(m,c,rec,selected,guards):
    approved_inputs(m,c,rec,selected,guards)
    ids=[i for i in selected if rec[i][1]['kind']!='code'];ci=one(rec,ids,CONSTRAINT);p=one(rec,ids,'plan-2');rigs=[i for i in ids if rec[i][1]['kind']=='skeleton']
    need(set(ids)=={ci,p,*rigs},'exact selected approved constraints, plan and skeleton inputs')
    a=rec[ci][1];prior=PC.selected(a)
    need({p,*rigs}=={i for i in prior if rec[i][1]['kind'] in ('plan-2','skeleton')},'layout selection differs from exact approved constraint role')
    C,L=constraints(m,c,rec,prior,PC.guarded(a));need(C==data(rec,ci),'selected approved constraints differ from exact source replay')
    # The native production profile adds the procurement candidate as a
    # guard-only dependency on the final layout. It must not masquerade as
    # articulation or become a dependency of its own upstream A.request.
    # Standalone historical/supplied profiles keep the old optional path;
    # the native structural contract requires the candidate separately.
    from motion import layout_requirements_record as MR
    candidates=[i for i in guards if rec[i][1]['kind']==MR.CANDIDATE]
    native_stage=any(st.get('run',[None,None])[:2] in (['{py}','motion/approved_native.py'],['{py}','motion/layout_requirements_record.py']) for st in c.project.get('stages',[]))
    declared_candidate=any(o.get('kind')==MR.CANDIDATE for st in c.project.get('stages',[]) for o in st.get('makes',[]))
    need(len(candidates)<=1,'exact one distinct source metric candidate guard')
    need(not (native_stage or declared_candidate) or len(candidates)==1,'native source metric candidate guard required')
    art_guards=[i for i in guards if i not in candidates]
    rig_guard(m,c,rec,rigs,art_guards);need({i for i in art_guards if rec[i][1]['kind']!='code'}=={i for i in PC.guarded(a) if rec[i][1]['kind']!='code'},'layout current articulation scope differs')
    # Separate existing normal metric-layout generation from candidate
    # receipt: exact original plan, selected canonical ML.CONTRACT and rig.
    by={rec[i][1]['sha256']:rec[i][0].read_bytes() for i in rigs};raw={v['skeleton']:by[v['skeleton_sha256']] for v in C['actors'].values()}
    exact=ML.generate(rec[p][0].read_bytes(),C,raw);need(W.canon(exact)==W.canon(L),'independent ML generate differs')
    if candidates:
        metric_candidate(m,c,rec,candidates[0],one(rec,prior,REVIEW),C,exact,art_guards)
    return exact

def metric_candidate(m,c,rec,i,review,C,L,art_guards):
    # Candidate replay independent of the current downstream layout. Exact
    # same numeric output alone is insufficient: the documentary source/rig/
    # calibration and review-request scope must be the very same registered
    # selected role roster and current owner source event.
    from motion import layout_requirements_record as MR
    from gateset import Ctx
    a=rec[i][1];ra=rec[review][1]
    need(a['kind']==MR.CANDIDATE and a['draft'] is False and ra['kind']==REVIEW and ra['draft'] is False,'non-draft source metric candidate and approved review request required')
    q=MR.gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i))
    need(q and all(x['verdict']=='PASS' for x in q),'current exact independent source metric candidate failed: '+str(q[:1])[:230])
    d=data(rec,i);r=data(rec,review)
    need(d['format']==MR.CANDIDATE+'-record-1' and d['diagnostic'] is False and d['source_event']==r['source_event']==m.d['source']['event'],'source metric candidate current authority scope differs')
    j=d['work_order']['id']
    want={x for x in PC.selected(ra) if rec[x][1]['kind']!='code'}
    got={x for x in PC.selected(a) if rec[x][1]['kind']!='code'}
    need(j not in want and got==want|{j} and rec[j][1]['kind']==MR.REQUEST and not rec[j][1]['draft'] and d['work_order']==pin(rec,j),'metric candidate does not bind the exact approved review selected source/rig/calibration roles')
    need({x for x in PC.guarded(a) if rec[x][1]['kind']!='code'}=={x for x in PC.guarded(ra) if rec[x][1]['kind']!='code'}=={x for x in art_guards if rec[x][1]['kind']!='code'},'metric candidate exact articulation guards differ from current reviewed source')
    need(d['adaptive_review_request_sha256']==sha(r) and d['numerical']['constraints_sha256']==sha(C) and d['numerical']['layout_sha256']==sha(L),'metric candidate exact documentary or numerical layout scope differs')
    return d

def derive(m,c,rec,selected,guards,mode):
    if mode==REVIEW:return request(m,c,rec,selected,guards)[0]
    if mode==CONSTRAINT:return constraints(m,c,rec,selected,guards)[0]
    need(mode==LAYOUT,'unknown approved adaptive mode');return layout(m,c,rec,selected,guards)
def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    need(mode in MODES and type(code_only) is bool,'invalid adaptive geometry mode')
    if code_only:need(output is None,'code-only no output');return dict(mode=mode,authority='CODE_ONLY_NO_OUTPUT')
    need(RO.matches(declared,declaration(mode,declared['id'])),'wrong exact approved adaptive declaration')
    hits=[s for s in project['stages'] if s.get('makes')==[declared] and s.get('run')==['{py}',WORKER,mode]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])==set(selected),'wrong exact non-diagnostic adaptive stage')
    p=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards)
    d=derive(live,c,rec,selected,guards,mode);raw=W.canon(d)+b'\n'
    def fresh():
        _,_,now=TREE.selected_tree(live,root,project,selected,guards);need(now==rec,'current adaptive source changed');approved_inputs(live,c,rec,selected,guards)
    fresh();W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:fresh();need(f.read_bytes()==raw,'staged metric output changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(mode=mode,output={**declared,'sha256':W.sha(raw)},production_release=False)
def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='AAG-01' if mode==REVIEW else 'AAG-02'
    def row(v,msg):
        return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact current independent documentary metric source and approved native rig; no physical/art/release grant',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='registered exact metric source claim and independent optimizer replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(mode in (REVIEW,CONSTRAINT) and not a['draft'],'diagnostic or foreign adaptive output')
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(a==rec[c.id][1],'stale candidate')
        d=derive(m,c,rec,PC.selected(a),PC.guarded(a),mode);need(c.file.read_bytes()==W.canon(d)+b'\n','current exact adaptive replay differs')
        need(rec==PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id),'scope changed')
        return row('PASS','exact independently replayed current geometry request or reviewed constraint; no source/art release')
    except PC.Hold as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
def layout_context(c):
    a=c.m.d['artifacts'][c.id];m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id)
    need(a==rec[c.id][1] and not a['draft'],'approved adaptive layout cannot be draft')
    expect=layout(m,c,rec,PC.selected(a),PC.guarded(a));need(c.file.read_bytes()==W.canon(expect)+b'\n','approved metric layout independent replay differs')
    need(rec==PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id),'current geometry changed')
    return expect
REGISTRY=[dict(id=i,family='approved-adaptive-metric',purpose=p,applies_to=['studio'],inputs=['plan-2','skeleton',REVIEW,CONSTRAINT,CLAIMS,CAL],unit='artifact',tolerance='exact complete metric calibration scope and optimizer replay',tolerance_source='current source and distinct independently signed metric claim evidence',department='layout',severity='blocking',checker=WORKER+':gate',controls=['approved_adaptive_layout:test_exact_two_numeric_source_layouts','adaptive_supported_surfaces:test_registered_independent_source_review_then_stage'],faults=['approved_adaptive_layout:test_scope_and_signature_fault','adaptive_supported_surfaces:test_foreign_support_wrong_destination_and_manual_coordinates_refused','f_adopted_actor_binding:test_two_approved_equally_shaped_rigs_and_swapped_mapping','f_adopted_actor_binding:test_historical_current_source_and_wardrobe_exact','f_adopted_actor_binding:test_missing_foreign_job_or_guard_only_rig']) for i,p in [('AAG-01','exact source, canonical adopted actor bindings and calibration-review roster'),('AAG-02','actual reviewed current metric constraints independent replay')]]
