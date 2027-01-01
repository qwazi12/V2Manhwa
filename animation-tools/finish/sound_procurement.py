"""Exact source/event sound asset acquisition desk, metadata-only.

Reuses existing source/native editorial, local asset rights and reviewed
assignment machinery. No discovery, external fetch, copying media, license
purchase, sound creation or audition. Explicit local inventory only. A
request can be handed to the existing reviewed-binding workflow; it is not
an approved assignment or a substitute for missing physical/acoustic proof.
"""
from pathlib import Path
from finish import sound_assets as A,sound_editorial as E,reviewed_sound as RS,sound_master as SM
from narration import source_review as SR
from motion import worker as W
from studio.manifest import Manifest
from world import state_gate as WG
KIND='sound-procurement-draft';RULES='sound-procurement-2';INVENTORY='sound-procurement-inventory-1';PATH='sound-procurement.json'
COMMAND='finish/sound_coordinator.py'

def need(ok,msg):
    if not ok:raise ValueError(msg)

def build(m,ids):
    live=Manifest(m.path,project=m.project,trust=m.trust);need(live.d==m.d,'manifest changed before sound procurement')
    A0=live.d['artifacts'];ids=[i for i in ids if A0[i]['kind']!='code'];need(len(ids)==len(set(ids)),'duplicate selected procurement input')
    before=SM.security_closure(live,ids);D=RS.entries(live,ids);inv=[]
    for i in ids:
        if A0[i]['kind']=='data' and live.file(i).suffix=='.json':
            try:q=RS.doc(live,i)
            except (ValueError,TypeError):continue
            if isinstance(q,dict) and q.get('format')==INVENTORY:inv.append((i,q))
    need(len(inv)<=1,'ambiguous local procurement inventory')
    if inv:
        iid,q=inv[0];A.exact(q,'format assets','procurement inventory');catalog,used=A.catalog(D,q['assets']);used.add(iid)
    else:catalog={};used=set()
    native_ids=[i for i in ids if i not in used];ed=E.selected({i:D[i] for i in native_ids});need(set(ed['parents'])==set(native_ids),'unexpected selected editorial input')
    approved={};scope=live.source_ok()
    for aid,z in catalog.items():
        try:
            A.verify_source_reviews(live,{k:z[k] for k in RS.ASSET_FIELDS});approved[aid]=True
        except (ValueError,KeyError,TypeError,OSError):approved[aid]=False
    rows=[];groups={};by={c['id']:c for c in ed['cues']}
    for c in ed['cues']:
        a,b=c['samples'];kind=c['kind'];mat=c.get('material');base=dict(cue=c['id'],cue_sha256=RS.SG.digest(c),cause=c['cause'],samples=[a,b],class_=kind,material=mat,required_sample_length=b-a,protected_voice_slots=c['voice_overlap'],sources=[x['id'] for x in ed['source_events'] if c['id'] in x['candidate_cues']]);options=[]
        # A protected/unknown cue is a source/action repair, never a purchase
        # or generic audio lookup. Material uncertainty is not a wildcard.
        if c['status']=='CANDIDATE_EXACT_CAUSE' and not c['reasons'] and not c['voice_overlap'] and kind in A.CLASSES and (mat is not None or kind in ('wind','ambient','precipitation','residual_water')):
            narrowed=dict(ed,cues=[c]);
            for aid,z in sorted(catalog.items()):
                if z['class']!=kind or z['material']!=mat:continue
                bind=A.bind(narrowed,catalog,[dict(cue=c['id'],asset=aid,asset_offset_samples=z['onset_sample'])])[0]
                options.append(dict(asset=aid,source=z['blob'],rights=z['rights'],offset_samples=z['onset_sample'],binding=bind,status='HOLD_REQUIRED_DELIVERY_ATTRIBUTION' if bind['attribution_requirement']['text'] is not None else 'CURRENT_RIGHTS_LISTENING_CANDIDATE' if approved[aid] and bind['status']=='CANDIDATE_LOCAL_BINDING' else 'HOLD_SOURCE_CLEARANCE_OR_PCM'))
            status='EXPLICIT_ASSIGNMENT_REVIEW_REQUIRED' if any(o['status']=='CURRENT_RIGHTS_LISTENING_CANDIDATE' for o in options) else 'HOLD_REQUIRED_DELIVERY_ATTRIBUTION' if any(o['status']=='HOLD_REQUIRED_DELIVERY_ATTRIBUTION' for o in options) else 'ACQUIRE_OR_CLEAR_EXACT_LOCAL_ASSET'
            key=(kind,mat,status);g=groups.setdefault(key,dict(class_=kind,material=mat,status=status,cues=[],minimum_post_onset_samples=0,rights='exact perpetual worldwide commercial synchronization/distribution and attribution evidence; owner rights plus independent full-asset listening',action='explicitly choose/review existing exact local candidate; no automatic assignment' if status=='EXPLICIT_ASSIGNMENT_REVIEW_REQUIRED' else 'exact required delivery attribution unavailable; supply a genuinely cleared alternative or wait for verified delivery fulfillment' if status=='HOLD_REQUIRED_DELIVERY_ATTRIBUTION' else 'supply or independently clear an authorized existing local nonmusical, nonvoice source; no automatic fetch or spend'))
            g['cues'].append(c['id']);g['minimum_post_onset_samples']=max(g['minimum_post_onset_samples'],b-a)
        else:status='HOLD_CAUSAL_MATERIAL_OR_PROTECTED_VOICE_NO_ACQUISITION'
        base.update(status=status,options=options,reasons=c['reasons']);rows.append(base)
    need(len(by)==len(rows),'duplicate editorial cue')
    unresolved=[dict(domain=k,record=x) for k in ('source_events','object_events','environment','unheard','voice_slots') for x in ed[k] if k!='source_events' or x['status']!='NO_INTRINSIC_CUE']
    need(Manifest(live.path,project=live.project,trust=live.trust).d==live.d and before==SM.security_closure(live,ids),'procurement source changed during replay')
    return dict(format=RULES,authority='EXACT_NATIVE_CUE_LOCAL_ACQUISITION_AND_CLEARANCE_WORK_ORDERS_ONLY',inputs={i:SR.pin(live,i) for i in ids},native_ids=native_ids,inventory=inv[0][0] if inv else None,editorial_sha256=RS.SG.digest(ed),sample_rate=48000,samples_per_channel=ed['samples_per_channel'],catalog=list(catalog.values()),rows=rows,groups=list(groups.values()),unresolved=unresolved,source_permission_current=scope,provider_authorized=False,production_eligible=False,media_created=False)

