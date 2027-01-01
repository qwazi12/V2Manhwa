"""Actual independent production optical frame/sequence review and mux admission.

No private candidate is a production ancestor. Current approved optical source
and isolated execution must be independently witnessed. The frame and sequence
observer enrollments are empty; signed claims alone never authorize a render
or mux. Future observer code sees flattened pictures only, not renderer labels.
"""
import os,sys,tempfile,subprocess,time,signal
from pathlib import Path
from types import MappingProxyType
from finish import production_cels as PC,production_cel_worker as CW
from render import optical_qualification as Q,optical_production as OP,worker as RW,raster_provenance as RPV,proof_on_record as P
from studio import media_authority as MA,observer as OB,signer as SG
from world import background_plan as B
ROOT=Path(__file__).resolve().parents[1]
RULES='production-optical-review-1';ADMISSION_RULES='production-optical-admission-4'
REVIEW=Q.REVIEW;INTENT='production-optical-independent-review-intent';ADMISSION='production-optical-mux-admission'
REVIEW_PATH='production-optical-independent-review.json'
FRAME_CAPABILITIES=MappingProxyType({})
SEQUENCE_CAPABILITIES=MappingProxyType({})
ISOLATION_CAPABILITIES=MappingProxyType({})
need=PC.need
MAX_SEQUENCE_BYTES=RW.MAX_OUTPUT
ROLES=['renderrequest','plan-2','shot-plan',Q.SOURCE,Q.EXECUTION,INTENT]
ADMISSION_ROLES=['renderrequest','shot-plan',Q.SOURCE,Q.EXECUTION,REVIEW,Q.KIND,'production-optical-part-observation']
def declaration(mode,o):
    if mode==REVIEW:
        need(isinstance(o,dict) and set(o)=={'id','kind','path'} and o['kind']==mode and isinstance(o['id'],str) and o['id'] and o['path']==REVIEW_PATH,'exact production review declaration')
    else:
        need(mode==ADMISSION and isinstance(o,dict) and set(o)=={'id','kind','path','fps'} and type(o['fps']) is int and o['fps'] in (24,48,60) and isinstance(o['id'],str) and o['id'] and o['kind']==mode and o['path']==f'optical-mux-admissions/{o["fps"]}/admission.json','exact optical mux admission rate/path')
def auth(m,project,mode,o):
    MA.active(mode);MA.require(m,project,mode,o);declaration(mode,o)
def face_hand_guard(m,rec,part,guards):
    from finish import optical_face_hand as FH
    A=m.d['artifacts'];native=any(A[i]['kind'] in ('c2-unsigned-package','native-character-reuse-proof') for i in m._upstream(part))
    found=[i for i in guards if rec[i][1]['kind']==FH.KIND]
    need(len(found)<=1,'duplicate actual optical face-hand coverage guard')
    if native:PC.wait(len(found)==1,'current native optical production requires exact all-rate independent face-hand coverage')
    return found

def mouth_guard(m,rec,part,guards):
    from finish import optical_mouth as OM
    A=m.d['artifacts'];anc=m._upstream(part)
    native=any(A[i]['kind'] in ('c2-unsigned-package','native-character-reuse-proof') for i in anc)
    spoken=any(A[i]['kind']=='narration' for i in anc)
    found=[i for i in guards if rec[i][1]['kind']==OM.KIND]
    need(len(found)<=1,'duplicate actual optical mouth coverage guard')
    if native and spoken:PC.wait(len(found)==1,'current native spoken optical production requires exact all-rate optical mouth coverage')
    return found

