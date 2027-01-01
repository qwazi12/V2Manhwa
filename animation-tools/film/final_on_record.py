"""Independent final container QA, not a rendering or signing service.

A source PNG's exact bytes, native tick and shot must agree in the registered
render candidate, independent rendered-2 record and render request. The delivered
movie is decoded in display order; an encoded frame count is not visual evidence.
Audio is decoded against registered source PCM, without re-aligning away lateness.
Full-pixel semantic review remains separate. Internal MOV master is lossless; a later lossy distribution codec requires its own policy and tests.
"""
import hashlib,json,os,sys,subprocess,tempfile,wave
from fractions import Fraction
from pathlib import Path
import numpy as np
import cv2

ROOT=Path(__file__).resolve().parents[1]
for p in (ROOT,ROOT/'gates'):
    if str(p) not in sys.path:sys.path.insert(0,str(p))
import rendered as R
import timeline as TL
from grey3d.motion3_clock import MotionClock
RULES=VERSION='final-decoded-4'
CHECKER=('film/final_on_record.py',RULES)
# Internal master is byte-identical RGB and PCM after decode.
AUDIO_SR=48000;AUDIO_BLOCK=960
MAX_W=3840;MAX_H=2160;MAX_FRAMES=172800

class Bad(ValueError):pass
def need(ok,why):
    if not ok:raise Bad(why)
def digest(b):return hashlib.sha256(b).hexdigest()
def strict_json(raw):
    def pairs(items):
        d={}
        for k,v in items:
            need(k not in d,'duplicate JSON key '+k);d[k]=v
        return d
    def invalid(s):raise Bad('nonfinite JSON')
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid)
def raw(path):return R.steady(path)
def safe(base,rel):
    b=Path(base).resolve();p=Path(rel);need(not p.is_absolute() and p.parts and '..' not in p.parts,'unsafe source path')
    q=b
    for k in p.parts:
        q=q/k;need(not q.is_symlink(),'source path traverses symlink')
    need(q.is_file() and b in q.resolve().parents,'missing source file')
    return q
def read_png(base,ref,w,h):
    p=safe(base,ref['path']);b=raw(p)
    need(digest(b)==ref.get('sha256'),'source PNG hash mismatch: '+p.name)
    need(b[:8]==b'\x89PNG\r\n\x1a\n' and b[12:16]==b'IHDR' and int.from_bytes(b[16:20],'big')==w and int.from_bytes(b[20:24],'big')==h,'wrong source PNG dimensions')
    a=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_UNCHANGED)
    need(a is not None and a.dtype==np.uint8 and a.shape==(h,w,3),'source PNG must decode as opaque 8-bit RGB')
    return a
def probe(p):
    q=subprocess.run(['ffprobe','-v','error','-show_streams','-of','json',str(p)],capture_output=True,check=True)
    d=strict_json(q.stdout);return d['streams']
def parse_rate(x):
    need(isinstance(x,list) and len(x)==2 and all(type(v) is int for v in x) and x[0] in (24,48,60) and x[1]==1,'explicit exact play rate required')
    return x[0]
def clock_records(motion,shots,request,rate):
    clock=MotionClock.from_motion(motion);ids=list(clock.full_export(rate));need(len(ids)<=MAX_FRAMES,'film frame budget exceeds checker')
    need(shots['format']=='shots-1','wrong shot plan format')
    n=0;expected=[]
    for q in shots['shots']:
        a,b=q['i'];need(type(a) is int and type(b) is int and a==n and a<b<=clock.terminal_i,'shot timeline gap/overlap')
        need(a%clock.export_step(rate)==b%clock.export_step(rate)==0,'shot cut off native export grid')
        n=b;expected.extend((i,q['id']) for i in range(a,b,clock.export_step(rate)))
    need(n==clock.terminal_i and [i for i,_ in expected]==ids,'shot timeline does not span motion')
    rr=request['rates'][str(rate)];need(parse_rate(rr['fps'])==rate and rr['frames_n']==len(ids),'render request wrong rate/count')
    W=[(k,i,q) for k,(i,q) in enumerate(expected)]
    need([(a['n'],a['i'],a['shot']) for a in rr['frames']]==W and all(type(x['n']) is int and type(x['i']) is int for x in rr['frames']),'render request differs from native motion and shot cuts')
    return clock,W
