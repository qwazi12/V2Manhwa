"""Late human selection/review of current actual sound outputs.

No additional source root: source permission remains tied to original local
assets and rights documents. The owner and reviewer sign exact current
native plan/assignment payloads as separate Manifest verdicts. Signed
records are not made by this module. Future downstream gates rederive them.
"""
from finish import reviewed_sound as RS,sound_assets as A,sound_editorial as E,sound_master as SM
from narration import source_review as SR
from motion import worker as W
from studio.manifest import Manifest
import signer as SG
ASSIGN='local-sfx-assignment-request';SEMANTIC='local-sfx-semantic-review';RULES='local-sfx-late-review-10'
RIGHTS='local-sfx-assignment-rights';LISTEN='local-sfx-assignment-listening'

def need(ok,msg):
    if not ok:raise ValueError(msg)

def signed(m,i,gate,role,expected):
    """Only exact single signed independently made manifest evidence; no
    owner substitution, stale artifact, duplicated event or generic waiver."
    """
    v=m.verdict(i,gate,RULES);need(v is not None and v['verdict']=='PASS' and v['evidence']==[expected],'missing exact signed '+gate+' decision')
    need(not m._signed(v,role,action='verdict',i=i,gate=gate,rule_version=RULES,finding='',decision='PASS',evidence=v['evidence']),'invalid exact signed '+gate+' decision')
    from studio.art_terminal_verifier import read
    need(read(m.trust/'roles.json').get(v['by'])==role,'signed '+gate+' must be actual '+role)
    return dict(artifact=SR.pin(m,i),gate=gate,rule_version=RULES,event=v['event'],decision_sha256=SG.digest(v),by=v['by'],key_id=v['key_id'])

def source_plan(m,selected,request):
    """Rebuild actual original native editorial and precise local asset refs.
    Caller must select every role; signed request is on the sound plan, not a
    draft procurement output, fabricated native event, root review file or mix."
    """
    A0=m.d['artifacts'];need(len(selected)==len(set(selected)) and m.source_ok(),'duplicate or unauthorized exact sound source')
    closure=SM.security_closure(m,selected);need(all(not A0[i]['draft'] for i in closure),'draft ancestry cannot become reviewed source binding')
    A.exact(request,'format editorial_sha256 assets assignments','local signed request');need(request['format']==RS.REQUEST,'wrong signed local request type')
    D=RS.entries(m,selected);cat,used=A.catalog(D,request['assets']);ed=E.selected({i:q for i,q in D.items() if i not in used});need(ed['parents'] and set(ed['parents'])|used==set(selected),'foreign unused sound input')
    pid=[i for i,r in ed['parents'].items() if r['kind']=='sound-plan'];need(len(pid)==1,'exact one current sound plan request carrier required')
    need(request['editorial_sha256']==SG.digest(ed),'signed request not for current exact source/native timeline');rows=A.bind(ed,cat,request['assignments'])
    source={r['id'] for r in m.d['source']['scope']['inputs']};need(used<=source,'local original PCM/rights/proof absent from current signed source scope')
    for z in cat.values():A.verify_source_reviews(m,{k:z[k] for k in RS.ASSET_FIELDS})
    payload=dict(scope_id=m.d['scope_id'],source_scope_sha256=SG.digest(m.d['source']['scope']),sound_plan=SR.pin(m,pid[0]),parents={i:SR.pin(m,i) for i in sorted(selected)},request=request,editorial_sha256=SG.digest(ed),catalog_sha256=SG.digest(cat),bindings_sha256=SG.digest(rows))
    return pid[0],ed,cat,rows,payload

def assignment_row(payload):return dict(rule='LATE-SFX-ASSIGN',verdict='PASS',observed='Owner explicitly selects exact source asset and onset for the current sound plan; no media permission.',payload=payload)
def semantic_row(m,selected,request,decisions):
    i,ed,cat,rows,payload=source_plan(m,selected,request);owner=signed(m,i,ASSIGN,'owner',assignment_row(payload));tasks=RS.obligations(ed,cat,rows);by={t['id']:t for t in tasks};seen=set()
    need(type(decisions) is list and len(decisions)==len(tasks),'exact complete semantic disposition list required')
    for q in decisions:
        A.exact(q,'id scope_sha256 decision evidence','semantic decision');tid=q['id'];need(tid in by and tid not in seen and q['scope_sha256']==by[tid]['scope_sha256'] and q['decision'] in by[tid]['allowed'] and A.text(q['evidence']) and len(q['evidence'].strip())>=20,'unsupported/stale/duplicate exact semantic disposition '+tid);seen.add(tid)
    out=dict(assignment=owner,payload_sha256=SG.digest(payload),tasks_sha256=SG.digest(tasks),decisions=decisions)
    return dict(rule='LATE-SFX-SEMANTIC',verdict='PASS',observed='Independent reviewer checks every exact native/source/local-sound obligation; no actual mix or release approval.',payload=out)

def derive(m,selected):
    live=Manifest(m.path,project=m.project,trust=m.trust);need(live.d==m.d,'sound source changed during late review');A0=live.d['artifacts'];pid=[i for i in selected if A0[i]['kind']=='sound-plan'];need(len(pid)==1,'exact selected sound-plan carrier required');i=pid[0]
    v=live.verdict(i,ASSIGN,RULES);need(v and len(v['evidence'])==1,'missing owner exact sound assignment request');req=v['evidence'][0]['payload']['request'];j,ed,cat,rows,payload=source_plan(live,selected,req);need(i==j,'wrong current sound plan')
    owner=signed(live,i,ASSIGN,'owner',assignment_row(payload));r=live.verdict(i,SEMANTIC,RULES);need(r and len(r['evidence'])==1,'missing independent current semantic sound review');decisions=r['evidence'][0]['payload']['decisions'];expected=semantic_row(live,selected,req,decisions);review=signed(live,i,SEMANTIC,'reviewer',expected)
    need(owner['by']!=review['by'] and owner['key_id']!=review['key_id'] and owner['event']!=review['event'],'independent owner/reviewer identities required')
    need(Manifest(live.path,project=live.project,trust=live.trust).d==live.d,'sound authority changed during exact reviewer replay')
    return ed,cat,rows,owner,review,decisions,SG.digest(expected['payload'])

def local_row(m,bid,D,kind):
    from finish import local_sfx_mix as L
    return dict(rule='LATE-SFX-'+kind.upper(),verdict='PASS',observed='Exact current complete local cue assignment '+kind+' independently reviewed; no media execution or final mix approval.',payload=L.review_payload(m,bid,D,kind))

def local_reviews(m,bid,D):
    owner=signed(m,bid,RIGHTS,'owner',local_row(m,bid,D,'rights'));review=signed(m,bid,LISTEN,'reviewer',local_row(m,bid,D,'listening'));need(owner['by']!=review['by'] and owner['key_id']!=review['key_id'] and owner['event']!=review['event'],'independent source assignment decisions required');return {'rights':owner,'listening':review}
