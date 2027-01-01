"""Discover the approved typed cast before advance-chapter has metric work.

Reuse the source-first continuation and the layout receipt checks. Decode only
source/work, owner intent and adoption JSON. No asset worker or new authority.
"""
import os
from pathlib import Path

from manifest import Blocked, Manifest
from studio import typed_layout_discovery as D, typed_metric_requests as TM

A, SAS, SI, P, SP, RUN = TM.A, TM.SAS, TM.SI, TM.P, TM.SP, TM.RUN
CA, MA, CEL, W, need = D.CA, D.MA, D.CEL, D.W, SP.need


def applies(project):
    return (type(project.get('source')) is dict and project['source'].get('origin')==SAS.OS.ORIGIN
            and not D.applies(project)
            and any(o.get('kind')==SAS.WORK for s in project['stages'] for o in s.get('makes',[])))


def selection(graph):
    """Find all predecessors including the articulation and prop review chains.

    TM.continuation replays the source roster, current actor identities, poses,
    reader bindings and exact reuse of any already-declared intrinsic stages.
    """
    by,out,_,anc,selected,guards = graph
    owners = {o['id']:s for s,items in out.items() for o in items}
    def hits(kind,mode):
        found = []
        for sid,items in out.items():
            for o in items:
                if o['kind']!=kind:
                    continue
                # A separate global-plan intent may coexist with the scene intent.
                if mode==SI.MODE and RUN.coordinator_mode(by[sid])!=mode:
                    continue
                need(len(items)==1 and not by[sid].get('diagnostic') and not guards[sid]
                     and RUN.coordinator_mode(by[sid])==mode, 'wrong typed producer for '+kind)
                found.append(o['id'])
        return found

    def one(kind,mode):
        result = hits(kind,mode)
        need(len(result)==1,'one exact '+kind+' required')
        return result[0]

    authority,work,intent = one(SAS.SOURCE,SAS.SOURCE),one(SAS.WORK,SAS.WORK),one(A.OA.KIND,SI.MODE)
    need(list(selected[owners[work]])==[authority] and {authority,work}<=selected[owners[intent]].keys(),
         'typed work or owner intent does not select the current source')
    adopted = hits(A.DA.ADOPT_KIND,A.DA.ADOPT_KIND)
    finals = hits(A.AP.FINAL,A.AP.FINAL_MODE)
    need(adopted and len(adopted)==len(finals),'one final articulation for every adopted actor required')
    def pair(i):
        edges = selected[owners[i]]
        roles = [j for j,(_,o) in edges.items() if o['kind'] in ('character-sheet','skeleton')]
        need(len(roles)==2 and len({edges[j][1]['kind'] for j in roles})==2,'sheet and rig required')
        return frozenset(roles)
    pairs = {pair(i) for i in adopted}
    need(len(pairs)==len(adopted) and pairs=={pair(i) for i in finals},'foreign or repeated articulation')
    recipes = []
    for i in adopted:
        parents = [s for s,o in selected[owners[i]].values() if o['kind']==A.DA.RECIPE_KIND]
        need(len(parents)==1 and RUN.coordinator_mode(by[parents[0]])==A.DA.RECIPE_KIND
             and parents[0] not in recipes, 'one distinct approved recipe required per adoption')
        recipes.extend(parents)

    review,prop = hits(P.REVIEW,P.REVIEW),hits(P.BIND,P.BIND)
    need(len(review)==len(prop)<=1,'one complete prop review and binding required when present')
    if prop:
        edges = selected[owners[review[0]]]
        need(work in edges and P.roles(P.REVIEW,(o['kind'] for _,o in edges.values()))
             and all(o.get('source') for i,(_,o) in edges.items() if i!=work)
             and list(selected[owners[prop[0]]])==review,'foreign prop work, geometry or review')
    actor,combined = hits(A.KIND,A.MODE),hits(SP.I.KIND,SP.I.MODE)
    need(len(combined)<=len(actor)<=1,'ambiguous or incomplete intrinsic declaration')
    fields = dict(source_authority=authority,source_work=work,owner_intent=intent,adoptions=adopted)
    ids = [authority,work,intent,*adopted,*finals,*prop,*actor,*combined]
    sids = {owners[i] for i in ids}
    return fields,ids,sids.union(*(anc[s] for s in sids)),recipes


