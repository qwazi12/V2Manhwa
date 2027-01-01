"""Design candidate byte provenance and complete candidate pack metadata.
Only exact previously returned provider bytes; never an alternate art path.
No real media write unless explicit future approved_media=True.
"""
import hashlib,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from assets import design_dispatch as DD,design_jobs as DJ
from finish import production_cels as PC,production_cel_worker as CW,art_dispatch as AD,art_authority_shape as AS
from motion import worker as W
from studio import role_output as RO
from manifest import Manifest
SOURCE_KIND='design-art-return-bytes';RULES='design-raw-provenance-1'
PACK_KIND='design-art-candidate-pack';PACK_FORMAT='design-art-candidate-pack-1'
EVIDENCE={'job_set':DD.JOB_KIND,'authorization':'art-execution-authorization','terminal_evidence':'provider-terminal-delivery-evidence','terminal_attestation':'provider-terminal-attestation','settlement_attestation':'provider-settlement-attestation','charge_evidence':'provider-charge-attestation'}
class Invalid(ValueError):pass
def need(ok,msg):
    if not ok:raise Invalid(msg)
def roles(rec,selected,extra_kind=None):
    by={}
    for i in selected:
        p,a=rec[i];k=a['kind']
        if k=='code':continue
        need(k not in by,'duplicate selected design evidence role');by[k]=i
    need(set(by)==set(EVIDENCE.values())|({extra_kind} if extra_kind else set()),'wrong exact selected design evidence roster')
    return {k:by[v] for k,v in EVIDENCE.items()},by.get(extra_kind)

def draws(j):
    actor=j['subject']['canonical_entity'];role=j['role'];need(type(actor) is str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,127}',actor) is not None,'invalid canonical entity role')
    need(type(role) is str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,127}',role) is not None and W.ishex(j['id']),'invalid candidate role or job')
    parts=role.split(':');side=parts[1] if len(parts)>1 and parts[0] in ('hand','foot') and parts[1] in ('L','R') else 'C'
    if role.startswith(('component-','mouth:')):
        need(j.get('independent_component_art') is True and j.get('side') in ('L','R','C'),'invalid exact component side provenance');side=j['side']
    return dict(actor=actor,side=side,part=role,item=j['id'])
def declaration(j,artifact_id):
    need(AD.ident(artifact_id),'invalid registered design raster ID')
    return dict(id=artifact_id,kind=DD.RAW_KIND,path='design-raw-'+j['id']+'.png',draws=draws(j))

def job_for(jobs,item):
    need(jobs.get('format')==DD.FORMAT and jobs.get('version')==DD.RULES,'wrong design candidate job set')
    hit=[j for j in jobs['jobs'] if j['id']==item];need(len(hit)==1 and W.ishex(item),'foreign or ambiguous design candidate job')
    j=hit[0];need(j['id']==AD.digest({k:v for k,v in j.items() if k!='id'}) and j['disposition']=='PAINT_CANDIDATE','forged design job ID')
    return j

def byte_binding(a,j,x,t,h,n):
    AS.check(x,expected_kind=DD.JOB_KIND);need(a['kind']==DD.RAW_KIND and not a['draft'] and a.get('draws')==draws(j) and a.get('shot') is None and a.get('frames') is None,'wrong design job identity/view/side/scope')
    need(j['id'] in x['jobs'] and type(n) is int and 0<n<=32*1024*1024,'unauthorized design job or byte bound')
    want=dict(job=j['id'],canvas=j['canvas'],sha256=a['sha256'],bytes=n)
    need(t.get('format')==PC.RECEIPT_EVIDENCE and t.get('status')=='completed' and all(t[k]==x[k] for k in ('project','authorization_sha256','provider_request_sha256','adapter','executable_sha256','command_sha256')) and t['attempt_id']==x['reservation']['attempt_id'],'wrong terminal receipt')
    need(type(t['files']) is list and [r['job'] for r in t['files']]==x['jobs'] and want in t['files'],'wrong returned byte/role/canvas roster')
    need(h.get('format')=='provider-art-charge-1' and h.get('status')=='completed' and h['attempt_id']==t['attempt_id'] and all(h[k]==x[k] for k in ('project','authorization_sha256','provider_request_sha256')) and AD.whole(h['charged_micro']) and h['charged_micro']<=x['reservation']['reserved_micro'],'foreign/over-cap billing evidence')
    return want

