"""Reviewed source/editorial + local-binding successor, not draft promotion.

Rebuild every source/native obligation from original selected typed inputs.
The exact original request and separately signed cue-by-cue semantic review
bind current source scope and all parent versions. A draft is never a parent.
Unknown physical events remain blocked; a reviewer may only choose supported
editorial non-sound dispositions. No audio, codec or music.
"""
import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for d in (ROOT,ROOT/'studio',ROOT/'finish',ROOT/'film'):
    if str(d) not in sys.path:sys.path.insert(0,str(d))
from finish import sound_assets as A,sound_editorial as E,sound_master as SM
from world import state_gate as WG,record_worker as REC
from manifest import Manifest
import signer as SG
RULES='reviewed-local-sfx-binding-12';FORMAT='reviewed-local-sfx-binding-1';KIND='reviewed-sfx-binding';REQUEST='reviewed-sfx-request-1';REVIEW='reviewed-sfx-semantic-review-1'
COMMAND='finish/reviewed_sound.py';OUTPUT='sound/reviewed-bindings/reviewed-sfx-binding.json'
ASSET_FIELDS='id blob rights class material supplied_by original_locator acquired_on duration_samples onset_sample'.split()
def need(ok,why):
    if not ok:raise ValueError(why)
def entries(m,ids):
    return {i:dict(path=str(m.file(i)),kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],parents=a['parents'],draws=a.get('draws'),draft=bool(a.get('draft'))) for i in ids for a in [m.d['artifacts'][i]]}
def doc(m,i):return json.loads(SM.read(m.file(i),m.d['artifacts'][i]['sha256']))
def parent_ids(m,i):return [r['id'] for r in m.d['artifacts'][i]['parents']]
def exact_ref(i,m):return {k:m.d['artifacts'][i][k] for k in ('id','version','fp','sha256')}
def work(m,selected,request_id):
    need(request_id in selected and m.d['artifacts'][request_id]['kind']=='data','exact original reviewed assignment request missing')
    Q=doc(m,request_id);A.exact(Q,'format editorial_sha256 assets assignments','reviewed request')
    need(Q['format']==REQUEST,'wrong reviewed request format')
    D=entries(m,selected);A0,used=A.catalog(D,Q['assets'])
    # Exact source/plan/stage/motion/shot/wind/skeleton parents, not the old
    # editorial or asset-binding diagnostic artifact.
    need(all(D[i]['kind'] not in ('sound-editorial',A.KIND,KIND) for i in selected),'old draft artifact cannot serve as successor input')
    need(all(not D[i]['draft'] for i in selected),'draft input cannot become a reviewed successor')
    ed=E.selected({i:r for i,r in D.items() if i not in used|{request_id}})
    need(SG.digest(ed)==Q['editorial_sha256'],'request not for exact rederived source/native editorial ledger')
    rows=A.bind(ed,A0,Q['assignments'])
    return ed,A0,rows

