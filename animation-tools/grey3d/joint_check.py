"""joint_check.py [bake.json]: measures every joint of every moving figure in every frame against the normal range of motion (the owner's reference chart).
over the chart = 'stretch' (listed, allowed for trained fighters up to HARD); Thigh is measured against the spine line, so the chart's spine bend (45 of its 90 forward, 30 back) is added to the hip figure.
over HARD, or a joint bending the wrong way = FAIL. Exit code 1 on FAIL."""
import json,sys,numpy as np; from pathlib import Path; from collections import defaultdict
CHART=dict(knee_wrong_way=0,elbow=145,knee=135,hip_flexion=165,hip_extension=60,shoulder_flexion=180,shoulder_extension=80); HARD=dict(knee_wrong_way=1,elbow=155,knee=155,hip_flexion=180,hip_extension=66,shoulder_flexion=190,shoulder_extension=90)
u=lambda v:v/max(1e-9,np.linalg.norm(v)); ang=lambda a,b:float(np.degrees(np.arccos(np.clip(u(a)@u(b),-1,1))))
def measure(j):
    j={k:np.array(v,float) for k,v in j.items() if isinstance(v,(list,tuple)) and len(v)==3}; out={}; up=u(j['neck']-j['hip'])
    for s in 'LR':
        K,A,H=(j.get(s+k) for k in('knee','ankle','hip')); H=j['hip'] if H is None else H
        th,sh=K-H,A-K; out[s+' knee']=('knee',ang(th,sh))
        if 'chestf' in j:
            fwd=j['chestf']-(j['chestf']@up)*up; fwd=u(fwd); out[s+' _fwd']=fwd
            f=float(np.degrees(np.arctan2(th@fwd,-(th@up)))); out[s+' hip']=('hip_flexion',f) if f>=0 else ('hip_extension',-f)
        E,W,S=j.get(s+'elbow'),j.get(s+'hand'),j.get(s+'sh')
        if E is not None and S is not None: out[s+' elbow']=('elbow',ang(E-S,W-E))
        if 'chestf' in j and out[s+' knee'][1]>25:                                             # a knee folds back, never forward or sideways
            q=u(th); b=u(sh-(sh@q)*q); r_=np.radians(f); front=fwd*np.cos(r_)+up*np.sin(r_)          # the kneecap side turns with the thigh
            if b@front>.5: out[s+' knee way']=('knee_wrong_way',ang(th,sh))
    return out
if __name__=='__main__':
    p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'bake.json'; B=json.loads(p.read_text()); worst=defaultdict(lambda:(0,0)); S=defaultdict(list); X=defaultdict(list)
    for f in B['frames']:
        for w,j in f['J'].items():
            for part,v in measure(j).items():
                if part.endswith('_fwd'): continue
                k,a=v; worst[k]=max(worst[k],(round(a,1),f"{w} {part} {f['t']:.2f}s"))
                if a>HARD[k]: X[w,part,k].append((f['t'],a))
                elif a>CHART[k]: S[w,part,k].append((f['t'],a))
    for k,v in worst.items(): print(f'largest {k}: {v[0]} (chart {CHART[k]}) {v[1]}')
    for t,D in(('stretch',S),('FAIL',X)):
        for (w,part,k),q in D.items(): print(t,w,part,k,f'{len(q)} frames, {q[0][0]:.2f}-{q[-1][0]:.2f}s, up to {max(a for _,a in q):.0f}')
    print('JOINT CHECK:','FAIL' if X else 'PASS'); sys.exit(bool(X))
