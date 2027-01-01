"""Late native optical metric measurement work order (metadata only).

An independent signed response is recorded on the exact derived request,
not installed as a new raw source root after the source grant. Actual
environment/actor pixels, calibrated depth, observer receipts and any
actual optical source art are still independently verified downstream.
"""
from pathlib import Path
from finish import production_cels as PC,production_cel_worker as CW
from render import optical_metric_worker as M,native_environment_package as NEP
from world import native_layout_authoring as NLA
from motion import worker as W
from studio.art_terminal_verifier import signed
from manifest import Manifest
KIND='optical-metric-observation-request';RULES=KIND+'-1';WORKER='render/optical_metric_request.py'
OWNER=KIND+'-owner';REVIEW=KIND+'-review';OWNER_RULE=OWNER+'-1';REVIEW_RULE=REVIEW+'-1';PACKET=KIND+'-response-1'
MODES=(M.EV.OBS_KIND,M.N.COVER,M.N.DEPTH)
need=PC.need;wait=PC.wait

def declaration(id,fps,shot,i,logical):
    o=dict(id=id,kind=KIND,path=f'optical-metric-requests/{id}.json',fps=fps,shot=shot,frames=[i,i],logical=logical)
    M.declaration(M.EV.OBS_KIND,{**o,'kind':M.EV.OBS_KIND,'path':f'optical-metric/{id}.json'})
    return o

def check(o):
    need(o==declaration(o['id'],o['fps'],o['shot'],o['frames'][0],o['logical']),'exact scoped independent metric request declaration')
    return o

def source_roles(kinds):
    modes=[]
    for mode in MODES:
        try:M.roles(mode,[*kinds,KIND]);modes.append(mode)
        except (ValueError,TypeError,KeyError):pass
    need(len(modes)==1,'exact one native metric request source role roster')
    return modes[0]

