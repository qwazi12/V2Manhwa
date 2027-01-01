"""TIMELINE GATE. One integer timeline for the whole film: every frame belongs to exactly one shot, and what was delivered is counted, not assumed.
Records {rule, verdict, shot, frames, expected, observed}. Rules version: see RULES.
TL-01 frame counts   the movement data holds exactly the frames the plan asks for, in total and shot by shot
TL-02 timestamps     frame n is at T0 + n/fps, none missing, none repeated
TL-03 plan           shots follow each other with no gap or overlap; a stated frame range `f` agrees with the times
TL-04 delivered file the encoded video has exactly the planned number of frames, evenly spaced (decoded packet times, not the plan)
TL-05 row plans      a plan written in seconds per shot gives whole frames for every shot
TL-06 no drift       whole-frame lengths come from cumulative rounding: each within one frame of the authored length, the total unchanged
TL-07 clock          a delivered file keeps the project's rate from its first frame to its last: frame k is shown at k / fps (59.94 is not 60)
TL-08 export         every exported frame is a native sample of the movement, frames 0 to N-1 without the end
python3 gates/timeline.py [bake.json]      python3 gates/timeline.py video FILE FRAMES [FPS]      FPS: 24 when left out, 48 or 60"""
import math,json,subprocess,sys,hashlib
from pathlib import Path
from fractions import Fraction
RULES='tl-5'; VERSION=RULES
RATES=(24,48,60)            # FOUNDATION.md: 24 is the baseline, 48 and 60 are export options
STEP=1.5e-3                 # s two frames may be off at 24 fps. At other rates the same share of a frame (0.75 ms at 48, 0.6 ms at 60)
def rec(rule,verdict,shot,fr,exp,obs): return dict(rule=rule,verdict=verdict,shot=shot,frames=fr,expected=exp,observed=obs)
def ranges(shots,fps=24):
    """integer frame range [first, end) of every shot: frame n belongs to the shot whose time span holds T0 + n/fps"""
    T0=shots[0]['t'][0]; c=lambda t:int(math.ceil((t-T0)*fps-1e-6)); return {s['id']:(c(s['t'][0]),c(s['t'][1])) for s in shots}
def check_plan(shots,fps=24):
    R=[]; G=ranges(shots,fps)
    for a,b in zip(shots,shots[1:]):
        if abs(a['t'][1]-b['t'][0])>1e-9: R.append(rec('TL-03','FAIL',b['id'],list(G[b['id']]),f"starts where {a['id']} ends",f"{a['id']} ends at {a['t'][1]} s, {b['id']} starts at {b['t'][0]} s"))
    for s in shots:
        a,b=G[s['id']]
        if b<=a: R.append(rec('TL-03','FAIL',s['id'],[a,b],'a shot owns at least one frame',f'{b-a} frames'))
        if 'f' in s and tuple(s['f'])!=(a,b): R.append(rec('TL-03','FAIL',s['id'],[a,b],f'stated frame range agrees with the times: {a} to {b}',f"stated {tuple(s['f'])}"))
    return R or [rec('TL-03','PASS','all',[0,G[shots[-1]['id']][1]],'shots follow each other with no gap or overlap',f'{len(shots)} shots, {G[shots[-1]["id"]][1]} frames')]
def check_bake(bake,shots):
    fps=bake['fps']; F=bake['frames']; G=ranges(shots,fps); N=G[shots[-1]['id']][1]; T0=shots[0]['t'][0]; R=[]
    R.append(rec('TL-01','PASS' if len(F)==N else 'FAIL','all',[0,N],f'{N} frames in the movement data',f'{len(F)} frames'))
    for s in shots:
        a,b=G[s['id']]; got=[n for n,f in enumerate(F) if f['n'].split()[0]==s['id']]
        if got!=list(range(a,b)): R.append(rec('TL-01','FAIL',s['id'],[a,b],f'frames {a} to {b-1} ({b-a} frames) carry this shot',f'{len(got)} frames carry it'+(f', numbers {got[0]} to {got[-1]}' if got else '')))
    bad=[n for n,f in enumerate(F) if abs(f['t']-(T0+n/fps))>6e-4]
    R.append(rec('TL-02','FAIL' if bad else 'PASS','all',[bad[0],bad[-1]] if bad else [0,len(F)],f'frame n is at {T0} + n/{fps} s',f'{len(bad)} frames at the wrong time, first is frame {bad[0]} at {F[bad[0]]["t"]} s (should be {T0+bad[0]/fps:.4f})' if bad else 'every frame on time'))
    return R
