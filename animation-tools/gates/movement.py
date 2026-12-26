"""MOVEMENT GATE, read from the baked movement data only (it never opens the scene).  movement.py bake.json PLAN_MODULE
MOV-00 the data carries the rig's own measurements (diag) for every figure in every frame           FAIL if not: bake again
MOV-01 nothing goes through the floor                                                               FAIL
MOV-02 no joint moves faster than a body can: hip 9.5, head 11, hands and feet 17 m/s.             FAIL
       Under an outside force authored in the plan (forces=[...]) and while thrown by it, 1.2 times that.
MOV-03 the rig reached what it was asked to reach: legs always, arms once the pose has settled      FAIL
MOV-04 the head turns no more than 80 degrees from the chest                                        FAIL
MOV-05 two heads, or two bodies, are never in the same place                                        FAIL
MOV-06 who is in the picture in each shot (reported, never a fault here; the camera gate judges framing)
Planted feet are judged by the blocking gate (BLK-05) and held contacts by the contact gate (INT), not here.
check(bake, shots) -> records {rule, verdict, shot, frames, expected, observed}"""
import sys,json,math,numpy as np; from pathlib import Path
RULES='mov-2'; LIM=dict(hip=9.5,head=11.0); OTHER=17.0; PARTS=('hip','neck','head','Lknee','Rknee','Lankle','Rankle','Lhand','Rhand'); FAST=('hip','head','Lhand','Rhand','Lankle','Rankle'); ANK=.04
A=lambda v:np.array(v,float)
def rec(rule,verdict,shot,frames,expected,observed): return dict(rule=rule,verdict=verdict,shot=shot,frames=frames,expected=expected,observed=observed)
def in_view(f,p,asp=16/9):
    e,l=A(f['eye']),A(f['look']); d=l-e; d/=np.linalg.norm(d); r=np.cross([0,1,0],d); r/=np.linalg.norm(r); u=np.cross(d,r); q=A(p)-e; z=q@d
    if z<.1: return False
    k=1/math.tan(math.radians(f['fov']/2)); return abs((q@r)/z*k)<1 and abs((q@u)/z*k*asp)<1
def check(B,shots):
    F=B['frames']; fps=B['fps']; H=B.get('h',{}); R=[]; bad={}; T0=shots[0]['t'][0]; c=lambda t:int(math.ceil((t-T0)*fps-1e-6)); G={s['id']:(c(s['t'][0]),c(s['t'][1])) for s in shots}
    sid=lambda n:next((i for i,(a,b) in G.items() if a<=n<b),'all'); add=lambda rule,who,what,n,val:bad.setdefault((rule,sid(n),who,what),[]).append((n,val))
    miss=[n for n,f in enumerate(F) if any(w not in f.get('diag',{}) for w in f['J'])]
    R.append(rec('MOV-00','FAIL' if miss else 'PASS','all',[miss[0],miss[-1]] if miss else [0,len(F)-1],'every figure in every frame carries the rig measurements',f'{len(miss)} frames carry none; the reach and neck checks cannot be made. Bake again.' if miss else f'{len(F)} frames carry them'))
    force={}                                                    # frames in which an authored outside force is acting on each person
    for s in shots:
        for e in s.get('forces',[]):
            for w in e['on']: force.setdefault(w,[]).append((c(e['t'][0]),c(e['t'][1])+1))
    thrown={}; seen={}
    for n,f in enumerate(F):
        J=f['J']; D=f.get('diag',{})
        for w,j in J.items():
            h=H.get(w,1.75); low=min(j[k][1] for k in PARTS if k in j)
            if low<-.001: add('MOV-01',w,'through the floor',n,low)
            d=D.get(w)
            if d:
                if d['over']>.02: add('MOV-03',w,'leg target out of reach',n,d['over'])
                if d['arm']>.03 and not d['moving']: add('MOV-03',w,'hand target out of reach',n,d['arm'])
                if abs(d['neck'])>80: add('MOV-04',w,'neck',n,abs(d['neck']))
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
    unit={'MOV-01':'m','MOV-02':'m/s','MOV-03':'of body height past reach','MOV-04':'degrees','MOV-05':'m apart'}; want={'MOV-01':'nothing below the ground','MOV-02':'hip 9.5, head 11, hands and feet 17 m/s (1.2 times while thrown by an authored force)','MOV-03':'legs within 0.02 and settled arms within 0.03 of body height','MOV-04':'80 degrees or less','MOV-05':'heads 0.235 m and bodies 0.27 m apart or more'}
    for (rule,shot,who,what),v in sorted(bad.items()):
        worst=(min if rule in('MOV-01','MOV-05') else max)(v,key=lambda q:q[1]); R.append(rec(rule,'FAIL',shot,[v[0][0],v[-1][0]],want[rule],f'{who}: {what} in {len(v)} frame(s), worst {worst[1]:.2f} {unit[rule]} at frame {worst[0]}'))
    for r_ in('MOV-01','MOV-02','MOV-03','MOV-04','MOV-05'):
        if not any(x['rule']==r_ for x in R): R.append(rec(r_,'PASS','all',[0,len(F)-1],want[r_],f'no fault in {len(F)} frames'))
    for i,v in seen.items(): R.append(rec('MOV-06','PASS',i,list(G.get(i,(0,0))),'reported','in the picture: '+(', '.join(f'{w} {sum(x)}/{len(x)}' for w,x in v.items() if any(x)) or 'nobody')))
    return R
if __name__=='__main__':
    import importlib; sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'grey3d')); B=json.loads(Path(sys.argv[1]).read_text()); R=check(B,importlib.import_module(sys.argv[2] if len(sys.argv)>2 else 'shots34').SHOTS)
    for r in R:
        if r['verdict']!='PASS' or r['rule']!='MOV-06': print(r['verdict'],r['rule'],r['shot'],'|',r['observed'])
    bad=[r for r in R if r['verdict']=='FAIL']; print('MOVEMENT GATE:','FAIL, %d findings'%len(bad) if bad else 'PASS'); sys.exit(bool(bad))
