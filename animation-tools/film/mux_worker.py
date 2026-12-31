"""Lossless internal master mux planning. No subprocess/media writes here.

Exact owner-approved mux intent and current native/visual/audio approved inputs
are prerequisites. Output is a trusted FFmpeg argv plan only. Actual encoding,
frame/PTS/PCM verification, listening/playback and delivery are separately gated.
MOV: lossless libx264rgb RGB24 + 48k stereo PCM16. No AAC, resizing, resampling,
shortest truncation, frame duplication, music or metadata-injected streams.
"""
import hashlib,json,sys,os
from fractions import Fraction
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1]
for d in ('studio','render','gates','narration','finish','grey3d'):
    if str(ROOT/d) not in sys.path:sys.path.insert(0,str(ROOT/d))
from rendered import steady
from motion3_clock import MotionClock
import request as RQ
import align as AL
import bloodshot_layers as BL
import wave,io
FORMAT='final-mux-intent-1'; RULES=VERSION='lossless-mux-plan-1'
MASTER='MOV_LIBX264RGB_LOSSLESS_PCM16_48K_STEREO'; ROLES={'motion':'motion','shots':'data','render_request':'renderrequest','render_candidate':'bloodshot-render-candidate','rendered':'rendered','sound_plan':'sound-plan','sound_report':'sound-worker-report','mix':'sound-worker-pcm'}
class Refused(ValueError):pass

