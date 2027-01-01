"""Manual independent observer capability / colored sequence review workbench.

The capability reviewer reviews actual already-enrolled tested metadata; this
path never enrolls, runs an observer or approves a missing capability. Sequence
review is tied to current ordinary private read scope and actual registered
observations/cels. Stored machine findings are not fresh machine witnesses.
The ordinary runner must replay all technical and independent review gates.
"""
import argparse,copy,json,sys
from contextlib import ExitStack
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
from manifest import Manifest,record_fingerprint,dependency_refs
from studio import media_authority as MA,signer as SG,production_launch as LA
from finish import production_cels as PC,cel_independent_observer as IO,cel_review_identity as RI
from motion import worker as W
import run as RUN,lineage as LN,gateset as GS,policy as PL
RULES='cel-independent-review-work-order-1'

def need(ok,msg):
    if not ok:raise ValueError(msg)

def exact_scope(m,project_path,project_sha,i):
    p,raw=LA.pinned(project_path,project_sha);P,_,_=RUN.load(p,m.root,expected_project_sha=project_sha);need(P['name']==m.project,'foreign exact project')
    a=m.d['artifacts'].get(i);need(a and a['kind'] in (IO.CAP,IO.SEQ),'only exact current capability or sequence review artifact');a=RI.current(m,i,a['kind'])
    if a['kind']==IO.SEQ:
        rows=[s for s in P['stages'] if any(o['id']==i for o in s.get('makes',[]))];need(len(rows)==1,'exact original sequence producer required');s=rows[0];need(RUN.coordinator_mode(s)==IO.SEQ and not s.get('diagnostic') and s['makes']==[IO.declaration(IO.SEQ,i)],'wrong exact ordinary sequence stage declaration');return p,raw,P,s,a
    return p,raw,P,None,a

