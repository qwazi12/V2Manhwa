"""SPATIAL BLOCKING GATE. blocking.py PLAN.py BAKE.json OUT_DIR [SHOT_ID|all] -> OUT_DIR/ID.{mp4,png,json}
One world state per timestamp, shown from five views at once (top, side, front, three-quarter, the shot's camera) with ground grid, paths, facing arrows,
contact markers and a speed graph. Checks (records {rule,verdict,shot,frames,expected,observed}):
BLK-01 braking distance against d=v^2/(2a)   BLK-02 no instant stop or start   BLK-03 no body passes through another
BLK-04 no position jump   BLK-05 planted feet do not slide   BLK-06 balance: hips stay over the support unless moving, falling or held
BLK-08 no arm or leg passes through another person's trunk or head (BLK-03 looks at the two trunks only)
FRC-04 a body off the ground falls like one. Outside forces and skids must be authored in the plan (see check): a word exempts nothing."""
import sys,json,math,subprocess,cv2,numpy as np; from pathlib import Path
HERE=Path(__file__).parent; sys.path.insert(0,str(HERE)); sys.path.insert(0,str(HERE.parent/'grey3d')); from interaction_check import rec,V,events
BONES=[('hip','neck'),('neck','head'),('Lsh','Rsh'),('Lhip','Rhip')]+[(s+a,s+b) for s in'LR' for a,b in(('sh','elbow'),('elbow','hand'),('hip','knee'),('knee','ankle'))]
AMAX=7.0   # m/s^2: about the most a shoe on stone can brake a runner (friction about 0.7)
def segd(a,b,c,d,n=9): return min(float(np.linalg.norm((a+(b-a)*u)-(c+(d-c)*v))) for u in np.linspace(0,1,n) for v in np.linspace(0,1,n))
RULES='blk-6'
LIMBS=[(s+a,s+b,end) for s in'LR' for a,b,end in(('sh','elbow',1.),('elbow','hand',.7),('hip','knee',1.),('knee','ankle',.7))]      # the last 30% of a forearm or shin is left out: a hand or a foot may lie on a body
THRU=dict(trunk=(.06,.10),head=(.07,.11))      # metres from the middle line of a limb to the middle line of another's trunk (hip to neck), or to the middle of their head: nearer than the first is inside any body (FAIL); nearer than the second is inside a body of ordinary build and is left for a person
_U=np.linspace(0,1,21)
def _near(p1,q1,p2,q2):
    X=p1[None]+(q1-p1)[None]*_U[:,None]; Y=p2[None]+(q2-p2)[None]*_U[:,None]; return float(np.sqrt(((X[:,None,:]-Y[None,:,:])**2).sum(-1)).min())
def through(frames,ns,a,b):
    """closest any limb of a comes to the trunk and to the head of b over the frames ns: {'trunk':(metres,frame,limb),'head':(...)} or {} if never together"""
    out={}
    for n in ns:
        J=frames[n]['J']
        if a not in J or b not in J or float(np.linalg.norm(V(frames[n],a,'hip')-V(frames[n],b,'hip')))>1.8: continue
        hip,neck,head=V(frames[n],b,'hip'),V(frames[n],b,'neck'),V(frames[n],b,'head')
        for p,q,end in LIMBS:
            if p not in J[a] or q not in J[a]: continue
            P=V(frames[n],a,p); Q=P+(V(frames[n],a,q)-P)*end
            for kind,d in(('trunk',_near(P,Q,hip,neck)),('head',_near(P,Q,head,head))):
                if kind not in out or d<out[kind][0]: out[kind]=(d,n,p+' to '+q)
    return out
def through_all(frames,ns,a,b):
    """every limb of a against the trunk and the head of b over the frames ns, each on its own: {(limb,kind):dict(d=closest metres, n=frame of closest, near=[frames nearer than the review limit], fail=[frames nearer than the fail limit])}. Nothing hides behind a worse limb."""
    out={}
    for n in ns:
        J=frames[n]['J']
        if a not in J or b not in J or float(np.linalg.norm(V(frames[n],a,'hip')-V(frames[n],b,'hip')))>1.8: continue
        hip,neck,head=V(frames[n],b,'hip'),V(frames[n],b,'neck'),V(frames[n],b,'head')
        for p,q,end in LIMBS:
            if p not in J[a] or q not in J[a]: continue
            P=V(frames[n],a,p); Q=P+(V(frames[n],a,q)-P)*end
            for kind,d in(('trunk',_near(P,Q,hip,neck)),('head',_near(P,Q,head,head))):
                o=out.setdefault((p+' to '+q,kind),dict(d=d,n=n,near=[],fail=[]))
                if d<o['d']: o['d'],o['n']=d,n
                if d<THRU[kind][1]: o['near'].append(n)
                if d<THRU[kind][0]: o['fail'].append(n)
    return out
