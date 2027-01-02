"""Bounded automatic chapter continuation from a current ordinary runner.

Existing, signed source-stage scope is mandatory. This module never signs,
executes the newly composed graph, renders, or publishes. The next exact
project is written beside the old one so its local source paths stay intact;
a new graph requires its own exact owner authorization before execution.
"""
import hashlib,json,os,tempfile
from pathlib import Path
from motion import worker as W
from studio import media_authority as MA

FORMAT='chapter-advance-1'

def held(reason):
    return dict(format=FORMAT,status='HELD',holds=[dict(scope='chapter-advance',reason=str(reason)[:350])],next_project=None,production_ready=False,release_authorized=False,executed_next_graph=False)

def digest(b):return hashlib.sha256(b).hexdigest()

def store_next(path,project,base_sha,*,existing_only=False):
    path=Path(path).resolve(strict=True);original=path.read_bytes()
    if digest(original)!=base_sha:raise ValueError('current declared project changed')
    base=W.exact_json(original,'current declared project')
    if type(project) is not dict or type(project.get('stages')) is not list or not isinstance(base.get('stages'),list):
        raise ValueError('invalid automatic chapter proposal')
    # A continuation is append-only. It cannot silently change source,
    # command, render profile, prior stage, authorization or output.
    if {k:v for k,v in project.items() if k!='stages'}!={k:v for k,v in base.items() if k!='stages'} or project['stages'][:len(base['stages'])]!=base['stages']:
        raise ValueError('automatic chapter continuation attempted to replace an existing declaration')
    raw=W.canon(project)+b'\n';sha=digest(raw)
    # Content-address each graph in the same project directory. Never
    # concatenate an unbounded chain of previous filenames on resume.
    target=path.with_name('project.next-'+sha+'.json')
    if target.is_symlink():raise ValueError('next project path is a symlink')
    if target.exists():
        if not target.is_file() or target.read_bytes()!=raw:raise ValueError('next project digest path already has different bytes')
    elif existing_only:
        raise ValueError('Missing saved setup. Resume from the pinned entry report first.')
    else:
        tmp=None
        try:
            with tempfile.NamedTemporaryFile(dir=path.parent,prefix='.chapter-next-',delete=False) as f:
                tmp=Path(f.name);f.write(raw);f.flush();os.fsync(f.fileno())
            os.link(tmp,target)  # exclusive exact destination; no overwrite
        except FileExistsError:
            if target.is_symlink() or not target.is_file() or target.read_bytes()!=raw:raise ValueError('next project appeared with different bytes')
        finally:
            if tmp is not None:tmp.unlink(missing_ok=True)
    if path.read_bytes()!=original:raise ValueError('current project changed during continuation')
    return dict(path=str(target),sha256=sha,requires_fresh_exact_scope=True)

def setup_status(continuation):
    """Report only per-scene progress. Signed records stay in the private scope."""
    names=('lighting','environment_return_setup','prop_render_setup','prop_frame_setup')
    scenes=[z['scene'] for z in continuation.get('scenes',[])]
    if len(scenes)!=len(set(scenes)):
        raise ValueError('duplicate chapter scene in setup')
    result={}
    for name in names:
        if name not in continuation:continue
        reports=continuation[name]
        expected=set(continuation.get('department_orders',{})) if name=='prop_frame_setup' else set(scenes)
        if type(reports) is not dict or set(reports)!=expected or not expected<=set(scenes):
            raise ValueError('wrong scene roster for '+name)
        rows=result[name]={}
        for scene,r in reports.items():
            ready='CURRENT_REGISTERED_LIGHT' if name=='lighting' else 'DECLARED_NOT_APPROVED'
            if type(r) is not dict or r.get('status') not in ('HELD',ready) or r.get('production_release') is not False:
                raise ValueError('invalid chapter setup status for '+name)
            row=rows[scene]=dict(status=r['status'],production_release=False)
            if r['status']=='HELD':
                row['reason']=str(r['reason'])[:200]
            elif name!='lighting':
                for k in ('declaration_count','reused'):
                    if type(r[k]) is not int or r[k]<0:raise ValueError('invalid declaration count')
                    row[k]=r[k]
                if name=='environment_return_setup':
                    roles=r['roles']
                    groups=('environment_observations','background_plates','environment_props')
                    singleton=('background_catalog','background_requests','background_observation')
                    if set(roles)!=set(groups+singleton) or any(type(roles[k]) is not list for k in groups):
                        raise ValueError('invalid environment return roles')
                    ids=[roles[k] for k in singleton]+[i for k in groups for i in roles[k]]
                    if (not roles['environment_observations'] or not roles['background_plates']
                            or not all(type(i) is str and i for i in ids) or len(ids)!=len(set(ids))
                            or len(ids)>row['declaration_count']+row['reused']):
                        raise ValueError('inconsistent environment return declarations')
                    for k in groups:row[k]=len(roles[k])
                    continue
                if name=='prop_render_setup':
                    if type(r['roles']) is not dict:raise ValueError('invalid prop role map')
                    ids=list(r['roles'].values())
                else:ids=r['acquisitions']
                if type(ids) is not list or not ids or len(ids)!=len(set(ids)) or len(ids)!=row['declaration_count']+row['reused']:
                    raise ValueError('inconsistent chapter setup declarations')
    return result


