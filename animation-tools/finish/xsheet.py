"""EXPOSURE SHEET FROM MOVEMENT. Which drawing of each person is on screen on every output frame, worked out from the movement on record.

  python3 finish/xsheet.py build MOTION.json SHOTS.json OUT.json [POLICY.json]      exit 0 written, 2 refused (the reason is printed)
  python3 finish/xsheet.py check SHEET.json MOTION.json SHOTS.json                  exit 0 PASS, 1 FAIL, 3 NEEDS REVIEW, 2 wrong use

FRAME RATE AND DRAWING CADENCE ARE TWO THINGS. The frame rate (24, 48 or 60) only says when the picture is sampled. All frame arithmetic is
the shared clock's (grey3d/motion3_clock.py): a frame sits on a whole native sample or the rate is refused, and a shot leaves out its end.
Nothing is interpolated or re-timed. The drawing cadence says when a NEW drawing is owed. Drawings start only on the grid of `base`
(24 a second), so the same drawings, drawn for the same samples, are shown at every export rate: a higher rate shows each one on more
frames, it never asks for other drawings. On every grid step, for every person, from the measured movement:
  a contact of that person started or ended since the last step      -> a new drawing (a drawing is never held across a contact event)
  no joint has left the drawn pose by more than `pose_tolerance`     -> the drawing stays: a STILL hold, with the measured number
  otherwise the class of the movement decides how long it may stay   -> quiet acting on threes, ordinary movement on twos, fast action on ones
The class comes from the speed of the fastest joint around that step (metres a second, limits in the policy); a step with a contact event is fast.
Every drawing that stays longer than one grid step is a declared hold with its reason. Nobody types a cadence in.

INPUTS   motion-3 (FOUNDATION.md);  shots-1 {format, shots:[{id, i:[a,b]}]}: native samples, in order, covering the whole movement, each cut
         on a frame of every export rate; a shot shares its last sample with the next one and leaves that frame to it;
         policy (POLICY below; a file may change the numbers, and the sheet records the ones used)
OUTPUT   xsheet-2 {format, motion:{sha256,hz,samples_n}, shots, policy,
           drawings:{actor:[{id:"actor@i", i, until, shot, class, speed:{value,joint}, why, contacts:[ids]}]},      shown from sample i until `until`, left out
           holds:[{actor, drawing, i:[a,b], steps, kind:"cadence|still", reason}],  off:[{actor, shot, i:[a,b], reason}]   absent by the movement's presence
           events:[{id, contact, kind:"start|end", actor, i, t:[num,den], drawing}],
           rates:{"24":{fps:[24,1], frames_n, frames:[{n, i, shot, show:{actor: drawing id or null}}], events:{id:{n, i, t, lag}}}},
           count:{actor:{drawings, seconds:[num,den], per_second, by_class}}}

RULES (check)
  XS-01 the sheet is readable and bound to this movement and these shots
  XS-02 clock: at every rate the frames are exactly those of the shots, each on its whole sample, end left out
  XS-03 no drawing is held across the start or end of a contact
  XS-04 no drawing stays longer than its measured class allows unless the pose is still within tolerance
  XS-05 every frame shows the drawing owed to it: a drawing is never put under another pose
  XS-06 every hold is declared, with a reason
  XS-07 distinct drawings a second are counted as reported"""
import sys,json
from collections import Counter
from fractions import Fraction
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
for _d in('gates','grey3d'):
    if str(ROOT/_d) not in sys.path: sys.path.insert(0,str(ROOT/_d))
from rendered import finding as _finding,sha,Bad,stamp_all,parent,on_record
from motion3_clock import MotionClock,ShotClock,ClockError,validate_partition,export_rate,rational

VERSION=RULES='xs-2.4'; FORMAT='xsheet-2'; RATES=(24,48,60)
POLICY=dict(
 base=24,                                  # drawings start only on this grid, a second
 steps=dict(quiet=3,ordinary=2,fast=1),    # grid steps a drawing may stay: threes, twos, ones
 quiet_below=.30, fast_above=2.5,          # metres a second of the fastest joint: below is quiet acting, above is fast action. Engineering choices, to be reviewed
 pose_tolerance=.01)                       # metres: while no joint is farther than this from the drawn pose, the same drawing is still right
NAMES={1:'ones',2:'twos',3:'threes'}
pair=lambda f:[Fraction(f).numerator,Fraction(f).denominator]
name=lambda fps:str(export_rate(fps))

