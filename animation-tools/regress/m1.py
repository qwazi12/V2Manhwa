"""M1 REGRESSION SUITE: the production system itself. Grows with each M1 step; regress/m0.py stays the suite for the approval mechanism.
python3 regress/m1.py [OUT.json]      exit 1 if any test fails. Needs only this repository: it bakes the grey movement data into a temporary folder.

Step 2: the movement and camera gates read the BAKED data, never the scene. Each negative test first shows the untouched baked data has no
failure of that rule, then plants one fault in a copy of the baked data only. The scene code is not touched, so a gate that still read the
scene would miss every one of them."""
import sys,os,json,copy,tempfile,subprocess,shutil,numpy as np; from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/'studio'),str(R/'gates'),str(R/'grey3d'),str(R/'plan')]; DEST=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None; os.chdir(R/'grey3d')
import movement as MV, timeline as TL, camera_gate as CG; from shots34 import SHOTS
T=Path(tempfile.mkdtemp()); OUT=[]; p=subprocess.run([sys.executable,'bake.py',str(T/'bake.json')],cwd=R/'grey3d',capture_output=True,text=True)
if not (T/'bake.json').exists(): sys.exit('could not bake the movement data from this checkout:\n'+p.stdout+p.stderr)
BAKE=json.loads((T/'bake.json').read_text()); G=TL.ranges(SHOTS); span=lambda i:range(*G[i])
def report(i,name,ok,detail): OUT.append(dict(id=i,name=name,state='ok' if ok else 'FAIL',detail=detail)); print(('ok   ' if ok else 'FAIL ')+f'{i:9}{name}  |  {detail}',flush=True)
def shift(F,w,d):
    for j,q in F['J'][w].items():
        if isinstance(q,list) and len(q)==3 and not isinstance(q[0],list) and j not in('face','right','up','chestf','chestr','spine','nose'): F['J'][w][j]=[q[0]+d[0],q[1]+d[1],q[2]+d[2]]
mfail=lambda b,sh=SHOTS:{(r['rule'],r['shot']) for r in MV.check(b,sh) if r['verdict']=='FAIL'}
MB=mfail(BAKE); print('--- baseline, movement gate on the untouched baked data:','clean' if not MB else f'ALREADY FAILS {sorted(MB)}')
def mneg(i,name,plant,want,shots=None):
    b=copy.deepcopy(BAKE); sh=copy.deepcopy(shots or SHOTS); plant(b,sh); new=mfail(b,sh)-MB; report(i,name,not MB and want in new,f"baseline clean: {not MB}; new failures: {sorted(new) or 'none'}; wanted {want}")
def mpos(i,name,plant):
    b=copy.deepcopy(BAKE); sh=copy.deepcopy(SHOTS); plant(b,sh); new=mfail(b,sh)-MB; report(i,name,not MB and not new,f"baseline clean: {not MB}; new failures: {sorted(new) or 'none'}; wanted none")
def f(b,s):
    for n in list(span('S'))[5:9]: b['frames'][n]['J']['hero']['Lankle'][1]=-.05
mneg('MOV-N1','a foot goes 5 cm under the floor in the baked data',f,('MOV-01','S'))
def f(b,s): n=list(span('S'))[10]; q=b['frames'][n]['J']['hero']['Rhand']; q[0]+=1.5
mneg('MOV-N2','a hand is 1.5 m somewhere else for one frame',f,('MOV-02','S'))
def glide(b,s):
    for k,n in enumerate(list(span('S'))[4:12]): shift(b['frames'][n],'spiky',(-.42*(k+1),0,0))
    for n in list(span('S'))[12:]: shift(b['frames'][n],'spiky',(-.42*8,0,0))
