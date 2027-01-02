"""Fixed future prop candidate runtime; no registration/enrollment provided.
Legacy renderer and supervisor type remain separate. No launch at import."""
import os,time,tempfile,json
from pathlib import Path
from types import MappingProxyType
from finish import production_cels as PC,production_cel_worker as CW
from render import ordinary_prop_proof as PP,ordinary_prop_ledger as LED,prop_raster_requests as PR,isolated_backend as IB,backend_qualification as BQ,raster_provenance as RPV,proof_on_record as RP,worker as RW,request as RQ,bloodshot_scene as BS
from studio import media_authority as MA,source_review_identity as SRI
from assets import historical_character_archive as HA
from motion import worker as W
from manifest import Manifest
KIND='ordinary-prop-backend'
MODE=PP.CANDIDATE
AUTHORITY='ACTUAL_ISOLATED_PROP_CANDIDATE_NOT_VISUAL_OR_RELEASE'
RULES='ordinary-prop-runtime-1'
REVIEW='prop-isolation-review';OWNER='prop-render-owner';REVIEW_RULE=REVIEW+'-1';OWNER_RULE=OWNER+'-1'
WORKER='render/ordinary_prop_runtime.py'
ENROLLED=MappingProxyType({});LIVE={}
need=PC.need;wait=PC.wait;same=PC.same

def transport_hash():
    root=Path(__file__).resolve().parents[1]
    names=[WORKER,PP.WORKER,LED.WORKER,PR.WORKER,'render/ordinary_prop_raster.py','render/isolated_backend.py','render/backend_qualification.py','render/bloodshot_scene.py','render/worker.py','studio/media_authority.py']
    return PC.digest([[n,W.sha((root/n).read_bytes())] for n in names])

def exact_roles(rec,selected,required):
    by={rec[i][1]['kind']:i for i in selected}
    need(len(by)==len(selected) and set(by)==set(required),'wrong exact prop runtime selected roles')
    return by

def shape(d,scope):
    PC.keys(d,'format request ledger prop_requests scene executable runtime_observation transport_sha256 capability authority','prop-aware backend')
    need(d['format']==RULES and d['authority']=='INDEPENDENT_PROP_RUNTIME_REVIEW_REQUIRED' and all(d[k]==v for k,v in scope.items()) and PC.hx(d['transport_sha256']) and type(d['capability']) is str and d['capability'],'wrong/foreign exact prop backend')
    return d

