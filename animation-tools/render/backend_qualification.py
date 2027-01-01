"""Typed independent fixed local Bloodshot isolation qualification.

An owner/reviewer signature over a list of 'checked' booleans is not an
actual isolation witness. This metadata adapter requires a separately
registered independently observed exact host/executable/transport test
record and the shipped current real verifier enrollment. No runtime is
enrolled today. It never launches a process, decodes media, downloads
anything or grants render permission. The actual isolated transport is IB.
"""
from pathlib import Path
from types import MappingProxyType
import time
from finish import production_cels as PC,production_cel_worker as CW
from render import isolated_backend as IB,raster_provenance as RPV,proof_on_record as P,native_raster_worker as W
from world import background_gate as G
from motion import worker as MW
from studio import media_authority as MA,signer as SG
RULES='bloodshot-runtime-qualification-2';KIND='bloodshot-runtime-observation';WORKER='render/backend_qualification.py'
MODE=IB.KIND;OUT='bloodshot-backend.json';ROLES=['renderrequest','bloodshotlayers',IB.EXE_KIND,KIND]
# Only shipped, experimentally validated independent local verifier
# identities can be enrolled. No arbitrary caller callbacks or mock entries.
CAPABILITIES=MappingProxyType({})
# Actual independent runtime observer completion, never loaded from a
# caller's record. Real enrollment/verification implementation pending.
_OBSERVED={}
need=PC.need
OUTCOMES={
'exact_executable':'PINNED_EXECUTABLE_ONLY',
'job_read_only':'JOB_WRITE_DENIED',
'host_home_denied':'HOST_HOME_READ_DENIED',
'outside_write_denied':'OUTSIDE_WRITE_DENIED',
'network_denied':'NETWORK_DENIED',
'fork_denied':'FORK_DENIED',
'private_home_cwd':'PRIVATE_HOME_AND_CWD_OBSERVED',
'process_reaped':'ENTIRE_PROCESS_GROUP_ABSENT'}
MAX_AGE_NS=24*60*60*1_000_000_000

def pin(a):return PC.pin(a)

def transport_hash():
    # Includes the actual scene writer, fixed command/profile implementation,
    # process supervisor and current owner source/scope authority.
    names=('render/isolated_backend.py',WORKER,'render/worker.py','render/candidate_coordinator.py','render/bloodshot_scene.py','studio/media_authority.py','studio/manifest.py','studio/source_review_identity.py','studio/art_terminal_verifier.py')
    base=Path(__file__).resolve().parents[1]
    return PC.digest([[n,P.sha(P.safe_bytes(base/n,P.MAX_JSON))] for n in names])

def observation_shape(d,project,exe,host,*,now_ns=None):
    PC.keys(d,'format project executable host sandbox_sha256 policy_sha256 transport_sha256 capability verifier tested_ns probes reviewer','independent runtime observation')
    need(set(exe)=={'id','kind','version','fp','sha256'} and isinstance(exe['id'],str) and exe['id'] and type(exe['version']) is int and exe['version']>0 and PC.hx(exe['fp']) and PC.hx(exe['sha256']),'exact immutable executable pin required')
    need(d['format']==RULES and d['project']==project and d['executable']==exe and exe['kind']==IB.EXE_KIND and d['host']==host and host['system']=='Darwin','foreign local runtime/project/executable')
    need(all(PC.hx(d[k]) for k in ('sandbox_sha256','policy_sha256','transport_sha256')) and isinstance(d['capability'],str) and d['capability'],'invalid fixed runtime/tool pins')
    v=d['verifier'];PC.keys(v,'name code_sha256 protocol','independent verifier identity');need(isinstance(v['name'],str) and v['name'] and PC.hx(v['code_sha256']) and v['protocol']==RULES,'unsupported independent runtime verifier')
    now_ns=time.time_ns() if now_ns is None else now_ns;when=d['tested_ns'];need(type(when) is int and 0<=now_ns-when<=MAX_AGE_NS,'runtime witness expired or from future')
    rows=d['probes'];need(isinstance(rows,list) and [r.get('id') for r in rows]==list(IB.CHECKS),'missing/foreign/duplicate actual isolation probes')
    evidence=set();commands=set()
    for p in rows:
        PC.keys(p,'id outcome command_sha256 transcript_sha256 started_ns finished_ns process_id exit_code reaped','independent runtime probe')
        need(p['outcome']==OUTCOMES[p['id']] and p['reaped'] is True and type(p['exit_code']) is int and p['exit_code']==0,'independent isolation probe failed or group not fully reaped')
        need(type(p['started_ns']) is type(p['finished_ns']) is int and 0<p['started_ns']<=p['finished_ns']<=when and when-p['started_ns']<=MAX_AGE_NS and type(p['process_id']) is int and p['process_id']>0,'invalid measured runtime probe scope')
        need(PC.hx(p['transcript_sha256']) and PC.hx(p['command_sha256']) and p['transcript_sha256'] not in evidence and p['command_sha256'] not in commands,'repeated or malformed independent probe execution evidence')
        evidence.add(p['transcript_sha256']);commands.add(p['command_sha256'])
    return d

