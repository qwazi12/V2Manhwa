"""Read-only platform capability diagnostics, not a worker or fallback.

A successful Linux namespace/bubblewrap no-op is not proof of the studio's
exact file allowlist, process reaping, provider/media exclusions or real staged
publication. Linux execution remains unavailable until a separate reviewed
backend and actual runner tests exist. Never install, escalate, or weaken the
outer sandbox; fixed no-op probes only. No user source, files or network.
"""
import json,os,platform,subprocess
from pathlib import Path

def _run(argv):
    try:
        p=subprocess.run(argv,stdin=subprocess.DEVNULL,capture_output=True,timeout=4,env={'PATH':'/usr/bin:/bin','LANG':'C'})
        return dict(status='PASS_NOOP' if p.returncode==0 else 'REFUSED',exit_code=p.returncode,detail=p.stderr.decode(errors='replace')[:240])
    except (OSError,subprocess.SubprocessError) as e:
        return dict(status='UNAVAILABLE',exit_code=None,detail=str(e)[:240])

def inspect_linux():
    base=dict(available=False,platform=platform.system(),authority='DIAGNOSTIC_ONLY_NO_BACKEND_NO_FALLBACK')
    if base['platform']!='Linux':
        return dict(base,reason='Linux namespace diagnostic only; not a worker',probes={})
    probes={}
    true='/usr/bin/true'
    if Path('/usr/bin/bwrap').is_file() and Path(true).is_file():
        argv=['/usr/bin/bwrap','--unshare-all','--die-with-parent','--new-session']
        # Read-only system loader directories only; no broad host root,
        # user project, private source, sockets or network sharing.
        for d in ('/usr','/lib','/lib64'):
            if Path(d).is_dir():argv+=['--ro-bind',d,d]
        argv+=['--proc','/proc','--dev','/dev',true]
        probes['bubblewrap_strict']=_run(argv)
    else:probes['bubblewrap_strict']=dict(status='UNAVAILABLE',exit_code=None,detail='existing bubblewrap or no-op executable absent')
    if Path('/usr/bin/unshare').is_file() and Path(true).is_file():
        probes['unshare_namespace_only']=_run(['/usr/bin/unshare','--user','--map-current-user','--mount','--net','--pid','--fork','--kill-child','--propagation','private',true])
    else:probes['unshare_namespace_only']=dict(status='UNAVAILABLE',exit_code=None,detail='existing unshare or no-op executable absent')
    return dict(base,probes=probes,waitid=all(hasattr(os,k) for k in ('waitid','WNOWAIT','WEXITED','WNOHANG','killpg')),
                reason='Linux worker not implemented/verified; namespace-only success is not a file-isolation or actual stage proof. Parallel execution remains disabled.')

if __name__=='__main__':print(json.dumps(inspect_linux(),sort_keys=True,indent=2))
