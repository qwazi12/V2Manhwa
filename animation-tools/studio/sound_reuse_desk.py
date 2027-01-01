"""Exact metadata-only sound library desk; no audio bytes or approvals.

A prior archive remains documentary; current source rights, independent
listening, owner assignment and exact stage authorization remain mandatory.
No cloud/provider call, file write, synthesis, scheduled cue or release.
"""
import argparse,json
from studio import production_launch
from finish import sound_event_reuse as R
from manifest import Manifest
from motion import worker as W

def main(argv=None):
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--manifest',required=True);a.add_argument('--manifest-sha256',required=True);a.add_argument('--project-name',required=True)
    sub=a.add_subparsers(dest='mode',required=True)
    x=sub.add_parser('archive');x.add_argument('--reviewed-binding-id',required=True)
    x=sub.add_parser('acoustic-coverage');x.add_argument('--native-id',action='append',required=True)
    x=sub.add_parser('acoustic-perspective');x.add_argument('--native-id',action='append',required=True);x.add_argument('--camera-id',required=True);x.add_argument('--cue-id',action='append',required=True);x.add_argument('--listener-purpose',required=True)
    x=sub.add_parser('options');x.add_argument('--archive-id',required=True);x.add_argument('--native-id',action='append',required=True);x.add_argument('--current-asset-id',action='append',default=[])
    n=a.parse_args(argv)
    try:
        p,raw=production_launch.pinned(n.manifest,n.manifest_sha256)
        m=Manifest(p,n.project_name)
        R.need(m.project==n.project_name,'foreign manifest project')
        if n.mode=='archive':z=R.archive_from_reviewed(m,n.reviewed_binding_id)
        elif n.mode=='acoustic-coverage':
            from finish import source_acoustic_coverage as AC
            z=AC.work_live(m,n.native_id)
        elif n.mode=='acoustic-perspective':
            from finish import sound_acoustic_perspective as AP
            z=AP.work_live(m,n.native_id,n.camera_id,n.cue_id,n.listener_purpose)
        else:z=R.reuse_live(m,n.native_id,n.archive_id,n.current_asset_id)
        R.need(p.read_bytes()==raw,'manifest bytes changed during metadata-only work')
        print(json.dumps(dict(format='sound-reuse-desk-1',mode=n.mode,metadata=z,media_authorized=False,spend_authorized=False,release_authorized=False),indent=1));return 0
    except (ValueError,KeyError,TypeError,OSError) as e:
        print(json.dumps(dict(status='BLOCKED',reason=str(e)[:200],media_authorized=False)));return 3
if __name__=='__main__':raise SystemExit(main())
