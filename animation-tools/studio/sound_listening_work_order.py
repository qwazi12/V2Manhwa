"""Manual independent postmix listening decision intake. No playback, decode,
sound synthesis, provider, enrollment, automatic signing or release.
Stored machine scope remains pending independent runner replay at consumption.
"""
import argparse,copy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import production_launch as PL
from finish import sound_master as SM,local_sfx_package as LP,sound_coordinator as SC,sound_worker as SW
from manifest import Manifest,finding_id,reviewable
import signer as SG,gateset as GS,policy as POLICY,lineage as LN
RULES='manual-postmix-listening-1'
def need(ok,why):
    if not ok:raise ValueError(why)
def h(x):return SG.digest(x)
def exact_hash(x):return isinstance(x,str) and len(x)==64 and all(c in '0123456789abcdef' for c in x)

def scope(m,project,project_sha,rid):
    need(project['name']==m.project==m.d['project'] and m.source_ok(),'current exact source permission/project required')
    A=m.d['artifacts'];a=A[rid];local=a['kind']==LP.REPORT
    need(local or a['kind']=='sound-worker-report','only exact postmix report, no source or generic film waiver')
    need(not a['draft'],'draft sound report cannot receive production listening signoff')
    mode='local-stems' if local else 'sound-stems';worker=LP.COMMAND if local else SC.COMMAND
    hits=[z for z in project['stages'] if any(o['id']==rid for o in z.get('makes',[]))]
    need(len(hits)==1,'exact unique ordinary sound-producing stage required');st=hits[0]
    need(st.get('run')==['{py}',worker,mode] and not st.get('diagnostic'),'foreign non-production sound report')
    if local:LP.declarations(project,mode,st['makes'])
    else:SC.declaration(mode,project,st['makes'])
    need(LN.proven(m,rid,st) and a.get('note','').endswith('key '+LN.key_of(st,a)),'current immutable ordinary sound publication receipt absent or stale')
    R=json.loads(SM.read(m.file(rid),a['sha256']));base=m.file(rid).resolve().parent
    N=R['clock']['samples_per_channel'] if local else R['samples_per_channel']
    need(type(N) is int and 0<N<=SM.MAX_N and R.get('status')=='NEEDS REVIEW','wrong exact actual postmix clock/status')
    if local:
        need(R['format']==LP.REPORT+'-1' and R['version']==LP.RULES and R['mode']=='LOCAL_AUTHORIZED_SOURCE_ONLY' and R['authority']=='EXACT_LOCAL_SOURCE_STEMS_CANDIDATE_NO_FILM_OR_RELEASE' and R['unresolved_editorial']==[] and R['attribution_requirements']==[],'incomplete exact local source/mix report')
        need(R['clock']==dict(sample_rate=48000,channels=2,samples_per_channel=N,rates=[24,48,60]) and R['common_mix']=={str(r):R['stems']['mix']['sha256'] for r in (24,48,60)},'foreign exact local PCM clock/common mix')
        cue_scope=R['evidence']['cue_scope'];voice_slots=R['evidence']['voice_slots']
        pins=dict(sample_scope=[0,N],sample_rate=48000,channels=2,pcm_sha256=R['evidence']['pcm_sha256'],cue_sha256=SM.sha(SM.enc(cue_scope)),report_sha256=SM.sha(SM.enc(R)))
    else:
        need(R['format']=='sound-worker-report-1' and R['version']==SW.VERSION and R['authority']=='DRAFT_PROCEDURAL_EFFECTS_NO_MUSIC_NO_SPEECH_GENERATION_NO_RELEASE' and R['unresolved']==[] and not any(f.get('verdict')=='FAIL' for f in R['soundtrack_findings']),'incomplete exact causal sound report')
        need(R['sample_rate']==48000 and R['channels']==2 and R['rates']==[24,48,60],'foreign exact procedural PCM clock')
        for rule in ('SND-01','SND-02','SND-07','SND-09'):
            for rate in (24,48,60):need(any(f.get('rule')==rule and f.get('verdict')=='PASS' and f'[{rate}]' in f.get('observed','') for f in R['soundtrack_findings']),'missing current measured exact soundtrack rate '+str(rate))
        need(any(f.get('rule')=='SND-03' and f.get('verdict')=='PASS' for f in R['soundtrack_findings']),'missing current exact native source cue proof')
        cue_scope=[dict(id=z['id'],cause=z['cause'],samples=z['samples'],asset_pcm_sha256=z['asset_pcm_sha256']) for z in R['cues']];voice_slots=R['voice_slots']
        pins=dict(sample_scope=[0,N],sample_rate=48000,channels=2,pcm_sha256={k:R['stems'][k]['pcm_sha256'] for k in ('effects','voice','mix')},cue_scope_sha256=SM.sha(SM.enc(cue_scope)),voice_slots_sha256=SM.sha(SM.enc(voice_slots)))
    need(set(R['stems'])==set(pins['pcm_sha256'])=={'effects','voice','mix'} and all(exact_hash(x) for x in pins['pcm_sha256'].values()),'missing exact PCM stem roster')
    siblings={}
    for k,z in R['stems'].items():
        kind=LP.PCM if local else 'sound-worker-pcm'
        hits=[o for o in st['makes'] if o['kind']==kind and Path(o['path']).name==k+'.wav'];need(len(hits)==1,'missing exact declared '+k+' stem')
        i=hits[0]['id'];b=A[i]
        need(b['kind']==kind and not b['draft'] and m.file(i).resolve()==base/(k+'.wav') and b['sha256']==z['sha256'] and z['path']==k+'.wav' and z['pcm_sha256']==pins['pcm_sha256'][k] and b['parents']==a['parents'] and b.get('guard_parents',[])==a.get('guard_parents',[]),'foreign current same-generation '+k+' stem')
        siblings[k]=SM.pin(i,b)
    if not local:
        desc=[o for o in st['makes'] if o['kind']=='soundtrack'];need(len(desc)==1,'missing exact declared soundtrack')
        i=desc[0]['id'];b=A[i];need(b['kind']=='soundtrack' and not b['draft'] and m.file(i).resolve()==base/'soundtrack.json' and b['sha256']==R['soundtrack_sha256'] and b['parents']==a['parents'] and b.get('guard_parents',[])==a.get('guard_parents',[]),'foreign exact soundtrack descriptor')
        siblings['soundtrack']=SM.pin(i,b)
    rv=LP.LISTEN_RULES if local else SM.LISTEN_RULES;meas,review=('LSL-01','LSL-02') if local else ('SML-01','SML-02');route=GS.routed(a['kind'],'listening')
    need(POLICY.POLICY['gates'][a['kind']]['listening']==rv and route and route[0] is (LP.listening_gate if local else SM.listening_gate),'current independent listening route absent/stale')
    v=m.verdict(rid,'listening',rv)
    need(v and v['verdict']=='NEEDS REVIEW' and v.get('tool')=='listening@'+GS.ident(route[1]) and v.get('sha256')==a['sha256'],'current recorded independent machine listening scope missing/stale')
    F=v['evidence'];need([(x['rule'],x['verdict']) for x in F]==[(meas,'PASS'),(review,'NEEDS REVIEW')],'missing/incomplete exact current machine/listening rows')
    e=F[1];need(reviewable(e) and not e.get('legacy') and e.get('finding')==finding_id(e),'exact unresolved per-finding scope required')
    for x,k in zip(F,('measured','proxy')):
        ev=x['evidence'];need(not x.get('legacy') and x.get('units')==[[0,N-1]] and not x.get('missing_units') and ev.get('kind')==k and all(x.get(n)==y for n,y in pins.items()) and ev.get('artifact')==rid and ev.get('sha256')==a['sha256'] and ev.get('version')==a['version'] and ev.get('fingerprint')==a['fp'],'foreign/stale exact per-sample listening scope')
    if not local:
        z=e.get('source_roles_sha256');need(exact_hash(z) and F[0].get('source_roles_sha256')==z,'missing exact procedural source role scope');pins['source_roles_sha256']=z
    # Source bytes and all omitted siblings/guard parents are read-hashed only.
    # No decoder or playback. The actual master gate MUST independently replay
    # source PCM and original speech before using this manual decision.
    closure=SM.security_closure(m,[rid,*[z['id'] for z in siblings.values()]])
    roles=json.loads((m.trust/'roles.json').read_text());owner=m.d['source']
    accepted=[]
    for r in m.d['resolutions']:
        if (r['artifact'],r['gate'],r['version'],r['fp'],r['rule_version'],r['finding'])!=(rid,'listening',a['version'],a['fp'],rv,e['finding']):continue
        if roles.get(r['by'])!='reviewer' or r['by']==owner['by'] or r['key_id']==owner['key_id']:continue
        if not m._signed(r,'reviewer',action='resolve',i=rid,gate='listening',rule_version=rv,finding=e['finding'],decision='resolved',evidence=dict(reason=r.get('reason'),evidence=r.get('evidence'))):accepted.append(r['event'])
    need(len(accepted)<=1,'multiple independently enrolled reviewer decisions conflict')
    need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'current source/report/review changed during request')
    return dict(format=RULES,project=m.project,project_sha256=project_sha,scope_id=m.d['scope_id'],source_event=owner['event'],source_scope_sha256=h(owner['scope']),stage=st['id'],stage_sha256=h(st),report=SM.pin(rid,a),siblings=siblings,closure_sha256=h(closure),machine_verdict_sha256=h(v),gate='listening',rule_version=rv,rule=review,finding=e['finding'],finding_sha256=h(e),review_scope=pins,cue_scope=cue_scope,voice_slots=voice_slots,reviewer_role='reviewer',source_owner=owner['by'],signature_required=not accepted,existing_review_event=accepted[0] if accepted else None,authority='RECORDED_MACHINE_SCOPE_ONLY_REQUIRES_ACTUAL_HUMAN_LISTENING_AND_CURRENT_RUNNER_REPLAY',release_authorized=False)

