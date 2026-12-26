"""WORLD ACTOR GATE: everybody in the scene is somebody, the whole time, on screen or off.

The plan says, for every actor and every stretch of the film, what state they are in and why (STATES), and what happens in the world that
others can see or hear (EVENTS). This gate holds the baked movement to that plan. Everything is measured in the world, in metres, from the
joints: where the camera is and how it moves is never counted as acting.

  python3 gates/world_actors.py PLAN.py BAKE.json [REPORT.md]      exit 1 on FAIL, 3 on NEEDS REVIEW, 0 on PASS

In the plan:
  STATES={actor: [dict(t=(from, to), state='in words', conscious=True|False, posture=one of POSTURES, condition='hurt, tired, ...',
                       support='what holds them up', attention=actor | (x,y,z) | None, goal='what they are trying to do', source='panel id' | 'own choice',
                       still='why they may be still' (optional), cannot=['stand','run'] (optional), moved_by='what moves an unconscious body' (optional),
                       ignores={event id: 'why they do not answer it'} (optional), appears='how they come to be there' / leaves='where they go' (optional)), ...]}
  EVENTS=[dict(id=, t=(from, to), at=actor | (x,y,z), by=[actors who do it], reach=metres it can be seen or heard from, what='in words', source=,
               force=True when it moves bodies itself (a blast, a pull): they move at once, nobody has to notice it first)]

WLD-01 state         every actor in the movement file has a complete state for every frame they exist; nobody the plan names is missing
WLD-02 stillness     a conscious actor who barely moves for long has a stated reason, is breathing, and looks where the plan says; an unconscious one does not move by themself
WLD-03 answers       a conscious actor within reach of an event answers it (turns to it, moves, or changes speed or course) or the plan says why not
WLD-04 continuity    nobody jumps, vanishes or appears between two frames, on screen or off; coming and going is stated in the plan
WLD-05 body          the body is in the posture the state says, and does nothing the state says it cannot
WLD-06 nobody twice  two actors do not move as copies of each other
WLD-07 where from    states that come from our own choice and not from the source are listed for a person
"""
import sys,json,math; from pathlib import Path; import numpy as np
RULES='wld-1'
LOW=0.06            # m/s: no joint faster than this = the actor is barely moving (the idle sway of the rig is about 0.03)
LONG=3.0            # s: a barely moving stretch this long is looked at
REVIEW_AFTER=8.0    # s: a justified, breathing, attentive stillness longer than this still goes to a person
BREATH=0.004        # m: the chest or shoulders must travel at least this far over a still stretch for the actor to count as breathing
ON_TARGET=45.0      # degrees: looking at something = the nose is within this of it
ON_SHARE=0.6        # share of a still stretch the actor must be looking where the plan says
REACT=1.2           # s after an event ends in which an answer still counts
REACT_MIN=0.1       # s: an answer sooner than this after the event starts is sooner than a person reacts; it goes to a person
TURN=20.0           # degrees: the nose comes at least this much nearer to the event = turned to it
MOVE=0.20           # m/s: a joint this fast, and at least twice the actor's level just before = moved in answer
SWERVE=0.6          # m/s: the pelvis changes its velocity by this much (speed or direction) = an actor already moving changed what they were doing
TWITCH=0.12         # m/s: an unconscious body moving faster than this with nothing moving it
JUMP=16.0           # m/s: no body crosses the ground faster than this between two frames
COPY=0.01           # m: two actors whose joints, taken from the pelvis, stay this close for COPY_FOR while both move, move as copies
COPY_FOR=2.0        # s
POSTURES=dict(lying=(0,.15),low=(0,.27),kneeling=(.18,.38),crouching=(.26,.46),standing=(.40,9),moving=None,carried=None,thrown=None,floating=None)      # pelvis height as a share of body height
POSTURE_SHARE=0.7
CANNOT=dict(stand=('pelvis',.42),run=('speed',2.2),walk=('speed',.5))      # what a state can forbid: pelvis above this share of body height, or crossing the ground faster than this many m/s
NEED=('state','conscious','posture','condition','support','goal','source')
PTS=('hip','neck','head','Lknee','Rknee','Lankle','Rankle','Lsh','Rsh','Lelbow','Relbow','Lhand','Rhand')
def rec(rule,verdict,shot,frames,expected,observed,actor=None): return dict(rule=rule,verdict=verdict,shot=shot,frames=frames,expected=expected,observed=observed,**({'actor':actor} if actor else {}))
def verdict(F): return 'FAIL' if any(f['verdict']=='FAIL' for f in F) else 'NEEDS REVIEW' if any(f['verdict']=='NEEDS REVIEW' for f in F) else 'PASS'
def runs(flags):
    out=[]
    for n,f in enumerate(flags):
        if f and out and out[-1][1]==n-1: out[-1][1]=n
        elif f: out.append([n,n])
    return out
