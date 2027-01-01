"""Source-grounded preproduction design work orders, never art dispatch.

Every character, costume/state, prop, location and surface named by the exact
native plan gets a job. Existing C2/C3 approval is reused only if *both* real
current asset gates, scope, authorized catalog pin and ancestry agree. Legacy
geometry-only reuse never certifies full identity/art. Unknown visual details
are obligations, not guessed palette, geometry or mirrored parts.
"""
import sys,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for p in (ROOT,ROOT/'studio',ROOT/'gates'):
    if str(p) not in sys.path:sys.path.insert(0,str(p))
from motion import worker as W
from plan import schema as X
from series import reader_bridge as RB
from assets import pack as PACK
from character import sheet as SH,skeleton as SK

FORMAT='design-job-set-1';RULES='design-job-set-10';INTENT='design-authoring-intent-1';SELECTION='design-job-selection-1'
KIND='design-job-set'
class Invalid(ValueError):pass
def need(ok,msg):
    if not ok:raise Invalid(msg)
def pin(m,i):
    from studio.manifest import record_fingerprint
    a=m.d['artifacts'].get(i);need(a is not None and record_fingerprint(a)==a['fp'],'missing/stale registered design dependency')
    p=m.file(i);need(not any(x.is_symlink() for x in (p,*p.parents)),'symbolic design dependency')
    h,b=W.regular(str(p.resolve()),'design source data',capture=True);need(h==a['sha256'],'registered design source bytes changed')
    return dict(id=i,kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),b
def live(m,i,gate):
    import gateset as GS,policy as PL
    a=m.d['artifacts'][i];rv=PL.POLICY['gates'].get(a['kind'],{}).get(gate)
    if not rv:return False
    rows=GS.witness_rows(m,i,a['version'],a['fp'],gate,rv)
    return bool(rows and all(x['verdict'] in ('PASS','NOT APPLICABLE') for x in rows) and any(x['verdict']=='PASS' for x in rows))
def intent(raw):
    d=W.exact_json(raw,'design authoring intent')
    need(type(d) is dict and set(d)=={'format','departments'} and d['format']==INTENT and type(d['departments']) is dict and set(d['departments'])=={'character','prop','location'},'exact future authoring scope required')
    for r in d['departments'].values():
        need(type(r) is dict and set(r)=={'tool','model','tool_sha256'} and all(type(r[k]) is str and r[k].strip() for k in ('tool','model')) and W.ishex(r['tool_sha256']),'invalid future authoring tool/model pin')
    return d
def _source_spans(row,P,ctx):
    prov=row.get('prov') or {};u=prov.get('unit');look={x['id']:x for x in P['source']['units']}
    if prov.get('kind')!='source' or u not in look:return []
    unit=look[u];span=prov.get('span')
    if not (type(span) is list and len(span)==2 and unit['text'][span[0]:span[1]]==prov.get('quote')):return []
    own=dict(unit=u,at=[unit['at'][0]+span[0],unit['at'][0]+span[1]],quote_sha256=W.sha(prov['quote'].encode()),source_sha256=P['source']['sha256'])
    if ctx is None:return [own]
    units=[x for x in ctx['reader_unit_map'] if x['unit']==u]
    if len(units)!=1:return []
    pan=next((x for x in ctx['panels'] if x['panel']==units[0]['panel']),None)
    if pan is None:return []
    matches=[x for x in pan['spans'] if x['at'][0]<=own['at'][0] and own['at'][1]<=x['at'][1]]
    if not matches:return []
    return [dict(own,panel=pan['panel'],chapter=ctx['chapter'],crop_sha256=pan['crop_sha256'],record_sha256=x['record_sha256'],field=x['field']) for x in matches]
