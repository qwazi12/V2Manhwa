"""Signed internal visual-only lossless clip; exact independent framehash and PTS.
No audio, no semantic approval, no direct CLI. Legacy delivery gate unchanged.
"""
import hashlib,json,math,os,platform,re,signal,subprocess,tempfile,time
from fractions import Fraction
from studio import role_output as RO
from pathlib import Path
from film import mux_coordinator as MC,final_on_record as FIN
from finish import production_cels as PC,production_cel_worker as CW
from render import proof_on_record as RPO
from studio import media_authority as MA
MODE='visual-video';RULES='visual-video-1'
SANDBOX=Path('/usr/bin/sandbox-exec')
MAX_FRAMES=172800
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def declaration(o):
    need(isinstance(o,dict) and type(o.get('fps')) is int and o['fps'] in (24,48,60) and PC.AD.ident(o.get('id')) and RO.matches(o,dict(id=o['id'],kind='video',path=f"visual-{o['fps']}.mov",fps=o['fps'])),'exact visual-only output declaration')
    return o
def roles(rec,ids):
    got={rec[i][1]['kind']:i for i in ids}
    need(len(got)==len(ids)==3 and set(got)=={'bloodshot-render-candidate','motion','shot-plan'},'exact candidate, motion, shot-plan selected roles')
    return got
