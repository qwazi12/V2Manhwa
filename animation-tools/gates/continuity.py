"""CONTINUITY GATE: what must stay true across cuts and through shots, measured on the baked movement data (not the plan).
Records {rule, verdict, shot, frames, expected, observed}.
PRES-01 required people   everyone the shot names (focus, extra, on, meet, contact) is in the data for the whole shot; nobody appears or
                          vanishes inside a shot unless the plan says so: enter=['name'], exit=['name']. Being out of the camera's view is fine.
CUT-01 position           across a cut everyone is where their own movement would put them (step across the cut no larger than the steps
                          beside it allow). A cut to another place or time is declared: jump='reason'.
CUT-02 cast               the people in the world are the same before and after a cut, unless the plan says who enters or leaves.
CUT-03 holds carry        a hold that exists on the last frame of a shot exists on the first frame of the next, unless the next shot
                          declares release=[('who','hand','reason')].
PRES-02 seen to happen    someone who appears or vanishes inside a shot while in the camera's view needs a visible cause, authored as
                          enter=[dict(who='name', cause='what the viewer sees', panel='006_006')]. No cause: FAIL. With a cause: NEEDS REVIEW,
                          one finding for a person to check in grey. Out of the camera's view it needs no cause. A word alone legitimises nothing.
PRES-03 shown to happen   the data shows the cause, not only the plan's words. The rig reports how much of each figure shows (diag: seen,
                          0 to 1). Where the plan says an entrance forms (enter=[dict(..., forms=(t0,t1))]) the figure is no stronger
                          than 0.1 on its first frame and never grows more than 0.06 in one frame, in this shot and after it: otherwise
                          FAIL (the plan says he forms; the data has him pop). An exit that forms is judged the same way backwards.
                          In view with a cause but no forms= and at full strength on the first frame: NEEDS REVIEW, and the finding says
                          that nothing in the data shows the cause. Gradual and declared: PASS for this rule (PRES-02 still asks a person).
CON-02 let go, not jump   a declared release is seen: the hand comes away at no more than 0.15 m per frame, and a release on a cut leaves
                          the hand within 0.6 m of what it held.
CON-01 holds last         once a hand is on what it holds (declared by meet= or contact=, or carried in from the shot before) it stays
                          on until a declared release. A declared hold that never touches fails.
python3 gates/continuity.py [bake.json]"""
import sys,json,numpy as np
RULES='cut-3'; FORM0,FORMSTEP=.1,.06      # an entrance that forms: no stronger than a tenth on its first frame, and no more than 0.06 stronger per frame (17 frames, 0.7 s, or longer)
TOUCH,KEEP=.10,.14
V=lambda F,w,j:np.array(F['J'][w][j],float)
def rec(rule,verdict,shot,fr,exp,obs): return dict(rule=rule,verdict=verdict,shot=shot,frames=fr,expected=exp,observed=obs)
def seg(p,a,b): ab=b-a; t=np.clip((p-a)@ab/max(1e-9,ab@ab),0,1); return float(np.linalg.norm(p-(a+t*ab)))
def dist(F,a,h,b,j):
    if a not in F['J'] or b not in F['J']: return 9.0
    return min(float(np.linalg.norm(V(F,a,h)-V(F,b,j))),seg(V(F,a,h),V(F,b,'hip'),V(F,b,'neck'))-.11)
def names(L): return {x['who'] if isinstance(x,dict) else x for x in L}
def cause(L,w): return next((x for x in L if isinstance(x,dict) and x['who']==w and str(x.get('cause','')).strip() and str(x.get('panel','')).strip()),None)
def in_view(F,w,W=1280,H=720):
    import math; e=np.array(F['eye'],float); d=np.array(F['look'],float)-e; d/=np.linalg.norm(d); x=np.cross([0,1,0],d); x/=np.linalg.norm(x); y=np.cross(d,x); k=W/2/math.tan(math.radians(F['fov'])/2)
    for j in('head','hip'):
        q=V(F,w,j)-e; z=q@d
        if z>.05 and abs(k*(q@x)/z)<W/2 and abs(k*(q@y)/z)<H/2: return True
    return False