def source_occurrence(row,kind,ctx,spans,*,indexed=True):
    """Resolve a plan subject in the exact current source-panel occurrence.
    Indexed analysis fields identify a specific figure/element; generic
    descriptions cannot decide among same-name or unresolved visible figures.
    Registry labels alone never establish presence on a different panel.
    """
    if ctx is None or not spans:return dict(candidates=[],entity=None,unresolved=True,occurrences=[])
    entries=ctx['registry_context'];label=RB.norm(row['name']);possible=set();hit=[];unknown=False
    field_pattern={'character':r'characters\[(\d+)\]\.', 'prop':r'elements\[(\d+)\]\.'}.get(kind)
    for pid in sorted({x['panel'] for x in spans}):
        pp=[p for p in ctx['panels'] if p['panel']==pid]
        if len(pp)!=1:unknown=True;continue
        panel=pp[0];scope=[x for x in spans if x['panel']==pid]
        if any(x.get('chapter')!=ctx['chapter'] or x.get('crop_sha256')!=panel['crop_sha256'] or not any(v['field']==x['field'] and v['record_sha256']==x['record_sha256'] and v['at'][0]<=x['at'][0] and x['at'][1]<=v['at'][1] for v in panel['spans']) for x in scope):unknown=True;continue
        rows=panel['figures'] if kind=='character' else panel['elements'] if kind=='prop' else [panel.get('location') or {}]
        ids={int(z.group(1)) for x in scope for z in [re.match(field_pattern,x['field']) if indexed and field_pattern else None] if z}
        if ids:rows=[c for c in rows if c.get('index') in ids]
        matched=[]
        for c in rows:
            if kind=='prop' and c.get('kind')!='prop':continue
            raw=c.get('candidates') or [];i=c.get('entity')
            candidates={j for j in raw if j in entries and entries[j]['kind']==kind};valid=i in candidates and len(set(raw))==len(raw)==len(candidates)
            keys={i} if valid else candidates
            names={RB.norm(x) for j in keys for x in [entries[j].get('name'),*(entries[j].get('aliases') or [])] if x}
            if c.get('label'):names.add(RB.norm(c['label']))
            if label not in names:continue
            matched.append(c)
            possible.update({i} if valid else candidates)
            hit.append(dict(panel=pid,index=c.get('index'),entity=i if valid else None,candidates=sorted(candidates),label=c.get('label')))
            if not valid:unknown=True
        # One plan occurrence cannot choose two same-name visible figures,
        # even when a registry mistakenly maps both to one canonical entity.
        if not matched or len(matched)!=1 or (ids and {c.get('index') for c in matched}!=ids):unknown=True
    resolved=next(iter(possible)) if len(possible)==1 and not unknown else None
    return dict(candidates=sorted(possible),entity=resolved,unresolved=unknown or resolved is None,occurrences=hit)

def identities(row,kind,ctx,spans):
    result=source_occurrence(row,kind,ctx,spans)
    return result['candidates'],result['entity']

def identity_coverage(row,kind,P,ctx,intro_spans):
    """All literal action roles in the current chapter must agree with the
    original subject occurrence; inferred actions cannot establish identity.
    A target/recipient uses its own matching visible role, not the indexed
    speaker/acting figure of another person.
    """
    if ctx is None:return dict(candidates=[],entity=None,unresolved=False,records=[],source_spans=intro_spans)
    introduction=source_occurrence(row,kind,ctx,intro_spans);records=[dict(relation='introduction',action=None,source_spans=intro_spans,**introduction)]
    entity=introduction['entity'];possible=set(introduction['candidates']);verified=list(intro_spans);holds=set()
    if introduction['unresolved']:holds.add('INTRODUCTION_IDENTITY_UNRESOLVED')
    for action in P['actions']:
        if action.get('prov',{}).get('kind')!='source':continue
        relations=[k for k in ('actor','target','recipient') if action.get(k)==row['id']]
        for relation in relations:
            spans=_source_spans(action,P,ctx);result=source_occurrence(row,kind,ctx,spans,indexed=relation=='actor')
            records.append(dict(relation=relation,action=action['id'],source_spans=spans,**result));possible.update(result['candidates'])
            if result['unresolved']:holds.add('SOURCE_ACTION_IDENTITY_UNRESOLVED')
            elif entity is not None and result['entity']!=entity:holds.add('SOURCE_ACTION_CANONICAL_IDENTITY_CHANGED')
            elif entity is not None:
                for z in spans:
                    if z not in verified:verified.append(z)
    if kind=='character' and row.get('count')!=1:holds.add('GROUP_IDENTITY_REQUIRES_DISTINCT_CANONICAL_ACTORS')
    return dict(candidates=sorted(possible),entity=None if holds else entity,unresolved=bool(holds),holds=sorted(holds),records=records,source_spans=verified)