def request(m,project_path,project_sha,i):
    p,raw,P,s,a=exact_scope(m,project_path,project_sha,i);mode=a['kind'];cap=mode==IO.CAP
    if not cap:MA.active(mode);MA.require(m,P,mode,s['makes'][0])
    owner=RI.source_owner(m);_,_,_,expected,loose=LN.required(p,m.root);e=expected[i]
    need(e['kind']==mode,'foreign current registered scope')
    if cap:
        need(e['file'] is not None and e.get('asset') and m.file(i).resolve()==e['file'].resolve() and e['asset']['sha256']==a['sha256'] and not dependency_refs(a),'exact authorized immutable capability source root required')
        hits=[x for x in P['stages'] if x['id']==e['stage']];need(len(hits)==1 and hits[0].get('kind')==mode and 'files' in hits[0],'capability must be exact supplied independent metadata')
        s=hits[0]
    else:
        need(e['st']==s and not any(z[0]==s['id'] for z in loose) and {r['id'] for r in a['parents']}==e['inputs'] and {r['id'] for r in a.get('guard_parents',[])}==e.get('guards',set()),'current sequence selected/guard ordinary lineage differs')
        need(LN.proven(m,i,s) and a['note'].endswith('key '+LN.key_of(s,a)),'current immutable original sequence publication receipt absent or stale')
    A=m.d['artifacts'];ids={i}|m._all_upstream(i)
    for k in ids:
        b=A[k];need(not b['draft'] and record_fingerprint(b)==b['fp'],'stale/draft review ancestor')
        for r in dependency_refs(b):need(all(r[x]==A[r['id']][x] for x in ('id','version','fp','sha256')),'stale exact current review ancestor')
    d=RI.metadata(m,a)
    machine,version,rule,gate,human=(('cel-observer-capability',IO.CAP_RULE,'CCO-03',IO.REVIEW,IO.REVIEW_RULE) if cap else ('cel-sequence-observation',IO.SEQ_RULE,'CCO-05',IO.SEQ_REVIEW,IO.SEQ_REVIEW_RULE))
    need(PL.POLICY['gates'][mode].get(machine)==version and (PL.POLICY['gates'][mode].get(gate)==human if cap else gate not in PL.POLICY['gates'][mode]) and PL.POLICY['human'][gate]=='reviewer','current exact conditional review policy is absent')
    v=m.verdict(i,machine,version);route=GS.routed(mode,machine)
    need(v and route and route[0] is GS.cel_independent_observer_gate and v['verdict'] in (('PASS',) if cap else ('PASS','NEEDS REVIEW')) and v['tool']==machine+'@'+GS.ident(route[1]) and v['sha256']==a['sha256'] and all(r['verdict']=='PASS' or (not cap and r['rule']=='CCO-06' and r['verdict']=='NEEDS REVIEW' and r['evidence']['kind']=='declared') for r in v['evidence']) and any(r['rule']==rule and r.get('evidence',{}).get('kind')=='measured' and all(r['evidence'].get(k)==a[vk] for k,vk in [('artifact','id'),('sha256','sha256'),('version','version'),('fingerprint','fp')]) for r in v['evidence']),'current exact recorded machine qualification evidence absent or held; reviewer cannot supply it')
    if not cap:need(len([r for r in v['evidence'] if r['rule']=='CCO-06'])==1,'exact current conditional sequence review gate row missing')
    if cap:
        entry=IO.capability(d);units=IO.capability_review_units(d,entry);owners=[owner]
    else:
        deps=[r['id'] for r in dependency_refs(a)];need(not m.problems(deps,PL.POLICY),'current upstream independently approved cel/observation scope remains held')
        rec={k:(m.file(k),A[k]) for k in ids-{i}}
        for z in rec.values():
            if z[1]['kind'] in (PC.JOB_KIND,IO.OBS):RI.metadata(m,z[1]) # validate exact current JSON before numeric metadata replay
        need(IO.sequence_content(m,rec,PC.selected(a))==d,'stored sequence differs from exact current colored observations and job/native clock roster')
        need(d['comparison']['complete'] and not d['comparison']['faults'],'missing determinate sequence review groups')
        units=d['review_scope']
        if units:owners=RI.owners(m,a,job_set=d['job_set'])
        else:
            bs=IO.all_blank(d);need(v['verdict']=='PASS' and any(q['rule']=='CCO-06' and q['verdict']=='PASS' and q['evidence']['kind']=='measured' and q['units']==[b['job'] for b in bs] for q in v['evidence']),'no recorded independently witnessed all-blank zero RGBA sequence coverage');owners=[]
    need(len({u['unit'] for u in units})==len(units),'exact review work units required')
    if not cap and not units:status='NOT_OWED_TRANSPARENT_SEQUENCE_RUNNER_REPLAY_REQUIRED'
    elif m.verdict(i,gate,human):
        try:
            if cap:IO.cap_scope(m,{i:(m.file(i),a)},i)
            else:IO.sequence_review(m,a,d)
        except (Exception,SystemExit):status='CURRENT_INDEPENDENT_REVIEW_OWED'
        else:status='CURRENT_SIGNED_REVIEW_RECORDED_RUNNER_REPLAY_REQUIRED'
    else:status='CURRENT_INDEPENDENT_REVIEW_OWED'
    out=dict(format=RULES,status=status,project=m.project,scope_id=m.d['scope_id'],project_sha256=project_sha,source_event=m.d['source']['event'],source_scope_sha256=PC.digest(m.d['source']['scope']),artifact=PC.pin(a),stage=s['id'],stage_sha256=PC.digest(s),closure_sha256=PC.closure_digest(m,i),machine_verdict_sha256=PC.digest(v),gate=gate,rule_version=human,reviewer_role='reviewer',owner_principals=sorted({n for n,k in owners}),units=units,signature_required=status=='CURRENT_INDEPENDENT_REVIEW_OWED',authority='UNSIGNED_MANUAL_REVIEW_REQUEST_ONLY_CURRENT_RUNNER_REPLAY_REQUIRED',media_generated=False,release_authorized=False)
    need(Manifest(m.path,m.project,trust=m.trust).d==m.d and p.read_bytes()==raw,'source/project changed during review request');return out