def context(m,c,rec,ids,guards,o):
    check(o);M.Q.no_drafts(rec);need(all(rec[i][1]['kind']=='code' for i in guards),'metric request guards must be code only')
    try:g=NLA.grant(m)
    except NLA.Hold as e:raise PC.Hold(str(e)) from e
    PC.approved(c,m,[*ids,*guards])
    # Unique actual future output declaration determines the requested
    # observation kind/role. No arbitrary output supplied by a responder.
    hits=[(s,a) for s in c.project['stages'] if o['id'] in s.get('inputs',[]) for a in s.get('makes',[]) if a['kind'] in MODES]
    need(len(hits)==1,'exact one declared independent native metric consumer')
    s,p=hits[0];mode=p['kind'];M.declaration(mode,p)
    need(s.get('run')==['{py}',M.WORKER,mode] and not s.get('diagnostic') and s['inputs']==[*ids,o['id']] and all(p[k]==o[k] for k in ('fps','shot','frames','logical')),'foreign native metric consumer or exact clock/role')
    need(source_roles([rec[i][1]['kind'] for i in ids])==mode,'native metric consumer differs from selected source roles')
    qi=M.one(rec,ids,'renderrequest');pi=M.one(rec,ids,M.ER.KIND)
    need(NEP.source_scope(m,c,pi),'late native request requires exact independently reviewed native environment package')
    pin=lambda i:PC.pin(rec[i][1]);read=lambda i:M.RPV.jd(rec,i)
    q=read(qi);pkg=read(pi);need(pkg['format']==NEP.FORMAT and pkg['inputs']['renderrequest']==pin(qi),'foreign native source package')
    frames=[x for x in q['rates'][str(p['fps'])]['frames'] if (x['shot'],x['i'])==(p['shot'],p['frames'][0])]
    need(len(frames)==1,'missing requested native frame')
    if mode==M.EV.OBS_KIND:
        ri=M.one(rec,ids,M.EV.RAW_KIND);a=rec[ri][1]
        need(a['shot']==o['shot'] and a['frames']==o['frames'] and {qi,pi}<=set(PC.selected(a)),'foreign raw environment source native frame')
        # Native layer raster declaration carries rate/logical not persisted
        # in Manifest's generic frame fields. Verify its actual producer.
        from studio import role_output as RO
        d=RO.declared_output(c.project,ri,M.EV.RAW_KIND);M.declaration(M.EV.RAW_KIND,d)
        need(all(d[k]==o[k] for k in ('fps','shot','frames','logical')),'foreign exact raw environment layer rate/role')
        pr=M.refs(rec,ids,'prop-raster-request-set')
        if o['logical']!=M.EV.BACKGROUND:
            need(len(pr)==1 and pr[0] in PC.selected(a),'native prop-face request not same exact raw source')
        else:need(not pr,'foreign prop request on background')
    else:
        ri=M.one(rec,ids,'bloodshot-raster');a=rec[ri][1]
        roles={rec[i][1]['kind']:i for i in PC.selected(a)}
        need(len(roles)==len(PC.selected(a)) and set(roles)=={'renderrequest',PC.CEL_KIND,PC.RETURN_KIND} and roles['renderrequest']==qi,'foreign native actor raster source pair')
        ci,ri0=roles[PC.CEL_KIND],roles[PC.RETURN_KIND];ra=rec[ri0][1]
        js=M.one(rec,PC.selected(ra),PC.JOB_KIND);ret=read(ri0);jobset=read(js);PC.numeric_view(jobset)
        need(ret['format']==PC.RETURN_FORMAT and ret['job_set']==pin(js) and ci in PC.selected(ra),'foreign exact production cel return source')
        jobid=rec[ci][1]['draws']['item'];jobs=[v for v in jobset['jobs'] if v['id']==jobid]
        need(len(jobs)==1 and jobs[0]['layer']==o['logical'] and sum(x['cel']==pin(ci) and x['job']==jobid for x in ret['returns'])==1,'foreign exact native actor part')
        need(any((u['rate'],u['shot'],u['i'])==M.clock(p) for u in jobs[0]['uses']),'foreign native actor requested export clock')
        from render import native_raster_plan as NRP,optical_metric_proof as OMP
        # Derive every posed-reference role from the *current* raster pair
        # and render request; a same tick/layer is not the same drawing/camera.
        expected={}
        for key,kind in (('layerplan','picture-plan'),('camera','camera')):
            qpin=NRP.norm(q['inputs'][key]);j=qpin['id']
            need(j in PC.selected(rec[qi][1]) and j in rec and rec[j][1]['kind']==kind and PC.same(qpin,pin(j)),'foreign exact native render '+key)
            expected['plan' if key=='layerplan' else key]=pin(j)
        n=frames[0]['n'];need(type(n) is int and n>=0,'missing exact native export frame index')
        need(sum((u['rate'],u['shot'],u['i'],u['frame'])==(*M.clock(p),n) for u in jobs[0]['uses'])==1,'foreign exact native actor export frame index')
        if mode==M.N.COVER:
            pici=M.one(rec,ids,'picture-plan');need(expected['plan']==pin(pici),'foreign native actor coverage plan')
        else:
            cov=M.one(rec,ids,M.N.COVER);cd=read(cov);M.check_scope(cd,p)
            need(all(PC.same(cd[k],v) for k,v in dict(request=pin(qi),raster=pin(ri),cel=pin(ci),plan=expected['plan'],layer=o['logical']).items()),'foreign exact actor coverage frame/role')
        expected.update(request=pin(qi),package=pin(pi),raster=pin(ri),cel=pin(ci))
        clock=dict(fps=o['fps'],shot=o['shot'],i=o['frames'][0],frame=n)
        for i in M.refs(rec,ids,OMP.REFERENCE):
            d=OMP.actor_reference_shape(read(i))
            need(all(PC.same(d[k],v) for k,v in expected.items()) and d['clock']==clock and d['layer']==o['logical'],'foreign exact calibrated actor pose/frame')
    return dict(format=RULES,request=o,output=p,inputs=[pin(i) for i in ids],source_grant=g,authority='CURRENT_INDEPENDENT_METRIC_REQUIREMENTS_ONLY',independent_measurement_verified=False,production_release=False)

def owner_evidence(p):
    need(len(W.canon(p))<=32*1024*1024,'bounded exact independent metric response')
    return [dict(rule=OWNER,verdict='PASS',observed='Current owner approved exact scoped independent measurement response, not physical verification',packet=p)]
def reviewer_evidence(p):
    return [dict(rule=REVIEW,verdict='PASS',observed='Independent reviewer signed exact current response scope; actual observer/metric geometry verification mandatory',packet_sha256=W.sha(W.canon(p)))]

