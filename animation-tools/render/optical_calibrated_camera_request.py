"""Derived native camera-pose authoring request; no pixels or camera claim.

A camera intention must be supplied AFTER current approved pose, actor art
and world controls are known. A raw root cannot safely sign those late fp
pins. The independent current owner and reviewer sign the derived request
on-record without adding a raw root. The actual calibrated JOB replays all
existing pose, projected receiver and approved art prerequisites under media
scope. Actual view acquisition/metric observation are still independently owed.
"""
from pathlib import Path
from finish import production_cels as PC,production_cel_worker as CW,cel_visual_review as CVR
from render import optical_calibrated_acquisition as CA,native_environment_package as NEP,native_raster_worker as NRW
from world import native_layout_authoring as NLA,background_plan as B,background_gate as BG
from motion import worker as W
from studio.art_terminal_verifier import signed
from manifest import Manifest
KIND=CA.CAMERA_REQUEST;RULES=KIND+'-1';WORKER='render/optical_calibrated_camera_request.py'
OWNER=KIND+'-owner';REVIEW=KIND+'-review';OWNER_RULE=OWNER+'-1';REVIEW_RULE=REVIEW+'-1';PACKET=KIND+'-response-1'
need=PC.need;wait=PC.wait

def declaration(id,fps,shot,i,logical,view):
    o=dict(id=id,kind=KIND,path=f'optical-calibrated-camera-requests/{id}.json',fps=fps,shot=shot,frames=[i,i],logical=logical,view=view)
    CA.declaration(CA.JOB,dict(o,kind=CA.JOB,path=f'optical-calibration/{id}.json'))
    return o

def check(o):
    need(o==declaration(o['id'],o['fps'],o['shot'],o['frames'][0],o['logical'],o['view']),'exact scoped calibrated camera request')
    return o

def source_roles(kinds):
    CA.roles(CA.JOB,[*kinds,KIND])

