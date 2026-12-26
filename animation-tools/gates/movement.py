"""MOVEMENT GATE, read from the baked movement data only (it never opens the scene).  movement.py BAKE.json PLAN.py [RIG.json]
MOV-00 every figure in every frame is whole: finite joints, and a complete, finite rig report (diag)   FAIL if not: bake again
MOV-01 nothing goes through the floor                                                               FAIL
MOV-02 no joint moves faster than a body can: hip 9.5, head 11, hands and feet 17 m/s.             FAIL
       Under an outside force authored in the plan (forces=[...]) and while thrown by it, 1.2 times that.
MOV-03 the rig REPORTS it reached what it was asked to reach: legs always, settled arms             FAIL
       This is the rig's own account, not an independent measurement. What a missed reach does to the
       body is measured from the joints by MOV-08, by the contact gate (hands meet) and BLK-05 (feet stay).
MOV-04 the head turns no more than 80 degrees from the chest, MEASURED from the baked joints         FAIL
       (head facing against chest facing, around the spine). The rig's own neck figure is not used.
MOV-08 no limb changes length: every upper arm, forearm, thigh and shin, measured from the baked      FAIL
       joints, stays within 3% of that figure's usual length. For a character with a usable rig contract
       the contract judges instead (MOV-09), because only it can allow a declared stretch.
MOV-05 two heads, or two bodies, are never in the same place                                        FAIL
MOV-09 every limb measures the rest length declared for that character in a rig contract taken from    FAIL; NEEDS REVIEW with no usable contract
       a model sheet (gates/rigcontract.py), except where the contract declares a stretch. Every bone of
       the contract's skeleton must be measured in every frame the character is in: a bone or a frame
       that was not measured is a FAIL, never a pass. Units are declared on both sides and converted.
       MOV-08 alone cannot show a limb that is wrong all the time. Proportions are never invented here.
       Where the gate runs for a project (studio/gateset.py) the contract is read only from the rig
       contract file on record as an input of the bake, never from the plan.
MOV-10 no knee or elbow changes the side it bends to from one frame to the next. Measured in the body's    FAIL; NEEDS REVIEW when fast but sustained
       own frame (spine, chest), as the turn of the bend plane about the limb with the swing of the limb
       itself taken out, wherever the limb is bent 15 degrees or more in both frames.
       FAIL: 90 degrees or more in one frame; or 45 or more in one frame with the frames either side under
       a quarter of it (a jump to a new bend direction); or 45 or more one way and straight back the next
       frame (a pop); or 30 or more while the end of the limb is held still (under 1.5 cm) and its root is
       not moving (under 3 cm): a planted leg cannot swing its knee with nothing else moving.
       NEEDS REVIEW: sustained and fast, perhaps meant; a person decides in grey: 45 or more a frame.
       CALIBRATED PER MOTION: while the rig reports the figure in its run cycle (rig report: motion), the
       45 above is 75 for the pop and the review (a sprinting leg turns through a large part of its cycle
       in one frame of 24; that is the motion). The 90, the jump and the held-still rule do not change.
MOV-11 no knee or elbow opens or closes faster than a body can, or snaps back within two frames.            FAIL; NEEDS REVIEW when fast for its situation
       FAIL: knee over 2000, elbow over 2500 degrees a second (about the fastest kick and throw measured
       in people); or the angle goes 25 degrees or more one way and back in two successive frames while
       the frames before and after are quiet (under a third of it): a one-frame snap, not a fast cycle.
       NEEDS REVIEW: over 800 degrees a second with the end of the limb held still (a planted leg: the body
       is dropping or rising that fast), over 1200 otherwise, over 1600 in the run cycle.
       These figures are settings of this gate (FLEXMAX, HELD, FREE, RUN), not measurements of a character.
       The motion is the rig's own account, like MOV-03; it can only move a review level, never a FAIL limit
       of 90 degrees, 2000 or 2500 degrees a second.
MOV-12 the rig chose the bend side itself in this frame (rig report: pole), because the plan gave none       NEEDS REVIEW
MOV-13 every arm and leg of every figure can be measured in every frame. A limb that cannot be measured is    FAIL; NEEDS REVIEW
       missing evidence, never a pass: a joint that is not there, a bone with no length or a value that is not
       a number is a FAIL; a body with no usable frame of its own (spine and chest pointing the same way) or a
       bend turn that cannot be worked out is NEEDS REVIEW. One exception, and only this one: a limb bent less
       than 15 degrees has no bend side, so MOV-10 says nothing about it (its speed is still judged by MOV-11).
       A gate run in which no limb at all was compared is NEEDS REVIEW.
MOV-06 who is in the picture in each shot (reported, never a fault here; the camera gate judges framing)
Planted feet are judged by the blocking gate (BLK-05) and held contacts by the contact gate (INT), not here.
check(bake, shots) -> records {rule, verdict, shot, frames, expected, observed}"""
import sys,json,math,numpy as np; from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent)); import rigcontract
RULES='mov-8'; LIM=dict(hip=9.5,head=11.0); OTHER=17.0; PARTS=('hip','neck','head','Lknee','Rknee','Lankle','Rankle','Lhand','Rhand'); FAST=('hip','head','Lhand','Rhand','Lankle','Rankle'); ANK=.04
A=lambda v:np.array(v,float)
SEG=dict(upper=('sh','elbow'),fore=('elbow','hand'),thigh=('hip','knee'),shin=('knee','ankle')); FACING=('nose','chestf','spine')
fin=lambda v:isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v); vec=lambda v:isinstance(v,list) and len(v)==3 and all(fin(x) for x in v)
def whole(f):
    """every figure has every joint the checks read, all finite, and a complete finite rig report"""
    for w,j in f['J'].items():
        d=f.get('diag',{}).get(w)
        if not isinstance(d,dict) or not fin(d.get('over')) or not fin(d.get('arm')) or not isinstance(d.get('moving'),bool) or not vec(d.get('root')): return False
        if any(not vec(j.get(k)) for k in PARTS+FACING+tuple(s+a for s in 'LR' for a in('sh','elbow','hip'))): return False
    return True
