"""Native independently posed view: exact prior JOB and pre-consented delivery.

A new late metadata root would invalidate exact source grant and current JOB
fp. The native request binds the independently consented ORIGINAL delivery
and current calibrated camera work order; independent observer receipt is
signed on-record. This does not authorize new delivery roots, access pixels,
or turn a proposed camera into actual observed/triangulated source geometry.
"""
from pathlib import Path
from finish import production_cels as PC,production_cel_worker as CW
from render import optical_calibrated_acquisition as CA,optical_calibrated_camera_request as CR,native_environment_package as NEP
from world import native_layout_authoring as NLA,background_plan as B
from motion import worker as W
from studio.art_terminal_verifier import signed
from manifest import Manifest
KIND=CA.VIEW_REQUEST;RULES=KIND+'-1';WORKER='render/optical_calibrated_view_request.py'
OWNER=KIND+'-owner';REVIEW=KIND+'-review';OWNER_RULE=OWNER+'-1';REVIEW_RULE=REVIEW+'-1';PACKET=KIND+'-response-1'
DELIVERY_OWNER='calibrated-view-delivery-owner';DELIVERY_RULE='owner-1'
need=PC.need;wait=PC.wait

def declaration(id,fps,shot,i,logical,view):
    o=dict(id=id,kind=KIND,path=f'optical-calibrated-view-requests/{id}.json',fps=fps,shot=shot,frames=[i,i],logical=logical,view=view)
    CA.declaration(CA.VIEW,dict(o,kind=CA.VIEW,path=f'optical-calibration/{id}.png'))
    return o

def check(o):
    need(o==declaration(o['id'],o['fps'],o['shot'],o['frames'][0],o['logical'],o['view']),'exact scoped native calibrated view request')
    return o
def source_roles(kinds):
    need(kinds==[CA.JOB,CA.DELIVERY],'exact native calibrated job and original independently approved delivery')