def formed(frames,i,n,w,c,word):
    """PRES-03: does the data show the entrance (or exit) forming, as the plan says"""
    sv=lambda k:float(frames[k].get('diag',{}).get(w,{}).get('seen',1.)) if w in frames[k]['J'] else None
    if word=='appears': run=[k for k in range(n,len(frames)) if sv(k) is not None]; first=sv(n)
    else: run=[k for k in range(n-1,-1,-1) if sv(k) is not None]; first=sv(n-1)
    step=max([abs(sv(b)-sv(a)) for a,b in zip(run,run[1:]) if abs(b-a)==1],default=0.); k=next((k for k in run if sv(k)>=.999),None); took=abs(k-run[0])+1 if k is not None else None
    obs=f"{w} {word} at frame {n} at strength {first:.2f}; largest change in one frame {step:.3f}"+(f"; full strength after {took} frames" if took else '; never at full strength')
    exp=f'an entrance or exit the plan says forms is no stronger than {FORM0} at its first frame and changes by no more than {FORMSTEP} a frame'
    if c.get('forms'): return rec('PRES-03','PASS' if first<=FORM0 and step<=FORMSTEP else 'FAIL',i,[n,n],exp,obs+('' if first<=FORM0 and step<=FORMSTEP else ': the plan says it forms, the data has it pop'))
    if first<=FORM0 and step<=FORMSTEP: return rec('PRES-03','NEEDS REVIEW',i,[n,n],exp,obs+': gradual in the data, but the plan does not declare forms=(t0,t1)')
    return rec('PRES-03','NEEDS REVIEW',i,[n,n],exp,obs+': nothing in the data shows the authored cause; a person must see it in grey')
