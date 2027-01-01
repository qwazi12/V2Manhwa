"""Issue a current optional production-cel picture review and submit a human decision.

No worker, artwork, codec, render, provider, enrollment or automatic approval.
The reviewer manually supplies observations of the exact authorized picture.
A stored machine finding is a request, never a fresh machine witness; the
ordinary runner must still replay actual pixels and all gates after signing.
"""
import argparse,copy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
from manifest import Manifest,record_fingerprint,dependency_refs
from studio import media_authority as MA,signer as SG,production_launch as LA
from finish import production_cels as PC,production_cel_delivery as CD,cel_picture_observation as CO,cel_visual_review as CVR,cel_review_identity as RI
from motion import worker as W
import run as RUN,lineage as LN,gateset as GS
RULES='cel-picture-review-work-order-1'

def need(ok,msg):
    if not ok:raise ValueError(msg)

def exact_scope(m,project_path,project_sha,i):
    # Determine the immutable producer from the current verified project, but
    # never hash the candidate or lineage receipt before the signed scope.
    p,raw=LA.pinned(project_path,project_sha);P,_,_=RUN.load(p,m.root,expected_project_sha=project_sha)
    need(P['name']==m.project,'foreign current project');a=RI.current(m,i,PC.CEL_KIND)
    hits=[s for s in P['stages'] if any(o['id']==i for o in s.get('makes',[]))];need(len(hits)==1,'exact original production cel producer required');s=hits[0];mode=RUN.coordinator_mode(s)
    need(mode in (CD.PAINT,CD.TRANSPARENT) and not s.get('diagnostic') and len(s['makes'])==1,'exact production paint or transparent coordinator required')
    o=s['makes'][0];need(Path(a['path']).name==o['path'] and all(a.get(k)==o.get(k) for k in ('id','kind','draws','shot','frames')),'registered production cel does not match its exact declaration')
    return p,raw,P,s,mode,a

def scope_rows(m,a,j,v):
    rows=v['evidence'];need(v['verdict']!='FAIL' and not any(r['verdict']=='FAIL' for r in rows),'measured visual faults require retake, not reviewer approval')
    need(rows and all(r.get('evidence',{}).get(k)==a[vk] for r in rows for k,vk in [('artifact','id'),('sha256','sha256'),('version','version'),('fingerprint','fp')]),'stored visual finding has foreign exact registered artifact scope')
    need(any(r['rule']=='CELV-01' and r['verdict']=='PASS' and r.get('unit_id')==j['id'] for r in rows),'actual stored CELV-01 technical scope absent')
    if j['disposition']=='TRANSPARENT_ONLY':
        need(j['state'] in ('absent','out') and v['verdict']=='PASS' and any(r['rule']=='CELV-02' and r['verdict']=='PASS' and r.get('unit_id')==j['id']+'/transparent' for r in rows),'blank candidate has no exact measured transparent result')
        return 'NOT_OWED_TRANSPARENT',[]
    need(j['disposition']=='PAINT_CANDIDATE','unknown current cel disposition')
    if v['verdict']=='PASS':return 'CURRENT_RECORDED_GATE_PASS_REPLAY_REQUIRED',[]
    src=[r for r in rows if r['rule']=='CELV-02'];need(src and all(r['verdict']=='NEEDS REVIEW' and r['evidence']['kind']=='proxy' and isinstance(r.get('visual_scope'),dict) for r in src),'exact pending picture review scope missing')
    measure=src[0]['visual_scope']['decoded'];wanted=CVR.unit_scope(j,a,measure)
    by={r['unit_id']:r for r in src};need(len(by)==len(src)==len(wanted) and set(by)=={q['unit'] for q in wanted},'missing or foreign exact visual review unit')
    for q in wanted:
        r=by[q['unit']];need(r['visual_scope_sha256']==q['scope_sha256'] and r['visual_scope']==q['exact'],'stored review descriptor differs from current registered job and candidate')
    for r in rows:
        if r['verdict']!='NEEDS REVIEW':continue
        if r['rule']=='CELV-02':continue
        if r['rule']=='CELV-07':need(r['evidence']['kind']=='declared','wrong missing independent review indicator');continue
        need(r['rule']=='CELV-04' and r['evidence']['kind']=='proxy','non-reviewable missing technical proof; no signing request')
        d=r['visual_scope'];need(r['visual_scope_sha256']==PC.digest(d) and d['actual_decoded']==measure['decoded_bgra_sha256'] and d['finding']['verdict']=='NEEDS REVIEW' and r['unit_id']==j['id']+'/'+d['finding']['rule'],'foreign exact quantitative review unit')
    pending=CO.roster(rows);need(pending,'no exact actual picture review scope')
    return 'INDEPENDENT_PICTURE_REVIEW_OWED',[{'unit':r['unit_id'],'scope_sha256':r['visual_scope_sha256'],'detail':r['visual_scope'],'question':r['observed']} for r in rows if r['verdict']=='NEEDS REVIEW' and r['evidence']['kind']=='proxy']

