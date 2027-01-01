"""Separate approved optical master mux and registered final decode.

A qualified optical mux input is not a legacy BSW/rendered-2 artifact. Only
exact current approved optical admission, actual execution/independent visual
review and approved procedural or local original-source sound master may
feed this route. Future owner-authorized codec invocation only, no CLI.
"""
import os,time,tempfile,subprocess,signal,sys
from pathlib import Path
from fractions import Fraction
from finish import production_cels as PC,production_cel_worker as CW
from render import optical_qualification as Q,optical_review as OR,optical_production as OP,raster_provenance as RPV,worker as RW,proof_on_record as P
from studio import media_authority as MA
from world import background_plan as B
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT/'film') not in sys.path:sys.path.insert(0,str(ROOT/'film'))
import mux_worker as MX,final_on_record as FIN,local_sound_mux as LS
from finish import sound_master as SM
RULES='production-optical-master-1'
INTENT='production-optical-master-intent';MASTER='optical-master'
SOUND_KINDS={'sound-master',LS.KINDS['sound_master']}
need=PC.need
SEEN={}

def declaration(mode,o):
    need(mode in (INTENT,MASTER) and isinstance(o,dict) and set(o)=={'id','kind','path','fps'} and type(o['fps']) is int and o['fps'] in (24,48,60) and isinstance(o['id'],str) and o['id'] and o['kind']==(INTENT if mode==INTENT else 'film') and o['path']==(f'optical-master-intents/{o["fps"]}/intent.json' if mode==INTENT else f'optical-masters/{o["fps"]}/master.mov'),'exact separate optical master declaration')
def auth(m,project,mode,o):
    MA.active(mode);MA.require(m,project,mode,o);declaration(mode,o)

def typed_roles(kinds,mode):
    need(mode in (INTENT,MASTER) and len(kinds)==(2 if mode==INTENT else 3) and kinds[-2]==OR.ADMISSION and kinds[-1] in SOUND_KINDS and (mode==INTENT or kinds[0]==INTENT),'exact optical admission + approved sound master and optional signed optical intent required')

def pin_for(rec,i):
    return PC.pin(rec[i][1])
def by_ref(rec,r,kind):
    i=r['id'];need(i in rec and pin_for(rec,i)==r and rec[i][1]['kind']==kind,'foreign or stale optical input pin');return i
def sound_role(rec,r,kind):
    """Sound master uses exact legacy role name fields (fingerprint, not fp).
    This normalizes the existing sound descriptor only, never visual roles."""
    PC.keys(r,'id version fingerprint sha256','exact sound role')
    i=r['id'];need(i in rec and rec[i][1]['kind']==kind and all(r[k]==rec[i][1][v] for k,v in [('version','version'),('fingerprint','fp'),('sha256','sha256')]),'foreign/stale sound role')
    return i

