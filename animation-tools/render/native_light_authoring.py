"""Late native light authoring after source/layout grant, not a new raw root.

A derived request binds current layout, source grant, finite state roster and
documentary source refs. The independently enrolled owner/reviewer decisions
are signed on that existing immutable request. No physical measurement,
instrument, actual shadow, pixels, renderer, provider or spending authority is
invented. Legacy detached light intent is separate.
"""
from pathlib import Path
from world import background_contracts as BC,native_layout_authoring as NLA,source_proof as SP
from finish import production_cels as PC,production_cel_worker as CW,cel_on_record as CEL
from motion import worker as W
from studio import role_output as RO
from studio.art_terminal_verifier import signed
from manifest import Manifest
REQUEST='environment-light-authoring-request';RULES=REQUEST+'-2';WORKER='render/native_light_authoring.py'
PACKET='environment-light-authoring-packet-1';OWNER='environment-light-authoring-owner';REVIEW='environment-light-authoring-review';OWNER_RULE=OWNER+'-1';REVIEW_RULE=REVIEW+'-1'
FORMAT='environment-light-design-3';LOCAL_FORMAT='environment-light-design-4';LEGACY_SOURCE_KINDS=('panel','data','world-source-evidence');SOURCE_KINDS=(*LEGACY_SOURCE_KINDS,'story-source')
need=PC.need;wait=PC.wait

def declaration(id):
    need(PC.AD.ident(id),'exact light request identity')
    return dict(id=id,kind=REQUEST,path=RO.scoped(id,REQUEST+'.json'))

def native_layout(rec,lid):
    return any(rec[i][1]['kind']==NLA.RESULT for i in PC.selected(rec[lid][1]))

def local_claim_scope(ledger,layout,source_pin):
    """Exact already independently reviewed local state/material claim roster;
    not a calibrated emitter, material measurement or observed light."""
    p=ledger['source_projection'];need(p['source']==source_pin and layout['scene']==p['scene'],'foreign exact local light source/scene')
    # NLA proof already rederives all field values/earliest time. Use only
    # actual state and material claims, preserve source event, unit and scope.
    def relevant(path):return '/states/' in path or path.startswith('/surface_materials/') or '/palette/' in path
    rows=[r for r in ledger['claims'] if relevant(r['path'])]
    lo,hi=p['global_native_range'];want,_=NLA.expected(layout,hi-lo,{})
    wanted={k:v for k,v in want.items() if relevant(k)}
    need(rows and len({r['path'] for r in rows})==len(rows) and {r['path']:{k:r[k] for k in ('path','scope','value_sha256')} for r in rows}==wanted,'missing, stale or duplicate exact local state/material claim coverage')
    # The canonical state/material path names and scopes are validated by the
    # live NLA proof. No later source artifact or another scene can substitute.
    def authorized(r):
        e=r['evidence'];u=e['unit'];panel=ledger.get('panel_units',{}).get(u)
        return u in p['source_units'] and (e['artifact']==source_pin or (p.get('origin')=='canonical-chapter-panels' and r['relation']=='panel-description' and panel is not None and e['artifact']==panel['record']))
    need(all(authorized(r) for r in rows),'foreign exact local lighting/material provenance')
    return dict(source_projection=p,source_claims_sha256=W.sha(W.canon(rows)),source_claim_count=len(rows))

def local_layout_sources(m,c,rec,lid,src):
    from gateset import Ctx
    a=rec[lid][1];rid=[i for i in PC.selected(a) if rec[i][1]['kind']==NLA.RESULT];need(len(rid)==1,'exact current native layout source result required')
    ledger=CEL.read(rec[rid[0]][0]);pi=ledger['context']['plan']['id']
    if not SP.local_plan_record(rec,pi):
        need(all(rec[i][1]['kind'] in LEGACY_SOURCE_KINDS for i in src),'legacy native light source kinds unchanged')
        return None
    out=NLA.authored(c,m,rec,a,rec[lid][0]);d=out['ledger'];p=d['source_projection'];si=p['source']['id']
    need(si in src and PC.pin(rec[si][1])==p['source'] and p['source_event']==m.d['source']['event'],'local light request must directly select exact current original source')
    for i in src:
        if i==si:continue
        need(rec[i][1]['kind']==SP.KIND,'unrelated upstream data cannot supply local light material or state')
        q=SP.ledger_inspect(Ctx(c.root,c.project,rec[i][0],m=m,id=i));need(not q['missing'] and q['ledger'].get('format')==SP.NATIVE_FORMAT and q['ledger']['context']==d['context'] and q['ledger']['reading']==p['reading'],'foreign source-local world evidence in light request')
    return local_claim_scope(d,d['layout'],p['source'])