def obligations(ed,assets,rows):
    """Required exact signed decision per cue, source event, existing unheard
    native cause, source environment/object and voice slot. Unsupported
    obligations have no permissible completion decision."""
    by={r['cue']:r for r in rows};cs=WG.rows(ed,'cues');need(set(by)==set(cs),'incomplete cue binding roster')
    need(len(rows)==len(by),'duplicated binding')
    tasks=[];placements={x['id']:x for x in ed.get('controlled_placements',[])}
    def quiet(x):
        p=placements.get(x.get('controlled_placement'));return p is not None and p['status']=='NO_IMPULSE_IN_SUPPORTED_NUMERIC_MODEL' and not p['explicit_sound_lexical_guard']
    def add(kind,id,record,allowed,why):
        tasks.append(dict(id=kind+':'+id,scope_sha256=SG.digest(record),allowed=allowed,reason=why))
    for k,c in cs.items():
        r=by[k];allowed=[]
        if c['status']=='CANDIDATE_EXACT_CAUSE' and r['status']=='CANDIDATE_LOCAL_BINDING' and not c['reasons'] and not r['reasons'] and not c['voice_overlap']:
            allowed=['USE_EXACT_LOCAL_CUE']
        # Only already measured duplicate auxiliary patch may be omitted,
        # and only if another independently supported same-stance primary
        # is actually included. Mere proximity or unknown event cannot clear.
        elif quiet(c) and not r['asset'] and c['cause']['type']=='contact' and c['cause']['id'] in placements[c['controlled_placement']]['nonbearing_contact_ids']:
            allowed=['NO_ADDED_IMPACT_CONTROLLED_CONTACT']
        elif c.get('possible_duplicate_contacts') and not r['asset']:
            hits=[j for j,x in cs.items() if x['cause']['type']=='contact' and x['cause']['id'] in c['possible_duplicate_contacts'] and x['kind']=='footstep' and by[j]['status']=='CANDIDATE_LOCAL_BINDING' and x['status']=='CANDIDATE_EXACT_CAUSE']
            allowed=['OMIT_REDUNDANT_AUXILIARY_CONTACT'] if len(hits)==1 else []
        if c.get('grounded_landing') or c.get('relative_slide'):allowed=[]
        add('cue',k,dict(cue=c,binding=r),allowed,'native causal timing and local source asset must be reviewed; no unsupported cue substitution')
    for x in ed['source_events']:
        c=x['candidate_cues'];allowed=[]
        if x['status']=='NO_INTRINSIC_CUE':allowed=['NO_INTRINSIC_SOUND_REQUIRED']
        elif x['family']=='footsteps' and c and all(j in by and by[j]['status']=='CANDIDATE_LOCAL_BINDING' and cs[j]['status']=='CANDIDATE_EXACT_CAUSE' for j in c):allowed=['SOURCE_FOOTSTEPS_COVERED_BY_EXACT_CUES']
        elif x['family']=='controlled_carry':
            carry=x.get('carry');placement=placements.get(x.get('controlled_placement'))
            if carry and placement and quiet(x) and placement.get('carry')==carry:
                need(carry['source_event']==x['id'] and carry['request']==x['action'] and carry['scope']==x['native_window'] and carry['sample_scope']==x['sample_window'],'foreign carry source scope')
                contacts={r['contact']:r for r in carry['steps']}
                if c and len(c)==len(contacts)==len(set(c)) and all(j in by and cs[j]['kind']=='footstep' and cs[j]['cause']['type']=='contact' and cs[j]['cause']['id'] in contacts and cs[j]['actor']==x['actor'] and cs[j]['material']==carry['ground_material'] and cs[j]['native_i']==contacts[cs[j]['cause']['id']]['native_i'] and cs[j]['samples'][0]==contacts[cs[j]['cause']['id']]['sample'] and by[j]['status']=='CANDIDATE_LOCAL_BINDING' and cs[j]['status']=='CANDIDATE_EXACT_CAUSE' and not cs[j]['voice_overlap'] for j in c) and len({cs[j]['cause']['id'] for j in c})==len(contacts):
                    allowed=['SOURCE_CONTROLLED_CARRY_WITH_EXACT_FOOTSTEP_BINDINGS']
        elif quiet(x) and x['id'] in placements[x['controlled_placement']]['source_events'] and all(j in by and quiet(cs[j]) and not by[j]['asset'] for j in c):allowed=['NO_ADDED_IMPACT_CONTROLLED_PROP_ACTION']
        # For source-mandated sounds not yet measured, no waiver. Existing
        # source-only environment/impact/voice/unknown rows remain blockers.
        if x.get('source_acoustic_holds'):allowed=[]
        add('source',x['id'],x,allowed,'source action must be completely represented; no unsupported audible onset or source silence inference')
    # Credit is a delivery obligation, not a reviewable listening preference.
    # No supported real fulfillment path exists; do not sign it away.
    for x in A.attribution_requirements(assets,rows):
        add('attribution',x['asset'],x,[],'exact required delivery attribution has no independently verified actual fulfillment; source license or listener signature is not publication credit')
    for u in ed['unheard']:
        add('unheard',u['event'],u,['RETAIN_EXACT_NATIVE_UNHEARD_REASON'] if isinstance(u.get('reason'),str) and u['reason'].strip() else [],'current independently rebuilt sound plan explicitly has no onset')
    # A group remains an exact mandatory disposition even if no cue exists.
    group_records={x['id']:x for x in ed['environment'] if x.get('field') in ('grounded_landing_group','relative_slide_group')}
    expected={'cause:'+x['id']:x for x in [*ed.get('grounded_landings',[]),*ed.get('relative_slides',[])]}
    need(set(group_records)==set(expected) and all(group_records[i]['native_group']==x and group_records[i]['status']=='HOLD' and group_records[i]['cues']==[] for i,x in expected.items()),'missing, foreign or changed held native occurrence')
    for x in ed['environment']:
        allowed=[]
        if x.get('field')=='place_acoustics':allowed=['NO_ADDED_NON_DIEGETIC_OR_UNSPECIFIED_AMBIENCE']
        add('environment',x['id'],x,allowed,'no inferred physical acoustics; optional unspecified atmosphere may be omitted, actual world/source events need evidence')
    for x in ed['object_events']:add('object',x['id'],x,['NO_ADDED_IMPACT_CONTROLLED_LOAD_TRANSFER'] if quiet(x) and x['id'] in placements[x['controlled_placement']]['native_object_events'] else [],'native controlled load transfer only; unknown event acoustic proof required')
    for x in ed['voice_slots']:add('voice',x['id'],x,['PRESERVE_EXACT_ORIGINAL_NARRATOR_SLOT'] if x['kind']=='narration' else [],'no speech replacement; exact original supplied narration remains separately verified')
    need(len({r['id'] for r in tasks})==len(tasks),'duplicate semantic obligation identity')
    return tasks