def selected(m,root,project,ids,guards,o,mode):
    auth(m,project,mode,o)
    hits=[s for s in project['stages'] if s.get('makes')==[o] and s.get('run')==['{py}','render/optical_review.py',mode] and not s.get('diagnostic')]
    need(len(hits)==1 and hits[0]['inputs']==list(ids),'exact approved optical review/admission stage scope differs')
    live,c,rec=CW.selected_tree(m,root,project,ids,guards);Q.no_drafts(rec)
    need([rec[i][1]['kind'] for i in ids]==(ROLES if mode==REVIEW else ADMISSION_ROLES),'foreign optical review/admission selected roles')
    facehand=face_hand_guard(live,rec,ids[-1],guards) if mode==ADMISSION else []
    mouth=mouth_guard(live,rec,ids[-1],guards) if mode==ADMISSION else []
    from world import supplied_background_frame_proof as SBFP
    bg=SBFP.consumer_guard(live,ids[0],list(ids[2:]),guards,'optical',explicit=project.get('environment_mode')=='supplied-source') if mode==ADMISSION else []
    need(all(rec[i][1]['kind']=='code' or i in facehand+mouth+bg for i in guards),'foreign optical review/admission guard role')
    PC.approved(c,live,[*ids,*guards]);return live,c,rec

def review_shape(doc,refs,rows,sem,source,execution):
    """Exact independent observation scopes derived from source/clock, never
    caller-supplied actor or effect roster. No approval is implied by shape."""
    qr,pr,sr,src,ex=refs
    PC.keys(doc,'format request plan shots source execution frame_observations sequence_observations frame_witnesses sequence_capabilities owner reviewer authority','independent production optical review intent')
    need(doc['format']==INTENT+'-1' and [doc[k] for k in ('request','plan','shots','source','execution')]==refs and doc['authority']=='INDEPENDENT_ACTUAL_PRODUCTION_OPTICAL_REVIEW_ONLY','foreign independent review scope')
    need(len(source['frames'])==len(execution['frames'])==len(doc['frame_observations'])==len(doc['frame_witnesses'])==len(rows),'incomplete native frame observation coverage')
    need(execution['source']==src and execution['request']==qr and source['request']==qr and source['plan']==pr and source['shots']==sr,'foreign reviewed source/execution lineage')
    work=[]
    for ((rate,n),w),s,e,r,ob in zip(rows.items(),source['frames'],execution['frames'],doc['frame_observations'],doc['frame_witnesses']):
        clock={k:w[k] for k in ('rate','n','i','shot','time','t_ns')}
        need(s['clock']==e['clock']==r['clock']==clock and e['source_frame_sha256']==B.digest(s) and e['decoded_rgba_sha256']==s['approved_frame_sha256'] and r['execution_frame_sha256']==B.digest(e),'review from other native moment or actual decoded frame')
        PC.keys(r,'clock execution_frame_sha256 observations','actual frame independent observation')
        units=['full-frame-optical-pixel-and-semantic',*w['owed_part_units']]
        need(len(set(units))==len(units),'duplicate frame obligations')
        expected={i:dict(clock=clock,unit=i,execution_frame_sha256=B.digest(e),frame_scope_sha256=w['frame_scope_sha256']) for i in units}
        Q.observation_set(expected,r['observations'])
        PC.keys(ob,'clock capability record','actual flattened frame witness')
        need(ob['clock']==clock and isinstance(ob['capability'],str) and ob['capability'],'foreign frame witness')
        work.append(dict(clock=clock,execution_frame=e,review=r,observer=ob,units=sorted(expected),binding=dict(request=qr,source=src,execution=ex,execution_frame_sha256=B.digest(e),frame_scope_sha256=w['frame_scope_sha256'],decoded_rgba_sha256=e['decoded_rgba_sha256'])))
    expected={x['id']:dict(scope=x,execution=ex,source=src) for x in sem};Q.observation_set(expected,doc['sequence_observations'])
    need(isinstance(doc['sequence_capabilities'],dict) and set(doc['sequence_capabilities'])=={r for r,n in rows} and all(isinstance(x,str) and x for x in doc['sequence_capabilities'].values()),'incomplete independent sequence observer coverage')
    return work,expected

def facts(m,d,role):
    a=d['execution'];units=sorted(x['id'] for x in d['sequence_observations'])+['frame:'+x['clock']['rate']+':'+str(x['clock']['n']) for x in d['frame_observations']]
    return SG.facts(action='production-optical-independent-review',project=m.project,artifact=a['id'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],gate='production-optical-final-'+role,rule='POR-REVIEW',rule_version=RULES,entity=a['id'],unit='optical-frame-sequence-review',units=units,decision='PASS',evidence=B.digest({k:v for k,v in d.items() if k not in ('owner','reviewer')}))

