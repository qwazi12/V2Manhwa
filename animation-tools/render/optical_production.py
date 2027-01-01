"""Approved-only optical source ingestion and isolated render execution.

Distinct source pixels must be newly authored from approved native inputs;
the private draft candidate cannot enter this worker. Actual independent
optical source observation and runtime enrollment are intentionally empty
until calibrated on the real provider/host. This is future executable code,
not a currently authorized render.
"""
import os,time,tempfile
from pathlib import Path
from fractions import Fraction
from types import MappingProxyType
from finish import production_cels as PC,production_cel_worker as CW
from render import optical_qualification as Q,optical_candidate as OC,isolated_backend as IB,worker as RW,ranked_candidate as RC,raster_provenance as RPV,native_occlusion_record as N,proof_on_record as P,bloodshot_scene as BS
from world import background_plan as B
from studio import media_authority as MA,signer as SG,observer as OB
RULES='production-optical-upstream-2'
RAW='production-optical-source-frame'
DELIVERY='production-optical-source-delivery'
INTENT='production-optical-frame-attestation'
ATTESTATION_REQUEST='production-optical-frame-attestation-request'
BACKEND='production-optical-backend-intent'
SOURCE=Q.SOURCE;EXECUTION=Q.EXECUTION
SOURCE_PATH='production-optical-source-proof.json';EXEC_PATH='production-optical-render/render-execution.json'
SOURCE_CAPABILITIES=MappingProxyType({})
RUNTIME_CAPABILITIES=MappingProxyType({})
SEEN={}
need=PC.need

def declaration(mode,o):
    if mode==RAW:
        need(isinstance(o,dict) and set(o)=={'id','kind','path','shot','frames','fps'} and o['kind']==RAW and isinstance(o['id'],str) and o['id'] and o['path']==f'production-optical-source-frames/{o["id"]}-{o["fps"]}-{o["frames"][0]}.png' and type(o['fps']) is int and o['fps'] in (24,48,60) and isinstance(o['frames'],list) and len(o['frames'])==2 and type(o['frames'][0]) is int and o['frames'][0]>=0 and o['frames'][0]==o['frames'][1] and isinstance(o['shot'],str) and o['shot'] and o['shot']!='all','exact source raw frame declaration');return
    need(mode in (SOURCE,EXECUTION) and isinstance(o,dict) and set(o)=={'id','kind','path'} and o['kind']==mode and isinstance(o['id'],str) and o['id'] and o['path']==(SOURCE_PATH if mode==SOURCE else EXEC_PATH),'exact approved-only optical upstream declaration')
def auth(m,project,mode,o):
    MA.active(mode);MA.require(m,project,mode,o);declaration(mode,o)
def selected(m,root,project,mode,ids,guards,o):
    auth(m,project,mode,o)
    hits=[s for s in project['stages'] if s.get('makes')==[o] and s.get('run')==['{py}','render/optical_production.py',mode] and not s.get('diagnostic')]
    need(len(hits)==1 and hits[0]['inputs']==list(ids),'exact approved-only optical stage scope differs')
    live,c,rec=CW.selected_tree(m,root,project,ids,guards);Q.no_drafts(rec)
    need(all(rec[i][1]['kind']=='code' for i in guards),'optical guard roles must be exact implementation')
    PC.approved(c,live,[*ids,*guards]);return live,c,rec

def world_source(m,c,rec,qi,bi,wi):
    """Current native world evidence is not any same-kind source ledger.

    Request geometry remains selected; its independent whole-world state
    join is guard-only. Bind the one approved native directive ledger from
    that join. Keep legacy supplied source authority separate, with the
    existing exact request/baseline ancestry requirement.
    """
    from world import approved_native_state_join as NJ,source_proof as SP
    def a(i):
        z=rec[i][1];need(z==m.d['artifacts'][i] and not z.get('draft'),'stale/draft world source scope');return z
    def pin(i):return PC.pin(a(i))
    def one(i,kind,guard=False):
        ids=PC.guarded(a(i)) if guard else PC.selected(a(i))
        out=[j for j in ids if a(j)['kind']==kind]
        need(len(out)==1,'exact current '+kind+(' guard' if guard else ' selected source')+' required')
        return out[0]
    need(a(qi)['kind']=='renderrequest' and a(bi)['kind']=='bloodshotlayers' and a(wi)['kind']==SP.KIND and qi in PC.selected(a(bi)),'wrong current request/baseline/world source roles')
    jg=[i for i in PC.guarded(a(qi)) if a(i)['kind']==NJ.KIND]
    js=[i for i in PC.selected(a(qi)) if a(i)['kind']==NJ.KIND]
    native=bool(jg or js) or any(s.get('run',[])[:2]==['{py}','motion/approved_native.py'] for s in c.project.get('stages',[]))
    if not native:
        need(wi in m._all_upstream(qi) or wi in m._all_upstream(bi),'world source is not approved request/baseline ancestry')
        return pin(wi)
    need(not js and len(jg)==1,'native optical source requires exact independent state join as request guard only')
    j=jg[0];d=RPV.jd(rec,j);PC.wait(m.source_ok(),'current owner source grant required')
    need(d['format']==NJ.RULES and d['current_source_event']==m.d['source']['event'] and d['authority']=='CURRENT_SOURCE_NATIVE_NUMERICAL_JOIN_ONLY' and d['production_release'] is False,'foreign/stale approved native world state join')
    di=one(j,'world-directives');need(d['roles']['directives']==pin(di),'foreign exact native world directive')
    ei=one(di,SP.KIND);need(wi==ei and wi in m._all_upstream(qi),'native optical source must select exact directive evidence, not general/guard-only ledger')
    q=RPV.jd(rec,qi);e=RPV.jd(rec,ei)
    need(e['format']==SP.NATIVE_FORMAT and e['project_identity']==m.source_scope()['identity'],'foreign native source evidence project/scope')
    for role,qrole in (('motion','movement'),('camera','camera')):
        i=one(qi,role);x=q['inputs'][qrole];y=pin(i);want={**{k:v for k,v in y.items() if k!='fp'},'fingerprint':y['fp']}
        need(x==want and d['roles'][role]==y and i==one(j,role),'foreign current approved native '+role)
    for key,kind in (('story','story-source'),('plan','plan-2'),('stage','stage'),('motion','motion')):
        i=one(j,kind);jkey='source' if key=='story' else key
        need(d['roles'][jkey]==pin(i) and e['context'][key]==pin(i) and i==one(ei,kind),'world directive evidence from other native '+key)
    ri=one(j,'story-reading')
    need(d['roles']['reading']==e['reading']==pin(ri) and ri==one(ei,'story-reading'),'world evidence from other independent reading')
    return pin(wi)