def movie_images(movie,w,h,n):
    """One image at a time, no multi-GB rawvideo stdout capture."""
    cmd=['ffmpeg','-v','error','-nostdin','-threads','1','-noautorotate','-i',str(movie),'-map','0:v:0','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','bgr24','-threads','1','-']
    with tempfile.TemporaryFile() as err:
        p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=err)
        try:
            for k in range(n):
                f=p.stdout.read(w*h*3);need(len(f)==w*h*3,f'video ends or decoder truncates frame {k}')
                yield np.frombuffer(f,np.uint8).reshape(h,w,3)
            need(not p.stdout.read(1),'video has extra decoded frame bytes')
            need(p.wait(timeout=30)==0,'video decoder reports error')
        finally:
            if p.poll() is None:p.kill()
            p.wait();p.stdout.close()
def pixel_identity(a,b):
    need(a.dtype==b.dtype==np.uint8 and a.shape==b.shape,'decoded picture shape/depth differs')
    return bool(np.array_equal(a,b))
def pcm_wav(path):
    with wave.open(str(path),'rb') as f:
        need(f.getnchannels()==2 and f.getframerate()==AUDIO_SR and f.getsampwidth()==2 and f.getcomptype()=='NONE','registered mix must be stereo PCM16 48 kHz WAV')
        b=f.readframes(f.getnframes());need(len(b)==f.getnframes()*4,'truncated PCM source')
    return np.frombuffer(b,'<i2').reshape(-1,2),digest(b)
def audio_ticks(movie,ns):
    q=subprocess.run(['ffprobe','-v','error','-select_streams','a','-show_streams','-show_frames','-show_entries','stream=time_base:frame=pts,best_effort_timestamp,nb_samples','-of','json',str(movie)],capture_output=True,check=True)
    d=strict_json(q.stdout);need(len(d['streams'])==1,'expected one audio timestamp stream');b=Fraction(d['streams'][0]['time_base']);n=0
    for row in d['frames']:
        t=row.get('pts');k=row.get('nb_samples')
        need(type(t) is int and t==row.get('best_effort_timestamp') and type(k) is int and k>0,'missing exact audio pts/sample length')
        need(t*b==Fraction(n,AUDIO_SR),f'audio PTS discontinuity at sample {n}')
        n+=k
    need(n==ns,'actual decoded audio timeline differs from registered sample count')
    return n
def pcm_identity(src,x,ns):
    """Decoded PCM little-endian s16le compared at exact native sample index."""
    need(src.dtype==x.dtype==np.dtype('<i2') and src.shape==x.shape==(ns,2),'exact stereo PCM shape/sample count differs')
    clip=np.abs(x.astype(np.int32))>=32767
    need(not np.any(clip[:-2]&clip[1:-1]&clip[2:]),'clipped delivered audio')
    if not np.array_equal(src,x):
        j=int(np.flatnonzero(np.any(src!=x,axis=1))[0]);raise Bad(f'PCM differs at sample {j}')
    return ns,len(range(0,ns,AUDIO_BLOCK))
def audio_compare(src,movie,ns,codec,*,local_voice_proof=None):
    need(codec=='pcm_s16le','internal master must use PCM s16le')
    q=subprocess.run(['ffmpeg','-v','error','-nostdin','-threads','1','-i',str(movie),'-map','0:a:0','-f','s16le','-threads','1','-'],capture_output=True,check=True)
    need(len(q.stdout)%4==0,'malformed decoded audio stream')
    x=np.frombuffer(q.stdout,'<i2').reshape(-1,2);need(len(x)==audio_ticks(movie,ns),'decoded audio bytes differ from audio ticks')
    result=pcm_identity(src,x,ns)
    if local_voice_proof is not None:
        import local_sound_mux as LS
        LS.verify_protected(x,local_voice_proof,ns)
    return result

