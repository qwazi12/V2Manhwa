"""Separate approved-input optical qualification, never adoption of a draft.

M0 forbids a draft anywhere in selected OR guarded ancestry. The private
optical candidate is only a comparison, not a source. A future independently
enrolled production optical executor must rebuild from approved-only native
source, and a separate observer must review the actual resulting frames.
No current production executor or observer is enrolled. This module compiles
and joins their exact typed evidence; it does not render or mux.
"""
from pathlib import Path
from types import MappingProxyType
from finish import production_cels as PC,production_cel_worker as CW
from render import worker as RW,depth_rank_consumer as D,raster_provenance as RPV
from film import semantic_on_record as SEM,semantic_frame_scope as FS
from studio import media_authority as MA
from world import background_plan as B
RULES='production-optical-qualification-1'
MODE='production-optical-qualification'
KIND=MODE
SOURCE='production-optical-source-proof'
EXECUTION='production-optical-render-execution'
REVIEW='production-optical-independent-review'
RULE='POQ-01';HOLD='POQ-02'
PATH='production-optical-qualification.json'
CAPABILITIES=MappingProxyType({
    SOURCE:dict(gate='independent-optical-production-source',version='production-optical-upstream-2',rule='POS-SOURCE',checker='render/optical_production.py',owner_gate='production-optical-source-owner',reviewer_gate='production-optical-source-reviewer'),
    EXECUTION:dict(gate='independent-optical-production-execution',version='production-optical-upstream-2',rule='POS-EXEC',checker='render/optical_production.py',owner_gate='production-optical-execution-owner',reviewer_gate='production-optical-execution-reviewer'),
    REVIEW:dict(gate='independent-optical-production-review',version='production-optical-review-1',rule='POR-REVIEW',checker='render/optical_review.py',owner_gate='production-optical-final-owner',reviewer_gate='production-optical-final-reviewer'),
})
need=PC.need
ROLES=['renderrequest','bloodshotlayers','plan-2','shot-plan',SOURCE,EXECUTION,REVIEW]
SOURCE_UNITS=('actor-identity-depth-and-occlusion','base-environment-receiver-and-hidden-underpaint','effect-source-state-and-causality','style-material-palette-light-and-alpha','independent-composite-depth-order')

def declaration(o):
    need(isinstance(o,dict) and set(o)=={'id','kind','path'} and isinstance(o['id'],str) and o['id'] and o['kind']==KIND and o['path']==PATH,'exact production optical qualification declaration')

def no_drafts(rec):
    need(all(a.get('draft') is False for _,a in rec.values()),'draft selected or guarded ancestor cannot qualify; re-execute from approved current inputs')
    need(not any(a['kind'] in ('optical-render-candidate','optical-successor-provider','native-optical-raster','native-optical-pixel-review','environment-depth-ranked-ledger','depth-ranked-render-candidate','depth-ranked-layer-ledger') for _,a in rec.values()),'private optical comparison cannot be a production dependency')

def expected(q,F,plan,shots):
    """Independently derive every frame and source/sequence unit owed."""
    rows=RW.roster(q,F['movement']);out={};sem=[]
    prepared=FS.prepare(F['layerplan'],F['movement'],F['camera'])
    for r,frames in sorted(rows.items(),key=lambda x:int(x[0])):
        rate=int(r)
        for f in frames:
            g=FS.frame_scope(prepared,rate,f['n'])
            PC.wait(not g['unresolved_geometry'],'unresolved independent per-part actor geometry at '+r+'/'+str(f['n']))
            out[r,f['n']]=dict(rate=r,**f,units=list(SOURCE_UNITS),frame_scope_sha256=B.digest(g),owed_part_units=sorted(x['id'] for x in g['owed']))
        sem += [dict(x,id=f'{rate}/{x["id"]}') for x in SEM.scope(plan,shots,q,F['movement'],rate)]
        ag=FS.aggregate(prepared,rate);PC.wait(not ag['unresolved'],'unresolved independent sequence geometry')
        sem += [dict(x,rate=rate,id=str(rate)+'/'+x['id']) for x in ag['groups']]
    need(len({x['id'] for x in sem})==len(sem) and bool(out) and bool(sem),'duplicate/missing independent optical sequence units')
    return out,sem

