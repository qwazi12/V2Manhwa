"""Shared test fixture for the source-only setup measurement. Not a suite.

Supply only original JSON and the existing disposable reader ceremony. Every
stage comes from prepare or next-metadata. No test record is a live grant,
provider observation, adoption, authorization or work order written by hand.
"""
import contextlib
import io
import json
from pathlib import Path

from regress import stage_one_coverage as S, design_work_inputs as D
from regress.setup_reader_inputs import signed_inputs
from studio import provider_tool_inputs as PTI, provider_attestation as PA
from studio import provider_readiness_stage as RD, typed_design_requests as TD
from studio import typed_stage_requests as TS, typed_metric_requests as TM

F,PC,W,SP,SAS,SI = S.F,TM.PC,S.F.W,TM.SP,TM.SAS,TM.SI
MISSING = 'missing exact adopted source actor packages'


def prepare(test,scenes,relocate):
    """Replay the same two stories in fresh folders, with exact inert originals."""
    home = F.Tests.home(test)
    spec,_ = F.fixture(home,scenes)
    if scenes==F.B:
        S.add_action(home,spec)
    spec,profile = D.entry(home,given=spec)
    factory = spec['factory']
    tools = {k:F.ref(home,k+'.json',dict(format='setup-inert-input-1',role=k))
             for k in sorted(PTI.V.ROLES)}
    factory[PTI.FIELD] = tools
    digest = tools['design-tool-provider-executable']['sha256']
    profile['model']['executable_sha256'] = digest
    profile['departments']['character']['tool_sha256'] = digest
    factory['typed_scene_design_profile'] = F.ref(home,'profile.json',profile)
    _,args = F.Tests.prepare(test,home,spec)
    _,project,_ = F.APP.prepared(*args)
    signed = signed_inputs(test,home,spec,project)
    home = F.Tests.home(test)
    spec = relocate(home,signed)
    report,args = F.Tests.prepare(test,home,spec)
    _,project,current = F.APP.prepared(*args)
    scope = F.load(report['outputs']['production-scope.json'])
    test.assertTrue(current['production_blocking'])
    test.assertEqual(scope['rates'],[24,48,60])
    test.assertEqual(scope['bindings']['reading-comparison'],['reading-normalization'])
    for key,original in tools.items():
        ref = spec['factory'][PTI.FIELD][key]
        path = Path(ref['path'])
        test.assertEqual(path.parent,home)
        test.assertFalse(path.stat().st_mode & 0o111)
        test.assertEqual(ref['sha256'],original['sha256'])
        test.assertEqual(PC.sha(path.read_bytes()),ref['sha256'])
        test.assertEqual(scope['bindings'][key+'-input'],[PTI.ROOTS[key]])
    return home,spec,profile,report,args,project,scope