def context(m,c,rec,ids,guards,o):
    check(o);CA.Q.no_drafts(rec);need(all(rec[i][1]['kind']=='code' for i in guards),'view request guards must be code only')
    source_roles([rec[i][1]['kind'] for i in ids]);ji,di=ids
    try:g=NLA.grant(m)
    except NLA.Hold as e:raise PC.Hold(str(e)) from e
    PC.approved(c,m,[*ids,*guards]);pin=lambda i:PC.pin(rec[i][1]);read=lambda i:CA.read(rec,i)
    hits=[(s,a) for s in c.project['stages'] if o['id'] in s.get('inputs',[]) for a in s.get('makes',[]) if a['kind']==CA.VIEW]
    need(len(hits)==1,'exact one declared independent calibrated source view consumer')
    s,out=hits[0];CA.declaration(CA.VIEW,out)
    need(s.get('run')==['{py}',CA.WORKER,CA.VIEW] and not s.get('diagnostic') and s['inputs']==[*ids,o['id']] and all(out[k]==o[k] for k in ('fps','shot','frames','logical','view')),'foreign exact calibrated posed view consumer')
    a=rec[ji][1];job=read(ji);jo=CA.declared(c,ji,CA.JOB);jparents=PC.selected(a)
    need(all(o[k]==jo[k] for k in ('fps','shot','frames','logical','view')) and a.get('shot')==o['shot'] and a.get('frames')==o['frames'],'foreign calibrated native job scope')
    producers=[s for s in c.project['stages'] if jo in s.get('makes',[])];need(len(producers)==1 and producers[0]['inputs']==jparents,'foreign exact camera job selected sources')
    CA.roles(CA.JOB,[rec[i][1]['kind'] for i in jparents]);need(rec[jparents[-1]][1]['kind']==CR.KIND,'native calibrated view requires current derived camera request')
    keys=('request','package','raster','cel','plan','camera')
    PC.keys(job['base'],' '.join(keys),'current posed camera base')
    need(job['format']==CA.JOB+'-1' and job['authority']=='PROPOSED_VIEW_NOT_ACQUIRED' and job['base']=={k:pin(i) for k,i in zip(keys,jparents[:6])},'foreign current native posed camera job')
    need(NEP.source_scope(m,c,jparents[1]),'native calibrated view request requires current native source package')
    # Current registered camera response is replayed as numeric metadata,
    # not by loading the actual source cover or picture for this pose.
    proposed=CR.response(m,c,rec,jparents,jo);request=read(jparents[-1])
    need(job['clock']==request['clock'] and job['source_pose_sha256']==request['pose_sha256'] and job['layer']==o['logical'] and job['view']==o['view'] and job['layout']==pin(jparents[7]) and job['design']==pin(jparents[6]),'stale calibrated camera/pose/source geometry')
    need(job['proposed']==CA.propose_camera(proposed,request['available_world_controls']) and PC.hx(job['receiver_scope_sha256']),'foreign proposed metric camera or receiver scope')
    # This request cannot authorize adding a late delivery. Verify independently
    # permitted current original source root and exact owner gate event.
    delivery=rec[di][1];need(not PC.selected(delivery) and not PC.guarded(delivery),'delivered calibrated source must be independently supplied original root, not derived renderer/art')
    roots=[x for x in m.d['source']['scope']['inputs'] if x['id']==di]
    need(len(roots)==1 and all(roots[0][k]==delivery[k] for k in ('id','kind','version','fp','sha256')),'original delivery absent from current exact source consent')
    wait(m.verdict(di,DELIVERY_OWNER,DELIVERY_RULE) is not None,'current independently permitted delivery owner approval required')
    dv=signed(m,delivery,DELIVERY_OWNER,DELIVERY_RULE,'owner')
    need(dv['by']==m.d['source']['by'] and dv['key_id']==m.d['source']['key_id'],'delivery owner does not match current source grant')
    need(not any(a['sha256']==delivery['sha256'] and a['kind'] in ('bloodshot-raster','production-cel','design-view-materialized','native-preview-rgba','native-preview-depth-map','native-preview-label-map','environment-layer-rgba') for i,(_,a) in rec.items() if i!=di),'delivery bytes equal known actor/renderer/proxy source')
    return dict(format=RULES,request=o,output=out,inputs=[pin(i) for i in ids],source_grant=g,clock=job['clock'],job_sha256=B.digest(job),delivery_owner_event=dv['event'],delivery_owner_evidence_sha256=W.sha(W.canon(dv['evidence'])),authority='CURRENT_INDEPENDENT_POSED_VIEW_OBSERVATION_REQUEST_ONLY',independent_observer_verified=False,production_release=False)

def owner_evidence(p):
    need(len(W.canon(p))<=32*1024*1024,'bounded independent calibrated view response')
    return [dict(rule=OWNER,verdict='PASS',observed='Current owner approved exact scoped independently delivered view response; observer verification separate',packet=p)]
def reviewer_evidence(p):
    return [dict(rule=REVIEW,verdict='PASS',observed='Independent reviewer signed exact current view response; actual independent calibrated source observation mandatory',packet_sha256=W.sha(W.canon(p)))]