def facts(m,d):
    x=d['executable'];return SG.facts(action='review-real-local-renderer-isolation',project=m.project,artifact=x['id'],version=x['version'],fingerprint=x['fp'],sha256=x['sha256'],gate='bloodshot-runtime-review',rule='BRQ-01',rule_version=RULES,entity=d['verifier']['name'],unit='isolation-probe',units=list(IB.CHECKS),decision='PASS',evidence=PC.digest({k:v for k,v in d.items() if k!='reviewer'}))

def independent(m,d,artifact):
    sig=d['reviewer'];want=facts(m,d);PC.wait(isinstance(sig,dict),'independent runtime reviewer missing')
    need(set(sig)==set(SG.FORM)|{'sig'} and all(sig.get(k)==v for k,v in want.items() if k not in ('signer','key_id','event','time')),'untrusted current independent runtime probe review')
    from studio import source_review_identity as SRI
    reviewer=SRI.role(m,sig,'reviewer')
    v=CAPABILITIES.get(d['capability']);PC.wait(v is not None,'actual independent local runtime verifier not enrolled')
    need(v==dict(verifier=d['verifier'],host=d['host'],executable_sha256=d['executable']['sha256'],sandbox_sha256=d['sandbox_sha256'],policy_sha256=d['policy_sha256'],transport_sha256=d['transport_sha256']),'foreign runtime verifier capability or local implementation')
    # A detached signed transcript or a caller-claimed PASS cannot create
    # a process observation. The independently enrolled verifier must have
    # actually observed these exact probes, recorded under this manifest.
    key=(str(Path(m.path).resolve()),artifact['sha256'])
    PC.wait(_OBSERVED.get(key)==PC.digest(d),'actual independently observed runtime isolation not witnessed in this coordinator')
    return reviewer

def given(c):
    m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id]
    need(a['kind']==KIND and not a['draft'] and p==Path(c.file).resolve() and not PC.selected(a) and not PC.guarded(a),'foreign independent runtime observation source')
    d=RPV.jd(rec,c.id);observation_shape(d,m.project,d['executable'],IB.host());independent(m,d,a)
    return d