def source_roles(kinds):
    pre=['renderrequest','bloodshotlayers','plan-2','shot-plan','world-source-evidence']
    n=kinds.count(RAW)
    need(n>0 and any(kinds==pre+[N.KIND]*n+['optical-physical-light-proof']*n+[RAW]*n+[k]*n for k in (INTENT,ATTESTATION_REQUEST)),'exact approved request/baseline/story/world, one occlusion/independent physical light/raw/attestation per native frame')
    return n

def observation_facts(m,d,role):
    a=d['raw']
    return SG.facts(action='production-optical-source-frame-review',project=m.project,artifact=a['id'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],gate='production-optical-source-'+role,rule='POS-FRAME',rule_version=RULES,entity=a['id'],unit='native-optical-source-frame',units=sorted(Q.SOURCE_UNITS),decision='PASS',evidence=B.digest({k:v for k,v in d.items() if k not in ('owner','reviewer')}))
def signatures(m,d,facts):
    from studio import source_review_identity as SRI
    keys=[]
    for role in ('owner','reviewer'):
        x=d[role];want=facts(m,d,role)
        PC.wait(isinstance(x,dict),'missing independent optical '+role+' signature')
        need(set(x)==set(SG.FORM)|{'sig'} and all(x.get(k)==v for k,v in want.items() if k not in ('signer','key_id','event','time')),'untrusted/stale signed optical source review')
        keys.append(SRI.role(m,x,role))
    SRI.apart(keys[1],keys[0])

def source_shape(d,clock,request,baseline,plan,shots,world,occlusion,raw,scope,decoded):
    PC.keys(d,'format request baseline plan shots world occlusion raw clock frame_scope_sha256 baseline_frame_sha256 approved_frame_sha256 source_evidence capability observer owner reviewer authority','independent approved optical frame attestation')
    need(d['format']==INTENT+'-1' and d['authority']=='INDEPENDENT_APPROVED_NATIVE_OPTICAL_SOURCE_ONLY','wrong source authority')
    need([d[k] for k in ('request','baseline','plan','shots','world','occlusion','raw')]==[request,baseline,plan,shots,world,occlusion,raw] and d['clock']==clock and d['frame_scope_sha256']==scope and d['approved_frame_sha256']==decoded and PC.hx(d['baseline_frame_sha256']),'foreign source/occlusion/world/frame evidence')
    e={i:dict(clock=clock,requirement=i,frame_scope_sha256=scope,baseline_frame_sha256=d['baseline_frame_sha256'],approved_frame_sha256=decoded) for i in Q.SOURCE_UNITS}
    Q.observation_set(e,d['source_evidence'])
    need(isinstance(d['capability'],str) and d['capability'],'missing independent optical source observer')
    return e

def independently_observed(m,d,raw):
    signatures(m,d,observation_facts);_observer_measurement(d,raw)

def _observer_measurement(d,raw):
    # Only the approved source-proof caller can admit this measurement.
    # Native registered response and legacy embedded signatures are distinct.
    name=SOURCE_CAPABILITIES.get(d['capability'])
    PC.wait(name is not None,'actual approved optical source observer not enrolled')
    r=d['observer'];clock=d['clock'];units=sorted(Q.SOURCE_UNITS)
    need(isinstance(r,dict) and r.get('receipt',{}).get('observer')==name and r.get('parts')==d['source_evidence'],'foreign actual source observation')
    ok,why=OB.trusted(r,raw['sha256'],dict(shot=clock['shot'],frame=clock['n'],i=clock['i'],fps=int(clock['rate'])),{k:d[k] for k in ('raw','request','baseline','plan','shots','world','occlusion','approved_frame_sha256','baseline_frame_sha256','frame_scope_sha256')},units)
    PC.wait(ok,'actual approved optical source observation unavailable: '+why)