def _state_facts(entity,asof):
    if entity is None:return []
    return [x for x in asof.get('facts',[]) if x['kind']=='fact' and x['subject']==entity and x['field'] in ('costume','state','hair','palette','appearance','condition')]
def _refs(facts):
    return [dict(id=x['id'],field=x['field'],value_sha256=W.sha(W.canon(x['value'])),spans=x['spans']) for x in facts]
def _requirements(kind,row,P,entity,statefacts):
    if kind=='character':
        acts=[a for a in P['actions'] if a['actor']==row['id']]
        from finish import performance_exposure as PE
        expressions=PE.source_role_keys(P,row['id'])
        unresolved_expressions=[dict(action=a['id'],expression_sha256=W.sha(W.canon(a['expression']))) for a in acts if a.get('expression') and PE.expression_role(a['expression']) is None]
        return dict(views=list(SH.VIEWS),expressions=expressions,unresolved_expression_roles=unresolved_expressions,attention='exact head/eye target and state from source/performance exposure; head direction alone is not eye evidence',canonical_joint_ids=list(SK.JOINTS),width_roles=list(SK.WIDTHS),
                    hand_views=[dict(side=s,face=f,landmarks=list(SH.HAND_MARKS)) for s in 'LR' for f in ('palm','back')],
                    foot_views=[dict(side=s,view=v) for s in 'LR' for v in ('sole','profile')],
                    palette='source-sampled neutral/material palette and lighting variants; unseen colors review',
                    costume='distinct source-linked state parts, anchor joint and joins; hair and asymmetric features explicitly accounted',
                    rig='approved sheet-derived numeric geometry, no guessed limb lengths, independent anatomy and visual gate',
                    source_action_refs=[dict(id=a['id'],verb=a['verb'],role=a['role'],source=a['prov']['kind']) for a in acts],
                    costume_variants=[dict(fact_id=x['id'],value_sha256=W.sha(W.canon(x['value'])),source_spans=x['spans']) for x in statefacts if x['field'] in ('costume','state')],
                    source_state_facts=_refs(statefacts),independent_views=True)
    if kind=='prop':
        acts=[a for a in P['actions'] if row['id'] in (a.get('target'),a.get('recipient'))]
        return dict(views=['front','side','back','threequarter'],owner_refs=row['owner'],actions=[a['id'] for a in acts],attachments='source-supported grip/socket and ownership changes, no guessed hand',
                    geometry='dimensions/material/weight/collision/grip point require evidence or review',palette='source-linked material palette',source_state_facts=_refs(statefacts))
    return dict(views=['establishing','reverse','side','detail'],surfaces=[dict(id=x['id'],material=x['material'],edge=x['edge'],provenance=x['prov']['kind']) for x in row['surfaces']],
                geometry='finite world anchors, depth/parallax, continuity and hidden-view review',palette='source-linked environment material and light palette',source_state_facts=_refs(statefacts))

def source_palette_constraints(asof,entity,state):
    """Only exact current canon facts, not inferred RGB or lighting.
    An explicit palette fact without a material/lighting/state scope is unresolved.
    An absent fact is not evidence against independently approved sampled art.
    """
    if any(x.get('subject')==entity and x.get('field')=='palette' for x in asof.get('conflicts',[])):
        raise Invalid('conflicting current canonical palette')
    facts=[f for f in asof.get('facts',[]) if f.get('kind')=='fact' and f.get('subject')==entity and f.get('field')=='palette']
    out={}
    for f in facts:
        v=f.get('value')
        need(type(v) is dict and set(v)=={'state','rgb_by_light'} and v['state']==state and type(v['rgb_by_light']) is dict and v['rgb_by_light'] and f.get('spans'),'current palette has no exact state/material/light source scope')
        for light,materials in v['rgb_by_light'].items():
            need(type(light) is str and light.strip() and type(materials) is dict and materials,'unknown palette lighting or material scope')
            for mat,rgb in materials.items():
                need(type(mat) is str and mat.strip() and type(rgb) is list and len(rgb)==3 and all(type(x) is int and 0<=x<=255 for x in rgb),'invalid canonical source material RGB')
                key=(light,mat);need(key not in out or out[key]==rgb,'conflicting canonical material palette');out[key]=rgb
    return out