class Scene:
    """the movement file, read once: per actor the frames they exist on, their joints, speed and nose"""
    def __init__(s,B,shots=()):
        s.B=B; s.FR=B['frames']; s.N=len(s.FR); s.fps=B.get('fps',24); s.t=[f['t'] for f in s.FR]; s.who=sorted({w for f in s.FR for w in f['J']}); s.h=B.get('h') or {}; s.shots=list(shots); s._c={}
    def n(s,t): return min(s.N-1,max(0,int(round((t-s.t[0])*s.fps))))
    def J(s,w,n,j): return np.array(s.FR[n]['J'][w][j],float)
    def here(s,w): return [w in f['J'] for f in s.FR]
    def speed(s,w):
        """per frame: the fastest joint, m/s, from the frame before (0 where the actor is not on both frames)"""
        if w not in s._c:
            v=[0.]*s.N
            for n in range(1,s.N):
                a,b=s.FR[n-1]['J'].get(w),s.FR[n]['J'].get(w)
                if a and b: v[n]=max(float(np.linalg.norm(np.array(b[j],float)-np.array(a[j],float))) for j in PTS if j in a and j in b)*s.fps
            s._c[w]=v
        return s._c[w]
    def where(s,x,n):
        """a point of the world at frame n: an actor's head, or a fixed point"""
        if isinstance(x,str): return s.J(x,n,'head') if x in s.FR[n]['J'] else None
        return np.array(x,float)
    def off_nose(s,w,n,x):
        """degrees between the actor's nose and the line from their head to x"""
        p=s.where(x,n)
        if p is None or w not in s.FR[n]['J']: return None
        d=p-s.J(w,n,'head'); m=float(np.linalg.norm(d)); v=s.J(w,n,'nose')
        return 0. if m<1e-6 else math.degrees(math.acos(max(-1,min(1,float(d@v)/m/float(np.linalg.norm(v))))))
    def shot(s,a,b):
        ids=[]
        for q in s.shots:
            if q['t'][0]<s.t[b]+1e-6 and s.t[a]<q['t'][1] and q['id'] not in ids: ids.append(q['id'])
        return ','.join(ids) or 'film'
    def on_screen(s,w,a,b,W=1280,H=720):
        """share of the frames a..b on which the actor's pelvis or head is in the picture. For the report only: being off screen excuses nothing"""
        try:
            sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'grey3d')); import cam as CAM
        except Exception: return None
        k=0; m=0
        for n in range(a,b+1):
            f=s.FR[n]
            if w not in f['J']: continue
            m+=1
            for j in ('hip','head'):
                xy,z=CAM.project(np.array(f['eye'],float),np.array(f['look'],float),f['fov'],f.get('roll',0) or 0,s.J(w,n,j),W,H)
                if z>0 and 0<=xy[0]<W and 0<=xy[1]<H: k+=1; break
        return k/m if m else None
def state_at(states,t):
    for q in states or ():
        if q['t'][0]-1e-6<=t<q['t'][1]-1e-6: return q
    return None
def conscious_at(P,actor,t):
    """for other stages (the assembler's drawing schedule): True, False, or None when the plan says nothing"""
    q=state_at((getattr(P,'STATES',None) or {}).get(actor),t); return None if q is None or not isinstance(q.get('conscious'),bool) else q['conscious']
def spans(S,q):
    """the frames of a state"""
    a=S.n(q['t'][0]); b=S.n(q['t'][1]-1e-6) if q['t'][1]<S.t[-1]+1/S.fps else S.N-1
    while a<S.N and S.t[a]<q['t'][0]-1e-6: a+=1
    while b>=0 and S.t[b]>=q['t'][1]-1e-6: b-=1
    return a,b