def isolated_observer_command(argv,folder):
    """Fixed macOS sandbox, no network, host HOME or arbitrary process.
    Enrollment must independently verify the exact interpreter/script/profile
    and required read-only dependency roots on this host. No fallback.
    """
    from render import isolated_backend as IB
    import json
    exe=Path(argv[0]).resolve();script=Path(argv[2]).resolve();folder=folder.resolve()
    need(argv[1]=='-I' and exe==Path(sys.executable).resolve() and script.is_relative_to(ROOT),'foreign independent observer command')
    e=ISOLATION_CAPABILITIES.get(str(script.relative_to(ROOT)));PC.wait(e is not None,'actual independent optical observer isolation not enrolled')
    PC.keys(e,'host executable_sha256 sandbox_sha256 script_code_sha256 read_roots policy_sha256','observer isolation enrollment')
    need(e['host']==IB.host() and e['host']['system']=='Darwin' and IB.sha(exe)==e['executable_sha256'] and IB.sha(IB.SANDBOX)==e['sandbox_sha256'] and OB.code_digest(script)==e['script_code_sha256'],'stale observer isolation capability')
    roots=[Path(x).resolve() for x in e['read_roots']];need(all(p.is_dir() and p not in (Path('/'),Path.home(),ROOT.parent) and not (p==Path.home().parent) for p in roots),'unsafe enrolled observer read roots')
    # Trusted code closure is exact; no source-project directories supplied.
    quote=lambda p:json.dumps(str(p))
    rules=['(version 1)','(deny default)',f'(allow process-exec (literal {quote(exe)}))','(deny process-fork)','(deny network*)','(allow sysctl-read)','(allow file-read-metadata)', '(allow file-read* '+ ' '.join(f'(subpath {quote(p)})' for p in [folder,*roots,*map(Path,IB.SYSTEM_READS)])+f' (literal {quote(exe)}) (literal {quote(script)}) (literal "/dev/null"))',f'(allow file-write* (subpath {quote(folder)}))']
    # Policy hash ignores unique attempt dir, but binds exact policy source
    # code, independently reviewed dependency roots and host executable.
    need(e['policy_sha256']==IB.sha(Path(__file__).resolve()),'observer isolation policy code changed')
    p=folder/'observer.sb';rules += [f'(deny file-write* (subpath {quote(folder/"frames")}) (literal {quote(folder/"picture.png")}) (literal {quote(p)}))'];p.write_text('\n'.join(rules)+'\n');p.chmod(0o444)
    return [str(IB.SANDBOX),'-f',str(p),str(exe),*argv[1:]]

def observer_process(argv,folder,*,mode=REVIEW):
    """Fixed trusted local observer process; no project command, environment
    or cwd. Independent capability enrollment is checked by the caller.
    Bounded logs, output and process group. No provider/network fallback.
    """
    need(mode in (REVIEW,'production-optical-part-observation','environment-layer-measurement','environment-layer-observation','native-actor-coverage-observation','native-actor-depth-observation','native-occlusion-observation','production-optical-source-proof','optical-calibrated-pose-view'),'foreign optical observer mode');MA.active(mode)
    out=folder/'observed.json';stdout=folder/'stdout';stderr=folder/'stderr'
    env=dict(PATH='/usr/bin:/bin',HOME=str(folder),TMPDIR=str(folder),PYTHONDONTWRITEBYTECODE='1')
    start=time.monotonic()
    command=isolated_observer_command(argv,folder);policy=folder/'observer.sb';policy_sha=P.sha(P.safe_bytes(policy,P.MAX_JSON))
    with stdout.open('xb') as so,stderr.open('xb') as se:
        p=subprocess.Popen(command,cwd=folder,env=env,stdin=subprocess.DEVNULL,stdout=so,stderr=se,start_new_session=True,close_fds=True)
        try:
            while p.poll() is None:
                if time.monotonic()-start>600 or stdout.stat().st_size>8*1024*1024 or stderr.stat().st_size>8*1024*1024 or (out.is_file() and out.stat().st_size>P.MAX_JSON):
                    raise PC.Invalid('independent observer deadline/output cap')
                time.sleep(.05)
        finally:
            if p.poll() is None:
                try:os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                p.wait(timeout=5)
    MA.active(mode);need(P.sha(P.safe_bytes(policy,P.MAX_JSON))==policy_sha,'independent observer sandbox policy changed');need(p.returncode==0 and out.is_file() and not out.is_symlink() and out.stat().st_nlink==1,'actual independent observer failed')
    return P.json_bytes(P.safe_bytes(out,P.MAX_JSON)),p.pid