def request(m,project_path,project_sha,i):
    p,raw,P,s,mode,a=exact_scope(m,project_path,project_sha,i)
    # For future actual operation, this reads private existing output hashes,
    # not pixels. The public CLI always establishes the signed token first.
    MA.active(mode);MA.require(m,P,mode,s['makes'][0]);need(m.source_ok(),'current exact signed source permission required')
    _,_,_,expected,loose=LN.required(p,m.root);e=expected[i];need(e['st']==s and not any(z[0]==s['id'] for z in loose),'original ordinary stage has unresolved hidden inputs')
    need({r['id'] for r in a['parents']}==e['inputs'] and {r['id'] for r in a.get('guard_parents',[])}==e.get('guards',set()),'current selected/guard lineage differs from actual ordinary stage declaration')
    need(LN.proven(m,i,s) and a['note'].endswith('key '+LN.key_of(s,a)),'current immutable ordinary publication receipt absent or stale')
    # Metadata-only dependency roster with exact fingerprints and current pins.
    A=m.d['artifacts'];ids={i}|m._all_upstream(i)
    for k in ids:
        b=A[k];need(not b['draft'] and record_fingerprint(b)==b['fp'],'stale/draft source review ancestor')
        for r in dependency_refs(b):need(all(r[x]==A[r['id']][x] for x in ('id','version','fp','sha256')),'stale review ancestor reference')
    js=RI.only(m,a,PC.JOB_KIND);D=RI.metadata(m,js);j=CD.exact_job(a,D)
    need(s['makes'][0]==CD.declaration(mode,i,j) and (j['disposition']=='TRANSPARENT_ONLY')==(mode==CD.TRANSPARENT),'source job/paint or transparent declaration mismatch')
    # For real painted jobs the distinct signed dispatch/design/source owner
    # metadata is already present. Blank jobs have no owed picture review.
    owners=RI.owners(m,a,job=j) if mode==CD.PAINT else []
    v=m.verdict(i,'visual-art',PC.RULES);r=GS.routed(PC.CEL_KIND,'visual-art');need(v and r and r[0] is PC.candidate_gate and v['tool']=='visual-art@'+GS.ident(r[1]) and v['sha256']==a['sha256'],'current stored ordinary visual gate witness absent or different checker')
    status,units=scope_rows(m,a,j,v)
    out=dict(format=RULES,project=m.project,scope_id=m.d['scope_id'],project_sha256=project_sha,source_event=m.d['source']['event'],source_scope_sha256=PC.digest(m.d['source']['scope']),artifact=PC.pin(a),stage=s['id'],stage_sha256=PC.digest(s),job_set=PC.pin(js),job=j,closure_sha256=PC.closure_digest(m,i),visual_gate_sha256=PC.digest(v),gate=CO.GATE,rule_version=CO.RULES,reviewer_role='reviewer',owner_principals=[x[0] for x in owners],status=status,units=units,signature_required=status=='INDEPENDENT_PICTURE_REVIEW_OWED',authority='UNSIGNED_REVIEW_REQUEST_ONLY_REQUIRES_ACTUAL_INDEPENDENT_OBSERVATION_AND_RUNNER_REPLAY',media_generated=False,release_authorized=False)
    need(Manifest(m.path,m.project,trust=m.trust).d==m.d and p.read_bytes()==raw,'manifest/project changed during review request');return out