def allocate(seconds,fps=24):
    """whole frames for a list of authored lengths by cumulative rounding: each shot is within one frame of what was asked and the total never drifts"""
    out=[]; T=0.0; F=0
    for x in seconds: T+=x; n=int(round(T*fps+1e-9))-F; F+=n; out.append(n)
    return out
def check_rows(rows,fps=24):
    """Authored decimal seconds -> cumulative whole-frame allocation.
    Correct total alone is insufficient: every prefix must land on its authored boundary."""
    rate=exact(fps)
    if rate not in RATES or not isinstance(rows,list) or not rows:
        return [rec('TL-05','FAIL','all',[0,0],'nonempty shot rows at a project rate','invalid rows or rate')]
    fps=int(rate)
    valid=lambda v:type(v) in (int,float) and math.isfinite(v) and v>0
    if any(not isinstance(r,dict) or not isinstance(r.get('id'),str) or not r['id'] or not valid(r.get('sec')) for r in rows):
        return [rec('TL-05','FAIL','all',[0,0],'finite positive shot seconds and unique IDs','invalid row')]
    if len({r['id'] for r in rows})!=len(rows):
        return [rec('TL-05','FAIL','all',[0,0],'unique shot IDs','duplicate shot ID')]
    bad=[(r['id'],r['sec']) for r in rows if abs(r['sec']*fps-round(r['sec']*fps))>1e-6];tot=sum(r['sec'] for r in rows)
    R=[rec('TL-05','FAIL' if bad else 'PASS','all',[0,round(tot*fps)],f'every shot length is a whole number of frames at {fps} a second',
           f'{len(bad)} shots have non-whole frame lengths: {bad[:8]}' if bad else f'{len(rows)} shots, {round(tot*fps)} frames in all')]
    A=[r for r in rows if 'sec_authored' in r]
    if not A:return R
    if len(A)!=len(rows) or any(not valid(r['sec_authored']) for r in A):
        return R+[rec('TL-06','NEEDS REVIEW','all',[0,round(tot*fps)],'every authored shot length is known for cumulative allocation','authored lengths incomplete or invalid')]
    allocated=allocate([r['sec_authored'] for r in rows],fps)
    given=[round(r['sec']*fps) for r in rows];a=g=0;prefix=[]
    for k,(want,got) in enumerate(zip(allocated,given)):
        a+=want;g+=got
        if a!=g:prefix.append((rows[k]['id'],a,g))
    short=[r['id'] for r in rows if r['sec']*fps<3-1e-6]
    why=[]
    if prefix:why.append(f'{len(prefix)} authored prefix boundaries differ from cumulative allocation; first {prefix[0][0]} ends at frame {prefix[0][2]}, expected {prefix[0][1]}')
    if short:why.append(f'shorter than 3 frames: {short[:6]}')
    if bad:why.append('shot lengths not whole frames')
    R.append(rec('TL-06','FAIL' if why else 'PASS','all',[0,round(tot*fps)],'every authored cumulative whole-frame boundary matches allocation, including the total; no shot shorter than 3 frames',
                 '; '.join(why) if why else f'all {len(rows)} authored cumulative boundaries match'))
    return R
def decoded_clock(path):
    """Read exact display-order decoded frame PTS, never sort coded packets or infer missing PTS."""
    p=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_frames',
                      '-show_entries','frame=pts,best_effort_timestamp:stream=time_base',
                      '-of','json',str(path)],capture_output=True,text=True)
    if p.returncode or p.stderr.strip(): raise ValueError((p.stderr.strip() or 'ffprobe could not read it')[:180])
    d=json.loads(p.stdout);streams=d.get('streams',[])
    if len(streams)!=1: raise ValueError('exactly one selected video stream required')
    base=Fraction(streams[0]['time_base'])
    if base<=0: raise ValueError('invalid video timebase')
    rows=d.get('frames')
    if not isinstance(rows,list) or not rows: raise ValueError('no decoded frames')
    ticks=[]
    for n,r in enumerate(rows):
        pts=r.get('pts');best=r.get('best_effort_timestamp')
        if type(pts) is not int or type(best) is not int or pts!=best:
            raise ValueError(f'frame {n}: exact decoded PTS missing or differs from best-effort timestamp')
        ticks.append(pts)
    return ticks,base