def _hz(v): return np.array([v[0],v[-1]],float)
def _ang(a,b):
    na,nb=np.linalg.norm(a),np.linalg.norm(b)
    return 0.0 if na<1e-6 or nb<1e-6 else float(np.degrees(np.arccos(np.clip(a@b/(na*nb),-1,1))))
def _stretch(ix):
    """unbroken runs of consecutive numbers"""
    R=[]
    for i in ix:
        if R and i==R[-1][-1]+1: R[-1].append(i)
        else: R.append([i])
    return R
def _runs(ix):
    R=[]
    for i in ix:
        if R and i-R[-1][-1]<=2: R[-1].append(i)
        else: R.append([i])
    return R
def paths(B,shots,fps=24):
    """BLK-07, the whole film, exact (the rig's own path report, not frame samples). At every key of every ground path:
    - the change of velocity uses no more acceleration than the key was allowed (AMAX unless the plan gives that key its own number).
      Keys too close together have their blends shortened by the rig and so ask for more than was allowed: FAIL, force or no force.
      That excess was never planned. The frame rule BLK-02 only sees four times AMAX.
    - a key the plan allows more than AMAX is a planned excess. It must lie, blend and all, inside a force the plan authors on that
      body, push the way the force pushes (within 60 degrees), and ask for no more than AMAX plus the force: then NEEDS REVIEW, one
      finding per body. Otherwise FAIL.
    - a key where the velocity changes at once by more than one frame's limit must lie inside an authored force: then NEEDS REVIEW,
      otherwise FAIL. The first key of a path is not judged (the body is already moving when it is first there).
    No path report in the data: NEEDS REVIEW (nothing was checked)."""
    P=B.get('paths'); R=[]; DV=AMAX/fps*4
    if P is None: return [rec('BLK-07',False,'all',[0,0],'the movement data carries the rig\'s path report','none: the acceleration at path keys was not checked',review=True)]
    T0=B['frames'][0]['t'] if B.get('frames') else 0.; fr=lambda t:max(0,int(round((t-T0)*fps))); sh=lambda t:next((s for s in shots if s['t'][0]<=t<s['t'][1]),None); FE=[e for s in shots for e in s.get('forces',[])]
    for w,K in P.items():
        bad=[]; rev=[]; worst=0.
        for k in K:
            if k['first']: continue
            at=f"at {k['t']:.2f} s"; ins=[e for e in FE if w in e['on'] and e['t'][0]-.5/fps<=k['t']-k['half'] and k['t']+k['half']<=e['t'][1]+.5/fps]
            if k['sharp']:
                if k['dv']>DV: (rev if ins else bad).append((k['t'],f"velocity changes at once by {k['dv']:.1f} m/s {at}"+(f", inside '{ins[0]['name']}'" if ins else ', inside no authored force on this body')))
                continue
            a=k['accel'] or 0.; worst=max(worst,a)
            if a>k['allowed']*1.02+.01: bad.append((k['t'],f"{a:.1f} m/s^2 {at} where {k['allowed']:.1f} is allowed: keys too close together, the blend was shortened"))
            elif k['allowed']>AMAX*1.02 and k['dv']>.05:
                if not ins: bad.append((k['t'],f"the key {at} is allowed {k['allowed']:.1f} m/s^2 (more than {AMAX}) and its blend is not inside any authored force on this body"))
                else:
                    e=ins[0]; ang=_ang(np.array(k['dir'],float),_hz(e['dir'])); cap=AMAX+e['accel'] if 'accel' in e else None
                    if ang>60: bad.append((k['t'],f"the key {at} is allowed {k['allowed']:.1f} m/s^2 but pushes {ang:.0f} degrees away from '{e['name']}'"))
                    elif cap is not None and a>cap*1.02: bad.append((k['t'],f"{a:.1f} m/s^2 {at}, more than a shoe and '{e['name']}' together can give ({cap:.1f})"))
                    else: rev.append((k['t'],f"{a:.1f} m/s^2 {at}, planned, inside and along '{e['name']}'"))
        X=bad or rev; s=sh(X[0][0]) if X else None
        R.append(dict(rule='BLK-07',verdict='FAIL' if bad else 'NEEDS REVIEW' if rev else 'PASS',shot=s['id'] if s else 'all',frames=[fr(X[0][0]),fr(X[-1][0])] if X else [0,max(0,len(B.get('frames',[]))-1)],expected=f'at every key of a ground path the body gains or loses speed at no more than the key allows ({AMAX} m/s^2, or more only inside a force the plan authors), measured exactly at the key, not at frame samples',observed=f"{w}: "+('; '.join(x for _,x in X[:3])+(f' (+{len(X)-3} more)' if len(X)>3 else '') if X else f'largest {worst:.2f} m/s^2 over {len(K)} keys')))
    return R