def w01(S,ST):
    F=[]; E1='every actor in the movement file has a state for every frame they exist: what they are doing, conscious or not, posture, condition, support, goal and where that comes from; and everyone the plan names is there'
    for w in S.who:
        here=S.here(w); L=ST.get(w)
        if not L: a,b=runs(here)[0][0],runs(here)[-1][1]; F.append(rec('WLD-01','FAIL',S.shot(a,b),[a,b],E1,f'{w} is in the movement file on {sum(here)} frame(s) and the plan gives them no state at all',w)); continue
        bad=[]
        for i,q in enumerate(L):
            miss=[k for k in NEED if q.get(k) in (None,'')]+(['conscious (true or false)'] if not isinstance(q.get('conscious'),bool) else [])+([f'posture {q.get("posture")!r} is not one of {", ".join(POSTURES)}'] if q.get('posture') not in POSTURES else [])
            if miss: bad.append(f'state {i+1} ({q.get("t")}) lacks {", ".join(dict.fromkeys(miss))}')
            if 'attention' not in q: bad.append(f'state {i+1} ({q.get("t")}) does not say where their attention is (attention=None means nowhere in particular)')
        gap=runs([here[n] and state_at(L,S.t[n]) is None for n in range(S.N)])
        if gap: bad.append('no state on frames '+', '.join(f'{a} to {b}' for a,b in gap[:4]))
        if bad: a,b=runs(here)[0][0],runs(here)[-1][1]; F.append(rec('WLD-01','FAIL',S.shot(a,b),[a,b],E1,f'{w}: '+'; '.join(bad[:5]),w))
        else: a,b=runs(here)[0][0],runs(here)[-1][1]; F.append(rec('WLD-01','PASS',S.shot(a,b),[a,b],E1,f'{w}: {len(L)} state(s) cover frames {a} to {b}',w))
    for w in ST:
        if w not in S.who: F.append(rec('WLD-01','FAIL','film',[0,S.N-1],E1,f'the plan gives {w} {len(ST[w])} state(s) and {w} is nowhere in the movement file: a missing actor',w))
    return F
