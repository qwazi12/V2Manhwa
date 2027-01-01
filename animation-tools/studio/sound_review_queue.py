"""Read-only late sound decision scope for existing Manager jobs.

No signature, source creation, evidence approval, asset lookup or claim.
Use only the immutable exact declared selected roster (never guard/ancestry
as source-role substitutes). Actual signed evidence is rederived by current
sound review and local mix contracts before metadata job readiness.
"""
from finish import sound_review_handoff as H,reviewed_sound as RS,local_sfx_mix as L,sound_assets as A,sound_master as SM
from narration import source_review as SR
from studio.manifest import Manifest
import signer as SG
KINDS={RS.KIND,L.KIND};RULES='sound-review-queue-1'

def kind(row):
    q=list(row['output_kinds'].values());return q[0] if len(q)==1 and q[0] in KINDS else None

def need(ok,msg):
    if not ok:raise ValueError(msg)

def inspect(m,row,stage,procurement_rows=()):
    """Return distinct missing owner/reviewer/source review tasks and exact
    authoritative review digest only when real signed current replay passes.
    Never returns an affirmative human statement or signing payload.
    """
    k=kind(row)
    if not k:return None
    ids=row.get('selected_inputs');out=dict(format=RULES,stage=stage,kind=k,ready=False,tasks=[],holds=[],decision_sha256=None,authority='REVIEW_REQUEST_ONLY_NO_SIGNATURE_OR_EXECUTION')
    def hold(reason):out['holds'].append(str(reason)[:350]);return out
    if not ids:return hold('exact immutable selected input roster absent; replan legacy queue')
    try:
        live=Manifest(m.path,project=m.project,trust=m.trust);need(live.d==m.d,'manifest changed before sound decision planning')
        A0=live.d['artifacts'];need(all(i in A0 for i in ids) and len(ids)==len(set(ids)),'missing/duplicated exact selected source roles');ids=[i for i in ids if A0[i]['kind']!='code'];SM.security_closure(live,ids)
        out['inputs']={i:SR.pin(live,i) for i in ids};out['source_scope_sha256']=SG.digest(live.d['source'].get('scope'));out['source_event']=live.d['source'].get('event')
        if not live.source_ok():return hold('current exact owner source permission missing; source scope must be authorized before sound decisions')
        def task(i,gate,rule,role,reason,actionable=True,extra=None):
            t=dict(artifact=SR.pin(live,i),gate=gate,rule_version=rule,role=role,stage=stage,source_scope_sha256=out['source_scope_sha256'],source_event=out['source_event'],selected_inputs=out['inputs'],reason=reason,actionable=actionable)
            if extra:t.update(extra)
            out['tasks'].append(t)
        if k==RS.KIND:
            sel,req,rev=RS.picks(live,ids)
            if req is not None or rev is not None:return hold('legacy file-review workflow outside canonical late decision queue; use exact independent original review route')
            p=[i for i in sel if A0[i]['kind']=='sound-plan'];need(len(p)==1,'missing exact selected sound-plan carrier');p=p[0]
            def source_tasks(assets):
                for asset in assets:
                    i=asset['blob']['id'];need(i in sel and A0[i]['kind']=='local-sfx-source','foreign asset in assignment request')
                    try:A.verify_source_reviews(live,asset)
                    except (ValueError,KeyError,TypeError,OSError) as source_error:
                        count=len(out['tasks'])
                        for typ,g,rv,role in [('rights','source-rights',A.SOURCE_RIGHTS,'owner'),('listening','source-listening',A.SOURCE_LISTEN,'reviewer')]:
                            try:
                                expected=A.source_review_row(live,i,asset,typ);_source_signed(live,i,g,rv,role,expected)
                            except (ValueError,KeyError,TypeError,OSError) as e:
                                try:A.source_review_row(live,i,asset,typ);can=True
                                except (ValueError,KeyError,TypeError,OSError):can=False
                                task(i,g,rv,role,'exact local source '+typ+' missing/stale: '+str(e)[:160],can,dict(asset_id=asset['id'],asset_source=asset['blob'],rights_source=asset['rights'],source_sample_scope=[0,asset['duration_samples']]))
                        if len(out['tasks'])==count:out['holds'].append('exact source structural/paired-review proof remains unresolved: '+str(source_error)[:160])
            v=live.verdict(p,H.ASSIGN,H.RULES)
            if v is None:
                # Before owner selection, use only an exact declared matching
                # procurement inventory scope; its output is NOT authority.
                from finish import sound_procurement as P
                candidates=[];wanted={i for i in sel if A0[i]['kind']=='local-sfx-source'}
                for rr in procurement_rows:
                    pp=rr.get('selected_inputs') or []
                    if not pp or not all(i in A0 for i in pp):continue
                    try:dp=P.build(live,pp)
                    except (ValueError,KeyError,TypeError,OSError):continue
                    if not set(dp['native_ids'])<=set(sel):continue
                    assets=[z for z in dp['catalog'] if z['blob']['id'] in wanted and {z['blob']['id'],z['rights']['id'],z['rights_record']['proof']['id']}<=set(sel)]
                    if {z['blob']['id'] for z in assets}==wanted and set(dp['native_ids'])|{i for z in assets for i in (z['blob']['id'],z['rights']['id'],z['rights_record']['proof']['id'])}==set(sel):candidates.append(assets)
                if wanted:
                    if len(candidates)!=1:return hold('exact source asset declarations/rights and listening inventory unavailable or ambiguous; no actionable owner selection')
                    source_tasks([{k:z[k] for k in RS.ASSET_FIELDS} for z in candidates[0]])
                if not wanted:
                    from finish import sound_editorial as E
                    ed=E.selected(RS.entries(live,sel));rows=A.bind(ed,{},[]);blocked=[q['id'] for q in RS.obligations(ed,{},rows) if not q['allowed']]
                    if blocked:return hold('exact local assets/causal source evidence required before owner selection: '+', '.join(blocked[:12]))
                task(p,H.ASSIGN,H.RULES,'owner','select exact local nonmusical cue source and onset from procurement or original source work; no implied asset clearance',not out['tasks'] and not out['holds']);return out
            # Existing owner request supplies exact asset metadata; no
            # authority until the independent source reviews and full replay.
            need(v['verdict']=='PASS' and len(v['evidence'])==1,'owner assignment signature incomplete')
            request=v['evidence'][0]['payload']['request'];A.exact(request,'format editorial_sha256 assets assignments','signed candidate request');source_tasks(request['assets'])
            if out['tasks'] or out['holds']:return out
            j,ed,cat,rows,payload=H.source_plan(live,sel,request);need(j==p,'foreign sound-plan carrier')
            try:H.signed(live,p,H.ASSIGN,'owner',H.assignment_row(payload))
            except (ValueError,KeyError,TypeError,OSError) as e:task(p,H.ASSIGN,H.RULES,'owner','exact owner assignment stale/invalid: '+str(e)[:120]);return out
            tasks=RS.obligations(ed,cat,rows);blocked=[q['id'] for q in tasks if not q['allowed']]
            if blocked:return hold('unresolved actual source/acoustic/voice obligations cannot be signed away: '+', '.join(blocked[:12]))
            try:d=RS.derive(live,sel)
            except (ValueError,KeyError,TypeError,OSError) as e:
                task(p,H.SEMANTIC,H.RULES,'reviewer','independently review exact signed owner assignment and complete native/source cue dispositions: '+str(e)[:100],True,dict(tasks_sha256=SG.digest(tasks),task_count=len(tasks)));return out
            out['decision_sha256']=SG.digest({'request':d['request'],'review':d['review'],'payload':d['review_payload_sha256'],'input':out['inputs'],'source':out['source_scope_sha256']})
        else:
            need(len(ids)==1 and A0[ids[0]]['kind']==RS.KIND,'canonical mix plan must select exact one reviewed binding, not review roots');bid=ids[0];d,ed,_=L.live_catalog(live,bid)
            need(d.get('review_mode')=='LATE_MANIFEST_SOUND_PLAN_DECISIONS','legacy binding outside canonical late sound queue')
            for typ,g,role in [('rights',H.RIGHTS,'owner'),('listening',H.LISTEN,'reviewer')]:
                try:H.signed(live,bid,g,role,H.local_row(live,bid,d,typ))
                except (ValueError,KeyError,TypeError,OSError) as e:task(bid,g,H.RULES,role,'current complete exact assignment '+typ+' independently required: '+str(e)[:100])
            if out['tasks']:return out
            P=L.derive(live,bid,{});out['decision_sha256']=SG.digest({'assignment':P['late_assignment_review'],'plan':P,'source':out['source_scope_sha256']})
        need(Manifest(live.path,project=live.project,trust=live.trust).d==live.d,'current sound review scope changed during replay');out['ready']=True;return out
    except (ValueError,KeyError,TypeError,OSError,AttributeError,SystemExit) as e:return hold(e)

def _source_signed(m,i,g,rv,role,expected):
    # Existing source review gate exact signature and reviewer separation;
    # verify a single role independently solely to explain missing work.
    from studio.art_terminal_verifier import read
    r=m.verdict(i,g,rv);need(r and r['verdict']=='PASS' and r['evidence']==[expected] and not m._signed(r,role,action='verdict',i=i,gate=g,rule_version=rv,finding='',decision='PASS',evidence=r['evidence']) and read(m.trust/'roles.json').get(r['by'])==role,'current independently signed source '+g+' absent')
    return True