def rec(rule,verdict,shot,frames,expected,observed): return dict(rule=rule,verdict=verdict,shot=shot,frames=frames,expected=expected,observed=observed)
def in_view(f,p,asp=16/9):
    e,l=A(f['eye']),A(f['look']); d=l-e; d/=np.linalg.norm(d); r=np.cross([0,1,0],d); r/=np.linalg.norm(r); u=np.cross(d,r); q=A(p)-e; z=q@d
    if z<.1: return False
    k=1/math.tan(math.radians(f['fov']/2)); return abs((q@r)/z*k)<1 and abs((q@u)/z*k*asp)<1
LIMBS=dict(leg=('hip','knee','ankle'),arm=('sh','elbow','hand')); FLEXMAX=dict(leg=2000.,arm=2500.); HELD,FREE=800.,1200.; RUN=dict(turn=75.,flex=1600.); JOINT=dict(leg='knee',arm='elbow')
def _limb(j,s,kind):
    """one limb in one frame, in the body's own frame: its direction, the side it bends to, how far it is bent"""
    try: r,m,e=(A(j[s+k]) for k in LIMBS[kind]); up=A(j['spine']); fw=A(j['chestf'])
    except KeyError as k: return dict(bad=f'has no {k.args[0]} in the data',hard=True)
    a=e-r; u1=m-r; u2=e-m
    if not all(np.isfinite(x).all() for x in(a,u1,u2,up,fw)): return dict(bad='has a value that is not a number',hard=True)
    L,l1,l2,nu=(float(np.linalg.norm(x)) for x in(a,u1,u2,up))
    if min(L,l1,l2)<1e-6: return dict(bad='has a bone with no length, or its two ends in one place',hard=True)
    if nu<1e-6: return dict(bad='cannot be measured: the body has no spine direction',hard=False)
    up=up/nu; fw=fw-up*(fw@up); nf=float(np.linalg.norm(fw))
    if nf<1e-6: return dict(bad='cannot be measured: the chest points along the spine, so the body has no front',hard=False)
    fw=fw/nf; rt=np.cross(up,fw); body=lambda v:np.array([v@rt,v@up,v@fw]); ah=a/L; p=u1-ah*(u1@ah); pn=float(np.linalg.norm(p))
    return dict(ax=body(ah),p=body(p/pn) if pn>1e-6 else None,flex=math.degrees(math.acos(max(-1.,min(1.,float(u1@u2)/l1/l2)))),end=e,root=r)