def w02(S,ST):
    F=[]; E2=f'a conscious actor who moves no joint faster than {LOW} m/s for {LONG:g} s or more has a stated reason to be still in every state that stretch runs through, is breathing (chest or shoulders travel {BREATH*1000:g} mm or more) and looks where the plan says; an unconscious body moves only when something moves it'
    for w in S.who:
        v=S.speed(w); any_=False; L=ST.get(w) or []; Q=[state_at(L,S.t[n]) if w in S.FR[n]['J'] else None for n in range(S.N)]
        for q in L:
            if q.get('conscious') is not False: continue
            a,b=spans(S,q)
            if b<a: continue
            any_=True; tw=[n for n in range(a+1,b+1) if v[n]>TWITCH] if not q.get('moved_by') else []; src=q.get('source') not in (None,'','own choice')
            if tw: F.append(rec('WLD-02','FAIL',S.shot(tw[0],tw[-1]),[tw[0],tw[-1]],E2,f'{w} is unconscious ({q["state"]}) and moves by themself on {len(tw)} frame(s), up to {max(v[n] for n in tw):.2f} m/s, with nothing said to move them',w))
            else: F.append(rec('WLD-02','PASS' if src else 'NEEDS REVIEW',S.shot(a,b),[a,b],E2,f'{w} is unconscious ({q["state"]}; from {q.get("source")}) and '+(f'is moved only by: {q["moved_by"]}' if q.get('moved_by') else f'does not move by themself (fastest joint {max(v[a+1:b+1] or [0]):.3f} m/s)')+('' if src else '. That they are unconscious is our own choice, not the source: a person confirms it'),w))
        # a still stretch is followed through every state it runs through: stillness does not start again at a change of state or at a cut
        for x,y in runs([n>0 and Q[n] is not None and Q[n-1] is not None and Q[n].get('conscious') is True and Q[n-1].get('conscious') is True and v[n]<LOW for n in range(S.N)]):
            x=x-1; dur=(y-x+1)/S.fps
            if dur<LONG: continue
            any_=True; br=max(float(np.linalg.norm(np.ptp(np.array([S.J(w,n,j) for n in range(x,y+1)]),axis=0))) for j in ('neck','Lsh','Rsh','head')); through=[]
            for n in range(x,y+1):
                if not any(Q[n] is q for q in through): through.append(Q[n])
            scr=S.on_screen(w,x,y); m=f'{w}: no joint faster than {max(v[x+1:y+1] or [0]):.3f} m/s for {dur:.2f} s (film frames {x} to {y}, {"in the picture" if scr and scr>.5 else "out of the picture" if scr is not None else "picture not judged"}) while the plan has them: '+'; then: '.join(q['state'] for q in through)+f'. Chest and shoulders travel {br*1000:.1f} mm'
            noreason=[q['state'] for q in through if not q.get('still')]; away=[]; looks=[]
            for q in through:
                tg=q.get('attention'); ns=[n for n in range(x,y+1) if Q[n] is q]
                if tg is None or len(ns)<S.fps: continue
                offs=[o for o in (S.off_nose(w,n,tg) for n in ns) if o is not None]
                if not offs: continue
                sh=sum(o<=ON_TARGET for o in offs)/len(offs); looks.append(f'looks at {tg if isinstance(tg,str) else "the stated point"} on {sh:.0%} of film frames {ns[0]} to {ns[-1]} (mean {np.mean(offs):.0f} degrees off)'); (sh<ON_SHARE) and away.append(q['state'])
            m+=('; '+'; '.join(looks) if looks else '')
            if noreason: F.append(rec('WLD-02','FAIL',S.shot(x,y),[x,y],E2,m+'. The plan gives no reason to be still in: '+'; '.join(noreason)+'. A conscious actor does not stop like a prop',w))
            elif br<BREATH: F.append(rec('WLD-02','FAIL',S.shot(x,y),[x,y],E2,m+'. Reason given: '+'; '.join(dict.fromkeys(q['still'] for q in through))+'. But nothing of them moves: not breathing',w))
            elif away: F.append(rec('WLD-02','FAIL',S.shot(x,y),[x,y],E2,m+'. Reason given: '+'; '.join(dict.fromkeys(q['still'] for q in through))+'. But they are not looking where the plan says',w))
            else: F.append(rec('WLD-02','NEEDS REVIEW' if dur>REVIEW_AFTER else 'PASS',S.shot(x,y),[x,y],E2,m+'. Reason given: '+'; '.join(dict.fromkeys(q['still'] for q in through))+(f'. Longer than {REVIEW_AFTER:g} s: a person judges whether the stillness reads as intended' if dur>REVIEW_AFTER else ''),w))
        if not any_ and L: a,b=runs(S.here(w))[0][0],runs(S.here(w))[-1][1]; F.append(rec('WLD-02','PASS',S.shot(a,b),[a,b],E2,f'{w} is conscious throughout and never barely moving for {LONG:g} s',w))
    return F
