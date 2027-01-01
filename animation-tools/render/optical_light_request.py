"""Exact late physical-light measurement work order; not a measurement.

Do not add a late supplied source root just to describe a derived frame.
Independent current decisions are recorded on this existing metadata
artifact. The actual instrument and media approval remain separate.
"""
from pathlib import Path
from finish import production_cels as PC,production_cel_worker as CW
from render import optical_physical_light as L
from world import native_layout_authoring as NLA
from motion import worker as W
from studio.art_terminal_verifier import signed
from manifest import Manifest
KIND='optical-physical-light-request';RULES=KIND+'-1';WORKER='render/optical_light_request.py'
OWNER=KIND+'-owner';REVIEW=KIND+'-review';OWNER_RULE=OWNER+'-1';REVIEW_RULE=REVIEW+'-1';PACKET=KIND+'-response-1'
need=PC.need;wait=PC.wait

def declaration(id,fps,shot,i):
    return {**L.declaration(dict(id=id,kind=L.KIND,path=f'optical-light/{id}.json',fps=fps,shot=shot,frames=[i,i],logical='all')),
            'kind':KIND,'path':f'optical-light-request/{id}.json'}

def check(o):
    need(o==declaration(o['id'],o['fps'],o['shot'],o['frames'][0]),'exact scoped measurement request output')
    return o

def context(m,c,rec,ids,guards,o):
    check(o);L.roles([rec[i][1]['kind'] for i in ids]+[KIND]);L.Q.no_drafts(rec)
    need(all(rec[i][1]['kind']=='code' for i in guards),'measurement request guards must be code only')
    try:g=NLA.grant(m)
    except NLA.Hold as e:raise PC.Hold(str(e)) from e
    PC.approved(c,m,[*ids,*guards])
    # Complete exact output intent determined by the actual declared consumer,
    # not an arbitrary supplied measurement packet or a name heuristic.
    hits=[(s,a) for s in c.project['stages'] if o['id'] in s.get('inputs',[]) for a in s.get('makes',[]) if a['kind']==L.KIND]
    need(len(hits)==1,'exact one declared independent measurement proof consumer')
    s,p=hits[0];L.declaration(p)
    need(s.get('run')==['{py}',L.WORKER,L.KIND] and not s.get('diagnostic') and s['inputs']==[*ids,o['id']] and all(p[k]==o[k] for k in ('fps','shot','frames','logical')),'foreign physical light proof frame/selected roles')
    qi,pi,ei,ni,ci,li=ids[:6];pin=lambda i:PC.pin(rec[i][1]);read=lambda i:L.RPV.jd(rec,i)
    q=read(qi)
    camera=pin(ci);expected={**{k:v for k,v in camera.items() if k!='fp'},'fingerprint':camera['fp']}
    need(q['inputs']['camera']==expected,'foreign current requested camera')
    need(sum((x['shot'],x['i'])==(p['shot'],p['frames'][0]) for x in q['rates'][str(p['fps'])]['frames'])==1,'missing exact requested native frame')
    e,n=read(ei),read(ni)
    for z in (e,n):
        L.M.check_scope(z,p);need(z['request']==pin(qi) and z['package']==pin(pi),'foreign receiver or native frame')
    need(n['environment_observation']==pin(ei),'foreign receiver observation')
    for ai in ids[6:]:
        z=read(ai);need(z['request']==pin(qi) and z['package']==pin(pi) and z['camera']==pin(ci),'foreign independent calibrated actor scope')
        clock=z['clock'];need((str(clock['fps']),clock['shot'],clock['i'])==L.M.clock(p),'foreign calibrated actor native tick')
    return dict(format=RULES,request=o,output=p,inputs=[pin(i) for i in ids],source_grant=g,
                authority='CURRENT_INDEPENDENT_PHYSICAL_MEASUREMENT_REQUIREMENTS_ONLY',instrument_enrolled=False,physical_light_verified=False,production_release=False)

def owner_evidence(p):
    need(len(W.canon(p))<=32*1024*1024,'bounded exact physical measurement response')
    return [dict(rule=OWNER,verdict='PASS',observed='Current owner permits exact independent measurement response; not physical proof',packet=p)]

def reviewer_evidence(p):
    return [dict(rule=REVIEW,verdict='PASS',observed='Independent current review of supplied measurement scope; actual instrument readback mandatory',packet_sha256=W.sha(W.canon(p)))]