def _roles(test,project,scope,added,graph,multi):
    """Only observed declarations earn a place in the auxiliary report."""
    by,out = graph[:2]
    bound,aux = scope['bindings'],set(scope['auxiliary'])
    test.assertTrue({SAS.SOURCE,SAS.WORK,SI.MODE,TD.JOB}<=aux)
    for k in PTI.V.ROLES:
        sid, = bound[k]
        test.assertEqual(out[sid][0]['kind'],PTI.V.KIND)
        test.assertEqual(by[sid]['needs'],bound[k+'-input'])
    from finish import art_execution as AE
    from studio import art_executor_runtime as RT, provider_terminal_stage as PT
    readiness = set(RD.roles(TD.ROLE))
    auth,started = 'scene-design-authorization','scene-design-started'
    terminal = PT.roles(TD.ROLE)
    from studio import provider_settlement_stage as PBS
    billing = PBS.roles(TD.ROLE)
    shared = {TD.ROLE,*(TD.PREFIX+k for k in PA.KINDS),*TD.POSITIONS,TD.PREFLIGHT,*readiness,auth,started,*terminal,*billing}
    actual = [a for a in added if a['role'] in shared]
    test.assertCountEqual([a['role'] for a in actual],shared if multi else [])
    test.assertTrue(shared.isdisjoint(bound))
    if multi:
        test.assertTrue({'plan','original-plan',TS.CONTEXT,'original-design-intent',
                         'design-work-orders'}.isdisjoint(bound))
        test.assertFalse(any(k.startswith(('design-art-jobs@','design-provider-request@')) for k in bound))
    else:
        test.assertTrue({'plan',TS.CONTEXT,'design-work-orders'}<=bound.keys())
    for a in actual:
        sid = a['stage']
        test.assertIn(sid,aux)
        test.assertFalse(TM.RUN.media_stage(by[sid]))
        key = a['role']
        if key==auth:
            test.assertEqual(by[sid]['makes'][0]['request_role'],TD.ROLE)
            test.assertTrue(AE.validate_inputs(by[sid],by,graph[4][sid],TD._home(by)))
        elif key==started:
            test.assertTrue(RT.verify_declaration(project,by[sid]))
        elif key in billing:
            test.assertTrue(PBS.verify_declaration(project,by[sid]))
            bill_guard = [next(r['stage'] for r in actual if r['role']==terminal[1])] if key==billing[0] else []
            test.assertEqual(list(graph[5][sid]),bill_guard)
        elif key in terminal:
            test.assertTrue(PT.verify_declaration(project,by[sid]))
            test.assertEqual(list(graph[5][sid]),[next(r['stage'] for r in actual if r['role']==started)])
        else:
            verify = RD.verify_declaration if key in readiness else TD.verify_declaration
            test.assertTrue(verify(project,by[sid]))
    return sorted(a['role'] for a in actual)