def _twist(x0,x1):
    """degrees the bend plane turned about the limb between two frames, with the swing of the limb itself taken out.
    None: the limb is nearly straight in one of the frames (under 15 degrees), the one defined exception. 'reversed': the limb points the
    opposite way from one frame to the next. 'undefined': bent, and still no answer."""
    if min(x0['flex'],x1['flex'])<15: return None
    if x0['p'] is None or x1['p'] is None: return 'undefined'
    a0,a1,p0,p1=x0['ax'],x1['ax'],x0['p'],x1['p']; v=np.cross(a0,a1); s=float(np.linalg.norm(v)); c=float(a0@a1)
    if s>1e-9: k=v/s; g=math.atan2(s,c); p0=p0*math.cos(g)+np.cross(k,p0)*math.sin(g)+k*(k@p0)*(1-math.cos(g))
    elif c<0: return 'reversed'
    p0=p0-a1*(p0@a1); n=float(np.linalg.norm(p0))
    if n<1e-6: return 'undefined'
    p0=p0/n; return math.degrees(math.atan2(float(np.cross(p0,p1)@a1),float(p0@p1)))
def limb_motion(F,fps,sid,broken):
    """MOV-10, MOV-11, MOV-12: see the header."""
    S={}; bad={}; done=0; add=lambda rule,verdict,n,who,what,val:bad.setdefault((rule,verdict,sid(n),who,what),[]).append((n,val))
    for n,f in enumerate(F):
        if n in broken: continue
        for w,j in f['J'].items():
            if f.get('diag',{}).get(w,{}).get('pole'): add('MOV-12','NEEDS REVIEW',n,w,'the rig chose the bend side itself',float(f['diag'][w]['pole']))
            for s in 'LR':
                for kind in LIMBS:
                    x=_limb(j,s,kind)
                    if 'bad' in x: add('MOV-13','FAIL' if x['hard'] else 'NEEDS REVIEW',n,f"{w}: {'left' if s=='L' else 'right'} {kind}",x['bad'],1.); continue
                    x['run']=f.get('diag',{}).get(w,{}).get('motion')=='run'; S.setdefault((w,s,kind),{})[n]=x
    for (w,s,kind),X in S.items():
        nm=f"{w}: {'left' if s=='L' else 'right'} {JOINT[kind]}"; step=lambda n:(X[n-1],X[n]) if n in X and n-1 in X and abs(F[n].get('t',n/fps)-F[n-1].get('t',(n-1)/fps)-1/fps)<.5/fps else None      # across cuts too: a cut changes the camera, not the body. Only a real gap in time between two frames stops the comparison
        tw={n:_twist(*step(n)) for n in X if step(n)}; df={n:X[n]['flex']-X[n-1]['flex'] for n in X if step(n)}; done+=len(df)
        for n in [n for n,v in tw.items() if isinstance(v,str)]:
            if tw[n]=='reversed': add('MOV-10','FAIL',n,nm,'points the opposite way from one frame to the next',180.)
            else: add('MOV-13','NEEDS REVIEW',n,nm.replace(JOINT[kind],kind),'is bent, and the turn of its bend still cannot be worked out',1.)
            tw[n]=None
        for n in sorted(df):
            x0,x1=step(n); sg=tw.get(n) or 0.; back=max((abs(tw[m]) for m in(n-1,n+1) if tw.get(m) is not None and tw[m]*sg<0),default=0.); lv=RUN['turn'] if x1['run'] and x0['run'] else 45.; fl=RUN['flex'] if x1['run'] and x0['run'] else FREE; still=float(np.linalg.norm(x1['end']-x0['end']))<.015; held=float(np.linalg.norm(x1['end']-x0['end']))<.015 and float(np.linalg.norm(x1['root']-x0['root']))<.03; t=abs(tw[n]) if tw.get(n) is not None else 0.; near=max(abs(tw.get(n-1) or 0.),abs(tw.get(n+1) or 0.))
            if t>=90: add('MOV-10','FAIL',n,nm,'changes the side it bends to in one frame',t)
            elif held and t>=30: add('MOV-10','FAIL',n,nm,'swings round while the end of the limb is held still and the body is not moving',t)
            elif t>=45 and near<t/4: add('MOV-10','FAIL',n,nm,'jumps to a new bend direction in one frame',t)
            elif t>=lv and back>=lv: add('MOV-10','FAIL',n,nm,'turns its bend for a single frame and straight back (a pop)',t)
            elif t>=lv: add('MOV-10','NEEDS REVIEW',n,nm,'turns its bend fast over several frames',t)
            v=abs(df[n])*fps
            if v>FLEXMAX[kind]: add('MOV-11','FAIL',n,nm,'opens or closes faster than a body can',v)
            elif n-1 in df and df[n]*df[n-1]<0 and min(abs(df[n]),abs(df[n-1]))>=25 and max(abs(df.get(n-2,0.)),abs(df.get(n+1,0.)))<min(abs(df[n]),abs(df[n-1]))/3: add('MOV-11','FAIL',n,nm,'snaps one way and back within two frames',min(abs(df[n]),abs(df[n-1]))*fps)
            elif v>(HELD if still else fl): add('MOV-11','NEEDS REVIEW',n,nm,'opens or closes fast with the end of the limb held still' if still else 'opens or closes fast',v)
    want={'MOV-10':'no knee or elbow changes its bend side between frames: under 90 degrees a frame, under 45 for a single frame, under 30 with the limb held still (body-relative)','MOV-11':f"knee under {FLEXMAX['leg']:.0f}, elbow under {FLEXMAX['arm']:.0f} degrees a second, no snap back within two frames; a person looks above {HELD:.0f} (limb held still), {FREE:.0f}, or {RUN['flex']:.0f} (run cycle)",'MOV-12':'the plan gives every limb a bend side','MOV-13':'every arm and leg of every figure can be measured in every frame (a limb that cannot be measured is missing evidence, not a pass)'}
    unit={'MOV-10':'degrees in one frame','MOV-11':'degrees a second','MOV-12':'(1 no usable bend side given, 2 limb with no direction)','MOV-13':''}; R=[]
    if not done and len(F)>1 and any(f['J'] for n,f in enumerate(F) if n not in broken): bad[('MOV-13','NEEDS REVIEW','all','no limb','was compared between any two frames')]=[(0,0.)]
    for (rule,verdict,shot,who,what),v in sorted(bad.items()): worst=max(v,key=lambda q:q[1]); R.append(rec(rule,verdict,shot,[v[0][0],v[-1][0]],want[rule],f'{who} {what} in {len(v)} frame(s), '+(f'worst {worst[1]:.0f} {unit[rule]} at frame {worst[0]}' if unit[rule] else f'first at frame {v[0][0]}')))
    for r_ in want:
        if not any(x['rule']==r_ for x in R): R.append(rec(r_,'PASS','all',[0,len(F)-1],want[r_],f'no fault in {done} limb comparisons over {len(F)} frames'))
    return R