def sound_scope(rec,mid,admission,motion_id,shots_id):
    """Reuse actual independent sound-master replay in live preflight;
    derive exact common source and PCM scope from existing typed sound files.
    No pretend legacy visual roles.
    """
    m=RPV.jd(rec,mid);local=rec[mid][1]['kind']==LS.KINDS['sound_master'];roles=m['roles']
    if local:
        need(m['format']==LS.FORMATS['sound_master'] and m['mode']==LS.MODE and m['authority']=='EXACT_APPROVED_LOCAL_SOURCE_PCM_MASTER_INTERNAL_ONLY','foreign local sound master')
        rid=sound_role(rec,roles['report'],LS.KINDS['sound_report']);mix=sound_role(rec,roles['mix'],LS.KINDS['mix'])
        report=RPV.jd(rec,rid);lin=report['source_lineage']['roles'];need(lin==m['source_lineage']['roles'] and set(lin)=={'motion','shots','sound_plan'},'wrong local original source lineage')
        need(sound_role(rec,lin['motion'],'motion')==motion_id and sound_role(rec,lin['shots'],'shot-plan')==shots_id,'local sound master other motion/shot')
        plan=sound_role(rec,lin['sound_plan'],'sound-plan')
        need(report['clock']==m['clock'] and report['evidence']==m['pcm'] and m['clock']==dict(sample_rate=48000,channels=2,samples_per_channel=admission['samples_per_channel'],rates=[24,48,60]),'local master clock/PCM differs')
    else:
        need(m['format']==SM.FORMAT and m['version']==SM.VERSION and m['authority']=='EXACT_EXISTING_SOUND_MASTER_INPUT_ONLY_NO_FILM_OR_RELEASE','foreign procedural sound master')
        need(sound_role(rec,roles['motion'],'motion')==motion_id and sound_role(rec,roles['shots'],'shot-plan')==shots_id,'procedural sound master other motion/shot')
        rid=sound_role(rec,roles['report'],'sound-worker-report');mix=sound_role(rec,roles['mix'],'sound-worker-pcm');plan=sound_role(rec,roles['sound_plan'],'sound-plan')
        report=RPV.jd(rec,rid);need(m['clock']==dict(sample_rate=48000,channels=2,samples_per_channel=admission['samples_per_channel'],rates=[24,48,60],seconds_exact=admission['seconds_exact']) and m['pcm']['pcm_sha256']['mix']==report['stems']['mix']['pcm_sha256'],'procedural master exact PCM differs')
    pl=RPV.jd(rec,plan);s=report['stems']['mix']
    need(pl['format']=='sound-plan-2' and pl['motion']['sha256']==rec[motion_id][1]['sha256'] and pl['seconds_exact']==admission['seconds_exact'] and pl['sample_rate']==48000 and s['sha256']==rec[mix][1]['sha256'] and PC.hx(s['pcm_sha256']),'approved sound plan/mix not same exact optical native clock')
    return dict(local=local,master=mid,report=rid,mix=mix,plan=plan,pcm_sha256=s['pcm_sha256'])

def make_intent(rate,admission_ref,master_ref,admission,request,execution,shots,motion,sound):
    need(type(rate) is int and rate in (24,48,60) and admission_ref['kind']==OR.ADMISSION and master_ref['kind'] in SOUND_KINDS,'wrong optical exact intent roles')
    need(admission['format']==OR.ADMISSION+'-1' and admission['authority']=='APPROVED_OPTICAL_FLATTENED_INPUT_ONLY' and admission['release_authority'] is False and admission['rate']==[rate,1] and admission['request']==request and admission['execution']==execution and admission['shots']==shots,'foreign exact optical admission')
    need(PC.hx(sound['pcm_sha256']) and all(PC.hx(x['sha256']) for x in (sound['report'],sound['plan'],sound['mix'])),'missing actual approved sound descriptor')
    return dict(format=INTENT+'-1',authority='EXACT_APPROVED_OPTICAL_MASTER_INPUT_ONLY',master_profile=MX.MASTER,admission=admission_ref,sound_master=master_ref,request=request,execution=execution,shots=shots,motion=motion,sound=sound,rate=admission['rate'],size=admission['size'],frames_n=admission['frames_n'],frames_sha256=B.digest(admission['frames']),seconds_exact=admission['seconds_exact'],samples_per_channel=admission['samples_per_channel'],release_authority=False)