def review_payload(m,selected,request_id,ed,assets,rows,decisions):
    T=obligations(ed,assets,rows);by={t['id']:t for t in T}
    need(type(decisions) is list and len(decisions)==len(T),'complete exact semantic disposition roster required')
    D={}
    for q in decisions:
        A.exact(q,'id scope_sha256 decision evidence','semantic decision')
        i=q['id'];need(i in by and i not in D and q['scope_sha256']==by[i]['scope_sha256'],'missing, phantom, duplicated or stale semantic scope')
        need(q['decision'] in by[i]['allowed'],'unresolved semantic condition cannot be waived: '+i)
        need(A.text(q['evidence']) and len(q['evidence'].strip())>=20,'per-obligation independent review evidence required')
        D[i]=q
    return dict(scope_id=m.d['scope_id'],source_scope_sha256=SG.digest(m.d['source']['scope']),request=exact_ref(request_id,m),parents={i:exact_ref(i,m) for i in sorted(selected)},editorial_sha256=SG.digest(ed),catalog_sha256=SG.digest(assets),bindings_sha256=SG.digest(rows),tasks_sha256=SG.digest(T),decisions=decisions)

def facts(m,request_id,payload,r):
    a=m.d['artifacts'][request_id]
    return SG.facts(action='review-source-bound-local-sfx-successor',project=m.project,artifact=request_id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],gate='reviewed-local-sfx',rule_version=RULES,decision='approved-exact-dispositions',evidence=SG.digest(payload),signer=r['by'],key_id=r['key_id'],event=r['event'],time=r['time'])

