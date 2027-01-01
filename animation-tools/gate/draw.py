"""RETIRED HISTORICAL DRAWER (disabled).  draw.py JOB.json
JOB: {"frame","brief","refs":[max 4 images],"sheet","before","after","out","log","previous_plan"}   ("sheet","before","after","previous_plan" may be missing)
"facts": design facts file for the gate. "start": repair this existing picture instead of drawing a new one, "start_box" its crop, "fix": faults a person confirmed [{"box","body_part","defect","correction"}].
1 plan the bodies -> 2 plan gate (code) -> 3 draw -> 4 image gate -> 5 repair only the faulty area -> 6 gate again. Stops with nothing approved if it cannot pass."""
import sys,json,subprocess,shutil,cv2,numpy as np
from pathlib import Path
from common import *
raise SystemExit(LEGACY_PROVIDER_BLOCK)
from plan_gate import PLAN,check
J=json.loads(Path(sys.argv[1]).read_text()); fr=J['frame']; k=fr.replace(' ','_'); L=Path(J['log']).resolve(); W=L/'work'/k; W.mkdir(parents=True,exist_ok=True); out=Path(J['out']).resolve(); prev=json.loads(Path(J['previous_plan']).read_text()) if J.get('previous_plan') else None
refs=[J[x] for x in('sheet','before') if J.get(x)]+J['refs']; refs=refs[:5]; errs=[]; start=J.get('start')
for n in range(1,4) if not start else ():
    p=ask(W,f'plan{n}',PLAN,f'''Plan the bodies for one animation frame before anyone draws it. Frame "{fr}". Do not run commands.
Brief: {J['brief']}
Previous frame plan: {json.dumps(prev) if prev else 'none, this is the first'}
Work it out like an animator standing up and acting it: where the feet are, what carries the weight, what each hand does (offscreen ones too), who pushes whom and how the other reacts. Left and right are the character's own. Yaw: 0 faces the camera, 90 faces screen right, -90 screen left, 180 away. Bends are positive in the natural direction of elbows, knees and hips; wrist and ankle positive = bent back/up. species is lower case, "human" for people. Keep costume_marks, dominant_hand and held items the same as the previous frame unless the brief changes them.
{"These faults were found in your last plan, fix them: "+json.dumps(errs) if errs else ""}''',refs)
    p['frame']=fr; errs=check(p,prev)
    if not errs: break
if not start: (W/'plan.json').write_text(json.dumps(p,indent=1,ensure_ascii=False))
if errs: sys.exit('BLOCKED BEFORE DRAWING, no image spent:\n'+'\n'.join(f"  {e['character']} {e['body_part']}: {e['defect']}" for e in errs))
if not start: print('plan passed, try',n,flush=True)
def gate():
    c=[sys.executable,str(Path(__file__).parent/'image_gate.py'),str(out),fr,str(L)]+([] if start else ['--plan',str(W/'plan.json')])+(['--facts',J['facts']] if J.get('facts') else [])
    for x in('sheet','before','after'):
        if J.get(x): c+=['--'+x,J[x]]
    r=subprocess.run(c,text=True,capture_output=True); print(r.stdout,flush=True); f=L/f'{k}.json'
    if r.returncode not in(0,1) or r.stderr.strip().startswith('Traceback'): sys.exit('GATE BROKE, nothing approved:\n'+r.stderr[-800:])
    return json.loads(f.read_text())
def draw(name,text,images):
    g=W/f'{name}.png'; g.unlink(missing_ok=True); ask(W,name,None,text+f'\nUse your built-in image generation tool ONCE and save the result as {g.name} in this folder. Do not install or browse.',images,draw=True)
    if not g.exists(): sys.exit(f'{name}: no picture came back')
    return g
g=None if start else draw('drawing',f'''Draw one 16:9 colour animation frame in the style of the reference comic (thin sharp ink, hard cel shading).
Brief: {J['brief']}
Follow this body plan exactly, it has been checked: {json.dumps(p,ensure_ascii=False)}
Every hand has four fingers and a thumb on the correct side. Every limb joins its own shoulder or hip. Anything not visible must be covered by something visible. No text.''',refs)
out.parent.mkdir(parents=True,exist_ok=True)
if start:
    m=cv2.imread(start); h,w=m.shape[:2]; b=J.get('start_box') or [0,0,1,1]; m=m[int(b[1]*h):int(b[3]*h),int(b[0]*w):int(b[2]*w)]; s=max(1,1664/m.shape[1]); cv2.imwrite(str(out),cv2.resize(m,None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC))
else: shutil.copy(g,out)
r=dict(verdict='none',defects=[dict(d,severity='FAIL') for d in J['fix']]) if J.get('fix') else gate()
for n in(1,2,3) if J.get('fix') else (1,2):
    F=[d for d in r['defects'] if d['severity']!='note' and d['box']]
    if r['verdict']=='PASS' or not F: break
    m=cv2.imread(str(out)); H,Wd=m.shape[:2]; mask=np.zeros((H,Wd),np.float32)
    for d in F:
        b=d['box']; px,py=.03*Wd,.03*H; mask[int(max(0,b[1]*H/100-py)):int(b[3]*H/100+py),int(max(0,b[0]*Wd/100-px)):int(b[2]*Wd/100+px)]=1
    if mask.mean()>.45: print('faults cover most of the frame: needs a new drawing, not a patch'); break
    fix='\n'.join(f"- area {[round(v) for v in d['box']]} percent: {d['body_part']}: {d['defect']}. {d['correction']}" for d in F)
    g=draw(f'repair{n}',f'''Image 1 is the frame. Edit it: change ONLY these areas and keep every other line, colour, position and the framing identical.\n{fix}\n{'' if start else 'Body plan: '+json.dumps(p,ensure_ascii=False)[:6000]}''',[out]+refs[:3])
    e_=cv2.resize(cv2.imread(str(g)),(Wd,H),interpolation=3); q=cv2.GaussianBlur(mask,(0,0),max(3,Wd/160))[...,None]; new=(m*(1-q)+e_*q).astype(np.uint8); shutil.copy(out,W/f'before-repair{n}.png'); cv2.imwrite(str(out),new); r=gate()
print('RESULT',fr,r['verdict'],'' if r['verdict']=='PASS' else '- not approved'); sys.exit(r['verdict']!='PASS')
