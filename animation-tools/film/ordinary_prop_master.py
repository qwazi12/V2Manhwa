"""Distinct ordinary-prop lossless internal mixed-master profile.
Actual source visual receipt, exact native rate and independently listened
source sound master required. No legacy rendered-2/film aliases. Future
signed media stage only, runtime qualification deliberately empty; no release.
"""
from pathlib import Path
from fractions import Fraction
from grey3d.motion3_clock import MotionClock
from types import MappingProxyType
import tempfile,shutil,sys,time,platform,os
import numpy as np
from finish import production_cels as PC,production_cel_worker as CW
from render import ordinary_prop_scene_bridge as B,ordinary_prop_proof as PP,raster_provenance as RPV,proof_on_record as RP
from film import ordinary_prop_visual_video as PVV,visual_video as VV,optical_master as OM,mux_coordinator as MC
from studio import media_authority as MA,signer as SG
from assets import historical_character_archive as HA
from motion import worker as W
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT/'film') not in sys.path:sys.path.insert(0,str(ROOT/'film'))
import mux_worker as MW,final_on_record as FIN,local_sound_mux as LS
INTENT='ordinary-prop-master-intent';MASTER='ordinary-prop-mixed-master';DECODED='ordinary-prop-master-decoded'
MODES=(INTENT,MASTER,DECODED);RULES='ordinary-prop-master-1';WORKER='film/ordinary_prop_master.py'
OWNER='ordinary-prop-master-owner';OWNER_RULE=OWNER+'-1'
INTENT_GATE='prop-master-intent';MASTER_GATE='prop-master-candidate';DECODE_GATE='prop-master-decoded'
PROFILE='MOV_COPY_VERIFIED_RGB_H264_PCM16_48K_STEREO'
# Only current independently qualified exact sandboxed codec modes; no
# enrollment, installed tool or caller-supplied certificate implies approval.
from studio.prop_codec_registry import QUALIFIED
MUX_LIVE={}
need=PC.need;wait=PC.wait
VISUAL_ROLES={'visual':B.RENDERED,'candidate':PP.CANDIDATE,'clip':PVV.MODE,'request':'renderrequest','motion':'motion','shots':'shot-plan','plan':'sound-plan'}
PROCEDURAL={'sound_master':'sound-master','report':'sound-worker-report','mix':'sound-worker-pcm'}
LOCAL={'sound_master':LS.KINDS['sound_master'],'report':LS.KINDS['sound_report'],'mix':LS.KINDS['mix']}

def declaration(mode,id,rate):
    need(mode in MODES and PC.AD.ident(id) and type(rate) is int and rate in (24,48,60),'exact distinct prop mixed-master declaration')
    return dict(id=id,kind=mode,path=id+'/'+('intent.json' if mode==INTENT else 'master.mov' if mode==MASTER else 'decoded.json'),fps=rate)

def roles(rec,selected,mode):
    g={}
    for i in selected:
        k=rec[i][1]['kind']
        if k!='code':g.setdefault(k,[]).append(i)
    base=set(VISUAL_ROLES.values());extra=set() if mode==INTENT else {INTENT} if mode==MASTER else {INTENT,MASTER}
    opts=[snd for snd in (PROCEDURAL,LOCAL) if set(g)==base|set(snd.values())|extra]
    need(len(opts)==1 and all(len(v)==1 for v in g.values()),'distinct exact prop visual receipt, clip, candidate, native clock and one complete sound profile; no mixed/legacy/guard-only roles')
    out={k:g[v][0] for k,v in dict(VISUAL_ROLES,**opts[0]).items()}
    if INTENT in extra:out['intent']=g[INTENT][0]
    if MASTER in extra:out['master']=g[MASTER][0]
    return out