def check(movie,rate,motion,shots,request,candidate,observed,sound_plan,sound_report,mix_path,*,candidate_base,observed_base,artifact=('film','','',''),registered=False,local_voice_proof=None):
    F=[];done=[]
    def f(rule,v,why,units=(),required=None,kind='measured',unit='file',**more):
        F.append(R.finding(rule,v,why,'actual decoded film against exact current registered sources',entity='film',units=units,required=required,unit=unit,kind=kind,source='independent ffmpeg decoded media; source PNG and source PCM',artifact=artifact,checker=CHECKER,at=str(rate),**more))
    try:
        need(type(rate) is int and rate in (24,48,60),'explicit fixed playrate required')
        need(request['format']=='render-1' and candidate['format']=='bloodshot-render-candidate-1' and observed['format']=='rendered-2','wrong request, render candidate or independent rendered source')
        clock,expected=clock_records(motion,shots,request,rate);N=len(expected);w,h=request['size']
        need(type(w) is int and type(h) is int and 16<=w<=MAX_W and 16<=h<=MAX_H and candidate['size']==[w,h],'bad source canvas')
        c=candidate['rates'][str(rate)];o=observed['rates'][str(rate)]['frames']
        need(len(c)==len(o)==N,'source raster coverage missing or extra')
        need([(x['n'],x['i'],x['shot']) for x in c]==expected and all(type(x['n']) is int and type(x['i']) is int for x in c),'render candidate differs from exact native ticks or cuts')
        need(all(Fraction(*x['time'])==clock.time(x['i']) and all(type(v) is int for v in x['time']) for x in c),'candidate rational time differs from native clock')
        need([(x['frame'],x['i'],x['shot']) for x in o]==expected and all(type(x['frame']) is int and type(x['i']) is int for x in o),'independent observed source differs from exact native ticks or cuts')
        need(all(x.get('format')=='parts-2' and parse_rate(x['fps'])==rate for x in o),'wrong observed source rate')
        f('FIN-01','PASS' if registered else 'NEEDS REVIEW',f'{N} source frames, native shot and clock complete; '+('current manifest parent records verified' if registered else 'standalone diagnostic, no registered approval claimed'),range(N),kind='measured' if registered else 'declared',unit='frames')
        before=TL.file_sha(movie);streams=probe(movie);v=[s for s in streams if s['codec_type']=='video'];a=[s for s in streams if s['codec_type']=='audio']
        need(len(v)==len(a)==1 and len(streams)==2,'exactly one video and one audio stream required')
        v,a=v[0],a[0]
        need((v['width'],v['height'])==(w,h) and not v.get('disposition',{}).get('attached_pic'),'movie dimensions or attached picture')
        need(v.get('sample_aspect_ratio') in (None,'N/A','1:1') and v.get('field_order') in (None,'unknown','progressive'),'unexpected display aspect/interlace')
        need(not v.get('tags',{}).get('rotate') and not any('Display Matrix' in str(x.get('side_data_type','')) or 'rotation' in x for x in v.get('side_data_list',[])),'unexpected movie display rotation/matrix')
        need(Path(movie).suffix.lower()=='.mov' and v.get('codec_name')=='h264' and v.get('pix_fmt') in ('gbrp','rgb24','bgr24'),'internal master must use exact RGB H.264 MOV; lossy delivery not authorized')
        ticks,base=TL.decoded_clock(movie);z=TL.check_decoded_ticks(ticks,base,N,rate)
        need(all(q['verdict']=='PASS' for q in z),'actual movie PTS/count mismatch: '+str(z[0]['observed']))
        f('FIN-02','PASS',f'{N} decoded presentation timestamps on exact {rate} fps grid',range(N),unit='frames')
        bad=[]
        for k,im in enumerate(movie_images(movie,w,h,N)):
            x,y=c[k],o[k];ref=y['image'];need(ref['sha256']==x['image_sha256'] and (ref['width'],ref['height'])==(w,h) and (x['width'],x['height'])==(w,h),'candidate and independently observed PNG identity disagree')
            g=read_png(observed_base,ref,w,h);p=read_png(candidate_base,dict(path=x['path'],sha256=x['image_sha256']),w,h)
            need(np.array_equal(g,p) and digest(p.tobytes())==x['decoded_bgr_sha256'],'candidate decoded raster identity differs')
            if not pixel_identity(im,g):bad.append(k)
            else:done.append(k)
        need(len(done)+len(bad)==N,'decoder did not provide all source frames')
        f('FIN-03','FAIL' if bad else 'PASS',f'{len(bad)} wrong frames; first failures {bad[:12]}; exact BGR byte identity enforced',done,range(N),unit='frames',fault_samples=bad[:32])
        import local_sound_mux as LS
        islocal=sound_report.get('format')==LS.FORMATS['sound_report']
        need(sound_plan['format']=='sound-plan-2' and (islocal or sound_report['format']=='sound-worker-report-1'),'wrong sound plan or actual worker report')
        need((local_voice_proof is not None)==islocal,'local final decoder requires independent exact original source voice proof; no mixed mode')
        ns=int(clock.duration*AUDIO_SR);need(clock.duration*AUDIO_SR==ns,'noninteger audio horizon')
        need(sound_plan.get('sample_rate')==AUDIO_SR and Fraction(*sound_plan['seconds_exact'])==clock.duration,'sound plan and motion duration differ')
        need((sound_report['clock']['samples_per_channel'] if islocal else sound_report['samples_per_channel'])==ns,'sound worker sample count differs')
        wav,pcm=pcm_wav(mix_path);need(len(wav)==ns,'exact source mix duration differs')
        mr=sound_report['stems']['mix'];need(digest(raw(mix_path))==mr['sha256'] and pcm==mr['pcm_sha256'],'source mix bytes or PCM identity differs')
        need(a['codec_name']=='pcm_s16le' and int(a['sample_rate'])==AUDIO_SR and a['channels']==2,'unsupported output sound codec/rate/channels')
        actual,blocks=audio_compare(wav,movie,ns,a['codec_name'],**({'local_voice_proof':local_voice_proof} if islocal else {}))
        f('FIN-04','PASS',f'{actual} decoded audio samples/channel, {blocks} exact-time 20 ms stereo comparisons; byte-identical PCM, no clipping or extra samples'+('; protected original local narrator independently exact' if islocal else ''),range(blocks),unit='audio blocks')
        need(TL.file_sha(movie)==before,'movie changed during independent decode')
        ready=registered and not bad
        f('FIN-05','NEEDS REVIEW','complete measured media for independent scoped full playback; no automatic artistic or owner approval' if ready else 'technical decode alone is not artistic approval; missing complete registered source/actual frame coverage prevents proxy review',range(N) if ready else [],range(N),kind='proxy' if ready else 'declared',unit='frames')
    except (Bad,KeyError,ValueError,TypeError,IndexError,AttributeError,ArithmeticError,OSError,subprocess.SubprocessError,wave.Error) as e:
        f('FIN-00','FAIL',str(e))
    return R.stamp_all(F,artifact)