def submit(m,project_path,project_sha,i,expected,observations,reviewer):
    need(isinstance(reviewer,SG.Signer),'explicit existing enrolled reviewer signer required')
    req=request(m,project_path,project_sha,i);need(req==expected and req['signature_required'],'stale/foreign or non-owed exact independent reviewer work order')
    _,raw,P,s,a=exact_scope(m,project_path,project_sha,i);d=RI.metadata(m,a);cap=a['kind']==IO.CAP
    if cap:
        owners=[RI.source_owner(m)];entry=IO.capability(d);e=IO.capability_review_evidence(d,entry,observations)
    else:
        MA.active(IO.SEQ);MA.require(m,P,IO.SEQ,s['makes'][0]);owners=RI.owners(m,a,job_set=d['job_set']);e=IO.sequence_review_evidence(d,observations)
    RI.distinct(m,dict(by=reviewer.principal,key_id=reviewer.id),owners)
    snap=copy.deepcopy(m.d)
    with m._tx():
        need(m.d==snap and Path(project_path).read_bytes()==raw,'current project or manifest changed before signing')
        m._record(i,req['gate'],'PASS',e,req['rule_version'],'manual-independent-cel-observer-review',reviewer)
        v=m.verdict(i,req['gate'],req['rule_version']);need(not m._signed(v,'reviewer',action='verdict',i=i,gate=req['gate'],rule_version=req['rule_version'],finding='',decision='PASS',evidence=e),'actual signed reviewer verdict refused')
    return dict(format=RULES,status='SIGNED_HUMAN_REVIEW_RECORDED_RUNNER_REPLAY_REQUIRED',artifact=PC.pin(a),gate=req['gate'],review_event=v['event'],review_sha256=PC.digest(v),machine_gate_approved_by_this_command=False,media_generated=False,release_authorized=False)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    for action in ('request','submit'):
        q=s.add_parser(action)
        for k in ('project','project-sha256','manifest','manifest-sha256','artifact'):q.add_argument('--'+k,required=True)
        for k in ('media-authorization','media-authorization-sha256','tools','tools-sha256'):q.add_argument('--'+k)
        if action=='submit':
            for k in ('request','request-sha256','observations','observations-sha256','reviewer-principal','reviewer-key'):q.add_argument('--'+k,required=True)
    n=p.parse_args(argv)
    try:
        project,raw=LA.pinned(n.project,n.project_sha256);mp,mraw=LA.pinned(n.manifest,n.manifest_sha256);P,_,out=RUN.load(project,mp.parent,expected_project_sha=n.project_sha256);need(mp==Path(out)/'manifest.json','current ordinary output manifest required');m=Manifest(mp,P['name'],trust=SG.PINNED);need(mp.read_bytes()==mraw,'manifest pin changed')
        _,_,_,st,a=exact_scope(m,project,n.project_sha256,n.artifact)
        with ExitStack() as stack:
            if a['kind']==IO.SEQ:
                need(n.media_authorization and n.media_authorization_sha256,'exact signed current private sequence stage scope required');doc=W.exact_json(LA.pinned(n.media_authorization,n.media_authorization_sha256,project.parent)[1],'signed owner media authorization');need((n.tools is None)==(n.tools_sha256 is None),'exact optional tool pins')
                tools=W.exact_json(LA.pinned(n.tools,n.tools_sha256,project.parent)[1],'media tool pins') if n.tools else None
                stack.enter_context(MA.scope(doc,raw,tools,RUN.coordinator_mode,RUN.MEDIA_MODES,project));stack.enter_context(MA.stage_scope(m,P,IO.SEQ,st['makes'][0]))
            else:need(not any((n.media_authorization,n.media_authorization_sha256,n.tools,n.tools_sha256)),'capability metadata review does not invoke media authorization')
            if n.action=='request':z=request(m,project,n.project_sha256,n.artifact)
            else:
                req=W.exact_json(LA.pinned(n.request,n.request_sha256)[1],'exact review work order');obs=W.exact_json(LA.pinned(n.observations,n.observations_sha256)[1],'actual independent reviewer observations');z=submit(m,project,n.project_sha256,n.artifact,req,obs,SG.Signer(n.reviewer_key,n.reviewer_principal))
        print(json.dumps(z,indent=1));return 0
    except (Exception,SystemExit) as e:print(json.dumps(dict(status='BLOCKED',reason=str(e)[:350],release_authorized=False)),file=sys.stderr);return 3
if __name__=='__main__':raise SystemExit(main())