# ================================================================ the movement, measured
class Motion:
    """the movement on its exact clock, with the measurements the finishing departments share"""
    def __init__(s,m):
        s.clock=MotionClock.from_motion(m); s.m=m; s.hz=s.clock.hz; s.n=s.clock.samples_n; s.actors=sorted(m.get('skeletons',{})); s._j={}
    def shots(s,shots,rates=RATES):
        """[(id, ShotClock)] of a shots-1 list: a partition of the whole movement with every cut on a frame of every rate"""
        S=shots.get('shots') if isinstance(shots,dict) else shots
        if not isinstance(S,list) or not S or len({q.get('id') for q in S})!=len(S): raise Bad('the shots are missing, or two of them share an id')
        C=[ShotClock(s.clock,s.clock,q['i'][0],q['i'][1],q['i'][0]) for q in S]
        for r in rates: validate_partition(s.clock,C,r)
        return [(q['id'],c) for q,c in zip(S,C)]
    def joints(s,a):
        """(joint names, positions [sample, joint, xyz]); NaN where the movement gives none"""
        if a not in s._j:
            names=sorted({j for q in s.m['samples'] for j in q['actors'].get(a,{}).get('joints',{})}); P=np.full((s.n,len(names),3),np.nan)
            for q in s.m['samples']:
                J=q['actors'].get(a,{}).get('joints',{})
                for k,j in enumerate(names):
                    if j in J: P[q['i'],k]=J[j]
            if not names: raise Bad(f'the movement has no joints for {a}')
            if not np.isfinite(P[np.array([s.present(a,i) for i in range(s.n)])]).all(): raise Bad(f'{a} is present on a sample where a joint has no finite position')
            s._j[a]=(names,P)
        return s._j[a]
    def present(s,a,i): return not any(p['state']=='absent' and p['i'][0]<=i<=p['i'][1] for p in s.m.get('presence',{}).get(a,[]))
    def speed(s,a,i0,i1,only=None):
        """the fastest joint between samples i0 and i1: (metres a second, joint). only: judge these joints alone"""
        names,P=s.joints(a); K=[k for k,j in enumerate(names) if only is None or j in only]
        if i1<=i0 or not K: return 0.,(names[K[0]] if K else '')
        v=np.linalg.norm(np.diff(P[i0:i1+1][:,K],axis=0),axis=2)*float(s.hz); v=np.where(np.isfinite(v),v,0.).max(0); k=int(v.argmax()); return float(v[k]),names[K[k]]
    def drift(s,a,i0,i1):
        """how far the pose at i1 is from the pose at i0: (metres of the joint that moved most, joint)"""
        names,P=s.joints(a); d=np.linalg.norm(P[i1]-P[i0],axis=1); d=np.where(np.isfinite(d),d,np.inf); k=int(d.argmax()); return float(d[k]),names[k]
    def drift_span(s,a,i0,i1,*,start=None):
        """Largest source-joint departure at ANY native tick, not merely
        the endpoint of a held drawing. Nonfinite present evidence is bad."""
        names,P=s.joints(a);start=i0 if start is None else start;d=np.linalg.norm(P[start:i1+1]-P[i0],axis=2);d=np.where(np.isfinite(d),d,np.inf)
        t,k=np.unravel_index(int(d.argmax()),d.shape);return float(d[t,k]),names[k],start+int(t)
    def hidden_excursion(s,a,lo,hi):
        """Deviation from the source joint's endpoint segment within a base
        grid cell. Ordinary progression along it is not an animation fault;
        a loop/overshoot absent from both common-grid drawings is unresolved.
        This is a geometric review threshold, not a demand for 240 drawings/s.
        """
        names,P=s.joints(a);A=P[lo];B=P[hi];Q=P[lo+1:hi]
        if not len(Q):return 0.,names[0],lo
        D=B-A;length=(D*D).sum(axis=1);U=np.divide(((Q-A)*D).sum(axis=2),length,out=np.zeros((len(Q),len(names))),where=length>1e-20)
        along=A+np.clip(U,0.,1.)[...,None]*D;err=np.linalg.norm(Q-along,axis=2);err=np.where(np.isfinite(err),err,np.inf)
        j,k=np.unravel_index(int(err.argmax()),err.shape);return float(err[j,k]),names[k],lo+1+int(j)
    def contact_span(s,c):
        """Exact acquired contact; None release means a hold through native
        terminal only. No implied acquire or release event at the film end."""
        ticks=c['i']; a=s.clock.sample_i(ticks.get('acquire')); release=ticks.get('release'); hold=ticks.get('hold'); approach=ticks.get('approach')
        if approach is not None and s.clock.sample_i(approach)>a:raise Bad(f"contact {c['id']} approaches after acquisition")
        if release is None:
            if not isinstance(hold,list) or len(hold)!=2 or s.clock.sample_i(hold[0])<a or s.clock.sample_i(hold[1])!=s.clock.terminal_i or hold[0]>hold[1]:raise Bad(f"contact {c['id']} has no release but does not hold through exact terminal")
            return a,None,s.clock.terminal_i
        end=s.clock.sample_i(release)
        if end<a:raise Bad(f"contact {c['id']} releases before acquisition")
        if hold is not None:
            if not isinstance(hold,list) or len(hold)!=2 or not a<=s.clock.sample_i(hold[0])<=s.clock.sample_i(hold[1])<=end:raise Bad(f"contact {c['id']} has invalid hold bounds")
        return a,end,end
    def contact_events(s,a):
        """Only native start/end events, not an invented terminal release."""
        E=[]
        for c in s.m.get('contacts',[]):
            acq,rel,_=s.contact_span(c)
            if a in (c['a'].get('actor'),c['b'].get('actor')):
                E.append((acq,'start',c['id']))
                if rel is not None:E.append((rel,'end',c['id']))
        return sorted(E)