def measure_png(path,j):
    # Future actual existing returned image decoder; no image generation.
    import cv2,numpy as np
    p=Path(path);h,raw=W.regular(str(p.resolve()),'design candidate returned bytes',capture=True);w,ht=j['canvas']
    need(not p.is_symlink() and len(raw)<=32*1024*1024 and len(raw)>=33 and raw[:8]==b'\x89PNG\r\n\x1a\n' and raw[12:16]==b'IHDR' and int.from_bytes(raw[16:20],'big')==w and int.from_bytes(raw[20:24],'big')==ht,'wrong PNG signature or exact canvas')
    im=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED)
    need(im is not None and im.dtype==np.uint8 and im.ndim==3 and im.shape[:2]==(ht,w) and im.shape[2] in (3,4),'exact 8-bit RGB(A) raster decode required')
    if im.shape[2]==4:
        visible=int(np.count_nonzero(im[:,:,3]>=16));need(visible>=16,'empty or near-invisible design candidate')
    else:visible=w*ht
    return dict(bytes=len(raw),sha256=h,decoded_pixel_sha256=hashlib.sha256(im.tobytes()).hexdigest(),canvas=[w,ht],channels=im.shape[2],visible_pixels=visible),raw

def _data(rec,i):return W.exact_json(rec[i][0].read_bytes(),'design transport evidence')

def component_distinct(rec,j,measure,raw):
    '''Reject exact reused source bytes or same-canvas decoded copies/mirrors.
    This is not proof of an original component: independent role/anatomy/
    source visual review is still required (crop/repaint semantics unresolved).'''
    if not j.get('independent_component_art'):return
    import cv2,numpy as np
    refs={x['sha256'] for x in j['component']['source_roles']}
    if 'observed_foot' in j['component']:refs.add(j['component']['observed_foot']['sha256'])
    need(measure['sha256'] not in refs,'component return is original reference bytes, not new artwork')
    candidate=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED)
    need(candidate is not None,'invalid returned component decode')
    for h in refs:
        paths=[p for p,a in rec.values() if a['sha256']==h]
        need(paths,'component source reference not in current exact ancestry')
        # Multiple materializations with identical bytes are legitimate; no
        # arbitrary alias path is followed outside already validated ancestry.
        p=paths[0];hh,b=W.regular(str(p.resolve()),'approved component reference',capture=True);need(hh==h,'component reference changed')
        a=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_UNCHANGED);need(a is not None,'approved source reference cannot decode')
        if a.shape==candidate.shape:
            need(not np.array_equal(a,candidate) and not np.array_equal(a[:,::-1],candidate),'component is whole reference picture or mirrored copy')