def need(ok,text):
    if not ok:raise Refused(text)
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(o):return json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def name(m,i):
    a=m.d['artifacts'][i];return dict(id=i,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'])
def read(m,i):return BL.read_file(m,i)

def expected_rows(intent,motion,shots,request,candidate,visual,sound_plan,sound_report,mix_sha):
    """Pure typed cross-contract rederivation. Does not claim media exists.
    Independently verified bytes and approvals are required at plan_on_record."""
    need(intent.get('format')==FORMAT and intent.get('master')==MASTER,'unsupported mux format/profile');r=intent.get('rate');size=intent.get('size')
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
    need(sound_report.get('format')=='sound-worker-report-1' and sound_report.get('authority')=='DRAFT_PROCEDURAL_EFFECTS_NO_MUSIC_NO_SPEECH_GENERATION_NO_RELEASE' and sound_report.get('status')=='NEEDS REVIEW' and sound_report.get('unresolved')==[] and not any(x.get('verdict')=='FAIL' for x in sound_report.get('soundtrack_findings',[])),'unresolved or failed sound evidence')
    need(sound_report.get('samples_per_channel')==pcm and sound_report.get('sample_rate')==48000 and sound_report.get('channels')==2 and sound_report.get('rates')==[24,48,60] and sound_report.get('plan_sha256')==sha(enc(sound_plan)),'sound report exact clock/plan differs')
    mix=sound_report['stems']['mix'];need(mix['path']=='mix.wav' and mix['sha256']==mix_sha,'approved actual mix differs from sound report')
    return out,pcm,mix['pcm_sha256']

def safe_path(base,relative):
    need(isinstance(relative,str) and not Path(relative).is_absolute() and '..' not in Path(relative).parts,'unsafe frame path');p=base.resolve()
    for part in Path(relative).parts:
        p=p/part;need(not p.is_symlink(),'frame path traverses symlink')
    real=p.resolve();need(base.resolve() in real.parents and p.is_file(),'frame path missing/escapes receipt');return p

def preflight(m,policy,intent_id,owner=True):
    """No machine result is promoted. Validate exact registered source/parent
    graph and actual PNG/PCM bytes (read only). Missing art/voice stays blocked."""
    need(m.source_ok(),'source permission missing');a=m.d['artifacts'].get(intent_id) or {};need(a.get('kind')=='final-mux-intent','wrong intent kind');I=json.loads(read(m,intent_id));refs=I.get('roles') or {};need(set(refs)==set(ROLES),'missing/extra mux roles');A=m.d['artifacts'];ids={r:v['id'] for r,v in refs.items()};need(len(set(ids.values()))==len(ids),'role alias');par={p['id']:p for p in a['parents']};need(set(ids.values())<=set(par) and all(A[i]['kind']=='code' for i in set(par)-set(ids.values())),'intent lacks exact role inputs or has foreign non-code input')
    need(all(all(A[i][k]==p[k] for k in ('sha256','version','fp')) for i,p in par.items()),'stale intent parent snapshot')
    for r,i in ids.items():
        need(A[i]['kind']==ROLES[r] and refs[r]==name(m,i) and all(A[i][k]==par[i][k] for k in ('sha256','version','fp')),'stale/foreign mux role '+r)
        need(not m.problems([i],policy),'blocked mux role '+r)
    if owner:
        need('master-mux' in RQ.gates_for(policy,a['kind'])[0] and policy.get('human',{}).get('master-mux')=='owner','explicit mux owner gate missing');need(not m.problems([intent_id],policy),'mux intent not approved')
    D={r:json.loads(read(m,i)) for r,i in ids.items() if r!='mix'};q=D['render_request'];candidate=D['render_candidate'];report=D['sound_report'];P=D['sound_plan'];motion=D['motion']
    need(D['shots'].get('format')=='shots-1' and q['inputs']['movement']['id']==ids['motion'] and q['inputs']['movement']['sha256']==A[ids['motion']]['sha256'],'wrong exact movement/shot lineage')
    need(candidate['request']['request_id']==ids['render_request'] and candidate['request']['request_sha256']==A[ids['render_request']]['sha256'] and candidate['request']['request_fp']==A[ids['render_request']]['fp'] and candidate['request']['source_sha256']==sha(enc(m.d['source'])),'candidate other request')
    need(ids['render_candidate'] in m._upstream(ids['rendered']) and ids['render_request'] in m._upstream(ids['render_candidate']),'independent visual direct lineage incomplete')
    need(P['motion']['sha256']==A[ids['motion']]['sha256'] and report['motion_sha256']==A[ids['motion']]['sha256'] and report['input_sha256'].get(ids['sound_plan'])==A[ids['sound_plan']]['sha256'] and report['input_sha256'].get(ids['shots'])==A[ids['shots']]['sha256'],'audio source/motion/shot lineage differs')
    need(ids['motion'] in m._upstream(ids['sound_plan']) and ids['shots'] in m._upstream(ids['sound_plan']) and ids['sound_plan'] in m._upstream(ids['sound_report']) and ids['sound_plan'] in m._upstream(ids['mix']),'sound plan/stem lineage incomplete')
    rows,N,pcm_sha=expected_rows(I,motion,D['shots'],q,candidate,D['rendered'],P,report,A[ids['mix']]['sha256'])
    base=Path(m.file(ids['render_candidate'])).resolve().parent;visbase=Path(m.file(ids['rendered'])).resolve().parent; W,H=I['size'];r=str(I['rate'][0]);need({p.name for p in (base/r).iterdir()}=={f'f{x["n"]}.png' for x in rows},'extra/missing source frame files')
    for row in rows:
        p=safe_path(base,row['candidate_path']);v=safe_path(visbase,row['reviewed_image_path']);b=steady(p);need(sha(b)==row['image_sha256'] and sha(steady(v))==row['image_sha256'],'source frame bytes changed');im=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_UNCHANGED);need(im is not None and im.dtype==np.uint8 and im.shape==(H,W,3) and sha(im.tobytes())==row['decoded_bgr_sha256'],'source decoded frame changed')
    b=read(m,ids['mix']);need(AL.wav_duration(b)==Fraction(N,48000),'actual PCM duration differs')
    with wave.open(io.BytesIO(b),'rb') as f:
        need(f.getframerate()==48000 and f.getnchannels()==2 and f.getsampwidth()==2 and f.getnframes()==N,'mix not exact stereo PCM16 48k');pcm=f.readframes(N)
    need(sha(pcm)==pcm_sha,'actual decoded PCM differs');return I,rows,dict(frames_dir=str(base/r),mix_path=str(m.file(ids['mix']).resolve()),samples_per_channel=N,pcm_sha256=pcm_sha,intent=name(m,intent_id),parents=refs)

