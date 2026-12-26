"""TIMELINE GATE. One integer timeline for the whole film: every frame belongs to exactly one shot, and what was delivered is counted, not assumed.
Records {rule, verdict, shot, frames, expected, observed}. Rules version: see RULES.
TL-01 frame counts   the movement data holds exactly the frames the plan asks for, in total and shot by shot
TL-02 timestamps     frame n is at T0 + n/fps, none missing, none repeated
TL-03 plan           shots follow each other with no gap or overlap; a stated frame range `f` agrees with the times
TL-04 delivered file the encoded video has exactly the planned number of frames, evenly spaced (decoded packet times, not the plan)
TL-05 row plans      a plan written in seconds per shot gives whole frames for every shot
TL-06 no drift       whole-frame lengths come from cumulative rounding: each within one frame of the authored length, the total unchanged
python3 gates/timeline.py [bake.json]      python3 gates/timeline.py video FILE FRAMES"""
import math,json,subprocess,sys
RULES='tl-2'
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
    """rows: [{'id','sec'}], optionally 'sec_authored' (what was asked for before it was put on whole frames)"""
    bad=[(r['id'],r['sec']) for r in rows if abs(r['sec']*fps-round(r['sec']*fps))>1e-6]; tot=sum(r['sec'] for r in rows)
    R=[rec('TL-05','FAIL' if bad else 'PASS','all',[0,round(tot*fps)],f'every shot length is a whole number of frames at {fps} a second',(f'{len(bad)} of {len(rows)} shots are not: '+', '.join(f'{i} {s}s={s*fps:.1f}' for i,s in bad[:8])+(' ...' if len(bad)>8 else '')+f'. Rounding each shot gives {sum(round(r["sec"]*fps) for r in rows)} frames, the total length gives {round(tot*fps)}') if bad else f'{len(rows)} shots, {round(tot*fps)} frames in all')]
    A=[r for r in rows if 'sec_authored' in r]
    if A:
        off=[(r['id'],r['sec']*fps-r['sec_authored']*fps) for r in A if abs(r['sec']*fps-r['sec_authored']*fps)>=1+1e-6]; short=[r['id'] for r in rows if r['sec']*fps<3-1e-6]; drift=sum(r['sec'] for r in A)*fps-sum(r['sec_authored'] for r in A)*fps
        why=([f"{len(off)} shot(s) moved a frame or more from the authored length: "+', '.join(f'{i} {d:+.1f}' for i,d in off[:6])] if off else [])+([f'total drifts {drift:+.1f} frames from the authored total'] if abs(drift)>=1 else [])+([f"shorter than 3 frames: {', '.join(short[:6])}"] if short else [])
        R.append(rec('TL-06','FAIL' if why else 'PASS','all',[0,round(tot*fps)],'each whole-frame length is within one frame of the authored length, the total does not drift, and no shot is shorter than 3 frames','; '.join(why) if why else f'{len(A)} authored lengths placed on whole frames; total drift {drift:+.2f} frames'))
    return R
def check_video(path,frames,fps=24):
    p=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','packet=pts_time','-of','csv=p=0',str(path)],capture_output=True,text=True)
    if p.returncode: return [rec('TL-04','FAIL','all',[0,frames],'a readable video file',(p.stderr.strip() or 'ffprobe could not read it')[:120])]
    T=sorted(float(x.split(',')[0]) for x in p.stdout.split() if x.strip(',')); R=[rec('TL-04','PASS' if len(T)==frames else 'FAIL','all',[0,frames],f'{frames} frames in the delivered file',f'{len(T)} frames')]
    gap=[k for k in range(1,len(T)) if abs(T[k]-T[k-1]-1/fps)>1.5e-3]
    R.append(rec('TL-04','FAIL' if gap or (T and abs(T[0])>1e-3) else 'PASS','all',[gap[0],gap[-1]] if gap else [0,len(T)],f'frames {1/fps:.4f} s apart, starting at 0',f'{len(gap)} uneven steps, first after frame {gap[0]-1} ({T[gap[0]]-T[gap[0]-1]:.4f} s)' if gap else ('first frame at %.3f s'%T[0] if T and abs(T[0])>1e-3 else 'evenly spaced')))
    return R
if __name__=='__main__':
    from pathlib import Path; R_=Path(__file__).resolve().parent.parent
    if len(sys.argv)>1 and sys.argv[1]=='video': R=check_video(sys.argv[2],int(sys.argv[3]))
    else:
        import planfile; A=planfile.args(2,'gates/timeline.py PLAN.py BAKE.json   |   gates/timeline.py video FILE FRAMES'); SHOTS=planfile.load(A[0]).SHOTS; B_=json.load(open(A[1])); R=check_plan(SHOTS,B_['fps'])+check_bake(B_,SHOTS)
    for r in R: print(r['rule'],r['verdict'],r['shot'],r['frames'],'|',r['observed'],'| expected:',r['expected'])
    sys.exit(1 if any(r['verdict']=='FAIL' for r in R) else 0)
