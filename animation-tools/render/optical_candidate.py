"""Private whole-frame optical successor candidate backend boundary.

No legacy painter stack or draft promotion. Exact hybrid2 input/clock,
private isolated execution and candidate receipt contract. An actual isolated
optical backend must be independently enrolled before any process; the existing
fixed-layer supervisor cannot authenticate this diagnostic provider.
"""
import os,time,tempfile
from pathlib import Path
from types import MappingProxyType
from render import optical_successor as O, worker as RW
from finish import production_cels as PC,production_cel_worker as CW
from studio import media_authority as MA
from world import background_plan as B
RULES='optical-candidate-2'
MODE='optical-candidate'
KIND='optical-render-candidate'
PATH='optical-candidate/render-candidate.json'
RULE='OCAN-01'
HOLD='OCAN-02'
CAPABILITIES=MappingProxyType({})
BACKEND='optical-backend-intent'
SEEN={}
IB=O.IB
need=PC.need

def declaration(o):
    need(isinstance(o,dict) and set(o)=={'id','kind','path'} and isinstance(o['id'],str) and o['id'] and o['kind']==KIND and o['path']==PATH,'exact optical candidate declaration required')

def auth(m,project,o):
    MA.active(MODE);MA.require(m,project,MODE,o);declaration(o)

def commands(plan,exe,job,output):
    """Same sealed hybrid2 CLI flags as RW; every chunk independently starts
    local time zero. No writes/process. Output folders supplied by coordinator."""
    exe,job,output=map(O.IB.safe_path,(exe,job,output))
    common=['--json','--size',f"{plan['size'][0]}x{plan['size'][1]}",'--shutter-samples','1']
    result=[]
    for rate,chunks in sorted(plan['rates'].items(),key=lambda x:int(x[0])):
        for ch in chunks:
            scene=O.scene_bytes(ch,job);frames=ch['frames']
            env={'HYBRID_SCENE':str(job/ch['scene_name'])}
            batches=[]
            for start in range(0,len(frames),RW.MAX_BATCH):
                rows=frames[start:start+RW.MAX_BATCH];folder=output/(rate+'-'+str(ch['chunk'])+'-'+str(start))
                argv=[str(exe),'--stills',str(folder),'--at',','.join('f'+str(x['local_n']) for x in rows),*common,'--shutter-deg','0','--no-dither','--no-audio']
                batches.append(dict(argv=argv,scope=[dict(n=x['n'],i=x['i'],shot=x['shot'],t_ns=x['t_ns'],local_n=x['local_n'],local_t_ns=x['local_t_ns'],source=x['optical_candidate'],expected_rgba_sha256=x['expected_rgba_sha256']) for x in rows]))
            result.append(dict(rate=rate,chunk=ch['chunk'],scene_descriptor_sha256=ch['digest'],scene_sha256=RW.sha(scene),env=env,lint=[str(exe),'--lint',*common],batches=batches))
    return result