def command(I,frames_dir,mix_path,out,exe,exe_sha):
    """Generate exact command; do not run it. Caller pins installed executable."""
    need(I.get('master')==MASTER,'wrong master profile');r=I['rate'][0];need(r in (24,48,60),'wrong rate');p=Path(out).absolute();need(p.suffix.lower()=='.mov' and not p.exists(),'fresh MOV path required');e=Path(exe).resolve();need(e.is_file() and os.access(e,os.X_OK) and sha(steady(e))==exe_sha,'unverified FFmpeg executable')
    return [str(e),'-nostdin','-v','error','-n','-framerate',str(r),'-start_number','0','-i',str(Path(frames_dir)/'f%d.png'),'-i',str(mix_path),'-map','0:v:0','-map','1:a:0','-map_metadata','-1','-map_chapters','-1','-c:v','libx264rgb','-crf','0','-preset','medium','-pix_fmt','rgb24','-fps_mode','passthrough','-video_track_timescale','24000','-c:a','pcm_s16le','-f','mov',str(p)]

def plan_on_record(m,policy,intent_id,out,exe,exe_sha):
    I,rows,D=preflight(m,policy,intent_id,owner=True);return dict(format=VERSION,authority='COMMAND_PLAN_ONLY_NO_ENCODING_OR_RELEASE',input=D,rate=I['rate'],size=I['size'],frames=rows,argv=command(I,D['frames_dir'],D['mix_path'],out,exe,exe_sha),exe_sha256=exe_sha,expected_output='LOSSLESS_MASTER_PENDING_ACTUAL_DECODE_PTS_PCM_QA')

def gate(c):
    try:
        import policy as PL
        I,rows,D=preflight(c.m,PL.POLICY,c.id,owner=False);return [dict(rule='MUX-P01',verdict='PASS',shot='all',frames=None,observed=f'{len(rows)} exact approved visual frames, {D["samples_per_channel"]} PCM samples/channel; master plan only',expected='exact registered current visual/source/sound and clock')]
    except Exception as x:return [dict(rule='MUX-P01',verdict='FAIL',shot='all',frames=None,observed=str(x)[:500],expected='exact registered approved visual/source/sound and clock')]

def intent_from_snapshot(snapshot,ids,rate):
    """Ordinary runner metadata stage. The intent gains no authority from this
    generator: gate() independently reads actual current parents and approval."""
    need(type(rate) is int and rate in (24,48,60) and set(ids)==set(ROLES) and len(set(ids.values()))==len(ROLES),'exact eight unique role ids and play rate required')
    refs={}
    for role,i in ids.items():
        a=snapshot.get(i) or {};need(a.get('kind')==ROLES[role],'wrong snapshot role '+role);p=Path(a['path']);need(p.is_file() and not p.is_symlink(),'missing local role '+role);need(sha(steady(p))==a['sha256'],'changed role '+role);refs[role]=dict(id=i,version=a['version'],fingerprint=a['fingerprint'],sha256=a['sha256'])
    need(all(snapshot[i]['kind']=='code' for i in set(snapshot)-set(ids.values())),'unexpected non-code input')
    q=json.loads(steady(Path(snapshot[ids['render_request']]['path'])));need(q.get('format')=='render-1' and str(rate) in q['rates'],'requested rate not in render request')
    return dict(format=FORMAT,master=MASTER,rate=[rate,1],size=q['size'],roles=refs)

REGISTRY=[dict(id='MUX-P01',family='master-mux',purpose='exact approved source/visual/PCM and master clock before any mux',applies_to=['studio'],inputs=['final-mux-intent-1','render-1','rendered-2','sound-worker-report-1','sound-plan-2'],unit='master intent',tolerance='exact source hashes, frame clock and PCM samples',tolerance_source='internal lossless master contract',department='finishing',severity='blocking',checker='film/mux_worker.py',controls=['mux_worker:test_controls','mux_worker:test_metadata_intent'],faults=['mux_worker:test_faults','mux_worker:test_no_source_approval'])]

if __name__=='__main__':
    try:
        args=sys.argv[1:];need(len(args)==12 and args[0]=='intent','python film/mux_worker.py intent INPUTS.json OUTPUT.json RATE role=id (eight roles)');snapshot=json.loads(Path(args[1]).read_text());out=Path(args[2]);need(not out.exists(),'intent output already exists');ids={}
        for x in args[4:]:
            k,sep,v=x.partition('=');need(sep and k not in ids and v,'invalid or repeated role');ids[k]=v
        out.write_bytes(enc(intent_from_snapshot(snapshot,ids,int(args[3]))));print('metadata-only mux intent written; no media or approval')
    except Exception as e:print('REFUSED:',e);sys.exit(2)