def check_decoded_ticks(ticks,base,frames,fps=24,origin=0):
    """Exact presentation time in production seconds; no tolerance or rebasing.
    Origin defaults to zero; nonzero file origin must be supplied explicitly by caller."""
    exp='exact decoded frame PTS in stream timebase'
    rate=exact(fps)
    if type(frames) is not int or frames<=0 or rate not in RATES or not isinstance(base,Fraction) or base<=0:
        return [rec(r,'FAIL','all',[0,0],exp,'invalid frame count, rate or timebase') for r in ('TL-04','TL-07')]
    if type(origin) is int: origin=Fraction(origin)
    elif isinstance(origin,(list,tuple)) and len(origin)==2 and all(type(x) is int for x in origin) and origin[1]>0: origin=Fraction(*origin)
    if not isinstance(origin,Fraction) or origin<0 or not isinstance(ticks,list) or not ticks or any(type(x) is not int for x in ticks):
        return [rec(r,'FAIL','all',[0,frames],exp,'missing/noninteger display-order timestamps or invalid origin') for r in ('TL-04','TL-07')]
    off=[n for n,t in enumerate(ticks) if t*base!=origin+Fraction(n)/rate]
    count=len(ticks)==frames
    result=[rec('TL-04','PASS' if count else 'FAIL','all',[0,frames],f'{frames} decoded frames',f'{len(ticks)} decoded frames')]
    why=f'frame {off[0]} tick {ticks[off[0]]}, expected {(origin+Fraction(off[0])/rate)/base}' if off else f'every display-order PTS exactly on {rate} fps clock, timebase {base}'
    if not count:why+=f'; {len(ticks)} decoded frames, {frames} expected'
    for r in ('TL-04','TL-07'):
        result.append(rec(r,'FAIL' if off or not count else 'PASS','all',[off[0],off[-1]] if off else [0,len(ticks)],exp,why))
    return result

def check_video(path,frames,fps=24):
    """Actual encoded video TL-04; exact display-order timestamps."""
    return [r for r in check_delivered(path,frames,fps) if r['rule']=='TL-04']
def check_times(T,frames,fps=24):
    """Legacy rounded-seconds diagnostic only; actual encoded files use check_decoded_ticks."""
    if isinstance(frames,bool) or not isinstance(frames,int): return [rec('TL-04','FAIL','all',[0,len(T)],'a whole number of planned frames',f'{frames!r}')]
    if not all(math.isfinite(t) for t in T): return [rec('TL-04','FAIL','all',[0,len(T)],'every frame has a time',f'{sum(not math.isfinite(t) for t in T)} without one')]
    R=[rec('TL-04','PASS' if len(T)==frames else 'FAIL','all',[0,frames],f'{frames} frames in the delivered file',f'{len(T)} frames')]; room=STEP*min(1,24/fps)
    gap=[k for k in range(1,len(T)) if abs(T[k]-T[k-1]-1/fps)>room]
    R.append(rec('TL-04','FAIL' if gap or (T and abs(T[0])>1e-3) else 'PASS','all',[gap[0],gap[-1]] if gap else [0,len(T)],f'frames {1/fps:.4f} s apart, starting at 0',f'{len(gap)} uneven steps, first after frame {gap[0]-1} ({T[gap[0]]-T[gap[0]-1]:.4f} s)' if gap else ('first frame at %.3f s'%T[0] if T and abs(T[0])>1e-3 else 'evenly spaced')))
    return R
def exact(rate):
    """a rate as a fraction: 24, or [num, den]; None when it is not one"""
    a=list(rate) if isinstance(rate,(list,tuple)) else [rate,1]; return Fraction(*a) if len(a)==2 and all(isinstance(x,int) and not isinstance(x,bool) and x>0 for x in a) else None
def check_clock(T,fps):
    """Legacy rounded-seconds diagnostic only; actual encoded files use check_decoded_ticks."""
    if exact(fps) not in RATES: return [rec('TL-07','FAIL','all',[0,len(T)],f'a project rate: {RATES}',f'{fps!r}')]
    if not T: return [rec('TL-07','FAIL','all',[0,0],f'frame k at k/{fps} s','no frames')]
    if not all(math.isfinite(t) for t in T): return [rec('TL-07','FAIL','all',[0,len(T)],f'frame k at k/{fps} s','a frame has no time')]
    fps=int(exact(fps)); room=STEP*24/fps; off=[k for k,t in enumerate(T) if abs(t-k/fps)>room]; k=max(range(len(T)),key=lambda k:abs(T[k]-k/fps))
    return [rec('TL-07','FAIL' if off else 'PASS','all',[off[0],off[-1]] if off else [0,len(T)],f'frame k at k/{fps} s, within {room*1000:.2f} ms, to the last frame',f'{len(off)} frames off the clock, frame {k} by {(T[k]-k/fps)*1000:+.2f} ms' if off else f'at most {abs(T[k]-k/fps)*1000:.2f} ms off')]