def check(B,shots,rig=None,rig_note=''):
    F=B['frames']; fps=B['fps']; H=B.get('h',{}); R=[]; bad={}; T0=shots[0]['t'][0]; c=lambda t:int(math.ceil((t-T0)*fps-1e-6)); G={s['id']:(c(s['t'][0]),c(s['t'][1])) for s in shots}
    sid=lambda n:next((i for i,(a,b) in G.items() if a<=n<b),'all'); add=lambda rule,who,what,n,val:bad.setdefault((rule,sid(n),who,what),[]).append((n,val))
    miss=[n for n,f in enumerate(F) if not whole(f)]; broken=set(miss); LEN={}
    R.append(rec('MOV-00','FAIL' if miss else 'PASS','all',[miss[0],miss[-1]] if miss else [0,len(F)-1],'every figure in every frame has finite joints and a complete, finite rig report',f'{len(miss)} frames have a missing or non-finite joint or rig report; nothing can be measured in them. Bake again.' if miss else f'{len(F)} frames are whole'))
    force={}                                                    # frames in which an authored outside force is acting on each person
    for s in shots:
        for e in s.get('forces',[]):
            for w in e['on']: force.setdefault(w,[]).append((c(e['t'][0]),c(e['t'][1])+1))
    thrown={}; seen={}; CON=rigcontract.usable(rig); CLEN={}; PRES={}
    for n,f in enumerate(F):                                    # every frame a character is in, the broken ones too: what cannot be measured there is missing evidence
        for w in f['J']: PRES.setdefault(w,[]).append(n)
    for n,f in enumerate(F):
        J=f['J']; D=f.get('diag',{})
        if n in broken: continue                                # already failed under MOV-00; nothing in it can be measured
        for w,j in J.items():
            h=H.get(w,1.75); low=min(j[k][1] for k in PARTS if k in j)
            if low<-.001: add('MOV-01',w,'through the floor',n,low)
            d=D.get(w)
            if d:
                if d['over']>.02: add('MOV-03',w,'leg target out of reach',n,d['over'])
                if d['arm']>.03 and not d['moving']: add('MOV-03',w,'hand target out of reach',n,d['arm'])
            up=A(j['spine']); up=up/max(1e-9,np.linalg.norm(up)); a_=A(j['nose']); a_=a_-(a_@up)*up; b_=A(j['chestf']); b_=b_-(b_@up)*up; la,lb=np.linalg.norm(a_),np.linalg.norm(b_)
            if la>1e-6 and lb>1e-6:
                g=math.degrees(math.acos(max(-1.,min(1.,float(a_@b_)/la/lb))))
                if g>80: add('MOV-04',w,'neck',n,g)
            for s_ in 'LR':
                for nm,(p_,q_) in SEG.items(): LEN.setdefault((w,s_+nm),[]).append((n,float(np.linalg.norm(A(j[s_+p_])-A(j[s_+q_])))))
            if w in CON:
                for b_n,(p_,q_) in rigcontract.bones(rig,w).items():
                    if p_ in j and q_ in j and vec(j[p_]) and vec(j[q_]): CLEN.setdefault((w,b_n),[]).append((n,float(np.linalg.norm(A(j[p_])-A(j[q_])))))
            air=min(j['Lankle'][1],j['Rankle'][1])>ANK*h+.03 if 'Lankle' in j else False
            thrown[w]=any(a<=n<b for a,b in force.get(w,[])) or (thrown.get(w,False) and (air or any(a<=n-1<b for a,b in force.get(w,[]))))
            if n and w in F[n-1]['J'] and sid(n)==sid(n-1):
                p=F[n-1]['J'][w]
                for k in FAST:
                    if k in j and k in p:
                        s_=float(np.linalg.norm(A(j[k])-A(p[k])))*fps; lim=LIM.get(k,OTHER)*(1.2 if thrown[w] else 1)
                        if s_>lim: add('MOV-02',w,f'{k} jumps',n,s_)
            seen.setdefault(sid(n),{}).setdefault(w,[]).append(in_view(f,j['head']))
        I=list(J)
        for a in range(len(I)):
            for b in range(a+1,len(I)):
                q=float(np.linalg.norm(A(J[I[a]]['head'])-A(J[I[b]]['head'])))
                if q<.235: add('MOV-05',f'{I[a]} and {I[b]}','heads in the same place',n,q)
                q=float(np.linalg.norm((A(J[I[a]]['hip'])+A(J[I[a]]['neck'])-A(J[I[b]]['hip'])-A(J[I[b]]['neck']))/2))
                if q<.27: add('MOV-05',f'{I[a]} and {I[b]}','bodies in the same place',n,q)
    for (w,seg),v in LEN.items():
        if w in CON: continue                                   # the contract judges this character's limbs (MOV-09)
        med=float(np.median([d for _,d in v]))
        for n,d in v:
            if med>1e-6 and abs(d/med-1)>.03: add('MOV-08',w,f'{seg} changes length',n,d/med)
    unit={'MOV-01':'m','MOV-02':'m/s','MOV-03':'of body height past reach (rig report)','MOV-04':'degrees (measured)','MOV-05':'m apart','MOV-08':'times its usual length'}; want={'MOV-01':'nothing below the ground','MOV-02':'hip 9.5, head 11, hands and feet 17 m/s (1.2 times while thrown by an authored force)','MOV-03':'the rig reports legs within 0.02 and settled arms within 0.03 of body height','MOV-04':'80 degrees or less, measured from the joints','MOV-05':'heads 0.235 m and bodies 0.27 m apart or more','MOV-08':'every limb within 3% of its usual length, measured from the joints'}
    for (rule,shot,who,what),v in sorted(bad.items()):
        worst=max(v,key=lambda q:abs(q[1]-1)) if rule=='MOV-08' else (min if rule in('MOV-01','MOV-05') else max)(v,key=lambda q:q[1]); R.append(rec(rule,'FAIL',shot,[v[0][0],v[-1][0]],want[rule],f'{who}: {what} in {len(v)} frame(s), worst {worst[1]:.2f} {unit[rule]} at frame {worst[0]}'))
    for r_ in('MOV-01','MOV-02','MOV-03','MOV-04','MOV-05','MOV-08'):
        if not any(x['rule']==r_ for x in R): R.append(rec(r_,'PASS','all',[0,len(F)-1],want[r_],f'no fault in {len(F)} frames'))
    R+=limb_motion(F,fps,sid,broken); R+=rigcontract.compare(CLEN,rig,PRES,sid,rec,len(F),unit=B.get('unit'),why_none=rig_note)
    for i,v in seen.items(): R.append(rec('MOV-06','PASS',i,list(G.get(i,(0,0))),'reported','in the picture: '+(', '.join(f'{w} {sum(x)}/{len(x)}' for w,x in v.items() if any(x)) or 'nobody')))
    return R
if __name__=='__main__':
    import planfile; AR=planfile.args(2,'gates/movement.py BAKE.json PLAN.py [RIG.json]'); B=json.loads(Path(AR[0]).read_text()); P_=planfile.load(AR[1]); R=check(B,P_.SHOTS,rig=json.loads(Path(AR[2]).read_text()) if len(AR)>2 else None)
    for r in R:
        if r['verdict']!='PASS' or r['rule']!='MOV-06': print(r['verdict'],r['rule'],r['shot'],'|',r['observed'])
    bad=[r for r in R if r['verdict']=='FAIL']; print('MOVEMENT GATE:','FAIL, %d findings'%len(bad) if bad else 'PASS'); sys.exit(bool(bad))