def authorize(c,*,review=True):
    MA.active(MODE,PP.PROOF,KIND,'ordinary-prop-amodal-job','ordinary-prop-amodal-acquisition','ordinary-prop-amodal-proof','ordinary-prop-amodal-complete','ordinary-prop-scene-frame-acquisition','ordinary-prop-rendered','ordinary-prop-visual-video','ordinary-prop-scene-frame-proof','ordinary-prop-scene-visible-mask','ordinary-prop-scene-amodal-job','ordinary-prop-scene-amodal-mask','ordinary-prop-scene-empty-plate','ordinary-prop-actor-frame-semantics','ordinary-prop-actor-sequence-semantics','ordinary-prop-visual-story-jobs','ordinary-prop-visual-story-review');HA.require_read_scope(c.m,c.project,c.id,WORKER,KIND)
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);a=rec[c.id][1]
    need(a['kind']==KIND and not a['draft'] and all(not x['draft'] for _,x in rec.values()),'draft/foreign prop backend')
    roles=exact_roles(rec,PC.selected(a),('renderrequest',LED.KIND,PR.KIND,PP.SCENE,IB.EXE_KIND,BQ.KIND))
    q,l,p,s,e,o=(roles[k] for k in ('renderrequest',LED.KIND,PR.KIND,PP.SCENE,IB.EXE_KIND,BQ.KIND))
    scope={k:PC.pin(rec[i][1]) for k,i in [('request',q),('ledger',l),('prop_requests',p),('scene',s),('executable',e),('runtime_observation',o)]}
    d=shape(RPV.jd(rec,c.id),scope);need(d['transport_sha256']==transport_hash(),'actual prop transport changed')
    wait(ENROLLED.get(d['capability'])==dict(transport_sha256=d['transport_sha256'],executable_sha256=scope['executable']['sha256'],host=IB.host()),'independently tested prop-specific isolation backend not enrolled')
    from policy import POLICY
    from studio.art_terminal_verifier import signed
    g=POLICY['gates'].get(KIND,{})
    need(g.get(REVIEW)==REVIEW_RULE and g.get(OWNER)==OWNER_RULE and POLICY['human'].get(REVIEW)=='reviewer' and POLICY['human'].get(OWNER)=='owner','actual distinct prop backend owner/reviewer routes absent')
    PC.approved(c,m,[q,l,p,s,e,o]);ind,bkey=BQ.require_current(m,c,rec,o,scope['executable'])
    if review:
        v=signed(m,a,REVIEW,REVIEW_RULE,'reviewer');owner=signed(m,a,OWNER,OWNER_RULE,'owner');SRI.apart(v['key_id'],owner['key_id']);SRI.apart(bkey,owner['key_id'])
        wanted=dict(rule='PROP-ISOLATION-REVIEW',verdict='PASS',observed='exact distinct prop transport and runtime',scope=d)
        need(v['evidence']==[wanted],'independent reviewer scope does not cover exact prop transport')
    exe=IB.safe_path(rec[e][0]);need(exe.is_file() and os.access(exe,os.X_OK) and IB.sha(exe)==scope['executable']['sha256'],'actual executable changed')
    need(not RQ.permitted(m,POLICY,q),'current source/owner render request unavailable')
    need(PC.exact(m,c,c.id)==rec,'prop backend changed')
    return m,rec,d,exe

def prepare(c,m,rec,d):
    qi,li,pi,si=(d[k]['id'] for k in ('request','ledger','prop_requests','scene'))
    q=RPV.jd(rec,qi);L=RPV.jd(rec,li);PRR=RPV.jd(rec,pi);s=RPV.jd(rec,si)
    need(set(PC.selected(rec[si][1]))=={qi,li,pi},'foreign exact scene parents')
    scenes,cache=LED.prepare_scene(m,c.root,c.project,PC.selected(rec[si][1]),PC.guarded(rec[si][1]),PP.declaration(PP.SCENE,si),approved_media=True)
    need(same(s,PP.scene_record(q,L,d['request'],d['ledger'],d['prop_requests'],scenes,cache)),'stale actual prop scene')
    return q,L,PRR,scenes,cache

class PropSupervisor(IB.Supervisor):
    MEDIA_MODE=MODE
    def __init__(self,c,*,approved_media=False):
        need(approved_media is True,'no explicit current prop media authorization');MA.active(MODE)
        m,rec,d,exe=authorize(c);self.c=c;self.records=rec;self.d=d;self.exe=exe;self.invocations=[];self._job=None
    def verify_current(self,m,request,ledger,exe,exe_sha):
        from gateset import Ctx
        again,rec,d,p=authorize(Ctx(self.c.root,self.c.project,self.c.file,m=m,id=self.c.id))
        need(rec==self.records and d==self.d and d['request']['id']==request and d['ledger']['id']==ledger and p==IB.safe_path(exe) and d['executable']['sha256']==exe_sha,'actual prop runtime changed')
        return again
    def verified_job(self,m,job):
        q,L,req,scenes,cache=prepare(self.c,m,self.records,self.d)
        return IB.job_contract(q,self.d['ledger']['id'],self.d['ledger']['sha256'],self.d['request']['id'],self.exe,self.d['executable']['sha256'],job,scenes,cache)