def request(home,project,scope,products,graph):
    """Use only the actual source and intent ancestry. Leave adoption empty.

    The normalized inputs and three typed envelopes use their own canonical
    byte hashes. The remaining test records carry their declared dependency
    hashes. None are installed into a production manifest.
    """
    by,out,_,anc,selected,guards = graph
    source,reading = TS._scene_required(project,scope,home,graph,documents=True)
    multi = SAS.SA.requires_scene_assembly(reading)
    pins = {}
    def record(sid,doc=None,*,o=None):
        if o is None:
            o, = out[sid]
        i = o['id']
        row = products[i]
        PC.need((row['id'],row['kind'])==(i,o['kind']),'unrelated setup result')
        if o.get('source'):
            PC.need(doc is None and row['sha256']==o['hash'],'changed test source root')
            F.APP.read(o['path'],o['hash'],home)
            raw = None
            digest = o['hash']
        else:
            body = {k:v for k,v in row.items() if k!='sha256'}
            PC.need(row['authority']=='TEST_ONLY' and row['stage']==sid and not row['execution_authorized']
                    and not row['production_release'] and PC.digest(body)==row['sha256']
                    and not TM.RUN.media_stage(by[sid]),'expected sealed test-only setup result')
            def edges(ids,roster):
                return [{k:roster[j][k] for k in ('id','kind','sha256')} for j in ids]
            PC.need(row['parents']==edges(selected[sid],products)
                    and row['guards']==edges(guards[sid],products),
                    'test record differs from actual selected or guarded ancestry')
            body.update(parents=edges(selected[sid],pins),guards=edges(guards[sid],pins))
            if doc is None:
                raw = PC.canon(body)
            else:
                raw = W.canon(doc,ascii=o['kind'] not in ('story-source','story-reading'))+b'\n'
            digest = W.sha(raw)
        fp = PC.digest(['TEST_ONLY',sid,i,digest,[pins[j] for j in selected[sid]],
                        [pins[j] for j in guards[sid]]])
        pins[i] = dict(id=i,kind=o['kind'],version=1,sha256=digest,fp=fp)
        if doc is not None:
            return dict(pin=pins[i],raw_utf8=raw.decode('utf-8'))

    # The reader ceremony can append a producer after a consumer in the
    # stage list. Resolve the real graph in dependency order.
    pending = set(anc[SI.MODE]) - {SAS.SOURCE,SAS.WORK}
    values = {'source-normalization':source,'reading-normalization':reading}
    while pending:
        ready = sorted(s for s in pending if pending.isdisjoint(by[s].get('needs',())))
        PC.need(ready,'cyclic reader or source declaration')
        for sid in ready:
            for o in out[sid]:
                record(sid,values.get(sid),o=o)
            pending.remove(sid)
    raw = pins[out[TD.STORY][0]['id']]
    choice = out[TD.CHOICE][0]
    event = 'TEST_ONLY_NO_GRANT_'+PC.digest([raw,pins['story-reading']])
    common = dict(source=raw,normalized=pins['story-source'],reading=pins['story-reading'],
                  source_event=event,source_artwork=False,provider_authorized=False,
                  art_approved=False,metric_calibrated=False,production_release=False)
    subjects = SAS.source_scope(source,reading,raw['sha256'])
    original = dict(format=SAS.SOURCE_RULE,source_scope=subjects,authority=(
        'ORIGINAL_TYPED_MULTISCENE_SOURCE_IDENTITY_AUTHORITY_ONLY' if multi else
        'ORIGINAL_TYPED_SINGLE_SCENE_SOURCE_IDENTITY_AUTHORITY_ONLY'),**common)
    authority = record(SAS.SOURCE,original)
    work = dict(format=SAS.WORK_RULE,source_authority=authority['pin'],jobs=SAS.design_jobs(subjects),
                authority='SOURCE_BOUND_DESIGN_WORK_ORDERS_ONLY_NO_CURRENT_ART_OR_INTRINSIC_CALIBRATION',**common)
    jobs = record(SAS.WORK,work)
    auth = TM.A.auth
    choices = W.exact_json(F.APP.read(choice['path'],choice['hash'],home),'test creative choices')
    owner = SI.compile_choices(work,original,auth(raw),auth(jobs['pin']),auth(authority['pin']),
                               auth(pins[choice['id']]),choices)
    intent = record(SI.MODE,owner)
    PC.need(sorted(TM.A.source_actors(work,owner)[0])==sorted(scope['cast']),'different actor roster')
    packet = dict(source_authority=authority,source_work=jobs,owner_intent=intent,adoptions=[])
    return dict(format=SP.REQUEST_FORMAT,source_event=event,current_pins=pins,inputs=packet),multi


def invoke(test,home,project,packet):
    p = F.ref(home,'actor-input.json',project)
    q = F.ref(home,'actor-request.json',packet)
    output = home/'after-actors.json'
    test.assertFalse(output.exists())
    stdout,stderr = io.StringIO(),io.StringIO()
    with contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):
        rc = F.APP.main(['continue-scene','--project',p['path'],'--project-sha256',p['sha256'],
                         '--request',q['path'],'--request-sha256',q['sha256'],'--output',str(output)])
    test.assertFalse(output.exists())
    return rc,stdout.getvalue(),stderr.getvalue()


def observe(test,home,project,scope,products,added):
    graph = PC.project_structure(project,TM.RUN.PL.POLICY,PC.ROOT,home)
    packet,multi = request(home,project,scope,products,graph)
    auxiliary = _roles(test,project,scope,added,graph,multi)
    rc,stdout,stderr = invoke(test,home,project,packet)
    test.assertEqual(rc,3,stderr)
    status = json.loads(stdout)
    test.assertEqual(status,dict(format=SP.RULES,status='HOLD_MISSING_EXACT_PREREQUISITES',
                                holds=[MISSING],project_path=None,requests=0,
                                media_authorized=False,release_authorized=False))
    return dict(auxiliary_design_roles=auxiliary,actor_hold=status['holds'][0],
                continuation_requests=status['requests'],actual_approval_verified=False)
