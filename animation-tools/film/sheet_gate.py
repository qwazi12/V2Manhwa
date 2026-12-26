"""ANATOMY AND CONTINUITY GATE for a whole drawing sheet. sheet_gate.py NAME... -> gate/NAME.json. Fail closed: no answer is a fail. Judges each of the six drawings alone and against its neighbours."""
import sys,json,time; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
import sheets as S; O=S.O; from common import *; from jobs import JOBS,LOOK,FACTS
D=o(cell=I,who={'type':'string'},body_part={'type':'string'},defect={'type':'string'},correction={'type':'string'},severity=e('impossible','wrong','minor'),confidence=e('certain','likely','unsure'))
SC=o(cells=a(o(cell=I,people=I,every_limb_traced=T,hands_ok=T,facing={'type':'string'},action={'type':'string'})),continuity={'type':'string'},defects=a(D))
def gate(n):
    j=JOBS[n]; p=O/'sheets'/f'{n}.png'; 
    try: r=ask(O/'gate/work',n,SC,f'''You are the anatomy and movement inspector of an animation studio. Do not run commands. Image 1 is a sheet of six drawings of one movement, 3 across and 2 down, on green. Image 2 is the pose guide it had to follow (grey dummies). Image 3 is original comic art.
Look for reasons to reject. For each of the six cells: count people, trace every arm and leg to its own shoulder or hip, check that elbows and knees bend the right way, limb lengths match, each hand has four fingers and a thumb on the correct side (hidden digits need a visible cause), head and spine can do it, facing agrees with the guide, contacts really touch. Then compare the six in order: same face, hair, clothes, wraps and size; no limb swaps, no jump that the guide does not have.
Being cut by a straight edge where the guide is cut is right, not a defect. Missing ground is right. Hair or cloth over a limb is a fair reason for it to be hidden.
WHO: {' '.join(LOOK[w] for w in j['who'])}
ACTION: {j['act']}
{FACTS}
severity: "impossible" = no body could do it; "wrong" = clearly wrong at normal viewing size; "minor" = would not be seen in motion. Report only what you can point to.''',[p,O/'guides'/f'{n}.png',O/'refs'/f"{j['refs'][0]}.png"],effort='high')
    except Exception as x: r=dict(cells=[],continuity='',defects=[dict(cell=0,who='',body_part='',defect='the check did not answer: '+str(x)[:120],correction='run again',severity='wrong',confidence='certain')])
    bad=[d for d in r['defects'] if d['severity']!='minor']; v='PASS' if not bad and len(r['cells'])==6 else 'REVIEW' if bad and all(d['confidence']=='unsure' for d in bad) else 'FAIL'
    (O/'gate'/f'{n}.json').write_text(json.dumps(dict(sheet=n,verdict=v,sha256=sha(p),checked=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),**r),indent=1,ensure_ascii=False)); print(f'{n}: {v}',flush=True); [print(f"   cell {d['cell']} {d['severity']} {d['confidence']} | {d['who']} {d['body_part']} | {d['defect']} | FIX {d['correction']}",flush=True) for d in bad]
    return v
if __name__=='__main__': list(ThreadPoolExecutor(5).map(gate,sys.argv[1:] or list(JOBS)))