def check(frames,shot,fps=24,held=()):
    """The plan authors every outside force and every allowed skid; a word in the plan exempts nothing.
    forces=[dict(name, on=[who], t=(t0,t1), dir=(x,y,z), accel=m/s^2)]     a steady push or pull
    forces=[dict(name, on=[who], t=(t0,t1), dir=(x,y,z), impulse=m/s)]     a blow: total speed change inside the window
    slip=[dict(who, foot='L'|'R'|'both', t=(t0,t1), max=metres, reason)]   a planted foot that is meant to skid
    carried=[who]                                                          already moving fast from a force in the shot before
    Over-limit motion with no authored event is a FAIL. With an event it must point the way the force points and stay inside its size;
    then it is NEEDS REVIEW, one finding per body, to be looked at in grey at speed. Against the force, or bigger than it, is a FAIL.
    WHO IS JUDGED: everyone in the movement data in any frame of the shot, over every unbroken stretch of frames they are in.
    Someone who enters or leaves part-way is judged like anyone else for the frames they are there (blk-3; before, only people
    there for the whole shot were looked at, so an entrance was never checked)."""
    ns=[n for n,F in enumerate(frames) if shot['t'][0]<=F['t']<shot['t'][1]]; i=shot['id']; R=[]; NS=ns; who=list(dict.fromkeys(w for n in NS for w in frames[n]['J'])); SP={w:[0.]*max(0,len(NS)-1) for w in who}
    T=[frames[n]['t'] for n in ns]; DV=AMAX/fps*4; FE=shot.get('forces',[]); SL=shot.get('slip',[])
    ev=lambda w,t:[e for e in FE if w in e['on'] and e['t'][0]-.5/fps<=t<=e['t'][1]+.5/fps]
    for w,ns in [(w,[NS[k] for k in range(r[0],r[-1]+1)]) for w in who for r in _stretch([k for k,n in enumerate(NS) if w in frames[n]['J']])]:
        T=[frames[n]['t'] for n in ns]; P=[V(frames[n],w,'hip') for n in ns]; vel=[_hz(b-a)*fps for a,b in zip(P,P[1:])]; sp=[float(np.linalg.norm(v)) for v in vel]; k0=NS.index(ns[0]); SP[w][k0:k0+len(sp)]=sp
        if not sp: continue
        mine=[e for e in FE if w in e['on']]; pushed=bool(mine) or w in shot.get('carried',[])
        # BLK-01 braking distance
        pk=int(np.argmax(sp)); v=sp[pk]; end=next((k for k in range(pk,len(sp)) if sp[k]<.35),None)
        if v>1.5 and end is not None:
            d=sum(sp[pk:end])/fps; need=v*v/(2*AMAX); obs=f'{w} stops in {d:.2f} m over {end-pk} frames, {sum(1 for k in range(pk,end) if min(V(frames[ns[k]],w,"Lankle")[1],V(frames[ns[k]],w,"Rankle")[1])<.12)} of them with a foot down'
            opp=[e for k in range(pk,end) for e in ev(w,T[k]) if _hz(e['dir'])@vel[pk]<0]
            if d>=need or not opp: R.append(rec('BLK-01',d>=need,i,[ns[pk],ns[end]],f'stopping from {v:.1f} m/s needs {need:.2f} m or more (d=v^2/2a, a={AMAX})',obs))
            else:
                e=opp[0]; need2=(max(0,v-e['impulse'])**2/(2*AMAX)) if 'impulse' in e else v*v/(2*(AMAX+e['accel']))
                R.append(rec('BLK-01',d>=need2,i,[ns[pk],ns[end]],f"stopping from {v:.1f} m/s against '{e['name']}' needs {need2:.2f} m or more",obs+f"; authored force '{e['name']}' opposes the motion",review=d>=need2) if d<need2 else dict(rule='BLK-01',verdict='NEEDS REVIEW',shot=i,frames=[ns[pk],ns[end]],expected=f"stopping from {v:.1f} m/s against '{e['name']}' needs {need2:.2f} m or more (unaided: {need:.2f} m)",observed=obs+f"; shorter than an unaided stop, inside the authored force '{e['name']}'"))
        # BLK-02 speed change per frame
        dv=[abs(b-a) for a,b in zip(sp,sp[1:])]; over=[k for k,x in enumerate(dv) if x>DV]; bad=[]; used={}
        for k in over:
            E=ev(w,T[k+1]); dvec=vel[k+1]-vel[k]
            if not E: bad.append(f'frame {ns[k+1]}: {dv[k]:.1f} m/s in one frame with no authored force on {w}'); continue
            e=E[0]; ang=_ang(dvec,_hz(e['dir'])); used.setdefault(e['name'],[0.0,e])[0]+=float(np.linalg.norm(dvec))
            if ang>60: bad.append(f"frame {ns[k+1]}: the change points {ang:.0f} degrees away from '{e['name']}'")
            elif 'accel' in e and np.linalg.norm(dvec)>DV+e['accel']/fps: bad.append(f"frame {ns[k+1]}: {np.linalg.norm(dvec):.1f} m/s in one frame, more than '{e['name']}' ({e['accel']} m/s^2) can give")
        for nme,(tot,e) in used.items():
            if 'impulse' in e and tot>e['impulse']*1.2+DV: bad.append(f"'{nme}' is authored as {e['impulse']} m/s but the body gains {tot:.1f} m/s")
        k=int(np.argmax(dv)) if dv else 0
        if dv: R.append(dict(rule='BLK-02',verdict='PASS' if not over else 'FAIL' if bad else 'NEEDS REVIEW',shot=i,frames=[ns[over[0]],ns[over[-1]+1]] if over else [ns[k],ns[k+1]],expected=f'speed changes by at most {DV:.1f} m/s per frame unless an authored force acts on the body, in its direction and within its size',
            observed=f'{w}: largest change {dv[k]:.1f} m/s in one frame'+('' if not over else '; '+'; '.join(bad[:3]) if bad else f"; {len(over)} frame(s) over the limit, all inside and along {', '.join(repr(x) for x in used)} (total {sum(t for t,_ in used.values()):.1f} m/s)")))
        # BLK-04 position jump
        st=[float(np.linalg.norm(b-a)) for a,b in zip(P,P[1:])]; jm=max(st); fast=[k for k,x in enumerate(st) if x>=.3]
        if not fast: R.append(rec('BLK-04',True,i,[ns[0],ns[-1]],'nobody moves more than 0.30 m in one frame',f'{w}: {jm:.2f} m'))
        else:
            gap=[k for k in fast if k>0 and abs(st[k]-st[k-1])>(DV+max([e.get('accel',0)/fps if 'accel' in e else e.get('impulse',0) for e in ev(w,T[k])]+[0]))/fps+.02]
            ok=pushed and not gap
            R.append(dict(rule='BLK-04',verdict='NEEDS REVIEW' if ok else 'FAIL',shot=i,frames=[ns[fast[0]],ns[fast[-1]+1]],expected='nobody moves more than 0.30 m in one frame unless an authored force has thrown them, and then the speed builds without a jump',
                observed=f'{w}: {jm:.2f} m in one frame ({jm*fps:.1f} m/s)'+(f", {len(fast)} fast frame(s), speed continuous, under {', '.join(repr(e['name']) for e in mine) or 'a force carried from the shot before'}" if ok else '; no authored force on this body' if not pushed else f'; the speed itself jumps at frame {ns[gap[0]+1]}')))
        # BLK-05 planted feet
        worst=0; badf=[]; okf=[]; fr=[]
        for s in'LR':
            A=[V(frames[n],w,s+'ankle') for n in ns]; tot={}
            for q in range(1,len(A)-2):
                if not (all(A[z][1]<.075 for z in(q-1,q,q+1,q+2)) and V(frames[ns[q]],w,'hip')[1]>.6): continue
                dvec=_hz(A[q+1]-A[q]); x=float(np.linalg.norm(dvec)); worst=max(worst,x)
                if x<.03: continue
                fr.append(ns[q]); D=[e for e in SL if e['who']==w and e.get('foot','both') in(s,'both') and e['t'][0]-.5/fps<=T[q]<=e['t'][1]+.5/fps]
                if not D: badf.append(f'{s} foot slides {x:.3f} m at frame {ns[q]} with no authored skid'); continue
                e=D[0]; ref=vel[q] if sp[q]>.3 else next((_hz(f['dir']) for f in ev(w,T[q])),None); key=(s,e['t'][0]); tot[key]=tot.get(key,0)+x
                if ref is None: badf.append(f'{s} foot slides at frame {ns[q]} while the body is not moving and no force acts')
                elif _ang(dvec,ref)>60: badf.append(f'{s} foot slides {_ang(dvec,ref):.0f} degrees away from the way the body is going at frame {ns[q]}')
                elif x>sp[q]/fps*1.25+.01 and not ev(w,T[q]): badf.append(f'{s} foot slides {x:.3f} m at frame {ns[q]}, faster than the body moves ({sp[q]/fps:.3f} m)')
                elif tot[key]>e.get('max',.5): badf.append(f"{s} foot skids {tot[key]:.2f} m, more than the {e.get('max',.5)} m authored")
                else: okf.append(f"{s} foot {x:.3f} m at frame {ns[q]} ({e.get('reason','')})")
        R.append(dict(rule='BLK-05',verdict='FAIL' if badf else 'NEEDS REVIEW' if okf else 'PASS',shot=i,frames=[min(fr),max(fr)+1] if fr else [ns[0],ns[-1]],expected='a planted foot moves less than 0.03 m per frame unless the plan authors a skid for that foot, and then it slides the way the body is going, no faster, no further than authored',
            observed=f'{w}: {worst:.3f} m'+('; '+'; '.join(badf[:3])+(f' (+{len(badf)-3} more)' if len(badf)>3 else '') if badf else f'; authored skid, {len(okf)} frame(s): '+'; '.join(okf[:2]) if okf else '')))
        # FRC-04 off the ground means falling
        hov=shot.get('hover',{}).get(w)
        if w not in held:
            air=[k for k,n in enumerate(ns) if min(V(frames[n],w,'Lankle')[1],V(frames[n],w,'Rankle')[1])>.15 and min(V(frames[n],w,x)[1] for x in('Lhand','Rhand','hip'))>.15]
            for run in [r for r in _runs(air) if len(r)>=6]:
                y=[P[k][1] for k in run]; acc=float(np.mean(np.diff(y,2)))*fps*fps
                import re; cited=bool(hov and re.search(r'\d{3}_\d{3}',hov))
                R.append(rec('FRC-04',acc<=-5.0 or cited,i,[ns[run[0]],ns[run[-1]]],'a body with nothing touching the ground falls at about 9.8 m/s^2 (accepted: 5 or more), unless the source shows it hanging in the air and the plan cites the panel',f'{w}: off the ground for {len(run)} frames, vertical acceleration {acc:+.1f} m/s^2'+(f'; authored as hovering: {hov}' if cited else '; hover is claimed with no source panel' if hov else '')))
        off=[(n,float(np.linalg.norm((V(frames[n],w,'hip')-(V(frames[n],w,'Lankle')+V(frames[n],w,'Rankle'))/2)[[0,2]]))) for k,n in enumerate(ns[:-1]) if sp[k]<.5]; bad=[n for n,o in off if o>.42 and w not in held and V(frames[n],w,'hip')[1]>.6]
        R.append(rec('BLK-06',not bad,i,[bad[0],bad[-1]] if bad else [ns[0],ns[-1]],'standing still, the hips are within 0.42 m of the feet unless the body is held or falling','%s: %s'%(w,'off balance in %d frames'%len(bad) if bad else 'supported'),review=True))
    ns=NS
    for x in range(len(who)):
        for y in range(x+1,len(who)):
            a,b=who[x],who[y]; d=[(segd(V(frames[n],a,'hip'),V(frames[n],a,'neck'),V(frames[n],b,'hip'),V(frames[n],b,'neck')),n) for n in ns if a in frames[n]['J'] and b in frames[n]['J']]
            if not d: continue
            m,n=min(d)
            pair={a,b} in [{p,q} for (p,_),(q,_) in zip(shot.get('meet',[])[::2],shot.get('meet',[])[1::2])]; lim=.16 if pair else .2
            R.append(rec('BLK-03',m>=lim,i,[n,n],f'torsos stay {lim:.2f} m or more apart (two bodies cannot share space; a planned hold may press them together to 0.16)',f'{a} and {b}: {m:.2f} m apart at closest'))
            for p_,q_ in((a,b),(b,a)):
                TA=through_all(frames,ns,p_,q_)
                for kind,(lo_,hi_) in THRU.items():
                    E_=f"no arm or leg passes through another person: its middle line stays {hi_:.2f} m or more from the middle of their {kind} (under {lo_:.2f} m it is inside any body; the hand and foot ends are not counted)"
                    hit=sorted(((l,o) for (l,k),o in TA.items() if k==kind and o['near']),key=lambda x:x[1]['d'])      # every limb that comes too near is its own finding: pair, limb, frames, clearance
                    for limb,o in hit:
                        bad=o['fail'] or o['near']; R.append(rec('BLK-08',False,i,[bad[0],bad[-1]],E_,f"{p_}: {limb}, frames {bad[0]} to {bad[-1]} ({len(bad)} frame{'s' if len(bad)>1 else ''} {'under %.2f'%lo_ if o['fail'] else 'under %.2f'%hi_} m), comes within {o['d']:.3f} m (frame {o['n']}) of the middle of {q_}'s {kind}",review=not o['fail']))
                    if not hit:
                        c=[(o['d'],o['n'],l) for (l,k),o in TA.items() if k==kind]
                        if c: d_,n_,limb=min(c); R.append(rec('BLK-08',True,i,[n_,n_],E_,f"{p_}: {limb} comes within {d_:.3f} m of the middle of {q_}'s {kind}"))
    return R,SP,ns,who
