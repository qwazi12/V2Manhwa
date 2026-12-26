"""INTERACTION CHECKER. Every contact is a timed event: approach -> touch -> grip -> load transfer -> support.
events(bake, shots) reads `meet=[(who,hand),(other,joint)]` (a contact that is made during the shot) from the shot plan and returns records
{rule, verdict, shot, frames, expected, observed}. Pure geometry, no pictures."""
import numpy as np
V=lambda F,w,j:np.array(F['J'][w][j],float)
def seg(p,a,b): ab=b-a; t=np.clip((p-a)@ab/max(1e-9,ab@ab),0,1); return float(np.linalg.norm(p-(a+t*ab)))
def rec(rule,ok,shot,fr,exp,obs,review=False): return dict(rule=rule,verdict='PASS' if ok else 'NEEDS REVIEW' if review else 'FAIL',shot=shot,frames=fr,expected=exp,observed=obs)
def events(frames,shots,fps=24):
    R=[]
    for s in shots:
        C=s.get('meet',[]); ns=[n for n,F in enumerate(frames) if s['t'][0]<=F['t']<s['t'][1]]
        for (a,h),(b,j) in zip(C[::2],C[1::2]):
            ns=[n for n in ns if a in frames[n]['J'] and b in frames[n]['J']]; fr=[ns[0],ns[-1]]; i=s['id']
            d=[min(float(np.linalg.norm(V(frames[n],a,h)-V(frames[n],b,j))),seg(V(frames[n],a,h),V(frames[n],b,'hip'),V(frames[n],b,'neck'))-.11) for n in ns]          # to the joint, or to the surface of the torso
            sp=[float(np.linalg.norm((V(frames[y],a,'hip')-V(frames[x],a,'hip'))[[0,2]])*fps) for x,y in zip(ns,ns[1:])]+[0]
            k=next((q for q,x in enumerate(d) if x<.10),None)
            if k is None: R.append(rec('INT-02',False,i,fr,'the hand reaches the body it holds (within 0.10 m)',f'closest approach {min(d):.2f} m')); continue
            T=[ns[k],ns[-1]]; pk=max(sp[:k+1] or [0])
            R.append(rec('INT-01',sp[k]<=max(2.0,.5*pk) and k>=3,i,[ns[max(0,k-8)],ns[k]],'the one who arrives slows before the touch: at most half the top speed, and the reach is on screen for 3 frames or more',f'top speed {pk:.1f} m/s, {sp[k]:.1f} m/s at the touch, reach visible {k} frames'))
            g=max(d[k:]); R.append(rec('INT-02',g<.14,i,T,'after the touch the hand stays on what it holds',f'hand is up to {g:.2f} m away after the touch'))
            w=[n for n in range(ns[k],min(len(frames),ns[k]+int(.6*fps))) if a in frames[n]['J'] and b in frames[n]['J']]       # the transfer may run on past the cut
            mb=max(float(np.linalg.norm(V(frames[n],b,'neck')-V(frames[ns[k]],b,'neck'))) for n in w); ha=[V(frames[n],a,'hip')[1] for n in w]; dip=max(V(frames[n],a,'hip')[1] for n in range(max(0,w[0]-4),w[0]+1))-min(ha)       # the giving starts as the load arrives
            R.append(rec('INT-03',mb>=.04 and dip>=.012,i,[w[0],w[-1]],'load transfer: the held body moves into the support (0.04 m or more) and the supporter gives under the weight (hips dip 0.012 m or more) within half a second',f'held body moves {mb:.2f} m, supporter dips {dip:.3f} m'))
            fl=[n for n in ns[k:] for q in(a,b) if min(V(frames[n],q,'Lankle')[1],V(frames[n],q,'Rankle')[1],V(frames[n],q,'Lknee')[1],V(frames[n],q,'Rknee')[1])>.16]
            R.append(rec('INT-04',not fl,i,[fl[0],fl[-1]] if fl else T,'after the touch both keep a foot or knee on the ground','no support under someone in %d frames'%len(fl) if fl else 'both supported in every frame'))
            ax=V(frames[ns[0]],b,'hip')-V(frames[ns[0]],a,'hip'); ax=ax/np.linalg.norm(ax); side=[float((V(frames[n],a,'hip')-V(frames[n],b,'hip'))@ax) for n in ns]; cr=next((q for q in range(1,len(side)) if side[q-1]<0<=side[q]),None)
            jm=max(float(np.linalg.norm(V(frames[y],q,'hip')-V(frames[x],q,'hip'))) for x,y in zip(ns,ns[1:]) for q in(a,b))
            R.append(rec('INT-05',(cr is None or sp[cr]<1.6) and jm<.3,i,[ns[cr-1],ns[cr]] if cr else fr,'positions agree before and after: nobody runs past the person they are helping, nobody jumps',(f'passes them at {sp[cr]:.1f} m/s' if cr and sp[cr]>=1.6 else 'no pass at speed')+f', largest move in one frame {jm:.2f} m'))
    return R
if __name__=='__main__':
    import json,sys,planfile; A=planfile.args(2,'gates/interaction_check.py PLAN.py BAKE.json'); SHOTS=planfile.load(A[0]).SHOTS
    for r in events(json.load(open(A[1]))['frames'],SHOTS): print(r['rule'],r['verdict'],r['shot'],r['frames'],'|',r['observed'])
