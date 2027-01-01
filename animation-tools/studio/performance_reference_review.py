"""Manual supplemental reference decisions; never invokes art or observes pixels."""
import argparse,copy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
from manifest import Manifest
from studio import production_launch as LA,media_authority as MA,signer as SG
from studio import design_independent_review_work_order as Q
from studio.art_terminal_verifier import signed
from assets import performance_reference_assets as A,generated_design_observation as GO,design_dispatch as DD,design_returns as DR,design_adoption as DA,design_review_identity as DI
from finish import production_cels as PC,cel_review_identity as RI
from motion import worker as W
import run as RUN,lineage as LN,gateset as GS,policy as PL
RULES='performance-reference-manual-review-1'
PHASES={'intent':A.REQUEST,'intake':A.OBS,'raw-review':A.OBS,'owner':A.OBS}
need=Q.need

def target(m,path,sha,i,phase):
    need(phase in PHASES,'unknown explicit supplemental review phase')
    p,raw=LA.pinned(path,sha);P,_,out=RUN.load(p,m.root,expected_project_sha=sha)
    need(P['name']==m.project and Path(out)==m.root,'foreign project')
    rows=[s for s in P['stages'] if any(o['id']==i for o in s.get('makes',[]))]
    need(len(rows)==1,'exact current/future supplemental review declaration required')
    st=rows[0];mode=PHASES[phase];o=st['makes'][0]
    need(RUN.coordinator_mode(st)==mode and not st.get('diagnostic') and st['makes']==[A.declaration(mode,i,o.get('job'))],'wrong review stage declaration')
    MA.active(mode);MA.require(m,P,mode,o);RI.source_owner(m)
    _,_,_,required,loose=LN.required(p,m.root);e=required[i]
    need(e['st']==st and not any(z[0]==st['id'] for z in loose),'foreign current producer scope')
    # Prior to receipt replay (which may hash privately returned bytes), the
    # raw/owner phases must have the current complete signed intake. This
    # precheck reads registered JSON metadata only, not any candidate image.
    if phase in ('raw-review','owner'):
        ar=m.d['artifacts'];ids=[j for j in e['inputs'] if ar.get(j,{}).get('kind')!='code']
        need(A.roles(A.OBS,(ar[j]['kind'] for j in ids)),'wrong exact raw review selected roles')
        ji,ci=[next(j for j in ids if ar[j]['kind']==k) for k in (DD.JOB_KIND,DR.PACK_KIND)]
        J=RI.metadata(m,RI.current(m,ji,DD.JOB_KIND));C=RI.metadata(m,RI.current(m,ci,DR.PACK_KIND))
        iv=signed(m,ar[ci],GO.GATE,GO.RULES,'reviewer')
        need(iv['evidence']==A.intake_evidence(J,C,PC.pin(ar[ji]),PC.pin(ar[ci])),'complete current candidate pack intake required before private source reads')
        shids={j['component']['appearance']['sheet']['id'] for j in J['jobs']}
        r={j:(m.file(j),ar[j]) for j in {ji,*shids}}
        reviewer(m,iv,r,ji,J)
    rec,s,g=Q.current_scope(m,required,e)
    need(not A.selected(rec,g) and A.roles(mode,(rec[j][1]['kind'] for j in A.selected(rec,s))),'wrong current selected roles')
    return p,raw,P,st,o,rec,s,g

def current_target(m,i,kind,st,s,g,rec,gate,rule):
    a=RI.current(m,i,kind)
    need(set(PC.selected(a))==set(s) and set(PC.guarded(a))==set(g) and LN.proven(m,i,st),'stale current review target')
    v=Q.machine(m,a,gate,A.RULES,rule,A.gate)
    rec[i]=(m.file(i),a)
    return a,v

def reviewer(m,who,rec,ji,J):
    for item in J['jobs']:
        sp=item['component']['appearance']['sheet']
        sh=A.exact_ancestor(m,rec,ji,sp,'character-sheet','character-sheet')
        DI.independent_generated(m,who,rec,[ji,sh],ji,sheet_id=sh)

