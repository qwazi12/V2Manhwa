"""Discover the next local layout declarations in the signed runner session.

Only the prepared layout roots and selected metadata are decoded. The private
workers are never invoked here. Any successor graph requires its own grant.
"""
import os
from pathlib import Path

from manifest import Blocked, Manifest
from finish import production_cels as CEL
from studio import chapter_advance as CA, lineage as LN, media_authority as MA
from studio import typed_layout_inputs as intake, typed_layout_requests as layout

SP, RUN, W = layout.SP, layout.RUN, layout.W
need = SP.need


def applies(project):
    return (type(project.get('source')) is dict and project['source'].get('origin')==layout.SAS.OS.ORIGIN
            and any(o.get('kind')==SP.M.KIND for s in project['stages'] for o in s.get('makes',[])))


def _target(project):
    need(applies(project), 'original typed source and metric work required')
    hits = [(s,o) for s in project['stages'] for o in s.get('makes',[]) if o['kind']==SP.M.KIND]
    need(len(hits)==1, 'exactly one local metric work producer required')
    stage,out = hits[0]
    need(stage['run']==['{py}',SP.M.WORKER,SP.M.MODE] and not stage.get('diagnostic')
         and stage['makes']==[SP.M.declaration(out['id'])], 'foreign metric work producer')
    return stage['id'],out


def selection(graph,sid):
    """Use only direct selected edges. Prop geometry needs the binding's pin."""
    by,out,_,anc,selected,guards = graph
    def role(parent,kind,mode):
        hits = [(producer,i) for i,(producer,o) in selected[parent].items() if o['kind']==kind]
        need(len(hits)==1, 'missing or ambiguous selected '+kind)
        producer,i = hits[0]
        need(len(out[producer])==1 and not by[producer].get('diagnostic')
             and RUN.coordinator_mode(by[producer])==mode, 'wrong selected producer for '+kind)
        return producer,i

    need(len(selected[sid])==3 and not guards[sid], 'exact metric source roles required')
    combined,intrinsic = role(sid,SP.I.KIND,SP.I.MODE)
    _,normalized = role(sid,'story-source','normalize-source')
    _,reading = role(sid,'story-reading','normalize-reading')
    _,work = role(combined,layout.SAS.WORK,layout.SAS.WORK)
    _,actor = role(combined,layout.A.KIND,layout.A.MODE)
    need(len(selected[combined]) in (2,3) and not guards[combined], 'wrong intrinsic scope')
    prop = None
    if len(selected[combined])==3:
        _,prop = role(combined,layout.P.BIND,layout.P.BIND)
    roots = {s for s in by if s.startswith('src-'+intake.PREFIX)}
    need(roots and roots.isdisjoint(anc[sid]), 'separate prepared layout documents required')
    documents = []
    for s in sorted(roots):
        o, = out[s]
        need(o.get('source') and o['kind']=='data' and s=='src-'+intake._label(o['id'])
             and by[s]['department']=='layout' and not selected[s] and not guards[s]
             and by[s]['assets'][o['path']]['is']=='exact caller-pinned '+s[4:],
             'foreign metric input root')
        documents.append(o['id'])
    fields = dict(metric_work=out[sid][0]['id'],intrinsic=intrinsic,normalized=normalized,reading=reading,
                  source_work=work,actor_binding=actor,prop_binding=prop,prop_geometry=None,
                  metric_documents=documents)
    need(set(fields)==layout.FIELDS, 'wrong local layout field set')
    return fields,anc[sid]|roots|{sid}


def _roster(graph,sids,rows,grant):
    """An earlier registered success cannot replace this run's failed stage."""
    by,out = graph[:2]
    current = {r['stage']:r for r in rows}
    need(len(current)==len(rows) and sids<=current.keys(), 'missing or repeated current stage')
    private = []
    for sid in sids:
        row,stage = current[sid],by[sid]
        states = ('REGISTERED',) if 'files' in stage else ('RAN','CURRENT')
        need(row['state'] in states and row['draft'] is False and not stage.get('diagnostic')
             and row['makes']==[o['id'] for o in out[sid]], 'incomplete current layout ancestry')
        if 'run' in stage and RUN.media_stage(stage):
            private.append(sid)
    required = MA.roster(dict(stages=list(by.values())),private,RUN.coordinator_mode,RUN.MEDIA_MODES)
    need(all(row in grant['stages'] for row in required), 'private producer outside current owner scope')


def _records(graph,sids,fields,records,source,*,extra=()):
    return _records_for(graph,sids,[fields['metric_work'],*fields['metric_documents'],*extra],records,source)


def _records_for(graph,sids,ids,records,source):
    """Compare actual selected/guard ancestry and every immutable source pin."""
    from studio.chapter_registered_continuation import visual_lineage
    by,out,_,_,selected,guards = graph
    owners = {o['id']:(sid,o) for sid in sids for o in out[sid]}
    roots = {r['id']:r for r in source['scope']['inputs']}
    need(source['origin']==layout.SAS.OS.ORIGIN and len(roots)==len(source['scope']['inputs']),
         'original exact source scope required')
    pins = {}
    for i,(sid,o) in owners.items():
        a = records[i]
        pin = pins[i] = SP.pin_shape(CEL.pin(a),o['kind'])
        need(pin['id']==i and a['draft'] is False, 'draft or mismatched registered role')
        if o.get('source'):
            need(i in roots and all(roots[i][k]==v for k,v in pin.items())
                 and roots[i]['path']==o['path'] and o['hash']==pin['sha256'],
                 'ungranted, moved or changed source root')
        else:
            path = Path(a['path']).parts
            need(path[:2]==('.store',sid) and '..' not in path
                 and path[3:]==Path(o['path']).parts, 'different registered worker output')
    products = visual_lineage(ids,records,pins,owners,by,selected,guards)
    need(set(products)=={i for i,(_,o) in owners.items() if not o.get('source')},
         'missing producer in current local metric ancestry')
    return pins,products,owners