def layout_context(m,c,rec,selected,guards,*,include_local=False):
    SP.require_local_scope(m,c.project,[*selected,*guards]);s=[i for i in selected if rec[i][1]['kind']!='code'];lids=[i for i in s if rec[i][1]['kind']=='background-layout']
    need(len(lids)==1 and all(rec[i][1]['kind']=='code' for i in guards),'exact native light request layout/source roles')
    lid=lids[0];src=sorted(i for i in s if rec[i][1]['kind'] in SOURCE_KINDS)
    need(src and s==[lid,*src] and all(not rec[i][1]['draft'] for i in [*selected,*guards]),'exact ordered native light source refs required')
    need(native_layout(rec,lid),'late light request requires current independently reviewed native layout')
    need(set(src)<=m._upstream(lid),'foreign or guard-only native layout light source')
    try:grant=NLA.grant(m)
    except NLA.Hold as e:raise PC.Hold(str(e)) from e
    PC.approved(c,m,[*selected,*guards]);lp,la=rec[lid];ids,data=BC.geometry(rec,la);L,_=BC.layout_data(rec,la,lp,ids,data)
    local=local_layout_sources(m,c,rec,lid,src);return (lid,src,L,grant,local) if include_local else (lid,src,L,grant)

def request(m,c,rec,selected,guards):
    lid,src,L,grant,local=layout_context(m,c,rec,selected,guards,include_local=True)
    rows=[]
    for loc,z in sorted(L.locations.items()):
        ids=sorted(i for i,f in L.surfaces.items() if L.roles[f['object']]['location']==loc)
        states={r['id']:r['lighting'] for r in z['states']}
        for state,lighting in sorted(states.items()):
            rows.append(dict(location=loc,state=state,lighting=lighting,casters={i:L.mat[i] for i in ids},
                             finite_receiver_candidates=[i for i in ids if L.roles[L.surfaces[i]['object']]['role']!='prop']))
    need(rows,'missing complete native environment light state roster')
    return dict(format=RULES,layout=PC.pin(rec[lid][1]),sources=[PC.pin(rec[i][1]) for i in src],source_grant=grant,
                states=rows,**(local or {}),authority='CURRENT_LAYOUT_AUTHORING_REQUIREMENTS_ONLY',physical_light_verified=False,production_release=False)

def owner_evidence(packet):
    need(len(W.canon(packet))<=32*1024*1024,'bounded exact light author response')
    return [dict(rule=OWNER,verdict='PASS',observed='Current owner approved exact directional design intent on existing layout request; no instrument or final picture approval',packet=packet)]

def reviewer_evidence(packet):
    return [dict(rule=REVIEW,verdict='PASS',observed='Independent reviewer verified exact current authored light/material/receiver declaration and separately supplied instrument scope; no automatic physical approval',packet_sha256=W.sha(W.canon(packet)))]

def packet_shape(p,req,request_pin):
    PC.keys(p,'format request author states physical','native signed light authoring packet')
    need(p['format']==PACKET and p['request']==request_pin and isinstance(p['author'],str) and p['author'].strip(),'foreign exact current light request/author')
    need(isinstance(p['states'],list) and p['states'],'missing exact light state responses')
    want={(r['location'],r['state'],r['lighting']) for r in req['states']}
    got={(r['location'],r['state'],r['lighting']) for r in p['states']}
    need(len(got)==len(p['states']) and got==want,'missing/duplicate/foreign native light state declaration')
    if p['physical'] is not None:
        from render import environment_light_calibration as C
        C.packet_shape(p['physical'])
    return p