def export_job(supervisor,m,job):
    need(type(supervisor) is PropSupervisor,'exact fixed prop supervisor required')
    job=IB.safe_path(job);need(not job.exists(),'fresh isolated prop job only')
    q,L,req,scenes,cache=prepare(supervisor.c,m,supervisor.records,supervisor.d);d=supervisor.d;exe=supervisor.exe
    spec=IB.job_contract(q,d['ledger']['id'],d['ledger']['sha256'],d['request']['id'],exe,d['executable']['sha256'],job,scenes,cache)
    job.mkdir(mode=0o700)
    for rid,(h,b,_,_) in cache.items():
        p=job/(h+'.png')
        if not p.exists():p.write_bytes(b)
    for r,(slots,rows) in scenes.items():
        (job/f'scene-{r}.txt').write_bytes(BS.scene_text(r,slots,rows,lambda rid:job/(cache[rid][0]+'.png')))
    (job/'scene-export.json').write_text(json.dumps(spec['receipt'],sort_keys=True))
    need(IB.copied_tree(job)==spec['files'],'exact compiled prop export bytes changed')
    return q,L,req,spec

def run_candidate(supervisor,m,destination,*,timeout=RW.MAX_TIME):
    need(type(supervisor) is PropSupervisor,'exact fixed prop supervisor required')
    MA.active(MODE);need(type(timeout) is int and 0<timeout<=RW.MAX_TIME,'bounded prop candidate timeout')
    destination=IB.safe_path(destination);need(not destination.exists() and destination.parent.is_dir(),'fresh private candidate destination required')
    start=time.monotonic();d=supervisor.d
    with tempfile.TemporaryDirectory(prefix='prop-candidate-',dir=destination.parent) as tmp:
        p=Path(tmp).resolve();job=p/'job';q,L,req,spec=export_job(supervisor,m,job);frames=RW.roster(q,RQ.files(m,q)['movement'])
        result=p/'result';result.mkdir();rates={};total=0;receipts=[]
        def invoke(argv,env,out):
            left=timeout-(time.monotonic()-start);need(left>0,'prop render deadline')
            runtime=p/('runtime-'+str(len(supervisor.invocations)));runtime.mkdir(mode=0o700)
            x=supervisor.invoke(argv,env,job,out,runtime,q['size'],left);need(x.returncode==0,'actual prop renderer failed; no publish')
            return RP.json_bytes(x.stdout)
        for c in spec['receipt']['commands']:
            r=c['rate'];rows=frames[r];lint=invoke(c['argv'],c['env'],None);need(lint.get('clean') is True and lint.get('frames')==len(rows),'prop candidate lint incomplete')
            target=result/r;target.mkdir();rates[r]=[]
            for k in range(0,len(rows),RW.MAX_BATCH):
                group=rows[k:k+RW.MAX_BATCH];out=p/f'batch-{r}-{k}';out.mkdir();at=','.join('f'+str(x['n']) for x in group)
                argv=[str(supervisor.exe),'--stills',str(out),'--at',at,'--json','--size',f"{q['size'][0]}x{q['size'][1]}",'--shutter-samples','1','--shutter-deg','0','--no-dither','--no-audio']
                cli=invoke(argv,c['env'],out);batch=RW.check_batch(out,cli,group,q['size']);receipts.append(dict(rate=r,frames=[x['n'] for x in batch],cli_sha256=PC.digest(cli)))
                for v in batch:
                    total+=v['bytes'];need(total<=RW.MAX_OUTPUT,'total candidate output limit');f='f'+str(v['n'])+'.png';os.replace(out/f,target/f);v['path']=r+'/'+f;rates[r].append(v)
        job.chmod(0o700)
        supervisor.verify_current(m,d['request']['id'],d['ledger']['id'],supervisor.exe,d['executable']['sha256'])
        candidate=dict(format=PP.RULES,kind=MODE,request=d['request'],ledger=d['ledger'],prop_requests=d['prop_requests'],scene=d['scene'],backend=PC.pin(m.d['artifacts'][supervisor.c.id]),size=q['size'],rates=rates,batches=receipts,invocations=supervisor.invocations,authority=AUTHORITY)
        def source(z):return RPV.decode_image(RPV.stable(supervisor.records,z['id'],RPV.P.MAX_PNG),q['size'],'raster')
        def final(z):
            b,a=RW.read_png(result/z['path'],*q['size']);return W.sha(b),a
        technical=PP.frame_readback(q,L,req,candidate,source,final)
        candidate['technical_frames_sha256']=PC.digest(technical)
        b=W.canon(candidate)+b'\n';(result/(MODE+'.json')).write_bytes(b)
        MA.active(MODE);need(not destination.exists(),'candidate destination appeared');os.rename(result,destination)
        LIVE[(str(Path(m.path).resolve()),W.sha(b))]=PC.digest(candidate)
        return candidate