def roster(C,M,S,Q,rate):
    _,expected=FIN.clock_records(M,S,Q,rate)
    N=len(expected);size=Q['size'];need(0<N<=MAX_FRAMES and C.get('format')==RPO.FORMAT and C.get('size')==size,'candidate roster/canvas invalid')
    rows=C['rates'][str(rate)];need(len(rows)==N,'missing or surplus native frames')
    # FIN.clock_records returns native n,i,shot tuples.
    for row,(n,i,s) in zip(rows,expected):
        need(type(row['n']) is int and type(row['i']) is int and (row['n'],row['i'],row['shot'])==(n,i,s) and row['path']==f'{rate}/f{n}.png' and row['time']==[Fraction(n,rate).numerator,Fraction(n,rate).denominator] and row['t_ns']==n*10**9//rate and [row['width'],row['height']]==size and RPO.validhex(row['image_sha256']) and RPO.validhex(row['decoded_bgr_sha256']),'foreign or misordered native candidate frame')
    return size,rows
def scope(c,m,rec,ids,rate,guard_ids=()):
    r=roles(rec,ids);read=lambda i:RPO.json_bytes(rec[i][0].read_bytes())
    ci=r['bloodshot-render-candidate'];C=read(ci);A=rec[ci][1]
    req=[i for i in PC.selected(A) if rec[i][1]['kind']=='renderrequest'];need(len(req)==1,'candidate exact direct request required')
    Q=read(req[0]);need(Q['inputs']['movement']['id']==r['motion'] and r['motion'] in PC.selected(rec[r['shot-plan']][1]),'request motion/shot role mismatch')
    PC.approved(c,m,[*ids,*guard_ids]);size,rows=roster(C,read(r['motion']),read(r['shot-plan']),Q,rate)
    base=rec[ci][0].parent;folder=base/str(rate)
    need(folder.resolve()==folder and {p.name for p in folder.iterdir()}=={f'f{n}.png' for n in range(len(rows))},'candidate frame directory roster differs')
    return size,rows,folder
def source(folder,row,size):
    p=folder/f"f{row['n']}.png";need(p.resolve()==p and p.is_file() and not p.is_symlink(),'unsafe actual frame')
    b=RPO.safe_bytes(p,RPO.MAX_PNG);need(sha(b)==row['image_sha256'] and len(b)==row['bytes'],'candidate frame bytes changed')
    a=RPO.decode_png(b,size,'frame');need(a.shape[2]==3 and sha(a.tobytes())==row['decoded_bgr_sha256'],'actual candidate RGB differs')
    return b
def verify_records(streams,hashes,size,rate,rows):
    need(len(streams)==1,'visual clip must contain exactly one video stream and no audio/subtitles/data')
    s=streams[0];need(s['codec_type']=='video' and s['codec_name']=='h264' and s['pix_fmt'] in ('gbrp','rgb24') and [s['width'],s['height']]==size and Fraction(s['avg_frame_rate'])==rate and Fraction(s['r_frame_rate'])==rate and int(s['start_pts'])==0 and Fraction(s['time_base'])==Fraction(1,24000) and int(s['duration_ts'])==len(rows)*24000//rate,'visual stream codec/clock/canvas mismatch')
    need(len(hashes)==len(rows),'visual decoded frame count differs')
    for n,(h,row) in enumerate(zip(hashes,rows)):
        pts,duration,z,pixelsha=h
        need(pts==Fraction(n,rate) and duration==Fraction(1,rate) and z==size[0]*size[1]*3 and pixelsha==row['decoded_bgr_sha256'],'decoded RGB/PTS/order differs at frame '+str(n))
def verify_pts(frames,rate,N):
    need(len(frames)==N,'actual decoded PTS roster differs')
    for n,f in enumerate(frames):
        need(f.get('media_type')=='video' and f.get('pts')==n*24000//rate and f.get('best_effort_timestamp')==n*24000//rate and f.get('duration')==24000//rate,'actual decoded frame PTS differs')
def parse_framehash(raw):
    tb=None;out=[]
    for l in raw.decode('ascii').splitlines():
        if l.startswith('#tb 0: '):need(tb is None,'duplicate hash timebase');tb=Fraction(l.split(': ',1)[1])
        if l.startswith('#') or not l.strip():continue
        v=[x.strip() for x in l.split(',')];need(len(v)==6 and v[0]=='0' and tb is not None and re.fullmatch('[0-9a-f]{64}',v[-1]),'invalid decoded framehash')
        out.append((int(v[2])*tb,int(v[3])*tb,int(v[4]),v[5]))
        need(len(out)<=MAX_FRAMES,'framehash budget exceeded')
    need(tb is not None,'no decoded clock');return out
def command(exe,folder,rate,out):
    return [exe,'-nostdin','-v','error','-n','-protocol_whitelist','file,pipe','-framerate',str(rate),'-start_number','0','-i',str(folder/'f%d.png'),'-map','0:v:0','-an','-sn','-dn','-map_metadata','-1','-map_chapters','-1','-c:v','libx264rgb','-crf','0','-pix_fmt','rgb24','-fps_mode','passthrough','-video_track_timescale','24000','-f','mov',str(out)]
def isolated(argv,root,tools,deadline,*,mode=MODE):
    need(mode in (MODE,'production-optical-visual-video','ordinary-prop-visual-video','ordinary-prop-mixed-master','ordinary-prop-master-decoded','scene-global-visual-clip','approved-scene-global-visual-master','approved-scene-global-mux-output','approved-scene-global-mux-decoded'),'unsupported isolated visual-only mode')
    MA.active(mode,'observed-render') if mode==MODE else MA.active(mode)
    need(platform.system()=='Darwin' and SANDBOX.is_file(),'isolated local codec backend unavailable')
    MC.tool_pins(tools);need(argv[0] in [x['path'] for x in tools.values()],'unapproved codec executable')
    # No path to project/source, only anonymous staged bytes and exact trusted codec.
    q=lambda x:json.dumps(str(x))
    toolpaths=' '.join('(literal '+q(x['path'])+')' for x in tools.values())
    profile='(version 1) (deny default) (allow process-exec '+toolpaths+') (allow process-fork) (allow sysctl-read) (allow file-read* (subpath "/System") (subpath "/usr/lib") (subpath "/usr/share") (subpath "/opt/homebrew/Cellar") (subpath "/opt/homebrew/lib") (subpath '+q(root)+') '+toolpaths+') (allow file-read-metadata) (allow file-write* (subpath '+q(root)+')) (allow file-read* file-write* (literal "/dev/null"))'
    pol=root/'codec.sb';pol.write_text(profile)
    env={'PATH':'/usr/bin:/bin','LC_ALL':'C','HOME':str(root),'TMPDIR':str(root)}
    with tempfile.TemporaryFile(dir=root) as stdout,tempfile.TemporaryFile(dir=root) as stderr:
        p=subprocess.Popen([str(SANDBOX),'-f',str(pol),*argv],cwd=root,env=env,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,start_new_session=True)
        try:p.wait(timeout=max(.01,deadline-time.monotonic()))
        except BaseException:
            try:os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            p.wait();raise
        need(p.returncode==0,'isolated codec failed')
        need(stdout.tell()<=32*1024*1024,'codec evidence too large');stdout.seek(0);raw=stdout.read()
    MC.tool_pins(tools);MA.active(mode,'observed-render') if mode==MODE else MA.active(mode);return raw
def readback(private,movie,tools,rate,size,rows,deadline,*,mode=MODE):
    before=MC.MW._file_identity(movie)
    probe=isolated([tools['ffprobe']['path'],'-v','error','-protocol_whitelist','file,pipe','-show_streams','-show_frames','-show_entries','stream=codec_type,codec_name,pix_fmt,width,height,avg_frame_rate,r_frame_rate,start_pts,time_base,duration_ts:frame=media_type,pts,best_effort_timestamp,duration','-of','json',str(movie)],private,tools,deadline,mode=mode)
    hashes=isolated([tools['ffmpeg']['path'],'-nostdin','-v','error','-copyts','-noautorotate','-protocol_whitelist','file,pipe','-i',str(movie),'-map','0:v:0','-an','-sn','-dn','-fps_mode','passthrough','-c:v','rawvideo','-pix_fmt','bgr24','-threads','1','-f','framehash','-hash','sha256','-'],private,tools,deadline,mode=mode)
    d=RPO.json_bytes(probe);verify_records(d['streams'],parse_framehash(hashes),size,rate,rows)
    verify_pts(d['frames'],rate,len(rows))
    need(MC.MW._file_identity(movie)==before,'clip changed during independent decode')
    return before
def active_tools(mode=MODE):
    # same exact signed tool roster (no PATH-only fallback)
    ctx=MA.isolated_child_scope(mode)
    return MC.tool_pins(ctx['tools'])
def stage(m,root,project,selected,guards,output,declared,*,approved_media=False,timeout=1800):
    MA.active(MODE);need(approved_media is True,'code-only hold')
    d=declaration(declared);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    size,rows,folder=scope(c,live,rec,selected,d['fps'],guards);tools=active_tools();deadline=time.monotonic()+min(timeout,1800)
    out=MC.target(p,d)
    with tempfile.TemporaryDirectory() as tmp:
        private=Path(tmp).resolve();frames=private/'frames';frames.mkdir()
        for row in rows:(frames/f"f{row['n']}.png").write_bytes(source(folder,row,size))
        movie=private/'clip.mov';isolated(command(tools['ffmpeg']['path'],frames,d['fps'],movie),private,tools,deadline)
        identity=readback(private,movie,tools,d['fps'],size,rows,deadline)
        need(movie.resolve()==movie and movie.is_file() and not movie.is_symlink(),'unsafe private output')
        CW.snapshot_same(live,c,rec,selected,guards);MA.active(MODE)
        for row in rows:source(folder,row,size)
        import shutil
        MC.create_parent(p,out) # exact fixed or artifact-ID-scoped output only
        with out.open('xb') as dst,movie.open('rb') as src:shutil.copyfileobj(src,dst)
    MC.assert_only(p,out);need(MC.MW._file_identity(out)==identity,'published visual clip differs from decoded bytes')
    return MC.result(MODE,rec,selected,guards,d,MC.MW._file_identity(out))
def output_declaration(c):
    return declaration(RO.declared_output(c.project,c.id,'video'))

def gate(c):
    import rendered as RD
    a=c.m.d['artifacts'][c.id];art=(c.id,a['sha256'],a['version'],a['fp'])
    def row(v,msg,units=(),kind='measured'):
        return RD.finding('VV-01',v,msg,'exact lossless visual-only native RGB/PTS; never semantic approval',entity=c.id,units=units,unit='frames',artifact=art,checker=('film/visual_video.py',RULES),kind=kind)
    try:
        MA.active(MODE)
        d=output_declaration(c)
        rec=PC.exact(c.m,c,c.id);ids=[i for i in PC.selected(a) if rec[i][1]['kind']!='code'];gs=PC.guarded(a);size,rows,folder=scope(c,c.m,rec,ids,d['fps'],gs);tools=active_tools()
        for x in rows:source(folder,x,size)
        with tempfile.TemporaryDirectory() as tmp:
            import shutil
            p=Path(tmp).resolve();movie=p/'clip.mov'
            need(MC.MW._file_identity(c.file)['sha256']==a['sha256'],'registered clip bytes differ')
            shutil.copyfile(c.file,movie);need(MC.MW._file_identity(movie)['sha256']==a['sha256'],'private clip copy differs')
            readback(p,movie,tools,d['fps'],size,rows,time.monotonic()+1800)
        need(PC.exact(c.m,c,c.id)==rec,'current selected closure changed')
        return [row('PASS','all decoded frames and exact PTS match opaque candidate pixels; no audio',range(len(rows)))]
    except Exception as e:return [row('NEEDS REVIEW' if 'authorized' in str(e) or isinstance(e,PC.Hold) else 'FAIL',str(e),kind='declared' if 'authorized' in str(e) or isinstance(e,PC.Hold) else 'measured')]
if __name__=='__main__':raise SystemExit('trusted signed ordinary runner only')

def delivered(c):
    # Legacy compatibility only if not a native candidate descendant.
    A=c.m.d['artifacts'];a=A[c.id]
    if any(A[i]['kind']=='bloodshot-render-candidate' for i in PC.selected(a) if i in A) or any(s.get('run')==['{py}','film/visual_video.py',MODE] and any(o['id']==c.id for o in s['makes']) for s in c.project['stages']):
        return gate(c)
    import bodies
    return bodies.delivered(c)
REGISTRY=[dict(id='VV-01',family='visual-video',purpose='exact no-audio lossless pixels and native PTS',applies_to=['studio'],inputs=['bloodshot-render-candidate','motion','shot-plan','video'],unit='frames',tolerance='exact RGB SHA and timestamps',tolerance_source='native clock and decoded pixels',department='render',severity='blocking',checker='film/visual_video.py:gate',controls=['visual_video:test_stream_hash_clock'],faults=['visual_video:test_stream_hash_faults','visual_video:test_no_authority'])]
