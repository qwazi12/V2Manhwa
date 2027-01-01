"""Production desk retake readback over two exact saved runner snapshots.

No stage execution or media approval. Independent current gate review remains
required, including when immutable unchanged work is reusable.
"""
import argparse,json,hashlib
from pathlib import Path
RULES='studio-retake-report-1'
def need(x,msg):
    if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,digest):
    q=Path(p);need(q.is_absolute() and q.resolve(strict=True)==q and q.is_file(),'exact local saved snapshot required')
    raw=q.read_bytes();need(sha(raw)==digest,'saved snapshot hash changed')
    return json.loads(raw)
def delta(before,after,before_report,after_report):
    need(before['project']==after['project']==before_report['project']==after_report['project'],'retake project differs')
    need(before.get('scope_id') and before['scope_id']==after.get('scope_id'),'retake is not the same immutable project instance')
    need(before['rev']<=after['rev'] and before_report['runId']!=after_report['runId'],'retake must follow a separate real saved run')
    need(before_report['manifest_rev']==before['rev'] and after_report['manifest_rev']==after['rev'],'report not tied to that exact saved manifest revision')
    old,new=before['artifacts'],after['artifacts']
    def pin(a):return (a['kind'],a['version'],a['fp'],a['sha256'],a.get('draft'))
    reused=[];changed=[];new_ids=[];removed=[]
    for i in sorted(set(old)|set(new)):
        if i not in old:new_ids.append(i)
        elif i not in new:removed.append(i)
        elif pin(old[i])==pin(new[i]):reused.append(i)
        else:
            need(new[i]['version']>old[i]['version'],'changed artifact without increasing immutable version')
            changed.append(i)
    old_stages={x['stage']:x for x in before_report['stages']};stages=[]
    for row in after_report['stages']:
        sid=row['stage'];prior=old_stages.get(sid);ids=row.get('makes',[]);state=row['state']
        if prior is None:classification='NEW_STAGE'
        elif state=='CURRENT' and ids and all(i in reused for i in ids):classification='REUSED_CURRENT_RECEIPT'
        elif state=='RAN' and any(i in changed+new_ids for i in ids):classification='RECOMPUTED'
        elif state in ('BLOCKED','FAILED','FAIL'):classification='BLOCKED_OR_FAILED'
        else:classification='SOURCE_OR_RECHECKED'
        stages.append(dict(stage=sid,state=state,classification=classification,changed_outputs=[i for i in ids if i in changed+new_ids],review_requires_current_witness=True))
    stale=[]
    for v in before.get('verdicts',[]):
        i=v.get('artifact')
        if i not in new or (v.get('version'),v.get('fp'))!=(new[i]['version'],new[i]['fp']):
            stale.append(dict(artifact=i,gate=v.get('gate'),version=v.get('version')))
    return dict(format=RULES,project=after['project'],authority='SAVED_RUN_RETAKE_READBACK_ONLY_NOT_CURRENT_APPROVAL',before_run=before_report['runId'],after_run=after_report['runId'],stages=stages,unchanged_artifacts=reused,changed_artifacts=changed,new_artifacts=new_ids,removed_artifacts=removed,stale_prior_reviews=stale,production_ready=False,release_authorized=False,after_report_release_blocked=after_report['release']['blocked'])
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for role in ('before-manifest','after-manifest','before-report','after-report'):
        p.add_argument('--'+role,required=True);p.add_argument('--'+role+'-sha256',required=True)
    n=p.parse_args(argv)
    try:
        r=[read(getattr(n,k),getattr(n,k+'_sha256')) for k in ('before_manifest','after_manifest','before_report','after_report')]
        print(json.dumps(delta(*r),indent=2));return 0
    except (KeyError,TypeError,ValueError,OSError) as e:print('REFUSED:',str(e)[:300]);return 2
if __name__=='__main__':raise SystemExit(main())
