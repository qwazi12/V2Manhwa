"""One command to run the exact already-authorized chapter and compose its next work.

No full inventory is required merely to advance setup. Actual source reads
and workers retain the ordinary runner's exact signed scope. The resulting
next project is a declaration, not an authorization or a production release.
"""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import production_launch as L,production_contract as PC,run as R

def advance(project,project_sha,out,authorization,authorization_sha,tool_pins=None,tool_pins_sha256=None,*,review_request=None):
    p,raw=L.pinned(project,project_sha);home=p.parent
    _,auth=L.pinned(authorization,authorization_sha,home)
    doc=PC.strict(auth)
    L.need((tool_pins is None)==(tool_pins_sha256 is None),'tool document and independent pin must be supplied together')
    tools=PC.strict(L.pinned(tool_pins,tool_pins_sha256,home)[1]) if tool_pins is not None else None
    target=Path(out).absolute()
    L.need(target.is_dir() and not target.is_symlink() and target.resolve(strict=True)==target and target.is_relative_to(home) and target!=home,'existing dedicated project output required')
    rep,code=R.run(p,target,quiet=True,release=None,dag=None,approved_media=True,mux_tools=tools,media_authorization=doc,expected_project_sha=project_sha,chapter_continuation=True,review_request=review_request)
    L.need(rep.get('released') is None,'unexpected release from chapter advance')
    return dict(format='chapter-advance-entry-1',project_sha256=project_sha,runner_exit=code,continuation=rep.get('chapter_continuation'),release=rep.get('release'),production_ready=False,release_authorized=False)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('project','project-sha256','out','authorization','authorization-sha256'):p.add_argument('--'+k,required=True)
    p.add_argument('--tool-pins');p.add_argument('--tool-pins-sha256')
    p.add_argument('--review-request');p.add_argument('--review-request-sha256');n=p.parse_args(argv)
    try:
        L.need((n.review_request is None)==(n.review_request_sha256 is None),'review assignment and independent pin required together')
        request=None
        if n.review_request is not None:
            home=L.pinned(n.project,n.project_sha256)[0].parent
            request=PC.strict(L.pinned(n.review_request,n.review_request_sha256,home)[1])
            L.need(type(request) is dict,'expected a review assignment')
        row=advance(n.project,n.project_sha256,n.out,n.authorization,n.authorization_sha256,n.tool_pins,n.tool_pins_sha256,review_request=request)
        print(json.dumps(row,indent=2));return row['runner_exit']
    except (ValueError,OSError,KeyError,TypeError) as e:
        print(json.dumps(dict(status='HELD',reason=str(e)[:300],production_ready=False,release_authorized=False)),file=sys.stderr);return 3
if __name__=='__main__':raise SystemExit(main())