def palette_matches(asof,entity,state,by_light):
    """Compare exact known source constraints; never extrapolate neutral RGB
    into a different light or infer a missing material from a similar name."""
    owed=source_palette_constraints(asof,entity,state)
    return all(type(by_light) is dict and type(by_light.get(light)) is dict and by_light[light].get(material)==rgb for (light,material),rgb in owed.items())

def pack_palette(pack):
    """Convert the already-approved C3 materials to the C2 palette layout."""
    out={}
    for name,mat in pack.get('materials',{}).items():
        need(type(mat) is dict and mat.get('palette_key')==name and type(mat.get('rgb_by_light')) is dict,'invalid exact registered pack material')
        for light,rgb in mat['rgb_by_light'].items():
            need(SH._colour(rgb),'invalid registered material RGB');out.setdefault(light,{})[name]=rgb
    return out

def _reusable(m,ids,entity,statefacts,asof,req):
    # C3 pack state is exact creative state ID; no old geometry-only cache
    # HIT can stand in for art. No inferred neutral state.
    from assets import character_state_compatibility as CS
    try:scope=CS.source_state(entity,statefacts,asof)
    except CS.Hold as e:return None,str(e)
    state=scope['state'];states={state}
    assets=[x for x in asof.get('assets',[]) if x.get('entity')==entity and x.get('kind')=='asset-pack' and x.get('state')==state]
    if not assets:return None,'STATE_OR_AUTHORIZED_PACK_UNKNOWN'
    try:source_palette_constraints(asof,entity,state)
    except Invalid:return None,'CURRENT_SOURCE_PALETTE_SCOPE_UNRESOLVED'
    matches=[];palette_conflict=False;state_conflicts=set()
    for i in ids:
        p,raw=pin(m,i)
        if p['kind']!='asset-pack':continue
        matching=[x for x in assets if x['sha256']==p['sha256']]
        if len(matching)!=1:continue
        d=W.exact_json(raw,'registered asset pack')
        if d.get('format')!=PACK.PACK or d.get('actor') not in ({entity} if re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}',entity or '') else set())|{'actor-'+W.sha(entity.encode())[:40]} or d.get('active_state') not in states:continue
        try:CS.compatible(scope,d)
        except CS.Hold as e:state_conflicts.add(str(e));continue
        source=d.get('source_views') or {}
        if not set(req['expressions'])<=set(source.get('expressions') or {}):continue
        try:matches_palette=palette_matches(asof,entity,state,pack_palette(d))
        except (Invalid,TypeError,AttributeError):matches_palette=False
        if not matches_palette:palette_conflict=True;continue
        import gateset as GS,policy as PL
        from assets.design_adoption import approved_live
        if m.d['artifacts'][i]['draft'] or not approved_live(m,i,'pack') or not approved_live(m,i,'visual-art'):continue
        if m.problems([i],PL.POLICY) or m.unwitnessed([i],PL.POLICY,GS.witness(m)):continue
        matches.append(p)
    return (matches[0],None) if len(matches)==1 else (None,'CURRENT_SOURCE_MATERIAL_PALETTE_CHANGED_OR_MISSING' if palette_conflict else sorted(state_conflicts)[0] if state_conflicts else 'NO_UNIQUE_CURRENT_APPROVED_PACK')

