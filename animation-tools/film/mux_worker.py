"""Lossless internal master mux planning. No subprocess/media writes here.

Exact owner-approved mux intent and current native/visual/audio approved inputs
are prerequisites. Output is a trusted FFmpeg argv plan only. Actual encoding,
frame/PTS/PCM verification, listening/playback and delivery are separately gated.
MOV: lossless libx264rgb RGB24 + 48k stereo PCM16. No AAC, resizing, resampling,
shortest truncation, frame duplication, music or metadata-injected streams.
"""
import hashlib,json,sys,os,stat,shutil,subprocess,tempfile,time,signal
from fractions import Fraction
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1]
for d in ('studio','render','gates','narration','finish','grey3d'):
    if str(ROOT/d) not in sys.path:sys.path.insert(0,str(ROOT/d))
from rendered import steady
from manifest import Manifest,dependency_refs
from motion3_clock import MotionClock
import request as RQ
import align as AL
import bloodshot_layers as BL
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from finish import sound_master as SM
import local_sound_mux as LS
import wave,io
FORMAT='final-mux-intent-2'; RULES=VERSION='lossless-mux-plan-6'
MASTER='MOV_LIBX264RGB_LOSSLESS_PCM16_48K_STEREO'; ROLES={'motion':'motion','shots':'shot-plan','render_request':'renderrequest','render_candidate':'bloodshot-render-candidate','rendered':'rendered','sound_plan':'sound-plan','sound_report':'sound-worker-report','sound_master':'sound-master','mix':'sound-worker-pcm'}
class Refused(ValueError):pass

