"""Read-only exact manual sound review packet preparation, never a signature.
Use currently registered native source and explicit local asset metadata only.
No generated sound, acquisition, playback, codec, provider or release.
"""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import production_launch as PL
from finish import sound_assets as A,sound_procurement as P,reviewed_sound as RS,sound_review_handoff as H,local_sfx_mix as L,sound_master as SM
from narration import source_review as SR
from manifest import Manifest
import signer as SG
RULES='sound-manual-review-packet-1'
MODES=('source-rights','source-listening','assignment','semantic-work','semantic','assignment-rights','assignment-listening')
def need(ok,why):
    if not ok:raise ValueError(why)
def stage(project,sid,command,mode,kind,path):
    hits=[z for z in project['stages'] if z['id']==sid];need(len(hits)==1,'exact current declared stage required')
    z=hits[0];outputs=z.get('makes',[])
    need(z.get('run')==['{py}',command,mode] and z.get('cwd','.')=='.' and len(outputs)==1 and outputs[0]['kind']==kind and outputs[0]['path']==path,'foreign manual sound stage')
    ids=z.get('inputs');need(type(ids) is list and ids and all(type(i) is str and i for i in ids) and len(ids)==len(set(ids)),'exact selected source IDs required')
    return z,ids
def packet(m,project,stage_id,mode,request):
    """The manifest must already have source permission. No approval is
    manufactured by a displayed template. Caller supplies explicit selections
    and reviewer decision text; no default choices or evidence."""
    need(mode in MODES and project['name']==m.project and m.d['project']==m.project and m.source_ok(),'current exact owner source permission/project required')
    live=Manifest(m.path,project=m.project,trust=m.trust);need(live.d==m.d,'manifest changed')
    need(type(request) is dict,'exact explicit metadata request required')
    def exact(keys):need(set(request)==set(keys.split()),'unknown/missing explicit review packet request fields')
    def row(i,gate,rv,role,evidence):
        return dict(artifact=SR.pin(live,i),gate=gate,rule_version=rv,role=role,action='MANUAL_SIGNED_VERDICT_REQUIRED_IF_INDEPENDENTLY_CONFIRMED',unsigned_evidence=evidence,evidence_sha256=SG.digest(evidence))
    selected=[];work=None;result=None
    if mode in ('assignment-rights','assignment-listening'):
        exact('');_,selected=stage(project,stage_id,L.COMMAND,'plan',L.KIND,L.OUTPUT);need(len(selected)==1,'one exact current reviewed binding required')
        bid=selected[0];D,_,_=L.live_catalog(live,bid)
        need(D.get('review_mode')=='LATE_MANIFEST_SOUND_PLAN_DECISIONS','legacy or foreign binding not ordinary manual source review')
        kind='rights' if mode=='assignment-rights' else 'listening';result=row(bid,H.RIGHTS if kind=='rights' else H.LISTEN,H.RULES,'owner' if kind=='rights' else 'reviewer',H.local_row(live,bid,D,kind))
    else:
        _,selected=stage(project,stage_id,RS.COMMAND,'build',RS.KIND,RS.OUTPUT)
        need(RS.picks(live,selected)==(selected,None,None),'exact canonical late-binding inputs required')
        if mode in ('source-rights','source-listening','assignment'):
            exact('procurement_stage asset' if mode.startswith('source-') else 'procurement_stage choices')
            _,proc=stage(project,request['procurement_stage'],P.COMMAND,'sound-procurement',P.KIND,P.PATH)
            D=P.build(live,proc)
            need(set(D['native_ids'])<=set(selected),'foreign procurement/native source')
            if mode.startswith('source-'):
                hit=[z for z in D['catalog'] if z['id']==request['asset']];need(len(hit)==1,'exact explicit inventory asset required');z=hit[0]
                need({z['blob']['id'],z['rights']['id'],z['rights_record']['proof']['id']}<=set(selected),'source asset not selected by exact binding stage')
                a={k:z[k] for k in RS.ASSET_FIELDS};i=a['blob']['id'];kind='rights' if mode=='source-rights' else 'listening'
                result=row(i,'source-rights' if kind=='rights' else 'source-listening',A.SOURCE_RIGHTS if kind=='rights' else A.SOURCE_LISTEN,'owner' if kind=='rights' else 'reviewer',A.source_review_row(live,i,a,kind))
            else:
                Q=P.request(live,proc,request['choices']);need(set(Q['source_ids'])==set(selected),'owner selection does not match exact declared binding source roster; replan before signing')
                r=Q['late_owner_review'];result=row(r['carrier']['id'],r['gate'],r['rule_version'],'owner',r['evidence']);work=dict(unassigned=Q['unassigned'],unresolved=Q['unresolved'])
        else:
            exact('' if mode=='semantic-work' else 'decisions')
            pid=[i for i in selected if live.d['artifacts'][i]['kind']=='sound-plan'];need(len(pid)==1,'exact sound-plan decision carrier')
            i=pid[0];v=live.verdict(i,H.ASSIGN,H.RULES);need(v and len(v['evidence'])==1,'current signed explicit owner assignment required before semantic reviewer')
            req=v['evidence'][0]['payload']['request'];k,ed,cat,rows,payload=H.source_plan(live,selected,req);need(k==i,'foreign assignment carrier');owner=H.signed(live,i,H.ASSIGN,'owner',H.assignment_row(payload))
            tasks=RS.obligations(ed,cat,rows);work=dict(owner=owner,tasks=tasks,tasks_sha256=SG.digest(tasks),blocked=[t['id'] for t in tasks if not t['allowed']])
            if mode=='semantic':
                need(not work['blocked'],'unresolved causal/asset/source requirements; no signable packet')
                result=row(i,H.SEMANTIC,H.RULES,'reviewer',H.semantic_row(live,selected,req,request['decisions']))
    closure=SM.security_closure(live,selected);current=Manifest(m.path,project=m.project,trust=m.trust);need(current.d==live.d and current.source_ok(),'current source/decision changed during packet preparation')
    return dict(format=RULES,project=live.project,project_sha256=SG.digest(project),scope_id=live.d['scope_id'],source_scope_sha256=SG.digest(live.d['source']['scope']),source_event=live.d['source']['event'],stage=stage_id,mode=mode,selected={i:SR.pin(live,i) for i in selected},closure_sha256=SG.digest(closure),request_sha256=SG.digest(request),work=work,manual_packet=result,authority='UNSIGNED_TEMPLATE_ONLY_REVIEWER_OR_OWNER_MUST_INDEPENDENTLY_CONFIRM_BEFORE_SIGNING',approved=False,media_authorized=False,spend_authorized=False,release_authorized=False)

def main(argv=None):
    a=argparse.ArgumentParser(description=__doc__)
    for k in ('manifest','manifest-sha256','project','project-sha256','stage','mode','request','request-sha256'):a.add_argument('--'+k,required=True)
    n=a.parse_args(argv)
    try:
        mp,mraw=PL.pinned(n.manifest,n.manifest_sha256);pp,praw=PL.pinned(n.project,n.project_sha256);rp,rraw=PL.pinned(n.request,n.request_sha256)
        need(len(rraw)<=1024*1024,'bounded manual metadata request required')
        project=PL.PC.strict(praw);m=Manifest(mp,project['name'])
        out=packet(m,project,n.stage,n.mode,PL.PC.strict(rraw))
        need(mp.read_bytes()==mraw and pp.read_bytes()==praw and rp.read_bytes()==rraw,'source/project/request changed while preparing packet')
        print(json.dumps(out,indent=1));return 0
    except (Exception,SystemExit) as e:
        print(json.dumps(dict(status='BLOCKED',reason=str(e)[:300],media_authorized=False,release_authorized=False)));return 3
if __name__=='__main__':raise SystemExit(main())
