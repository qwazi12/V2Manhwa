"""Unsigned plan-based design intent from the current owner's explicit choices.

The source-only scene intent is a different artifact. Only its original
choices document is shared. The existing owner gate must approve this result.
"""
from pathlib import Path

from assets import design_jobs as DJ, original_authoring as OA, scene_design_intent_worker as SI
from finish import production_cels as PC, production_cel_worker as CW
from motion import worker as W
from series import original_source_record as OS
from world import precipitation_coordinator as TREE

WORKER = 'assets/original_design_intent_worker.py'
MODE = OA.KIND
RULES = 'original-design-intent-worker-1'
KINDS = (OS.KIND, 'data', 'plan-2', 'data')
declaration = SI.declaration  # same kind and artifact-addressed output convention
need = OA.need


def graph(by, out, needs, selected):
    """Require the factory roots, original source record and its exact plan."""
    from studio import run as RUN
    need(len(set(needs)) == len(needs) == 4 and all(len(out[k]) == 1 for k in needs),
         'exact four original design predecessors required')
    context, source, plan, choices = needs
    items = [out[k][0] for k in needs]
    need(tuple(o['kind'] for o in items) == KINDS and selected == [o['id'] for o in items]
         and len(set(selected)) == 4 and not any(by[k].get('diagnostic') for k in needs),
         'foreign, draft or reordered original design inputs')
    need((source, choices) == ('src-story','src-scene-design-choices')
         and all('files' in by[k] and by[k]['kind']=='data' for k in (source,choices)),
         'original source and creative choices roots required')
    ctx, producer = by[context], by[plan]
    need(RUN.coordinator_mode(ctx) == 'original-source' and not ctx.get('guard_inputs')
         and RUN.coordinator_mode(producer) in ('compile-plan','reviewed-narration-plan')
         and not producer.get('guard_inputs') and len(ctx['inputs']) == 4
         and ctx['inputs'][0] == selected[1] and ctx['inputs'][-1] == selected[2]
         and set(ctx['inputs'][:-1]) <= set(producer['inputs']),
         'wrong original source record or unrelated reviewed plan')
    return True


def compile_choices(records, permission_sha256):
    """Pure byte replay. The live caller verifies permissions and witnesses."""
    from studio import project_factory as PF
    need(len(records) == 4 and tuple(p['kind'] for p,_ in records) == KINDS
         and len({p['id'] for p,_ in records}) == 4
         and all(W.sha(raw) == p['sha256'] for p,raw in records), 'changed original design inputs')
    (record, doc), (source, text), (pin, raw), (_, authored) = records
    authority = W.exact_json(doc, 'original source record')
    need(authority['format'] == OS.FORMAT and authority['authority'] == 'ORIGINAL_TYPED_TEXT_SOURCE_ONLY'
         and W.canon(authority['source']) == W.canon(source) and W.canon(authority['plan']) == W.canon(pin)
         and W.ishex(permission_sha256) and authority['permission_sha256'] == permission_sha256
         and all(authority[k] is False for k in ('art_approved','provider_authorized',
                                                  'production_release','source_artwork')),
         'foreign plan, changed source permission or invented artwork authority')
    plan = PF.validate_plan(raw, text, 'typed-text')
    choices = W.exact_json(authored, 'original design choices')
    need(plan['status'] == 'COMPLETE' and not plan['unresolved']
         and plan['reader']['recorded_as'] == 'live' and len(plan['reader']['readers']) == 2
         and type(choices) is dict and set(choices) == {'format','source_sha256','subjects'}
         and choices['format'] == SI.CHOICES and choices['source_sha256'] == source['sha256'],
         'unresolved original plan or foreign creative choices')
    result = dict(format=OA.FORMAT, source=source, plan=pin, source_record=record, subjects=choices['subjects'])
    OA.validate(result, plan, source, record)
    return result


