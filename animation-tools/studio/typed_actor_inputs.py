"""Direct C2 evidence for shared source-first actor observations and recipes.

Keep both authorizations when an independent plan exists. The scene pair
remains the source of the original dispatched jobs and resulting recipe.
"""
from studio import typed_component_inputs as originals, typed_actor_requests as TA

SD, TD, OA, PC, need = originals.SD, originals.TD, originals.OA, originals.PC, originals.need
SCENE, PLAN = originals.SCENE, originals.PLAN
TR, RI, DJ = TA.TR, TA.RI, SD.DJ
KINDS = (TD.DD.JOB_KIND, TA.DR.PACK_KIND, SCENE[0], 'data', OA.KIND)
PLANNED = (SD.TS.OS.KIND, OA.KIND)


def _parents(raw,pair):
    parents = [TD.JOB,TR.PACK,SCENE[0],raw,SCENE[1],*pair]
    need(len(pair) in (0,2) and len(parents)==len(set(parents)),
         'incomplete or aliased shared actor source roles')
    return parents


def declaration(by,raw):
    """Use the same independently declared plan as the C3 component job."""
    pair = originals.planned(by)
    deps = _parents(TD.STORY,pair)
    parents = _parents(raw,[by[i]['makes'][0]['id'] for i in pair])
    need(raw==by[TD.JOB]['inputs'][2],'different shared dispatch story')
    return deps,parents


def check_declaration(project,st):
    """Recheck the observation under the reviewer's pinned project."""
    by = {s['id']:s for s in project['stages']}
    need(len(by)==len(project['stages']) and by.get(st['id'])==st and TD.JOB in by,
         'foreign or repeated shared observation')
    deps,parents = declaration(by,by[TD.JOB]['inputs'][2])
    need(st['needs']==deps and st['inputs']==parents and not st['guard_inputs']
         and not st.get('diagnostic') and type(st['retries']) is int and st['retries']==0
         and TA.RUN.coordinator_mode(st)==TA.GO.C2
         and st['makes']==[TA.GO.declaration(TA.GO.C2,st['id'])],
         'exact source-first observation with all planned direct inputs required')
    return True


def extended_shape(st):
    """Seven inputs are reserved to a source-first, planned C2 observation."""
    ins = st['inputs']
    need(len(ins)==7 and all(type(i) is str and i for i in ins)
         and ins==_parents(ins[3],ins[5:]) and st.get('needs',[])[:5]==_parents(TD.STORY,[])
         and len(st['needs'])==len(set(st['needs']))==7 and st.get('guard_inputs')==[]
         and type(st.get('retries')) is int and st['retries']==0
         and st.get('makes')==[TA.GO.declaration(TA.GO.C2,st['id'])]
         and st['id'].startswith('typed-observation-'),'not an exact planned actor observation')


def validate_project(project):
    """Bind both workers to the same selected raw story and plan at load time."""
    by = {st['id']:st for st in project['stages']}
    for st in by.values():
        mode = st.get('run',[None])[-1]
        if mode not in (TA.GO.C2,TA.DA.RECIPE_KIND):
            continue
        ids = st.get('inputs',[])
        if not TA.shared(ids,TA.GO.C2):
            continue
        if mode==TA.GO.C2:
            check_declaration(project,st)
        elif (st['id'].startswith('typed-recipe-') or TR.PACK in ids
              or any(by.get(i,{}).get('run',[None])[-1]==TA.GO.C2 for i in ids)):
            obs = by[ids[-1]]
            check_declaration(project,obs)
            need(ids==obs['inputs']+[obs['id']] and st['needs']==obs['needs']+[obs['id']]
                 and not st['guard_inputs'] and TA.RUN.coordinator_mode(st)==mode,
                 'actor recipe must select the same observation and both exact source pairs')


