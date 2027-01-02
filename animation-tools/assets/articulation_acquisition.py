"""Private, source-bound independent visible acquisition; no amodal inference.

Actual execution requires a current exact signed media stage and one real
enrolled, explicitly local/no-provider observer. The subprocess receives
only a freshly decoded picture and fixed output filename; no renderer labels,
units, paths or projection. A saved receipt never substitutes for the live
in-process witness. Independent amodal input remains an external reviewed
evidence obligation.
"""
import base64, hashlib, json, os, signal, subprocess, sys, tempfile
from pathlib import Path
from assets import articulation_observer as AO, design_adoption as DA
from assets.design_paths import resolve
from finish import production_cels as PC, production_cel_worker as CW
from motion import worker as W
from studio import media_authority as MA
import observer as OB
from manifest import Manifest

ACQUIRE='articulation-observer-acquisition'
FORMAT='articulation-observer-acquisition-1'
MASK_RULE='articulation-visible-acquisition-1'
RESPONSE_RULE='articulation-response-acquisition-1'
MODES=(ACQUIRE,AO.VISIBLE,AO.RETURN_SOURCE)
MAX_PARTS=1024
MAX_ENCODED=128*1024*1024
class Hold(ValueError):pass

def need(ok,msg):
    if not ok:raise ValueError(msg)

def mask_path(job,unit):
    need(W.ishex(job) and isinstance(unit,str) and unit,'invalid exact mask identity')
    return 'visible-'+job+'-'+W.sha(unit.encode())+'.png'

def declaration(mode,id,job,unit=None):
    need(mode in MODES and DA.plain(id) and W.ishex(job),'invalid acquisition declaration')
    path={ACQUIRE:'observer-acquisition-'+job+'.json',AO.RETURN_SOURCE:'observer-response-'+job+'.json'}.get(mode)
    if mode==AO.VISIBLE:path=mask_path(job,unit)
    return dict(id=id,kind=mode,path=path)

def validate_declaration(mode,o):
    import re
    need(type(o) is dict and set(o)=={'id','kind','path'} and DA.plain(o['id']) and o['kind']==mode and mode in MODES and type(o['path']) is str,'invalid exact signed acquisition declaration')
    prefix={ACQUIRE:'observer-acquisition-',AO.VISIBLE:'visible-',AO.RETURN_SOURCE:'observer-response-'}[mode]
    suffix=r'[a-f0-9]{64}\.json' if mode!=AO.VISIBLE else r'[a-f0-9]{64}-[a-f0-9]{64}\.png'
    need(re.fullmatch(prefix+suffix,o['path']) is not None,'noncanonical acquisition output path')
    return o

def enrolled(job):
    identity=AO.observer_identity()
    if identity is None or job.get('observer')!=identity or job.get('status')!='CURRENT_ENROLLED_OBSERVER_JOB':raise Hold('no unique exact enrolled independent observer')
    x=OB.enrollment(identity['name']);e=x['entry']
    if e is None or x['origin']!='real' or e.get('execution')!='local-no-provider':raise Hold('actual local-no-provider observer enrollment unavailable')
    return identity

def answer_parts(job,answer):
    """Canonical conversion after blind return; no filesystem access."""
    need(type(answer) is dict and set(answer)=={'parts'} and type(answer['parts']) is list,'malformed blind reply')
    need(type(job['units']) is list and 0<len(job['units'])<=MAX_PARTS and len(set(job['units']))==len(job['units']),'invalid owed units')
    need(len(answer['parts'])<=MAX_PARTS,'too many observed parts')
    parts=[];masks={};seen=set();total=0
    for part in answer['parts']:
        need(type(part) is dict and set(part)<= {'id','visible_png','landmarks'} and 'id' in part,'unexpected raw observer field (including amodal)')
        u=part['id'];need(type(u) is str and u in job['units'] and u not in seen,'foreign or duplicate independently observed unit');seen.add(u)
        ref=None;raw=part.get('visible_png')
        if raw is not None:
            need(type(raw) is str and 0<len(raw)<=64*1024*1024,'invalid returned mask bytes')
            total+=len(raw);need(total<=MAX_ENCODED,'total observer mask bytes exceed bound')
            b=base64.b64decode(raw,validate=True);need(b and base64.b64encode(b).decode()==raw,'noncanonical returned mask bytes')
            ref={'path':mask_path(job['job'],u),'sha256':W.sha(b)}
            masks[u]={'ref':ref,'base64':raw}
        lm=part.get('landmarks') or {};need(type(lm) is dict,'invalid returned landmarks')
        parts.append(dict(id=u,amodal=None,visible=ref,landmarks=lm))
    return parts,masks