def result(m,c,rec,selected,L):
    # Stage output keeps direct layout and source refs as the current
    # geometry/measurement consumers expect. The request independently
    # repeats precisely that selected scope, not an implicit source alias.
    ids=[i for i in selected if rec[i][1]['kind']!='code'];ri=[i for i in ids if rec[i][1]['kind']==REQUEST]
    need(len(ri)==1,'exact late native light authoring request required');ri=ri[0];a=rec[ri][1]
    need(not a['draft'] and len(ids)>=3 and ids[1]==ri,'native light request must be exact selected source')
    direct=[i for i in ids if i!=ri]
    need([i for i in PC.selected(a) if rec[i][1]['kind']!='code']==direct,'light request selected scope differs from current layout/source roles')
    req=request(m,c,rec,PC.selected(a),PC.guarded(a));need(req==CEL.read(rec[ri][0]),'current native light request replay differs')
    PC.approved(c,m,ids)
    wait(m.verdict(ri,OWNER,OWNER_RULE) is not None and m.verdict(ri,REVIEW,REVIEW_RULE) is not None,'current independent owner/reviewer light response missing')
    ov=signed(m,a,OWNER,OWNER_RULE,'owner');rv=signed(m,a,REVIEW,REVIEW_RULE,'reviewer');e=ov['evidence']
    need(type(e) is list and len(e)==1 and 'packet' in e[0] and e==owner_evidence(e[0]['packet']),'exact current owner light response packet missing')
    p=packet_shape(e[0]['packet'],req,PC.pin(a))
    need(p['author']==ov['by'] and ov['by']==m.d['source']['by'] and ov['key_id']==m.d['source']['key_id'] and rv['evidence']==reviewer_evidence(p) and ov['by']!=rv['by'] and ov['key_id']!=rv['key_id'],'light owner/source/reviewer independence or exact scope differs')
    def observed(v):
        return dict(signer=v['by'],key_id=v['key_id'],event=v['event'],evidence_sha256=W.sha(W.canon(v['evidence'])))
    d=dict(format=LOCAL_FORMAT if 'source_projection' in req else FORMAT,layout=req['layout'],sources=req['sources'],states=p['states'],authority='AUTHOR_DECLARED_DIRECTIONAL_CANDIDATE',
           owner=observed(ov),reviewer=observed(rv),physical=p['physical'],source_request=PC.pin(a))
    if 'source_projection' in req:
        from studio.reader_attestation import principal_identity
        need(principal_identity(ov['by'])!=principal_identity(rv['by']),'local light reviewer must be independent')
        d.update({k:req[k] for k in ('source_projection','source_claims_sha256','source_claim_count')})
    from render import environment_frame_plan as E
    states=E.light_shape(d,req['layout'],req['sources'],L)
    return d,states,direct[0],ri

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode=REQUEST,code_only=True):
    need(mode==REQUEST and type(code_only) is bool,'exact light request mode')
    if code_only:need(output is None,'code-only preview cannot stage light request');return dict(format=RULES,production_release=False)
    need(RO.matches(declared,declaration(declared['id'])),'wrong exact light request declaration')
    hits=[s for s in project['stages'] if s.get('makes')==[declared]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and hits[0].get('run')==['{py}',WORKER,REQUEST] and hits[0].get('inputs')==[i for i in selected if i not in guards],'exact native light request stage')
    SP.require_local_scope(m,project,[*selected,*guards]);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    d=request(live,c,rec,selected,guards);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        now,cc,fresh=CW.selected_tree(live,root,project,selected,guards);need(fresh==rec and now.d['source']==live.d['source'] and W.sha(f.read_bytes())==W.sha(raw) and PC.same(request(now,cc,fresh,selected,guards),d),'current light request source changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=mode,output={**declared,'sha256':W.sha(raw)},selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],source_grant=d['source_grant'],authority=d['authority'],physical_light_verified=False,production_release=False)

def gate(c):
    def row(v,msg):
        a=c.m.d['artifacts'][c.id];return [dict(rule='NATIVE-LIGHT-REQUEST-01',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact current derived light authoring request, not physical/visual authority',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='current independent native layout and source grant',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        SP.require_local_scope(c.m,c.project,[c.id]);m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);p,a=rec[c.id]
        need(a['kind']==REQUEST and not a['draft'] and p==Path(c.file).resolve(),'exact non-draft light authoring request')
        hits=[s for s in c.project['stages'] if s.get('makes')==[declaration(c.id)]]
        need(len(hits)==1 and not hits[0].get('diagnostic') and hits[0].get('run')==['{py}',WORKER,REQUEST] and hits[0].get('inputs')==[i for i in PC.selected(a) if rec[i][1]['kind']!='code'] and not hits[0].get('guard_inputs'),'actual derived native light request route missing')
        rel=Path(a['path']);want=Path(declaration(c.id)['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',hits[0]['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and p==m.root.resolve()/rel,'wrong exact current light request output path')
        d=request(m,c,rec,PC.selected(a),PC.guarded(a));need(d==CEL.read(p),'current native light request metadata differs')
        need(rec==PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id),'current native light source changed')
        return row('PASS','exact derived current layout-state source requirements; independent owner/reviewer light response remains mandatory')
    except (PC.Hold,NLA.Hold) as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY=[dict(id='NATIVE-LIGHT-REQUEST-01',family='world',department='lighting',purpose='late exact native light authoring request without a new source root',applies_to=['studio','environment'],checker=WORKER+':gate',inputs=['background-layout',*SOURCE_KINDS],unit='artifact',tolerance='exact current source grant, layout and full finite light state obligations',tolerance_source='independently reviewed current native layout',severity='blocking',controls=['native_light_authoring:test_two_native_layouts_source_grant_lifecycle','native_light_local_source:test_two_source_local_light_contexts'],faults=['native_light_authoring:test_two_native_layouts_source_grant_lifecycle','native_light_local_source:test_two_source_local_light_contexts','native_light_local_source:test_exact_scoped_light_design'])]