def observation_set(expected,actual):
    need(isinstance(actual,list) and [x.get('id') for x in actual]==sorted(expected),'missing, duplicate or foreign observation unit')
    for x in actual:
        PC.keys(x,'id scope_sha256 verdict evidence_sha256','independent optical observation')
        need(x['scope_sha256']==B.digest(expected[x['id']]) and PC.hx(x['evidence_sha256']),'stale observation scope or evidence')
        need(x['verdict'] in ('PASS','FAIL','NEEDS REVIEW'),'unknown optical verdict')
        need(x['verdict']!='FAIL','independent observed production optical failure '+x['id'])
        PC.wait(x['verdict']=='PASS','independent optical evidence unresolved '+x['id'])

def join(refs,q,F,rows,sem,source,execution,review):
    """Pure exact content/clock/authorization join. Does not certify supplied
    records. Production caller must independently prove current evidence gates."""
    qr,base,pr,sr,source_ref,exec_ref,review_ref=refs
    need([x['kind'] for x in refs]==ROLES,'wrong production qualification source roles')
    PC.keys(source,'format request baseline plan shots frames authority','approved native optical source proof')
    need(source['format']==SOURCE+'-1' and source['request']==qr and source['baseline']==base and source['plan']==pr and source['shots']==sr and source['authority']=='INDEPENDENT_APPROVED_NATIVE_OPTICAL_SOURCE_ONLY','foreign source proof')
    PC.keys(execution,'format request source frames runtime_sha256 authority','production optical execution')
    need(execution['format']==EXECUTION+'-1' and execution['request']==qr and execution['source']==source_ref and execution['authority']=='ACTUAL_APPROVED_INPUT_OPTICAL_EXECUTION_ONLY' and PC.hx(execution['runtime_sha256']),'wrong/fake execution authority')
    PC.keys(review,'format request source execution frame_observations sequence_observations authority','independent optical review')
    need(review['format']==REVIEW+'-1' and review['request']==qr and review['source']==source_ref and review['execution']==exec_ref and review['authority']=='INDEPENDENT_ACTUAL_PRODUCTION_OPTICAL_REVIEW_ONLY','foreign review')
    need(all(isinstance(a,list) and len(a)==len(rows) for a in (source['frames'],execution['frames'],review['frame_observations'])),'incomplete exact production source/execution/review frame roster')
    attestation_kinds={s['attestation']['kind'] for s in source['frames']}
    need(len(attestation_kinds)==1 and attestation_kinds<= {'production-optical-frame-attestation','production-optical-frame-attestation-request'},'mixed or foreign exact native optical frame attestation roles')
    attestation_kind=next(iter(attestation_kinds))
    result=[];by_tick={};light_ids=set();attestation_ids=set()
    for (rate,n),s,e,r in zip(rows,source['frames'],execution['frames'],review['frame_observations']):
        w=rows[rate,n];clock={k:w[k] for k in ('rate','n','i','shot','time','t_ns')}
        PC.keys(s,'clock baseline_frame_sha256 approved_frame_sha256 frame_scope_sha256 source_evidence raw attestation occlusion physical_light','source frame')
        need([s[k]['kind'] for k in ('raw','attestation','occlusion','physical_light')]==['production-optical-source-frame',attestation_kind,'native-occlusion-observation','optical-physical-light-proof'],'foreign approved optical frame roles')
        from render import optical_metric_proof as MP
        MP.exact_pin(s['attestation']);need(s['attestation']['id'] not in attestation_ids,'reused optical frame attestation');attestation_ids.add(s['attestation']['id'])
        MP.exact_pin(s['physical_light']);need(s['physical_light']['id'] not in light_ids,'reused physical-light frame proof');light_ids.add(s['physical_light']['id'])
        need(s['clock']==clock and s['frame_scope_sha256']==w['frame_scope_sha256'] and all(PC.hx(s[k]) for k in ('baseline_frame_sha256','approved_frame_sha256')),'stale optical receiver/actor/source or clock')
        expected_source={i:dict(clock=clock,requirement=i,frame_scope_sha256=w['frame_scope_sha256'],baseline_frame_sha256=s['baseline_frame_sha256'],approved_frame_sha256=s['approved_frame_sha256']) for i in SOURCE_UNITS}
        observation_set(expected_source,s['source_evidence'])
        PC.keys(e,'clock image_sha256 decoded_rgba_sha256 decoded_bgr_sha256 path bytes width height source_frame_sha256','actual execution frame')
        need(e['clock']==clock and e['decoded_rgba_sha256']==s['approved_frame_sha256'] and e['source_frame_sha256']==B.digest(s) and e['path']==f'{rate}/f{n}.png' and [e['width'],e['height']]==q['size'] and type(e['bytes']) is int and e['bytes']>0 and all(PC.hx(e[k]) for k in ('image_sha256','decoded_bgr_sha256')),'foreign final candidate pixel/clock or source mismatch')
        tick=(w['shot'],w['i']);need(tick not in by_tick or by_tick[tick]==e['decoded_rgba_sha256'],'same native tick output differs across rates');by_tick[tick]=e['decoded_rgba_sha256']
        PC.keys(r,'clock execution_frame_sha256 observations','actual frame review')
        need(r['clock']==clock and r['execution_frame_sha256']==B.digest(e),'review belongs to other decoded pixels/frame')
        units=['full-frame-optical-pixel-and-semantic']+w['owed_part_units']
        need(len(set(units))==len(units),'duplicate optical frame part review units')
        observation_set({i:dict(clock=clock,unit=i,execution_frame_sha256=B.digest(e),frame_scope_sha256=w['frame_scope_sha256']) for i in units},r['observations'])
        result.append(dict(**clock,source_frame_sha256=B.digest(s),execution_frame_sha256=B.digest(e),review_frame_sha256=B.digest(r),decoded_rgba_sha256=e['decoded_rgba_sha256']))
    observation_set({x['id']:dict(scope=x,execution=exec_ref,source=source_ref) for x in sem},review['sequence_observations'])
    return dict(format=RULES,request=qr,baseline=base,plan=pr,shots=sr,source=source_ref,execution=exec_ref,review=review_ref,frames=result,sequence_scope_sha256=B.digest(sem),authority='QUALIFIED_CURRENT_APPROVED_INPUT_TECHNICAL_SOURCE_ONLY',release_authority=False)