def w03(S,ST,EV):
    F=[]; E3=f'a conscious actor within reach of an event answers it by {REACT:g} s after it ends: the nose comes {TURN:g} degrees nearer to it, or a joint moves at {MOVE} m/s or more and at least twice as fast as just before, or the pelvis changes its velocity by {SWERVE} m/s (an actor already moving changes speed or course); or the plan says why not'
    for e in EV:
        a=S.n(e['t'][0]); b=min(S.N-1,S.n(e['t'][1]+REACT)); p0=S.where(e['at'],a)
        if p0 is None: F.append(rec('WLD-03','FAIL',S.shot(a,b),[a,b],E3,f'event {e["id"]}: {e["at"]} is not in the movement file when it starts, so nobody can answer it')); continue
        for w in S.who:
            if w in (e.get('by') or ()) or w==e['at'] or w not in S.FR[a]['J']: continue
            q=state_at(ST.get(w),S.t[a]); d=float(np.linalg.norm(S.J(w,a,'head')-p0)); nm=f'{w} ({q["state"] if q else "no state"}), {d:.1f} m from "{e["what"]}" (film frames {a} to {b})'
            if d>e.get('reach',8): continue
            if q is None: continue                                 # WLD-01 has failed it
            if q.get('conscious') is False: F.append(rec('WLD-03','PASS',S.shot(a,b),[a,b],E3,nm+': unconscious, cannot answer',w)); continue
            v=S.speed(w); pre=range(max(1,a-S.fps),a+1); base=float(np.mean([v[n] for n in pre])) if len(pre) else 0.; o0=S.off_nose(w,a,e['at']); best=None; first=None; pk=0.; dv=0.
            vel=lambda n:(S.J(w,n,'hip')-S.J(w,n-1,'hip'))*S.fps if n>0 and w in S.FR[n]['J'] and w in S.FR[n-1]['J'] else np.zeros(3); v0=vel(a)
            for n in range(a,b+1):
                if w not in S.FR[n]['J']: break
                o=S.off_nose(w,n,e['at']); pk=max(pk,v[n]); dv=max(dv,float(np.linalg.norm(vel(n)-v0)))
                if o is not None and (best is None or o<best): best=o
                if first is None and ((o is not None and o0 is not None and o0-o>=TURN) or (v[n]>=MOVE and v[n]>=2*base) or float(np.linalg.norm(vel(n)-v0))>=SWERVE): first=n
            m=nm+f': nose {o0:.0f} degrees off it as it starts, {best:.0f} at nearest; fastest joint {pk:.2f} m/s (level before {base:.2f}); pelvis velocity changes by up to {dv:.1f} m/s' if o0 is not None and best is not None else nm
            if first is not None: dly=(first-a)/S.fps; soon=dly<REACT_MIN and not e.get('force'); F.append(rec('WLD-03','NEEDS REVIEW' if soon else 'PASS',S.shot(a,b),[a,b],E3,m+f'; answers {dly:.2f} s after it starts (film frame {first})'+('; it moves them itself, no noticing needed' if e.get('force') else '' if not soon else f': sooner than a person reacts ({REACT_MIN} s). Either they were already doing it, or the answer was keyed on the event itself'),w))
            elif (q.get('ignores') or {}).get(e['id']): F.append(rec('WLD-03','NEEDS REVIEW',S.shot(a,b),[a,b],E3,m+f'; no answer. Reason given: {q["ignores"][e["id"]]}',w))
            else: F.append(rec('WLD-03','FAIL',S.shot(a,b),[a,b],E3,m+'; no answer, and the plan gives no reason: they neither turn to it nor move',w))
    return F
def w04(S,ST):
    F=[]; E4=f'nobody crosses the ground faster than {JUMP:g} m/s between two frames, and nobody appears or vanishes except where the plan says how (appears= on a first state, leaves= on a last one), on screen or off'
    for w in S.who:
        here=S.here(w); R=runs(here); bad=[]; top=0.
        for n in range(1,S.N):
            if here[n] and here[n-1]: d=float(np.linalg.norm((S.J(w,n,'hip')-S.J(w,n-1,'hip'))))*S.fps; top=max(top,d); (d>JUMP) and bad.append(f'jumps {d/S.fps:.2f} m between film frames {n-1} and {n} ({d:.0f} m/s)')
        L=ST.get(w) or []
        for i,(a,b) in enumerate(R):
            if a>0 and not (L and i==0 and L[0].get('appears')): bad.append(f'appears at film frame {a} with nothing in the plan saying how')
            if b<S.N-1 and not (L and i==len(R)-1 and L[-1].get('leaves')): bad.append(f'is gone after film frame {b} with nothing in the plan saying where to')
        if len(R)>1: bad.append(f'is missing on film frames '+', '.join(f'{x[1]+1} to {y[0]-1}' for x,y in zip(R,R[1:])))
        a,b=R[0][0],R[-1][1]; off=S.on_screen(w,a,b)
        F.append(rec('WLD-04','FAIL' if bad else 'PASS',S.shot(a,b),[a,b],E4,f'{w}: '+('; '.join(bad[:4]) if bad else f'on every film frame from {a} to {b}, fastest across the ground {top:.1f} m/s'+(f'; in the picture on {off:.0%} of them and followed just the same on the rest' if off is not None else '')),w))
    return F
