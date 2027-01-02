"""Derive the original single-scene design inventory for the static audit.

The continuation keeps its source-first stages separate from singleton design
work. This projection is local to production_contract.examine. No stage is
approved here, and no pre-existing requirement can be removed or satisfied
by one of the new roles.
"""
from collections import Counter
from pathlib import Path

from studio import character_stage_requests as CSR, typed_design_requests as TD
from studio import typed_plan_bindings as TP

PC, SAS, SI = TD.PC, TD.SAS, TD.SI
DISPATCH = TD.DISPATCH.removeprefix('src-')


def project(project,scope,home,graph,req):
    """Called after scope_data and verify_scope, before classifying auxiliaries."""
    if (len(scope.get(TP.FIELD,()))!=1 or scope.get('render_mode')!='ordinary-prop'
            or scope.get('source_mode')!='typed-text' or scope.get('audio_mode')!='wordless'
            or scope.get('character_mode')!='native-generated'):
        return req,scope

    by,out,_,_,selected,guards = graph
    home = Path(home).resolve()
    local = TP.validate_shape(scope,project)
    PC.need(project['stages']==list(by.values()) and project['render_mode']==scope['render_mode']
            and PC.rates_of(project)==scope['rates']==list(PC.RATES),
            'different project or one-scene delivery rates')
    bound,aux = scope['bindings'],scope['auxiliary']
    ids = {SAS.SOURCE:SAS.SOURCE,SAS.WORK:SAS.WORK,SI.MODE:SI.MODE,
           DISPATCH:TD.DISPATCH,TD.JOB:TD.JOB}
    extra = set(ids.values())
    PC.need(not ids.keys() & (req.keys() | bound.keys()) and extra <= by.keys()
            and all(aux.count(i)==1 for i in extra)
            and extra.isdisjoint(local) and not any(extra.intersection(v) for v in bound.values()),
            'missing, pre-bound or reused typed source design stage')
    PC.need(bound.get('source')==[TD.STORY] and bound.get('source-normalized')==['source-normalization']
            and bound.get('reading-comparison')==['reading-normalization']
            and bound.get('original-design-choices')==[TD.CHOICE]
            and out[TD.STORY][0]['hash']==scope['source_sha256']
            and TD._home(by)==home, 'foreign original design inputs')

    # Replay the actual reader declarations, choices, character work and
    # dispatch against frozen bytes. The scene intent and the factory intent
    # share an output kind but have different producers and direct parents.
    TD._chain(by)
    work = CSR._current(scope,project['character_order_scope'])
    PC.need(not CSR._typed(project,home,work,by,out,selected,guards),
            'incomplete original source design declarations')
    rules = dict(req)
    mapped = dict(bound)
    rules[DISPATCH] = PC.Role(DISPATCH,'intake',(('data',1),),mode='source')
    mapped[DISPATCH] = [TD.DISPATCH]

    def add(role,mode,direct):
        sid = ids[role]
        params = dict(output_id=sid)
        if role==TD.JOB:
            params['scoped'] = True
        worker,dept,makes = CSR.DG.declaration(mode,sid,params)
        output, = makes
        parents = [stage for key in direct for stage in mapped[key]]
        expected = [o['id'] for stage in parents for o in out[stage]]
        kinds = Counter(k for key in direct for k,n in rules[key].kinds for _ in range(n))
        PC.need(by[sid]['makes']==makes and by[sid]['department']==dept
                and by[sid]['run']==['{py}',worker,mode]
                and len(parents)==len(set(parents))==len(expected)==len(direct)
                and list(selected[sid])==expected and not guards[sid] and by[sid]['needs']==parents
                and Counter(o['kind'] for _,o in selected[sid].values())==kinds,
                'wrong typed source design parents or selection')
        rules[role] = PC.Role(role,dept,((output['kind'],1),),direct=direct,
                               workers=(worker,),exact_parent_kinds=tuple(sorted(kinds.items())))
        mapped[role] = [sid]

    add(SAS.SOURCE,SAS.SOURCE,('source','source-normalized','reading-comparison'))
    add(SAS.WORK,SAS.WORK,(SAS.SOURCE,))
    add(SI.MODE,SI.MODE,(SAS.SOURCE,SAS.WORK,'source','original-design-choices'))
    add(TD.JOB,'design-art-jobs',(SAS.WORK,SI.MODE,'source',DISPATCH))
    return rules,dict(scope,bindings=mapped,auxiliary=[i for i in aux if i not in extra])
