"""Declare the existing documentary prop review and binding for a typed story.

Only the original supplied JSON and reader-derived jobs are checked here.
P.REVIEW still replays the approved source work and P.BIND still requires
distinct current owner and reviewer decisions. Neither is a layout approval.
"""
from pathlib import Path

from motion import worker as W
from plan import story
from series import scene_asset_source as SAS
from studio import department_graph as DG, production_contract as PC, project_factory as PF
from studio import reader_stage_requests as RS, typed_layout_inputs as TLI
from world import scene_prop_intrinsic as P

FIELD = 'typed_prop_inputs'
PREFIX = 'typed-prop-'
need = PF.need


def check_spec(spec):
    if FIELD not in spec:
        return
    need(spec.get('typed_scene_source_authority') is True and spec.get('typed_scene_pipeline') is True
         and type(spec.get('source')) is dict and spec['source'].get('format')=='typed-text'
         and all(type(spec.get(k)) is dict for k in TLI.READERS)
         and set(spec['reader_protocol'])=={'commitments','reveals'} and spec.get('typed_scene_assets') is None,
         'intrinsic prop documents require original typed source and the full native reader protocol')
    refs = spec[FIELD]
    need(type(refs) is list and len(refs)>=3 and len(refs)%2==1,
         'one all-source prop roster and two independent documents per prop required')


def _refs(spec,home):
    # Reuse the layout intake's file identity, size, path and link checks.
    # These remain distinct source roles, never local placement documents.
    refs = TLI._refs({TLI.FIELD:spec[FIELD]},home)
    need(len({r['sha256'] for r in refs.values()})==len(refs),'repeated prop evidence bytes')
    return refs


def prepare(spec,home,files):
    if FIELD in spec:
        check_spec(spec)
        for ref in _refs(spec,home).values():
            files.read(ref,'original prop calibration document')


def _label(i):
    return PREFIX+W.sha(i.encode())[:24]


def _requests(work,roots):
    ids = sorted(roots)
    return [dict(id=P.REVIEW,mode=P.REVIEW,params=dict(output_id=P.REVIEW),
                 inputs=[work,*ids],needs=[SAS.WORK,*[roots[i] for i in ids]]),
            dict(id=P.BIND,mode=P.BIND,params=dict(output_id=P.BIND),
                 inputs=[P.REVIEW],needs=[P.REVIEW])]


def verify_selection(graph,work):
    """Check the exact prepared selection again before signed metric discovery."""
    by,out,_,_,selected,guards = graph
    roots = {}
    for sid,stage in by.items():
        if not sid.startswith('src-'+PREFIX) and not any(
                str(r.get('is','')).startswith('exact caller-pinned '+PREFIX)
                for r in stage.get('assets',{}).values() if isinstance(r,dict)):
            continue
        o, = out[sid]
        i,path = o['id'],o['path']
        label = _label(i)
        need(sid=='src-'+label and o.get('source') and o['kind']=='data' and W.ishex(o['hash'])
             and Path(path).suffix.lower()=='.json' and not selected[sid] and not guards[sid]
             and stage==dict(id=sid,department='layout',kind='data',files=[path],
                             assets={path:{'sha256':o['hash'],'is':'exact caller-pinned '+label}}),
             'substituted prop source declaration')
        roots[i] = sid
    roles = [(s,o['kind']) for s,items in out.items() for o in items if o['kind'] in P.MODES]
    if not roles and not roots:
        return
    need(len(roots)>=3 and len(roots)%2==1 and roles==[(mode,mode) for mode in P.MODES]
         and work==SAS.WORK and work in by and by[work]['makes']==[SAS.declaration(SAS.WORK,work)]
         and by[work]['run']==['{py}',SAS.WORKER,SAS.WORK] and not by[work].get('diagnostic'),
         'one complete source-bound prop review and binding required')
    for q in _requests(work,roots):
        sid = q['id']
        st = by[sid]
        need(st['run']==['{py}',P.WORKER,sid] and st['makes']==[P.declaration(sid,sid)]
             and st['department']=='layout' and not st.get('diagnostic') and not guards[sid]
             and list(selected[sid])==st['inputs']==q['inputs'] and st['needs']==q['needs'],
             'wrong or incomplete intrinsic prop evidence selection')


def attach(spec,project,home,source_stage,raws,hold,text,reading):
    """Factory hook. No document or grant is manufactured by setup."""
    check_spec(spec)
    if spec.get('typed_scene_source_authority') is not True:
        return
    if FIELD not in spec:
        if any(e['kind']=='prop' for e in reading['entities']):
            hold(P.REVIEW,'Supply the original all-prop geometry roster and separate shape/mass '
                 'and material calibration documents for each prop.')
        return
    home = Path(home).resolve()
    need(RS.prepared_bindings(project,home).get('reading-comparison')==[RS.READ],
         'source prop setup requires the complete native reader chain')
    raw_sha = spec['source']['ref']['sha256']
    jobs = SAS.design_jobs(SAS.source_scope(story.text_source(text,'typed story'),reading,raw_sha))
    # Only the fields consumed by P.scope, never a registered work record.
    preview = dict(format=SAS.WORK_RULE,source=dict(sha256=raw_sha),jobs=jobs,
                   art_approved=False,metric_calibrated=False)
    roots,docs,rosters = {},{},[]
    for i,ref in sorted(_refs(spec,home).items()):
        registered = source_stage(_label(i),ref,department='layout')
        need(registered['id']==i,'prop source identity changed')
        roots[i] = registered['stage']
        doc = W.exact_json(raws[i],'original source prop document')
        need(type(doc) is dict,'prop evidence must be a JSON object')
        if doc.get('format')=='metric-prop-geometry-1':
            rosters.append(doc)
        else:
            docs[i] = (doc,ref['sha256'])
    need(len(rosters)==1,'exactly one all-source prop geometry roster required')
    P.scope(preview,rosters[0],docs)
    stages = project['stages']
    proposal = DG.extend(project,_requests(SAS.WORK,roots),home)['project']
    verify_selection(PC.project_structure(proposal,PF.RUN.PL.POLICY,DG.ROOT,home),SAS.WORK)
    stages.extend(proposal['stages'][len(stages):])
    hold(P.BIND,'Current approved source work and separate exact owner and reviewer decisions '
         'on all prop measurements are required.')


def verify_prepared(spec,report,home,current):
    """Link factory replay to the original entry, including the absence of inputs."""
    original = spec['factory']
    roots = {k:r for k,r in current['inputs'].items() if k.startswith(PREFIX)}
    if FIELD not in original and not roots:
        return
    fs = W.exact_json(PF.ref_bytes(report['outputs']['factory-spec.json'],home,'factory'),'factory')
    need(FIELD in original and original[FIELD]==fs.get(FIELD) and spec['mode']=='typed-text'
         and original.get('typed_scene_source_authority') is True and fs['source']['ref']==spec['source']['ref']
         and all(spec.get(k)==fs.get(k) for k in TLI.READERS),'original prop pins or reader scope changed')
    expected = {}
    for i,r in _refs(original,home).items():
        label = _label(i)
        PF.ref_bytes(r,home,label,capture=False)
        expected[label] = dict(r,id=i,stage='src-'+label)
    need(roots==expected,'prop inputs differ from original entry')
