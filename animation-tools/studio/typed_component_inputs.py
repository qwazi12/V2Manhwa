"""Bind the plan and source-first authorizations on the same component job.

The original plan inputs are selected metadata, never design views. Both
owner intents and both current source-context gates remain independently due.
"""
from studio import typed_single_design as SD

TD, OA, PC, need = SD.TD, SD.OA, SD.PC, SD.need
PLAN = (SD.TS.CONTEXT, OA.KIND)
SCENE = (TD.SAS.SOURCE, TD.SI.MODE)


def planned(by):
    """The same independent single-world branch required at the first request."""
    if not (set(SD.DWI.ROOTS.values()).intersection(by) or any(
            st.get('run',[None])[-1] in SD.MODES.values() for st in by.values())):
        return []
    roles = SD._stages(by)
    pair = [roles[k] for k in PLAN]
    need(len(set(pair+list(SCENE)))==4,'duplicated source or creative authority')
    for sid,kind in zip(pair,(SD.TS.OS.KIND,OA.KIND),strict=True):
        o, = by[sid]['makes']
        need(o['kind']==kind and o['id'] not in SCENE and not by[sid].get('diagnostic'),
             'substituted original component input')
    return pair


def targets(by):
    return [by[sid]['makes'][0]['id'] for sid in planned(by)]


def parents(rule,exact,by):
    """Add the two original direct parents before normal job ID derivation."""
    pair = planned(by)
    if not pair:
        return rule,exact
    need(tuple(exact[k] for k in PLAN)==SCENE and set(exact)==set(rule['direct'])
         and len(rule['direct'])==len(exact)==7 and not set(SCENE).intersection(exact)
         and not set(pair).intersection(exact.values()),'missing or aliased component source')
    # Preserve the two distinct source-first edges at their original indices.
    # The native roles now refer to their own independent plan producers.
    names = dict(zip(PLAN,SCENE,strict=True))
    direct = [names.get(k,k) for k in rule['direct']]+list(PLAN)
    resolved = {names.get(k,k):v for k,v in exact.items()}
    resolved.update(zip(PLAN,pair,strict=True))
    need(direct[4:]==[SCENE[0],'source',SCENE[1],*PLAN] and set(rule['direct'])<=set(direct),
         'changed component job contract')
    return dict(rule,direct=direct),resolved


def references(by,st):
    """Only the actor's materialized views may follow the required metadata."""
    from assets import design_view_materialization as DV
    pair = planned(by)
    ids,deps = st['inputs'],st['needs']
    n = 7+len(pair)
    need(len(ids)==len(set(ids))==len(deps)==len(set(deps))>n and not st['guard_inputs']
         and deps[4:n]==[SCENE[0],TD.STORY,SCENE[1],*pair]
         and ids[4:n]==[SCENE[0],by[TD.JOB]['inputs'][2],SCENE[1],
                       *(by[s]['makes'][0]['id'] for s in pair)],
         'missing, hidden or out-of-order original component inputs')
    for sid,i in zip(deps[n:],ids[n:],strict=True):
        o, = by[sid]['makes']
        need(o['id']==i and o['kind']==DV.KIND and not by[sid].get('diagnostic'),
             'component reference is not a declared current C2 view')
    return ids[n:]


def _roster(by,ids,kinds,intent_id):
    """Require the same pair during staging and replay, before using any bytes."""
    from assets import design_adoption as DA, design_view_materialization as DV
    pair = targets(by)
    expected = ['character-sheet','skeleton',DA.RECIPE_KIND,'data',SCENE[0],'data',
                OA.KIND,SD.TS.OS.KIND,OA.KIND]
    need(len(pair)==2 and len(ids)==len(set(ids))==len(kinds)>len(expected)
         and ids[3:9]==[intent_id,SCENE[0],by[TD.JOB]['inputs'][2],SCENE[1],*pair]
         and kinds[:9]==expected and all(k==DV.KIND for k in kinds[9:]),
         'both exact original authorizations and independent view inputs required')
    return pair


def live(m,c,rec,ids,guards,intent_id):
    """Recheck both current signed contexts without merging their provenance."""
    from assets import design_jobs as DJ
    project = c.project
    by = {s['id']:s for s in project['stages']}
    touched = set(SCENE).intersection([*ids,*guards])
    if TD.JOB not in by and not touched and not set(SCENE).intersection(by):
        return None
    need(TD.JOB in by and set(SCENE)<=set(ids),'missing original scene authorization')
    q = PC.strict(DJ.pin(m,SCENE[0])[1])
    if not planned(by):
        need(q['authority']==SD.MULTI,'missing single-world plan branch')
        return None
    need(q['authority']==SD.SINGLE and all(rec[i][1]['kind']=='code' for i in guards),
         'wrong authority or guard-only component input')
    plan = _roster(by,ids,[rec[i][1]['kind'] for i in ids],intent_id)
    TD.require_source_cast(m,project)
    SD.CEL.approved(c,m,[*ids,*guards])
    ci,ai = SCENE
    raw,original = OA.original_context(m,c,rec,ci,ai)
    story,planned_owner = OA.original_context(m,c,rec,*plan)
    need(story==raw==ids[5] and original['source']==planned_owner['source']==DJ.pin(m,raw)[0]
         and PC.canon(original['subjects'])==PC.canon(planned_owner['subjects'])
         and original['source_record']!=planned_owner['source_record']
         and original['intent']!=planned_owner['intent'],
         'different source, owner choices or aliased original evidence')
    return ci,ai,q,raw,original,plan
