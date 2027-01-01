"""Explicit signed launch front door for a complete production graph.

Never grants permission, signs, enrolls tools, releases, or treats structural
inventory as a gate verdict. All actual execution remains in studio/run.py.
"""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import production_contract as PC,media_authority as MA,signer as SG
import run as R,policy as PL,gateset as GS
from manifest import Manifest

def need(ok,why):
    if not ok:raise ValueError(why)

def pinned(path,pin,home=None):
    p=Path(path).absolute()
    need(p.is_file() and not p.is_symlink() and p.resolve(strict=True)==p,'exact local regular file required')
    if home is not None:need(p.is_relative_to(home),'scope file must remain within this project')
    raw=p.read_bytes()
    need(PC.hash_ok(pin) and PC.sha(raw)==pin,'independent file pin mismatch')
    return p,raw

def _pinned_inputs(project,project_sha,scope,scope_sha,out,authorization,authorization_sha,tools=None,tools_sha=None):
    p,raw=pinned(project,project_sha);home=p.parent
    _,sraw=pinned(scope,scope_sha,home)
    _,araw=pinned(authorization,authorization_sha,home);doc=PC.strict(araw)
    need((tools is None)==(tools_sha is None),'tool document and independent pin must be supplied together')
    pins=PC.strict(pinned(tools,tools_sha,home)[1]) if tools is not None else None
    target=Path(out).absolute()
    need(target.is_dir() and not target.is_symlink() and target.resolve(strict=True)==target and target.is_relative_to(home) and target!=home,'existing dedicated local project output required')
    P,actual_home,actual_target=R.load(p,target,project_sha)
    need(P.get('render_mode') in ('bloodshot','optical','ordinary-prop') and PC.strict(sraw).get('render_mode')==P['render_mode'],'explicit exact production render profile is mandatory before launch')
    need(P==PC.strict(raw) and actual_home==home and actual_target==target,'project identity changed during validation')
    return p,raw,sraw,doc,pins,target,P,home

def preflight(project,project_sha,scope,scope_sha,out,authorization,authorization_sha,tools=None,tools_sha=None):
    p,raw,sraw,doc,pins,target,P,home=_pinned_inputs(project,project_sha,scope,scope_sha,out,authorization,authorization_sha,tools,tools_sha)
    contract=PC.examine(raw,sraw,scope_sha,policy=PL.POLICY,routes=GS.ROUTES,root=R.R,home=home)
    from studio import character_raster_scope as CRS
    replay=CRS.needs_replay(contract)
    if replay:
        CRS._roster(P,PC.scope_data(sraw,scope_sha,raw,P),contract)
    else:
        need(contract['shape_complete'] and contract['contract'] is not None,'incomplete canonical production inventory; inspect production contract first')
    # A full inventory identifies the work, not permission to start it.
    # The normal runner verifies every signed stage and rechecks every gate.
    mp=target/'manifest.json'
    need(mp.is_file() and not mp.is_symlink() and mp.resolve()==mp,'prepare and independently sign this exact source root first')
    m=Manifest(mp,project=P['name'],trust=SG.PINNED)
    grant=MA.verify(m,P,raw,doc,pins,R.coordinator_mode,R.MEDIA_MODES)
    if replay:
        expected=CRS.frontier(raw,sraw,scope_sha,P,R.R,home,PL.POLICY,GS.ROUTES,grant)
        initial=(SG.digest(m.source_scope()),m.d['source']['event'])
        proof,code=R.run(p,target,quiet=True,release=None,dag=None,approved_media=True,mux_tools=pins,
                         media_authorization=doc,expected_project_sha=project_sha,
                         _character_inventory_scope=(sraw,scope_sha))
        CRS.require_replayed(proof,code,expected)
        live=Manifest(mp,project=P['name'],trust=SG.PINNED)
        need(initial==(SG.digest(live.source_scope()),live.d['source']['event']) and live.source_ok()
             and grant==MA.verify(live,P,raw,doc,pins,R.coordinator_mode,R.MEDIA_MODES),
             'changed registered source or grant during character inventory replay')
        with MA.scope(doc,raw,pins,R.coordinator_mode,R.MEDIA_MODES,p):
            contract=PC.examine(raw,sraw,scope_sha,policy=PL.POLICY,routes=GS.ROUTES,root=R.R,
                                home=home,current_manifest=live)
        need(contract['shape_complete'] and contract['contract'] is not None and not CRS.needs_replay(contract),
             'current actor inventory, receipts and gates required before launch')
        last=Manifest(mp,project=P['name'],trust=SG.PINNED)
        need(initial==(SG.digest(last.source_scope()),last.d['source']['event']) and last.source_ok()
             and last.d==live.d and pinned(scope,scope_sha,home)[1]==sraw
             and PC.strict(pinned(authorization,authorization_sha,home)[1])==doc,
             'character source or launch scope changed during proof')
    need(p.read_bytes()==raw,'project changed during launch preparation')
    return p,target,doc,pins,contract,grant

