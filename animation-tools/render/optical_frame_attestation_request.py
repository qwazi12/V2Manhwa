"""Late native optical frame attestation request, not an observer or media writer.

Exact approved source frame and independently calibrated light/occlusion
already exist. Register a derived metadata request, then attach independent
owner/reviewer signed responses on-record, without changing source roots.
Actual optical source proof still measures all pixels and independent observer.
"""
from pathlib import Path
from finish import production_cels as PC,production_cel_worker as CW
from render import optical_production as OP,optical_physical_light as OPL
from world import native_layout_authoring as NLA,source_proof as SP
from motion import worker as W
from studio.art_terminal_verifier import signed
from studio import role_output as RO
from manifest import Manifest
KIND='production-optical-frame-attestation-request';RULES=KIND+'-1';WORKER='render/optical_frame_attestation_request.py'
OWNER=KIND+'-owner';REVIEW=KIND+'-review';OWNER_RULE=OWNER+'-1';REVIEW_RULE=REVIEW+'-1';PACKET=KIND+'-response-1'
ROLES=['renderrequest','bloodshotlayers','plan-2','shot-plan','world-source-evidence',OP.N.KIND,OPL.KIND,OP.RAW]
need=PC.need;wait=PC.wait

def declaration(id,fps,shot,i):
    o=dict(id=id,kind=KIND,path=f'optical-frame-attestation-requests/{id}.json',fps=fps,shot=shot,frames=[i,i])
    OP.declaration(OP.RAW,dict(o,kind=OP.RAW,path=f'production-optical-source-frames/{id}-{fps}-{i}.png'))
    need(PC.AD.ident(id),'exact native frame request identity')
    return o
def check(o):
    need(o==declaration(o['id'],o['fps'],o['shot'],o['frames'][0]),'exact scoped native optical source request declaration')
    return o
def source_roles(kinds):
    need(kinds==ROLES,'exact native frame request source role ordering')
