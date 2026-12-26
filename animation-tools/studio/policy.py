"""THE RELEASE POLICY: what each kind of file must pass, and under which rule version, before it may go into a release.
General to every project. A gate listed here that no tool records yet blocks on purpose: nothing of that kind can be released until
the stage that answers it is built. `human` names the gates only a person answers, and the role that may (studio/signer.py)."""
import sys,subprocess; from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/'studio'),str(R/'gates'),str(R/'grey3d'),str(R/'plan')]
import timeline,continuity,blocking,coverage,movement
POLICY=dict(
 human={'playback':'owner','review':'reviewer'},   # gates only a person answers, and the role that may: verdicts on them count only when signed (studio/signer.py)
 raw=['panel','code','data','report'],            # inputs and by-products: source panels (release permission is judged on the source record), tool code, plain data, reports
 gates={
  'plan':  {'coverage':coverage.RULES,'frames':timeline.RULES},
  'bake':  {'source':'src-1','joints':'jnt-1','movement':movement.RULES,'camera':'cam-3','blocking':blocking.RULES,'contact':'int-1','timeline':timeline.RULES,'continuity':continuity.RULES},
  'sheet': {'sheet':'sheet-1'},
  'world': {'world':'world-1'},                   # a world file passes the world gate (scale, collision, support, cause, continuity, light, camera)
  'preview':{'review':'review-1'},                # a grey preview is for looking at: only a reviewer's recorded look could clear it, and it is never the film
  'plate': {'plate':'not-built'},                 # no background check exists yet: blocks until one is built (M3)
  'sound': {'sound':'not-built'},                 # no sound check exists yet: blocks until one is built (M4)
  'film':  {'timeline':timeline.RULES,
            'sequence':'not-wired',               # film/sequence_gate.py results are not bound to the film's inputs yet: blocks until M1/M2 wires them
            'shot':'not-wired',                   # film/shot_gate.py likewise
            'playback':'owner-1'},                # the owner watches the whole film at speed; only a person can record this
 })
PY=sys.executable
def agg(E): return 'FAIL' if any(e['verdict']=='FAIL' for e in E) else 'NEEDS REVIEW' if (not E or any(e['verdict']!='PASS' for e in E)) else 'PASS'      # no evidence is never a pass
def rec(rule,verdict,obs,exp='',shot='all',frames=None): return dict(rule=rule,verdict=verdict,shot=shot,frames=frames,expected=exp,observed=obs)
def tool(rule,cmd,cwd,ok=None,keep=('FAIL','stretch','EXCEPTION')):
    p=subprocess.run([PY,*map(str,cmd)],cwd=cwd,capture_output=True,text=True); o=p.stdout+p.stderr; good=(p.returncode==0) if ok is None else (ok in o)
    return [rec(rule,'PASS' if good else 'FAIL',l.strip()[:200]) for l in o.splitlines() if any(k in l for k in keep)] or [rec(rule,'PASS' if good else 'FAIL',o.strip().splitlines()[-1][:200] if o.strip() else 'no output')]