def w05(S,ST):
    F=[]; E5=f'the body is in the posture its state says on at least {POSTURE_SHARE:.0%} of the frames of that state (pelvis height as a share of body height), and does nothing the state says it cannot'
    for w in S.who:
        v=S.speed(w); h=float(S.h.get(w) or 1.75)
        for q in ST.get(w) or ():
            a,b=spans(S,q); ns=[n for n in range(a,b+1) if w in S.FR[n]['J']]
            if not ns or q.get('posture') not in POSTURES: continue
            hip=[S.J(w,n,'hip')[1]/h for n in ns]; band=POSTURES[q['posture']]; bad=[]
            if band:
                ok=sum(band[0]<=x<=band[1] for x in hip)/len(hip)
                if ok<POSTURE_SHARE: bad.append(f'said to be {q["posture"]} (pelvis {band[0]:g} to {band[1]:g} of body height) and is so on {ok:.0%} of the frames; the pelvis is at {min(hip):.2f} to {max(hip):.2f}')
            for c in q.get('cannot') or ():
                kind,lim=CANNOT[c]
                if kind=='pelvis': k=[n for n,x in zip(ns,hip) if x>lim]; k and bad.append(f'cannot {c}, and the pelvis is above {lim:g} of body height on {len(k)} frame(s) from film frame {k[0]}')
                else:
                    g=[float(np.linalg.norm((S.J(w,n,'hip')-S.J(w,n-1,'hip'))[[0,2]]))*S.fps if n-1 in ns else 0. for n in ns]; k=[n for n,x in zip(ns,g) if x>lim]; k and bad.append(f'cannot {c}, and crosses the ground at up to {max(g):.1f} m/s (film frame {k[0]})')
            F.append(rec('WLD-05','FAIL' if bad else 'PASS',S.shot(ns[0],ns[-1]),[ns[0],ns[-1]],E5,f'{w}, {q["state"]}: '+('; '.join(bad) if bad else f'{q["posture"]}, pelvis at {min(hip):.2f} to {max(hip):.2f} of body height'+(f'; cannot {", ".join(q["cannot"])}: respected' if q.get('cannot') else '')),w))
    return F
def w06(S,ST):
    E6=f'no two actors move as copies: their joints, taken from the pelvis, do not stay within {COPY*100:g} cm of each other for {COPY_FOR:g} s while both are moving'; F=[]; W=[w for w in S.who if ST.get(w)]; need=int(COPY_FOR*S.fps)
    for i,u in enumerate(W):
        for w in W[i+1:]:
            vu,vw=S.speed(u),S.speed(w); same=[]
            for n in range(S.N):
                a,b=S.FR[n]['J'].get(u),S.FR[n]['J'].get(w)
                same.append(bool(a and b and vu[n]>=MOVE and vw[n]>=MOVE and max(float(np.linalg.norm((np.array(a[j],float)-np.array(a['hip'],float))-(np.array(b[j],float)-np.array(b['hip'],float)))) for j in PTS if j in a and j in b)<=COPY))
            for x,y in runs(same):
                if y-x+1>=need: F.append(rec('WLD-06','FAIL',S.shot(x,y),[x,y],E6,f'{u} and {w} move as one copied body for {(y-x+1)/S.fps:.2f} s (film frames {x} to {y})',u))
    return F or [rec('WLD-06','PASS','film',[0,S.N-1],E6,f'{len(W)} actors, {len(W)*(len(W)-1)//2} pairs: none moves as a copy of another')]
def w07(S,ST):
    E7='every state comes from the source (a panel id) or is marked as our own choice; our own choices are listed for a person'; own=[f'{w}: {q["state"]} ({q["t"][0]:g} to {q["t"][1]:g} s)' for w in ST for q in ST[w] if q.get('source')=='own choice']; n=sum(len(v) for v in ST.values())
    return [rec('WLD-07','NEEDS REVIEW' if own else 'PASS','film',[0,S.N-1],E7,(f'{len(own)} of {n} state(s) are our own choice, not shown in the source: '+'; '.join(own)) if own else f'all {n} state(s) name a source panel')]