def auth(m,project,o):
    MA.active(MODE);MA.require(m,project,MODE,o);declaration(o)
def prepare(m,root,project,selected,guards,o):
    auth(m,project,o)
    hits=[s for s in project['stages'] if s.get('makes')==[o] and s.get('run')==['{py}','render/optical_qualification.py',MODE] and not s.get('diagnostic')]
    need(len(hits)==1 and hits[0]['inputs']==list(selected),'wrong exact approved optical qualification scope')
    live,c,rec=CW.selected_tree(m,root,project,selected,guards);no_drafts(rec)
    need([rec[i][1]['kind'] for i in selected]==ROLES and all(rec[i][1]['kind']=='code' for i in guards),'exact approved production optical source roles required')
    qi,bi,pi,si,ai,ei,vi=selected
    # Actual non-draft source execution/observer will have independent gates,
    # not-built in shipped policy. No detached approval can replace them.
    PC.approved(c,live,[*selected,*guards])
    q,F=D.verified_request(live,c,rec,qi);plan=RPV.jd(rec,pi);shots=RPV.jd(rec,si)
    need(qi in PC.selected(rec[bi][1]) and PC.selected(rec[ai][1])[:4]==selected[:4] and PC.selected(rec[ei][1])[:2]==[qi,ai] and PC.selected(rec[vi][1])[:3]==[qi,ai,ei],'production optical selected source lineage differs')
    rows,sem=expected(q,F,plan,shots);refs=[PC.pin(rec[i][1]) for i in selected]
    doc=join(refs,q,F,rows,sem,*[RPV.jd(rec[i]) for i in (ai,ei,vi)])
    # Exact code-owned enrollment per missing independent capability. No
    # project-supplied checker, no generic PASS, no draft evidence.
    verify_capabilities(live,rec,[ai,ei,vi],doc)
    auth(live,project,o);CW.snapshot_same(live,c,rec,selected,guards)
    return live,rec,doc

