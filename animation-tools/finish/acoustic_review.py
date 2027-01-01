"""Exact acoustic work-order scope for an already registered editorial draft.

Not a sound source, signer, mix approval, or generator. Uses the existing
reviewed local source dispositions rather than defining a competing semantic
authority. Missing source/causal/listening/mix evidence is unwaivable here.
"""
from types import SimpleNamespace
from finish import sound_editorial as E,reviewed_sound as RS
from world import state_gate as WG
from studio.manifest import Manifest
from motion import worker as W
RULES='sound-acoustic-review-2';FORMAT='acoustic-review-queue-1'

def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(x):return W.sha(W.canon(x))
def pin(r):return {k:r[k] for k in ('id','kind','version','fp','sha256')}

def editorial(c):
    m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==E.KIND and a['draft'],'exact editorial draft required')
    entries={p['id']:dict(path=path,kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],parents=b['parents'],draws=b.get('draws'),draft=bool(b.get('draft'))) for p in a['parents'] for b,path in [S[p['id']]]}
    ledger=E.selected(entries);need(E.same(ledger,WG.read(c.file)),'stale or forged editorial ledger')
    return m,S,a,ledger

def review_queue(c,binding=None):
    m,S,a,D=editorial(c);source_ok=m.source_ok();A=m.d['artifacts']
    # No unbound candidate is treated as an available source asset. Reuse the
    # exact existing semantic obligation constructor, including controlled
    # quiet placement and duplicate-contact restrictions.
    empty=[dict(cue=x['id'],asset=None,status='HOLD_NO_EXACT_LOCAL_BINDING',reasons=['actual source asset not bound']) for x in D['cues']]
    tasks=RS.obligations(D,{},empty)
    decisions={};bind_rec=None
    if binding is not None:
        need(binding!=c.id and binding in A and A[binding]['kind']==RS.KIND and not A[binding]['draft'],'exact independently reviewed local binding required')
        need(source_ok,'current exact owner source grant absent')
        verdicts=RS.gate(SimpleNamespace(m=m,id=binding,file=m.file(binding)))
        need(len(verdicts)==1 and verdicts[0]['verdict']=='PASS','reviewed binding independent rederive failed')
        B=WG.read(m.file(binding));need(E.same(B['full_editorial'],D),'reviewed binding belongs to a different source/native scope')
        # Actual reviewed binding must contain the whole exact original roster;
        # its independent signed semantics, source rights and full-asset
        # listening are checked by RS.gate, never inferred from a status flag.
        bt=RS.obligations(D,{z['id']:z for z in B['catalog']},B['full_bindings'])
        by={z['id']:z for z in bt};decisions={z['id']:z for z in B['dispositions']}
        need(set(decisions)==set(by)=={z['id'] for z in tasks} and all(z['scope_sha256']==by[i]['scope_sha256'] and z['decision'] in by[i]['allowed'] for i,z in decisions.items()),'reviewed disposition roster differs')
        tasks=bt;bind_rec=dict(artifact=pin(A[binding]),dispositions_sha256=sha(B['dispositions']),review_scope_sha256=sha(B.get('review')),actual_mix_approved=False)
    raw_rows={}
    for domain,field,idkey in [('cue','cues','id'),('source','source_events','id'),('unheard','unheard','event'),('environment','environment','id'),('object','object_events','id'),('voice','voice_slots','id')]:
        for r in D[field]:raw_rows[domain+':'+r[idkey]]=r
    need(set(raw_rows)=={r['id'] for r in tasks},'exact source/native acoustic roster mismatch')
    # Enrich existing tasks, not a parallel queue or a new authority.
    from finish import novel_acoustic_work as NAC
    entries={p['id']:dict(path=path,kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],parents=b['parents'],draws=b.get('draws'),draft=bool(b.get('draft'))) for p in a['parents'] for b,path in [S[p['id']]]}
    work=NAC.from_editorial(D,entries,existing_tasks=tasks if binding is not None else None);novel={r['id']:r for r in work['tasks']}
    need(all(any(t['id']==q['id'] and t['scope_sha256']==q['existing_scope_sha256'] for t in tasks) for q in novel.values()),'novel acoustic work cannot create duplicate queue tasks')
    out=[]
    for t in tasks:
        r=raw_rows[t['id']];decision=decisions.get(t['id'])
        # Existing local disposition is not the final film listening/mix;
        # unknown audible source, native cause, or asset stays blocked.
        status='EXACT_SOURCE_DISPOSITION_RECORDED_NO_MIX_AUTHORITY' if decision else 'AWAITING_EXACT_SOURCE_RIGHTS' if not source_ok else 'AWAITING_INDEPENDENT_SOURCE_DISPOSITION' if t['allowed'] else 'HOLD_MISSING_ACOUSTIC_OR_MATERIAL_EVIDENCE'
        holds=[] if source_ok else ['EXACT_OWNER_SOURCE_RIGHTS']
        if not decision:holds.append('INDEPENDENT_SOURCE_DISPOSITION' if t['allowed'] else 'MISSING_CAUSAL_MATERIAL_OR_AUTHORIZED_EXISTING_ASSET')
        holds.append('ACTUAL_FINAL_MIX_LISTENING')
        out.append(dict(**t,source_record_sha256=sha(r),samples=r.get('samples',r.get('sample_window')),native_window=r.get('native_window'),cause=r.get('cause'),state=status,holds=holds,decision=decision,production_eligible=False,**({'novel_acoustic_work':novel[t['id']]} if t['id'] in novel else {})))
    need(WG.snapshot(c)[1]==S and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'source, reviewer, output or exact parent changed during acoustic review')
    return dict(format=FORMAT,rule_version=RULES,artifact=pin(a),source_scope_sha256=sha(m.d['source']),source_permission_current=source_ok,editorial_sha256=sha(D),scope=D['scope'],sample_rate=D['sample_rate'],samples_per_channel=D['samples_per_channel'],tasks=out,novel_acoustic_work_sha256=NAC.digest(work),novel_acoustic_review_contract=work['review_contract'],binding=bind_rec,actual_film_listening='MISSING_REVIEW_ON_EXACT_FINAL_AUDIO_MIX',production_eligible=False,release=False)

