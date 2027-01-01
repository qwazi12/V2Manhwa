"""Trusted ordinary runner callbacks for lossless internal master finishing.

Intent creation is metadata only. Actual master execution is separately
enabled by a trusted caller; still requires signed source/owner/current
independent visual and audio witnesses plus exact installed encoder/probe
pins. This wrapper does not implement codecs, sign approvals, run a provider,
or publish to release. Existing runner registers outputs/guards and gates.
"""
import os,json,re,sys,stat,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for d in (ROOT,ROOT/'film',ROOT/'studio'):
    if str(d) not in sys.path:sys.path.insert(0,str(d))
from finish import production_cel_worker as CW,production_cels as PC
import mux_worker as MW
from manifest import Manifest
RULES='mux-coordinator-1'
COMMAND='film/mux_coordinator.py'
RATES=(24,48,60)
class Refused(ValueError):pass
def need(x,why):
    if not x:raise Refused(why)
def path_for(mode,rate):
    need(type(rate) is int and rate in RATES,'explicit supported playrate required')
    need(mode in ('intent','master'),'unknown mux coordinator mode')
    return f'mux-intents/{rate}/final-mux-intent.json' if mode=='intent' else f'masters/{rate}/master.mov'
def declaration(mode,project,declared):
    """Closed stage form; project data never controls execution enable/tools."""
    need(type(declared) is dict and set(declared)=={'id','kind','path','fps'} and isinstance(declared['id'],str) and declared['id'],'exact typed output declaration required')
    rate=declared['fps'];need(declared['kind']==('final-mux-intent' if mode=='intent' else 'film') and declared['path']==path_for(mode,rate),'wrong exact mux output kind/path')
    fps=project.get('fps',24);fps=fps if isinstance(fps,list) else [fps]
    need(rate in fps,'mux output rate not in exact project roster')
    hits=[s for s in project['stages'] if any(o.get('id')==declared['id'] for o in s.get('makes',[]))]
    need(len(hits)==1,'missing or duplicated coordinator stage');s=hits[0]
    need(s.get('run')==['{py}',COMMAND,mode] and s.get('cwd','.')=='.' and not s.get('diagnostic') and s.get('makes')==[declared] and isinstance(s.get('inputs'),list) and len(set(s['inputs']))==len(s['inputs']),'closed non-diagnostic mux coordinator requires explicit selected inputs')
    return s,rate
def direct_roles(rec,selected,stage,mode):
    want=dict(MW.ROLES)
    if mode=='master':want['intent']='final-mux-intent'
    typed={}
    for i in selected:
        a=rec[i][1];kind=a['kind']
        if kind=='code':continue
        choices=[k for k,v in want.items() if kind in (MW.kind_options(k) if k in MW.ROLES else {v})];need(len(choices)==1 and choices[0] not in typed,'duplicate/foreign selected mux role '+kind)
        typed[choices[0]]=i
    need(set(typed)==set(want) and len(set(typed.values()))==len(want) and set(stage['inputs'])==set(typed.values()),'exact selected mux role roster differs from declaration; guard-only cannot substitute')
    MW.mode_from_kinds({r:rec[typed[r]][1]['kind'] for r in MW.LS.KINDS})
    need(MW.visual_profile_from_kinds({r:rec[typed[r]][1]['kind'] for r in MW.PROP_VISUAL})!='ordinary-prop','whole-prop final mux blocked pending independently approved full-scene proof')
    return typed
def code_inputs(rec,selected,guards,root):
    # The live runner registers static code closure; require the actual
    # implementation and independent decoder directly, not an ancestor label.
    paths={Path(rec[i][0]).resolve() for i in [*selected,*guards] if rec[i][1]['kind']=='code'}
    required={Path(root).resolve()/COMMAND,Path(root).resolve()/'film/mux_worker.py',Path(root).resolve()/'film/final_on_record.py'}
    need(required<=paths,'current mux coordinator/worker/independent decoder code not direct registered input')
def snapshot(rec,selected):
    out={}
    for i in selected:
        p,a=rec[i];out[i]=dict(path=str(p),kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],parents=a['parents'],**({'guard_parents':a['guard_parents']} if a.get('guard_parents') else {}))
    return out
def prepare(m,root,project,selected,guards,declared,mode):
    s,rate=declaration(mode,project,declared)
    live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    roles=direct_roles(rec,selected,s,mode);code_inputs(rec,selected,guards,root)
    from world import supplied_background_frame_proof as SBFP
    SBFP.consumer_guard(live,roles['render_request'],[roles['render_candidate'],roles['rendered']],guards,'bloodshot',explicit=project.get('environment_mode')=='supplied-source')
    PC.approved(c,live,[*selected,*guards]) # signed source + every live machine gate, including guards
    return live,c,rec,roles,rate