PAL=[(60,60,60),(200,90,40),(40,120,220),(60,150,60),(150,60,150),(160,150,0),(40,80,130),(170,90,230),(0,140,140),(230,170,60)]   # one colour per actor of the whole film (blue, green, red order), the same in every shot; red is kept for facing arrows and touches
GROUP,MOVED=6.0,.5      # the action group is the actors the plan names for the shot (focus, extra, meet) and anyone who comes within GROUP metres of one of them AND whose pelvis travels more than MOVED metres in the shot. Someone lying still nearby is in the overview and the camera view, not in the crop
def group(frames,shot,ns,who):
    """the actors the action crop is fitted to. Everyone else is still drawn, in the overview and the camera view."""
    hip=lambda n,w:V(frames[n],w,'hip')*[1,0,1]; here=[w for w in who if any(w in frames[n]['J'] for n in ns)]
    named=[w for w in dict.fromkeys([shot.get('focus')]+list(shot.get('extra',[]))+[p for p,_ in shot.get('meet',[])]) if w in here]
    if not named and here:
        n0=ns[0]; at=[w for w in here if w in frames[n0]['J']] or here; md=np.median([hip(next(n for n in ns if w in frames[n]['J']),w) for w in at],axis=0); named=[min(at,key=lambda w:float(np.linalg.norm(hip(next(n for n in ns if w in frames[n]['J']),w)-md)))]
    near=lambda w:any(w in frames[n]['J'] and a_ in frames[n]['J'] and float(np.linalg.norm(hip(n,w)-hip(n,a_)))<=GROUP for n in ns for a_ in named)
    def moved(w): P=[V(frames[n],w,'hip') for n in ns if w in frames[n]['J']]; return sum(float(np.linalg.norm(b-a)) for a,b in zip(P,P[1:]))>MOVED
    return [w for w in here if w in named or (near(w) and moved(w))]
