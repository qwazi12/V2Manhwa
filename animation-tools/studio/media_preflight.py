"""Prepare an unsigned future media approval scope with no codec or worker.

Registers only the exact already-declared local source/code roots, so a future
owner can review a complete source scope without a media run discovering new
code after signature. Does not grant source or media permission.
"""
import argparse,hashlib,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
from studio import media_authority as MA,production_desk as PD,signer as SG
from manifest import Manifest,sha
import run as R
def need(ok,msg):
    if not ok:raise ValueError(msg)
def prepare(project_file,project_sha,out,stage_ids):
    p=Path(project_file).resolve(strict=True);raw=p.read_bytes()
    need(MA.sha(raw)==project_sha,'project bytes differ from independently supplied pin')
    P,home,target=R.load(p,out)
    requested=MA.roster(P,stage_ids,R.coordinator_mode,R.MEDIA_MODES)
    src,codes,paths,issues=PD.actual_paths(P,home)
    # Arbitrary or unresolved command cannot be included in a ready scope.
    need(not issues,'graph has unresolved executable code, cannot prepare media scope')
    current=Manifest(target/'manifest.json',project=P['name'])
    # Prepare metadata only. Existing source input media are not copied or
    # decoded; permission and individual source/art gates remain separate.
    input_meta={}
    for st in P['stages']:
        if 'files' not in st:continue
        for f in st['files']:
            q=(R.R/f).resolve()
            ids=[i for i in src[st['id']] if paths[i][0]==q]
            need(len(ids)==1,'ambiguous local source registration')
            i=ids[0];kind=paths[i][1];draft=False;draws=None
            if kind in R.PL.POLICY.get('given',[]):
                try:draft=json.loads(q.read_text()).get('fixture') is True
                except (ValueError,AttributeError,OSError,UnicodeError):draft=False
                draws=(st.get('assets',{}).get(f) or {}).get('draws')
            input_meta[i]=(draft,draws)
    # Validate all before mutating manifest; paths and bytes pinned to current
    # file identities before any signing template can be prepared.
    h={}
    for i,(q,kind,pin) in paths.items():
        need(q.is_file() and q.resolve()==q and not q.is_symlink(),'missing or unsafe local source/code')
        h[i]=sha(q);need(pin is None or h[i]==pin,'declared source bytes differ')
        if i in current.d['artifacts']:
            a=current.d['artifacts'][i];need(a['kind']==kind and current.file(i).resolve()==q,'existing registered input identity differs')
    target.mkdir(parents=True,exist_ok=True)
    for i,(q,kind,pin) in sorted(paths.items()):
        need(sha(q)==h[i],'source/code changed during metadata preflight')
        d,draws=input_meta.get(i,(False,None));a=current.d['artifacts'].get(i)
        if not a or (a['sha256'],bool(a.get('draft')),a.get('draws'))!=(h[i],d,draws):
            current.register(i,kind,os.path.relpath(q,target),draft=d,draws=draws)
    need(p.read_bytes()==raw,'project changed during metadata preflight')
    for i,(q,_,_) in paths.items():need(sha(q)==h[i],'source/code changed after metadata registration')
    actual=current.source_scope()
    return dict(format='media-source-preflight-1',project=P['name'],project_sha256=project_sha,scope_sha256=SG.digest(actual),source_on_record=current.source_ok(),requested_stages=requested,registered_roots=len(paths),source_authorization_required=not current.source_ok(),media_authorized=False,release_authorized=False,authority='UNSIGNED_SCOPE_PREPARATION_ONLY')
def unsigned_template(project_file,project_sha,out,stage_ids,issued,expires,tools=None):
    prepared=prepare(project_file,project_sha,out,stage_ids)
    need(prepared['source_on_record'],'owner must separately sign exact current source scope; no media template until then')
    p=Path(project_file).resolve();P,_,target=R.load(p,out)
    m=Manifest(target/'manifest.json',project=P['name'],trust=SG.PINNED)
    return dict(format='unsigned-media-authorization-template-1',payload=MA.payload(m,P,p.read_bytes(),stage_ids,tools,issued,expires,R.coordinator_mode,R.MEDIA_MODES),media_authorized=False,authority='OWNER_SIGNATURE_REQUIRED_NO_STAGE_EXECUTION')
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project',required=True);p.add_argument('--project-sha256',required=True);p.add_argument('--out',required=True);p.add_argument('--stage',action='append',required=True);p.add_argument('--issued-at');p.add_argument('--expires-at');p.add_argument('--tool-pins');p.add_argument('--tool-pins-sha256')
    n=p.parse_args(argv)
    try:
        if n.issued_at or n.expires_at:
            need(n.issued_at and n.expires_at,'both exact UTC validity bounds required for unsigned template')
            tools=None
            if n.tool_pins:
                b=Path(n.tool_pins).read_bytes();need(MA.sha(b)==n.tool_pins_sha256,'independent tool pin file digest required');tools=json.loads(b)
            r=unsigned_template(n.project,n.project_sha256,n.out,n.stage,n.issued_at,n.expires_at,tools)
        else:r=prepare(n.project,n.project_sha256,n.out,n.stage)
        print(json.dumps(r,indent=1));return 0
    except (ValueError,TypeError,KeyError,OSError,R.Invalid) as e:print('REFUSED:',str(e)[:300],file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