def file_sha(path):
    h=hashlib.sha256()
    p=Path(path)
    if not p.is_file():raise ValueError('not a readable regular video file')
    with p.open('rb') as src:
        for b in iter(lambda:src.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def check_delivered(path,frames,fps=24,origin=0):
    """TL-04 and TL-07 from actual decoded integer timestamps and rational stream timebase.
    Bind observations to the supplied file's bytes before/after decode; immutable
    runner staging additionally guards against adversarial concurrent replacement."""
    try:
        digest=file_sha(path)
        ticks,base=decoded_clock(path)
        if file_sha(path)!=digest:raise ValueError('video bytes changed during timestamp check')
    except (ValueError,KeyError,TypeError,OSError,ZeroDivisionError) as ex:
        return [rec(r,'FAIL','all',[0,frames if type(frames) is int else 0],'a readable video file',str(ex)[:180]) for r in ('TL-04','TL-07')]
    return [dict(f,source_sha256=digest) for f in check_decoded_ticks(ticks,base,frames,fps,origin)]
def export_samples(samples_n,hz,fps):
    """the native sample of every exported frame, 0 to N-1 without the end; None when a frame would fall between two samples"""
    a,b=exact(hz),exact(fps); step=a/b if a and b else None
    if b not in RATES or step is None or step.denominator>1 or isinstance(samples_n,bool) or not isinstance(samples_n,int) or samples_n<2 or (samples_n-1)%int(step): return None
    return list(range(0,samples_n-1,int(step)))
def check_export(samples_n,hz,fps):
    F=export_samples(samples_n,hz,fps); return [rec('TL-08','PASS' if F else 'FAIL','all',[0,len(F or [])],f'every frame at {fps} a second is a native sample',f'{len(F)} frames, every {F[1]-F[0] if len(F)>1 else 0} samples' if F else f'{samples_n!r} samples at {hz!r} a second cannot be exported at {fps!r}: a frame falls between samples')]
def _e(id,purpose,unit,tol,source,controls,faults): return dict(id=id,family='timeline',purpose=purpose,applies_to='film',inputs=['plan','movement','delivered file'],unit=unit,tolerance=tol,tolerance_source=source,department='edit',severity='blocking',controls=controls,faults=faults)
_M0='regress/m0.py'
REGISTRY=[_e('TL-01','the movement has the planned frames','frames','none','plan',[_M0],[_M0]),_e('TL-02','frame times','frames',6e-4,'rounding of the bake',[_M0],[_M0]),_e('TL-03','shots follow each other','shots',1e-9,'plan',[_M0],[_M0]),
    _e('TL-04','delivered frames counted and exactly spaced','frames','exact decoded ticks','decoded PTS and rational stream timebase',['f3_takeover:test_exact_decoded_ticks_reject_missing_reordered_offset','f3_takeover:test_actual_encoded_single_tick_fault_and_b_frame_control'],['f3_takeover:test_exact_decoded_ticks_reject_missing_reordered_offset','f3_takeover:test_actual_encoded_single_tick_fault_and_b_frame_control']),
    _e('TL-05','whole frames for every shot','shots',1e-6,'plan',[_M0],[_M0]),_e('TL-06','no drift at any authored cumulative boundary','shots','exact cumulative allocation','authored decimal shot lengths',[_M0],[_M0]),
    _e('TL-07','the delivered file keeps the exact rate','frames','exact decoded ticks','as TL-04',['f3_takeover:test_exact_decoded_ticks_reject_missing_reordered_offset'],['f3_takeover:test_exact_decoded_ticks_reject_missing_reordered_offset','f3:TL-07 59.94 delivered as 60']),
    _e('TL-08','frames are native samples','frames','none','FOUNDATION.md space and time',['f3_takeover:test_exact_rate_types_and_native_export','f3:export at 24, 48 and 60 from 240 hz'],['f3_takeover:test_exact_rate_types_and_native_export','f3:TL-08 48 from 120 hz'])]
if __name__=='__main__':
    from pathlib import Path; R_=Path(__file__).resolve().parent.parent
    if len(sys.argv)>1 and sys.argv[1]=='video': R=check_delivered(sys.argv[2],int(sys.argv[3]),int(sys.argv[4]) if len(sys.argv)>4 else 24)
    else:
        import planfile; A=planfile.args(2,'gates/timeline.py PLAN.py BAKE.json   |   gates/timeline.py video FILE FRAMES [FPS]'); SHOTS=planfile.load(A[0]).SHOTS; B_=json.load(open(A[1])); R=check_plan(SHOTS,B_['fps'])+check_bake(B_,SHOTS)
    for r in R: print(r['rule'],r['verdict'],r['shot'],r['frames'],'|',r['observed'],'| expected:',r['expected'])
    sys.exit(1 if any(r['verdict']=='FAIL' for r in R) else 0)