def current_scope(m,c,rec,selected,guards,item):
    from studio.art_terminal_verifier import verify_design_return_source
    ids,src=roles(rec,selected,SOURCE_KIND);jset=_data(rec,ids['job_set']);x=_data(rec,ids['authorization']);t=_data(rec,ids['terminal_evidence']);h=_data(rec,ids['charge_evidence']);j=job_for(jset,item)
    need(all(not a.get('draft') for _,a in rec.values()),'draft candidate ancestry forbidden')
    need(x['job_set']==PC.pin(rec[ids['job_set']][1]) and x['project']==m.project and x['closure_sha256']==PC.closure_digest(m,ids['job_set']),'stale/foreign job authorization')
    need(h['terminal_evidence_sha256']==rec[ids['terminal_attestation']][1]['sha256'],'wrong independent terminal attestation')
    p,a=rec[src];candidate=dict(kind=DD.RAW_KIND,draft=False,draws=draws(j),sha256=a['sha256'],shot=None,frames=None)
    want=byte_binding(candidate,j,x,t,h,p.stat().st_size)
    PC.approved(c,m,[*selected,*guards])
    reasons,F=DD.standing(m,ids['job_set'],c.root,c.project,x['jobs'])
    need(not reasons and F['auth']['event']==x['owner_art_event'] and F['source']['event']==x['source_event'] and F['inputs']==x['inputs'],'current owner/source/work order no longer approved')
    need(verify_design_return_source(m,x,ids,PC.pin(a),want),'common independently observed terminal/charge source proof absent')
    measure,raw=measure_png(p,j);need(measure['sha256']==want['sha256'] and measure['bytes']==want['bytes'],'decoded candidate differs from terminal bytes')
    component_distinct(rec,j,measure,raw)
    return j,ids,src,measure,raw

def stage_raw(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'no explicit approved existing media copy')
    from studio import media_authority as MA
    MA.active('design-art-raw')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    item=(declared.get('draws') or {}).get('item');j,ids,src,measure,raw=current_scope(live,c,rec,selected,guards,item)
    need(declared==declaration(j,declared['id']),'wrong exact design raster declaration')
    CW.snapshot_same(live,c,rec,selected,guards);W.atomic_output(p,{declared['path']:raw})
    f=p/declared['path']
    try:
        CW.snapshot_same(live,c,rec,selected,guards)
        got,_=measure_png(f,j);need(got==measure,'staged returned bytes changed')
    except Exception:
        if p.resolve()==p and f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode='design-art-raw',output=dict(declared,sha256=measure['sha256']),measurement=measure,selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],provider_authorized=False,art_approved=False,production_release=False)

def raw_gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,why,measure=None):
        out=dict(rule='DAR-01',verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=why,expected='exact current original design returned bytes, independently observed transport, role and decoded canvas',evidence=dict(kind='measured',source='shared independent durable transport and actual decoded raster',checker='assets/design_returns.py',checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
        if measure:out['evidence']['measurement']=measure
        return [out]
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);allrec=PC.exact(m,c,c.id);a=allrec[c.id][1];rec={i:x for i,x in allrec.items() if i!=c.id};selected=[x['id'] for x in a['parents']];guards=[x['id'] for x in a.get('guard_parents',[])]
        j,ids,src,measure,raw=current_scope(m,c,rec,selected,guards,(a.get('draws') or {}).get('item'))
        need(a['kind']==DD.RAW_KIND and not a['draft'] and a.get('draws')==draws(j) and a.get('shot') is None and a.get('frames') is None and a['sha256']==measure['sha256'],'raw target exact scope differs')
        got,_=measure_png(c.file,j);need(got==measure and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==allrec,'raw raster/lineage changed')
        return row('PASS','actual returned candidate raster decoded and byte/role/transport bound; no visual design approval',measure)
    except (Exception,SystemExit):return row('FAIL','design raw byte/role/independent transport evidence refused')

SOURCE_RULES='design-return-source-1'
def original_declaration(j,artifact_id):
    return dict(id=artifact_id,kind=SOURCE_KIND,path='design-return-'+j['id']+'.png',draws=draws(j))

def original_scope(m,c,rec,selected,guards,item):
    ids,_=roles(rec,selected);jset=_data(rec,ids['job_set']);x=_data(rec,ids['authorization']);t=_data(rec,ids['terminal_evidence']);h=_data(rec,ids['charge_evidence']);j=job_for(jset,item)
    need(all(not a.get('draft') for _,a in rec.values()),'draft input cannot authorize returned design bytes')
    need(x['job_set']==PC.pin(rec[ids['job_set']][1]) and x['project']==m.project and x['closure_sha256']==PC.closure_digest(m,ids['job_set']),'stale/foreign job authorization')
    need(h['terminal_evidence_sha256']==rec[ids['terminal_attestation']][1]['sha256'],'wrong independent terminal attestation')
    rows=[r for r in t['files'] if r['job']==item];need(len(rows)==1,'missing actual design role return')
    want=rows[0];candidate=dict(kind=DD.RAW_KIND,draft=False,draws=draws(j),sha256=want['sha256'],shot=None,frames=None)
    need(byte_binding(candidate,j,x,t,h,want['bytes'])==want,'returned design source mismatch')
    PC.approved(c,m,[*selected,*guards])
    reasons,F=DD.standing(m,ids['job_set'],c.root,c.project,x['jobs'])
    need(not reasons and F['auth']['event']==x['owner_art_event'] and F['source']['event']==x['source_event'] and F['inputs']==x['inputs'],'current owner/source/work order no longer approved')
    return j,ids,x,want

def stage_original(m,root,project,selected,guards,output,declared,*,approved_media=False):
    from studio.art_terminal_verifier import read_design_return_source
    need(approved_media is True,'no explicit approval to materialize existing returned media')
    from studio import media_authority as MA
    MA.active('design-art-return-bytes')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    j,ids,x,want=original_scope(live,c,rec,selected,guards,(declared.get('draws') or {}).get('item'))
    need(declared==original_declaration(j,declared['id']),'wrong exact derived design return declaration')
    raw=read_design_return_source(live,x,ids,want);CW.snapshot_same(live,c,rec,selected,guards);W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        CW.snapshot_same(live,c,rec,selected,guards);measure,_=measure_png(f,j)
        need(measure['sha256']==want['sha256'] and measure['bytes']==want['bytes'],'derived return differs from actual terminal bytes')
        component_distinct(rec,j,measure,raw)
    except Exception:
        if p.resolve()==p and f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=SOURCE_RULES,mode='design-art-return-bytes',output=dict(declared,sha256=want['sha256']),measurement=measure,selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],provider_authorized=False,art_approved=False,production_release=False)

