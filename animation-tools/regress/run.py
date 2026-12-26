"""REGRESSION LIBRARY. Every mistake we have already made, kept as a test: the checker named must still catch it.
python3 regress/run.py [bake.json]   -> exit 1 if any known mistake is no longer caught, or if the current scene repeats one.
With no file named, the movement data is baked now from the code. A bake.json left lying in grey3d is never picked up: it may be older than the scene.
A case is CAUGHT only when breaking the scene adds a failure of the rule it is meant to trip; failures the unbroken scene already has are subtracted first.
Cases are made by breaking a copy of the current movement plan in exactly the way we once got it wrong, plus the saved old plans."""
import sys,json,copy,subprocess; from pathlib import Path; import numpy as np
R=Path(__file__).parent.parent; sys.path.insert(0,str(R/'gates')); sys.path.insert(0,str(R/'grey3d'))
from interaction_check import events; from blocking import check; from shots34 import SHOTS
import os
SHOT=os.environ.get('SHOT','V')
SRC=Path(sys.argv[1]) if len(sys.argv)>1 else None; FRESH=SRC is None
if SRC is None:                      # no file named: bake the current scene from the code into a temporary folder (26 Dec: a saved bake.json older than the scene was being judged in its place)
    import tempfile; SRC=Path(tempfile.mkdtemp())/'bake.json'; subprocess.run([sys.executable,'bake.py','scene34.py',str(SRC)],cwd=R/'grey3d',capture_output=True)
sys.path.insert(0,str(Path(__file__).resolve().parent)); import evidence; print(evidence.line(evidence.stamp(R,SRC,FRESH)))      # which code and which movement data this run judged
B=json.load(open(SRC))['frames']; S={s['id']:s for s in SHOTS}; (A,HAND),(H,_)=S[SHOT]['meet'][:2]; NEXT=SHOTS[[s['id'] for s in SHOTS].index(SHOT)+1]['id']
def span(i): return [n for n,F in enumerate(B) if S[i]['t'][0]<=F['t']<S[i]['t'][1]]
def move(F,w,d):
    for j,p in F['J'][w].items():
        if j not in('face','right','up','chestf','chestr','spine') and len(p)==3: F['J'][w][j]=[p[0]+d[0],p[1]+d[1],p[2]+d[2]]
def run_past(f):                    # 25 Dec: the hero ran past the wounded man and then stood beside him
    ns=span(SHOT); v=np.array(f[ns[8]]['J'][A]['hip'])-np.array(f[ns[7]]['J'][A]['hip'])
    for k,n in enumerate(ns[8:]): d=np.array(f[ns[7]]['J'][A]['hip'])+v*(k+1)-np.array(f[n]['J'][A]['hip']); move(f[n],A,d)
def no_give(f):                     # 25 Dec: contact with no weight transfer; neither body answered the touch
    ns=span(SHOT)+span(NEXT)[:12]; r=events(f,[S[SHOT]]); t=next(x['frames'][1] for x in r if x['rule']=='INT-01')
    for n in ns:
        if n>t:
            for w in(A,H):
                for j in f[n]['J'][w]: f[n]['J'][w][j]=list(f[t]['J'][w][j])
def let_go(f):                      # 24 Dec: hand drawn near the body it holds but not on it
    for n in span(SHOT)[-4:]: f[n]['J'][A][HAND]=[a+b for a,b in zip(f[n]['J'][A][HAND],(.45,.25,-.5))]
def teleport(f):                    # 25 Dec: a figure changed place between two frames
    for n in span(SHOT)[14:]: move(f[n],H,(.5,0,0))
def instant_stop(f):                # 25 Dec: a runner stopped dead with no braking steps
    ns=span(SHOT)
    for n in ns[12:]: move(f[n],A,np.array(f[ns[12]]['J'][A]['hip'])-np.array(f[n]['J'][A]['hip']))
def through(f):                     # 25 Dec: two bodies shared the same space at the catch
    for n in span(SHOT)[-8:]: move(f[n],A,np.array(f[n]['J'][H]['hip'])-np.array(f[n]['J'][A]['hip'])+np.array([.05,0,0]))
def floating(f):                    # 24 Dec: a body with nothing under it, after the catch (counted from the touch, wherever the staging puts it)
    t=next(x['frames'][1] for x in events(f,[S[SHOT]]) if x['rule']=='INT-01')
    for n in span(SHOT):
        if n>t: move(f[n],A,(0,.35,0))
def arm_through(f):                 # 26 Dec: the carried man's arm lay through the hero's chest, and the gates compared only the two trunks
    for n in span(SHOT)[-6:]:
        J=f[n]['J']; c=(np.array(J[A]['hip'])+np.array(J[A]['neck']))/2; s=np.array(J[H]['Lsh']); J[H]['Lelbow']=list(c); J[H]['Lhand']=list(c+(c-s)/np.linalg.norm(c-s)*.28)
CASES=[('REG-10 an arm through the body of the person beside him',arm_through,{'BLK-08'}),('REG-01 runs past the person he is helping',run_past,{'INT-05','INT-01','INT-02','BLK-03'}),('REG-02 touch with no weight transfer',no_give,{'INT-03'}),('REG-03 hand not on what it holds',let_go,{'INT-02'}),
 ('REG-04 figure changes place in one frame',teleport,{'BLK-04','INT-05'}),('REG-05 runner stops dead',instant_stop,{'BLK-01','BLK-02'}),('REG-06 two bodies in the same space',through,{'BLK-03'}),('REG-07 body with no support',floating,{'INT-04'})]
bad=0
def rules(f,i=SHOT): return {(r['rule'],r['observed'].replace("'",' ').replace(':',' ').split()[0]) for r in check(f,S[i],held=[H])[0]+events(f,[S[i]]) if r['verdict']=='FAIL'}
now=rules(B); show=lambda x:' '.join(sorted(f'{r}({w})' for r,w in x))
# A case counts only if breaking the scene produces a NEW failure of the rule it is meant to trip. A failure the unbroken scene already has proves nothing.
print('current scene, shot '+SHOT+':', 'clean' if not now else 'ALREADY FAILS '+show(now)+'  (the scene itself must be repaired; cases below count new failures only)'); bad+=bool(now)
for name,fn,want in CASES:
    f=copy.deepcopy(B)
    try: fn(f); got=rules(f)-now
    except Exception as x: got=set(); print('   could not build case:',x)
    ok=any(r in want for r,_ in got); bad+=not ok; print(('CAUGHT ' if ok else 'MISSED ')+name,'| new failures:',show(got) or 'none')
for name,p,tool,want in [('REG-08 knees folded through the body sitting up (saved plan)','grey3d/bake-before-joint.json','grey3d/joint_check.py','FAIL'),('REG-09 elbow bent backwards while holding (saved plan)','grey3d/bake-before-joint.json','grey3d/joint_check.py','elbow')]:
    if (R/p).exists():
        o=subprocess.run([sys.executable,str(R/tool),str(R/p)],capture_output=True,text=True).stdout; ok=want in o and 'CHECK: FAIL' in o; bad+=not ok; print(('CAUGHT ' if ok else 'MISSED ')+name)
    else: print('SKIP   '+name+' | the saved old movement file is not in this checkout (not run, not a pass)')
sys.exit(1 if bad else 0)