def measurement_inputs(inputs,jobs):
    """Validate pin shape after context() has established the required scope.

    The independent packet must match these same live pins in submission_shape.
    Plan inputs are additional witnesses, never extra dispatch references.
    """
    by = {TA.SP.pin_shape(p)['id']:p for p in inputs}
    raw = [i for i,p in by.items() if p['kind']=='data']
    need(len(by)==len(inputs) and len(raw)==1,'duplicate or missing actor measurement inputs')
    base = _parents(raw[0],[])
    need(all(i in by and by[i]['kind']==kind for i,kind in zip(base,KINDS,strict=True))
         and jobs['references']==[by[i] for i in sorted([raw[0],SCENE[1]])],
         'foreign actor dispatch source, intent, job or pack')
    extra = [p['kind'] for i,p in by.items() if i not in base]
    need(not extra or sorted(extra)==sorted(PLANNED),'incomplete planned actor measurement pair')
    return True


def _roster(selected,raw,authority,roles):
    """The signed authority, never the submitted input count, decides scope."""
    need(authority in (SD.SINGLE,SD.MULTI) and (roles is None)==(authority==SD.MULTI),
         'wrong signed source scope or missing design work')
    pair = []
    if roles is not None:
        need(roles['source']==raw,'wrong original story for actor design')
        pair = [roles['source_record'],roles['original_intent']]
    expected = _parents(raw,pair)
    need(len(selected)==len(expected) and set(selected)==set(expected),
         'missing, repeated or foreign signed actor inputs')
    return pair


def _same_source(source,planned,original,owner):
    """Require the same raw story, reviewed reading and exact owner choices."""
    need(all(PC.canon(TA.A.auth(source[k]))==PC.canon(planned[k]) for k in ('source','normalized','reading'))
         and PC.canon(original['source'])==PC.canon(owner['source'])==PC.canon(planned['source'])
         and PC.canon(original['subjects'])==PC.canon(owner['subjects'])
         and original['source_record']!=owner['source_record']
         and original['intent']!=owner['intent'],
         'different actor source, reading, subjects or aliased authorizations')


def context(m,c,rec,selected):
    """Recheck both signed pairs, including at project-less packet replay."""
    if not TA.shared(selected,TA.GO.C2):
        si = next(i for i in selected if rec[i][1]['kind'] in OA.ORIGINAL_KINDS)
        ai = TA.DA._role(rec,selected,OA.KIND)
        raw,original = OA.original_context(m,c,rec,si,ai)
        return si,ai,raw,original,[]

    from studio import manifest as M, signer as SG
    need(type(m) is M.Manifest and m.trust==SG.PINNED.resolve() and m.source_ok()
         and set(SCENE)<=set(selected),'current signed source and scene authorizations required')
    source = RI.metadata(m,RI.current(m,SCENE[0],SCENE[0]))
    need(source['format']==TD.SAS.SOURCE_RULE and source['source_event']==m.d['source']['event']
         and SD.observed(m,source),'current signed original source and design work required')
    raw = source['source']['id']
    roles = None
    if source['authority']==SD.SINGLE:
        # SD.observed checks precisely this one approved, independent job set.
        job, = [i for i,a in m.d['artifacts'].items() if a['kind']==DJ.KIND]
        roles = RI.metadata(m,RI.current(m,job,DJ.KIND))['roles']
    data = [i for i in selected if rec[i][1]['kind']!=TA.DA.OBS_KIND]
    pair = _roster(data,raw,source['authority'],roles)
    if c is not None:
        by = {s['id']:s for s in c.project['stages']}
        need(len(by)==len(c.project['stages']) and pair==originals.targets(by),
             'selected actor source differs from pinned plan')
        TD.require_source_cast(m,c.project)
    kinds = KINDS + (PLANNED if pair else ())
    for i,kind in zip(_parents(raw,pair),kinds,strict=True):
        need(rec[i][1]==RI.current(m,i,kind) and rec[i][0] in (m.file(i),m.file(i).resolve()),
             'stale or foreign actor source input')
    story,original = OA.original_context(m,c,rec,*SCENE)
    need(story==raw and source['source']==TA.CEL.pin(rec[raw][1]),'wrong dispatched actor story')
    if pair:
        other,owner = OA.original_context(m,c,rec,*pair)
        need(other==raw,'wrong planned actor story')
        _same_source(source,RI.metadata(m,rec[pair[0]][1]),original,owner)
    return SCENE[0],SCENE[1],raw,original,pair