def reader_protocol(m,plan_id,source_id,reader_ids,context=None):
    """A design register is the exact independently accepted plan reading's
    register, not a substitute raw copy. Existing supplied/legacy root pair
    remains diagnostic/legacy-compatible only if no current protocol exists.
    """
    from studio import reader_commit_reveal as CR,source_normalization as SN
    from gateset import Ctx
    if not reader_ids:return None
    A=m.d['artifacts'];need(len(reader_ids) in (3,4) and len(set(reader_ids))==len(reader_ids) and all(i in A for i in reader_ids),'exact two design readers, register and optional review required');need(all(A[i]['kind']=='data' for i in [*reader_ids[:2],*reader_ids[3:]]) and A[reader_ids[2]]['kind'] in ('data',CR.REGISTER_KIND),'wrong exact design reader/register/review kinds')
    typed=A[reader_ids[2]]['kind']==CR.REGISTER_KIND;scope=m._upstream(plan_id);readings=[i for i in scope if A[i]['kind']==SN.READING];need(len(readings)<=1,'ambiguous current normalized reading design ancestry')
    if not readings:
        need(not typed,'typed design register requires actual normalized reading plan ancestry');return None
    reading=readings[0];inputs=SN._direct(m,reading);E=SN._rows(m,inputs);orders=[i for i in inputs if A[i]['kind']=='reader-work-orders'];need(len(orders)<=1,'ambiguous addressed design reader work order ancestry');c=context or Ctx(ROOT,{'name':m.project,'stages':[]},m.path,m=m,id=None)
    protocol=CR.selected_binding(c,m,orders[0] if orders else None,E,list(reader_ids[:2]));need((protocol is not None)==typed,'current design reader protocol requires exact typed revealed register, never a raw copy')
    if protocol is not None:
        need(len(reader_ids)==4 and source_id in inputs and set(reader_ids)<=set(inputs) and protocol['register']['id']==reader_ids[2],'design pair/register/review differ from exact current normalized source reading roles')
        from plan import readings as RD
        review=W.exact_json(pin(m,reader_ids[3])[1],'selected design reviewer');need(review.get('format')=='reading-review-1','wrong selected design reviewer role')
        need(all(i in scope for i in (protocol['reveal_set']['id'],protocol['register']['id'],protocol['comparison']['id'],protocol['commitment_set']['id'])),'typed design protocol must be current plan ancestry')
    return protocol