def sheet_cells(n,most=12):
    """Which frames of an n-frame shot go on its contact sheet (positions 0..n-1): spread over the shot, the first and the LAST always among them."""
    return sorted({int(round(x)) for x in np.linspace(0,n-1,min(most,n))}) if n>0 else []
def colours(cast):
    """One colour per actor of the whole film; no two share one while the film has no more actors than PAL has colours."""
    cast=sorted(cast); return {w:PAL[i%len(PAL)] for i,w in enumerate(cast)}
def views(frames,shot,SP,ns,who,out):
    """The diagnostic clip and contact sheet of one shot. EVERY actor in the shot is drawn: in the overview (top view of the whole shot, whole
    paths) and in the camera view. The top, side, front and three-quarter views are cropped to the action group so that an actor far away does
    not shrink the action to nothing. The contact sheet always holds the first and the LAST frame of the shot."""
    from cam import project
    colr=colours({w for f in frames for w in f['J']}).get; who=[w for w in who if any(w in frames[n]['J'] for n in ns)]; grp=group(frames,shot,ns,who) or who; W_,H_=480,360
    def box(ws):
        P=np.array([V(frames[n],w,j) for n in ns for w in ws if w in frames[n]['J'] for j in('hip','head','Lankle','Rankle','Lhand','Rhand')]); lo,hi=P.min(0)-.6,P.max(0)+.6; lo[1]=0; hi[1]=max(hi[1],2.1); return lo,hi,(lo+hi)/2
    lo,hi,c=box(grp); LO,HI,CC=box(who)
    def fit(a,b,lo=lo,hi=hi,c=c):
        s=min((W_-30)/(hi[a]-lo[a]),(H_-50)/(hi[b]-lo[b]))
        return lambda p:(int(W_/2+(p[a]-c[a])*s),int(H_/2+22-(p[b]-c[b])*s))
    q=np.array([[.8,0,.6],[0,1,0],[-.6,0,.8]]); cn=np.array([[x_,y_,z_] for x_ in(lo[0],hi[0]) for y_ in(lo[1],hi[1]) for z_ in(lo[2],hi[2])])-c; si=min((W_-30)/(2*np.abs(cn@q[0]).max()),(H_-60)/(2*(np.abs(cn[:,1])+.314*np.abs(cn@q[2])).max()))      # the three-quarter view is scaled to hold the whole action box, as the other three are
    iso=lambda p:(int(W_/2+((p-c)@q[0])*si),int(H_/2+22-(p[1]-c[1])*si-((p-c)@q[2])*si*.314))
    VW=[(f'OVERVIEW from above: all {len(who)} in the shot',fit(0,2,LO,HI,CC),who,(LO,HI)),('ACTION, TOP (x right, z away)',fit(0,2),grp,(lo,hi)),('ACTION, SIDE (from the front, x right)',fit(0,1),grp,(lo,hi)),('ACTION, FRONT (down the x axis)',fit(2,1),grp,(lo,hi)),('ACTION, THREE-QUARTER',iso,grp,None),('CAMERA: everyone it sees',None,who,None)]
    C=shot.get('meet',[]); ev=events(frames,[shot]); touch=next((r['frames'][1] for r in ev if r['rule']=='INT-01'),None); cells={}; mx=max([max(SP[w]) for w in grp if SP.get(w)] or [1]) or 1
    pick=sheet_cells(len(ns))      # twelve cells spread over the shot, the first and the last frame always among them
    vw=cv2.VideoWriter(str(out)+'.tmp.mp4',cv2.VideoWriter_fourcc(*'mp4v'),24,(W_*4,H_*2))
    for k,n in enumerate(ns):
        F=frames[n]; T=[]
        for vi,(name,f,ws,bx) in enumerate(VW):
            m=np.full((H_,W_,3),245,np.uint8); over=vi==0
            if f is None: f=lambda p,F=F:tuple(int(v*W_/1280)+(0,45)[q] for q,v in enumerate(project(np.array(F['eye'],float),np.array(F['look'],float),F['fov'],F['roll'],np.array(p,float))[0]))
            elif bx is not None:
                l_,h_=bx; st=.5 if max(h_[0]-l_[0],h_[2]-l_[2])<14 else 5.
                for g in np.arange(math.floor(l_[0]/st)*st,h_[0]+st,st):
                    try: cv2.line(m,f(np.array([g,0,l_[2]])),f(np.array([g,0,h_[2]])),(222,222,222),1)
                    except Exception: pass
                for g in np.arange(math.floor(l_[2]/st)*st,h_[2]+st,st): cv2.line(m,f(np.array([l_[0],0,g])),f(np.array([h_[0],0,g])),(222,222,222),1)
                if over: cv2.rectangle(m,f(np.array([lo[0],0,lo[2]])),f(np.array([hi[0],0,hi[2]])),(150,150,150),1); cv2.putText(m,f'grid {st:g} m; box = the action crop',(8,H_-8),0,.4,(90,90,90),1,16)
            for w in ws:
                if w not in F['J']: continue
                sv=float(F.get('diag',{}).get(w,{}).get('seen',1.)); col=tuple(int(245+(c_-245)*sv) for c_ in colr(w))      # a figure that is forming out of haze is drawn as faint as the rig says it is
                if sv<.02: continue
                try:
                    if over: cv2.polylines(m,[np.int32([f(V(frames[x],w,'hip')*[1,0,1]) for x in ns if w in frames[x]['J']])],False,tuple(int(v*.3+170) for v in col),1,16)      # the whole path of the shot, faint
                    cv2.polylines(m,[np.int32([f(V(frames[x],w,'hip')*[1,0,1]) for x in ns[:k+1] if w in frames[x]['J']])],False,tuple(int(v*.5+120) for v in col) if not over else col,1 if not over else 2,16)
                    for a,b in BONES: cv2.line(m,f(V(F,w,a)),f(V(F,w,b)),col,1 if over else 3,16)
                    cv2.circle(m,f(V(F,w,'head')),3 if over else 7,col,-1,16); cv2.arrowedLine(m,f(V(F,w,'hip')*[1,0,1]),f(V(F,w,'hip')*[1,0,1]+np.array(F['J'][w]['face'])*[1,0,1]*(.9 if over else .45)),(0,0,220),1 if over else 2,16,tipLength=.3)
                    if over: x_,y_=f(V(F,w,'hip')*[1,0,1]); cv2.putText(m,w,(x_+6,y_-6),0,.38,col,1,16)
                except Exception: pass
            if touch is not None and n>=touch and not over:
                for (a,h),(b,j) in zip(C[::2],C[1::2]):
                    try: cv2.circle(m,f(V(F,a,h)),9,(0,0,255),2,16)
                    except Exception: pass
            cv2.putText(m,name,(8,18),0,.5,(0,0,0),1,16); T.append(m)
        g=np.full((H_,W_,3),255,np.uint8); cv2.putText(g,f"SPEED m/s (action group)  shot {shot['id']}  t={F['t']:.2f}s  frame {n}",(8,18),0,.45,(0,0,0),1,16)
        for w in grp:
            if not SP.get(w): continue
            pts=np.int32([(30+x*(W_-50)/max(1,len(SP[w])-1),H_-30-v/mx*(H_-80)) for x,v in enumerate(SP[w])]); cv2.polylines(g,[pts],False,colr(w),2,16)
        x=int(30+k*(W_-50)/max(1,len(ns)-2)); cv2.line(g,(x,30),(x,H_-25),(0,0,255),1)
        if touch is not None: xt=int(30+(touch-ns[0])*(W_-50)/max(1,len(ns)-2)); cv2.line(g,(xt,30),(xt,H_-25),(0,160,0),1); cv2.putText(g,'touch',(xt+3,H_-32),0,.4,(0,160,0),1,16)
        cv2.putText(g,f'{mx:.1f}',(2,52),0,.4,(0,0,0),1); cv2.putText(g,'0',(12,H_-28),0,.4,(0,0,0),1)
        lg=np.full((H_,W_,3),255,np.uint8); cv2.putText(lg,f"WHO IS IN SHOT {shot['id']} ({len(who)}), frame {n} of {ns[0]} to {ns[-1]}",(8,18),0,.45,(0,0,0),1,16); cv2.putText(lg,str(shot.get('beat',''))[:62],(8,38),0,.4,(90,90,90),1,16)
        for i_,w in enumerate(who):
            y_=64+24*i_; cv2.rectangle(lg,(10,y_-11),(34,y_+3),colr(w),-1); note=('action crop' if w in grp else 'overview and camera only')+('' if w in F['J'] else ', not in this frame')+(f", forming {float(F['diag'][w]['seen']):.2f}" if w in F['J'] and float(F.get('diag',{}).get(w,{}).get('seen',1.))<1 else ''); cv2.putText(lg,f'{w}: {note}',(42,y_),0,.45,(0,0,0),1,16)
        fr=np.vstack([np.hstack(T[:4]),np.hstack(T[4:]+[g,lg])]); vw.write(fr)
        if k in pick:
            cl=cv2.resize(fr,(960,360),interpolation=cv2.INTER_AREA); cv2.rectangle(cl,(0,340),(330,360),(255,255,255),-1); cv2.putText(cl,f"shot {shot['id']} frame {n}"+('  LAST FRAME OF THE SHOT' if k==len(ns)-1 else '  first frame' if k==0 else ''),(6,355),0,.5,(0,0,200) if k==len(ns)-1 else (0,0,0),1,16); cells[k]=cl
    vw.release(); subprocess.run(['ffmpeg','-v','error','-y','-i',str(out)+'.tmp.mp4','-pix_fmt','yuv420p',str(out)+'.mp4']); Path(str(out)+'.tmp.mp4').unlink()
    cells=[cells[k] for k in pick]
    while len(cells)%3: cells.append(np.full_like(cells[0],255))
    cv2.imwrite(str(out)+'.png',np.vstack([np.hstack(cells[r:r+3]) for r in range(0,len(cells),3)]))
    return dict(shot=shot['id'],everyone=who,action=grp,sheet_frames=[ns[k] for k in pick],last=ns[-1])