def submit(m,project_path,project_sha,i,expected,observations,reviewer):
    """Manual explicitly supplied reviewer decision; never create a key or
    make up observation. Replayed under exact current signed media scope.
    No worker is executed and no visual gate is marked PASS by this command.
    """
    need(isinstance(reviewer,SG.Signer),'manual existing enrolled reviewer signer required')
    req=request(m,project_path,project_sha,i);need(req==expected and req['signature_required'],'stale/foreign or non-owed independent picture review request')
    a=m.d['artifacts'][i];RI.distinct(m,dict(by=reviewer.principal,key_id=reviewer.id),RI.owners(m,a,job=req['job']))
    rows=m.verdict(i,'visual-art',PC.RULES)['evidence'];e=CO.evidence(rows,observations)
    # Recheck current stage token and then lock the current metadata snapshot
    # before recording the exact optional human verdict. m._record additionally
    # hashes the already authorized candidate bytes, never decodes them.
    _,raw,P,s,mode,_=exact_scope(m,project_path,project_sha,i);MA.active(mode);MA.require(m,P,mode,s['makes'][0]);snap=copy.deepcopy(m.d)
    with m._tx():
        need(m.d==snap and Path(project_path).read_bytes()==raw,'project or manifest changed before reviewer signature')
        m._record(i,CO.GATE,'PASS',e,CO.RULES,'manual-independent-cel-review',reviewer)
        v=m.verdict(i,CO.GATE,CO.RULES);need(not m._signed(v,'reviewer',action='verdict',i=i,gate=CO.GATE,rule_version=CO.RULES,finding='',decision='PASS',evidence=e),'actual signed reviewer verdict refused')
    return dict(format=RULES,status='SIGNED_HUMAN_REVIEW_RECORDED_RUNNER_REPLAY_REQUIRED',artifact=PC.pin(a),review_event=v['event'],review_sha256=PC.digest(v),machine_visual_gate_approved=False,media_generated=False,release_authorized=False)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    for action in ('request','submit'):
        q=s.add_parser(action)
        for k in ('project','project-sha256','manifest','manifest-sha256','artifact','media-authorization','media-authorization-sha256'):q.add_argument('--'+k,required=True)
        q.add_argument('--tools');q.add_argument('--tools-sha256')
        if action=='submit':
            for k in ('request','request-sha256','observations','observations-sha256','reviewer-principal','reviewer-key'):q.add_argument('--'+k,required=True)
    n=p.parse_args(argv)
    try:
        project,raw=LA.pinned(n.project,n.project_sha256);mp,mraw=LA.pinned(n.manifest,n.manifest_sha256);P,_,out=RUN.load(project,mp.parent,expected_project_sha=n.project_sha256);need(mp==Path(out)/'manifest.json','current ordinary output manifest required')
        m=Manifest(mp,P['name'],trust=SG.PINNED);need(mp.read_bytes()==mraw,'manifest pin changed')
        auth=W.exact_json(LA.pinned(n.media_authorization,n.media_authorization_sha256,project.parent)[1],'owner media authorization');need((n.tools is None)==(n.tools_sha256 is None),'exact optional tool pins')
        tools=W.exact_json(LA.pinned(n.tools,n.tools_sha256,project.parent)[1],'media tool pins') if n.tools else None
        _,_,_,st,mode,_=exact_scope(m,project,n.project_sha256,n.artifact)
        with MA.scope(auth,raw,tools,RUN.coordinator_mode,RUN.MEDIA_MODES,project),MA.stage_scope(m,P,mode,st['makes'][0]):
            if n.action=='request':z=request(m,project,n.project_sha256,n.artifact)
            else:
                req=W.exact_json(LA.pinned(n.request,n.request_sha256)[1],'exact review work order');obs=W.exact_json(LA.pinned(n.observations,n.observations_sha256)[1],'actual manual independent observations');reviewer=SG.Signer(n.reviewer_key,n.reviewer_principal);z=submit(m,project,n.project_sha256,n.artifact,req,obs,reviewer)
        print(json.dumps(z,indent=1));return 0
    except (Exception,SystemExit) as e:print(json.dumps(dict(status='BLOCKED',reason=str(e)[:350],release_authorized=False)),file=sys.stderr);return 3
if __name__=='__main__':raise SystemExit(main())