def derive(m,selected,request_id=None,review_id=None):
    if request_id is None and review_id is None:
        from finish import sound_review_handoff as H
        ed,assets,rows,owner,review,decisions,payload_sha=H.derive(m,list(selected));dec={q['id']:q['decision'] for q in decisions};use={c['id'] for c in ed['cues'] if dec['cue:'+c['id']]=='USE_EXACT_LOCAL_CUE'}
        active=[r for r in rows if r['cue'] in use];active_ed=dict(ed,cues=[q for q in ed['cues'] if q['id'] in use])
        return dict(format=FORMAT,version=RULES,authority='REVIEWED_LOCAL_SOURCE_EDITORIAL_BINDING_ONLY',parents={i:REC.pin(i,entries(m,[i])) for i in sorted(selected)},catalog=list(assets.values()),bindings=active,attribution_requirements=A.attribution_requirements(assets,active),editorial=active_ed,full_editorial=ed,full_bindings=rows,request=owner,review=review,review_mode='LATE_MANIFEST_SOUND_PLAN_DECISIONS',review_payload_sha256=payload_sha,dispositions=decisions,unresolved=[],sample_rate=48000,samples_per_channel=ed['samples_per_channel'],rates=ed['rates'],production_eligible=False,status='REVIEWED_SOURCE_BINDING_NO_MIX_OR_RELEASE')
    need(request_id is not None and review_id is not None,'partial legacy reviewed request/review pair')
    m=Manifest(m.path,project=m.project,trust=m.trust);selected=list(selected);need(review_id not in selected and len(set(selected))==len(selected),'duplicate or aliased selected evidence roles')
    before=SM.security_closure(m,[*selected,review_id]);need(m.source_ok(),'exact owner source scope absent')
    need(all(not m.d['artifacts'][i]['draft'] for i in before),'draft selected or guard ancestry cannot become reviewed successor')
    need(m.d['artifacts'][review_id]['kind']=='data' and set(parent_ids(m,review_id))==set(selected),'review must directly bind every original selected exact input')
    ed,assets,rows=work(m,selected,request_id)
    for a in assets.values():A.verify_source_reviews(m,{k:a[k] for k in ASSET_FIELDS})
    r=doc(m,review_id);A.exact(r,'format payload by key_id event time sig','semantic review')
    need(r['format']==REVIEW,'foreign semantic review schema')
    payload=review_payload(m,selected,request_id,ed,assets,rows,r['payload']['decisions'])
    need(payload==r['payload'],'semantic review stale or belongs to another project/version')
    f=facts(m,request_id,payload,r);need(SG.verify(f,r['sig'],m.trust,'reviewer')=='reviewer','independent reviewer cannot be owner')
    need(not SG.counts(f,r['sig'],m.trust,'reviewer',m.ledger()) and not SG.counts(f,r['sig'],m.trust,'reviewer'),'invalid or replayed independent review')
    dec={q['id']:q['decision'] for q in payload['decisions']};use={c['id'] for c in ed['cues'] if dec['cue:'+c['id']]=='USE_EXACT_LOCAL_CUE'}
    active=[r0 for r0 in rows if r0['cue'] in use];active_ed=dict(ed,cues=[q for q in ed['cues'] if q['id'] in use])
    need(before==SM.security_closure(m,[*selected,review_id]) and m.source_ok(),'source authority changed during successor creation')
    return dict(format=FORMAT,version=RULES,authority='REVIEWED_LOCAL_SOURCE_EDITORIAL_BINDING_ONLY',parents={i:REC.pin(i,entries(m,[i])) for i in sorted([*selected,review_id])},catalog=list(assets.values()),bindings=active,attribution_requirements=A.attribution_requirements(assets,active),editorial=active_ed,full_editorial=ed,full_bindings=rows,request=exact_ref(request_id,m),review=exact_ref(review_id,m),review_payload_sha256=SG.digest(payload),dispositions=payload['decisions'],unresolved=[],sample_rate=48000,samples_per_channel=ed['samples_per_channel'],rates=ed['rates'],production_eligible=False,status='REVIEWED_SOURCE_BINDING_NO_MIX_OR_RELEASE')

def picks(m,parents):
    req=[];rev=[]
    for i in parents:
        if m.d['artifacts'][i]['kind']!='data' or m.file(i).suffix!='.json':continue
        fmt=doc(m,i).get('format')
        if fmt==REQUEST:req.append(i)
        if fmt==REVIEW:rev.append(i)
    if not req and not rev:return [i for i in parents if m.d['artifacts'][i]['kind']!='code'],None,None
    need(len(req)==1==len(rev),'exact reviewed assignment request and semantic review required')
    selected=[i for i in parents if i!=rev[0] and m.d['artifacts'][i]['kind']!='code']
    return selected,req[0],rev[0]