def source_gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,why):return [dict(rule='DRS-01',verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=why,expected='exact derived original returned design bytes from shared durable independent transport',evidence=dict(kind='measured',source='current independently observed return and actual decoded raster',checker='assets/design_returns.py',checker_version=SOURCE_RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))]
    try:
        from studio.art_terminal_verifier import verify_design_return_source
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);allrec=PC.exact(m,c,c.id);a=allrec[c.id][1];rec={i:x for i,x in allrec.items() if i!=c.id};selected=[x['id'] for x in a['parents']];guards=[x['id'] for x in a.get('guard_parents',[])]
        need(a['kind']==SOURCE_KIND and not a['draft'] and not a['id'].startswith('src:') and a.get('shot') is None and a.get('frames') is None,'design returned bytes must be derived, not source grant root')
        j,ids,x,want=original_scope(m,c,rec,selected,guards,(a.get('draws') or {}).get('item'))
        need(a['draws']==draws(j) and a['sha256']==want['sha256'] and verify_design_return_source(m,x,ids,PC.pin(a),want),'wrong actual derived source return')
        got,raw=measure_png(c.file,j);need(got['sha256']==want['sha256'] and got['bytes']==want['bytes'],'derived original raster differs')
        component_distinct(rec,j,got,raw)
        return row('PASS','independent original returned bytes and exact decoded canvas; no visual approval')
    except (Exception,SystemExit):return row('FAIL','derived design source return or shared terminal proof refused')

