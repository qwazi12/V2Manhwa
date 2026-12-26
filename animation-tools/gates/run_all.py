"""ALL GATES, one report. python3 gates/run_all.py  -> ch34/gates-report.json, exit 1 while anything FAILS (the film may not be called finished).
Each of the fourteen gates names the tool that enforces it and says honestly where there is no tool yet."""
import sys,os,json,subprocess; from pathlib import Path
R=Path(__file__).parent.parent; G=R/'grey3d'; F=R/'film'
def run(*a,cwd=R):
    p=subprocess.run([sys.executable,*map(str,a)],cwd=cwd,capture_output=True,text=True); return p.returncode,p.stdout
def tool(*a,cwd=R,ok=None):
    c,o=run(*a,cwd=cwd); good=(c==0) if ok is None else (ok in o); rev=[l for l in o.splitlines() if l.split()[1:3]==['NEEDS','REVIEW'] or l.startswith('SKIP')]
    return ('FAIL' if not good else 'NEEDS REVIEW' if rev else 'PASS'),([l for l in o.splitlines() if 'FAIL' in l] or rev)[:6]
def folder(d):
    v={p.stem:json.loads(p.read_text()).get('verdict','?') for p in sorted(Path(d).glob('*.json'))} if Path(d).exists() else {}
    bad=[k for k,x in v.items() if x=='FAIL']; rev=[k for k,x in v.items() if x in('REVIEW','NEEDS REVIEW')]
    return ('NOT RUN' if not v else 'FAIL' if bad else 'NEEDS REVIEW' if rev else 'PASS'),[f"fail: {' '.join(bad)}"]*bool(bad)+[f"review: {' '.join(rev)}"]*bool(rev)+[f'{len(v)} shots checked']
def blocking():
    c,o=run('gates/blocking.py','all'); L=[l for l in o.splitlines() if l[:2].strip() and not l.startswith(' ')]; return ('FAIL' if any('FAIL' in l for l in L) else 'NEEDS REVIEW' if any('REVIEW' in l for l in L) else 'PASS'),[' '.join(l for l in L if 'PASS' not in l)]
J=tool(G/'joint_check.py'); M=tool(R/'gates/movement.py',G/'bake.json','shots34',ok='MOVEMENT GATE: PASS'); C=tool(G/'camera_gate.py','shots34',G/'bake.json','../ch34/camera',cwd=G,ok='GATE: PASS'); B=blocking(); X=tool('regress/run.py'); SQ=folder(F/'gate/seq'); SH=folder(F/'gate/shots')
c,o=run('gates/interaction_check.py'); I=('FAIL' if 'FAIL' in o else 'PASS',[l[:90] for l in o.splitlines() if 'FAIL' in l])
T=[('Anatomy','joint_check.py (rig, every frame) + sheet gate (every drawing)',J),('Character identity','sheet gate against the character sheets; sequence gate "identity or costume changes"',SQ),
 ('Motion continuity','sequence_gate.py (drawings in order) + blocking BLK-02/04',SQ),('Biomechanics','joint_check.py + gates/movement.py + blocking BLK-01 braking',M if M[0]=='FAIL' else B),
 ('Ground contact','gates/movement.py foot lock + blocking BLK-05/06 + interaction INT-04',B),('Object interaction','interaction_check.py INT-02 grip; props: NO TOOL YET',I),
 ('Action and reaction','interaction_check.py INT-01/03/05 + sequence gate',I),('World continuity','world gate + asset register (plan); sequence gate across cuts',SQ),
 ('Environmental physics','world engine rules (wind, blast) in the plan; picture side judged by the sequence gate only',SQ),('Effects','sequence gate "reset" and "repeat"; no numeric effect checker yet',SQ),
 ('Camera and composition','camera_gate.py',C),('Narrative continuity','story-sheet gate against the chapter panels; shot_gate.py',SH),
 ('Temporal quality','sequence gate picture-change numbers (repeats, jumps); frozen-frame check at render',SQ),('Final playback','shot_gate.py per shot; whole film at speed: OWNER REVIEW, no tool can pass this',('NEEDS REVIEW',['owner approval required'])),
 ('Regression library','regress/run.py: nine past mistakes must still be caught',X),
 ('Timeline','gates/timeline.py: whole frames, exact counts, plan against movement data',tool('gates/timeline.py')),('Continuity across cuts','gates/continuity.py: people, positions and holds carry across cuts',tool('gates/continuity.py')),
 ('Story coverage','plan/coverage.py: every source panel in a shot or excluded with a reason',tool('plan/coverage.py') if os.environ.get('MANHWA_PROJECT') else ('NOT RUN',['MANHWA_PROJECT is not set'])),
 ('Release guard','regress/m0.py: failed, stale, missing or unapproved work cannot be released',tool('regress/m0.py'))]
rep=[dict(gate=g,tool=t,verdict=v,notes=n) for g,t,(v,n) in T]; (R/'ch34/gates-report.json').write_text(json.dumps(rep,indent=1))
for r in rep: print(f"{r['verdict']:13}{r['gate']:24}{r['tool']}"); [print(' '*13+'- '+x) for x in r['notes'] if x]
fail=[r['gate'] for r in rep if r['verdict']=='FAIL']; print('\nRESULT:','BLOCKED by '+', '.join(fail) if fail else 'no gate fails; items marked NEEDS REVIEW or NOT RUN still need a person'); sys.exit(1 if fail else 0)