def build(m,plan_id,source_id,*,source_mode,source_record_id=None,reader_ids=(),candidate_ids=(),intent_id=None,selection_id=None,guard_ids=(),original_intent_id=None,context=None):
    from studio.manifest import Manifest
    need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'manifest changed before design planning')
    pp,pr=pin(m,plan_id);sp,sr=pin(m,source_id);need(pp['kind']=='plan-2' and sp['kind']=='data','wrong plan/source role')
    refs=[pp,sp];pair=None;protocol=reader_protocol(m,plan_id,source_id,reader_ids,context=context)
    roles=dict(plan=plan_id,source=source_id,source_record=source_record_id,readers=list(reader_ids),candidates=list(candidate_ids),intent=intent_id)
    if original_intent_id:roles['original_intent']=original_intent_id
    if selection_id:
        sel,raw=pin(m,selection_id);need(sel['kind']=='data' and not m.d['artifacts'][selection_id]['draft'],'invalid selected design role descriptor');refs.append(sel)
        need(W.exact_json(raw,'design selection')==dict(format=SELECTION,source_mode=source_mode,roles=roles),'selected role descriptor differs')
    guards=[]
    from studio.manifest import record_fingerprint
    for i in guard_ids:
        a=m.d['artifacts'].get(i);need(a is not None and record_fingerprint(a)==a['fp'],'stale guard identity')
        f=m.file(i);need(not any(x.is_symlink() for x in (f,*f.parents)) and W.regular(str(f.resolve()),'design job guard')[0]==a['sha256'],'stale guard file')
        guards.append(dict(id=i,kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    if reader_ids:
        need(len(reader_ids) in (3,4) and len(set(reader_ids))==len(reader_ids),'exact two readers/register and optional review required')
        Q=[pin(m,i) for i in reader_ids];refs.extend(x[0] for x in Q);pair=dict(responses=[x[1] for x in Q[:2]],register=W.exact_json(Q[2][1],'readers'))
        if len(Q)==4:pair['review']=W.exact_json(Q[3][1],'independent reading review')
    from studio import project_factory as PF
    P=PF.validate_plan(pr,sr,source_mode,pair);need(P['reader']['worker']=='offline-rules' or pair is not None,'nonoffline plan requires independently registered reading pair')
    need(not any(x['verdict']=='FAIL' for x in X.check(P)),'native plan has failed checks');_,q=PF.source_text(sr,source_mode)
    ctx=q['chapter_context'] if q else None;asof=((ctx or {}).get('world_reference') or {}).get('catalog_as_of') or {}
    authorized=False
    if source_mode=='chapter-package':
        if source_record_id:
            cp,cr=pin(m,source_record_id);refs.append(cp);d=W.exact_json(cr,'source replay')
            need(cp['kind']=='chapter-source-record' and d.get('format')=='chapter-source-record-1' and d.get('package')=={k:sp[k] for k in ('id','version','fingerprint','sha256')} and d.get('request_sha256')==q['request_sha256'] and d.get('as_of_sha256')==asof.get('answer_sha256'),'wrong chapter replay binding')
            authorized=live(m,source_record_id,'source-context')
    elif source_mode=='typed-text' and source_record_id:
        cp,cr=pin(m,source_record_id);refs.append(cp);d=W.exact_json(cr,'original story source authority')
        need(cp['kind']=='original-story-source-record' and d.get('format')=='original-story-source-record-1' and d.get('authority')=='ORIGINAL_TYPED_TEXT_SOURCE_ONLY' and d.get('source_artwork') is False and d.get('source')==sp and d.get('plan')==pp and d.get('reader_pair')==[pin(m,i)[0] for i in reader_ids],'wrong original text source binding')
        need(protocol is None or d.get('reader_protocol')==protocol,'original source context has foreign/missing exact current reader protocol')
        authorized=live(m,source_record_id,'source-context') and m.source_ok()
    from assets import original_authoring as OA
    original=None;original_pin=None
    if original_intent_id:
        need(source_mode=='typed-text' and source_record_id is not None,'original creative intent cannot replace chapter artwork')
        op,oraw=pin(m,original_intent_id);need(op['kind']==OA.KIND,'wrong original creative intent kind');refs.append(op)
        intentdoc=W.exact_json(oraw,'original design intent');need(intentdoc['plan']==pp,'original intent wrong plan')
        authors=OA.validate(intentdoc,P,sp,cp);original_pin=op
        if authorized and OA.authorized(m,original_intent_id):original=authors
    tools=None
    if intent_id:
        ip,raw=pin(m,intent_id);need(ip['kind']=='data','wrong authoring intent kind');refs.append(ip);tools=intent(raw)
    need(len(set(candidate_ids))==len(candidate_ids),'duplicate candidate asset IDs')
    for i in candidate_ids:
        p,_=pin(m,i);need(p['kind']=='asset-pack','only typed asset-pack candidates');refs.append(p)
    jobs=[];used=set()
    def job(kind,row):
        ident=row['id'];need(ident not in used,'duplicate design subject');used.add(ident)
        spans=_source_spans(row,P,ctx);coverage=identity_coverage(row,kind,P,ctx,spans);possible,entity=coverage['candidates'],coverage['entity'];spans=coverage['source_spans'];facts=_state_facts(entity,asof)
        req=_requirements(kind,row,P,entity,facts)
        if ctx is not None:req['identity_occurrences']=coverage['records']
        if ctx is None and authorized and spans:entity=OA.entity(sp['sha256'],ident);possible=[entity]
        authored=original.get(ident) if original else None
        if authored:
            req['original_authoring']=dict(intent=original_pin,subject=authored,authority='OWNER_AUTHORED_NOT_CANON_OR_SOURCE_IMAGE')
            if kind=='character':req['costume_variants']=[dict(fact_id=authored['state'],value_sha256=W.sha(W.canon(authored['costume'])),source_spans=spans)]
        scope=dict(series_id=(ctx or {}).get('series_id'),chapter=(ctx or {}).get('chapter'),plan_subject=ident,canonical_entity=entity,kind=kind)
        status='NEW_DESIGN_REQUIRED';holds=list(coverage.get('holds',[]))
        if not spans:holds.append('MISSING_EXACT_SOURCE_ROLE')
        if ctx is not None and not entity:holds.append('AMBIGUOUS_OR_UNKNOWN_CANONICAL_IDENTITY')
        if ctx is not None and not authorized:holds.append('CURRENT_SOURCE_AUTHORITY_NOT_WITNESSED')
        if ctx is None and not authorized:holds.append('TYPED_STORY_SOURCE_AUTHORITY_NOT_ENROLLED')
        if ctx is None and not authored:holds.append('EXPLICIT_OWNER_ORIGINAL_STYLE_SCALE_PALETTE_REQUIRED')
        if kind=='character' and not authored and not any(f['field'] in ('state','costume') for f in facts):holds.append('COSTUME_STATE_UNRESOLVED')
        if kind=='character' and req['unresolved_expression_roles']:holds.append('UNMAPPED_SOURCE_EXPRESSION_ROLE')
        if any(x.get('subject')==entity for x in asof.get('conflicts',[])):holds.append('CANON_CONFLICT')
        reuse=None
        if ctx is not None and kind=='character' and entity and authorized and not holds:
            from assets import character_state_compatibility as CS
            try:req['current_state_compatibility']=CS.source_state(entity,facts,asof)
            except CS.Hold as e:holds.append(str(e));status='DESIGN_OR_REUSE_REVIEW'
            if not holds:
                reuse,why=_reusable(m,candidate_ids,entity,facts,asof,req)
                if reuse:status='REUSE_APPROVED_EXACT_PACK'
                elif why:holds.append(why);status='DESIGN_OR_REUSE_REVIEW'
        if holds and status!='DESIGN_OR_REUSE_REVIEW':status='SOURCE_OR_DESIGN_REVIEW'
        if not tools:holds.append('FUTURE_AUTHORING_TOOL_MODEL_NOT_PINNED')
        # No provider dispatch authority is derived from work order.
        row=dict(scope=scope,source_spans=spans,identity_candidates=possible,requirements=req,status=status,holds=sorted(set(holds)),reusable_pack=reuse,
                 future_authoring=(tools['departments'][kind] if tools else None),dispatch_authorized=False)
        row['job_id']='design:'+W.sha(W.canon(row));jobs.append(row)
    for kind,key in [('character','characters'),('prop','props'),('location','places')]:
        for row in P[key]:job(kind,row)
    need(jobs,'empty design roster')
    grouped={}
    for j in jobs:
        s=j['scope'];key=(s['kind'],s['canonical_entity'] or s['plan_subject']);grouped.setdefault(key,[]).append(j)
    # A location may legitimately recur. Two simultaneous claimed people or
    # props with one canonical identity cannot silently share one art order.
    for (kind,entity),group in grouped.items():
        if kind in ('character','prop') and len(group)>1 and group[0]['scope']['canonical_entity']:
            for j in group:
                j['holds']=sorted(set(j['holds'])|{'CANONICAL_ENTITY_MULTI_SUBJECT_REVIEW'});j['status']='SOURCE_OR_DESIGN_REVIEW';j['reusable_pack']=None
                j.pop('job_id');j['job_id']='design:'+W.sha(W.canon(j))
    procurement=[dict(kind=k[0],canonical_or_plan_id=k[1],job_ids=sorted(j['job_id'] for j in v),dispatch_authorized=False) for k,v in sorted(grouped.items())]
    need(len({x['id'] for x in refs+guards})==len(refs+guards),'duplicated selected/guard role')
    plan_reviewed=X.reviewed(P)[0] is not None and live(m,plan_id,'plan')
    out=dict(format=FORMAT,version=RULES,authority='PREPRODUCTION_WORK_ORDERS_ONLY_NO_ART_OR_RELEASE',source_mode=source_mode,
             roles=dict(roles,selection=selection_id),
             inputs=sorted(refs,key=lambda x:x['id']),guard_inputs=sorted(guards,key=lambda x:x['id']),source_authorized=authorized,plan_reviewed=plan_reviewed,plan_sha256=P['plan_sha256'],jobs=jobs,procurement_groups=procurement,
             status='NEEDS REVIEW',dispatch_authorized=False)
    if protocol is not None:out['reader_protocol']=protocol
    out['jobs_sha256']=W.sha(W.canon(out));need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'manifest changed during design planning')
    for r in refs:need(pin(m,r['id'])[0]==r,'design input changed')
    return out

def gate(c):
    from world.state_gate import snapshot
    def row(v,why):
        a=c.m.d['artifacts'][c.id]
        return [dict(rule='DJ-01',verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=why,expected='exact design obligations from selected independently grounded source and plan; no dispatch or artwork claim',evidence=dict(kind='measured',source='registered design work-order replay',checker='assets/design_jobs.py',checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))]
    try:
        m,S=snapshot(c);d=W.exact_json(c.file.read_bytes(),'design job set');a=S[c.id][0];need(a['kind']==KIND,'wrong job set kind')
        r=d['roles'];ids={r['plan'],r['source'],*r['readers'],*r['candidates']}|{i for i in (r['source_record'],r['intent'],r['selection'],r.get('original_intent')) if i};guards=[p['id'] for p in a.get('guard_parents',[])]
        need({p['id'] for p in a['parents'] if S[p['id']][0]['kind']!='code'}==ids,'selected job role closure differs')
        wanted=build(m,r['plan'],r['source'],source_mode=d['source_mode'],source_record_id=r['source_record'],reader_ids=r['readers'],candidate_ids=r['candidates'],intent_id=r['intent'],selection_id=r['selection'],guard_ids=guards,original_intent_id=r.get('original_intent'),context=c)
        need(d==wanted,'design jobs differ from source obligations/current eligibility')
        if not a['draft']:
            from finish import production_cels as PC
            from studio import design_work_inputs as DWI
            if wanted['source_mode']=='typed-text' and ('character_order_scope' in c.project or any(st['id'] in DWI.ROOTS.values() for st in c.project['stages'])):
                DWI.verify_live(m,c.project,PC.exact(m,c,c.id),wanted)
            need(r['selection'] and wanted['source_authorized'] and wanted['plan_reviewed'] and m.source_ok(),'non-draft design work order needs current source permission and independent reading approval')
            need(all(not v[0]['draft'] for i,v in S.items() if i!=c.id),'draft input ancestry cannot authorize non-draft job metadata')
            PC.approved(c,m,[*ids,*guards])
        return row('PASS','exact complete design work-order inventory; held/unsolved jobs remain explicitly blocked and no dispatch authorized')
    except (Exception,SystemExit):return row('FAIL','design work-order source/identity/eligibility replay failed')
REGISTRY=[dict(id='DJ-01',family='design-jobs',purpose='exact preproduction design work scope derived from current source and plan',applies_to=['studio'],inputs=['plan-2','chapter-source-record','design-authoring-intent-1','design-job-selection-1'],unit='item',tolerance='exact inventory and scope',tolerance_source='source-bound plan and current asset gate replay',department='assets',severity='blocking',checker='assets/design_jobs.py:gate',controls=['f_design_jobs:test_two_sources'],faults=['f_character_state_compatibility:test_old_named_state_does_not_hide_structured_or_appearance_change','f_character_state_compatibility:test_active_hair_state_and_conflict','f_character_state_compatibility:test_scope_hash_and_missing_or_foreign_current_source','f_design_jobs:test_stale_and_foreign','f_design_jobs:test_missing_subject_refused','f_source_palette:test_native_reuse_current_wardrobe_palette_change','f_source_identity:test_same_name_indexed_control_and_later_conflict','f_source_identity:test_generic_same_name_unresolved_and_missing_index','f_source_identity:test_target_role_uses_own_source_not_acting_index','f_source_identity:test_group_and_foreign_panel_pin','f_source_identity:test_registered_design_workorder_blocks_reuse_on_conflict'])]