def run_frame(name,path,work,b,im):
    """Future current real OB enrollment. Neutral pixels, not producer
    labels; raw observations lack bound hashes, which the runner supplies.
    An untrusted external file cannot fabricate this in-process OB receipt.
    """
    MA.active(REVIEW);PC.wait(OB.enrollment(name)['origin']=='real','actual frame observer not enrolled')
    job=OB.begin(name)
    import cv2
    with tempfile.TemporaryDirectory(prefix='optical-frame-') as tmp:
        folder=Path(tmp);need(cv2.imwrite(str(folder/'picture.png'),im),'neutral observer picture write failed')
        answer,pid=observer_process([sys.executable,'-I',job['script'],*job['command'],'picture.png','observed.json'],folder)
        PC.keys(answer,'parts','flattened observer raw answer');parts=answer['parts'];need(isinstance(parts,list) and [x.get('id') for x in parts]==work['units'],'incomplete independent frame observer raw units')
        for x in parts:PC.keys(x,'id verdict evidence_sha256','raw flattened frame observation')
    c=work['clock'];OB.finish(job,b,im.tobytes(),dict(shot=c['shot'],frame=c['n'],i=c['i'],fps=int(c['rate'])),work['binding'],work['units'],parts,pid,0)
    return parts

def check_frame(m,work,path):
    MA.active(REVIEW)
    o=work['observer'];name=FRAME_CAPABILITIES.get(o['capability'])
    PC.wait(name is not None and OB.enrollment(name)['origin']=='real','actual independent flattened optical frame observer not enrolled')
    r=o['record'];e=work['execution_frame'];clock=work['clock'];units=work['units']
    raw_units=[{k:x[k] for k in ('id','verdict','evidence_sha256')} for x in work['review']['observations']]
    need(isinstance(r,dict) and r.get('receipt',{}).get('observer')==name and r.get('parts')==raw_units,'wrong actual flattened optical frame observer result')
    # Existing observer witness is tied to actual image bytes, exact source
    # scope, current code and this process. No detached producer result.
    b,im=RW.read_png(path,e['width'],e['height'])
    need(P.sha(b)==e['image_sha256'] and len(b)==e['bytes'] and RW.sha(im.tobytes())==e['decoded_bgr_sha256'] and OP.rgba_digest(im,REVIEW)==e['decoded_rgba_sha256'],'actual reviewed flattened frame differs')
    clock0=dict(shot=clock['shot'],frame=clock['n'],i=clock['i'],fps=int(clock['rate']))
    ok,why=OB.trusted(r,e['image_sha256'],clock0,work['binding'],units)
    if not ok:
        need(run_frame(name,path,work,b,im)==raw_units,'independent frame observer rerun differs from signed review')
        ok,why=OB.trusted(r,e['image_sha256'],clock0,work['binding'],units)
    PC.wait(ok,'independent flattened frame observation unavailable: '+why)

def sequence_observer_entry(name):
    e=SEQUENCE_CAPABILITIES.get(name);PC.wait(e is not None,'actual independent optical sequence observer not enrolled')
    PC.keys(e,'script code_sha256 test_sha256 controls faults','sequence observer enrollment')
    p=(ROOT/e['script']).resolve();need(p.is_relative_to(ROOT) and p.is_file() and p.suffix=='.py' and OB.code_digest(p)==e['code_sha256'] and PC.hx(e['test_sha256']) and type(e['controls']) is int and type(e['faults']) is int and min(e['controls'],e['faults'])>=2,'stale independent sequence capability')
    return p,e