def _class(M,a,s,g,lo,hi,E,pol):
    """class of the movement around grid sample s of a shot [lo, hi]: (class, speed, joint, contact events since the step before)"""
    ev=[e for e in E if max(lo-1,s-g)<e[0]<=s]; v,j=M.speed(a,max(lo,s-g),min(hi,s+g))
    return ('fast' if ev or v>=pol['fast_above'] else 'quiet' if v<pol['quiet_below'] else 'ordinary'),v,j,ev

# ================================================================ build
def build(motion,shots,policy=None,rates=RATES,motion_sha=None,source_plan=None):
    """-> xsheet-2. Raises Bad with the reason when a sheet cannot be made exactly."""
    try: return _build(motion,shots,dict(POLICY,**(policy or {})),rates,motion_sha,source_plan)
    except ClockError as x: raise Bad(f'the clock refuses: {x}')
def semantic_boundaries(plan,motion,shots):
    from finish import cel_performance_binding as CB
    try:
        grid=CB.semantic_grid(plan,motion,shots)
        out=[]
        previous={}
        for (actor,shot,i),st in grid['frames'].items():
            if not st['present']:
                previous.pop((actor,shot),None);continue
            tokens={r:CB.state_token(st,r) for r in ('head','Lhand','Rhand')}
            k=(actor,shot);before=previous.get(k)
            changes=[r for r in tokens if before is None or not CB.PC.same(tokens[r],before[r])]
            if changes:out.append(dict(actor=actor,shot=shot,i=i,roles=changes,state=tokens))
            previous[k]=tokens
        return dict(source_plan_sha256=grid['source_plan_sha256'],grid=grid['grid'],mouth_policy=grid['mouth_policy'],boundaries=out)
    except (ValueError,KeyError,TypeError,AttributeError,IndexError) as x:raise Bad(f'source semantics unavailable: {x}')