ROLES={'motion':'motion-3','shots':'shots-1','render_request':'render-1','render_candidate':'bloodshot-render-candidate-1','rendered':'rendered-2','sound_plan':'sound-plan-2','sound_report':'sound-worker-report-1','sound_master':'sound-master-1','mix':None}

def gate(c):
    """The lossless MOV must have all named source roles and intent as direct parents.
    Parent policy still judges the source artistic approval and unresolved
    findings; an untrusted producer cannot make up an approved source ledger.
    """
    me=(getattr(c,'id','film'),'','','')
    try:
        # Only exact typed optical intent selects the separate finishing path.
        if any(c.m.d['artifacts'].get(x['id'],{}).get('kind')=='production-optical-master-intent' for x in c.m.d['artifacts'].get(c.id,{}).get('parents',[])):
            from film import optical_master
            return optical_master.final_gate(c)
        from studio.manifest import Manifest,record_fingerprint,dependency_refs
        from studio.policy import POLICY
        import mux_worker as MUX
        import local_sound_mux as LS
        A=c.m.d['artifacts'];m=c.m;a=A[c.id]
        MUX.reject_unqualified_prop_sources(m,a['parents'])
        def facts(i,direct=False):
            q=A[i];p=m.file(i)
            # Runner src: code can live in the actual tools checkout rather than
            # OUT. It remains an exact registered code dependency, never a role.
            base=Path(c.root if q['kind']=='code' else m.root).resolve()
            norm=Path(os.path.abspath(p));real=p.resolve()
            declared={(Path(c.root)/f).resolve() for st in (getattr(c,'project',{}).get('stages') or []) for f in st.get('files',[]) if isinstance(f,str)}
            permitted=base in real.parents or (not direct and real in declared)
            need(norm==real and permitted and p.is_file(),'missing, symlinked or foreign registered file: '+i)
            if base in real.parents:
                cur=base
                for part in real.relative_to(base).parts:
                    cur=cur/part;need(not cur.is_symlink(),'registered source path traverses symlink: '+i)
            need(q.get('id')==i and q['fp']==record_fingerprint(q),'wrong manifest selected/guard fingerprint: '+i)
            need(TL.file_sha(p)==q['sha256'],'registered artifact bytes changed: '+i)
            return q,p
        def security():
            checked={};active=set()
            def walk(i,direct=False):
                need(i not in active,'cycle in final security closure '+i)
                if i in checked:return
                q,p=facts(i,direct);active.add(i)
                for r in dependency_refs(q):
                    b=A[r['id']];need(all(r[k]==b[k] for k in ('version','fp','sha256')),'stale selected/guard ancestor '+r['id']);walk(r['id'],i==c.id and r in q['parents'])
                active.remove(i);checked[i]=(q,p)
            walk(c.id,True)
            if hasattr(m,'path'):
                live=Manifest(m.path,project=m.project,trust=m.trust)
                need(all(live.d['artifacts'].get(i)==q for i,(q,p) in checked.items()) and all(live.d.get(k)==m.d.get(k) for k in ('source','verdicts','resolutions')),'current final selected/guard closure or approvals changed')
            # Exact stable digest, including guards. Never reuse this map as
            # typed source roles (those are selected direct references only).
            return digest(json.dumps({i:{'record':q,'path':str(p)} for i,(q,p) in checked.items()},sort_keys=True,separators=(',',':'),allow_nan=False).encode()),sorted(checked)
        before=security()
        a,file=facts(c.id,True);me=(c.id,a['sha256'],a['version'],a['fp'])
        need(file.resolve()==Path(c.file).resolve(),'wrong final artifact file')
        parents={x['id']:x for x in a['parents']}
        need(len(parents)==len(a['parents']),'duplicate direct parent')
        sources={}
        for i,p in parents.items():
            v,z=facts(i,True);need(all(p[k]==v[k] for k in ('version','fp','sha256')),'stale direct parent '+i);sources[i]=(v,z)
        intents=[]
        for i,(v,z) in sources.items():
            if v['kind']!='code' and z.suffix=='.json':
                d=strict_json(raw(z))
                if isinstance(d,dict) and MUX.format_ok(d):intents.append((i,d))
        need(len(intents)==1,'exactly one current final-mux-intent-2 direct parent required')
        intent_id,intent=intents[0];roles=intent['roles'];need(sources[intent_id][0]['kind']=='final-mux-intent' and intent.get('master')==MUX.MASTER and set(roles)==set(ROLES)==set(MUX.ROLES),'exact current typed nine-role mux intent required')
        refs={};docs={};paths={}
        for k,fmt in ROLES.items():
            r=roles[k];i=r['id'];need(i in sources and i!=intent_id and i not in refs.values(),'foreign or duplicate mux input '+k)
            v,p=sources[i];need(v['kind']==MUX.role_types(intent)[k],'wrong typed registered mux source role '+k);need(set(r)=={'id','version','fingerprint','sha256'} and all(r[h]==v[z] for h,z in (('version','version'),('fingerprint','fp'),('sha256','sha256'))),'stale mux intent reference '+k)
            refs[k]=i;paths[k]=p
            if fmt:
                if LS.local(intent):fmt=LS.FORMATS.get(k,fmt)
                d=strict_json(raw(p));need(d.get('format')==fmt,'wrong typed input '+k);docs[k]=d
            else:need(p.suffix.lower()=='.wav','mix role is not WAV')
        intent_parents={p['id']:p for p in sources[intent_id][0]['parents']}
        need(set(refs.values())<=set(intent_parents) and all(A[i]['kind']=='code' for i in set(intent_parents)-set(refs.values())),'mux intent missing exact direct role parents or has foreign selected input')
        for i in refs.values():
            v=sources[i][0];need(all(intent_parents[i][k]==v[k] for k in ('version','fp','sha256')),'stale intent parent '+i)
        # Extra code artifacts are the runner's separate dependency closure,
        # never accepted as replacement sources for a required role.
        need(all(sources[i][0]['kind']=='code' for i in set(sources)-{intent_id}-set(refs.values())),'unexpected direct mux input')
        # Cross-bind independent records, not just an intent that names unrelated
        # otherwise valid artifacts. Request and both sound artifacts are checked
        # against physical current source bytes and canonical plan.
        request=docs['render_request'];candidate=docs['render_candidate'];sp=docs['sound_plan'];sr=docs['sound_report']
        need(all(request['inputs']['movement'].get(k)==roles['motion'][k] for k in ('id','version','fingerprint','sha256')),'request names other registered movement')
        cr=candidate['request']
        need(cr['request_id']==refs['render_request'] and cr['request_sha256']==roles['render_request']['sha256'] and cr['request_fp']==roles['render_request']['fingerprint'],'render candidate belongs to another request')
        need(sp['motion']['sha256']==roles['motion']['sha256'],'sound source belongs to other movement')
        if LS.local(intent):need(sr['source_lineage']['roles']=={k:roles[k] for k in ('motion','shots','sound_plan')},'local sound report exact source lineage differs')
        else:
            need(sr['motion_sha256']==roles['motion']['sha256'],'sound report belongs to other movement')
            need(sr['plan_sha256']==digest(json.dumps(sp,sort_keys=True,separators=(',',':'),allow_nan=False).encode()),'sound report belongs to other plan')
        # Mux source artwork must be the registered observed candidate; current
        # observed/approved raster may itself depend on former stage artifacts.
        up=set(m._upstream(refs['rendered']));need(refs['render_candidate'] in up,'independent rendered source is not descended from exact render candidate')
        need(refs['mix'] in set(m._upstream(refs['sound_report'])) or refs['sound_report'] in set(m._upstream(refs['mix'])) or sr['stems']['mix']['sha256']==roles['mix']['sha256'],'mix not bound to sound report')
        need(intent['size']==request['size'],'intent canvas differs from request')
        rate=parse_rate(intent['rate'])
        clock=MotionClock.from_motion(docs['motion']);pcm=clock.duration*48000
        need(pcm.denominator==1,'native duration does not fit exact PCM')
        MUX.master_binding(intent,sp,sr,docs['sound_master'],pcm.numerator,roles['mix']['sha256'],docs['motion'])
        MUX.live_master(m,POLICY,refs['sound_master'],refs['sound_report'])
        problems=m.problems([r['id'] for r in dependency_refs(a)],POLICY)
        F=check(file,rate,docs['motion'],docs['shots'],request,candidate,docs['rendered'],sp,sr,paths['mix'],candidate_base=paths['render_candidate'].parent,observed_base=MUX.observation_base(m.root,paths['render_candidate'],paths['rendered'],candidate,docs['rendered']),artifact=me,registered=True,**({'local_voice_proof':LS.protected_voice(m,sr)} if LS.local(intent) else {}))
        need(security()==before,'final selected/guard closure changed during independent review')
        problems=m.problems([r['id'] for r in dependency_refs(a)],POLICY)
        if problems:
            # Never allow a generic final reviewer to waive unapproved inputs.
            F.append(R.finding('FIN-06','NEEDS REVIEW',f'{len(problems)} source approval/current-policy problems, first: {str(problems[0])[:220]}','all input gates independently current',entity='film',units=[],required=['all-source-approvals'],unit='source policy',kind='declared',artifact=me,checker=CHECKER,source='registered parent policy',guard_security_sha256=before[0]))
        else:
            F.append(R.finding('FIN-06','PASS','exact source policy and approvals current','all input gates independently current',entity='film',units=[i for i in before[1] if i!=c.id],unit='source policy',artifact=me,checker=CHECKER,source='registered parent policy',guard_security_sha256=before[0]))
        return R.stamp_all(F,me)
    except Exception as e:
        return R.stamp_all([R.finding('FIN-00','FAIL',str(e),'exact current typed direct mux parents',entity='film',unit='film',artifact=me,checker=CHECKER)],me)