def run_sequence(name,rate,work,expected,actual,base):
    """Future fixed independent observer process. Only flattened decoded
    pictures in neutral indexed order and the rate are supplied; not the
    expected actor/scene identities, scope data or renderer labels. Results
    must equal the exact signed independently reviewed scope downstream.
    """
    MA.active(REVIEW);script,enrollment=sequence_observer_entry(name)
    todo=[x for x in work if x['clock']['rate']==rate];need(todo and [x['clock']['n'] for x in todo]==list(range(len(todo))),'incomplete sequence observer clock')
    import cv2
    total=0
    with tempfile.TemporaryDirectory(prefix='optical-sequence-') as tmp:
        folder=Path(tmp);images=folder/'frames';images.mkdir()
        for j,w in enumerate(todo):
            MA.active(REVIEW);e=w['execution_frame'];path=base/e['path']
            raw,im=RW.read_png(path,e['width'],e['height']);need(P.sha(raw)==e['image_sha256'] and RW.sha(im.tobytes())==e['decoded_bgr_sha256'],'sequence source changed')
            total+=len(raw);need(total<=MAX_SEQUENCE_BYTES,'sequence observer source byte cap')
            need(cv2.imwrite(str(images/f'{j:06d}.png'),im),'neutral independent sequence input image write failed')
        # Code-owned enrollment, no project-provided executable/arguments.
        MA.active(REVIEW)
        answer,pid=observer_process([sys.executable,'-I',str(script),'frames',rate,'observed.json'],folder)
        need(sequence_observer_entry(name)==(script,enrollment),'independent sequence observer changed')
        PC.keys(answer,'observations','independent sequence result')
        want={k:v for k,v in expected.items() if str(v['scope']['rate'])==rate}
        observed=answer['observations'];need(isinstance(observed,list) and [x.get('id') for x in observed]==sorted(want),'independent sequence observer omitted/foreign units')
        scoped=[]
        for z in observed:
            PC.keys(z,'id verdict evidence_sha256','raw independent sequence observation')
            scoped.append(dict(z,scope_sha256=B.digest(want[z['id']])))
        Q.observation_set(want,scoped)
        need(scoped==[x for x in actual if x['id'] in want],'actual independent sequence observer differs from signed review')
    return dict(rate=rate,capability=name,code_sha256=enrollment['code_sha256'],frames_sha256=B.digest([x['execution_frame'] for x in todo]),observations_sha256=B.digest(answer['observations']))

def prepare_review(m,root,project,ids,guards,o):
    live,c,rec=selected(m,root,project,ids,guards,o,REVIEW)
    qi,pi,si,source_i,exec_i,intent_i=ids;refs=[PC.pin(rec[i][1]) for i in ids[:5]]
    q,F=Q.D.verified_request(live,c,rec,qi);source=RPV.jd(rec,source_i);exe=RPV.jd(rec,exec_i);d=RPV.jd(rec,intent_i)
    rows,sem=Q.expected(q,F,RPV.jd(rec,pi),RPV.jd(rec,si));work,expected=review_shape(d,refs,rows,sem,source,exe)
    OP.signatures(live,d,facts)
    need(PC.selected(rec[source_i][1])[0]==qi and PC.selected(rec[exec_i][1])[:2]==[qi,source_i],'wrong execution/source direct ancestors')
    # Current exact source/execution independent gate proof already required by
    # PC.approved; source/observer gate not replaced by signed intent.
    for z in work:
        e=z['execution_frame'];f=rec[exec_i][0].parent/e['path'];need(f.resolve()==f and f.is_file() and not f.is_symlink() and f.stat().st_nlink==1,'unsafe reviewed optical frame')
        check_frame(live,z,f)
    for rate,name in sorted(d['sequence_capabilities'].items()):
        run_sequence(name,rate,work,expected,d['sequence_observations'],rec[exec_i][0].parent)
    auth(live,project,REVIEW,o);CW.snapshot_same(live,c,rec,ids,guards)
    return live,rec,dict(format=REVIEW+'-1',request=refs[0],source=refs[3],execution=refs[4],frame_observations=d['frame_observations'],sequence_observations=d['sequence_observations'],authority='INDEPENDENT_ACTUAL_PRODUCTION_OPTICAL_REVIEW_ONLY')