def selected_pins(rec,ids):
    return sorted((PC.pin(rec[i][1]) for i in ids),key=lambda q:q['id'])
def target(attempt,declared):
    p=Path(attempt);q=p/declared['path']
    need(not q.exists() and not q.is_symlink() and q.resolve()==q and p in q.parents,'unsafe or existing scoped output')
    return q
def create_parent(attempt,output):
    p=Path(attempt);q=Path(output);before=p.lstat();cur=p
    for name in q.relative_to(p).parts[:-1]:
        need(cur.resolve()==cur and cur.is_dir() and not cur.is_symlink(),'staged output ancestry changed')
        cur=cur/name;cur.mkdir(exist_ok=False);need(cur.resolve()==cur and not cur.is_symlink(),'symbolic staged output directory')
    after=p.lstat();need((before.st_dev,before.st_ino)==(after.st_dev,after.st_ino) and q.resolve()==q and not q.exists(),'staging attempt changed')
def assert_only(attempt,output):
    p=Path(attempt);q=Path(output)
    need(q.is_file() and not q.is_symlink() and q.resolve()==q and stat.S_ISREG(q.lstat().st_mode) and q.lstat().st_nlink==1 and q.stat().st_size>0,'no exact regular staged output')
    found=[x for x in p.rglob('*') if not x.is_dir() or x.is_symlink()]
    expected_dirs={x for x in q.parents if p in x.parents}
    actual_dirs={x for x in p.rglob('*') if x.is_dir() and not x.is_symlink()}
    need(found==[q] and actual_dirs==expected_dirs and all(not x.is_symlink() for x in q.parents if x==p or p in x.parents),'extra, foreign or symbolic staged output')
def cleanup_exact(attempt,output,h):
    """Only own unchanged staged output, never follow a foreign path."""
    p=Path(attempt);q=Path(output)
    try:
        if p.resolve()==p and q.resolve()==q and p in q.parents and q.is_file() and not q.is_symlink() and MW._file_identity(q)['sha256']==h:
            q.unlink()
            for d in q.parents:
                if d==p:break
                try:d.rmdir()
                except OSError:break
    except (ValueError,OSError):pass
def result(mode,rec,selected,guards,declared,detail):
    return dict(format=RULES,mode=mode,authority='STAGED_CANDIDATE_ONLY_EXISTING_RUNNER_MUST_REGISTER_AND_GATE',provider_authorized=False,release=False,selected=selected_pins(rec,selected),guards=selected_pins(rec,guards),output=dict(id=declared['id'],kind=declared['kind'],path=declared['path'],fps=declared['fps'],**detail))
def run_intent(m,root,project,selected,guards=(),output=None,*,declared=None,code_only=True):
    need(type(code_only) is bool,'explicit metadata generation flag')
    if code_only:
        need(output is None,'code-only preview cannot target actual staging')
        return dict(format='mux-coordinator-preview-1',mode='intent',authority='CODE_ONLY_NO_ARTIFACT',provider_authorized=False,release=False)
    p=CW.attempt_folder(m,output)
    live,c,rec,roles,rate=prepare(m,root,project,selected,guards,declared,'intent')
    doc=MW.intent_from_snapshot(snapshot(rec,selected),roles,rate)
    need(doc['roles']=={k:MW.name(live,i) for k,i in roles.items()} and doc['rate']==[rate,1],'intent exact generated roles/rate differ')
    CW.snapshot_same(live,c,rec,selected,guards);CW.attempt_folder(live,p)
    q=target(p,declared);raw=MW.enc(doc);create_parent(p,q)
    try:
        with q.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        assert_only(p,q);need(MW.sha(q.read_bytes())==MW.sha(raw),'staged intent differs')
        CW.snapshot_same(live,c,rec,selected,guards)
    except Exception:
        cleanup_exact(p,q,MW.sha(raw));raise
    return result('intent',rec,selected,guards,declared,dict(sha256=MW.sha(raw),bytes=len(raw),requires_gate='master-intent',requires_owner='master-mux'))