def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit prop candidate media scope required');MA.active(MODE);MA.require(m,project,MODE,declared)
    need(declared==PP.declaration(MODE,declared['id']),'wrong candidate declaration')
    live,c,rec=CW.selected_tree(m,root,project,selected,guards);by=exact_roles(rec,selected,('renderrequest',LED.KIND,PR.KIND,PP.SCENE,KIND))
    PC.approved(c,live,[*selected,*guards]);p=CW.attempt_folder(m,output)
    from gateset import Ctx
    bid=by[KIND];sup=PropSupervisor(Ctx(root,project,rec[bid][0],m=live,id=bid),approved_media=True)
    need(all(sup.d[k]==PC.pin(rec[by[kind]][1]) for k,kind in [('request','renderrequest'),('ledger',LED.KIND),('prop_requests',PR.KIND),('scene',PP.SCENE)]),'candidate/isolated backend exact selected source differs')
    d=run_candidate(sup,live,p/declared['id']);CW.snapshot_same(live,c,rec,selected,guards)
    return dict(format=RULES,mode=MODE,output={**declared,'sha256':W.sha((p/declared['path']).read_bytes())},production_release=False)

def read_current(c,m,rec,id):
    """Actual independent readback of all registered candidate bytes. No
    self-attested execution receipt or detached process output admitted."""
    MA.active(MODE,PP.PROOF,'ordinary-prop-amodal-job','ordinary-prop-amodal-acquisition','ordinary-prop-amodal-proof','ordinary-prop-amodal-complete','ordinary-prop-scene-frame-acquisition','ordinary-prop-rendered','ordinary-prop-visual-video','ordinary-prop-scene-frame-proof','ordinary-prop-scene-visible-mask','ordinary-prop-scene-amodal-job','ordinary-prop-scene-amodal-mask','ordinary-prop-scene-empty-plate','ordinary-prop-actor-frame-semantics','ordinary-prop-actor-sequence-semantics','ordinary-prop-visual-story-jobs','ordinary-prop-visual-story-review');a=rec[id][1];need(a['kind']==MODE and not a['draft'],'wrong prop candidate record');HA.require_read_scope(m,c.project,id,WORKER,MODE)
    d=RPV.jd(rec,id);wait(LIVE.get((str(Path(m.path).resolve()),a['sha256']))==PC.digest(d),'actual prop isolated execution not observed in this process')
    by=exact_roles(rec,PC.selected(a),('renderrequest',LED.KIND,PR.KIND,PP.SCENE,KIND));bid=by[KIND]
    from gateset import Ctx
    live,br,b,exe=authorize(Ctx(c.root,c.project,rec[bid][0],m=m,id=bid))
    need(d['backend']==PC.pin(rec[bid][1]) and all(d[k]==b[k]==PC.pin(rec[by[t]][1]) for k,t in [('request','renderrequest'),('ledger',LED.KIND),('prop_requests',PR.KIND),('scene',PP.SCENE)]),'stale/foreign candidate scope')
    q=RPV.jd(rec,by['renderrequest']);L=RPV.jd(rec,by[LED.KIND]);req=RPV.jd(rec,by[PR.KIND])
    def source(z):return RPV.decode_image(RPV.stable(rec,z['id'],RPV.P.MAX_PNG),q['size'],'raster')
    def final(z):
        p=rec[id][0].parent/z['path'];need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1,'candidate frame alias/missing')
        raw,arr=RW.read_png(p,*q['size']);return W.sha(raw),arr
    rows=PP.frame_readback(q,L,req,d,source,final);need(PC.digest(rows)==d['technical_frames_sha256'],'actual candidate readback differs')
    return d,rows