def _geometry(graph,owners,pins,binding):
    """Only the geometry selected through the exact current prop review."""
    by,_,_,_,selected,guards = graph
    p,doc = SP.document(binding,layout.P.BIND,pins)
    sid = owners[p['id']][0]
    review = SP.exact_pin(pins,doc['review'])
    i = SP.exact_pin(pins,doc['geometry'])
    producer = owners[review][0]
    need(doc['format']==layout.P.BIND_RULE and pins[review]['kind']==layout.P.REVIEW
         and set(selected[sid])=={review} and not guards[sid] and not guards[producer]
         and RUN.coordinator_mode(by[producer])==layout.P.REVIEW
         and i in selected[producer] and owners[i][1].get('source') and pins[i]['kind']=='data',
         'wrong selected prop geometry')
    return i


def _envelopes(m,project,graph,fields,pins,owners):
    """Called only after current source, receipt and witness replay."""
    MA.active(SP.M.MODE)
    sid,declared = _target(project)
    MA.require(m,project,SP.M.MODE,declared)
    need(graph[0]=={s['id']:s for s in project['stages']} and fields==selection(graph,sid)[0],
         'changed layout selection')
    CEL.approved(None,m,[fields['metric_work'],*fields['metric_documents']])
    def read(i):
        if i is None:
            return None
        SP.exact_pin(pins,CEL.pin(m.d['artifacts'][i]))
        f = Path(os.path.abspath(m.file(i)))
        o = owners[i][1]
        need(f.suffix.lower()=='.json' and (str(f)==o['path'] if o.get('source')
             else f.is_relative_to(Path(m.root).resolve())), 'wrong metadata path')
        def exact():
            digest,raw = W.regular(str(f),'authorized local layout metadata',capture=True)
            need(digest==pins[i]['sha256'], 'registered layout metadata changed')
            return dict(pin=pins[i],raw=raw)
        stage = graph[0][owners[i][0]]
        if 'run' in stage and RUN.media_stage(stage):
            mode = RUN.coordinator_mode(stage)
            with MA.stage_scope(m,project,mode,stage['makes']):
                MA.active(mode)
                return exact()
        return exact()

    inputs = {k:read(i) for k,i in fields.items() if k!='metric_documents'}
    if inputs['prop_binding']:
        inputs['prop_geometry'] = read(_geometry(graph,owners,pins,inputs['prop_binding']))
    inputs['metric_documents'] = [read(i) for i in fields['metric_documents']]
    return inputs


def after_run(m,project,home,project_path,base_sha,stages,*,review=None):
    """Typed branch of advance-chapter. Expose no private metadata in reports."""
    phase = 'one exact original typed metric work stage required'
    try:
        sid,declared = _target(project)
        phase = 'current signed original source and exact private metric-work scope required'
        need(type(m) is Manifest and m.project==project['name'],phase)
        with MA.stage_scope(m,project,SP.M.MODE,declared):
            MA.active(SP.M.MODE)
            grant = MA.require(m,project,SP.M.MODE,declared)
            need(grant['project_sha256']==base_sha and m.source_ok()
                 and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,phase)
            phase = 'exact prepared layout documents and selected typed intrinsic and reader roles required'
            graph = layout.PC.project_structure(project,RUN.PL.POLICY,SP.ROOT,Path(home).resolve())
            fields,sids = selection(graph,sid)
            phase = 'every private layout ancestor must be in the signed roster and current in this run'
            _roster(graph,sids,stages,grant)
            phase = 'registered layout source and selected or guard dependency pins must be current'
            pins,products,owners = _records(graph,sids,fields,m.d['artifacts'],m.d['source'])
            def replay():
                MA.active(SP.M.MODE)
                need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d and m.source_ok(),phase)
                need(all(LN.proven(m,i,graph[0][owners[i][0]]) for i in products),phase)
            phase = 'current producer receipts, original signatures and same-run independent gate witnesses required'
            replay()
            phase = 'registered metric metadata or original calibration evidence is incomplete or inconsistent'
            inputs = _envelopes(m,project,graph,fields,pins,owners)
            plan = SP.from_manifest(m,project,home,inputs)
            need(plan.get('production_release') is False and plan.get('can_execute') is False
                 and plan.get('project') is not None,phase)
            phase = 'source, approval or registration changed during layout discovery'
            replay()
            CEL.approved(None,m,[fields['metric_work'],*fields['metric_documents']])
            MA.active(SP.M.MODE)
            if not plan['requests']:
                from studio import typed_scene_discovery as TSD
                return TSD.after_layout(m,project,home,project_path,base_sha,stages,graph,fields,inputs,plan,review=review)
            phase = 'current graph changed or exact append-only layout proposal could not be stored'
            need(review is None,'review cannot write any successor')
            successor = CA.store_next(project_path,plan['project'],base_sha)
            return dict(format=CA.FORMAT,status='NEXT_EXACT_GRAPH_PREPARED_NOT_EXECUTED',
                        holds=[dict(scope='typed-layout',reason='fresh scope and independent local reviews required')],
                        request_count=len(plan['requests']),next_project=successor,
                        provider_authorized=False,production_ready=False,release_authorized=False,
                        executed_next_graph=False)
    except CEL.Hold:
        return CA.held('current independent approval and same-run witnesses are required for every layout input')
    except (ValueError,KeyError,IndexError,TypeError,AttributeError,OSError,Blocked,RUN.Invalid):
        return CA.held(phase)