def rgba_digest(im,mode):
    MA.active(mode)
    import numpy as np
    from finish import background_observation as V
    return V.digest(np.dstack((im[:,:,::-1],np.full(im.shape[:2],255,np.uint8))))

def prepare_source(m,root,project,ids,guards,o):
    live,c,rec=selected(m,root,project,SOURCE,ids,guards,o);n=source_roles([rec[i][1]['kind'] for i in ids])
    qi,bi,pi,si,wi=ids[:5];refs=[PC.pin(rec[i][1]) for i in ids[:5]]
    q,F=Q.D.verified_request(live,c,rec,qi);rows,_=Q.expected(q,F,RPV.jd(rec,pi),RPV.jd(rec,si));ledger=RPV.jd(rec,bi)
    P.native(q,F['movement'],F['xsheet'],F['layerplan'],ledger)
    need(len(rows)==n and qi in PC.selected(rec[bi][1]),'incomplete production optical scope or foreign approved baseline')
    world=world_source(live,c,rec,qi,bi,wi);need(world==refs[4],'foreign exact current optical world scope')
    from world import approved_native_state_join as NJ
    native=any(rec[i][1]['kind']==NJ.KIND for i in PC.guarded(rec[qi][1]))
    need(all(rec[i][1]['kind']==(ATTESTATION_REQUEST if native else INTENT) for i in ids[5+3*n:]),'native derived frame requests and legacy supplied attestation roles cannot mix')
    out=[]
    for ((rate,frame),w),ni,li,ri,ii in zip(rows.items(),ids[5:5+n],ids[5+n:5+2*n],ids[5+2*n:5+3*n],ids[5+3*n:]):
        clock={k:w[k] for k in ('rate','n','i','shot','time','t_ns')};oa=rec[ni][1];ra=rec[ri][1];npin,rpin=PC.pin(oa),PC.pin(ra)
        from render import optical_physical_light as OPL
        OPL.require_frame(live,c,rec,li,refs[0],npin,clock)
        nd=RPV.jd(rec,ni)
        need(nd['request']==refs[0] and (nd['rate'],nd['shot'],nd['i'])==(rate,w['shot'],w['i']) and oa.get('shot')==w['shot'] and oa.get('frames')==[w['i'],w['i']],'foreign independently approved receiver/actor metric depth')
        # Exact same approved actor rasters and background catalog, not just
        # another valid image from this camera.
        base_row=ledger['rates'][rate][frame];by={x['id']:x['raster']['id'] for x in base_row['layers']}
        actors={x['layer']:x['raster']['id'] for x in nd['actors']}
        need(actors=={x['id']:by[x['id']] for x in F['layerplan']['layers'] if x['kind']=='part'},'occlusion actor source differs from approved baseline')
        catalogs={i for i in PC.selected(rec[by[F['layerplan']['layers'][0]['id']]][1]) if rec[i][1]['kind']=='background-plate-catalog'}
        need(len(catalogs)==1 and catalogs=={i for i in PC.selected(rec[nd['package']['id']][1]) if rec[i][1]['kind']=='background-plate-catalog'},'occlusion background source differs from approved baseline')
        # Current native occlusion record independently binds every production
        # actor raster/coverage/depth & environment observation. Exact raw
        # approved frame can only be used with the same occlusion evidence.
        rp=PC.selected(ra);need(len(rp)==5 and rp[:4]==[qi,bi,ni,wi] and rec[rp[4]][1]['kind']==DELIVERY and ra.get('shot')==w['shot'] and ra.get('frames')==[w['i'],w['i']],'raw source lacks approved native scene parents')
        if native:
            from render import optical_frame_attestation_request as FR
            att=FR.response(live,c,rec,ii,[*ids[:5],ni,li,ri],o)
        else:att=RPV.jd(rec,ii)
        source_shape(att,clock,*refs,npin,rpin,w['frame_scope_sha256'],att['approved_frame_sha256'])
        if native:_observer_measurement(att,rpin)
        else:independently_observed(live,att,rpin)
        # Independent NOC replay; any unknown depth/receiver remains an
        # unwaivable source failure. No new source pixels inferred here.
        from gateset import Ctx
        result,layers,holds,line=N.inputs(Ctx(root,project,rec[ni][0],m=live,id=ni))
        PC.wait(not holds and result['display_known'].all() and not result['underlying_environment_unknown'].any() and not result['geometry_unknown'] and not any(x.any() for x in result['underlying_unknown'].values()) and not any(x.any() for x in result['underlying_depth_overlap'].values()),'independent receiver/actor/hidden composition unresolved')
        from finish import background_observation as V
        need(V.digest(result['rgba'])==att['baseline_frame_sha256'],'attestation baseline differs from independently composed native receiver')
        b,im=RW.read_png(rec[ri][0],*q['size']);need(RW.sha(b)==rpin['sha256'] and rgba_digest(im,SOURCE)==att['approved_frame_sha256'],'approved optical source actual decoded pixels differ')
        out.append(dict(clock=clock,baseline_frame_sha256=att['baseline_frame_sha256'],approved_frame_sha256=att['approved_frame_sha256'],frame_scope_sha256=w['frame_scope_sha256'],source_evidence=att['source_evidence'],raw=rpin,attestation=PC.pin(rec[ii][1]),occlusion=npin,physical_light=PC.pin(rec[li][1])))
    auth(live,project,SOURCE,o);CW.snapshot_same(live,c,rec,ids,guards)
    return live,rec,dict(format=SOURCE+'-1',request=refs[0],baseline=refs[1],plan=refs[2],shots=refs[3],frames=out,authority='INDEPENDENT_APPROVED_NATIVE_OPTICAL_SOURCE_ONLY')