def context(m,c,rec,ids,guards,o):
    check(o);CA.Q.no_drafts(rec);need(all(rec[i][1]['kind']=='code' for i in guards),'camera request guards must be code only')
    source_roles([rec[i][1]['kind'] for i in ids]);qi,pi,ri,ci,li,ca,pack,layout=ids
    try:g=NLA.grant(m)
    except NLA.Hold as e:raise PC.Hold(str(e)) from e
    PC.approved(c,m,[*ids,*guards]);pin=lambda i:PC.pin(rec[i][1]);read=lambda i:CA.read(rec,i)
    hits=[(s,a) for s in c.project['stages'] if o['id'] in s.get('inputs',[]) for a in s.get('makes',[]) if a['kind']==CA.JOB]
    need(len(hits)==1,'exact one declared current calibrated camera job')
    s,out=hits[0];CA.declaration(CA.JOB,out)
    need(s.get('run')==['{py}',CA.WORKER,CA.JOB] and not s.get('diagnostic') and s['inputs']==[*ids,o['id']] and all(out[k]==o[k] for k in ('fps','shot','frames','logical','view')),'foreign exact native camera job/pose/view')
    need(NEP.source_scope(m,c,pi),'late camera request requires exact independently reviewed native environment package')
    pkg=read(pi)
    need(pkg['format']==NEP.FORMAT and pkg['inputs']['renderrequest']==pin(qi) and pkg['inputs']['background-layout']==pin(layout) and layout in PC.selected(rec[pi][1]),'foreign current environment layout package')
    q,F=CA.Q.D.verified_request(m,c,rec,qi)
    for key,j in (('layerplan',li),('camera',ca)):need(q['inputs'][key]['id']==j and j in PC.selected(rec[qi][1]) and NRW.M.N.norm(q['inputs'][key])==pin(j),'foreign exact native picture/camera')
    need(any(NRW.M.N.norm(x)==pin(pack) for x in q['inputs']['designs']),'foreign current approved actor design pack')
    # Independent exact returned-cel job, not inferred from painted pixels.
    roles={rec[i][1]['kind']:i for i in PC.selected(rec[ri][1])}
    need(len(roles)==len(PC.selected(rec[ri][1])) and set(roles)=={'renderrequest',PC.CEL_KIND,PC.RETURN_KIND} and roles['renderrequest']==qi and roles[PC.CEL_KIND]==ci,'foreign actor raster source pair')
    ret=roles[PC.RETURN_KIND];ji=CA.one(rec,PC.selected(rec[ret][1]),PC.JOB_KIND);js=read(ji);nod=PC.numeric_view(js);r=read(ret)
    need(r['format']==PC.RETURN_FORMAT and r['job_set']==pin(ji) and ci in PC.selected(rec[ret][1]),'foreign exact production return')
    j=CVR.job_for(rec[ci][1],nod)
    need(j['layer']==o['logical'] and j['design']==pin(pack) and sum(x['job']==j['id'] and x['cel']==pin(ci) for x in r['returns'])==1,'foreign current actor design/pose drawing')
    uses=[u for u in j['uses'] if (u['rate'],u['shot'],u['i'])==(str(o['fps']),o['shot'],o['frames'][0])]
    need(len(uses)==1,'foreign or duplicate requested native pose clock')
    frame=uses[0]['frame'];need(sum((u['n'],u['shot'],u['i'])==(frame,o['shot'],o['frames'][0]) for u in q['rates'][str(o['fps'])]['frames'])==1,'foreign actual delivery frame')
    for key,v in (('motion','movement'),('camera','camera'),('xsheet','xsheet'),('plan','layerplan')):
        need(js['inputs'][key]==NRW.M.N.norm(q['inputs'][v]),'foreign pose worker source ancestry')
    need({p['id']:p for p in js['packs'].values()}=={p['id']:NRW.M.N.norm(p) for p in q['inputs']['designs']},'foreign pose work order design roster')
    d=read(layout);need(d['parents']=={k:BG.pin(rec[q['inputs'][v]['id']][1]) for k,v in (('motion','movement'),('camera','camera'),('plan','layerplan'))},'foreign exact current layout/world source')
    # Construct finite source-authored world coordinates only. Never load an
    # RGB source plate, project its pixels, or decode any returned actor art.
    L=B.Layout(F['movement'],d,F['layerplan'],F['camera'],B.MotionClock.from_motion(F['movement']),B.export_rate(o['fps']),*q['size'])
    controls=CA.world_controls(L,o['shot'],o['frames'][0])
    return dict(format=RULES,request=o,output=out,inputs=[pin(i) for i in ids],source_grant=g,clock=CA.clock(o,frame),pose_sha256=B.digest(j),available_world_controls=controls,authority='CURRENT_PROPOSED_CALIBRATED_CAMERA_REQUEST_ONLY',independent_camera_observed=False,production_release=False)

def owner_evidence(p):
    need(len(W.canon(p))<=32*1024*1024,'bounded independent calibrated camera response')
    return [dict(rule=OWNER,verdict='PASS',observed='Current owner approved exact proposed camera and world controls, not actual calibration',packet=p)]
def reviewer_evidence(p):
    return [dict(rule=REVIEW,verdict='PASS',observed='Independent reviewer signed exact current proposal; real posed view and measured calibration mandatory',packet_sha256=W.sha(W.canon(p)))]