def _plan(m,project,home,fields,ids,pins,read):
    """Form the existing planner packet from the exact replayed JSON bytes."""
    def envelope(i):
        raw = read(i)
        need(W.sha(raw)==pins[i]['sha256'],'registered typed metadata changed')
        return dict(pin=pins[i],raw=raw)
    inputs = {k:envelope(i) for k,i in fields.items() if k!='adoptions'}
    inputs['adoptions'] = [envelope(i) for i in fields['adoptions']]
    _,work = SP.document(inputs['source_work'],SAS.WORK,pins)
    need(any(j['subject']['kind']=='prop' for j in work['jobs'])==
         any(pins[i]['kind']==P.BIND for i in ids),'source prop roster and approved binding differ')
    plan = SP.from_manifest(m,project,home,inputs)
    requests = plan['requests']
    need(plan.get('project') is not None and D.applies(plan['project'])
         and requests and tuple(r['mode'] for r in requests)==TM.MODES[-len(requests):]
         and all(plan.get(k) is False for k in ('can_execute','production_release','media_authorized',
                                                'actual_source_grant_verified','provider_authorized')),
         'complete non-authorizing typed metric continuation required')
    return plan


def after_run(m,project,home,project_path,base_sha,stages):
    """Called within RUN's live owner-signed session before a metric stage exists."""
    phase = 'current signed original source and exact private actor scope required'
    try:
        need(applies(project) and type(m) is Manifest and m.project==project['name']
             and Path(m.trust).resolve()==Path(MA.SG.PINNED).resolve(),phase)
        phase = 'typed source work, owner intent, exact adopted cast, articulation and prop evidence required'
        graph = TM.PC.project_structure(project,RUN.PL.POLICY,SP.ROOT,Path(home).resolve())
        fields,ids,sids,recipes = selection(graph)
        from studio import typed_prop_requests as TPR
        TPR.verify_selection(graph,fields['source_work'])
        # The four metadata roles are ordinary, non-media stages. Verify
        # every selected recipe and the full private ancestry against the
        # same live grant. Never claim a future metric stage scope.
        phase = 'current signed original source and approved source actor recipes required'
        def scope():
            grants = [MA.require(m,project,A.DA.RECIPE_KIND,graph[0][s]['makes']) for s in recipes]
            need(all(g==grants[0] for g in grants) and grants[0]['project_sha256']==base_sha and m.source_ok()
                 and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,phase)
            return grants[0]
        grant = scope()
        phase = 'all typed metric ancestors must be current in this run and within the signed private roster'
        D._roster(graph,sids,stages,grant)
        pins,products,owners = D._records_for(graph,sids,ids,m.d['artifacts'],m.d['source'])
        def replay():
            need(scope()==grant and all(D.LN.proven(m,i,graph[0][owners[i][0]]) for i in products),phase)
            CEL.approved(None,m,ids)
            need(A.DA.approved_live(m,fields['source_authority'],'source-context')
                 and A.DA.approved_live(m,fields['source_work'],'source-design-work')
                 and A.OA.authorized(m,fields['owner_intent'])
                 and all(A.DA.approved_live(m,i,'design-adoption') for i in fields['adoptions']),phase)
        phase = 'current producer receipts, owner choices and independent same-run approvals required'
        replay()
        phase = 'typed actor metadata, reader pins, prop evidence or source event incomplete or inconsistent'
        def read(i):
            SP.exact_pin(pins,CEL.pin(m.d['artifacts'][i]))
            path = Path(os.path.abspath(m.file(i)))
            need(not RUN.media_stage(graph[0][owners[i][0]]) and path.suffix.lower()=='.json'
                 and path.is_relative_to(Path(m.root).resolve()) and path.resolve(strict=True)==path,phase)
            return W.regular(str(path),'current typed metric predecessor metadata',capture=True)[1]
        plan = _plan(m,project,home,fields,ids,pins,read)
        phase = 'current source, approvals or registrations changed during metric discovery'
        replay()
        phase = 'exact append-only typed metric proposal could not be stored'
        successor = CA.store_next(project_path,plan['project'],base_sha)
        return dict(format=CA.FORMAT,status='NEXT_EXACT_GRAPH_PREPARED_NOT_EXECUTED',
                    holds=[dict(scope='typed-metric',reason='fresh scope and independent local reviews required')],
                    request_count=len(plan['requests']),next_project=successor,
                    provider_authorized=False,production_ready=False,release_authorized=False,
                    executed_next_graph=False)
    except CEL.Hold:
        return CA.held('current independent approvals required for every typed metric predecessor')
    except (ValueError,KeyError,IndexError,TypeError,AttributeError,OSError,Blocked,RUN.Invalid):
        return CA.held(phase)
