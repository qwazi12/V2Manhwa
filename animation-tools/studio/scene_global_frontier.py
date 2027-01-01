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

def singleton_rows(m,selection,frontier,files,problems):
    """Only exact generated missing-singleton diagnostics, after every
    selected lane's real local reconciliation and shared policy gates are
    current and clear. Preserve original rows in the audit; not a waiver,
    no missing obligation or actual final gate is discharged.
    """
    from studio import obligations as OB,native_role_selection as NRS
    if selection.get('scope')!='whole-source-construction' or not frontier.get('frontier_complete') or frontier.get('problems') or not m.source_ok():return []
    try:
        ordered=selection['canonical_scenes'];lanes=selection['lanes'];audits=frontier['scenes'];c=selection['global_constructor']
        SRS.need(frontier['constructor']==c['constructor'] and [r['scene'] for r in lanes]==[r['scene'] for r in audits]==ordered,'different whole-source frontier scope')
        roots=set(c['selected'])
        for i in list(roots):roots|=SRS.actual_ancestors(m,i)
        sourcepin=c['source']['source'];readingpin=c['source']['reading']
        SRS.need(all(NRS.exact_pin(m,p['id'],files)==p and p['id'] in roots for p in (sourcepin,readingpin)),'stale global source/reading')
        source=SRS.read(m,sourcepin['id']);reading=SRS.read(m,readingpin['id'])
        units=[];events=[];movement=True
        for lane,audit in zip(lanes,audits):
            SRS.need(lane['plan']==audit['plan'] and lane['global_frames']==audit['global_frames'] and lane['global_native_range']==audit['global_native_range'],'foreign exact local coverage audit')
            pp=lane['plan'];SRS.need(NRS.exact_pin(m,pp['id'],files)==pp and pp['id'] in roots,'stale local plan scope')
            SRS.need(audit['frontiers'] and any(f['scope']=='local-construction' for f in audit['frontiers']) and all(not f['problems'] and NRS.exact_pin(m,f['frontier']['artifact']['id'],files)==f['frontier']['artifact'] and f['frontier']['artifact']['id'] in roots for f in audit['frontiers']),'incomplete or stale local coverage frontier')
            P=SRS.read(m,pp['id']);SRS.need(P['plan_sha256']==lane['plan_sha256'] and P['shots'],'missing actual local plan shots')
            units.extend(lane['source_units']);events.extend(lane['source_events'])
            mo=lane['roles'].get('movement')
            movement=movement and bool(mo and mo['id'] in roots and NRS.exact_pin(m,mo['id'],files)==mo)
        # Complete independently current source universe, never an inferred
        # panel/event or omitted excluded source scope.
        SRS.need(len(units)==len(set(units)) and len(events)==len(set(events)),'duplicate canonical source coverage in local lanes')
        expect=[OB.problem('NO SHOTS','plan','the plan has no shots')]
        if movement:expect.append(OB.problem('NO MOVEMENT','movement','the project has no movement data, so nothing in it can be timed'))
        for u in source['units']:
            if u['id'] in units:
                k='beat' if u.get('kind')=='sentence' else 'panel'
                expect.append(OB.problem('STORY NOT SHOWN',u['id'],f'this {k} is in the story and the plan neither shows it nor says specifically why it is left out'))
        for e in reading['events']:
            if e['id'] in events:
                expect.append(OB.problem('STORY NOT SHOWN',e['id'],f"{e.get('actor')} {e.get('verb')} ({e.get('unit')}) happens in the story, and no action of the plan answers it"))
        return [dict(raw=p,authority='NO_GLOBAL_SINGLETON_BY_DESIGN_CURRENT_ALL_LOCAL_FRONTIERS',constructor=c['constructor']) for p in problems if p in expect]
    except Exception:
        return []