def response(m,c,rec,ids,o):
    j=ids[-1];a=rec[j][1];req=M.RPV.jd(rec,j)
    need(a['kind']==KIND and not a['draft'] and PC.selected(a)==ids[:-1],'exact selected derived native metric request required')
    current=context(m,c,rec,PC.selected(a),PC.guarded(a),req['request'])
    need(req==current and req['output']==o,'stale or foreign derived metric request')
    wait(m.verdict(j,OWNER,OWNER_RULE) is not None and m.verdict(j,REVIEW,REVIEW_RULE) is not None,'current independent owner/reviewer metric response required')
    ov=signed(m,a,OWNER,OWNER_RULE,'owner');rv=signed(m,a,REVIEW,REVIEW_RULE,'reviewer');ev=ov['evidence'];need(type(ev) is list and len(ev)==1 and 'packet' in ev[0] and ev==owner_evidence(ev[0]['packet']),'exact current owner metric response missing')
    p=ev[0]['packet'];PC.keys(p,'format request output document','independent native metric response')
    need(p['format']==PACKET and p['request']==PC.pin(a) and p['output']==o and isinstance(p['document'],dict),'foreign exact native metric response')
    need(ov['by']==m.d['source']['by'] and ov['key_id']==m.d['source']['key_id'] and rv['evidence']==reviewer_evidence(p) and ov['by']!=rv['by'] and ov['key_id']!=rv['key_id'],'exact current owner/source/reviewer independence')
    return p['document']

def stage_metadata(m,root,project,ids,guards,output,declared,*,mode=KIND,code_only=True):
    need(mode==KIND and type(code_only) is bool,'exact metadata request mode')
    if code_only:need(output is None,'code-only request cannot stage metadata');return dict(format=RULES,production_release=False)
    check(declared);hits=[s for s in project['stages'] if s.get('makes')==[declared]]
    need(len(hits)==1 and hits[0]['run']==['{py}',WORKER,KIND] and not hits[0].get('diagnostic') and hits[0]['inputs']==list(ids),'actual derived native metric request producer required')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,ids,guards);d=context(live,c,rec,ids,guards,declared);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        now,cc,fresh=CW.selected_tree(live,root,project,ids,guards);need(fresh==rec and now.d['source']==live.d['source'] and f.read_bytes()==raw and context(now,cc,fresh,ids,guards,declared)==d,'current native metric request inputs changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(format=RULES,mode=mode,output={**declared,'sha256':W.sha(raw)},selected=d['inputs'],guards=[PC.pin(rec[i][1]) for i in guards],source_grant=d['source_grant'],production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return [dict(rule='OMW-REQUEST-01',verdict=v,entity=c.id,shot=a.get('shot') or 'all',frames=a.get('frames'),unit='item',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='current exact independent measurement request only, not observer or metric proof',evidence=dict(kind='measured' if v=='PASS' else 'declared',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);p,a=rec[c.id];d=M.RPV.jd(rec,c.id);o=check(d['request']);hits=[s for s in c.project['stages'] if s.get('makes')==[o]]
        need(a['id']==o['id'] and a['kind']==KIND and not a['draft'] and p==Path(c.file).resolve() and a.get('shot')==o['shot'] and a.get('frames')==o['frames'] and len(hits)==1 and not hits[0].get('diagnostic') and hits[0]['run']==['{py}',WORKER,KIND] and hits[0]['inputs']==PC.selected(a),'foreign actual metric request producer')
        rel=Path(a['path']);want=Path(o['path']);need((rel==want or (rel.parts[:2]==('.store',hits[0]['id']) and rel.parts[3:]==want.parts)) and p==m.root.resolve()/rel,'foreign metric request output path')
        need(d==context(m,c,rec,PC.selected(a),PC.guarded(a),o),'current independently rederived metric request differs')
        need(rec==PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id),'current metric request sources changed')
        return row('PASS','exact current source/clock/role request, independent signed measurement and actual observer still required')
    except PC.Hold as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY=[dict(id='OMW-REQUEST-01',family='render',department='quality',purpose='late derived independent native metric observation request',applies_to=['studio','environment'],checker=WORKER+':gate',inputs=['renderrequest',M.ER.KIND,M.EV.RAW_KIND,'bloodshot-raster','picture-plan',M.N.COVER,'optical-actor-metric-surface-reference'],unit='item',tolerance='exact current source grant, native selected scope and independent intended consumer',tolerance_source='current independently approved source/art geometry inputs',severity='blocking',controls=['optical_metric_request:test_two_native_metric_source_cycles'],faults=['optical_metric_request:test_two_native_metric_source_cycles'])]