def response(m,c,rec,ids,o):
    j=ids[-1];a=rec[j][1];req=L.RPV.jd(rec,j)
    need(a['kind']==KIND and not a['draft'] and PC.selected(a)==ids[:-1],'exact derived physical measurement request required')
    current=context(m,c,rec,PC.selected(a),PC.guarded(a),req['request'])
    need(req==current and req['output']==o,'stale or foreign derived physical measurement request')
    wait(m.verdict(j,OWNER,OWNER_RULE) is not None and m.verdict(j,REVIEW,REVIEW_RULE) is not None,'current independent owner/reviewer measurement response required')
    ov=signed(m,a,OWNER,OWNER_RULE,'owner');rv=signed(m,a,REVIEW,REVIEW_RULE,'reviewer');ev=ov['evidence']
    need(type(ev) is list and len(ev)==1 and 'packet' in ev[0] and ev==owner_evidence(ev[0]['packet']),'exact current measurement response missing')
    p=ev[0]['packet'];PC.keys(p,'format request output capability measurement','independent physical measurement response')
    need(p['format']==PACKET and p['request']==PC.pin(a) and p['output']==o and type(p['capability']) is str and bool(p['capability']) and isinstance(p['measurement'],dict),'foreign physical measurement response')
    need(ov['by']==m.d['source']['by'] and ov['key_id']==m.d['source']['key_id'] and rv['evidence']==reviewer_evidence(p) and ov['by']!=rv['by'] and ov['key_id']!=rv['key_id'],'independent current owner/source/reviewer scope')
    return p

def stage_metadata(m,root,project,ids,guards,output,declared,*,mode=KIND,code_only=True):
    need(mode==KIND and type(code_only) is bool,'exact metadata mode')
    if code_only:need(output is None,'code-only physical measurement request cannot write');return dict(format=RULES,production_release=False)
    check(declared);hits=[s for s in project['stages'] if s.get('makes')==[declared]]
    need(len(hits)==1 and hits[0].get('run')==['{py}',WORKER,KIND] and not hits[0].get('diagnostic') and hits[0]['inputs']==list(ids),'actual derived request route required')
    folder=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,ids,guards);d=context(live,c,rec,ids,guards,declared);raw=W.canon(d)+b'\n';W.atomic_output(folder,{declared['path']:raw});p=folder/declared['path']
    try:
        now,cc,fresh=CW.selected_tree(live,root,project,ids,guards);need(fresh==rec and now.d['source']==live.d['source'] and p.read_bytes()==raw and context(now,cc,fresh,ids,guards,declared)==d,'current physical measurement request inputs changed')
    except Exception:
        if p.is_file() and not p.is_symlink() and p.read_bytes()==raw:p.unlink()
        raise
    return dict(format=RULES,output={**declared,'sha256':W.sha(raw)},selected=d['inputs'],guards=[PC.pin(rec[i][1]) for i in guards],source_grant=d['source_grant'],production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return [dict(rule='OPL-REQUEST-01',verdict=v,entity=c.id,shot=a.get('shot') or 'all',frames=a.get('frames'),unit='item',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='current exact scoped measurement request only, never instrumental proof',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='current independently selected frame, camera, receiver geometry and source grant',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);p,a=rec[c.id];d=L.RPV.jd(rec,c.id);o=check(d['request'])
        hits=[s for s in c.project['stages'] if s.get('makes')==[o]]
        need(a['id']==o['id'] and a['kind']==KIND and not a['draft'] and p==Path(c.file).resolve() and a.get('shot')==o['shot'] and a.get('frames')==o['frames'] and len(hits)==1 and not hits[0].get('diagnostic') and hits[0]['run']==['{py}',WORKER,KIND] and hits[0]['inputs']==PC.selected(a),'foreign actual measurement request producer')
        rel=Path(a['path']);want=Path(o['path']);need((rel==want or (rel.parts[:2]==('.store',hits[0]['id']) and rel.parts[3:]==want.parts)) and p==m.root.resolve()/rel,'foreign measurement request output path')
        need(d==context(m,c,rec,PC.selected(a),PC.guarded(a),o),'current independently rederived request differs')
        need(rec==PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id),'physical measurement request sources changed')
        return row('PASS','actual scoped current request only; independent instrument and signed response still required')
    except PC.Hold as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY=[dict(id='OPL-REQUEST-01',family='render',department='lighting',purpose='late exact scoped independent physical measurement work order',applies_to=['studio','environment'],checker=WORKER+':gate',inputs=[*L.BASE,L.CA.REF],unit='item',tolerance='exact current selected frame/receiver/camera/source grant',tolerance_source='independent approved native source and receiver ancestry',severity='blocking',controls=['optical_light_request:test_two_source_cycles'],faults=['optical_light_request:test_two_source_cycles'])]