def context(m,c,rec,ids,guards,o):
    check(o);OP.Q.no_drafts(rec);need(all(rec[i][1]['kind']=='code' for i in guards),'frame request guards must be code only')
    source_roles([rec[i][1]['kind'] for i in ids]);qi,bi,pi,si,wi,ni,li,ri=ids
    try:g=NLA.grant(m)
    except NLA.Hold as e:raise PC.Hold(str(e)) from e
    PC.approved(c,m,[*ids,*guards])
    pin=lambda i:PC.pin(rec[i][1]);read=lambda i:OP.RPV.jd(rec,i)
    from world import approved_native_state_join as NJ
    need(read(wi)['format']==SP.NATIVE_FORMAT and sum(rec[i][1]['kind']==NJ.KIND for i in PC.guarded(rec[qi][1]))==1,'native frame request requires exact native world evidence and state join')
    need(OP.world_source(m,c,rec,qi,bi,wi)==pin(wi),'foreign exact native world source')
    # Unique declared future aggregate consumes the exact frame request in
    # the corresponding raw/light/occlusion slot, never a duplicate alias.
    hits=[(s,a) for s in c.project['stages'] if o['id'] in s.get('inputs',[]) for a in s.get('makes',[]) if a['kind']==OP.SOURCE]
    need(len(hits)==1,'exact one declared optical source aggregate consumer')
    s,out=hits[0];OP.declaration(OP.SOURCE,out)
    ins=s['inputs'];n=(len(ins)-5)//4
    need(s.get('run')==['{py}','render/optical_production.py',OP.SOURCE] and not s.get('diagnostic') and len(ins)==5+4*n and n>0 and len(set(ins))==len(ins) and ins[:5]==list(ids[:5]),'foreign aggregate source role roster')
    j=ins[5+3*n:].index(o['id'])
    need([ins[5+j],ins[5+n+j],ins[5+2*n+j]]==list(ids[5:]),'foreign frame request aggregate slot')
    q,F=OP.Q.D.verified_request(m,c,rec,qi)
    rows,_=OP.Q.expected(q,F,read(pi),read(si));ledger=read(bi)
    OP.P.native(q,F['movement'],F['xsheet'],F['layerplan'],ledger)
    need(len(rows)==n and qi in PC.selected(rec[bi][1]),'foreign approved baseline/source clock')
    (rate,frame),w=list(rows.items())[j]
    clock={k:w[k] for k in ('rate','n','i','shot','time','t_ns')}
    need((int(rate),w['shot'],[w['i'],w['i']])==(o['fps'],o['shot'],o['frames']),'foreign aggregate frame slot or request clock')
    oa=rec[ni][1];ra=rec[ri][1];nd=read(ni)
    need(nd['request']==pin(qi) and (nd['rate'],nd['shot'],nd['i'])==(rate,w['shot'],w['i']) and oa.get('shot')==o['shot'] and oa.get('frames')==o['frames'],'foreign independently approved receiver/actor metric depth')
    OPL.frame_scope(m,c,rec,li,pin(qi),pin(ni),clock)
    need(rec[PC.selected(rec[li][1])[-1]][1]['kind']==OPL.REQUEST,'native frame request requires exact derived physical-light request')
    ro=RO.declared_output(c.project,ri,OP.RAW);OP.declaration(OP.RAW,ro)
    producers=[s for s in c.project['stages'] if ro in s.get('makes',[])]
    need(len(producers)==1 and producers[0].get('run')==['{py}','render/optical_production.py',OP.RAW] and not producers[0].get('diagnostic') and producers[0].get('inputs')==PC.selected(ra),'foreign exact raw source producer')
    need(all(ro[k]==o[k] for k in ('fps','shot','frames')) and ra.get('shot')==o['shot'] and ra.get('frames')==o['frames'],'foreign exact raw source native frame')
    rp=PC.selected(ra)
    need(len(rp)==5 and rp[:4]==[qi,bi,ni,wi] and rec[rp[4]][1]['kind']==OP.DELIVERY,'foreign raw approved native scene parents')
    # Independent actor and background source identity must match baseline.
    by={x['id']:x['raster']['id'] for x in ledger['rates'][rate][frame]['layers']}
    actors={x['layer']:x['raster']['id'] for x in nd['actors']}
    need(actors=={x['id']:by[x['id']] for x in F['layerplan']['layers'] if x['kind']=='part'},'occlusion actor source differs from approved baseline')
    catalogs={i for i in PC.selected(rec[by[F['layerplan']['layers'][0]['id']]][1]) if rec[i][1]['kind']=='background-plate-catalog'}
    need(len(catalogs)==1 and catalogs=={i for i in PC.selected(rec[nd['package']['id']][1]) if rec[i][1]['kind']=='background-plate-catalog'},'occlusion background source differs from approved baseline')
    return dict(format=RULES,request=o,output=out,inputs=[pin(i) for i in ids],source_grant=g,clock=clock,frame_scope_sha256=w['frame_scope_sha256'],authority='CURRENT_INDEPENDENT_FRAME_OBSERVATION_REQUEST_ONLY',independent_observer_verified=False,production_release=False)

def owner_evidence(p):
    need(len(W.canon(p))<=32*1024*1024,'bounded independent native optical response')
    return [dict(rule=OWNER,verdict='PASS',observed='Current owner signed exact scoped frame observation response, not observer verification',packet=p)]
def reviewer_evidence(p):
    return [dict(rule=REVIEW,verdict='PASS',observed='Independent reviewer signed exact response; actual frame observation mandatory',packet_sha256=W.sha(W.canon(p)))]