def admitted_descriptor(rate,refs,q,F,shots,source,execution,review,qualification,parts):
    """Exact typed flattened input to a future optical-only master. No
    rendered-2 or bloodshot-render-candidate alias; no sound or codec claims.
    """
    need(type(rate) is int and rate in (24,48,60) and [x['kind'] for x in refs]==ADMISSION_ROLES,'invalid optical mux admission roles/rate')
    qr,sr,src,ex,rev,qual,part_ref=refs
    need(qualification['format']==Q.RULES and qualification['authority']=='QUALIFIED_CURRENT_APPROVED_INPUT_TECHNICAL_SOURCE_ONLY' and qualification['release_authority'] is False and [qualification[k] for k in ('request','shots','source','execution','review')]==[qr,sr,src,ex,rev],'foreign qualification/execution/independent review')
    need(parts['format']=='production-optical-part-observation-1' and parts['authority']=='INDEPENDENT_ACTUAL_OPTICAL_PART_OBSERVATION_ONLY' and [parts[k] for k in ('request','source','execution','review')]==[qr,src,ex,rev],'foreign independently observed optical parts')
    need(source['request']==execution['request']==review['request']==qr and execution['source']==review['source']==src and review['execution']==ex and source['shots']==sr,'foreign actual production optical source')
    roster=RW.roster(q,F['movement']);all_count=sum(len(x) for x in roster.values())
    need(len(qualification['frames'])==len(source['frames'])==len(execution['frames'])==len(review['frame_observations'])==all_count,'incomplete approved optical full rate coverage')
    need(set(parts['rates'])==set(roster) and all(len(parts['rates'][r]['frames'])==len(frames) for r,frames in roster.items()),'incomplete optical part frame coverage')
    out=[];cursor=0
    for r,frames in sorted(roster.items(),key=lambda x:int(x[0])):
        for f in frames:
            c=dict(rate=r,**f);z=qualification['frames'][cursor];s=source['frames'][cursor];e=execution['frames'][cursor];v=review['frame_observations'][cursor];cursor+=1
            need(all(z[k]==val for k,val in c.items()) and s['clock']==e['clock']==v['clock']==c and z['source_frame_sha256']==B.digest(s) and z['execution_frame_sha256']==B.digest(e) and z['review_frame_sha256']==B.digest(v) and z['decoded_rgba_sha256']==e['decoded_rgba_sha256']==s['approved_frame_sha256'],'qualified source/render/review frame mismatch')
            need(e['path']==f'{r}/f{c["n"]}.png' and [e['width'],e['height']]==q['size'] and type(e['bytes']) is int and e['bytes']>0 and all(PC.hx(e[k]) for k in ('image_sha256','decoded_bgr_sha256','decoded_rgba_sha256')),'foreign or malformed qualified optical frame')
            part=parts['rates'][r]['frames'][f['n']];need(part['format']=='optical-parts-1' and (part['rate'],part['frame'],part['i'],part['shot'],part['image']['sha256'])==(r,f['n'],f['i'],f['shot'],e['image_sha256']),'foreign exact independently observed optical frame')
            if r==str(rate):out.append(dict(**c,path=e['path'],image_sha256=e['image_sha256'],decoded_bgr_sha256=e['decoded_bgr_sha256'],decoded_rgba_sha256=e['decoded_rgba_sha256'],bytes=e['bytes'],width=e['width'],height=e['height'],source_frame_sha256=z['source_frame_sha256'],review_frame_sha256=z['review_frame_sha256']))
    # Canonical shot clock independently from source, not output filename.
    from grey3d.motion3_clock import MotionClock
    C=MotionClock.from_motion(F['movement']);step=C.export_step(rate);native=[];at=0
    need(shots['format']=='shots-1','wrong approved shots')
    for sh in shots['shots']:
        a,b=sh['i'];need(type(a) is int and type(b) is int and a==at and a<b and a%step==b%step==0,'invalid native optical mux shot range')
        native.extend((i,sh['id']) for i in range(a,b,step));at=b
    need(at==C.terminal_i and [(x['i'],x['shot']) for x in out]==native and len(out)==len(C.full_export(rate)),'optical mux admission shot/frame continuity differs')
    pcm=C.duration*48000;need(pcm.denominator==1,'optical mux duration not exact PCM clock')
    return dict(format=ADMISSION+'-1',request=qr,shots=sr,source=src,execution=ex,review=rev,qualification=qual,parts=part_ref,rate=[rate,1],size=q['size'],frames=out,frames_n=len(out),seconds_exact=[C.duration.numerator,C.duration.denominator],samples_per_channel=pcm.numerator,sequence_scope_sha256=qualification['sequence_scope_sha256'],authority='APPROVED_OPTICAL_FLATTENED_INPUT_ONLY',release_authority=False)