def response(m,c,rec,ids,o):
    a=rec[ids[-1]][1];req=CA.read(rec,ids[-1]);j=a['id']
    need(a['kind']==KIND and not a['draft'] and PC.selected(a)==ids[:-1],'exact native selected calibrated view request')
    current=context(m,c,rec,ids[:-1],PC.guarded(a),req['request'])
    need(req==current and req['output']==o,'stale or foreign exact derived calibrated view request')
    wait(m.verdict(j,OWNER,OWNER_RULE) is not None and m.verdict(j,REVIEW,REVIEW_RULE) is not None,'current independent owner/reviewer calibrated view response required')
    ov=signed(m,a,OWNER,OWNER_RULE,'owner');rv=signed(m,a,REVIEW,REVIEW_RULE,'reviewer');ev=ov['evidence']
    need(type(ev) is list and len(ev)==1 and 'packet' in ev[0] and ev==owner_evidence(ev[0]['packet']),'exact current owner calibrated view response missing')
    p=ev[0]['packet'];PC.keys(p,'format request output payload','independent calibrated view response')
    need(p['format']==PACKET and p['request']==PC.pin(a) and p['output']==o and isinstance(p['payload'],dict),'foreign exact calibrated view response')
    need(ov['by']==m.d['source']['by'] and ov['key_id']==m.d['source']['key_id'] and rv['evidence']==reviewer_evidence(p) and ov['by']!=rv['by'] and ov['key_id']!=rv['key_id'],'exact current owner/source/reviewer independence')
    CA.view_report(CA.read(rec,ids[0]),p['payload'])
    return p['payload']

def stage_metadata(m,root,project,ids,guards,output,declared,*,mode=KIND,code_only=True):
    need(mode==KIND and type(code_only) is bool,'exact metadata request mode')
    if code_only:need(output is None,'code-only request cannot stage metadata');return dict(format=RULES,production_release=False)
    check(declared);hits=[s for s in project['stages'] if s.get('makes')==[declared]]
    need(len(hits)==1 and hits[0]['run']==['{py}',WORKER,KIND] and not hits[0].get('diagnostic') and hits[0]['inputs']==list(ids),'actual derived native view request producer required')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,ids,guards);d=context(live,c,rec,ids,guards,declared);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        now,cc,fresh=CW.selected_tree(live,root,project,ids,guards);need(fresh==rec and now.d['source']==live.d['source'] and f.read_bytes()==raw and context(now,cc,fresh,ids,guards,declared)==d,'current native view request inputs changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(format=RULES,mode=mode,output={**declared,'sha256':W.sha(raw)},selected=d['inputs'],guards=[PC.pin(rec[i][1]) for i in guards],source_grant=d['source_grant'],production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return [dict(rule='OCA-VIEW-REQUEST-01',verdict=v,entity=c.id,shot=a.get('shot') or 'all',frames=a.get('frames'),unit='item',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='current exact independent view request only, not observer or view proof',evidence=dict(kind='measured' if v=='PASS' else 'declared',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);p,a=rec[c.id];d=CA.read(rec,c.id);o=check(d['request']);hits=[s for s in c.project['stages'] if s.get('makes')==[o]]
        need(a['id']==o['id'] and a['kind']==KIND and not a['draft'] and p==Path(c.file).resolve() and a.get('shot')==o['shot'] and a.get('frames')==o['frames'] and len(hits)==1 and not hits[0].get('diagnostic') and hits[0]['run']==['{py}',WORKER,KIND] and hits[0]['inputs']==PC.selected(a),'foreign actual view request producer')
        rel=Path(a['path']);want=Path(o['path']);need((rel==want or (rel.parts[:2]==('.store',hits[0]['id']) and rel.parts[3:]==want.parts)) and p==m.root.resolve()/rel,'foreign view request output path')
        need(d==context(m,c,rec,PC.selected(a),PC.guarded(a),o),'current independently rederived view request differs')
        need(rec==PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id),'current view request sources changed')
        return row('PASS','exact current source/clock/role request, independent signed posed view and actual observer still required')
    except PC.Hold as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY=[dict(id='OCA-VIEW-REQUEST-01',family='render',department='quality',purpose='late derived calibrated source-view observation request',applies_to=['studio','frame'],checker=WORKER+':gate',inputs=[CA.JOB,CA.DELIVERY],unit='item',tolerance='exact current source consent, original delivery owner and calibrated native pose/view request',tolerance_source='current separately approved native camera and independent source delivery',severity='blocking',controls=['optical_calibrated_view_request:test_two_native_view_source_cycles'],faults=['optical_calibrated_view_request:test_two_native_view_source_cycles'])]
