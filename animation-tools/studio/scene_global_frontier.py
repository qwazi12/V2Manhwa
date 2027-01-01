"""Independent existing local OBL reconciliation on exact selected frontier.

No synthetic plan/film, no future composition acceptance. Current producer
receipts, current source scope, and actual machine/human witnesses remain
mandatory. Diagnostics preserve each scene and every raw global row.
"""
from collections import Counter
from studio import scene_production_roles as SRS

def reconcile(m,project,root,policy,selection,registry,witness,raw_global,files):
    from studio import obligations as OB
    import gateset as GS
    result=dict(authority='CURRENT_WHOLE_SOURCE_CONSTRUCTOR_FRONTIER_ONLY',constructor=selection['global_constructor']['constructor'],scenes=[],raw_global_findings=list(raw_global),global_composition_verified=False,production_release=False,frontier_complete=False)
    problems=[]
    try:
        rows=SRS.constructor_frontiers(m,project,selection,files)
        active=witness or GS.witness(m)
        selected=selection['global_constructor']['selected']
        # Every shared and local selected input and its guard closure retains
        # actual source/gate/lineage standing through the ordinary runner.
        problems.extend(m.problems(selected,policy))
        problems.extend(m.unwitnessed(selected,policy,active))
        for lane in rows:
            local=[]
            for f in lane['frontiers']:
                i=f['artifact']['id'];far={i}|m._all_upstream(i)
                p,r=OB.run_problems(m,project,root,policy,inputs=sorted(far),registry=registry,witness=active,construction=f['mode'],direct_inputs=f['direct_inputs'],direct_guards=f['direct_guards'],stage_id=f['constructor'])
                scope=(r or {}).get('native_role_selection',{})
                if scope.get('scope')=='local-construction':
                    SRS.need(scope['scene']==lane['scene'] and scope['roles']['plan']==lane['plan']['id'],'independent local coverage returned a foreign plan/scene')
                elif scope.get('scope')=='pre-local-construction':
                    SRS.need(lane['plan']['id'] not in far,'ordinary plan frontier did not reconcile its exact local scene')
                else:
                    p=list(p)+[dict(code='COVERAGE FRONTIER HOLD',artifact=i,gate='coverage',detail='independent exact local coverage scope missing')]
                # Scope-local full reconciliation result may explicitly
                # owe future output; those are not a PASS or a release.
                local.append(dict(frontier=f,scope=scope.get('scope'),verdict=(r or {}).get('verdict'),obligation_states=dict(Counter(o['state'] for o in (r or {}).get('obligations',[]))),problems=p))
                problems.extend(dict(x,scene=lane['scene'],frontier=i) for x in p)
            result['scenes'].append(dict(scene=lane['scene'],plan=lane['plan'],global_frames=lane['global_frames'],global_native_range=lane['global_native_range'],frontiers=local))
        # Unbound or stale raw adverse findings cannot be moved out of the
        # entire source scope; do not fabricate a local attachment for them.
        for f in raw_global:
            if SRS.current_finding_artifact(m,f) is None and f.get('verdict')!='PASS':
                problems.append(dict(code='COVERAGE FRONTIER HOLD',artifact='whole-source',gate='coverage',detail='unbound or stale global adverse finding '+str(f.get('rule'))))
        result['frontier_complete']=len(result['scenes'])==len(selection['canonical_scenes']) and not problems
    except Exception as e:
        problems.append(dict(code='COVERAGE FRONTIER HOLD',artifact='whole-source',gate='coverage',detail=str(e)[:240]))
    result['problems']=problems
    return result