def stage_source(m,root,project,ids,guards,output,o,*,approved_media=False):
    need(approved_media is True,'no approved production optical source access')
    live,rec,d=prepare_source(m,root,project,ids,guards,o)
    from motion import worker as MW
    from render import native_raster_worker as W
    folder=CW.attempt_folder(m,output);raw=MW.canon(d)+b'\n';auth(live,project,SOURCE,o);f=W.atomic_stage(live,folder,SOURCE_PATH,raw)
    _,again,doc=prepare_source(live,root,project,ids,guards,o);need(again==rec and PC.same(d,doc) and P.sha(f.read_bytes())==P.sha(raw),'production source proof changed')
    return dict(format=RULES,mode=SOURCE,output=o|{'sha256':P.sha(raw)},selected=[PC.pin(rec[i][1]) for i in ids],guards=[PC.pin(rec[i][1]) for i in guards],production_eligible=False,authority='INDEPENDENT_APPROVED_NATIVE_OPTICAL_SOURCE_ONLY')

def scene_plan(q,source):
    """Fresh production slots, no private provider or legacy rank draw."""
    out={}
    for row in source['frames']:
        c=row['clock'];rate=c['rate'];a=out.setdefault(rate,[])
        if not a or len(a[-1]['frames'])>=min(BS.MAX_IMAGES,BS.MAX_FRAMES):
            a.append(dict(rate=rate,chunk=len(a),first_native_frame=c['n'],last_native_frame=c['n'],slots=[],draw_rows=[],frames=[],logical_canvas=[960,540],scene_name='scene-'+rate+'.txt'))
        ch=a[-1];n=len(ch['frames']);t=Fraction(n,int(rate));p=row['raw']
        need(p['kind']==RAW and p not in ch['slots'],'wrong/duplicate approved source slot')
        ch['slots'].append(p);ch['draw_rows'].append(' '.join(map(str,[1,n+1,960,540,0,0,1,0,1,0])))
        ch['frames'].append(dict(**c,local_n=n,local_t_ns=n*1000000000//int(rate),local_time=[t.numerator,t.denominator],source=p,expected_rgba_sha256=row['approved_frame_sha256'],source_frame_sha256=B.digest(row)));ch['last_native_frame']=c['n']
    need(out and set(out)==set(q['rates']),'production optical rate coverage differs')
    for rate,cs in out.items():
        flat=[f for c in cs for f in c['frames']]
        need([f['n'] for f in flat]==list(range(q['rates'][rate]['frames_n'])),'production optical native frame coverage differs')
        for ch in cs:ch['digest']=B.digest(ch)
    return dict(size=q['size'],rates=out)
def scene_bytes(ch,job):
    need(len(ch['slots'])==len(ch['frames'])==len(ch['draw_rows']) and all(p['kind']==RAW for p in ch['slots']),'foreign production slot roster')
    need(all(v==' '.join(map(str,[1,n+1,960,540,0,0,1,0,1,0])) for n,v in enumerate(ch['draw_rows'])),'production optical source double composite')
    return RC.scene_bytes(ch,job)

def backend_facts(m,d,role):
    a=d['source']
    return SG.facts(action='production-optical-isolation',project=m.project,artifact=a['id'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],gate='production-optical-backend-'+role,rule='POS-EXEC',rule_version=RULES,entity=a['id'],unit='isolation',units=list(IB.CHECKS),decision='PASS',evidence=B.digest({k:v for k,v in d.items() if k not in ('owner','reviewer')}))
def authorize_backend(m,d,request,source,exe,path):
    PC.keys(d,'format request source executable host sandbox_sha256 policy_sha256 runtime_evidence_sha256 capability checked owner reviewer','production optical isolated backend')
    need(d['format']==BACKEND+'-1' and [d[k] for k in ('request','source','executable')]==[request,source,exe] and d['host']==IB.host() and d['host']['system']=='Darwin','foreign approved optical runtime')
    need(set(d['checked'])==set(IB.CHECKS) and all(x is True for x in d['checked'].values()) and all(PC.hx(d[k]) for k in ('sandbox_sha256','policy_sha256','runtime_evidence_sha256')),'incomplete optical isolation proof')
    signatures(m,d,backend_facts)
    evidence={k:d[k] for k in ('host','sandbox_sha256','policy_sha256','runtime_evidence_sha256')}|{'executable_sha256':exe['sha256']}
    PC.wait(RUNTIME_CAPABILITIES.get(d['capability'])==evidence,'actual independently enrolled production optical isolation not available')
    need(IB.sha(path)==exe['sha256'] and IB.sha(IB.SANDBOX)==d['sandbox_sha256'] and IB.policy_hash()==d['policy_sha256'],'production optical runtime changed')

def prepare_execution(m,root,project,ids,guards,o):
    live,c,rec=selected(m,root,project,EXECUTION,ids,guards,o)
    need([rec[i][1]['kind'] for i in ids]==['renderrequest',SOURCE,IB.EXE_KIND,BACKEND],'exact approved optical request/source/exe/backend roles')
    qi,si,ei,bi=ids;refs=[PC.pin(rec[i][1]) for i in ids];q,F=Q.D.verified_request(live,c,rec,qi);src=RPV.jd(rec,si)
    need(src['request']==refs[0] and PC.selected(rec[si][1])[0]==qi,'foreign production optical source proof')
    plan=scene_plan(q,src);wanted=RW.roster(q,F['movement'])
    need(all([{k:f[k] for k in ('n','i','shot','time','t_ns')} for ch in plan['rates'][r] for f in ch['frames']]==wanted[r] for r in wanted),'foreign production optical clock')
    for r in src['frames']:
        p=r['raw'];need(p['id'] in rec and PC.pin(rec[p['id']][1])==p and p['id'] in PC.selected(rec[si][1]),'raw frame not selected source proof')
    authorize_backend(live,RPV.jd(rec,bi),*refs[:3],rec[ei][0]);auth(live,project,EXECUTION,o);CW.snapshot_same(live,c,rec,ids,guards)
    return live,rec,src,plan,refs

class ProductionSupervisor(IB.Supervisor):
    MEDIA_MODE=EXECUTION
    def __init__(self,m,root,project,ids,guards,o):
        self.root=root;self.project=project;self.ids=ids;self.guards=guards;self.o=o
        live,self.records,self.source,self.plan,self.refs=prepare_execution(m,root,project,ids,guards,o)
        self.exe=self.records[ids[2]][0];self.d={'request':self.refs[0],'ledger':self.refs[1],'executable':self.refs[2]};self.invocations=[]
        from gateset import Ctx
        self.c=Ctx(root,project,self.records[ids[3]][0],m=live,id=ids[3])
    def verify_current(self,m,request,ledger,exe,exe_sha):
        live,rec,src,plan,refs=prepare_execution(m,self.root,self.project,self.ids,self.guards,self.o)
        need(rec==self.records and PC.same(plan,self.plan) and refs==self.refs and request==refs[0]['id'] and ledger==refs[1]['id'] and exe==self.exe and exe_sha==refs[2]['sha256'],'production optical source or isolation changed')
        return live

def stage_execution(m,root,project,ids,guards,output,o,*,approved_media=False,timeout=RW.MAX_TIME):
    need(approved_media is True,'no approved production optical execution')
    auth(m,project,EXECUTION,o);need(type(timeout) is int and 0<timeout<=RW.MAX_TIME,'bounded production optical render timeout')
    S=ProductionSupervisor(m,root,project,ids,guards,o);plan,refs=S.plan,S.refs
    folder=CW.attempt_folder(m,output);dest=folder/Path(EXEC_PATH).parent;need(not dest.exists(),'new production execution folder required')
    rows=[];logs=[];total=0;start=time.monotonic()
    with tempfile.TemporaryDirectory(prefix='.production-optical-',dir=folder) as tmp:
        tmp=Path(tmp);result=tmp/'result';result.mkdir()
        for rate,chunks in sorted(plan['rates'].items(),key=lambda x:int(x[0])):
            rr=result/rate;rr.mkdir()
            for ch in chunks:
                auth(m,project,EXECUTION,o);base=tmp/f'chunk-{rate}-{ch["chunk"]}';base.mkdir();job=base/'job';job.mkdir()
                try:
                    copied=0
                    for f in ch['frames']:
                        pin=f['source'];payload,im=RW.read_png(S.records[pin['id']][0],*plan['size'])
                        need(RW.sha(payload)==pin['sha256'] and rgba_digest(im,EXECUTION)==f['expected_rgba_sha256'],'approved optical input changed')
                        target=job/(pin['sha256']+'.png')
                        if not target.exists():
                            copied+=len(payload);need(copied<=RW.MAX_OUTPUT,'optical input byte cap')
                            with target.open('xb') as x:x.write(payload)
                    scene=scene_bytes(ch,job);(job/ch['scene_name']).write_bytes(scene);(job/'scene-export.json').write_bytes(RW.enc(dict(source=refs[1],descriptor=ch['digest'],slots=ch['slots'])))
                    env={'HYBRID_SCENE':str(job/ch['scene_name'])};common=['--json','--size',f"{plan['size'][0]}x{plan['size'][1]}",'--shutter-samples','1']
                    def invoke(argv,d=None):
                        left=timeout-(time.monotonic()-start);need(left>0,'optical execution deadline')
                        runtime=base/f'private-{len(S.invocations)}';runtime.mkdir(mode=0o700)
                        p=S.invoke(argv,env,job,d,runtime,plan['size'],left);need(p.returncode==0,'isolated optical renderer failed')
                        return P.json_bytes(p.stdout)
                    lint=invoke([str(S.exe),'--lint',*common]);need(lint.get('clean') is True and lint.get('frames')==len(ch['frames']),'incomplete optical scene lint')
                    batches=[]
                    for k in range(0,len(ch['frames']),RW.MAX_BATCH):
                        group=ch['frames'][k:k+RW.MAX_BATCH];d=base/f'batch-{k}';d.mkdir()
                        cli=invoke([str(S.exe),'--stills',str(d),'--at',','.join('f'+str(f['local_n']) for f in group),*common,'--shutter-deg','0','--no-dither','--no-audio'],d)
                        measured=RW.check_batch(d,cli,[dict(n=f['local_n'],t_ns=f['local_t_ns']) for f in group],plan['size'])
                        for f,got in zip(group,measured):
                            path=d/f'f{f["local_n"]}.png';b,im=RW.read_png(path,*plan['size']);digest=rgba_digest(im,EXECUTION)
                            need(RW.sha(b)==got['image_sha256'] and digest==f['expected_rgba_sha256'],'actual output differs from independently approved optical source')
                            total+=len(b);need(total<=RW.MAX_OUTPUT,'optical output byte cap')
                            target=rr/f'f{f["n"]}.png';need(not target.exists(),'duplicate native output');os.rename(path,target)
                            rows.append(dict(clock={k:f[k] for k in ('rate','n','i','shot','time','t_ns')},image_sha256=got['image_sha256'],decoded_rgba_sha256=digest,decoded_bgr_sha256=got['decoded_bgr_sha256'],path=f'{rate}/f{f["n"]}.png',bytes=len(b),width=got['width'],height=got['height'],source_frame_sha256=f['source_frame_sha256']))
                        batches.append(dict(cli_receipt=cli,cli_sha256=RW.sha(RW.enc(cli))))
                    logs.append(dict(rate=rate,chunk=ch['chunk'],descriptor_sha256=ch['digest'],scene_sha256=RW.sha(scene),lint=lint,batches=batches))
                finally:
                    job.chmod(0o700)
                    for f in job.iterdir():f.chmod(0o600)
        receipt=dict(backend=refs[3],executable=refs[2],invocations=S.invocations,chunks=logs)
        doc=dict(format=EXECUTION+'-1',request=refs[0],source=refs[1],frames=rows,runtime_sha256=B.digest(receipt),authority='ACTUAL_APPROVED_INPUT_OPTICAL_EXECUTION_ONLY')
        verify_execution(doc,receipt,S.source,plan,refs)
        raw=RW.enc(doc);(result/'render-execution.json').write_bytes(raw);(result/'runtime.json').write_bytes(RW.enc(receipt))
        S.verify_current(m,refs[0]['id'],refs[1]['id'],S.exe,refs[2]['sha256']);auth(m,project,EXECUTION,o)
        need(not dest.exists(),'execution destination appeared');os.rename(result,dest)
    SEEN[(str(Path(m.path).resolve()),RW.sha(raw))]=B.digest(receipt)
    return dict(format=RULES,mode=EXECUTION,output=o|{'sha256':RW.sha(raw)},execution_receipt=receipt,selected=[PC.pin(S.records[i][1]) for i in ids],guards=[PC.pin(S.records[i][1]) for i in guards],production_eligible=False,authority='ACTUAL_APPROVED_INPUT_OPTICAL_EXECUTION_ONLY')

def verify_execution(doc,receipt,source,plan,refs):
    PC.keys(doc,'format request source frames runtime_sha256 authority','production optical execution')
    need(doc['format']==EXECUTION+'-1' and doc['request']==refs[0] and doc['source']==refs[1] and doc['runtime_sha256']==B.digest(receipt) and doc['authority']=='ACTUAL_APPROVED_INPUT_OPTICAL_EXECUTION_ONLY','foreign optical execution receipt')
    PC.keys(receipt,'backend executable invocations chunks','optical isolated runtime')
    need(receipt['backend']==refs[3] and receipt['executable']==refs[2],'wrong runtime backend')
    chunks=[c for _,cs in sorted(plan['rates'].items(),key=lambda x:int(x[0])) for c in cs];logs=receipt['chunks'];inv=receipt['invocations']
    need(len(chunks)==len(logs) and len(inv)==sum(1+len(x['batches']) for x in logs),'incomplete isolated optical runtime roster')
    for x in inv:
        PC.keys(x,'policy_sha256 command_sha256 job_sha256 stdout_sha256 stderr_sha256 returncode group_reaped','actual isolated invocation')
        need(all(PC.hx(x[k]) for k in ('policy_sha256','command_sha256','job_sha256','stdout_sha256','stderr_sha256')) and type(x['returncode']) is int and x['returncode']==0 and x['group_reaped'] is True,'failed isolated invocation')
    for c,l in zip(chunks,logs):
        need(l['rate']==c['rate'] and l['chunk']==c['chunk'] and l['descriptor_sha256']==c['digest'] and PC.hx(l['scene_sha256']) and l['lint'].get('clean') is True and l['lint'].get('frames')==len(c['frames']),'wrong native scene receipt')
        actual=[]
        for b in l['batches']:
            cli=b['cli_receipt'];need(b['cli_sha256']==RW.sha(RW.enc(cli)) and 0<len(cli['pictures'])<=RW.MAX_BATCH,'wrong optical CLI batch evidence')
            actual.extend((x['frame'],x['t_ns']) for x in cli['pictures'])
        need(actual==[(f['local_n'],f['local_t_ns']) for f in c['frames']],'optical CLI frame timestamp mismatch')
    need(len(doc['frames'])==len(source['frames']),'incomplete production optical frames')
    for e,s in zip(doc['frames'],source['frames']):
        c=s['clock'];need(e['clock']==c and e['source_frame_sha256']==B.digest(s) and e['decoded_rgba_sha256']==s['approved_frame_sha256'] and e['path']==f'{c["rate"]}/f{c["n"]}.png' and [e['width'],e['height']]==plan['size'] and type(e['bytes']) is int and e['bytes']>0 and all(PC.hx(e[k]) for k in ('image_sha256','decoded_bgr_sha256')),'foreign actual native optical frame')
    return doc['frames']

def prepare_raw(m,root,project,ids,guards,o):
    live,c,rec=selected(m,root,project,RAW,ids,guards,o)
    need([rec[i][1]['kind'] for i in ids]==['renderrequest','bloodshotlayers',N.KIND,'world-source-evidence',DELIVERY],'exact raw artist delivery & native source roles')
    qi,bi,ni,wi,di=ids;world_source(live,c,rec,qi,bi,wi);q,F=Q.D.verified_request(live,c,rec,qi);d=RPV.jd(rec,ni);rate=str(o['fps'])
    need(d['request']==PC.pin(rec[qi][1]) and (d['rate'],d['shot'],d['i'])==(rate,o['shot'],o['frames'][0]) and qi in PC.selected(rec[bi][1]),'wrong raw source camera/depth/frame')
    need(any(f['i']==o['frames'][0] and f['shot']==o['shot'] for f in RW.roster(q,F['movement'])[rate]),'raw source not a native export frame')
    # Exact authorized delivered art bytes, not generated or approved here.
    b,im=RW.read_png(rec[di][0],*q['size']);need(RW.sha(b)==rec[di][1]['sha256'],'source delivery bytes differ')
    auth(live,project,RAW,o);CW.snapshot_same(live,c,rec,ids,guards)
    return live,rec,b,rgba_digest(im,RAW)
def stage_raw(m,root,project,ids,guards,output,o,*,approved_media=False):
    need(approved_media is True,'no owner-authorized original optical source copy')
    live,rec,b,h=prepare_raw(m,root,project,ids,guards,o)
    from render import native_raster_worker as W
    auth(live,project,RAW,o);f=W.atomic_stage(live,output,o['path'],b)
    _,again,raw,hh=prepare_raw(live,root,project,ids,guards,o);need(again==rec and raw==b and hh==h and P.sha(f.read_bytes())==P.sha(b),'source delivery changed')
    return dict(format=RULES,mode=RAW,output=o|{'sha256':P.sha(b)},selected=[PC.pin(rec[i][1]) for i in ids],guards=[PC.pin(rec[i][1]) for i in guards],decoded_rgba_sha256=h,production_eligible=False,authority='ORIGINAL_APPROVED_DELIVERY_COPY_ONLY')
def stage(m,root,project,ids,guards,output,o,*,mode,approved_media=False):
    need(mode in (SOURCE,EXECUTION,RAW),'unknown optical production mode')
    return {SOURCE:stage_source,EXECUTION:stage_execution,RAW:stage_raw}[mode](m,root,project,ids,guards,output,o,approved_media=approved_media)

def gate(c,mode):
    a=c.m.d['artifacts'][c.id];rule='POS-SOURCE' if mode==SOURCE else 'POS-EXEC'
    def finding(v,msg):
        return dict(rule=rule,verdict=v,entity=c.id,shot='all',frames=None,unit='candidate-execution',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='actual independent approved native optical source and exact isolated execution',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker='render/optical_production.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        MA.active(mode);os0=[o for s in c.project['stages'] for o in s.get('makes',[]) if o['id']==c.id];need(len(os0)==1 and a.get('draft') is False,'wrong approved optical output')
        ids,guards=PC.selected(a),PC.guarded(a)
        if mode==SOURCE:
            live,rec,d=prepare_source(c.m,c.root,c.project,ids,guards,os0[0])
        else:
            live,rec,source,plan,refs=prepare_execution(c.m,c.root,c.project,ids,guards,os0[0])
        f=Path(c.file).resolve();raw=P.safe_bytes(f,P.MAX_JSON);need(f==live.file(c.id).resolve() and P.sha(raw)==a['sha256'],'wrong current optical output')
        doc=P.json_bytes(raw)
        if mode==SOURCE:need(PC.same(d,doc),'source proof differs from independent replay')
        else:
            receipt=P.json_bytes(P.safe_bytes(f.parent/'runtime.json',P.MAX_JSON));rows=verify_execution(doc,receipt,source,plan,refs)
            PC.wait(SEEN.get((str(Path(live.path).resolve()),a['sha256']))==B.digest(receipt),'actual isolated optical same-process execution not witnessed')
            need({x.name for x in f.parent.iterdir()}=={f.name,'runtime.json',*plan['rates']},'unexpected execution files')
            for rate in plan['rates']:
                d=f.parent/rate;need(d.resolve()==d and d.is_dir() and not d.is_symlink() and {v.name for v in d.iterdir()}=={f'f{r["clock"]["n"]}.png' for r in rows if r['clock']['rate']==rate},'unexpected/missing optical rate files')
            total=0
            for r in rows:
                path=f.parent/r['path'];need(path.resolve()==path and path.is_file() and not path.is_symlink() and path.stat().st_nlink==1,'unsafe output frame')
                b,im=RW.read_png(path,*plan['size']);total+=len(b)
                need(total<=RW.MAX_OUTPUT and P.sha(b)==r['image_sha256'] and len(b)==r['bytes'] and RW.sha(im.tobytes())==r['decoded_bgr_sha256'] and rgba_digest(im,EXECUTION)==r['decoded_rgba_sha256'],'actual independent output readback differs')
        return [finding('PASS','exact independent complete source proof sha256='+a['sha256'])]
    except (PC.Hold,MA.Refused) as e:return [finding('NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [finding('FAIL',str(e)[:300])]
def source_gate(c):return gate(c,SOURCE)
def execution_gate(c):return gate(c,EXECUTION)

def raw_gate(c):
    a=c.m.d['artifacts'][c.id]
    v,msg='PASS','exact delivered source bytes; no optical visual or semantic approval'
    try:
        MA.active(RAW);oo=[o for s in c.project['stages'] for o in s.get('makes',[]) if o['id']==c.id];need(len(oo)==1 and a.get('draft') is False,'wrong raw production frame')
        m,rec,b,h=prepare_raw(c.m,c.root,c.project,PC.selected(a),PC.guarded(a),oo[0]);f=Path(c.file).resolve()
        need(f==m.file(c.id).resolve() and P.sha(b)==a['sha256'] and P.safe_bytes(f,P.MAX_PNG)==b,'raw copy differs from actual approved delivery')
    except (PC.Hold,MA.Refused) as e:v,msg='NEEDS REVIEW',str(e)
    except (Exception,SystemExit) as e:v,msg='FAIL',str(e)[:300]
    return [dict(rule='POS-RAW',verdict=v,entity=c.id,shot=a.get('shot') or 'all',frames=a.get('frames'),unit='candidate-execution',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='exact authorized native source bytes only',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker='render/optical_production.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
def input_gate(c):
    # Given inputs: structural metadata/file identity only. The actual source
    # worker verifies independent signed observer, exact pixels and all native
    # ancestry under owner media permission.
    a=c.m.d['artifacts'][c.id];v,msg='PASS','typed supplied optical source identity only; no approval of optical source semantics'
    try:
        from world import background_gate as G
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c))
        need(rec[c.id][0]==Path(c.file).resolve() and not a.get('draft') and a['kind'] in (DELIVERY,INTENT,BACKEND),'foreign optical input role')
        if a['kind']==DELIVERY:need(Path(c.file).suffix.lower()=='.png','optical delivery must be original PNG')
        else:
            d=RPV.jd(rec,c.id);need(d.get('format')==a['kind']+'-1','wrong typed optical intent format')
    except (Exception,SystemExit) as e:v,msg='FAIL',str(e)[:300]
    return [dict(rule='POS-INPUT',verdict=v,entity=c.id,shot='all',frames=None,unit='candidate-execution',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='typed source supplied identity only',evidence=dict(kind='measured',checker='render/optical_production.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
REGISTRY=[dict(id=r,token=r,family='render',department='render',purpose='exact approved-only optical evidence and output, independent actual capability mandatory',applies_to=['studio','frame'],checker='render/optical_production.py:'+f,inputs=k,unit='candidate-execution',tolerance='exact source observation, native scope, independent execution/readback',tolerance_source='current approved native source and isolated renderer',severity='blocking',controls=['optical_production:test_source_shape','optical_production:test_execution_contract'],faults=['optical_production:test_bad_source','optical_production:test_no_scope','optical_review_identity:test_optical_physical_and_pose_roles']) for r,f,k in [('POS-INPUT','input_gate',[DELIVERY,INTENT,BACKEND]),('POS-RAW','raw_gate',[RAW,DELIVERY]),('POS-SOURCE','gate',[SOURCE,RAW,INTENT,ATTESTATION_REQUEST]),('POS-EXEC','gate',[EXECUTION,SOURCE,BACKEND])]]
