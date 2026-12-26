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
MOV-06 who is in the picture in each shot (reported, never a fault here; the camera gate judges framing)
Planted feet are judged by the blocking gate (BLK-05) and held contacts by the contact gate (INT), not here.
check(bake, shots) -> records {rule, verdict, shot, frames, expected, observed}"""
import sys,json,math,numpy as np; from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent)); import rigcontract
RULES='mov-6'; LIM=dict(hip=9.5,head=11.0); OTHER=17.0; PARTS=('hip','neck','head','Lknee','Rknee','Lankle','Rankle','Lhand','Rhand'); FAST=('hip','head','Lhand','Rhand','Lankle','Rankle'); ANK=.04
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
    R+=rigcontract.compare(CLEN,rig,PRES,sid,rec,len(F),unit=B.get('unit'),why_none=rig_note)
    for i,v in seen.items(): R.append(rec('MOV-06','PASS',i,list(G.get(i,(0,0))),'reported','in the picture: '+(', '.join(f'{w} {sum(x)}/{len(x)}' for w,x in v.items() if any(x)) or 'nobody')))
    return R
if __name__=='__main__':
    import planfile; A=planfile.args(2,'gates/movement.py BAKE.json PLAN.py [RIG.json]'); B=json.loads(Path(A[0]).read_text()); P_=planfile.load(A[1]); R=check(B,P_.SHOTS,rig=json.loads(Path(A[2]).read_text()) if len(A)>2 else None)
    for r in R:
        if r['verdict']!='PASS' or r['rule']!='MOV-06': print(r['verdict'],r['rule'],r['shot'],'|',r['observed'])
    bad=[r for r in R if r['verdict']=='FAIL']; print('MOVEMENT GATE:','FAIL, %d findings'%len(bad) if bad else 'PASS'); sys.exit(bool(bad))