mneg('MOV-N3','a body travels at 10 m/s with nothing in the plan to throw it',glide,('MOV-02','S'))
def f(b,s): glide(b,s); a,_=next(q for q in s if q['id']=='S')['t']; next(q for q in s if q['id']=='S')['forces']=[dict(name='test shove',on=['spiky'],t=(a+4/24,a+12/24),dir=(-1,0,0),accel=40)]
mpos('MOV-P1','the same travel under an outside force authored in the plan is inside the raised limit (the blocking gate still judges the force)',f)
def f(b,s): b['frames'][list(span('S'))[6]]['diag']['hero']['over']=.05
mneg('MOV-N4','the rig could not reach a leg target',f,('MOV-03','S'))
def f(b,s): d=b['frames'][list(span('S'))[6]]['diag']['hero']; d['arm']=.05; d['moving']=False
mneg('MOV-N5','a settled hand is short of what it holds',f,('MOV-03','S'))
def f(b,s): d=b['frames'][list(span('S'))[6]]['diag']['hero']; d['arm']=.05; d['moving']=True
mpos('MOV-P2','a hand still travelling between poses is not judged for reach',f)
def f(b,s): b['frames'][list(span('S'))[6]]['diag']['hero']['neck']=95
mneg('MOV-N6','a head turned 95 degrees from the chest',f,('MOV-04','S'))
def f(b,s):
    for n in span('S'): F_=b['frames'][n]; F_['J']['spiky']=copy.deepcopy(F_['J']['hero']); shift(F_,'spiky',(.05,0,0))      # standing inside the hero for the whole shot
mneg('MOV-N7','two bodies in the same place',f,('MOV-05','S'))
def f(b,s):
    for n in span('S'): b['frames'][n].pop('diag')
mneg('MOV-N8','baked data that carries no rig measurements cannot be passed',f,('MOV-00','all'))
# ---- camera, from the baked camera
def cfail(b): return {(i,rule) for i,sev,rule,msg in CG.run(SHOTS,CG.Baked(b,SHOTS),(9,1,5))[0] if sev=='FAIL'}
CB=cfail(BAKE); print('--- baseline, camera gate on the untouched baked data:','clean' if not CB else f'ALREADY FAILS {sorted(CB)}')
def cneg(i,name,plant,want):
    b=copy.deepcopy(BAKE); plant(b); new=cfail(b)-CB; report(i,name,not CB and want in new,f"baseline clean: {not CB}; new failures: {sorted(new) or 'none'}; wanted {want}")
def f(b):
    for n in span('B'): b['frames'][n]['eye'][1]=.02
cneg('CAM-N1','the baked camera is under the floor for a shot',f,('B','ground'))
def f(b):
    for n in list(span('K'))[8:]: b['frames'][n]['eye'][0]+=3.0
cneg('CAM-N2','the baked camera jumps 3 m in the middle of a shot',f,('K','smooth'))
foc=next(s for s in SHOTS if s.get('focus') and s['id'] not in('O',)); 
def f(b):
    for n in span(foc['id']): shift(b['frames'][n],foc['focus'],(0,0,60))
cneg('CAM-N3','the person the shot is about is not in the baked picture',f,(foc['id'],'focus'))
import scene34
live={(i,rule) for i,sev,rule,msg in CG.run(SHOTS,CG.Live(scene34),(9,1,5))[0] if sev=='FAIL'}; b=copy.deepcopy(BAKE)
for n in span('B'): b['frames'][n]['eye'][1]=.02
report('CAM-N4','the same fault is invisible to a check that reads the scene, which is why the gate reads the baked data',not live and ('B','ground') in cfail(b),f"scene-reading check: {sorted(live) or 'no failures'}; baked-data check: {sorted(cfail(b)-CB)}")
on=next(s for s in SHOTS if s.get('on')); b=copy.deepcopy(BAKE)
for n in span(on['id']): b['frames'][n]['diag'].pop(on['on'],None)
try: cfail(b); ok=False
except SystemExit: ok=True
report('CAM-N5','a travelling camera with no baked path point to travel with is refused, not guessed',ok,'refused' if ok else 'ran anyway')
shutil.rmtree(T,ignore_errors=True); bad=[o for o in OUT if o['state']=='FAIL']
if DEST: DEST.parent.mkdir(parents=True,exist_ok=True); json.dump(dict(total=len(OUT),passed=len(OUT)-len(bad),tests=OUT),open(DEST,'w'),indent=1)
print(f"\nM1 suite: {len(OUT)-len(bad)} of {len(OUT)} passed"+(('; FAILED: '+', '.join(o['id'] for o in bad)) if bad else '')); sys.exit(1 if bad else 0)