def response(m,c,rec,ids,o):
    a=rec[ids[-1]][1];req=CA.read(rec,ids[-1]);j=a['id']
    need(a['kind']==KIND and not a['draft'] and PC.selected(a)==ids[:-1],'exact selected current derived calibrated camera request')
    current=context(m,c,rec,ids[:-1],PC.guarded(a),req['request'])
    need(req==current and req['output']==o,'stale or foreign exact derived camera request')
    wait(m.verdict(j,OWNER,OWNER_RULE) is not None and m.verdict(j,REVIEW,REVIEW_RULE) is not None,'current independent owner/reviewer camera response required')
    ov=signed(m,a,OWNER,OWNER_RULE,'owner');rv=signed(m,a,REVIEW,REVIEW_RULE,'reviewer');ev=ov['evidence']
    need(type(ev) is list and len(ev)==1 and 'packet' in ev[0] and ev==owner_evidence(ev[0]['packet']),'exact current owner camera response missing')
    p=ev[0]['packet'];PC.keys(p,'format request output payload','independent proposed camera response')
    need(p['format']==PACKET and p['request']==PC.pin(a) and p['output']==o and isinstance(p['payload'],dict),'foreign exact native camera response')
    need(ov['by']==m.d['source']['by'] and ov['key_id']==m.d['source']['key_id'] and rv['evidence']==reviewer_evidence(p) and ov['by']!=rv['by'] and ov['key_id']!=rv['key_id'],'exact current owner/source/reviewer independence')
    CA.propose_camera(p['payload'],req['available_world_controls'])
    return p['payload']

def stage_metadata(m,root,project,ids,guards,output,declared,*,mode=KIND,code_only=True):
    need(mode==KIND and type(code_only) is bool,'exact metadata request mode')
    if code_only:need(output is None,'code-only request cannot stage metadata');return dict(format=RULES,production_release=False)
    check(declared);hits=[s for s in project['stages'] if s.get('makes')==[declared]]
    need(len(hits)==1 and hits[0]['run']==['{py}',WORKER,KIND] and not hits[0].get('diagnostic') and hits[0]['inputs']==list(ids),'actual derived native camera request producer required')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,ids,guards);d=context(live,c,rec,ids,guards,declared);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        now,cc,fresh=CW.selected_tree(live,root,project,ids,guards);need(fresh==rec and now.d['source']==live.d['source'] and f.read_bytes()==raw and context(now,cc,fresh,ids,guards,declared)==d,'current native camera request inputs changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(format=RULES,mode=mode,output={**declared,'sha256':W.sha(raw)},selected=d['inputs'],guards=[PC.pin(rec[i][1]) for i in guards],source_grant=d['source_grant'],production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return [dict(rule='OCA-CAMERA-REQUEST-01',verdict=v,entity=c.id,shot=a.get('shot') or 'all',frames=a.get('frames'),unit='item',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='current exact independent camera request only, not observer or calibration proof',evidence=dict(kind='measured' if v=='PASS' else 'declared',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);p,a=rec[c.id];d=CA.read(rec,c.id);o=check(d['request']);hits=[s for s in c.project['stages'] if s.get('makes')==[o]]
        need(a['id']==o['id'] and a['kind']==KIND and not a['draft'] and p==Path(c.file).resolve() and a.get('shot')==o['shot'] and a.get('frames')==o['frames'] and len(hits)==1 and not hits[0].get('diagnostic') and hits[0]['run']==['{py}',WORKER,KIND] and hits[0]['inputs']==PC.selected(a),'foreign actual camera request producer')
        rel=Path(a['path']);want=Path(o['path']);need((rel==want or (rel.parts[:2]==('.store',hits[0]['id']) and rel.parts[3:]==want.parts)) and p==m.root.resolve()/rel,'foreign camera request output path')
        need(d==context(m,c,rec,PC.selected(a),PC.guarded(a),o),'current independently rederived camera request differs')
        need(rec==PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id),'current camera request sources changed')
        return row('PASS','exact current source/clock/role request, independent signed proposed camera and actual observer still required')
    except PC.Hold as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY=[dict(id='OCA-CAMERA-REQUEST-01',family='render',department='quality',purpose='late derived current proposed calibrated camera view request',applies_to=['studio','frame'],checker=WORKER+':gate',inputs=[*CA.BASE,'asset-pack','approved-multiview-asset-pack','background-layout'],unit='item',tolerance='exact current source grant, native actor pose, world controls and intended consumer',tolerance_source='approved native source/pose, finite numeric world and current designed actor art',severity='blocking',controls=['optical_calibrated_camera_request:test_two_native_camera_source_cycles'],faults=['optical_calibrated_camera_request:test_two_native_camera_source_cycles'])]