def pairs(s,key): C=s.get(key,[]); return [(a,h,b,j) for (a,h),(b,j) in zip(C[::2],C[1::2])]
def check(frames,shots,fps=24):
    R=[]; held=[]; prev=None; span={s['id']:[n for n,F in enumerate(frames) if s['t'][0]<=F['t']<s['t'][1]] for s in shots}
    for s in shots:
        i=s['id']; ns=span[i]
        if not ns: R.append(rec('PRES-01','FAIL',i,[0,0],'the shot has frames in the movement data','none')); prev=None; continue
        fr=[ns[0],ns[-1]]; ent=names(s.get('enter',[])); ext=names(s.get('exit',[])); rel={(r[0],r[1]):(r[2] if len(r)>2 else '') for r in s.get('release',[])}
        # ---- who is there
        need={s.get('focus'),s.get('on'),*s.get('extra',[]),*[x for p in pairs(s,'meet')+pairs(s,'contact') for x in(p[0],p[2])]}-{None}
        for w in sorted(need):
            n_in=[n for n in ns if w in frames[n]['J']]
            if not n_in: R.append(rec('PRES-01','FAIL',i,fr,f'{w} is in the movement data (the shot names them)','absent from every frame of the shot'))
        everyone=set().union(*[set(frames[n]['J']) for n in ns])
        for w in sorted(everyone):
            p=[w in frames[n]['J'] for n in ns]
            if all(p): continue
            comes=[ns[k] for k in range(1,len(p)) if p[k] and not p[k-1]]; goes=[ns[k] for k in range(1,len(p)) if p[k-1] and not p[k]]
            bad=(comes and w not in ent) or (goes and w not in ext) or len(comes)+len(goes)>1
            if not bad:
                for n,L,word in [(n,s.get('enter',[]),'appears') for n in comes]+[(n,s.get('exit',[]),'vanishes') for n in goes]:
                    seen=in_view(frames[n if word=='appears' else n-1],w); c=cause(L,w)
                    if not seen: R.append(rec('PRES-02','PASS',i,[n,n],'a change the camera cannot see needs no cause',f"{w} {word} at frame {n}, outside the camera's view"))
                    elif c: R.append(formed(frames,i,n,w,c,word)); R.append(rec('PRES-02','NEEDS REVIEW',i,[n,n],'someone who appears or vanishes in view has a cause the viewer can see',f"{w} {word} in view at frame {n}; authored cause: {c['cause']} (source {c['panel']}). Check in grey that it reads."))
                    else: R.append(rec('PRES-02','FAIL',i,[n,n],'someone who appears or vanishes in view has a cause the viewer can see, authored with its source panel',f"{w} {word} in view at frame {n} with no authored cause: that is a teleport"))
            if bad: R.append(rec('PRES-01','FAIL',i,[(comes+goes)[0],(comes+goes)[-1]],f'{w} is there for the whole shot, or the plan declares the entrance or exit',f"{w} {'appears at frame %d'%comes[0] if comes else ''}{' and ' if comes and goes else ''}{'vanishes at frame %d'%goes[0] if goes else ''} with no enter/exit in the plan"))
        # ---- the cut into this shot
        if prev is not None:
            a,b=frames[ns[0]-1],frames[ns[0]]; cut=[ns[0]-1,ns[0]]; A,B=set(a['J']),set(b['J'])
            for w in sorted((B-A)-ent): R.append(rec('CUT-02','FAIL',i,cut,f'the same people before and after the cut ({w} was not there, and the plan declares no entrance)',f'{w} appears on the cut'))
            for w in sorted((A-B)-ext-names(prev.get('exit',[]))): R.append(rec('CUT-02','FAIL',i,cut,f'the same people before and after the cut ({w} was there, and the plan declares no exit)',f'{w} is gone after the cut'))
            worst=None
            for w in sorted(A&B):
                d=float(np.linalg.norm(V(b,w,'hip')-V(a,w,'hip'))); before=float(np.linalg.norm(V(a,w,'hip')-V(frames[ns[0]-2],w,'hip'))) if ns[0]>=2 and w in frames[ns[0]-2]['J'] else 0
                after=float(np.linalg.norm(V(frames[ns[1]],w,'hip')-V(b,w,'hip'))) if len(ns)>1 and w in frames[ns[1]]['J'] else 0; lim=max(.30,1.6*max(before,after)+.05)
                if d>lim and (worst is None or d-lim>worst[0]): worst=(d-lim,w,d,lim)
            if worst and s.get('jump'): R.append(rec('CUT-01','PASS',i,cut,'positions agree across the cut, or the plan declares a change of place or time',f"{worst[1]} moves {worst[2]:.2f} m on the cut; declared: {s['jump']}"))
            elif worst: R.append(rec('CUT-01','FAIL',i,cut,f'across the cut nobody moves more than their own movement allows ({worst[3]:.2f} m here)',f'{worst[1]} is {worst[2]:.2f} m from where the last frame left them'))
            else: R.append(rec('CUT-01','PASS',i,cut,'positions agree across the cut','everyone is where the last frame left them'))
        # ---- holds
        carried=[]
        for p in held:
            a,h,b,j=p; d0=dist(frames[ns[0]],a,h,b,j)
            if (a,h) in rel and d0>KEEP:
                R.append(rec('CUT-03','PASS',i,[ns[0]-1,ns[0]],'a hold carries across the cut unless the plan releases it',f"{a}'s {h} lets go of {b}; declared: {rel[(a,h)]}"))
                R.append(rec('CON-02','PASS' if d0<=.6 else 'FAIL',i,[ns[0]-1,ns[0]],'a release on a cut leaves the hand within 0.6 m of what it held',f"{a}'s {h} is {d0:.2f} m from {b} on the first frame after the cut"))
            elif d0>KEEP: R.append(rec('CUT-03','FAIL',i,[ns[0]-1,ns[0]],f"{a}'s {h} is still on {b} after the cut (within {KEEP} m), or the plan declares release",f"{a}'s {h} is {d0:.2f} m from {b} on the first frame; no release in the plan"))
            else: carried.append(p)
        held=[]
        for p,kind in [(p,'carried') for p in carried]+[(p,k) for k in('contact','meet') for p in pairs(s,k) if p not in carried]:
            a,h,b,j=p; D=[dist(frames[n],a,h,b,j) for n in ns]; k=next((q for q,x in enumerate(D) if x<TOUCH),None)
            if k is None: R.append(rec('CON-01','FAIL',i,fr,f"{a}'s {h} reaches {b} (within {TOUCH} m) at some point in the shot",f'closest {min(D):.2f} m')); continue
            brk=next((q for q in range(k,len(D)) if D[q]>KEEP),None)
            if brk is None: held.append(p); R.append(rec('CON-01','PASS',i,[ns[k],ns[-1]],'the hand stays on what it holds',f"{a}'s {h} on {b} ({kind}), never more than {max(D[k:]):.2f} m away")); continue
            if (a,h) in rel:
                R.append(rec('CON-01','PASS',i,[ns[brk],ns[brk]],'the hand stays on until a declared release',f"{a}'s {h} lets go of {b} at frame {ns[brk]}; declared: {rel[(a,h)]}"))
                g=D[brk]-D[brk-1]; R.append(rec('CON-02','PASS' if g<=.15 else 'FAIL',i,[ns[brk-1],ns[brk]],'a declared release is seen: the hand comes away at no more than 0.15 m per frame',f"{a}'s {h} moves {g:.2f} m away from {b} in one frame at the release"))
            else: R.append(rec('CON-01','FAIL',i,[ns[brk],ns[-1]],f"{a}'s {h} stays on {b} (within {KEEP} m) to the end of the shot, or the plan declares release",f'{D[brk]:.2f} m away at frame {ns[brk]} ({kind} hold), up to {max(D[brk:]):.2f} m; no release in the plan'))
        prev=s
    return R
if __name__=='__main__':
    import planfile; A=planfile.args(2,'gates/continuity.py PLAN.py BAKE.json'); SHOTS=planfile.load(A[0]).SHOTS
    R=check(json.load(open(A[1]))['frames'],SHOTS)
    for r in R:
        if r['verdict']!='PASS' or '-v' in sys.argv: print(r['rule'],r['verdict'],r['shot'],r['frames'],'|',r['observed'],'| expected:',r['expected'])
    f=[r for r in R if r['verdict']=='FAIL']; print(f"CONTINUITY: {'FAIL' if f else 'PASS'} ({len(R)} checks, {len(f)} failed)"); sys.exit(1 if f else 0)