def request(m,ids,choices):
    """Exact EXPLICIT assignment payload for existing reviewed binding. No
    registration/write/signing; owner signs exact current sound-plan verdict,
    then independent reviewer signs source semantic decisions. Legacy file
    review remains a separate existing workflow; no new source root needed.
    No draft artifact becomes authority for production.
    """
    d=build(m,ids);rows={r['cue']:r for r in d['rows']};catalog={z['id']:z for z in d['catalog']};need(type(choices) is list and len(choices)<=len(rows) and d['source_permission_current'],'exact current source permission/assignment list required')
    use={};assets={};source_ids=set(d['native_ids'])
    for q in choices:
        A.exact(q,'cue asset','explicit selection');c,aid=q['cue'],q['asset'];need(c in rows and c not in use,'missing/phantom/duplicate exact cue')
        hit=[x for x in rows[c]['options'] if x['asset']==aid and x['status']=='CURRENT_RIGHTS_LISTENING_CANDIDATE'];need(len(hit)==1,'selected audio lacks exact causal/material/rights/listening/offset proof')
        z=catalog[aid];assets[aid]={k:z[k] for k in RS.ASSET_FIELDS};use[c]=dict(cue=c,asset=aid,asset_offset_samples=z['onset_sample']);source_ids.update([z['blob']['id'],z['rights']['id'],z['rights_record']['proof']['id']])
    pending=[r['cue'] for r in d['rows'] if r['cue'] not in use]
    q=dict(format=RS.REQUEST,editorial_sha256=d['editorial_sha256'],assets=list(assets.values()),assignments=list(use.values()));selected=sorted(source_ids)
    from finish import sound_review_handoff as H
    carrier,ed,cat,rows,payload=H.source_plan(m,selected,q)
    return dict(format='sound-procurement-request-handoff-2',request=q,source_ids=selected,unassigned=pending,unresolved=d['unresolved'],late_owner_review=dict(carrier=SR.pin(m,carrier),gate=H.ASSIGN,rule_version=H.RULES,evidence=H.assignment_row(payload)),authority='UNSIGNED_REQUEST_PAYLOAD_ONLY_OWNER_ACTUAL_MANIFEST_SIGNATURE_THEN_INDEPENDENT_SEMANTIC_REVIEW_NO_NEW_SOURCE_ROOT',production_eligible=False,provider_authorized=False)