def request(m,path,sha,i,phase):
    p,raw,P,st,o,rec,s,g=target(m,path,sha,i,phase)
    data=A.selected(rec,s);detail={};technical=[];role='owner' if phase in ('intent','owner') else 'reviewer'
    if phase=='intent':
        a,v=current_target(m,i,A.REQUEST,st,s,g,rec,'reference-request','PRA-01');technical.append(v)
        need(not m.problems(s+g,PL.POLICY),'source request prerequisites held')
        d=RI.metadata(m,a);need(d['source_event']==m.d['source']['event'],'stale source appearance')
        gate,rule=A.INTENT_GATE,A.INTENT_RULE
        detail=dict(request=d,requirements={'appearance_ids':'explicit nonempty sorted exact new appearance IDs','canvas':'two integers 64–4096','note':'specific acceptance note'})
    else:
        ji,ci,ri=[A.exact_role(rec,data,k) for k in (DD.JOB_KIND,DR.PACK_KIND,DD.RAW_KIND)]
        J,C=RI.metadata(m,rec[ji][1]),RI.metadata(m,rec[ci][1]);j=DR.job_for(J,o['job'])
        hits=[x for x in C['items'] if x['job']==j['id']]
        need(len(hits)==1 and hits[0]['raw']==A.pin(rec,ri) and hits[0]['role']==j['role'] and rec[ri][1]['draws']==DR.draws(j) and ji in m._upstream(ci) and ri in m._upstream(ci),'foreign exact candidate/raw/job')
        # Check current immutable machine witness and source lineage; only the
        # precisely owed candidate-pack intake is excluded from prerequisites.
        for k,gg in ((ji,DD.GATE),(ci,'design-candidate-pack'),(ri,'raw-provenance')):
            need(DA.approved_live(m,k,gg),'current candidate technical witness missing')
            technical.append(m.verdict(k,gg,PL.POLICY['gates'][rec[k][1]['kind']][gg]))
        intake=A.intake_evidence(J,C,A.pin(rec,ji),A.pin(rec,ci))
        deps=sorted((set(s+g)-{ci})|{r['id'] for r in rec[ci][1]['parents']+rec[ci][1].get('guard_parents',[])})
        need(not m.problems(deps,PL.POLICY),'candidate source prerequisites held')
        detail=dict(job=j,measurement=hits[0]['measurement'],raw=A.pin(rec,ri),candidate_pack=A.pin(rec,ci),job_set=A.pin(rec,ji),intake=intake)
        if phase=='intake':
            a=rec[ci][1];gate,rule=GO.GATE,GO.RULES
            detail['requirements']={'reviewed_complete_roster':intake,'note':'explicit independent intake review only'}
        else:
            iv=signed(m,rec[ci][1],GO.GATE,GO.RULES,'reviewer')
            need(iv['evidence']==intake,'missing exact complete independent candidate intake')
            reviewer(m,iv,rec,ji,J);technical.append(iv)
            if phase=='raw-review':
                a=rec[ri][1];gate,rule=A.RAW_REVIEW,A.RAW_RULE
                detail['requirements']={'packet_fields':['job','appearance_sha256','raw','decoded_pixel_sha256','source_roles','source_material','identity_observed','role_observed','palette_observed','landmarks','mouth_plane'],'observations':'actual independent measurements only; geometry remains subject to ordinary pixel gate'}
            else:
                a,v=current_target(m,i,A.OBS,st,s,g,rec,'reference-observation','PRA-02');technical.append(v)
                obs=RI.metadata(m,a)
                need(obs['job']==j['id'] and obs['raw']==A.pin(rec,ri) and obs['candidate_pack']==A.pin(rec,ci) and obs['job_set']==A.pin(rec,ji),'foreign observation')
                technical.append(A.verify_review_current(m,rec,obs))
                gate,rule=A.OWNER_GATE,A.OWNER_RULE;detail['observation']=obs
                detail['requirements']={'note':'explicit owner acceptance of exact observed reference only'}
    need(PL.POLICY['human'].get(gate)==role,'current independent review policy changed')
    need(p.read_bytes()==raw and m.source_ok() and Manifest(m.path,m.project,trust=m.trust).d==m.d,'current project/source/manifest changed')
    return dict(format=RULES,authority='UNSIGNED_MANUAL_REFERENCE_DECISION_ONLY',phase=phase,project=m.project,project_sha256=sha,stage_sha256=SG.digest(st),future_or_current=i,artifact=PC.pin(a),gate=gate,rule_version=rule,role=role,source_event=m.d['source']['event'],source_scope_sha256=SG.digest(m.source_scope()),selected=[A.pin(rec,k) for k in s],guards=[A.pin(rec,k) for k in g],technical_sha256=SG.digest(technical),detail=detail,provider_invoked=False,art_approved=False,release_authorized=False)

def evidence(req,submission):
    phase=req['phase'];d=req['detail']
    need(type(submission) is dict,'actual explicit submission required')
    if phase=='intent':
        need(set(submission)=={'appearance_ids','canvas','note'} and isinstance(submission['note'],str) and len(submission['note'].strip())>=8,'exact scope/canvas/acceptance note required')
        packet=A.request_packet(d['request'],req['artifact'],submission['appearance_ids'],submission['canvas'])
        return [dict(rule=req['gate'],verdict='PASS',observed=submission['note'],packet=packet)]
    if phase=='raw-review':
        packet=A.review_shape(d['job'],d['raw'],d['measurement'],submission)
        return [dict(rule=req['gate'],verdict='PASS',observed='Independent reviewer supplied exact raw reference measurements; pixel validation still required',packet=packet)]
    need(set(submission)=={'note'} and isinstance(submission['note'],str) and len(submission['note'].strip())>=8,'specific explicit review note required')
    return d['intake'] if phase=='intake' else A.owner_evidence(d['observation'],req['artifact'])

