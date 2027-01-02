"""One command to run the exact already-authorized chapter and compose its next work.

No full inventory is required merely to advance setup. Actual source reads
and workers retain the ordinary runner's exact signed scope. The resulting
next project is a declaration, not an authorization or a production release.
"""
import argparse,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import production_launch as L,production_contract as PC,run as R

_PLAIN=re.compile(r'[A-Za-z0-9][A-Za-z0-9._ -]{0,63}')
_CODES=frozenset((
    'MEDIA_AUTHORITY_BLOCKED','CHAPTER_ADVANCE_NOT_RELEASE','WHOLE SOURCE RELEASE HELD',
    'NOT AUTHORISED','LINEAGE FAIL','LINEAGE NEEDS REVIEW','UNKNOWN KIND','NO REQUIREMENTS',
    'UNREGISTERED','MISSING FILE','CHANGED','RECORD CHANGED','DRAFT','STALE INPUT',
    'NOT BUILT','STALE VERDICT','NO VERDICT','UNSIGNED','BAD SIGNATURE','OWNER PLAYBACK SCOPE',
    'FAIL','NO EVIDENCE','NOT APPLICABLE','NEEDS REVIEW','UNVERIFIED','RECORD DIFFERS','CYCLE'))

def blocked_stages(project,rows):
    """Only the pinned declarations supply stage identity and department."""
    stages=project['stages']
    by_id={s['id']:s for s in stages}
    L.need(len(by_id)==len(stages),'ambiguous stage roster')
    seen=set()
    blocked=[]
    for row in rows:
        sid,state=row['stage'],row['state']
        L.need(sid in by_id and sid not in seen and state in ('CURRENT','REGISTERED','RAN','FAILED','BLOCKED'),
               'unknown, duplicate or incomplete runner stage')
        seen.add(sid)
        if state in ('FAILED','BLOCKED'):
            dept=by_id[sid].get('department')
            L.need(_PLAIN.fullmatch(sid) and (dept is None or _PLAIN.fullmatch(dept)),
                   'invalid runner stage or department')
            blocked.append(dict(stage=sid,department=dept,state=state))
    return blocked

def _report(raw,project_sha,rep,code):
    """Exclude private paths, artifact names, evidence, diagnostics and worker messages."""
    release=rep.get('release') or {}
    L.need(rep.get('released') is None and release.get('blocked',True) is True,
           'unexpected release from chapter advance')
    rows=rep.get('stages',[])
    blocked=blocked_stages(PC.strict(raw),rows) if rows else []
    gates={g for names in R.PL.POLICY['gates'].values() if isinstance(names,dict) for g in names}
    problems=[]
    for row in release.get('problems',[]):
        reason,gate=row.get('code'),row.get('gate')
        if type(reason) is not str or reason not in _CODES:
            reason='OTHER_GATE_PROBLEM'
        if gate is not None and (type(gate) is not str or gate not in gates):
            gate='OTHER_GATE'
        problem=dict(code=reason,gate=gate)
        source_hold='prepare and sign the exact current project source before requesting media'
        if reason=='MEDIA_AUTHORITY_BLOCKED' and row.get('detail')==source_hold:
            problem['detail']=source_hold
        problems.append(problem)
    step=rep.get('chapter_continuation')
    if step is not None and 'review' in step:
        L.need(step.get('next_project') is None and step.get('status')=='HELD'
               and step.get('execution_authorized') is step.get('provider_authorized')
               is step.get('production_ready') is step.get('release_authorized') is False,
               'unexpected authority or project in review reply')
    if step and step.get('next_project') is not None and (
            blocked or code not in (0,3) or release.get('source_authorised') is not True or not rows
            or [r['stage'] for r in rows]!=[s['id'] for s in PC.strict(raw)['stages']]):
        # A failed run cannot supply a successor, even as a proposed graph.
        step=None
    return dict(format='chapter-advance-entry-1',project_sha256=project_sha,runner_exit=code,
                continuation=step,blocked_stages=blocked,production_ready=False,release_authorized=False,
                release=dict(blocked=True,source_authorised=release.get('source_authorised') is True,
                             problems=problems))

def advance(project,project_sha,out,authorization,authorization_sha,tool_pins=None,tool_pins_sha256=None,*,review_request=None,review_ref=None):
    p,raw=L.pinned(project,project_sha);home=p.parent
    _,auth=L.pinned(authorization,authorization_sha,home)
    doc=PC.strict(auth)
    L.need((tool_pins is None)==(tool_pins_sha256 is None),'tool document and independent pin must be supplied together')
    tools=PC.strict(L.pinned(tool_pins,tool_pins_sha256,home)[1]) if tool_pins is not None else None
    target=Path(out).absolute()
    L.need(target.is_dir() and not target.is_symlink() and target.resolve(strict=True)==target and target.is_relative_to(home) and target!=home,'existing dedicated project output required')
    rep,code=R.run(p,target,quiet=True,release=None,dag=None,approved_media=True,mux_tools=tools,media_authorization=doc,expected_project_sha=project_sha,chapter_continuation=True,review_request=review_request,review_ref=review_ref)
    return _report(raw,project_sha,rep,code)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('project','project-sha256','out','authorization','authorization-sha256'):p.add_argument('--'+k,required=True)
    p.add_argument('--tool-pins');p.add_argument('--tool-pins-sha256')
    p.add_argument('--review-request');p.add_argument('--review-request-sha256');n=p.parse_args(argv)
    try:
        L.need((n.review_request is None)==(n.review_request_sha256 is None),'review assignment and independent pin required together')
        request=None
        if n.review_request is not None:
            request=(n.review_request,n.review_request_sha256)
        row=advance(n.project,n.project_sha256,n.out,n.authorization,n.authorization_sha256,n.tool_pins,n.tool_pins_sha256,review_ref=request)
        print(json.dumps(row,indent=2));return row['runner_exit']
    except (ValueError,OSError,KeyError,TypeError) as e:
        print(json.dumps(dict(status='HELD',reason=str(e)[:300],production_ready=False,release_authorized=False)),file=sys.stderr);return 3
if __name__=='__main__':raise SystemExit(main())
