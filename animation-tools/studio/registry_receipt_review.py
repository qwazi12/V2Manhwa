"""Read-only portability review of an independently pinned registry run.

A Git commit/hash is not an assertion that a suite ran. This verifies a
supplied receipt, complete raw log, exact named checker/suite bytes, and
current registry's own not_run decision. It NEVER enrolls/signs/imports a
receipt, writes out/receipts, runs a suite, or grants production authority.
"""
import argparse, hashlib, json, re, subprocess, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from studio import registry as REG

FORMAT='registry-receipt-review-1'
def need(ok,m):
    if not ok:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(x):return isinstance(x,str) and re.fullmatch(r'[0-9a-f]{64}',x) is not None
def pairs(items):
    out={}
    for k,v in items:
        need(k not in out,'duplicate receipt field '+k);out[k]=v
    return out
def git(root,*args):
    try:p=subprocess.run(['git','-C',str(root),*args],check=True,capture_output=True,timeout=30)
    except (OSError,subprocess.SubprocessError) as e:raise ValueError('exact local Git metadata unavailable') from e
    return p.stdout
def checkout(root):
    repo=Path(git(root,'rev-parse','--show-toplevel').decode().strip()).resolve()
    head=git(repo,'rev-parse','HEAD').decode().strip()
    typ=git(repo,'rev-parse','--show-object-format').decode().strip()
    need(typ in ('sha1','sha256'),'unsupported git object format')
    return repo,head,typ
def tree(repo,commit,files,typ):
    need(isinstance(commit,str) and re.fullmatch(r'[0-9a-f]{'+str(40 if typ=='sha1' else 64)+r'}',commit),'full exact Git commit ID required')
    need(git(repo,'rev-parse',commit+'^{commit}').decode().strip()==commit,'not an exact existing commit')
    # Only requested code closure paths. Read tree metadata, never arbitrary
    # historical source/media file content.
    out={}
    for i in range(0,len(files),100):
        result=git(repo,'ls-tree','-rz','--full-tree',commit,'--',*files[i:i+100])
        for line in result.split(b'\0'):
            if not line:continue
            hdr,path=line.split(b'\t',1);mode,kind,obj=hdr.decode().split()
            need(kind=='blob' and mode in ('100644','100755'),'untracked or nonregular code object')
            out[path.decode()]=obj
    need(set(out)==set(files),'incomplete tracked code closure in exact commit '+commit)
    return out
def verify(receipt_raw,log_raw,*,receipt_sha256,log_sha256,source_commit,root=REG.R,row,ref,suites=REG.SUITES):
    need(pin(receipt_sha256) and pin(log_sha256),'independently supplied exact receipt and complete log pins required')
    need(sha(receipt_raw)==receipt_sha256 and sha(log_raw)==log_sha256,'shared receipt/log bytes differ from supplied pins')
    try:r=json.loads(receipt_raw,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)));text=log_raw.decode('utf-8')
    except (UnicodeError,ValueError,TypeError) as e:raise ValueError('unreadable exact receipt/log') from e
    need(isinstance(r,dict) and set(r)=={'format','suite','suite_digest','checkers','python','exit','ran','log_sha256'} and r['format']=='receipt-1','unknown receipt schema')
    need(r['log_sha256']==log_sha256 and type(r['exit']) is int and r['exit']==0,'receipt does not have exact successful whole-suite log/exit')
    need(isinstance(r['suite'],str) and pin(r['suite_digest']) and isinstance(r['checkers'],dict) and all(isinstance(k,str) and (v=='' or pin(v)) for k,v in r['checkers'].items()),'invalid declared source digests')
    need(isinstance(r['ran'],list) and r['ran']==REG.tests_that_ran(text) and r['ran'],'parsed complete test roster differs')
    need(all(isinstance(t,dict) and set(t)=={'test','state'} and isinstance(t['test'],str) and t['state'] in ('ok','SKIP') for t in r['ran']),'suite has failed or malformed rows')
    need(ref in row.get('controls',[]) or ref in row.get('faults',[]),'named test not a current control/fault for this rule')
    root=Path(root).resolve();repo,head,typ=checkout(root)
    now=REG.Digests(root);why=REG.not_run(ref,row,{r['suite']:r},now,suites=suites)
    need(not why,why)
    # Exact checkout byte closure must exist in both the observed run's
    # commit and current commit. Unchanged dependency scopes are portable;
    # arbitrary unrelated edits don't bless changed dependencies.
    files=sorted(p.relative_to(repo).as_posix() for p in now.nodes)
    need(files,'no exact code closure')
    a=tree(repo,source_commit,files,typ);b=tree(repo,head,files,typ)
    for p,(digest,_) in now.nodes.items():
        raw=p.read_bytes();h=hashlib.new(typ,b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest();name=p.relative_to(repo).as_posix()
        need(sha(raw)==digest and a[name]==h==b[name],'source/current Git blob mismatch '+name)
    need(not now.changed() and checkout(root)[1]==head,'code or current checkout changed during review')
    return dict(format=FORMAT,rule=row['id'],test=ref,suite=r['suite'],source_commit=source_commit,current_commit=head,receipt_sha256=receipt_sha256,log_sha256=log_sha256,suite_digest=r['suite_digest'],checker=REG.checker_file(row),checker_digest=now[REG.checker_file(row)],tracked_closure_files=len(files),status='EXACT_PINNED_RECEIPT_AND_CODE_MATCH',run_provenance='NOT_AUTHENTICATED: pins must come from an independently observed run',production_eligible=False,authority='PORTABILITY_REVIEW_ONLY_NO_REGISTRY_IMPORT_OR_APPROVAL')
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('receipt',type=Path);p.add_argument('log',type=Path);p.add_argument('--receipt-sha256',required=True);p.add_argument('--log-sha256',required=True);p.add_argument('--source-commit',required=True);p.add_argument('--rule',required=True);p.add_argument('--test',required=True)
    x=p.parse_args(argv)
    try:
        rows,_=REG.collect();hits=[r for r in rows if r['id']==x.rule];need(len(hits)==1,'unknown current rule')
        print(json.dumps(verify(x.receipt.read_bytes(),x.log.read_bytes(),receipt_sha256=x.receipt_sha256,log_sha256=x.log_sha256,source_commit=x.source_commit,row=hits[0],ref=x.test),indent=2));return 0
    except (ValueError,OSError,subprocess.SubprocessError) as e:
        print(json.dumps(dict(format=FORMAT,status='HOLD',reason=str(e),production_eligible=False),indent=2));return 1
if __name__=='__main__':sys.exit(main())