def decision_for(req,submission):
    return dict(approved=True,request_sha256=SG.digest(req),submission_sha256=SG.digest(submission),artifact=req['artifact'],gate=req['gate'])

def submit(m,path,sha,i,phase,expected,submission,decision,signer):
    need(isinstance(signer,SG.Signer),'explicit existing enrolled signer required')
    req=request(m,path,sha,i,phase)
    need(req==expected and decision==decision_for(req,submission),'stale/foreign or missing exact independent decision')
    p,raw,P,st,o,rec,s,g=target(m,path,sha,i,phase)
    who=dict(by=signer.principal,key_id=signer.id)
    if req['role']=='owner':need((signer.principal,signer.id)==RI.source_owner(m),'exact current source owner required')
    else:
        ji=req['detail']['job_set']['id'];reviewer(m,who,rec,ji,RI.metadata(m,rec[ji][1]))
    ev=evidence(req,submission);a=m.d['artifacts'][req['artifact']['id']];snap=copy.deepcopy(m.d)
    with m._tx():
        need(m.d==snap and p.read_bytes()==raw and m.source_ok(),'current exact source/project changed before signature')
        m._record(a['id'],req['gate'],'PASS',ev,req['rule_version'],'manual-performance-reference-review',signer)
        v=signed(m,a,req['gate'],req['rule_version'],req['role'])
        need(v['evidence']==ev,'current exact signed review refused')
    return dict(format=RULES,status='SCOPED_MANUAL_DECISION_RECORDED_ORDINARY_GATE_REPLAY_REQUIRED',artifact=PC.pin(a),gate=req['gate'],event=v['event'],provider_invoked=False,art_approved=False,release_authorized=False)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    for act in ('request','decision-template','submit'):
        q=sub.add_parser(act);q.add_argument('--phase',choices=PHASES,required=True)
        for k in ('project','project-sha256','manifest','manifest-sha256','artifact','media-authorization','media-authorization-sha256'):q.add_argument('--'+k,required=True)
        q.add_argument('--tools');q.add_argument('--tools-sha256')
        if act!='request':
            for k in ('request','request-sha256','submission','submission-sha256'):q.add_argument('--'+k,required=True)
            if act=='submit':
                for k in ('decision','decision-sha256','signer-principal','signer-key'):q.add_argument('--'+k,required=True)
    n=p.parse_args(argv)
    try:
        pf,raw=LA.pinned(n.project,n.project_sha256);mp,mraw=LA.pinned(n.manifest,n.manifest_sha256);P,_,out=RUN.load(pf,mp.parent,expected_project_sha=n.project_sha256);need(mp==Path(out)/'manifest.json','ordinary manifest required')
        m=Manifest(mp,P['name'],trust=SG.PINNED);need(mp.read_bytes()==mraw,'manifest pin changed')
        doc=W.exact_json(LA.pinned(n.media_authorization,n.media_authorization_sha256,pf.parent)[1],'exact owner media scope');need((n.tools is None)==(n.tools_sha256 is None),'exact optional tool pin pair required')
        tools=W.exact_json(LA.pinned(n.tools,n.tools_sha256,pf.parent)[1],'current tools') if n.tools else None
        stages=[s for s in P['stages'] if any(o['id']==n.artifact for o in s.get('makes',[]))];need(len(stages)==1,'exact producer required');st=stages[0];mode=RUN.coordinator_mode(st);need(mode==PHASES[n.phase],'wrong exact review phase producer')
        with MA.scope(doc,raw,tools,RUN.coordinator_mode,RUN.MEDIA_MODES,pf),MA.stage_scope(m,P,mode,st['makes'][0]):
            if n.action=='request':r=request(m,pf,n.project_sha256,n.artifact,n.phase)
            else:
                req=W.exact_json(LA.pinned(n.request,n.request_sha256,pf.parent)[1],'exact review request');submission=W.exact_json(LA.pinned(n.submission,n.submission_sha256,pf.parent)[1],'actual submission')
                if n.action=='decision-template':
                    need(req==request(m,pf,n.project_sha256,n.artifact,n.phase),'stale exact request');evidence(req,submission);r=decision_for(req,submission);r['approved']=False
                else:
                    d=W.exact_json(LA.pinned(n.decision,n.decision_sha256,pf.parent)[1],'explicit decision')
                    r=submit(m,pf,n.project_sha256,n.artifact,n.phase,req,submission,d,SG.Signer(n.signer_key,n.signer_principal))
        print(json.dumps(r,indent=1));return 0
    except (Exception,SystemExit) as e:print(json.dumps(dict(status='BLOCKED',reason=str(e)[:350],provider_invoked=False,release_authorized=False)),file=sys.stderr);return 3

if __name__=='__main__':raise SystemExit(main())