def response(m,c,rec,j,ids,out):
    a=rec[j][1];req=OP.RPV.jd(rec,j)
    need(a['kind']==KIND and not a['draft'] and PC.selected(a)==ids,'exact selected derived optical frame request')
    current=context(m,c,rec,ids,PC.guarded(a),req['request'])
    need(req==current and req['output']==out,'stale or foreign derived optical frame request')
    wait(m.verdict(j,OWNER,OWNER_RULE) is not None and m.verdict(j,REVIEW,REVIEW_RULE) is not None,'current independent owner/reviewer frame response required')
    ov=signed(m,a,OWNER,OWNER_RULE,'owner');rv=signed(m,a,REVIEW,REVIEW_RULE,'reviewer');ev=ov['evidence']
    need(type(ev) is list and len(ev)==1 and 'packet' in ev[0] and ev==owner_evidence(ev[0]['packet']),'exact owner frame response missing')
    p=ev[0]['packet'];PC.keys(p,'format request output document','independent native frame response')
    need(p['format']==PACKET and p['request']==PC.pin(a) and p['output']==out and isinstance(p['document'],dict),'foreign exact native frame response')
    need(ov['by']==m.d['source']['by'] and ov['key_id']==m.d['source']['key_id'] and rv['evidence']==reviewer_evidence(p) and ov['by']!=rv['by'] and ov['key_id']!=rv['key_id'],'exact current owner/source/reviewer independence')
    d=p['document'];r=req['inputs']
    need(d.get('owner') is None and d.get('reviewer') is None,'native frame response uses registered signatures only')
    OP.source_shape(d,req['clock'],*r[:5],r[5],r[7],req['frame_scope_sha256'],d['approved_frame_sha256'])
    return d

def stage_metadata(m,root,project,ids,guards,output,declared,*,mode=KIND,code_only=True):
    need(mode==KIND and type(code_only) is bool,'exact metadata request mode')
    if code_only:need(output is None,'code-only request cannot stage metadata');return dict(format=RULES,production_release=False)
    check(declared);hits=[s for s in project['stages'] if s.get('makes')==[declared]]
    need(len(hits)==1 and hits[0]['run']==['{py}',WORKER,KIND] and not hits[0].get('diagnostic') and hits[0]['inputs']==list(ids),'actual derived native frame request producer required')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,ids,guards);d=context(live,c,rec,ids,guards,declared);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        now,cc,fresh=CW.selected_tree(live,root,project,ids,guards);need(fresh==rec and now.d['source']==live.d['source'] and f.read_bytes()==raw and context(now,cc,fresh,ids,guards,declared)==d,'current native frame request inputs changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(format=RULES,mode=mode,output={**declared,'sha256':W.sha(raw)},selected=d['inputs'],guards=[PC.pin(rec[i][1]) for i in guards],source_grant=d['source_grant'],production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return [dict(rule='POS-REQUEST-01',verdict=v,entity=c.id,shot=a.get('shot') or 'all',frames=a.get('frames'),unit='item',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='current exact independent frame observation request only, not observer or pixel proof',evidence=dict(kind='measured' if v=='PASS' else 'declared',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);p,a=rec[c.id];d=OP.RPV.jd(rec,c.id);o=check(d['request']);hits=[s for s in c.project['stages'] if s.get('makes')==[o]]
        need(a['id']==o['id'] and a['kind']==KIND and not a['draft'] and p==Path(c.file).resolve() and a.get('shot')==o['shot'] and a.get('frames')==o['frames'] and len(hits)==1 and not hits[0].get('diagnostic') and hits[0]['run']==['{py}',WORKER,KIND] and hits[0]['inputs']==PC.selected(a),'foreign actual frame request producer')
        rel=Path(a['path']);want=Path(o['path']);need((rel==want or (rel.parts[:2]==('.store',hits[0]['id']) and rel.parts[3:]==want.parts)) and p==m.root.resolve()/rel,'foreign frame request output path')
        need(d==context(m,c,rec,PC.selected(a),PC.guarded(a),o),'current independently rederived frame request differs')
        need(rec==PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id),'current frame request sources changed')
        return row('PASS','exact current source/clock/role request, independent signed frame response and actual observer still required')
    except PC.Hold as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY=[dict(id='POS-REQUEST-01',family='render',department='quality',purpose='late derived independent native optical frame observation request',applies_to=['studio','frame'],checker=WORKER+':gate',inputs=ROLES,unit='item',tolerance='exact current source grant, native source slot and independent intended consumer',tolerance_source='current independently approved native source/art geometry and light evidence',severity='blocking',controls=['optical_frame_attestation_request:test_two_native_frame_source_cycles'],faults=['optical_frame_attestation_request:test_two_native_frame_source_cycles'])]
