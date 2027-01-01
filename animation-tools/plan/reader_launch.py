"""Local two-reader command bridge for plan/readings.py; no built-in AI provider.

Use trusted, independently pinned source bytes and command config bytes. BOTH
commands get identical request bytes on stdin and produce story-reading-1 JSON
on stdout. Neither sees the other's response via this bridge. Each invocation
runs without a shell in a fresh private cwd, sanitized environment, with pinned
executable/script files, bounded attempts/output/time. Commands run serially
by default (no concurrent load). A process under the same OS account could
discover private files or communicate independently: this is isolation by
protocol, not an OS sandbox or proof of independent reasoning.

A successful pair is registered privately before either is opened for comparison.
One atomic directory publication exposes request, both immutable response bytes,
the chained register with both registrations before any opened events, comparison
and status. A failed/timeout/invalid reader yields only a BLOCKED attempt report,
no partial response disclosure or unilateral fallback. Committed job IDs are
never replaced. A fresh job may be requested; accepted responses are never retried.
No signing, approval, deployment, rendering, or spending occurs here.

For a chapter, supply the exact enriched request object from the independently
validated series.reader_bridge package (not the outer package): --chapter-request
and --chapter-request-sha256, plus the exact request.text as source. The caller
must pin the trusted bridge output; self-seals are integrity links, not authority.
Both readers see identical whole context bytes and respond with request/context
seals plus exact coverage rows. Acknowledging registry/context records is not
visual or semantic proof. Explicit or inferred unresolved obligations block the
comparison; agreed claims still require independent review. Plain stories keep
the original request and response schema.

Command config (exact JSON keys):
 {"format":"reader-command-pair-1","version":1,"mode":"mock"|"live",
  "readers":[{"name","argv":[absolute executable, args...],
              "files":{absolute non-symlink file path:sha256},
              "timeout_seconds":integer 1..600,"attempts":integer 1..3}, ...]}
Exactly two distinct reader identities and commands. Every executable and any
absolute file argument must be pinned. Mock mode is only for trusted local mock
programs, never relabel a real provider as mock. Caller is responsible for
vetting those executables; no network sandbox is asserted. Live requires a
trusted separately supplied authorization callback over source/config hashes,
and explicit live authorization; CLI deliberately has no live execution path.
An authorization callback must verify actual owner approval and cost controls
externally; this module cannot enforce provider API budgets or verify billing.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import resource
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

try:
    from . import readings
except ImportError:
    import readings

VERSION='reader-launch-1'
SHA=re.compile(r'[0-9a-f]{64}\Z')
ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}\Z')
MAX_OUTPUT=4*1024*1024


class LaunchError(ValueError):pass


def need(ok,why):
    if not ok:raise LaunchError(why)


def sha(raw):
    need(isinstance(raw,bytes),'exact bytes required')
    return hashlib.sha256(raw).hexdigest()


def canon(x):
    return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode('utf-8')+b'\n'


def _pairs(rows):
    out={}
    for k,v in rows:
        need(k not in out,f'duplicate JSON field {k}');out[k]=v
    return out


def _invalid(c):raise LaunchError(f'non-finite JSON constant {c}')


def parse(raw,label):
    try:return json.loads(raw.decode('utf-8'),object_pairs_hook=_pairs,parse_constant=_invalid)
    except (ValueError,UnicodeError,RecursionError) as exc:raise LaunchError(f'{label}: malformed JSON') from exc


def _pin(raw,digest,label):
    need(isinstance(digest,str) and SHA.fullmatch(digest) and sha(raw)==digest,f'{label}: independently pinned SHA-256 mismatch')


def shape(x,keys,label):
    need(type(x) is dict and set(x)==set(keys.split()),f'{label}: exact fields required')


def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='microseconds')


def _file(path,h):
    need(isinstance(path,str) and isinstance(h,str) and SHA.fullmatch(h),'pinned command file path/hash required')
    p=Path(path)
    need(p.is_absolute() and p.resolve()==p and p.is_file(),'command file must be absolute, regular and non-symlink')
    need(sha(p.read_bytes())==h,'pinned command file changed')
    return p


def config(raw):
    x=parse(raw,'config');shape(x,'format version mode readers','config')
    need(x['format']=='reader-command-pair-1' and type(x['version']) is int and x['version']==1 and x['mode'] in ('mock','live'),'unsupported launch config')
    rows=x['readers'];need(type(rows) is list and len(rows)==2,'exactly two reader configurations required')
    names=set();commands=set()
    for a in rows:
        shape(a,'name argv files timeout_seconds attempts','reader')
        name=a['name'];need(isinstance(name,str) and readings.X.name_of(name),'reader stable name required')
        normalized=readings.X.name_of(name);need(normalized not in names,'reader names must be independent');names.add(normalized)
        argv=a['argv'];need(type(argv) is list and bool(argv) and all(isinstance(v,str) and v and '\0' not in v for v in argv),'explicit argv required (no shell)')
        need(tuple(argv) not in commands,'reader command configurations must differ');commands.add(tuple(argv))
        files=a['files'];need(type(files) is dict and argv[0] in files,'executable pin required')
        for f,h in files.items():_file(f,h)
        need(os.access(argv[0],os.X_OK),'pinned executable is not executable')
        # Any absolute file arg, and every Python script argument, must be
        # explicitly pinned. Relative fixture/input paths are unavailable in cwd.
        for arg in argv[1:]:
            p=Path(arg)
            if p.is_absolute():
                need(arg in files,'absolute command argument is not a pinned file')
            elif arg.endswith(('.py','.sh','.js')):
                raise LaunchError('relative executable script argument is forbidden')
        need(type(a['timeout_seconds']) is int and 1<=a['timeout_seconds']<=600,'invalid bounded timeout')
        need(type(a['attempts']) is int and 1<=a['attempts']<=3,'invalid bounded retry count')
    return x


def _write(path,data):
    with open(path,'xb') as f:
        f.write(data);f.flush();os.fsync(f.fileno())
    os.chmod(path,0o400)


def _sync_dir(path):
    fd=os.open(path,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)


def _limits():
    # POSIX limit for this command's stdout/stderr/other file writes. This is
    # resource protection, not an OS sandbox; the caller must trust command.
    resource.setrlimit(resource.RLIMIT_FSIZE,(MAX_OUTPUT,MAX_OUTPUT))


def _validate_response(raw,text,reader,mode,chapter_request=None):
    parsed=parse(raw,'reader output')
    E=readings.load(raw,text,chapter_request)
    need(readings.X.name_of(E['reader'])==readings.X.name_of(reader['name']),'reader identity differs from configured independent reader')
    if mode=='mock':
        need(E['recorded_as']=='fixture','mock command cannot claim live reading evidence')
    else:
        need(E['recorded_as']=='live' and E['kind'] in ('person','model'),'live command returned non-live fixture')
    return E


def _run_one(reader,request_bytes,text,mode,chapter_request=None):
    receipts=[]
    for ordinal in range(1,reader['attempts']+1):
        started=time.monotonic_ns(); row=dict(reader=reader['name'],ordinal=ordinal,wall_started=utc(),status='BLOCKED',request_sha256=sha(request_bytes),command_sha256=sha(canon(reader)))
        try:
            for f,h in reader['files'].items():_file(f,h)
            with tempfile.TemporaryDirectory(prefix='private-reader-') as directory:
                d=Path(directory); os.chmod(d,0o700)
                q=d/'request.json';_write(q,request_bytes)
                output=d/'answer.json';errors=d/'stderr.txt';proc=None
                with q.open('rb') as stdin, output.open('xb') as stdout, errors.open('xb') as stderr:
                    try:
                        proc=subprocess.Popen(reader['argv'],cwd=d,env={'PATH':'/usr/bin:/bin','HOME':str(d),'TMPDIR':str(d),'PYTHONDONTWRITEBYTECODE':'1','LANG':'C.UTF-8'},
                                              stdin=stdin,stdout=stdout,stderr=stderr,start_new_session=True,preexec_fn=_limits)
                        code=proc.wait(timeout=reader['timeout_seconds']);row['exit_code']=code
                    except subprocess.TimeoutExpired:
                        if proc is not None:
                            try:os.killpg(proc.pid,signal.SIGKILL)
                            except ProcessLookupError:pass
                            proc.wait()
                        raise LaunchError('reader timed out')
                    finally:
                        # Kill any lingering subprocesses in this job's group
                        # even when the direct command returned successfully.
                        if proc is not None:
                            try:os.killpg(proc.pid,signal.SIGKILL)
                            except ProcessLookupError:pass
                need(output.stat().st_size<=MAX_OUTPUT,'reader output exceeds bound')
                answer=output.read_bytes();row['response_sha256']=sha(answer)
                need(code==0,'reader subprocess failed')
                for f,h in reader['files'].items():_file(f,h)
                _validate_response(answer,text,reader,mode,chapter_request)
            row['status']='REGISTERABLE';row['duration_ns']=time.monotonic_ns()-started;row['wall_finished']=utc();receipts.append(row)
            return answer,receipts
        except (LaunchError,readings.ReadingsError,OSError,subprocess.SubprocessError,TypeError,KeyError) as exc:
            # No raw stdout, stderr, request or full error string is exposed
            # while the other reader is still working.
            row['reason']=type(exc).__name__
            if isinstance(exc,LaunchError) and str(exc) in ('reader timed out','reader subprocess failed','reader output exceeds bound'):row['reason']=str(exc)
            row['duration_ns']=time.monotonic_ns()-started;row['wall_finished']=utc();receipts.append(row)
    return None,receipts


def launch(source_bytes, source_sha256, config_bytes, config_sha256, output_root, job_id, *, authorize_live=None, chapter_request_bytes=None, chapter_request_sha256=None):
    """Trusted pinned caller artifacts -> atomically published job directory.

    This legacy launcher runs only explicit local mock fixtures. A caller
    callback is not live authority. Live dual-reader dispatch requires the
    separate enrolled fixed provider transport, exact signed scope and billing
    guard, durable independent process/receipt evidence. The old authorize_live
    argument is accepted for compatibility but cannot invoke a provider.
    All statuses retain production_blocking=True: agreement still needs review.
    """
    _pin(source_bytes,source_sha256,'source');_pin(config_bytes,config_sha256,'command config')
    need(isinstance(job_id,str) and ID.fullmatch(job_id),'stable path-safe job id required')
    try:text=source_bytes.decode('utf-8')
    except UnicodeError as exc:raise LaunchError('source must be exact UTF-8') from exc
    c=config(config_bytes);need(bool(text.strip()),'empty source')
    request=readings.request(text);need(request['source_sha256']==source_sha256,'request source bytes changed')
    chapter_request=None
    if chapter_request_bytes is not None or chapter_request_sha256 is not None:
        _pin(chapter_request_bytes,chapter_request_sha256,'chapter request')
        chapter_request=parse(chapter_request_bytes,'chapter request')
        readings.chapter_contract(chapter_request,text)
        request=chapter_request
        request_bytes=chapter_request_bytes
    else:request_bytes=canon(request)
    root=Path(output_root).resolve();need(root.is_dir(),'explicit existing output root required')
    final=root/job_id;lock=root/('.'+job_id+'.lock')
    need(not final.exists() and not final.is_symlink(),'job already exists; no overwrite')
    try:lock.mkdir(mode=0o700)
    except FileExistsError as exc:raise LaunchError('job already locked; no concurrent overwrite') from exc
    try:
        need(not final.exists() and not final.is_symlink(),'job already exists; no overwrite')
        with tempfile.TemporaryDirectory(prefix='.'+job_id+'.private-',dir=root) as temporary:
            stage=Path(temporary)
            status=dict(format='reader-launch-status-1',version=1,launcher=VERSION,job_id=job_id,source_sha256=source_sha256,config_sha256=config_sha256,
                        request_sha256=sha(request_bytes),mode=c['mode'],status='BLOCKED',production_blocking=True,attempts=[])
            if chapter_request is not None:
                status.update(chapter_context_sha256=chapter_request['chapter_context']['context_sha256'],sealed_request_sha256=chapter_request['request_sha256'])
            authorized=(c['mode']=='mock')
            # No arbitrary caller callback may elevate mock/legacy code to
            # real provider access, even if it returns True.
            if not authorized:
                status['reason']='live provider commands require independent owner authorization and a genuinely enrolled fixed isolated reader transport; no command invoked'
            else:
                answers=[]
                for reader in c['readers']:
                    answer,receipts=_run_one(reader,request_bytes,text,c['mode'],chapter_request);status['attempts']+=receipts
                    if answer is not None:answers.append(answer)
                    # The other reader still runs independently; neither
                    # response has been written to the publication directory.
                if len(answers)!=2:
                    status['reason']='one or both readers exhausted bounded attempts; no response exposed'
                else:
                    try:
                        reg=readings.new_register(text,chapter_request)
                        for answer in answers:readings.register(reg,answer,text,chapter_request=chapter_request)
                        # Validate independence before any open event.
                        files=[readings.load(a,text,chapter_request) for a in answers]
                        problem=readings.independent(files)+readings.blind(reg,files)
                        need(not problem,'readers are not an independently registered pair')
                        for answer in answers:readings.opened(reg,sha(answer),'bridge-comparator')
                        comparison=readings.compare(text,answers,reg,chapter_request=chapter_request)
                        _write(stage/'source.txt',source_bytes);_write(stage/'request.json',request_bytes);_write(stage/'config.json',config_bytes)
                        for i,a in enumerate(answers):_write(stage/f'reading-{i+1}.json',a)
                        _write(stage/'register.json',canon(reg));_write(stage/'comparison.json',canon(comparison))
                        unresolved=comparison['reading'].get('unresolved') or ()
                        status.update(status='BLOCKED' if unresolved or comparison['disagreements'] or comparison['ungrounded'] else 'NEEDS REVIEW',
                                      reason='unresolved/disagreed reading evidence' if unresolved or comparison['disagreements'] or comparison['ungrounded'] else 'independent agreement is not approval; reviewer signature required',
                                      registered_reading_sha256=[sha(a) for a in answers],register_sha256=sha(canon(reg)),comparison_sha256=sha(canon(comparison)),
                                      unresolved=len(unresolved),disagreements=len(comparison['disagreements']),ungrounded=len(comparison['ungrounded']))
                    except (LaunchError,readings.ReadingsError,ValueError,TypeError,KeyError):
                        status['reason']='pair could not be registered/compared independently; no response exposed'
            _write(stage/'status.json',canon(status));_sync_dir(stage)
            need(not final.exists() and not final.is_symlink(),'job publication would overwrite existing artifact')
            stage.rename(final);_sync_dir(root)
        return status,final
    finally:lock.rmdir()


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',required=True,type=Path);p.add_argument('--source-sha256',required=True)
    p.add_argument('--config',required=True,type=Path);p.add_argument('--config-sha256',required=True)
    p.add_argument('--output-root',required=True,type=Path);p.add_argument('--job-id',required=True)
    p.add_argument('--chapter-request',type=Path);p.add_argument('--chapter-request-sha256')
    a=p.parse_args(argv)
    try:
        status,path=launch(a.source.read_bytes(),a.source_sha256,a.config.read_bytes(),a.config_sha256,a.output_root,a.job_id,chapter_request_bytes=a.chapter_request.read_bytes() if a.chapter_request else None,chapter_request_sha256=a.chapter_request_sha256)
        sys.stdout.buffer.write(canon(status));return 3 if status['status']=='NEEDS REVIEW' else 1
    except (LaunchError,readings.ReadingsError,OSError) as exc:
        sys.stderr.write('BLOCKED: '+str(exc)+'\n');return 2


if __name__=='__main__':raise SystemExit(main())