def submit(m,project,project_sha,rid,expected,observations,reviewer,*,project_current=None):
    need(isinstance(reviewer,SG.Signer),'explicit existing enrolled reviewer signer required')
    req=scope(m,project,project_sha,rid);need(req==expected and req['signature_required'],'stale, foreign or already resolved independent listening request')
    need(type(observations) is dict and set(observations)=={'request_sha256','finding','review_scope','reviewed_mix','decision','reason','observations'} and observations['request_sha256']==h(req) and observations['finding']==req['finding'] and observations['review_scope']==req['review_scope'] and observations['reviewed_mix']==req['siblings']['mix'],'manual listening evidence belongs to another source/report/finding/clock')
    need(observations['decision']=='CONFIRM_AFTER_FULL_INDEPENDENT_LISTENING' and all(isinstance(observations[k],str) and len(observations[k].strip())>=20 for k in ('reason','observations')),'explicit affirmative human listening decision, reason and observation evidence required')
    owner=m.d['source'];roles=json.loads((m.trust/'roles.json').read_text());trust=SG.stamp(m.trust)
    need(roles.get(reviewer.principal)=='reviewer' and reviewer.principal!=owner['by'] and reviewer.id!=owner['key_id'],'reviewer must be independently enrolled and distinct from source owner')
    snap=copy.deepcopy(m.d)
    with m._tx():
        need(project_current is None or project_current(),'pinned project changed before signature')
        need(m.d==snap and m.source_ok() and SG.stamp(m.trust)==trust,'manifest/source/trust changed before exact per-finding signature')
        # Recheck source and same-generation raw byte/guard closure, never decode.
        need(h(SM.security_closure(m,[rid,*[z['id'] for z in req['siblings'].values()]]))==req['closure_sha256'],'current source/report/stem changed before signature')
        m._resolve(rid,'listening',req['finding'],reviewer,observations['reason'],observations,req['rule_version'])
        r=m.d['resolutions'][-1]
        need(not m._signed(r,'reviewer',action='resolve',i=rid,gate='listening',rule_version=req['rule_version'],finding=req['finding'],decision='resolved',evidence=dict(reason=r['reason'],evidence=r['evidence'])),'recorded manual signature failed exact verification')
    return dict(format=RULES,status='EXACT_MANUAL_LISTENING_RESOLUTION_RECORDED_RUNNER_REPLAY_REQUIRED',report=req['report'],finding=req['finding'],review_event=r['event'],decision_sha256=h(r),machine_gate_approved=False,media_generated=False,release_authorized=False)