REGISTRY=[dict(id=k,family='final-film',purpose=v,applies_to=['film'],inputs=['final-mux-intent-2','sound-master-1','render-1','motion-3','shots-1','bloodshot-render-candidate-1','rendered-2','sound-plan-2','sound-worker-report-1','PCM WAV'],unit='frame or audio block',tolerance='exact PTS/native/source identity, exact decoded RGB and PCM bytes',tolerance_source='engineering final container policy',department='finishing',severity='blocking',checker=CHECKER[0],controls=['final_on_record:test_controls'],faults=['final_on_record:test_faults']) for k,v in {'FIN-00':'invalid source, media or codec fails','FIN-01':'exact complete native frame and source lineage','FIN-02':'decoded presentation timestamps','FIN-03':'decoded final pixels against independently observed input images','FIN-04':'actual decoded audio against source PCM, sample timeline, levels and clip','FIN-05':'independent final playback not substituted by technical tests','FIN-06':'registered source approvals remain mandatory'}.items()]

def check_optical(movie,rate,motion,shots,request,admission,sound_plan,sound_report,mix_path,*,execution_base,artifact=('film','','',''),registered=False,local_voice_proof=None):
    """Distinct approved flattened optical source. No legacy BSW/rendered-2
    aliases. Independently decode actual MOV PTS, RGB and PCM exactly as the
    fixed-role final checker; the mux caller must separately prove admission,
    actual independent review, and current source/owner policy."""
    F=[];done=[]
    def f(rule,v,why,units=(),required=None,kind='measured',unit='file',**more):
        F.append(R.finding(rule,v,why,'actual decoded film against exact current approved optical sources',entity='film',units=units,required=required,unit=unit,kind=kind,source='independent ffmpeg decoded media; qualified optical PNG and actual source PCM',artifact=artifact,checker=CHECKER,at=str(rate),**more))
    try:
        from render import optical_review as OR,worker as RW
        from studio import media_authority as MA
        MA.active('optical-master')
        need(type(rate) is int and rate in (24,48,60) and admission['format']==OR.ADMISSION+'-1' and admission['authority']=='APPROVED_OPTICAL_FLATTENED_INPUT_ONLY' and admission['release_authority'] is False and request['format']=='render-1','wrong optical admission format or authority')
        clock,expected=clock_records(motion,shots,request,rate);N=len(expected);w,h=request['size'];rows=admission['frames']
        need(admission['rate']==[rate,1] and admission['size']==[w,h] and admission['frames_n']==N==len(rows) and type(w) is int and type(h) is int and 16<=w<=MAX_W and 16<=h<=MAX_H,'optical canvas/frame count differs')
        need([(x['n'],x['i'],x['shot']) for x in rows]==expected and all(type(x['n']) is int and type(x['i']) is int and x['rate']==str(rate) and Fraction(*x['time'])==clock.time(x['i']) and x['t_ns']==x['n']*1000000000//rate and x['path']==f'{rate}/f{x["n"]}.png' for x in rows),'optical source frame/native clock differs')
        f('FIN-01','PASS' if registered else 'NEEDS REVIEW',f'{N} qualified optical source frames and native clock complete',range(N),kind='measured' if registered else 'declared',unit='frames')
        before=TL.file_sha(movie);streams=probe(movie);v=[s for s in streams if s['codec_type']=='video'];a=[s for s in streams if s['codec_type']=='audio']
        need(len(v)==len(a)==1 and len(streams)==2,'exactly one video and one audio stream required')
        v,a=v[0],a[0]
        need((v['width'],v['height'])==(w,h) and not v.get('disposition',{}).get('attached_pic'),'movie dimensions or attached picture')
        need(v.get('sample_aspect_ratio') in (None,'N/A','1:1') and v.get('field_order') in (None,'unknown','progressive'),'unexpected display aspect/interlace')
        need(not v.get('tags',{}).get('rotate') and not any('Display Matrix' in str(x.get('side_data_type','')) or 'rotation' in x for x in v.get('side_data_list',[])),'unexpected movie display rotation/matrix')
        need(Path(movie).suffix.lower()=='.mov' and v.get('codec_name')=='h264' and v.get('pix_fmt') in ('gbrp','rgb24','bgr24'),'internal optical master must use RGB H.264 MOV')
        ticks,base=TL.decoded_clock(movie);z=TL.check_decoded_ticks(ticks,base,N,rate)
        need(all(x['verdict']=='PASS' for x in z),'actual optical movie PTS/count mismatch')
        f('FIN-02','PASS',f'{N} decoded presentation timestamps on exact {rate} fps grid',range(N),unit='frames')
        bad=[]
        for k,im in enumerate(movie_images(movie,w,h,N)):
            x=rows[k];src=safe(execution_base,x['path']);b,p=RW.read_png(src,w,h)
            need(len(b)==x['bytes'] and digest(b)==x['image_sha256'] and digest(p.tobytes())==x['decoded_bgr_sha256'] and (x['width'],x['height'])==(w,h),'qualified optical decoded input changed')
            if not pixel_identity(im,p):bad.append(k)
            else:done.append(k)
        need(len(done)+len(bad)==N,'decoder did not provide every optical source frame')
        f('FIN-03','FAIL' if bad else 'PASS',f'{len(bad)} wrong frames; first failures {bad[:12]}; exact BGR byte identity enforced',done,range(N),unit='frames',fault_samples=bad[:32])
        import local_sound_mux as LS
        islocal=sound_report.get('format')==LS.FORMATS['sound_report']
        need(sound_plan['format']=='sound-plan-2' and (islocal or sound_report['format']=='sound-worker-report-1') and (local_voice_proof is not None)==islocal,'wrong optical soundtrack/voice proof')
        ns=int(clock.duration*AUDIO_SR);need(clock.duration*AUDIO_SR==ns and admission['samples_per_channel']==ns,'noninteger or mismatched audio horizon')
        need(sound_plan.get('sample_rate')==AUDIO_SR and Fraction(*sound_plan['seconds_exact'])==clock.duration and (sound_report['clock']['samples_per_channel'] if islocal else sound_report['samples_per_channel'])==ns,'sound plan/report and motion duration differ')
        wav,pcm=pcm_wav(mix_path);mr=sound_report['stems']['mix'];need(len(wav)==ns and digest(raw(mix_path))==mr['sha256'] and pcm==mr['pcm_sha256'],'approved mix PCM differs')
        need(a['codec_name']=='pcm_s16le' and int(a['sample_rate'])==AUDIO_SR and a['channels']==2,'unsupported optical master audio codec/rate/channels')
        actual,blocks=audio_compare(wav,movie,ns,a['codec_name'],**({'local_voice_proof':local_voice_proof} if islocal else {}))
        f('FIN-04','PASS',f'{actual} decoded audio samples/channel, {blocks} exact 20 ms stereo blocks; byte-identical PCM',range(blocks),unit='audio blocks')
        need(TL.file_sha(movie)==before,'optical movie changed during independent decode')
        ready=registered and not bad
        f('FIN-05','NEEDS REVIEW','independent full movie playback still required',range(N) if ready else [],range(N),kind='proxy' if ready else 'declared',unit='frames')
    except (Bad,KeyError,ValueError,TypeError,IndexError,AttributeError,ArithmeticError,OSError,subprocess.SubprocessError,wave.Error) as e:f('FIN-00','FAIL',str(e))
    return R.stamp_all(F,artifact)