def blind(job,picture):
    """Future actual execution; no callers can supply a launch callback."""
    MA.active(ACQUIRE)
    identity=enrolled(job)
    import cv2,numpy as np
    raw=Path(picture).read_bytes()
    need(W.sha(raw)==job['picture']['sha256'],'wrong independently registered picture bytes')
    px=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_COLOR)
    need(px is not None,'picture cannot be decoded')
    runjob=OB.begin(identity['name'])
    need(runjob['code']==identity['code'] and runjob['version']==identity['version'],'enrolled identity changed')
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);need(cv2.imwrite(str(d/'picture.png'),px),'blind picture write failed')
        MA.active(ACQUIRE);need(enrolled(job)==identity,'observer changed before execution')
        proc=subprocess.Popen([sys.executable,'-I',runjob['script'],*runjob['command'],'picture.png','seen.json'],cwd=d,env=dict(PATH=os.environ.get('PATH',''),PYTHONDONTWRITEBYTECODE='1'),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
        try:exit=proc.wait(600)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid,signal.SIGKILL);proc.wait();raise Hold('observer timed out; no retry or accepted evidence')
        finally:
            # Reap descendants in its dedicated group as well.
            try:os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:pass
        p=d/'seen.json';need(exit==0 and p.is_file() and not p.is_symlink() and p.stat().st_size<=MAX_ENCODED+1024*1024,'observer stopped without exact bounded reply')
        answer=W.exact_json(p.read_bytes(),'blind observer reply')
    MA.active(ACQUIRE);need(enrolled(job)==identity,'observer changed during execution')
    parts,masks=answer_parts(job,answer)
    # Validate actual returned *visible* masks, not renderer or inferred alpha.
    for row in masks.values():
        b=base64.b64decode(row['base64'],validate=True)
        x=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_UNCHANGED)
        need(x is not None and x.ndim==2 and x.shape==px.shape[:2] and x.dtype==np.uint8 and np.all(np.isin(x,[0,255])),'observer returned invalid visible mask')
    receipt=OB.finish(runjob,raw,px.tobytes(),job['clock'],job['bound'],job['units'],parts,proc.pid,exit)
    observed=dict(source='observer',observer={'name':identity['name'],'version':identity['version']},parts=parts,receipt=receipt)
    AO.receipt_scope(job,observed)
    return observed,masks

def record(job,pin,observed,masks):
    return dict(format=FORMAT,job=pin,picture=job['picture'],observed=observed,visible=masks,authority='PRIVATE_ACTUAL_BLIND_VISIBLE_ONLY',amodal_available=False,production_release=False)

def exact_record(job,pin,doc):
    need(type(doc) is dict and set(doc)=={'format','job','picture','observed','visible','authority','amodal_available','production_release'},'wrong acquisition record fields')
    obs=doc['observed'];rows=doc['visible'];need(type(rows) is dict,'wrong exact visible mask roster')
    AO.receipt_scope(job,obs)
    need(type(obs['parts']) is list and len(obs['parts'])<=MAX_PARTS and len(rows)<=MAX_PARTS,'invalid observation count')
    want={};seen=set();total=0
    for p in obs['parts']:
        u=p['id'];ref=p.get('visible');need(type(u) is str and u in job['units'] and u not in seen and set(p)=={'id','amodal','visible','landmarks'},'foreign/duplicate raw returned unit');seen.add(u)
        if ref is None:continue
        need(u not in want and u in rows and ref==rows[u]['ref'] and ref['path']==mask_path(job['job'],u),'visible receipt/mask binding mismatch')
        x=rows[u];need(set(x)=={'ref','base64'} and type(x['base64']) is str,'unexpected mask record fields');total+=len(x['base64']);need(total<=MAX_ENCODED,'total returned bytes exceed bound');b=base64.b64decode(x['base64'],validate=True)
        need(b and base64.b64encode(b).decode()==x['base64'] and W.sha(b)==ref['sha256'],'visible returned bytes changed')
        want[u]=x
    need(set(rows)==set(want) and doc==record(job,pin,obs,want),'unexpected/stale private acquisition record')
    return want

def _identity(st,a,out,parents):
    """Metadata only. A logical receipt name never authorizes a file read."""
    from studio import lineage,run
    import re
    expect=[{k:p[k] for k in ('id','version','fp','sha256')} for p in parents]
    need(a['kind']==out['kind'] and a['id']==out['id'] and a['draft'] is False
         and W.ishex(a['sha256']) and run.coordinator_mode(st)==out['kind']
         and st['makes']==[out] and st['inputs']==[p['id'] for p in parents]
         and not st.get('guard_inputs') and PC.same(a['parents'],expect),
         'wrong acquisition producer, selected parent pin or declaration')
    path=Path(a['path'])
    need(path.as_posix()==a['path'] and len(path.parts)==4 and path.parts[:2]==('.store',st['id'])
         and path.name==out['path'] and re.fullmatch(lineage.key_of(st,a)+r'-[a-f0-9]{12}-[1-9][0-9]*',path.parts[2]),
         'wrong published acquisition identity')