def need(ok,text):
    if not ok:raise Refused(text)
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(o):return json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def name(m,i):
    a=m.d['artifacts'][i];return dict(id=i,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'])
def read(m,i):return BL.read_file(m,i)

def format_ok(I):return (I.get('format')==FORMAT and 'sound_mode' not in I) or LS.local(I)
def role_types(I):return dict(ROLES,**LS.KINDS) if LS.local(I) else dict(ROLES)
def mode_from_kinds(kinds):
    base={k:ROLES[k] for k in ('sound_report','sound_master','mix')}
    if kinds==base:return dict(format=FORMAT)
    need(kinds==LS.KINDS,'mixed or foreign procedural/local sound roles')
    return dict(format=LS.FORMAT,sound_mode=LS.MODE)
PROP_VISUAL={'render_candidate':'ordinary-prop-render-candidate','rendered':'ordinary-prop-rendered'}
def kind_options(role):
    return {ROLES[role],LS.KINDS.get(role,ROLES[role]),PROP_VISUAL.get(role,ROLES[role])}
def visual_profile_from_kinds(kinds):
    base={k:ROLES[k] for k in PROP_VISUAL}
    if kinds==base:return 'ordinary'
    need(kinds==PROP_VISUAL,'mixed ordinary/whole-prop candidate and scene proof roles')
    return 'ordinary-prop'
def reject_unqualified_prop_sources(m,parents):
    # Prehash refusal: not even a signed legacy mux request may read private
    # prop-candidate bytes as a legacy rendered record.
    A=m.d['artifacts'];found={}
    for p in parents:
        i=p['id'];a=A[i]
        for k in PROP_VISUAL:
            if a['kind'] in kind_options(k):
                need(k not in found,'duplicate ordinary/prop visual source role');found[k]=i
    if not any(A[i]['kind'] in PROP_VISUAL.values() for i in found.values()):return
    need(set(found)==set(PROP_VISUAL),'missing exact distinct prop visual role')
    need(visual_profile_from_kinds({k:A[i]['kind'] for k,i in found.items()})=='ordinary-prop','foreign prop visual profile')
    q=[p['id'] for p in parents if A[p['id']]['kind']=='renderrequest'];need(len(q)==1,'exact current prop master render request')
    from render import ordinary_prop_scene_bridge as B
    B.require_final(m,found['render_candidate'],found['rendered'],q[0])

def expected_rows(intent,motion,shots,request,candidate,visual,sound_plan,sound_report,sound_master,mix_sha):
    """Pure typed cross-contract rederivation. Does not claim media exists.
    Independently verified bytes and approvals are required at plan_on_record."""
    need(format_ok(intent) and intent.get('master')==MASTER,'unsupported mux format/profile');r=intent.get('rate');size=intent.get('size')
    need(isinstance(r,list) and len(r)==2 and type(r[0]) is int and r[0] in (24,48,60) and type(r[1]) is int and r[1]==1,'unsupported exact output rate');fps=r[0];k=str(fps)
    need(isinstance(size,list) and len(size)==2 and all(type(x) is int and 16<=x<=3840 for x in size) and size[0]*9==size[1]*16,'unsupported canvas')
    C=MotionClock.from_motion(motion);N=len(C.full_export(fps));T=C.duration;pcm=T*48000;need(pcm.denominator==1,'movement duration not exact PCM clock');pcm=pcm.numerator
    need(request.get('format')=='render-1' and request.get('size')==size and set(request['rates'])=={'24','48','60'},'render request missing exact three rates/canvas')
    rq=request['rates'][k];need(rq['fps']==r and rq['frames_n']==len(rq['frames'])==N,'request rate/clock wrong')
    need(shots.get('format')=='shots-1','wrong shots format');step=C.export_step(fps);cursor=0;native=[]
    for sh in shots['shots']:
        a,b=sh['i'];need(type(a) is int and type(b) is int and a==cursor and a<b<=C.terminal_i and a%step==b%step==0,'shot gap/overlap/off-grid cut');native.extend((i,sh['id']) for i in range(a,b,step));cursor=b
    need(cursor==C.terminal_i and len(native)==N,'shots do not span motion')
    need(candidate.get('format')=='bloodshot-render-candidate-1' and candidate.get('authority')=='CANDIDATE_ONLY_NO_ART_OBSERVER_OR_RELEASE' and candidate.get('complete_three_rates') is True and candidate.get('size')==size and set(candidate['rates'])==set(request['rates']),'candidate is incomplete or wrong canvas')
    need(visual.get('format')=='rendered-2' and set(visual['rates'])==set(request['rates']),'independently reviewed frame evidence missing')
    rows=candidate['rates'][k];V=visual['rates'][k]['frames'];need(len(rows)==len(V)==N,'candidate/visual frame roster wrong')
    need(bool(visual['rates'][k].get('video')),'current RND-12 requires already verified visual-only clip; no synthetic video approval')
    out=[]
    for n,(q,c,v) in enumerate(zip(rq['frames'],rows,V)):
        i=n*C.export_step(fps);t=Fraction(n,fps);need(type(q.get('n')) is int and type(q.get('i')) is int and q['n']==n and q['i']==i and (q['i'],q['shot'])==native[n] and C.time(i)==t,'request frame/native clock differs')
        need(type(c.get('n')) is int and type(c.get('i')) is int and c.get('n')==n and c.get('i')==i and c.get('shot')==q['shot'] and c.get('time')==[t.numerator,t.denominator] and c.get('t_ns')==(n*10**9)//fps and [c.get('width'),c.get('height')]==size and c.get('path')==f'{k}/f{n}.png','candidate frame/time/path differs')
        im=v.get('image') or {};need(v.get('format')=='parts-2' and type(v.get('frame')) is int and type(v.get('i')) is int and v.get('frame')==n and v.get('i')==i and v.get('shot')==q['shot'] and v.get('fps')==r and im.get('sha256')==c.get('image_sha256') and [im.get('width'),im.get('height')]==size,'reviewed visual frame does not match candidate')
        out.append(dict(n=n,i=i,shot=q['shot'],time=c['time'],candidate_path=c['path'],reviewed_image_path=im['path'],image_sha256=c['image_sha256'],decoded_bgr_sha256=c['decoded_bgr_sha256']))
    need(sound_plan.get('format')=='sound-plan-2' and sound_plan.get('sample_rate')==48000 and sound_plan.get('seconds_exact')==[T.numerator,T.denominator] and sound_plan.get('rates')==[24,48,60],'sound plan clock mismatch')
    if LS.local(intent):
        try:LS.binding(intent,sound_plan,sound_report,sound_master,pcm,mix_sha,motion)
        except (ValueError,KeyError,TypeError) as e:raise Refused(str(e)) from e
        mix=sound_report['stems']['mix']
    else:
        need(sound_report.get('format')=='sound-worker-report-1' and sound_report.get('authority')=='DRAFT_PROCEDURAL_EFFECTS_NO_MUSIC_NO_SPEECH_GENERATION_NO_RELEASE' and sound_report.get('status')=='NEEDS REVIEW' and sound_report.get('unresolved')==[] and not any(x.get('verdict')=='FAIL' for x in sound_report.get('soundtrack_findings',[])),'unresolved or failed sound evidence')
        need(sound_report.get('samples_per_channel')==pcm and sound_report.get('sample_rate')==48000 and sound_report.get('channels')==2 and sound_report.get('rates')==[24,48,60] and sound_report.get('plan_sha256')==sha(enc(sound_plan)),'sound report exact clock/plan differs')
        slots=sound_plan.get('slots',[]); source_voice=sound_report.get('source_voice')
        if slots:need(isinstance(source_voice,dict) and source_voice.get('sha256') and source_voice.get('source_audio') and all(x.get('kind')=='narration' for x in slots),'exact original narration source missing or unresolved dialogue')
        else:need(source_voice is None,'unexpected voice source in wordless plan')
        mix=sound_report['stems']['mix'];need(mix['path']=='mix.wav' and mix['sha256']==mix_sha,'approved actual mix differs from sound report')
        master_binding(intent,sound_plan,sound_report,sound_master,pcm,mix_sha)
    return out,pcm,mix['pcm_sha256']

def master_binding(intent,plan,report,master,N,mix_sha,motion=None):
    """The independently approved sound master is not an optional report hint.
    Its exact role pins, sample clock, PCM identities and source narrator must
    agree with the ninth-role intent and the previously approved sound report."""
    if LS.local(intent):
        try:return LS.binding(intent,plan,report,master,N,mix_sha,motion)
        except (ValueError,KeyError,TypeError) as e:raise Refused(str(e)) from e
    need(master.get('format')==SM.FORMAT and master.get('version')==SM.VERSION and master.get('authority')=='EXACT_EXISTING_SOUND_MASTER_INPUT_ONLY_NO_FILM_OR_RELEASE','missing/stale sound master schema or authority')
    refs=intent.get('roles') or {};need(set(refs)==set(ROLES),'nine exact mux roles required (old intent refused)');mr=master.get('roles') or {};need(set(mr)==set(SM.BASE) or set(mr)==set(SM.BASE)|set(SM.NARR),'incomplete or foreign sound master roles')
    for k,r in [('motion','motion'),('shots','shots'),('sound_plan','sound_plan'),('report','sound_report'),('mix','mix')]:need(mr.get(k)==refs.get(r),'sound master belongs to another '+r)
    need(master.get('clock')==dict(sample_rate=48000,channels=2,samples_per_channel=N,rates=[24,48,60],seconds_exact=plan['seconds_exact']),'sound master exact sample clock differs')
    stems=report['stems'];e=master.get('pcm') or {};need(e.get('samples_per_channel')==N and e.get('pcm_sha256')=={k:stems[k]['pcm_sha256'] for k in ('effects','voice','mix')} and stems['mix']['sha256']==mix_sha and mr['mix']['sha256']==mix_sha,'sound master stem/mix PCM differs')
    need(master.get('source_voice')==report.get('source_voice') and master.get('voice_slots')==report.get('voice_slots'),'sound master original narration or protected slots differ')
    need(master.get('cue_scope')==[dict(id=c['id'],cause=c['cause'],samples=c['samples'],asset_pcm_sha256=c['asset_pcm_sha256']) for c in report['cues']],'sound master causal cue scope differs')
    b=master.get('soundtrack') or {};need(master.get('soundtrack_ref')==mr['soundtrack'] and b.get('format')=='soundtrack-1' and b.get('mix')==dict(path='mix.wav',sha256=mix_sha) and b.get('files')==[dict(rate=r,path='mix.wav',sha256=mix_sha) for r in (24,48,60)],'sound master soundtrack descriptor differs')
    return True

def _current_rows(m,i,gate,rv,raw,checker='finish/sound_master.py'):
    """Exactly the same shaping/current checker binding as GS.run_gates,
    without recording, signing, changing verdicts, or manufacturing witnesses."""
    import gateset as GS
    from manifest import finding_id
    a=m.d['artifacts'][i]; route=GS.routed(a['kind'],gate);need(route is not None,'required gate route missing '+gate);files=route[1];need(bool(files) and checker in files,'wrong live sound master checker route')
    f=dict(artifact=i,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']);E=GS.shaped(raw,f,files[0],rv,allowed_checkers=files,verified_transforms={})
    for e in E:
        if e['verdict'] in ('FAIL','NEEDS REVIEW'):e['finding']=finding_id(e)
    old=m.verdict(i,gate,rv);need(old is not None and old.get('tool')==f'{gate}@{GS.ident(files)}' and old.get('sha256')==a['sha256'] and old.get('version')==a['version'] and old.get('fp')==a['fp'] and enc(old['evidence'])==enc(E),'live shaped gate evidence differs from current recorded '+gate)
    return E,old

def security(m,ids):
    try:return SM.security_closure(m,ids)
    except (ValueError,TypeError,KeyError,OSError,AttributeError) as e:raise Refused(str(e)) from e

def live_master(m,policy,master_id,report_id):
    """Recompute live master/PCM and exact independent listening findings.
    Compare complete normalized checker rows, not raw legacy dictionaries.
    A copied historical machine PASS or arbitrary owner signature is no waiver."""
    security(m,[master_id,report_id])
    if m.d['artifacts'][master_id]['kind']==LS.KINDS['sound_master']:
        need(m.d['artifacts'][report_id]['kind']==LS.KINDS['sound_report'],'mixed local and procedural master lineage')
        try:return LS.live(m,policy,master_id,report_id)
        except (ValueError,TypeError,KeyError) as e:raise Refused(str(e)) from e
    need(m.d['artifacts'][master_id]['kind']=='sound-master' and m.d['artifacts'][report_id]['kind']=='sound-worker-report','mixed local and procedural master lineage')
    need(RQ.gates_for(policy,'sound-master')[0].get('sound-master')==SM.RULES,'current typed sound master gate missing')
    need(RQ.gates_for(policy,'sound-worker-report')[0].get('listening')==SM.LISTEN_RULES,'current independent listening gate missing')
    a,v=_current_rows(m,master_id,'sound-master',SM.RULES,SM.master_findings(m,policy,master_id))
    need(v['verdict']=='PASS' and bool(a) and all(f['verdict']=='PASS' and not f.get('legacy') for f in a),'live sound-master approval differs from rederived exact PCM')
    c=type('Ctx',(),{'m':m,'id':report_id})();F,old=_current_rows(m,report_id,'listening',SM.LISTEN_RULES,SM.listening_gate(c))
    need(old['verdict']=='NEEDS REVIEW' and [f['verdict'] for f in F]==['PASS','NEEDS REVIEW'] and all(not f.get('legacy') and f.get('units') and not f.get('missing_units') for f in F),'independent listening evidence missing/stale or fabricated PASS')
    need(not m.findings(report_id,'listening',rule_version=SM.LISTEN_RULES),'exact independent listening review remains open')
    return a,F

def safe_path(base,relative):
    need(isinstance(relative,str) and not Path(relative).is_absolute() and '..' not in Path(relative).parts,'unsafe frame path');p=base.resolve()
    for part in Path(relative).parts:
        p=p/part;need(not p.is_symlink(),'frame path traverses symlink')
    real=p.resolve();need(base.resolve() in real.parents and p.is_file(),'frame path missing/escapes receipt');return p

def observation_base(root,candidate_path,observed_path,candidate,visual):
    """Resolve the current native root-scoped descriptor without accepting
    legacy paths as a fallback. Every native observation names the original
    registered candidate PNG, rather than a copied image or other generation.
    This checks metadata only; independent current witnesses and exact bytes
    are still required by preflight and the actual decoder."""
    scope=visual.get('path_scope')
    if scope is None:
        need('path_scope' not in visual,'explicit null observation path scope refused')
        return Path(observed_path).resolve().parent
    from render.native_render_assets import SCOPE
    need(scope==SCOPE,'unknown observation path scope')
    root=Path(root).resolve();cand=Path(candidate_path).resolve().parent
    need(root in cand.parents,'native candidate generation is outside project root')
    rel=cand.relative_to(root)
    need(set(visual.get('rates',{}))==set(candidate.get('rates',{}))=={'24','48','60'},'native observation rate roster differs')
    for r,rows in candidate['rates'].items():
        frames=visual['rates'][r]['frames'];need(len(frames)==len(rows),'native observation frame roster differs')
        for n,(c,v) in enumerate(zip(rows,frames)):
            path=f'{r}/f{n}.png'
            need(c.get('path')==path and (v.get('image') or {}).get('path')==(rel/path).as_posix(),'native observation is not the exact registered candidate frame path')
    return root

def preflight(m,policy,intent_id,owner=True):
    """No machine result is promoted. Validate exact registered source/parent
    graph and actual PNG/PCM bytes (read only). Missing art/voice stays blocked."""
    need(m.source_ok(),'source permission missing');reject_unqualified_prop_sources(m,m.d['artifacts'].get(intent_id,{}).get('parents',[]));closure=security(m,[intent_id]);a=m.d['artifacts'].get(intent_id) or {};need(a.get('kind')=='final-mux-intent','wrong intent kind');I=json.loads(read(m,intent_id));need(format_ok(I),'old or foreign mux intent schema refused');refs=I.get('roles') or {};need(set(refs)==set(ROLES),'missing/extra mux roles');A=m.d['artifacts'];ids={r:v['id'] for r,v in refs.items()};need(len(set(ids.values()))==len(ids),'role alias');par={p['id']:p for p in a['parents']};need(set(ids.values())<=set(par) and all(A[i]['kind']=='code' for i in set(par)-set(ids.values())),'intent lacks exact role inputs or has foreign non-code input')
    need(all(all(A[i][k]==p[k] for k in ('sha256','version','fp')) for i,p in par.items()),'stale intent parent snapshot')
    for r,i in ids.items():
        need(A[i]['kind']==role_types(I)[r] and refs[r]==name(m,i) and all(A[i][k]==par[i][k] for k in ('sha256','version','fp')),'stale/foreign mux role '+r)
        need(not m.problems([i],policy),'blocked mux role '+r)
    from world import supplied_background_frame_proof as SBFP
    SBFP.consumer_guard(m,ids['render_request'],[ids['render_candidate'],ids['rendered']],[r['id'] for r in a.get('guard_parents',[])],'bloodshot')
    for r in dependency_refs(a):need(not m.problems([r['id']],policy),'blocked mux selected/guard input '+r['id'])
    if owner:
        need('master-mux' in RQ.gates_for(policy,a['kind'])[0] and policy.get('human',{}).get('master-mux')=='owner','explicit mux owner gate missing');need(not m.problems([intent_id],policy),'mux intent not approved')
    D={r:json.loads(read(m,i)) for r,i in ids.items() if r!='mix'};q=D['render_request'];candidate=D['render_candidate'];report=D['sound_report'];P=D['sound_plan'];motion=D['motion']
    need(D['shots'].get('format')=='shots-1' and q['inputs']['movement']['id']==ids['motion'] and q['inputs']['movement']['sha256']==A[ids['motion']]['sha256'],'wrong exact movement/shot lineage')
    need(candidate['request']['request_id']==ids['render_request'] and candidate['request']['request_sha256']==A[ids['render_request']]['sha256'] and candidate['request']['request_fp']==A[ids['render_request']]['fp'] and candidate['request']['source_sha256']==sha(enc(m.d['source'])),'candidate other request')
    need(ids['render_candidate'] in m._upstream(ids['rendered']) and ids['render_request'] in m._upstream(ids['render_candidate']),'independent visual direct lineage incomplete')
    need(P['motion']['sha256']==A[ids['motion']]['sha256'],'sound plan belongs to other movement')
    if LS.local(I):need(report['source_lineage']['roles']=={k:refs[k] for k in ('motion','shots','sound_plan')},'local exact source/motion/shot lineage differs')
    else:need(report['motion_sha256']==A[ids['motion']]['sha256'] and report['input_sha256'].get(ids['sound_plan'])==A[ids['sound_plan']]['sha256'] and report['input_sha256'].get(ids['shots'])==A[ids['shots']]['sha256'],'audio source/motion/shot lineage differs')
    need(ids['motion'] in m._upstream(ids['sound_plan']) and ids['shots'] in m._upstream(ids['sound_plan']) and ids['sound_plan'] in m._upstream(ids['sound_report']) and ids['sound_plan'] in m._upstream(ids['mix']),'sound plan/stem lineage incomplete')
    master=D['sound_master'];need({ids[k] for k in ('motion','shots','sound_plan','sound_report','mix')}<=set(m._upstream(ids['sound_master'])),'sound master exact registered ancestry missing')
    for k,v in master['roles'].items():need(v['id'] in A and v==name(m,v['id']),'stale/foreign sound-master direct role '+k)
    rows,N,pcm_sha=expected_rows(I,motion,D['shots'],q,candidate,D['rendered'],P,report,master,A[ids['mix']]['sha256'])
    live_master(m,policy,ids['sound_master'],ids['sound_report'])
    base=Path(m.file(ids['render_candidate'])).resolve().parent;visbase=observation_base(m.root,m.file(ids['render_candidate']),m.file(ids['rendered']),candidate,D['rendered']); W,H=I['size'];r=str(I['rate'][0]);need({p.name for p in (base/r).iterdir()}=={f'f{x["n"]}.png' for x in rows},'extra/missing source frame files')
    for row in rows:
        p=safe_path(base,row['candidate_path']);v=safe_path(visbase,row['reviewed_image_path']);b=steady(p);need(sha(b)==row['image_sha256'] and sha(steady(v))==row['image_sha256'],'source frame bytes changed');im=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_UNCHANGED);need(im is not None and im.dtype==np.uint8 and im.shape==(H,W,3) and sha(im.tobytes())==row['decoded_bgr_sha256'],'source decoded frame changed')
    b=read(m,ids['mix']);need(AL.wav_duration(b)==Fraction(N,48000),'actual PCM duration differs')
    with wave.open(io.BytesIO(b),'rb') as f:
        need(f.getframerate()==48000 and f.getnchannels()==2 and f.getsampwidth()==2 and f.getnframes()==N,'mix not exact stereo PCM16 48k');pcm=f.readframes(N)
    need(sha(pcm)==pcm_sha,'actual decoded PCM differs');need(security(m,[intent_id])==closure and m.source_ok(),'mux security closure/source approval changed during preflight');need(not m.problems([r['id'] for r in dependency_refs(a)],policy),'mux selected/guard approval changed during preflight');need(not owner or not m.problems([intent_id],policy),'mux owner approval changed during preflight');return I,rows,dict(guard_closure_sha256=sha(enc(closure)),guard_parents=a.get('guard_parents',[]),frames_dir=str(base/r),mix_path=str(m.file(ids['mix']).resolve()),samples_per_channel=N,pcm_sha256=pcm_sha,intent=name(m,intent_id),parents=refs,source_sha256=sha(enc(m.d['source'])))

def command(I,frames_dir,mix_path,out,exe,exe_sha):
    """Generate exact command; do not run it. Caller pins installed executable."""
    need(format_ok(I) and set(I.get('roles',{}))==set(ROLES) and I.get('master')==MASTER,'wrong/old master intent or missing ninth role');r=I['rate'][0];need(r in (24,48,60),'wrong rate');p=Path(out).absolute();need(p.suffix.lower()=='.mov' and not p.exists(),'fresh MOV path required');e=Path(exe).resolve();need(e.is_file() and os.access(e,os.X_OK) and sha(steady(e))==exe_sha,'unverified FFmpeg executable')
    return [str(e),'-nostdin','-v','error','-n','-framerate',str(r),'-start_number','0','-i',str(Path(frames_dir)/'f%d.png'),'-i',str(mix_path),'-map','0:v:0','-map','1:a:0','-map_metadata','-1','-map_chapters','-1','-c:v','libx264rgb','-crf','0','-preset','medium','-pix_fmt','rgb24','-fps_mode','passthrough','-video_track_timescale','24000','-c:a','pcm_s16le','-f','mov',str(p)]

def plan_on_record(m,policy,intent_id,out,exe,exe_sha):
    I,rows,D=preflight(m,policy,intent_id,owner=True);return dict(format=VERSION,authority='COMMAND_PLAN_ONLY_NO_ENCODING_OR_RELEASE',input=D,rate=I['rate'],size=I['size'],frames=rows,argv=command(I,D['frames_dir'],D['mix_path'],out,exe,exe_sha),exe_sha256=exe_sha,expected_output='LOSSLESS_MASTER_PENDING_ACTUAL_DECODE_PTS_PCM_QA')

def gate(c):
    try:
        import policy as PL
        I,rows,D=preflight(c.m,PL.POLICY,c.id,owner=False);return [dict(rule='MUX-P01',verdict='PASS',shot='all',frames=None,observed=f'{len(rows)} exact approved visual frames, {D["samples_per_channel"]} PCM samples/channel; master plan only',expected='exact registered current visual/source/sound and clock')]
    except Exception as x:return [dict(rule='MUX-P01',verdict='FAIL',shot='all',frames=None,observed=str(x)[:500],expected='exact registered approved visual/source/sound and clock')]

class MuxFailed(Refused):
    """Failure is a typed return to the trusted runner, not an output film."""
    def __init__(self,receipt):self.receipt=receipt;super().__init__(receipt['reason'])

def _fresh(m,policy,intent_id):
    current=Manifest(Path(m.path),project=m.project,trust=m.trust)
    I,rows,D=preflight(current,policy,intent_id,owner=True);return current,I,rows,D

def _pins(exe,exe_sha,probe,probe_sha):
    """The independent decoder calls ffmpeg/ffprobe by name. Pin their actual
    PATH resolution as well as the encoder binary; refuse an ambiguous tool."""
    out={}
    for k,p,h in [('ffmpeg',exe,exe_sha),('ffprobe',probe,probe_sha)]:
        p=Path(p).resolve();chosen=shutil.which(k);need(chosen is not None and Path(chosen).resolve()==p and p.is_file() and os.access(p,os.X_OK),'decoder/encoder path mismatch '+k)
        need(sha(steady(p))==h,'tool changed '+k);out[k]=dict(path=str(p),sha256=h)
    return out

def _file_identity(p):
    """Bounded streaming hash, no full movie buffering. Detect mid-read drift."""
    p=Path(p);a=p.lstat();need(stat.S_ISREG(a.st_mode) and a.st_size>0 and a.st_nlink==1 and a.st_size<=16*1024**3,'missing/non-regular/oversized master')
    sig=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns);h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
        need(sig(os.fstat(f.fileno()))==sig(a),'master changed while hashing')
    need(sig(p.lstat())==sig(a),'master changed while hashing');return dict(sha256=h.hexdigest(),bytes=a.st_size)

def _verify_actual(m,I,D,staged):
    """Use separately implemented final decoder; no source comparison with
    self-reported mux metadata. Actual new MOV is not yet on record."""
    import final_on_record as FIN
    ids={k:x['id'] for k,x in D['parents'].items()};x={k:json.loads(read(m,i)) for k,i in ids.items() if k!='mix'}
    F=FIN.check(staged,I['rate'][0],x['motion'],x['shots'],x['render_request'],x['render_candidate'],x['rendered'],x['sound_plan'],x['sound_report'],m.file(ids['mix']),candidate_base=Path(m.file(ids['render_candidate'])).resolve().parent,observed_base=observation_base(m.root,m.file(ids['render_candidate']),m.file(ids['rendered']),x['render_candidate'],x['rendered']),registered=False,local_voice_proof=LS.protected_voice(m,x['sound_report']) if LS.local(I) else None)
    return [dict(rule=f['rule'],verdict=f['verdict'],observed=f['observed']) for f in F]

def _verify_child(m,intent_id,staged,pins,timeout,env,private):
    """Separate independent decoder, bounded wall time and process group. The
    decoder can read actual media only after the explicit execute guard."""
    need(timeout>0,'mux time budget exhausted before decode')
    for k in ('ffmpeg','ffprobe'):need(Path(shutil.which(k,path=env['PATH']) or '/missing').resolve()==Path(pins[k]['path']),'decoder subprocess PATH changed '+k)
    argv=[sys.executable,str(Path(__file__).resolve()),'verify-existing',str(Path(m.path).resolve()),str(Path(m.trust).resolve()),intent_id,str(staged),pins['ffmpeg']['sha256'],pins['ffprobe']['sha256']]
    p=subprocess.Popen(argv,cwd=private,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
    try:
        out,err=p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:os.killpg(p.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        p.communicate();raise Refused('independent final decoder exceeded timeout')
    need(p.returncode==0,'independent decoder process failed: '+err.decode(errors='replace')[-500:])
    d=json.loads(out);need(d.get('format')=='lossless-mux-decode-handoff-2','wrong independent decoder receipt');return d['findings']

def _actual_ok(F):
    # FIN-01/05 are honest REVIEW for not-yet-registered output and full human
    # playback. They cannot substitute exact decode checks or hide any FAIL.
    need(isinstance(F,list) and bool(F) and all(isinstance(f,dict) for f in F),'no independent decoder evidence')
    need(not any(f.get('verdict')=='FAIL' for f in F),'independent final decode FAIL')
    for r in ('FIN-02','FIN-03','FIN-04'):
        need(sum(f.get('rule')==r and f.get('verdict')=='PASS' for f in F)==1 and all(f.get('verdict')=='PASS' for f in F if f.get('rule')==r),'missing exact independent '+r+' PASS')
    need(any(f.get('rule')=='FIN-05' and f.get('verdict')=='NEEDS REVIEW' for f in F),'independent playback obligation missing')

def _publish(staged,out):
    """Single file publication, atomic no-overwrite hard link on same volume.
    No public/delivery destination is touched; caller registers separately."""
    os.link(staged,out,follow_symlinks=False); return out

def execute(m,policy,intent_id,out,exe,exe_sha,probe,probe_sha,*,production_enable=False,timeout=1800):
    """Trusted caller only. The explicit enable is NOT read from project or
    intent data. Owner must clear the current full-build hold separately; this
    module never enables itself. No CLI execute switch. This function is built
    but has not been exercised on any real media under the current hold.

    Returns candidate master receipt after actual independent RGB/PTS/PCM decode.
    It is not a release or signed playback. No successful output on failed
    process/preflight/decode. Caller must separately register exact source roles
    and master in the normal runner and run final gate before release.
    """
    need(production_enable is True,'production mux execution is not explicitly enabled')
    from studio import media_authority as MA
    MA.active('master')
    import final_on_record as FIN
    need(policy.get('gates',{}).get('film',{}).get('final-decoded')==FIN.RULES,'current independent final decoder policy missing/stale')
    need(type(timeout) in (int,float) and 0<timeout<=1800,'invalid bounded mux timeout')
    out=Path(out).absolute();need(out.suffix.lower()=='.mov' and out.parent.is_dir() and not out.exists() and not out.is_symlink(),'fresh isolated MOV destination required')
    live,I,rows,D=_fresh(m,policy,intent_id);pins=_pins(exe,exe_sha,probe,probe_sha);pin=dict(intent=D['intent'],parents=D['parents'],guard_closure_sha256=D.get('guard_closure_sha256'),guard_parents=D.get('guard_parents',[]),source_sha256=D['source_sha256'],frames_sha256=sha(enc(rows)),pcm_sha256=D['pcm_sha256'],samples_per_channel=D['samples_per_channel'],rate=I['rate'],size=I['size'])
    def recheck():
        m2,I2,R2,D2=_fresh(m,policy,intent_id);need(enc(I2)==enc(I) and enc(R2)==enc(rows) and enc(D2)==enc(D),'approval or source bytes changed during mux');need(_pins(exe,exe_sha,probe,probe_sha)==pins,'encoder/decoder changed');return m2
    phase='preflight';start=time.monotonic();published=False
    try:
        with tempfile.TemporaryDirectory(prefix='.master-mux-',dir=out.parent,ignore_cleanup_errors=True) as tmp:
            private=Path(tmp);movie=private/'master.mov';argv=command(I,D['frames_dir'],D['mix_path'],movie,exe,exe_sha);recheck();phase='encode'
            # No arbitrary process arguments, no shell, no provider credentials.
            env={k:os.environ[k] for k in ('HOME','TMPDIR','LANG','LC_ALL','LC_CTYPE') if k in os.environ};env['PATH']=os.pathsep.join(dict.fromkeys([str(Path(pins[k]['path']).parent) for k in ('ffmpeg','ffprobe')]+['/usr/bin','/bin']))
            left=timeout-(time.monotonic()-start);need(left>0,'master mux elapsed budget exhausted before encode');MA.active('master');p=subprocess.run(argv,cwd=private,env=env,capture_output=True,timeout=left)
            if p.returncode:raise MuxFailed(dict(format='lossless-mux-failure-2',phase=phase,status='FAIL_NO_OUTPUT_PUBLISHED',reason=f'FFmpeg exited {p.returncode}',exit=p.returncode,stderr_sha256=sha(p.stderr),stdout_sha256=sha(p.stdout),inputs=pin,tools=pins))
            before=_file_identity(movie);phase='decode';m2=recheck();F=_verify_child(m2,intent_id,movie,pins,timeout-(time.monotonic()-start),env,private);_actual_ok(F);need(_file_identity(movie)==before,'master changed during independent decode')
            phase='publish';need(time.monotonic()-start<=timeout,'master mux exceeded elapsed budget');m3=recheck();MA.active('master')
            # Final source authority checked under the manifest lock; owner
            # revocation/new signed review cannot race this local publication.
            with m3._lock():
                m3._load();I3,R3,D3=preflight(m3,policy,intent_id,owner=True);need(enc(I3)==enc(I) and enc(R3)==enc(rows) and enc(D3)==enc(D),'approval or source changed before publish');need(_pins(exe,exe_sha,probe,probe_sha)==pins and _file_identity(movie)==before,'tool/output changed before publish');need(not out.exists() and not out.is_symlink(),'destination appeared during mux');MA.active('master');_publish(movie,out);published=True
            return dict(format='lossless-mux-execution-2',authority='LOCAL_CANDIDATE_NOT_RELEASE_OR_PLAYBACK_APPROVAL',status='NEEDS REVIEW',inputs=pin,tools=pins,command=argv,output=dict(path=str(out),**before),decode_findings=F,registration=dict(required_parents=[D['intent']['id']]+[v['id'] for v in D['parents'].values()],gate='final-decoded',rule_version=policy['gates']['film']['final-decoded'],playback='independent exact full movie review still owed'))
    except MuxFailed:raise
    except Exception as e:raise MuxFailed(dict(format='lossless-mux-failure-2',phase=phase,status='FAIL_LOCAL_OUTPUT_MAY_EXIST_NOT_REGISTERED' if published else 'FAIL_NO_OUTPUT_PUBLISHED',reason=str(e)[:500],inputs=pin,tools=pins)) from e

def intent_from_snapshot(snapshot,ids,rate):
    """Ordinary runner metadata stage. The intent gains no authority from this
    generator: gate() independently reads actual current parents and approval."""
    need(type(rate) is int and rate in (24,48,60) and set(ids)==set(ROLES) and len(set(ids.values()))==len(ROLES),'exact nine unique role ids and play rate required')
    try:SM.snapshot_guard_refs(snapshot)
    except (ValueError,TypeError,KeyError) as e:raise Refused(str(e)) from e
    profile=visual_profile_from_kinds({r:(snapshot.get(ids[r]) or {}).get('kind') for r in PROP_VISUAL});need(profile!='ordinary-prop','whole-prop candidate requires separately approved full actor/scene/frame/semantic proof; not a legacy mux input');mode=mode_from_kinds({r:(snapshot.get(ids[r]) or {}).get('kind') for r in LS.KINDS});kinds=role_types(mode)
    refs={}
    for role,i in ids.items():
        a=snapshot.get(i) or {};need(a.get('kind')==kinds[role],'wrong snapshot role '+role);p=Path(a['path']);need(p.is_file() and not p.is_symlink(),'missing local role '+role);need(sha(steady(p))==a['sha256'],'changed role '+role);refs[role]=dict(id=i,version=a['version'],fingerprint=a['fingerprint'],sha256=a['sha256'])
    need(all(snapshot[i]['kind']=='code' for i in set(snapshot)-set(ids.values())),'unexpected non-code input')
    docs={k:json.loads(steady(Path(snapshot[i]['path']))) for k,i in ids.items() if k!='mix'};q=docs['render_request'];need(q.get('format')=='render-1' and str(rate) in q['rates'],'requested rate not in render request')
    I=dict(**mode,master=MASTER,rate=[rate,1],size=q['size'],roles=refs)
    # Source metadata check before any intent exists. Actual approved source
    # pixels/PCM/independent listening are still separately checked by gate().
    expected_rows(I,docs['motion'],docs['shots'],q,docs['render_candidate'],docs['rendered'],docs['sound_plan'],docs['sound_report'],docs['sound_master'],refs['mix']['sha256'])
    return I

REGISTRY=[dict(id='MUX-P01',family='master-mux',purpose='exact approved source/visual/PCM and master clock before any mux',applies_to=['studio'],inputs=['final-mux-intent-2','sound-master-1','render-1','rendered-2','sound-worker-report-1','sound-plan-2'],unit='master intent',tolerance='exact source hashes, frame clock and PCM samples',tolerance_source='internal lossless master contract',department='finishing',severity='blocking',checker='film/mux_worker.py',controls=['mux_worker:test_controls','mux_worker:test_metadata_intent','mux_worker:test_live_listening_no_waiver'],faults=['mux_worker:test_faults','mux_worker:test_sound_master_faults','mux_worker:test_no_source_approval'])]

if __name__=='__main__':
    try:
        args=sys.argv[1:]
        if len(args)==7 and args[0]=='verify-existing':
            import policy as PL
            current=Manifest(Path(args[1]),trust=Path(args[2]));I,rows,D=preflight(current,PL.POLICY,args[3],owner=True);exe=shutil.which('ffmpeg');probe=shutil.which('ffprobe');need(exe and probe,'actual decoder tools unavailable');_pins(exe,args[5],probe,args[6]);F=_verify_actual(current,I,D,Path(args[4]));_pins(exe,args[5],probe,args[6]);print(enc(dict(format='lossless-mux-decode-handoff-2',findings=F)).decode());sys.exit(0)
        need(len(args)==13 and args[0]=='intent','python film/mux_worker.py intent INPUTS.json OUTPUT.json RATE role=id (nine roles)');snapshot=json.loads(Path(args[1]).read_text());out=Path(args[2]);need(not out.exists(),'intent output already exists');ids={}
        for x in args[4:]:
            k,sep,v=x.partition('=');need(sep and k not in ids and v,'invalid or repeated role');ids[k]=v
        out.write_bytes(enc(intent_from_snapshot(snapshot,ids,int(args[3]))));print('metadata-only mux intent written; no media or approval')
    except Exception as e:print('REFUSED:',e);sys.exit(2)