def prepare_admission(m,root,project,ids,guards,o):
    live,c,rec=selected(m,root,project,ids,guards,o,ADMISSION);qi,si,src,ex,rev,qual,part=ids;refs=[PC.pin(rec[i][1]) for i in ids]
    q,F=Q.D.verified_request(live,c,rec,qi)
    facehand=face_hand_guard(live,rec,part,guards)
    if facehand:
        from finish import optical_face_hand as FH
        from narration import source_review as SR
        d0=RPV.jd(rec,facehand[0])
        need(d0['format']==FH.RULES and d0['inputs']['parts']==SR.pin(live,part) and d0['request']==refs[0] and d0['source']==refs[2] and d0['execution']==refs[3] and d0['review']==refs[4] and d0['rates']==[24,48,60] and d0['production_release'] is False,'foreign actual optical face-hand source/execution/part/rate coverage')
    mouth=mouth_guard(live,rec,part,guards)
    if mouth:
        from finish import optical_mouth as OM
        from narration import source_review as SR
        d0=RPV.jd(rec,mouth[0])
        need(d0['format']==OM.RULES and d0['inputs']['parts']==SR.pin(live,part) and d0['request']==refs[0] and d0['source']==refs[2] and d0['execution']==refs[3] and d0['review']==refs[4] and d0['rates']==[24,48,60] and d0['production_release'] is False,'foreign actual optical mouth source/execution/part/rate coverage')
    need(PC.selected(rec[ex][1])[:2]==[qi,src] and set((qi,src,ex))<=set(PC.selected(rec[rev][1])) and set((qi,si,src,ex,rev))<=set(PC.selected(rec[qual][1])) and set((qi,src,ex,rev))<=set(PC.selected(rec[part][1])),'qualification does not descend exact approved execution/review')
    d=admitted_descriptor(o['fps'],refs,q,F,*[RPV.jd(rec[i]) for i in (si,src,ex,rev,qual,part)])
    # Exact actual flattened input readback is separate from final decoder.
    total=0
    for row in d['frames']:
        f=rec[ex][0].parent/row['path'];need(f.resolve()==f and f.is_file() and not f.is_symlink() and f.stat().st_nlink==1,'unsafe optical mux input')
        b,im=RW.read_png(f,*d['size']);total+=len(b)
        need(total<=RW.MAX_OUTPUT and len(b)==row['bytes'] and P.sha(b)==row['image_sha256'] and RW.sha(im.tobytes())==row['decoded_bgr_sha256'] and OP.rgba_digest(im,ADMISSION)==row['decoded_rgba_sha256'],'actual qualified mux input differs')
    auth(live,project,ADMISSION,o);CW.snapshot_same(live,c,rec,ids,guards)
    return live,rec,d

