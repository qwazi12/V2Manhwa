"""Derived exact native calibrated reference topology request.

Current independently approved calibrated source views are inputs, not
invented images or renderer depth. Reverify their current signed observation
payloads and pose/receiver/clock identity. Author/reviewer may sign a measured
closed topology on this derived request without a new late raw source root.
Actual independent pixel observations, base receiver replay and calibrated
metric verification remain mandatory at existing live source/REF gates.
"""
from pathlib import Path
from finish import production_cels as PC,production_cel_worker as CW
from render import optical_calibrated_acquisition as CA,native_environment_package as NEP
from world import native_layout_authoring as NLA,background_plan as B
from motion import worker as W
from studio.art_terminal_verifier import signed
from manifest import Manifest
KIND=CA.REF_REQUEST;RULES=KIND+'-1';WORKER='render/optical_calibrated_reference_request.py'
OWNER=KIND+'-owner';REVIEW=KIND+'-review';OWNER_RULE=OWNER+'-1';REVIEW_RULE=REVIEW+'-1';PACKET=KIND+'-response-1'
need=PC.need;wait=PC.wait

def declaration(id,fps,shot,i,logical):
    o=dict(id=id,kind=KIND,path=f'optical-calibrated-reference-requests/{id}.json',fps=fps,shot=shot,frames=[i,i],logical=logical)
    CA.declaration(CA.REF,dict(o,kind=CA.REF,path=f'optical-calibration/{id}.json'))
    return o

def check(o):
    need(o==declaration(o['id'],o['fps'],o['shot'],o['frames'][0],o['logical']),'exact scoped native calibrated reference request')
    return o
def source_roles(kinds):
    CA.roles(CA.REF,[*kinds,KIND])

def context(m,c,rec,ids,guards,o):
    check(o);CA.Q.no_drafts(rec);need(all(rec[i][1]['kind']=='code' for i in guards),'reference request guards must be code only')
    source_roles([rec[i][1]['kind'] for i in ids])
    try:g=NLA.grant(m)
    except NLA.Hold as e:raise PC.Hold(str(e)) from e
    PC.approved(c,m,[*ids,*guards]);pin=lambda i:PC.pin(rec[i][1]);read=lambda i:CA.read(rec,i)
    hits=[(s,a) for s in c.project['stages'] if o['id'] in s.get('inputs',[]) for a in s.get('makes',[]) if a['kind']==CA.REF]
    need(len(hits)==1,'exact one declared calibrated reference consumer')
    s,out=hits[0];CA.declaration(CA.REF,out)
    need(s.get('run')==['{py}',CA.WORKER,CA.REF] and not s.get('diagnostic') and s['inputs']==[*ids,o['id']] and all(out[k]==o[k] for k in ('fps','shot','frames','logical')),'foreign exact native reference consumer')
    qi,pi,ri,ci,li,ca=ids[:6];base={k:pin(i) for k,i in zip(('request','package','raster','cel','plan','camera'),ids[:6])}
    pkg=read(pi);need(NEP.source_scope(m,c,pi) and pkg['format']==NEP.FORMAT and pkg['inputs']['renderrequest']==base['request'],'foreign native environment package/reference')
    views={};reports={};seen=set();deliveries=set();clock=pose=receiver=design=None
    for vi in ids[6:]:
        a=rec[vi][1];vo=CA.declared(c,vi,CA.VIEW);parents=PC.selected(a);CA.roles(CA.VIEW,[rec[j][1]['kind'] for j in parents]);ji,di,ii=parents
        need(CA.scope_match(o,vo) and a.get('shot')==o['shot'] and a.get('frames')==o['frames'] and rec[ii][1]['kind']==CA.VIEW_REQUEST,'foreign native calibrated acquired view scope')
        producers=[s for s in c.project['stages'] if vo in s.get('makes',[])];need(len(producers)==1 and producers[0]['inputs']==parents,'foreign exact acquired view selected source')
        # Actual independent VIEW gate standing and current same-view signed
        # on-record source observation replay, no pixel decode in this request.
        PC.approved(c,m,[vi,ji,di,ii]);job,payload=CA.view_payload(m,c,rec,parents,vo)
        need(job['base']==base and job['layer']==o['logical'] and job['clock']['shot']==o['shot'] and job['clock']['i']==o['frames'][0] and job['clock']['fps']==o['fps'],'foreign exact acquired camera/pose/reference')
        if clock is None:clock,pose,receiver,design=job['clock'],job['source_pose_sha256'],job['receiver_scope_sha256'],job['design']
        need(job['clock']==clock and job['source_pose_sha256']==pose and job['receiver_scope_sha256']==receiver and job['design']==design and PC.hx(pose) and PC.hx(receiver),'acquired views do not share one exact held pose/material/receiver')
        need(a['sha256']==rec[di][1]['sha256'] and a['sha256'] not in seen and di not in deliveries,'duplicate/foreign actual calibrated source delivery view')
        vid=job['view'];need(vid==vo['view'] and vid not in views,'duplicate or foreign acquired viewpoint')
        deliveries.add(di);seen.add(a['sha256'])
        views[vid]=dict(source=pin(vi),matrix=job['proposed']['matrix'],size=job['proposed']['size']);reports[vid]=CA.view_report(job,payload)
    d=dict(format=RULES,request=o,output=out,inputs=[pin(i) for i in ids],source_grant=g,base=base,clock=clock,pose_sha256=pose,receiver_scope_sha256=receiver,design=design,views=views,reports=reports,authority='CURRENT_OBSERVED_VIEW_TOPOLOGY_REQUEST_ONLY',independent_actual_reference_verified=False,production_release=False)
    need(len(W.canon(d))<=32*1024*1024,'bounded exact calibrated view report roster')
    return d

