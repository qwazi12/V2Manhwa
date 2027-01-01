"""Unsigned export-ready local SFX delivery credit work orders.

Current local SFX production still refuses required attribution. This diagnostic
reads independently approved source rights/listening and an exact signed owner
assignment (not a completed semantic binding or film), and preserves the
licensed text verbatim. It does not post, write public metadata, verify a remote
delivery, or authorize source selection/mix/release. Future documentary review
contract is intentionally not a production consumer.
"""
from pathlib import Path
from datetime import datetime,timezone
from finish import sound_assets as A,sound_review_handoff as H,reviewed_sound as RS,sound_master as SM
from narration import source_review as SR
from motion import worker as W
from world import state_gate as WG
from studio.manifest import Manifest
import signer as SG

KIND='sound-delivery-credit-work';RULES=KIND+'-1';PATH='sound-delivery-credit-work.json'
COMMAND='finish/sound_delivery_credit.py';MODE=KIND
READBACK='sound-delivery-credit-readback-1';DELIVERY_RULES='sound-delivery-credit-documentary-review-1'
def need(ok,msg):
    if not ok:raise ValueError(msg)

def build(m,selected):
    live=Manifest(m.path,project=m.project,trust=m.trust)
    need(live.d==m.d and live.source_ok(),'current exact source scope missing or stale')
    selected=[i for i in selected if live.d['artifacts'][i]['kind']!='code']
    need(len(set(selected))==len(selected),'duplicate selected credit role')
    before=SM.security_closure(live,selected)
    ids=[i for i in selected if live.d['artifacts'][i]['kind']=='sound-plan'];need(len(ids)==1,'exact sound-plan assignment carrier required');pid=ids[0]
    v=live.verdict(pid,H.ASSIGN,H.RULES);need(v and len(v.get('evidence',[]))==1,'missing current owner assignment request')
    req=v['evidence'][0]['payload']['request'];j,ed,cat,rows,payload=H.source_plan(live,selected,req);need(j==pid,'foreign exact assignment carrier')
    owner=H.signed(live,pid,H.ASSIGN,'owner',H.assignment_row(payload))
    credits=A.attribution_requirements(cat,rows)
    # Source review was independently verified by H.source_plan. Record
    # exact current proof hashes as provenance, not a delivery approval.
    bound={r['cue']:r for r in rows}
    for q in credits:
        aid=q['source']['id'];reviews={}
        for name,gate,rv in [('rights','source-rights',A.SOURCE_RIGHTS),('listening','source-listening',A.SOURCE_LISTEN)]:
            r=live.verdict(aid,gate,rv);need(r and r['verdict']=='PASS','missing live source review')
            reviews[name]=dict(artifact=SR.pin(live,aid),gate=gate,rule_version=rv,decision_sha256=SG.digest(r),
                by=r['by'],key_id=r['key_id'],event=r['event'])
        q['source_review_refs']=reviews;q['exact_text_utf8_sha256']=W.sha(q['text'].encode('utf-8'))
        q['cue_samples']=[dict(id=i,film_samples=bound[i]['film_samples'],asset_samples=bound[i]['asset_samples']) for i in q['cues']]
    block='\n\n'.join(q['text'] for q in credits)
    need(Manifest(live.path,project=live.project,trust=live.trust).d==live.d and before==SM.security_closure(live,selected),'credit work source changed during replay')
    return dict(format=RULES,authority='UNSIGNED_DELIVERY_CREDIT_WORK_ORDER_ONLY',scope_id=live.d['scope_id'],
        source_scope_sha256=SG.digest(live.d['source']['scope']),parents={i:SR.pin(live,i) for i in sorted(selected)},assignment=owner,
        editorial_sha256=SG.digest(ed),catalog_sha256=SG.digest(cat),bindings_sha256=SG.digest(rows),
        sample_rate=48000,samples_per_channel=ed['samples_per_channel'],credits=credits,
        proposed_exact_credit_block=block,credit_block_utf8_sha256=W.sha(block.encode('utf-8')),
        placement='UNASSIGNED_ACTUAL_DELIVERY_DESCRIPTION_OR_CREDITS_REQUIRES_VERIFIED_TERMS',delivery_identity=None,
        verified_delivery=False,production_eligible=False,release=False,status='HOLD_REQUIRED_CREDITS_UNFULFILLED' if credits else 'NO_REQUIRED_CREDIT_IN_SELECTED_ROSTER')