def launch(project,project_sha,scope,scope_sha,out,authorization,authorization_sha,tools=None,tools_sha=None):
    p,target,doc,pins,contract,grant=preflight(project,project_sha,scope,scope_sha,out,authorization,authorization_sha,tools,tools_sha)
    # No release flag, arbitrary command, alternative context, or automatic
    # grant. Recheck exact signed source, project and stage scope in the runner.
    rep,code=R.run(p,target,quiet=True,release=None,dag=None,approved_media=True,mux_tools=pins,media_authorization=doc,expected_project_sha=project_sha)
    need(rep.get('released') is None,'unexpected release result')
    return dict(format='production-launch-result-1',project_sha256=project_sha,scope_sha256=scope_sha,contract_sha256=contract['contract_sha256'],authorized_stages=grant['stages'],structural_holds=contract['holds'],runner_exit=code,runner_release=rep.get('release'),stages=rep.get('stages',[]),production_ready=False,authority='NO_RELEASE_OR_PLAYBACK_CERTIFICATION')

def blank_inventory(project,project_sha,scope,scope_sha,out,authorization,authorization_sha,tools=None,tools_sha=None):
    """Replay-only inventory for an otherwise complete absent-actor proposal.

    Never use a previous report, enable a producer, generate media or
    release. The actual ordinary runner must refresh current scoped gates.
    """
    from studio import blank_cel_contract as BC
    p,raw,sraw,doc,pins,target,P,home=_pinned_inputs(project,project_sha,scope,scope_sha,out,authorization,authorization_sha,tools,tools_sha)
    mp=target/'manifest.json'
    need(mp.is_file() and not mp.is_symlink() and mp.resolve()==mp,'prepare and independently sign exact existing source root before replay')
    m=Manifest(mp,project=P['name'],trust=SG.PINNED)
    grant=MA.verify(m,P,raw,doc,pins,R.coordinator_mode,R.MEDIA_MODES)
    frontier=BC.frontier(raw,sraw,scope_sha,P,R.R,home,PL.POLICY,GS.ROUTES,grant)
    initial_scope=SG.digest(m.source_scope());initial_event=m.d['source']['event']
    need(p.read_bytes()==raw,'project changed before replay')
    rep,code=R.run(p,target,quiet=True,release=None,dag=None,approved_media=True,mux_tools=pins,media_authorization=doc,expected_project_sha=project_sha,_blank_inventory_scope=(sraw,scope_sha))
    need(rep.get('frontier_complete') is True and rep.get('producer_invoked') is False and rep.get('blank_inventory_replay') is True and rep.get('released') is None and rep.get('release',{}).get('blocked') is True,'current exact blank inventory frontier did not replay; missing, stale or failed stages held')
    need({s['stage'] for s in rep['stages']}==set(frontier) and all(s['state'] in ('CURRENT','REGISTERED') for s in rep['stages']),'foreign/incomplete ordinary replay frontier')
    m=Manifest(mp,project=P['name'],trust=SG.PINNED)
    need(SG.digest(m.source_scope())==initial_scope and m.d['source']['event']==initial_event and m.source_ok() and p.read_bytes()==raw,'source or project changed during blank evidence replay')
    # Reverify the exact fresh signed grant; R.run scope exited normally.
    # Only its own current same-process witnesses can satisfy BC.proof.
    MA.verify(m,P,raw,doc,pins,R.coordinator_mode,R.MEDIA_MODES)
    with MA.scope(doc,raw,pins,R.coordinator_mode,R.MEDIA_MODES,p):
        current=PC.examine(raw,sraw,scope_sha,policy=PL.POLICY,routes=GS.ROUTES,root=R.R,home=home,current_manifest=m)
    need(current['shape_complete'] and current['contract'] is not None and current.get('current_blank_cel_scope'),'actual complete current blank-only source and independent zero RGBA evidence not proved')
    last=Manifest(mp,project=P['name'],trust=SG.PINNED)
    need(p.read_bytes()==raw and last.source_ok() and SG.digest(last.source_scope())==initial_scope and last.d['source']['event']==initial_event,'source or project changed after current proof')
    return dict(format='blank-cel-inventory-replay-1',project_sha256=project_sha,scope_sha256=scope_sha,contract_sha256=current['contract_sha256'],
                current_blank_cel_scope=current['current_blank_cel_scope'],authorized_stages=grant['stages'],replayed_stages=rep['stages'],runner_exit=code,structural_holds=current['holds'],production_ready=False,release_authorized=False,producer_invoked=False,authority='CURRENT_BOUND_INVENTORY_ONLY_NO_MEDIA_PRODUCER_OR_RELEASE')

def main(argv=None):
    a=argparse.ArgumentParser(description=__doc__)
    for k in ('project','project-sha256','scope','scope-sha256','out','authorization','authorization-sha256'):a.add_argument('--'+k,required=True)
    a.add_argument('--tool-pins');a.add_argument('--tool-pins-sha256');a.add_argument('--blank-inventory-replay',action='store_true',help='replay only exact current authorized blank-cel source frontier; never invoke a producer or release')
    n=a.parse_args(argv)
    try:
        result=(blank_inventory if n.blank_inventory_replay else launch)(n.project,n.project_sha256,n.scope,n.scope_sha256,n.out,n.authorization,n.authorization_sha256,n.tool_pins,n.tool_pins_sha256)
        print(json.dumps(result,indent=1));return 0 if n.blank_inventory_replay else result['runner_exit']
    except (ValueError,OSError,KeyError,TypeError,R.Invalid) as e:
        print(json.dumps(dict(status='BLOCKED',reason=str(e)[:300],production_ready=False,release_authorized=False)),file=sys.stderr);return 3
if __name__=='__main__':raise SystemExit(main())