def _visible_map(job,refs,observer,acquisition,rows):
    """One published output per independently reported unit. Never edit refs."""
    need(observer['kind']==AO.JOB and acquisition['kind']==ACQUIRE
         and observer['id']!=acquisition['id'] and len(rows)==len(refs),
         'wrong observer, acquisition or visible roster')
    owed={mask_path(job,u):u for u in refs}
    need(len(owed)==len(refs),'ambiguous logical visible name')
    paths={};seen=set();stages=set()
    for st,a in rows:
        logical=Path(a['path']).name
        unit=owed.pop(logical,None)
        need(unit is not None and a['id'] not in seen and st['id'] not in stages
             and refs[unit]==dict(path=logical,sha256=a['sha256']),
             'missing, repeated or changed acquired visible mask')
        _identity(st,a,declaration(AO.VISIBLE,a['id'],job,unit),[observer,acquisition])
        paths[unit]=dict(path=a['path'],sha256=a['sha256'])
        seen.add(a['id']);stages.add(st['id'])
    need(not owed,'unused actual visible mask')
    return paths

def visible_paths(m,c,rec,ji,ai,J,refs,masks,*,response=None):
    """Resolve logical units only through the current verified publication.

    The response gate replays the original acquisition. Later consumers must
    additionally prove that exact response selected these same mask versions.
    """
    from studio import lineage
    pi=J['picture']['id']
    observer,acquisition,picture=(PC.pin(rec[i][1]) for i in (ji,ai,pi))
    need(PC.same(picture,J['picture']) and picture['kind']==AO.AP.PICTURE
         and pi in m._upstream(ji) and len(masks)==len(set(masks)),
         'foreign observer picture or duplicate mask')
    wanted={ji,pi,ai,*masks}
    if response is not None:wanted.add(response)
    producers={}
    for st in c.project['stages']:
        for o in st.get('makes',[]):
            i=o['id']
            if i in wanted:
                need(i not in producers,'duplicate acquisition producer')
                producers[i]=st
    need(set(producers)==wanted and len({st['id'] for st in producers.values()})==len(wanted),
         'missing or shared acquisition producer')
    def current(i,gate):
        st=producers[i];p,a=rec[i]
        need(all(x in producers for x in PC.selected(a))
             and st.get('needs')==[producers[x]['id'] for x in PC.selected(a)]
             and a['id']==i and a==m.d['artifacts'][i] and p==resolve(m.root,a['path'])
             and all(rec[g][1]['kind']=='code' for g in PC.guarded(a))
             and DA.approved_live(m,i,gate) and lineage.proven(m,i,st),
             'unverified or stale acquisition publication')
        return st,a
    _identity(*current(ai,'acquisition'),declaration(ACQUIRE,ai,J['job']),[observer,picture])
    rows=[]
    for i in masks:
        need({ai,ji,pi}<=m._upstream(i),'wrong acquired visible mask ancestry')
        rows.append(current(i,'visible-acquisition'))
    paths=_visible_map(J['job'],refs,observer,acquisition,rows)
    if response is not None:
        _identity(*current(response,'response-acquisition'),declaration(AO.RETURN_SOURCE,response,J['job']),
                  [observer,acquisition,*[PC.pin(a) for st,a in rows]])
    return paths

def roles(m,c,rec,selected,guards,mode):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];ji=DA._role(rec,ids,AO.JOB)
    need(DA.approved_live(m,ji,'observer-job'),'exact live observer job not accepted')
    J=DA._read(rec,ji);pin=PC.pin(rec[ji][1]);enrolled(J)
    PC.approved(c,m,[*selected,*guards])
    if mode==ACQUIRE:
        pi=DA._role(rec,ids,AO.AP.PICTURE);need(set(ids)=={ji,pi} and J['picture']==PC.pin(rec[pi][1]) and ji in rec and pi in m._upstream(ji),'wrong exact observer picture/job selected ancestry')
        return ji,J,pin,pi,None,None
    ai=DA._role(rec,ids,ACQUIRE);need(DA.approved_live(m,ai,'acquisition') and ji in m._upstream(ai),'missing live exact private acquisition')
    D=DA._read(rec,ai);V=exact_record(J,pin,D)
    if mode==AO.VISIBLE:
        need(set(ids)=={ji,ai},'wrong visible acquisition role set')
    else:
        masks=[i for i in ids if rec[i][1]['kind']==AO.VISIBLE];need(set(ids)=={ji,ai,*masks},'wrong response acquisition role set')
        visible_paths(m,c,rec,ji,ai,J,{u:x['ref'] for u,x in V.items()},masks)
    return ji,J,pin,ai,D,V

