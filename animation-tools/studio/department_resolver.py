"""Resolve current registered source-derived department work orders.

Never select a raw input because its kind is merely 'data'. Existing source
pins and independently reviewed reader protocol ancestry are authoritative.
No output execution, media acquisition, provider dispatch, scheduling or
release. Only a narrow fixed metadata declaration may be materialized.
"""
from pathlib import Path
from collections import Counter
import copy
from manifest import Manifest,record_fingerprint,dependency_refs
from motion import worker as W
FORMAT='department-role-resolution-1'
# All are data-only fixed coordinators, not arbitrary code. Other roles
# retain exact named missing-work obligations until explicitly authored.
SAFE={'environment-light-authoring-request','source-reaction-scope','adaptive-geometry-claims-generated','normalize-source','reader-work-orders','normalize-reading','compile-plan',
      'source-continuity-requirements','approved-source-continuity',
      'metric-source-work-order','source-performance-requirements','approved-chapter-coverage'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def pin(m,i):
    a=m.d['artifacts'][i];return {k:a[k] for k in ('id','kind','version','fp','sha256','draft')}
def direct(m,i):
    return [x['id'] for x in m.d['artifacts'][i]['parents'] if m.d['artifacts'][x['id']]['kind']!='code']
def known_scope(m,base):
    from studio import source_normalization as SN,reader_work_orders as RO,reader_commit_reveal as RC,reader_attestation as RA
    from plan import readings as RD
    known={k:[v['id']] for k,v in base.items()}
    r=known.get('reading-comparison')
    if not r:return known
    ids=direct(m,r[0]);A=m.d['artifacts'];raw=[];formats={}
    for i in ids:
        k=A[i]['kind']
        if k in (RO.KIND,RC.REVEAL_SET,RC.REGISTER_KIND,RC.COMPARISON_KIND):
            need(k not in known or known[k]==[i],'ambiguous independently selected reader protocol role');known[k]=[i]
        elif k=='data' and i not in known.get('source',[]):
            doc=W.exact_json(m.file(i).read_bytes(),'exact selected reader metadata');fmt=doc.get('format')
            if fmt==RD.FORMAT:raw.append(i)
            else:formats.setdefault(fmt,[]).append(i)
    need(len(raw)==2 and len(set(raw))==2,'independent selected reader pair differs')
    known.update({'reader-first':[raw[0]],'reader-second':[raw[1]]})
    for fmt,role in [(RD.REGISTER,'reader-register'),('reading-review-1','reader-review'),(RA.FORMAT,'reader-attestations')]:
        a=formats.get(fmt,[]);need(len(a)<=1,'ambiguous current '+role)
        if a:known[role]=a
    if RO.KIND in known:
        o=known[RO.KIND][0];doc=W.exact_json(m.file(o).read_bytes(),'current reader work order')
        need(doc['roster']['id'] in direct(m,o),'reader roster not exact selected root');known['reader-roster']=[doc['roster']['id']]
    if RC.REVEAL_SET in known:
        reveal=known[RC.REVEAL_SET][0];parents=direct(m,reveal)
        pair=[i for i in parents if A[i]['kind']==RC.COMMIT_SET];need(len(pair)==1,'current reveal lacks exact commitment pair')
        known[RC.COMMIT_SET]=pair
        known['reader-reveal-documents']=[i for i in parents if i not in {*pair,*raw}]
        known['reader-commitment-documents']=[i for i in direct(m,pair[0]) if i not in known.get(RO.KIND,[])]
        need(len(known['reader-reveal-documents'])==len(known['reader-commitment-documents'])==2,'exact independent commitment/reveal document roster required')
    # Canonical chapter source and prior history identities come from the
    # registered source replay metadata, never a guessed raw filename.
    def chapter(i,current):
        z=W.exact_json(m.file(i).read_bytes(),'exact registered chapter replay');a=direct(m,i)
        need(z['source_spec']['id'] in a and z['package']['id'] in a and set(a)=={z['source_spec']['id'],z['package']['id'],*(x['id'] for x in z['inputs'])},'chapter raw source role ledger differs')
        prefix='' if current else 'prior-'
        known['character-source-context' if current else 'prior-chapter-source-context']=[i]
        known['chapter-source-spec' if current else 'prior-chapter-replay-spec']=[z['source_spec']['id']]
        if not current:known['prior-chapter-package']=[z['package']['id']]
        known[prefix+'chapter-panels']=[x['id'] for x in z['inputs'] if A[x['id']]['kind']=='panel']
        known['chapter-source-archives' if current else 'prior-chapter-original-data']=[x['id'] for x in z['inputs'] if A[x['id']]['kind']=='data']
    n=known.get('source-normalized',[])
    if n:
        ch=[i for i in direct(m,n[0]) if A[i]['kind']=='chapter-source-record']
        need(len(ch)<=1,'ambiguous current canonical source context')
        if ch:chapter(ch[0],True)
    history=known.get('series-research-continuity',[])
    if history:
        h=W.exact_json(m.file(history[0]).read_bytes(),'current chapter history');old=h.get('previous_research')
        if old:
            i=old['id'];need(i in direct(m,history[0]) and A[i]['kind']=='series-research','prior series reference not exact selected history');known['prior-series-research']=[i]
            ch=[j for j in direct(m,i) if A[j]['kind']=='chapter-source-record'];need(len(ch)==1,'prior source role missing');chapter(ch[0],False)
    known={k:v for k,v in known.items() if v}
    return known

def resolve_scene_source_work(c,m,roster,graph,home,by,outs,selected,guards):
    """Global source-only work may be proposed from current original rights.
    All scene-local production role adoption remains separately held.
    """
    from series import scene_asset_source as SAS,original_source_record as OS
    from studio import source_normalization as SN,department_graph as DG,production_desk as DESK,policy as PL,run as RUN
    import gateset as GS
    known=roster['known_context'];si=known['source-normalized']['id'];ri=known['reading-comparison']['id']
    need(pin(m,si)==known['source-normalized'] and pin(m,ri)==known['reading-comparison'],'current multi-scene source context changed')
    raw=SN._direct(m,si);need(len(raw)==1 and raw[0] in SN._direct(m,ri) and si in SN._direct(m,ri),'exact selected original source/read scope absent')
    root=raw[0];need(m.d['artifacts'][root]['kind']=='data','original raw source not declared data')
    owner={o['id']:i for i,rows in outs.items() for o in rows}
    expected={SAS.SOURCE:[root,si,ri]};rows=[];proposed=[];current=None;alignment=None
    if m.d['source'].get('origin')==OS.ORIGIN and graph.get('source',{}).get('origin')!=OS.ORIGIN:
        old=copy.deepcopy(graph.get('source',{}));graph=copy.deepcopy(graph);graph['source']={**old,'origin':OS.ORIGIN}
        alignment=dict(from_origin=old.get('origin'),to_origin=OS.ORIGIN,source_event=m.d['source']['event'],requires_new_project_scope_config=True,execution_authorized=False,source_grant_changed=False)
    def blockers(ids):
        b=m.problems(ids,PL.POLICY)+m.unwitnessed(ids,PL.POLICY,GS.witness(m))
        return [x['code']+' '+x['artifact']+'/'+str(x.get('gate')) for x in b]
    for mode in SAS.MODES:
        found=[o['id'] for st in by.values() for o in st.get('makes',[]) if o.get('kind')==mode]
        row=dict(role=mode,state='HOLD',bindings=[],request=None,blockers=[],execution_authorized=False)
        rows.append(row)
        if m.d['source'].get('origin')!=OS.ORIGIN:
            row['state']='EXACT_ORIGINAL_SOURCE_RIGHTS_REQUIRED';row['blockers']=['explicit current owner original-typed-story source grant and project scope required; no source permission is inferred'];continue
        if len(found)>1:
            row['state']='AMBIGUOUS_SOURCE_WORK_DECLARATION';row['blockers']=['multiple declared source work outputs; independently select one exact current source role'];continue
        if mode==SAS.WORK and current is None:
            row['state']='WAIT_CURRENT_SOURCE_AUTHORITY';row['blockers']=['source-only authority must first be independently witnessed on the exact current source'];continue
        want=expected[mode] if mode==SAS.SOURCE else [current]
        b=blockers(want)
        if b:
            row['state']='BOUND_NEEDS_REVIEW';row['blockers']=b;continue
        if found:
            i=found[0];sid=owner[i];row['bindings']=[sid]
            if set(selected[sid])!=set(want) or guards[sid]:
                row['state']='BOUND_BUT_BLOCKED';row['blockers']=['foreign or guard-only source work role selection'];continue
            if i not in m.d['artifacts']:
                row['state']='DECLARED_WAITING_CURRENT_OUTPUT';continue
            a=m.d['artifacts'][i]
            if a['kind']!=mode or a['draft'] or set(direct(m,i))!=set(want) or any(m.d['artifacts'][p['id']]['kind']!='code' for p in a.get('guard_parents',[])):
                row['state']='BOUND_BUT_BLOCKED';row['blockers']=['current registered source work lineage differs from declared selected source'];continue
            b=blockers([i])
            if not b:
                q=SAS.gate(GS.Ctx(c.root,c.project,m.file(i),m=m,id=i))
                if [x['verdict'] for x in q]!=['PASS']:b=['exact current source work replay refused']
            if b:row['state']='BOUND_NEEDS_REVIEW';row['blockers']=b;continue
            row['state']='CURRENT_COMPATIBLE';row['authority']='SOURCE_ONLY_NO_ART_OR_WORKER_APPROVAL'
            if mode==SAS.SOURCE:current=i
            continue
        if mode in by or mode in m.d['artifacts']:
            row['state']='SOURCE_WORK_ID_COLLISION';row['blockers']=['exact source work identity already occupied'];continue
        need(all(i in owner for i in want),'source work selected root is not declared in this project')
        request=dict(id=mode,mode=mode,needs=list(dict.fromkeys(owner[i] for i in want)),inputs=want,params={'output_id':mode})
        try:
            z=DG.extend(graph,[request],home)['project'];st=z['stages'][-1];need(not RUN.media_stage(st) and all(DESK.safe_metadata(o) for o in st['makes']),'source design work declaration is not safe metadata')
        except (ValueError,KeyError,TypeError) as e:
            row['state']='BOUND_BUT_BLOCKED';row['blockers']=[str(e)[:240]];continue
        graph=z;row['state']='METADATA_DECLARATION_ONLY';row['request']=request
        proposed.append(dict(role=mode,scene='global-source',request=request,execution_authorized=False))
    return graph,rows,proposed,alignment

def resolve(c,home):
    from studio import department_work_roster_record as DR,department_work_roster as DW,production_contract as PC,department_graph as DG,production_desk as DESK,policy as PL,run as RUN
    import gateset as GS
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);need(m.d==c.m.d and m.source_ok(),'current source authorization and manifest required')
    project=c.project;need(project['name']==m.project,'foreign project scope')
    rows=DR.gate(GS.Ctx(c.root,project,m.file(c.id),m=m,id=c.id));need([x['verdict'] for x in rows]==['PASS','NEEDS REVIEW'],'current registered department roster refused')
    record=W.exact_json(m.file(c.id).read_bytes(),'current department roster');roster=record['roster']
    by,outs,edges,anc,selected,guards=PC.project_structure(project,PL.POLICY,DG.ROOT,home)
    A=m.d['artifacts'];owners={o['id']:i for i,v in outs.items() for o in v}
    need(c.id in owners and by[owners[c.id]]['run']==['{py}',DR.WORKER,DR.MODE],'roster not a declared exact current project output')
    # Exact current project bytes can only differ via returned graph, never
    # mutate the provided project/manifest or register a hypothetical output.
    known=known_scope(m,roster['known_context']) if any(s['scene']=='single-world' for s in roster['scenes']) else {};scenes=[];proposed=[];graph=copy.deepcopy(project)
    global_source_work=[];scope_alignment=None
    if roster.get('cross_scene') is not None:
        graph,global_source_work,extra,scope_alignment=resolve_scene_source_work(c,m,roster,graph,home,by,outs,selected,guards);proposed.extend(extra)
    for scene in roster['scenes']:
        rolemap={r['role']:r for r in scene['roles']};local=scene['scene'];res={};binding={};used={}
        def shape(role,i):
            r=rolemap[role];q=r['contract'];st=by[i];oo=outs[i];count=Counter(x['kind'] for x in oo);want=dict(q['kinds'])
            if st['department']!=q['department']:return False
            if set(count)!=set(want) or (not q['many'] and count!=Counter(want)) or any(count[k]<n for k,n in want.items()):return False
            if q['mode']=='source' and 'files' not in st:return False
            if q['mode'] in ('production','diagnostic') and 'run' not in st:return False
            if q['mode']=='diagnostic' and st.get('diagnostic') is not True:return False
            if q['workers'] and st.get('run',[None,None])[1] not in q['workers']:return False
            if role in DW.SEAT_ROLES and not PC.seat_diagnostic_shape(role,st,selected[i]):return False
            if role=='terminal-diagnostic-stage' and PC.seat_diagnostic_shape('seat-diagnostic-stage',st,selected[i]):return False
            if r['coordinator']:
                try:
                    if RUN.coordinator_mode(st)!=r['coordinator']:return False
                except ValueError:return False
            if r['rate'] is not None and any(x.get('fps')!=r['rate'] for x in oo):return False
            shot_scope={x['id']:x['native_range'] for x in scene['shots']}
            for x in st.get('makes',[]):
                if x.get('shot') is not None or x.get('frames') is not None:
                    sh=x.get('shot');f=x.get('frames')
                    if sh not in shot_scope or type(f) is not list or len(f)!=2 or any(type(v) is not int for v in f):return False
                    lo,hi=shot_scope[sh]
                    if not lo<=f[0]<=f[1]<=hi or f[0]==hi:return False
            # Actor-scoped metadata must have independently declared actor
            # identity, not a guessed name in a filename. For media we do not
            # read pixels or claim completeness. Native scope remains owed.
            if r['actor'] is not None:
                if 'files' in st:return False
                for x in oo:
                    if x.get('draws',{}).get('actor')==r['actor']:continue
                    # Only actual canonical actor metadata schemas expose a
                    # direct actor ID. Unknown or differently scoped naming
                    # remains held; never infer from filename/same kind.
                    if x['kind'] not in ('skeleton','character-sheet','asset-pack','articulation','candidate-design-adoption','native-character-reuse-proof'):return False
                    a=A.get(x['id'])
                    if not a or Path(x['path']).suffix!='.json' or a['kind']!=x['kind']:return False
                    try:
                        h,raw=W.regular(str(m.file(x['id']).resolve()),'exact current actor metadata',capture=True)
                        if h!=a['sha256']:return False
                        v=W.exact_json(raw,'current actor metadata scope');names={v[k] for k in ('actor','character') if isinstance(v.get(k),str)}
                        if names!={r['actor']}:return False
                    except (ValueError,OSError,TypeError,KeyError):return False
            if any(x.get('fps') is not None and r['rate'] is None for x in oo):return False
            return True
        def check_registered(i):
            out=[]
            for o in outs[i]:
                k=o['id'];a=A.get(k)
                if a is None:out.append('UNREGISTERED '+k);continue
                try: valid=a['kind']==o['kind'] and a['fp']==record_fingerprint(a)
                except (ValueError,TypeError,KeyError,AttributeError):valid=False
                if not valid:out.append('FOREIGN_RECORD '+k);continue
                if a['draft']!=bool(by[i].get('diagnostic',False)):out.append('DRAFT_SCOPE_CHANGED '+k)
                want=Path(o['path']) if o.get('source') else m.root/o['path']
                if m.file(k).resolve()!=want.resolve():out.append('FOREIGN_PATH '+k);continue
                if o.get('hash') and o['hash']!=a['sha256']:out.append('DECLARED_SOURCE_HASH_CHANGED '+k)
                # Do not open unapproved media in this resolver. Existing
                # metadata roles may be independently hash-checked.
                if Path(o['path']).suffix.lower() not in ('.json','.txt','.md','.csv'):
                    out.append('NON_METADATA_REQUIRES_INDEPENDENT_MEDIA_SCOPE '+k);continue
                try:
                    if W.regular(str(m.file(k).resolve()),'current known role')[0]!=a['sha256']:out.append('STALE_BYTES '+k)
                except (ValueError,OSError):out.append('STALE_BYTES '+k)
                if set(direct(m,k))!={j for j in selected[i] if A.get(j,{}).get('kind')!='code'}:out.append('SELECTED_LINEAGE_CHANGED '+k)
                if {p['id'] for p in a.get('guard_parents',[]) if A.get(p['id'],{}).get('kind')!='code'}!={j for j in guards[i] if A.get(j,{}).get('kind')!='code'}:out.append('GUARDED_LINEAGE_CHANGED '+k)
                try:
                    for p in dependency_refs(a):
                        z=A.get(p['id'])
                        if not z or (z['version'],z['fp'],z['sha256'])!=(p['version'],p['fp'],p['sha256']):out.append('STALE_DEPENDENCY '+k)
                except Exception:out.append('MALFORMED_DEPENDENCY '+k)
            return out
        # A projected local scene has no independently registered per-location
        # plan role yet. Even same actor or kind is not a global reusable role.
        if local!='single-world':
            for r in scene['roles']:res[r['role']]=dict(role=r['role'],state='SCENE_LOCAL_ADOPTION_REQUIRED',missing=list(r['unknown_prerequisites']),blockers=['no current independent scene-local role authority'],bindings=[],request=None)
            scenes.append(dict(scene=local,roles=list(res.values())));continue
        # First bind exact source/protocol role pins, without guessing generic
        # root data from kind or label. A known role may be a stale context,
        # but is never replaced by an equal-byte unselected artifact.
        for role,ids in known.items():
            if role not in rolemap:continue
            stages=list(dict.fromkeys(owners.get(i) for i in ids))
            expected=all(i in A for i in ids) and None not in stages and all(shape(role,i) for i in stages)
            if expected:
                actual={o['id'] for i in stages for o in outs[i]};expected=actual==set(ids) and not any(i in used for i in stages)
            if not expected:res[role]=dict(role=role,state='KNOWN_CONTEXT_NOT_CANONICAL_STAGE',bindings=[],missing=[],blockers=['known exact source role is not declared with the canonical stage/identity'],request=None);continue
            binding[role]=stages
            for i in stages:used[i]=role
        # Resolve the optional turn proof only from exact current independently
        # sealed source and (if available) live native-stage witness. An
        # unverified/stale stage cannot cancel a possible turn. A declared
        # authority is never silently discarded even on a no-turn source.
        turn=copy.deepcopy(scene['turn_force_scope']);plan_ids=known.get('plan',[])
        if DW.TURN_AUTHORITY in rolemap and len(plan_ids)==1:
            pi=plan_ids[0]
            P=W.exact_json(m.file(pi).read_bytes(),'current source turn plan')
            turn=DW.turn_force_scope(P)
            candidates=[]
            for si in by:
                if not shape('stage',si) or check_registered(si):continue
                for o in outs[si]:
                    k=o['id']
                    if A[k]['kind']!='stage' or pi not in direct(m,k) or A[k]['draft']:continue
                    try:
                        if m.problems([k],PL.POLICY) or m.unwitnessed([k],PL.POLICY,GS.witness(m)):continue
                        rv=PL.POLICY['gates']['stage']['stage'];a=A[k];rows=GS.witness_rows(m,k,a['version'],a['fp'],'stage',rv)
                        if not rows or any(x['verdict']!='PASS' for x in rows):continue
                        S=W.exact_json(m.file(k).read_bytes(),'current approved native turn stage')
                        candidates.append((k,DW.turn_force_scope(P,S)))
                    except (ValueError,KeyError,TypeError,OSError):continue
            if len(candidates)==1:
                k,turn=candidates[0];turn['native_stage']=pin(m,k)
            declared=[o['id'] for oo in outs.values() for o in oo if o['kind']==DW.TURN_AUTHORITY]
            if declared and not DW.turn_owed(turn):
                turn['status']=DW.TURN_FOREIGN;turn['declared_authority']=declared
        seat=copy.deepcopy(scene['seat_force_scope'])
        if DW.SEAT_ROLES&set(rolemap) and len(plan_ids)==1:
            pi=plan_ids[0];P=W.exact_json(m.file(pi).read_bytes(),'current source seat plan')
            seat=DW.seat_force_scope(P);candidates=[]
            for si in by:
                if not (shape('stage',si) or shape('seat-diagnostic-stage',si)) or check_registered(si):continue
                for o in outs[si]:
                    k=o['id']
                    if A[k]['kind']!='stage' or pi not in direct(m,k):continue
                    try:
                        # Draft numeric stage may contain independently
                        # measured replay PASS with material/source review
                        # outstanding. Classify only; never clear that hold.
                        closure={k}|m._all_upstream(k)
                        if any(A[j]['kind']!='code' and m.file(j).suffix.lower() not in ('.json','.txt','.md','.csv') for j in closure):continue
                        from motion import native_turn_authority as N
                        N.ancestry(m,k);rv=PL.POLICY['gates']['stage']['stage'];a=A[k]
                        rows=GS.witness_rows(m,k,a['version'],a['fp'],'stage',rv)
                        if not rows or not any(x['verdict']=='PASS' for x in rows) or any(x['verdict'] not in ('PASS','NEEDS REVIEW') for x in rows):continue
                        S=W.exact_json(m.file(k).read_bytes(),'current exact native seat stage')
                        candidates.append((k,DW.seat_force_scope(P,S)))
                    except (ValueError,KeyError,TypeError,OSError,StopIteration,AttributeError):continue
            if len(candidates)==1:
                k,seat=candidates[0];seat['native_stage']=pin(m,k)
            declared=[o['id'] for si,oo in outs.items() for o in oo if o['kind'] in ('seat-cycle-proof','seat-cycle-force-work-order') or (o['kind'] in ('stage','motion') and any(PC.seat_diagnostic_shape(r,by[si],selected[si]) for r in ('seat-diagnostic-stage','seat-diagnostic-motion')))]
            if declared and not DW.seat_owed(seat):seat['status']=DW.SEAT_FOREIGN;seat['declared_diagnostic']=declared
        def applicable(role):return (role not in DW.TURN_ROLES or DW.turn_owed(turn)) and (role not in DW.SEAT_ROLES or DW.seat_owed(seat))
        def effective_guards(q):return DW.active_guards(q,turn)
        def dependency_roles(q):return (*q['direct'],*effective_guards(q),*q['ancestors'])
        def aligned(role,i):
            r=rolemap[role];q=r['contract']
            if any(k not in binding for k in dependency_roles(q)):return False
            d={j for k in q['direct'] for j in binding[k]};g={j for k in effective_guards(q) for j in binding[k]};a={j for k in q['ancestors'] for j in binding[k]}
            if not d|g<=edges[i] or not a<=anc[i]:return False
            if not (d<={v[0] for v in selected[i].values()} and g<={v[0] for v in guards[i].values()}):return False
            if role in DW.SEAT_ROLES:
                for dep in ('seat-diagnostic-stage','seat-diagnostic-motion'):
                    if dep in q['direct']:
                        for j in binding[dep]:
                            got=[v[1]['kind'] for v in guards[i].values() if v[0]==j]
                            if got!=['report']:return False
            if q['any_direct'] and not any(k in binding and set(binding[k])&{v[0] for v in selected[i].values()} for k in q['any_direct']):return False
            if q['any_ancestors'] and not any(k in binding and set(binding[k])&anc[i] for k in q['any_ancestors']):return False
            if q['exact_parent_kinds'] is not None:
                count=Counter(v[1]['kind'] for v in selected[i].values() if v[1]['kind']!='code')
                if count!=Counter(dict(q['exact_parent_kinds'])):return False
            return True
        # Bind only unique generated role candidates with complete exact
        # dependency declarations; generic raw/supplied roles stay unknown.
        changed=True
        while changed:
            changed=False
            for role,r in rolemap.items():
                q=r['contract']
                if not applicable(role) or role in binding or role in res or q['mode'] in ('source','supplied') or q['many']:continue
                hits=[i for i in by if i not in used and shape(role,i) and aligned(role,i)]
                if len(hits)==1:
                    i=hits[0]
                    # Must not be equally plausible for another unbound role.
                    others=[k for k,v in rolemap.items() if k!=role and applicable(k) and k not in binding and k not in res and v['contract']['mode'] not in ('source','supplied') and not v['contract']['many'] and shape(k,i) and aligned(k,i)]
                    if not others:binding[role]=[i];used[i]=role;changed=True
        for role,r in rolemap.items():
            if role in res:continue
            if not applicable(role):
                res[role]=dict(role=role,state=turn['status'] if role in DW.TURN_ROLES else seat['status'],bindings=[],missing=[],blockers=[],request=None)
                continue
            q=r['contract'];missing=[k for k in dependency_roles(q) if k not in binding];b=binding.get(role,[])
            blockers=[];state=None
            if b:
                blockers=[x for i in b for x in check_registered(i)]
                if missing or not all(aligned(role,i) for i in b):blockers+=['canonical direct/guard/ancestor role scope unresolved']
                if blockers:state='BOUND_BUT_BLOCKED'
                else:
                    ids=[o['id'] for i in b for o in outs[i]]
                    # Only existing exact metadata and source roots were read.
                    # Actual approved-input witnesses are process-scoped.
                    closure=set(ids)
                    for k in ids:closure|=m._all_upstream(k)
                    if any(A[k]['kind']!='code' and m.file(k).suffix.lower() not in ('.json','.txt','.md','.csv') for k in closure):
                        blockers=['NON_METADATA_ANCESTRY_REQUIRES_INDEPENDENT_SCOPE']
                    else:
                        problems=m.problems(ids,PL.POLICY);un=m.unwitnessed(ids,PL.POLICY,GS.witness(m))
                        blockers=[x['code']+' '+x['artifact']+'/'+str(x.get('gate')) for x in problems+un]
                    state='CURRENT_COMPATIBLE' if not blockers else 'BOUND_NEEDS_REVIEW'
            else:
                hits=[i for i in by if i not in used and shape(role,i)]
                state='AMBIGUOUS_OR_UNRESOLVED_EXISTING_STAGE' if hits else 'MISSING_SOURCE_INPUT' if q['mode'] in ('source','supplied') else 'MISSING_DEPARTMENT_STAGE'
                if hits:blockers+=['unbound declared stage: '+i for i in hits]
            if role in DW.TURN_ROLES and DW.turn_owed(turn):
                if turn['status'] in (DW.TURN_PENDING,DW.TURN_FOREIGN):
                    blockers.append(turn['status'])
                    if not b:state=turn['status']
                elif not b:blockers.append('REQUIRED_CURRENT_GROUNDED_TARGET_TURN_FORCE_EVIDENCE')
            if role in DW.SEAT_ROLES and DW.seat_owed(seat):
                blockers.append(seat['status'])
                if not b:state=seat['status']
                elif state=='CURRENT_COMPATIBLE':state='BOUND_NEEDS_REVIEW'
            res[role]=dict(role=role,state=state,bindings=b,missing=missing,blockers=sorted(set(blockers)),request=None)
        # At most one ready metadata declaration per current role, all inputs
        # already registered + witnessed. Newly proposed outputs are never
        # themselves inputs in this same pass.
        for role,r in rolemap.items():
            q=r['contract'];z=res[role];mode=r['coordinator']
            if z['state']!='MISSING_DEPARTMENT_STAGE' or mode not in SAFE or q['optional'] or q['mode']!='production' or q['many'] or r['actor'] or r['rate'] or q['any_direct'] or q['any_ancestors'] or effective_guards(q):continue
            if not q['direct'] or any(res[k]['state']!='CURRENT_COMPATIBLE' for k in dependency_roles(q)):continue
            if role in by or role in A:continue
            needs=[i for k in q['direct'] for i in binding[k]];ins=[o['id'] for i in needs for o in outs[i]]
            request=dict(id=role,mode=mode,needs=needs,inputs=ins,params={'output_id':role})
            try:
                new=DW.extend_declared(graph,home,dict(scene,turn_force_scope=turn),role,request,{k:binding[k] for k in q['direct']})
                st=new['stages'][-1]
                need(not RUN.media_stage(st) and all(DESK.safe_metadata(o) for o in st['makes']),'actual declaration is not safe metadata')
            except (ValueError,KeyError,TypeError) as e:z['blockers'].append('fixed worker declaration still requires exact inputs/params: '+str(e)[:200]);continue
            graph=new;z['request']=request;z['state']='METADATA_DECLARATION_ONLY';proposed.append(dict(role=role,scene=local,request=request,execution_authorized=False))
        scenes.append(dict(scene=local,turn_force_scope=turn,seat_force_scope=seat,roles=list(res.values())))
    need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d and m.source_ok(),'current manifest changed during role resolution')
    return dict(format=FORMAT,roster=pin(m,c.id),source_event=m.d['source']['event'],project_sha256=W.sha(W.canon(project)),manifest_revision=m.d['rev'],scenes=scenes,global_scene_source_work=global_source_work,project_scope_alignment=scope_alignment,proposed=proposed,project=graph,production_blocking=True,execution_authorized=False,
        authority='DECLARATIONS_ONLY_EXISTING_INPUT_WITNESSES_NO_LEASE_OR_WORKER_EXECUTION',
        holds=['new coordinator code closure must be registered and exact owner source scope refreshed before any later run','all actual worker/gate checks and independent review remain mandatory'])