def verify_capabilities(m,rec,ids,doc):
    from studio import gateset as G,policy as P,source_review_identity as SRI
    from studio.art_terminal_verifier import signed
    for i,k in zip(ids,(SOURCE,EXECUTION,REVIEW)):
        a=rec[i][1];e=CAPABILITIES.get(k)
        PC.wait(e is not None,'actual independent '+k+' capability not enrolled')
        PC.keys(e,'gate version rule checker owner_gate reviewer_gate','enrolled production capability')
        PC.wait(P.POLICY['gates'].get(k,{}).get(e['gate'])==e['version'] and e['version']!='not-built','independent production capability route unavailable')
        gates=P.POLICY['gates'][k];humans=P.POLICY['human'];signers=[]
        for field,role in (('owner_gate','owner'),('reviewer_gate','reviewer')):
            g=e[field];rv=gates.get(g)
            PC.wait(rv and rv!='not-built' and humans.get(g)==role,'independent production '+role+' approval route unavailable')
            v=m.verdict(i,g,rv);PC.wait(v and v.get('verdict')=='PASS' and v.get('key_id'),'exact current signed production '+role+' review missing')
            signers.append(signed(m,a,g,rv,role)['key_id'])
        SRI.apart(signers[1],signers[0])
        rr=G.witness_rows(m,i,a['version'],a['fp'],e['gate'],e['version'])
        PC.wait(rr and all(x['verdict']=='PASS' for x in rr),'actual current independent capability witness absent or incomplete')
        hits=[x for x in rr if x['rule']==e['rule'] and x.get('evidence',{}).get('checker')==e['checker'] and x['evidence'].get('kind')=='measured']
        PC.wait(len(hits)==1 and hits[0]['observed']=='exact independent complete source proof sha256='+a['sha256'],'wrong independent complete source proof witness')


def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'no exact approved source access for production optical qualification')
    auth(m,project,declared);live,rec,d=prepare(m,root,project,selected,guards,declared)
    from motion import worker as MW
    from render import native_raster_worker as W,proof_on_record as P
    p=CW.attempt_folder(m,output);raw=MW.canon(d)+b'\n';auth(live,project,declared);f=W.atomic_stage(live,p,PATH,raw)
    _,again,doc=prepare(live,root,project,selected,guards,declared)
    need(again==rec and PC.same(d,doc) and P.sha(f.read_bytes())==P.sha(raw),'qualification changed before publish')
    return dict(format=RULES,mode=MODE,output=declared|{'sha256':P.sha(raw)},selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],production_eligible=False,authority='QUALIFIED_CURRENT_APPROVED_INPUT_TECHNICAL_SOURCE_ONLY')

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def finding(rule,v,msg):
        return dict(rule=rule,verdict=v,entity=c.id,shot='all',frames=None,unit='candidate-execution',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='actual non-draft approved native source, execution and complete independent frame/sequence review',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker='render/optical_qualification.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        MA.active(MODE);o=[v for s in c.project['stages'] for v in s.get('makes',[]) if v['id']==c.id];need(len(o)==1 and a.get('draft') is False,'wrong qualification output')
        m,rec,d=prepare(c.m,c.root,c.project,PC.selected(a),PC.guarded(a),o[0])
        from render import proof_on_record as P
        f=Path(c.file).resolve();raw=P.safe_bytes(f,P.MAX_JSON);need(f==m.file(c.id).resolve() and P.sha(raw)==a['sha256'] and PC.same(P.json_bytes(raw),d),'production optical qualification differs from exact independent replay')
        return [finding(RULE,'PASS','exact current approved-only optical technical source, execution and complete independent review; no film/release authority')]
    except (PC.Hold,MA.Refused) as e:return [finding(HOLD,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [finding(RULE,'FAIL',str(e)[:300])]
REGISTRY=[
 dict(id=RULE,token='RULE',family='render',department='render',purpose='exact approved-only production optical source, execution and independent review',applies_to=['studio','frame'],checker='render/optical_qualification.py:gate',inputs=[KIND,SOURCE,EXECUTION,REVIEW],unit='candidate-execution',tolerance='no draft ancestry or missing/wrong independent scope or decoded pixel evidence',tolerance_source='approved current source and independent final frame/sequence review',severity='blocking',controls=['optical_qualification:test_complete_join'],faults=['optical_qualification:test_bad_join','optical_qualification:test_draft_ancestry','optical_review_identity:test_registered_production_review_owner_not_reviewer']),
 dict(id=HOLD,token='HOLD',family='render',department='render',purpose='production optical executor, independent final review and mux integration must be enrolled',applies_to=['studio'],checker='render/optical_qualification.py:gate',inputs=[KIND],unit='candidate-execution',tolerance='actual independent capability never assumed',tolerance_source='registered production evidence gates',severity='blocking',controls=['optical_qualification:test_complete_join'],faults=['optical_qualification:test_no_scope'])]