def expected(plan,provider,request,base,executable):
    need(plan['request_pin']==request and plan['base_ledger']==base and plan['executable']==executable and provider['kind']==O.KIND,'foreign exact optical provider request/base/executable')
    need(plan['authority']=='OPTICAL_SUCCESSOR_HYBRID2_METADATA_ONLY' and plan['execution_ready'] is False and plan['production_eligible'] is False,'invalid provider authority')
    rows={}
    for rate,chunks in sorted(plan['rates'].items(),key=lambda x:int(x[0])):
        n=0
        for j,ch in enumerate(chunks):
            need(ch['rate']==rate and ch['chunk']==j and ch['first_native_frame']==n,'optical chunk coverage differs')
            O.scene_bytes(ch,Path('/tmp').resolve()/'future-optical-job')
            for local,f in enumerate(ch['frames']):
                need(f['n']==n and f['local_n']==local and f['local_t_ns']==local*1000000000//int(rate) and f['t_ns']==n*1000000000//int(rate),'foreign native optical time')
                need(f['optical_candidate']==ch['slots'][local] and f['pixel_review']['kind']==O.REVIEW and PC.hx(f['expected_rgba_sha256']),'missing independent optical frame witness')
                rows[rate,n]=dict(rate=rate,n=n,i=f['i'],shot=f['shot'],time=f['time'],t_ns=f['t_ns'],chunk=j,local_n=local,source=f['optical_candidate'],review=f['pixel_review'],expected_rgba_sha256=f['expected_rgba_sha256'])
                n+=1
            need(ch['last_native_frame']==n-1,'optical chunk last frame differs')
    need(rows,'empty optical candidate roster')
    by_tick={}
    for v in rows.values():
        k=(v['shot'],v['i']);h=v['expected_rgba_sha256'];need(k not in by_tick or by_tick[k]==h,'same native tick optical source pixels differ across rates');by_tick[k]=h
    return rows

def receipt_scope(doc,plan,provider,request,base,exe):
    """Future candidate receipt: same output clock and exact independently
    decoded RGBA hash as approved optical source; no self-certification."""
    PC.keys(doc,'format provider request base_ledger executable frames authority execution','optical candidate receipt')
    need(doc['format']==RULES and doc['provider']==provider and doc['request']==request and doc['base_ledger']==base and doc['executable']==exe and doc['authority']=='PRIVATE_OPTICAL_CANDIDATE_ONLY','wrong candidate lineage')
    # Receipt structure alone cannot assert runtime. Actual gate below holds.
    need(doc['execution'] is None or isinstance(doc['execution'],dict) and set(doc['execution'])=={'backend','invocations','chunks'},'detached/foreign execution declaration forbidden')
    wants=expected(plan,provider,request,base,exe);rows=doc['frames']
    need(isinstance(rows,list) and len(rows)==len(wants),'missing optical output frames')
    for key,a in zip(wants,rows):
        w=wants[key];PC.keys(a,' '.join(w)+' path image_sha256 decoded_bgr_sha256 decoded_rgba_sha256 width height bytes','candidate frame')
        need(all(a[k]==v for k,v in w.items()) and a['path']==f'{key[0]}/f{key[1]}.png' and a['decoded_rgba_sha256']==w['expected_rgba_sha256'],'foreign frame or decoded source mismatch')
        need(all(PC.hx(a[k]) for k in ('image_sha256','decoded_bgr_sha256')) and type(a['bytes']) is int and a['bytes']>0 and [a['width'],a['height']]==plan['size'],'invalid actual frame receipt')
    return rows

def prepare(m,root,project,selected,guards,o):
    auth(m,project,o)
    hits=[s for s in project['stages'] if s.get('makes')==[o] and s.get('diagnostic') is True and s.get('run')==['{py}','render/optical_candidate.py',MODE]]
    need(len(hits)==1 and hits[0]['inputs']==list(selected),'exact authorized optical candidate selected roles differ')
    live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    need([rec[i][1]['kind'] for i in selected]==['renderrequest',O.ERC.LEDGER,O.IB.EXE_KIND,O.KIND,BACKEND] and all(rec[i][1]['kind']=='code' for i in guards),'exact optical request/base/executable/provider roles required')
    qi,li,ei,pi,bi=selected
    from render import raster_provenance as RPV
    O.technical_witness(live,rec,pi,O.KIND,O.MODE,O.RULE,O.RULES);O.receipt(live,pi,project)
    plan=RPV.jd(rec,pi);refs=[PC.pin(rec[i][1]) for i in (pi,qi,li,ei)]
    rows=expected(plan,*refs)
    q,F=O.D.verified_request(live,c,rec,qi)
    roster=RW.roster(q,F['movement']);need(set(rows)=={(r,x['n']) for r,rr in roster.items() for x in rr} and all(all(rows[r,x['n']][k]==x[k] for k in ('n','i','shot','time','t_ns')) for r,rr in roster.items() for x in rr),'optical candidate native request clock differs')
    PC.approved(c,live,[ei])
    for x in rows.values():
        for k in ('source','review'):
            p=x[k];need(p['id'] in rec and PC.pin(rec[p['id']][1])==p,'stale optical candidate input source')
        witness=O.technical_witness(live,rec,x['source']['id'],O.C.KIND,'native-optical-raster',O.C.RULE,O.C.RULES)
        need(witness['observed'].endswith('decoded_rgba_sha256='+x['expected_rgba_sha256']),'decoded source witness differs')
        PC.wait(c.found(x['review']['id'],'independent-optical-pixel-review')=='PASS','current independent optical frame review missing')
    backend=RPV.jd(rec,bi);authorize_backend(live,rec[bi][1],backend,refs,rec[ei][0])
    auth(live,project,o);_,_,again=CW.selected_tree(live,root,project,selected,guards);need(rec==again and live.source_ok(),'optical source changed')
    return live,rec,plan,refs,rows

def backend_facts(m,a,d,role):
    from studio import signer as SG
    return SG.facts(action='optical-isolation-attestation',project=m.project,artifact=d['provider']['id'],version=d['provider']['version'],fingerprint=d['provider']['fp'],sha256=d['provider']['sha256'],gate='optical-backend-'+role,rule='OCAN-BACKEND',rule_version=RULES,entity=d['provider']['id'],unit='isolation',units=list(IB.CHECKS),decision='PASS',evidence=B.digest({k:v for k,v in d.items() if k not in ('owner','reviewer')}))

def backend_shape(d,refs):
    PC.keys(d,'format provider request base_ledger executable host sandbox_sha256 policy_sha256 runtime_evidence_sha256 capability checked owner reviewer','optical backend intent')
    need(d['format']==BACKEND+'-1' and [d[k] for k in ('provider','request','base_ledger','executable')]==refs,'foreign optical runtime source')
    need(d['host']==IB.host() and d['host']['system']=='Darwin' and all(PC.hx(d[k]) for k in ('sandbox_sha256','policy_sha256','runtime_evidence_sha256')),'wrong optical isolation host/instrument')
    need(isinstance(d['checked'],dict) and set(d['checked'])==set(IB.CHECKS) and all(x is True for x in d['checked'].values()),'incomplete independent isolation obligations')
    need(isinstance(d['capability'],str) and d['capability'],'missing optical runtime capability')

def authorize_backend(m,a,d,refs,exe):
    from studio import signer as SG,source_review_identity as SRI
    backend_shape(d,refs);need(a['kind']==BACKEND and not a.get('draft'),'wrong backend intent role')
    signers=[]
    for role in ('owner','reviewer'):
        s=d[role];w=backend_facts(m,a,d,role)
        PC.wait(isinstance(s,dict),'missing independent isolation signature')
        need(set(s)==set(SG.FORM)|{'sig'} and all(s.get(k)==v for k,v in w.items() if k not in ('signer','key_id','event','time')),'foreign or stale optical isolation signature')
        signers.append(SRI.role(m,s,role))
    SRI.apart(signers[1],signers[0])
    # A signed declaration is not enrollment. Code-owned independent actual
    # runtime evidence (same executable, OS, sandbox/profile and test outcome)
    # must be enrolled by the studio, never supplied by project or fixture.
    expected={k:d[k] for k in ('host','sandbox_sha256','policy_sha256','runtime_evidence_sha256')}|{'executable_sha256':d['executable']['sha256']}
    PC.wait(CAPABILITIES.get(d['capability'])==expected,'actual isolated optical backend capability not enrolled')
    need(IB.sha(IB.safe_path(exe))==d['executable']['sha256'] and IB.sha(IB.SANDBOX)==d['sandbox_sha256'] and IB.policy_hash()==d['policy_sha256'],'current optical runtime bytes differ')

class OpticalSupervisor(IB.Supervisor):
    """Exact private optical mode; legacy RW.render rejects this type."""
    MEDIA_MODE=MODE
    def __init__(self,m,root,project,selected,guards,o):
        self.m=m;self.root=root;self.project=project;self.selected=selected;self.guards=guards;self.o=o
        live,self.records,self.plan,self.refs,self.rows=prepare(m,root,project,selected,guards,o)
        self.exe=self.records[selected[2]][0];self.d={'request':self.refs[1],'ledger':self.refs[2],'executable':self.refs[3]};self.invocations=[]
        from gateset import Ctx
        self.c=Ctx(root,project,self.records[selected[4]][0],m=live,id=selected[4])
    def verify_current(self,m,request,ledger,exe,exe_sha):
        live,rec,p,refs,rows=prepare(m,self.root,self.project,self.selected,self.guards,self.o)
        need(rec==self.records and PC.same(p,self.plan) and refs==self.refs and rows==self.rows and request==refs[1]['id'] and ledger==refs[2]['id'] and exe==self.exe and exe_sha==refs[3]['sha256'],'optical runtime source changed')
        return live

def rgba_digest(bgr):
    """Future authorized actual output readback, independently exact opaque RGBA."""
    import numpy as np
    from finish import background_observation as V
    MA.active(MODE)
    return V.digest(np.dstack((bgr[:,:,::-1],np.full(bgr.shape[:2],255,np.uint8))))

def stage(m,root,project,selected,guards,output,declared,*,approved_media=False,timeout=RW.MAX_TIME):
    need(approved_media is True,'no explicit approved optical media invocation')
    auth(m,project,declared);need(type(timeout) is int and 0<timeout<=RW.MAX_TIME,'bounded optical candidate timeout')
    S=OpticalSupervisor(m,root,project,selected,guards,declared)
    plan,refs,rows=S.plan,S.refs,S.rows
    from render import proof_on_record as P
    folder=CW.attempt_folder(m,output);destination=folder/Path(PATH).parent
    need(not destination.exists(),'new optical candidate directory required')
    start=time.monotonic();allrows=[];logs=[];total=0
    with tempfile.TemporaryDirectory(prefix='.optical-candidate-',dir=folder) as scratch:
        scratch=Path(scratch);result=scratch/'result';result.mkdir()
        for rate,chunks in sorted(plan['rates'].items(),key=lambda x:int(x[0])):
            rr=result/rate;rr.mkdir()
            for ch in chunks:
                auth(m,project,declared)
                jobroot=scratch/f"chunk-{rate}-{ch['chunk']}";jobroot.mkdir()
                job=jobroot/'job';job.mkdir()
                # No baseline rank copied: exactly one immutable opaque source
                # per native tick, content-addressed dedup only within job.
                try:
                    copied_bytes=0
                    for p in ch['slots']:
                        src=S.records[p['id']][0];raw,im=RW.read_png(src,*plan['size'])
                        need(RW.sha(raw)==p['sha256'],'optical source bytes changed')
                        f=next(x for x in ch['frames'] if x['optical_candidate']==p)
                        need(rgba_digest(im)==f['expected_rgba_sha256'],'optical source decoded witness changed')
                        name=job/(p['sha256']+'.png')
                        if not name.exists():
                            copied_bytes+=len(raw);need(copied_bytes<=RW.MAX_OUTPUT,'optical copied source byte cap')
                            with name.open('xb') as h:h.write(raw)
                    sc=job/ch['scene_name'];sc.write_bytes(O.scene_bytes(ch,job))
                    (job/'scene-export.json').write_bytes(RW.enc(dict(provider=refs[0],descriptor=ch['digest'],slots=ch['slots'])))
                    spec=commands(dict(plan,rates={rate:[ch]}),S.exe,job,jobroot)[0]
                    def invoke(argv,out=None):
                        left=timeout-(time.monotonic()-start);need(left>0,'optical render deadline')
                        runtime=jobroot/f'private-{len(S.invocations)}';runtime.mkdir(mode=0o700)
                        p=S.invoke(argv,spec['env'],job,out,runtime,plan['size'],left)
                        need(p.returncode==0,'isolated Bloodshot returned nonzero')
                        return P.json_bytes(p.stdout)
                    lint=invoke(spec['lint']);need(lint.get('clean') is True and lint.get('frames')==len(ch['frames']),'optical scene lint incomplete')
                    blog=[]
                    for batch in spec['batches']:
                        d=Path(batch['argv'][2]);d.mkdir();summary=invoke(batch['argv'],d)
                        group=[dict(n=x['local_n'],t_ns=x['local_t_ns']) for x in batch['scope']]
                        records=RW.check_batch(d,summary,group,plan['size'])
                        for got,scope in zip(records,batch['scope']):
                            n=scope['n'];w=rows[rate,n];src=d/f"f{scope['local_n']}.png";raw,im=RW.read_png(src,*plan['size'])
                            digest=rgba_digest(im);need(digest==w['expected_rgba_sha256'] and RW.sha(raw)==got['image_sha256'],'output differs from independently reviewed optical source')
                            total+=len(raw);need(total<=RW.MAX_OUTPUT,'optical candidate output cap')
                            dest=rr/f'f{n}.png';need(not dest.exists(),'duplicate optical output');os.rename(src,dest)
                            allrows.append(dict(**w,path=f'{rate}/f{n}.png',image_sha256=got['image_sha256'],decoded_bgr_sha256=got['decoded_bgr_sha256'],decoded_rgba_sha256=digest,width=got['width'],height=got['height'],bytes=len(raw)))
                        blog.append(dict(cli_receipt=summary,cli_sha256=RW.sha(RW.enc(summary))))
                    logs.append(dict(rate=rate,chunk=ch['chunk'],scene_descriptor_sha256=ch['digest'],scene_sha256=spec['scene_sha256'],lint=lint,batches=blog))
                finally:
                    job.chmod(0o700)
                    for child in job.iterdir():child.chmod(0o600)
        doc=dict(format=RULES,provider=refs[0],request=refs[1],base_ledger=refs[2],executable=refs[3],frames=allrows,authority='PRIVATE_OPTICAL_CANDIDATE_ONLY',execution=dict(backend=PC.pin(S.records[selected[4]][1]),invocations=S.invocations,chunks=logs))
        verify_execution(doc,plan,refs,PC.pin(S.records[selected[4]][1]))
        f=result/'render-candidate.json';f.write_bytes(RW.enc(doc));raw=f.read_bytes()
        S.verify_current(m,refs[1]['id'],refs[2]['id'],S.exe,refs[3]['sha256']);auth(m,project,declared)
        need(not destination.exists(),'optical destination appeared');os.rename(result,destination)
    SEEN[(str(Path(m.path).resolve()),RW.sha(raw))]=B.digest(doc)
    return dict(format=RULES,mode=MODE,output=dict(id=declared['id'],kind=KIND,path=PATH,sha256=RW.sha(raw)),execution_receipt=doc['execution'],selected=[PC.pin(S.records[i][1]) for i in selected],guards=[PC.pin(S.records[i][1]) for i in guards],must_register_draft=True,production_eligible=False,authority='PRIVATE_OPTICAL_EXECUTION_ONLY')

def verify_execution(doc,plan,refs,backend):
    rows=receipt_scope(doc,plan,*refs);e=doc['execution']
    need(isinstance(e,dict) and e['backend']==backend,'missing exact optical backend receipt')
    inv=e['invocations'];chunks=e['chunks'];spec=[(r,c) for r,cs in sorted(plan['rates'].items(),key=lambda x:int(x[0])) for c in cs]
    need(len(chunks)==len(spec) and len(inv)==sum(1+len(c['batches']) for c in chunks),'missing actual optical invocation coverage')
    for i in inv:
        PC.keys(i,'policy_sha256 command_sha256 job_sha256 stdout_sha256 stderr_sha256 returncode group_reaped','isolated optical invocation')
        need(all(PC.hx(i[k]) for k in ('policy_sha256','command_sha256','job_sha256','stdout_sha256','stderr_sha256')) and type(i['returncode']) is int and i['returncode']==0 and i['group_reaped'] is True,'failed or incomplete isolation')
    for (rate,ch),c in zip(spec,chunks):
        need(c['rate']==rate and c['chunk']==ch['chunk'] and c['scene_descriptor_sha256']==ch['digest'] and PC.hx(c['scene_sha256']) and c['lint'].get('clean') is True and c['lint'].get('frames')==len(ch['frames']),'foreign optical lint/scene')
        local=[]
        for b in c['batches']:
            cli=b['cli_receipt'];need(b['cli_sha256']==RW.sha(RW.enc(cli)) and 0<len(cli['pictures'])<=RW.MAX_BATCH,'foreign batch receipt')
            local += [(x['frame'],x['t_ns']) for x in cli['pictures']]
        need(local==[(x['local_n'],x['local_t_ns']) for x in ch['frames']],'optical CLI local clock differs')
    return rows

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def finding(rule,v,msg):
        return dict(rule=rule,verdict=v,entity=c.id,shot='all',frames=None,unit='candidate-execution',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='actual isolated optical renderer and independent per-frame/final sequence proof',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker='render/optical_candidate.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        MA.active(MODE)
        o=[o for s in c.project['stages'] for o in s.get('makes',[]) if o['id']==c.id];need(len(o)==1,'missing exact private optical candidate stage')
        live,rec,p,refs,_=prepare(c.m,c.root,c.project,PC.selected(a),PC.guarded(a),o[0])
        from render import proof_on_record as P
        f=Path(c.file).resolve();raw=P.safe_bytes(f,P.MAX_JSON);need(a.get('draft') is True and f==live.file(c.id).resolve() and RW.sha(raw)==a['sha256'],'wrong current candidate receipt')
        doc=P.json_bytes(raw);rows=verify_execution(doc,p,refs,PC.pin(rec[PC.selected(a)[4]][1]))
        PC.wait(SEEN.get((str(Path(live.path).resolve()),a['sha256']))==B.digest(doc),'actual same-process isolated execution not witnessed')
        need({x.name for x in f.parent.iterdir()}=={f.name,*p['rates']},'extra/missing optical candidate outputs')
        for rate in p['rates']:
            d=f.parent/rate;need(d.resolve()==d and d.is_dir() and not d.is_symlink() and {x.name for x in d.iterdir()}=={f'f{v["n"]}.png' for v in rows if v['rate']==rate},'extra/missing rate frames')
        total=0
        for row in rows:
            fp=f.parent/row['path'];need(fp.resolve()==fp and fp.is_file() and not fp.is_symlink() and fp.stat().st_nlink==1,'unsafe actual candidate frame')
            b,im=RW.read_png(fp,*p['size']);total+=len(b)
            need(total<=RW.MAX_OUTPUT and RW.sha(b)==row['image_sha256'] and len(b)==row['bytes'] and RW.sha(im.tobytes())==row['decoded_bgr_sha256'] and rgba_digest(im)==row['expected_rgba_sha256'],'actual optical candidate differs')
        return [finding(RULE,'PASS','current isolated runtime and exact decoded private optical frames witnessed'),finding(HOLD,'NEEDS REVIEW','independent final sequence observer and production source approvals remain held')]
    except (PC.Hold,MA.Refused) as e:return [finding(HOLD,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [finding(RULE,'FAIL',str(e)[:300])]
REGISTRY=[dict(id=HOLD,token='HOLD',family='render',department='render',purpose='independent optical candidate runtime, exact output readback and final sequence approval remain held',applies_to=['studio','frame'],checker='render/optical_candidate.py:gate',inputs=[KIND,O.KIND],unit='candidate-execution',tolerance='no detached receipts, no fixed painter replay or production promotion',tolerance_source='current independent optical source, isolated backend and final observer',severity='blocking',controls=['optical_candidate:test_complete_receipt'],faults=['optical_candidate:test_bad_receipt','optical_candidate:test_no_scope','optical_review_identity:test_private_optical_backend_owner_not_reviewer'])]

REGISTRY.append(dict(id=RULE,token='RULE',family='render',department='render',purpose='actual isolated optical runtime and exact decoded source-equivalent private result',applies_to=['studio','frame'],checker='render/optical_candidate.py:gate',inputs=[KIND,O.KIND,BACKEND],unit='candidate-execution',tolerance='exact source and CLI receipt with independent readback',tolerance_source='signed isolated backend and current source per-frame witnesses',severity='blocking',controls=['optical_candidate:test_complete_receipt'],faults=['optical_candidate:test_bad_receipt','optical_candidate:test_no_scope','optical_review_identity:test_private_optical_backend_owner_not_reviewer']))

def backend_gate(c):
    a=c.m.d['artifacts'][c.id]
    v,msg='PASS','typed optical backend intent structure only; no execution capability credited'
    try:
        from world import background_gate as G
        from render import raster_provenance as RPV
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c))
        need(a['kind']==BACKEND and not a.get('draft') and rec[c.id][0]==Path(c.file).resolve(),'wrong optical backend intent')
        d=RPV.jd(rec,c.id);backend_shape(d,[d[k] for k in ('provider','request','base_ledger','executable')])
        need([d[k]['kind'] for k in ('provider','request','base_ledger','executable')]==[O.KIND,'renderrequest',O.ERC.LEDGER,IB.EXE_KIND],'invalid optical backend intent type')
    except (Exception,SystemExit) as e:v,msg='FAIL',str(e)[:300]
    return [dict(rule='OCAN-INTENT-01',verdict=v,entity=c.id,shot='all',frames=None,unit='candidate-execution',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='typed independent optical isolation intent only',evidence=dict(kind='measured',checker='render/optical_candidate.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
REGISTRY.append(dict(id='OCAN-INTENT-01',family='render',department='render',purpose='typed independent optical isolation intent structure only',applies_to=['studio'],checker='render/optical_candidate.py:backend_gate',inputs=[BACKEND],unit='candidate-execution',tolerance='exact metadata roles and independent checks declaration',tolerance_source='optical isolation intent',severity='blocking',controls=['optical_candidate:test_backend_shape'],faults=['optical_candidate:test_backend_foreign']))