def gate(c):
    from finish import performance_record as PR
    def row(v,msg,kind='measured'):
        r=PR.row(c,'PROC-SFX-01',v,msg,kind);r['evidence'].update(checker='finish/sound_procurement.py',checker_version=RULES);return r
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a['draft'],'procurement must remain diagnostic')
        ids=[p['id'] for p in a['parents'] if S[p['id']][0]['kind']!='code'];need(build(m,ids)==WG.read(c.file),'exact procurement plan differs from replay');need(WG.snapshot(c)[1]==S,'procurement lineage changed')
        return [row('PASS','exact selected native editorial and bounded local source inventory acquisition requirements'),row('NEEDS REVIEW','explicit local source acquisition, independent clearance and semantic cue assignment; no generated audio or release','declared')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
CLEARANCE_RULE='sound-procurement-source-clearance-2'
def clearance_gate(c):
    """Independently replay actual current clearance for each requested cue.
    A candidate is not a selection, an acoustic verdict or a mixed sound.
    No provider/media launch; all existing local rights/listening signatures
    must remain valid against the current documentary source scope.
    """
    from finish import performance_record as PR
    def row(v,unit,msg):
        r=PR.row(c,'PROC-SFX-02',v,msg,'measured' if v in ('PASS','FAIL') else 'declared')
        r.update(entity=unit,units=[unit] if v=='PASS' else [],missing_units=[] if v=='PASS' else [unit])
        r['evidence'].update(checker='finish/sound_procurement.py',checker_version=CLEARANCE_RULE);return r
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a['draft'],'procurement clearance only on exact diagnostic request')
        ids=[p['id'] for p in a['parents'] if S[p['id']][0]['kind']!='code'];d=build(m,ids)
        need(d==WG.read(c.file),'stale or substituted procurement roster')
        out=[];cat={x['id']:x for x in d['catalog']}
        out.append(row('PASS' if m.source_ok() else 'NEEDS REVIEW','source','Current exact owner source grant' if m.source_ok() else 'Owner source permission missing or stale'))
        for q in d['rows']:
            candidates=[o for o in q['options'] if o['status']=='CURRENT_RIGHTS_LISTENING_CANDIDATE']
            valid=[]
            for o in candidates:
                z=cat[o['asset']]
                need(A.verify_source_reviews(m,{k:z[k] for k in RS.ASSET_FIELDS}),'candidate documentary/independent listening changed')
                valid.append(o['asset'])
            out.append(row('PASS' if valid else 'NEEDS REVIEW',q['cue'],
                'Exact local documentary clearance and full independent listening for '+', '.join(valid)+'; assignment still requires review' if valid else 'Required exact delivery attribution is unfulfilled; source rights/listening cannot waive it' if q['status']=='HOLD_REQUIRED_DELIVERY_ATTRIBUTION' else 'No independently cleared exact local asset for this cue; acquisition/causal/voice hold remains'))
        for i,u in enumerate(d['unresolved']):
            out.append(row('NEEDS REVIEW','unresolved:'+str(i),'Unresolved '+u['domain']+' obligation; clearance cannot waive physical or acoustic evidence'))
        need(WG.snapshot(c)[1]==S and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'source or approval changed during clearance')
        return out
    except (Exception,SystemExit) as e:return [row('FAIL',c.id,str(e))]

REGISTRY=[dict(id='PROC-SFX-01',family='sound-procurement',purpose='exact source-native cue work and explicit local rights/listening acquisition; no sound creation',applies_to=['studio','sound-cue'],inputs=['sound-plan-2',INVENTORY,KIND],unit='item',tolerance='exact immutable native/source clock and local asset',tolerance_source='current independent source, native event and original licensed bytes',department='sound',severity='blocking',checker='finish/sound_procurement.py:gate',controls=['sound_procurement:test_actual_native_local_handoff'],faults=['sound_procurement:test_actual_missing_or_stale_source'])]


def stage(m,root,project,selected,guards,output,declared,*,code_only=True):
    from finish import production_cel_worker as CW,production_cels as PC,art_dispatch as AD
    need(type(code_only) is bool,'explicit metadata mode')
    if code_only:
        need(output is None,'code-only preview cannot target output');return dict(format=RULES,authority='CODE_ONLY_NO_OUTPUT')
    need(type(declared) is dict and set(declared)=={'id','kind','path'} and declared['kind']==KIND and declared['path']==PATH and AD.ident(declared['id']),'exact procurement output declaration')
    hits=[s for s in project['stages'] if declared['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(hits)==1 and hits[0].get('run')==['{py}',COMMAND,'sound-procurement'] and hits[0].get('diagnostic') is True and hits[0]['makes']==[declared],'procurement must remain exact diagnostic metadata')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    need({i for i in selected if rec[i][1]['kind']!='code'}==set(hits[0]['inputs']),'selected procurement roles differ')
    d=build(live,selected)
    def fresh():
        again,ctx,rows=CW.selected_tree(live,root,project,selected,guards);need(rows==rec and again.d==live.d,'exact procurement selected/guard/source proof changed')
    fresh();raw=W.canon(d)+b'\n';W.atomic_output(p,{PATH:raw});f=p/PATH
    try:fresh();need(f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw),'procurement output changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,authority='DIAGNOSTIC_METADATA_ONLY_NO_AUDIO',output=dict(**declared,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],provider_authorized=False,production_release=False)

REGISTRY.append(dict(id="PROC-SFX-02",family="sound-procurement",department="sound",purpose="exact current local candidate documentary clearance and listening per native cue",applies_to=["studio","sound-cue"],checker="finish/sound_procurement.py:clearance_gate",inputs=[KIND,"local-sfx-source"],unit="sound-cue",tolerance="exact source/version, causal cue, current distinct signed rights and listening",tolerance_source="independent current source receipt; no assignment or mix",severity="blocking",controls=["sound_procurement:test_clearance_exact_candidate"],faults=["sound_procurement:test_clearance_stale_or_unapproved","sound_procurement:test_attribution_condition_survives_signed_source_clearance"]))