def gate(c):
    from finish import performance_record as PR
    def row(rule,v,msg,task=None):
        r=PR.row(c,rule,v,msg,'measured' if v=='PASS' else 'declared')
        r['evidence'].update(checker='finish/acoustic_review.py',checker_version=RULES,source='current immutable editorial, existing independent local source disposition and absent actual mix witness')
        if task:
            r.update(entity=task['id'],unit='item',units=[],missing_units=[task['id']],scope_sha256=task['scope_sha256'],sample_scope=task['samples'])
            r['evidence'].update(source_record_sha256=task['source_record_sha256'])
            if 'novel_acoustic_work' in task:
                n=task['novel_acoustic_work']
                r['evidence'].update(novel_acoustic_work_scope_sha256=n['work_scope_sha256'],novel_metadata_status=n['status'],allowed_metadata_dispositions=n['allowed_metadata_dispositions'],owner_metadata_gate=n['owner_gate'],reviewer_metadata_gate=n['reviewer_gate'],metadata_only=True)
        return r
    try:
        Q=review_queue(c);out=[row('ACR-01','PASS',f"{len(Q['tasks'])} exact independent source/native acoustic review scopes")]
        if not Q['source_permission_current']:out.append(row('ACR-02','NEEDS REVIEW','current exact owner source rights required'))
        for t in Q['tasks']:out.append(row('ACR-02','NEEDS REVIEW',t['state']+': '+t['reason'],t))
        out.append(row('ACR-02','NEEDS REVIEW','independent exact source asset listening and final actual film mix listening/PCM proof remain mandatory; editorial is not an audio source'))
        return out
    except (Exception,SystemExit) as e:return [row('ACR-01','FAIL',e)]

REGISTRY=[dict(id=i,family='sound-acoustic-review',department='sound',purpose=p,applies_to=['studio','sound-cue'],checker='finish/acoustic_review.py:gate',inputs=[E.FORMAT],unit='item',tolerance='exact ordered source/cue/voice/environment obligation scope',tolerance_source='current editorial and existing independently signed local-source semantic successor; no audible evidence inferred',severity='blocking',controls=['sound_editorial:test_acoustic_scope_gate','novel_acoustic_work:test_two_exact_source_examples'],faults=['sound_editorial:test_acoustic_scope_gate','novel_acoustic_work:test_stale_or_unverified_not_scheduled']) for i,p in [('ACR-01','complete exact current acoustic work scope'),('ACR-02','source rights, material/causal evidence and independent actual listening/mix required')]]