def after_run(m,P,home,project_path,base_sha,stages):
    """Called only inside RUN's current signed MA scope and live witnesses."""
    from studio import typed_layout_discovery as TLD
    if TLD.applies(P):return TLD.after_run(m,P,home,project_path,base_sha,stages)
    from studio import typed_return_requests as TR
    if TR.applies(P):return TR.after_run(m,P,home,project_path,base_sha,stages)
    from studio import typed_actor_requests as TA
    actor=TA.after_run(m,P,home,project_path,base_sha,stages)
    if actor is not None:return actor
    from studio import typed_metric_discovery as TMD
    if TMD.applies(P):return TMD.after_run(m,P,home,project_path,base_sha,stages)
    from series import chapter_scene_asset_source as C
    work=[(s,o) for s in P['stages'] for o in s.get('makes',[]) if o.get('kind')==C.WORK and s.get('run')==['{py}',C.WORKER,C.WORK]]
    if len(work)!=1:return held('exactly one canonical chapter source work stage required')
    s,o=work[0]
    row=[r for r in stages if r['stage']==s['id']]
    if len(row)!=1 or row[0]['state'] not in ('RAN','CURRENT') or o['id'] not in row[0]['makes']:return held('current canonical chapter source work has not passed its ordinary stage')
    if not m.source_ok():return held('current independently signed source is required')
    try:
        # The planner itself additionally requires actual fresh per-role
        # receipts/gates. No live private metadata is read outside this scope.
        with MA.stage_scope(m,P,C.WORK,o):
            from studio.chapter_registered_continuation import continuation_registered
            out=continuation_registered(m,P,home)
        if type(out) is not dict or out.get('production_release') is not False or out.get('can_execute') is not False:return held('invalid non-authorizing continuation result')
        q=out.get('requests',[]);hs=out.get('holds',[]);design=out.get('design_work',[])
        if any(type(x) is not list for x in (q,hs,design)):return held('invalid continuation work-order roster')
        # Preserve the current roster even if missing tools or independent
        # evidence prevent adding stages. A declaration grants no authority.
        result=dict(format=FORMAT,holds=hs,design_work=design,provider_authorized=False,
                    production_ready=False,release_authorized=False,executed_next_graph=False)
        from studio import character_orders as CO
        result['department_orders']=out.get('department_orders',{})
        result['preview_stage_setup']=out.get('preview_stage_setup',{})
        result.update(setup_status(out))
        if result['department_orders']:
            from studio import department_stage_requests as DS
            result['department_stage_setup']=DS.registered(P,home,out)
        result['character_work']=CO.chapter(design,out.get('production_profile'),P['fps'])
        if not q:return dict(result,status='HELD' if hs else 'NO_NEW_DECLARATIONS',next_project=None)
        next_project=store_next(project_path,out['project'],base_sha)
        return dict(result,status='NEXT_EXACT_GRAPH_PREPARED_NOT_EXECUTED',request_count=len(q),next_project=next_project)
    except (MA.Refused,ValueError,TypeError,KeyError,OSError,ImportError) as e:return held(e)