def prepare(m,root,project,ids,guards,o,mode):
    auth(m,project,mode,o)
    hits=[s for s in project['stages'] if s.get('makes')==[o] and s.get('run')==['{py}','film/optical_master.py',mode] and not s.get('diagnostic')]
    need(len(hits)==1 and hits[0]['inputs']==list(ids),'exact optical master stage declaration differs')
    live,c,rec=CW.selected_tree(m,root,project,ids,guards);Q.no_drafts(rec)
    typed_roles([rec[i][1]['kind'] for i in ids],mode)
    need(all(rec[i][1]['kind']=='code' for i in guards),'optical master guards must be code only')
    PC.approved(c,live,[*ids,*guards]);aid,mid=ids[-2:];ad=RPV.jd(rec,aid)
    qi=by_ref(rec,ad['request'],'renderrequest');ei=by_ref(rec,ad['execution'],Q.EXECUTION);si=by_ref(rec,ad['shots'],'shot-plan')
    need(set((qi,si,ei))<=set(PC.selected(rec[aid][1])),'optical admission lacks exact native source selected roles')
    q,F=Q.D.verified_request(live,c,rec,qi);need(set(q['rates'])=={'24','48','60'},'optical master requires exact three native rates');mi=q['inputs']['movement']['id'];need(mi in rec and rec[mi][1]['kind']=='motion' and rec[mi][1]['sha256']==q['inputs']['movement']['sha256'],'foreign optical motion')
    ss=sound_scope(rec,mid,ad,mi,si)
    # Existing independent typed sound master checker replays actual source
    # original PCM, editorial and current signed listening; no bypass.
    from studio.policy import POLICY
    MX.live_master(live,POLICY,mid,ss['report'])
    need({mi,si,ss['plan'],ss['report'],ss['mix']}<=live._all_upstream(mid),'sound master lacks exact approved source ancestry')
    snd=dict(local=ss['local'],report=pin_for(rec,ss['report']),plan=pin_for(rec,ss['plan']),mix=pin_for(rec,ss['mix']),pcm_sha256=ss['pcm_sha256'])
    d=make_intent(o['fps'],pin_for(rec,aid),pin_for(rec,mid),ad,pin_for(rec,qi),pin_for(rec,ei),pin_for(rec,si),pin_for(rec,mi),snd)
    if mode==MASTER:
        need(PC.selected(rec[ids[0]][1])==[aid,mid] and PC.same(RPV.jd(rec,ids[0]),d),'signed optical master intent stale or foreign')
    # Recheck exact current flattened inputs and source PCM before any codec.
    clock,expect=FIN.clock_records(F['movement'],RPV.jd(rec,si),q,o['fps']);rows=ad['frames']
    need(ad['frames_n']==len(rows)==len(expect) and [(x['n'],x['i'],x['shot']) for x in rows]==expect and Fraction(*ad['seconds_exact'])==clock.duration,'foreign optical master native roster')
    total=0;base=rec[ei][0].parent;rate=str(o['fps'])
    need({x.name for x in (base/rate).iterdir()}=={f'f{x["n"]}.png' for x in rows},'foreign or missing optical source files')
    for x in rows:
        path=MX.safe_path(base,x['path']);b,im=RW.read_png(path,*ad['size']);total+=len(b)
        need(total<=RW.MAX_OUTPUT and P.sha(b)==x['image_sha256'] and len(b)==x['bytes'] and RW.sha(im.tobytes())==x['decoded_bgr_sha256'] and OP.rgba_digest(im,mode)==x['decoded_rgba_sha256'],'qualified optical frame changed')
    mix_path=rec[ss['mix']][0];wav,h=FIN.pcm_wav(mix_path)
    need(len(wav)==d['samples_per_channel'] and h==ss['pcm_sha256'] and P.sha(P.safe_bytes(mix_path,512*1024*1024))==rec[ss['mix']][1]['sha256'],'source PCM differs')
    auth(live,project,mode,o);CW.snapshot_same(live,c,rec,ids,guards)
    return live,rec,d,ad,q,F,RPV.jd(rec,si),ss,base,mix_path

def stage_intent(m,root,project,ids,guards,output,o,*,approved_media=False):
    need(approved_media is True,'no exact approved optical master source read')
    live,rec,d,*_=prepare(m,root,project,ids,guards,o,INTENT)
    from motion import worker as MW
    from render import native_raster_worker as W
    raw=MW.canon(d)+b'\n';auth(live,project,INTENT,o);f=W.atomic_stage(live,output,o['path'],raw)
    _,again,z,*_=prepare(live,root,project,ids,guards,o,INTENT);need(again==rec and PC.same(z,d) and P.sha(f.read_bytes())==P.sha(raw),'optical master intent changed')
    return dict(format=RULES,mode=INTENT,output=o|{'sha256':P.sha(raw)},selected=[pin_for(rec,i) for i in ids],guards=[pin_for(rec,i) for i in guards],production_eligible=False,authority='EXACT_APPROVED_OPTICAL_MASTER_INPUT_ONLY')