def tool_pins(tools):
    need(type(tools) is dict and set(tools)=={'ffmpeg','ffprobe'},'trusted exact tool pins missing')
    for k,x in tools.items():
        need(type(x) is dict and set(x)=={'path','sha256'} and type(x['path']) is str and Path(x['path']).is_absolute() and Path(x['path']).resolve()==Path(x['path']) and type(x['sha256']) is str and re.fullmatch('[a-f0-9]{64}',x['sha256']) is not None,'malformed exact actual '+k+' pin')
    # Existing worker independently verifies real PATH resolutions, hashes,
    # executable files; this does not invoke the tools.
    known=MW._pins(tools['ffmpeg']['path'],tools['ffmpeg']['sha256'],tools['ffprobe']['path'],tools['ffprobe']['sha256'])
    need(known==tools,'actual encoder/probe pins differ');return known
def run_master(m,root,project,selected,guards=(),output=None,*,declared=None,approved_media=False,tools=None,timeout=1800):
    # No file/manifest/tool reads or codec before trusted execution enable.
    need(approved_media is True,'code-only hold: actual master mux not explicitly authorized')
    from studio import media_authority as MA
    MA.active('master')
    p=CW.attempt_folder(m,output)
    stage,_=declaration('master',project,declared)
    need(type(timeout) in (int,float) and math.isfinite(timeout) and 0<timeout<=1800,'invalid trusted master timeout')
    stage_limit=stage.get('timeout',1800);need(type(stage_limit) in (int,float) and math.isfinite(stage_limit) and stage_limit>0,'invalid declared master timeout')
    timeout=min(timeout,stage_limit)
    live,c,rec,roles,rate=prepare(m,root,project,selected,guards,declared,'master')
    from policy import POLICY
    import final_on_record as FIN
    iid=roles['intent'];ids={k:i for k,i in roles.items() if k!='intent'}
    I,rows,identity=MW.preflight(live,POLICY,iid,owner=True)
    need(I['rate']==[rate,1] and I['roles']=={k:MW.name(live,i) for k,i in ids.items()},'master exact selected roles/rate differ from independently approved intent')
    need(identity['intent']==MW.name(live,iid) and identity['parents']==I['roles'],'master preflight source/role binding differs')
    tools=tool_pins(tools);CW.snapshot_same(live,c,rec,selected,guards);CW.attempt_folder(live,p)
    q=target(p,declared);create_parent(p,q);receipt=None
    try:
        MA.active('master')
        receipt=MW.execute(live,POLICY,iid,q,tools['ffmpeg']['path'],tools['ffmpeg']['sha256'],tools['ffprobe']['path'],tools['ffprobe']['sha256'],production_enable=True,timeout=timeout)
        need(receipt['format']=='lossless-mux-execution-2' and receipt['authority']=='LOCAL_CANDIDATE_NOT_RELEASE_OR_PLAYBACK_APPROVAL' and receipt['status']=='NEEDS REVIEW' and receipt['tools']==tools,'wrong master execution receipt or claimed production authority')
        required=receipt['registration'];want=[iid,*ids.values()]
        need(len(required['required_parents'])==len(want) and set(required['required_parents'])==set(want) and required['gate']=='final-decoded' and required['rule_version']==FIN.RULES,'execution receipt exact final registration parents/gate differ')
        inp=receipt['inputs'];need(inp['intent']==identity['intent'] and inp['parents']==identity['parents'] and inp['source_sha256']==identity['source_sha256'] and inp['pcm_sha256']==identity['pcm_sha256'] and inp['samples_per_channel']==identity['samples_per_channel'] and inp['rate']==I['rate'] and inp['size']==I['size'] and inp['frames_sha256']==MW.sha(MW.enc(rows)) and inp['guard_closure_sha256']==identity['guard_closure_sha256'] and inp['guard_parents']==identity['guard_parents'],'execution receipt exact source/PCM/clock/guard scope differs')
        MA.active('master')
        MW._actual_ok(receipt['decode_findings'])
        assert_only(p,q);actual=MW._file_identity(q);need(receipt['output']==dict(path=str(q),**actual),'staged master bytes differ from independent receipt')
        CW.snapshot_same(live,c,rec,selected,guards);tool_pins(tools)
        # Actual runner still separately registers + independently gates film;
        # current local receipt is not a final review or owner playback.
        return dict(result('master',rec,selected,guards,declared,actual),execution_receipt=receipt,requires_final_gate=FIN.RULES,requires_owner_playback=True)
    except Exception:
        if isinstance(receipt,dict) and isinstance(receipt.get('output'),dict) and receipt['output'].get('path')==str(q) and receipt['output'].get('sha256'):
            cleanup_exact(p,q,receipt['output']['sha256'])
        raise
if __name__=='__main__':raise SystemExit('in-process ordinary runner coordinator only; no standalone execution switch')