def stage(m,root,project,ids,guards,output,o,*,mode,approved_media=False):
    need(approved_media is True,'no owner-authorized optical review or mux input read')
    need(mode in (REVIEW,ADMISSION),'unknown optical review mode')
    prepare=prepare_review if mode==REVIEW else prepare_admission
    live,rec,d=prepare(m,root,project,ids,guards,o)
    from motion import worker as MW
    from render import native_raster_worker as W
    raw=MW.canon(d)+b'\n';auth(live,project,mode,o);f=W.atomic_stage(live,output,o['path'],raw)
    _,again,z=prepare(live,root,project,ids,guards,o);need(again==rec and PC.same(z,d) and P.sha(f.read_bytes())==P.sha(raw),'optical review/admission changed before publish')
    return dict(format=RULES if mode==REVIEW else ADMISSION_RULES,mode=mode,output=o|{'sha256':P.sha(raw)},selected=[PC.pin(rec[i][1]) for i in ids],guards=[PC.pin(rec[i][1]) for i in guards],production_eligible=False,authority=d['authority'])

def gate(c,mode):
    a=c.m.d['artifacts'][c.id];rule='POR-REVIEW' if mode==REVIEW else 'POR-ADMIT'
    def finding(v,msg):
        return dict(rule=rule,verdict=v,entity=c.id,shot='all',frames=None,unit='candidate-execution',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='actual independently reviewed non-draft optical source/frames/sequence, no master/release claim',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker='render/optical_review.py',checker_version=RULES if mode==REVIEW else ADMISSION_RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        MA.active(mode);o=[v for s in c.project['stages'] for v in s.get('makes',[]) if v['id']==c.id];need(len(o)==1 and a.get('draft') is False,'wrong non-draft optical review/admission')
        m,rec,d=(prepare_review if mode==REVIEW else prepare_admission)(c.m,c.root,c.project,PC.selected(a),PC.guarded(a),o[0])
        f=Path(c.file).resolve();raw=P.safe_bytes(f,P.MAX_JSON);need(f==m.file(c.id).resolve() and P.sha(raw)==a['sha256'] and PC.same(P.json_bytes(raw),d),'review/admission differs from independent current replay')
        return [finding('PASS','exact independent complete source proof sha256='+a['sha256'])]
    except (PC.Hold,MA.Refused) as e:return [finding('NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [finding('FAIL',str(e)[:300])]
def review_gate(c):return gate(c,REVIEW)
def admission_gate(c):return gate(c,ADMISSION)
def intent_gate(c):
    a=c.m.d['artifacts'][c.id];v,msg='PASS','typed independent optical review intent only; actual observer not credited'
    try:
        from world import background_gate as G
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));need(rec[c.id][0]==Path(c.file).resolve() and a['kind']==INTENT and not a.get('draft'),'wrong review intent source')
        d=RPV.jd(rec,c.id);PC.keys(d,'format request plan shots source execution frame_observations sequence_observations frame_witnesses sequence_capabilities owner reviewer authority','review intent')
        need(d['format']==INTENT+'-1' and d['authority']=='INDEPENDENT_ACTUAL_PRODUCTION_OPTICAL_REVIEW_ONLY','wrong review intent structure')
    except (Exception,SystemExit) as e:v,msg='FAIL',str(e)[:300]
    return [dict(rule='POR-INTENT',verdict=v,entity=c.id,shot='all',frames=None,unit='candidate-execution',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='typed independent external review only',evidence=dict(kind='measured',checker='render/optical_review.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
REGISTRY=[dict(id=r,token=r,family='render',department='quality',purpose='independent current optical frame/sequence review and exact approved flattened mux input',applies_to=['studio','frame'],checker='render/optical_review.py:'+f,inputs=k,unit='candidate-execution',tolerance='exact actual independent current non-draft source, decoded frame and sequence scope',tolerance_source='approved native source/execution and actual enrolled independent observers',severity='blocking',controls=['optical_review:test_review_and_admission'],faults=['optical_review:test_bad_frame_or_lineage','optical_review:test_no_scope']) for r,f,k in [('POR-INTENT','intent_gate',[INTENT]),('POR-REVIEW','gate',[REVIEW,INTENT,Q.EXECUTION]),('POR-ADMIT','gate',[ADMISSION,Q.KIND,REVIEW,Q.EXECUTION])]]