def main(argv=None):
    a=argparse.ArgumentParser(description=__doc__);s=a.add_subparsers(dest='action',required=True)
    for action in ('request','submit'):
        p=s.add_parser(action)
        for k in ('manifest','manifest-sha256','project','project-sha256','report'):p.add_argument('--'+k,required=True)
        if action=='submit':
            for k in ('request','request-sha256','observations','observations-sha256','reviewer-principal','reviewer-key'):p.add_argument('--'+k,required=True)
    n=a.parse_args(argv)
    try:
        mp,mraw=PL.pinned(n.manifest,n.manifest_sha256);pp,praw=PL.pinned(n.project,n.project_sha256);project=PL.PC.strict(praw);m=Manifest(mp,project['name'],trust=SG.PINNED)
        need(mp.read_bytes()==mraw and pp.read_bytes()==praw,'manifest/project changed before manual decision')
        if n.action=='request':out=scope(m,project,n.project_sha256,n.report);need(mp.read_bytes()==mraw and pp.read_bytes()==praw,'manifest/project changed during request')
        else:
            req=PL.PC.strict(PL.pinned(n.request,n.request_sha256)[1]);obs=PL.PC.strict(PL.pinned(n.observations,n.observations_sha256)[1]);reviewer=SG.Signer(n.reviewer_key,n.reviewer_principal)
            need(pp.read_bytes()==praw,'project changed before signature')
            out=submit(m,project,n.project_sha256,n.report,req,obs,reviewer,project_current=lambda:pp.read_bytes()==praw)
        print(json.dumps(out,indent=1));return 0
    except (Exception,SystemExit) as e:print(json.dumps(dict(status='BLOCKED',reason=str(e)[:300],release_authorized=False)));return 3
if __name__=='__main__':raise SystemExit(main())