def check(B,P):
    """B: the movement file as read; P: the plan module (STATES, EVENTS, SHOTS) -> findings"""
    ST=getattr(P,'STATES',None); EV=getattr(P,'EVENTS',None); S=Scene(B,getattr(P,'SHOTS',()))
    if not isinstance(ST,dict) or not ST: return [rec('WLD-01','FAIL','film',[0,S.N-1],'the plan says what every actor is doing, and why, for the whole film (STATES)',f'the plan has no STATES: {len(S.who)} actor(s) in the movement file have no stated purpose, condition or attention')]
    F=w01(S,ST)+w02(S,ST)
    F+=w03(S,ST,EV) if isinstance(EV,list) and EV else [rec('WLD-03','NEEDS REVIEW','film',[0,S.N-1],'the plan lists what happens in the world that others can see or hear (EVENTS)','the plan lists no events, so nobody was held to answering anything')]
    return F+w04(S,ST)+w05(S,ST)+w06(S,ST)+w07(S,ST)
def table(B,P):
    """the world sheet: one row for every actor in every shot. What the plan says they are doing, and what was measured"""
    ST=getattr(P,'STATES',None) or {}; S=Scene(B,getattr(P,'SHOTS',())); L=['| Shot | Film frames | Actor | In the picture | State (plan) | Conscious | Attention (plan) | Fastest joint m/s | Chest travel mm | Nose off attention | Pelvis / height | From |','|---|---|---|---|---|---|---|---|---|---|---|---|']
    for q in S.shots:
        a=S.n(q['t'][0]); b=S.n(q['t'][1])-1 if q['t'][1]<S.t[-1]+1/S.fps else S.N-1
        for w in S.who:
            ns=[n for n in range(a,b+1) if w in S.FR[n]['J']]
            if not ns: continue
            st=state_at(ST.get(w),S.t[ns[len(ns)//2]]) or {}; v=S.speed(w); scr=S.on_screen(w,ns[0],ns[-1]); tg=st.get('attention'); offs=[o for o in (S.off_nose(w,n,tg) for n in ns) if o is not None] if tg is not None else []
            br=max(float(np.linalg.norm(np.ptp(np.array([S.J(w,n,j) for n in ns]),axis=0))) for j in ('neck','Lsh','Rsh')); hip=[S.J(w,n,'hip')[1]/float(S.h.get(w) or 1.75) for n in ns]
            L.append(f"| {q['id']} | {ns[0]} to {ns[-1]} | {w} | {'no' if not scr else 'yes' if scr>.99 else f'{scr:.0%}'} | {st.get('state','NONE')} | {st.get('conscious','?')} | {tg if isinstance(tg,str) else 'a point' if tg is not None else 'none'} | {max(v[n] for n in ns):.2f} | {br*1000:.0f} | {f'{np.mean(offs):.0f} deg' if offs else ''} | {min(hip):.2f} to {max(hip):.2f} | {st.get('source','')} |")
    return '\n'.join(L)
if __name__=='__main__':
    if len(sys.argv)<3: sys.exit('usage: python3 gates/world_actors.py PLAN.py BAKE.json [REPORT.md]')
    sys.path.insert(0,str(Path(__file__).resolve().parent)); import planfile
    P=planfile.load(sys.argv[1]); B=json.loads(Path(sys.argv[2]).read_text()); F=check(B,P); v=verdict(F)
    for f in F:
        if f['verdict']!='PASS': print(f"{f['rule']} {f['verdict']} | {f['shot']} | {f['observed']}")
    print(f"world actors ({RULES}): {v} ({sum(f['verdict']=='FAIL' for f in F)} fail, {sum(f['verdict']=='NEEDS REVIEW' for f in F)} for a person, {sum(f['verdict']=='PASS' for f in F)} pass)")
    if len(sys.argv)>3: Path(sys.argv[3]).write_text(f'# World actors: {v}\n\nRules {RULES}. Measured in the world, in metres; the camera is never counted as acting.\n\n## Findings\n\n'+'\n'.join(f"- **{f['rule']} {f['verdict']}** ({f['shot']}, film frames {f['frames'][0]} to {f['frames'][1]}): {f['observed']}" for f in F)+'\n\n## Every actor in every shot\n\n'+table(B,P)+'\n')
    sys.exit(1 if v=='FAIL' else 3 if v=='NEEDS REVIEW' else 0)