def build_intent(rate,refs,visual,candidate,request,motion,shots,sound):
    """Pure exact source bridge, never a decoded or mux authorization."""
    need(set(refs)==set(VISUAL_ROLES)|set(PROCEDURAL) and all(refs[k]['kind']==v for k,v in VISUAL_ROLES.items()),'wrong exact prop master role pins')
    need(any(all(refs[k]['kind']==v for k,v in t.items()) for t in (PROCEDURAL,LOCAL)) and len({p['id'] for p in refs.values()})==len(refs),'mixed or aliased sound profile')
    need(visual['format']==B.RULES and visual['kind']==B.RENDERED and visual['authority']==B.VISUAL_AUTHORITY and visual['visual_profile']=='ordinary-prop' and visual['visual_only'] is True and visual['audio_verified'] is visual['final_decoded_master_verified'] is visual['production_release'] is False,'exact independently reviewed distinct visual-only receipt required')
    need(visual['inputs'][PP.CANDIDATE]==refs['candidate'] and visual['inputs']['renderrequest']==refs['request'] and visual['inputs']['motion']==refs['motion'] and visual['visuals'][str(rate)]==refs['clip'],'foreign exact visual receipt, candidate or rate clip')
    need(candidate['request']==refs['request'],'candidate belongs to another native render request')
    clock,expect=FIN.clock_records(motion,shots,request,rate);size,rows=PVV.roster(candidate,motion,shots,request,rate)
    need([(x['n'],x['i'],x['shot']) for x in rows]==expect,'foreign exact native mixed-master frame roster')
    N=clock.duration*48000;need(N.denominator==1 and 0<N<=512*1024*1024//4,'nonintegral or oversized mixed-master PCM duration')
    need(sound['local']==(refs['sound_master']['kind']==LOCAL['sound_master']) and all(sound[k]==refs[k] for k in ('report','plan','mix')) and PC.hx(sound['pcm_sha256']) and sound['samples_per_channel']==int(N) and sound['seconds_exact']==[clock.duration.numerator,clock.duration.denominator],'current exact source sound master/PCM clock differs')
    return dict(format=RULES,kind=INTENT,authority='EXACT_CURRENT_PROP_VISUAL_AND_APPROVED_SOUND_MUX_INTENT_ONLY',profile=PROFILE,roles=refs,rate=[rate,1],size=size,frames_n=len(rows),frames_sha256=PC.digest(rows),seconds_exact=[clock.duration.numerator,clock.duration.denominator],samples_per_channel=int(N),pcm_sha256=sound['pcm_sha256'],source_grant_sha256=visual['source_grant_sha256'],audio_verified=False,final_decoded_master_verified=False,production_release=False)

def declared_for(c,m,id,mode):
    o=HA.require_read_scope(m,c.project,id,WORKER,mode)
    need(o==declaration(mode,id,o['fps']),'foreign exact signed prop mixed-master declaration');return o

def sound_sibling_guards(project,rec,g,guards):
    # An existing sound-worker makes report and several PCM files in one
    # atomic stage. Only the report + actual mix are selected. Its exact
    # immutable effects/voice/descriptor siblings remain guard-only, never
    # alternate source inputs. Reject unrelated guard aliases at live replay.
    live={i for i in guards if rec[i][1]['kind']!='code'}
    pair={g['report'],g['mix']}
    producers=[st for st in project.get('stages',[]) if pair<={o['id'] for o in st.get('makes',[])}]
    if not producers:
        need(not live,'foreign non-code sound sibling guards');return
    need(len(producers)==1,'ambiguous producer of source mix/report')
    siblings={o['id']:o for o in producers[0]['makes'] if o['id'] not in pair}
    local=rec[g['mix']][1]['kind']==LOCAL['mix']
    want_count=2 if local else 3
    need(set(siblings)==live and len(live)==want_count,'exact current sound worker sibling guards required')
    kinds=[rec[i][1]['kind'] for i in live]
    need(kinds.count(LOCAL['mix'] if local else PROCEDURAL['mix'])==2 and (local or kinds.count('soundtrack')==1),'foreign current sound worker sibling kind')
    need(all(rec[i][1]['kind']==siblings[i]['kind'] for i in live),'foreign exact declared sound sibling')
    for i in live:
        a=rec[i][1];need(not a['draft'],'draft exact sound worker sibling')
def prepare(c,m,rec,selected,guards,o,mode):
    MA.active(mode);need(o==declaration(mode,o['id'],o['fps']),'wrong exact mixed-master output');g=roles(rec,selected,mode);sound_sibling_guards(c.project,rec,g,guards)
    PC.approved(c,m,[*selected,*guards]);a=rec[g['visual']][1]
    HA.require_read_scope(m,c.project,g['visual'],B.WORKER,B.RENDERED);B.live_gate(m,rec,g['visual'],'scene-rendered',B.RULES,['OPS-03'])
    # exact current live independent actor and whole visual story review;
    # prior approved visual-only descriptor cannot be copied onto other source.
    from render import ordinary_prop_visual_story_review as SR
    B.sequence_guard(m,a);SR.guard_id(m,a)
    HA.require_read_scope(m,c.project,g['clip'],PVV.WORKER,PVV.MODE);B.live_gate(m,rec,g['clip'],'delivered',PVV.RULES,['PVV-01'])
    need({g['candidate'],g['request'],g['motion'],g['clip']}<=set(PC.selected(a)) and {g['candidate'],g['motion'],g['shots']}<=set(PC.selected(rec[g['clip']][1])),'foreign exact selected visual/clip/native sources')
    rd=lambda k:RPV.jd(rec,g[k]);refs={k:PC.pin(rec[g[k]][1]) for k in set(VISUAL_ROLES)|set(PROCEDURAL)}
    visual,candidate,request,motion,shots=[rd(k) for k in ('visual','candidate','request','motion','shots')]
    need(m.source_ok() and visual['source_grant_sha256']==PC.digest(m.d['source']),'current original source grant differs')
    v=MotionClock.from_motion(motion);N=v.duration*48000;need(N.denominator==1,'nonintegral source PCM clock')
    clk=dict(samples_per_channel=int(N),seconds_exact=[v.duration.numerator,v.duration.denominator])
    # Pure shared exact source sound-master role rederivation; not an
    # optical/legacy picture adapter. The current sound gate is independently
    # replayed against actual source PCM/listening only under signed scope.
    ss=OM.sound_scope(rec,g['sound_master'],clk,g['motion'],g['shots'])
    need(all(ss[k]==g[k] for k in ('report','mix','plan')) and {g[k] for k in ('motion','shots','report','plan','mix')}<=m._all_upstream(g['sound_master']),'foreign exact current sound master source roles')
    from studio.policy import POLICY
    MW.live_master(m,POLICY,g['sound_master'],g['report'])
    snd=dict(local=ss['local'],**{k:refs[k] for k in ('report','plan','mix')},pcm_sha256=ss['pcm_sha256'],**clk)
    d=build_intent(o['fps'],refs,visual,candidate,request,motion,shots,snd)
    if mode!=INTENT:
        i=g['intent'];declared_for(c,m,i,INTENT);old=rec[i][1]
        need(set(PC.selected(old))-{k for k in PC.selected(old) if rec[k][1]['kind']=='code'}=={p['id'] for p in refs.values()} and PC.same(rd('intent'),d),'stale or foreign exact signed current mixed-master intent')
        from studio.art_terminal_verifier import signed
        try:signed(m,old,OWNER,OWNER_RULE,'owner')
        except Exception as e:raise PC.Hold('exact current owner approval of distinct mixed-master intent missing') from e
    if mode==DECODED:
        i=g['master'];a=rec[i][1];declared_for(c,m,i,MASTER);B.live_gate(m,rec,i,MASTER_GATE,RULES,['OPM-02'])
        need({p['id'] for p in refs.values()}|{g['intent']}=={j for j in PC.selected(a) if rec[j][1]['kind']!='code'},'mixed-master candidate selected source lineage differs')
    return d,g,candidate

def command(intent,clip,mix,out,exe):
    """Lossless remux existing already decoded RGB video, never re-render,
    adjust frame rate, resample, truncate, pad or change source narration."""
    need(intent['format']==RULES and intent['kind']==INTENT and intent['profile']==PROFILE and intent['final_decoded_master_verified'] is False and Path(out).suffix=='.mov','wrong exact distinct mixed-master command')
    return [str(exe),'-nostdin','-v','error','-n','-protocol_whitelist','file,pipe','-i',str(clip),'-i',str(mix),'-map','0:v:0','-map','1:a:0','-sn','-dn','-map_metadata','-1','-map_chapters','-1','-c:v','copy','-video_track_timescale','24000','-c:a','pcm_s16le','-f','mov',str(out)]

def qualify(mode):
    """Future actual signed local sandboxed codec backend only. No launch from
    a binary path alone or a fixture qualification."""
    need(mode in (MASTER,DECODED),'not actual codec mode');MA.active(mode)
    tools=MA.isolated_child_scope(mode)['tools'];need(type(tools) is dict and set(tools)=={'ffmpeg','ffprobe'},'actual signed codec tool pins missing')
    scope=dict(mode=mode,tools=tools,host=dict(system=platform.system(),machine=platform.machine()),supervisor_sha256=W.sha(Path(VV.__file__).read_bytes()),code_sha256=W.sha(Path(__file__).read_bytes()))
    wait(QUALIFIED.get(PC.digest(scope))==scope,'no independently qualified enrolled exact prop mixed-master codec runtime')
    return MC.tool_pins(tools)

def audio_clock(stream,frames,N):
    """Pure actual decoded sample clock and stream metadata validation."""
    need(stream['codec_type']=='audio' and stream['codec_name']=='pcm_s16le' and int(stream['sample_rate'])==48000 and stream['channels']==2 and Fraction(stream['time_base'])==Fraction(1,48000) and stream['start_pts']==0 and stream['duration_ts']==N,'wrong exact decoded stereo PCM stream/clock')
    n=0
    for q in frames:
        k=q['nb_samples'];need(q.get('media_type')=='audio' and type(q['pts']) is type(q['best_effort_timestamp']) is type(k) is int and q['pts']==q['best_effort_timestamp']==n and k>0,'missing, repeated, late or reordered decoded audio timestamp')
        n+=k
    need(n==N,'decoded audio sample clock differs from exact native duration');return n

def decoded_scope(intent,rows,streams,video_pts,video_hashes,audio_pts,decoded_pcm,source_pcm,identity,*,local_voice=None):
    """Pure independently decoded stream/PTS/RGB/PCM equality kernels.
    Actual live process witness required separately; arrays here convey no
    production authority. Exact source/decoded PCM and RGB, no tolerance."""
    need(intent['kind']==INTENT and intent['format']==RULES and intent['profile']==PROFILE and len(rows)==intent['frames_n'] and PC.digest(rows)==intent['frames_sha256'],'wrong exact mixed-master intent/decoded source roster')
    need(type(streams) is list and len(streams)==2,'exactly one visual and one audio stream, no attachments or foreign streams')
    vs=[s for s in streams if s['codec_type']=='video'];au=[s for s in streams if s['codec_type']=='audio'];need(len(vs)==len(au)==1,'wrong exact mixed-master stream types')
    v=vs[0];need(v.get('sample_aspect_ratio') in (None,'N/A','1:1') and v.get('field_order') in (None,'unknown','progressive') and not (v.get('disposition') or {}).get('attached_pic') and not (v.get('tags') or {}).get('rotate') and not any('Display Matrix' in str(x.get('side_data_type','')) or 'rotation' in x for x in v.get('side_data_list',[])),'foreign video aspect/interlace/display transform')
    rate=intent['rate'][0];need(Fraction(len(rows),rate)==Fraction(intent['samples_per_channel'],48000)==Fraction(*intent['seconds_exact']),'exact decoded audio/video native durations differ');VV.verify_records(vs,video_hashes,intent['size'],rate,rows);VV.verify_pts(video_pts,rate,len(rows))
    N=intent['samples_per_channel'];need(audio_clock(au[0],audio_pts,N)==N,'audio native clock differs')
    need(W.sha(source_pcm.tobytes())==intent['pcm_sha256'],'actual approved source PCM changed')
    actual,blocks=FIN.pcm_identity(source_pcm,decoded_pcm,N)
    if intent['roles']['sound_master']['kind']==LOCAL['sound_master']:
        wait(local_voice is not None,'exact protected original local narration proof missing');LS.verify_protected(decoded_pcm,local_voice,N)
    else:need(local_voice is None,'mixed sound profile')
    need(W.sha(decoded_pcm.tobytes())==intent['pcm_sha256'] and PC.hx(identity['sha256']) and type(identity['bytes']) is int and identity['bytes']>0,'actual mixed-master decoded identity differs')
    return dict(master_identity=identity,rate=intent['rate'],size=intent['size'],frames=len(rows),frame_hashes_sha256=PC.digest([[str(a),str(b),z,h] for a,b,z,h in video_hashes]),video_pts_sha256=PC.digest(video_pts),audio_pts_sha256=PC.digest(audio_pts),samples_per_channel=actual,audio_blocks=blocks,pcm_sha256=intent['pcm_sha256'],seconds_exact=intent['seconds_exact'],exact_sync=True,authority='DECODED_RECORD_NUMERICAL_EQUALITY_ONLY_NO_STANDALONE_AUTHORITY')

def copy_exact(src,dst,pin):
    # Future only, inside explicitly qualified signed private codec stage.
    need(src.resolve()==src and src.is_file() and not src.is_symlink() and MW._file_identity(src)['sha256']==pin['sha256'],'actual current source file changed')
    before=MW._file_identity(src)
    with src.open('rb') as f,dst.open('xb') as q:shutil.copyfileobj(f,q,4*1024*1024)
    need(MW._file_identity(src)==before==MW._file_identity(dst),'private isolated source copy differs')
    return before

def current_pcm(rec,g,d,m):
    # Current source sound PCM only; no generated music, voice or other source.
    p=rec[g['mix']][0];need(p.resolve()==p and p.stat().st_size<=512*1024*1024 and MW._file_identity(p)['sha256']==d['roles']['mix']['sha256'],'actual approved PCM source changed')
    a,h=FIN.pcm_wav(p);need(a.shape==(d['samples_per_channel'],2) and h==d['pcm_sha256'] and MW._file_identity(p)['sha256']==d['roles']['mix']['sha256'],'actual approved PCM sound master bytes/clock differ')
    local=LS.protected_voice(m,RPV.jd(rec,g['report'])) if d['roles']['sound_master']['kind']==LOCAL['sound_master'] else None
    return a,local

def readback(c,m,rec,g,intent,candidate,tools,deadline):
    """Future independent decode-only stage. Each decoder is a bounded,
    isolated process with exact approved tool paths and only private files."""
    MA.active(DECODED);movie=rec[g['master']][0];pin=PC.pin(rec[g['master']][1]);identity=MW._file_identity(movie);need(identity['sha256']==pin['sha256'],'foreign actual registered mixed-master bytes')
    pcm,local=current_pcm(rec,g,intent,m);rows=candidate['rates'][str(intent['rate'][0])]
    with tempfile.TemporaryDirectory(prefix='prop-master-decode-') as tmp:
        p=Path(tmp).resolve();dst=p/'master.mov';copy_exact(movie,dst,pin)
        ffprobe=tools['ffprobe']['path'];ffmpeg=tools['ffmpeg']['path']
        def probe(args):return RP.json_bytes(VV.isolated([ffprobe,'-v','error','-protocol_whitelist','file,pipe',*args,'-of','json',str(dst)],p,tools,deadline,mode=DECODED))
        d=probe(['-show_streams']);streams=d['streams']
        v=probe(['-select_streams','v:0','-show_frames','-show_entries','frame=media_type,pts,best_effort_timestamp,duration'])['frames']
        a=probe(['-select_streams','a:0','-show_frames','-show_entries','frame=media_type,pts,best_effort_timestamp,nb_samples'])['frames']
        h=VV.isolated([ffmpeg,'-nostdin','-v','error','-copyts','-noautorotate','-protocol_whitelist','file,pipe','-i',str(dst),'-map','0:v:0','-an','-sn','-dn','-fps_mode','passthrough','-c:v','rawvideo','-pix_fmt','bgr24','-threads','1','-f','framehash','-hash','sha256','-'],p,tools,deadline,mode=DECODED)
        audio=p/'decoded.pcm'
        VV.isolated([ffmpeg,'-nostdin','-v','error','-n','-protocol_whitelist','file,pipe','-i',str(dst),'-map','0:a:0','-vn','-sn','-dn','-c:a','pcm_s16le','-f','s16le',str(audio)],p,tools,deadline,mode=DECODED)
        need(audio.resolve()==audio and audio.is_file() and audio.stat().st_nlink==1 and audio.stat().st_size==intent['samples_per_channel']*4<=512*1024*1024,'actual decoded PCM size differs')
        pcm_bytes=RP.safe_bytes(audio,512*1024*1024);actual=np.frombuffer(pcm_bytes,dtype='<i2').reshape(-1,2)
        f=decoded_scope(intent,rows,streams,v,VV.parse_framehash(h),a,actual,pcm,identity,local_voice=local)
        need(MW._file_identity(dst)==identity==MW._file_identity(movie),'movie changed during independent actual decode')
    MA.active(DECODED);qualify(DECODED)
    return dict(format=RULES,kind=DECODED,master=pin,intent=PC.pin(rec[g['intent']][1]),roles=intent['roles'],measurement=f,authority='ACTUAL_INDEPENDENT_DECODED_PROP_MIXED_MASTER_TECHNICAL_ONLY',production_release=False,owner_release=False)

def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False,timeout=1800):
    need(approved_media is True and mode in MODES,'explicit actual signed distinct mixed-master source/media scope required');MA.active(mode);MA.require(m,project,mode,declared);need(declared==declaration(mode,declared['id'],declared['fps']),'foreign exact mixed-master output')
    # No private media read, hash or codec launch until actual mode is qualified.
    tools=qualify(mode) if mode!=INTENT else None
    need(type(timeout) in (int,float) and 0<timeout<=1800,'bounded actual mixed-master codec timeout')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);d,g,candidate=prepare(c,live,rec,selected,guards,declared,mode)
    if mode==MASTER:
        clip=rec[g['clip']][0];mix=rec[g['mix']][0];current_pcm(rec,g,d,live);deadline=time.monotonic()+timeout
        out=MC.target(p,declared);MC.create_parent(p,out)
        with tempfile.TemporaryDirectory(prefix='prop-mixed-master-') as tmp:
            private=Path(tmp).resolve();v=private/'source.mov';a=private/'source.wav';file=private/'master.mov'
            ci=copy_exact(clip,v,d['roles']['clip']);ai=copy_exact(mix,a,d['roles']['mix'])
            VV.isolated(command(d,v,a,file,tools['ffmpeg']['path']),private,tools,deadline,mode=MASTER)
            fid=MW._file_identity(file);need(MW._file_identity(v)==ci and MW._file_identity(a)==ai,'actual isolated source changed')
            MA.active(MASTER);qualify(MASTER);CW.snapshot_same(live,c,rec,selected,guards)
            with file.open('rb') as f,out.open('xb') as b:shutil.copyfileobj(f,b,4*1024*1024)
        MC.assert_only(p,out);need(MW._file_identity(out)==fid,'published actual mixed-master candidate differs')
        MUX_LIVE[(str(Path(live.path).resolve()),fid['sha256'])]=dict(intent_sha256=PC.digest(d),clip=ci,mix=ai,tools_sha256=PC.digest(tools),identity=fid)
        return MC.result(mode,rec,selected,guards,declared,fid)
    if mode==DECODED:d=readback(c,live,rec,g,d,candidate,tools,time.monotonic()+timeout)
    CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});CW.snapshot_same(live,c,rec,selected,guards);need(W.sha((p/declared['path']).read_bytes())==W.sha(raw),'actual mixed-master scope changed during staging')
    return dict(format=RULES,mode=mode,output={**declared,'sha256':W.sha(raw)},production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule={INTENT:'OPM-01',MASTER:'OPM-02',DECODED:'OPM-03'}[mode]
    def f(v,msg):return [dict(rule=rule,verdict=v,entity=c.id,unit='prop-mixed-master',units=[c.id] if v=='PASS' else [],missing=[c.id] if v!='PASS' else [],observed=str(msg)[:300],expected='actual exact independent prop visual-only receipt + approved sound source/master and independently decoded RGB/PTS/PCM; no release',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker=WORKER,checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))]
    try:
        MA.active(mode);o=declared_for(c,c.m,c.id,mode);tools=qualify(mode) if mode!=INTENT else None
        full=PC.exact(c.m,c,c.id);rec={i:r for i,r in full.items() if i!=c.id};d,g,cand=prepare(c,c.m,rec,PC.selected(a),PC.guarded(a),o,mode)
        need(not a['draft'],'draft exact actual mixed-master artifact')
        if mode==MASTER:
            identity=MW._file_identity(c.file);need(identity['sha256']==a['sha256'],'actual registered mixed candidate changed')
            b=MUX_LIVE.get((str(Path(c.m.path).resolve()),identity['sha256']))
            wait(b and b['intent_sha256']==PC.digest(d) and b['identity']==identity and b['tools_sha256']==PC.digest(tools),'actual independently qualified isolated mixed-master process witness missing')
            need(b['clip']['sha256']==d['roles']['clip']['sha256'] and b['mix']['sha256']==d['roles']['mix']['sha256'],'actual process sources differ')
            text='actual isolated exact source remux candidate only; final independent decode still required'
        elif mode==DECODED:
            # Independent replay of decode-only verification, never trust
            # the candidate producer or a standalone metadata result.
            want=readback(c,c.m,rec,g,d,cand,tools,time.monotonic()+1800)
            need(PC.same(want,RPV.jd(full,c.id)),'actual independently decoded mixed-master evidence changed')
            text='all exact current actual decoded RGB/PTS, native audio timestamps, stereo PCM and duration/sync; final scoped audiovisual playback/release still required'
        else:
            need(PC.same(d,RPV.jd(full,c.id)),'exact current prop mixed-master intent changed')
            text='exact approved visual-only receipt + independently listened source sound and native rate intent only'
        need(PC.exact(c.m,c,c.id)==full,'actual mixed-master exact current source closure changed');return f('PASS',text)
    except (PC.Hold,HA.Hold,MA.Refused) as e:return f('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return f('FAIL',e)

REGISTRY=[dict(id=r,family='ordinary-prop-mixed-master',department='render',purpose=p,applies_to=['studio'],inputs=list(MODES)+list(VISUAL_ROLES.values()),unit='prop-mixed-master',tolerance='exact verified native source RGB frame hashes, clocks and independently approved PCM samples; no generic release alias',tolerance_source='current independent actual visual-only source and listened master plus independently qualified isolated codec/decode',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='current actual independently enrolled encoder/decoder and authorized private media absent',faults=['f_ordinary_prop_master:test_source_role_faults','f_ordinary_prop_master:test_wrong_actual_decode_video_audio_sync','f_ordinary_prop_master:test_wrong_local_narration_or_scope_refused','f_ordinary_prop_master:test_no_private_media_or_codec_without_authority']) for r,p in [('OPM-01','exact current visual and sound mixed-master intent'),('OPM-02','actual current isolated prop-only master candidate'),('OPM-03','actual independent decoded full native RGB/PCM clock and sample evidence')]]