def command(d,frames_dir,mix_path,out,exe):
    """Pure fixed argv, identical encoder profile to existing lossless master."""
    need(d['format']==INTENT+'-1' and d['master_profile']==MX.MASTER and d['authority']=='EXACT_APPROVED_OPTICAL_MASTER_INPUT_ONLY' and d['release_authority'] is False and d['rate'] in ([24,1],[48,1],[60,1]),'foreign optical master command scope')
    need(Path(out).suffix.lower()=='.mov','exact MOV destination')
    return [str(exe),'-nostdin','-v','error','-n','-framerate',str(d['rate'][0]),'-start_number','0','-i',str(Path(frames_dir)/'f%d.png'),'-i',str(mix_path),'-map','0:v:0','-map','1:a:0','-map_metadata','-1','-map_chapters','-1','-c:v','libx264rgb','-crf','0','-preset','medium','-pix_fmt','rgb24','-fps_mode','passthrough','-video_track_timescale','24000','-c:a','pcm_s16le','-f','mov',str(out)]

def tools_current(mode,tools=None):
    MA.active(mode);signed=MA.isolated_child_scope(mode)['tools']
    need(signed is not None and (tools is None or signed==tools),'exact signed FFmpeg/probe tools missing')
    from film import mux_coordinator as MC
    return MC.tool_pins(signed)

def check_output(prepared,path,registered=False,artifact=('film','','','')):
    live,rec,d,ad,q,F,shots,ss,base,mix=prepared
    report=RPV.jd(rec,ss['report']);plan=RPV.jd(rec,ss['plan'])
    return FIN.check_optical(path,d['rate'][0],F['movement'],shots,q,ad,plan,report,mix,execution_base=base,artifact=artifact,registered=registered,local_voice_proof=LS.protected_voice(live,report) if ss['local'] else None)