def owner_evidence(p):
    need(len(W.canon(p))<=32*1024*1024,'bounded independent calibrated reference response')
    return [dict(rule=OWNER,verdict='PASS',observed='Current owner signed exact topology and measured reference response; actual receiver/source replay separate',packet=p)]
def reviewer_evidence(p):
    return [dict(rule=REVIEW,verdict='PASS',observed='Independent reviewer signed exact calibrated topology and reference response; actual live source verification mandatory',packet_sha256=W.sha(W.canon(p)))]
def reference_document(req,payload):
    PC.keys(payload,'topology reference_owner reference_reviewer','independently observed closed topology and reference geometry signatures')
    geom=CA.assemble_surface(req['views'],req['reports'],payload['topology'])
    d=dict(format=CA.REF+'-1',**req['base'],clock=req['clock'],layer=req['request']['logical'],**geom,capability=CA.RULES,owner=payload['reference_owner'],reviewer=payload['reference_reviewer'])
    return CA.MP.actor_reference_shape(d)
def response(m,c,rec,ids,o):
    a=rec[ids[-1]][1];req=CA.read(rec,ids[-1]);j=a['id']
    need(a['kind']==KIND and not a['draft'] and PC.selected(a)==ids[:-1],'exact selected native calibrated reference request')
    current=context(m,c,rec,ids[:-1],PC.guarded(a),req['request'])
    need(req==current and req['output']==o,'stale or foreign exact derived calibrated reference request')
    wait(m.verdict(j,OWNER,OWNER_RULE) is not None and m.verdict(j,REVIEW,REVIEW_RULE) is not None,'current independent owner/reviewer calibrated reference response required')
    ov=signed(m,a,OWNER,OWNER_RULE,'owner');rv=signed(m,a,REVIEW,REVIEW_RULE,'reviewer');ev=ov['evidence']
    need(type(ev) is list and len(ev)==1 and 'packet' in ev[0] and ev==owner_evidence(ev[0]['packet']),'exact current owner calibrated reference response missing')
    p=ev[0]['packet'];PC.keys(p,'format request output payload','independent calibrated reference response')
    need(p['format']==PACKET and p['request']==PC.pin(a) and p['output']==o and isinstance(p['payload'],dict),'foreign exact calibrated reference response')
    need(ov['by']==m.d['source']['by'] and ov['key_id']==m.d['source']['key_id'] and rv['evidence']==reviewer_evidence(p) and ov['by']!=rv['by'] and ov['key_id']!=rv['key_id'],'exact current owner/source/reviewer independence')
    # Original measured-reference signatures remain required over the actual
    # derived numeric topology; a packet signature alone is never enough.
    d=reference_document(req,p['payload']);CA.OP.signatures(m,d,CA.MP.reference_facts)
    for role,record in (('owner',ov),('reviewer',rv)):
        need(d[role]['signer']==record['by'] and d[role]['key_id']==record['key_id'],'measured reference geometry signer differs from exact current response authority')
    return p['payload']