def backend_declaration(id):
    need(PC.AD.ident(id),'invalid distinct prop backend ID')
    return dict(id=id,kind=KIND,path=id+'/'+KIND+'.json')

def backend_stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit signed prop backend private source-read scope required');MA.active(KIND);MA.require(m,project,KIND,declared)
    need(declared==backend_declaration(declared['id']),'wrong prop backend declaration')
    live,c,rec=CW.selected_tree(m,root,project,selected,guards);by=exact_roles(rec,selected,('renderrequest',LED.KIND,PR.KIND,PP.SCENE,IB.EXE_KIND,BQ.KIND))
    PC.approved(c,live,[*selected,*guards]);scope={k:PC.pin(rec[by[t]][1]) for k,t in [('request','renderrequest'),('ledger',LED.KIND),('prop_requests',PR.KIND),('scene',PP.SCENE),('executable',IB.EXE_KIND),('runtime_observation',BQ.KIND)]}
    independent,_=BQ.require_current(live,c,rec,scope['runtime_observation']['id'],scope['executable'])
    cap=independent['capability'];d=dict(format=RULES,**scope,transport_sha256=transport_hash(),capability=cap,authority='INDEPENDENT_PROP_RUNTIME_REVIEW_REQUIRED')
    wait(ENROLLED.get(cap)==dict(transport_sha256=d['transport_sha256'],executable_sha256=scope['executable']['sha256'],host=IB.host()),'no independently tested exact prop transport enrollment')
    need(set(PC.selected(rec[scope['scene']['id']][1]))=={scope[k]['id'] for k in ('request','ledger','prop_requests')},'foreign backend scene inputs')
    p=CW.attempt_folder(m,output);CW.snapshot_same(live,c,rec,selected,guards);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw})
    try:CW.snapshot_same(live,c,rec,selected,guards);need((p/declared['path']).read_bytes()==raw,'backend metadata changed')
    except Exception:
        f=p/declared['path']
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(format=RULES,mode=KIND,output={**declared,'sha256':W.sha(raw)},production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id];kind=a['kind'];rule='OPRT-01' if kind==KIND else 'OPRT-02'
    def row(v,msg):
        return dict(rule=rule,verdict=v,entity=c.id,unit='prop-runtime',shot='all',units=[c.id] if v=='PASS' else [],missing=[c.id] if v!='PASS' else [],observed=str(msg)[:300],expected='actual independently enrolled fixed prop runtime and current ordered frame readback, not semantic approval',evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',checker=WORKER,checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        MA.active(kind);HA.require_read_scope(c.m,c.project,c.id,WORKER,kind)
        if kind==KIND:authorize(c,review=False)
        else:
            need(kind==MODE,'foreign prop runtime role');rec=PC.exact(c.m,c,c.id);read_current(c,c.m,rec,c.id);need(PC.exact(c.m,c,c.id)==rec,'source changed')
        return [row('PASS','actual exact current independent runtime isolation/readback only')]
    except (PC.Hold,MA.Refused,HA.Hold) as e:return [row('NEEDS REVIEW',e)]
    except Exception as e:return [row('FAIL',e)]
REGISTRY=[dict(id=r,family='ordinary-prop-runtime',department='render',purpose=p,applies_to=['prop','frame','studio'],checker=WORKER+':gate',inputs=['renderrequest',LED.KIND,PR.KIND,PP.SCENE,KIND,BQ.KIND],unit='prop-runtime',tolerance='exact current independently witnessed enrolled runtime and actual decoded candidate',tolerance_source='actual independently tested supervisor/transport and source lineage',severity='blocking',controls=[],faults=['f_ordinary_prop_proof:test_runtime_refusals','f_ordinary_prop_proof:test_detached_runtime_refused']) for r,p in [('OPRT-01','distinct actual runtime isolation qualification'),('OPRT-02','actual isolated candidate execution, technical readback only')]]