def _build(motion,shots,pol,rates,motion_sha,source_plan=None):
    M=Motion(motion); g=M.clock.export_step(pol['base']); S=M.shots(shots,tuple(rates)+(pol['base'],)); tol=pol['pose_tolerance']
    sem=semantic_boundaries(source_plan,motion,shots) if source_plan is not None else None
    owed={(r['actor'],r['shot'],r['i']):r for r in sem['boundaries']} if sem else {}
    D={a:[] for a in M.actors}; holds=[]; off=[]; events=[]; count={}
    for a in M.actors:
        E=M.contact_events(a); seconds=Fraction(0)
        for sid,c in S:
            lo,hi=c.start_i,c.end_i; cur=None
            def close(until):
                nonlocal cur
                if cur is None: return
                cur['until']=until; n=(until-cur['i'])//g; h=cur.pop('_h')
                if n>1:
                    drift,_,_=M.drift_span(a,cur['i'],until-1)
                    still=h['still'] and drift<=tol
                    if h['still'] and not still:h['why'].append('cadence: native movement starts between common-grid drawing samples; not still throughout')
                    holds.append(dict(actor=a,drawing=cur['id'],i=[cur['i'],until],steps=n,kind='still' if still else 'cadence',reason='; '.join(dict.fromkeys(h['why']))))
                cur=None
            for s in range(lo,hi,g):
                if not M.present(a,s):
                    close(s); r=next(p.get('reason','') for p in M.m['presence'][a] if p['state']=='absent' and p['i'][0]<=s<=p['i'][1])
                    if off and off[-1]['actor']==a and off[-1]['i'][1]==s and off[-1]['shot']==sid: off[-1]['i'][1]=s+g
                    else: off.append(dict(actor=a,shot=sid,i=[s,s+g],reason=f'absent by the movement: {r}'))
                    continue
                seconds+=Fraction(g)/M.hz; cls,v,j,ev=_class(M,a,s,g,lo,hi,E,pol); why=None
                if cur is None: why='first drawing of the shot' if s==lo else 'enters'
                elif ev: why='a contact '+' and '.join(f'{k}s ({c_})' for _,k,c_ in ev)
                elif (a,sid,s) in owed: why='source semantic change: '+', '.join(owed[(a,sid,s)]['roles'])
                else:
                    d,dj,_=M.drift_span(a,cur['i'],s,start=s-g+1); prior=cur['_h']['drift']
                    if d>prior[0]:cur['_h']['drift']=(d,dj)
                    d,dj=cur['_h']['drift']; n=(s-cur['i'])//g; need=pol['steps'][cls]
                    if d<=tol: cur['_h']['still']|=n>=need; cur['_h']['why'].append(f'still: no joint has left the drawn pose by more than {tol} m')
                    elif n>=need: why=f'{cls} movement on {NAMES.get(need,need)}'
                    else: cur['_h']['why'].append(f'on {NAMES.get(need,need)}: {cls} movement, fastest joint {j} at {v:.2f} m/s')
                if why:
                    close(s); cur=dict(id=f'{a}@{s}',i=s,until=None,shot=sid,**{'class':cls},speed=dict(value=round(v,4),joint=j),why=why,contacts=[c_ for _,_,c_ in ev],_h=dict(still=False,why=[],drift=(0.,''))); D[a].append(cur)
            close(hi)
            for i,k,c_ in E:
                if lo<=i<hi:
                    s=-(-i//g)*g; d=next((x['id'] for x in D[a] if x['i']==s and x['shot']==sid),None)      # the drawing owed: the first grid step at or after the event (the next shot's first drawing when the cut comes first)
                    events.append(dict(id=f'{c_}:{k}:{a}',contact=c_,kind=k,actor=a,i=i,t=pair(M.clock.time(i)),drawing=d))
        count[a]=dict(drawings=len(D[a]),seconds=pair(seconds),per_second=round(len(D[a])/float(seconds),3) if seconds else 0.,by_class=dict(Counter(d['class'] for d in D[a])))
    X=dict(format=FORMAT,version=VERSION,motion=dict(sha256=motion_sha,hz=pair(M.hz),samples_n=M.n),shots=[dict(id=i,i=[c.start_i,c.end_i]) for i,c in S],policy=pol,drawings=D,holds=holds,off=off,events=events,rates={},count=count)
    if sem is not None:X['source_semantics']=sem
    for r in rates: X['rates'][name(r)]=_rate(X,M,S,r)
    return X
def shown(X,a,i,shot):
    """the id of the drawing of actor a owed to sample i of this shot, or None"""
    return next((d['id'] for d in X['drawings'].get(a,[]) if d['shot']==shot and d['i']<=i<d['until']),None)
def _rate(X,M,S,fps):
    F=[dict(n=f['frame'],i=f['i'],shot=sid,show={a:shown(X,a,f['i'],sid) for a in X['drawings']}) for sid,c in S for f in c.frames(fps)]; at={}; by={d['id']:d for D in X['drawings'].values() for d in D}
    for e in X['events']:
        d=by.get(e['drawing']); f=d and next((f for f in F if f['i']>=d['i'] and f['shot']==d['shot']),None)
        if f: at[e['id']]=dict(n=f['n'],i=f['i'],t=pair(M.clock.time(f['i'])),lag=pair(Fraction(f['i']-e['i'])/M.hz))
    return dict(fps=pair(export_rate(fps)),frames_n=len(F),frames=F,events=at)

# ================================================================ check
WHAT={'XS-01':'a readable sheet, bound to this movement and these shots','XS-02':'every output frame on its whole native sample, the end of a shot left out','XS-03':'a new drawing at the first step after every start and end of a contact',
      'XS-04':'no drawing stays longer than the measured class allows unless the pose is still','XS-05':'every frame shows the drawing owed to it, drawn for a pose of this shot','XS-06':'every hold is declared with a reason','XS-07':'drawings a second counted as reported','XS-08':'every source-semantic change requires fresh exact drawing at the common native 24-grid'}
def check(sheet,motion,shots,motion_sha=None,artifact=None,source_plan=None):
    """findings (contract 2.1). The sheet is held to the movement and the shots given here, never to itself."""
    art=artifact or ('xsheet','')
    def f(rule,v,o,ent='film',units=(),unit='sheet',fault='',at='',**k): return _finding(rule,v,o,WHAT[rule],entity=ent,units=units or ['sheet'],unit=unit,source='the exposure sheet against the movement and the shots',checker=('finish/xsheet.py',VERSION),artifact=art,fault=fault,at=at or fault,**k)
    try:
        if not isinstance(sheet,dict) or sheet.get('format')!=FORMAT: return [f('XS-01','FAIL','the sheet is not in the format xsheet-2',fault='format')]
        M=Motion(motion); pol=sheet['policy']; g=M.clock.export_step(pol['base']); S=M.shots(shots,(pol['base'],)); F=[]; tol=pol['pose_tolerance']; span={i:(c.start_i,c.end_i) for i,c in S}
        if any(pol.get(k)!=POLICY[k] for k in POLICY): F.append(f('XS-01','NEEDS REVIEW',f"the sheet was made under a cadence policy that is not the standing one: {json.dumps({k:pol.get(k) for k in POLICY if pol.get(k)!=POLICY[k]})}",kind='declared',fault='policy'))
        if sheet.get('shots')!=[dict(id=i,i=list(v)) for i,v in span.items()]: F.append(f('XS-01','FAIL','the shots of the sheet are not the shots given',fault='shots'))
        if not motion_sha or not sheet['motion'].get('sha256'): F.append(f('XS-01','NEEDS REVIEW','the sheet is not tied to a movement file by its hash',kind='declared',fault='unbound'))
        elif sheet['motion']['sha256']!=motion_sha: F.append(f('XS-01','FAIL','the sheet was made for another movement file',fault='stale-movement'))
        if sorted(sheet['drawings'])!=M.actors: F.append(f('XS-01','FAIL',f"the sheet covers {sorted(sheet['drawings'])}; the movement has {M.actors}",fault='actors'))
        if set(sheet.get('rates',{}))!={name(r) for r in RATES}: F.append(f('XS-01','FAIL','the sheet must list exactly all supported export rates',fault='rates'))
        if sheet.get('version')!=VERSION or sheet['motion'].get('hz')!=pair(M.hz) or sheet['motion'].get('samples_n')!=M.n:
            F.append(f('XS-01','FAIL','stale sheet version or native clock metadata',fault='clock-metadata'))
        if [x for x in F if x['verdict']=='FAIL']: return stamp_all(F,art)
        F.append(f('XS-01','PASS',f'{len(S)} shots, {len(M.actors)} actors, movement of {M.n} samples at {M.hz} Hz',units=list(span),unit='shots'))
        for r,R in sheet['rates'].items():                         # XS-02 the clock of every rate, by the shared clock
            bad=[]
            try:
                validate_partition(M.clock,[c for _,c in S],rational(R.get('fps'),'fps')); want=[(x['frame'],x['i'],sid) for sid,c in S for x in c.frames(R['fps'])]; rows={}
                if name(R['fps'])!=r: bad.append(f"the rate is filed under {r} and says it is {name(R['fps'])}")
                for x in R['frames']: rows.setdefault(x.get('shot'),[]).append(dict(frame=x.get('n'),i=x.get('i'),source_i=x.get('i'),pts=Fraction(x['n'])/export_rate(R['fps']) if type(x.get('n')) is int else None))
                for sid,c in S: c.verify_export(R['fps'],rows.get(sid,[]))
                if [(x.get('n'),x.get('i'),x.get('shot')) for x in R['frames']]!=want: bad.append('global frame order or shot partition differs')
                if R.get('frames_n')!=len(want) or len(R['frames'])!=len(want): bad.append(f"{R.get('frames_n')} frames reported and {len(R['frames'])} listed; the shots have exactly {len(want)}")
            except ClockError as x: bad.append(f'at {r} a second: {x}')
            for b in bad: F.append(f('XS-02','FAIL',b,'film',[r],'rates','clock',r))
            if bad: continue
            F.append(f('XS-02','PASS',f'{len(want)} frames at {r} a second, each on its whole sample',units=[n for n,_,_ in want],unit='frames',at=r)); wrong=0
            for x in R['frames']:                                  # XS-05 what each frame shows
                if set(x['show'])!=set(M.actors):
                    wrong+=1;F.append(f('XS-05','FAIL','frame contains missing or foreign actor exposure entries','film',[x['n']],'frames','actor-coverage',f"{r}:{x['n']}"))
                for a in M.actors:
                    owed=shown(sheet,a,x['i'],x['shot']); got=x['show'].get(a)
                    if (got is None)==M.present(a,x['i']):
                        wrong+=1;F.append(f('XS-05','FAIL',f'frame {x["n"]} presence disagrees with native movement',a,[x['n']],'frames','presence',f"{r}:{x['n']}"))
                    if got==owed: continue
                    d=next((d for d in sheet['drawings'][a] if d['id']==got),None); wrong+=1
                    if d is None: F.append(f('XS-05','FAIL',f"frame {x['n']} at {r} shows {got!r}; the drawing owed is {owed}",a,[x['n']],'frames','wrong-drawing',f"{r}:{x['n']}"))
                    else:
                        m,j=M.drift(a,d['i'],x['i']); F.append(f('XS-05','FAIL' if m>tol else 'NEEDS REVIEW',f"frame {x['n']} at {r} reuses {got} where {owed} is owed: {j} is {m:.3f} m from the drawn pose ({tol} m allowed)",a,[x['n']],'frames','reused-pose',f"{r}:{x['n']}",kind='measured' if m>tol else 'proxy'))
            if not wrong: F.append(f('XS-05','PASS',f'every frame at {r} shows the drawing owed to it',units=[n for n,_,_ in want],unit='frames',at=r))
        for a in M.actors:                                         # the drawings themselves
            D=sheet['drawings'][a]; E=M.contact_events(a); H={h['drawing']:h for h in sheet['holds'] if h['actor']==a}; bad=Counter()
            def no(rule,o,fault,at): bad[rule]+=1; F.append(f(rule,'FAIL',o,a,[at],'samples',fault,str(at)))
            ids=[d['id'] for d in D]
            if len(ids)!=len(set(ids)):no('XS-05','duplicate drawing ID','duplicate-drawing','ids')
            held=[h for h in sheet['holds'] if h['actor']==a]
            if len(held)!=len(H) or any(k not in ids for k in H):no('XS-06','duplicate or foreign hold record','hold-identity','holds')
            for sid,(lo,hi) in span.items():
                # A frame-to-sheet self-comparison cannot detect deleting the
                # drawing *and* its exposure. Measure actual native presence.
                coverage=Counter(i for d in D if d.get('shot')==sid and type(d.get('i')) is int and type(d.get('until')) is int and lo<=d['i']<d['until']<=hi for i in range(d['i'],d['until'],g))
                for i in range(lo,hi,g):
                    if coverage[i] != int(M.present(a,i)):no('XS-05',f'base-grid drawing coverage {coverage[i]} at sample {i}, expected {int(M.present(a,i))}','coverage',i)
            for d in D:
                lo,hi=span.get(d.get('shot'),(0,-1))
                if d['id']!=f"{a}@{d['i']}" or type(d['i']) is not int or type(d['until']) is not int or not lo<=d['i']<d['until']<=hi or d['i']%g or d['until']%g or not M.present(a,d['i']): no('XS-05',f"drawing {d['id']} is not a drawing of sample {d['i']} on the grid inside shot {d.get('shot')}",'identity',d['i']); continue
                worst=(0.,'')
                for s in range(d['i']+g,d['until'],g):
                    cls,v,j,ev=_class(M,a,s,g,lo,hi,E,pol); n=(s-d['i'])//g; m,mj,_=M.drift_span(a,d['i'],s,start=s-g+1)
                    if m>worst[0]:worst=(m,mj)
                    m,mj=worst
                    if ev: no('XS-03',f"{d['id']} is held across {ev[0][2]} ({ev[0][1]} at sample {ev[0][0]})",'hold-across-contact',s); break
                    if m>tol and n>=pol['steps'][cls]: no('XS-04',f"{d['id']} is still on screen {n} steps on, where {cls} movement ({j} at {v:.2f} m/s) allows {pol['steps'][cls]} and {mj} has moved {m:.3f} m from the drawn pose",'held-too-long',s); break
                cls,v,j,ev=_class(M,a,d['i'],g,lo,hi,E,pol)
                if d.get('class')!=cls or d.get('speed')!=dict(value=round(v,4),joint=j) or d.get('contacts')!=[c_ for _,_,c_ in ev]:
                    no('XS-05',f'drawing {d["id"]} has false native class, speed, joint or contact metadata','drawing-metadata',d['i'])
                n=(d['until']-d['i'])//g; h=H.get(d['id'])
                if h and (n<=1 or h.get('steps')!=n or h.get('kind') not in ('still','cadence')):no('XS-06','false hold steps or kind','hold-metadata',d['i'])
                if h and h.get('kind')=='still':
                    md,j,tick=M.drift_span(a,d['i'],d['until']-1)
                    if md>tol:no('XS-04',f'{d["id"]} claims a still hold but {j} departs {md:.3f} m at native tick {tick}','false-still-native',tick)

                if n>1 and not (h and str(h.get('reason','')).strip() and h.get('i')==[d['i'],d['until']]): no('XS-06',f"{d['id']} stays {n} steps and no hold with a reason is declared for exactly that",'undeclared-hold',d['i'])
            if source_plan is not None:
                # Every native source tick must be considered, including
                # ticks not exported at 24/48/60. A common-grid exposure
                # cannot prove an unrepresented loop or transient absence.
                for sid,(lo,hi) in span.items():
                    for b in range(lo,hi,g):
                        pres=[M.present(a,k) for k in range(b,b+g)]
                        if any(x!=pres[0] for x in pres):
                            bad['XS-04']+=1;F.append(f('XS-04','NEEDS REVIEW',f'native actor presence changes inside common-grid cell {b}:{b+g}; exact 24/48/60 drawing scope cannot infer the transition',a,[b],'samples','native-subgrid-presence',str(b),kind='measured'));continue
                        # A following absent actor is a legitimate source
                        # boundary; never invent geometry for its endpoint.
                        if not pres[0] or not M.present(a,b+g):continue
                        md,j,tick=M.hidden_excursion(a,b,b+g)
                        if md>tol:
                            bad['XS-04']+=1;F.append(f('XS-04','NEEDS REVIEW',f'{j} has a source-only {md:.3f} m interior excursion at native tick {tick} beyond common-grid endpoint segment {b}:{b+g}; adapt timing/drawings or independently review',a,[tick],'samples','native-subgrid-excursion',f'{sid}:{tick}',kind='measured'))
            starts={(d['shot'],d['i']) for d in D}
            for i,k,c_ in E:
                sid=next((sid for sid,(lo,hi) in span.items() if lo<=i<hi),None); s=-(-i//g)*g
                if sid and s<span[sid][1] and M.present(a,s) and (sid,s) not in starts: no('XS-03',f'no new drawing at sample {s} for the {k} of {c_} at sample {i}','hold-across-contact',i)
            C=sheet['count'].get(a,{}); sec=sum((Fraction(g)/M.hz for lo,hi in span.values() for s in range(lo,hi,g) if M.present(a,s)),Fraction(0)); ok=C.get('drawings')==len(D) and C.get('seconds')==pair(sec) and abs(C.get('per_second',-1)-(len(D)/float(sec) if sec else 0))<1e-3 and C.get('by_class')==dict(Counter(d['class'] for d in D))
            F.append(f('XS-07','PASS' if ok else 'FAIL',f"{len(D)} drawings in {float(sec):.3f} s on screen: {len(D)/float(sec) if sec else 0:.2f} a second"+('' if ok else f"; the sheet reports {C.get('drawings')} and {C.get('per_second')}"),a,[d['i'] for d in D] or ['none'],'drawings','' if ok else 'count',at='count'))
            for rule,units,unit,msg in (('XS-03',[e[0] for e in E] or ['no contact'],'contact events',f'{len(E)} contact events, each with a new drawing'),('XS-04',[d['i'] for d in D],'drawings','no drawing outstays its class'),('XS-05',[d['i'] for d in D],'drawings','every drawing is of its own sample'),('XS-06',[d['i'] for d in D],'drawings',f'{len(H)} holds, each declared with a reason')):
                if not bad[rule] and units: F.append(f(rule,'PASS',msg,a,units,unit,at='drawings'))
        expevents=[]
        for a in M.actors:
            for sid,(lo,hi) in span.items():
                for i,k,c_ in M.contact_events(a):
                    if lo<=i<hi:
                        t=-(-i//g)*g; draw=next((d['id'] for d in sheet['drawings'][a] if d['i']==t and d['shot']==sid),None)
                        expevents.append(dict(id=f'{c_}:{k}:{a}',contact=c_,kind=k,actor=a,i=i,t=pair(M.clock.time(i)),drawing=draw))
        if sheet.get('events')!=expevents:F.append(f('XS-03','FAIL','contact event roster or exact drawing/tick metadata differs',fault='event-roster'))
        else:
            for r in RATES:
                k=name(r);want=_rate(sheet,M,S,r)
                if sheet['rates'][k].get('events')!=want['events']:
                    F.append(f('XS-03','FAIL',f'contact event timing differs at {k} fps',fault='event-timing',at=k))
        expected_off=[]
        for a in M.actors:
            for sid,(lo,hi) in span.items():
                for i in range(lo,hi,g):
                    if M.present(a,i):continue
                    reason=next(p.get('reason','') for p in M.m['presence'][a] if p['state']=='absent' and p['i'][0]<=i<=p['i'][1])
                    if expected_off and expected_off[-1]['actor']==a and expected_off[-1]['shot']==sid and expected_off[-1]['i'][1]==i:expected_off[-1]['i'][1]=i+g
                    else:expected_off.append(dict(actor=a,shot=sid,i=[i,i+g],reason=f'absent by the movement: {reason}'))
        if sheet.get('off')!=expected_off or any(h['actor'] not in M.actors for h in sheet['holds']):
            F.append(f('XS-05','FAIL','unaccounted native absence or foreign actor hold',fault='absence-roster'))
        if source_plan is not None:
            sem=semantic_boundaries(source_plan,motion,shots)
            if sheet.get('source_semantics')!=sem:F.append(f('XS-08','FAIL','source semantic boundaries missing or stale against independently replayed current plan',fault='source-semantic-roster'))
            starts={(a,d['shot'],d['i']) for a,v in sheet['drawings'].items() for d in v}
            missing=[r for r in sem['boundaries'] if (r['actor'],r['shot'],r['i']) not in starts]
            for r in missing:F.append(f('XS-08','FAIL',f"held stale drawing across source semantic change {r['roles']}",r['actor'],[r['i']],'samples','source-semantic-hold',f"{r['shot']}:{r['i']}"))
            if not missing and sheet.get('source_semantics')==sem:F.append(f('XS-08','PASS','all current source semantic boundaries have new drawing exposures; no visual approval',units=[f"{r['actor']}:{r['shot']}:{r['i']}" for r in sem['boundaries']],unit='semantic-boundaries'))
        elif 'source_semantics' in sheet:F.append(f('XS-08','NEEDS REVIEW','current exact source plan not provided for semantic replay',kind='declared',fault='source-plan-missing'))
        return stamp_all(F,art)
    except (Bad,ClockError,KeyError,TypeError,IndexError,AttributeError,ValueError,StopIteration) as x: return [f('XS-01','FAIL',f'the check could not be carried out: {type(x).__name__}: {x}',fault='input')]
def verdict(F): return 'FAIL' if any(x['verdict']=='FAIL' for x in F) else 'PASS' if F and all(x['verdict']=='PASS' for x in F) else 'NEEDS REVIEW'
def gate(c):
    """for studio/gateset.py: the xsheet-2 file c.file against the movement and the shots ON RECORD as its inputs"""
    me=on_record(c.m,c.id,c.file)
    try: (mp,M),(_,S)=parent(c,'motion-3'),parent(c,'shots-1')
    except Bad as x: return [_finding('XS-01','FAIL',str(x),WHAT['XS-01'],entity='film',units=['sheet'],unit='sheet',artifact=me,checker=('finish/xsheet.py',VERSION),fault='input',at='input')]
    try:
        A=c.m.d['artifacts'];direct=[p['id'] for p in A[c.id]['parents']];plans=[i for i in direct if A[i]['kind']=='plan-2']
        mids=[i for i in direct if A[i]['kind']=='motion'];native_plans=[p['id'] for i in mids for p in A[i]['parents'] if A[p['id']]['kind']=='plan-2']
        from finish import scene_ordinary_visual_scope as OVS
        records={i:(None,a) for i,a in A.items()}
        if len(mids)==1:OVS.exposure_scope(records,mids[0],c.id)
        if (plans or any('character' in r for r in M['skeletons'].values())) and (len(native_plans)!=1 or plans!=native_plans):raise Bad('native exposure lacks exact selected current motion source plan')
        if plans:
            if len(plans)!=1:raise Bad('ambiguous source plan')
            _,plan=parent(c,'plan-2')
        else:plan=None
    except (ValueError,KeyError,TypeError,AttributeError) as x:return [_finding('XS-08','FAIL',str(x),WHAT['XS-08'],entity='film',units=['sheet'],unit='sheet',artifact=me,checker=('finish/xsheet.py',VERSION),fault='source-plan',at='input')]
    return check(json.loads(Path(c.file).read_text()),M,S,sha(mp),me,source_plan=plan)

def _r(id,purpose,tol,unit,controls,faults): return dict(id=id,family='exposure',purpose=purpose,applies_to=['exposure','frame','character'],inputs=['xsheet-2','motion-3','shots-1']+(['plan-2'] if id=='XS-08' else []),unit=unit,tolerance=tol,tolerance_source='finish/xsheet.py POLICY: engineering choices, to be reviewed by the owner',department='exposure',severity='blocking',controls=[(x if ':' in x else 'f8:'+x) for x in controls],faults=[(x if ':' in x else 'f8:'+x) for x in faults],checker='finish/xsheet.py')
REGISTRY=[_r('XS-01',WHAT['XS-01'],'exact','sheet',['XS-OK'],['XS-STALE']),_r('XS-02',WHAT['XS-02'],'exact','frames',['XS-OK','XS-RATES'],['XS-RATE-48','XS-RATE-60','XS-FRACTION','XS-ONE-MORE','XS-HZ']),_r('XS-03',WHAT['XS-03'],'exact','contact events',['XS-OK','terminal_contact:test_terminal_hold','terminal_contact:test_real_release'],['XS-HOLD-CONTACT','terminal_contact:test_null_release_ends_early','terminal_contact:test_missing_acquire']),
          _r('XS-04',WHAT['XS-04'],POLICY,'drawings',['XS-OK'],['XS-LONG','f_xsheet_semantic:test_unsampled_native_excursion_and_true_hold_two_stories']),_r('XS-05',WHAT['XS-05'],POLICY['pose_tolerance'],'frames',['XS-OK'],['XS-REUSE']),_r('XS-06',WHAT['XS-06'],'exact','drawings',['XS-OK'],['XS-UNDECLARED']),_r('XS-07',WHAT['XS-07'],1e-3,'drawings',['XS-OK'],['XS-COUNT'])]

REGISTRY.append(_r('XS-08',WHAT['XS-08'],'exact','semantic-boundaries',['f_xsheet_semantic:test_two_source_stories'],['f_xsheet_semantic:test_stale_held_drawing_detected']))

if __name__=='__main__':
    a=sys.argv[1:]; rd=lambda p:json.loads(Path(p).read_text())
    try:
        if a[:1]==['build-native'] and len(a)==5:
            X=build(rd(a[1]),rd(a[2]),motion_sha=sha(a[1]),source_plan=rd(a[3]));Path(a[4]).write_text(json.dumps(X))
        elif a[:1]==['build'] and len(a) in(4,5):
            X=build(rd(a[1]),rd(a[2]),rd(a[4]) if len(a)==5 else None,motion_sha=sha(a[1])); Path(a[3]).write_text(json.dumps(X))
            for k,c in X['count'].items(): print(f"{k}: {c['drawings']} drawings, {c['per_second']} a second, {c['by_class']}")
        elif a[:1]==['check'] and len(a)==4:
            F=check(rd(a[1]),rd(a[2]),rd(a[3]),sha(a[2])); [print(x['verdict'],x['rule'],x['observed']) for x in F if x['verdict']!='PASS']; v=verdict(F); print(v); sys.exit(dict(PASS=0,FAIL=1).get(v,3))
        else: print(__doc__.split('\n\n')[0]); sys.exit(2)
    except (Bad,ClockError) as x: print('REFUSED:',x); sys.exit(2)