def decode_child(prepared,path,o,timeout,*,registered=False,artifact=('film','','','')):
    """Actual independent child decoder with exact signed stage scope and
    bounded process group. The child reopens current source records, derives
    the optical input without a legacy visual record, and runs only decode.
    """
    MA.active(MASTER);need(timeout>0,'optical decode deadline exhausted')
    live,rec,d,*_=prepared
    scope=MA.isolated_child_scope(MASTER)
    payload=dict(scope=scope,manifest=str(Path(live.path).resolve()),movie=str(Path(path).resolve()),identity=MX._file_identity(path),input_sha256=B.digest(d),registered=registered,artifact=list(artifact))
    with tempfile.TemporaryDirectory(prefix='.optical-decode-') as tmp:
        tmp=Path(tmp);sp=tmp/'scope.json';sp.write_bytes(MX.enc(payload));sp.chmod(0o400)
        env=dict(PATH=os.pathsep.join(dict.fromkeys([str(Path(scope['tools'][k]['path']).parent) for k in ('ffmpeg','ffprobe')]+['/usr/bin','/bin'])),HOME=str(tmp),TMPDIR=str(tmp),LANG='C',LC_ALL='C')
        stdout=tmp/'result.json';stderr=tmp/'stderr';start=time.monotonic()
        with stdout.open('xb') as so,stderr.open('xb') as se:
            p=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'verify-existing',str(sp)],cwd=tmp,env=env,stdin=subprocess.DEVNULL,stdout=so,stderr=se,start_new_session=True)
            try:
                while p.poll() is None:
                    if time.monotonic()-start>timeout or stdout.stat().st_size>P.MAX_JSON or stderr.stat().st_size>8*1024*1024:raise PC.Invalid('optical independent decoder timeout/output cap')
                    time.sleep(.05)
            finally:
                if p.poll() is None:
                    try:os.killpg(p.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    p.wait(timeout=5)
        need(p.returncode==0,'actual independent optical decoder failed')
        z=P.json_bytes(P.safe_bytes(stdout,P.MAX_JSON));PC.keys(z,'format input_sha256 findings','independent optical decoder result')
        need(z['format']==RULES+'-decode' and z['input_sha256']==payload['input_sha256'],'foreign independent optical decoder receipt')
        MA.active(MASTER);need(MX._file_identity(path)==payload['identity'],'output changed over independent decode');return z['findings']

def decode_entry(payload):
    """Internal decode-only child; a file or CLI arg alone is not permission.
    No current in-process machine witness is claimed here; the parent and
    ordinary final gate independently check all live machine approvals.
    """
    import base64
    from manifest import Manifest
    from studio import signer as SG,run as RUN,policy
    from render import request as RQ
    scope=payload['scope'];raw=base64.b64decode(scope['project_raw_base64'],validate=True);project=P.json_bytes(raw)
    m=Manifest(payload['manifest'],project=project['name'],trust=SG.PINNED)
    stage=[s for s in project['stages'] if s['id']==scope['stage_id']];need(len(stage)==1 and SG.digest(stage[0])==scope['stage_sha256'] and RUN.coordinator_mode(stage[0])==MASTER,'foreign signed optical decoder stage')
    st=stage[0];o=st['makes'][0]
    with MA.scope(scope['document'],raw,scope['tools'],RUN.coordinator_mode,RUN.MEDIA_MODES):
        with MA.stage_scope(m,project,MASTER,o):
            auth(m,project,MASTER,o);pins=tools_current(MASTER,scope['tools'])
            ids=st['inputs'];guards=st.get('guard_inputs',[])
            # Static runner code guards are not named in stage inputs; actual
            # parent verifies complete closure. Child source ancestry must be
            # current, non-draft and independently approved on record.
            live,c,rec=CW.selected_tree(m,ROOT,project,ids,guards);Q.no_drafts(rec);need(not live.problems(ids+guards,policy.POLICY),'child optical source approval no longer current')
            typed_roles([rec[i][1]['kind'] for i in ids],MASTER)
            aid,mid=ids[-2:];ad=RPV.jd(rec,aid);qi=by_ref(rec,ad['request'],'renderrequest');ei=by_ref(rec,ad['execution'],Q.EXECUTION);si=by_ref(rec,ad['shots'],'shot-plan')
            q=RPV.jd(rec,qi);need(set(q['rates'])=={'24','48','60'},'child optical master requires three native rates');need(not RQ.permitted(live,policy.POLICY,qi),'child exact native request/source approval missing');F=RQ.files(live,q);mi=q['inputs']['movement']['id']
            ss=sound_scope(rec,mid,ad,mi,si);snd=dict(local=ss['local'],report=pin_for(rec,ss['report']),plan=pin_for(rec,ss['plan']),mix=pin_for(rec,ss['mix']),pcm_sha256=ss['pcm_sha256'])
            d=make_intent(o['fps'],pin_for(rec,aid),pin_for(rec,mid),ad,pin_for(rec,qi),pin_for(rec,ei),pin_for(rec,si),pin_for(rec,mi),snd)
            need(PC.selected(rec[ids[0]][1])==[aid,mid] and PC.same(RPV.jd(rec,ids[0]),d) and B.digest(d)==payload['input_sha256'],'child optical master intent/source differs')
            p=Path(payload['movie']);need(p.resolve()==p and p.is_file() and not p.is_symlink() and MX._file_identity(p)==payload['identity'],'child actual optical output changed')
            if payload['registered']:
                a=live.d['artifacts'][o['id']];need(a['kind']=='film' and not a.get('draft') and p==live.file(o['id']).resolve() and a['sha256']==payload['identity']['sha256'] and payload['artifact']==[o['id'],a['sha256'],a['version'],a['fp']],'foreign registered optical film')
            else:
                need((live.root/'.staging').resolve() in p.parents and p.name=='master.mov' and p.parent.name.startswith('.optical-master-'),'unregistered optical output outside exact staging')
            prepared=(live,rec,d,ad,q,F,RPV.jd(rec,si),ss,rec[ei][0].parent,rec[ss['mix']][0])
            findings=check_output(prepared,p,registered=payload['registered'],artifact=tuple(payload['artifact']))
            auth(live,project,MASTER,o);_,_,again=CW.selected_tree(live,ROOT,project,ids,guards);need(again==rec and MX._file_identity(p)==payload['identity'] and tools_current(MASTER)==pins,'child optical source/output/tool changed')
            return dict(format=RULES+'-decode',input_sha256=B.digest(d),findings=findings)

def stage_master(m,root,project,ids,guards,output,o,*,approved_media=False,tools=None,timeout=1800):
    need(approved_media is True,'actual optical master not owner-authorized')
    auth(m,project,MASTER,o);need(type(timeout) is int and 0<timeout<=1800,'bounded optical master deadline')
    initial=prepare(m,root,project,ids,guards,o,MASTER);live,rec,d,ad,q,F,shots,ss,base,mix=initial
    pins=tools_current(MASTER,tools);folder=CW.attempt_folder(m,output);dest=folder/o['path'];need(dest.resolve()==dest and not dest.exists(),'fresh optical MOV destination')
    start=time.monotonic()
    def recheck():
        now=prepare(live,root,project,ids,guards,o,MASTER)
        need(now[1]==rec and PC.same(now[2],d) and tools_current(MASTER,tools)==pins,'source/approval/tool changed during optical master')
        return now
    with tempfile.TemporaryDirectory(prefix='.optical-master-',dir=folder) as tmp:
        tmp=Path(tmp);movie=tmp/'master.mov';argv=command(d,base/str(o['fps']),mix,movie,pins['ffmpeg']['path'])
        recheck();auth(live,project,MASTER,o);left=timeout-(time.monotonic()-start);need(left>0,'optical master deadline')
        env=dict(PATH=os.pathsep.join(dict.fromkeys([str(Path(pins[k]['path']).parent) for k in ('ffmpeg','ffprobe')]+['/usr/bin','/bin'])),HOME=str(tmp),TMPDIR=str(tmp),LANG='C',LC_ALL='C')
        with (tmp/'stdout').open('xb') as so,(tmp/'stderr').open('xb') as se:
            p=subprocess.Popen(argv,cwd=tmp,env=env,stdin=subprocess.DEVNULL,stdout=so,stderr=se,start_new_session=True)
            try:
                while p.poll() is None:
                    if time.monotonic()-start>timeout or (tmp/'stdout').stat().st_size>8*1024*1024 or (tmp/'stderr').stat().st_size>8*1024*1024 or (movie.is_file() and movie.stat().st_size>16*1024**3):raise PC.Invalid('optical mux timeout/output cap')
                    time.sleep(.05)
            finally:
                if p.poll() is None:
                    try:os.killpg(p.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    p.wait(timeout=5)
        need(p.returncode==0,'FFmpeg optical master failed')
        before=MX._file_identity(movie);now=recheck()
        # Independent decoder uses exact same admitted source, not encoder
        # claims or a legacy rendered-2 descriptor.
        findings=decode_child(now,movie,o,timeout-(time.monotonic()-start));MX._actual_ok(findings)
        need(MX._file_identity(movie)==before and time.monotonic()-start<=timeout,'optical output changed/elapsed deadline')
        now=recheck();auth(live,project,MASTER,o)
        dest.parent.mkdir(parents=True,exist_ok=False);need(not dest.exists() and dest.resolve()==dest,'optical output destination changed')
        MX._publish(movie,dest);movie.unlink()
    receipt=dict(format=RULES,authority='OPTICAL_MASTER_ACTUAL_DECODE_NOT_PLAYBACK_OR_RELEASE',intent=pin_for(rec,ids[0]),admission=pin_for(rec,ids[1]),sound_master=pin_for(rec,ids[2]),tools=pins,command_sha256=B.digest(argv),input_sha256=B.digest(d),output=before,decode_findings=[dict(rule=x['rule'],verdict=x['verdict'],observed=x['observed']) for x in findings],release_authority=False)
    SEEN[(str(Path(m.path).resolve()),before['sha256'])]=B.digest(receipt)
    return dict(format=RULES,mode=MASTER,output=o|before,execution_receipt=receipt,selected=[pin_for(rec,i) for i in ids],guards=[pin_for(rec,i) for i in guards],production_eligible=False,authority=receipt['authority'])

def stage(m,root,project,ids,guards,output,o,*,mode,approved_media=False,tools=None,timeout=1800):
    if mode==INTENT:return stage_intent(m,root,project,ids,guards,output,o,approved_media=approved_media)
    need(mode==MASTER,'unknown optical master mode');return stage_master(m,root,project,ids,guards,output,o,approved_media=approved_media,tools=tools,timeout=timeout)

def intent_gate(c):
    a=c.m.d['artifacts'][c.id];v,msg='PASS','exact qualified optical master input and independently approved sound master'
    try:
        MA.active(INTENT);oo=[o for s in c.project['stages'] for o in s.get('makes',[]) if o['id']==c.id];need(len(oo)==1 and not a.get('draft'),'wrong approved optical intent')
        m,rec,d,*_=prepare(c.m,c.root,c.project,PC.selected(a),PC.guarded(a),oo[0],INTENT);f=Path(c.file).resolve();r=P.safe_bytes(f,P.MAX_JSON)
        need(f==m.file(c.id).resolve() and P.sha(r)==a['sha256'] and PC.same(P.json_bytes(r),d),'optical intent differs from independent source rederivation')
    except (PC.Hold,MA.Refused) as e:v,msg='NEEDS REVIEW',str(e)
    except (Exception,SystemExit) as e:v,msg='FAIL',str(e)[:300]
    return [dict(rule='OMUX-01',verdict=v,entity=c.id,shot='all',frames=None,unit='candidate-execution',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='exact qualified optical visual and independent approved sound master',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker='film/optical_master.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]

def final_gate(c):
    """Existing final-decoded rule and semantic consumers, distinct actual
    optical source. No global film approval follows technical byte equality."""
    a=c.m.d['artifacts'][c.id];me=(c.id,a['sha256'],a['version'],a['fp'])
    def f(rule,v,msg,units=(),kind='measured'):
        return FIN.R.finding(rule,v,msg,'exact approved optical source/actual decoded film',entity='film',units=units,unit='source policy',kind=kind,artifact=me,checker=FIN.CHECKER,source='current optical master source and independent decoder')
    try:
        MA.active(MASTER);oo=[o for s in c.project['stages'] for o in s.get('makes',[]) if o['id']==c.id];need(len(oo)==1 and a['kind']=='film' and not a.get('draft'),'wrong optical film registration')
        prepared=prepare(c.m,c.root,c.project,PC.selected(a),PC.guarded(a),oo[0],MASTER);m,rec,d,*_=prepared;pins=tools_current(MASTER)
        p=Path(c.file).resolve();need(p==m.file(c.id).resolve() and MX._file_identity(p)['sha256']==a['sha256'],'wrong actual optical master file')
        from studio import lineage as LIN
        stage=next(s for s in c.project['stages'] if s.get('makes')==oo);status,why=LIN.broken(m,c.id,stage);need(not status,'actual optical master lineage unavailable: '+why)
        recfile=m.root.joinpath(*Path(a['path']).parts[:3])/LIN.RECEIPT;proof=P.json_bytes(P.safe_bytes(recfile,P.MAX_JSON))['worker_proof']['execution_receipt']
        need(proof['intent']==pin_for(rec,PC.selected(a)[0]) and proof['output']==MX._file_identity(p) and proof['input_sha256']==B.digest(d) and proof['tools']==pins and PC.hx(proof['command_sha256']),'wrong isolated optical master execution receipt')
        # Actual current decode replays even across process; no detached
        # execution receipt can stand in for it.
        F=decode_child(prepared,p,oo[0],1800,registered=True,artifact=me)
        CW.snapshot_same(m,c,rec,PC.selected(a),PC.guarded(a));tools_current(MASTER)
        F.append(f('FIN-06','PASS','exact current optical source and independent approved sound ancestry',[i for i in rec]))
        return FIN.R.stamp_all(F,me)
    except (PC.Hold,MA.Refused) as e:return FIN.R.stamp_all([f('FIN-06','NEEDS REVIEW',str(e),kind='declared')],me)
    except (Exception,SystemExit) as e:return FIN.R.stamp_all([f('FIN-00','FAIL',str(e)[:300])],me)
REGISTRY=[dict(id='OMUX-01',family='render',department='finishing',purpose='distinct approved optical admission and exact approved sound master input',applies_to=['studio','frame'],checker='film/optical_master.py:intent_gate',inputs=[INTENT,OR.ADMISSION,'sound-master',LS.KINDS['sound_master']],unit='candidate-execution',tolerance='exact native clock/source/PCM and independent approved roles',tolerance_source='current registered optical and sound masters',severity='blocking',controls=['optical_master:test_intent_and_command'],faults=['optical_master:test_foreign_roles','optical_master:test_no_scope'])]

if __name__=='__main__':
    if len(sys.argv)!=3 or sys.argv[1]!='verify-existing':raise SystemExit('trusted optical decoder child only; no standalone encode')
    print(MX.enc(decode_entry(P.json_bytes(P.safe_bytes(Path(sys.argv[2]).resolve(),P.MAX_JSON)))).decode())