if __name__=='__main__':
    import planfile; A=planfile.args(3,'gates/blocking.py PLAN.py BAKE.json OUT_DIR [SHOT_ID|all]'); SHOTS=planfile.load(A[0]).SHOTS; sys.argv=[sys.argv[0]]+A[3:]
    B=json.load(open(A[1]))['frames']; out=Path(A[2]); out.mkdir(parents=True,exist_ok=True); bad=0
    for s in SHOTS:
        if len(sys.argv)>1 and sys.argv[1] not in('all',s['id']): continue
        held=[b for (a,h),(b,j) in zip(s.get('meet',[])[::2],s.get('meet',[])[1::2])]+s.get('falling',[]); R,SP,ns,who=check(B,s,held=held); R+=events(B,[s])
        if len(sys.argv)>1 and sys.argv[1]==s['id']: views(B,s,SP,ns,who,out/s['id'])
        (out/f"{s['id']}.json").write_text(json.dumps(R,indent=1)); f=[r for r in R if r['verdict']!='PASS']; bad+=any(r['verdict']=='FAIL' for r in R)
        print(s['id'],'FAIL' if any(r['verdict']=='FAIL' for r in R) else 'NEEDS REVIEW' if f else 'PASS'); [print('  ',r['rule'],r['verdict'],r['frames'],r['observed'],'| expected:',r['expected']) for r in f]
    sys.exit(1 if bad else 0)