def batch_document(m,c,rec,selected,guards):
    from finish.art_dispatch_store import Store
    from studio.art_terminal_verifier import verify_terminal_delivery
    raws=[i for i in selected if rec[i][1]['kind']==DD.RAW_KIND]
    need(raws,'empty design candidate return batch')
    ids,_=roles(rec,[i for i in selected if i not in raws]);x=_data(rec,ids['authorization']);jobs=_data(rec,ids['job_set']);t=_data(rec,ids['terminal_evidence']);h=_data(rec,ids['charge_evidence']);s=_data(rec,ids['settlement_attestation'])
    PC.approved(c,m,[*selected,*guards]);files=[]
    for i in raws:
        a=rec[i][1];j=job_for(jobs,(a.get('draws') or {}).get('item'))
        need(DJ.live(m,i,'raw-provenance'),'missing independent current design raw witness')
        want=byte_binding(a,j,x,t,h,rec[i][0].stat().st_size)
        files.append(dict(want,raw=PC.pin(a)))
    d=dict(format=DD.RETURN_FORMAT,version=DD.RETURN_RULES,**{k:PC.pin(rec[i][1]) for k,i in ids.items()},
           authorization_sha256=x['authorization_sha256'],attempt_id=x['reservation']['attempt_id'],scope_sha256=x['scope_sha256'],
           reservation_event_sha256=s['reservation_event_sha256'],terminal_event_sha256=s['terminal_event_sha256'],store_head_sha256=s['terminal_event_sha256'],
           charged_micro=h['charged_micro'],files=sorted(files,key=lambda r:r['job']),fixture=False,art_approved=False)
    DD.delivery_shape(d,x,jobs);st=Store(m,'live');snap=st.snapshot();settled=st.settlement_record(snap['head'],d['attempt_id'])
    need(verify_terminal_delivery(m,x,d,settled,raw_kind=DD.RAW_KIND),'shared independent settled design candidate return refused')
    return d

def complete_document(jobpin,jobs,batches):
    """Pure completeness, cannot certify actual receipt signatures or pixels.
    batches supplied only by actual current raw witness replay below."""
    by={j['id']:j for j in jobs['jobs']};need(by and len(by)==len(jobs['jobs']),'invalid design job roster')
    out={};raw_ids=set();pixel_hashes=set()
    for pin,rows in batches:
        need(pin['kind']==DD.RETURN_KIND and rows,'wrong candidate batch role')
        for j,r,measurement in rows:
            i=j['id'];need(i in by and by[i]==j and i not in out,'foreign, duplicate or wrong candidate role')
            need(r['kind']==DD.RAW_KIND and r['id'] not in raw_ids and r['sha256']==measurement['sha256'] and measurement['canvas']==j['canvas'] and W.ishex(measurement['decoded_pixel_sha256']),'raw candidate measurement mismatch')
            need(measurement['decoded_pixel_sha256'] not in pixel_hashes,'same decoded candidate picture reused across distinct design roles')
            raw_ids.add(r['id']);pixel_hashes.add(measurement['decoded_pixel_sha256'])
            out[i]=dict(job=i,subject=j['subject'],role=j['role'],state=j['state'],raw=r,batch=pin,measurement=measurement)
    need(set(out)==set(by),'complete candidate pack missing required role/view/job')
    return dict(format=PACK_FORMAT,authority='COMPLETE_RETURNED_CANDIDATES_ONLY_NOT_APPROVED_DESIGN_OR_RIG',job_set=jobpin,items=[out[i] for i in sorted(out)],art_approved=False,production_release=False)