def finding(c,v,msg):
    a=c.m.d['artifacts'][c.id]
    return [dict(rule='BRQ-01',verdict=v,entity=c.id,shot='all',frames=None,unit='backend',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=str(msg)[:250],expected='actual independently witnessed exact local executable and isolation probes, not signed checked booleans',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]

def gate(c):
    try:given(c);return finding(c,'PASS','actual independently observed exact runtime isolation only')
    except PC.Hold as e:return finding(c,'NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return finding(c,'FAIL',e)

def require_current(m,c,rec,oid,exe):
    """Exact direct registered current independent runtime proof."""
    a=rec[oid][1];need(a['kind']==KIND and not a['draft'] and not PC.selected(a) and not PC.guarded(a),'runtime qualification must be independent supplied proof')
    d=RPV.jd(rec,oid);observation_shape(d,m.project,exe,IB.host())
    PC.approved(c,m,[oid])
    reviewer=independent(m,d,a)
    need(d['sandbox_sha256']==IB.sha(IB.safe_path(IB.SANDBOX)) and d['policy_sha256']==IB.policy_hash() and d['transport_sha256']==transport_hash(),'actual sandbox or shipped fixed transport changed')
    return d,reviewer

def declaration(o):
    PC.keys(o,'id kind path','exact backend output')
    from studio import role_output as RO
    need(PC.AD.ident(o['id']) and RO.matches(o,dict(id=o['id'],kind=MODE,path=OUT)),'foreign fixed backend declaration')
    return o

def roles(kinds):need(kinds==ROLES,'exact selected request, ledger, executable and independently observed runtime')

def derive(m,root,project,ids,guards,o):
    MA.active(MODE);MA.require(m,project,MODE,o);declaration(o)
    rows=[s for s in project['stages'] if s.get('makes')==[o] and s.get('run')==['{py}','render/isolated_backend.py',MODE] and not s.get('diagnostic')]
    need(len(rows)==1 and rows[0]['inputs']==list(ids),'foreign exact backend producer')
    live,c,rec=CW.selected_tree(m,root,project,ids,guards);roles([rec[x][1]['kind'] for x in ids]);need(all(not a['draft'] for _,a in rec.values()) and all(rec[x][1]['kind']=='code' for x in guards),'draft/noncode backend dependency')
    qi,li,ei,oi=ids;need(qi in PC.selected(rec[li][1]),'backend ledger from another request')
    PC.approved(c,live,[*ids,*guards]);ep=IB.safe_path(rec[ei][0]);exe=pin(rec[ei][1]);need(ep.is_file() and IB.os.access(ep,IB.os.X_OK) and IB.sha(ep)==exe['sha256'],'actual pinned executable changed')
    obs,_=require_current(live,c,rec,oi,exe)
    doc=dict(format=IB.RULES,project=live.project,request=pin(rec[qi][1]),ledger=pin(rec[li][1]),executable=exe,runtime_observation=pin(rec[oi][1]),sandbox_sha256=obs['sandbox_sha256'],host=obs['host'],policy_sha256=obs['policy_sha256'],transport_sha256=obs['transport_sha256'],checked={k:True for k in IB.CHECKS},authority='INDEPENDENT_ISOLATION_REVIEW_REQUIRED')
    CW.snapshot_same(live,c,rec,ids,guards);MA.active(MODE)
    return live,c,rec,doc

def stage(m,root,project,ids,guards,output,o,*,mode,approved_media=False):
    need(approved_media is True and mode==MODE,'exact future signed backend source scope required');MA.active(MODE)
    live,c,rec,doc=derive(m,root,project,ids,guards,o);raw=MW.canon(doc)+b'\n';f=W.atomic_stage(live,output,o['path'],raw)
    CW.snapshot_same(live,c,rec,ids,guards);MA.active(MODE);need(P.sha(f.read_bytes())==P.sha(raw),'backend metadata changed')
    return dict(format=RULES,mode=MODE,output=o|{'sha256':P.sha(raw)},selected=[pin(rec[i][1]) for i in ids],guards=[pin(rec[i][1]) for i in guards],production_eligible=False,authority='INDEPENDENT_RUNTIME_BOUND_BACKEND_METADATA_ONLY')

REGISTRY=[dict(id='BRQ-01',family='render',department='render',purpose='actual independent current local fixed isolation qualification',applies_to=['studio'],checker=WORKER+':finding',inputs=[KIND,IB.EXE_KIND],unit='backend',tolerance='exact registered host/executable/tool/transport and independent probe witness',tolerance_source='actual independently observed local isolation verifier, not renderer output or signed claims',severity='blocking',controls=[],no_control_reason='No actual independent real local runtime verifier enrolled',faults=['backend_qualification:test_no_live_enrollment','backend_qualification:test_wrong_probe','optical_review_identity:test_actual_runtime_still_unenrolled'])]
