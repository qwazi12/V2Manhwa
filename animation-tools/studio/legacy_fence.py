"""Historical Chapter 34 reference entrypoints, never a production engine.
Keep files and private regression imports intact; explicit project commands and
source paths that use them stay diagnostic. Broad static import inventory may
include same-name modules that Python does not execute, so it is not used as
proof of a specific historical script invocation.
"""
from pathlib import Path
LEGACY=frozenset(('studio/check.py','grey3d/scene34.py','grey3d/scene34_v1.py','grey3d/shots34.py','plan/chapter34.py','film/chapter.py','film/sheets.py','film/comp.py','film/plates.py','film/story_sheet.py','grey3d/storyboard.py',
    'world/world_ch34.py','world/ch34-courtyard.json','film/jobs.py','film/plan_sheet.py','film/sound.py','finish/fixture_art.py',
    'grey3d/render.py','grey3d/fix2.py','grey3d/fix3.py','grey3d/fix4.py','grey3d/fix5.py','film/fix.py','world/world_storm_street.py','world/test_world.py','world/storm-street.json'))
def is_legacy(value,root,cwd=None):
    if not isinstance(value,str) or '{' in value or '}' in value:return False
    return _resolved(value,Path(root).resolve(),cwd or root)

def _resolved(value,root,cwd):
    p=(Path(cwd)/value).resolve()
    return p.is_relative_to(root) and p.relative_to(root).as_posix() in LEGACY

def historical_module(module,root,cwd):
    """Recognize explicit Python -m paths, without importing any module."""
    if not isinstance(module,str) or not module or any(not x.isidentifier() for x in module.split('.')):return False
    rel='/'.join(module.split('.'))+'.py'
    return is_legacy(rel,root,root) or is_legacy(rel,root,cwd)

def issues(project,root):
    """Check actual direct command/plan/source role declarations incl ancestry.
    Does not monkeypatch or execute historical modules or move existing files.
    """
    # Classify each exact path under its own working directory once per
    # snapshot. Follow symlinks again on every subsequent graph validation.
    base=Path(root).resolve()
    seen={}
    def legacy(value,cwd=None):
        if not isinstance(value,str) or '{' in value or '}' in value:return False
        key=(value,cwd)
        if key not in seen:
            seen[key]=_resolved(value,base,cwd or root)
        return seen[key]
    S=project.get('stages') or [];flags={};out=[];plan_legacy=legacy(project.get('plan'))
    for st in S:
        if not isinstance(st,dict) or not isinstance(st.get('id'),str):continue
        sid=st['id'];cwd=Path(root)/str(st.get('cwd','.'));own=[]
        if isinstance(st.get('files'),list):own=[x for x in st['files'] if legacy(x)]
        if isinstance(st.get('run'),list):
            argv=st['run'][1:]
            own.extend(x for x in argv if legacy(x,cwd))
            for j,arg in enumerate(argv):
                if not isinstance(arg,str):continue
                if arg=='-m' and j+1<len(argv) and historical_module(argv[j+1],root,cwd):
                    own.append('-m '+argv[j+1])
                elif arg.startswith('-m') and len(arg)>2 and historical_module(arg[2:],root,cwd):
                    own.append(arg)
        deps=st.get('needs',[]);deps=deps if isinstance(deps,list) else []
        inherited=[x for d in deps if isinstance(d,str) for x in flags.get(d,[])]
        flags[sid]=sorted(set(own+inherited))
        if 'run' in st and not st.get('diagnostic') and (flags[sid] or plan_legacy):
            out.append(f'{sid}: historical Chapter 34 plan/worker is diagnostic-only; use reusable native production route (legacy references: '+', '.join(flags[sid] or [str(project.get('plan'))])+')')
    return out