def derive(m,c,rec,selected,guards,declared,mode):
    ji,J,pin,ai,D,V=roles(m,c,rec,selected,guards,mode)
    if mode==ACQUIRE:raise ValueError('private acquisition never replay-launches through gate')
    if mode==AO.VISIBLE:
        hits=[x for u,x in V.items() if declaration(mode,declared['id'],J['job'],u)==declared]
        need(len(hits)==1,'wrong/absent exact visible mask declaration')
        return base64.b64decode(hits[0]['base64'],validate=True)
    need(declared==declaration(mode,declared['id'],J['job']),'wrong exact response declaration')
    return W.canon(dict(format='articulation-observer-response-source-1',job=pin,observed=D['observed']))+b'\n'

def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(mode in MODES and approved_media is True,'explicit future approved actual acquisition/materialization required')
    MA.active(mode) # before any picture or returned mask bytes are read
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    if mode==ACQUIRE:
        ji,J,pin,pi,_,_=roles(live,c,rec,selected,guards,mode)
        need(declared==declaration(mode,declared['id'],J['job']),'wrong exact private acquisition output')
        CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode)
        O,V=blind(J,rec[pi][0]);D=record(J,pin,O,V);exact_record(J,pin,D);raw=W.canon(D)+b'\n'
    else:raw=derive(live,c,rec,selected,guards,declared,mode)
    CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode);CW.attempt_folder(live,p)
    W.atomic_output(p,{declared['path']:raw})
    f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode);need(W.sha(f.read_bytes())==W.sha(raw),'private acquisition staged bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(mode=mode,output=dict(declared,sha256=W.sha(raw)),provider_authorized=False,production_release=False)

def amodal_intake_request(job,pin,layer,unit):
    """External independent reviewer template, not an alpha observation.
    No automatic acquisition or renderer-derived fallback; signed source and
    exact independently supplied mask are checked by AO.amodal_scope.
    """
    need(layer in job['layers'] and unit in job['units'],'foreign amodal reviewer scope')
    return dict(format='articulation-amodal-intake-request-1',job=pin,layer=layer,unit=unit,source_kind=AO.AMODAL_SOURCE,mask_kind=AO.AMODAL,required_review=AO.AMODAL_REVIEW,rule_version=AO.AMODAL_REVIEW_RULE,method='independent-expected-silhouette-observation',status='HELD_UNTIL_INDEPENDENT_SOURCE_AND_REVIEW',renderer_mask_allowed=False)

def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule,rv={ACQUIRE:('AOX-01',FORMAT),AO.VISIBLE:('AOX-02',MASK_RULE),AO.RETURN_SOURCE:('AOX-03',RESPONSE_RULE)}[mode]
    def row(v,msg):return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=msg,expected='exact live independent image-only acquisition and unchanged visible bytes/receipt',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current exact independent acquisition',checker='assets/articulation_acquisition.py',checker_version=rv,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);full=PC.exact(m,c,c.id);a=full[c.id][1];rec={i:x for i,x in full.items() if i!=c.id};s=[r['id'] for r in a['parents']];g=[r['id'] for r in a.get('guard_parents',[])];declared=dict(id=c.id,kind=mode,path=c.file.name)
        need(not a['draft'],'draft cannot be actual acquisition evidence')
        if mode==ACQUIRE:
            _,J,pin,_,_,_=roles(m,c,rec,s,g,mode);need(declared==declaration(mode,c.id,J['job']),'wrong exact acquisition filename');exact_record(J,pin,W.exact_json(c.file.read_bytes(),'private acquisition'))
        else:need(c.file.read_bytes()==derive(m,c,rec,s,g,declared,mode),'actual materialized bytes mismatch')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==full,'current acquisition ancestry changed')
        return row('PASS','current exact blind acquisition and immutable visible return bytes only; no amodal or release')
    except (Hold,AO.Hold) as e:return row('NEEDS REVIEW',str(e)[:250])
    except (Exception,SystemExit):return row('FAIL','invalid actual independent acquisition or visible return')

REGISTRY=[dict(id=i,family='independent-pose-observation',purpose=p,applies_to=['studio'],inputs=[AO.JOB,AO.AP.PICTURE,ACQUIRE,AO.VISIBLE,AO.RETURN_SOURCE],unit='item',tolerance='exact current-process witness and immutable returned bytes',tolerance_source='blind local observer with exact signed owner stage',department='character',severity='blocking',checker='assets/articulation_acquisition.py:gate',controls=[],faults=['f_articulation_acquisition:test_unapproved','f_articulation_acquisition:test_receipt'],note='No actual enrolled local observer or live acquisition test; renderer mask and inferred amodal impossible') for i,p in [('AOX-01','private image-only acquisition'),('AOX-02','exact independently observed visible bytes'),('AOX-03','exact immutable response with independent masks')]]