def pack_document(m,c,rec,selected,guards):
    from gateset import witness_rows
    from policy import POLICY
    by=[i for i in selected if rec[i][1]['kind']==DD.JOB_KIND];bs=[i for i in selected if rec[i][1]['kind']==DD.RETURN_KIND]
    need(len(by)==1 and bs and set(by+bs)=={i for i in selected if rec[i][1]['kind']!='code'},'exact selected job and returned candidate batches')
    pc=PC.pin(rec[by[0]][1]);jobs=_data(rec,by[0]);PC.approved(c,m,[*selected,*guards]);batches=[]
    for i in bs:
        batch=_data(rec,i);need(batch['job_set']==pc and DJ.live(m,i,'design-candidate'),'stale or foreign candidate batch witness')
        rows=[]
        for x in batch['files']:
            r=x['raw'];a=rec[r['id']][1];need(PC.pin(a)==r and r['id'] in m._upstream(i),'candidate byte outside exact batch lineage')
            rv=POLICY['gates'].get(DD.RAW_KIND,{}).get('raw-provenance')
            e=witness_rows(m,r['id'],a['version'],a['fp'],'raw-provenance',rv) if rv else None
            hit=[z['evidence']['measurement'] for z in e or [] if z['rule']=='DAR-01' and z['verdict']=='PASS' and 'measurement' in z['evidence']]
            need(len(hit)==1 and DJ.live(m,r['id'],'raw-provenance'),'missing actual measured candidate raw evidence')
            j=job_for(jobs,x['job']);rows.append((j,r,hit[0]))
        batches.append((PC.pin(rec[i][1]),rows))
    return complete_document(pc,jobs,batches)

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    need(type(code_only) is bool and mode in ('design-candidate-batch','design-candidate-pack'),'wrong candidate metadata mode')
    if code_only:
        need(output is None,'code-only cannot stage')
        return dict(format=PACK_FORMAT,authority='CODE_ONLY_NO_CANDIDATE_ARTIFACT',provider_authorized=False,production_release=False)
    kind,name,fn=(DD.RETURN_KIND,'design-candidate-batch.json',batch_document) if mode=='design-candidate-batch' else (PACK_KIND,'design-candidate-pack.json',pack_document)
    need(type(declared) is dict and set(declared)=={'id','kind','path'} and declared['kind']==kind and RO.matches(declared,dict(id=declared['id'],kind=kind,path=name)) and AD.ident(declared['id']),'wrong exact candidate metadata declaration')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    d=fn(live,c,rec,selected,guards);CW.snapshot_same(live,c,rec,selected,guards);raw=W.canon(d)+b'\n';name=declared['path'];W.atomic_output(p,{name:raw});f=p/name
    try:
        CW.snapshot_same(live,c,rec,selected,guards);need(f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw),'candidate metadata changed')
    except Exception:
        if p.resolve()==p and f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=PACK_FORMAT,mode=mode,output=dict(id=declared['id'],kind=kind,path=name,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],provider_authorized=False,art_approved=False,production_release=False)

def pack_gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,why):return [dict(rule='DCP-01',verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=why,expected='all distinct exact design candidate roles complete, not C2/C3 or artwork approval',evidence=dict(kind='measured',source='current independent received candidate raw witnesses',checker='assets/design_returns.py',checker_version=PACK_FORMAT,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))]
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);allrec=PC.exact(m,c,c.id);a=allrec[c.id][1];rec={i:x for i,x in allrec.items() if i!=c.id}
        need(a['kind']==PACK_KIND and not a['draft'],'wrong distinct candidate pack kind')
        d=pack_document(m,c,rec,[x['id'] for x in a['parents']],[x['id'] for x in a.get('guard_parents',[])])
        need(d==W.exact_json(c.file.read_bytes(),'design candidate pack'),'candidate pack differs from independently derived completeness')
        return row('PASS','complete distinct returned design candidate roster; no C2/C3 or visual approval')
    except (Exception,SystemExit):return row('FAIL','candidate pack incomplete, foreign, stale or unverified')

REGISTRY=[dict(id=id,family='design-returns',purpose=purpose,applies_to=['studio'],inputs=inputs,unit='item',tolerance='exact role and byte lineage',tolerance_source='independent same transport evidence and decoded raster',department='assets',severity='blocking',checker='assets/design_returns.py:'+fn,controls=['f_design_returns:test_exact_identity'],faults=['f_design_returns:test_wrong_role_or_duplicate']) for id,purpose,inputs,fn in (
    ('DRS-01','derived original return from actual shared transport',[DD.JOB_KIND,SOURCE_KIND],'source_gate'),
    ('DAR-01','actual raw design candidate exact original bytes and role',[SOURCE_KIND,DD.RAW_KIND],'raw_gate'),
    ('DCP-01','complete distinct returned candidate design pack',[DD.RETURN_KIND,PACK_KIND],'pack_gate'))]