def stage_metadata(m,root,project,ids,guards,output,declared,*,mode=KIND,code_only=True):
    need(mode==KIND and type(code_only) is bool,'exact metadata request mode')
    if code_only:need(output is None,'code-only request cannot stage metadata');return dict(format=RULES,production_release=False)
    check(declared);hits=[s for s in project['stages'] if s.get('makes')==[declared]]
    need(len(hits)==1 and hits[0]['run']==['{py}',WORKER,KIND] and not hits[0].get('diagnostic') and hits[0]['inputs']==list(ids),'actual derived native reference request producer required')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,ids,guards);d=context(live,c,rec,ids,guards,declared);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        now,cc,fresh=CW.selected_tree(live,root,project,ids,guards);need(fresh==rec and now.d['source']==live.d['source'] and f.read_bytes()==raw and context(now,cc,fresh,ids,guards,declared)==d,'current native reference request inputs changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(format=RULES,mode=mode,output={**declared,'sha256':W.sha(raw)},selected=d['inputs'],guards=[PC.pin(rec[i][1]) for i in guards],source_grant=d['source_grant'],production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return [dict(rule='OCA-REFERENCE-REQUEST-01',verdict=v,entity=c.id,shot=a.get('shot') or 'all',frames=a.get('frames'),unit='item',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='current exact independent reference request only, not observer or reference proof',evidence=dict(kind='measured' if v=='PASS' else 'declared',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);p,a=rec[c.id];d=CA.read(rec,c.id);o=check(d['request']);hits=[s for s in c.project['stages'] if s.get('makes')==[o]]
        need(a['id']==o['id'] and a['kind']==KIND and not a['draft'] and p==Path(c.file).resolve() and a.get('shot')==o['shot'] and a.get('frames')==o['frames'] and len(hits)==1 and not hits[0].get('diagnostic') and hits[0]['run']==['{py}',WORKER,KIND] and hits[0]['inputs']==PC.selected(a),'foreign actual reference request producer')
        rel=Path(a['path']);want=Path(o['path']);need((rel==want or (rel.parts[:2]==('.store',hits[0]['id']) and rel.parts[3:]==want.parts)) and p==m.root.resolve()/rel,'foreign reference request output path')
        need(d==context(m,c,rec,PC.selected(a),PC.guarded(a),o),'current independently rederived reference request differs')
        need(rec==PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id),'current reference request sources changed')
        return row('PASS','exact current source/clock/role request, independent signed measured topology and actual observer still required')
    except PC.Hold as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY=[dict(id='OCA-REFERENCE-REQUEST-01',family='render',department='quality',purpose='late derived calibrated observed source topology reference request',applies_to=['studio','frame'],checker=WORKER+':gate',inputs=[*CA.BASE,CA.VIEW],unit='item',tolerance='exact current source consent, posed calibrated views, closed measured topology and independent actual reference evidence',tolerance_source='current independently observed calibrated source-view proof and measured numeric correspondences',severity='blocking',controls=['optical_calibrated_reference_request:test_two_native_reference_source_cycles'],faults=['optical_calibrated_reference_request:test_two_native_reference_source_cycles'])]