def gate(c):
    def row(v,msg):return dict(rule='RSB-01',verdict=v,shot='all',frames=None,observed=str(msg)[:500],expected='exact reviewed source-native causal dispositions and approved local assets; no final mix authority')
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and not a.get('draft'),'production successor is separate and not draft; flag alone cannot approve')
        sel,req,rev=picks(m,parent_ids(m,c.id));D=derive(m,sel,req,rev);need(A.W.canon(D)==A.W.canon(doc(m,c.id)) and WG.snapshot(c)[1]==S,'reviewed successor differs from exact rederive')
        return [row('PASS','complete exact independent source, cue and non-sound dispositions with original local source approvals; no audio or release')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
REGISTRY=[dict(id='RSB-01',family='reviewed-local-sfx',department='sound',purpose='reviewed original-source successor accounts for every cue and source/environment obligation without draft adoption',applies_to=['studio','sound-cue'],checker='finish/reviewed_sound.py:gate',inputs=['plan-2','motion-3','sound-plan-2','reviewed-sfx-request-1','reviewed-sfx-semantic-review-1'],unit='source-event',tolerance='exact original source/native version and signed per-obligation dispositions',tolerance_source='independent causal source review and approved local assets',severity='blocking',controls=['sound_review_handoff:test_late_native_procurement_to_master_lineage_without_new_source_root','reviewed_sound:test_actual_native_review','sound_world_events:test_actual_editorial_controlled_dispositions'],faults=['sound_review_handoff:test_actual_missing_or_foreign_role_held','reviewed_sound:test_unresolved_and_stale','sound_world_events:test_false_onset_material_or_load','reviewed_sound_optional_sources:test_actual_optional_local_sources_only_when_exact_no_added_cue'])]

def run_reviewed(m,root,project,selected,guards=(),output=None,*,declared=None,code_only=True):
    need(type(code_only) is bool,'explicit reviewed metadata mode')
    if code_only:
        need(output is None,'code-only preview cannot target output');return dict(format='reviewed-sfx-preview-1',release=False)
    from finish import production_cel_worker as CW,production_cels as PC
    import mux_coordinator as MC
    need(type(declared) is dict and set(declared)=={'id','kind','path'} and declared['kind']==KIND and declared['path']==OUTPUT,'wrong exact successor declaration')
    hit=[s for s in project['stages'] if declared['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(hit)==1,'missing reviewed stage');s=hit[0];need(s.get('run')==['{py}',COMMAND,'build'] and s.get('cwd','.')=='.' and s.get('makes')==[declared] and not s.get('diagnostic'),'wrong trusted metadata command')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    direct=[i for i in selected if rec[i][1]['kind']!='code'];need(set(direct)==set(s['inputs']),'direct selected successor inputs differ')
    paths={Path(rec[i][0]).resolve() for i in [*selected,*guards] if rec[i][1]['kind']=='code'}
    need({Path(root).resolve()/z for z in (COMMAND,'finish/sound_editorial.py','finish/sound_assets.py','finish/local_sfx_mix.py','finish/sound_master.py','finish/sound_review_handoff.py')}<=paths,'missing exact reviewed successor checker code')
    sel,req,rev=picks(live,direct)
    PC.approved(c,live,[*selected,*guards]);D=derive(live,sel,req,rev)
    CW.snapshot_same(live,c,rec,selected,guards);CW.attempt_folder(live,p);q=MC.target(p,declared);raw=SM.enc(D);MC.create_parent(p,q)
    try:
        with q.open('xb') as f:f.write(raw)
        MC.assert_only(p,q);need(SM.sha(q.read_bytes())==SM.sha(raw),'staged reviewed metadata differs');CW.snapshot_same(live,c,rec,selected,guards)
    except Exception:
        MC.cleanup_exact(p,q,SM.sha(raw));raise
    return dict(format=RULES,authority='STAGED_REVIEWED_LOCAL_BINDING_ONLY',release=False,selected=MC.selected_pins(rec,selected),guards=MC.selected_pins(rec,guards),outputs={declared['id']:dict(path=OUTPUT,kind=KIND,sha256=SM.sha(raw),bytes=len(raw))},requires_gate=RULES)
if __name__=='__main__':raise SystemExit('trusted in-process reviewed local binding only')