def gate(c):
    def row(rule,v,msg):
        from finish import performance_record as PR
        z=PR.row(c,rule,v,msg,'measured' if v!='NEEDS REVIEW' else 'declared');z['evidence'].update(checker='finish/sound_delivery_credit.py',checker_version=RULES);return z
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a['draft'] is True,'exact diagnostic credit work kind')
        selected=[r['id'] for r in a['parents']];d=build(m,selected)
        need(d==WG.read(c.file) and WG.snapshot(c)[1]==S,'stale or changed credit work order')
        return [row('SDC-01','PASS','exact current owner assignment, source rights/listening and verbatim required credit scope'),
                row('SDC-02','NEEDS REVIEW','unsigned work order; actual delivery fulfillment not verified, no publication or release authority')]
    except (Exception,SystemExit) as e:return [row('SDC-01','FAIL',str(e)[:250])]

def stage(m,root,project,selected,guards,output,declared,*,code_only=True):
    from finish import production_cel_worker as CW,production_cels as PC,art_dispatch as AD
    need(type(code_only) is bool,'explicit metadata mode')
    if code_only:
        need(output is None,'code-only preview cannot target output');return dict(format=RULES,authority='CODE_ONLY_NO_OUTPUT')
    need(type(declared) is dict and set(declared)=={'id','kind','path'} and declared['kind']==KIND and declared['path']==PATH and AD.ident(declared['id']),'exact credit work output declaration')
    hits=[s for s in project['stages'] if declared['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(hits)==1 and hits[0].get('run')==['{py}',COMMAND,MODE] and hits[0].get('diagnostic') is True and hits[0]['makes']==[declared],'credit work must remain diagnostic metadata')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    need({i for i in selected if rec[i][1]['kind']!='code'}==set(hits[0]['inputs']),'exact selected credit roles differ')
    d=build(live,selected)
    def fresh():
        again,_,rows=CW.selected_tree(live,root,project,selected,guards);need(rows==rec and again.d==live.d,'credit source/guard changed')
    fresh();raw=W.canon(d)+b'\n';W.atomic_output(p,{PATH:raw});f=p/PATH
    try:fresh();need(f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw),'credit work output changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,authority='DIAGNOSTIC_UNSIGNED_CREDIT_METADATA_ONLY',output=dict(**declared,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],provider_authorized=False,production_release=False)

def future_scope(work_raw,work_ref,film_ref,readback_raw,readback_ref):
    """Exact comparison payload for a FUTURE independent delivery reviewer.
    The supplied metadata is NOT independently authenticated by this helper.
    Current required-credit release hold is not changed. Only a separately
    registered actual destination readback can later be considered.
    """
    for ref,label in ((work_ref,'work order'),(film_ref,'actual delivered film'),(readback_ref,'destination readback')):
        A.exact(ref,'id version fp sha256',label+' ref')
        need(A.text(ref['id']) and type(ref['version']) is int and ref['version']>0 and all(isinstance(ref[k],str) and len(ref[k])==64 and all(c in '0123456789abcdef' for c in ref[k]) for k in ('fp','sha256')),'invalid exact '+label+' ref')
    need(len({work_ref['id'],film_ref['id'],readback_ref['id']})==3,'aliased credit/film/readback roles')
    need(W.sha(work_raw)==work_ref['sha256'] and W.sha(readback_raw)==readback_ref['sha256'],'stale exact work/readback bytes')
    plan=W.exact_json(work_raw,'unsigned credit work');rb=W.exact_json(readback_raw,'future destination readback')
    need(plan['format']==RULES and plan['authority']=='UNSIGNED_DELIVERY_CREDIT_WORK_ORDER_ONLY' and plan['verified_delivery'] is False and plan['release'] is False,'foreign work authority')
    A.exact(rb,'format work_order film destination visibility description source_locator observed_at','future destination readback')
    need(rb['format']==READBACK and rb['work_order']==work_ref and rb['film']==film_ref,'wrong exact work/actual delivered artifact scope')
    A.exact(rb['destination'],'platform account_id object_id','destination identity')
    need(all(A.text(v) for v in rb['destination'].values()) and A.text(rb['source_locator']) and A.text(rb['observed_at']),'incomplete destination readback provenance')
    try:observed=datetime.fromisoformat(rb['observed_at'].replace('Z','+00:00'))
    except ValueError as e:raise ValueError('invalid exact UTC readback timestamp') from e
    need(rb['observed_at'].endswith('Z') and 'T' in rb['observed_at'] and observed.tzinfo==timezone.utc,'exact observed UTC readback time required')
    need(rb['visibility'] in ('PUBLIC','PRIVATE','SCHEDULED') and isinstance(rb['description'],str),'unknown visibility or description metadata')
    need(len(rb['description'].encode('utf-8'))<=1024*1024,'oversized destination description')
    # Literal whole-line credit blocks. No fuzzy matching, trimming,
    # paraphrasing, substring inside unrelated words or case normalization.
    description=rb['description'];matches=[]
    for q in plan['credits']:
        t=q['text'];need(A.text(t) and W.sha(t.encode('utf-8'))==q['exact_text_utf8_sha256'] and q['verified_delivery'] is None,'forged credit text/fulfillment')
        start=0;indices=[]
        while (i:=description.find(t,start))>=0:
            j=i+len(t)
            if (i==0 or description[i-1]=='\n') and (j==len(description) or description[j]=='\n'):indices.append([i,j])
            start=i+len(t)
        need(bool(indices),'required exact credit missing from description: '+q['asset'])
        matches.append(dict(asset=q['asset'],text_sha256=q['exact_text_utf8_sha256'],description_character_ranges=indices))
    return dict(format=DELIVERY_RULES,scope_id=plan['scope_id'],work_order=work_ref,film=film_ref,readback=readback_ref,destination=rb['destination'],visibility=rb['visibility'],
        description_utf8_sha256=W.sha(description.encode('utf-8')),matches=matches,
        status='UNSIGNED_DOCUMENTARY_MATCH_AWAIT_ACTUAL_DESTINATION_AND_INDEPENDENT_OWNER_REVIEW',
        required_independent_roles=['owner','reviewer'],actual_remote_delivery_verified=False,release_authorized=False,
        warning='Literal comparison is not proof of remote delivery, correct source-film linkage, license-compatible credit placement or actual independent review.')

def future_review_row(payload,role):
    """No signing; exact documentary review language is deliberately scoped."""
    need(role in ('owner','reviewer'),'separate enrolled owner/reviewer required')
    statement=('I approve this exact source-film destination description and recorded license credit placement.' if role=='owner' else
       'I independently verified actual destination identity, source-film delivery linkage, visible description and documentary attribution placement for this exact readback.')
    return dict(rule='SDC-FUTURE-'+role.upper(),verdict='PASS',observed=statement,payload=payload)

def future_documentary_review(m,work_id,film_id,readback_id):
    """Verify two distinct actual signed statements only, no remote API call.
    NOT reachable from current local production or any release gate.
    This is intentionally documentary proof, not machine verification of
    public playback or a mechanism that removes the existing credit hold.
    """
    from studio import policy as PL
    live=Manifest(m.path,project=m.project,trust=m.trust)
    need(live.d==m.d and live.source_ok(),'current exact owner scope absent')
    records=live.d['artifacts'];need(len({work_id,film_id,readback_id})==3,'aliased future credit roles')
    before=SM.security_closure(live,[work_id,film_id,readback_id])
    need(records[work_id]['kind']==KIND and records[work_id]['draft'] is True and records[film_id]['kind']=='film' and not records[film_id]['draft'] and records[readback_id]['kind']=='data','wrong registered future documentary roles')
    need({r['id'] for r in records[readback_id]['parents']}=={work_id,film_id},'readback must bind exact direct credit work and delivered film')
    need(not live.problems([film_id],PL.POLICY),'actual film remains unapproved or stale; future documentary comparison cannot waive its gates')
    work=build(live,RS.parent_ids(live,work_id))
    need(W.canon(work)==W.canon(RS.doc(live,work_id)),'current unsigned credit work differs from replay')
    need(bool(work['credits']),'no required credit to fulfill')
    # Direct content ancestry, never guard-only/source-scope coincidence.
    # The future delivered film actually has to contain the same reviewed
    # local cue assignment, not another film from the same project.
    ancestry=set(live._upstream(film_id));need(set(work['parents'])<=ancestry,'actual film lacks exact current selected credit source content ancestry')
    bindings=[i for i in ancestry if records[i]['kind']==RS.KIND]
    need(len(bindings)==1,'actual film lacks exact reviewed local sound assignment')
    from finish import local_sfx_mix as L
    b,ed,_=L.live_catalog(live,bindings[0])
    need(SG.digest(ed)==work['editorial_sha256'] or SG.digest(b.get('full_editorial'))==work['editorial_sha256'],'actual film source editorial differs')
    need(SG.digest({a['id']:a for a in b['catalog']})==work['catalog_sha256'] and SG.digest(b['full_bindings'])==work['bindings_sha256'],'actual film assigned source/credit roster differs')
    pin=lambda i:RS.exact_ref(i,live)
    workraw=SM.read(live.file(work_id),records[work_id]['sha256'])
    readraw=SM.read(live.file(readback_id),records[readback_id]['sha256'])
    payload=future_scope(workraw,pin(work_id),pin(film_id),readraw,pin(readback_id))
    need(payload['visibility']=='PUBLIC','private/scheduled metadata is not actual public credit fulfillment')
    signed={}
    from studio.art_terminal_verifier import read
    roles=read(live.trust/'roles.json')
    for role in ('owner','reviewer'):
        gate='future-delivery-credit-'+role
        v=live.verdict(readback_id,gate,DELIVERY_RULES);expected=future_review_row(payload,role)
        need(v and v['verdict']=='PASS' and v['evidence']==[expected],'missing exact signed future destination review: '+role)
        need(roles.get(v['by'])==role and not live._signed(v,role,action='verdict',i=readback_id,gate=gate,rule_version=DELIVERY_RULES,finding='',decision='PASS',evidence=v['evidence']),'invalid independent future destination review: '+role)
        signed[role]=dict(by=v['by'],key_id=v['key_id'],event=v['event'],decision_sha256=SG.digest(v))
    need(all(signed['owner'][k]!=signed['reviewer'][k] for k in ('by','key_id','event')),'future destination review must be independent')
    need(Manifest(live.path,project=live.project,trust=live.trust).d==live.d and before==SM.security_closure(live,[work_id,film_id,readback_id]),'future documentary evidence changed')
    return dict(format=DELIVERY_RULES,status='SIGNED_DOCUMENTARY_SCOPE_ONLY_NO_RELEASE',payload=payload,decisions=signed,
        actual_remote_delivery_verified=False,production_eligible=False,release_authorized=False)

REGISTRY=[dict(id=i,family='sound-credit',department='sound',purpose=p,applies_to=['studio','sound-cue'],checker='finish/sound_delivery_credit.py:gate',inputs=['sound-plan','local-sfx-source','data',KIND],unit='source-obligation',tolerance='verbatim documentary credit text and exact signed assignment/current source versions; no actual delivery claim',tolerance_source='current registered owner assignment and independent source rights/listening',severity='blocking',controls=['sound_delivery_credit:test_actual_registered_credit_work'],faults=['sound_delivery_credit:test_stale_source_and_no_delivery']) for i,p in [('SDC-01','exact selected unsigned delivery credit work and source signature replay'),('SDC-02','actual delivery credit fulfillment explicitly remains held')]]