def _derive(m, project, c, rec, selected, guards, declared):
    from studio import lineage
    ids = [i for i in selected if rec[i][1]['kind'] != 'code']
    hits = [st for st in project['stages'] if st.get('makes') == [declared]
            and st.get('run') == ['{py}', WORKER, MODE]]
    need(len(hits) == 1 and len(hits[0]['needs']) == len(ids) == len(selected) == 4
         and hits[0]['inputs'] == ids and not hits[0].get('diagnostic')
         and not hits[0].get('guard_inputs') and all(rec[i][1]['kind']=='code' for i in guards)
         and all(a['draft'] is False for _,a in rec.values()), 'wrong design producer or draft ancestry')
    st = hits[0]
    by = {s['id']:s for s in project['stages']}
    out = {}
    for sid, i in zip(st['needs'], ids):
        prev = by[sid]
        if 'files' in prev:
            path, a = rec[i]
            need(prev['files'] == [str(path)] and prev['assets'][str(path)]['sha256'] == a['sha256']
                 and not PC.selected(a) and not PC.guarded(a), 'changed original metadata root')
            out[sid] = [a]
        else:
            out[sid] = prev['makes']
    graph(by, out, st['needs'], ids)
    r, s, p, ch = ids
    need(m.d['source'].get('origin') == OS.ORIGIN and m.source_ok()
         and {s,ch} <= {q['id'] for q in m.source_scope()['inputs']}
         and not lineage.unproven(m, ids, project['stages'])
         and all(PC.noncode(rec[i][1],rec) == by[sid]['inputs']
                 and all(rec[g][1]['kind'] == 'code' for g in PC.guarded(rec[i][1]))
                 for sid, i in zip(st['needs'], ids) if 'run' in by[sid])
         and DJ.live(m,r,'source-context') and DJ.live(m,p,'plan'),
         'current signed source, authored choices and witnessed plan required')
    PC.approved(c,m,[*selected,*guards])
    result = compile_choices([DJ.pin(m,i) for i in ids], W.sha(W.canon(m.d['source'])))
    return st, result


def verify(c, m, rec, document):
    """Additional ODI-01 replay for a registered plan-based intent."""
    from studio import lineage
    path, a = rec[c.id]
    o = declaration(c.id)
    st, wanted = _derive(m, c.project, c, rec, PC.selected(a), PC.guarded(a), o)
    parts = Path(a['path']).parts
    need(not lineage.broken(m, c.id, st)[0]
         and parts[:2] == ('.store',st['id']) and parts[3:] == Path(o['path']).parts
         and path == Path(c.file).resolve() and W.canon(document) == W.canon(wanted),
         'design intent differs from current registered plan or exact authored choices')
    return True


def stage_metadata(m, root, project, selected, guards, output, declared, *, code_only=True):
    need(type(code_only) is bool and declared == declaration(declared['id']), 'wrong scoped intent output')
    if code_only:
        need(output is None, 'code-only cannot stage an intent')
        return dict(mode=MODE, owner_approved=False, provider_authorized=False, production_release=False)
    folder = CW.attempt_folder(m,output)
    live, c, rec = TREE.selected_tree(m,root,project,selected,guards)
    _, doc = _derive(live,project,c,rec,selected,guards,declared)
    raw = W.canon(doc) + b'\n'
    CW.snapshot_same(live,c,rec,selected,guards)
    W.atomic_output(folder,{declared['path']:raw})
    f = folder / declared['path']
    try:
        CW.snapshot_same(live,c,rec,selected,guards)
        need(f.resolve() == f and f.read_bytes() == raw, 'staged design intent changed')
    except Exception:
        if f.resolve() == f and f.is_file() and f.read_bytes() == raw:
            f.unlink()
        raise
    return dict(format=RULES, mode=MODE, output=dict(declared,sha256=W.sha(raw)),
                selected=[PC.pin(rec[i][1]) for i in selected], guards=[PC.pin(rec[i][1]) for i in guards],
                provider_authorized=False, art_approved=False, owner_approved=False, production_release=False)
